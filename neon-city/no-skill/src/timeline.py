"""Shared timeline: hero car flight path, car orientation, camera shots.
Everything is a pure function of time so every frame can be rendered independently.
World: x east, y up, z north. Units: metres, seconds."""
import numpy as np
from scipy.interpolate import CubicSpline

FPS = 30
BAR = 2.4                 # 100 BPM, 4/4
DUR = 28 * BAR            # 67.2 s
NFRAMES = int(round(DUR * FPS))
HZ = 240                  # internal sampling rate for car / camera tracks
T0, T1 = -3.0, DUR + 3.0

MOON_EL = np.radians(9.0)
MOON_DIR = np.array([0.0, np.sin(MOON_EL), np.cos(MOON_EL)])
CLOUD_BASE, CLOUD_TOP = 640.0, 900.0
PLAZA_C = np.array([900.0, 0.0, -200.0])
CLIMB_TOWER = (10, 6)     # block cell (i, j) of the tower the car climbs along

# ---------------------------------------------------------------- car path
_P0 = np.array([1000.0, 1000.0, 800.0])       # start of final leg (towards the moon)
_WP = [
    (-4.8, 0, 1000, -3120),
    (-2.4, 0, 1000, -2940),
    (0.0, 0, 1000, -2760),
    (2.4, 0, 998, -2580),
    (4.8, 0, 992, -2400),
    (7.2, 0, 972, -2215),
    (9.6, 0, 888, -2010),
    (12.0, 0, 668, -1790),
    (14.4, 0, 425, -1560),
    (16.8, 0, 288, -1320),
    (19.2, 0, 250, -1090),
    (21.6, 0, 228, -865),
    (24.0, 0, 208, -645),
    (26.0, 2, 195, -465),
    (26.97, 6, 190, -382),
    (28.04, 26.5, 185, -290),
    (29.1, 91, 180, -225),
    (30.2, 182, 172, -201),
    (32.4, 350, 140, -200),
    (34.8, 530, 100, -200),
    (37.2, 705, 68, -203),
    (38.2, 778, 58, -222),
    (39.2, 850, 50, -262),
    (40.0, 908, 44, -280),
    (40.9, 968, 34, -250),
    (41.7, 998, 24, -190),
    (42.6, 1000, 14, -120),
    (43.8, 1000, 8, -25),
    (45.6, 1000, 6.5, 115),
    (48.0, 1000, 6.5, 305),
    (50.4, 1000, 7, 495),
    (51.4, 1000, 10, 573),
    (52.4, 1000, 44, 640),
    (53.2, 1000, 112, 660),
    (54.4, 1000, 250, 662),
    (55.6, 1000, 400, 662),
    (56.8, 1000, 550, 662),
    (57.6, 1000, 650, 662),
    (58.8, 1000, 782, 664),
    (60.0, 1000, 888, 674),
    (61.2, 1000, 962, 722),
]
for _t in (62.4, 63.6, 64.8, 66.0, 67.2, 68.4, 69.6, 70.8):
    _p = _P0 + MOON_DIR * 75.0 * (_t - 62.4)
    _WP.append((_t, _p[0], _p[1], _p[2]))
_WP = np.array(_WP, dtype=np.float64)
_SPL = CubicSpline(_WP[:, 0], _WP[:, 1:4], bc_type='natural')

TS = np.arange(int(round((T1 - T0) * HZ)) + 1) / HZ + T0     # sample times


def _smooth(a, sigma_s):
    """Gaussian smoothing along axis 0 (sigma in seconds)."""
    n = int(sigma_s * HZ * 3) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / (sigma_s * HZ)) ** 2)
    k /= k.sum()
    pad = [(n, n)] + [(0, 0)] * (a.ndim - 1)
    ap = np.pad(a, pad, mode='edge')
    if a.ndim == 1:
        return np.convolve(ap, k, mode='valid')
    return np.stack([np.convolve(ap[:, i], k, mode='valid') for i in range(a.shape[1])], 1)


def _norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _build_car():
    P = _SPL(TS)
    V = _SPL(TS, 1)
    A = _SPL(TS, 2)
    speed = np.linalg.norm(V, axis=1)
    hs = np.hypot(V[:, 0], V[:, 2])
    # heading: weighted by horizontal speed so it is held during the vertical climb
    psi = np.unwrap(np.arctan2(V[:, 0], V[:, 2]))
    w = hs ** 2 + 1e-3
    psi_s = _smooth(psi * w, 0.25) / _smooth(w, 0.25)
    H = np.stack([np.sin(psi_s), np.zeros_like(psi_s), np.cos(psi_s)], 1)
    theta = _smooth(np.arctan2(V[:, 1], hs), 0.08)
    Y = np.array([0.0, 1.0, 0.0])
    F = H * np.cos(theta)[:, None] + Y * np.sin(theta)[:, None]
    U0 = -H * np.sin(theta)[:, None] + Y * np.cos(theta)[:, None]
    R0 = np.cross(U0, F)             # right-handed: x=right, y=up, z=forward
    alat = np.einsum('ij,ij->i', A, R0)
    roll = np.clip(np.arctan(_smooth(alat, 0.12) / 22.0), -1.15, 1.15)
    # extra gentle wobble so the car feels alive
    roll = roll + 0.035 * np.sin(TS * 1.7) + 0.02 * np.sin(TS * 2.9 + 1.0)
    c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
    R = R0 * c - U0 * s              # bank into the turn
    U = U0 * c + R0 * s
    return dict(P=P, V=V, A=A, speed=speed, F=F, U=U, R=R, roll=roll, theta=theta)


CAR = _build_car()


def _interp(arr, t):
    x = (np.asarray(t, dtype=np.float64) - T0) * HZ
    i = np.clip(np.floor(x).astype(int), 0, len(TS) - 2)
    f = np.clip(x - i, 0.0, 1.0)
    if arr.ndim == 1:
        return arr[i] * (1 - f) + arr[i + 1] * f
    f = np.expand_dims(f, -1)
    return arr[i] * (1 - f) + arr[i + 1] * f


def car_state(t):
    """Car position, forward, up, right, speed at time(s) t."""
    return (_interp(CAR['P'], t), _norm(_interp(CAR['F'], t)), _norm(_interp(CAR['U'], t)),
            _norm(_interp(CAR['R'], t)), _interp(CAR['speed'], t))


# ---------------------------------------------------------------- camera
def _noise(t, seed):
    """Smooth pseudo-random signal in [-1,1] (sum of incommensurate sines)."""
    r = np.random.RandomState(seed)
    f = r.uniform(0.35, 2.6, 6)
    p = r.uniform(0, 6.28, 6)
    a = r.uniform(0.4, 1.0, 6) / np.sqrt(f)
    return (np.sin(np.outer(t, f) * 6.2832 + p) * a).sum(1) / a.sum()


Yv = np.array([0.0, 1.0, 0.0])


def _ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def shot_chase(t, dist=9.0, up=2.6, side=0.0, look=0.10, fov=52.0, rollk=0.35, lookup=0.6):
    lag = dist / car_state(t)[4]
    P, F, U, R, S = car_state(t - lag)
    Pc, Fc, Uc, Rc, Sc = car_state(t)
    pos = P + Yv * up + R * side
    Pl = car_state(t + look)[0]
    tgt = Pc * 0.55 + Pl * 0.45 + Yv * lookup
    upv = _norm(Yv + Rc * np.sin(_interp(CAR['roll'], t) * rollk)[..., None] * -1.0)
    return pos, tgt, upv, np.full(len(t), fov)


def shot_reverse(t, dist=11.0, up=-1.2, side=-2.5, fov=46.0):
    lead = dist / car_state(t)[4]
    P, F, U, R, S = car_state(t + lead)
    Pc, Fc, Uc, Rc, Sc = car_state(t)
    pos = P + Uc * up + Rc * side
    tgt = Pc + Uc * 0.4
    return pos, tgt, np.tile(Yv, (len(t), 1)), np.full(len(t), fov)


def shot_static(t, p0, p1, fov0, fov1, tgt_lead=0.0, tgt_off=(0, 0, 0), ease=True, track=1.0, tgt_fixed=None):
    u = (t - t[0]) / max(t[-1] - t[0], 1e-6)
    if ease:
        u = u * u * (3 - 2 * u)
    pos = np.outer(1 - u, p0) + np.outer(u, p1)
    Pc = car_state(t + tgt_lead)[0] + np.array(tgt_off, dtype=np.float64)
    if tgt_fixed is not None:
        tf = np.array(tgt_fixed, dtype=np.float64)
        k = np.clip(track, 0, 1) if np.ndim(track) else np.full(len(t), track)
        Pc = Pc * k[:, None] + tf * (1 - k[:, None])
    fov = fov0 + (fov1 - fov0) * u
    return pos, Pc, np.tile(Yv, (len(t), 1)), fov


def _shots():
    S = []
    # A1: above the cloud sea, moon ahead; the car screams past the camera
    def a1(t):
        k = _ss(1.2, 4.6, t)
        return shot_static(t, (-13.0, 994.0, -2640.0), (-10.0, 995.5, -2600.0), 50.0, 44.0,
                           track=k * 0.75, tgt_fixed=(-60.0, 1012.0, -1900.0), tgt_off=(0, 3.0, 0))
    S.append((0.0, 4.8, a1, 0.25))
    # A2: chase, bank and dive through the clouds, reveal the city
    S.append((4.8, 14.4, lambda t: shot_chase(t, dist=9.5, up=2.3, side=0.6, fov=54.0, look=0.16), 1.0))
    # C1: reverse angle, the car drops into the canyon
    S.append((14.4, 19.2, lambda t: shot_reverse(t, dist=11.0, up=3.2, side=-3.0, fov=50.0), 0.7))
    # C2: wide chase down the tower canyon
    S.append((19.2, 24.0, lambda t: shot_chase(t, dist=9.0, up=2.0, side=-0.8, fov=62.0, look=0.25), 1.0))
    # C3: side tracking shot, the car banks right around the corner
    def c3(t):
        Pc, Fc, Uc, Rc, Sc = car_state(t)
        Fs = _norm(_smooth(Fc * np.array([1.0, 0.0, 1.0]), 0.25))
        Rh = np.cross(np.tile(Yv, (len(t), 1)), Fs)
        u = _ss(t[0], t[-1], t)[:, None]
        pos = Pc - Rh * (13.0 - 3.0 * u) + Yv * (1.0 + 1.5 * u) + Fs * (5.0 - 7.0 * u)
        tgt = Pc + Fs * 1.2 + Yv * 0.3
        return pos, tgt, np.tile(Yv, (len(t), 1)), np.full(len(t), 42.0)
    S.append((24.0, 29.4, c3, 0.5))
    # D1: chase through the sign district
    S.append((29.4, 36.0, lambda t: shot_chase(t, dist=8.5, up=1.9, side=0.9, fov=58.0, look=0.22), 0.9))
    # D2: orbit the plaza on the outside of the car's arc, giant hologram behind it
    def d2(t):
        Pc, Fc, Uc, Rc, Sc = car_state(t)
        rad = _norm(_smooth((Pc - PLAZA_C) * np.array([1.0, 0.0, 1.0]), 0.3))
        Fs = _norm(_smooth(Fc, 0.2))
        pos = Pc + rad * 11.5 - Yv * 1.6 - Fs * 2.5
        tgt = Pc * 0.8 + (PLAZA_C + np.array([0.0, 60.0, 0.0])) * 0.2 + Yv * 1.2
        return pos, tgt, np.tile(Yv, (len(t), 1)), np.full(len(t), 54.0)
    S.append((36.0, 41.4, d2, 0.5))
    # E1: street level chase
    S.append((41.4, 46.2, lambda t: shot_chase(t, dist=8.5, up=1.5, side=0.0, fov=62.0, look=0.3, lookup=0.2), 1.0))
    # E2: low reverse, reflections under the car
    S.append((46.2, 49.8, lambda t: shot_reverse(t, dist=8.5, up=-2.4, side=4.2, fov=50.0), 0.8))
    # E3: chase and pull up
    S.append((49.8, 52.8, lambda t: shot_chase(t, dist=9.0, up=1.7, side=-0.7, fov=60.0, look=0.12, lookup=0.3), 1.0))
    # F1: looking back down past the car at the receding city
    def f1(t):
        P, F, U, R, Sp = car_state(t + 10.5 / car_state(t)[4])
        Pc, Fc, Uc, Rc, Sc = car_state(t)
        pos = P + Uc * 4.2 - Rc * 1.6
        tgt = Pc - Fc * 26.0 + Uc * 0.5
        return pos, tgt, np.tile(np.array([0.0, 0.0, 1.0]), (len(t), 1)), np.full(len(t), 58.0)
    S.append((52.8, 57.6, f1, 1.0))
    # F2: calm above the clouds ... then the car bursts out; whip-zoom follows it up
    def f2(t):
        k = _ss(59.5, 60.4, t) * 0.92
        pos, tgt, upv, fov = shot_static(t, (988.0, 893.0, 640.0), (989.5, 896.0, 644.0), 48.0, 46.0,
                                         track=k, tgt_fixed=(1001.0, 905.0, 690.0), tgt_off=(0, 1.0, 0))
        fov = 46.0 - 31.0 * _ss(60.25, 61.7, t)
        return pos, tgt, upv, fov
    S.append((57.6, 62.4, f2, 0.2))
    # G: telephoto, the car flies into the moon
    def g(t):
        c = _P0 - MOON_DIR * 72.0 + np.array([-1.0, -1.3, 0.0])
        c1 = c + MOON_DIR * 55.0 * (t[-1] - t[0])
        far = c + MOON_DIR * 6000.0 + np.array([38.0, -300.0, 0.0])
        return shot_static(t, c, c1, 19.0, 16.5, track=0.0, tgt_fixed=far, ease=False)
    S.append((62.4, DUR + 0.5, g, 0.12))
    return S


SHOTS = _shots()
CUTS = [s[0] for s in SHOTS]


def _build_camera():
    n = len(TS)
    pos = np.zeros((n, 3)); tgt = np.zeros((n, 3)); up = np.zeros((n, 3)); fov = np.zeros(n)
    shot_id = np.zeros(n, dtype=int)
    for k, (a, b, fn, shake) in enumerate(SHOTS):
        lo = a if k > 0 else T0
        hi = b if k < len(SHOTS) - 1 else T1 + 1
        m = (TS >= lo - 1e-9) & (TS < hi - 1e-9)
        t = TS[m]
        p, g, u, f = fn(t)
        sp = car_state(t)[4]
        amp = shake * (0.25 + sp / 110.0) * 0.0035
        d = np.linalg.norm(g - p, axis=1)[:, None]
        fw = _norm(g - p)
        rt = _norm(np.cross(fw, u))
        uu = np.cross(rt, fw)
        g = g + (rt * _noise(t, 11 + k)[:, None] + uu * _noise(t, 47 + k)[:, None]) * d * amp[:, None]
        u = _norm(u + rt * (_noise(t, 91 + k) * amp * 2.0)[:, None])
        pos[m], tgt[m], up[m], fov[m] = p, g, u, f
        shot_id[m] = k
    return dict(pos=pos, tgt=tgt, up=up, fov=fov, shot=shot_id)


CAM = _build_camera()


def camera(t):
    """Camera pos, target, up, vertical fov(deg) at scalar time t (no blending across cuts)."""
    x = (t - T0) * HZ
    i = int(np.clip(np.floor(x), 0, len(TS) - 2))
    f = float(np.clip(x - i, 0, 1))
    if CAM['shot'][i] != CAM['shot'][i + 1]:
        # never interpolate across a cut: extrapolate inside the shot of sample i
        if i > 0 and CAM['shot'][i - 1] == CAM['shot'][i]:
            j0, j1, ff = i - 1, i, 1.0 + f
        else:
            j0, j1, ff = i, i, 0.0
    else:
        j0, j1, ff = i, i + 1, f
    g = lambda a: a[j0] * (1 - ff) + a[j1] * ff
    return g(CAM['pos']), g(CAM['tgt']), _norm(g(CAM['up'])), float(g(CAM['fov'])), int(CAM['shot'][i])


def shot_index(t):
    k = 0
    for i, c in enumerate(CUTS):
        if t >= c - 1e-9:
            k = i
    return k


# lightning flashes (time, x, z, strength) -- shared with the audio (thunder)
FLASHES = [(10.55, 230.0, -1760.0, 1.0), (11.5, -240.0, -1700.0, 0.7), (17.9, -1500.0, 300.0, 0.45),
           (33.1, 2400.0, 1200.0, 0.35), (57.1, 1060.0, 640.0, 0.9)]


def flash_at(t):
    """Returns (intensity, x, z) of lightning at time t."""
    best = (0.0, 0.0, 0.0)
    for (ft, x, z, s) in FLASHES:
        dt = t - ft
        if 0 <= dt < 0.7:
            e = s * (np.exp(-dt * 9.0) * (0.55 + 0.45 * np.sin(dt * 70.0) ** 2) + 0.6 * np.exp(-((dt - 0.22) / 0.035) ** 2))
            if e > best[0]:
                best = (float(e), x, z)
    return best


if __name__ == '__main__':
    sp = CAR['speed']
    for t in np.arange(0, DUR + 0.01, 2.4):
        p, f, u, r, s = car_state(t)
        c = camera(t)
        print('t=%5.1f car=(%7.1f %7.1f %7.1f) speed=%6.1f roll=%5.2f  cam=(%7.1f %7.1f %7.1f) shot=%d' % (
            t, p[0], p[1], p[2], s, _interp(CAR['roll'], t), c[0][0], c[0][1], c[0][2], c[4]))
    m = (TS >= 0) & (TS <= DUR)
    print('speed min/max', sp[m].min(), sp[m].max(), 'NFRAMES', NFRAMES)
