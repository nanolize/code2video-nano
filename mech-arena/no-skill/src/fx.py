"""Visual effects driven by kernel events: particles (smoke, fire, sparks, dust, glows),
shell casings / debris, shock rings, transient lights, scorch marks, shield flashes, shake."""
import math
import numpy as np
import game as G
import scene as SC

K_SMOKE, K_FIRE, K_SPARK, K_DUST, K_GLOW = 0, 1, 2, 3, 4
DUSTC = (0.34, 0.30, 0.255)


class FX:
    def __init__(self, seed=3):
        self.rng = np.random.default_rng(seed)
        self.n = 0
        N = 60000
        self.cap = N
        z3 = lambda: np.zeros((N, 3), 'f4')
        z1 = lambda: np.zeros(N, 'f4')
        self.pos, self.vel, self.c0, self.c1 = z3(), z3(), z3(), z3()
        self.age, self.life, self.s0, self.s1, self.a0, self.kind = z1(), z1(), z1(), z1(), z1(), z1()
        self.seed, self.rot, self.rotv, self.drag, self.grav, self.stretch = z1(), z1(), z1(), z1(), z1(), z1()
        self.debris = []
        self.rings = []
        self.lights = []
        self.scorch = []
        self.trauma = 0.0
        self.flash = 0.0
        self.shield_hit = {}       # mech id -> (t, local dir)
        self.shield_pulse = {}     # mech id -> t
        self.hull_flash = {}       # mech id -> t
        self.last_fire = {}        # (mech id, weapon) -> t
        self.dead_t = {}
        self.tank_dead = {}
        self.fires = []            # persistent fire emitters: dict(pos, t0, rate, size)
        self.acc = {}
        self.cam = np.zeros(3)

    # ------------------------------------------------------------------ emit
    def emit(self, n, pos, vel, life, s0, s1, c0, c1, a0, kind, drag=0.5, grav=0.0, stretch=0.0, rotv=0.0):
        n = int(n)
        if n <= 0:
            return
        if self.n + n > self.cap:
            n = self.cap - self.n
            if n <= 0:
                return
        i = slice(self.n, self.n + n)
        r = self.rng

        def bc(v, k=None):
            v = np.asarray(v, 'f4')
            if k is None:
                return np.broadcast_to(v, (n,)) if v.ndim < 1 else v[:n]
            return np.broadcast_to(v, (n, 3)) if v.ndim < 2 else v[:n]
        self.pos[i], self.vel[i], self.c0[i], self.c1[i] = bc(pos, 3), bc(vel, 3), bc(c0, 3), bc(c1, 3)
        self.life[i], self.s0[i], self.s1[i], self.a0[i] = bc(life), bc(s0), bc(s1), bc(a0)
        self.age[i] = 0.0
        self.kind[i] = kind
        self.seed[i] = r.random(n)
        self.rot[i] = r.uniform(0, 6.283, n)
        self.rotv[i] = r.uniform(-1, 1, n) * rotv
        self.drag[i], self.grav[i], self.stretch[i] = drag, grav, stretch
        self.n += n

    def rand_dir(self, n, up=0.0):
        v = self.rng.normal(0, 1, (n, 3)).astype('f4')
        v[:, 1] = np.abs(v[:, 1]) * (1.0 if up else 1.0) if up else v[:, 1]
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-6
        return v

    def light(self, pos, radius, color, life, t):
        self.lights.append(dict(pos=np.asarray(pos, float), r=radius, c=np.asarray(color, float), t0=t, life=life))

    def shake(self, pos, amt):
        d = float(np.linalg.norm(np.asarray(pos, float) - self.cam))
        self.trauma = min(1.0, self.trauma + amt / (1.0 + (d / 22.0) ** 2))

    def poisson(self, key, rate, dt):
        a = self.acc.get(key, 0.0) + rate * dt
        k = int(a)
        self.acc[key] = a - k
        return k

    # ------------------------------------------------------------------ effects
    def sparks(self, pos, nrm, n, col, speed=9.0, life=0.45, size=0.035):
        r = self.rng
        d = self.rand_dir(n)
        v = d * r.uniform(0.3, 1.0, (n, 1)).astype('f4') * speed + np.asarray(nrm, 'f4') * speed * 0.6
        self.emit(n, pos, v, r.uniform(0.5, 1.0, n) * life, size, size * 0.5, col, np.asarray(col) * 0.5, r.uniform(5, 12, n), K_SPARK,
                  drag=1.2, grav=14.0, stretch=0.045)

    def dust(self, pos, n, speed=2.0, size=1.2, life=1.0, alpha=0.25, up=0.6, col=DUSTC, radial=True):
        r = self.rng
        a = r.uniform(0, 6.283, n)
        sp = r.uniform(0.4, 1.0, n) * speed
        v = np.stack([np.cos(a) * sp, r.uniform(0.2, 1.0, n) * up, np.sin(a) * sp], axis=1)
        p = np.asarray(pos, 'f4') + np.stack([np.cos(a), np.zeros(n), np.sin(a)], axis=1) * 0.3 + np.array([0, 0.25, 0])
        self.emit(n, p, v, r.uniform(0.7, 1.3, n) * life, size * 0.35, size * r.uniform(0.8, 1.4, n), col, col, alpha, K_DUST, drag=2.2, rotv=0.6)

    def explosion(self, pos, t, scale=1.0, col=(1.0, 0.55, 0.18)):
        r = self.rng
        pos = np.asarray(pos, 'f4')
        s = scale
        # flash + fireball + smoke + sparks + ring + light
        self.emit(1, pos, (0, 0, 0), 0.11, 3.5 * s, 7.0 * s, (1.0, 0.82, 0.55), (1.0, 0.45, 0.15), 1.9, K_GLOW)
        n = int(26 * s)
        d = self.rand_dir(n, up=1)
        self.emit(n, pos + d * 0.6 * s, d * r.uniform(3, 11, (n, 1)) * s + np.array([0, 3.0, 0]), r.uniform(0.5, 1.1, n), 1.6 * s, r.uniform(3.5, 6.0, n) * s,
                  (1.0, 0.52, 0.17), (0.65, 0.12, 0.02), r.uniform(0.32, 0.62, n), K_FIRE, drag=2.0, grav=-3.0, rotv=1.0)
        n = int(34 * s)
        d = self.rand_dir(n, up=1)
        self.emit(n, pos + d * 1.0 * s, d * r.uniform(2, 8, (n, 1)) * s + np.array([0, 2.5, 0]), r.uniform(2.5, 5.0, n), 2.0 * s, r.uniform(5.0, 9.5, n) * s,
                  (0.10, 0.09, 0.085), (0.28, 0.26, 0.25), r.uniform(0.45, 0.8, n), K_SMOKE, drag=1.3, grav=-1.6, rotv=0.5)
        n = int(90 * s)
        d = self.rand_dir(n, up=1)
        self.emit(n, pos, d * r.uniform(8, 30, (n, 1)) * s, r.uniform(0.5, 1.4, n), 0.06, 0.03, (1.0, 0.7, 0.3), (1.0, 0.3, 0.05), r.uniform(6, 14, n), K_SPARK,
                  drag=0.9, grav=16.0, stretch=0.05)
        self.dust((pos[0], 0, pos[2]), int(22 * s), speed=13 * s, size=4.0 * s, life=1.8, alpha=0.32)
        self.rings.append(dict(pos=(pos[0], 0.15, pos[2]), t0=t, speed=38.0 * s, life=0.55, col=np.array([1.0, 0.75, 0.5]), w=1.4 * s, a=3.0))
        self.light(pos + np.array([0, 1.5, 0]), 32 * s, np.array(col) * 26 * s, 0.55, t)
        self.scorch.append((float(pos[0]), float(pos[2]), 5.5 * s, 0.9))
        self.shake(pos, 1.0 * s)
        self.flash = max(self.flash, 0.15 * s / (1.0 + (float(np.linalg.norm(pos - self.cam)) / 25.0) ** 2))
        for _ in range(int(16 * s)):
            d = self.rand_dir(1, up=1)[0]
            sz = r.uniform(0.2, 0.8, 3) * s
            self.debris.append(dict(pos=np.array(pos, float) + d, vel=d * r.uniform(6, 20) * s + np.array([0, 6.0, 0]), rot=r.uniform(0, 6, 3),
                                    rotv=r.uniform(-9, 9, 3), size=sz, col=SC.DARK, mat=1, age=0.0, life=r.uniform(5, 9), burn=1.6, rest=0.35))

    def on_event(self, e, anchors, frames_row):
        t, k = e['t'], e['type']
        r = self.rng
        if k == 'fire':
            m = e['mech']
            team = G.ROSTER[m][1]
            an = anchors[m]
            d = np.asarray(e['dir'], 'f4')
            self.last_fire[(m, e['weapon'])] = t
            if e['weapon'] == 'cannon':
                p = np.asarray(an.get('muzzle_c', e['pos']), 'f4')
                self.emit(1, p + d * 0.3, d * 2, 0.05, 0.9, 1.5, (1.0, 0.8, 0.5), (1.0, 0.5, 0.2), 2.3, K_GLOW)
                self.emit(3, p + d * r.uniform(0.2, 1.0, (3, 1)), d * 12 + self.rand_dir(3) * 3, r.uniform(0.05, 0.11, 3), 0.5, 1.1, (1.0, 0.8, 0.45), (1.0, 0.35, 0.08),
                          4.0, K_FIRE, drag=6.0)
                self.emit(1, p + d * 0.6, d * 3 + np.array([0, 0.8, 0]), 0.9, 0.4, 1.5, (0.5, 0.5, 0.5), (0.6, 0.6, 0.6), 0.16, K_SMOKE, drag=2.5)
                self.light(p + d * 0.8, 10.0, (6.5, 3.9, 1.6), 0.06, t)
                if 'eject' in an:
                    side = np.cross(d, (0, 1, 0))
                    self.debris.append(dict(pos=np.array(an['eject'], float), vel=side * r.uniform(2.5, 4.5) + np.array([0, r.uniform(3, 5), 0]) - d * r.uniform(0, 1.5),
                                            rot=r.uniform(0, 6, 3), rotv=r.uniform(-20, 20, 3), size=np.array([0.075, 0.21, 0.075]), col=(0.9, 0.6, 0.25), mat=6,
                                            age=0.0, life=5.0, burn=0.0, rest=0.4, cyl=True))
            else:
                col = np.array(SC.TEAM[team]['emi'], 'f4')
                p = np.asarray(an.get('muzzle_l', e['pos']), 'f4')
                big = e['weapon'] == 'charged'
                self.emit(1, p + d * 0.3, d * 2, 0.18 if big else 0.08, 2.4 if big else 1.6, 4.5 if big else 2.4, col * 0.6 + 0.4, col, 3.6 if big else 3.2, K_GLOW)
                self.sparks(p, d, 30 if big else 6, col * 0.7 + 0.3, speed=14 if big else 8)
                self.light(p + d, 24.0 if big else 12.0, col * (45.0 if big else 18.0), 0.25 if big else 0.08, t)
                if big:
                    self.rings.append(dict(pos=(p[0], 0.15, p[2]), t0=t, speed=22.0, life=0.4, col=col, w=0.9, a=2.0))
                    self.shake(p, 0.5)
                    self.dust((p[0], 0, p[2]), 12, speed=9, size=2.5, life=1.2, alpha=0.25)
        elif k == 'hit_world':
            p = np.asarray(e['pos'], 'f4')
            n = np.asarray(e['n'], 'f4')
            w = e['weapon']
            if w == 'cannon':
                self.sparks(p, n, 7, (1.0, 0.72, 0.35))
                self.emit(1, p, (0, 0, 0), 0.06, 0.8, 1.2, (1.0, 0.8, 0.5), (1.0, 0.5, 0.2), 2.5, K_GLOW)
                if e['mat'] in ('ground', 'ruin', 'pillar', 'block', 'wall', 'silo'):
                    self.emit(2, p + n * 0.2, n * r.uniform(1.0, 3.0, (2, 1)) + self.rand_dir(2) * 0.8, r.uniform(0.7, 1.2, 2), 0.35, r.uniform(1.2, 2.0, 2), DUSTC, DUSTC,
                              0.3, K_DUST, drag=2.5, rotv=0.5)
                if r.random() < 0.35 and len(self.debris) < 260:
                    self.debris.append(dict(pos=np.array(p, float) + n * 0.1, vel=n * r.uniform(2, 6) + self.rand_dir(1)[0] * 2 + np.array([0, 2.0, 0]), rot=r.uniform(0, 6, 3),
                                            rotv=r.uniform(-12, 12, 3), size=r.uniform(0.06, 0.18, 3), col=SC.CONC, mat=2, age=0.0, life=4.0, burn=0.0, rest=0.3))
                self.light(p + n * 0.4, 5.0, (5.0, 3.0, 1.2), 0.05, t)
            else:
                # which team fired? colour from weapon owner unknown here -> neutral hot plasma
                col = np.array(e.get('col', (0.8, 0.8, 1.0)), 'f4')
                self.sparks(p, n, 14, col * 0.6 + 0.4, speed=11)
                self.emit(1, p, (0, 0, 0), 0.14, 2.0, 3.4, col * 0.5 + 0.5, col, 4.0, K_GLOW)
                self.emit(2, p + n * 0.3, n * 1.5 + self.rand_dir(2) * 0.6, r.uniform(0.8, 1.4, 2), 0.5, 2.2, (0.3, 0.3, 0.32), (0.4, 0.4, 0.42), 0.3, K_SMOKE, drag=2.0)
                self.light(p + n * 0.5, 10.0, col * 18.0, 0.12, t)
                if abs(n[1]) > 0.5:
                    self.scorch.append((float(p[0]), float(p[2]), 1.1, 0.7))
        elif k == 'hit_hull':
            m = e['victim']
            p = np.asarray(e['pos'], 'f4')
            c = np.array([frames_row[m, 0], frames_row[m, 1] + 3.0, frames_row[m, 2]], 'f4')
            n = p - c
            n /= np.linalg.norm(n) + 1e-6
            self.hull_flash[m] = t
            if e['weapon'] == 'cannon':
                self.sparks(p, n, 9, (1.0, 0.75, 0.4), speed=10)
                self.emit(1, p, (0, 0, 0), 0.07, 1.0, 1.5, (1.0, 0.85, 0.6), (1.0, 0.5, 0.2), 3.0, K_GLOW)
                self.light(p + n * 0.4, 6.0, (6.0, 3.5, 1.5), 0.05, t)
            else:
                col = np.array(e.get('col', (0.9, 0.9, 1.0)), 'f4')
                self.sparks(p, n, 22, col * 0.5 + 0.5, speed=13)
                self.emit(1, p, (0, 0, 0), 0.16, 2.2, 3.8, col * 0.5 + 0.5, col, 5.0, K_GLOW)
                self.light(p + n * 0.5, 12.0, col * 24.0, 0.14, t)
            if r.random() < 0.5:
                self.emit(1, p, n * 1.2 + np.array([0, 1.0, 0]), 1.0, 0.4, 1.6, (0.12, 0.12, 0.12), (0.3, 0.3, 0.3), 0.35, K_SMOKE, drag=1.5)
            if r.random() < 0.25 and len(self.debris) < 260:
                self.debris.append(dict(pos=np.array(p, float), vel=n * r.uniform(3, 7) + np.array([0, 3.0, 0]), rot=r.uniform(0, 6, 3), rotv=r.uniform(-12, 12, 3),
                                        size=r.uniform(0.08, 0.3, 3), col=SC.TEAM[G.ROSTER[m][1]]['main'], mat=0, age=0.0, life=5.0, burn=0.3, rest=0.3))
        elif k == 'hit_shield':
            m = e['victim']
            p = np.asarray(e['pos'], 'f4')
            c = np.array([frames_row[m, 0], frames_row[m, 1] + 2.9, frames_row[m, 2]], 'f4')
            n = p - c
            n /= np.linalg.norm(n) + 1e-6
            self.shield_hit[m] = (t, n)
            col = np.array(SC.TEAM[G.ROSTER[m][1]]['emi'], 'f4')
            ps = c + n * 3.3 * G.CLASSES[G.ROSTER[m][2]]['scale']
            self.sparks(ps, n, 4, col * 0.6 + 0.4, speed=6, life=0.3)
            self.light(ps, 7.0, col * 8.0, 0.08, t)
        elif k == 'shield_break':
            m = e['victim']
            col = np.array(SC.TEAM[G.ROSTER[m][1]]['emi'], 'f4')
            p = np.asarray(e['pos'], 'f4')
            d = self.rand_dir(46)
            self.emit(46, p + d * 3.0, d * r.uniform(4, 12, (46, 1)), r.uniform(0.3, 0.7, 46), 0.05, 0.02, col * 0.5 + 0.5, col, r.uniform(5, 10, 46), K_SPARK,
                      drag=2.0, grav=6.0, stretch=0.05)
            self.emit(1, p, (0, 0, 0), 0.2, 7.0, 10.0, col * 0.5 + 0.5, col, 2.0, K_GLOW)
            self.light(p, 16.0, col * 30.0, 0.2, t)
            self.shield_pulse[m] = t
        elif k == 'footstep':
            p = e['pos']
            self.dust(p, 3, speed=1.6 + 0.15 * e.get('speed', 0), size=1.0, life=0.8, alpha=0.17)
            self.shake(p, 0.05)
        elif k == 'land':
            p = e['pos']
            h = e.get('hard', 0.5)
            self.dust(p, int(10 + 16 * h), speed=5 + 6 * h, size=2.0 + 2.0 * h, life=1.5, alpha=0.3)
            self.rings.append(dict(pos=(p[0], p[1] + 0.12, p[2]), t0=t, speed=16.0, life=0.4, col=np.array(DUSTC) * 1.5, w=0.8, a=0.6 * h))
            self.shake(p, 0.5 * h)
        elif k == 'dash':
            p = e['pos']
            d = e['dir']
            self.dust((p[0], p[1], p[2]), 10, speed=5, size=2.2, life=1.1, alpha=0.26)
            self.emit(8, np.array([p[0], p[1] + 0.5, p[2]], 'f4') + self.rand_dir(8) * 0.8, -np.array([d[0], 0, d[1]], 'f4') * 6 + self.rand_dir(8) * 2,
                      r.uniform(0.6, 1.1, 8), 0.8, 2.4, DUSTC, DUSTC, 0.22, K_DUST, drag=2.0)
        elif k == 'jump':
            p = e['pos']
            self.dust(p, 14, speed=7, size=2.4, life=1.2, alpha=0.28)
            self.rings.append(dict(pos=(p[0], p[1] + 0.12, p[2]), t0=t, speed=14.0, life=0.35, col=np.array([1.0, 0.6, 0.3]), w=0.6, a=0.8))
        elif k == 'overheat':
            self.light(e['pos'], 9.0, (20.0, 3.0, 1.0), 0.5, t)
        elif k == 'death':
            m = e['victim']
            self.dead_t[m] = t
            p = np.array(e['pos'], float) + np.array([0, 3.0, 0])
            self.explosion(p, t, 1.25)
            self.fires.append(dict(pos=np.array([e['pos'][0], e['pos'][1] + 1.6, e['pos'][2]]), t0=t, rate=26.0, size=1.5, mech=m))
        elif k == 'tank_explode':
            self.tank_dead[e['box']] = t
            self.explosion(e['pos'], t, 1.0)
            self.fires.append(dict(pos=np.array([e['pos'][0], 0.8, e['pos'][2]]), t0=t, rate=18.0, size=1.2))
        elif k == 'charged_impact':
            p = np.asarray(e['pos'], 'f4')
            col = np.array(e.get('col', (0.8, 0.8, 1.0)), 'f4')
            self.emit(1, p, (0, 0, 0), 0.25, 3.5, 7.0, col * 0.4 + 0.6, col, 3.0, K_GLOW)
            d = self.rand_dir(50)
            self.emit(50, p, d * r.uniform(6, 22, (50, 1)), r.uniform(0.4, 0.9, 50), 0.06, 0.02, col * 0.5 + 0.5, col, r.uniform(6, 12, 50), K_SPARK, drag=1.5, grav=8.0, stretch=0.05)
            self.rings.append(dict(pos=(p[0], 0.15, p[2]), t0=t, speed=26.0, life=0.45, col=col, w=1.0, a=2.5))
            self.light(p, 24.0, col * 42.0, 0.3, t)
            self.shake(p, 0.6)
            self.scorch.append((float(p[0]), float(p[2]), 2.6, 0.8))
        elif k == 'last_stand':
            m = e['mech']
            col = np.array(SC.TEAM[G.ROSTER[m][1]]['emi'], 'f4')
            p = np.asarray(e['pos'], 'f4')
            self.shield_pulse[m] = t
            self.rings.append(dict(pos=(p[0], 0.15, p[2]), t0=t, speed=20.0, life=0.6, col=col, w=1.0, a=2.2))
            self.light(p, 20.0, col * 50.0, 0.5, t)
            d = self.rand_dir(40, up=1)
            self.emit(40, p + d * 2.5, d * 3 + np.array([0, 7.0, 0]), r.uniform(0.5, 1.2, 40), 0.06, 0.02, col * 0.5 + 0.5, col, 9.0, K_SPARK, drag=1.0, grav=-2.0, stretch=0.06)

    # ------------------------------------------------------------------ per-frame update
    def step(self, dt, t, frames_row, anchors, dtv=None):
        r = self.rng
        n = self.n
        if n and dt > 0:
            self.vel[:n, 1] -= self.grav[:n] * dt
            self.vel[:n] *= np.exp(-self.drag[:n] * dt)[:, None]
            self.pos[:n] += self.vel[:n] * dt
            self.age[:n] += dt
            self.rot[:n] += self.rotv[:n] * dt
            low = (self.pos[:n, 1] < 0.03) & (self.kind[:n] == K_SPARK)
            if low.any():
                idx = np.nonzero(low)[0]
                self.pos[idx, 1] = 0.03
                self.vel[idx, 1] *= -0.35
                self.vel[idx, 0] *= 0.6
                self.vel[idx, 2] *= 0.6
            keep = self.age[:n] < self.life[:n]
            if not keep.all():
                k = int(keep.sum())
                for a in (self.pos, self.vel, self.c0, self.c1, self.age, self.life, self.s0, self.s1, self.a0, self.kind, self.seed, self.rot,
                          self.rotv, self.drag, self.grav, self.stretch):
                    a[:k] = a[:n][keep]
                self.n = k
        # debris
        alive = []
        for d in self.debris:
            d['age'] += dt
            if d['age'] > d['life']:
                continue
            if not d.get('still'):
                d['vel'][1] -= 22.0 * dt
                d['pos'] += d['vel'] * dt
                d['rot'] += d['rotv'] * dt
                floor = 0.5 * float(min(d['size'])) + 0.02
                if d['pos'][1] < floor:
                    d['pos'][1] = floor
                    if abs(d['vel'][1]) < 1.5:
                        d['still'] = True
                        if d.get('cyl'):
                            d['rot'][0] = math.pi / 2
                            d['rot'][2] = 0.0
                    d['vel'][1] *= -d['rest']
                    d['vel'][0] *= 0.55
                    d['vel'][2] *= 0.55
                    d['rotv'] *= 0.5
            alive.append(d)
        self.debris = alive[-320:]
        self.rings = [g for g in self.rings if t - g['t0'] < g['life']]
        self.lights = [L for L in self.lights if t - L['t0'] < L['life']]
        dte = dt if dtv is None else max(dt, 0.45 * dtv)       # in slow motion shake / flash still settle in screen time
        self.trauma = max(0.0, self.trauma - 1.6 * dte)
        self.flash = max(0.0, self.flash - 4.0 * dte) * math.exp(-6.0 * dte)
        # continuous emitters ------------------------------------------------
        for m in range(4):
            row = frames_row[m]
            fl = int(row[12])
            an = anchors[m]
            team = G.ROSTER[m][1]
            col = np.array(SC.TEAM[team]['emi'], 'f4')
            thrust = float(row[23])
            if thrust > 0.05 and (fl & G.F_ALIVE):
                for (p, d) in an['nozzles']:
                    k = self.poisson(('th', m), 70.0, dt)
                    if k:
                        self.emit(k, np.asarray(p, 'f4') + np.asarray(d, 'f4') * r.uniform(0.2, 1.2, (k, 1)), np.asarray(d, 'f4') * 16 + self.rand_dir(k) * 2,
                                  r.uniform(0.12, 0.3, k), 0.5, 1.3, (1.0, 0.75, 0.4), (0.9, 0.25, 0.05), 2.6, K_FIRE, drag=3.0)
                    k = self.poisson(('ths', m), 22.0, dt)
                    if k:
                        self.emit(k, np.asarray(p, 'f4') + np.asarray(d, 'f4') * 2.0, np.asarray(d, 'f4') * 6 + self.rand_dir(k), r.uniform(0.6, 1.2, k), 0.6, 2.4,
                                  (0.35, 0.33, 0.32), (0.5, 0.48, 0.46), 0.18, K_SMOKE, drag=2.0, grav=-1.0)
                gy = float(row[1])
                if gy < 12.0 and (fl & G.F_DEPLOY or gy > 0.3):
                    k = self.poisson(('thd', m), 50.0 * (1.0 - gy / 12.0), dt)
                    if k:
                        self.dust((row[0], 0.0, row[2]), k, speed=9.0, size=2.6, life=1.2, alpha=0.2)
            if fl & G.F_DASH:
                k = self.poisson(('dd', m), 40.0, dt)
                if k:
                    self.dust((row[0], row[1], row[2]), k, speed=3.0, size=2.0, life=0.9, alpha=0.2)
            if (fl & G.F_OVERHEAT) and (fl & G.F_ALIVE):
                k = self.poisson(('oh', m), 34.0, dt)
                if k:
                    self.emit(k, np.asarray(an['vent'], 'f4') + self.rand_dir(k) * 0.5, self.rand_dir(k) * 1.2 + np.array([0, 4.0, 0], 'f4'), r.uniform(0.6, 1.2, k), 0.5, 2.2,
                              (0.75, 0.75, 0.78), (0.9, 0.9, 0.92), 0.28, K_SMOKE, drag=1.5, grav=-2.0)
            if (fl & G.F_LAST) and (fl & G.F_ALIVE):
                k = self.poisson(('ls', m), 26.0, dt)
                if k:
                    a = r.uniform(0, 6.283, k)
                    rad = r.uniform(1.2, 2.6, k)
                    p = np.stack([row[0] + np.cos(a) * rad, row[1] + r.uniform(0.2, 3.5, k), row[2] + np.sin(a) * rad], axis=1)
                    self.emit(k, p, np.array([0, 4.5, 0], 'f4') + self.rand_dir(k) * 0.6, r.uniform(0.5, 1.0, k), 0.05, 0.015, col * 0.5 + 0.5, col, 7.0, K_SPARK,
                              drag=0.5, grav=-1.0, stretch=0.07)
            ch = float(row[13])
            if ch > 0.05 and 'muzzle_l' in an and (fl & G.F_ALIVE):
                k = self.poisson(('ch', m), 60.0 * ch, dt)
                if k:
                    d = self.rand_dir(k)
                    self.emit(k, np.asarray(an['muzzle_l'], 'f4') + d * 1.6, -d * 7.0, 0.2, 0.05, 0.02, col * 0.5 + 0.5, col, 8.0, K_SPARK, drag=0.0, stretch=0.05)
        for f in self.fires:
            age = t - f['t0']
            inten = 0.45 + 0.55 * math.exp(-age / 9.0)
            k = self.poisson(('ff', id(f)), f['rate'] * inten, dt)
            p = f['pos']
            if k:
                self.emit(k, np.asarray(p, 'f4') + r.normal(0, 0.7, (k, 3)) * f['size'], r.normal(0, 0.5, (k, 3)) + np.array([0.6, 4.5, 0.2]), r.uniform(0.5, 1.0, k),
                          1.1 * f['size'], r.uniform(1.6, 2.6, k) * f['size'], (1.0, 0.62, 0.25), (0.7, 0.13, 0.02), r.uniform(2.5, 4.5, k), K_FIRE, drag=0.8, grav=-2.5, rotv=1.0)
            k = self.poisson(('fs', id(f)), 9.0 * inten, dt)
            if k:
                self.emit(k, np.asarray(p, 'f4') + np.array([0, 1.5, 0]) + r.normal(0, 0.6, (k, 3)), r.normal(0, 0.4, (k, 3)) + np.array([1.4, 4.2, 0.5]), r.uniform(3.5, 6.0, k),
                          1.4 * f['size'], r.uniform(5.0, 8.0, k) * f['size'], (0.06, 0.055, 0.05), (0.22, 0.21, 0.2), r.uniform(0.4, 0.65, k), K_SMOKE, drag=0.25, grav=-0.5, rotv=0.4)
            k = self.poisson(('fe', id(f)), 10.0 * inten, dt)
            if k:
                self.emit(k, np.asarray(p, 'f4') + r.normal(0, 0.6, (k, 3)), r.normal(0, 1.5, (k, 3)) + np.array([0.8, 6.0, 0.3]), r.uniform(0.8, 1.8, k), 0.05, 0.02,
                          (1.0, 0.6, 0.2), (1.0, 0.25, 0.05), 7.0, K_SPARK, drag=0.6, grav=-1.5, stretch=0.03)

    # ------------------------------------------------------------------ render data
    def particle_array(self):
        n = self.n
        out = np.zeros((n, 16), 'f4')
        if n == 0:
            return out
        a = np.clip(self.age[:n] / self.life[:n], 0, 1)
        kind = self.kind[:n]
        out[:, :3] = self.pos[:n]
        out[:, 3] = self.s0[:n] + (self.s1[:n] - self.s0[:n]) * np.sqrt(a)
        out[:, 4:7] = self.c0[:n] + (self.c1[:n] - self.c0[:n]) * a[:, None]
        soft = (kind == K_SMOKE) | (kind == K_DUST)
        fade = np.where(soft, np.minimum(a / 0.08, 1.0) * (1 - a) ** 1.3, (1 - a) ** 1.6)
        out[:, 7] = self.a0[:n] * fade
        out[:, 8] = kind
        out[:, 9] = self.seed[:n]
        out[:, 10] = a
        out[:, 11] = self.rot[:n]
        out[:, 12:15] = self.vel[:n] * self.stretch[:n, None]
        return out

    def debris_instances(self, I):
        for d in self.debris:
            M = SC.T(*d['pos']) @ SC.RY(d['rot'][1]) @ SC.RX(d['rot'][0]) @ SC.RZ(d['rot'][2]) @ SC.S(*d['size'])
            if d.get('cyl'):
                I.add('cyl', M, d['col'], d['mat'], metal=1.0, rough=0.3)
            else:
                I.add('box', M, d['col'], d['mat'], metal=0.5, rough=0.6, burn=d['burn'])

    def ring_array(self, t):
        out = []
        for g in self.rings:
            a = (t - g['t0']) / g['life']
            rad = 0.5 + g['speed'] * (t - g['t0']) * (1.0 - 0.35 * a)
            out.append([g['pos'][0], g['pos'][1], g['pos'][2], 0, g['col'][0], g['col'][1], g['col'][2], g['a'] * (1 - a) ** 1.5, rad, g['w'] * (1 + 2 * a), 0, 0])
        return np.array(out, 'f4').reshape(-1, 12)

    def light_list(self, t):
        out = []
        for L in self.lights:
            a = 1.0 - (t - L['t0']) / L['life']
            out.append((L['pos'], L['r'], L['c'] * a * a))
        for f in self.fires:
            fl = 0.75 + 0.25 * math.sin(t * 23.0 + f['pos'][0]) * math.sin(t * 17.0 + 1.3)
            inten = 0.5 + 0.5 * math.exp(-(t - f['t0']) / 9.0)
            out.append((f['pos'] + np.array([0, 1.5, 0]), 15.0, np.array([14.0, 5.5, 1.6]) * fl * inten * f['size']))
        return out
