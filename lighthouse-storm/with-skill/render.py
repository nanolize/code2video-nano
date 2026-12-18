import sys, time, moderngl, numpy as np
from scipy.fft import ifft2, ifftn
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
from scipy.special import gammaln
from PIL import Image, ImageDraw, ImageFont
W, H, FPS, DUR, SR, SS = 1920, 1080, 30, 66, 44100, 2
N_FRAMES = int(round(DUR*FPS)); N_SAMPLES = int(round(DUR*SR)); TAU = 2*np.pi; RW, RH = W*SS, H*SS
V = lambda *a: np.array(a, float)
lerp = lambda a, b, u: a + (b - a)*u
nrm = lambda v: v/np.linalg.norm(v)
nrm1 = lambda v: v/np.linalg.norm(v, axis=1)[:, None]
def sm(u): u = np.clip(u, 0, 1); return u*u*(3 - 2*u)

# t0, t1, cam from, cam to, target from, target to, vfov deg, wave-follow, audio proximity, motion-blur samples, crossfade-in s
SHOTS = [
    (0, 15, V(60, 5, 1100), V(20, 6, 660), V(340, -6, 990), V(0, 55, 0), 50, 1, .25, 8, 0),
    (15, 26, V(-150, 34, 650), V(-105, 26, 500), V(60, 42, 0), V(40, 38, 0), 46, 0, .35, 3, 0),
    (26, 38, V(-36, 13, 168), V(-14, 12, 136), V(12, 31, 10), V(14, 29, 10), 52, 0, 1, 2, 0),
    (38, 50, V(-38, 44, 46), V(-52, 47, 22), V(0, 62, 0), V(0, 64, 0), 50, 0, .5, 1, 0),
    (50, 66, V(-230, 20, 380), V(-330, 46, 560), V(10, 40, 0), V(30, 54, 0), 40, 0, .3, 3, 1.4)]
# t, x, z, strength, bolt seed (0 = sheet lightning inside the cloud)
LIGHTNING = [(2.9, 2600, 1500, .4, 0), (6.4, -1800, -600, .5, 0), (11.6, 900, -1500, .6, 0), (17, 16, -1820, 1, 3), (21.6, 1819, -1963, .8, 5),
             (24.4, -2500, 300, .4, 0), (29, 1500, -900, .35, 0), (32.5, -125, -2350, 1, 8), (36.6, 2000, -2000, .45, 0),
             (43.5, 2491, -1094, .9, 4), (47.6, -1500, -1500, .35, 0), (51.5, 2500, -3000, .3, 0), (55.5, 4000, -4000, .12, 0)]
STROKES = ((0, 1), (.14, .5), (.36, .3))
EMIT = [(20, 62, 1.3), (48, 34, .7), (-40, 50, .8), (-8, 84, .6), (34, 4, .35), (15, 25, .4), (-15, 25, .4), (-34, 4, .35)]
storm = lambda t: 1 - .9*sm((t - 50)/12)
dawn = lambda t: sm((t - 50.5)/13)
amp = lambda t: 1 - .45*sm((t - 50)/13)
fade = lambda t: sm(t/2)*sm((65.4 - t)/1.6)

N, G, LAM, T0 = 256, 9.81, 1.3, 2012.5  # T0 shifts the wave clock so a big crest meets the hero rock in shot 3
LS = V(1800, 420, 97, 23); KB = TAU/V(1e9, 60, 14, 3.3, 1e-9); WD = V(-.8, -.6); rng = np.random.default_rng(7)
kg = np.fft.fftfreq(N, 1/N)[None]*TAU/LS[:, None]
KX, KZ = kg[:, None, :] + 0*kg[:, :, None], kg[:, :, None] + 0*kg[:, None, :]
K = np.maximum(np.hypot(KX, KZ), 1e-9); OM = np.sqrt(G*K); wp = TAU/8.5
sp = np.clip(16*(OM/wp)**-2.5, .5, 16)
P = (OM**-5*np.exp(-1.25*(wp/OM)**4)*3.3**np.exp(-(OM/wp - 1)**2/(2*np.where(OM <= wp, .07, .09)**2))  # JONSWAP
     *np.exp(gammaln(sp + 1) - gammaln(sp + .5))*np.maximum((KX*WD[0] + KZ*WD[1])/K*.5 + .5, 0)**sp      # cos^2s spreading
     *G/(2*OM)/K*((K >= KB[:-1, None, None]) & (K < KB[1:, None, None])))
H0 = (rng.standard_normal((4, N, N)) + 1j*rng.standard_normal((4, N, N)))*np.sqrt(P)*(TAU/LS)[:, None, None]
H0 *= 2.2/np.sqrt(2*np.sum(np.abs(H0)**2))  # sigma 2.2 m: significant wave height 8.8 m
H0C = np.conj(np.roll(H0[:, ::-1, ::-1], 1, (1, 2)))
MC = np.stack([1 - KX/K, 1j*KZ/K - KX, 1j*KZ - 1j*KX*KX/K, -KZ*KZ/K - 1j*KX*KZ/K], 1)  # h+i*Dx, Dz+i*sx, sz+i*Dxx, Dzz+i*Dxz
def fields(t):
    E = np.exp(-1j*OM*(t + T0)); f = ifft2((H0*E + H0C*np.conj(E))[:, None]*MC, workers=8)*N*N*amp(t)
    return f.real.transpose(1, 0, 2, 3), f.imag.transpose(1, 0, 2, 3)
jac = lambda re, im: (1 + LAM*im[2])*(1 + LAM*re[3]) - (LAM*im[3])**2
JT = np.quantile(jac(*fields(0)).reshape(4, -1), .08, 1)[:, None, None]
FOAM = np.zeros((4, N, N)); FDEC = V(3.5, 2.5, 1.5, 1)[:, None, None]
ms = P[:2] > 0; kxm, kzm, omm, hm = KX[:2][ms], KZ[:2][ms], OM[:2][ms], H0[:2][ms]
def hpt(x, z, t):
    t = np.asarray(t, float); return 2*np.real(np.exp(1j*(kxm*x + kzm*z - omm*(t[..., None] + T0))) @ hm)*amp(t)
tt = np.arange(0, DUR, .05); IMPACTS = []
for x, z, g in EMIT:
    hh = hpt(x, z, tt); j = np.where((hh[1:-1] > hh[:-2]) & (hh[1:-1] >= hh[2:]) & (hh[1:-1] > 1.8))[0] + 1
    IMPACTS += [(tt[i], x, z, g*min(hh[i]/4, 1.6)) for i in j]
SHAKE = [tl + .3 + .45*np.hypot(x, z)/1000 for tl, x, z, _, b in LIGHTNING if b] + [max(IMPACTS, key=lambda i: i[3])[0]]  # thunder arrivals, hero wave

ctx = moderngl.create_standalone_context(backend='egl')
SRC = open('scene.frag').read()
def prog(i):
    h = f'#version 330\n#define SCENE {i}\n'; return ctx.program(vertex_shader=h + '#define VERT\n' + SRC, fragment_shader=h + SRC)
PR = [prog(i) for i in range(4)]
def U(pr, **kw):
    for k, v in kw.items():
        if k in pr: pr[k].value = v
def tex(t, i):
    t.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR; t.anisotropy = 16; t.build_mipmaps(); t.use(i); return t
def fbm(shape, beta, seed):
    k = np.sqrt(sum(np.meshgrid(*[np.fft.fftfreq(n, 1/n)**2 for n in shape], indexing='ij'))); k[(0,)*len(shape)] = 1e9
    r = np.random.default_rng(seed); f = ifftn(k**-beta*np.exp(1j*r.uniform(0, TAU, shape))).real; return f/f.std()
tA, tB = [tex(ctx.texture_array((N, N, 4), 4, dtype='f4'), i) for i in (0, 1)]
tN = tex(ctx.texture3d((128,)*3, 4, np.stack([np.clip(fbm((128,)*3, b, 20 + i)*.2 + .5, 0, 1) for i, b in enumerate((2.6, 2, 2.3, 1.8))], -1).astype('f4').tobytes(), dtype='f4'), 2)
tF = tex(ctx.texture((512, 512), 2, np.stack([np.clip(1 - np.abs(fbm((512, 512), 1.4, 30))*1.6, 0, 1), np.clip(fbm((512, 512), 1.8, 31)*.25 + .5, 0, 1)], -1).astype('f4').tobytes(), dtype='f4'), 3)
tO = ctx.texture((RW, RH), 4, dtype='f4'); tH = ctx.texture((RW, RH), 4, dtype='f2'); tZ = ctx.texture((RW, RH), 1, dtype='f4'); tK = ctx.texture((128, 2), 4, dtype='f4')
tO.use(4); tex(tH, 5); tZ.use(6); tK.filter = moderngl.NEAREST, moderngl.NEAREST; tK.use(7)
font = ImageFont.load_default(150); ti = []
for s, y in (('STORMLIGHT', 430), ('FIRST LIGHT', 90)):
    ti.append(Image.new('L', (W, H))); d = ImageDraw.Draw(ti[-1]); x = (W - sum(font.getlength(c) + 34 for c in s) + 34)/2
    for c in s: d.text((x, y), c, 255, font); x += font.getlength(c) + 34
tX = ctx.texture((W, H), 2, Image.merge('LA', ti).transpose(Image.FLIP_TOP_BOTTOM).tobytes()); tX.use(8)
fO = ctx.framebuffer([tO], ctx.depth_renderbuffer((RW, RH))); fS = ctx.framebuffer([tH, tZ]); fP = ctx.framebuffer([tH]); fbo = ctx.simple_framebuffer((W, H))
for p in PR: U(p, uA=0, uB=1, uN=2, uF=3, uO=4, uH=5, uZ=6, uK=7, uX=8, uRes=(RW, RH))
U(PR[3], uRes=(W, H))
def grid(xs, ys, z, o):
    x, y = np.meshgrid(xs, ys); i = (np.arange(len(ys) - 1)[:, None]*len(xs) + np.arange(len(xs) - 1)).ravel() + o; n = len(xs)
    return np.stack([x, y, x*0 + z], -1).reshape(-1, 3), np.stack([i, i + 1, i + n, i + 1, i + n + 1, i + n], 1)
ga, gb = grid(np.linspace(-1.5, 1.5, 1281), np.r_[np.linspace(-9, -1.25, 120), np.linspace(-1.2, 1.1, 981)], 0, 0), grid(np.linspace(-40, 40, 321), np.linspace(-40, 40, 321), 1, 1281*1101)
vO = ctx.vertex_array(PR[0], [(ctx.buffer(np.concatenate([ga[0], gb[0]]).astype('f4')), '3f', 'p')], ctx.buffer(np.concatenate([ga[1], gb[1]]).astype('u4')))
quad = ctx.buffer(V(-1, -1, 1, -1, -1, 1, 1, 1).astype('f4')); vS, vF = [ctx.simple_vertex_array(PR[i], quad, 'p') for i in (1, 3)]
pr, PA = np.random.default_rng(3), []
for t0, x, z, s in IMPACTS:  # spray jets (fingers sharing a launch direction): 0 droplets, 1 white water, 2 drifting mist
    nj = int(60*s); n = nj*1200; j = pr.integers(0, nj, n); r = pr.random((4, n)); k = (r[3] > .45)*1 + (r[3] > .88)
    jd = nrm1(pr.normal(0, 1, (nj, 3))*[.45, 0, .45] + [WD[0]*.25, 1, WD[1]*.25]); jv = (9 + 16*pr.random(nj)**1.5)*min(s, 1.7)
    p0 = np.abs(V(x, 0, z) + (pr.normal(0, 3, (nj, 3))*[1, 0, 1])[j] + pr.normal(0, .5, (n, 3)))*[np.sign(x), 1, np.sign(z)]
    v = jd[j]*(jv[j]*r[0]**.7*np.choose(k, [1, .9, .55]))[:, None] + pr.normal(0, .5, (n, 3))*np.choose(k, [1, 1.5, 3])[:, None]
    PA.append(np.column_stack([p0, t0 + pr.random(nj)[j]*.5 + r[1]*.3, v, np.choose(k, [.45, .7, 1.6]),
                               np.choose(k, [.05 + .17*r[2]**2, .5 + .9*r[2], 1.5 + 2*r[2]]), np.choose(k, [3, 3, 4])*(.6 + .4*r[1]), np.choose(k, [.5, .13, .012])]))
vP = ctx.vertex_array(PR[2], [(ctx.buffer(np.concatenate(PA).astype('f4')), '4f 4f 3f', 'a', 'b', 'c')])
def bolt(seed, x, z):
    r = np.random.default_rng(seed); p = np.array([[x, 1000., z], [x + r.uniform(-200, 200), 0, z + r.uniform(-200, 200)]]); a = 110
    for _ in range(6):
        q = np.empty((len(p)*2 - 1, 3)); q[::2] = p; q[1::2] = (p[:-1] + p[1:])/2 + r.normal(0, a, (len(p) - 1, 3))*[1, .25, 1]; p = q; a *= .52
    A, B, w = [p[:-1]], [p[1:]], [np.ones(64)]
    for j in r.integers(8, 50, 3):
        m = r.normal(0, 12, 3); m[1] = -14; b = p[j] + np.cumsum(np.vstack([np.zeros(3), r.normal(m, 7, (14, 3))]), 0)
        A.append(b[:-1]); B.append(b[1:]); w.append(np.full(14, .3))
    A, B = np.concatenate(A), np.concatenate(B); return A, B, np.concatenate(w)*np.clip((950 - A[:, 1])/250, 0, 1)
BOLTS = {s: bolt(s, x, z) for _, x, z, _, s in LIGHTNING if s}

def camera(t, k):
    t0, t1, p0, p1, g0, g1, fov, fol = SHOTS[k][:8]
    u = (t - t0)/(t1 - t0); ro = lerp(p0, p1, u); tg = lerp(g0, g1, sm(sm(u)))
    if fol: ro[1] += .8*hpt(ro[0], ro[2], t)
    tg = tg + np.linalg.norm(tg - ro)*(.004*np.sin(t*V(1.3, 1.9, 1.1) + V(0, 1, 2)) + .012*sum(np.exp(3*(q - t)) for q in SHAKE if t >= q)*np.sin(t*V(31, 37, 29)))
    f = nrm(tg - ro); r = nrm(np.cross(f, V(0, 1, 0))); up = np.cross(r, f); a = (.012 + .025*fol)*np.sin(t*.7)
    return ro, np.stack([r*np.cos(a) + up*np.sin(a), up*np.cos(a) - r*np.sin(a), f], 1), 1/np.tan(np.radians(fov)/2)
def flash(t):
    for tl, x, z, s, b in LIGHTNING:
        if 0 <= t - tl < 1.2: return x, z, s*(sum(w*np.exp((o - t + tl)/.05) for o, w in STROKES if t - tl >= o) + .1*np.exp((tl - t)/.35)), b
    return 0, 0, 0, 0
def ocean(t, dt):
    re, im = fields(t)
    FOAM[:] = np.maximum(FOAM*np.exp(-dt/FDEC), np.clip((JT - jac(re, im))*3, 0, 1))
    tA.write(np.stack([LAM*im[0], re[0], LAM*re[1], FOAM], -1).astype('f4')); tA.build_mipmaps()
    tB.write(np.stack([im[1], re[2], LAM*im[2], LAM*re[3]], -1).astype('f4')); tB.build_mipmaps()
def frame(t, k):
    ro, M, foc = camera(t, k); fx, fz, fi, fb = flash(t); d = dawn(t); az = TAU*(t - 44.3)/8 + np.arctan2(33.4, -45.35)
    u = dict(uT=t, uRo=tuple(ro), uCam=tuple(M.T.ravel()), uFoc=foc, uBeam=(np.cos(az), 0, np.sin(az)), uFl=(fx, 650, fz, fi), uSun=(*nrm(V(.4, lerp(-.07, .03, d), -.92)), d),
             uStorm=storm(t), uFade=fade(t), uTit=(sm((t - 1.8)/1.5)*sm((7.2 - t)/1.5), sm((t - 60.5)/1.5)*sm((66 - t)/.7)), uNb=0, uBd=float(np.hypot(fx - ro[0], fz - ro[2])))
    if fb and fi > .02:
        A, B, w = BOLTS[fb]; a, b = [(p - ro) @ M for p in (A, B)]; k = (a[:, 2] > 1) & (b[:, 2] > 1); u['uNb'] = int(k.sum()); kd = np.zeros((2, 128, 4), 'f4')
        kd[0, :u['uNb']] = np.hstack([(q[k, :2]*[foc*RH/RW, foc]/q[k, 2:] + 1)*[RW/2, RH/2] for q in (a, b)]); kd[1, :u['uNb'], 0] = w[k]; tK.write(kd)
    for p in PR: U(p, **u)
    fO.use(); ctx.clear(0, 0, 0, 0); ctx.enable(moderngl.DEPTH_TEST); vO.render(); ctx.disable(moderngl.DEPTH_TEST); ctx.finish()
    fS.use(); vS.render(moderngl.TRIANGLE_STRIP); ctx.finish()
    fP.use(); ctx.enable(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE); ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; vP.render(moderngl.POINTS); ctx.disable(moderngl.BLEND)
    tH.build_mipmaps(); fbo.use(); vF.render(moderngl.TRIANGLE_STRIP)
    return np.frombuffer(fbo.read(components=3), 'u1')
def safe(t, k, S=[.5, np.zeros(1), 0]):  # Retry unstable or repeated frames until two results agree.
    c = time.time(); a = frame(t, k); d = time.time() - c
    if d > 3*S[0] + 1: S[2] = 3; print(f'stall {d:.1f}s at {t:.3f}s', file=sys.stderr, flush=True)
    if S[2] or abs(a.mean() - S[1].mean()) > 6 or (a == S[1]).all():
        S[2] = max(S[2] - 1, 0)
        for i in range(8):
            b = a; a = frame(t, k)
            if (a == b).all(): break
            print(f'redo {i} at {t:.3f}s', file=sys.stderr, flush=True)
    S[:2] = min(d, 2*S[0]), a; return a

mix = np.zeros((2, N_SAMPLES)); ar = np.random.default_rng(11); ta = np.arange(N_SAMPLES)/SR
span = lambda d: np.arange(int(round(d*SR)))/SR
ns = lambda n=N_SAMPLES: ar.standard_normal(n)
def filt(x, fc, btype='low'): return lfilter(*butter(2, np.asarray(fc)/(SR/2), btype=btype), x)
def put(x, t0, g=1, pan=.5):
    i = max(0, int(round(t0*SR))); n = max(0, min(len(x), N_SAMPLES - i))
    if n: mix[0, i:i+n] += x[:n]*g*(1 - pan); mix[1, i:i+n] += x[:n]*g*pan
def tone(m, d, det=.004, fc=700, a=1.5, r=2, vib=0):
    t = span(d); f = 440*2**((m - 69)/12)*(1 + vib*np.sin(TAU*5*t)*sm(t/2)); ph = np.cumsum(f)/SR
    return filt(sum(2*((ph*k) % 1) - 1 for k in (1 - det, 1 + det)), fc)*sm(t/a)*sm((d - t)/r)
CH = [(38, 45, 53, 57), (38, 45, 52, 57), (34, 41, 50, 53), (31, 38, 46, 50), (38, 45, 53, 57), (34, 41, 50, 58), (36, 43, 52, 55), (33, 40, 49, 52), (38, 45, 53, 57), (41, 48, 57, 60), (38, 45, 54, 57)]
LEAD = [62, 62, 65, 62, 69, 65, 67, 64, 62, 69, 74]
for b, ch in enumerate(CH):  # 6 s bars: Dm ... A ... D major at dawn
    g = .5 + .5*sm((b - 1)/4) - .25*(b > 7)
    for i, m in enumerate(ch): put(tone(m, 8, fc=500 + 90*b), b*6 - 1, .05*g, .3 + .13*i)
    put(np.sin(TAU*440*2**((ch[0] - 69)/12)*span(8))*sm(span(8)/2)*sm((8 - span(8))/2), b*6 - 1, .08*g)
    put(tone(LEAD[b], 6.5, .002, 1300, 1.2, 1.5, .006), b*6 - .5, .055*g*(b > 0), .6)
for t in np.arange(15, 50, 1.5): e = span(1.2); put(np.sin(TAU*(46*e - 3*np.exp(-e*20)))*np.exp(-e*5), t, .05 + .09*sm((t - 15)/20))
for i, m in enumerate((69, 74, 78, 81, 86)): e = span(5); put((np.sin(TAU*440*2**((m - 69)/12)*e) + .3*np.sin(TAU*880*2**((m - 69)/12)*e))*np.exp(-e*1.1)*sm(e/.02), 57 + 1.5*i, .05, .3 + .1*i)
for t0, g in ((2.6, .12), (38.4, .09)):  # foghorn
    e = span(3.4); f = 87.3*(1 - .22*sm((e - 2.7)/.6)); put(filt(sum(np.sin(TAU*k*np.cumsum(f)/SR)/k for k in range(1, 10)), 520)*sm(e/.3)*sm((3.4 - e)/.5), t0, g, .45)
for tl, x, z, s, b in LIGHTNING:  # thunder: crack + rolling rumble, delayed by distance
    e = span(9); dkm = np.hypot(x, z)/1000
    en = sum(a*np.exp(-np.maximum(e - o, 0)/k)*(e >= o) for o, a, k in zip(ar.uniform(0, 2.6, 7), ar.uniform(.3, 1, 7), ar.uniform(.5, 1.8, 7)))
    put((filt(ns(len(e)), 85)*4*en + filt(ns(len(e)), [70, 500], 'band')*1.6*np.exp(-e/1.3) + filt(ns(len(e)), [350, 4500], 'band')*(b > 0)*np.exp(-e/.13)*1.2)*sm(e/.03),
        tl + .3 + .45*dkm, s*.45, .5 + .3*np.sign(x)*min(dkm/3, 1))
e = span(2.8); ir = np.stack([ns(len(e))*np.exp(-e*2.3) for _ in (0, 1)])
mix += np.stack([fftconvolve(mix[c], ir[c])[:N_SAMPLES] for c in (0, 1)])*.011
st = 1 - .85*sm((ta - 50)/11); near = filt(sum(s[8]*((ta >= s[0]) & (ta < s[1])) for s in SHOTS), 2)
for c in (0, 1):  # decorrelated ambience: wind, rain, sea wash
    wind = filt(ns(), 160)*.55 + sum(filt(ns(), [f*.8, f*1.25], 'band')*(.4 + filt(ns(), .35)*60)**2*g for f, g in ((230, 2.2), (410, 1.6), (690, 1.1), (1150, .6)))
    rain = filt(ns(), 2200, 'high')*.04 + filt(ns(), [600, 1800], 'band')*.09
    sea = filt(ns(), [50, 500], 'band')*(.25 + .75*np.sin(TAU*ta/8.7 + c + filt(ns(), .2)*300)**2)*.55
    mix[c] += wind*st*(.6 + .4*near) + rain*sm(st*1.5 - .35)*(.5 + .7*near) + sea*(.35 + .65*st)*(.4 + .8*near)
for t0, x, z, s in IMPACTS:  # wave crashes, synced with the spray bursts
    e = span(4.5); g = min(s, 1.5)*float(np.interp(t0, ta[::SR//10], near[::SR//10]))
    put(filt(ns(len(e)), [110, 2600], 'band')*np.minimum(e/.06, 1)*np.exp(-e/.9) + filt(ns(len(e)), 3000, 'high')*np.exp(-((e - .7)/1.3)**2)*.45 + np.sin(TAU*44*e)*np.exp(-e/.3),
        t0, g*.25, .5 + x/200)
mix = np.tanh(mix*sm(ta/1.5)*sm((DUR - ta)/2)*1.25)
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (mix.T/peak*.6*32767).astype(np.int16))  # -4.4 dBFS: AAC encoding overshoots by up to 2.5 dB

for t in np.arange(-3, 0, .1): ocean(t, .1)
c0 = time.time()
for f in range(N_FRAMES):
    t = f/FPS; ocean(t, 1/FPS); k = max(i for i, s in enumerate(SHOTS) if s[0] <= t); ws = [(k, 1)]
    for j in (k, k + 1):
        if j < len(SHOTS) and abs(t - SHOTS[j][0]) < SHOTS[j][10]/2: u = sm(.5 + (t - SHOTS[j][0])/SHOTS[j][10]); ws = [(j - 1, 1 - u), (j, u)]
    sys.stdout.buffer.write(sum(w/SHOTS[j][9]*safe(t + i*.5/FPS/SHOTS[j][9], j) for j, w in ws for i in range(SHOTS[j][9])).round().astype('u1'))  # 180-degree shutter
    if f % 180 == 179: print(f'frame {f + 1}/{N_FRAMES} {time.time() - c0:.0f}s', file=sys.stderr, flush=True)
