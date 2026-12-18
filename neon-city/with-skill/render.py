import sys, time, moderngl, numpy as np
from numpy.linalg import norm
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import zoom, uniform_filter1d
from scipy.interpolate import PchipInterpolator
import audio
W, H, FPS, DUR, SS, G = 1920, 1080, 60, 66, 2, 256
N_FRAMES = int(round(DUR * FPS))
rng = np.random.default_rng(7)
lerp = lambda a, b, x: a + (b - a) * x
ease = lambda x: x * x * (3 - 2 * x)
unit = lambda v: v / norm(v, axis=-1, keepdims=True)
font = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', z)
Y = np.array([0, 1., 0])

# city grid of 80 m cells, arrays [z, x] over signed cell ids (wraps like `id & 255` in the shader); streets on cell borders, every 4th a boulevard
k = (np.arange(G) + G // 2) % G - G // 2
X, Z = np.meshgrid(k, k)
q = rng.random((6, G, G))
h = 30 + 100 * q[0] + 480 * np.clip(zoom(rng.random((16, 16)), G / 16, order=3, mode='grid-wrap', grid_mode=True) * 1.8 - .45, 0, 1) * q[1] ** 2
mega = q[2] > .992
h[mega] = np.where(q[2] > .9993, 1000, 760)[mega] + 80 * q[0][mega]  # most end inside the cloud deck, few pierce it
h[7, -5] = 1080  # hero tower the car climbs
ha = np.where(h > 750, h * .62, h * np.minimum(1, .45 + q[3]))
mg = 9.6 + 7 * rng.random((4, G, G))  # facade setback from the cell border: x0, z0, x1, z1
for i, a in enumerate((X, Z, X + 1, Z + 1)): mg[i][a % 4 == 0] = 26
mg[0][:8, 5] = mg[2][:8, 4] = 13  # the narrow street on the route
nz = sum(zoom(rng.random((n,) * 3), 128 / n, order=3, mode='grid-wrap', grid_mode=True) * a for n, a in ((4, .5), (8, .25), (16, .13), (32, .07), (64, .05)))
nz = np.clip((nz - np.percentile(nz, 2)) / np.ptp(np.percentile(nz, (2, 98))), 0, 1)

# sign atlas: 16 lettering rows, then 16 rows of 8 stroke glyphs
at = Image.new('L', (512, 2048)); dr = ImageDraw.Draw(at)
for i, w in enumerate('NEXA LUMEN-9 VANTA MIRAI KUROI_BAR ORBIT HEXA//24 ONYX PULSE ZENITH AXIOM SYNTHIA NOODLES HOTEL_NOVA ARCADE OPEN_24H'.split()):
    w = w.replace('_', ' ')
    dr.text((256, i * 64 + 32), w, 255, font(int(54 * min(1, 470 / dr.textlength(w, font(54))))), 'mm')
for g in range(128):
    for _ in range(rng.integers(4, 8)):
        a, b = sorted(rng.choice(4, 2, replace=False)); c = rng.integers(4); s = rng.random()
        p = [(a, c), (b, c)] if s < .45 else [(c, a), (c, b)] if s < .9 else [(a, a), (b, c)]
        dr.line([(g % 8 * 64 + 10 + x * 44 / 3, 1024 + g // 8 * 64 + 10 + y * 44 / 3) for x, y in p], 255, 5)
def card(*lines):
    im = Image.new('L', (W, H)); dr = ImageDraw.Draw(im)
    for s, z, y in lines:
        f = font(z); x = W / 2 - (sum(dr.textlength(c, f) for c in s) + z * .35 * (len(s) - 1)) / 2
        for c in s: dr.text((x, y), c, 255, f, 'lm'); x += dr.textlength(c, f) + z * .35
    return im.tobytes()
CARDS = [card(('NEONFALL', 170, 330), ('NIGHT RAIN OVER SECTOR NINE', 60, 490)), card(('NEONFALL', 110, 860), ('RENDERED ENTIRELY FROM CODE', 60, 970))]

# route: t, x, y, z corners; rounded by a double 90 m box filter over arc length
RT = np.array([(-3, 0, 1092, -2890), (0, 0, 1090, -2560), (6.6, 0, 1075, -1840), (16, 0, 170, -720), (22.7, 0, 125, 0),
               (27.4, 405, 95, -5), (32, 400, 8, 400), (34, 400, 3.2, 520), (36, 404, 3.2, 644), (46.5, -250, 3.4, 640),
               (48.3, -368, 6, 628), (56, -368, 845, 628), (57.3, -368, 1060, 628), (58.9, -520, 1190, 628), (72, -2020, 1240, 628)], float)
arc = np.r_[0, np.cumsum(norm(np.diff(RT[:, 1:], axis=0), axis=1))]
sg = np.arange(0, arc[-1], .5)
PS = np.stack([np.interp(sg, arc, RT[:, i]) for i in (1, 2, 3)], 1)
for _ in range(2): PS = uniform_filter1d(PS, 180, axis=0, mode='nearest')
s_of_t = PchipInterpolator(RT[:, 0], arc)
pos = lambda t: np.stack([np.interp(s_of_t(t), sg, PS[:, i]) for i in range(3)], -1)
dt = 1 / FPS
PT = pos(np.arange(-3 * FPS, (DUR + 5) * FPS) * dt); VT = np.gradient(PT, dt, axis=0); FT = unit(VT)
UT = np.empty_like(PT); u = Y  # car up: transported along the path, pulled upright
for i, f in enumerate(FT): u = unit(u + .04 * Y); u = UT[i] = unit(u - f * (f @ u))
bank = uniform_filter1d(np.arctan(np.einsum('ij,ij->i', np.gradient(VT, dt, axis=0), np.cross(UT, FT)) / 25), 31)
S = lambda a, t: (lambda i: lerp(a[int(i)], a[int(i) + 1], i % 1))((t + 3) * FPS)

# t0, t1, B, a0, a1 (camera rides the path at time B*t + lerp(a0, a1)), offset right/up/fwd start, end, look-ahead s, fov0, fov1 deg, roll
SHOTS = [(0, 7.2, 1, -1.7, -.33, (7, 8, 0), (2.5, 3.5, 0), .2, 42, 50, 0),
         (7.2, 12.5, 1, -.33, -.3, (2.5, 3.5, 0), (0, 2.5, 0), .2, 50, 62, .3),
         (12.5, 16, 0, 14, 14, (13, -6, 0), (13, -6, 0), 0, 38, 38, 0),
         (16, 24, 1, -.24, -.24, (0, 2.4, 0), (0, 1.5, 0), .2, 58, 62, .5),
         (24, 27, 1, .14, .14, (-11, 1.5, 0), (-8, .5, 0), 0, 44, 44, 0),
         (27, 32, 1, -.2, -.2, (0, 1.8, 0), (0, 1.2, 0), .2, 62, 66, .6),
         (32, 40, 1, -.3, -.3, (0, -1.2, 0), (0, -.9, 0), .25, 52, 52, .5),
         (40, 44, 0, 42.4, 42.4, (6, -2.3, 0), (6, -2.3, 0), 0, 40, 40, 0),
         (44, 48, 1, .25, .25, (2.5, -.4, 0), (2, .3, 0), 0, 50, 46, 0),
         (48, 57.4, 1, -.3, -.3, (5, 2, 0), (4, 2, 0), .3, 60, 60, .3),
         (57.4, 66, 1, -.3, -2.1, (4, 2, 0), (6, 2.5, 0), .3, 60, 24, .3)]
def cam(t, s):
    t0, t1, B, a0, a1, o0, o1, la, f0, f1, rl = s
    e = ease((t - t0) / (t1 - t0)); ta = B * t + lerp(a0, a1, e)
    u, f = unit(S(UT, ta)), unit(S(FT, ta)); o = lerp(np.array(o0), np.array(o1), e)
    c = pos(ta) + np.cross(u, f) * o[0] + u * o[1] + f * o[2]
    fw = unit(pos(t + la) - c); r = unit(np.cross(lerp(Y, u, np.clip(abs(fw[1]) * 5 - 3.75, 0, 1)), fw)); up = np.cross(fw, r); b = S(bank, t) * rl
    return c, np.stack([r * np.cos(b) - up * np.sin(b), up * np.cos(b) + r * np.sin(b), fw], 1), np.tan(np.radians(lerp(f0, f1, e)) / 2)
FR = []  # per frame: camera position, basis, tan(fov/2), rain velocity seen from the camera
for i in range(N_FRAMES):
    t = i * dt; s = next(s for s in SHOTS if s[0] <= t < s[1]); c, M, f = cam(t, s)
    FR.append((c, M, f, np.array([2, -9, 1.]) - (cam(t + .01, s)[0] - c) / .01))
CP = np.array([f[0] for f in FR]); rel = PT[3 * FPS:][:N_FRAMES] - CP
RP = np.cumsum([norm(f[3]) for f in FR]) * dt
audio.make(norm(VT[3 * FPS:][:N_FRAMES], axis=1), norm(rel, axis=1), CP[:, 1], np.einsum('ij,ij->i', unit(rel), [f[1][:, 0] for f in FR]), [s[0] for s in SHOTS])

ctx = moderngl.create_context(standalone=True, backend='egl')
quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4'))
VS = '#version 330\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}'
COMMON = open('scene.frag').read()
def fsq(n):
    pr = ctx.program(vertex_shader=VS, fragment_shader=f'#version 330\n#define SCENE {n}\n' + COMMON)
    return pr, ctx.simple_vertex_array(pr, quad, 'p')
P1, P2, P3 = map(fsq, (1, 2, 3))
def tex(size, comp=4, data=None, dtype='f2', mip=False):
    t = (ctx.texture3d if len(size) > 2 else ctx.texture)(size, comp, data, dtype=dtype)
    if mip: t.build_mipmaps(); t.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR
    return t
def target(w, h): t = tex((w, h)); t.repeat_x = t.repeat_y = False; return t, ctx.framebuffer(t)
C0, C1 = (tex((G, G), 4, np.stack(a, -1).astype('f4').tobytes(), 'f4') for a in ((h, ha, q[4], q[5]), mg))
C0.filter = C1.filter = moderngl.NEAREST, moderngl.NEAREST
NZ = tex((128,) * 3, 1, nz.astype('f2').tobytes(), mip=True); AT = tex(at.size, 1, at.tobytes(), 'f1', True)
TI = tex((W, H), 1, dtype='f1'); TR = tex((16, 1), 4, dtype='f4')
SC = target(W * SS, H * SS); LV = [target(W >> i, H >> i) for i in range(7)]; UP = [target(W >> i, H >> i) for i in range(1, 6)]
OUT = ctx.simple_framebuffer((W, H), 3)
def draw(pg, fb, texs, **kw):
    fb.use()
    for i, (k, t) in enumerate(texs.items()): t.use(i); kw[k] = i
    for k, v in kw.items():
        if k in pg[0]: pg[0][k].value = tuple(v) if isinstance(v, np.ndarray) else v
    pg[1].render(moderngl.TRIANGLE_STRIP)
def frame(i):
    t = i * dt; c, M, f, vr = FR[i]; k = 3 * FPS + i; b = bank[k]; r = np.cross(UT[k], FT[k])
    TI.write(CARDS[t > 30])
    TR.write(np.c_[pos(t - 2.45 / norm(VT[k]) - np.arange(16) * .011), np.ones(16)].astype('f4').tobytes())
    draw(P1, SC[1], dict(uA=AT, uB=TI, uC0=C0, uC1=C1, uTr=TR, uN=NZ), uRes=(W * SS, H * SS), uT=t, uCam=c, uCM=M.T.ravel(), uF=f,
         uCar=PT[k], uKM=np.r_[r * np.cos(b) - UT[k] * np.sin(b), UT[k] * np.cos(b) + r * np.sin(b), FT[k]], uVr=vr, uRp=RP[i],
         uRn=np.clip((710 - c[1]) / 120, 0, 1), uNe=np.clip((900 - c[1]) / 220, 0, 1), uD=float(s_of_t(t)),
         uTi=ease(np.clip(min(t - 1.2, 6.6 - t) if t < 30 else min(t - 61.3, 65.1 - t), 0, 1)))
    ctx.finish()
    src = SC[0]
    for j, (d, fb) in enumerate(LV):  # resolve, then bloom pyramid down
        draw(P2, fb, dict(uA=src, uB=src), uRes=d.size, uK=1. if j else .5, uM=0.); src = d
    for (d, fb), (lo, _) in zip(UP[::-1], LV[5:0:-1]):  # and back up
        draw(P2, fb, dict(uA=src, uB=lo), uRes=d.size, uK=1., uM=1.); src = d
    draw(P3, OUT, dict(uA=LV[0][0], uB=src), uRes=(W, H), uT=t, uK=ease(np.clip(min(t / 1.2, (DUR - .15 - t) / 1.6), 0, 1)))
    return OUT.read(components=3)
for i in range(N_FRAMES):
    t0 = time.time(); b = frame(i)
    if time.time() - t0 > 3:  # a GL stall on these nodes can return a garbage frame: redo until two renders agree
        while b != (b := frame(i)): pass
    sys.stdout.buffer.write(b)
    if i % 180 == 0: print(f'frame {i}/{N_FRAMES}', file=sys.stderr, flush=True)
