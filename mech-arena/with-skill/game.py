import numpy as np
from math import sin, cos, atan2, hypot, pi
from types import SimpleNamespace as NS
TAU = 2*pi; DT = 1/240; T_GO = 7; T_SD = 43; R = 56; RM = 2.2; SEED = 301
wrap = lambda a: (a + pi) % TAU - pi
clamp = lambda v, a, b: max(a, min(b, v))

# arena rows: x y z hx hy hz yaw tilt mat round taper r g b solid   (mat: 0 armor 1 metal 2 concrete 3 rust 4 hazard 5 emissive 6 ground)
ar = np.random.default_rng(5); BOX = []; W = R + 2
CON, STEEL, HAZ, GLOW = (.3, .29, .27), (.16, .17, .19), (.85, .55, .04), ((5, 1.8, .3), (.3, 2.5, 5))
def box(x, z, hx, hy, hz, mat, col, y=0, yaw=0, tilt=0, rnd=0, tap=0, solid=1, sym=1):
    for s in (1, -1)[:1 + sym]: BOX.append((s*x, y + hy, s*z, hx, hy, hz, yaw + pi*(s < 0), tilt, mat, rnd, tap, *col, solid))
box(0, 0, 400, .5, 400, 6, (.3, .3, .3), y=-1, solid=0, sym=0)
box(0, W, W + 2, 5, 2, 2, CON)
for s in (1, -1):
    box(W, s*(W + 11)/2, 2, 5, (W - 7)/2, 2, CON); box(W, s*10.6, 2.6, 7, 1.6, 4, HAZ)
    box(s*(R - 4), R - 4, .6, 12, .6, 1, STEEL); box(s*(R - 5.2), R - 5.2, 2, 1, .5, 5, (8, 6.5, 4), y=23, yaw=s*pi/4 + pi, tilt=.5, solid=0)
    box(s*30, R - 5, 1, 10, 1, 1, STEEL); box(W - 2.4, 0, .15, .3, 8.5, 5, GLOW[s < 0], y=10.2, solid=0, sym=0)
    BOX[-1] = (-s*BOX[-1][0],) + BOX[-1][1:]
box(W, 0, 2.3, 1.4, 12.4, 1, STEEL, y=11, solid=0); box(0, R - 5, 33, .9, 1.1, 1, STEEL, y=20, solid=0)
box(0, 0, 8.5, .25, 8.5, 2, CON, sym=0); box(0, 0, 5, 6.5, 5, 3, (.33, .2, .13), rnd=1, sym=0)
box(0, 0, 5.3, .4, 5.3, 1, STEEL, y=12.6, rnd=1, sym=0, solid=0)
K = []
for kind in (0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4):
    hx, hy, hz = ((6.2, 2.6, 2.6), (5.5, 4.2, .9), (1.6, ar.uniform(3.5, 6.5), 1.6), (3.4, 4.6, 3.4), (4.2, 1.2, .8))[kind]
    if ar.random() < .5: hx, hz = hz, hx
    while 1:
        x, z = ar.uniform(-45, 45, 2)
        if hypot(x, z) > 16 and hypot(abs(x) - 38, z) > 14 and all(abs(x - a) > hx + c + 6 or abs(z - b) > hz + d + 6 for a, b, c, d in K): break
    K += [(x, z, hx, hz), (-x, -z, hx, hz)]
    col = ((.42, .13, .07), (.16, .28, .34), (.36, .33, .14), (.5, .47, .42))[ar.integers(4)]
    box(x, z, hx, hy, hz, (3, 2, 2, 3, 4)[kind], (col, CON, CON, col, HAZ)[kind], rnd=kind == 3)
    if kind == 0 and ar.random() < .6: box(x + (hx > hz)*1.5, z + (hz > hx)*1.5, hx, hy, hz, 3, (.3, .31, .3), y=2*hy)
    if kind == 3: box(x, z, hx + .12, .3, hz + .12, 4, HAZ, y=6, rnd=1, solid=0)
    for _ in range(5):
        s = ar.uniform(.3, 1.1); a = ar.uniform(0, TAU)
        box(x + (hx + 2.5*s)*cos(a)*1.2, z + (hz + 2.5*s)*sin(a)*1.2, s, s*.6, s*.8, 2, CON, y=-s*.2, yaw=a, tilt=ar.uniform(-.5, .5), solid=0)
for i in range(70):
    a, d, h = ar.uniform(0, TAU), ar.uniform(100, 260), ar.uniform(14, 70); ch = i % 5 == 0; w = 4 if ch else ar.uniform(8, 22)
    box(d*cos(a), d*sin(a), w, h, w if ch else ar.uniform(8, 22), 2, (.16, .16, .17), yaw=a, rnd=ch, tap=.45*ch, solid=0, sym=0)
    if ch: box(d*cos(a), d*sin(a), 1, 1, 1, 5, (12, .6, .2), y=2*h, rnd=2, solid=0, sym=0)
BOX = np.array(BOX); SOL = BOX[BOX[:, 14] == 1]; BC, BH, BRD = SOL[:, :3], SOL[:, 3:6], SOL[:, 9] == 1
CX0, CX1, CZ0, CZ1, CT = SOL[:, 0] - SOL[:, 3], SOL[:, 0] + SOL[:, 3], SOL[:, 2] - SOL[:, 5], SOL[:, 2] + SOL[:, 5], SOL[:, 1] + SOL[:, 4]
GRID = {}
for row in zip(CX0, CX1, CZ0, CZ1, CT, BRD):
    for i in range(int((row[0] - 3.5)//8), int((row[1] + 3.5)//8) + 1):
        for j in range(int((row[2] - 3.5)//8), int((row[3] + 3.5)//8) + 1): GRID.setdefault((i, j), []).append(row)

def blocked(ax, az, bx, bz, pad=0, hmin=4):
    dx, dz = bx - ax or 1e-9, bz - az or 1e-9
    a, b, c, d = (CX0 - pad - ax)/dx, (CX1 + pad - ax)/dx, (CZ0 - pad - az)/dz, (CZ1 + pad - az)/dz
    lo, hi = np.maximum(np.minimum(a, b), np.minimum(c, d)), np.minimum(np.maximum(a, b), np.maximum(c, d))
    return bool(((lo < hi) & (hi > 0) & (lo < 1) & (CT > hmin)).any())
CP = [(x, z) for x0, x1, z0, z1, top in zip(CX0, CX1, CZ0, CZ1, CT) if top > 5 and x1 - x0 < 20 > z1 - z0
      for x, z in (((x0 + x1)/2, z0 - 3.4), ((x0 + x1)/2, z1 + 3.4), (x0 - 3.4, (z0 + z1)/2), (x1 + 3.4, (z0 + z1)/2))
      if max(abs(x), abs(z)) < R - 3 and not blocked(x, z, x + .1, z + .1, 2.3, 1)]

MECHS = [('KILN', 0, 0), ('BRAND', 0, 1), ('RIME', 1, 0), ('FJORD', 1, 1)]   # name, team, class
CLS = [(110, 50, 11, 2.8, 24), (150, 60, 8.5, 2, 32)]   # hull, shield, speed, aim rate, preferred range
F = 'x y z vx vz yaw aim pit hp sh heat oh ph rk re chg dash gnd alive od'.split()

def collide(m):
    fl = 0
    for x0, x1, z0, z1, top, rd in GRID.get((int(m.x//8), int(m.z//8)), ()):
        qx, qz = clamp(m.x, x0, x1), clamp(m.z, z0, z1)
        if rd:
            cx, cz, rr = (x0 + x1)/2, (z0 + z1)/2, (x1 - x0)/2; d = hypot(m.x - cx, m.z - cz) or 1e-6
            qx, qz = cx + (m.x - cx)/d*min(d, rr), cz + (m.z - cz)/d*min(d, rr)
        dx, dz = m.x - qx, m.z - qz; d = hypot(dx, dz)
        if m.y > top - .8: fl = max(fl, top*(d < 1))
        elif d > 1e-6: m.x += dx/d*max(0, RM - d); m.z += dz/d*max(0, RM - d)
        elif min(m.x - x0, x1 - m.x) < min(m.z - z0, z1 - m.z): m.x = x0 - RM if m.x - x0 < x1 - m.x else x1 + RM
        else: m.z = z0 - RM if m.z - z0 < z1 - m.z else z1 + RM
    return fl

def play(seed):
    rng = np.random.default_rng(seed); EV = []; S = []; PS = []; P = np.zeros((0, 10)); k = 0; end = 80/DT
    ms = [NS(i=i, name=n, team=tm, c=c, x=(2*tm - 1)*(R + 24.), y=0., z=(2*(i % 2) - 1)*4., vx=0., vy=0., vz=0., yaw=pi/2 - pi*tm, aim=pi/2 - pi*tm,
             pit=0., hp=CLS[c][0], sh=CLS[c][1], heat=0., oh=0, ph=0., rk=0., re=0., chg=0., dash=0., gnd=1, alive=1, od=0, dcd=0., kcd=0., ecd=0.,
             sd=9., tgt=None, mode='fight', goal=None, cv=None, ct=0, mx=0., mz=0., sdir=1 - 2*(i % 2), nx=0., nz=0., fk=0, fc=0, cool=0,
             stuck=0, wd=None, wj=0, st=[0]*5) for i, (n, tm, c) in enumerate(MECHS)]
    def ev(kind, i, p, q=()): EV.append((k, kind, i, p, q))
    def hurt(m, dmg, pt, o, p):
        mult = (.5, 1.6)[pt]; e = dmg*mult; m.sd = 0; o.st[2] += 1; o.st[3] += dmg; ev('hit', m.i, p, (pt, m.sh > 0))
        if m.sh > e: m.sh -= e; return
        if m.sh > 0: ev('sb', m.i, (m.x, m.y + 3.5, m.z))
        m.hp -= (e - m.sh)/mult; m.sh = 0
        if m.hp <= 0 and m.alive: m.alive = 0; m.hp = 0; o.st[4] += 1; ev('kill', m.i, (m.x, m.y + 3.5, m.z), (o.i, pt))
    def think(m):
        foes = [o for o in ms if o.alive and o.team != m.team]; mates = [o for o in ms if o.alive and o.team == m.team and o is not m]
        hp, shm, spd, turn, pr = CLS[m.c]; m.fk = m.fc = 0; s = 2*m.team - 1; w = 2*(m.i % 2) - 1
        if t < T_GO: m.goal = None if t < 1 else (s*36, w*13) if abs(m.x) < 52 else (s*50, w*4)
        elif not foes: m.goal = m.tgt = None
        else:
            if not mates and len(foes) > 1 and not m.od: m.od = 1; ev('od', m.i, (m.x, m.y, m.z))
            los = {o.i: not blocked(m.x, m.z, o.x, o.z) for o in foes}
            o = m.tgt = min(foes, key=lambda o: hypot(o.x - m.x, o.z - m.z) + .25*(o.hp + o.sh) - 25*los[o.i] - 12*any(a.tgt is o for a in mates) - 8*(o is m.tgt))
            d = hypot(o.x - m.x, o.z - m.z); see = los[o.i]; j = .5 + .09*hypot(o.vx, o.vz)
            m.nx = .6*m.nx + rng.normal()*j; m.nz = .6*m.nz + rng.normal()*j
            if m.mode == "fight" and (m.oh or t < T_SD and m.sh <= 0 and m.hp < (.3 if m.od else .55)*hp): m.mode = 'cover'; m.ct = 0; m.cv = None
            elif m.mode == "cover" and not m.oh and (m.sh > .6*shm or m.ct > 56 or t >= T_SD): m.mode = 'fight'
            if m.mode == 'cover':
                m.ct += 1
                if not m.cv or any(not blocked(*m.cv, o.x, o.z) for o in foes):
                    c = [(hypot(x - m.x, z - m.z), x, z) for x, z in CP if all(blocked(x, z, o.x, o.z) for o in foes)]
                    m.cv = min(c)[1:] if c else (clamp(2*m.x - o.x, 4 - R, R - 4), clamp(2*m.z - o.z, 4 - R, R - 4))
                m.goal = m.cv
            else:
                if rng.random() < .07: m.sdir = -m.sdir
                a = atan2(m.x - o.x, m.z - o.z) + m.sdir*(.45 if see else .9); rr = pr*(1 if see else .6)*(.7 if o.hp < 40 else 1)
                gx, gz = o.x + sin(a)*rr, o.z + cos(a)*rr
                if max(abs(gx), abs(gz)) > R - 4: m.sdir = -m.sdir
                m.goal = clamp(gx, 4 - R, R - 4), clamp(gz, 4 - R, R - 4)
            m.cool = m.heat > 84 or m.cool and m.heat > 52
            m.fk = see and d < 62 and (not m.cool or o.hp < 25 and m.heat < 93) and not (o.hp + o.sh/1.6 <= 40 and m.ecd < 1 and m.heat < 70); m.fc = see and d < 75 and m.heat < 70
            if m.dcd <= 0 and not m.oh and m.heat < 88:
                for p in P[(P[:, 6] == 1) & (P[:, 7] != m.team)]:
                    rx, rz = m.x - p[0], m.z - p[2]; tc = (rx*p[3] + rz*p[5])/(p[3]**2 + p[5]**2)
                    if 0 < tc < .55 and hypot(rx - p[3]*tc, rz - p[5]*tc) < 3.5 and rng.random() < (.85, .55)[m.c]:
                        a = atan2(p[3], p[5]) + m.sdir*pi/2; m.wd = sin(a), cos(a)
                if not m.wd and hypot(m.goal[0] - m.x, m.goal[1] - m.z) > 16 and (m.mode == 'cover' or d > pr + 16 or m.sd < .5 and rng.random() < .3): m.wd = 1
            if rng.random() < .025: m.wj = 1
        m.mx = m.mz = 0
        if m.goal and hypot(m.goal[0] - m.x, m.goal[1] - m.z) > 1.5:
            a0 = atan2(m.goal[0] - m.x, m.goal[1] - m.z)
            for da in (0, .6, -.6, 1.2, -1.2, 1.9, -1.9):
                a = a0 + da*m.sdir
                if not blocked(m.x, m.z, m.x + sin(a)*7, m.z + cos(a)*7, 2, m.y + .8): break
            m.mx, m.mz = sin(a), cos(a); m.stuck = m.stuck + 1 if hypot(m.vx, m.vz) < 2 and t > 2 else 0
            if m.stuck > 4: m.wj = 1; m.sdir = -m.sdir; m.stuck = 0
            if m.wd == 1: m.wd = m.mx, m.mz
        if m.wd == 1: m.wd = None
    while k < end:
        t = k*DT
        if k in (T_GO/DT, T_SD/DT): ev(("go", "sd")[t > T_GO], 0, (0, 0, 0))
        for m in ms:
            if not m.alive: continue
            if k % 30 == m.i*7: think(m)
            hp, shm, spd, turn, pr = CLS[m.c]; o = m.tgt; e = 9; wp = 0
            if o and o.alive:
                d = hypot(o.x - m.x, o.z - m.z); ld = d/(58 if m.chg else 95)
                e = wrap(atan2(o.x + o.vx*ld + m.nx - m.x, o.z + o.vz*ld + m.nz - m.z) - m.aim); wp = atan2(o.y - m.y - .6, d)
                m.aim += clamp(e, -turn*DT, turn*DT)
            m.pit += clamp(wp - m.pit, -2*DT, 2*DT); m.dcd -= DT; m.kcd -= DT; m.ecd -= DT; m.sd += DT
            if m.wd and m.dcd <= 0 and not m.oh:
                m.vx, m.vz = m.wd[0]*30, m.wd[1]*30; m.dash = .3; m.dcd = 1.5 if m.od else 2.5; m.heat += 14; ev('dash', m.i, (m.x, m.y, m.z), m.wd)
            m.wd = None
            if m.dash > 0: m.dash -= DT
            else:
                a = (9 if m.gnd else 1.2)*DT; sp = spd*(1.15 if m.od else 1)*(.5 if m.oh else 1)
                m.vx += (m.mx*sp - m.vx)*a; m.vz += (m.mz*sp - m.vz)*a
            if m.wj and m.gnd and not m.oh: m.vy = 19; m.gnd = 0; m.heat += 8; ev('jump', m.i, (m.x, m.y, m.z))
            m.wj = 0; m.vy -= 32*DT; m.x += m.vx*DT; m.y += m.vy*DT; m.z += m.vz*DT; fl = collide(m)
            for b in ms:
                d = hypot(m.x - b.x, m.z - b.z)
                if b is not m and b.alive and 0 < d < 2*RM and abs(m.y - b.y) < 7: m.x += (m.x - b.x)/d*(RM - d/2); m.z += (m.z - b.z)/d*(RM - d/2)
            if m.y <= fl:
                if m.vy < -8: ev('land', m.i, (m.x, fl, m.z))
                m.y = fl; m.vy = 0; m.gnd = 1
            else: m.gnd = 0
            v = hypot(m.vx, m.vz); ty = m.aim; pph = m.ph
            if v > 1:
                ty = atan2(m.vx, m.vz); back = abs(wrap(ty - m.aim)) > 1.9; ty += pi*back; m.ph += v*DT*.85*(1 - 2*back)*m.gnd
            m.yaw += clamp(wrap(ty - m.yaw), -5*DT, 5*DT)
            if int(m.ph/pi) != int(pph/pi): ev('step', m.i, (m.x, m.y, m.z))
            m.heat = max(0, m.heat - 14*(1.8 if m.od else 1)*(1.5 if m.oh else 1)*DT); m.rk *= 1 - 14*DT; m.re *= 1 - 5*DT
            if m.heat >= 100 and not m.oh: m.oh = 1; m.chg = 0; ev('oh', m.i, (m.x, m.y + 5, m.z))
            elif m.oh and m.heat < 35: m.oh = 0
            if m.sd > (2.5 if m.od else 4.5) and t < T_SD: m.sh = min(shm, m.sh + 14*DT)
            if t > T_GO and not m.oh and o and o.alive:
                f = np.array((sin(m.aim)*cos(m.pit), sin(m.pit), cos(m.aim)*cos(m.pit))); r = np.array((-cos(m.aim), 0, sin(m.aim)))
                if m.fk and m.kcd <= 0 and abs(e) < .09:
                    p = (m.x, m.y + 4.4, m.z) + r*2.1 + f*3.6; m.kcd = .1; m.heat += 2.2; m.rk = 1; m.st[0] += 1; ev('fk', m.i, tuple(p), tuple(f))
                    P = np.vstack([P, [*p, *(f + rng.normal(size=3)*.02)*95, 0, m.team, m.i, 1.2]])
                if m.fc and m.ecd <= 0 or m.chg > .5:
                    if m.chg == 0: ev('chg', m.i, (m.x, m.y + 4.4, m.z))
                    m.chg = min(1, m.chg + DT/1.1)
                    if m.chg == 1 and abs(e) < .06:
                        p = (m.x, m.y + 4.4, m.z) - r*2.1 + f*3.2; m.chg = 0; m.ecd = 2; m.heat += 24; m.re = 1; m.st[1] += 1; ev('fe', m.i, tuple(p), tuple(f))
                        P = np.vstack([P, [*p, *(f + rng.normal(size=3)*.008)*58, 1, m.team, m.i, 2.5]])
                else: m.chg = 0
        if len(P):
            P[:, :3] += P[:, 3:6]*DT; P[:, 4] -= 5*DT*(P[:, 6] == 0); P[:, 9] -= DT; x, y, z = P[:, 0], P[:, 1], P[:, 2]
            dx, dy, dz = abs(x[:, None] - BC[:, 0]), abs(y[:, None] - BC[:, 1]), abs(z[:, None] - BC[:, 2])
            who = np.full(len(P), -1); hit = (np.where(BRD, dx*dx + dz*dz < BH[:, 0]**2, (dx < BH[:, 0]) & (dz < BH[:, 2])) & (dy < BH[:, 1])).any(1) | (y < 0) | (P[:, 9] < 0)
            for m in ms:
                if m.alive: who[(P[:, 7] != m.team) & ((x - m.x)**2 + (z - m.z)**2 < 5.3) & (y > m.y + .3) & (y < m.y + 7.2)] = m.i
            hit |= who >= 0
            for j in np.nonzero(hit)[0]:
                p = P[j]; pt = int(p[6]); pos = tuple(p[:3]); o = ms[int(p[8])]
                if who[j] < 0: ev('wall', pt, pos, tuple(p[3:8]))
                elif ms[who[j]].alive: hurt(ms[who[j]], (2.4, 40)[pt], pt, o, pos)
                for m in ms:
                    d = hypot(pos[0] - m.x, pos[1] - m.y - 3.5, pos[2] - m.z)
                    if pt and m.alive and m.team != p[7] and m.i != who[j] and d < 6: hurt(m, 24*(1 - d/6), 1, o, pos)
            P = P[~hit]
        al = [sum(m.alive for m in ms if m.team == tm) for tm in (0, 1)]
        if end == 80/DT and 0 in al: ev('win', al.index(max(al)), (0, 0, 0)); end = k + 9/DT
        S.append([[getattr(m, f) for f in F] for m in ms]); PS.append(P[:, :8].copy()); k += 1
    return np.array(S, 'f4'), PS, EV, ms
