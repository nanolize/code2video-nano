import sys, moderngl, numpy as np
from numpy import pi, sin, cos, array as A
from numpy.linalg import norm
from PIL import Image, ImageDraw, ImageFont
from audio import TB, TW, WIND
W, H, FPS, DUR = 1920, 1080, 30, 64; TAU = 2 * pi; N_FRAMES = int(round(DUR * FPS))
ctx = moderngl.create_standalone_context(backend='egl')
SRC = open('scene.glsl').read(); quad = ctx.buffer(A([-1, -1, 1, -1, -1, 1, 1, 1], 'f4'))
def prog(k):
    h = f'#version 330\n#define PASS {k}\n'
    return ctx.program(vertex_shader=h + '#define VERT\n' + SRC, fragment_shader=h + SRC)
P = [prog(k) for k in range(6)]; FSQ = [ctx.simple_vertex_array(p, quad, 'p') for p in P[2:]]; STRIP = moderngl.TRIANGLE_STRIP
def U(pr, **kw):
    for k, v in kw.items():
        if k in pr: pr[k].value = v

# geometry: every part is a stack of bevelled prisms [x y z nx ny nz material cx cy]
ang = lambda n, a0=0: a0 + TAU * np.arange(n) / n
pol = lambda r, a: np.c_[r * cos(a), r * sin(a)]
circ = lambda r, c=(0, 0), n=64: pol(r, ang(n)) + c
rot = lambda a: A([[cos(a), -sin(a)], [sin(a), cos(a)]])
quads = lambda *v: np.stack([v[i] for i in (0, 1, 2, 0, 2, 3)], 1).reshape(-1, 6)
def wall(c, s, z0, z1, bev, bz, loop):  # side wall + chamfer of an outline; s=1: solid on the left
    d = np.roll(c, -1, 0) - c; n = s * np.c_[d[:, 1], -d[:, 0]] / (norm(d, axis=1)[:, None] + 1e-9); pv = np.roll(n, 1, 0)
    if not loop: n[-1] = n[-2]; pv[0] = n[0]
    av = pv + n; av /= norm(av, axis=1)[:, None] + 1e-9; sm = ((pv * n).sum(1) > .8)[:, None]
    ns, ne, ci = np.where(sm, av, n), np.where(np.roll(sm, -1, 0), np.roll(av, -1, 0), n), c - bev * av
    k = slice(None, None if loop else -1); zb = z1 - bz; c1, ci1 = np.roll(c, -1, 0), np.roll(ci, -1, 0)
    V = lambda c, z, n, nz: np.c_[c, np.full(len(c), z), n, np.full(len(c), nz)][k]
    return np.r_[quads(V(c, z0, ns, 0), V(c1, z0, ne, 0), V(c1, zb, ne, 0), V(c, zb, ns, 0)),
                 quads(V(c, zb, ns, bev / (bz + 1e-6)), V(c1, zb, ne, bev / (bz + 1e-6)), V(ci1, z1, ne, bev / (bz + 1e-6)), V(ci, z1, ns, bev / (bz + 1e-6)))], ci
def prism(a, b, z0, z1, m, bev=.03, c=(0, 0), s=1, loop=True, bz=None):  # outline a (to curve b, else fan), extruded z0..z1
    a = A(a, float)
    if b is None and (a[:, 0] * np.roll(a[:, 1], -1) - a[:, 1] * np.roll(a[:, 0], -1)).sum() < 0: a = a[::-1]
    bz = bev if bz is None else bz; wa, ai = wall(a, s, z0, z1, bev, bz, loop)
    wb, bi = (np.zeros((0, 6)), np.tile(ai.mean(0), (len(a), 1))) if b is None else wall(A(b, float), -s, z0, z1, bev, bz, loop)
    T = lambda c: np.c_[c, np.full(len(c), z1), 0 * c, np.ones(len(c))][slice(None, None if loop else -1)]
    v = np.r_[wa, wb, quads(T(ai), T(np.roll(ai, -1, 0)), T(np.roll(bi, -1, 0)), T(bi))]
    return np.c_[v, np.full(len(v), m), np.tile(c, (len(v), 1))].astype('f4')
def cap(p0, r0, p1, r1, n=16):  # tapered capsule outline
    p0, p1 = A(p0, float), A(p1, float); d = p1 - p0; f = np.arctan2(d[1], d[0]); b = np.arccos((r0 - r1) / norm(d))
    return np.r_[p0 + pol(r0, np.linspace(f + b, f + TAU - b, n)), p1 + pol(r1, np.linspace(f - b, f + b, n))]
def gear(N, m):  # watch (cycloidal-style) profile: radial flanks below the pitch circle, ogival tips; tooth centred on angle 0
    a = ang(N)[:, None] + TAU / N * A([-.5, -.24, -.24, -.19, -.1, 0, .1, .19, .24, .24])
    return pol(np.tile(m * N / 2 + m * A([-1.25, -1.25, 0, .5, .88, 1, .88, .5, 0, -1.25]), N), a.ravel())
def ring(g, ri, z0, z1, m, bev=.02, c=(0, 0)): return prism(g + c, g / norm(g, axis=1)[:, None] * ri + c, z0, z1, m, bev, c)
def disc(c, r, z0, z1, m, bev=.03, n=48): return prism(circ(r, c, n), None, z0, z1, m, bev, c)
def bar(p0, r0, p1, r1, z0, z1, m, bev=.03, c=(0, 0)): return prism(cap(p0, r0, p1, r1), None, z0, z1, m, bev, c)
def wheel(N, m, z0, z1, mat, ri, rh, ns, sw=.2):
    return [ring(gear(N, m), ri, z0, z1, mat)] + [bar((0, 0), sw, pol(ri + .05, a)[0], sw * .7, z0, z1, mat, .02) for a in ang(ns)] + [disc((0, 0), rh, z0, z1 + .03, mat)]
def jewel(c, z, k=1): return [disc(c, .36 * k, z - .12, z, 7, .05 * k), disc(c, .21 * k, z - .06, z + .03, 6, .05 * k), disc(c, .05 * k, z, z + .05, 3, .01, 12)]
def screw(c, z, r=.2, a=.5):
    return [disc(c, r, z - .12, z + .02, 5, 0)] + [prism(c + pol(r, np.linspace(a + s + .2, a + s + pi - .2, 14)), None, z - .1, z + .09, 5, .035, c) for s in (0, pi)]
def spiral(r, a, w, z0, z1, m):  # thin ribbon along a polar curve
    c = pol(r, a); d = np.gradient(c, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / norm(d, axis=1)[:, None]
    return prism(c + n * w, c - n * w, z0, z1, m, 0, s=-1, loop=False)

# layout (mm): barrel 80 > 10 second wheel 64 > 8 third wheel 60 > 8 flying tourbillon cage; fixed wheel 48 > 12 escape pinion; 15-tooth escape wheel, 2 Hz balance (14400 vph)
BC, TC = A([4.5, 6.]), A([0, -8.2])
SC = BC + 6.75 * rot(.17) @ (TC - BC) / norm(TC - BC)
d = TC - SC; L = norm(d); a = (4.68 ** 2 - 3.74 ** 2 + L * L) / 2 / L
W3 = SC + a * d / L + (4.68 ** 2 - a * a) ** .5 * A([d[1], -d[0]]) / L
IC = BC + pol(3.3, -.45)[0]; CW = IC + pol(3.5, -.9)[0]; KC = BC + pol(2.9, 1.75)[0]; BF, SF, TF = CW + pol(3.6, -.3)[0], A([11.6, -3.2]), W3 + (6.6, -1.6)
RE, DEB, DPB, RI, GM, AMP = 1.15, 3.24, 1.912, .54, .131, 4.71  # escape wheel radius, escape/pallet axis distance from the balance axis, impulse-pin radius, fork half swing, balance amplitude
EC, PC, PITCH, BTIP = A([DEB, 0]), A([DPB, 0]), TAU / 36, TAU / 36 * 14.66
dirn = lambda p, q: np.arctan2(q[1] - p[1], q[0] - p[0])
A3, AS, AB, AI, AC = dirn(TC, W3), dirn(W3, SC), dirn(SC, BC), dirn(BC, IC), dirn(IC, CW)
rect = lambda r0, r1, w, a: A([[r0, -w], [r1, -w], [r1, w], [r0, w]]) @ rot(a).T
def stone(a0, g):  # pallet jewel drawn in its locked pose (fork at angle g), stored in the fork frame; impulse face ramps .09 mm over 8 deg
    q = EC + np.r_[pol(RE - .03, a0), pol(RE - .12, a0 + .14)]
    return (np.r_[q, q[::-1] + pol(.55, a0 + .07)] - PC) @ rot(-g).T
def hair(tb):  # hairspring of constant length: the coil pitch breathes with the balance angle, outer end pinned at the stud
    u = np.linspace(0, 1, 900); th = 11 * TAU + tb; k = np.clip(u / .06, 0, 1); k = k * k * (3 - 2 * k)
    return spiral(1.75 + (.33 + (2.03 * 11 * TAU / th - .66) * (1 - u) - 1.75) * k, pi / 3 + u * th, .022, 2.4, 2.55, 5)
def spring(wd):  # mainspring in the barrel frame, wd = arbor rotation relative to the barrel
    u = np.linspace(0, 1, 1600); w = .12 + .7 * wd / (32 * PITCH)
    return spiral((1 - w) * (5.35 - 1.2 * u - 3 * u ** 14) + w * (1.15 + 1.2 * (1 - u) + 3 * (1 - u) ** 14), u * (13 * TAU + wd), .035, .75, 1.55, 9)
tooth = A([(-9.5, .7), (-6, .9), (-5.8, .955), (0, 1), (.3, .9), (2.8, .7), (8, .7)])  # club tooth (deg, r/RE), locking corner at 0
ew = pol(RE * np.tile(tooth[:, 1], 15), (np.radians(tooth[:, 0]) + ang(15)[:, None]).ravel())
st = [stone(2.618, -GM), stone(3.665, GM)]; c3 = [pol(4.72, a)[0] for a in ang(3, pi / 3)]; ef = pol(4.72, .35)[0]
PARTS = dict(
    case=[prism(circ(18.6, n=200), circ(16.6, n=200), -.6, 5, 10, .45)],
    static=[disc((0, 0), 16.6, -.6, 0, 0, 0, 200), ring(gear(48, .108), 1.7, 1, 1.2, 2, .02, TC),
            bar(BC, 1.25, IC, .9, 1.9, 2.15, 1, .06), bar(IC, .9, CW, 1, 1.9, 2.15, 1, .06), bar(CW, 1, BF, 1.25, 1.9, 2.15, 1, .06), bar(BC, 1.25, KC, .55, 1.9, 2.15, 1, .06),
            disc(BF, 1.1, 0, 1.9, 1), bar(SC, .6, SF, .95, 1.15, 1.4, 1, .06), disc(SF, .85, 0, 1.15, 1), bar(W3, .5, TF, .8, .9, 1.12, 1, .06), disc(TF, .7, 0, .9, 1),
            *jewel(SC, 1.43), *jewel(W3, 1.15),
            *[x for c, z in ((BF + (.5, .3), 2.2), (BF - (.5, .3), 2.2), (SF + (.3, .3), 1.45), (SF - (.3, .3), 1.45), (TF, 1.17), *[(pol(14.6, a)[0], .1) for a in ang(7, .4)]) for x in screw(c, z, .22, c[0])],
            *[disc(TC + pol(2.05, A3 + a)[0], .2, 0, 1, 3) for a in (1.9, pi, -1.9)]],
    barrel=[ring(gear(80, .15), 5.45, .6, .9, 2), prism(circ(5.65, n=160), circ(5.45, n=160), .6, 1.76, 2), disc((0, 0), 5.5, .6, .68, 2, 0, 96),
            prism(circ(5.6, n=160), circ(4.95, n=160), 1.62, 1.77, 2), prism(circ(1.6), circ(1.1), 1.62, 1.77, 2), *[bar(pol(1.4, a)[0], .3, pol(5.2, a)[0], .22, 1.62, 1.77, 2) for a in ang(5)]],
    spring=[spring(0)],
    ratchet=wheel(36, .1, 2.25, 2.42, 3, .55, .55, 0) + [disc((0, 0), 1.05, .6, 2.25, 3)] + screw((0, 0), 2.5, .3),
    inter=wheel(30, .1, 2.25, 2.42, 3, .45, .45, 0) + screw((0, 0), 2.5, .25), crown=wheel(40, .1, 2.25, 2.42, 3, .5, .5, 0) + screw((0, 0), 2.5, .25),
    click=[bar((0, 0), .3, BC + pol(1.76, BTIP)[0] - KC, .05, 2.25, 2.4, 3)] + screw((0, 0), 2.46, .18),
    S=wheel(64, .13, .25, .4, 2, 3.6, .5, 5) + [prism(gear(10, .15), None, .55, 1, 3, .02), disc((0, 0), .22, .1, 1.3, 3)],
    third=wheel(60, .11, .62, .77, 2, 2.85, .4, 5) + [prism(gear(8, .13), None, .2, .5, 3, .02), disc((0, 0), .15, .1, 1.05, 3)],
    cage=[prism(circ(4.9, n=128), circ(4.55, n=128), 1.3, 1.42, 4), bar((0, 0), .4, (4.7, 0), .3, 1.3, 1.42, 4), prism(gear(8, .11), None, .55, .85, 3, .02), disc((0, 0), .13, .3, 1.3, 3),
          *[x for i, c in enumerate(c3) for x in (bar((0, 0), .45, c, .3, 1.3, 1.42, 4), disc(c, .22, 1.42, 2.7, 4), bar((0, 0), .36, c, .2, 2.7, 2.9, 4, .07), *screw(c, 2.98, .17, i))],
          *jewel((0, 0), 2.98), disc(pol(1.75, pi / 3)[0], .12, 2.3, 2.7, 3), bar(EC, .2, ef, .2, 1.72, 1.86, 4, .04), disc(ef, .2, 1.42, 1.72, 4), *jewel(EC, 1.92, .55),
          bar(PC, .2, (1.1, -1.9), .2, 1.72, 1.86, 4, .04), disc((1.1, -1.9), .2, 1.42, 1.72, 4), *jewel(PC, 1.92, .55), *[disc((DPB - .9, s * .3), .05, 1.42, 1.66, 3, .01, 12) for s in (1, -1)]],
    esc=[ring(ew, .72, 1.5, 1.6, 7, .012), disc((0, 0), .22, 1.5, 1.63, 7), prism(gear(12, .108), None, .95, 1.25, 3, .02), disc((0, 0), .07, .9, 1.88, 3, .01, 16), *[bar((0, 0), .1, pol(.75, a)[0], .07, 1.5, 1.6, 7, .012) for a in ang(4)]],
    fork=[disc((0, 0), .2, 1.5, 1.66, 3), bar((0, 0), .16, (-1.1, 0), .1, 1.5, 1.64, 3, .02), disc((0, 0), .06, 1.3, 1.88, 3, .01, 16), *[prism(s, None, 1.47, 1.7, 6, .04, bz=.03) for s in st], *[bar((0, 0), .15, s.mean(0), .13, 1.5, 1.64, 3, .02) for s in st],
          *[x for s in (1, -1) for x in (bar((-1.08, s * .14), .06, (-1.36, s * .135), .055, 1.5, 1.64, 3, .015), bar((-1.36, s * .135), .05, (-1.5, s * .27), .04, 1.5, 1.64, 3, .015))]],
    bal=[prism(circ(3.65, n=128), circ(3.3, n=128), 2, 2.25, 7, .05), bar((0, -3.4), .2, (0, 3.4), .2, 2, 2.22, 7, .04), disc((0, 0), .5, 2, 2.27, 7), disc((0, 0), .66, 1.72, 1.82, 3),
         disc((RI, 0), .06, 1.46, 1.72, 6, .01, 12), disc((0, 0), .1, 1.3, 2.95, 3, .01, 16), disc((0, 0), .3, 2.3, 2.56, 7), *[bar(pol(3.6, a)[0], .13, pol(3.95, a)[0], .13, 2.04, 2.21, 7, .04) for a in ang(10, .314)]],
    hair=[hair(0)],
    dial=[disc((0, 0), 16.6, 4.2, 4.35, 8, 0, 200), *[prism(rect(12.4 if k % 3 else 11.6, 14.6, .45 if k else .8, pi / 2 - k * TAU / 12), None, 4.35, 4.7, 7, .2, bz=.15) for k in range(12)],
          *[prism(rect(15.2, 15.9, .06, k * TAU / 60), None, 4.35, 4.38, 11, 0) for k in range(60) if k % 5]],
    hour=[prism([(-2, 0), (0, .8), (9, 0), (0, -.8)], None, 4.5, 4.72, 7, .55, bz=.18)], minute=[prism([(-2.6, 0), (0, .6), (13.2, 0), (0, -.6)], None, 4.85, 5.05, 7, .42, bz=.16)],
    second=[bar((-3.6, 0), .3, (-2.3, 0), .12, 5.15, 5.25, 7, .04), bar((-2.4, 0), .1, (14.3, 0), .04, 5.15, 5.25, 7, .03), disc((0, 0), .5, 5.15, 5.4, 7, .1)])
MOVE, DIAL = list(PARTS)[:-4], ['case', 'dial', 'hour', 'minute', 'second']
VB = {k: ctx.buffer(np.concatenate(v).tobytes()) for k, v in PARTS.items()}
VA = [{k: ctx.vertex_array(P[i], [(b, '3f 3f 3f', 'p', 'n', 'c')], skip_errors=True) for k, b in VB.items()} for i in (0, 1)]

# kinematics: everything follows the balance (sinusoid, one beat per zero crossing) through pin-in-fork geometry and gear ratios
def mat(c=(0, 0), a=0): m = np.eye(4); m[:2, :2] = rot(a); m[:2, 3] = c; return m
mesh = lambda th, n1, n2, al: al + pi - pi / n2 - (th - al) * n1 / n2  # angle of a gear driven by gear 1 (angle th) lying in direction al
step = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
def pose(t):
    u = 4 * np.interp(t, TB, TW); n = np.floor(u + .5); tb = AMP * sin(pi * u)
    g = -GM * np.sign(tb) if abs(tb) > .4 else -np.clip(np.arctan2(RI * sin(tb), DPB - RI * cos(tb)), -GM, GM)  # fork follows the impulse pin, else rests on a banking pin
    adv = n - 1 + np.interp(.5 - .5 * (-1) ** n * g / GM, [0, .085, .17, .75, .82, 1], [0, -.02, 0, .667, 1, 1])  # recoil, impulse along the pallet face, drop
    we = 5 * pi / 6 + adv * TAU / 30; tc = (we - pi + pi / 12) / 4  # escape pinion rolls round the fixed wheel and carries the cage
    t3 = mesh(tc, 8, 60, A3); ts = mesh(t3, 8, 64, AS); tB = mesh(ts, 10, 80, AB)
    R = sum(np.clip(t - w, 0, 1) for w in WIND) * 8 * PITCH; ti = mesh(R, 36, 30, AI); x = (R - BTIP) / PITCH + .5; x -= np.floor(x)
    sec = 9.5 + adv / 4; mn = 8 + sec / 60; Mc = mat(TC, tc); I = np.eye(4)
    return dict(case=I, static=I, dial=I, barrel=mat(BC, tB), spring=mat(BC, tB), ratchet=mat(BC, R), inter=mat(IC, ti), crown=mat(CW, mesh(ti, 30, 40, AC)),
                click=mat(KC, -.13 * step(.2, .5, x) * (1 - step(.72, .8, x))), S=mat(SC, ts), third=mat(W3, t3), cage=Mc, hair=Mc, esc=Mc @ mat(EC, we), fork=Mc @ mat(PC, g), bal=Mc @ mat(a=tb),
                hour=mat(a=pi / 2 - TAU * (10 + mn / 60) / 12), minute=mat(a=pi / 2 - TAU * mn / 60), second=mat(a=pi / 2 - TAU * sec / 60)), tb, R - tB, tc

# targets, textures, camera
def tex(size, dt='f2'): t = ctx.texture(size, 4, dtype=dt); t.repeat_x = t.repeat_y = False; return t
def sheet(size, *chans):  # one texture channel per list of (x, y, text, px, spacing, face, centred)
    ims = [Image.new('L', size) for _ in chans]
    for im, rows in zip(ims, chans):
        d = ImageDraw.Draw(im)
        for x, y, s, px, sp, face, mid in rows:
            f = ImageFont.truetype(f'/usr/share/fonts/truetype/liberation/Liberation{face}-Regular.ttf', px)
            x -= mid * (sum(d.textlength(c, f) for c in s) + sp * (len(s) - 1)) / 2
            for c in s: d.text((x, y), c, 255, f); x += d.textlength(c, f) + sp
    t = ctx.texture(size, len(ims), np.dstack(ims).tobytes()); t.build_mipmaps(); t.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR; return t
hmt = [ctx.depth_texture((2048, 2048)) for _ in (0, 1)]
for h in hmt: h.compare_func = ''; h.filter = moderngl.LINEAR, moderngl.LINEAR; h.repeat_x = h.repeat_y = False
hmf = [ctx.framebuffer(depth_attachment=h) for h in hmt]
sct, act, dft, blt = tex((W, H)), tex((W, H), 'f4'), tex((W, H)), tex((W // 4, H // 4))
scn, acc, dof, blm, out = ctx.framebuffer([sct], ctx.depth_renderbuffer((W, H))), ctx.framebuffer([act]), ctx.framebuffer([dft]), ctx.framebuffer([blt]), ctx.simple_framebuffer((W, H), 3)
txt = sheet((2048, 2048), [(1024, 600, 'CLOCKWORK', 96, 24, 'Serif', 1), (1024, 1300, 'TOURBILLON', 46, 14, 'Sans', 1), (1024, 1366, '14 400 A/h', 32, 8, 'Sans', 1)],
            [(500, 850, 'CALIBRE 08', 64, 16, 'Serif', 1), (500, 960, 'FLYING TOURBILLON', 38, 10, 'Sans', 1), (500, 1030, 'FIFTEEN JEWELS', 38, 10, 'Sans', 1), (500, 1100, '14 400 A/h  ·  2 Hz', 38, 10, 'Sans', 1)])  # dial print, main-plate engraving
CAPS = [(c0, c1, sheet((W, H), [(110, 900, a, 50, 10, 'Sans', 0), (112, 972, b, 28, 3, 'Sans', 0)])) for c0, c1, a, b in (
    (12.3, 19.6, 'I   MAINSPRING', 'winding the crown stores energy in a coiled spring'), (20.3, 27.6, 'II   GEAR TRAIN', 'barrel 80 : 10   ·   64 : 8   ·   60 : 8 cage'),
    (28.3, 31.7, 'III   ESCAPEMENT', '15 teeth  ·  4 beats per second'), (32.3, 39.6, 'III   ESCAPEMENT', 'slowed 8×  ·  lock, impulse, drop'),
    (40.3, 45.7, 'IV   BALANCE & HAIRSPRING', '2 Hz  ·  slowed 4×'), (46.3, 53.6, 'V   TOURBILLON', 'the whole escapement turns once every 30 seconds'))]
fl = 1 / np.tan(np.radians(16)); PR = np.zeros((4, 4)); PR[0, 0], PR[1, 1], PR[2, 2], PR[2, 3], PR[3, 2] = fl * H / W, fl, -1.005, -1.0025, -1
def halton(i, b):
    f, r = 1, 0
    while i: f /= b; r += f * (i % b); i //= b
    return r - .5
B3, T3, WD0 = (*BC, 1.8), (*TC, 2.), pose(0)[2]
SHOTS = [  # t0, t1, camera rides the cage, ease (0 linear 1 smooth 2 ease-out), sub-frames, aperture, Bezier keys (target xyz, distance, azimuth, elevation)
    (0, 4, 0, 0, 8, 70, [(10.5, 4.5, 4.6, 13, -50, 30), (9.5, 2, 4.6, 12, -35, 36)]),
    (4, 8, 0, 1, 8, 40, [(0, 1.5, 4.4, 40, -90, 55), (0, 0, 4.4, 62, -90, 78)]),
    (8, 12, 0, 1, 8, 40, [(0, 0, 4.4, 62, -90, 78), (2, 3, 3.5, 40, -95, 70), (*B3, 24, -110, 52), (*B3, 17, -120, 46)]),
    (12, 16, 0, 0, 8, 45, [(*B3, 17, -120, 46), (*B3, 15, -95, 40)]),
    (16, 20, 0, 0, 8, 60, [(BC[0] - .8, BC[1] + 1.6, 2.3, 8, -150, 38), (BC[0] - .8, BC[1] + 1.6, 2.3, 7, -125, 38)]),
    (20, 28, 0, 0, 16, 50, [(*(SC + .35 * (BC - SC)), 1.2, 13, -70, 44), (*SC, 1.2, 11.5, -55, 42), (*W3, 1, 10.5, -35, 44), (*(W3 + .25 * (TC - W3)), 1, 10, -20, 46)]),
    (28, 32, 1, 0, 32, 55, [(2.4, 0, 1.6, 10, -70, 52), (2.4, 0, 1.6, 8.5, -50, 46)]),
    (32, 40, 1, 0, 8, 45, [(2.5, 0, 1.6, 6.2, -100, 72), (2.5, 0, 1.6, 5.4, -70, 66)]),
    (40, 46, 0, 0, 12, 50, [(*TC, 2.4, 14, -100, 80), (*TC, 2.4, 12, -80, 66)]),
    (46, 50, 0, 0, 24, 45, [(*T3, 10.5, -175, 26), (*T3, 11.5, -120, 30), (*T3, 12.5, -70, 36)]),
    (50, 64, 0, 2, 16, 40, [(*TC, 2.2, 13, -70, 55), (*TC, 2.2, 17, -20, 66), (0, -5, 2.5, 28, -60, 76), (0, -2, 3.5, 46, -100, 82), (0, 0, 4.4, 66, -90, 84), (0, 0, 4.4, 66, -90, 84)])]

for f in range(N_FRAMES):
    t = f / FPS; t0, t1, frm, ez, ns, ap, keys = next(s for s in SHOTS if s[0] <= t < s[1]); acc.clear()
    for i in range(ns):  # sub-frames over a 180 degree shutter: motion blur + antialiasing
        ts = t + (i + .5) / ns * .5 / FPS; Ms, tb, wd, tc = pose(ts); VB['hair'].write(hair(tb)); VB['spring'].write(spring(wd - WD0))
        u = (ts - t0) / (t1 - t0); u = (u, u * u * (3 - 2 * u), 1 - (1 - u) ** 2)[ez]; k = A(keys, float)
        while len(k) > 1: k = k[:-1] * (1 - u) + k[1:] * u
        x, y, z, dist, az, el = k[0]; az, el = np.radians([az, el]); tg = A([x, y, z])
        if frm: tg[:2] = TC + rot(tc) @ tg[:2]; az += tc
        fw = -A([cos(el) * cos(az), cos(el) * sin(az), sin(el)]); up = A([-sin(el) * cos(az), -sin(el) * sin(az), cos(el)]); eye = tg - fw * dist
        V = np.eye(4); V[:3, :3] = np.cross(fw, up), up, -fw; V[:3, 3] = -V[:3, :3] @ eye
        VP = PR.copy(); VP[0, 2], VP[1, 2] = 2 * halton(i + 1, 2) / W, 2 * halton(i + 1, 3) / H; VP = (VP @ V).T.astype('f4').tobytes()
        da = float(np.interp(ts, [9, 11, 57, 59.5], [1, 0, 0, 1])); ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
        def draw(p, grp):
            for g in grp: P[p]['M'].write(Ms[g].T.astype('f4').tobytes()); VA[p][g].render()
        for j, (grp, on) in enumerate(((MOVE, da < 1), (DIAL, da > 0))):
            if on: hmf[j].use(); hmf[j].clear(); draw(0, grp)
        scn.use(); scn.clear(0, 0, 0, 60); txt.use(1); P[1]['VP'].write(VP); U(P[1], eye=tuple(eye), hm=0, txt=1, seed=i, la=.15 * ts + 1.5 * step(45, 57, ts))
        for j, (grp, on) in enumerate(((MOVE, da < 1), (DIAL, da > 0))):
            if on: hmt[j].use(0); U(P[1], alpha=1 - j + j * da); draw(1, grp)
        ctx.disable(moderngl.DEPTH_TEST); ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.ONE, moderngl.ONE
        acc.use(); sct.use(0); U(P[2], src=0, wgt=1 / ns); FSQ[0].render(STRIP)
    ctx.disable(moderngl.BLEND); dof.use(); act.use(0); U(P[3], src=0, focus=dist, apert=ap); FSQ[1].render(STRIP)
    blm.use(); dft.use(0); U(P[4], src=0); FSQ[2].render(STRIP); blt.build_mipmaps(); blt.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR
    c0, c1, ct = next((c for c in CAPS if c[0] <= t < c[1]), (0, 0, txt)); out.use(); blt.use(1); ct.use(2)
    U(P[5], src=0, blm=1, cap=2, seed=f, fade=max(0, min(1, t / 1.5, (63.8 - t) / 1.3)), capA=.9 * min(1, (t - c0) / .5, (c1 - t) / .5) * (c1 > 0)); FSQ[3].render(STRIP)
    sys.stdout.buffer.write(out.read(components=3))
    if f % 180 == 0: print(f'frame {f}/{N_FRAMES}', file=sys.stderr)
