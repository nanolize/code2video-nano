"""IRONFALL ARENA - deterministic 2v2 mech combat kernel.

Everything that happens in the film comes out of this simulation: movement, collision,
ballistics, damage, heat / shields, AI decisions and the win condition. The renderer only
reads the recorded state log.  Scalar maths uses the `math` module and numpy is limited to
element-wise arithmetic so that a fixed seed replays identically on other machines.
"""
import math
import hashlib
import numpy as np
from arena import World, ARENA, WALL_H

DT = 1.0 / 60.0
T_COMBAT = 7.5            # sim time at which weapons go live
T_MAX = 100.0
GRAV = 24.0

CLASSES = {
    'striker': dict(hp=205.0, shield=55.0, speed=9.2, turn=3.6, legturn=5.5, scale=0.92, pref=19.0),
    'bulwark': dict(hp=275.0, shield=75.0, speed=6.9, turn=2.5, legturn=4.2, scale=1.08, pref=26.0),
}
ROSTER = [  # id, team, class, callsign, spawn (x, z)
    (0, 0, 'striker', 'KITE', (-9.0, -33.0)),
    (1, 0, 'bulwark', 'ANVIL', (9.0, -33.0)),
    (2, 1, 'striker', 'HERON', (9.0, 33.0)),
    (3, 1, 'bulwark', 'MORAY', (-9.0, 33.0)),
]
TEAM_NAMES = ('EMBER', 'TIDE')
LAND_T = (3.3, 3.75, 4.2, 4.65)

CANNON = dict(dmg=6.6, speed=115.0, rate=9.0, mag=28, reload=2.1, heat=1.6, spread=0.016, sh=0.6, hull=1.0)
LANCE = dict(dmg=15.0, speed=150.0, cd=0.6, heat=14.0, spread=0.006, sh=1.6, hull=0.85)
CHARGED = dict(dmg=54.0, speed=175.0, heat=30.0, spread=0.003, sh=1.6, hull=1.0, splash=4.0, time=0.9)

F_ALIVE, F_DEPLOY, F_GROUND, F_DASH, F_THRUST, F_OVERHEAT, F_RELOAD, F_LAST, F_CHARGE = (1 << i for i in range(9))
NF = 28  # floats recorded per mech per tick


def wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


class Mech:
    def __init__(self, mid, team, cls, name, spawn):
        c = CLASSES[cls]
        self.id, self.team, self.cls, self.name = mid, team, cls, name
        self.c = c
        self.scale = c['scale']
        self.radius = 1.75 * c['scale']
        self.x, self.z = spawn
        self.y = 40.0
        self.vx = self.vz = self.vy = 0.0
        face = 0.0 if team == 0 else math.pi
        self.yaw = face
        self.aim_yaw = face
        self.aim_pitch = 0.0
        self.maxhp, self.maxshield = c['hp'], c['shield']
        self.hp, self.shield, self.heat = c['hp'], c['shield'], 0.0
        self.alive = True
        self.deploy = True
        self.on_ground = False
        self.dash_t = 0.0
        self.dash_cd = 0.0
        self.dash_dx = self.dash_dz = 0.0
        self.jump_cd = 0.0
        self.thrust = 0.0
        self.overheat_t = 0.0
        self.ammo = CANNON['mag']
        self.reload_t = 0.0
        self.cannon_cd = 0.0
        self.lance_cd = 0.0
        self.charge = 0.0
        self.last_dmg_t = -99.0
        self.last_fire_t = -99.0
        self.shield_delay = 3.5
        self.last_stand = False
        self.last_attacker = -1
        self.dmg_dealt = 0.0
        self.kills = 0
        # feet (planted world positions), simple procedural gait owned by the kernel
        s = 0.95 * self.scale
        self.foot = [[self.x + s * math.cos(face), 0.0, self.z - s * math.sin(face)],
                     [self.x - s * math.cos(face), 0.0, self.z + s * math.sin(face)]]
        self.step_p = [1.0, 1.0]
        self.step_from = [list(self.foot[0]), list(self.foot[1])]
        self.step_to = [list(self.foot[0]), list(self.foot[1])]
        self.step_dur = [0.3, 0.3]

    def fwd(self):
        return math.sin(self.aim_yaw), math.cos(self.aim_yaw)

    def chest(self):
        return (self.x, self.y + 3.5 * self.scale, self.z)

    def eye(self):
        return (self.x, self.y + 4.7 * self.scale, self.z)

    def muzzle(self, side):
        """side=-1: right arm autocannon, +1: left arm lance. Returns world position."""
        s = self.scale
        fx, fz = self.fwd()
        rx, rz = fz, -fx          # left vector (x to the left of forward)
        cp = math.cos(self.aim_pitch)
        sp = math.sin(self.aim_pitch)
        ox, oy, oz = side * 1.85 * s, 3.75 * s, 0.35 * s
        L = 2.5 * s
        return (self.x + rx * ox + fx * (oz + L * cp),
                self.y + oy + L * sp,
                self.z + rz * ox + fz * (oz + L * cp))


class Controls:
    __slots__ = ('mx', 'mz', 'aim', 'cannon', 'lance', 'charge', 'dash', 'jump')

    def __init__(self):
        self.mx = self.mz = 0.0
        self.aim = None
        self.cannon = self.lance = self.charge = self.dash = self.jump = False


class Game:
    def __init__(self, seed, world=None, tune=None):
        self.seed = seed
        self.w = world if world is not None else World()
        self.tank_alive = {i: True for i in self.w.tanks}
        self.tank_hp = {i: 34.0 for i in self.w.tanks}
        # the world may be shared between games in a seed search: work on copies of box arrays
        self.bmin0 = self.w.bmin.copy()
        self.bmax0 = self.w.bmax.copy()
        self.rng = np.random.default_rng(seed)
        self.t = 0.0
        self.tick = 0
        self.mechs = [Mech(*r) for r in ROSTER]
        self.ais = [AI(m, self, np.random.default_rng([seed, m.id + 1])) for m in self.mechs]
        self.proj = []
        self.proj_log = []
        self.events = []
        self.frames = []
        self.winner = None
        self.end_t = None
        self.next_pid = 0

    # ------------------------------------------------------------------ helpers
    def ev(self, kind, **kw):
        kw['t'] = self.t
        kw['type'] = kind
        self.events.append(kw)

    def enemies(self, m, alive=True):
        return [o for o in self.mechs if o.team != m.team and (o.alive or not alive)]

    def mates(self, m):
        return [o for o in self.mechs if o.team == m.team and o.id != m.id and o.alive]

    def support_height(self, m):
        h = 0.0
        w = self.w
        r = 0.5 * m.radius
        for i in range(len(w.cols)):
            if w.bmax[i, 1] > 1e5:
                continue
            top = w.bmax[i, 1]
            if m.y >= top - 0.6 and w.bmin[i, 0] - r < m.x < w.bmax[i, 0] + r and w.bmin[i, 2] - r < m.z < w.bmax[i, 2] + r:
                if top > h:
                    h = float(top)
        return h

    def collide(self, m):
        w = self.w
        r = m.radius
        for i in range(len(w.cols)):
            top = w.bmax[i, 1]
            if top > 1e5 or top <= m.y + 0.6:
                continue
            x0, x1, z0, z1 = w.bmin[i, 0], w.bmax[i, 0], w.bmin[i, 2], w.bmax[i, 2]
            qx = min(max(m.x, x0), x1)
            qz = min(max(m.z, z0), z1)
            dx, dz = m.x - qx, m.z - qz
            d2 = dx * dx + dz * dz
            if d2 >= r * r:
                continue
            if d2 > 1e-9:
                d = math.sqrt(d2)
                m.x = float(qx + dx / d * r)
                m.z = float(qz + dz / d * r)
            else:  # centre inside the box: push out through the nearest face
                pen = [m.x - x0, x1 - m.x, m.z - z0, z1 - m.z]
                k = pen.index(min(pen))
                if k == 0:
                    m.x = float(x0 - r)
                elif k == 1:
                    m.x = float(x1 + r)
                elif k == 2:
                    m.z = float(z0 - r)
                else:
                    m.z = float(z1 + r)
        for o in self.mechs:
            if o is m or o.deploy:
                continue
            rr = (m.radius + o.radius) * (1.0 if o.alive else 0.8)
            dx, dz = m.x - o.x, m.z - o.z
            d2 = dx * dx + dz * dz
            if d2 < rr * rr and abs(m.y - o.y) < 4.0:
                d = math.sqrt(d2) if d2 > 1e-9 else 1e-3
                push = (rr - d) * (1.0 if not o.alive else 0.5)
                m.x += dx / d * push
                m.z += dz / d * push
        lim = ARENA - m.radius - 0.4
        m.x = min(max(m.x, -lim), lim)
        m.z = min(max(m.z, -lim), lim)

    # ------------------------------------------------------------------ damage
    def damage(self, v, dmg, weapon, shooter, pos, wdef):
        if not v.alive:
            return
        if shooter is not None:
            v.last_attacker = shooter.id
        v.last_dmg_t = self.t
        dealt = 0.0
        if v.shield > 0.0:
            absorb = min(v.shield, dmg * wdef['sh'])
            v.shield -= absorb
            dealt += absorb
            dmg -= absorb / wdef['sh']
            self.ev('hit_shield', pos=pos, victim=v.id, weapon=weapon, amt=absorb)
            if v.shield <= 0.01:
                v.shield = 0.0
                v.shield_delay = 5.0 * (0.55 if v.last_stand else 1.0)
                self.ev('shield_break', pos=v.chest(), victim=v.id)
        else:
            v.shield_delay = max(v.shield_delay, 3.5 * (0.55 if v.last_stand else 1.0))
        if dmg > 0.01:
            d = dmg * wdef['hull']
            v.hp -= d
            dealt += d
            self.ev('hit_hull', pos=pos, victim=v.id, weapon=weapon, amt=d)
        if shooter is not None:
            shooter.dmg_dealt += dealt
        if v.hp <= 0.0:
            self.kill(v, shooter, weapon)

    def kill(self, v, shooter, weapon):
        v.hp = 0.0
        v.alive = False
        v.shield = 0.0
        v.charge = 0.0
        v.thrust = 0.0
        if shooter is not None:
            shooter.kills += 1
        self.ev('death', pos=(v.x, v.y, v.z), victim=v.id, killer=(shooter.id if shooter else -1), weapon=weapon)
        # reactor blast
        for o in self.mechs:
            if o.alive and o is not v:
                d = math.hypot(o.x - v.x, o.z - v.z)
                if d < 6.0:
                    self.damage(o, 22.0 * (1.0 - d / 6.0), 'blast', None, o.chest(), dict(sh=1.0, hull=1.0))
        team_alive = [o for o in self.mechs if o.team == v.team and o.alive]
        foes_alive = [o for o in self.mechs if o.team != v.team and o.alive]
        if len(team_alive) == 1 and len(foes_alive) >= 1 and not team_alive[0].last_stand:
            s = team_alive[0]
            s.last_stand = True         # OVERDRIVE: reactor limiter off for the last mech standing
            s.shield = s.maxshield
            s.heat *= 0.3
            s.overheat_t = 0.0
            self.ev('last_stand', mech=s.id, pos=s.chest())
        if not team_alive and self.winner is None:
            self.winner = 1 - v.team if foes_alive else -1
            self.end_t = self.t
            self.ev('match_end', winner=self.winner)

    def explode_tank(self, i, shooter):
        if not self.tank_alive[i]:
            return
        self.tank_alive[i] = False
        c = self.w.cols[i]
        pos = (c['cx'], 1.6, c['cz'])
        self.w.remove_box(i)
        self.ev('tank_explode', pos=pos, box=i)
        for o in self.mechs:
            if o.alive and not o.deploy:
                d = math.hypot(o.x - c['cx'], o.z - c['cz'])
                if d < 8.0:
                    self.damage(o, 52.0 * (1.0 - d / 8.0), 'blast', shooter if (shooter and shooter.team != o.team) else None,
                                o.chest(), dict(sh=1.0, hull=1.0))
        for j in self.w.tanks:
            if self.tank_alive[j]:
                cj = self.w.cols[j]
                if math.hypot(cj['cx'] - c['cx'], cj['cz'] - c['cz']) < 9.0:
                    self.tank_hp[j] = 0.0

    # ------------------------------------------------------------------ weapons
    def spawn_proj(self, m, kind, wdef, side, charged=False):
        mp = m.muzzle(side)
        fx, fz = m.fwd()
        cp, sp = math.cos(m.aim_pitch), math.sin(m.aim_pitch)
        ex, ey, ez = m.eye()
        # converge on the aimed point at the range of the AI's requested aim
        rng_ = getattr(m, 'aim_range', 30.0)
        tx, ty, tz = ex + fx * cp * rng_, ey + sp * rng_, ez + fz * cp * rng_
        dx, dy, dz = tx - mp[0], ty - mp[1], tz - mp[2]
        n = math.sqrt(dx * dx + dy * dy + dz * dz)
        dx, dy, dz = dx / n, dy / n, dz / n
        s = wdef['spread']
        u1, u2 = self.rng.random(), self.rng.random()
        a = 2.0 * math.pi * u1
        rr = s * math.sqrt(-2.0 * math.log(max(1e-9, u2)))
        # perturb in the plane perpendicular to the direction
        px, pz = -dz, dx
        pn = math.hypot(px, pz) or 1.0
        px, pz = px / pn, pz / pn
        qx, qy, qz = -dy * pz * 0 + (dy * 0 - dz * 0), 1.0, 0.0   # use world-up as second axis (small angles)
        dx += rr * math.cos(a) * px
        dz += rr * math.cos(a) * pz
        dy += rr * math.sin(a)
        n = math.sqrt(dx * dx + dy * dy + dz * dz)
        v = wdef['speed']
        p = dict(id=self.next_pid, kind=kind, owner=m.id, team=m.team, t0=self.t,
                 p0=mp, pos=list(mp), vel=(dx / n * v, dy / n * v, dz / n * v), wdef=wdef, t1=None, hit=None)
        self.next_pid += 1
        self.proj.append(p)
        self.proj_log.append(p)
        self.ev('fire', mech=m.id, weapon=kind, pos=mp, dir=(dx / n, dy / n, dz / n), pid=p['id'])
        m.last_fire_t = self.t

    def step_weapons(self, m, c):
        m.cannon_cd -= DT
        m.lance_cd -= DT
        can_use = (not m.deploy) and self.t >= T_COMBAT and m.overheat_t <= 0.0 and self.winner is None
        # autocannon
        if m.reload_t > 0.0:
            m.reload_t -= DT
            if m.reload_t <= 0.0:
                m.ammo = CANNON['mag']
        elif can_use and c.cannon and m.cannon_cd <= 0.0 and m.ammo > 0:
            self.spawn_proj(m, 'cannon', CANNON, -1)
            m.ammo -= 1
            m.heat += CANNON['heat']
            m.cannon_cd = 1.0 / CANNON['rate']
            if m.ammo == 0:
                m.reload_t = CANNON['reload'] * (0.7 if m.last_stand else 1.0)
                self.ev('reload', mech=m.id, pos=m.chest())
        # lance: tap = bolt, hold = charge, release = charged shot
        if can_use and c.charge and m.lance_cd <= 0.0:
            if m.charge == 0.0:
                self.ev('charge', mech=m.id, pos=m.muzzle(1))
            m.charge = min(1.0, m.charge + DT / CHARGED['time'])
            m.heat += 7.0 * DT
        elif m.charge > 0.0:
            if can_use and m.charge >= 1.0:
                self.spawn_proj(m, 'charged', CHARGED, 1, True)
                m.heat += CHARGED['heat']
                m.lance_cd = LANCE['cd'] * 1.6
            elif can_use and m.charge > 0.35:
                self.spawn_proj(m, 'lance', LANCE, 1)
                m.heat += LANCE['heat']
                m.lance_cd = LANCE['cd']
            m.charge = 0.0
        elif can_use and c.lance and m.lance_cd <= 0.0:
            self.spawn_proj(m, 'lance', LANCE, 1)
            m.heat += LANCE['heat']
            m.lance_cd = LANCE['cd']
        # heat
        if m.overheat_t > 0.0:
            m.overheat_t -= DT
            m.heat = max(0.0, m.heat - 26.0 * DT)
            if m.overheat_t <= 0.0:
                self.ev('vent_end', mech=m.id)
        else:
            cool = 8.0 + (6.0 if self.t - m.last_fire_t > 1.2 else 0.0)
            if m.last_stand:
                cool *= 1.6
            m.heat = max(0.0, m.heat - cool * DT)
            if m.heat >= 100.0:
                m.heat = 100.0
                m.overheat_t = 2.6
                m.charge = 0.0
                self.ev('overheat', mech=m.id, pos=m.chest())
        # shield
        if m.shield < m.maxshield and self.t - m.last_dmg_t > m.shield_delay:
            m.shield = min(m.maxshield, m.shield + (16.0 if m.last_stand else 10.0) * DT)

    def step_projectiles(self):
        if not self.proj:
            return
        w = self.w
        n = len(self.proj)
        p0 = np.empty((n, 3))
        p1 = np.empty((n, 3))
        for i, p in enumerate(self.proj):
            p0[i] = p['pos']
            v = p['vel']
            p1[i] = (p['pos'][0] + v[0] * DT, p['pos'][1] + v[1] * DT, p['pos'][2] + v[2] * DT)
        tb, bi = w.seg_hit(p0, p1)
        keep = []
        for i, p in enumerate(self.proj):
            ax, ay, az = p['pos']
            bx, by, bz = float(p1[i, 0]), float(p1[i, 1]), float(p1[i, 2])
            best_t, best = 2.0, None
            if math.isfinite(tb[i]):
                best_t, best = float(tb[i]), ('box', int(bi[i]))
            if by < 0.0 and ay > 0.0:                     # ground
                tg = ay / (ay - by)
                if tg < best_t:
                    best_t, best = tg, ('ground', None)
            for axis, a0, b0 in ((0, ax, bx), (2, az, bz)):   # perimeter wall
                for sgn in (-1.0, 1.0):
                    if (b0 - sgn * ARENA) * sgn > 0.0 and (a0 - sgn * ARENA) * sgn <= 0.0:
                        tw = (sgn * ARENA - a0) / (b0 - a0)
                        yh = ay + (by - ay) * tw
                        if yh < WALL_H and tw < best_t:
                            best_t, best = tw, ('wall', (axis, sgn))
            dx, dz = bx - ax, bz - az
            dd = dx * dx + dz * dz
            for o in self.mechs:
                if o.team == p['team'] or not o.alive or o.deploy:
                    continue
                r = 1.45 * o.scale
                tt = ((o.x - ax) * dx + (o.z - az) * dz) / dd if dd > 1e-12 else 0.0
                tt = min(max(tt, 0.0), 1.0)
                cx, cz = ax + dx * tt - o.x, az + dz * tt - o.z
                d2 = cx * cx + cz * cz
                if d2 > r * r:
                    continue
                te = max(0.0, tt - math.sqrt((r * r - d2) / dd)) if dd > 1e-12 else 0.0
                yy = ay + (by - ay) * te
                if o.y + 0.3 <= yy <= o.y + 5.9 * o.scale and te < best_t:
                    best_t, best = te, ('mech', o)
            if best is None:
                p['pos'] = [bx, by, bz]
                if abs(bx) > ARENA + 60 or abs(bz) > ARENA + 60 or by > 80 or self.t - p['t0'] > 3.0:
                    p['t1'] = self.t + DT
                    p['hit'] = 'gone'
                else:
                    keep.append(p)
                continue
            hx, hy, hz = ax + (bx - ax) * best_t, ay + (by - ay) * best_t, az + (bz - az) * best_t
            p['t1'] = self.t + DT * best_t
            p['hit'] = best[0]
            p['hp'] = (hx, hy, hz)
            shooter = self.mechs[p['owner']]
            wd = p['wdef']
            if best[0] == 'mech':
                o = best[1]
                self.damage(o, wd['dmg'], p['kind'], shooter, (hx, hy, hz), wd)
            else:
                nrm = (0.0, 1.0, 0.0)
                mat = 'ground'
                if best[0] == 'box':
                    i_b = best[1]
                    c = w.cols[i_b]
                    mat = c['kind']
                    ex = [abs(hx - w.bmin[i_b, 0]), abs(hx - w.bmax[i_b, 0]), abs(hy - w.bmax[i_b, 1]),
                          abs(hz - w.bmin[i_b, 2]), abs(hz - w.bmax[i_b, 2])]
                    k = ex.index(min(ex))
                    nrm = ((-1.0, 0, 0), (1.0, 0, 0), (0, 1.0, 0), (0, 0, -1.0), (0, 0, 1.0))[k]
                    if c['kind'] == 'tank' and self.tank_alive.get(i_b, False):
                        self.tank_hp[i_b] -= wd['dmg']
                        if self.tank_hp[i_b] <= 0.0:
                            self.pending_tanks.append((i_b, shooter))
                elif best[0] == 'wall':
                    axis, sgn = best[1]
                    nrm = (-sgn, 0.0, 0.0) if axis == 0 else (0.0, 0.0, -sgn)
                    mat = 'wall'
                self.ev('hit_world', pos=(hx, hy, hz), n=nrm, weapon=p['kind'], mat=mat)
            if p['kind'] == 'charged':
                for o in self.mechs:
                    if o.team != p['team'] and o.alive and not (best[0] == 'mech' and o is best[1]):
                        d = math.sqrt((o.x - hx) ** 2 + (o.y + 3.0 - hy) ** 2 + (o.z - hz) ** 2)
                        if d < wd['splash']:
                            self.damage(o, wd['dmg'] * 0.5 * (1.0 - d / wd['splash']), 'charged', shooter, o.chest(), wd)
                self.ev('charged_impact', pos=(hx, hy, hz))
        self.proj = keep

    # ------------------------------------------------------------------ mech physics
    def step_mech(self, m, c):
        sc = m.scale
        if m.deploy:
            tl = LAND_T[m.id]
            s = min(1.0, self.t / tl)
            y_new = 40.0 * (1.0 - s) * (1.0 - 0.6 * s)
            m.vy = (y_new - m.y) / DT
            m.y = y_new
            m.thrust = 1.0
            if s >= 1.0:
                m.y = 0.0
                m.vy = 0.0
                m.deploy = False
                m.on_ground = True
                m.thrust = 0.0
                self.ev('land', mech=m.id, pos=(m.x, 0.0, m.z), hard=1.0)
            self._feet(m, True)
            return
        if not m.alive:
            m.vx *= 0.9
            m.vz *= 0.9
            m.x += m.vx * DT
            m.z += m.vz * DT
            self.collide(m)
            g = self.support_height(m)
            if m.y > g:
                m.vy -= GRAV * DT
                m.y = max(g, m.y + m.vy * DT)
            else:
                m.vy = 0.0
            return
        active = self.t >= T_COMBAT and self.winner is None
        m.dash_cd -= DT
        m.jump_cd -= DT
        speed = m.c['speed']
        if m.overheat_t > 0.0:
            speed *= 0.6
        if m.charge > 0.0:
            speed *= 0.6
        mx, mz = (c.mx, c.mz) if active else (0.0, 0.0)
        ml = math.hypot(mx, mz)
        if ml > 1.0:
            mx, mz = mx / ml, mz / ml
        thrust = 0.0
        if active and c.dash and m.dash_cd <= 0.0 and m.overheat_t <= 0.0 and m.dash_t <= 0.0:
            if ml > 0.1:
                m.dash_dx, m.dash_dz = mx / ml, mz / ml
            else:
                m.dash_dx, m.dash_dz = math.sin(m.yaw), math.cos(m.yaw)
            m.dash_t = 0.30
            m.dash_cd = 2.0
            m.heat += 8.0
            self.ev('dash', mech=m.id, pos=(m.x, m.y, m.z), dir=(m.dash_dx, m.dash_dz))
        if active and c.jump and m.on_ground and m.jump_cd <= 0.0 and m.overheat_t <= 0.0:
            m.vy = 12.5
            m.on_ground = False
            m.jump_cd = 2.4
            m.heat += 6.0
            self.ev('jump', mech=m.id, pos=(m.x, m.y, m.z))
        if m.dash_t > 0.0:
            k = 27.0 * (0.55 + 0.45 * m.dash_t / 0.30)
            m.vx, m.vz = m.dash_dx * k, m.dash_dz * k
            m.dash_t -= DT
            thrust = 1.0
        else:
            acc = (34.0 if m.on_ground else 9.0) * DT
            dvx, dvz = mx * speed - m.vx, mz * speed - m.vz
            dl = math.hypot(dvx, dvz)
            if dl > acc:
                dvx, dvz = dvx / dl * acc, dvz / dl * acc
            m.vx += dvx
            m.vz += dvz
        m.x += m.vx * DT
        m.z += m.vz * DT
        self.collide(m)
        # vertical
        if not m.on_ground:
            if m.vy > 0.0:
                thrust = max(thrust, 0.9)
            m.vy -= GRAV * DT
            m.y += m.vy * DT
        g = self.support_height(m)
        if m.y <= g:
            if not m.on_ground:
                self.ev('land', mech=m.id, pos=(m.x, g, m.z), hard=min(1.0, -m.vy / 14.0))
            m.y = g
            m.vy = 0.0
            m.on_ground = True
        elif m.y > g + 0.02 and m.on_ground:
            m.on_ground = False      # walked off a ledge
        m.thrust = thrust
        # facing
        sp = math.hypot(m.vx, m.vz)
        want = math.atan2(m.vx, m.vz) if sp > 1.0 else m.aim_yaw
        # legs never face more than ~100 deg away from the torso: walk backwards / strafe instead
        if abs(wrap(want - m.aim_yaw)) > 1.75:
            want = wrap(want + math.pi)
        dy = wrap(want - m.yaw)
        mt = m.c['legturn'] * DT
        m.yaw = wrap(m.yaw + max(-mt, min(mt, dy)))
        if c.aim is not None and self.winner is None:
            ex, ey, ez = m.eye()
            ax, ay, az = c.aim
            ty = math.atan2(ax - ex, az - ez)
            hd = math.hypot(ax - ex, az - ez)
            tp = math.atan2(ay - ey, max(hd, 0.5))
            tp = max(-0.6, min(0.6, tp))
            mt = m.c['turn'] * DT
            m.aim_yaw = wrap(m.aim_yaw + max(-mt, min(mt, wrap(ty - m.aim_yaw))))
            m.aim_pitch += max(-mt, min(mt, tp - m.aim_pitch))
            m.aim_range = max(6.0, math.sqrt(hd * hd + (ay - ey) ** 2))
        self._feet(m, False)

    def _feet(self, m, hanging):
        s = 0.95 * m.scale
        cy, sy = math.cos(m.yaw), math.sin(m.yaw)
        sp = math.hypot(m.vx, m.vz)
        for i in (0, 1):
            side = 1.0 if i == 0 else -1.0
            hx = m.x + side * s * cy
            hz = m.z - side * s * sy
            if hanging or not m.on_ground or m.dash_t > 0.0:
                # airborne / dashing: feet trail under the hull
                back = 0.5 if m.dash_t > 0.0 else 0.0
                tx = hx - m.vx * 0.03 * back
                tz = hz - m.vz * 0.03 * back
                f = m.foot[i]
                k = 0.35
                f[0] += (tx - f[0]) * k
                f[2] += (tz - f[2]) * k
                f[1] = m.y + (0.25 if m.dash_t > 0.0 else 0.0)
                m.step_p[i] = 1.0
                m.step_to[i] = [f[0], m.y, f[2]]
                continue
            if m.step_p[i] < 1.0:
                m.step_p[i] = min(1.0, m.step_p[i] + DT / m.step_dur[i])
                p = m.step_p[i]
                e = p * p * (3.0 - 2.0 * p)
                a, b = m.step_from[i], m.step_to[i]
                # keep steering the landing spot while the foot is in the air
                b[0] = hx + m.vx * 0.5 * m.step_dur[i] * (1.0 - p) + m.vx * 0.10
                b[2] = hz + m.vz * 0.5 * m.step_dur[i] * (1.0 - p) + m.vz * 0.10
                m.foot[i] = [a[0] + (b[0] - a[0]) * e, m.y + math.sin(math.pi * p) * (0.35 + 0.035 * sp) * m.scale,
                             a[2] + (b[2] - a[2]) * e]
                if p >= 1.0:
                    m.foot[i][1] = m.y
                    if self.t > LAND_T[m.id] + 0.2:
                        self.ev('footstep', mech=m.id, pos=(m.foot[i][0], m.y, m.foot[i][2]), speed=sp)
            else:
                m.foot[i][1] = m.y
                d = math.hypot(hx + m.vx * 0.06 - m.foot[i][0], hz + m.vz * 0.06 - m.foot[i][2])
                other = m.step_p[1 - i]
                thr = (0.75 + 0.05 * sp) * m.scale if sp > 0.6 else 0.3
                if d > thr and other >= 0.55:
                    m.step_p[i] = 0.0
                    m.step_dur[i] = max(0.17, 0.36 - 0.016 * sp)
                    m.step_from[i] = list(m.foot[i])
                    m.step_to[i] = [hx, m.y, hz]

    # ------------------------------------------------------------------ main loop
    def record(self):
        fr = np.zeros((4, NF), dtype=np.float32)
        for m in self.mechs:
            fl = (F_ALIVE * m.alive) | (F_DEPLOY * m.deploy) | (F_GROUND * m.on_ground) | (F_DASH * (m.dash_t > 0)) | \
                 (F_THRUST * (m.thrust > 0)) | (F_OVERHEAT * (m.overheat_t > 0)) | (F_RELOAD * (m.reload_t > 0)) | \
                 (F_LAST * m.last_stand) | (F_CHARGE * (m.charge > 0))
            ai = self.ais[m.id]
            fr[m.id] = (m.x, m.y, m.z, m.vx, m.vy, m.vz, m.yaw, m.aim_yaw, m.aim_pitch, m.hp, m.shield, m.heat,
                        fl, m.charge, m.ammo, m.foot[0][0], m.foot[0][1], m.foot[0][2],
                        m.foot[1][0], m.foot[1][1], m.foot[1][2], ai.target if ai.target is not None else -1,
                        ai.mode_id(), m.thrust, m.dmg_dealt, m.kills, m.reload_t, m.overheat_t)
        self.frames.append(fr)

    def step(self):
        self.pending_tanks = []
        ctrls = []
        for m, ai in zip(self.mechs, self.ais):
            ctrls.append(ai.update() if (m.alive and not m.deploy) else Controls())
        for m, c in zip(self.mechs, ctrls):
            self.step_mech(m, c)
        for m, c in zip(self.mechs, ctrls):
            if m.alive:
                self.step_weapons(m, c)
        self.step_projectiles()
        for i, sh in self.pending_tanks:
            self.explode_tank(i, sh)
        for i in self.w.tanks:
            if self.tank_alive[i] and self.tank_hp[i] <= 0.0:
                self.explode_tank(i, None)
        self.record()
        self.tick += 1
        self.t = self.tick * DT

    def run(self, post=7.0):
        self.record()
        while self.t < T_MAX:
            self.step()
            if self.end_t is not None and self.t > self.end_t + post:
                break
        # restore the shared world
        self.w.bmin[:] = self.bmin0
        self.w.bmax[:] = self.bmax0
        for p in self.proj_log:
            if p['t1'] is None:
                p['t1'] = self.t
                p['hit'] = 'gone'
        return self

    def digest(self):
        h = hashlib.sha256()
        h.update(np.stack(self.frames).tobytes())
        for e in self.events:
            h.update(('%s%.6f' % (e['type'], e['t'])).encode())
        return h.hexdigest()[:16]


# ====================================================================== AI
MODES = ('engage', 'push', 'cover', 'isolate', 'hunt')


class AI:
    """Utility-based pilot. Outputs a virtual gamepad (Controls) every tick."""

    def __init__(self, m, game, rng):
        self.m, self.g, self.rng = m, game, rng
        self.target = None
        self.mode = 'engage'
        self.goal = (m.x, m.z + (6.0 if m.team == 0 else -6.0))
        self.wp = self.goal
        self.next_think = T_COMBAT + rng.uniform(0.0, 0.25)
        self.mem = {}                  # enemy id -> [x, y, z, vx, vz, t_seen]
        self.vis = {}
        self.noise = [0.0, 0.0]
        self.burst = 0
        self.pause_t = 0.0
        self.aggr = float(rng.uniform(0.3, 1.0))
        self.skill = float(rng.uniform(0.75, 1.0))
        self.charging = False
        self.charge_hold = 0.0
        self.cover_until = 0.0
        self.dodge_t = 0.0
        self.strafe = 1.0 if rng.random() < 0.5 else -1.0
        self.strafe_t = 0.0
        self.jump_shot_t = 0.0

    def mode_id(self):
        return MODES.index(self.mode)

    # -------- perception
    def perceive(self):
        g, m = self.g, self.m
        foes = g.enemies(m)
        if not foes:
            self.vis = {}
            return
        ex, ey, ez = m.eye()
        p0 = np.array([[ex, ey, ez]] * len(foes))
        p1 = np.array([o.chest() for o in foes])
        v = g.w.los(p0, p1)
        for o, vis in zip(foes, v):
            self.vis[o.id] = bool(vis)
            if vis:
                self.mem[o.id] = [o.x, o.y, o.z, o.vx, o.vz, g.t]
        # radio: share sightings with the team
        for mate in g.mates(m):
            mm = g.ais[mate.id].mem
            for k, val in mm.items():
                if k not in self.mem or self.mem[k][5] < val[5]:
                    self.mem[k] = list(val)

    def think(self):
        g, m, rng = self.g, self.m, self.rng
        foes = g.enemies(m)
        if not foes:
            self.target = None
            return
        mates = g.mates(m)
        # ---- target selection
        best, bs = None, -1e9
        for o in foes:
            if o.id not in self.mem:
                self.mem[o.id] = [o.x * 0.0, 0.0, o.z * 0.0 + (20.0 if m.team == 0 else -20.0), 0.0, 0.0, -5.0]
            mx_, _, mz_ = self.mem[o.id][0], 0, self.mem[o.id][2]
            d = math.hypot(mx_ - m.x, mz_ - m.z)
            s = -0.035 * d + 1.3 * (1.0 - o.hp / o.maxhp) + (0.9 if self.vis.get(o.id) else 0.0)
            s += 0.5 * (o.shield <= 0.0)
            if self.target == o.id:
                s += 0.55
            for mate in mates:
                if g.ais[mate.id].target == o.id:
                    s += 0.45
            if m.last_attacker == o.id and g.t - m.last_dmg_t < 1.5:
                s += 0.4
            s += rng.normal(0.0, 0.15)
            if s > bs:
                best, bs = o, s
        self.target = best.id
        tgt = self.mem[best.id]
        other = [o for o in foes if o.id != best.id]
        # ---- mode
        hpf = m.hp / m.maxhp
        outnumbered = len(foes) > 1 + len(mates)
        prev = self.mode
        want_cover = (m.overheat_t > 0.0) or (m.shield <= 0.0 and hpf < 0.35 + 0.3 * (1.0 - self.aggr) and best.hp / best.maxhp > 0.25) \
            or (m.reload_t > 0.6 and m.heat > 55.0)
        if want_cover and prev != 'cover':
            self.cover_until = g.t + rng.uniform(2.0, 3.6)
        if prev == 'cover' and g.t < self.cover_until and (m.shield < 0.6 * m.maxshield or m.overheat_t > 0.0):
            want_cover = True
        if hpf < 0.16 and not outnumbered:
            want_cover = False           # nothing left to lose
        if want_cover:
            self.mode = 'cover'
        elif outnumbered:
            self.mode = 'isolate'
        elif best.hp / best.maxhp < 0.3 or len(foes) < 1 + len(mates):
            self.mode = 'push'
        elif g.t - tgt[5] > 3.0:
            self.mode = 'hunt'
        else:
            self.mode = 'engage'
        # ---- candidate positions
        pref = m.c['pref'] * (1.15 - 0.3 * self.aggr)
        if self.mode == 'push':
            pref = 13.0
        k1, k2, k3 = 14, 10, 10
        ang = rng.uniform(0.0, 2.0 * math.pi, k1)
        rad = rng.uniform(pref - 6.0, pref + 8.0, k1)
        cx = np.concatenate([tgt[0] + rad * np.array([math.sin(a) for a in ang]),
                             m.x + rng.uniform(-9.0, 9.0, k2),
                             [self.goal[0], m.x]])
        cz = np.concatenate([tgt[2] + rad * np.array([math.cos(a) for a in ang]),
                             m.z + rng.uniform(-9.0, 9.0, k2),
                             [self.goal[1], m.z]])
        cp = g.w.cover_pts
        if len(cp):
            idx = rng.integers(0, len(cp), k3)
            cx = np.concatenate([cx, cp[idx, 0]])
            cz = np.concatenate([cz, cp[idx, 1]])
        lim = ARENA - 3.0
        ok = (np.abs(cx) < lim) & (np.abs(cz) < lim)
        cells = np.array([g.w.cell(float(x), float(z)) for x, z in zip(cx, cz)])
        ok &= g.w.free_flat[cells]
        ok[k1 + k2 + 1] = True            # staying put is always allowed
        cx, cz, cells = cx[ok], cz[ok], cells[ok]
        n = len(cx)
        eye_h = 4.7 * m.scale
        P = np.stack([cx, np.full(n, eye_h), cz], axis=1)
        tch = np.array([[tgt[0], tgt[1] + 3.5, tgt[2]]] * n)
        los_t = g.w.los(P, tch).astype(float)
        los_o = np.zeros(n)
        for o in other:
            om = self.mem.get(o.id)
            if om is not None:
                los_o = np.maximum(los_o, g.w.los(P, np.array([[om[0], om[1] + 3.5, om[2]]] * n)).astype(float))
        dt_ = np.sqrt((cx - tgt[0]) ** 2 + (cz - tgt[2]) ** 2)
        a = g.w.free_cell(m.x, m.z)
        path = g.w.nav_dist[a, [int(g.w.nearest_free[c]) for c in cells]].astype(float)
        path = np.where(np.isfinite(path), path, 200.0)
        s = -0.05 * path
        if self.mode == 'engage':
            s += 1.6 * los_t - 0.09 * np.abs(dt_ - pref) - 0.45 * los_o
        elif self.mode == 'push':
            s += 1.5 * los_t - 0.09 * np.abs(dt_ - pref) - 0.2 * los_o
        elif self.mode == 'hunt':
            s += 1.2 * los_t - 0.06 * np.abs(dt_ - pref)
        elif self.mode == 'cover':
            s += -2.2 * los_t - 1.8 * los_o + 0.03 * np.minimum(dt_, 40.0)
        else:  # isolate: fight one enemy at a time
            s += 1.5 * los_t - 2.0 * los_o - 0.07 * np.abs(dt_ - pref)
        s -= 1.6 * (dt_ < 8.0)
        for mate in mates:
            dm = np.sqrt((cx - mate.x) ** 2 + (cz - mate.z) ** 2)
            s -= 1.2 * (dm < 7.0)
            if m.cls == 'striker' and self.mode in ('engage', 'push'):
                # flank: prefer attacking from a different bearing than the team mate
                ux, uz = cx - tgt[0], cz - tgt[2]
                wx, wz = mate.x - tgt[0], mate.z - tgt[2]
                cosang = (ux * wx + uz * wz) / (np.sqrt(ux * ux + uz * uz) * math.hypot(wx, wz) + 1e-6)
                s += 0.35 * (1.0 - cosang)
        for i_t in g.w.tanks:                # stay away from live fuel tanks
            if g.tank_alive[i_t]:
                c = g.w.cols[i_t]
                s -= 0.7 * (np.sqrt((cx - c['cx']) ** 2 + (cz - c['cz']) ** 2) < 7.0)
        s[n - 2] += 0.45                      # stick with the previous goal
        s += rng.normal(0.0, 0.22, n)
        k = int(np.argmax(s))
        self.goal = (float(cx[k]), float(cz[k]))
        self.wp = g.w.next_waypoint(m.x, m.z, self.goal[0], self.goal[1])

    def update(self):
        g, m, rng = self.g, self.m, self.rng
        c = Controls()
        if (g.tick + m.id) % 2 == 0:
            self.perceive()
        if g.t < T_COMBAT:
            # pre-match: face the opposition
            c.aim = (m.x * 0.3, 4.0, 0.0)
            return c
        if g.t >= self.next_think:
            self.think()
            self.next_think = g.t + 0.22 + rng.uniform(0.0, 0.08)
        if self.target is None or not g.mechs[self.target].alive:
            self.think()
            if self.target is None:
                return c
        tgt_m = g.mechs[self.target]
        mem = self.mem.get(self.target)
        vis = self.vis.get(self.target, False)
        # ---- steering
        dxw, dzw = self.wp[0] - m.x, self.wp[1] - m.z
        dw = math.hypot(dxw, dzw)
        if dw < 1.2 and self.wp != self.goal:
            self.wp = g.w.next_waypoint(m.x, m.z, self.goal[0], self.goal[1])
            dxw, dzw = self.wp[0] - m.x, self.wp[1] - m.z
            dw = math.hypot(dxw, dzw)
        dgoal = math.hypot(self.goal[0] - m.x, self.goal[1] - m.z)
        if dw > 0.6:
            c.mx, c.mz = dxw / dw, dzw / dw
        if dgoal < 2.5 and self.mode in ('engage', 'push', 'isolate') and mem is not None:
            # at the firing position: strafe across the line of fire to stay a hard target
            self.strafe_t -= DT
            if self.strafe_t <= 0.0:
                self.strafe = -self.strafe
                self.strafe_t = rng.uniform(0.7, 1.6)
            tx, tz = mem[0] - m.x, mem[2] - m.z
            tl = math.hypot(tx, tz) or 1.0
            sx, sz = -tz / tl * self.strafe, tx / tl * self.strafe
            nx, nz = m.x + sx * 2.5, m.z + sz * 2.5
            if g.w.free_flat[g.w.cell(nx, nz)]:
                c.mx, c.mz = sx * 0.8, sz * 0.8
            else:
                self.strafe_t = 0.0
        # ---- evasive thrusters
        self.dodge_t -= DT
        under_fire = g.t - m.last_dmg_t < 0.35
        threat = False
        for o in g.enemies(m):
            if o.charge > 0.55 and self.vis.get(o.id):
                ox, oz = o.fwd()
                dx, dz = m.x - o.x, m.z - o.z
                dl = math.hypot(dx, dz) or 1.0
                if (ox * dx + oz * dz) / dl > 0.985:
                    threat = True
        if self.dodge_t <= 0.0 and (under_fire or threat):
            self.dodge_t = rng.uniform(0.35, 0.8)
            if rng.random() < (0.8 if threat else 0.42) * self.skill:
                if m.dash_cd <= 0.0 and m.heat < 78.0:
                    if mem is not None:
                        tx, tz = mem[0] - m.x, mem[2] - m.z
                        tl = math.hypot(tx, tz) or 1.0
                        sgn = 1.0 if rng.random() < 0.5 else -1.0
                        sx, sz = -tz / tl * sgn, tx / tl * sgn
                        if not g.w.free_flat[g.w.cell(m.x + sx * 6.0, m.z + sz * 6.0)]:
                            sx, sz = -sx, -sz
                        if self.mode == 'cover' and dw > 3.0:
                            sx, sz = dxw / dw, dzw / dw
                        c.mx, c.mz = sx, sz
                    c.dash = True
                elif m.jump_cd <= 0.0 and m.on_ground and m.heat < 70.0 and rng.random() < 0.6:
                    c.jump = True
        if self.mode in ('push', 'hunt', 'cover') and dw > 12.0 and m.dash_cd <= 0.0 and m.heat < 45.0 and rng.random() < 0.02:
            c.dash = True                     # boost along the path
        # ---- aiming
        if mem is None:
            return c
        age = g.t - mem[5]
        px, py, pz = mem[0], mem[1] + 3.3 * tgt_m.scale, mem[2]
        if vis:
            dist = math.sqrt((px - m.x) ** 2 + (pz - m.z) ** 2)
            use_speed = CHARGED['speed'] if m.charge > 0.0 else CANNON['speed']
            tf = dist / use_speed * 0.9 * self.skill
            px += tgt_m.vx * tf
            pz += tgt_m.vz * tf
            py += tgt_m.vy * tf * 0.5
        # Ornstein-Uhlenbeck aim wobble
        k = 1.0 - 4.0 * DT
        sg = 0.035 * (1.25 - self.skill) * 4.0
        self.noise[0] = self.noise[0] * k + rng.normal(0.0, sg) * math.sqrt(DT) * 3.0
        self.noise[1] = self.noise[1] * k + rng.normal(0.0, sg) * math.sqrt(DT) * 1.5
        dist = math.sqrt((px - m.x) ** 2 + (pz - m.z) ** 2)
        tx, tz = px - m.x, pz - m.z
        tl = math.hypot(tx, tz) or 1.0
        px += -tz / tl * self.noise[0] * dist
        pz += tx / tl * self.noise[0] * dist
        py += self.noise[1] * dist
        c.aim = (px, py, pz)
        ex, ey, ez = m.eye()
        want_yaw = math.atan2(px - ex, pz - ez)
        err = abs(wrap(want_yaw - m.aim_yaw))
        on_target = vis and err < 0.07 and dist < 75.0
        # ---- jump shot over low cover
        self.jump_shot_t -= DT
        if not vis and age < 2.5 and m.on_ground and m.jump_cd <= 0.0 and m.heat < 55.0 and self.jump_shot_t <= 0.0 \
                and self.mode in ('engage', 'push', 'isolate') and dist < 45.0:
            self.jump_shot_t = rng.uniform(0.8, 2.0)
            hi = g.w.los(np.array([[m.x, m.y + 4.7 + 3.2, m.z]]), np.array([[mem[0], mem[1] + 3.5, mem[2]]]))[0]
            if hi and rng.random() < 0.6 * self.aggr + 0.2:
                c.jump = True
        # ---- triggers
        heat_cap = 86.0 if self.mode != 'push' else 93.0
        self.pause_t -= DT
        if on_target and m.reload_t <= 0.0 and m.heat < heat_cap:
            if self.burst <= 0 and self.pause_t <= 0.0:
                self.burst = int(rng.integers(5, 10))
            if self.burst > 0:
                c.cannon = True
                if m.cannon_cd <= 0.0:
                    self.burst -= 1
                    if self.burst <= 0:
                        self.pause_t = rng.uniform(0.3, 0.8)
        elif not vis and age < 0.8 and m.heat < 50.0 and self.burst > 0 and err < 0.1:
            c.cannon = True                   # finish the burst as suppressive fire
            if m.cannon_cd <= 0.0:
                self.burst -= 1
        if self.charging:
            self.charge_hold += DT
            lost = (not vis and age > 0.5) or m.overheat_t > 0.0
            if m.charge >= 1.0 and (on_target and err < 0.035 or self.charge_hold > CHARGED['time'] + 0.8):
                self.charging = False         # release -> charged shot
            elif lost and m.charge < 1.0:
                self.charging = False
            else:
                c.charge = True
        elif on_target and m.lance_cd <= 0.0:
            weak = tgt_m.shield <= 0.0 or tgt_m.hp / tgt_m.maxhp < 0.35
            if m.heat < 46.0 and not under_fire and rng.random() < (0.10 if weak else 0.035) and dist > 9.0:
                self.charging = True
                self.charge_hold = 0.0
                c.charge = True
            elif m.heat < (64.0 if tgt_m.shield > 0.0 else 52.0) and rng.random() < 0.25:
                c.lance = True
        return c


def summarize(g):
    deaths = [e for e in g.events if e['type'] == 'death']
    return dict(seed=g.seed, winner=g.winner, end=g.end_t,
                deaths=[(round(e['t'], 2), e['victim'], e['killer'], e['weapon']) for e in deaths],
                hp=[round(m.hp, 1) for m in g.mechs], nshots=sum(1 for e in g.events if e['type'] == 'fire'),
                digest=g.digest())


if __name__ == '__main__':
    import sys
    import time
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    t0 = time.time()
    g = Game(seed).run()
    print(summarize(g), 'wall %.2fs' % (time.time() - t0))
    from collections import Counter
    print(Counter(e['type'] for e in g.events))
