import sys, moderngl, numpy as np
from math import sin, cos, pi, atan2, hypot, tan
from functools import lru_cache
from itertools import cycle
from numpy.linalg import norm, inv
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, lfilter
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d
from game import DT, T_GO, TAU, SEED, BOX, BC, BH, MECHS, CLS, play, clamp
W, H, FPS, DUR, SR = 1920, 1080, 60, 72, 44100
N_FRAMES = int(round(DUR*FPS)); N_SAMPLES = int(round(DUR*SR))
X, Y, Z, VX, VZ, YAW, AIM, PIT, HP, SH, HEAT, OH, PH, RK, RE, CHG, DASH, GND, ALIVE, OD = range(20)
S, PS, EV, MS = play(SEED); NT = len(S); A3 = lambda *v: np.array(v, float)
ramp = lambda t, a, b, c, d: clamp(min((t - a)/(b - a), (d - t)/(d - c)), 0, 1)

# time warp: slow motion around each kill; G = fractional sim tick shown at each frame
KILLS = [e for e in EV if e[1] == 'kill']; KT = [e[0] for e in KILLS]; spd = np.ones(NT)
for k, w, s in zip(KT, (.45, .45, .6), (.25, .25, .16)): spd[int(k - .3/DT):int(k + w/DT)] = s
spd = np.convolve(np.pad(spd, 48, 'edge'), np.ones(97)/97, 'valid'); FT = np.cumsum(DT/spd)
G = np.interp(np.arange(N_FRAMES)/FPS, FT, np.arange(NT)); GI = G.astype(int); a = (G - GI)[:, None, None]
ST = S[GI]*(1 - a) + S[np.minimum(GI + 1, NT - 1)]*a
K1, K2, K3 = FT[KT]; HERO = KILLS[2][4][0]; TEAM = MECHS[HERO][1]
EF = [[] for _ in range(N_FRAMES + 1)]
for e in EV: EF[np.searchsorted(G, e[0])].append(e)

# director: shot list (film t0, mode, subject, other) built around the kills, then a smoothed camera path
WT = {'fk': 1, 'fe': 6, 'dash': 8, 'jump': 6, 'hit': 1.5, 'sb': 8, 'oh': 10}
SHOTS = [(0, 'fly', 0, 1), (3.5, 'low', 0, 1), (5.2, 'low', 2, 3)]; t = T_GO; prev = -1; MODES = cycle('chase duel top chase duel chase top chase duel'.split())
for (k, _, v, _, (kl, _)), post in zip(KILLS, (3, 3, 4.6)):
    while t < FT[k] - 2.6:
        d = FT[k] - 2.6 - t; d = d if d < 6.5 else min(4.3, d/2); a, b = np.searchsorted(FT, (t, t + d)); m = (a + b)//2
        i = max(range(4), key=lambda i: sum(WT.get(e[1], 0) for e in EV if a <= e[0] < b and e[2] == i)*S[b, i, ALIVE]*(.5 if i == prev else 1))
        j = min((j for j in range(4) if MECHS[j][1] != MECHS[i][1] and S[a, j, ALIVE]), key=lambda j: norm(S[m, j, :3] - S[m, i, :3]))
        SHOTS.append((t, next(MODES), i, j)); t += d; prev = i
    SHOTS += [(FT[k] - 2.6, 'chase', kl, v), (FT[k] - 1.2, 'kill', v, kl)]; t = FT[k] + post
SHOTS.append((t, 'hero', HERO, HERO)); T_END = t

def seg3(a, b):
    d = b - a; d[d == 0] = 1e-9; t0, t1 = (BC - BH - .7 - a)/d, (BC + BH + .7 - a)/d
    lo, hi = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1); h = (lo < hi) & (hi > 0) & (lo < 1)
    return max(.15, lo[h].min() - .05) if h.any() else 1
def want(mode, i, j, u, f, f1, sd):
    a, b = ST[f, i], ST[f, j]; pa, pb = a[:3] + (0, 4.5, 0), b[:3] + (0, 4.5, 0); fw = A3(sin(a[AIM]), 0, cos(a[AIM])); d = pb - pa; L = norm(d) + 1e-6
    if mode == 'fly': an = .45 - .19*u; return A3(cos(an)*(100 - 9*u), 58 - 9*u, sin(an)*(100 - 9*u)), A3(0, 2, 0), 50
    if mode == 'low': e = ST[f1, i, :3] - ST[f1, j, :3]; return ST[f1, i, :3] + fw*10 + e/norm(e)*5 + (0, 1.3, 0), pa*.65 + pb*.35, 44
    if mode == 'chase': return pa - fw*12.5 + A3(-fw[2], 0, fw[0])*3.8*sd + (0, 2.8, 0), pa + fw*16 - (0, 1, 0), 54 + 8*(a[DASH] > 0)
    if mode == 'duel': return pa + d*.3 + A3(-d[2], 0, d[0])/L*sd*(L*.55 + 13) + (0, 3 + L*.1, 0), pa + d*.45, 46
    if mode == 'kill': an = atan2(d[0], d[2]) + sd - .28*u*np.sign(sd); return pa + A3(sin(an)*15, 1 + .5*u, cos(an)*15), pa*.85 + pb*.15, 40
    if mode == 'top': m = (ST[f, :, :3]*ST[f, :, ALIVE:ALIVE + 1]).sum(0)/ST[f, :, ALIVE].sum(); return m + (10*sd, 62, 30), m, 40
    an = a[AIM] + sd - .08*u*np.sign(sd); return pa + A3(sin(an)*(12 + .5*u), .5*u - 2.8, cos(an)*(12 + .5*u)), pa + (0, .5 + .15*u, 0), 42
TRW = {'kill': 1.3, 'land': .5, 'fe': .4, 'dash': .3, 'step': .3, 'fk': .25, 'sb': .5}
def side(mode, i, j, t0, f, f1):
    def sc(sd):
        tot = 9
        for g in range(f, f1 + 1, 20): p = want(mode, i, j, g/FPS - t0, g, f1, sd)[0]; o = ST[g, i, :3] + (0, 4.5, 0); tot = min(tot, seg3(o, p) + .2*seg3(p, ST[g, j, :3] + (0, 4.5, 0)))
        return tot
    return max({'kill': (.6, -.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6, 3.1), 'hero': (.8, -.8, .3, 1.4, -1.4, 2, -2, 2.6, -2.6, 3.1)}.get(mode, (1, -1)), key=sc)
PATH = []; CAMS = []; si = -1; tr = 0
for f in range(N_FRAMES):
    t = f/FPS; n = max(n for n, s in enumerate(SHOTS) if s[0] <= t); t0, mode, i, j = SHOTS[n]
    f1 = min(N_FRAMES, int(SHOTS[min(n + 1, len(SHOTS) - 1)][0]*FPS)) - 1; sd = side(mode, i, j, t0, f, f1) if n != si else sd; p, tg, fov = want(mode, i, j, t - t0, f, f1, sd)
    p[1] = max(p[1], .9)
    if n != si: cs, ct, fv, si = p, tg, fov, n
    cs = cs + (p - cs)*.12; ct = ct + (tg - ct)*.18; fv += (fov - fv)*.1; PATH.append((cs, ct, fv, n, ST[f, i, :3] + (0, 4.5, 0) if mode in ('chase', 'duel', 'kill', 'hero') else cs))
ray = lambda h: np.array([1 if o is c else seg3(o, c + (0, h[f], 0)) for f, (c, _, _, _, o) in enumerate(PATH)])   # clear fraction of the subject -> camera ray
lift = np.array([ray(np.full(N_FRAMES, h)) for h in (0, 6, 12)]); lift = 6.*np.argmax(lift + (lift > .45)*[[3], [2], [1]], 0); cut = np.array([p[3] for p in PATH])
for n in range(len(SHOTS)): m = cut == n; lift[m] = uniform_filter1d(maximum_filter1d(lift[m], 91), 91)
cf = uniform_filter1d(minimum_filter1d(ray(lift), 41), 31)   # crane over badly blocking cover, else pull in ahead of time: the camera never enters it
for f, (cs, ct, fov, n, o) in enumerate(PATH):
    cp = o + (cs + (0, lift[f], 0) - o)*cf[f]
    for e in EF[f]: tr = max(tr, (.6 if e[1] in ('hit', 'wall') and e[4][-2 if e[1] == 'hit' else 3] == 1 else TRW.get(e[1], 0))/(1 + norm(A3(*e[3]) - cp)**2/500))
    tr *= .93; r = np.cross(ct - cp, (0, 1, 0)); CAMS.append((cp, ct, fov, tr, n, r/norm(r)))

# audio: sfx bank placed at film time of every sim event (distance gain + pan from the camera), then score
rs = np.random.default_rng(11); mix = np.zeros((2, N_SAMPLES)); span = lambda d: np.arange(int(round(d*SR)))/SR
def filt(x, fc, bt='low'): return lfilter(*butter(2, np.array(fc)/(.5*SR), btype=bt), x)
def put(x, t0, g=1, pan=.5):
    i = max(0, int(round(t0*SR))); n = max(0, min(len(x), N_SAMPLES - i))
    if n: mix[0, i:i + n] += x[:n]*g*(1 - pan); mix[1, i:i + n] += x[:n]*g*pan
nz = lambda d: rs.uniform(-1, 1, len(span(d))); env = lambda d, r: np.exp(-span(d)*r); hump = lambda d: np.sin(pi*span(d)/d)**2
saw = lambda f, d: 2*(span(d)*f % 1) - 1; hz = lambda m: 440*2**((m - 69)/12)
def sw(d, f0, f1): return np.sin(TAU*np.cumsum(f0*(f1/f0)**(span(d)/d))/SR)
SFX = {'fk': (filt(nz(.16), (500, 3500), 'band')*env(.16, 40) + sw(.16, 150, 45)*env(.16, 28), .5),
       'fe': (sw(.5, 1200, 90)*env(.5, 7)*.6 + filt(nz(.5), 1800)*env(.5, 12) + sw(.5, 75, 38)*env(.5, 8), .9),
       'chg': (sw(1.1, 160, 1500)*span(1.1)**2*(1 + .4*np.sin(TAU*31*span(1.1))), .16),
       'boom': (sw(1.2, 85, 30)*env(1.2, 5) + filt(nz(1.2), 800)*env(1.2, 7), 1.2),
       'kill': (sw(3.2, 62, 24)*env(3.2, 1.6) + filt(nz(3.2), 450)*env(3.2, 2.2) + filt(nz(3.2)*(rs.random(len(span(3.2))) < .003)*9, 3000)*env(3.2, 1.4), 1.7),
       'hit0': (sum(np.sin(TAU*q*span(.14)) for q in (523, 1307, 2143, 3251))*env(.14, 42)*.3 + filt(nz(.14), 3000, 'high')*env(.14, 90)*.5, .5),
       'hit1': (sw(.22, 2600, 700)*np.sin(TAU*113*span(.22))*env(.22, 20), .4),
       'wall': (filt(nz(.12), 1600)*env(.12, 50) + sw(.12, 190, 80)*env(.12, 45)*.5, .35),
       'step': (sw(.22, 90, 38)*env(.22, 20) + filt(nz(.22), 500)*env(.22, 30)*.6, .55),
       'dash': (filt(nz(.6), (300, 2400), 'band')*hump(.6) + sw(.6, 55, 120)*hump(.6)*.5, .7),
       'land': (sw(.4, 75, 30)*env(.4, 11) + filt(nz(.4), 380)*env(.4, 16), 1),
       'oh': (np.sign(np.sin(TAU*932*span(1.2)))*(span(1.2) % .22 < .11)*(span(1.2) < .66)*.25 + filt(nz(1.2), 4000, 'high')*env(1.2, 3)*.5, .5),
       'sb': (sw(.5, 3400, 300)*env(.5, 8)*.5 + filt(nz(.5), 5000, 'high')*env(.5, 14)*.5, .7),
       'od': (sw(.9, 110, 880)*hump(.9) + sw(.9, 55, 110)*hump(.9), .6),
       'go': (filt(saw(87.3, 1.1) + saw(130.8, 1.1) + saw(174.6, 1.1) + saw(88.1, 1.1), 1400)*np.minimum(1, span(1.1)*30)*env(1.1, 2.2), .5)}
SFX['jump'] = SFX['dash']; SFX['sd'] = SFX['go']
for k, kind, i, p, q in EV:
    f = int(FT[k]*FPS)
    for name in (kind if kind != 'hit' else 'hit%d' % q[1], 'boom'*(kind == 'wall' and i == 1 or kind == 'hit' and q[0] == 1)):
        if name in SFX and f < N_FRAMES:
            x, g = SFX[name]; d = A3(*p) - CAMS[f][0]; L = norm(d) + 1e-6
            if spd[k] < .9: x = np.interp(np.arange(0, len(x), spd[k]), np.arange(len(x)), x)
            put(x, FT[k], 1.6*g if kind in ('go', 'sd') else 1.6*g/(1 + (L/25)**2), .5 + .4*(d @ CAMS[f][5])/L*(kind not in ('go', 'sd')))
B = T_GO/16; mus = np.zeros(N_SAMPLES + 8*SR); kick = sw(.3, 150, 40)*env(.3, 13); hat = filt(nz(.05), 7000, 'high')*env(.05, 80)
snr = filt(nz(.2), (900, 6000), 'band')*env(.2, 22) + sw(.2, 230, 150)*env(.2, 30)*.6; drum = sw(.5, 110, 50)*env(.5, 7)
def note(x, t0, g): i = int(t0*SR); mus[i:i + len(x)] += x*g
def pad(ms, d, fc): return filt(sum(saw(hz(m)*dt, d) for m in ms for dt in (1, 1.006)), fc)*np.minimum(1, span(d)*4)*np.minimum(1, (d - span(d))*3)
for b in range(int(DUR/B)):
    t = b*B; bar, q = divmod(b, 4); r = (38, 38, 34, 36)[bar % 4]; lv = 1 + (t > K1 + 3) + (t > K2 + 3)
    if t < T_GO:
        if b >= 8: note(drum, t, .4 + .04*b); note(drum, t + B/2, .5*(b >= 12))
    elif t < K3 - .6:
        note(kick, t, .9); note(snr, t, .5*(q % 2))
        if q == 0: note(pad((r + 12, r + 15, r + 19), 4*B, 700 + 300*lv), t, .035*lv)
        for s in range(4):
            tt = t + s*B/4; m = r + (0, 0, 12, 0, 0, 3, 0, 12, 0, 0, 10, 0, 7, 0, 5, 3)[q*4 + s]; d = B/4*.9
            note(hat, tt, (.14, .05, .22, .05)[s]*(lv > 1 or s % 2 == 0)); note(filt(saw(hz(m), d) + saw(hz(m)*1.007, d), 450 + 350*lv)*env(d, 9), tt, .3)
            if lv > 1: note(np.sin(TAU*hz(r + 24 + (0, 3, 7, 12, 7, 3, 10, 7)[(q*4 + s) % 8])*span(.2))*env(.2, 16), tt, .06*lv)
    elif t >= T_END and q == 0:
        note(pad((38, 50, 54, 57, 62, 66), 4*B, 1500), t, .06); note(drum, t, .9)
        for s in range(8): note(np.sin(TAU*hz((62, 66, 69, 74, 78, 81, 86, 90)[s])*span(.5))*env(.5, 6), t + s*B/2, .1)
mus[:int(T_GO*SR)] += filt(nz(T_GO), (400, 3000), 'band')*span(T_GO)**3/T_GO**3*.25
mus = mus[:N_SAMPLES] + filt(saw(36.7, DUR) + saw(36.9, DUR) + saw(73.6, DUR), 220)*.12
put(mus*(.3 + .7*np.interp(span(DUR), FT, spd)**2), 0, 1.4)
mix = np.tanh(mix/np.percentile(np.abs(mix), 99.9)*.9)*np.minimum(1, (DUR - span(DUR))/1.2); peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (mix.T/peak*.6*32767).astype(np.int16))

# geometry: one subdivided cube (morphed to cylinder/sphere/taper in the vertex shader), instanced
def TR(x, y, z): M = np.eye(4); M[:3, 3] = x, y, z; return M
def RX(a): c, s = cos(a), sin(a); return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.]])
def RY(a): c, s = cos(a), sin(a); return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]])
def RZ(a): c, s = cos(a), sin(a); return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]])
def SCL(x, y, z): return np.diag([x, y, z, 1.])
def look(p, t, roll=0):
    f = t - p; f = f/norm(f); r = np.cross(f, (0, 1, 0)); r /= norm(r); u = np.cross(r, f); r, u = r*cos(roll) + u*sin(roll), u*cos(roll) - r*sin(roll)
    M = np.eye(4); M[0, :3], M[1, :3], M[2, :3] = r, u, -f; M[:3, 3] = -M[:3, :3] @ p; return M
def rows(M, col, par, shp): n = len(M); return np.concatenate([M[:, :3].reshape(n, 12), np.broadcast_to(col, (n, 3)), np.broadcast_to(par, (n, 3)), np.broadcast_to(shp, (n, 2))], 1)
g = np.linspace(-1, 1, 9); u, v = [a.ravel() for a in np.meshgrid(g, g)]; i = np.arange(8); a = (i[:, None]*9 + i).ravel()
tri = np.concatenate([np.stack([a, a + 1, a + 10], 1), np.stack([a, a + 10, a + 9], 1)]).ravel(); CUBE = []
for ax in range(3):
    for sg in (-1, 1): q = np.zeros((81, 6)); q[:, ax] = q[:, 3 + ax] = sg; q[:, (ax + 1) % 3] = u; q[:, (ax + 2) % 3] = v; CUBE.append(q[tri])
MAT = [(.4, .45), (1, .4), (0, .9), (.4, .6), (.1, .6), (0, 1), (0, .8)]
ARENA = rows(np.array([TR(*b[:3]) @ RY(b[6]) @ RX(b[7]) @ SCL(*b[3:6]) for b in BOX]), BOX[:, 11:14], [(b[8], *MAT[int(b[8])]) for b in BOX], BOX[:, 9:11])

# mech: parts hung on a small skeleton (node, local matrix, colour key PSAMGETV, round, taper, class)
NODES = 'pel tor head aR aL thL shL ftL thR shR ftR'.split(); PARTS = []
def part(nd, x, y, z, hx, hy, hz, c, rnd=0, tap=0, rx=0, rz=0, sym=0, cls=2):
    for s in (1, -1)[:1 + sym]:
        PARTS.append((NODES.index(nd.replace('L', 'R') if s < 0 else nd), TR(s*x, y, z) @ RZ(s*rz) @ RX(rx) @ SCL(hx, hy, hz), 'PSAMGETV'.index(c), rnd, tap, cls))
part('pel', 0, 0, 0, 1.05, .45, .8, 'S'); part('pel', 0, -.2, .75, .5, .55, .22, 'P', tap=.35); part('pel', 1.2, -.05, 0, .45, .3, .45, 'M', 1, rz=pi/2, sym=1)
part('pel', 1.05, -.4, -.2, .12, .5, .7, 'A', sym=1); part('thL', 0, -.85, 0, .4, 1, .45, 'S', sym=1); part('thL', .12, -.75, .28, .55, .8, .5, 'P', tap=.3, sym=1)
part('shL', 0, 0, 0, .52, .38, .38, 'M', 1, rz=pi/2, sym=1); part('shL', 0, -.9, 0, .36, 1, .4, 'S', sym=1); part('shL', 0, -.95, -.3, .5, .8, .32, 'P', tap=-.35, sym=1)
part('shL', 0, -.45, .38, .28, .5, .12, 'A', sym=1); part('ftL', 0, -.18, .3, .55, .18, 1.05, 'S', sym=1); part('ftL', 0, .08, .55, .46, .2, .55, 'P', tap=.45, sym=1)
part('ftL', 0, 0, -.7, .3, .14, .35, 'M', sym=1); part('tor', 0, .2, 0, .75, .3, .65, 'M', 1); part('tor', 0, 1.25, .1, 1.45, .85, 1, 'P', tap=.22)
part('tor', 0, 1.15, 1.08, .85, .5, .16, 'A', rx=-.22); part('tor', 0, .72, 1.2, .55, .09, .06, 'G'); part('tor', 0, 1.35, -1.2, 1.15, .8, .5, 'S')
part('tor', .62, 1, -1.9, .38, .5, .38, 'M', 1, -.35, -pi/2, sym=1); part('tor', .62, 1, -2.42, .27, .04, .27, 'T', 1, rx=pi/2, sym=1)
part('tor', 2, 1.8, 0, .72, .55, .95, 'P', tap=.3, sym=1, cls=0); part('tor', 2, 2.38, 0, .45, .05, .7, 'G', sym=1, cls=0)
part('tor', 2.1, 1.85, 0, .9, .7, 1.15, 'P', tap=.25, sym=1, cls=1); part('tor', 2.1, 2.85, -.3, .7, .32, .7, 'S', tap=.4, sym=1, cls=1)
part('tor', 1.2, 2.3, .55, .3, .25, .5, 'A', sym=1, cls=1); part('tor', 2.1, 1.6, 1.2, .5, .3, .06, 'G', sym=1, cls=1); part('tor', .95, 2.9, -1, .035, .9, .035, 'M')
part('head', 0, 0, 0, .5, .36, .55, 'S', tap=.25); part('head', 0, 0, .52, .42, .09, .08, 'V'); part('head', 0, .34, -.1, .16, .14, .5, 'P')
part('aR', -.3, -.6, 0, .36, .75, .42, 'S'); part('aR', -.3, -1.1, 1, .48, .5, 1.35, 'S'); part('aR', -.3, -.62, .7, .34, .14, .9, 'P')
part('aR', -.5, -1.1, 3, .13, .95, .13, 'M', 1, rx=pi/2); part('aR', -.1, -1.1, 3, .13, .95, .13, 'M', 1, rx=pi/2); part('aR', -.3, -1.75, .6, .42, .3, .42, 'M', 1, rz=pi/2)
part('aL', .3, -.6, 0, .36, .75, .42, 'S'); part('aL', .3, -1.1, .9, .5, 1.2, .5, 'P', 1, rx=pi/2); part('aL', .3, -1.1, 2.6, .34, .6, .34, 'M', 1, .45, pi/2)
for z in (1.3, 1.75, 2.2, 3.22): part('aL', .3, -1.1, z, .6 - .4*(z > 3), .07, .6 - .4*(z > 3), 'E', 1, rx=pi/2)
MP = [[np.array(c) for c in zip(*[(p[0], p[1], p[2], p[3:5]) for p in PARTS if p[5] in (2, c)])] for c in (0, 1)]
KMAT = np.array([(0, .45, .42), (0, .8, .5), (0, .2, .5), (1, 1, .38)] + [(5, 0, 1)]*4); TCOL = [(.75, .17, .03), (.03, .27, .4)]; GLOW = np.array([(1, .36, .06), (.06, .5, 1)])
def mech(s, i):
    _, tm, c = MECHS[i]; air = 1 - s[GND]; w = min(1, hypot(s[VX], s[VZ])/4)*s[GND]; k = 1 + .1*c; legs = []
    for o in (0, pi):
        hip = -.55 + w*.5*sin(s[PH] + o) - air*.3; knee = 1.1 + w*.6*max(0, cos(s[PH] + o)) + air*.45
        legs.append((hip, knee, 1.7*cos(hip) + 1.8*cos(hip + knee) + .36))
    root = TR(s[X], s[Y] + k*max(l[2] for l in legs), s[Z]) @ RY(s[YAW]) @ SCL(k, k, k); vf = s[VX]*sin(s[AIM]) + s[VZ]*cos(s[AIM]); vs = s[VX]*cos(s[AIM]) - s[VZ]*sin(s[AIM])
    tor = root @ TR(0, .5, 0) @ RY(s[AIM] - s[YAW]) @ RX(vf*.012 - .3*s[PIT] - .05*s[RK] - .1*s[RE]) @ RZ(-vs*.012); arm = RX(-s[PIT])
    N = [root, tor, tor @ TR(0, 2.3, .3), tor @ TR(-2, 1.5, 0) @ arm @ TR(0, 0, -.4*s[RK]), tor @ TR(2, 1.5, 0) @ arm @ TR(0, 0, -.6*s[RE])]
    for sg, (hip, knee, _) in zip((1, -1), legs): th = root @ TR(sg*1.2, -.05, 0) @ RX(hip); sh = th @ TR(0, -1.7, 0) @ RX(knee); N += [th, sh, sh @ TR(0, -1.8, 0) @ RX(-hip - knee)]
    idx, loc, key, shp = MP[c]; gl = GLOW[tm]
    col = np.array([TCOL[tm], (.06, .065, .075), (.6, .58, .54), (.32, .32, .34), gl*3, gl*(.2 + 12*s[CHG]**2), A3(3, 7, 14)*max(min(1, s[DASH]*12), air), gl*5])
    return np.array(N)[idx] @ loc, col[key], KMAT[key], shp, N

# fx: particles (pos vel age life s0 s1 kind seed rgb drag grav), rigid chunks (casings, debris), transient lights
PT = np.zeros((0, 17)); CH = np.zeros((0, 29)); LIGHTS = []; WRECK = []; SCORCH = [[0, 0, 1, 0] for _ in range(6)]; SHOCK = [[0, 0, 0, 9], [0, 0, 0, 9]]; fr = np.random.default_rng(3)
def emit(n, kind, p, v, vs, life, s0, s1, col, drag=1, grav=0, ps=0):
    global PT
    a = np.zeros((n, 17)); a[:, :3] = p + fr.normal(size=(n, 3))*ps; a[:, 3:6] = v + fr.normal(size=(n, 3))*vs; a[:, 7] = life*fr.uniform(.6, 1.2, n)
    a[:, 8:17] = s0, s1, kind, 0, *col, drag, grav; a[:, 11] = fr.random(n); PT = np.vstack([PT, a])
def chunk(M, col, mat, shp, v, w, rad):
    global CH
    n = len(M); a = np.zeros((n, 29)); a[:, :3] = M[:, :3, 3]; a[:, 3:6] = v; ax = fr.normal(size=(n, 3)); a[:, 6:9] = ax/norm(ax, axis=1)[:, None]
    a[:, 10] = w; a[:, 11] = rad; a[:, 12:21] = M[:, :3, :3].reshape(n, 9); a[:, 21:24] = col; a[:, 24:27] = mat; a[:, 27:29] = shp; CH = np.vstack([CH, a])
def light(p, r, c, life=1e-9): LIGHTS.append([p, r, c, life, life])
def boom(p, c, s):
    q = s**.5; emit(int(14*s), 0, p, (0, 3*q, 0), 4*q, .55*q, .8*q, 2.6*q, c, 2, 2, .6*q); emit(int(5*s), 1, p, (0, 2.5, 0), 2.5*q, 1.6*q, 1.2*q, 4.5*q, (.12, .11, .1), 1, 1.2, .8*q)
    emit(int(26*s), 2, p, (0, 5, 0), 13*s**.5, .7, .05, .05, c*10 + (3, 2, 1), 1, -25); emit(1, 3, p, 0, 0, .07*q, 4*q, 6*q, c*4)
    emit(1, 5, (p[0], .15, p[2]), 0, 0, .5*s**.5, 9*s, 9*s, c*2 + .6); light(p, 24*q, c*3*s, .3*q); SHOCK.insert(0, [*p, 0]); SHOCK.pop()
    if p[1] < 5 or s > 2: SCORCH.insert(0, [p[0], p[2], 2.6*s**.8, 1]); SCORCH.pop()
def fx(e):
    k, kind, i, p, q = e; p = A3(*p); s = S[k, i]; c = GLOW[MECHS[i][1]]; DUST = (.4, .35, .29)
    if kind == 'fk':
        q = A3(*q); emit(1, 6, p, 0, 0, .05, 1.5, 1.5, (10, 6, 2)); emit(1, 1, p + q*.5, q*4, .6, .5, .3, 1.3, (.5, .5, .5), 2, 1); light(p, 16, A3(9, 5, 1.8), .05)
        chunk((TR(*(p - q*2.6)) @ SCL(.07, .2, .07))[None], (.8, .55, .2), (1, 1, .3), (1, 0), np.cross(q, (0, 1, 0))*fr.uniform(3, 6) + (s[VX], fr.uniform(3, 6), s[VZ]), 18, .08)
    elif kind == 'fe': emit(1, 3, p, 0, 0, .14, 3, 3, c*8); emit(10, 2, p, A3(*q)*14, 6, .3, .05, .05, c*10, 2, -9); light(p, 30, c*40, .15)
    elif kind == 'hit':
        if q[1]: emit(1, 4, s[:3] + (0, 3.8, 0), 0, 0, .28, 4.8, 5, c*(.5 + q[0])); emit(5, 2, p, 0, 7, .25, .04, .04, c*8, 2, -15)
        else: emit(8, 2, p, 0, 9, .4, .04, .04, (9, 5, 1.5), 1.5, -25); emit(1, 3, p, 0, 0, .08, 1.2, 1.2, (8, 5, 2))
        if q[0]: boom(p, GLOW[1 - MECHS[i][1]], 1)
    elif kind == 'wall':
        n = -A3(*q[:3])/norm(q[:3])
        if i: boom(p, GLOW[int(q[4])], 1)
        else: emit(6, 2, p, n*5, 6, .35, .04, .04, (8, 5, 2), 1.5, -25); emit(2, 1, p, n*2, 1, .7, .4, 1.6, (.45, .42, .4), 2, .5)
    elif kind in ('dash', 'jump', 'land'): emit(10, 1, p + (0, .4, 0), 0, 3, 1, .8, 3, DUST, 1.5, .6, 1); emit(1, 5, p + (0, .15, 0), 0, 0, .5, 6, 6, DUST)
    elif kind == 'step': emit(2, 1, p + (0, .2, 0), 0, 1, .7, .5, 1.6, DUST, 2, .4, .6)
    elif kind == 'oh': emit(14, 1, p, (0, 4, 0), 2.5, 1.4, .8, 3.5, (.9, .9, .9), 1, 1, .8); emit(12, 2, p, 0, 8, .5, .04, .04, (9, 6, 2), 1, -20)
    elif kind == 'sb': emit(1, 4, p, 0, 0, .5, 5, 7.5, c*2.5); emit(24, 2, p, 0, 12, .5, .05, .05, c*9, 1.5, -12); emit(1, 3, p, 0, 0, .2, 5, 5, c*3)
    elif kind == 'od': emit(1, 5, p + (0, .2, 0), 0, 0, .9, 14, 14, c*6); emit(1, 3, p + (0, 4, 0), 0, 0, .5, 12, 12, c*2.5); light(p + (0, 4, 0), 30, c*30, .5)
    elif kind == 'kill':
        boom(p, A3(1, .8, .6), 3.2); M, col, mat, shp, _ = mech(S[k - 1, i], i); d = M[:, :3, 3] - p + (0, 1, 0); em = mat[:, :1] == 5
        chunk(M, np.where(em, .03, col*.3), np.where(em, (1, 1, .5), mat), shp, d/norm(d, axis=1)[:, None]*fr.uniform(5, 20, (len(M), 1)) + (0, 6, 0), fr.uniform(3, 12, len(M)), .35); WRECK.append(p*(1, 0, 1))
def cont(s, i, N, dt):
    p = s[:3]; c = GLOW[MECHS[i][1]]; h = s[HP]/CLS[MECHS[i][2]][0]
    if s[DASH] > 0 or s[GND] < .5:
        for sx in (-.62, .62):
            q = (N[1] @ (sx, 1, -2.5, 1))[:3]; emit(fr.poisson(140*dt), 0, q, (0, 6*s[GND] - 6, 0) - N[1][:3, 2]*14, 2, .16, .45, .1, (.5, .8, 1.6), 3)
        light(q, 14, A3(3, 6, 12)*max(min(1, s[DASH]*12), 1 - s[GND]))
        if s[Y] < 3: emit(fr.poisson(40*dt), 1, p + (0, .3, 0), 0, 3, .9, .8, 2.8, (.5, .43, .35), 1.5, .5, 1)
    if s[OH] > .5: emit(fr.poisson(40*dt), 1, p + (0, 5.5, 0), (0, 4, 0), 1.5, 1.2, .6, 2.6, (.9, .9, .9), 1, 1, .8)
    if h < .5: emit(fr.poisson(20*dt), 1, p + (0, 5, 0), (0, 3, 0), 1, 1.4, .5, 2.4, (.1, .1, .1), .8, 1.5, .5)
    if h < .25: emit(fr.poisson(25*dt), 2, p + (0, 4.5, 0), 0, 7, .4, .04, .04, (9, 5, 1.5), 1, -25, .8); emit(fr.poisson(14*dt), 0, p + (0, 4.6, 0), (0, 3, 0), 1, .4, .5, 1.1, (1, 1, 1), 1, 3, .7)
    if s[CHG] > 0: q = (N[4] @ (.3, -1.1, 3.4, 1))[:3]; emit(1, 3, q, 0, 0, 1e-9, .8 + 2.2*s[CHG], 1, c*8*s[CHG]); light(q, 12, c*14*s[CHG])
    if s[OD] > .5: emit(fr.poisson(25*dt), 2, p + (0, 2, 0), (0, 7, 0), 1.2, .6, .05, .05, c*7, .5, 0, 1.6)

# HUD (PIL, premultiplied RGBA)
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans%s-Bold.ttf'; TC = [(255, 128, 40), (60, 200, 255)]; TN = ['EMBER', 'BOREAL']; WH = (235, 238, 240); GR = (170, 170, 170)
font = lru_cache(None)(lambda sz, nar: ImageFont.truetype(FONT % ('Narrow'*nar), sz)); rgba = lambda c, a=1: (*(int(v*a) for v in c), int(255*a))
BANNERS = [(T_GO, 'ENGAGE', 'ELIMINATION · ROUND 1', WH), (K1 + 3.1, 'FIRST BLOOD', f'{MECHS[KILLS[0][4][0]][0]} DESTROYS {MECHS[KILLS[0][2]][0]}', TC[1 - TEAM]),
           (K1 + 5.8, 'LAST STAND', f'{MECHS[HERO][0]} · OVERDRIVE ONLINE · 1 v 2', TC[TEAM]), (K2 + 3.1, 'MATCH POINT', '1 v 1', WH)] + [(FT[e[0]], 'SUDDEN DEATH', 'SHIELD REGEN OFFLINE', (255, 70, 50)) for e in EV if e[1] == 'sd']
def hud(f, vp):
    t = f/FPS; st = ST[f]; im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); _, mode, ci, _ = SHOTS[CAMS[f][4]]
    def tx(x, y, s, sz, c=WH, a=1, an='la', nar=1):
        d.text((x + 2, y + 2), s, font=font(sz, nar), fill=rgba((0, 0, 0), .7*a), anchor=an); d.text((x, y), s, font=font(sz, nar), fill=rgba(c, a), anchor=an)
    def bar(x, y, w, h, v, c, a): d.rectangle((x, y, x + w, y + h), fill=rgba((0, 0, 0), .55*a)); d.rectangle((x, y, x + w*clamp(v, 0, 1), y + h), fill=rgba(c, a))
    lb = 104*max(ramp(t, -1, 0, 6.3, 7), ramp(t, T_END - .8, T_END, DUR, DUR + 1), *(ramp(t, k - 1.4, k - 1, k + 2.2, k + 2.8) for k in (K1, K2, K3)))
    e = ramp(t, T_END + 1.2, T_END + 2, DUR, DUR + 1); a = ramp(t, 6.4, 7, T_END + .4, T_END + 1.2)
    d.rectangle((0, lb, W, H - lb), fill=rgba((0, 0, 0), .55*e)); d.rectangle((0, 0, W, lb), fill=(0, 0, 0, 255)); d.rectangle((0, H - lb, W, H), fill=(0, 0, 0, 255))
    if a > 0:
        for tm in (0, 1):
            x0 = 44 if tm == 0 else W - 484; tx(x0, 24, 'TEAM ' + TN[tm], 34, TC[tm], a)
            for r, i in enumerate((2*tm, 2*tm + 1)):
                s = st[i]; y = 72 + r*58; hp, shm = CLS[MECHS[i][2]][:2]; tx(x0, y, MECHS[i][0], 30, WH if s[ALIVE] > 0 else GR, a)
                if s[ALIVE] > 0:
                    bar(x0 + 110, y + 1, 330, 5, s[SH]/shm, (130, 225, 255), a); bar(x0 + 110, y + 8, 330, 17, s[HP]/hp, TC[tm], a)
                    bar(x0 + 110, y + 27, 330, 6, s[HEAT]/100, (255, 50, 30) if s[OH] > .5 and f//6 % 2 else (255, 200, 70), a)
                else: tx(x0 + 110, y + 2, 'DESTROYED', 26, (255, 70, 50), a)
                q = vp @ (s[X], s[Y] + 9.4, s[Z], 1)
                if s[ALIVE] > 0 and q[3] > 1 and lb < 50:
                    x, y = (q[0]/q[3]*.5 + .5)*W, (.5 - q[1]/q[3]*.5)*H; tx(x, y - 34, MECHS[i][0], 24, TC[tm], a, 'ma')
                    bar(x - 42, y - 6, 84, 3, s[SH]/shm, (130, 225, 255), a); bar(x - 42, y - 1, 84, 7, s[HP]/hp, TC[tm], a)
        ck = clamp(G[f]*DT, T_GO, KT[2]*DT) - T_GO; tx(W/2, 26, f'{int(ck//60)}:{ck % 60:04.1f}', 46, WH, a, 'ma'); tx(W/2, 96, 'vs', 28, GR, a, 'ma')
        for tm in (0, 1): tx(W/2 - 70 + 140*tm, 82, str(int((st[2*tm:2*tm + 2, ALIVE] > 0).sum())), 56, TC[tm], a, 'ma')
        for r, (k, _, v, _, (kl, pt)) in enumerate(KILLS):
            b = a*ramp(t, FT[k], FT[k] + .2, FT[k] + 6, FT[k] + 7); y = 206 + r*46
            if b > 0:
                d.rectangle((W - 484, y, W - 44, y + 40), fill=rgba((0, 0, 0), .5*b)); tx(W - 470, y + 4, MECHS[kl][0], 30, TC[MECHS[kl][1]], b)
                tx(W - 264, y + 9, ('AUTOCANNON', 'PLASMA LANCE')[pt], 22, WH, b, 'ma'); tx(W - 58, y + 4, MECHS[v][0], 30, TC[MECHS[v][1]], b, 'ra')
        if mode in ('chase', 'duel'):
            s = st[ci]; x, y = 60, H - 200; tm = MECHS[ci][1]; tx(x, y, 'CAM  ' + MECHS[ci][0] + '   OVERDRIVE'*int(s[OD] > .5), 34, TC[tm], a)
            for r, (lab, v, c) in enumerate(((f'HULL {s[HP]:.0f}', s[HP]/CLS[MECHS[ci][2]][0], TC[tm]), ('OVERHEAT' if s[OH] > .5 else f'HEAT {s[HEAT]:.0f}%', s[HEAT]/100, (255, 60 + 140*(s[OH] < .5), 50)), ('PLASMA', s[CHG], (255, 255, 255)))):
                tx(x, y + 46 + 34*r, lab, 26, c if r == 1 else WH, a); bar(x + 150, y + 50 + 34*r, 300, 18, v, c, a)
        if spd[GI[f]] < .7: tx(W - 60, H - 160, f'KILL CAM   x{spd[GI[f]]:.2f}', 34, (255, 230, 120), a, 'ra')
    for t0, s, sub, c in BANNERS:
        b = ramp(t, t0, t0 + .25, t0 + 1.9, t0 + 2.4)
        if b > 0: tx(W/2, 250 - 20*(1 - b), ' '.join(s), 96, c, b, 'ma'); d.rectangle((W/2 - 300*b, 366, W/2 + 300*b, 370), fill=rgba(c, b)); tx(W/2, 384, sub, 36, WH, b, 'ma')
    b = ramp(t, .3, 1, 2.9, 3.5)
    if b > 0:
        tx(W/2, 380, 'S L A G   C I R C U I T', 150, WH, b, 'ma', 0); d.rectangle((W/2 - 420*b, 560, W/2 + 420*b, 566), fill=rgba(TC[0], b))
        tx(W/2, 590, '2 v 2  MECH ELIMINATION  ·  FOUNDRY RUINS', 46, WH, b, 'ma')
    for tm, t0 in ((0, 3.6), (1, 5.3)):
        b = ramp(t, t0, t0 + .3, t0 + 1.3, t0 + 1.6); x = 140 if tm == 0 else W - 140; an = 'lr'[tm] + 'a'
        if b > 0: tx(x, H - 330, 'TEAM ' + TN[tm], 100, TC[tm], b, an); tx(x, H - 214, f'{MECHS[2*tm][0]} · STRIKER      {MECHS[2*tm + 1][0]} · BULWARK', 40, WH, b, an)
    if e > 0:
        tx(W/2, 190, 'V I C T O R Y', 150, TC[TEAM], e, 'ma', 0); tx(W/2, 372, f'TEAM {TN[TEAM]}  ·  {MECHS[HERO][0]} LAST MECH STANDING  ·  1 v 2 CLUTCH', 44, WH, e, 'ma')
        for c, lab in enumerate(('MECH', 'SHOTS', 'HITS', 'ACC', 'DAMAGE', 'KILLS')): tx(480 + 190*c, 480, lab, 30, GR, e, 'ma')
        for r, m in enumerate(MS):
            n = m.st[0] + m.st[1]
            for c, lab in enumerate((m.name, n, m.st[2], f'{100*m.st[2]/n:.0f}%', f'{m.st[3]:.0f}', m.st[4])): tx(480 + 190*c, 530 + 54*r, str(lab), 38, TC[m.team] if c == 0 else WH, e, 'ma')
    return im.tobytes()

# GL: shadow map -> HDR PBR mesh pass (2x supersampled) -> sky/AO/fog -> particles -> bloom -> grade + HUD
ctx = moderngl.create_standalone_context(backend='egl'); RW, RH = 2*W, 2*H; SRC = open('scene.glsl').read()
def prog(p): h = f'#version 330\n#define P {p}\n'; return ctx.program(vertex_shader=h + '#define VERT\n' + SRC, fragment_shader=h + SRC)
def U(pr, **kw):
    for k, v in kw.items():
        if k in pr: pr[k].write(np.ascontiguousarray(v, 'f4').tobytes()) if isinstance(v, np.ndarray) else setattr(pr[k], 'value', v)
PR = [prog(i) for i in range(6)]; texA, texB = [ctx.texture((RW, RH), 4, dtype='f2') for _ in 'ab']; texD = ctx.depth_texture((RW, RH)); texD.compare_func = ''
texD.filter = moderngl.NEAREST, moderngl.NEAREST; texS = ctx.depth_texture((4096, 4096)); bl = [ctx.texture((W//2, H//2), 4, dtype='f2') for _ in 'ab']; hudT = ctx.texture((W, H), 4)
fboA, fboB, fboS, out = ctx.framebuffer([texA], texD), ctx.framebuffer([texB]), ctx.framebuffer(depth_attachment=texS), ctx.simple_framebuffer((W, H), components=3)
fboL = [ctx.framebuffer([x]) for x in bl]; vbo = ctx.buffer(np.concatenate(CUBE).astype('f4')); ibo = ctx.buffer(reserve=6000*80); pbo = ctx.buffer(reserve=20000*52)
quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4'))
mesh = [ctx.vertex_array(PR[i], [(vbo, '3f 3f', 'p', 'nf'), (ibo, '4f 4f 4f 3f 3f 2f/i', 'm0', 'm1', 'm2', 'col', 'par', 'shp')], skip_errors=True) for i in (0, 1)]
spr = ctx.vertex_array(PR[3], [(quad, '2f', 'p'), (pbo, '4f 4f 2f 3f/i', 'pc', 'pv', 'pk', 'col')]); fs = {i: ctx.simple_vertex_array(PR[i], quad, 'p') for i in (2, 4, 5)}
SUN = A3(-.62, .44, -.5); SUN /= norm(SUN); LVP = np.diag([1/95, 1/95, -1/200, 1.]) @ look(SUN*300, A3(0, 0, 0)); LVP[2, 3] -= 1.5
for i in range(6): U(PR[i], SUN=tuple(SUN), LVP=LVP.T, SH=0, A=0, D=1, BL=1, HUD=2)
gp = 0
for f in range(N_FRAMES):
    t = f/FPS; dt = (G[f] - gp)*DT; gp = G[f]; st = ST[f]; cp, ct, fov, tr, _, _ = CAMS[f]; sh = tr*tr; ph = t*TAU
    PT[:, 6] += dt; PT = PT[PT[:, 6] < PT[:, 7]]; PT[:, :3] += PT[:, 3:6]*dt; PT[:, 3:6] *= np.exp(-PT[:, 15:16]*dt); PT[:, 4] += PT[:, 16]*dt
    b = PT[:, 1] < .05; PT[b, 1] = .05; PT[b, 4] *= -.4; mv = CH[:, 10] != 0; CH[mv, 4] -= 30*dt; CH[mv, :3] += CH[mv, 3:6]*dt; CH[mv, 9] += CH[mv, 10]*dt
    b = mv & (CH[:, 1] < CH[:, 11]); CH[b, 1] = CH[b, 11]; CH[b, 3:6] *= (.6, -.35, .6); CH[b, 10] *= .6; b &= np.abs(CH[:, 4]) < 1.2; CH[b, 3:6] = 0; CH[b, 10] = 0
    for l in LIGHTS: l[3] -= dt
    LIGHTS = [l for l in LIGHTS if l[3] > 0]
    for s in SHOCK: s[3] += dt
    for s in SCORCH: s[3] *= .5**dt
    for e in EF[f]: fx(e)
    inst = [ARENA]
    for i in range(4):
        if st[i, ALIVE] > 0: M, col, mat, shp, N = mech(st[i], i); inst.append(rows(M, col, mat, shp)); cont(st[i], i, N, dt)
    for w in WRECK:
        emit(fr.poisson(50*dt), 0, w + (0, 1, 0), (0, 5, 0), 1.2, .7, 1.2, .4, (1, 1, 1), 1, 4, 1.1); emit(fr.poisson(14*dt), 1, w + (0, 2.5, 0), (1.5, 5, .5), 1, 4, 1.5, 6, (.08, .08, .08), .5, 1.5, .8)
        light(w + (0, 2, 0), 20, A3(6, 2.5, .6)*fr.uniform(.6, 1))
    for q in PS[GI[f]]:
        v = q[3:6]; p = q[:3] + v*DT*(G[f] - GI[f]); pl = q[6] == 1; c = GLOW[int(q[7])]
        inst.append(rows((TR(*p) @ RY(atan2(v[0], v[2])) @ RX(-atan2(v[1], hypot(v[0], v[2]))) @ (SCL(.42, .42, .8) if pl else TR(0, 0, -1.2) @ SCL(.06, .06, 1.3)))[None], c*14 if pl else (14, 8, 3), (5, 0, 1), (2*pl, 0)))
        if pl: emit(1, 3, p, 0, 0, 1e-9, 2.6, 1, c*5); emit(fr.poisson(70*dt), 3, p, 0, 1, .25, .55, .1, c*4); light(p, 18, c*22)
    n = len(CH); M = np.zeros((n, 4, 4)); K = np.cross(np.eye(3), CH[:, None, 6:9]); th = CH[:, 9, None, None]; M[:, :3, 3] = CH[:, :3]
    M[:, :3, :3] = (np.eye(3) + np.sin(th)*K + (1 - np.cos(th))*(K @ K)) @ CH[:, 12:21].reshape(n, 3, 3)
    inst = np.concatenate(inst + [rows(M, CH[:, 21:24], CH[:, 24:27], CH[:, 27:29])]).astype('f4'); d = ((inst[:, [3, 7, 11]] - cp)**2).sum(1); d[0] = 1e9; inst = inst[np.argsort(d)]; ibo.write(inst)
    V = look(cp + A3(sin(ph*7.3), sin(ph*9.1 + 1), sin(ph*6.7 + 2))*sh*.35, ct + A3(sin(ph*8.3 + 3), sin(ph*10.7 + 4), sin(ph*7.9 + 5))*sh*.6, sin(ph*5.3)*sh*.03)
    pj = 1/tan(fov*pi/360); VP = np.array([[pj*H/W, 0, 0, 0], [0, pj, 0, 0], [0, 0, -1500.5/1499.5, -1500/1499.5], [0, 0, -1, 0]]) @ V
    L = sorted(LIGHTS, key=lambda l: -l[2].sum()*l[3]/l[4])[:12]; LP = np.ones((12, 4)); LC = np.zeros((12, 4))
    for j, l in enumerate(L): LP[j] = *l[0], l[1]; LC[j, :3] = l[2]*l[3]/l[4]
    u = PT[:, 6]/PT[:, 7]; pi_ = np.c_[PT[:, :3], PT[:, 8] + (PT[:, 9] - PT[:, 8])*u, PT[:, 3:6], u, PT[:, 10:15]][np.argsort((PT[:, :3] - cp) @ V[2, :3])].astype('f4'); pbo.write(pi_)
    SW = np.zeros((2, 4))
    for j, s in enumerate(SHOCK): q = VP @ (*s[:3], 1); SW[j] = q[0]/q[3]*.5 + .5, q[1]/q[3]*.5 + .5, 30*s[3]*pj/2/abs(q[3]), .035*max(0, 1 - s[3]/.8)*(q[3] > 0)
    for pr in PR: U(pr, VP=VP.T, IVP=inv(VP).T, CAM=tuple(V[:3, :3].T @ -V[:3, 3]), CR=tuple(V[0, :3]), CU=tuple(V[1, :3]), T=t, PRJ=RH*.5*pj, LP=LP, LC=LC, NL=len(L), SC=np.array(SCORCH), SW=SW,
                     RES=((RW, RH), (W//2, H//2), (W, H))[(pr is PR[4]) + 2*(pr is PR[5])], FADE=ramp(t, 0, .6, DUR - .9, DUR - .1), CA=.002 + .012*sh)
    ctx.enable(moderngl.DEPTH_TEST); fboS.use(); fboS.clear(depth=1); mesh[0].render(instances=len(inst))
    fboA.use(); fboA.clear(depth=1); texS.use(0); mesh[1].render(instances=len(inst))
    ctx.disable(moderngl.DEPTH_TEST); fboB.use(); texA.use(0); texD.use(1); fs[2].render(moderngl.TRIANGLE_STRIP)
    ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; spr.render(moderngl.TRIANGLE_STRIP, instances=len(pi_)); ctx.disable(moderngl.BLEND)
    texB.build_mipmaps(); fboL[0].use(); texB.use(0); U(PR[4], DIR=(2/W, 0), LOD=2., TH=1.); fs[4].render(moderngl.TRIANGLE_STRIP)
    fboL[1].use(); bl[0].use(0); U(PR[4], DIR=(0, 2/H), LOD=0., TH=0.); fs[4].render(moderngl.TRIANGLE_STRIP); bl[1].build_mipmaps()
    out.use(); texB.use(0); bl[1].use(1); hudT.write(hud(f, VP)); hudT.use(2); fs[5].render(moderngl.TRIANGLE_STRIP)
    sys.stdout.buffer.write(out.read(components=3))
    if f % 180 == 0: print(f'frame {f}/{N_FRAMES}', file=sys.stderr, flush=True)
