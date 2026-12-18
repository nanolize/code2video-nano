"""Shot list / camera choreography.  Each key: (t, target xyz, distance, azimuth, elevation,
fov, aperture radius mm, exposure).  Cage-frame shots ride on the tourbillon cage."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from layout import *
import sim

GAM0 = rad(-52.0)
BX, BY = B

SHOTS = [
    # --- opening: the dial, watch stopped ---
    dict(frame='world', keys=[
        (0.0, (0.5, 11.9, 7.6), 11.0, -58, 24, 26, 0.42, 1.0),
        (4.8, (0.1, 7.4, 7.5), 9.5, -80, 30, 26, 0.42, 1.0)]),
    # --- top view, dive through the dial, arrive at the barrel ---
    dict(frame='world', keys=[
        (4.8, (0.0, 1.0, 7.9), 31.0, -90, 80, 26, 0.55, 1.0),
        (8.0, (0.0, 0.5, 7.9), 23.0, -90, 84, 26, 0.55, 1.0),
        (9.2, (0.8, 1.4, 6.6), 11.0, -96, 80, 26, 0.5, 1.0),
        (10.0, (3.0, 4.0, 2.4), 4.4, -108, 68, 26, 0.3, 1.0),
        (11.6, (3.7, 4.7, 2.5), 8.5, -126, 52, 26, 0.34, 1.0),
        (14.4, (3.9, 4.9, 2.5), 7.6, -142, 47, 26, 0.34, 1.0)]),
    # --- mainspring tightening ---
    dict(frame='world', keys=[
        (14.4, (BX - 0.3, BY - 0.2, 1.95), 19.0, 152, 60, 26, 0.5, 0.9),
        (19.2, (BX + 0.1, BY + 0.1, 1.95), 15.0, 112, 70, 26, 0.5, 0.9)]),
    # --- release: along the going train (time-lapse) ---
    dict(frame='world', keys=[
        (19.2, (1.6, 2.0, 2.2), 14.0, 135, 50, 28, 0.42, 1.0),
        (24.0, (0.9, -2.8, 2.7), 16.0, 95, 55, 28, 0.42, 1.0)]),
    dict(frame='world', keys=[
        (24.0, (1.0, -4.5, 3.2), 20.0, 18, 50, 28, 0.5, 1.0),
        (28.8, (0.0, -7.6, 4.6), 14.0, 62, 42, 28, 0.45, 1.0)]),
    # --- escapement, quarter speed (camera rides on the cage) ---
    dict(frame='cage', keys=[
        (28.8, (0.0, -2.75, 4.6), 6.4, -112, 64, 24, 0.20, 1.0),
        (33.6, (0.0, -2.75, 4.6), 5.5, -138, 62, 24, 0.20, 1.0)]),
    dict(frame='cage', keys=[
        (33.6, (-0.62, -2.42, 4.58), 2.15, 176, 14.0, 38, 0.045, 1.25),
        (38.4, (-0.62, -2.42, 4.58), 1.85, 160, 16.5, 38, 0.045, 1.25)]),
    # --- balance and hairspring, half speed ---
    dict(frame='cage', keys=[
        (38.4, (0.0, 0.0, 5.7), 15.5, -70, 80, 26, 0.42, 1.0),
        (43.2, (0.0, 0.0, 5.7), 12.5, -50, 73, 26, 0.42, 1.0)]),
    dict(frame='cage', keys=[
        (43.2, (-1.15, 0.66, 5.86), 5.2, 150, 64, 26, 0.20, 1.0),
        (48.0, (-0.90, 0.50, 5.86), 6.8, 172, 54, 26, 0.22, 1.0)]),
    # --- tourbillon: real time, pull back and orbit, rise to the dial ---
    dict(frame='world', keys=[
        (48.0, (0.0, -8.0, 5.0), 13.0, -152, 30, 28, 0.42, 1.0),
        (54.4, (0.0, -7.6, 4.6), 19.0, -100, 37, 28, 0.5, 1.0),
        (59.0, (0.0, -5.5, 4.0), 27.0, -66, 52, 28, 0.6, 1.0),
        (60.8, (0.0, -2.5, 4.5), 36.0, -80, 72, 27, 0.6, 1.0),
        (62.4, (0.0, 3.4, 7.4), 46.0, -90, 80, 26, 0.6, 1.0),
        (64.0, (0.0, 5.0, 7.6), 40.0, -90, 76, 26, 0.6, 1.0),
        (67.3, (0.0, 5.2, 7.6), 43.0, -90, 76, 26, 0.6, 1.0)]),
]

_interp = []
for sh in SHOTS:
    k = sh['keys']
    tt = np.array([q[0] for q in k], float)
    vals = np.array([[*q[1], q[2], q[3], q[4], q[5], q[6], q[7]] for q in k], float)
    if len(tt) == 2:
        f = (lambda tt, vals: (lambda t: vals[0] + (vals[1] - vals[0]) * _ease((t - tt[0]) / (tt[1] - tt[0]))))(tt, vals)
    else:
        f = PchipInterpolator(tt, vals, axis=0)
    _interp.append((tt[0], tt[-1], f, sh['frame']))


def _ease(u):
    u = np.clip(u, 0, 1)
    return 0.5 * u + 0.5 * (u * u * (3 - 2 * u))        # gentle ease, never fully stops


def camera(t):
    t = float(min(max(t, 0.0), DUR))
    for (t0, t1, f, frame) in _interp:
        if t < t1 or t1 >= _interp[-1][1]:
            break
    v = np.asarray(f(min(max(t, t0), t1)), float)
    tgt, dist, az, el, fov, ap, expo = v[0:3].copy(), v[3], rad(v[4]), rad(v[5]), v[6], v[7], v[8]
    if frame == 'cage':
        g = GAM0 + float(sim.state(np.array([t]))['cage'][0])
        cg, sg = np.cos(g), np.sin(g)
        tgt[:2] = Q + np.array([cg * tgt[0] - sg * tgt[1], sg * tgt[0] + cg * tgt[1]])
        az += g
    d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    up = np.array([-np.sin(el) * np.cos(az), -np.sin(el) * np.sin(az), np.cos(el)])
    # slow organic drift
    tgt = tgt + 0.012 * dist * np.array([np.sin(0.9 * t + 1.0), np.sin(0.7 * t + 2.0), 0.0])
    return dict(eye=tgt + dist * d, target=tgt, up=up, fov=fov, ap=ap, expo=expo)


def dial_alpha(t):
    t = np.asarray(t, float)
    a = 1.0 - np.clip((t - 9.25) / 0.7, 0, 1)
    b = np.clip((t - 60.3) / 1.0, 0, 1)
    return np.maximum(a, b) ** 1.5


def fade(t):
    a = np.clip(t / 1.6, 0, 1)
    b = np.clip((DUR - 0.2 - t) / 2.5, 0, 1)        # starts dimming just after the hand reaches 12 (64.0 s)
    a = a * a * (3 - 2 * a)
    b = b * b * (3 - 2 * b)
    return float(a * b)
