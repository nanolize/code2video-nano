"""Kinematics + simple physics of the movement.

* Balance: damped torsional oscillator driven by escapement impulses (limit cycle),
  integrated from rest (self-starting), then regulated so one beat = 0.2 s (18,000 vph).
* Pallet fork: follows the impulse pin while it is in the fork slot, rests on the
  banking otherwise.
* Escape wheel: always pressed forward by the mainspring; its angle is the furthest
  collision-free position against the two pallet stones (polygon contact table),
  which yields lock, draw/recoil, impulse and drop.  Every drop -> one "tick".
* All other wheels follow by their tooth ratios.
* Video time -> watch time warp (still, real time, time-lapse, slow motion).
"""
import os
import json
import numpy as np
from layout import *

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(os.path.dirname(HERE), 'build')
NF, NPSI = 161, 1200


def contact_table():
    """free[i, j]: True if wheel progress psi_j is collision free for fork angle phi_i."""
    import shapely
    phis = np.linspace(-BANK, BANK, NF)
    psis = np.arange(NPSI) * (PITCH / NPSI)
    teeth = np.stack([tooth_xy(k) for k in range(N_ESC)])            # (15, 8, 2)
    free = np.ones((NF, NPSI), bool)
    orient = OMEGA0 - psis                                           # wheel turns CW
    allt = rot2(teeth[None], orient[:, None, None])                  # (NPSI, 15, 8, 2)
    cen = allt.mean(2)
    cang = np.degrees(np.arctan2(cen[..., 1], cen[..., 0]))
    for which, A in (('entry', 120.0), ('exit', 60.0)):
        st0 = stone_xy(which)
        stones = shapely.polygons(np.stack([rot2(st0, -p, PIV) for p in phis]))
        shapely.prepare(stones)
        near = np.abs(cang - A) < 30.0                               # (NPSI, 15)
        jj, kk = np.nonzero(near)
        tp = shapely.polygons(allt[jj, kk])
        hit = shapely.intersects(stones[:, None], tp[None, :])       # (NF, n)
        for i in range(NF):
            free[i, jj[hit[i]]] = False
    return phis, psis, free


def simulate(tsim=100.0, dt=2e-4):
    phis, psis, free = contact_table()
    dpsi = PITCH / NPSI
    # distance (cells) forward to next blocked cell, backward to nearest free cell
    nxt = np.zeros((NF, NPSI), np.int32)
    prv = np.zeros((NF, NPSI), np.int32)
    for i in range(NF):
        f = free[i]
        if f.all():
            nxt[i] = 10 ** 6
            continue
        blocked = np.nonzero(~f)[0]
        ext = np.concatenate([blocked, blocked + NPSI])
        idx = np.searchsorted(ext, np.arange(NPSI))
        nxt[i] = ext[idx] - np.arange(NPSI)
        fr = np.nonzero(f)[0]
        if len(fr):
            extf = np.concatenate([fr - NPSI, fr])
            idx = np.searchsorted(extf, np.arange(NPSI), side='right') - 1
            prv[i] = np.arange(NPSI) - extf[idx]
    nxt_l = nxt.tolist()
    prv_l = prv.tolist()

    f0 = 2.5
    w0 = TAU * f0
    Qf = 140.0
    damp = w0 / Qf
    amp_target = rad(262.0)
    span = 2 * THETA_E * 0.85
    T_imp = np.pi * w0 ** 2 * amp_target ** 2 / (2 * Qf * span) * 1.12
    T_unl = 0.35 * T_imp
    p_unl = 0.15

    n = int(tsim / dt)
    th = np.zeros(n)
    ss = np.zeros(n)
    theta, omega = 0.0, 0.0
    dirn = 1
    engaged_prev = True
    s_cells = 0            # wheel progress in table cells (integer)
    max_step = max(1, int(rad(0.45) / dpsi))
    run = 0
    ticks = []
    import math
    kphi = (NF - 1) / (2 * BANK)
    w02 = w0 * w0
    the = THETA_E
    # settle the wheel against the stones before start
    for it in range(-200, n):
        if it >= 0:
            eng = abs(theta) < the
            if eng and not engaged_prev:
                dirn = 1 if omega > 0 else -1
            engaged_prev = eng
            tq = 0.0
            if eng:
                p = (dirn * theta + the) / (2 * the)
                tq = -dirn * T_unl if p < p_unl else dirn * T_imp
            omega += (-w02 * theta - damp * omega + tq) * dt
            theta += omega * dt
        if abs(theta) < the:
            phi = math.atan2(RPIN * math.sin(theta), DF - RPIN * math.cos(theta))
        else:
            phi = BANK if theta > 0 else -BANK
        i = int(round((phi + BANK) * kphi))
        j = s_cells % NPSI
        d = nxt_l[i][j]
        if d > 0:                        # free: run forward until contact (rate limited)
            adv = d - 1
            if adv > max_step:
                adv = max_step
                run += adv
            else:
                if run + adv > int(rad(0.6) / dpsi) and it >= 0:
                    ticks.append(it * dt)
                run = 0
            s_cells += adv
        else:                            # stone pushes the tooth back (draw / recoil)
            s_cells -= prv_l[i][j]
            run = 0
        if it >= 0:
            th[it] = theta
            ss[it] = s_cells * dpsi
    ticks = np.array(ticks)
    ticks = ticks[np.concatenate([[True], np.diff(ticks) > 0.03])]    # one event per drop
    return dict(dt=dt, theta=th, s=ss, ticks=ticks, phis=phis, free=free)


_cache = None


def load():
    """Simulate (cached) and regulate: returns dict with watch-time arrays."""
    global _cache
    if _cache is not None:
        return _cache
    os.makedirs(BUILD, exist_ok=True)
    fn = os.path.join(BUILD, 'sim.npz')
    if os.path.exists(fn) and os.environ.get('CLOCKWORK_RESIM') != '1':
        d = dict(np.load(fn))
    else:
        r = simulate()
        tk = r['ticks']
        per = (tk[-1] - tk[-41]) / 20.0          # two beats per period
        scale = 2 * TICK / per                    # regulate to 0.4 s period
        d = dict(dt=r['dt'] * scale, theta=r['theta'].astype(np.float32),
                 s=r['s'], ticks=tk * scale, scale=scale)
        np.savez(fn, **d)
    dt = float(d['dt'])
    tk = d['ticks']
    # steady cycle: starts just before an even tick near the end
    k_a = len(tk) - 12
    k_a -= k_a % 2
    tau_a = tk[k_a] - 0.07                         # cycle start (between ticks)
    i_a = int(round(tau_a / dt))
    n_c = 2 * TICK / dt                            # samples per period (not an integer: no rounding, or the cycle drifts)
    d['tau_a'] = i_a * dt
    d['i_a'] = i_a
    d['n_c'] = n_c
    d['k_a'] = k_a
    d['lat0'] = tk[k_a]                            # steady tick lattice: lat0 + TICK*m
    _cache = d
    return d


def theta_s(tau):
    """Balance angle and escape-wheel progress (rad) at watch time tau (array ok)."""
    d = load()
    tau = np.asarray(tau, dtype=np.float64)
    dt, i_a, n_c = float(d['dt']), int(d['i_a']), float(d['n_c'])
    x = np.clip(tau, 0, None) / dt
    cyc = np.floor((x - i_a) / n_c)
    cyc = np.where(x >= i_a, cyc, 0.0)
    xr = x - cyc * n_c
    i0 = np.floor(xr).astype(np.int64)
    fr = xr - i0
    i1 = np.minimum(i0 + 1, len(d['theta']) - 1)
    th = d['theta'][i0] * (1 - fr) + d['theta'][i1] * fr
    s = d['s'][i0] * (1 - fr) + d['s'][i1] * fr + cyc * PITCH
    return th, s


# ---- video time -> watch time ---------------------------------------------------
_warp = None


def _rate_profile(t, rmax):
    """Rate d(tau)/dt on [T_REL, T_SLOW]."""
    a0, a1, a2, a3 = T_REL + 2 * BEAT, T_REL + 4.5 * BEAT, T_SLOW - 4 * BEAT, T_SLOW
    r = np.ones_like(t)
    u = np.clip((t - a0) / (a1 - a0), 0, 1)
    u = u * u * (3 - 2 * u)
    r = np.where(t > a0, np.exp(u * np.log(rmax)), r)
    v = np.clip((t - a2) / (a3 - a2), 0, 1)
    v = v * v * (3 - 2 * v)
    r = np.where(t > a2, np.exp((1 - v) * np.log(rmax) + v * np.log(0.25)), r)
    return r


def warp():
    global _warp
    if _warp is not None:
        return _warp
    d = load()
    tt = np.linspace(T_REL, T_SLOW, 28801)

    def total(rmax):
        r = _rate_profile(tt, rmax)
        return np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]) * np.diff(tt))])

    nominal = total(240.0)[-1]
    m = int(round((nominal - d['lat0']) / TICK))
    m += m % 2                                   # even -> same pallet as lattice origin
    target = d['lat0'] + m * TICK + 1e-6
    lo, hi = 150.0, 400.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if total(mid)[-1] < target:
            lo = mid
        else:
            hi = mid
    rmax = 0.5 * (lo + hi)
    cum = total(rmax)
    cum *= target / cum[-1]
    _warp = dict(tt=tt, cum=cum, rmax=rmax, tau_slow=target)
    return _warp


def tau_of_t(t):
    w = warp()
    t = np.asarray(t, dtype=np.float64)
    tau = np.interp(t, w['tt'], w['cum'])
    ts = w['tau_slow']
    tau = np.where(t >= T_SLOW, ts + 0.25 * (t - T_SLOW), tau)
    tau = np.where(t >= T_HALF, ts + 0.25 * (T_HALF - T_SLOW) + 0.5 * (t - T_HALF), tau)
    tau = np.where(t >= T_REAL, ts + 0.25 * (T_HALF - T_SLOW) + 0.5 * (T_REAL - T_HALF) + (t - T_REAL), tau)
    return np.where(t <= T_REL, 0.0, tau)


def rate_of_t(t):
    e = 1e-3
    return (tau_of_t(t + e) - tau_of_t(t - e)) / (2 * e)


def tick_events():
    """All ticks as (video time, index, watch rate) for the audio track."""
    d = load()
    tk = d['ticks']
    tau_end = float(tau_of_t(DUR))
    k_a = int(d['k_a'])
    extra = np.arange(1, int((tau_end - tk[k_a]) / TICK) + 2) * TICK + tk[k_a]
    taus = np.concatenate([tk[:k_a + 1], extra])
    taus = taus[taus < tau_end]
    # invert the warp
    tgrid = np.linspace(T_REL, DUR, 200001)
    tv = np.interp(taus, tau_of_t(tgrid), tgrid)
    return tv, np.arange(len(taus)), rate_of_t(tv)


# ---- winding ---------------------------------------------------------------------
def wind_strokes():
    """(start time, duration, angle) of crown strokes; ratchet turns CW while winding."""
    st = []
    tooth = TAU / N_RATCHET
    for b in (1, 2, 3):                                  # bar 4, beats 2..4
        st.append((3 * BAR + b * BEAT, 0.56, 12 * tooth))
    for b in range(4):                                   # bar 5
        st.append((4 * BAR + b * BEAT, 0.56, 12 * tooth))
    for b in range(8):                                   # bar 6, eighths
        st.append((5 * BAR + b * BEAT / 2, 0.30, 8 * tooth))
    return st


def wind_angle(t):
    """Total ratchet rotation (rad, positive number; applied CW) at video time t."""
    t = np.asarray(t, dtype=np.float64)
    a = np.zeros_like(t)
    for (t0, du, ang) in wind_strokes():
        u = np.clip((t - t0) / du, 0, 1)
        a = a + ang * (u * u * (3 - 2 * u))
    return a


def click_events():
    """Video times at which a ratchet tooth passes the click."""
    tt = np.linspace(9.0, T_REL, 40001)
    a = wind_angle(tt) / (TAU / N_RATCHET)
    k = np.arange(1, int(np.floor(a[-1] + 1e-6)) + 1) - 0.5
    return np.interp(k, a, tt)


# ---- full state --------------------------------------------------------------------
def s_final():
    """Wheel progress when locked right after the tick at T_END_TICK."""
    _, s = theta_s(tau_of_t(T_END_TICK + 0.05))
    return float(s)


def state(t):
    """All moving angles (math convention, CCW +, radians) at video time(s) t."""
    t = np.asarray(t, dtype=np.float64)
    tau = tau_of_t(t)
    th, s = theta_s(tau)
    ds = s - s_final()
    cage = -ds / 10.0                                  # relative to final pose
    third = ds / 10.0 * N_QPIN / N_THIRD
    center = -third * N_TPIN / N_CENTER
    barrel = -center * N_CPIN / N_BARREL
    w = wind_angle(t)
    return dict(tau=tau, theta=th, s=s, ds=ds, phi=np.where(np.abs(th) < THETA_E, fork_angle(th), np.sign(th) * BANK),
                cage=cage, third=third, center=center, barrel=barrel, wind=w)


if __name__ == '__main__':
    import time
    t0 = time.time()
    d = load()
    tk = d['ticks']
    print('sim %.1fs  scale %.5f  ticks %d' % (time.time() - t0, float(d.get('scale', 1)), len(tk)))
    print('first ticks', np.round(tk[:8], 4))
    print('last intervals', np.round(np.diff(tk[-8:]), 5))
    th = d['theta']
    print('amplitude start/end (deg): %.1f  %.1f' % (np.degrees(np.abs(th[:20000]).max()), np.degrees(np.abs(th[-20000:]).max())))
    s = d['s']
    print('wheel progress per tick (deg): %.3f' % np.degrees((s[-1] - s[len(s) // 2]) / (len(tk) / 2.0)))
    print('recoil (deg): %.3f' % np.degrees(-np.diff(s).min() * 1.0), ' max neg cumulative')
    w = warp()
    print('rmax %.3f tau_slow %.4f  tau_end %.3f' % (w['rmax'], w['tau_slow'], float(tau_of_t(DUR))))
    tv, idx, rate = tick_events()
    sel = tv > T_SLOW - 0.01
    print('ticks after T_SLOW (first 6):', np.round(tv[sel][:6], 4))
    g = tv[sel]
    print('max deviation from 16th grid (ms): %.3f' % (1000 * np.abs((g / 0.2) - np.round(g / 0.2)).max() * 0.2))
    print('tick at 64.0:', np.round(g[np.argmin(np.abs(g - 64.0))], 5))
    print('n ticks total', len(tv), ' clicks', len(click_events()))
    st = state(np.array([0.0, 19.2, 28.8, 64.05, 67.2]))
    print('cage deg', np.round(np.degrees(st['cage']), 2), 'center deg', np.round(np.degrees(st['center']), 3))
