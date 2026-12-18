#!/usr/bin/env python
"""Abyssal Bloom -- headless ModernGL/EGL renderer.

Every pixel is produced by GLSL fragment shaders on the GPU:
  act shader(s) -> HDR scene (additive crossfade) -> bloom chain -> ACES composite + titles
Frames are streamed as raw RGB to ffmpeg (libx264), audio is synthesised by audio.py.
"""
import argparse
import os
import subprocess
import sys
import time

import moderngl
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import titles  # noqa: E402

W, H, FPS, NFRAMES = 1280, 720, 24, 288
ACT_LEN, XFADE = 4.0, 0.7
SS = 2               # scene supersampling factor (1 or 2)
DURATION = NFRAMES / FPS
FADE_OUT = 0.6


def sstep(a, b, x):
    x = min(max((x - a) / (b - a), 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def act_weights(t):
    w1 = 1.0 - sstep(ACT_LEN - XFADE / 2, ACT_LEN + XFADE / 2, t)
    w3 = sstep(2 * ACT_LEN - XFADE / 2, 2 * ACT_LEN + XFADE / 2, t)
    return [w1, max(1.0 - w1 - w3, 0.0), w3]


def title_alpha(t):
    out = []
    for k in range(3):
        tau = t - k * ACT_LEN
        out.append(sstep(0.40, 0.90, tau) * (1.0 - sstep(3.00, 3.40, tau)))
    return out


def film_fade(t):
    fade_in = 0.30 + 0.70 * sstep(0.0, 0.5, t)
    last = (NFRAMES - 1) / FPS
    fade_out = 1.0 - min(max((t - (DURATION - FADE_OUT)) / (last - (DURATION - FADE_OUT)), 0.0), 1.0)
    return fade_in * fade_out


def src(name):
    with open(os.path.join(HERE, 'shaders', name)) as f:
        return f.read()


class Renderer:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.ctx = ctx = moderngl.create_standalone_context(backend='egl')
        vert = src('quad.vert')
        common = src('common.glsl')
        self.quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4').tobytes())
        self.vaos = {}

        def prog(frag):
            p = ctx.program(vertex_shader=vert, fragment_shader=frag)
            self.vaos[id(p)] = ctx.vertex_array(p, [(self.quad, '2f', 'aPos')])
            return p

        self.acts = [prog(common + src('act%d.glsl' % (i + 1))) for i in range(3)]
        self.p_bloom = prog(src('bloom.glsl'))
        self.p_post = prog(src('post.glsl'))
        self.p_title = prog(src('title.glsl'))

        def target(tw, th, fmt='f2', comps=4):
            tex = ctx.texture((tw, th), comps, dtype=fmt)
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            return tex, ctx.framebuffer(color_attachments=[tex])

        self.ss_tex, self.ss_fbo = target(w * SS, h * SS)
        self.scene = target(w, h)
        self.scene_tex, self.scene_fbo = self.scene if SS == 2 else (self.ss_tex, self.ss_fbo)
        self.half = target(w // 2, h // 2)
        self.qa, self.qb = target(w // 4, h // 4), target(w // 4, h // 4)
        self.ea, self.eb = target(w // 8, h // 8), target(w // 8, h // 8)
        self.sa, self.sb = target(w // 16, h // 16), target(w // 16, h // 16)
        self.title_tex, self.title_fbo = target(w, h, 'f1', 4)
        self.out_tex, self.out_fbo = target(w, h, 'f1', 3)
        self._build_titles()

    def draw(self, p):
        self.vaos[id(p)].render(moderngl.TRIANGLE_STRIP)

    def _build_titles(self):
        """Rasterise the three lower-third titles into R/G/B of one mask texture (GPU)."""
        ctx, p = self.ctx, self.p_title
        sc = self.h / 720.0
        self.title_fbo.use()
        self.title_fbo.clear(0, 0, 0, 0)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        ctx.blend_equation = moderngl.MAX
        for k, (main, sub) in enumerate(titles.TITLES):
            chan = [0.0, 0.0, 0.0]
            chan[k] = 1.0
            for text, st in ((main, titles.MAIN), (sub, titles.SUB)):
                segs, _ = titles.layout(text, st['x'], st['y'], st['cap'], st['tracking'])
                arr = np.zeros((384, 4), dtype='f4')
                assert len(segs) <= 384, len(segs)
                arr[:len(segs)] = np.array(segs, dtype='f4') * sc
                p['uSeg'].write(arr.tobytes())
                p['uCount'].value = len(segs)
                p['uHalfW'].value = st['half_w'] * sc
                xs = arr[:len(segs), [0, 2]]
                ys = arr[:len(segs), [1, 3]]
                p['uBox'].value = (xs.min() - 6, ys.min() - 6, xs.max() + 6, ys.max() + 6)
                p['uChan'].value = tuple(chan)
                self.draw(p)
        ctx.blend_equation = moderngl.FUNC_ADD
        ctx.disable(moderngl.BLEND)

    def _bloom_pass(self, src_tex, dst, mode, direction=(0.0, 0.0)):
        p = self.p_bloom
        dst[1].use()
        src_tex.use(0)
        p['uTex'].value = 0
        p['uTexel'].value = (1.0 / src_tex.size[0], 1.0 / src_tex.size[1])
        p['uDir'].value = direction
        p['uMode'].value = mode
        self.draw(p)

    def render(self, frame):
        ctx = self.ctx
        t = frame / FPS
        weights = act_weights(t)
        # --- scene: additive crossfade of the active acts into one HDR target
        self.ss_fbo.use()
        self.ss_fbo.clear(0, 0, 0, 1)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        for k, wgt in enumerate(weights):
            if wgt <= 1e-4:
                continue
            p = self.acts[k]
            for name, val in (('uRes', (self.w * SS, self.h * SS)), ('uTime', t),
                              ('uLocal', t - k * ACT_LEN), ('uWeight', wgt)):
                if name in p:
                    p[name].value = val
            self.draw(p)
        ctx.disable(moderngl.BLEND)
        if SS == 2:
            self._bloom_pass(self.ss_tex, self.scene, 3)
        # --- bloom chain
        self._bloom_pass(self.scene_tex, self.half, 0)
        self._bloom_pass(self.half[0], self.qb, 1)
        self._bloom_pass(self.qb[0], self.qa, 2, (1.0, 0.0))
        self._bloom_pass(self.qa[0], self.qb, 2, (0.0, 1.0))        # A = qb
        self._bloom_pass(self.qb[0], self.eb, 1)
        self._bloom_pass(self.eb[0], self.ea, 2, (1.0, 0.0))
        self._bloom_pass(self.ea[0], self.eb, 2, (0.0, 1.0))        # B = eb
        self._bloom_pass(self.eb[0], self.sb, 1)
        self._bloom_pass(self.sb[0], self.sa, 2, (1.0, 0.0))
        self._bloom_pass(self.sa[0], self.sb, 2, (0.0, 1.0))        # C = sb
        # --- composite
        p = self.p_post
        self.out_fbo.use()
        self.scene_tex.use(0)
        self.qb[0].use(1)
        self.eb[0].use(2)
        self.sb[0].use(3)
        self.title_tex.use(4)
        p['uScene'].value, p['uBloomA'].value, p['uBloomB'].value = 0, 1, 2
        p['uBloomC'].value, p['uTitle'].value = 3, 4
        p['uRes'].value = (self.w, self.h)
        p['uFade'].value = film_fade(t)
        p['uFrame'].value = float(frame)
        ta = title_alpha(t)
        p['uTitleAlpha'].value = tuple(ta)
        accents = np.array([[0.35, 0.95, 0.85], [1.0, 0.35, 0.80], [0.25, 0.95, 0.80]])
        wsum = max(sum(ta), 1e-6)
        p['uAccent'].value = tuple((accents * np.array(ta)[:, None]).sum(0) / wsum)
        if 'uTime' in p:
            p['uTime'].value = t
        self.draw(p)
        return self.out_fbo.read(components=3, alignment=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out/final.mp4')
    ap.add_argument('--stills', default='', help='comma separated frame indices -> PNG stills (debug)')
    ap.add_argument('--still-dir', default='out/stills')
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    if args.stills:
        from PIL import Image
        r = Renderer()
        os.makedirs(args.still_dir, exist_ok=True)
        for f in [int(x) for x in args.stills.split(',')]:
            r.render(f)
            ts = time.time()
            data = r.render(f)
            dt = time.time() - ts
            img = Image.frombytes('RGB', (W, H), data).transpose(Image.FLIP_TOP_BOTTOM)
            img.save(os.path.join(args.still_dir, 'f%03d.png' % f))
            print('frame %d: %.1f ms' % (f, 1000 * dt))
        return

    out_dir = os.path.dirname(os.path.abspath(args.out))
    wav = os.path.join(out_dir, 'audio.wav')
    vid = os.path.join(out_dir, 'video_only.mp4')
    # audio synthesis runs in parallel with the GPU render
    audio = subprocess.Popen([sys.executable, os.path.join(HERE, 'audio.py'), wav])

    r = Renderer()
    enc = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
         '-vf', 'vflip', '-c:v', 'libx264', '-preset', 'fast', '-crf', '15',
         '-pix_fmt', 'yuv420p', '-threads', '8', '-g', '48', '-bf', '2',
         '-fflags', '+bitexact', '-flags:v', '+bitexact', '-map_metadata', '-1', vid],
        stdin=subprocess.PIPE)
    t1 = time.time()
    for f in range(NFRAMES):
        enc.stdin.write(r.render(f))
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit('ffmpeg video encode failed')
    print('[render] %d frames in %.2fs (%.1f ms/frame)' % (NFRAMES, time.time() - t1,
                                                           1000 * (time.time() - t1) / NFRAMES), flush=True)
    if audio.wait() != 0:
        sys.exit('audio synthesis failed')
    mux = subprocess.run(
        ['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', wav,
         '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ac', '2',
         '-ar', '44100', '-t', '%.3f' % DURATION, '-movflags', '+faststart',
         '-fflags', '+bitexact', '-flags:a', '+bitexact', '-map_metadata', '-1', args.out])
    if mux.returncode != 0:
        sys.exit('ffmpeg mux failed')
    os.remove(vid)
    os.remove(wav)
    print('[render] wrote %s in %.2fs total' % (args.out, time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
