"""IRONFALL ARENA - film driver: runs the match (game.py), directs cameras / slow motion,
renders every frame from game state (gfx.py + fx.py + hud.py) and pipes it to ffmpeg.

usage: main.py --out build/video.mp4 [--frames a:b:step --png dir] [--seed N]
"""
import os
import sys
import math
import json
import time
import hashlib
import argparse
import subprocess
import numpy as np

import game as G
import scene as SC
import gfx
from fx import FX, K_GLOW
from hud import HUD
from arena import World, ARENA

SEED = 1541
FPS = 60
W, H = 1920, 1080
T0 = G.T_COMBAT
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAMES = [r[3] for r in G.ROSTER]
TEAMS = [r[1] for r in G.ROSTER]
CLS = [r[2] for r in G.ROSTER]
SCALE = [G.CLASSES[c]['scale'] for c in CLS]
WEAPON_LABEL = {'cannon': 'AUTOCANNON', 'lance': 'PLASMA LANCE', 'charged': 'CHARGED LANCE', 'blast': 'REACTOR BLAST'}


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))) if b != a else float(x >= b)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ====================================================================== match + timeline
class Match:
    def __init__(self, seed):
        self.world = World()
        g = G.Game(seed, self.world).run(post=9.0)
        self.g = g
        self.F = np.stack(g.frames).astype(np.float64)
        self.events = g.events
        self.deaths = [e for e in g.events if e['type'] == 'death']
        self.digest = g.digest()
        # projectile tables
        pl = g.proj_log
        self.p_t0 = np.array([p['t0'] for p in pl])
        self.p_t1 = np.array([p['t1'] for p in pl])
        self.p_p0 = np.array([p['p0'] for p in pl])
        self.p_vel = np.array([p['vel'] for p in pl])
        self.p_kind = np.array([{'cannon': 0, 'lance': 1, 'charged': 2}[p['kind']] for p in pl])
        self.p_team = np.array([p['team'] for p in pl])
        self.p_speed = np.linalg.norm(self.p_vel, axis=1)
        self.p_dir = self.p_vel / self.p_speed[:, None]
        pos2team = {}
        for p in pl:
            if 'hp' in p:
                pos2team[p['hp']] = p['team']
        for e in self.events:       # colour plasma impacts by the shooter's team
            if e['type'] in ('hit_world', 'hit_hull', 'charged_impact') and e.get('weapon', 'charged') != 'cannon':
                tm = pos2team.get(e['pos'])
                if tm is not None:
                    e['col'] = SC.TEAM[tm]['emi']
        self.end_sim = g.end_t
        self.final_charged = None
        if self.deaths and self.deaths[-1]['weapon'] == 'charged':
            fires = [e for e in self.events if e['type'] == 'fire' and e['weapon'] == 'charged' and e['mech'] == self.deaths[-1]['killer']]
            self.final_charged = fires[-1]
            ch = [e for e in self.events if e['type'] == 'charge' and e['mech'] == self.deaths[-1]['killer']]
            self.final_charge_start = ch[-1]['t']

    def state(self, ts):
        F = self.F
        k = min(max(ts / G.DT, 0.0), len(F) - 1.001)
        i = int(k)
        f = k - i
        a, b = F[i], F[i + 1]
        r = a + (b - a) * f
        for c in (6, 7):
            d = (b[:, c] - a[:, c] + math.pi) % (2 * math.pi) - math.pi
            r[:, c] = a[:, c] + d * f
        for c in (12, 21, 22, 14):
            r[:, c] = a[:, c]
        return r


class Warp:
    """Monotonic video-time <-> sim-time map with slow-motion windows defined in sim time."""

    def __init__(self, windows, t_end):
        self.windows = windows
        n = int(t_end * 1200) + 2
        ts = np.arange(n) / 1200.0
        sp = np.ones(n)
        for (a, b, s, r_in, r_out) in windows:
            w = np.clip((ts - a) / r_in, 0, 1) * np.clip((b - ts) / r_out, 0, 1)
            w = np.clip(w, 0, 1)
            w = w * w * (3 - 2 * w)
            sp = np.minimum(sp, 1 - (1 - s) * w)
        self.ts, self.sp = ts, sp
        self.vt = np.concatenate([[0.0], np.cumsum((1.0 / 1200.0) / sp[:-1])])

    def to_sim(self, vt):
        return float(np.interp(vt, self.vt, self.ts))

    def to_video(self, ts):
        return float(np.interp(ts, self.ts, self.vt))

    def speed(self, ts):
        return float(np.interp(ts, self.ts, self.sp))


# ====================================================================== director
class Director:
    def __init__(self, match, warp):
        self.m, self.warp = match, warp
        # camera-avoidance world: game colliders + tall visual-only structures (gantry beams with their hoists, silo crown)
        import copy
        wd = match.world
        ex0, ex1 = [], []
        g = {c['gantry']: c for c in wd.cols if 'gantry' in c}
        for a_, b_ in ((1, 2), (3, 4)):
            if a_ in g and b_ in g:
                x0, x1 = sorted((g[a_]['cx'], g[b_]['cx']))
                z0, z1 = sorted((g[a_]['cz'], g[b_]['cz']))
                h_ = g[a_]['h']
                ex0.append((x0 - 2.6, h_ - 5.5, z0 - 1.3))
                ex1.append((x1 + 2.6, h_ + 2.6, z1 + 1.3))
        for c in wd.cols:
            if c['kind'] == 'silo':
                ex0.append((c['cx'] - c['hx'] - 0.8, 0.0, c['cz'] - c['hz'] - 0.8))
                ex1.append((c['cx'] + c['hx'] + 0.8, c['h'] + 4.5, c['cz'] + c['hz'] + 0.8))
        self.cw = copy.copy(wd)
        if ex0:
            self.cw.bmin = np.concatenate([wd.bmin, np.array(ex0, float)])
            self.cw.bmax = np.concatenate([wd.bmax, np.array(ex1, float)])
        self.shots = []
        self.cur = None
        self.eye = np.zeros(3)
        self.tgt = np.zeros(3)
        self.fov = 50.0
        self.build()

    def add(self, t0, kind, **kw):
        kw.update(t0=t0, kind=kind)
        self.shots.append(kw)

    def build(self):
        m = self.m
        D = m.deaths
        K = [d['t'] for d in D]
        c = lambda x: T0 + x
        hero = [i for i in range(4) if m.g.mechs[i].alive][0] if any(mm.alive for mm in m.g.mechs) else 1
        self.hero = hero
        a = self.add
        # ---- entrance
        a(0.0, 'path', p0=(30, 35, 72), p1=(22, 23, 58), l0=(0, 17, -2), l1=(0, 8, -4), fov=46, hud=0, bars=0.115)
        a(2.55, 'path', p0=(15.0, 1.1, -28.0), p1=(13.6, 1.6, -28.6), l0=(2, 7.5, -33), l1=(1, 4.0, -33), fov=60, hud=0, bars=0.115)
        a(4.05, 'path', p0=(-15.0, 1.1, 28.0), p1=(-13.6, 1.6, 28.6), l0=(-2, 6.5, 33), l1=(-1, 4.0, 33), fov=60, hud=0, bars=0.115)
        a(5.05, 'path', p0=(0.0, 17.0, -39.8), p1=(0.0, 15.0, -38.8), l0=(0, 0.0, -14), l1=(0, 0.0, -9), fov=62, hud=1, bars=0.0)
        # ---- combat (times relative to weapons-free)
        a(c(0.0), 'chase', mech=1, side=-1, hud=1)
        a(c(3.1), 'chase', mech=2, side=1, hud=1)
        a(c(5.7), 'front', mech=0, side=1, hud=1)
        a(c(7.6), 'chase', mech=0, side=-1, hud=1)
        a(c(9.6), 'crane', hud=1)
        a(c(11.6), 'chase', mech=1, side=1, hud=1)
        a(c(14.6), 'chase', mech=2, side=-1, hud=1)
        k1 = K[0] - T0
        a(c(k1 - 2.3), 'duel', a=D[0]['killer'], b=D[0]['victim'], hud=1, tf=K[0])
        a(c(k1 + 0.50), 'front', mech=hero, side=-1, hud=1, dist=13.5, height=2.0, bars=0.07, sunwise=1)
        a(c(k1 + 2.3), 'chase', mech=hero, side=-1, hud=1)
        a(c(k1 + 5.4), 'chase', mech=3, side=1, hud=1)
        k2 = K[1] - T0
        a(c(k2 - 2.5), 'duel', a=D[1]['killer'], b=D[1]['victim'], hud=1, tf=K[1])
        a(c(k2 + 0.42), 'chase', mech=3, side=-1, hud=1)
        a(c(k2 + 3.3), 'front', mech=hero, side=1, hud=1)
        a(c(k2 + 5.6), 'crane', hud=1, r=23.0, h=21.0, a0=2.6, w=0.16)
        a(c(k2 + 8.5), 'chase', mech=D[2]['victim'], side=1, hud=1)
        k3 = K[2] - T0
        if m.final_charged is not None:
            tf = m.final_charged['t'] - T0
            tc = m.final_charge_start - T0
            a(c(tc - 0.35), 'front', mech=hero, side=-1, hud=1, dist=13.0, yaw=0.85, height=2.2, bars=0.07, fov=42, sunwise=1)
            a(c(tf - 0.02), 'bolt', pid=m.final_charged['pid'], hud=0, bars=0.09)
            a(c(k3 + 0.012), 'orbit', mech=D[2]['victim'], radius=18.0, height=4.5, speed=0.22, ang0=None, hud=0, bars=0.09, fov=44)
        else:
            a(c(k3 - 2.5), 'duel', a=hero, b=D[2]['victim'], hud=1)
        a(c(k3 + 0.75), 'orbit', mech=hero, radius=18.5, height=2.4, speed=0.07, ang0=None, hud=0, bars=0.115, fov=41, victory=1)
        self.shots.sort(key=lambda s: s['t0'])

    # ---- helpers
    def fit(self, anchor, eye, min_frac=0.28):
        """Pull the camera in when the line anchor->eye is blocked; keep it inside the arena."""
        w = self.cw
        eye = np.array(eye, float)
        lim = ARENA - 1.3
        eye[0] = min(max(eye[0], -lim), lim)
        eye[2] = min(max(eye[2], -lim), lim)
        t, _ = w.seg_hit(np.array([anchor], float), np.array([eye], float))
        if np.isfinite(t[0]):
            f = max(min_frac, float(t[0]) - 0.07)
            eye = np.asarray(anchor, float) + (eye - anchor) * f
            eye[1] += (1.0 - f) * 2.5
        eye[1] = max(eye[1], 0.7)
        return eye

    def is_clear(self, eye, anchor, margin=1.0):
        w = self.cw
        lim = ARENA - 1.2
        if abs(eye[0]) > lim or abs(eye[2]) > lim or eye[1] < 0.6:
            return False
        b0, b1 = w.bmin, w.bmax
        inside = (eye[0] > b0[:, 0] - margin) & (eye[0] < b1[:, 0] + margin) & (eye[2] > b0[:, 2] - margin) & (eye[2] < b1[:, 2] + margin) & \
                 (eye[1] < b1[:, 1] + 2.6)
        if inside.any():
            return False
        return bool(w.los(np.array([anchor], float), np.array([eye], float))[0])

    def plan_duel(self, s):
        """Fixed tripod position for a two-mech shot: scored over the whole shot for visibility of both mechs."""
        m, w = self.m, self.cw
        ids = (s['a'], s['b'])
        t0, t1 = s['t0'], min(s['t1'], m.end_sim + 3.0)
        tfo = s.get('tf', t1 - 0.5)
        tsm = np.arange(t0, t1 + 1e-6, 0.1)
        P = np.array([[m.state(float(t))[i, :3] + np.array([0, 3.2, 0]) for i in ids] for t in tsm])     # T x 2 x 3
        mid = P.mean(axis=(0, 1))
        xs = np.arange(-ARENA + 3.0, ARENA - 2.9, 2.0)
        cands = np.array([(x, h, z) for h in (2.4, 4.5, 7.5, 11.0, 15.0) for x in xs for z in xs], float)
        b0, b1 = w.bmin, w.bmax
        mg = 2.4
        ins = ((cands[:, None, 0] > b0[None, :, 0] - mg) & (cands[:, None, 0] < b1[None, :, 0] + mg) & (cands[:, None, 2] > b0[None, :, 2] - mg) &
               (cands[:, None, 2] < b1[None, :, 2] + mg) & (cands[:, None, 1] < b1[None, :, 1] + 2.6)).any(axis=1)
        cands = cands[~ins]
        N = len(cands)
        score = np.zeros(N)
        wtot = 0.0
        spread = np.zeros(N)
        dmin = np.full(N, 1e9)
        for ti, t in enumerate(tsm):
            wt = 1.0 + 2.5 * math.exp(-((t - tfo) / 0.6) ** 2)
            da = P[ti, 0][None] - cands
            db = P[ti, 1][None] - cands
            la, lb = np.linalg.norm(da, axis=1), np.linalg.norm(db, axis=1)
            va = w.los(cands, np.repeat(P[ti, 0][None], N, axis=0))
            vb = w.los(cands, np.repeat(P[ti, 1][None], N, axis=0))
            score += wt * (va * 1.0 + vb * 1.6)
            wtot += wt * 2.6
            cs = np.clip((da * db).sum(axis=1) / (la * lb + 1e-6), -1, 1)
            spread = np.maximum(spread, np.arccos(cs))
            dmin = np.minimum(dmin, np.minimum(la, lb))
        score /= wtot
        dh = np.hypot(cands[:, 0] - mid[0], cands[:, 2] - mid[2])
        dab = P[:, 1].mean(axis=0) - P[:, 0].mean(axis=0)
        L = max(float(np.hypot(dab[0], dab[2])), 1e-3)
        dn = np.array([dab[0], dab[2]]) / L
        vd = np.stack([mid[0] - cands[:, 0], mid[2] - cands[:, 2]], axis=1) / (dh[:, None] + 1e-6)
        side_on = 1.0 - np.abs(vd @ dn)
        want = 11.0 + 0.55 * L
        sun = np.array([-0.62, -0.70]) / math.hypot(0.62, 0.70)
        score += 0.34 * side_on - 0.22 * np.abs(dh - want) / want - 0.10 * cands[:, 1] / 15.0 - 0.10 * np.maximum(0.0, vd @ sun - 0.2)
        score -= 0.6 * np.maximum(0.0, spread - math.radians(60)) + 2.0 * (dmin < 9.0) + 0.9 * np.maximum(0.0, 14.0 - dmin) / 14.0
        bc, bh = (b0 + b1) * 0.5, (b1 - b0) * 0.5
        dx = np.maximum(np.abs(cands[:, None, 0] - bc[None, :, 0]) - bh[None, :, 0], 0.0)
        dz = np.maximum(np.abs(cands[:, None, 2] - bc[None, :, 2]) - bh[None, :, 2], 0.0)
        dist = np.hypot(dx, dz)
        dirb = np.stack([bc[None, :, 0] - cands[:, None, 0], bc[None, :, 2] - cands[:, None, 2]], axis=2)
        dirb /= (np.linalg.norm(dirb, axis=2, keepdims=True) + 1e-6)
        infront = (dirb * vd[:, None, :]).sum(axis=2) > 0.5
        tall = b1[None, :, 1] > cands[:, None, 1] - 2.5
        near = np.where(infront & tall, dist, 99.0).min(axis=1)
        score -= 0.5 * np.maximum(0.0, 11.0 - near) / 11.0
        bi = int(np.argmax(score))
        s['_eye'] = cands[bi].copy()
        s['_mid'] = mid
        s['_tf'] = s.get('tf', 1e9)
        fit_h = 2.0 * math.degrees(math.atan(math.tan((spread[bi] + math.radians(18.0)) * 0.5) * 9.0 / 16.0))
        fit_v = 2.0 * math.degrees(math.atan(5.0 / max(dmin[bi], 1.0)))
        s['_fov'] = float(np.clip(max(fit_h, fit_v), 30.0, 62.0))

    def plan_orbit(self, s, p, facing=None):
        """Choose start angle / radius / height of an orbit so the arc stays clear of obstacles and keeps the mech visible."""
        dur = max(0.5, self.warp.to_video(min(s['t1'], self.m.end_sim + 60.0)) - self.warp.to_video(s['t0']))
        dur = min(dur, 9.0)
        anchor = p + np.array([0, 3.6, 0])
        feet = p + np.array([0, 1.0, 0])
        sun = np.array([-0.62, -0.70]) / math.hypot(0.62, 0.70)
        best, bs = None, -1e9
        w = self.cw
        for r in (s['radius'], s['radius'] * 0.8, s['radius'] * 1.25):
            for h in (s['height'], s['height'] + 2.5, s['height'] + 6.0):
                for a0 in np.linspace(0, 2 * math.pi, 36, endpoint=False):
                    ok = 0.0
                    for uu in np.linspace(0, dur, 9):
                        ang = a0 + s['speed'] * uu
                        rr = r - 0.25 * uu
                        e = np.array([p[0] + math.cos(ang) * rr, h + 0.12 * uu, p[2] + math.sin(ang) * rr])
                        if self.is_clear(e, anchor, margin=2.3):
                            ok += 0.45 + 0.25 * float(w.los(np.array([e]), np.array([feet]))[0]) + 0.3 * float(self.is_clear(e, anchor, margin=6.0))
                    am = a0 + s['speed'] * dur * 0.5
                    cd = np.array([math.cos(am), math.sin(am)])
                    sc_ = ok / 9.0 * 10.0 - 0.8 * (r != s['radius']) - 0.5 * (h - s['height']) / 2.5 + 1.2 * float(cd @ sun)
                    if facing is not None:
                        sc_ += 1.6 * float(cd @ facing)
                    if sc_ > bs:
                        bs, best = sc_, (a0, r, h)
        s['ang0'], s['radius'], s['height'] = best

    def unstick(self, eye):
        """Lift a (smoothed) camera position that drifts into an obstacle's footprint."""
        w = self.cw
        b0, b1 = w.bmin, w.bmax
        mg = 1.3
        px = np.minimum(eye[0] - (b0[:, 0] - mg), (b1[:, 0] + mg) - eye[0])
        pz = np.minimum(eye[2] - (b0[:, 2] - mg), (b1[:, 2] + mg) - eye[2])
        pen = np.minimum(px, pz)
        top = b1[:, 1] + 1.7
        mk = (pen > 0) & (eye[1] < top)
        if mk.any():
            wgt = np.clip(pen[mk] / 1.1, 0.0, 1.0)
            eye = eye.copy()
            eye[1] = float(np.max(eye[1] + (top[mk] - eye[1]) * wgt))
        return eye

    def clear_many(self, E, A, margin=1.2):
        """Vectorised is_clear for eye positions E (M,3) looking at anchors A (M,3)."""
        w = self.cw
        lim = ARENA - 1.2
        ok = (np.abs(E[:, 0]) < lim) & (np.abs(E[:, 2]) < lim) & (E[:, 1] > 0.6)
        b0, b1 = w.bmin, w.bmax
        ins = ((E[:, None, 0] > b0[None, :, 0] - margin) & (E[:, None, 0] < b1[None, :, 0] + margin) & (E[:, None, 2] > b0[None, :, 2] - margin) &
               (E[:, None, 2] < b1[None, :, 2] + margin) & (E[:, None, 1] < b1[None, :, 1] + 2.6)).any(axis=1)
        return ok & ~ins & w.los(A, E)

    def plan_track(self, s):
        """Follow shot with a constant world-space offset from the mech, chosen once for the whole shot:
        the offset that keeps the lens clear of obstacles and the mech in view for the largest part of the shot,
        as close as possible to the wanted angle (behind the mech for 'chase', three-quarter front for 'front')."""
        m = self.m
        i = s['mech']
        scm = SCALE[i]
        t0, t1 = s['t0'], min(s['t1'], m.end_sim + 6.0)
        tsm = np.arange(t0, max(t1, t0 + 0.2) + 1e-6, 0.1)
        S = [m.state(float(t)) for t in tsm]
        P = np.array([st[i, :3] for st in S])
        aims = []
        for st in S:
            ay = st[i, 7]
            v = np.array([math.sin(ay), math.cos(ay)])
            ti = int(st[i, 21])
            if ti >= 0 and st[ti, 9] > 0:
                d = st[ti, [0, 2]] - st[i, [0, 2]]
                n = np.linalg.norm(d)
                if n > 1:
                    v = v * 0.45 + d / n * 0.55
            aims.append(v / (np.linalg.norm(v) + 1e-9))
        am = np.mean(aims, axis=0)
        am /= (np.linalg.norm(am) + 1e-9)
        a_ref = math.atan2(am[1], am[0])
        chase = s['kind'] == 'chase'
        if chase:
            prefs = [a_ref + math.pi + s['side'] * 0.33]
            dists = (10.5 * scm, 8.5 * scm, 13.5 * scm)
            heights = (5.3 * scm, 7.5, 10.5, 14.0)
        else:
            yaw = s.get('yaw', 0.55)
            prefs = [a_ref + s['side'] * yaw] + ([a_ref - s['side'] * yaw] if s.get('sunwise') else [])
            d0 = s.get('dist', 12.0)
            dists = (d0, d0 * 1.25, d0 * 0.8)
            heights = (s.get('height', 2.0), 4.5, 7.5, 11.0)
        a_sun = math.atan2(-0.70, -0.62)
        chest = P + np.array([0, 3.4 * scm, 0])
        feet = P + np.array([0, 1.0, 0])
        best, bs = None, -1e9
        for hi, h in enumerate(heights):
            for di, dist in enumerate(dists):
                for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
                    E = P + np.array([math.cos(a) * dist, 0.0, math.sin(a) * dist])
                    E[:, 1] = h + 0.5 * P[:, 1]
                    cl = self.clear_many(E, chest)
                    frac = float(cl.mean())
                    fr2 = float((cl & self.cw.los(feet, E)).mean())
                    wide = float(self.clear_many(E, chest, margin=4.0).mean())
                    dev = min(abs((a - pr + math.pi) % (2 * math.pi) - math.pi) for pr in prefs)
                    sc_ = 9.0 * frac + 1.5 * fr2 + 2.0 * wide - 2.4 * dev - 0.55 * hi - 0.45 * di + 0.5 * math.cos(a - a_sun)
                    if sc_ > bs:
                        bs, best = sc_, (a, dist, h)
        s['_off'] = best
        s['_am'] = np.array([am[0], 0.0, am[1]])

    def desired(self, s, ts, vt, st):
        k = s['kind']
        u = vt - self.warp.to_video(s['t0'])        # video seconds into the shot
        if k == 'path':
            dur = self.warp.to_video(s['t1']) - self.warp.to_video(s['t0'])
            e = smooth(0, 1, u / max(dur, 1e-3)) * 0.6 + 0.4 * (u / max(dur, 1e-3))
            return lerp(np.array(s['p0'], float), np.array(s['p1'], float), e), lerp(np.array(s['l0'], float), np.array(s['l1'], float), e), s.get('fov', 50), 99.0
        if k in ('chase', 'front'):
            if '_off' not in s:
                self.plan_track(s)
            i = s['mech']
            a, dist, h = s['_off']
            p = st[i, :3]
            up = np.array([0, 1.0, 0])
            eye = np.array([p[0] + math.cos(a) * dist, h + 0.5 * p[1], p[2] + math.sin(a) * dist])
            if k == 'chase':
                return eye, p + s['_am'] * 9.0 + up * 2.6, s.get('fov', 54), 6.0
            return eye, p + up * (3.4 * SCALE[i] + 0.3), s.get('fov', 46), 6.0
        if k == 'duel':
            if '_eye' not in s:
                self.plan_duel(s)
            pa, pb = st[s['a'], :3], st[s['b'], :3]
            tfo = s['_tf']
            wv = 0.5 + 0.32 * smooth(tfo - 0.9, tfo - 0.1, ts)
            tg = pa * (1.0 - wv) + pb * wv + np.array([0, 3.0, 0])
            zoom = 1.0 - 0.12 * smooth(tfo - 0.8, tfo + 0.25, ts)
            eye = s['_eye'] + (s['_mid'] - s['_eye']) * 0.05 * min(u / 3.0, 1.0)
            return eye, tg, s['_fov'] * zoom, 3.2
        if k == 'crane':
            alive = [i for i in range(4) if st[i, 9] > 0]
            c = st[alive, :3].mean(axis=0)
            ang = s.get('a0', 0.9) + s.get('w', 0.12) * u
            rr, hh = s.get('r', 30.0), s.get('h', 30.0)
            if 'r' in s:
                return np.array([c[0] + math.cos(ang) * rr, hh, c[2] + math.sin(ang) * rr]), np.array([c[0], 1.5, c[2]]), 50, 99.0
            eye = np.array([c[0] * 0.4 + math.cos(ang) * rr, hh, c[2] * 0.4 + math.sin(ang) * rr - 6.0])
            return eye, np.array([c[0] * 0.6, 1.0, c[2] * 0.6]), 50, 99.0
        if k == 'orbit':
            i = s['mech']
            p = st[i, :3]
            if s['ang0'] is None:
                fc = None
                if s.get('victory'):
                    fc = np.array([math.sin(st[i, 6]), math.cos(st[i, 6])])
                self.plan_orbit(s, p.copy(), fc)
            ang = s['ang0'] + s['speed'] * u
            r = s['radius'] - 0.25 * u
            eye = np.array([p[0] + math.cos(ang) * r, s['height'] + 0.12 * u, p[2] + math.sin(ang) * r])
            anchor = p + np.array([0, 3.6, 0])
            if not self.is_clear(eye, anchor):
                for lift in (3.5, 7.0, 11.0):
                    e2 = eye + np.array([0, lift, 0])
                    if self.is_clear(e2, anchor):
                        eye = e2
                        break
                else:
                    eye = self.fit(anchor, eye, 0.5)
            if s.get('victory'):
                f = anchor - eye
                right = np.array([-f[2], 0.0, f[0]]) / max(math.hypot(f[0], f[2]), 1e-3)
                off = 0.37 * math.hypot(f[0], f[2]) * smooth(0.0, 2.2, u)       # slide the mech to the left third for the end card
                return eye, anchor + right * off + np.array([0, -0.2, 0]), s.get('fov', 44), 4.0
            return eye, anchor + np.array([0, -0.6, 0]), s.get('fov', 44), 99.0
        if k == 'bolt':
            m = self.m
            j = s['pid']
            te = min(ts, m.p_t1[j])
            head = m.p_p0[j] + m.p_vel[j] * (te - m.p_t0[j])
            d = m.p_dir[j]
            side = np.array([d[2], 0, -d[0]])
            f = smooth(0.0, 1.0, (ts - m.p_t0[j]) / max(m.p_t1[j] - m.p_t0[j], 1e-3))
            def bolt_eye(ff, sg, upo):
                hd_ = m.p_p0[j] + m.p_vel[j] * (m.p_t1[j] - m.p_t0[j]) * ff
                e_ = hd_ - d * lerp(9.5, 7.0, ff) + side * sg * lerp(2.2, 1.5, ff) + np.array([0, lerp(1.3, 1.7, ff) + upo, 0])
                e_[1] = max(e_[1], 1.0)
                return e_, hd_
            if '_bs' not in s:
                best, bsc = (1.0, 0.0), 1e9
                for upo in (0.0, 1.8, 3.6, 5.5):
                    for sg in (1.0, -1.0):
                        bad = 0.0
                        for ff in np.linspace(0.0, 1.0, 25):
                            e_, hd_ = bolt_eye(ff, sg, upo)
                            bad += 0.0 if self.is_clear(e_, hd_, margin=1.6) else 1.0
                        sc_ = bad + 0.35 * upo
                        if sc_ < bsc:
                            bsc, best = sc_, (sg, upo)
                s['_bs'] = best
            ff = (te - m.p_t0[j]) / max(m.p_t1[j] - m.p_t0[j], 1e-3)
            eye, _ = bolt_eye(ff, *s['_bs'])
            return eye, head + d * 7.0, 56, 99.0
        raise ValueError(k)

    def camera(self, ts, vt, st, dtv):
        s = None
        for i, sh in enumerate(self.shots):
            if sh['t0'] <= ts + 1e-9:
                s = sh
                s['t1'] = self.shots[i + 1]['t0'] if i + 1 < len(self.shots) else self.m.end_sim + 99.0
        cut = s is not self.cur
        eye, tgt, fov, k = self.desired(s, ts, vt, st)
        if cut or k > 50:
            self.eye, self.tgt = np.array(eye, float), np.array(tgt, float)
        else:
            a = 1.0 - math.exp(-dtv * k)
            self.eye += (eye - self.eye) * a
            self.tgt += (tgt - self.tgt) * (1.0 - math.exp(-dtv * k * 1.6))
        self.fov = fov
        self.cur = s
        eo = self.eye.copy()
        if s['kind'] in ('chase', 'front', 'duel', 'orbit'):
            eo = self.unstick(eo)
        to = self.tgt.copy()
        if s['kind'] == 'chase':
            ch = st[s['mech'], :3] + np.array([0, 3.2, 0])
            a1 = math.atan2(ch[0] - eo[0], ch[2] - eo[2])
            a2 = math.atan2(to[0] - eo[0], to[2] - eo[2])
            da = abs((a1 - a2 + math.pi) % (2 * math.pi) - math.pi)
            lim = math.radians(21.0)
            if da > lim:
                to = to + (ch - to) * (1.0 - lim / da)
        return eo, to, fov, s, cut


# ====================================================================== HUD drawing
def draw_hud(hd, C):
    st, ts, vt, m, warp = C['st'], C['ts'], C['vt'], C['match'], C['warp']
    shot = C['shot']
    A = C['hud_a']
    WHITE = (0.94, 0.95, 0.96)
    GREY = (0.62, 0.66, 0.70)
    BG = (0.02, 0.03, 0.045)
    combat_t = max(0.0, min(ts, m.end_sim) - T0)

    def tcol(i, a=1.0):
        c = SC.TEAM[TEAMS[i]]['ui']
        return (c[0], c[1], c[2], a)

    hd.alpha = A
    if A > 0.01:
        # ---------------- top bar
        hd.rect(880, 22, 160, 64, BG + (0.78,))
        mm, ss = int(combat_t // 60), combat_t % 60
        hd.text('%d:%04.1f' % (mm, ss), 960, 22, 44, WHITE + (1,), 'b', 'c', mono=True)
        hd.text('2V2 ELIMINATION', 960, 66, 15, GREY + (1,), 's', 'c', spacing=1.5)
        for team in (0, 1):
            ids = [i for i in range(4) if TEAMS[i] == team]
            sg = -1 if team == 0 else 1
            tc = SC.TEAM[team]['ui']
            alive_n = sum(1 for i in ids if st[i, 9] > 0)
            xname = 960 + sg * 100
            hd.text(G.TEAM_NAMES[team], xname, 24, 26, tc + (1,), 'b', 'r' if team == 0 else 'l', spacing=3)
            for k_ in range(2):
                px = 960 + sg * (104 + k_ * 18) - (12 if team == 0 else 0)
                hd.rect(px, 60, 12, 12, (tc + (1,)) if k_ < alive_n else (0.25, 0.25, 0.27, 0.9), skew=0.3)
            for j, i in enumerate(ids):
                cw = 300
                x0 = 960 + sg * (210 + j * (cw + 14)) - (cw if team == 0 else 0)
                y0 = 24
                alive = st[i, 9] > 0
                hd.rect(x0, y0, cw, 62, BG + (0.72,), skew=0.18 * (-sg))
                hd.rect(x0 + (cw - 5 if team == 0 else 0) + 6 * (-sg) * 0, y0, 5, 62, tc + (1.0 if alive else 0.3,), skew=0.18 * (-sg))
                nx = x0 + 22
                hd.text(NAMES[i], nx, y0 + 1, 27, (WHITE if alive else GREY) + (1,), 'b', spacing=1.5)
                wn = hd.measure(NAMES[i], 27, 'b', 1.5)
                if alive and int(st[i, 12]) & G.F_LAST:
                    hd.text('OVERDRIVE', nx + wn + 10, y0 + 10, 15, tc + (0.6 + 0.4 * math.sin(vt * 9.0),), 'b', spacing=1.5)
                else:
                    hd.text(CLS[i].upper(), nx + wn + 10, y0 + 10, 15, GREY + (1,), 's', spacing=1)
                if not alive:
                    hd.text('DESTROYED', x0 + cw - 20, y0 + 7, 19, (0.95, 0.25, 0.2, 1), 'b', 'r', spacing=1.5)
                    hd.rect(nx, y0 + 40, 250, 9, (0.2, 0.2, 0.22, 0.9), skew=0.3)
                    continue
                mh, ms = G.CLASSES[CLS[i]]['hp'], G.CLASSES[CLS[i]]['shield']
                hp, sh, heat = st[i, 9] / mh, st[i, 10] / ms, st[i, 11] / 100.0
                lag = C['hp_lag'][i] / mh
                bw = 250
                hd.text('%d' % round(st[i, 9]), x0 + cw - 20, y0 + 5, 21, WHITE + (1,), 'b', 'r', mono=True)
                hd.rect(nx, y0 + 33, bw, 4, (0.15, 0.2, 0.25, 0.9), skew=0.3)
                hd.rect(nx, y0 + 33, bw * sh, 4, (0.75, 0.93, 1.0, 1), skew=0.3)
                hd.rect(nx, y0 + 40, bw, 10, (0.16, 0.16, 0.18, 0.9), skew=0.3)
                hd.rect(nx, y0 + 40, bw * lag, 10, (1, 1, 1, 0.85), skew=0.3)
                hc = tc if hp > 0.3 else (1.0, 0.25, 0.15)
                hd.rect(nx, y0 + 40, bw * hp, 10, hc + (1,), skew=0.3)
                oh = int(st[i, 12]) & G.F_OVERHEAT
                hcol = (1.0, 0.85 - 0.6 * heat, 0.15) if not oh else (1.0, 0.15, 0.1)
                hd.rect(nx, y0 + 53, bw, 4, (0.16, 0.16, 0.18, 0.9), skew=0.3)
                hd.rect(nx, y0 + 53, bw * heat, 4, hcol + (1 if (not oh or int(vt * 8) % 2 == 0) else 0.35,), skew=0.3)
        # ---------------- kill feed
        y = 104
        for d in m.deaths:
            age = vt - warp.to_video(d['t'])
            if age < 0 or age > 7.0:
                continue
            a = smooth(0, 0.25, age) * (1 - smooth(6.2, 7.0, age))
            x = 1900 - 420 + (1 - smooth(0, 0.25, age)) * 80
            hd.rect(x, y, 420, 38, BG + (0.8 * a,), skew=-0.18)
            kn = NAMES[d['killer']] if d['killer'] >= 0 else '---'
            wk = hd.text(kn, x + 20, y + 4, 24, tcol(d['killer'], a) if d['killer'] >= 0 else GREY + (a,), 'b', spacing=1)
            hd.text(WEAPON_LABEL.get(d['weapon'], '') + '  >', x + 34 + wk, y + 10, 15, GREY + (a,), 's', spacing=1)
            hd.text(NAMES[d['victim']], x + 400, y + 4, 24, tcol(d['victim'], a), 'b', 'r', spacing=1)
            y += 44
        # ---------------- world markers
        vp, cam = C['vp'], C['cam']
        focus = shot.get('mech') if shot['kind'] in ('chase',) else None
        for i in range(4):
            if st[i, 9] <= 0 or int(st[i, 12]) & G.F_DEPLOY:
                continue
            if i == focus:
                continue
            p = np.array([st[i, 0], st[i, 1] + 6.6 * SCALE[i], st[i, 2], 1.0])
            q = vp @ p
            if q[3] <= 0.5:
                continue
            sx, sy = (q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
            if not (-50 < sx < W + 50 and 95 < sy < H - 40):
                continue
            dist = float(np.linalg.norm(p[:3] - cam))
            vis = bool(m.world.los(np.array([cam]), np.array([[st[i, 0], st[i, 1] + 3.6, st[i, 2]]]))[0])
            a = (0.95 if vis else 0.5)
            tc = SC.TEAM[TEAMS[i]]['ui']
            hd.text(NAMES[i], sx, sy - 34, 18, tc + (a,), 'b', 'c', spacing=1.5, shadow=0.7)
            mh, ms = G.CLASSES[CLS[i]]['hp'], G.CLASSES[CLS[i]]['shield']
            hd.rect(sx - 37, sy - 13, 74, 7, (0, 0, 0, 0.6 * a))
            hd.rect(sx - 36, sy - 12, 72 * st[i, 9] / mh, 5, tc + (a,))
            hd.rect(sx - 36, sy - 16, 72 * st[i, 10] / ms, 2, (0.8, 0.95, 1.0, a))
            hd.rect(sx - 5, sy - 3, 10, 6, tc + (a,), skew=0.0, vgrad=0.0)
            hd.text('%dm' % round(dist), sx + 44, sy - 17, 13, GREY + (a,), 's', shadow=0.7)
        # ---------------- focus mech cockpit panel
        if focus is not None and st[focus, 9] > 0:
            i = focus
            tc = SC.TEAM[TEAMS[i]]['ui']
            fa = C['focus_a']
            hd.alpha = A * fa
            mh, ms = G.CLASSES[CLS[i]]['hp'], G.CLASSES[CLS[i]]['shield']
            x0, y0 = 70, 912
            hd.rect(x0 - 16, y0 - 12, 520, 132, BG + (0.62,), skew=0.12)
            hd.rect(x0 - 16, y0 - 12, 6, 132, tc + (1,), skew=0.12)
            hd.text(NAMES[i], x0 + 12, y0 - 12, 46, WHITE + (1,), 'b', spacing=2)
            wn = hd.measure(NAMES[i], 46, 'b', 2)
            hd.text(CLS[i].upper() + '  ·  ' + G.TEAM_NAMES[TEAMS[i]], x0 + 24 + wn, y0 + 8, 18, tc + (1,), 's', spacing=1.5)
            hd.text('HULL', x0 + 4, y0 + 46, 16, GREY + (1,), 's', spacing=1.5)
            hd.rect(x0 + 70, y0 + 48, 340, 16, (0.16, 0.16, 0.18, 0.9), skew=0.3)
            hd.rect(x0 + 70, y0 + 48, 340 * C['hp_lag'][i] / mh, 16, (1, 1, 1, 0.85), skew=0.3)
            hpf = st[i, 9] / mh
            hd.rect(x0 + 70, y0 + 48, 340 * hpf, 16, (tc if hpf > 0.3 else (1.0, 0.25, 0.15)) + (1,), skew=0.3)
            hd.text('%d' % round(st[i, 9]), x0 + 480, y0 + 40, 26, WHITE + (1,), 'b', 'r', mono=True)
            hd.text('SHIELD', x0 - 2, y0 + 74, 16, GREY + (1,), 's', spacing=1.5)
            hd.rect(x0 + 70, y0 + 78, 340, 9, (0.15, 0.2, 0.25, 0.9), skew=0.3)
            hd.rect(x0 + 70, y0 + 78, 340 * st[i, 10] / ms, 9, (0.75, 0.93, 1.0, 1), skew=0.3)
            hd.text('%d' % round(st[i, 10]), x0 + 480, y0 + 68, 22, (0.75, 0.93, 1.0, 1), 'b', 'r', mono=True)
            if st[i, 10] <= 0:
                hd.text('SHIELD DOWN', x0 + 240, y0 + 92, 15, (1.0, 0.3, 0.2, 0.6 + 0.4 * math.sin(vt * 10)), 'b', 'c', spacing=2)
            # weapons
            wx, wy = 700, 960
            hd.rect(wx, wy, 250, 64, BG + (0.62,), skew=0.12)
            hd.text('AUTOCANNON', wx + 20, wy + 4, 17, GREY + (1,), 's', spacing=1.5)
            rel = int(st[i, 12]) & G.F_RELOAD
            if rel:
                hd.text('RELOADING', wx + 20, wy + 24, 28, (1.0, 0.75, 0.2, 0.6 + 0.4 * math.sin(vt * 12)), 'b', spacing=1.5)
            else:
                hd.text('%02d' % int(st[i, 14]), wx + 20, wy + 22, 34, WHITE + (1,), 'b', mono=True)
                hd.text('/ %d' % G.CANNON['mag'], wx + 66, wy + 32, 20, GREY + (1,), 's')
                for k_ in range(G.CANNON['mag']):
                    hd.rect(wx + 112 + k_ * 4.4, wy + 34, 3, 16, (tc + (1,)) if k_ < int(st[i, 14]) else (0.25, 0.25, 0.27, 0.8))
            hd.rect(wx + 270, wy, 250, 64, BG + (0.62,), skew=0.12)
            hd.text('PLASMA LANCE', wx + 290, wy + 4, 17, GREY + (1,), 's', spacing=1.5)
            ch = st[i, 13]
            if ch > 0.01:
                hd.text('CHARGING', wx + 290, wy + 22, 26, tc + (1,), 'b', spacing=1.5)
                hd.rect(wx + 290, wy + 52, 200, 6, (0.2, 0.2, 0.22, 0.9))
                hd.rect(wx + 290, wy + 52, 200 * ch, 6, (1, 1, 1, 1))
            else:
                hot = st[i, 11] > 64
                hd.text('READY' if not hot else 'HEAT LIMIT', wx + 290, wy + 22, 28, (WHITE if not hot else (1.0, 0.5, 0.2)) + (1,), 'b', spacing=1.5)
            # heat ring
            cx, cy = 1320, 990
            heat = st[i, 11] / 100.0
            oh = int(st[i, 12]) & G.F_OVERHEAT
            hd.ring(cx, cy, 44, 8, (0.16, 0.16, 0.18, 0.85))
            hcol = (1.0, 0.85 - 0.6 * heat, 0.15) if not oh else (1.0, 0.15, 0.1)
            hd.ring(cx, cy, 44, 8, hcol + (1,), frac=max(0.001, heat))
            hd.text('%d' % round(st[i, 11]), cx, cy - 22, 30, WHITE + (1,), 'b', 'c', mono=True)
            hd.text('HEAT', cx, cy + 8, 13, GREY + (1,), 's', 'c', spacing=1.5)
            if oh:
                hd.text('OVERHEAT', cx, cy - 78, 22, (1.0, 0.2, 0.12, 0.5 + 0.5 * (int(vt * 8) % 2)), 'b', 'c', spacing=2)
            if int(st[i, 12]) & G.F_LAST:
                hd.text('OVERDRIVE', x0 + 480, y0 - 4, 22, tc + (0.65 + 0.35 * math.sin(vt * 9.0),), 'b', 'r', spacing=3)
            # crosshair + target lock
            ay, ap = st[i, 7], st[i, 8]
            ti = int(st[i, 21])
            eyep = np.array([st[i, 0], st[i, 1] + 4.7 * SCALE[i], st[i, 2]])
            rng_ = 30.0
            if ti >= 0 and st[ti, 9] > 0:
                rng_ = float(np.linalg.norm(st[ti, :3] - st[i, :3]))
            aim = eyep + np.array([math.sin(ay) * math.cos(ap), math.sin(ap), math.cos(ay) * math.cos(ap)]) * rng_
            q = vp @ np.append(aim, 1.0)
            if q[3] > 0.5:
                sx, sy = (q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                rc = C['recoil'][i]
                r = 15 + 9 * rc
                hd.ring(sx, sy, r, 2.0, (1, 1, 1, 0.9))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    hd.rect(sx + dx * (r + 5) - (5 if dx else 1), sy + dy * (r + 5) - (5 if dy else 1), 10 if dx else 2, 10 if dy else 2, (1, 1, 1, 0.9))
                hd.rect(sx - 1.5, sy - 1.5, 3, 3, tc + (1,))
            if ti >= 0 and st[ti, 9] > 0:
                p = np.array([st[ti, 0], st[ti, 1] + 3.2 * SCALE[ti], st[ti, 2], 1.0])
                q = vp @ p
                if q[3] > 0.5:
                    sx, sy = (q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                    hs = max(26.0, 3.6 * SCALE[ti] / q[3] * (H * 0.5) / math.tan(math.radians(C['fov']) * 0.5))
                    col = (1.0, 0.32, 0.2, 0.9)
                    L = max(8.0, hs * 0.35)
                    for cx_, cy_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        bx, by = sx + cx_ * hs, sy + cy_ * hs
                        hd.rect(min(bx, bx - cx_ * L), by - 1.5, L, 3, col)
                        hd.rect(bx - 1.5, min(by, by - cy_ * L), 3, L, col)
                    hd.text('LOCK  %dm' % round(rng_), sx, sy + hs + 6, 15, col, 'b', 'c', spacing=1.5, shadow=0.7)
            hd.alpha = A
        # ---------------- damage numbers
        for dn in C['dmg_numbers']:
            age = vt - dn['vt']
            if age > 0.8:
                continue
            p = np.append(dn['pos'], 1.0)
            q = vp @ p
            if q[3] <= 0.5:
                continue
            sx, sy = (q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
            a = 1 - smooth(0.45, 0.8, age)
            big = dn['amt'] > 30
            col = (0.75, 0.93, 1.0) if dn['shield'] else ((1.0, 0.85, 0.3) if not big else (1.0, 0.45, 0.15))
            hd.text('%d' % round(dn['amt']), sx + dn['ox'], sy - 30 - age * 60, 34 if big else 22, col + (a,), 'b', 'c', shadow=0.8)
    # ---------------- banners (independent of gameplay HUD alpha)
    hd.alpha = C.get('fade', 1.0)
    for b in C['banners']:
        u = vt - b['vt']
        if u < 0 or u > b['dur']:
            continue
        a = smooth(0, 0.18, u) * (1 - smooth(b['dur'] - 0.35, b['dur'], u))
        sc = 1.0 + 0.35 * (1 - smooth(0, 0.22, u))
        y = b.get('y', 300)
        size = int(b.get('size', 84))
        col = b.get('col', WHITE)
        tw = hd.measure(b['title'], size, 'b', b.get('spacing', 10))
        bx = b.get('x', 960)
        if b.get('band', True):
            bw = max(tw + 260, 760)
            hd.rect(bx - bw / 2, y + 6, bw / 2, size * 0.92 + (34 if b.get('sub') else 0), (0, 0, 0, 0.55 * a), grad=-1.0)
            hd.rect(bx, y + 6, bw / 2, size * 0.92 + (34 if b.get('sub') else 0), (0, 0, 0, 0.55 * a), grad=1.0)
            hd.rect(bx - bw / 2, y + 4, bw / 2, 2, col + (0.9 * a,), grad=-1.0)
            hd.rect(bx, y + 4, bw / 2, 2, col + (0.9 * a,), grad=1.0)
        hd.text(b['title'], bx, y - size * (sc - 1.0) * 0.5, size, col + (a,), 'b', 'c', spacing=b.get('spacing', 10), shadow=0.6, scale=sc)
        if b.get('sub'):
            hd.text(b['sub'], bx, y + size * 0.98, b.get('subsize', 26), b.get('subcol', GREY) + (a,), 's', 'c', spacing=4, shadow=0.6)
    for lt in C['lower_thirds']:
        u = vt - lt['vt']
        if u < 0 or u > lt['dur']:
            continue
        a = smooth(0, 0.25, u) * (1 - smooth(lt['dur'] - 0.3, lt['dur'], u))
        x = lt['x'] + (1 - smooth(0, 0.3, u)) * (-60 if lt['align'] == 'l' else 60)
        col = lt['col']
        wbar = 460
        xb = x if lt['align'] == 'l' else x - wbar
        hd.rect(xb, lt['y'], wbar, 92, (0, 0, 0, 0.5 * a), grad=(1.0 if lt['align'] == 'l' else -1.0))
        hd.rect(xb if lt['align'] == 'l' else x - 6, lt['y'], 6, 92, col + (a,))
        tx = x + 22 if lt['align'] == 'l' else x - 22
        hd.text(lt['title'], tx, lt['y'] - 4, 56, col + (a,), 'b', lt['align'], spacing=6, shadow=0.6)
        hd.text(lt['sub'], tx, lt['y'] + 56, 24, WHITE + (a,), 's', lt['align'], spacing=3, shadow=0.6)
    # ---------------- end card stats
    ec = C.get('endcard')
    if ec is not None and vt > ec['vt']:
        u = vt - ec['vt']
        a = smooth(0, 0.5, u)
        y = 520
        X0 = 330
        hd.rect(X0 + 440, y, 520, 190, (0, 0, 0, 0.6 * a), grad=-1.0)
        hd.rect(X0 + 960, y, 520, 190, (0, 0, 0, 0.6 * a), grad=1.0)
        cols = [('MECH', X0 + 560, 'l'), ('DAMAGE', X0 + 1050, 'r'), ('KILLS', X0 + 1200, 'r'), ('STATUS', X0 + 1400, 'r')]
        for name, x, al in cols:
            hd.text(name, x, y + 8, 19, GREY + (a,), 's', al, spacing=2)
        for r_, i in enumerate(ec['order']):
            yy = y + 38 + r_ * 36
            ar = a * smooth(0.15 + 0.12 * r_, 0.5 + 0.12 * r_, u)
            tc = SC.TEAM[TEAMS[i]]['ui']
            hd.rect(X0 + 538, yy + 6, 7, 24, tc + (ar,))
            hd.text(NAMES[i], X0 + 560, yy, 32, WHITE + (ar,), 'b', spacing=1.5)
            hd.text(CLS[i].upper(), X0 + 700, yy + 10, 17, GREY + (ar,), 's', spacing=1)
            hd.text('%d' % round(ec['dmg'][i]), X0 + 1050, yy, 32, WHITE + (ar,), 'b', 'r', mono=True)
            hd.text('%d' % ec['kills'][i], X0 + 1200, yy, 32, WHITE + (ar,), 'b', 'r', mono=True)
            alive = ec['alive'][i]
            hd.text('LAST STANDING' if alive else 'DESTROYED', X0 + 1400, yy + 4, 24, (tc if alive else (0.9, 0.3, 0.25)) + (ar,), 'b', 'r', spacing=1.5)


# ====================================================================== main render loop
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'video.mp4'))
    ap.add_argument('--seed', type=int, default=SEED)
    ap.add_argument('--frames', default=None, help='a:b:step (video frames) -> PNG stills instead of video')
    ap.add_argument('--png', default=os.path.join(ROOT, 'tmp', 'stills'))
    ap.add_argument('--ffmpeg', default=os.environ.get('FFMPEG', 'ffmpeg'))
    ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--audio-json', default=os.path.join(ROOT, 'build', 'audio_events.json'))
    args = ap.parse_args()

    t_wall = time.time()
    match = Match(args.seed)
    D = match.deaths
    print('match digest', match.digest, 'deaths', [(round(d['t'] - T0, 2), NAMES[d['victim']], d['weapon']) for d in D], flush=True)
    K = [d['t'] for d in D]
    windows = []
    te = [e for e in match.events if e['type'] == 'tank_explode']
    for e in te[:1]:
        windows.append((e['t'] - 0.03, e['t'] + 0.26, 0.35, 0.03, 0.12))
    windows.append((K[0] - 0.12, K[0] + 0.52, 0.2, 0.08, 0.2))
    windows.append((K[1] - 0.08, K[1] + 0.34, 0.28, 0.06, 0.15))
    if match.final_charged is not None:
        windows.append((match.final_charged['t'] - 0.42, K[2] + 0.45, 0.15, 0.2, 0.25))
    else:
        windows.append((K[2] - 0.15, K[2] + 0.5, 0.2, 0.1, 0.25))
    POST = 6.9
    end_sim = K[2] + POST
    warp = Warp(windows, end_sim + 1.0)
    total_v = warp.to_video(end_sim)
    NFR = int(round(total_v * FPS))
    print('video length %.2fs (%d frames)' % (NFR / FPS, NFR), flush=True)
    director = Director(match, warp)
    hero = director.hero

    # banners / titles (video time)
    V = warp.to_video
    banners = [
        dict(vt=0.7, dur=3.3, title='IRONFALL ARENA', sub='2V2 ELIMINATION  ·  FOUNDRY SECTOR 7', size=104, spacing=16, y=392, band=False, subsize=28, subcol=(0.85, 0.87, 0.9)),
        dict(vt=V(T0 - 3.0), dur=0.85, title='3', size=150, y=250, band=False, spacing=0),
        dict(vt=V(T0 - 2.0), dur=0.85, title='2', size=150, y=250, band=False, spacing=0),
        dict(vt=V(T0 - 1.0), dur=0.85, title='1', size=150, y=250, band=False, spacing=0),
        dict(vt=V(T0), dur=1.5, title='ENGAGE', size=120, y=250, spacing=22, col=(1.0, 0.86, 0.6)),
        dict(vt=V(K[0]) + 0.55, dur=2.3, title='MECH DOWN', sub='%s DESTROYED BY %s' % (NAMES[D[0]['victim']], NAMES[D[0]['killer']]), size=76, y=206,
             col=(1.0, 0.36, 0.25)),
        dict(vt=V(K[0]) + 3.05, dur=3.0, title='1 V 2', sub='%s  ·  OVERDRIVE ENGAGED' % NAMES[hero], size=110, y=196, spacing=18, col=SC.TEAM[0]['ui'],
             subcol=(0.95, 0.95, 0.95)),
        dict(vt=V(K[1]) + 0.5, dur=2.6, title='ENEMY DOWN', sub='%s DESTROYED  ·  1 V 1' % NAMES[D[1]['victim']], size=76, y=206, col=SC.TEAM[0]['ui']),
        dict(vt=V(K[2] + 0.95), dur=NFR / FPS - V(K[2] + 0.95) - 0.3, title='VICTORY', sub='TEAM EMBER  ·  %s LAST MECH STANDING' % NAMES[hero], size=150, y=215,
             spacing=30, col=SC.TEAM[0]['ui'], subcol=(0.95, 0.95, 0.95), subsize=30, x=1290),
    ]
    if match.final_charged is not None:
        banners.append(dict(vt=V(match.final_charge_start + 0.25), dur=1.6, title='DECISIVE STRIKE', size=58, y=830, spacing=14, col=(1.0, 0.9, 0.7), band=True))
    lower = [
        dict(vt=2.65, dur=1.35, x=110, y=800, align='l', title='TEAM EMBER', sub='KITE  ·  STRIKER      ANVIL  ·  BULWARK', col=SC.TEAM[0]['ui']),
        dict(vt=4.12, dur=0.9, x=110, y=800, align='l', title='TEAM TIDE', sub='HERON  ·  STRIKER      MORAY  ·  BULWARK', col=SC.TEAM[1]['ui']),
    ]
    endcard = dict(vt=V(K[2] + 2.0), order=[1, 0, 3, 2] if hero == 1 else [0, 1, 2, 3], dmg=[mm.dmg_dealt for mm in match.g.mechs],
                   kills=[mm.kills for mm in match.g.mechs], alive=[mm.alive for mm in match.g.mechs])

    # ---- frame selection
    stills = None
    if args.frames:
        a, b, s = (int(x) for x in args.frames.split(':'))
        stills = set(range(a, min(b, NFR), s))
        os.makedirs(args.png, exist_ok=True)
        from PIL import Image
    R = gfx.Renderer(W, H, args.ss)
    static, slights = SC.build_arena(match.world)
    R.set_static(static)
    hud = HUD(R.ctx, W, H, os.path.join(ROOT, 'assets', 'fonts'))
    fx = FX()
    teamcol = [SC.TEAM[0]['emi'], SC.TEAM[1]['emi']]
    proc = None
    if stills is None:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        cmd = [args.ffmpeg, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,'
                      'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-threads', '8', '-movflags', '+faststart', args.out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    ev_i = 0
    events = match.events
    prev_ts = 0.0
    hp_lag = [G.CLASSES[c]['hp'] for c in CLS]
    dmg_numbers = []
    dmg_acc = {}
    cam_log = []
    hud_a = 0.0
    focus_a = 0.0
    focus_prev = None
    bars = 0.115
    rng = np.random.default_rng(99)
    times = []
    redo = 0
    for n in range(NFR):
        tf0 = time.time()
        vt = n / FPS
        ts = warp.to_sim(vt)
        dts = ts - prev_ts
        prev_ts = ts
        speed = warp.speed(ts)
        st = match.state(ts)
        # camera first (fx shake needs camera position)
        eye, tgt, fov, shot, cut = director.camera(ts, vt, st, 1.0 / FPS)
        fx.cam = eye
        # mech rigs
        I = SC.Inst()
        anchors = []
        recoil = []
        for i in range(4):
            tfc = fx.last_fire.get((i, 'cannon'), -9)
            tfl = max(fx.last_fire.get((i, 'lance'), -9), fx.last_fire.get((i, 'charged'), -9) + 0.0)
            tch = fx.last_fire.get((i, 'charged'), -9)
            rc = math.exp(-(ts - tfc) * 22.0)
            rl = 0.45 * math.exp(-(ts - tfl) * 9.0) + 1.0 * math.exp(-(ts - tch) * 4.0)
            recoil.append(max(rc, rl))
            dt_dead = (ts - fx.dead_t[i]) if i in fx.dead_t else None
            fl = 0.4 * math.exp(-(ts - fx.hull_flash.get(i, -9)) * 30.0)
            vic = smooth(1.2, 2.4, ts - match.end_sim) if (match.g.winner == TEAMS[i] and st[i, 9] > 0) else 0.0
            anchors.append(SC.mech_rig(I, i, st[i], dict(recoil_c=rc, recoil_l=rl, flash=fl, dead_t=dt_dead, t=ts, victory=vic)))
        # events
        while ev_i < len(events) and events[ev_i]['t'] <= ts:
            e = events[ev_i]
            ev_i += 1
            fx.on_event(e, anchors, st)
            if e['type'] in ('hit_hull', 'hit_shield') and e.get('amt', 0) > 0.5:
                key = (e['victim'], e['type'] == 'hit_shield')
                acc = dmg_acc.get(key)
                if acc is None or vt - acc['vt'] > 0.28:
                    acc = dict(vt=vt, amt=0.0, pos=np.array(e['pos']) + np.array([0, 1.2, 0]), shield=key[1], ox=float(rng.uniform(-40, 40)))
                    dmg_acc[key] = acc
                    dmg_numbers.append(acc)
                acc['amt'] += e['amt']
        fx.step(dts, ts, st, anchors, 1.0 / FPS)
        dmg_numbers = [d for d in dmg_numbers if vt - d['vt'] < 0.9]
        for i in range(4):
            hp_lag[i] = max(st[i, 9], hp_lag[i] - 70.0 * (1.0 / FPS)) if hp_lag[i] > st[i, 9] else st[i, 9]
        # hud / bars smoothing
        want_hud = float(shot.get('hud', 1))
        hud_a += (want_hud - hud_a) * min(1.0, 8.0 / FPS)
        focus = shot.get('mech') if shot['kind'] == 'chase' else None
        if focus != focus_prev:
            focus_a = 0.0
            focus_prev = focus
        focus_a = min(1.0, focus_a + 4.0 / FPS)
        want_bars = shot.get('bars', 0.0)
        slow = 1.0 - speed
        want_bars = max(want_bars, 0.07 * smooth(0.2, 0.6, slow))
        bars += (want_bars - bars) * min(1.0, 5.0 / FPS)
        if n % 6 == 0 or cut:
            pass
        # ---------------- scene assembly
        SC.tank_instances(I, match.world, fx.tank_dead, ts)
        fx.debris_instances(I)
        lights = list(slights) + fx.light_list(ts)
        beams = []
        extra_p = []
        # projectiles
        mk = (match.p_t0 <= ts) & (ts < match.p_t1 + 0.09)
        for j in np.nonzero(mk)[0]:
            kind = int(match.p_kind[j])
            L = (8.0, 6.0, 11.0)[kind]
            near_bolt = shot['kind'] == 'bolt' and j == shot.get('pid')
            if near_bolt:
                L = 3.2
            te_ = min(ts, match.p_t1[j])
            travelled = (te_ - match.p_t0[j]) * match.p_speed[j]
            head = match.p_p0[j] + match.p_dir[j] * travelled
            tail_d = max(0.0, (ts - match.p_t0[j]) * match.p_speed[j] - L)
            if tail_d >= travelled:
                continue
            tail = match.p_p0[j] + match.p_dir[j] * tail_d
            if kind == 0:
                beams.append([*tail, *head, 0.035, 0.10, 0, 0, 1.0, 0.76, 0.40, 10.0])
            else:
                col = SC.TEAM[int(match.p_team[j])]['emi']
                wc = [0.6 * c + 0.4 for c in col]
                if kind == 1:
                    beams.append([*tail, *head, 0.12, 0.30, 0, 0, col[0], col[1], col[2], 16.0])
                    beams.append([*tail, *head, 0.04, 0.11, 0, 0, wc[0], wc[1], wc[2], 22.0])
                    if ts < match.p_t1[j]:
                        lights.append((head, 10.0, tuple(c * 16.0 for c in col)))
                        extra_p.append([*head, 1.2, col[0], col[1], col[2], 3.0, K_GLOW, 0.3, 0.0, 0.0, 0, 0, 0, 0])
                else:
                    bw_ = 0.6 if near_bolt else 1.0
                    beams.append([*tail, *head, 0.3 * bw_, 0.75 * bw_, 0, 0, col[0], col[1], col[2], 15.0 * bw_])
                    beams.append([*tail, *head, 0.1 * bw_, 0.3 * bw_, 0, 0, wc[0], wc[1], wc[2], 24.0 * bw_])
                    if ts < match.p_t1[j]:
                        lights.append((head, 20.0, tuple(c * 30.0 for c in col)))
                        extra_p.append([*head, 2.0, col[0], col[1], col[2], 2.6, K_GLOW, 0.3, 0.0, 0.0, 0, 0, 0, 0])
                        kq = fx.poisson(('bolt', int(j)), 400.0, dts)
                        if kq:
                            fx.emit(kq, head - match.p_dir[j] * rng.uniform(0, 2.0, (kq, 1)), fx.rand_dir(kq) * 3.0, 0.25, 0.06, 0.02, wc, col, 8.0, 2, drag=1.0, stretch=0.06)
        # thrusters, charge glow, overdrive aura
        shields = []
        for i in range(4):
            fl = int(st[i, 12])
            if not fl & G.F_ALIVE:
                continue
            thrust = float(st[i, 23])
            col = SC.TEAM[TEAMS[i]]['emi']
            if thrust > 0.05:
                for (p, d) in anchors[i]['nozzles']:
                    ln = (3.0 + 0.7 * math.sin(ts * 71.0 + i)) * thrust * SCALE[i] * (1.5 if fl & G.F_DEPLOY else 1.0)
                    beams.append([*p, *(p + d * ln), 0.36, 0.10, 1, i * 1.7, 1.0, 0.52, 0.18, 5.0])
                    beams.append([*p, *(p + d * ln * 0.5), 0.17, 0.04, 1, i * 3.1, 0.65, 0.82, 1.0, 6.5])
                    lights.append((p + d * 1.2, 9.0, (11.0 * thrust, 5.5 * thrust, 2.0 * thrust)))
            ch = float(st[i, 13])
            if ch > 0.02 and 'muzzle_l' in anchors[i]:
                lights.append((anchors[i]['muzzle_l'], 6.0 + 8.0 * ch, tuple(c * 13.0 * ch for c in col)))
                extra_p.append([*anchors[i]['muzzle_l'], 0.5 + 1.0 * ch, col[0], col[1], col[2], 1.0 + 1.5 * ch, K_GLOW, 0.5, 0.0, 0.0, 0, 0, 0, 0])
            if fl & G.F_LAST:
                lights.append((anchors[i]['chest'], 8.0, tuple(c * 5.0 for c in col)))
            if not fl & G.F_DEPLOY:
                a_s = 0.0
                hdir, hage = (0.0, 1.0, 0.0), 9.0
                sh_ = fx.shield_hit.get(i)
                if sh_ is not None:
                    hage = ts - sh_[0]
                    hdir = sh_[1]
                    a_s += 0.7 * math.exp(-hage * 5.0)
                sp_ = fx.shield_pulse.get(i)
                if sp_ is not None:
                    a_s += 1.0 * math.exp(-(ts - sp_) * 3.0)
                if a_s > 0.015 or hage < 0.9:
                    shields.append([st[i, 0], st[i, 1] + 2.9 * SCALE[i], st[i, 2], 3.3 * SCALE[i], col[0], col[1], col[2], a_s, hdir[0], hdir[1], hdir[2], hage])
        if shot.get('victory'):
            uu = vt - warp.to_video(shot['t0'])
            pm = st[shot['mech'], :3]
            cdv = eye - pm
            cdv[1] = 0.0
            cdv /= max(np.linalg.norm(cdv), 1e-3)
            kl = smooth(0.3, 2.0, uu)
            lights.append((pm + cdv * 8.0 + np.array([cdv[2], 0, -cdv[0]]) * 4.0 + np.array([0, 7.5, 0]), 22.0, (30.0 * kl, 22.0 * kl, 14.0 * kl)))
        parts = fx.particle_array()
        if extra_p:
            parts = np.concatenate([parts, np.array(extra_p, 'f4')])
        # camera shake + handheld drift
        tr = fx.trauma ** 2
        sh_o = np.array([math.sin(vt * 53.0) + math.sin(vt * 97.3 + 1.0), math.sin(vt * 61.7 + 2.0) + math.sin(vt * 113.0), math.sin(vt * 71.3 + 4.0)]) * 0.28 * tr
        drift = np.array([math.sin(vt * 0.9), math.sin(vt * 1.3 + 1.0), math.sin(vt * 0.7 + 2.0)]) * 0.05
        eye_s = eye + sh_o + drift
        tgt_s = tgt + sh_o * 1.5
        view = gfx.look_at(eye_s, tgt_s)
        proj = gfx.perspective(fov, W / H, R.near, R.far)
        vp = proj @ view
        fade = smooth(0.0, 0.9, vt) * (1.0 - smooth(NFR / FPS - 0.9, NFR / FPS - 0.05, vt))
        post = dict(bars=bars, fade=fade, flash=fx.flash * 0.6, sat=1.06 - 0.22 * smooth(0.3, 0.8, slow), vig=0.55 + 0.25 * slow, ca=0.012 + 0.010 * slow + 0.03 * tr,
                    exposure=0.9)
        cam_log.append((vt, ts, eye_s.copy(), view[0, :3].copy()))
        if stills is not None and n not in stills:
            continue
        sc = dict(view=view, fov=fov, cam=eye_s, dyn=I.arrays(), lights=lights, time=ts, teamcol=teamcol, frame=n, particles=parts,
                  beams=np.array(beams, 'f4') if beams else None, shields=np.array(shields, 'f4') if shields else None, rings=fx.ring_array(ts),
                  scorch=fx.scorch, post=post)

        def draw():
            R.render(sc)
            draw_hud(hud, dict(st=st, ts=ts, vt=vt, match=match, warp=warp, shot=shot, hud_a=hud_a, vp=vp, cam=eye_s, fov=fov, hp_lag=hp_lag,
                               dmg_numbers=dmg_numbers, banners=banners, lower_thirds=lower, endcard=endcard, recoil=recoil, focus_a=focus_a, fade=fade))
            hud.flush(R.f_out)
            return R.read()
        t_r = time.time()
        buf = draw()
        el = time.time() - t_r
        med = float(np.median(times[-200:])) if len(times) > 20 else 0.5
        if (el > max(4.0 * med, 1.5) and n > 5) or n == 0:
            # stall guard (driver hiccups can return a garbage frame): redraw until two reads agree
            for _ in range(5):
                buf2 = draw()
                if buf2 == buf:
                    break
                buf = buf2
                redo += 1
            print('frame %d slow (%.2fs) - re-rendered' % (n, el), flush=True)
        else:
            times.append(el)
        if stills is not None:
            Image.frombytes('RGB', (W, H), buf).save(os.path.join(args.png, 'f%05d.png' % n))
            print('still', n, 'vt %.2f ts %.2f shot %s ci %s eye %s parts %d inst %d %.2fs' % (vt, ts, shot['kind'], shot.get('_ci'), np.round(eye, 1).tolist(), len(parts),
                                                                                         sum(len(v) for v in sc['dyn'].values()), el), flush=True)
        else:
            proc.stdin.write(buf)
            if n % 300 == 0:
                print('frame %d/%d  %.1f fps  parts %d' % (n, NFR, (n + 1) / (time.time() - t_wall), len(parts)), flush=True)
    if proc is not None:
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise SystemExit('ffmpeg failed: %d' % rc)
    print('rendered %d frames in %.1fs, redo %d' % (NFR, time.time() - t_wall, redo), flush=True)

    # ---------------- audio event list
    if stills is None or args.frames:
        write_audio_events(args.audio_json, match, warp, cam_log, NFR / FPS, windows, hero)


def write_audio_events(path, match, warp, cam_log, duration, windows, hero):
    V = warp.to_video
    vts = np.array([c[0] for c in cam_log])
    eyes = np.array([c[2] for c in cam_log])
    rights = np.array([c[3] for c in cam_log])
    out = []

    def add(ts, typ, pos=None, base=1.0, ref=26.0, **kw):
        vt = V(ts)
        if vt >= duration - 0.05:
            return
        gain, pan = base, 0.0
        if pos is not None:
            k = int(np.clip(np.searchsorted(vts, vt), 0, len(vts) - 1))
            d = np.asarray(pos, float) - eyes[k]
            dist = float(np.linalg.norm(d))
            gain = base / (1.0 + (dist / ref) ** 2)
            pan = float(np.clip(np.dot(d, rights[k]) / max(dist, 1.0), -1, 1)) * 0.8
        ev = dict(t=round(vt, 4), type=typ, gain=round(float(min(1.0, gain)), 3), pan=round(pan, 3), rate=round(max(0.2, warp.speed(ts) ** 0.6), 3))
        ev.update(kw)
        out.append(ev)

    nwall = 0
    D = match.deaths
    for e in match.events:
        t, k = e['t'], e['type']
        if k == 'fire':
            w = e['weapon']
            add(t, {'cannon': 'cannon', 'lance': 'lance', 'charged': 'lance_charged'}[w], e['pos'], 1.0 if w != 'cannon' else 0.85, 34.0)
        elif k == 'charge':
            add(t, 'charge', e['pos'], 0.9, 34.0, dur=round(V(t + G.CHARGED['time']) - V(t), 3))
        elif k == 'hit_shield':
            add(t, 'hit_shield', e['pos'], 0.75)
        elif k == 'hit_hull':
            add(t, 'hit_hull', e['pos'], 0.8)
        elif k == 'hit_world':
            nwall += 1
            if nwall % 2 == 0:
                add(t, 'hit_wall', e['pos'], 0.55, 18.0)
        elif k == 'shield_break':
            add(t, 'shield_break', e['pos'], 0.9, 34.0)
        elif k == 'tank_explode':
            add(t, 'explosion_small', e['pos'], 1.0, 45.0)
        elif k == 'death':
            add(t, 'explosion_big', e['pos'], 1.0, 70.0)
            add(t + 0.35, 'ui_kill', None, 0.8)
        elif k == 'footstep':
            add(t, 'footstep', e['pos'], 0.7, 16.0)
        elif k == 'land':
            add(t, 'land', e['pos'], 0.6 + 0.4 * e.get('hard', 0.5), 40.0)
        elif k == 'dash':
            add(t, 'dash', e['pos'], 0.9, 26.0)
        elif k == 'jump':
            add(t, 'jump', e['pos'], 0.9, 26.0)
        elif k == 'overheat':
            add(t, 'overheat', e['pos'], 0.7, 26.0)
        elif k == 'reload':
            add(t, 'reload', e['pos'], 0.6, 18.0)
        elif k == 'last_stand':
            add(t + 0.3, 'ui_alert', None, 0.8)
        elif k == 'match_end':
            add(t + 1.0, 'ui_victory', None, 0.9)
    for i in range(4):   # descent thrusters
        add(0.35, 'thruster', (G.ROSTER[i][4][0], 20.0, G.ROSTER[i][4][1]), 0.8, 60.0, dur=round(G.LAND_T[i] - 0.4, 2))
    for kk in (3.0, 2.0, 1.0):
        add(T0 - kk, 'beep', None, 0.7)
    add(T0, 'engage', None, 0.9)
    for (a, b, s, r1, r2) in windows:
        if s < 0.3:
            add(a, 'slowmo_in', None, 0.8)
            add(b - r2, 'slowmo_out', None, 0.7)
    out.sort(key=lambda e: e['t'])
    slow = []
    for (a, b, s, r1, r2) in windows:
        slow.append([round(V(a), 3), round(V(b), 3), s])
    K = [d['t'] for d in D]
    fc = match.final_charge_start if match.final_charged is not None else K[2] - 1.0
    markers = dict(title=0.0, lands=[round(V(t), 3) for t in G.LAND_T], countdown=[round(V(T0 - 3.0), 3), round(V(T0 - 2.0), 3), round(V(T0 - 1.0), 3)],
                   engage=round(V(T0), 3), first_kill=round(V(K[0]), 3), second_kill=round(V(K[1]), 3), final_charge=round(V(fc), 3),
                   final_kill=round(V(K[2]), 3), victory=round(V(K[2] + 0.95), 3), end=round(duration, 3))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(dict(duration=round(duration, 4), markers=markers, slowmo=slow, events=out), open(path, 'w'))
    print('audio events', len(out), 'markers', markers, flush=True)


if __name__ == '__main__':
    main()
