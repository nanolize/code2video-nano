"""ModernGL renderer: accumulation-buffer rendering (thin-lens depth of field, motion blur,
area-light soft shadows, anti-aliasing all share the same samples), filmic post."""
import os
import sys
import time
import argparse
import subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *
import sim
import geom
import shaders as S
from camera import camera, dial_alpha, fade

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
# motion blur: every accumulation sample gets its own exact pose (no interpolation between
# time slices - during the time-lapse the balance makes many swings within one shutter)
SHUTTER = 0.5 / FPS         # 180 degree shutter


def look_at(eye, fwd, up):
    f = fwd / np.linalg.norm(fwd)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = r, u, -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M, r, u


def frustum(l, r, b, t, n, f):
    M = np.zeros((4, 4))
    M[0, 0] = 2 * n / (r - l)
    M[0, 2] = (r + l) / (r - l)
    M[1, 1] = 2 * n / (t - b)
    M[1, 2] = (t + b) / (t - b)
    M[2, 2] = -(f + n) / (f - n)
    M[2, 3] = -2 * f * n / (f - n)
    M[3, 2] = -1
    return M


def halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b
        r += f * (i % b)
        i //= b
    return r


class Scene:
    """Geometry + per-frame object transforms."""

    def __init__(self):
        self.V, self.I, self.objs, self.meta = geom.build_scene()
        self.nobj = len(self.objs)
        m = self.meta
        self.sf = sim.s_final()
        self.n0 = geom.ms_ntot0()
        # click: ride radius of the pawl tip over the ratchet teeth (one pitch, periodic)
        from shapely.geometry import Polygon, LineString
        pol_r = Polygon(m['ratchet_outline']).buffer(0)
        pitch = TAU / N_RATCHET
        aa = np.linspace(0, pitch, 241)
        rr = np.zeros_like(aa)
        for i, a in enumerate(aa):
            ln = LineString([(0, 0), (4 * np.cos(a), 4 * np.sin(a))])
            inter = ln.intersection(pol_r)
            rr[i] = max(np.hypot(*c) for g in (inter.geoms if hasattr(inter, 'geoms') else [inter]) for c in g.coords)
        w = 6
        ride = np.array([rr[np.arange(i - w, i + w + 1) % 240].max() for i in range(240)]) + 0.012
        self.ride = np.concatenate([ride, ride[:1]])
        self.ride_a = aa
        self.pitch_r = pitch
        # tip rests in a tooth gap when wind = 0
        ph = m['ph_ratchet']
        k = np.round((m['click_tip_ang'] - ph) / pitch - 0.5)
        self.click_ang = ph + (k + 0.5) * pitch
        self.piv = m['click_piv']
        self.Lc = m['click_L']
        self.dp = np.linalg.norm(self.piv - B)
        self.a_pb = np.arctan2(*(B - self.piv)[::-1])
        tip0 = B + (self.ride.min()) * np.array([np.cos(self.click_ang), np.sin(self.click_ang)])
        # re-seat the pivot so the pawl reaches the tip position
        d = self.piv - tip0
        self.piv = tip0 + self.Lc * d / np.linalg.norm(d)
        self.dp = np.linalg.norm(self.piv - B)
        self.a_pb = np.arctan2(*(B - self.piv)[::-1])
        a_t = np.arctan2(*(tip0 - self.piv)[::-1])
        self.click_sign = np.sign(np.sin(a_t - self.a_pb))
        self.ms_key = None

    def click_angle(self, wind):
        a = (self.click_ang + wind) % self.pitch_r            # ratchet turns CW by wind
        rho = np.interp(a, self.ride_a, self.ride)
        eta = np.arccos(np.clip((self.dp ** 2 + self.Lc ** 2 - rho ** 2) / (2 * self.dp * self.Lc), -1, 1))
        return self.a_pb + self.click_sign * eta

    def matrices(self, times):
        K = len(times)
        st = sim.state(times)
        M = np.zeros((self.nobj, K, 4, 4), np.float32)
        M[:, :, 0, 0] = M[:, :, 1, 1] = M[:, :, 2, 2] = 1
        M[:, :, 3, 0] = 1

        def rz(name, c, ang, parent=None):
            ca, sa = np.cos(ang), np.sin(ang)
            R = np.zeros((K, 3, 4))
            R[:, 0, 0], R[:, 0, 1], R[:, 1, 0], R[:, 1, 1], R[:, 2, 2] = ca, -sa, sa, ca, 1
            R[:, 0, 3], R[:, 1, 3] = c[0], c[1]
            if parent is not None:
                A = np.zeros((K, 4, 4))
                A[:, :3] = parent
                A[:, 3, 3] = 1
                Bm = np.zeros((K, 4, 4))
                Bm[:, :3] = R
                Bm[:, 3, 3] = 1
                R = (A @ Bm)[:, :3]
            M[self.objs[name], :, :3, :] = R
            return R

        w = st['wind']
        rz('barrel', B, st['barrel'])
        rz('ratchet', B, -w)
        rz('crown', CR, w * N_RATCHET / N_CROWN)
        rz('click', self.piv, self.click_angle(w))
        rz('center', C, st['center'])
        rz('third', T, st['third'])
        gam = self.meta['gam0'] + st['cage']
        cage = rz('cage', Q, gam)
        M[self.objs['cage'], :, 3, 1] = st['theta']
        e_loc = (0.0, -D_QE)
        rz('esc', e_loc, OMEGA0 - st['s'], cage)
        rz('epin', e_loc, self.meta['ph_ep_cage'] - st['ds'], cage)
        rz('fork', (0.0, -DF), -st['phi'], cage)
        rz('bal', (0.0, 0.0), st['theta'], cage)
        rz('second', C, np.pi / 2 - st['ds'] / 10.0)
        rz('minute', C, np.pi / 2 - TAU * 9 / 60 - st['ds'] / 600.0)
        rz('hour', C, np.pi / 2 - TAU * (10 + 9 / 60.0) / 12 - st['ds'] / 7200.0)
        # winding stem: rotation about x
        sc = self.meta['stem_c']
        a = w * 3.0
        o = self.objs['stem']
        M[o, :, 1, 1], M[o, :, 1, 2], M[o, :, 2, 1], M[o, :, 2, 2] = np.cos(a), -np.sin(a), np.sin(a), np.cos(a)
        M[o, :, 0, 3], M[o, :, 1, 3], M[o, :, 2, 3] = sc[0], sc[1], sc[2]
        al = dial_alpha(times)
        for nm in ('dial', 'hour', 'minute', 'second'):
            M[self.objs[nm], :, 3, 0] = al
        return M, st, gam

    def mainspring(self, t):
        w = float(sim.wind_angle(t))
        st = sim.state(np.array([t]))
        key = round(w, 5)
        if key == self.ms_key:
            return None
        self.ms_key = key
        ntot = self.n0 + w / TAU - float(st['barrel'][0]) / TAU
        V, I, n1 = geom.mainspring_mesh(ntot, 0.7 - w, B)
        return V, I


class Renderer:
    def __init__(self, W, H, ns, shadow_res=2048):
        import moderngl
        self.mgl = moderngl
        self.W, self.H, self.ns = W, H, ns
        ctx = self.ctx = moderngl.create_standalone_context(backend='egl')
        sc = self.sc = Scene()
        fmt = '3f 3f 1f 3f 2f 4f 1f'
        names = ['in_pos', 'in_nrm', 'in_obj', 'in_f0', 'in_rough', 'in_fin', 'in_flag']
        self.p_main = ctx.program(vertex_shader=S.VS, fragment_shader=S.FS)
        self.p_depth = ctx.program(vertex_shader=S.VS, fragment_shader=S.FS_DEPTH)
        self.p_cz = ctx.program(vertex_shader=S.VS, fragment_shader=S.FS_CZ)
        self.vbo = ctx.buffer(sc.V.tobytes())
        self.ibo = ctx.buffer(sc.I.tobytes())
        Vm, Im = sc.mainspring(0.0)
        self.vbo_ms = ctx.buffer(Vm.tobytes(), dynamic=True)
        self.ibo_ms = ctx.buffer(Im.tobytes())
        self.vaos = {}
        for nm, prog in (('main', self.p_main), ('depth', self.p_depth), ('cz', self.p_cz)):
            self.vaos[nm] = [ctx.vertex_array(prog, [(self.vbo, fmt, *names)], index_buffer=self.ibo, index_element_size=4, skip_errors=True),
                             ctx.vertex_array(prog, [(self.vbo_ms, fmt, *names)], index_buffer=self.ibo_ms, index_element_size=4, skip_errors=True)]
        quad = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4').tobytes())

        def qprog(fs):
            p = ctx.program(vertex_shader=S.VS_QUAD, fragment_shader=fs)
            return p, ctx.vertex_array(p, [(quad, '2f', 'in_p')])
        self.p_bg, self.v_bg = qprog(S.FS_BG)
        self.p_down, self.v_down = qprog(S.FS_DOWN)
        self.p_blur, self.v_blur = qprog(S.FS_BLUR)
        self.p_post, self.v_post = qprog(S.FS_POST)
        self.p_dof, self.v_dof = qprog(S.FS_DOF)
        # targets
        self.t_acc = ctx.texture((W, H), 4, dtype='f4')
        self.t_acc.filter = (moderngl.LINEAR, moderngl.LINEAR)
        rb = ctx.depth_renderbuffer((W, H))
        self.f_acc = ctx.framebuffer([self.t_acc], rb)
        self.f_acc.depth_mask = False          # shading never writes depth
        self.f_pre = ctx.framebuffer(depth_attachment=rb)   # depth prepass target (same depth buffer)
        self.t_cz = ctx.texture((W, H), 1, dtype='f4')      # view depth through the lens centre
        self.t_cz.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.f_cz = ctx.framebuffer([self.t_cz], rb)
        self.t_dof = ctx.texture((W, H), 4, dtype='f4')     # accumulation after bokeh gap filling
        self.t_dof.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.t_dof.repeat_x = self.t_dof.repeat_y = False
        self.t_acc.repeat_x = self.t_acc.repeat_y = False
        self.f_dof = ctx.framebuffer([self.t_dof])
        self.SR = shadow_res
        self.t_sh, self.f_sh = [], []
        for k in range(3):
            t = ctx.depth_texture((shadow_res, shadow_res))
            t.compare_func = '<='
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
            self.t_sh.append(t)
            self.f_sh.append(ctx.framebuffer(depth_attachment=t))
        self.bl = []
        for lv in range(1, 5):
            w, h = max(W >> lv, 1), max(H >> lv, 1)
            ta, tb = ctx.texture((w, h), 4, dtype='f2'), ctx.texture((w, h), 4, dtype='f2')
            for t in (ta, tb):
                t.filter = (moderngl.LINEAR, moderngl.LINEAR)
                t.repeat_x = t.repeat_y = False
            self.bl.append((ta, ctx.framebuffer([ta]), tb, ctx.framebuffer([tb]), w, h))
        self.t_out = ctx.texture((W, H), 3)
        self.f_out = ctx.framebuffer([self.t_out])
        self.t_xf = ctx.texture((4 * ns, sc.nobj), 4, dtype='f4')
        self.t_xf.filter = (moderngl.NEAREST, moderngl.NEAREST)
        dt = geom.dial_texture(4096)
        self.t_dial = ctx.texture((4096, 4096), 1, dt.tobytes())
        self.t_dial.build_mipmaps()
        self.t_dial.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.t_dial.anisotropy = 8.0
        # softboxes: (azimuth, elevation, distance, half w, half h, colour)
        self.lights = []
        for (az, el, dist, hw, hh, col) in ((118, 56, 110, 26, 26, np.array([1.0, 0.92, 0.80]) * 13.0),
                                             (-75, 76, 120, 75, 55, np.array([0.78, 0.87, 1.0]) * 2.3),
                                             (-18, 25, 105, 11, 42, np.array([0.50, 0.72, 1.0]) * 13.0)):
            d = np.array([np.cos(rad(el)) * np.cos(rad(az)), np.cos(rad(el)) * np.sin(rad(az)), np.sin(rad(el))])
            p = np.array([0, -1.0, 3.0]) + dist * d
            n = -d
            u = np.cross([0, 0, 1.0], n)
            u /= np.linalg.norm(u)
            v = np.cross(n, u)
            self.lights.append(dict(p=p, n=n, u=u * hw, v=v * hh, c=col))
        rng = np.random.default_rng(7)
        self.perm = rng.permutation(ns)
        self.perm2 = rng.permutation(ns)
        self.perm3 = rng.permutation(ns)
        hs = geom.HS
        self.p_main['u_hs'].value = self.p_depth['u_hs'].value = self.p_cz['u_hs'].value = (hs['r0'], hs['r1'], TAU * hs['turns'], hs['a_stud'])
        for p in (self.p_main, self.p_depth, self.p_cz):
            p['u_xf'].value = 0
            p['u_K'].value = ns
        for k in range(3):
            self.p_main['s%d' % k].value = 1 + k
        self.p_main['u_dial'].value = 4
        self.p_main['u_amb'].value = 1.0
        self.p_bg['u_bg'].value = (0.010, 0.011, 0.014)

    def setm(self, prog, name, M):
        prog[name].write(np.asarray(M, 'f4').T.tobytes())

    def render(self, frame, t=None):
        ctx, mgl, sc = self.ctx, self.mgl, self.sc
        W, H, ns = self.W, self.H, self.ns
        if t is None:
            t = frame / FPS
        times = t + np.linspace(0, SHUTTER, ns)
        M, st, gam = sc.matrices(times)
        self.t_xf.write(M.reshape(sc.nobj, 4 * ns, 4).tobytes())
        ms = sc.mainspring(t)
        if ms is not None:
            self.vbo_ms.write(ms[0].tobytes())
        cam0 = camera(times[0])
        cam1 = camera(times[-1])
        self.t_xf.use(0)
        for k in range(3):
            self.t_sh[k].use(1 + k)
        self.t_dial.use(4)
        pm, pd = self.p_main, self.p_depth
        for k, L in enumerate(self.lights):
            for nm in 'puvnc':
                pm['l%d%s' % (k, nm)].value = tuple(L[nm])
        pm['p0p'].value = tuple(self.lights[0]['p'])
        pm['p0c'].value = tuple(self.lights[0]['c'] * 0.020)
        pm['p1p'].value = tuple(self.lights[2]['p'])
        pm['p1c'].value = tuple(self.lights[2]['c'] * 0.016)
        pm['u_pseed'].value = frame
        f_acc, f_pre = self.f_acc, self.f_pre
        ctx.disable(mgl.BLEND)
        f_acc.clear(0, 0, 0, 0)
        ctx.enable(mgl.DEPTH_TEST)
        ctx.disable(mgl.CULL_FACE)
        aspect = W / H
        for i in range(ns):
            ft = self.perm[i] / (ns - 1.0)             # -> pose slice perm[i]
            c = {k: cam0[k] * (1 - ft) + cam1[k] * ft for k in ('eye', 'target', 'up')}
            fov, ap = cam0['fov'], cam0['ap']
            fwd = c['target'] - c['eye']
            F = np.linalg.norm(fwd)
            # lens sample (Vogel disc), sub-pixel jitter
            rl = ap * np.sqrt((i + 0.5) / ns)
            pl = i * 2.399963229728653
            ox, oy = rl * np.cos(pl), rl * np.sin(pl)
            jx, jy = halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5
            Vw, r, u = look_at(c['eye'], fwd, c['up'])
            eye = c['eye'] + ox * r + oy * u
            Vw[:3, 3] = -Vw[:3, :3] @ eye
            n, f = max(0.4, F * 0.08), 600.0
            top = n * np.tan(rad(fov) / 2)
            right = top * aspect
            sx = -ox * n / F + jx * 2 * right / W
            sy = -oy * n / F + jy * 2 * top / H
            VP = frustum(-right + sx, right + sx, -top + sy, top + sy, n, f) @ Vw
            # shadow maps from one random point on each softbox
            hwid = F * np.tan(rad(fov) / 2) * aspect
            Rs = float(np.clip(1.5 * hwid + 2.5, 5.0, 21.0))
            pd['u_time'].value = ft
            pd['u_seed'].value = i + 1
            ctx.depth_func = '<'
            for k, L in enumerate(self.lights):
                j = (self.perm2[i] + 17 * k) % ns
                a, b = (j * 0.7548776662 + 0.31 * k) % 1.0, (j * 0.5698402910 + 0.17 * k) % 1.0
                lp = L['p'] + L['u'] * (2 * a - 1) * 0.92 + L['v'] * (2 * b - 1) * 0.92
                ld = c['target'] - lp
                dl = np.linalg.norm(ld)
                Lv, _, _ = look_at(lp, ld, np.array([0, 0, 1.0]))
                tn = (dl - 40.0) * Rs / dl
                LVP = frustum(-tn, tn, -tn, tn, dl - 40.0, dl + 40.0) @ Lv
                self.f_sh[k].use()
                self.f_sh[k].clear(depth=1.0)
                self.setm(pd, 'u_vp', LVP)
                for vao in self.vaos['depth']:
                    vao.render()
                self.setm(pm, 'l%dm' % k, LVP)
            # depth prepass
            f_pre.use()
            ctx.disable(mgl.BLEND)
            f_pre.clear(depth=1.0)
            self.setm(pd, 'u_vp', VP)
            for vao in self.vaos['depth']:
                vao.render()
            # shading, accumulated additively
            f_acc.use()
            ctx.depth_func = '<='
            ctx.enable(mgl.BLEND)
            ctx.blend_func = (mgl.ONE, mgl.ONE)
            self.setm(pm, 'u_vp', VP)
            pm['u_time'].value = ft
            pm['u_seed'].value = i + 1
            pm['u_si'].value = int(self.perm3[i])
            pm['u_eye'].value = tuple(eye)
            for vao in self.vaos['main']:
                vao.render()
            self.v_bg.render()
            if (i & 31) == 31:
                ctx.finish()
        # ---- depth through the lens centre at mid-shutter -> circle of confusion ----
        cm = {k: 0.5 * (cam0[k] + cam1[k]) for k in ('eye', 'target', 'up')}
        fwd = cm['target'] - cm['eye']
        F = np.linalg.norm(fwd)
        Vw, r, u = look_at(cm['eye'], fwd, cm['up'])
        n, f = max(0.4, F * 0.08), 600.0
        top = n * np.tan(rad(cam0['fov']) / 2)
        VP = frustum(-top * aspect, top * aspect, -top, top, n, f) @ Vw
        pz = self.p_cz
        self.f_cz.use()
        ctx.disable(mgl.BLEND)
        ctx.depth_func = '<'
        self.f_cz.clear(1e4, 0.0, 0.0, 1.0, depth=1.0)
        self.setm(pz, 'u_vp', VP)
        pz['u_time'].value = (ns // 2) / (ns - 1.0)
        pz['u_eye'].value = tuple(cm['eye'])
        pz['u_fwd'].value = tuple(fwd / F)
        for vao in self.vaos['cz']:
            vao.render()
        # ---- post ----
        ctx.disable(mgl.DEPTH_TEST)
        self.f_dof.use()
        self.t_acc.use(0)
        self.t_cz.use(1)
        self.p_dof['u_acc'].value = 0
        self.p_dof['u_cz'].value = 1
        pxs = (H / 2) / (F * np.tan(rad(cam0['fov']) / 2))
        self.p_dof['u_lens'].value = (float(cam0['ap'] * pxs), float(F), 0.22, 16.0 * H / 1080.0)
        self.v_dof.render()
        for k in range(3):
            self.t_sh[k].use(1 + k)
        src, sw, sh_ = self.t_dof, W, H
        for lv, (ta, fa, tb, fb, w, h) in enumerate(self.bl):
            fa.use()
            src.use(0)
            self.p_down['u_tex'].value = 0
            self.p_down['u_px'].value = (0.5 / sw, 0.5 / sh_)
            self.p_down['u_scale'].value = (1.0 / ns) if lv == 0 else 1.0
            self.p_down['u_clamp'].value = 24.0 if lv == 0 else 0.0
            self.v_down.render()
            for it in range(2):
                fb.use()
                ta.use(0)
                self.p_blur['u_tex'].value = 0
                self.p_blur['u_dir'].value = (1.0 / w, 0.0)
                self.v_blur.render()
                fa.use()
                tb.use(0)
                self.p_blur['u_dir'].value = (0.0, 1.0 / h)
                self.v_blur.render()
            src, sw, sh_ = ta, w, h
        self.f_out.use()
        self.t_dof.use(0)
        for lv in range(4):
            self.bl[lv][0].use(1 + lv)
            self.p_post['u_b%d' % (lv + 1)].value = 1 + lv
        pp = self.p_post
        pp['u_acc'].value = 0
        pp['u_scale'].value = 1.0 / ns
        pp['u_expo'].value = float(cam0['expo'])
        pp['u_fade'].value = float(fade(t))
        pp['u_bloom'].value = 0.11
        pp['u_frame'].value = frame
        self.v_post.render()
        ctx.finish()
        raw = self.f_out.read(components=3, alignment=1)
        return np.frombuffer(raw, np.uint8).reshape(H, W, 3)[::-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--ns', type=int, default=128)
    ap.add_argument('--times', type=str, default='')
    ap.add_argument('--frames', type=str, default='')
    ap.add_argument('--outdir', type=str, default=os.path.join(ROOT, 'build', 'prev'))
    ap.add_argument('--out', type=str, default=os.path.join(ROOT, 'build', 'video.mp4'))
    ap.add_argument('--crf', type=int, default=15)
    ap.add_argument('--sheet', type=str, default='')
    ap.add_argument('--dbg', type=int, default=0)
    a = ap.parse_args()
    W, H = int(1920 * a.scale) // 2 * 2, int(1080 * a.scale) // 2 * 2
    R = Renderer(W, H, a.ns)
    R.p_main['u_dbg'].value = a.dbg
    if a.times:
        from PIL import Image
        os.makedirs(a.outdir, exist_ok=True)
        ims = []
        for ts in a.times.split(','):
            t = float(ts)
            t0 = time.time()
            img = R.render(int(round(t * FPS)), t)
            print('t=%.2f  %.2fs  mean %.1f' % (t, time.time() - t0, img.mean()), flush=True)
            Image.fromarray(img).save(os.path.join(a.outdir, 't%06.2f.png' % t))
            ims.append((t, img))
        if a.sheet:
            n = len(ims)
            cols = 3 if n > 4 else 2
            rows = (n + cols - 1) // cols
            tw, th = 640, 360
            sheet = Image.new('RGB', (cols * tw, rows * th))
            for k, (t, img) in enumerate(ims):
                sheet.paste(Image.fromarray(img).resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
            sheet.save(a.sheet)
        return
    f0, f1 = 0, NFRAMES
    if a.frames:
        f0, f1 = [int(x) for x in a.frames.split(':')]
    cmd = [FFMPEG, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
           '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,'
                  'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-g', '60', '-bf', '2', '-movflags', '+faststart', a.out]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tlast, durs = time.time(), []
    prev = None
    for fr in range(f0, f1):
        img = R.render(fr)
        dt = time.time() - tlast
        # guard against GPU hiccups: a stalled or black frame is rendered again
        med = np.median(durs[-30:]) if len(durs) >= 5 else None
        redo = 0
        while redo < 3 and ((med is not None and dt > max(3.0 * med, med + 2.0)) or
                            (prev is not None and prev.mean() > 6 and img.mean() < 0.25 * prev.mean() and fade(fr / FPS) > 0.9)):
            print('frame %d suspicious (%.2fs, mean %.1f) -> redo' % (fr, dt, img.mean()), flush=True)
            t1 = time.time()
            img2 = R.render(fr)
            dt = time.time() - t1
            img = img2
            redo += 1
        durs.append(dt)
        prev = img
        pipe.stdin.write(img.tobytes())
        tlast = time.time()
        if fr % 20 == 0:
            print('frame %d/%d  %.2fs/frame  mean %.1f' % (fr, f1, dt, img.mean()), flush=True)
    pipe.stdin.close()
    rc = pipe.wait()
    print('ffmpeg exit', rc, flush=True)
    sys.exit(rc)


if __name__ == '__main__':
    main()
