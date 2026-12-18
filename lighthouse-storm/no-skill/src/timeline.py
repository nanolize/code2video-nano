"""Shared timeline: shots, storm curves, lightning schedule, camera paths.
Everything here is a pure function of time so video and audio stay in sync."""
import numpy as np

FPS = 30
DUR = 66.0
NFRAMES = int(round(DUR * FPS))
G = 9.81

# island / lighthouse layout (world metres, y up, sea level y=0)
LH_XZ = (0.0, 58.0)           # lighthouse position
LAMP_H = 27.6                 # lamp height above tower base
BEAM_PERIOD = 11.0            # s per full turn (two opposite beams)
BEAM_PHASE0 = 0.936 + 0.017 - 0.075   # a beam crosses the shot-4 camera just before t=49 (the flare cut)
WIND_DIR = np.array([-0.28, 0.0, -0.96]); WIND_DIR /= np.linalg.norm(WIND_DIR)
SUN_AZ_DIR = np.array([0.94, 0.0, -0.34]); SUN_AZ_DIR /= np.linalg.norm(SUN_AZ_DIR)
MOON_DIR = np.array([-0.38, 0.52, -0.76]); MOON_DIR /= np.linalg.norm(MOON_DIR)

# reef rocks: (x, z, radius, height)
ROCKS = [
    (34.0, 168.0, 11.0, 9.5),    # hero rock
    (-22.0, 150.0, 8.0, 6.0),
    (66.0, 138.0, 7.0, 5.0),
    (-62.0, 120.0, 9.0, 7.5),
    (92.0, 96.0, 8.0, 6.5),
]
# spray impact points: (x, z, width, max_strength)  (seaward faces of rocks / cliff toe)
IMPACTS = [
    (34.0, 176.0, 20.0, 1.5),
    (-22.0, 156.0, 14.0, 0.9),
    (66.0, 143.0, 12.0, 0.8),
    (-62.0, 127.0, 15.0, 0.9),
    (0.0, 118.0, 34.0, 1.2),     # cliff toe at the island tip
    (92.0, 102.0, 14.0, 0.8),
]
HERO_T = (25.8, 33.2)          # desired hero-rock impacts (shot 3)

SHOTS = [(0.0, 12.0), (12.0, 23.0), (23.0, 35.0), (35.0, 49.0), (49.0, DUR)]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def shot_of(t):
    for i, (a, b) in enumerate(SHOTS):
        if a <= t < b:
            return i
    return len(SHOTS) - 1


def storm(t):
    """1 = full storm; the dawn shot (after the flare cut at 49 s) jumps ahead in story time."""
    return 1.0 if t < 49.0 else 0.78 - 0.50 * smooth(49.0, 61.0, t)


def wave_amp(t):
    """amplitude multipliers per cascade (swell keeps more energy than wind chop)."""
    s = 0.0 if t < 49.0 else 0.35 + 0.65 * smooth(49.0, 62.0, t)
    return np.array([1.0 - 0.50 * s, 1.0 - 0.62 * s, 1.0 - 0.72 * s])


def rain_amt(t):
    if t < 49.0:
        return 0.55 + 0.45 * smooth(1.0, 10.0, t)
    return 0.5 * (1.0 - smooth(49.5, 56.0, t))


def dawn(t):
    return 0.0 if t < 49.0 else 0.06 + 0.94 * smooth(48.0, 64.0, t) ** 1.25


def cloud_cov(t):
    return 0.80 if t < 49.0 else 0.78 - 0.05 * smooth(49.0, 63.0, t)


def edge_x(t):
    # storm edge retreats west -> clear band at the eastern horizon
    return 90000.0 if t < 49.0 else 42000.0 - 33000.0 * smooth(48.0, 63.0, t) ** 0.7


def exposure(t):
    return 1.0 if t < 49.0 else 0.95 - 0.57 * smooth(49.0, 63.0, t)


def fade(t):
    return smooth(0.0, 2.2, t) * (1.0 - smooth(DUR - 2.4, DUR - 0.25, t))


def beam_angle(t):
    return BEAM_PHASE0 + 2 * np.pi * t / BEAM_PERIOD


# ---------------------------------------------------------------- lightning
# t, light position (in cloud), strength, visible bolt?, strokes [(dt, amp)], thunder delay
LIGHTNING = [
    dict(t=5.4,  pos=(-2600, 900, -5200), amp=0.35, bolt=False, strokes=[(0, 1.0), (0.13, 0.5), (0.30, 0.8)], delay=3.2),
    dict(t=9.2,  pos=(3000, 950, -4200), amp=0.30, bolt=False, strokes=[(0, 0.7), (0.10, 1.0)], delay=3.6),
    dict(t=15.2, pos=(520, 820, -1500), amp=1.6, bolt=True, strokes=[(0, 1.0), (0.10, 0.35), (0.20, 0.9), (0.37, 0.5), (0.50, 0.25)], delay=1.1,
         ground=(430, 0, -1350), seed=11),
    dict(t=19.6, pos=(-150, 880, -2300), amp=0.9, bolt=True, strokes=[(0, 1.0), (0.12, 0.6), (0.27, 0.3)], delay=2.0,
         ground=(-80, 0, -2100), seed=23),
    dict(t=22.82, pos=(300, 850, -900), amp=1.5, bolt=False, strokes=[(0, 1.0), (0.09, 0.5), (0.20, 1.0), (0.36, 0.6), (0.5, 0.2)], delay=0.9),
    dict(t=26.35, pos=(800, 850, -1500), amp=1.2, bolt=True, strokes=[(0, 1.0), (0.10, 0.4), (0.22, 0.8), (0.40, 0.3)], delay=0.9,
         ground=(720, 0, -1400), seed=37),
    dict(t=24.3, pos=(1500, 900, -1900), amp=0.45, bolt=False, strokes=[(0, 1.0), (0.11, 0.6)], delay=2.4),
    dict(t=29.3, pos=(900, 880, -1300), amp=0.55, bolt=False, strokes=[(0, 0.7), (0.09, 1.0), (0.24, 0.5)], delay=1.9),
    dict(t=31.6, pos=(900, 900, -300), amp=0.6, bolt=False, strokes=[(0, 0.8), (0.12, 1.0), (0.3, 0.4)], delay=1.6),
    dict(t=33.85, pos=(-1100, 900, -1500), amp=0.95, bolt=False, strokes=[(0, 1.0), (0.12, 0.5), (0.3, 0.8)], delay=1.5),
    dict(t=38.4, pos=(-2200, 900, 1500), amp=0.5, bolt=False, strokes=[(0, 1.0), (0.15, 0.6)], delay=2.6),
    dict(t=44.3, pos=(2400, 950, -1800), amp=0.45, bolt=False, strokes=[(0, 0.7), (0.1, 1.0), (0.26, 0.5)], delay=3.0),
    dict(t=52.5, pos=(-6500, 1000, -3000), amp=0.22, bolt=False, strokes=[(0, 1.0), (0.14, 0.6)], delay=5.0),
]


# faint sheet lightning flickering in distant cloud all through the storm
_rng = np.random.default_rng(5)
_t = 1.2
_main = [ev['t'] for ev in LIGHTNING]
while True:
    _t += _rng.uniform(0.7, 2.1)
    if _t > 48.3:
        break
    if min(abs(_t - m) for m in _main) < 1.2:
        continue
    _ang = _rng.uniform(0.5 * np.pi, 1.5 * np.pi) if _rng.random() < 0.75 else _rng.uniform(-0.5 * np.pi, 0.5 * np.pi)
    _r = _rng.uniform(2400.0, 7000.0)
    _st = [(0.0, 1.0)] + ([(float(_rng.uniform(0.08, 0.2)), float(_rng.uniform(0.3, 0.9)))] if _rng.random() < 0.6 else [])
    LIGHTNING.append(dict(t=float(round(_t, 3)), pos=(float(_r * np.sin(_ang)), float(880 + _rng.uniform(-40, 160)), float(_r * np.cos(_ang))),
                          amp=float(_rng.uniform(0.10, 0.30)), bolt=False, strokes=_st, delay=float(_rng.uniform(4.0, 9.0)), micro=True))
LIGHTNING.sort(key=lambda e: e['t'])

FLASH_K = 0.075     # scene light per unit of bolt intensity


def flash_intensity(ev, t):
    """Intensity of one lightning event at time t (continuous, fast attack, ~90 ms decay)."""
    v = 0.0
    for dt, a in ev['strokes']:
        x = t - (ev['t'] + dt)
        if x >= -0.02:
            if x < 0:
                v += a * (1 + x / 0.02)
            else:
                v += a * (np.exp(-x / 0.06) * 0.62 + np.exp(-x / 0.30) * 0.38)
    return v * ev['amp']


def active_flashes(t, n=3):
    out = []
    for ev in LIGHTNING:
        if ev['t'] - 0.05 <= t <= ev['t'] + 1.6:
            out.append((FLASH_K * flash_intensity(ev, t), ev))
    out.sort(key=lambda a: -a[0])
    return out[:n]


# ---------------------------------------------------------------- cameras
def _catmull(keys, t):
    """keys: list of (t, vec). Smooth interpolation through keys (Catmull-Rom on eased time)."""
    ts = np.array([k[0] for k in keys])
    P = np.array([k[1] for k in keys], dtype=np.float64)
    t = float(np.clip(t, ts[0], ts[-1]))
    i = int(np.clip(np.searchsorted(ts, t, side='right') - 1, 0, len(ts) - 2))
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(ts) - 1)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


# each shot: pos keys, target keys, fov keys (vertical fov deg), bob factor
CAMS = [
    dict(  # S1 far sea, low push-in
        pos=[(0.0, (190, 3.6, 1480)), (6.0, (150, 4.2, 1290)), (12.0, (112, 3.8, 1085))],
        tgt=[(0.0, (40, 16, 0)), (12.0, (20, 26, 0))],
        fov=[(0.0, 34.0), (12.0, 31.0)], bob=0.92),
    dict(  # S2 closer, long lens, lightning reveals the sea
        pos=[(12.0, (-150, 4.5, 640)), (17.5, (-128, 6.5, 548)), (23.0, (-104, 5.5, 455))],
        tgt=[(12.0, (10, 30, 30)), (23.0, (4, 36, 40))],
        fov=[(12.0, 27.0), (23.0, 24.5)], bob=0.88),
    dict(  # S3 reef: waves explode on the rocks
        pos=[(23.0, (-18, 5.0, 238)), (29.0, (-15, 5.8, 234)), (35.0, (-12, 6.8, 231))],
        tgt=[(23.0, (30, 12, 168)), (29.0, (30, 15, 167)), (35.0, (29, 18, 164))],
        fov=[(23.0, 36.0), (35.0, 33.0)], bob=0.50),
    dict(  # S4 crane up to the lantern, beam sweeps through the rain
        pos=[(35.0, (88, 14, 176)), (39.5, (80, 34, 150)), (44.0, (62, 56, 128)), (49.0, (38, 64.1, 118))],
        tgt=[(35.0, (6, 44, 62)), (41.0, (2, 60, 58)), (49.0, (0, 66.4, 58))],
        fov=[(35.0, 36.0), (49.0, 30.0)], bob=0.0),
    dict(  # S5 dawn, wide, drifting back and rising
        pos=[(49.0, (-330, 7.0, 250)), (57.0, (-372, 10.5, 286)), (66.0, (-420, 16.0, 330))],
        tgt=[(49.0, (40, 30, 30)), (66.0, (70, 44, 10))],
        fov=[(49.0, 30.0), (66.0, 33.0)], bob=0.45),
]


def camera_nominal(t):
    """returns (pos, target, fov_y_deg, bob) without wave bobbing / shake."""
    c = CAMS[shot_of(t)]
    return _catmull(c['pos'], t), _catmull(c['tgt'], t), float(_catmull([(k, (v,)) for k, v in c['fov']], t)[0]), c['bob']


def shake(t):
    """camera shake: wind buffeting + thunder kicks -> (dx, dy, roll) small."""
    s = storm(t)
    w = 0.012 * s
    dx = w * (np.sin(t * 2.1) * 0.6 + np.sin(t * 5.3 + 1.0) * 0.3 + np.sin(t * 11.7 + 2.0) * 0.12)
    dy = w * (np.sin(t * 1.7 + 0.5) * 0.6 + np.sin(t * 4.1 + 2.2) * 0.3 + np.sin(t * 13.1) * 0.12)
    roll = 0.9 * w * (np.sin(t * 0.83 + 1.3) + 0.4 * np.sin(t * 2.9))
    for ev in LIGHTNING:
        x = t - (ev['t'] + ev['delay'])
        if 0 <= x < 1.5:
            k = ev['amp'] * 0.006 * np.exp(-x / 0.35)
            dx += k * np.sin(x * 47.0); dy += k * np.sin(x * 61.0 + 1.0)
    return dx, dy, roll
