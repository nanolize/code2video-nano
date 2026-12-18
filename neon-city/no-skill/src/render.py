#!/usr/bin/env python
"""Neon rain city -- procedural renderer (ModernGL / EGL).
Every frame is a pure function of its index: N sub-frames (jittered, spread over the shutter)
are rendered, motion-blurred, and accumulated in linear HDR, then bloomed and tone-mapped."""
import os, sys, time, argparse, subprocess, hashlib
import numpy as np
import moderngl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline as TL
import city as CITY
import signs as SIGNS
import models as MODELS
import shaders as SH

NEAR, FAR = 0.6, 16000.0
SHUTTER = 0.5
RAIN_BOX = 44.0
N_RAIN = 70000
FFMPEG_DIR = os.environ.get('FFMPEG_BIN', '')


def perspective(fovy, aspect, n, f, jx=0.0, jy=0.0):
    t = 1.0 / np.tan(np.radians(fovy) / 2)
    M = np.zeros((4, 4))
    M[0, 0] = t / aspect; M[1, 1] = t
    M[2, 2] = (f + n) / (n - f); M[2, 3] = 2 * f * n / (n - f); M[3, 2] = -1
    M[0, 2] = jx; M[1, 2] = jy
    return M


def look_at(eye, tgt, up):
    f = tgt - eye; f = f / np.linalg.norm(f)
    s = np.cross(f, up); s = s / np.linalg.norm(s)
    u = np.cross(s, f)
    M = np.eye(4)
    M[0, :3] = s; M[1, :3] = u; M[2, :3] = -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M, s, u, f


def halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b; r += f * (i % b); i //= b
    return r


def tileable_noise(n=128, seed=1):
    """Two-channel tileable 3D noise via spectral synthesis, equalised to uniform [0,1]."""
    rng = np.random.RandomState(seed)
    k = np.fft.fftfreq(n) * n
    kx, ky, kz = np.meshgrid(k, k, k, indexing='ij')
    kk = np.sqrt(kx ** 2 + ky ** 2 + kz ** 2)
    out = []
    for (k0, k1, beta) in ((1.0, 20.0, 1.9), (3.0, 40.0, 1.5)):
        spec = np.where((kk >= k0) & (kk <= k1), kk.clip(1e-3) ** (-beta), 0.0)
        ph = np.fft.fftn(rng.randn(n, n, n))
        f = np.real(np.fft.ifftn(ph * spec))
        order = np.argsort(f.ravel())
        eq = np.empty(f.size, dtype=np.float32)
        eq[order] = np.linspace(0, 1, f.size, dtype=np.float32)
        out.append(eq.reshape(n, n, n))
    return (np.stack(out, -1) * 255).astype(np.uint8)


class Renderer:
    def __init__(self, W, H, nsub):
        self.W, self.H, self.nsub = W, H, nsub
        self.prof = None; self._tl = time.time()
        self.ctx = ctx = moderngl.create_context(standalone=True, backend='egl', require=330)
        ctx.disable(moderngl.CULL_FACE)
        t0 = time.time()
        self._city()
        self._textures()
        self._programs()
        self._geometry()
        self._targets()
        print('setup %.1fs' % (time.time() - t0), flush=True)

    # ------------------------------------------------------------ data
    def _city(self):
        cache = os.path.join(os.environ.get('NEON_BUILD_DIR') or os.path.join(HERE, '..', 'work'), 'city_cache.npz')
        h = hashlib.md5()
        for fn in ('city.py', 'timeline.py'):
            h.update(open(os.path.join(HERE, fn), 'rb').read())
        key = h.hexdigest()
        c = None
        if os.path.exists(cache) and not os.environ.get('NEON_NO_CACHE'):
            try:
                z = np.load(cache)
                if str(z['key']) == key:
                    c = {k: z[k] for k in z.files if k != 'key'}
            except Exception:
                c = None
        if c is None:
            c = CITY.gen_city()
            try:
                os.makedirs(os.path.dirname(cache), exist_ok=True)
                np.savez(cache, key=key, **c)
            except Exception as e:
                print('cache write failed', e)
        self.city = c
        print('city: %d boxes, %d traffic, %d signs, %d sprites' % (
            len(c['boxes']), len(c['cars_box']), len(c['signs']), len(c['sprites'])), flush=True)

    def _textures(self):
        ctx = self.ctx
        lm = self.city['lightmap']
        n = lm.shape[0]
        ax = (np.arange(n) + 0.5) / n * 2 * CITY.EXT - CITY.EXT
        X, Z = np.meshgrid(ax, ax)
        hue = CITY.district_hue(X, Z).astype(np.float32)
        lm4 = np.concatenate([lm, hue[:, :, None]], 2)
        lm4[0, :, :3] = 0; lm4[-1, :, :3] = 0; lm4[:, 0, :3] = 0; lm4[:, -1, :3] = 0
        self.t_lm = ctx.texture((n, n), 4, lm4.astype('f2').tobytes(), dtype='f2')
        self.t_lm.build_mipmaps()
        self.t_lm.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.t_lm.repeat_x = False; self.t_lm.repeat_y = False
        atlas, glyphs = SIGNS.build_atlas()
        L, S = atlas.shape[0], atlas.shape[1]
        self.t_atlas = ctx.texture_array((S, S, L), 4, atlas.tobytes())
        self.t_atlas.build_mipmaps()
        self.t_atlas.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.t_atlas.anisotropy = 8.0
        nz = tileable_noise(128, 1)
        self.t_noise = ctx.texture3d((128, 128, 128), 2, nz.tobytes())
        self.t_noise.filter = (moderngl.LINEAR, moderngl.LINEAR)
        title = SIGNS.title_image(glyphs, 1920, 1080)
        self.t_title = ctx.texture((1920, 1080), 1, (title * 255).astype(np.uint8).tobytes())
        self.t_title.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.t_title.repeat_x = False; self.t_title.repeat_y = False

    def _programs(self):
        ctx = self.ctx
        P = {}
        P['sky'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.SKY_FS)
        P['box'] = ctx.program(vertex_shader=SH.BOX_VS, fragment_shader=SH.BOX_FS)
        P['ground'] = ctx.program(vertex_shader=SH.GROUND_VS, fragment_shader=SH.GROUND_FS)
        P['sign'] = ctx.program(vertex_shader=SH.SIGN_VS, fragment_shader=SH.SIGN_FS)
        P['sprite'] = ctx.program(vertex_shader=SH.SPRITE_VS, fragment_shader=SH.SPRITE_FS)
        P['mesh'] = ctx.program(vertex_shader=SH.MESH_VS, fragment_shader=SH.MESH_FS)
        P['holo'] = ctx.program(vertex_shader=SH.HOLO_VS, fragment_shader=SH.HOLO_FS)
        P['trail'] = ctx.program(vertex_shader=SH.TRAIL_VS, fragment_shader=SH.TRAIL_FS)
        P['acc'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.ACC_FS)
        P['rain'] = ctx.program(vertex_shader=SH.RAIN_VS, fragment_shader=SH.RAIN_FS)
        P['beam'] = ctx.program(vertex_shader=SH.BEAM_VS, fragment_shader=SH.BEAM_FS)
        P['down'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.DOWN_FS)
        P['up'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.UP_FS)
        P['streak'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.STREAK_FS)
        P['final'] = ctx.program(vertex_shader=SH.FS_VS, fragment_shader=SH.FINAL_FS)
        self.P = P

    def _geometry(self):
        ctx, P, c = self.ctx, self.P, self.city
        V = {}
        tri = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], dtype='f4').tobytes())
        for name in ('sky', 'acc', 'down', 'up', 'streak', 'final'):
            V[name] = ctx.vertex_array(P[name], [(tri, '2f', 'in_pos')])
        # unit cube, per-face vertices
        cv, ci = [], []
        for ax in range(3):
            for s in (-1, 1):
                n = np.zeros(3); n[ax] = s
                u = np.zeros(3); u[(ax + 1) % 3] = 1
                v = np.zeros(3); v[(ax + 2) % 3] = 1
                b = len(cv)
                for (a_, b_) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    cv.append(np.concatenate([n + u * a_ + v * b_, n]))
                ci += [b, b + 1, b + 2, b, b + 2, b + 3]
        cube_v = ctx.buffer(np.array(cv, dtype='f4').tobytes())
        cube_i = ctx.buffer(np.array(ci, dtype='i4').tobytes())
        fmt = '3f 3f 4f 2f 2x4 3f 3f/i'      # c, h, (seed,kind,pl,accent), (wstyle,wtint), pad2, dir, mv
        b = c['boxes']
        # layout in array: 0-2 c, 3-5 h, 6-9 a, 10-11 b, 12-14 dir, 15-17 mv  -> insert no pad; build explicit
        def pack_boxes(arr):
            out = np.zeros((len(arr), 20), dtype='f4')
            out[:, 0:12] = arr[:, 0:12]
            out[:, 14:17] = arr[:, 12:15]
            out[:, 17:20] = arr[:, 15:18]
            return out
        self.n_boxes = len(b)
        self.n_cars = len(c['cars_box'])
        self.cpu_boxes = pack_boxes(b)
        self.cpu_cars = pack_boxes(c['cars_box'])
        self.box_r = np.linalg.norm(b[:, 3:6], axis=1).astype(np.float64)
        self.b_boxes = ctx.buffer(self.cpu_boxes.tobytes())
        self.b_cars = ctx.buffer(self.cpu_cars.tobytes())
        attrs = ('i_c', 'i_h', 'i_a', 'i_b', 'i_dir', 'i_mv')
        V['boxes'] = ctx.vertex_array(P['box'], [(cube_v, '3f 3f', 'in_pos', 'in_nrm'), (self.b_boxes, fmt, *attrs)],
                                      index_buffer=cube_i, skip_errors=True)
        V['cars'] = ctx.vertex_array(P['box'], [(cube_v, '3f 3f', 'in_pos', 'in_nrm'), (self.b_cars, fmt, *attrs)],
                                     index_buffer=cube_i, skip_errors=True)
        g = 26000.0
        gv = np.array([[-g, 0, -g], [g, 0, -g], [g, 0, g], [-g, 0, -g], [g, 0, g], [-g, 0, g]], dtype='f4')
        V['ground'] = ctx.vertex_array(P['ground'], [(ctx.buffer(gv.tobytes()), '3f', 'in_pos')])
        quad = ctx.buffer(np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], dtype='f4').tobytes())
        s = c['signs']
        holo = s[:, 13] > 1.5
        sfmt = '3f 3f 3f 1f 3f 4f 1x4/i'
        sattr = ('i_c', 'i_R', 'i_U', 'i_layer', 'i_tint', 'i_k')
        so, sh = np.ascontiguousarray(s[~holo]), np.ascontiguousarray(s[holo])
        self.n_signs, self.n_holo = len(so), len(sh)
        V['signs'] = ctx.vertex_array(P['sign'], [(quad, '2f', 'in_pos'), (ctx.buffer(so.tobytes()), sfmt, *sattr)], skip_errors=True)
        V['holosigns'] = ctx.vertex_array(P['sign'], [(quad, '2f', 'in_pos'), (ctx.buffer(sh.tobytes()), sfmt, *sattr)], skip_errors=True)
        sp = c['sprites']
        self.n_sprites = len(sp)
        pfmt = '3f 3f 4f 3f 3f/i'
        pattr = ('i_p', 'i_d', 'i_m', 'i_col', 'i_k')
        self.cpu_sprites = np.ascontiguousarray(sp)
        self.b_sprites = ctx.buffer(sp.tobytes())
        V['sprites'] = ctx.vertex_array(P['sprite'], [(quad, '2f', 'in_pos'), (self.b_sprites, pfmt, *pattr)], skip_errors=True)
        self.b_hspr = ctx.buffer(reserve=16 * 4 * 16, dynamic=True)
        V['hsprites'] = ctx.vertex_array(P['sprite'], [(quad, '2f', 'in_pos'), (self.b_hspr, pfmt, *pattr)], skip_errors=True)
        car = MODELS.hero_car()
        self.n_carv = len(car)
        V['car'] = ctx.vertex_array(P['mesh'], [(ctx.buffer(car.tobytes()), '3f 3f 1f 2x4', 'in_pos', 'in_nrm', 'in_mat')], skip_errors=True)
        sph, ring, koi = MODELS.uv_sphere(), MODELS.ring_band(), MODELS.koi()
        V['globe'] = ctx.vertex_array(P['holo'], [(ctx.buffer(sph.tobytes()), '3f 3f 2f', 'in_pos', 'in_nrm', 'in_uv')], skip_errors=True)
        V['ring'] = ctx.vertex_array(P['holo'], [(ctx.buffer(ring.tobytes()), '3f 3f 2f', 'in_pos', 'in_nrm', 'in_uv')], skip_errors=True)
        V['koi'] = ctx.vertex_array(P['holo'], [(ctx.buffer(koi.tobytes()), '3f 3f 2f 1f', 'in_pos', 'in_nrm', 'in_uv', 'in_part')], skip_errors=True)
        self.TRAIL_K = 32
        self.b_trail = ctx.buffer(reserve=2 * (self.TRAIL_K - 1) * 6 * 7 * 4, dynamic=True)
        V['trail'] = ctx.vertex_array(P['trail'], [(self.b_trail, '3f 4f', 'in_pos', 'in_col')], skip_errors=True)
        # rain
        rng = np.random.RandomState(11)
        rp = np.concatenate([rng.uniform(0, RAIN_BOX, (N_RAIN, 3)), rng.uniform(0, 1, (N_RAIN, 1))], 1).astype('f4')
        rq = ctx.buffer(np.array([-1, 0, 1, 0, 1, 1, -1, 0, 1, 1, -1, 1], dtype='f4').tobytes())
        V['rain'] = ctx.vertex_array(P['rain'], [(rq, '2f', 'in_pos'), (ctx.buffer(rp.tobytes()), '4f/i', 'i_p')], skip_errors=True)
        # beams
        self.MAXB = 256
        self.b_beam = ctx.buffer(reserve=self.MAXB * 12 * 4, dynamic=True)
        V['beam'] = ctx.vertex_array(P['beam'], [(rq, '2f', 'in_pos'), (self.b_beam, '3f 3f 3f 3f/i', 'i_o', 'i_d', 'i_lr', 'i_col')], skip_errors=True)
        self.V = V
        # static searchlights on tall roofs
        rng = np.random.RandomState(5)
        bx = c['boxes']
        top = bx[:, 1] + bx[:, 4]
        cand = np.where((bx[:, 7] < 1.5) & (top > 230) & (top < 600) & (bx[:, 3] > 9) & (np.abs(bx[:, 0] - 400) < 2600) & (np.abs(bx[:, 2] + 300) < 2600))[0]
        pick = rng.choice(cand, size=min(70, len(cand)), replace=False)
        pal = np.array([(0.7, 0.85, 1.0), (0.2, 0.9, 1.0), (1.0, 0.25, 0.7), (1.0, 0.7, 0.3), (0.6, 0.4, 1.0)])
        self.search = []
        for i in pick:
            o = np.array([bx[i, 0] + rng.uniform(-0.5, 0.5) * bx[i, 3], top[i] + 0.5, bx[i, 2] + rng.uniform(-0.5, 0.5) * bx[i, 5]])
            for _ in range(rng.randint(1, 3)):
                self.search.append((o, rng.uniform(0, 6.28), rng.uniform(0.9, 1.35), rng.uniform(0.08, 0.3) * rng.choice([-1, 1]),
                                    rng.uniform(0, 6.28), pal[rng.randint(0, len(pal))] * rng.uniform(0.5, 1.0), rng.uniform(450, 800)))

    def _targets(self):
        ctx, W, H = self.ctx, self.W, self.H
        def color(w, h, mips=False):
            t = ctx.texture((w, h), 4, dtype='f2')
            t.repeat_x = False; t.repeat_y = False
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR) if mips else (moderngl.LINEAR, moderngl.LINEAR)
            return t
        self.t_scene = color(W, H, True); self.t_scene.build_mipmaps()
        self.t_depth = ctx.depth_texture((W, H)); self.t_depth.compare_func = ''
        self.t_depth.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.t_depth.repeat_x = False; self.t_depth.repeat_y = False
        self.f_scene = ctx.framebuffer([self.t_scene], self.t_depth)
        self.t_refl = color(W, H, True); self.t_refl.build_mipmaps()
        self.f_refl = ctx.framebuffer([self.t_refl], ctx.depth_renderbuffer((W, H)))
        self.t_acc = color(W, H)
        self.f_acc = ctx.framebuffer([self.t_acc])
        self.bl_t, self.bl_f, self.up_t, self.up_f = [], [], [], []
        w, h = W, H
        for i in range(7):
            w, h = max(w // 2, 2), max(h // 2, 2)
            t = color(w, h); self.bl_t.append(t); self.bl_f.append(ctx.framebuffer([t]))
            t = color(w, h); self.up_t.append(t); self.up_f.append(ctx.framebuffer([t]))
        w, h = self.bl_t[1].size
        self.st_t = [color(w, h), color(w, h)]
        self.st_f = [ctx.framebuffer([t]) for t in self.st_t]
        self.t_out = ctx.texture((W, H), 4)
        self.f_out = ctx.framebuffer([self.t_out])

    # ------------------------------------------------------------ helpers
    @staticmethod
    def U(prog, **kw):
        for k, v in kw.items():
            if k in prog:
                u = prog[k]
                if isinstance(v, np.ndarray) and v.ndim == 2:
                    u.write(np.ascontiguousarray(v.T, dtype='f4').tobytes())
                elif isinstance(v, np.ndarray):
                    u.value = tuple(float(x) for x in v)
                else:
                    u.value = v

    def make_cam(self, t, jx=0.0, jy=0.0):
        pos, tgt, up, fov, shot = TL.camera(t)
        Vm, s, u, f = look_at(pos, tgt, up)
        Pm = perspective(fov, self.W / self.H, NEAR, FAR, jx, jy)
        return dict(pos=pos, V=Vm, P=Pm, VP=Pm @ Vm, right=s, up=u, fwd=f, fov=fov, shot=shot)

    def hero_model(self, t):
        p, F, Uv, R, sp = TL.car_state(t)
        M = np.eye(4)
        M[:3, 0] = R; M[:3, 1] = Uv; M[:3, 2] = F; M[:3, 3] = p
        return M, p, F, Uv, R, float(sp)

    def dyn_update(self, t, cam):
        """Hero sprites, trails and beams for this instant."""
        M, p, F, Uv, R, sp = self.hero_model(t)
        acc = float(np.linalg.norm(TL._interp(TL.CAR['A'], t)))
        thr = float(np.clip(0.55 + sp / 220.0 + acc / 90.0, 0.4, 1.6))
        self.throttle = thr
        spr = []
        def add(pos, d, size, col, kind):
            spr.append((pos[0], pos[1], pos[2], d[0], d[1], d[2], 0.0, 1.0, 0.0, size, col[0], col[1], col[2], kind, 0.0, 0.0))
        for sx in (-1, 1):
            e = p - F * 2.86 + R * (1.36 * sx) + Uv * 0.44
            add(e, -F, 0.45 * thr, np.array([0.30, 0.85, 1.5]) * 0.06 * thr, 3.0)
            add(e, F, 0.5, np.array([0.30, 0.85, 1.5]) * 0.04, 0.0)
            add(p + F * 2.45 + R * (0.40 * sx) + Uv * 0.235, F, 0.55, np.array([1.5, 1.4, 1.25]) * 0.22, 3.0)
        add(p - F * 2.62 + Uv * 0.5, -F, 0.8, np.array([1.3, 0.05, 0.04]) * 0.16, 3.0)
        add(p - Uv * 0.7, F, 2.2, np.array([0.05, 0.30, 0.42]) * 0.45, 5.0)
        a = np.array(spr, dtype='f4')
        self.n_hspr = len(a)
        self.b_hspr.write(a.tobytes())
        # trails: short behind a chase camera, long comet tails when the camera is far away
        K = self.TRAIL_K
        cd = float(np.linalg.norm(p - cam['pos']))
        tlen = float(np.clip(0.06 + (cd - 12.0) * 0.011, 0.06, 0.55))
        tgain = float(np.clip(1.0 + (cd - 12.0) / 30.0, 1.0, 4.0))
        ts = t - np.arange(K) * (tlen / (K - 1.0))
        pp, FF, UU, RR, ss = TL.car_state(ts)
        verts = []
        for sx in (-1, 1):
            e = pp - FF * 2.84 + RR * (1.36 * sx) + UU * 0.44
            tang = np.gradient(e, axis=0)
            tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
            side = np.cross(tang, e - cam['pos'])
            side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
            k = np.arange(K) / (K - 1.0)
            wd = (0.17 + 0.004 * cd) * (1.0 - 0.6 * k)
            fade = (1 - k) ** 1.6 * thr * tgain
            col = np.outer(fade, [0.25, 0.9, 1.6]) * 0.45 + np.outer(fade * k, [1.2, 0.1, 0.9]) * 0.35
            l = np.concatenate([e - side * wd[:, None], col, -np.ones((K, 1))], 1)
            r = np.concatenate([e + side * wd[:, None], col, np.ones((K, 1))], 1)
            for i in range(K - 1):
                verts += [l[i], r[i], r[i + 1], l[i], r[i + 1], l[i + 1]]
        self.b_trail.write(np.array(verts, dtype='f4').tobytes())
        # beams
        B = []
        for sx in (-1, 1):
            o = p + F * 2.5 + R * (0.40 * sx) + Uv * 0.23
            d = F - Uv * 0.05 + R * 0.04 * sx
            d /= np.linalg.norm(d)
            B.append((*o, *d, 60.0, 0.18, 6.5, 0.40, 0.37, 0.32))
        if cam['pos'][1] < 700:
            for (o, az, el, w, ph, col, ln) in self.search:
                a_ = az + 0.8 * np.sin(t * w * 2.0 + ph)
                e_ = el + 0.18 * np.sin(t * w * 1.3 + ph * 2.0)
                d = np.array([np.sin(a_) * np.cos(e_), np.sin(e_), np.cos(a_) * np.cos(e_)])
                B.append((*o, *d, ln, 2.5, 34.0, *(col * 0.9)))
            pc = TL.PLAZA_C
            for i in range(6):
                a_ = i * np.pi / 3 + t * 0.2
                o = pc + np.array([np.cos(a_) * 34.0, 0.3, np.sin(a_) * 34.0])
                d = (pc + np.array([0, 72.0, 0])) - o
                ln = np.linalg.norm(d)
                B.append((*o, *(d / ln), ln * 1.0, 0.8, 9.0, 0.08, 0.5, 0.65))
        B = np.array(B[:self.MAXB], dtype='f4')
        self.n_beams = len(B)
        self.b_beam.write(B.tobytes())
        return M, p, F, Uv, R

    def cull(self, tm):
        """Per-frame CPU frustum culling (real + mirrored frustum) and front-to-back sorting."""
        cam = self.make_cam(tm)
        VP = cam['VP']; cp = cam['pos']
        pl = np.stack([VP[3] + VP[0], VP[3] - VP[0], VP[3] + VP[1], VP[3] - VP[1], VP[3]], 0)
        pl = pl / np.linalg.norm(pl[:, :3], axis=1, keepdims=True)
        mirror = cp[1] < 520.0

        def vis(c, r):
            m = np.ones(len(c), dtype=bool)
            for k in range(5):
                m &= (c @ pl[k, :3] + pl[k, 3]) > -r
            if mirror:
                cm = c * np.array([1.0, -1.0, 1.0])
                m2 = np.ones(len(c), dtype=bool)
                for k in range(5):
                    m2 &= (cm @ pl[k, :3] + pl[k, 3]) > -r
                m |= m2
            return m
        b = self.cpu_boxes
        c = b[:, 0:3].astype(np.float64)
        d = np.linalg.norm(c - cp, axis=1)
        idx = np.where(vis(c, self.box_r + 6.0) & (d - self.box_r < 9000.0))[0]
        idx = idx[np.argsort(d[idx] - self.box_r[idx])]
        self.n_boxes = len(idx)
        self.b_boxes.write(np.ascontiguousarray(b[idx]).tobytes())
        a = self.cpu_cars
        c = a[:, 0:3].astype(np.float64) + a[:, 14:17] * np.mod(a[:, 19] + a[:, 17] * tm, a[:, 18])[:, None]
        d = np.linalg.norm(c - cp, axis=1)
        idx = np.where(vis(c, 8.0) & (d < 1100.0))[0]
        self.n_cars = len(idx)
        if len(idx):
            self.b_cars.write(np.ascontiguousarray(a[idx]).tobytes())
        sp = self.cpu_sprites
        c = sp[:, 0:3].astype(np.float64) + sp[:, 3:6] * np.mod(sp[:, 8] + sp[:, 6] * tm, sp[:, 7])[:, None]
        d = np.linalg.norm(c - cp, axis=1)
        idx = np.where(vis(c, sp[:, 9] * (1.3 + 0.0045 * np.minimum(d, 1500.0)) + 4.0) & (d < 6500.0))[0]
        self.n_sprites = len(idx)
        if len(idx):
            self.b_sprites.write(np.ascontiguousarray(sp[idx]).tobytes())

    def set_common(self, VP, campos, t, reflect):
        fl = TL.flash_at(t)
        for name in ('sky', 'box', 'ground', 'sign', 'sprite', 'mesh', 'holo', 'trail', 'acc', 'rain', 'beam'):
            pr = self.P[name]
            self.U(pr, uVP=VP, uCam=np.asarray(campos), uTime=float(t), uReflect=float(reflect), uLightMap=0,
                   uFlash=(float(fl[1]), float(fl[2]), float(fl[0]), 0.0), uMoonDir=TL.MOON_DIR)

    def tick(self, name):
        if self.prof is not None:
            self.ctx.finish()
            now = time.time()
            self.prof[name] = self.prof.get(name, 0.0) + now - self._tl
            self._tl = now

    def draw_world(self, t, cam, VP, campos, right, up, reflect, hero):
        ctx, P, V = self.ctx, self.P, self.V
        M, hp, F, Uv, R = hero
        self.set_common(VP, campos, t, reflect)
        ctx.disable(moderngl.BLEND)
        ctx.disable(moderngl.DEPTH_TEST)
        self.U(P['sky'], uInvVP=np.linalg.inv(VP), uUnder=1.0 if cam['pos'][1] < TL.CLOUD_BASE else 0.0)
        V['sky'].render(moderngl.TRIANGLES)
        self.tick('sky')
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.depth_func = '<'
        if not reflect:
            self.U(P['ground'], uRefl=3, uNoise=2, uRes=(float(self.W), float(self.H)), uRain=self.rain,
                   uReflOn=1.0 if self.refl_on else 0.0)
            V['ground'].render(moderngl.TRIANGLES)
            self.tick('ground')
        V['boxes'].render(moderngl.TRIANGLES, instances=self.n_boxes)
        self.tick('boxes')
        V['cars'].render(moderngl.TRIANGLES, instances=self.n_cars)
        self.tick('cars')
        self.U(P['sign'], uAtlas=1, uHolo=0.0)
        V['signs'].render(moderngl.TRIANGLES, instances=self.n_signs)
        self.tick('signs')
        self.U(P['mesh'], uModel=M, uFwd=F, uRight=R, uThrottle=float(self.throttle))
        V['car'].render(moderngl.TRIANGLES)
        # additive, depth-tested, no depth write
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        fbo = self.f_refl if reflect else self.f_scene
        fbo.depth_mask = False
        pix = 2.0 * np.tan(np.radians(cam['fov']) / 2) / self.H
        self.U(P['sprite'], uCamR=right, uCamU=up, uPix=float(pix))
        V['sprites'].render(moderngl.TRIANGLES, instances=self.n_sprites)
        self.tick('sprites')
        V['hsprites'].render(moderngl.TRIANGLES, instances=self.n_hspr)
        self.U(P['sign'], uHolo=1.0)
        V['holosigns'].render(moderngl.TRIANGLES, instances=self.n_holo)
        V['trail'].render(moderngl.TRIANGLES)
        # plaza holograms
        if np.hypot(cam['pos'][0] - 900, cam['pos'][2] + 200) < 2500 and cam['pos'][1] < 700:
            pc = TL.PLAZA_C
            H = P['holo']
            self.U(H, uAtlas=1, uNoise=2)
            def model(scale, pos, yaw=0.0, tilt=0.0, roll=0.0):
                cy, sy = np.cos(yaw), np.sin(yaw)
                Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
                ct, st = np.cos(tilt), np.sin(tilt)
                Rx = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
                cr, sr = np.cos(roll), np.sin(roll)
                Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
                Mm = np.eye(4); Mm[:3, :3] = Ry @ Rx @ Rz @ np.diag(scale); Mm[:3, 3] = pos
                return Mm
            gc = pc + np.array([0, 72.0, 0])
            self.U(H, uModel=model((24.0, 24.0, 24.0), gc, yaw=t * 0.25, tilt=0.35), uType=0.0,
                   uTintA=(0.10, 0.85, 1.0), uTintB=(0.9, 0.15, 0.7), uGain=1.0)
            V['globe'].render(moderngl.TRIANGLES)
            for k, (rad, tl, lay, col, spd) in enumerate(((33.0, 0.25, 22.0, (1.0, 0.15, 0.6), 0.5), (39.0, -0.4, 27.0, (0.2, 0.9, 1.0), -0.35),
                                                          (30.0, 1.2, 31.0, (1.0, 0.7, 0.2), 0.7))):
                self.U(H, uModel=model((rad, rad * 1.0, rad), gc, yaw=t * spd, tilt=tl), uType=1.0, uTintA=col, uLayer=lay, uGain=0.9)
                V['ring'].render(moderngl.TRIANGLES)
            for k in range(2):
                a = t * 0.33 + k * np.pi
                rad = 56.0
                kp = pc + np.array([np.cos(a) * rad, 50.0 + 26.0 * k + 6.0 * np.sin(t * 0.8 + k), np.sin(a) * rad])
                yaw = np.arctan2(-np.sin(a), np.cos(a))       # heading tangent (counter-clockwise seen from above)
                tint = ((1.0, 0.35, 0.08), (0.95, 0.95, 1.0)) if k == 0 else ((0.2, 0.8, 1.0), (1.0, 0.2, 0.6))
                self.U(H, uModel=model((46.0, 46.0, 46.0), kp, yaw=yaw, roll=0.15 * np.sin(t * 0.9 + k)), uType=2.0,
                       uTintA=tint[0], uTintB=tint[1], uGain=1.0)
                V['koi'].render(moderngl.TRIANGLES)
        fbo.depth_mask = True
        ctx.disable(moderngl.BLEND)
        self.tick('holo')

    # ------------------------------------------------------------ frame
    def render_frame(self, fi, fps=TL.FPS):
        ctx, P, V, W, H = self.ctx, self.P, self.V, self.W, self.H
        nsub = self.nsub
        t0 = fi / fps
        self.f_acc.use(); self.f_acc.clear(0, 0, 0, 0)
        self.t_lm.use(0); self.t_atlas.use(1); self.t_noise.use(2)
        res = (float(W), float(H))
        self.cull(t0 + 0.5 * SHUTTER / fps)
        self.tick('cull')
        for k in range(nsub):
            t = t0 + (k / nsub) * SHUTTER / fps
            dts = SHUTTER / fps / nsub
            jx = (halton(k + 1, 2) - 0.5) * 2.0 / W
            jy = (halton(k + 1, 3) - 0.5) * 2.0 / H
            cam = self.make_cam(t, jx, jy)
            camn = self.make_cam(t + dts, jx, jy)
            if camn['shot'] != cam['shot']:
                camn = cam
            cy = cam['pos'][1]
            self.rain = float(np.clip((TL.CLOUD_BASE - 25.0 - cy) / 90.0, 0, 1))
            self.refl_on = cy < 520.0
            self.tick('other')
            hero = self.dyn_update(t, cam)
            self.tick('dyn')
            if self.refl_on:
                Mm = np.diag([1.0, -1.0, 1.0, 1.0])
                VPm = cam['P'] @ cam['V'] @ Mm
                cm = cam['pos'] * np.array([1.0, -1.0, 1.0])
                um = cam['up'] * np.array([1.0, -1.0, 1.0])
                rm = cam['right'] * np.array([1.0, -1.0, 1.0])
                self.f_refl.use(); self.f_refl.clear(0, 0, 0, 1, depth=1.0)
                self.draw_world(t, cam, VPm, cm, rm, um, True, hero)
                self.t_refl.build_mipmaps()
                self.tick('mips')
            self.f_scene.use(); self.f_scene.clear(0, 0, 0, 1, depth=1.0)
            self.t_refl.use(3)
            self.draw_world(t, cam, cam['VP'], cam['pos'], cam['right'], cam['up'], False, hero)
            self.t_scene.build_mipmaps()
            self.tick('mips')
            # ---- accumulate
            self.f_acc.use()
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE)
            self.t_scene.use(4); self.t_depth.use(5)
            self.set_common(cam['VP'], cam['pos'], t, False)
            cloud_on = 1.0
            self.U(P['acc'], uScene=4, uDepth=5, uNoise=2, uInvVP=np.linalg.inv(cam['VP']), uVPnext=camn['VP'],
                   uW=1.0 / nsub, uSeed=float(fi * 31 + k), uCloudOn=cloud_on)
            V['acc'].render(moderngl.TRIANGLES)
            self.tick('acc')
            self.U(P['beam'], uDepth=5, uRes=res, uW=1.0 / nsub, uNF=(NEAR, FAR))
            V['beam'].render(moderngl.TRIANGLES, instances=self.n_beams)
            if self.rain > 0.01:
                self.U(P['rain'], uScene=4, uDepth=5, uRes=res, uW=1.0 / nsub, uVPnext=camn['VP'], uDt=float(dts),
                       uBox=RAIN_BOX, uRain=self.rain)
                V['rain'].render(moderngl.TRIANGLES, instances=N_RAIN)
            ctx.disable(moderngl.BLEND)
            ctx.finish()
            self.tick('beam+rain')
        # ---- post
        ctx.disable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
        src = self.t_acc
        for i in range(7):
            self.bl_f[i].use()
            src.use(6)
            self.U(P['down'], uTex=6, uTexel=(1.0 / src.size[0], 1.0 / src.size[1]), uFirst=1.0 if i == 0 else 0.0)
            V['down'].render(moderngl.TRIANGLES)
            src = self.bl_t[i]
        wts = [1.0, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
        low = self.bl_t[6]
        for i in range(5, -1, -1):
            self.up_f[i].use()
            low.use(6); self.bl_t[i].use(7)
            self.U(P['up'], uLow=6, uCur=7, uTexel=(1.0 / low.size[0], 1.0 / low.size[1]), uWt=wts[i] / (wts[i + 1] if i == 5 else 1.0) if False else wts[i])
            V['up'].render(moderngl.TRIANGLES)
            low = self.up_t[i]
        # anamorphic streak
        self.st_f[0].use(); self.bl_t[1].use(6)
        tx = 1.0 / self.bl_t[1].size[0]
        self.U(P['streak'], uTex=6, uStep=(tx * 2.0, 0.0), uThresh=1.6)
        V['streak'].render(moderngl.TRIANGLES)
        self.st_f[1].use(); self.st_t[0].use(6)
        self.U(P['streak'], uTex=6, uStep=(tx * 7.0, 0.0), uThresh=0.0)
        V['streak'].render(moderngl.TRIANGLES)
        # final
        tm = t0 + 0.25 / fps
        cy = TL.camera(tm)[0][1]
        k = float(np.clip((cy - 640.0) / 240.0, 0, 1)); k = k * k * (3 - 2 * k)
        expo = 1.0 + 0.35 * k
        fade = float(np.clip(t0 / 1.2, 0, 1) * np.clip((TL.DUR - t0) / 1.8, 0, 1))
        fade = fade * fade * (3 - 2 * fade)
        ta = float(np.clip((t0 - 1.0) / 1.0, 0, 1) * np.clip((4.5 - t0) / 0.8, 0, 1))
        self.f_out.use()
        self.t_acc.use(6); self.up_t[0].use(7); self.st_t[1].use(8); self.t_title.use(9)
        self.U(P['final'], uAcc=6, uBloom=7, uStreak=8, uTitle=9, uExpo=float(expo), uFade=fade, uFrame=float(fi),
               uTitleA=ta, uRes=res)
        V['final'].render(moderngl.TRIANGLES)
        ctx.finish()
        self.tick('post')
        return self.f_out.read(components=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='work/video.mp4')
    ap.add_argument('--png', default=None, help='write PNG frames into this directory instead of a video')
    ap.add_argument('--frames', default=None, help='a:b[:step] frame range')
    ap.add_argument('--times', default=None, help='comma separated times (s) to render as PNG')
    ap.add_argument('--sub', type=int, default=8)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--profile', action='store_true')
    args = ap.parse_args()
    W, H = int(round(1920 * args.scale / 2) * 2), int(round(1080 * args.scale / 2) * 2)
    R = Renderer(W, H, args.sub)
    if args.times:
        frames = [int(round(float(x) * TL.FPS)) for x in args.times.split(',')]
    elif args.frames:
        p = [int(x) for x in args.frames.split(':')]
        frames = list(range(p[0], p[1], p[2] if len(p) > 2 else 1))
    else:
        frames = list(range(TL.NFRAMES))
    if args.png:
        from PIL import Image
        os.makedirs(args.png, exist_ok=True)
        for fi in frames:
            if args.profile:
                R.render_frame(fi)
                R.prof = {}; R._tl = time.time()
                R.render_frame(fi)
                print('profile frame %d: ' % fi + ', '.join('%s %.0fms' % (k, v * 1000) for k, v in sorted(R.prof.items(), key=lambda kv: -kv[1])), flush=True)
                R.prof = None
            t = time.time()
            data = R.render_frame(fi)
            Image.frombytes('RGB', (W, H), data).save(os.path.join(args.png, 'f%05d.png' % fi))
            print('frame %d t=%.2f  %.2fs' % (fi, fi / TL.FPS, time.time() - t), flush=True)
        return
    ff = os.path.join(FFMPEG_DIR, 'ffmpeg')
    if not os.path.exists(ff):
        ff = 'ffmpeg'
    vf = ('scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,'
          'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv')
    cmd = [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(TL.FPS),
           '-i', '-', '-vf', vf, '-c:v', 'libx264', '-preset', 'slow', '-crf', str(args.crf), '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', args.out]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    times = []
    tstart = time.time()
    redo = 0
    for n, fi in enumerate(frames):
        t = time.time()
        data = R.render_frame(fi)
        dt = time.time() - t
        med = float(np.median(times[-60:])) if len(times) >= 5 else 1e9
        t0 = fi / TL.FPS
        expect_dark = (t0 < 0.3) or (t0 > TL.DUR - 0.4)
        mean = float(np.frombuffer(data, dtype=np.uint8)[::97].mean())
        # guard against GPU hiccups (stalled / dropped frames): re-render until two renders agree
        if n == 0 or dt > max(3.0 * med, med + 1.5) or (mean < 1.0 and not expect_dark):
            for _ in range(4):
                d2 = R.render_frame(fi)
                redo += 1
                same = (d2 == data)
                data = d2
                if same:
                    break
            print('  frame %d re-rendered (dt=%.2fs, median=%.2fs, mean=%.1f)' % (fi, dt, med if med < 1e8 else -1, mean), flush=True)
        else:
            times.append(dt)
        pipe.stdin.write(data)
        if n % 30 == 0:
            el = time.time() - tstart
            print('frame %d (%d/%d)  %.2fs/frame  elapsed %.0fs  eta %.0fs' % (fi, n, len(frames), dt, el, el / (n + 1) * (len(frames) - n - 1)), flush=True)
    pipe.stdin.close()
    rc = pipe.wait()
    print('done: %d frames, %d redo, %.0fs, ffmpeg rc=%d' % (len(frames), redo, time.time() - tstart, rc), flush=True)
    sys.exit(rc)


if __name__ == '__main__':
    main()
