"""Scene assembly: static arena dressing + per-frame mech rigs, all built from boxes,
cylinders and spheres (no external models)."""
import math
import numpy as np
from arena import ARENA, WALL_H
import game as G

TEAM = [dict(main=(0.60, 0.17, 0.05), sec=(0.60, 0.57, 0.52), emi=(1.0, 0.42, 0.07), ui=(1.0, 0.55, 0.16)),
        dict(main=(0.07, 0.25, 0.34), sec=(0.54, 0.59, 0.62), emi=(0.08, 0.72, 1.0), ui=(0.25, 0.80, 1.0))]
DARK = (0.055, 0.058, 0.065)
STEEL = (0.42, 0.43, 0.45)
CONC = (0.47, 0.455, 0.43)
CONT_COL = [(0.42, 0.13, 0.08), (0.10, 0.27, 0.32), (0.50, 0.37, 0.08), (0.16, 0.26, 0.14)]


def T(x, y, z):
    m = np.eye(4)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def S(x, y, z):
    return np.diag([x, y, z, 1.0])


def RX(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def RY(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def RZ(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def axis_rot(ax, a):
    ax = np.asarray(ax, float)
    n = np.linalg.norm(ax)
    if n < 1e-9 or abs(a) < 1e-9:
        return np.eye(4)
    x, y, z = ax / n
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    m = np.eye(4)
    m[:3, :3] = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                 [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                 [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]
    return m


def limb(p0, p1, w, d, hint):
    """Box/cylinder matrix whose local y axis runs from p0 to p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    y = p1 - p0
    L = np.linalg.norm(y)
    y = y / max(L, 1e-6)
    x = np.cross(y, np.asarray(hint, float))
    nx = np.linalg.norm(x)
    x = x / nx if nx > 1e-6 else np.array([1.0, 0, 0])
    z = np.cross(x, y)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * w, y * L, z * d, (p0 + p1) * 0.5
    return m


class Inst:
    def __init__(self):
        self.rows = {'box': [], 'cyl': [], 'sph': []}

    def add(self, shape, M, col, mat=0, metal=0.35, rough=0.45, emis=0.0, burn=0.0):
        r = np.empty(24, 'f4')
        r[:16] = M.T.reshape(16)
        r[16:19] = col
        r[19] = mat
        r[20:24] = (metal, rough, emis, burn)
        self.rows[shape].append(r)

    def box(self, frame, pos, size, col, mat=0, rot=None, **kw):
        M = frame @ T(*pos)
        if rot is not None:
            M = M @ rot
        self.add('box', M @ S(*size), col, mat, **kw)

    def cyl(self, frame, pos, size, col, mat=1, rot=None, **kw):
        M = frame @ T(*pos)
        if rot is not None:
            M = M @ rot
        self.add('cyl', M @ S(*size), col, mat, **kw)

    def sph(self, frame, pos, size, col, mat=4, **kw):
        self.add('sph', frame @ T(*pos) @ S(*size), col, mat, **kw)

    def arrays(self):
        return {k: (np.stack(v) if v else np.zeros((0, 24), 'f4')) for k, v in self.rows.items()}


# ====================================================================== static arena
def build_arena(world, seed=5):
    rng = np.random.default_rng(seed)
    I = Inst()
    E = np.eye(4)
    lights = []
    A = ARENA
    # perimeter walls + buttresses + rail + lamps
    for k in range(4):
        R = RY(k * math.pi / 2)
        I.box(R, (0, WALL_H / 2, A + 0.9), (2 * A + 3.6, WALL_H, 1.8), CONC, 2)
        I.box(R, (0, WALL_H + 0.25, A + 0.9), (2 * A + 3.6, 0.5, 2.2), (0.30, 0.29, 0.28), 2)
        I.box(R, (0, WALL_H + 1.1, A + 1.3), (2 * A + 3.6, 0.12, 0.12), STEEL, 9, metal=0.9, rough=0.4)
        for j in range(-6, 7):
            x = j * 6.5
            I.box(R, (x, WALL_H / 2 + 0.2, A - 0.25), (1.1, WALL_H + 0.4, 0.9), (0.40, 0.39, 0.37), 2)
            I.box(R, (x, WALL_H + 1.1 - 0.3, A + 1.3), (0.1, 1.0, 0.1), STEEL, 9, metal=0.9, rough=0.4)
            if j % 2 == 0 and abs(j) != 0:
                I.box(R, (x + 3.25, 6.6, A - 0.12), (1.3, 0.28, 0.3), (1.0, 0.62, 0.30), 4, emis=9.0)
                p = R @ np.array([x + 3.25, 6.3, A - 1.6, 1.0])
                lights.append((p[:3], 13.0, (9.0, 5.0, 2.2)))
        # hazard skirting
        I.box(R, (0, 0.5, A - 0.06), (2 * A, 1.0, 0.12), (0.5, 0.4, 0.1), 5, metal=0.2, rough=0.6)
    # team gates + scoreboard panels
    for team, sg in ((0, -1.0), (1, 1.0)):
        col = TEAM[team]['emi']
        for gx in (-9.0, 9.0):
            I.box(E, (gx, 3.6, sg * (A + 0.2)), (7.0, 7.2, 1.0), DARK, 1, metal=0.8, rough=0.5)
            I.box(E, (gx, 7.5, sg * (A - 0.3)), (7.6, 0.6, 0.5), STEEL, 9, metal=0.9, rough=0.4)
            for dx in (-3.7, 3.7):
                I.box(E, (gx + dx, 3.7, sg * (A - 0.32)), (0.22, 7.2, 0.22), col, 4, emis=5.0)
            lights.append(((gx, 4.0, sg * (A - 2.5)), 12.0, tuple(c * 5.0 for c in col)))
        I.box(E, (0, WALL_H + 0.75, sg * (A + 0.2)), (26.0, 0.5, 0.25), col, 4, emis=3.0)
    # corner floodlight towers
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * (A + 3.0), sz * (A + 3.0)
            for dx in (-0.7, 0.7):
                for dz in (-0.7, 0.7):
                    I.box(E, (cx + dx, 10.0, cz + dz), (0.18, 20.0, 0.18), STEEL, 9, metal=0.9, rough=0.45)
            for h in range(2, 20, 3):
                I.box(E, (cx, h, cz), (1.6, 0.12, 1.6), STEEL, 9, metal=0.9, rough=0.45)
            ang = math.atan2(-cx, -cz)
            Rl = T(cx, 20.6, cz) @ RY(ang) @ RX(0.5)
            I.box(Rl, (0, 0, 0), (4.2, 2.0, 0.5), DARK, 1, metal=0.8, rough=0.5)
            for i in range(-1, 2):
                for j in (-0.45, 0.45):
                    I.box(Rl, (i * 1.3, j, 0.27), (1.0, 0.7, 0.08), (0.80, 0.90, 1.0), 4, emis=16.0)
            lights.append(((cx - sx * 7.0, 17.0, cz - sz * 7.0), 40.0, (26.0, 30.0, 36.0)))

    def rubble(cx, cz, r, n, smin=0.15, smax=0.6):
        for _ in range(n):
            a, d = rng.uniform(0, 6.283), r * math.sqrt(rng.uniform(0, 1))
            s = rng.uniform(smin, smax, 3)
            M = T(cx + math.cos(a) * d, s[1] * 0.3, cz + math.sin(a) * d) @ RY(rng.uniform(0, 3)) @ RX(rng.uniform(-0.5, 0.5))
            I.add('box', M @ S(*s), CONC, 2, metal=0.0, rough=0.9)

    gantry = {}
    for c in world.cols:
        k, cx, cz, hx, hz, h = c['kind'], c['cx'], c['cz'], c['hx'], c['hz'], c['h']
        if k == 'silo':
            I.box(E, (cx, 0.7, cz), (2 * hx + 0.3, 1.4, 2 * hz + 0.3), CONC, 2)
            I.cyl(E, (cx, h / 2, cz), (7.1, h, 7.1), (0.36, 0.37, 0.38), 9, metal=0.75, rough=0.5)
            for yy in (2.2, 5.5, 8.8):
                I.cyl(E, (cx, yy, cz), (7.35, 0.35, 7.35), (0.24, 0.24, 0.25), 9, metal=0.8, rough=0.5)
            I.cyl(E, (cx, 4.0, cz), (7.2, 1.0, 7.2), (0.5, 0.4, 0.1), 5, metal=0.3, rough=0.6)
            I.cyl(E, (cx, h + 0.4, cz), (5.6, 0.8, 5.6), DARK, 1, metal=0.8, rough=0.5)
            for i in range(8):
                a = i * math.pi / 4
                I.box(E, (cx + math.cos(a) * 3.3, h + rng.uniform(0.2, 1.4), cz + math.sin(a) * 3.3),
                      (0.5, rng.uniform(1.0, 2.8), 0.5), DARK, 1, rot=RY(-a), metal=0.8, rough=0.5)
                I.sph(E, (cx + math.cos(a + 0.39) * 3.72, 10.3, cz + math.sin(a + 0.39) * 3.72), (0.3, 0.3, 0.3), (1.0, 0.12, 0.05), 4, emis=10.0)
            for a in (0.6, 2.2, 3.9, 5.4):   # vertical pipes
                I.cyl(E, (cx + math.cos(a) * 3.85, h / 2, cz + math.sin(a) * 3.85), (0.45, h, 0.45), (0.3, 0.2, 0.12), 9, metal=0.8, rough=0.5)
            lights.append(((cx, 10.5, cz), 9.0, (5.0, 0.6, 0.3)))
        elif k == 'ruin':
            I.box(E, (cx, h / 2, cz), (2 * hx, h, 2 * hz), CONC, 2)
            n = int(max(hx, hz) * 2 / 1.1)
            for i in range(n):
                f = (i + 0.5) / n * 2 - 1
                px, pz = (cx + f * hx, cz) if hx >= hz else (cx, cz + f * hz)
                hh = rng.uniform(0.0, 2.2)
                sx, sz = (2 * hx / n, 2 * hz) if hx >= hz else (2 * hx, 2 * hz / n)
                if hh > 0.3:
                    I.box(E, (px, h + hh / 2, pz), (sx * 0.98, hh, sz * rng.uniform(0.7, 1.0)), CONC, 2)
                if rng.random() < 0.6:
                    I.cyl(E, (px + rng.uniform(-0.3, 0.3), h + hh + 0.5, pz + rng.uniform(-0.3, 0.3)), (0.06, rng.uniform(0.8, 2.0), 0.06),
                          (0.25, 0.12, 0.06), 9, rot=RX(rng.uniform(-0.4, 0.4)) @ RZ(rng.uniform(-0.4, 0.4)), metal=0.6, rough=0.7)
            I.box(E, (cx, 2.2, cz), (2 * hx + 0.3, 0.35, 2 * hz + 0.3), (0.38, 0.37, 0.35), 2)
            rubble(cx, cz, max(hx, hz) + 2.5, 26)
        elif k == 'pillar':
            I.box(E, (cx, h / 2, cz), (2 * hx, h, 2 * hz), CONC, 2)
            I.box(E, (cx, 0.5, cz), (2 * hx + 0.5, 1.0, 2 * hz + 0.5), (0.36, 0.35, 0.33), 2)
            I.box(E, (cx, 2.0, cz), (2 * hx + 0.08, 0.9, 2 * hz + 0.08), (0.5, 0.4, 0.1), 5, metal=0.2, rough=0.6)
            if 'gantry' in c:
                gantry[c['gantry']] = (cx, cz, h)
                I.box(E, (cx, h + 0.3, cz), (2 * hx + 0.6, 0.6, 2 * hz + 0.6), STEEL, 9, metal=0.9, rough=0.45)
            else:
                for _ in range(3):
                    I.cyl(E, (cx + rng.uniform(-0.6, 0.6), h + 0.6, cz + rng.uniform(-0.6, 0.6)), (0.07, 1.6, 0.07), (0.25, 0.12, 0.06), 9,
                          rot=RX(rng.uniform(-0.5, 0.5)) @ RZ(rng.uniform(-0.5, 0.5)), metal=0.6, rough=0.7)
                I.box(E, (cx + 0.2, h + 0.3, cz - 0.1), (1.4, rng.uniform(0.5, 1.2), 1.1), CONC, 2, rot=RY(0.4))
            rubble(cx, cz, 3.0, 8)
        elif k == 'container':
            col = CONT_COL[c.get('tint', 0)]
            nst = int(round(h / 2.7))
            for s_ in range(nst):
                col2 = CONT_COL[(c.get('tint', 0) + s_) % 4]
                off = 0.0 if s_ == 0 else rng.uniform(-0.25, 0.25)
                I.box(E, (cx + (off if hx > hz else 0), 1.35 + 2.7 * s_, cz + (0 if hx > hz else off)), (2 * hx, 2.66, 2 * hz), col2, 3, metal=0.3, rough=0.5)
                # corner posts + door bars
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        I.box(E, (cx + sx * (hx - 0.06), 1.35 + 2.7 * s_, cz + sz * (hz - 0.06)), (0.16, 2.7, 0.16), DARK, 1, metal=0.8, rough=0.5)
        elif k == 'block':
            I.box(E, (cx, 0.55, cz), (2 * hx, 1.1, 2 * hz), CONC, 2)
            I.box(E, (cx, h / 2 + 0.5, cz), (2 * hx * (0.96 if hx > hz else 0.6), h - 1.0, 2 * hz * (0.6 if hx > hz else 0.96)), CONC, 2)
            I.box(E, (cx, h - 0.25, cz), (2 * hx * (1.0 if hx > hz else 0.66), 0.5, 2 * hz * (0.66 if hx > hz else 1.0)), (0.5, 0.4, 0.1), 5, metal=0.2, rough=0.6)
        elif k == 'pipe':
            I.cyl(E, (cx, 1.3, cz), (2.4, 2 * hx, 2.4), (0.34, 0.33, 0.31), 9, rot=RZ(math.pi / 2), metal=0.8, rough=0.5)
            for f in (-0.98, -0.33, 0.33, 0.98):
                I.cyl(E, (cx + f * hx, 1.3, cz), (2.62, 0.25, 2.62), (0.25, 0.25, 0.26), 9, rot=RZ(math.pi / 2), metal=0.85, rough=0.45)
            for f in (-0.6, 0.6):
                I.box(E, (cx + f * hx, 0.3, cz), (0.8, 0.6, 2.6), CONC, 2)
    for a, b in ((1, 2), (3, 4)):
        if a in gantry and b in gantry:
            (x0, z0, h0), (x1, z1, h1) = gantry[a], gantry[b]
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            L = math.hypot(x1 - x0, z1 - z0) + 4.0
            ang = math.atan2(x1 - x0, z1 - z0)
            Rg = T(mx, h0 + 1.2, mz) @ RY(ang)
            I.box(Rg, (0, 0, 0), (1.2, 1.2, L), (0.55, 0.42, 0.10), 9, metal=0.6, rough=0.5)
            I.box(Rg, (0, 0.75, 0), (1.5, 0.2, L), DARK, 1, metal=0.8, rough=0.5)
            for f in np.linspace(-0.45, 0.45, 7):
                I.box(Rg, (0, -0.2, f * L), (1.3, 1.6, 0.14), DARK, 1, metal=0.8, rough=0.5)
            I.box(Rg, (0, -1.0, L * 0.18), (1.6, 0.8, 1.6), DARK, 1, metal=0.8, rough=0.5)
            I.cyl(Rg, (0, -3.2, L * 0.18), (0.09, 3.8, 0.09), DARK, 1, metal=0.8, rough=0.4)
            I.box(Rg, (0, -5.3, L * 0.18), (0.7, 0.6, 0.35), (0.5, 0.4, 0.1), 5, metal=0.3, rough=0.6)
            I.box(Rg, (0, -0.68, -L * 0.2), (0.5, 0.14, 0.5), (1.0, 0.75, 0.45), 4, emis=14.0)
            p = Rg @ np.array([0, -1.6, -L * 0.2, 1.0])
            lights.append((p[:3], 15.0, (11.0, 7.5, 4.0)))
    # scattered debris
    for _ in range(90):
        x, z = rng.uniform(-A + 2, A - 2, 2)
        rubble(x, z, 1.0, int(rng.integers(1, 4)), 0.1, 0.4)
    # ----- skyline beyond the walls
    for _ in range(150):      # yard clutter just outside the walls
        a = rng.uniform(0, 6.283)
        d = rng.uniform(62, 120)
        x, z = math.cos(a) * d, math.sin(a) * d
        if max(abs(x), abs(z)) < A + 9:
            continue
        kk = rng.random()
        R = RY(rng.uniform(0, 3.14))
        if kk < 0.45:
            for s_ in range(int(rng.integers(1, 4))):
                I.box(T(x, 1.35 + 2.7 * s_, z) @ R, (0, 0, 0), (6.2, 2.66, 2.6), CONT_COL[int(rng.integers(0, 4))], 3, metal=0.3, rough=0.5)
        elif kk < 0.75:
            h = rng.uniform(4, 11)
            I.box(T(x, h / 2, z) @ R, (0, 0, 0), (rng.uniform(6, 16), h, rng.uniform(6, 14)), (0.2, 0.2, 0.2), 2)
        else:
            h = rng.uniform(6, 14)
            r = rng.uniform(3, 6)
            I.cyl(E, (x, h / 2, z), (r, h, r), (0.3, 0.3, 0.31), 9, metal=0.7, rough=0.5)
    for _ in range(90):
        a = rng.uniform(0, 6.283)
        d = rng.uniform(150, 520)
        x, z = math.cos(a) * d, math.sin(a) * d
        kind = rng.random()
        tone = rng.uniform(0.07, 0.15)
        col = (tone, tone * 0.97, tone * 0.95)
        if kind < 0.38:      # chimney
            h = rng.uniform(50, 130)
            r = rng.uniform(3.5, 7.0)
            I.cyl(E, (x, h / 2, z), (r, h, r), col, 2)
            I.sph(E, (x, h + 0.5, z), (1.3, 1.3, 1.3), (1.0, 0.1, 0.05), 4, emis=14.0)
            I.cyl(E, (x, h * 0.86, z), (r + 0.3, 3.0, r + 0.3), (0.45, 0.1, 0.08), 2)
        elif kind < 0.5:   # cooling tower
            h = rng.uniform(45, 80)
            r = rng.uniform(30, 46)
            I.cyl(E, (x, h * 1.02, z), (r * 0.9, h * 0.06, r * 0.9), col, 2)
            I.cyl(E, (x, h * 0.3, z), (r, h * 0.6, r), col, 2)
            I.cyl(E, (x, h * 0.8, z), (r * 0.82, h * 0.4, r * 0.82), col, 2)
        elif kind < 0.6:    # gas holder
            r = rng.uniform(12, 20)
            I.sph(E, (x, r * 0.55, z), (r, r, r), col, 2, metal=0.2, rough=0.8)
        else:               # block building
            w_, h, dd = rng.uniform(14, 44), rng.uniform(12, 46), rng.uniform(14, 40)
            R = RY(rng.uniform(0, 3.14))
            I.box(T(x, h / 2, z) @ R, (0, 0, 0), (w_, h, dd), col, 2)
            if rng.random() < 0.5:
                I.box(T(x, h + 3, z) @ R, (w_ * 0.2, 0, 0), (w_ * 0.3, 6, dd * 0.4), col, 2)
            if rng.random() < 0.6:
                for i in range(int(rng.integers(2, 6))):
                    I.box(T(x, rng.uniform(h * 0.3, h * 0.9), z) @ R, (rng.uniform(-0.4, 0.4) * w_, 0, dd / 2 + 0.2), (rng.uniform(1.5, 4), 0.8, 0.2),
                          (1.0, 0.72, 0.38), 4, emis=rng.uniform(2, 6))
    return I.arrays(), lights


# ====================================================================== mech rig
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mech_rig(I, mid, st, anim):
    """Append the instances of one mech. st: interpolated kernel state row. anim: dict with
    recoil_c, recoil_l, flash, dead_t (time since death or None), t.  Returns dict of FX anchor points."""
    team, cls = G.ROSTER[mid][1], G.ROSTER[mid][2]
    s = G.CLASSES[cls]['scale']
    heavy = cls == 'bulwark'
    tc = TEAM[team]
    main, sec, emi = tc['main'], tc['sec'], tc['emi']
    if not heavy:
        main = tuple(min(1.0, c * 1.25 + 0.02) for c in main)
    x, y, z = float(st[0]), float(st[1]), float(st[2])
    vx, vz = float(st[3]), float(st[5])
    yaw, aim_yaw, pitch = float(st[6]), float(st[7]), float(st[8])
    flags = int(st[12])
    heat = float(st[11]) / 100.0
    charge = float(st[13])
    thrust = float(st[23])
    shield_f = float(st[10]) / G.CLASSES[cls]['shield']
    dead_t = anim.get('dead_t')
    dk = 0.0 if dead_t is None else smooth(0.0, 0.8, dead_t)
    burn = 0.0
    if dead_t is not None:
        burn = min(1.0, dead_t * 4.0) + (0.35 + 0.65 * math.exp(-dead_t * 0.25))
    flash = anim.get('flash', 0.0)
    kw = dict(burn=burn, emis=flash)
    live = 1.0 if dead_t is None else max(0.0, 1.0 - dead_t * 3.0)
    speed = math.hypot(vx, vz)
    dash = 1.0 if flags & G.F_DASH else 0.0
    # ---- pelvis
    f0, f1 = np.array(st[15:18], float), np.array(st[18:21], float)
    Ry = RY(yaw)
    hipY = 2.62 * s
    ankle = 0.42 * s
    Lmax = 2.86 * s
    hips = []
    for i, side in ((0, 1.0), (1, -1.0)):
        h = np.array([x, 0, z]) + Ry[:3, :3] @ np.array([side * 0.8 * s, 0, 0])
        hips.append(h)
        f = f0 if i == 0 else f1
        dh = math.hypot(h[0] - f[0], h[2] - f[2])
        reach = math.sqrt(max(Lmax * Lmax - dh * dh, 0.25))
        hipY = min(hipY, (f[1] - y) + ankle + reach)
    hipY = max(hipY, 1.2 * s) * (1.0 - 0.5 * dk)
    lean_a = min(0.2, speed * 0.012) + 0.3 * dash
    lean_ax = (vz, 0.0, -vx)
    Rlean = axis_rot(lean_ax, lean_a) if speed > 0.5 else np.eye(4)
    Pm = T(x, y + hipY, z) @ Rlean @ Ry
    I.box(Pm, (0, -0.05 * s, 0), (1.5 * s, 0.6 * s, 1.1 * s), main, 0, **kw)
    I.box(Pm, (0, -0.32 * s, 0.5 * s), (0.6 * s, 0.75 * s, 0.4 * s), sec, 0, rot=RX(0.2), **kw)
    I.box(Pm, (0, -0.3 * s, -0.5 * s), (0.9 * s, 0.6 * s, 0.35 * s), DARK, 1, rot=RX(-0.2), metal=0.85, rough=0.5, **kw)
    for side in (1.0, -1.0):
        I.cyl(Pm, (side * 0.8 * s, -0.1 * s, 0), (0.62 * s, 0.5 * s, 0.62 * s), DARK, 1, rot=RZ(math.pi / 2), metal=0.9, rough=0.4, **kw)
    # ---- legs (2-bone IK, knees forward)
    fw = Ry[:3, :3] @ np.array([0, 0, 1.0])
    a_len, b_len = 1.42 * s, 1.5 * s
    for i, side in ((0, 1.0), (1, -1.0)):
        H = (Pm @ np.array([side * 0.8 * s, -0.1 * s, 0, 1.0]))[:3]
        f = f0 if i == 0 else f1
        A = np.array([f[0], f[1] + ankle, f[2]])
        d = A - H
        dl = np.linalg.norm(d)
        dl_c = min(dl, (a_len + b_len) * 0.999)
        dn = d / max(dl, 1e-6)
        xk = (a_len * a_len - b_len * b_len + dl_c * dl_c) / (2 * dl_c)
        hk = math.sqrt(max(a_len * a_len - xk * xk, 0.0))
        perp = fw - dn * float(fw @ dn)
        perp /= max(np.linalg.norm(perp), 1e-6)
        K = H + dn * xk + perp * hk
        A2 = H + dn * dl_c
        I.add('box', limb(H, K, 0.62 * s, 0.78 * s, fw), main, 0, **kw)
        I.add('box', limb(K, A2, 0.5 * s, 0.6 * s, fw), sec if not heavy else main, 0, **kw)
        Mk = T(*K) @ Ry
        I.cyl(Mk, (0, 0, 0), (0.66 * s, 0.7 * s, 0.66 * s), DARK, 1, rot=RZ(math.pi / 2), metal=0.9, rough=0.4, **kw)
        I.box(Mk, (0, 0.05 * s, 0.38 * s), (0.56 * s, 0.7 * s, 0.22 * s), sec, 0, rot=RX(-0.15), **kw)
        pa = H + (K - H) * 0.35 - fw * 0.42 * s
        pb = K + (A2 - K) * 0.55 - fw * 0.36 * s
        I.add('cyl', limb(pa, pb, 0.16 * s, 0.16 * s, fw), STEEL, 9, metal=0.95, rough=0.3, **kw)
        if heavy:
            out = Ry[:3, :3] @ np.array([side, 0, 0.0])
            I.add('box', limb(H + out * 0.42 * s + np.array([0, 0.25 * s, 0]), K + out * 0.42 * s, 0.14 * s, 0.9 * s, fw), sec, 0, **kw)
        lift = max(0.0, f[1] - y)
        Mf = T(f[0], f[1], f[2]) @ Ry @ RX(min(0.5, lift * 0.9))
        I.box(Mf, (0, 0.2 * s, 0.18 * s), (0.82 * s, 0.4 * s, 1.5 * s), DARK, 1, metal=0.85, rough=0.5, **kw)
        I.box(Mf, (0, 0.3 * s, 0.75 * s), (0.9 * s, 0.34 * s, 0.5 * s), main, 0, rot=RX(0.3), **kw)
        I.box(Mf, (0, 0.5 * s, -0.1 * s), (0.5 * s, 0.6 * s, 0.6 * s), DARK, 1, metal=0.85, rough=0.5, **kw)
    # ---- torso
    rc, rl = anim.get('recoil_c', 0.0), anim.get('recoil_l', 0.0)
    tp = -0.03 * rc - 0.16 * rl + 0.5 * dk
    Rl2 = axis_rot(lean_ax, lean_a * 0.6) if speed > 0.5 else np.eye(4)
    Tm = T(x, y + hipY + 0.5 * s, z) @ Rl2 @ RY(aim_yaw) @ RX(tp) @ RZ(0.3 * dk)
    sw = 1.12 if heavy else 1.0

    def q(v):
        return tuple(c * s for c in v)
    I.cyl(Tm, q((0, 0.1, 0)), q((0.95, 0.5, 0.95)), DARK, 1, metal=0.9, rough=0.4, **kw)
    I.box(Tm, q((0, 1.0, 0.0)), q((2.0 * sw, 1.3, 1.5)), main, 0, **kw)
    I.box(Tm, q((0, 1.28, 0.82)), q((1.6 * sw, 0.72, 0.6)), sec, 0, rot=RX(-0.45), **kw)
    I.box(Tm, q((0, 0.62, 0.8)), q((1.2 * sw, 0.46, 0.3)), DARK, 1, metal=0.85, rough=0.45, **kw)
    for i in (-1, 0, 1):
        I.box(Tm, q((i * 0.34 * sw, 0.62, 0.96)), q((0.22, 0.3, 0.04)), emi, 4, emis=2.5 * live, burn=burn)
    I.box(Tm, q((0, 1.8, -0.15)), q((1.3 * sw, 0.36, 1.0)), DARK, 1, metal=0.85, rough=0.45, **kw)
    I.box(Tm, q((0, 2.05, 0.35)), q((0.62, 0.5, 0.75)), main, 0, **kw)
    I.box(Tm, q((0, 2.08, 0.735)), q((0.5, 0.13, 0.06)), emi, 8, emis=9.0 * live, burn=burn)
    I.box(Tm, q((0, 2.42, 0.12)), q((0.08, 0.36, 0.6)), sec, 0, **kw)
    I.box(Tm, q((-0.62, 2.55, -0.45)), q((0.04, 1.3, 0.04)), DARK, 1, metal=0.8, rough=0.5, **kw)
    I.sph(Tm, q((-0.62, 3.22, -0.45)), q((0.1, 0.1, 0.1)), emi, 4, emis=8.0 * live)
    I.box(Tm, q((0, 1.15, -1.05)), q((1.45 * sw, 1.15, 0.78)), DARK, 1, metal=0.85, rough=0.5, **kw)
    nozzles = []
    Rn = RX(-2.214)
    for sx in (0.42, -0.42):
        I.cyl(Tm, q((sx * sw, 0.72, -1.5)), q((0.52, 0.7, 0.52)), STEEL, 9, rot=Rn, metal=0.9, rough=0.35, **kw)
        I.cyl(Tm, q((sx * sw, 0.72 - 0.2, -1.5 - 0.27)), q((0.4, 0.08, 0.4)), (1.0, 0.55, 0.2), 4, rot=Rn, emis=(0.08 + 16.0 * thrust) * live)
        p = Tm @ np.array([sx * sw * s, (0.72 - 0.24) * s, (-1.5 - 0.32) * s, 1.0])
        dvec = Tm[:3, :3] @ np.array([0, -0.6, -0.8])
        nozzles.append((p[:3], dvec))
    hc = (1.0, 0.28 + 0.5 * heat * heat, 0.04 + 0.5 * heat ** 4)
    for i in range(3):
        I.box(Tm, q((0, 1.38 + 0.17 * i, -1.45)), q((1.0 * sw, 0.07, 0.06)), hc, 4, emis=(0.15 + 9.0 * heat * heat) * live)
    if not heavy:
        for sx in (1.0, -1.0):
            I.box(Tm, q((sx * 0.85, 1.9, -1.2)), q((0.08, 1.2, 0.7)), sec, 0, rot=RX(-0.5) @ RZ(-sx * 0.3), **kw)
    anchors = dict(nozzles=nozzles, chest=(Tm @ np.array([0, 1.0 * s, 0, 1.0]))[:3], vent=(Tm @ np.array([0, 1.9 * s, -1.2 * s, 1.0]))[:3])
    for side in (1.0, -1.0):
        I.box(Tm, q((side * 1.5 * sw, 1.55, 0)), q((0.85, 0.75, 1.2)), main, 0, **kw)
        I.box(Tm, q((side * 1.55 * sw, 1.98, 0)), q((0.9, 0.12, 0.9)), sec, 0, **kw)
        if heavy:
            I.box(Tm, q((side * 1.82 * sw, 1.45, 0)), q((0.5, 1.1, 1.5)), sec, 0, rot=RZ(-side * 0.22), **kw)
        I.sph(Tm, q((side * 1.5 * sw, 2.12, 0.0)), q((0.2, 0.2, 0.2)), emi, 4, emis=(1.0 + 7.0 * max(0.0, shield_f)) * live)
        I.box(Tm, q((side * 1.7 * sw, 0.95, 0.2)), q((0.34, 0.7, 0.5)), DARK, 1, metal=0.85, rough=0.45, **kw)
        Am = Tm @ T(side * 1.85 * s, 0.65 * s, 0.35 * s) @ RX(-pitch + 0.75 * dk - (1.05 if side > 0 else 0.0) * anim.get('victory', 0.0))
        if side < 0:          # autocannon
            r_ = rc * 0.3
            I.box(Am, q((0, 0, 0.3)), q((0.6, 0.7, 1.5)), main, 0, **kw)
            I.cyl(Am, q((0, -0.46, -0.1)), q((0.78, 0.52, 0.78)), DARK, 1, rot=RZ(math.pi / 2), metal=0.85, rough=0.45, **kw)
            I.box(Am, q((0, 0.05, 1.3 - r_ * 0.3)), q((0.36, 0.36, 0.9)), DARK, 1, metal=0.85, rough=0.45, **kw)
            for bx in (0.1, -0.1):
                I.cyl(Am, q((bx, 0.05, 1.75 - r_)), q((0.16, 1.5, 0.16)), STEEL, 9, rot=RX(math.pi / 2), metal=0.95, rough=0.3, **kw)
            I.box(Am, q((0, 0.05, 2.42 - r_)), q((0.38, 0.27, 0.26)), DARK, 1, metal=0.85, rough=0.45, **kw)
            I.box(Am, q((0, 0.42, 0.3)), q((0.3, 0.14, 1.0)), sec, 0, **kw)
            anchors['muzzle_c'] = (Am @ np.array([0, 0.05 * s, 2.6 * s, 1.0]))[:3]
            anchors['eject'] = (Am @ np.array([-0.35 * s, 0.2 * s, 0.2 * s, 1.0]))[:3]
        else:                 # energy lance
            glow = (1.2 + 9.0 * charge + 14.0 * rl) * live
            I.box(Am, q((0, 0, 0.25)), q((0.56, 0.66, 1.3)), main, 0, **kw)
            I.cyl(Am, q((0, 0, 1.6)), q((0.2, 1.5, 0.2)), STEEL, 9, rot=RX(math.pi / 2), metal=0.95, rough=0.3, **kw)
            for zc in (1.1, 1.45, 1.8):
                I.cyl(Am, q((0, 0, zc)), q((0.46, 0.08, 0.46)), emi, 4, rot=RX(math.pi / 2), emis=glow, burn=burn)
            for bx in (0.24, -0.24):
                I.box(Am, q((bx, 0, 1.75)), q((0.06, 0.34, 1.35)), sec, 0, **kw)
            I.box(Am, q((0, 0.42, 0.25)), q((0.3, 0.14, 0.9)), sec, 0, **kw)
            tip = (Am @ np.array([0, 0, 2.5 * s, 1.0]))[:3]
            if charge > 0.02 and live > 0:
                d_ = (0.18 + 0.55 * charge) * s
                I.sph(Am, q((0, 0, 2.5)), (d_, d_, d_), emi, 4, emis=6.0 + 40.0 * charge)
            anchors['muzzle_l'] = tip
    anchors['aim_dir'] = Tm[:3, :3] @ np.array([0, math.sin(pitch), math.cos(pitch)])
    return anchors


def tank_instances(I, world, tank_dead, t):
    E = np.eye(4)
    for i in world.tanks:
        c = world.cols[i]
        cx, cz, h = c['cx'], c['cz'], c['h']
        td = tank_dead.get(i)
        if td is None or t < td:
            I.cyl(E, (cx, h / 2, cz), (2.5, h, 2.5), (0.52, 0.10, 0.05), 0, metal=0.4, rough=0.45)
            I.cyl(E, (cx, h * 0.62, cz), (2.54, 0.5, 2.54), (0.5, 0.4, 0.1), 5, metal=0.3, rough=0.6)
            I.sph(E, (cx, h, cz), (2.45, 0.9, 2.45), (0.52, 0.10, 0.05), 0, metal=0.4, rough=0.45)
            I.cyl(E, (cx, 0.15, cz), (2.8, 0.3, 2.8), DARK, 1, metal=0.85, rough=0.5)
            I.cyl(E, (cx + 0.6, h + 0.5, cz), (0.22, 0.6, 0.22), STEEL, 9, metal=0.9, rough=0.4)
        else:
            b = 1.0 + (0.3 + 0.7 * math.exp(-(t - td) * 0.3))
            I.cyl(E, (cx, 0.45, cz), (2.5, 0.9, 2.5), (0.3, 0.1, 0.05), 0, metal=0.4, rough=0.6, burn=b)
            I.cyl(E, (cx, 0.15, cz), (2.8, 0.3, 2.8), DARK, 1, metal=0.85, rough=0.5, burn=b)
            for k in range(5):
                a = k * 1.2566 + i
                I.box(T(cx + math.cos(a) * 1.15, 1.2, cz + math.sin(a) * 1.15) @ RY(-a) @ RZ(0.5 + 0.2 * math.sin(k * 7.0)), (0, 0, 0), (0.08, 1.5 + 0.5 * math.sin(k * 3.0), 1.0),
                      (0.3, 0.1, 0.05), 0, metal=0.4, rough=0.6, burn=b)
