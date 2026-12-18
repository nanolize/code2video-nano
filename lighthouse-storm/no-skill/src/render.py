"""Lighthouse in a storm: ModernGL (EGL) renderer.
Usage:
  render.py --stills 3.0,15.3 --outdir work/prev [--ss 1.5] [--sub 1]
  render.py --shot 2 --out work/shot_2.mp4 --ffmpeg /path/ffmpeg [--ss 2] [--sub 2]
"""
import os, sys, time, argparse, subprocess
DBG_SKIP = os.environ.get('DBG_SKIP', '').split(',')
import numpy as np
import moderngl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL
import ocean as OC
import scene as SC
import shaders as SH

W, H = 1920, 1080
NEAR, FAR = 0.5, 400000.0
NR, NA = 2048, 1536
R0, LNQ = 2.5, 0.004
EXPO_BASE = 7.0
BEAM_I = 21.0
LAMP_GLOW = 1.0
N_RAIN_NEAR, N_RAIN_FAR = 110000, 280000
N_DROPS, N_MIST = 90000, 9000
RAIN_VEL = TL.WIND_DIR * 12.5 + np.array([0.0, -9.5, 0.0])
WIND_VEL = TL.WIND_DIR * 21.0


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class Renderer:
    def __init__(self, ss=2.0, sub=1, work='work'):
        self.ss, self.sub = ss, sub
        self.IW, self.IH = int(round(W * ss)), int(round(H * ss))
        self.ctx = ctx = moderngl.create_standalone_context(backend='egl', require=430)
        self.pre = SC.prepass(os.path.join(work, 'events.json'), log=log)
        self.bob = np.array(self.pre['bob'])
        self.events = self.pre['events']
        self.oc = OC.Ocean()
        self._build_programs()
        self._build_textures()
        self._build_geometry()
        self.last_t = None

    # ------------------------------------------------------------ setup
    def _prog(self, vs, fs):
        return self.ctx.program(vertex_shader=vs.lstrip(), fragment_shader=fs.lstrip())

    def _build_programs(self):
        fsv = SH.FS_VERT
        self.p_sky = self._prog(fsv, SH.SKY_FRAG)
        self.p_blit = self._prog(fsv, SH.BLIT_FRAG)
        self.p_skyblit = self._prog(fsv, SH.SKYBLIT_FRAG)
        self.p_ocean = self._prog(SH.OCEAN_VERT, SH.OCEAN_FRAG)
        self.p_ter = self._prog(SH.TERRAIN_VERT, SH.TERRAIN_FRAG)
        self.p_lh = self._prog(SH.LH_VERT, SH.LH_FRAG)
        self.p_comp = self._prog(fsv, SH.COMP_FRAG)
        self.p_bolt = self._prog(SH.BOLT_VERT, SH.BOLT_FRAG)
        self.p_rain = self._prog(SH.RAIN_VERT, SH.RAIN_FRAG)
        self.p_spray = self._prog(SH.SPRAY_VERT, SH.SPRAY_FRAG)
        self.p_down = self._prog(fsv, SH.DOWN_FRAG)
        self.p_bd = self._prog(fsv, SH.BLOOM_DOWN)
        self.p_bu = self._prog(fsv, SH.BLOOM_UP)
        self.p_final = self._prog(fsv, SH.FINAL_FRAG)
        self.scene_progs = [self.p_sky, self.p_ocean, self.p_ter, self.p_lh, self.p_comp, self.p_bolt, self.p_rain, self.p_spray]

    def _tex(self, size, comps, dtype, data=None, mip=False, repeat=True, aniso=1.0):
        t = self.ctx.texture(size, comps, data, dtype=dtype)
        t.repeat_x = repeat; t.repeat_y = repeat
        if mip:
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        else:
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        t.anisotropy = aniso
        return t

    def _build_textures(self):
        ctx = self.ctx
        n3 = SC.bake_noise3()
        self.t_noise3 = ctx.texture3d((128, 128, 128), 4, n3.tobytes(), dtype='f1')
        self.t_noise3.repeat_x = self.t_noise3.repeat_y = self.t_noise3.repeat_z = True
        self.t_noise3.build_mipmaps()
        self.t_noise3.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        ft = SC.bake_foam_tex()
        self.t_foamtex = self._tex((1024, 1024), 4, 'f1', ft.tobytes(), mip=True, aniso=8.0)
        self.ter_h, self.base_y = SC.bake_terrain()
        self.t_ter = self._tex((SC.TER_N, SC.TER_N), 1, 'f4', self.ter_h.tobytes(), repeat=False)
        n = OC.N
        self.t_A = [self._tex((n, n), 4, 'f4', mip=True, aniso=8.0) for _ in range(3)]
        self.t_B = [self._tex((n, n), 4, 'f4', mip=True, aniso=8.0) for _ in range(3)]
        self.t_foam0 = self._tex((n, n), 1, 'f4', mip=True, aniso=8.0)
        # render targets
        self.t_env = self._tex((1024, 256), 4, 'f2', mip=True); self.t_env.repeat_y = False
        self.f_env = ctx.framebuffer([self.t_env])
        self.t_sky = self._tex((self.IW // 2, self.IH // 2), 4, 'f2', repeat=False)
        self.f_sky = ctx.framebuffer([self.t_sky])
        self.t_scene = self._tex((self.IW, self.IH), 4, 'f2', repeat=False)
        self.t_scene.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.f_scene = ctx.framebuffer([self.t_scene], ctx.depth_renderbuffer((self.IW, self.IH)))
        self.t_comp = self._tex((self.IW, self.IH), 4, 'f2', repeat=False)
        self.f_comp = ctx.framebuffer([self.t_comp])
        self.t_acc = self._tex((W, H), 4, 'f4', repeat=False)
        self.f_acc = ctx.framebuffer([self.t_acc])
        self.t_bloom = []; self.f_bloom = []
        w, h = W // 2, H // 2
        for i in range(7):
            t = self._tex((max(w, 1), max(h, 1)), 4, 'f2', repeat=False)
            self.t_bloom.append(t); self.f_bloom.append(ctx.framebuffer([t]))
            w //= 2; h //= 2
        self.t_bup = []; self.f_bup = []
        for i in range(6):
            t = self._tex(self.t_bloom[i].size, 4, 'f2', repeat=False)
            self.t_bup.append(t); self.f_bup.append(ctx.framebuffer([t]))
        self.t_final = ctx.texture((W, H), 4, dtype='f1')
        self.f_final = ctx.framebuffer([self.t_final])
        # fixed texture units
        self.units = dict(uEnv=0, uNoise3=1, uA0=2, uA1=3, uA2=4, uB0=5, uB1=6, uB2=7, uFoam0=8, uFoamTex=9,
                          uTerrain=10, uScene=11, uSky=12)
        self.t_env.use(0); self.t_noise3.use(1)
        for i in range(3):
            self.t_A[i].use(2 + i); self.t_B[i].use(5 + i)
        self.t_foam0.use(8); self.t_foamtex.use(9); self.t_ter.use(10); self.t_scene.use(11); self.t_sky.use(12)

    def _build_geometry(self):
        ctx = self.ctx
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
        self.quad = quad
        self.v_fs = {}
        for name in ('p_sky', 'p_blit', 'p_skyblit', 'p_comp', 'p_down', 'p_bd', 'p_bu', 'p_final'):
            self.v_fs[name] = ctx.vertex_array(getattr(self, name), [(quad, '2f', 'in_pos')])
        # ocean polar grid
        u = np.linspace(0, 1, NR, dtype='f4'); v = np.linspace(0, 1, NA, dtype='f4')
        U, V = np.meshgrid(u, v, indexing='ij')
        verts = np.stack([U, V], -1).reshape(-1, 2).astype('f4')
        i = np.arange(NR - 1, dtype=np.uint32)[:, None]; j = np.arange(NA - 1, dtype=np.uint32)[None, :]
        a = (i * NA + j).ravel(); b = a + 1; c = a + NA; d = c + 1
        idx = np.stack([a, c, b, b, c, d], -1).astype(np.uint32)
        self.v_ocean = ctx.vertex_array(self.p_ocean, [(ctx.buffer(verts.tobytes()), '2f', 'in_uv')],
                                        index_buffer=ctx.buffer(idx.tobytes()), index_element_size=4)
        # terrain
        tv, ti = SC.terrain_mesh(self.ter_h)
        self.v_ter = ctx.vertex_array(self.p_ter, [(ctx.buffer(tv.tobytes()), '3f 3f', 'in_pos', 'in_nrm')],
                                      index_buffer=ctx.buffer(ti.tobytes()), index_element_size=4)
        lv, li, y0 = SC.lighthouse_mesh(self.base_y)
        self.v_lh = ctx.vertex_array(self.p_lh, [(ctx.buffer(lv.tobytes()), '3f 3f 2f', 'in_pos', 'in_nrm', 'in_mat')],
                                     index_buffer=ctx.buffer(li.tobytes()), index_element_size=4)
        self.lamp_pos = np.array([TL.LH_XZ[0], y0 + TL.LAMP_H, TL.LH_XZ[1]])
        # particle quads
        rq = ctx.buffer(np.array([-1, 0, 1, 0, -1, 1, 1, 1], 'f4').tobytes())
        sq = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
        rng = np.random.default_rng(99)
        seeds = rng.random((max(N_RAIN_NEAR, N_RAIN_FAR), 4)).astype('f4')
        self.v_rain = ctx.vertex_array(self.p_rain, [(rq, '2f', 'in_c'), (ctx.buffer(seeds.tobytes()), '4f/i', 'in_seed')])
        s = rng.random((N_DROPS + N_MIST, 8)).astype('f4')
        sb = ctx.buffer(s.tobytes())
        self.v_spray = ctx.vertex_array(self.p_spray, [(sq, '2f', 'in_c'), (sb, '4f 4f/i', 'in_s1', 'in_s2')])
        self.v_bolts = {}
        for k, ev in enumerate(TL.LIGHTNING):
            if ev['bolt']:
                arr = SC.make_bolt(ev)
                vb = ctx.buffer(arr.tobytes())
                self.v_bolts[k] = (ctx.vertex_array(self.p_bolt, [(rq, '2f', 'in_c'), (vb, '3f 3f 1f/i', 'in_p0', 'in_p1', 'in_b')]), len(arr))

    # ------------------------------------------------------------ helpers
    def setu(self, p, **kw):
        for k, v in kw.items():
            u = p.get(k, None)
            if u is None:
                continue
            if isinstance(v, np.ndarray):
                u.write(np.ascontiguousarray(v, dtype='f4').tobytes())
            else:
                u.value = v

    def camera(self, t, fields, amp):
        pos, tgt, fov, bobf = TL.camera_nominal(t)
        x = np.clip(t * TL.FPS, 0, TL.NFRAMES - 1.001); i0 = int(x); fr = x - i0
        # the bob track belongs to one shot: never interpolate into the next shot's first frame
        last = min(int(round(s1 * TL.FPS)) - 1 for s0, s1 in TL.SHOTS if int(round(s1 * TL.FPS)) - 1 >= i0)
        bob = self.bob[i0] * (1 - fr) + self.bob[min(i0 + 1, last)] * fr
        pos = pos.copy(); pos[1] += bobf * bob
        if bobf > 0:
            hl = self.oc.height_near(fields, amp, pos[0], pos[2])
            pos[1] = max(pos[1], hl + 1.7)
        dx, dy, roll = TL.shake(t)
        up = np.array([0.0, 1.0, 0.0])
        F = tgt - pos; F /= np.linalg.norm(F)
        R = np.cross(F, up); R /= np.linalg.norm(R); U = np.cross(R, F)
        F = F + R * dx + U * dy; F /= np.linalg.norm(F)
        R = np.cross(F, up); R /= np.linalg.norm(R); U = np.cross(R, F)
        c, s = np.cos(roll), np.sin(roll)
        R, U = R * c + U * s, -R * s + U * c
        return pos, F, R, U, fov

    def upload_ocean(self, fields):
        for i in range(3):
            A, B = fields[i]
            self.t_A[i].write(A.tobytes()); self.t_A[i].build_mipmaps()
            self.t_B[i].write(B.tobytes()); self.t_B[i].build_mipmaps()
        self.t_foam0.write(self.oc.foam.tobytes()); self.t_foam0.build_mipmaps()

    def preroll(self, t0, secs=8.0, hz=12.0):
        self.oc.foam[:] = 0
        n = int(secs * hz)
        for i in range(n):
            t = t0 - secs + i / hz
            self.oc.step(t, TL.wave_amp(max(t0, 0.0)), 1.0 / hz)
        self.last_t = t0 - 1.0 / hz

    # ------------------------------------------------------------ one sub-frame into the accumulation buffer
    def render_sub(self, t, jitter_px, weight, fields, m=0, M=1):
        ctx = self.ctx
        amp = TL.wave_amp(t)
        pos, F, R, U, fov = self.camera(t, fields, amp)
        aspect = W / H
        tanY = np.tan(np.radians(fov) / 2); tanX = tanY * aspect
        jx, jy = jitter_px[0] * 2.0 / W, jitter_px[1] * 2.0 / H
        V = np.eye(4); V[0, :3] = R; V[1, :3] = U; V[2, :3] = -F
        P = np.zeros((4, 4))
        P[0, 0] = 1 / tanX; P[1, 1] = 1 / tanY; P[0, 2] = -jx; P[1, 2] = -jy
        P[2, 2] = (FAR + NEAR) / (NEAR - FAR); P[2, 3] = 2 * FAR * NEAR / (NEAR - FAR); P[3, 2] = -1
        VP = P @ V
        storm, dawn = TL.storm(t), TL.dawn(t)
        ang = TL.beam_angle(t); tilt = np.radians(2.0)
        bd1 = np.array([np.sin(ang) * np.cos(tilt), -np.sin(tilt), np.cos(ang) * np.cos(tilt)])
        bd2 = np.array([-np.sin(ang) * np.cos(tilt), -np.sin(tilt), -np.cos(ang) * np.cos(tilt)])
        fl = np.zeros((3, 4), 'f4')
        act = TL.active_flashes(t)
        for k, (I, ev) in enumerate(act):
            fl[k, :3] = ev['pos']; fl[k, 3] = I
        sun_el = np.radians(-6.5 + 7.2 * dawn)
        sun = TL.SUN_AZ_DIR * np.cos(sun_el) + np.array([0, np.sin(sun_el), 0])
        fog = 0.00006 + 0.00034 * storm
        beam_i = BEAM_I * (1.0 - 0.45 * dawn)
        common = dict(uTime=float(t), uCamPos=pos, uVP=VP.T, uCamR=R, uCamU=U, uCamF=F,
                      uTanFov=np.array([tanX, tanY]), uJitter=np.array([jx, jy]),
                      uEnv=0, uNoise3=1, uLampPos=self.lamp_pos, uBeamDir1=bd1, uBeamDir2=bd2,
                      uBeamI=float(beam_i), uLampGlow=float(LAMP_GLOW), uFlash=fl, uDawn=float(dawn), uStorm=float(storm),
                      uSunDir=sun, uMoonDir=TL.MOON_DIR, uFogDens=float(fog), uAspect=float(aspect), uSubJit=float((m * 0.618034) % 1.0))
        for p in self.scene_progs:
            self.setu(p, **common)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND | moderngl.CULL_FACE)
        # --- sky: env map + screen
        cl_off = np.array([-TL.WIND_DIR[0], 0, -TL.WIND_DIR[2]]) * 26.0 * t + np.array([1300.0, 0, 700.0])
        if t >= 49.0:
            cl_off = cl_off + np.array([-TL.WIND_DIR[0], 0, -TL.WIND_DIR[2]]) * 45.0 * (t - 49.0) + np.array([5100.0, 0.0, 2900.0])
        self.setu(self.p_sky, uCloudCov=float(TL.cloud_cov(t)), uEdgeX=float(TL.edge_x(t)), uCloudOff=cl_off, uFlipY=0.0)
        self.f_env.use(); ctx.viewport = (0, 0, 1024, 256)
        self.setu(self.p_sky, uMode=1, uSteps=24)
        self.v_fs['p_sky'].render(moderngl.TRIANGLE_STRIP)
        self.t_env.build_mipmaps()
        self.f_sky.use(); ctx.viewport = (0, 0, self.IW // 2, self.IH // 2)
        self.setu(self.p_sky, uMode=0, uSteps=64)
        self.v_fs['p_sky'].render(moderngl.TRIANGLE_STRIP)
        # --- scene
        self.f_scene.use(); ctx.viewport = (0, 0, self.IW, self.IH)
        self.f_scene.clear(0, 0, 0, 60000.0, depth=1.0)
        self.setu(self.p_skyblit, uTex=12, uAlpha=60000.0, uFlipY=0.0, uTexel=(2.0 / self.IW, 2.0 / self.IH))
        self.v_fs['p_skyblit'].render(moderngl.TRIANGLE_STRIP)
        ctx.enable(moderngl.DEPTH_TEST)
        self.v_ter.render(moderngl.TRIANGLES)
        self.setu(self.p_lh, uLhXZ=np.array(TL.LH_XZ))
        self.v_lh.render(moderngl.TRIANGLES)
        # ocean wedge
        yaw = np.arctan2(F[0], F[2])
        half = 0.0
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                rd = F + sx * tanX * R + sy * tanY * U
                da = (np.arctan2(rd[0], rd[2]) - yaw + np.pi) % (2 * np.pi) - np.pi
                half = max(half, abs(da))
        half = min(half * 1.12 + 0.22, np.pi)
        if F[1] < -0.55:
            half = np.pi
        self.setu(self.p_ocean, uA0=2, uA1=3, uA2=4, uB0=5, uB1=6, uB2=7, uFoam0=8, uFoamTex=9, uTerrain=10,
                  uL=np.array(OC.L), uAmp=amp, uChop=float(OC.CHOP), uYaw=float(yaw), uHalfAz=float(half),
                  uR0=float(R0), uLnQ=float(LNQ), uNR=float(NR), uNA=float(NA),
                  uSlopeVar=np.array([c.slope_var for c in self.oc.c]), uWindDir=TL.WIND_DIR,
                  uTerOrg=float(SC.TER_ORG), uTerSize=float(SC.TER_SIZE))
        self.v_ocean.render(moderngl.TRIANGLES)
        ctx.disable(moderngl.DEPTH_TEST)
        # --- composite (fog, beams, flare)
        clip = VP @ np.append(self.lamp_pos - pos, 1.0)
        lamp_dist = float(np.linalg.norm(self.lamp_pos - pos))
        tc = (pos - self.lamp_pos) / lamp_dist
        align = np.exp(-(1 - np.dot(bd1, tc)) / 0.0016) + np.exp(-(1 - np.dot(bd2, tc)) / 0.0016)
        wide = np.exp(-(1 - np.dot(bd1, tc)) / 0.03) + np.exp(-(1 - np.dot(bd2, tc)) / 0.03)
        fall = 1.0 / (1.0 + lamp_dist / 45.0) ** 1.7
        flare = beam_i * (align * 4.4 + wide * 0.14) * fall * 1.0 + 0.012 * LAMP_GLOW
        rain = TL.rain_amt(t)
        rdir = RAIN_VEL / np.linalg.norm(RAIN_VEL)
        self.f_comp.use()
        if clip[3] > 0:
            luv = np.array([clip[0] / clip[3] * 0.5 + 0.5, clip[1] / clip[3] * 0.5 + 0.5]); ld = lamp_dist
        else:
            luv = np.array([0.5, 0.5]); ld = -1.0
        self.setu(self.p_comp, uScene=11, uSprayDens=float(0.0022 * storm * storm), uRain=float(rain), uFlareI=float(flare), uLampDist=float(ld), uLampUV=luv,
                  uRainDir=rdir, uWindVel=WIND_VEL, uFlipY=0.0)
        self.v_fs['p_comp'].render(moderngl.TRIANGLE_STRIP)
        # --- particles (rgb only; alpha keeps the scene distance)
        self.f_comp.color_mask = (True, True, True, False)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
        along = np.array([-TL.WIND_DIR[2], 0.0, TL.WIND_DIR[0]])
        self.setu(self.p_spray, uScene=11, uTerrain=10, uTerOrg=float(SC.TER_ORG), uTerSize=float(SC.TER_SIZE), uAlong=along, uWave=TL.WIND_DIR, uWind=WIND_VEL, uSoft=2.5, uAlphaK=1.0, uStretch=float(0.5 / TL.FPS / M + 0.004))
        for ev in self.events:
            if ev['t'] - 0.05 <= t <= ev['t'] + 9.5 and 'spray' not in DBG_SKIP:
                imp = TL.IMPACTS[ev['rock']]
                s = ev['strength']
                self.setu(self.p_spray, uOrigin=np.array([imp[0], 0.3, imp[1]]), uT0=float(ev['t']), uStrength=float(s), uWidth=float(imp[2]))
                self.setu(self.p_spray, uKind=1.0)
                self.v_spray.render(moderngl.TRIANGLE_STRIP, instances=int(N_MIST * np.clip(s / 1.3, 0.3, 1.0)), first=0)
                self.setu(self.p_spray, uKind=0.0)
                self.v_spray.render(moderngl.TRIANGLE_STRIP, instances=int(N_DROPS * np.clip(s / 1.3, 0.25, 1.0)))
        ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        if rain > 0.005 and 'rain' not in DBG_SKIP:
            self.setu(self.p_rain, uScene=11, uRainVel=RAIN_VEL, uShutter=float(0.55 / TL.FPS / M), uRainAmt=float(rain), uFocal=float(1.0 / tanY))
            self.setu(self.p_rain, uBox=np.array([34.0, 26.0, 34.0]), uMinW=0.55 * 2.0 / H, uDropR=0.0022, uRainI=0.55 * M ** 0.5)
            self.v_rain.render(moderngl.TRIANGLE_STRIP, instances=N_RAIN_NEAR)
            self.setu(self.p_rain, uBox=np.array([150.0, 90.0, 150.0]), uMinW=0.6 * 2.0 / H, uDropR=0.0045, uRainI=0.30 * M ** 0.5, uTime=float(t) + 13.7)
            self.v_rain.render(moderngl.TRIANGLE_STRIP, instances=N_RAIN_FAR)
        for k, (vao, n) in self.v_bolts.items():
            ev = TL.LIGHTNING[k]
            if ev['t'] - 0.03 <= t <= ev['t'] + 1.2 and 'bolt' not in DBG_SKIP:
                Im = TL.flash_intensity(ev, t) / ev['amp']
                e1 = dict(ev); e1['strokes'] = ev['strokes'][:1]
                Ib = TL.flash_intensity(e1, t) / ev['amp']
                self.setu(self.p_bolt, uScene=11, uPx=2.0 / H, uBoltMain=float(Im), uBoltBranch=float(Ib))
                vao.render(moderngl.TRIANGLE_STRIP, instances=n)
        ctx.disable(moderngl.BLEND)
        self.f_comp.color_mask = (True, True, True, True)
        # --- accumulate into output-resolution buffer
        self.f_acc.use(); ctx.viewport = (0, 0, W, H)
        ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        self.t_comp.use(13)
        self.setu(self.p_down, uTex=13, uTexel=np.array([1.0 / W, 1.0 / H]), uWeight=float(weight), uFlipY=0.0)
        self.v_fs['p_down'].render(moderngl.TRIANGLE_STRIP)
        ctx.disable(moderngl.BLEND)

    # ------------------------------------------------------------ full frame
    def render_gl(self, t, sub_fields):
        ctx = self.ctx
        self.f_acc.use(); self.f_acc.clear(0, 0, 0, 0)
        M = len(sub_fields)
        jit = [(0.0, 0.0)] if M == 1 else [((0.754877666 * (m + 1)) % 1.0 - 0.5, (0.569840291 * (m + 1)) % 1.0 - 0.5) for m in range(M)]
        for m, (ts, fields, foam) in enumerate(sub_fields):
            self.oc.foam = foam
            self.upload_ocean(fields)
            self.render_sub(ts, jit[m], 1.0 / M, fields, m, M)
        ctx.finish()
        # bloom
        ctx.disable(moderngl.BLEND | moderngl.DEPTH_TEST)
        src = self.t_acc
        for i in range(7):
            self.f_bloom[i].use(); ctx.viewport = (0, 0) + self.t_bloom[i].size
            src.use(13)
            self.setu(self.p_bd, uTex=13, uTexel=np.array([1.0 / src.size[0], 1.0 / src.size[1]]), uFirst=1.0 if i == 0 else 0.0, uFlipY=0.0)
            self.v_fs['p_bd'].render(moderngl.TRIANGLE_STRIP)
            src = self.t_bloom[i]
        ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        src = self.t_bloom[6]
        wts = [1.0, 1.0, 1.0, 1.0, 1.1, 1.2]
        for i in range(5, -1, -1):
            self.f_bup[i].use(); ctx.viewport = (0, 0) + self.t_bup[i].size
            ctx.disable(moderngl.BLEND)
            self.setu(self.p_blit, uTex=13, uAlpha=1.0, uFlipY=0.0)
            self.t_bloom[i].use(13)
            self.v_fs['p_blit'].render(moderngl.TRIANGLE_STRIP)
            ctx.enable(moderngl.BLEND)
            src.use(13)
            self.setu(self.p_bu, uTex=13, uTexel=np.array([1.0 / src.size[0], 1.0 / src.size[1]]), uFlipY=0.0)
            self.v_fs['p_bu'].render(moderngl.TRIANGLE_STRIP)
            src = self.t_bup[i]
        ctx.disable(moderngl.BLEND)
        self.f_final.use(); ctx.viewport = (0, 0, W, H)
        self.t_acc.use(13); self.t_bup[0].use(14)
        self.setu(self.p_final, uHdr=13, uBloom=14, uExposure=float(EXPO_BASE * TL.exposure(t)), uFade=float(TL.fade(t)),
                  uBloomK=0.10 / 6.0, uWhite=float(max(0.0, 1.0 - (t - 49.0) / 0.7) ** 2 if t >= 49.0 else TL.smooth(48.68, 48.98, t) ** 2), uSeed=float((t * TL.FPS) % 977.0), uDawn=float(TL.dawn(t)), uFlipY=1.0)
        self.v_fs['p_final'].render(moderngl.TRIANGLE_STRIP)
        ctx.finish()
        return self.f_final.read(components=3, alignment=1)

    def frame(self, t):
        """simulate the ocean for this frame's sub-samples, then render."""
        M = self.sub
        subs = []
        for m in range(M):
            # 180-degree shutter opening at the frame time: no sub-sample ever falls before a cut
            ts = t + (m + 0.5) / M * (0.5 / TL.FPS) if M > 1 else t
            dt = 1.0 / TL.FPS / M if self.last_t is None else max(ts - self.last_t, 1e-3)
            fields = self.oc.step(ts, TL.wave_amp(ts), dt)
            self.last_t = ts
            subs.append((ts, fields, self.oc.foam.copy()))
        return self.render_gl(t, subs), subs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default='')
    ap.add_argument('--outdir', default='work/prev')
    ap.add_argument('--shot', type=int, default=-1)
    ap.add_argument('--out', default='')
    ap.add_argument('--ffmpeg', default='ffmpeg')
    ap.add_argument('--ss', type=float, default=2.0)
    ap.add_argument('--sub', type=int, default=1)
    ap.add_argument('--work', default='work')
    ap.add_argument('--crf', default='15')
    ap.add_argument('--preset', default='medium')
    ap.add_argument('--range', default='')        # optional t0,t1 override (seconds) for test clips
    ap.add_argument('--tag', default='')
    a = ap.parse_args()
    t_start = time.time()
    r = Renderer(ss=a.ss, sub=a.sub, work=a.work)
    log(f'init {time.time() - t_start:.1f}s')
    if a.stills:
        from PIL import Image
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(','):
            t = float(s)
            t0 = time.time()
            r.preroll(max(t, TL.SHOTS[TL.shot_of(t)][0]) if False else t, secs=6.0, hz=10.0)
            data, _ = r.frame(t)
            data2, _ = (data, None)
            img = Image.frombytes('RGB', (W, H), data)
            fn = os.path.join(a.outdir, f'f{a.tag}_{t:06.2f}.png')
            img.save(fn)
            arr = np.frombuffer(data, np.uint8)
            log(f'still t={t:.2f} -> {fn}  mean={arr.mean():.1f}  {time.time() - t0:.1f}s')
        return
    if a.range:
        t0, t1 = [float(x) for x in a.range.split(',')]
    else:
        t0, t1 = TL.SHOTS[a.shot]
    f0, f1 = int(round(t0 * TL.FPS)), int(round(t1 * TL.FPS))
    cmd = [a.ffmpeg, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(TL.FPS), '-i', '-',
           '-vf', 'scale=out_color_matrix=bt709:out_primaries=bt709:out_transfer=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
           '-c:v', 'libx264', '-preset', a.preset, '-crf', a.crf, '-pix_fmt', 'yuv420p', '-g', '60', '-movflags', '+faststart', a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    r.preroll(f0 / TL.FPS)
    times = []
    prev = None
    for f in range(f0, f1):
        t = f / TL.FPS
        tt = time.time()
        data, subs = r.frame(t)
        dt = time.time() - tt
        med = float(np.median(times[-30:])) if len(times) >= 5 else None
        # guard against Retry a stalled or repeated frame until two renders agree.
        lit = max(data[::997]) > 10          # fully faded (black) frames legitimately repeat
        if (med is not None and dt > max(3.0 * med, med + 4.0)) or (lit and prev is not None and data == prev):
            log(f'GUARD frame {f}: dt={dt:.2f}s med={med} repeat={prev is not None and data == prev} -> redo')
            for k in range(6):
                d2 = r.render_gl(t, subs)
                if d2 == data and d2 != prev:
                    break
                data = d2
            log(f'GUARD frame {f}: accepted after {k + 1} redo(s)')
        else:
            times.append(dt)
        prev = data
        ff.stdin.write(data)
        if (f - f0) % 30 == 0:
            log(f'frame {f} ({f - f0}/{f1 - f0}) {dt:.2f}s/frame elapsed {time.time() - t_start:.0f}s')
    ff.stdin.close()
    rc = ff.wait()
    log(f'done shot frames {f0}-{f1} rc={rc} total {time.time() - t_start:.0f}s')
    sys.exit(rc)


if __name__ == '__main__':
    main()
