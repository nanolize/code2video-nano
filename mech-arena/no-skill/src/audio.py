#!/usr/bin/env python3
"""Procedural audio for the mech-arena film: score + sound effects.

Everything is synthesised from math (oscillators, noise, filters, envelopes,
FM, convolution with synthetic impulse responses).  No samples, no models.
Deterministic: fixed RNG seeds, two runs give identical wav bytes.

Usage:
    python src/audio.py build/audio_events.json build/audio.wav
    python src/audio.py --selftest build/audio_selftest.wav
        (writes a fake event file next to the wav as audio_events_fake.json and renders it)

Output: 48 kHz / 16-bit / stereo, exactly round(duration * 48000) frames, sample peak <= -4 dBFS.

Score: F minor, tempo chosen in 120..132 BPM so that first_kill falls on a bar line of the grid
whose downbeat is `engage`; the grid is re-anchored on `second_kill` for the comeback.
Sections follow the markers (intro drone/riser -> groove -> hard stop + tense half-time ->
build -> comeback -> riser / hole / impact -> bVI-bVII-I victory cadence fading to zero).

Mix: SFX "chatter" (guns, hits, steps) goes through a bus leveller and is auto-balanced against
the groove; explosions and the charged lance bypass the leveller; UI sounds are dry and are
never slowed (their `rate` is ignored).  Music ducks under the SFX envelope, is low-passed in
slow motion, and the master is levelled, soft-clipped and look-ahead limited to the ceiling.
Slowed events (rate < 1) that start inside a `slowmo` interval return to normal speed when
that interval ends.
"""
import json
import os
import sys
import time
import wave
import zlib

import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
TAU = 2.0 * np.pi
PEAK_DBFS = -4.0          # final sample-peak ceiling


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def rng_for(name):
    return np.random.default_rng(zlib.crc32(name.encode()) & 0xFFFFFFFF)


def db(x):
    return 20.0 * np.log10(max(float(x), 1e-12))


def n_of(sec):
    return max(1, int(round(sec * SR)))


def tarr(n):
    return np.arange(n) / SR


def m2f(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def _cf(f):
    return float(min(max(f, 8.0), SR * 0.47))


def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, _cf(fc), 'low', fs=SR, output='sos'), x, axis=0)


def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, _cf(fc), 'high', fs=SR, output='sos'), x, axis=0)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [_cf(lo), _cf(hi)], 'band', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def rlp_sos(fc, q):
    """Resonant 2-pole low-pass (RBJ) as one sos row."""
    w = TAU * _cf(fc) / SR
    al = np.sin(w) / (2.0 * q)
    c = np.cos(w)
    b = np.array([(1 - c) / 2, 1 - c, (1 - c) / 2])
    a = np.array([1 + al, -2 * c, 1 - al])
    return np.concatenate([b / a[0], a / a[0]])[None, :]


def tv_lp(x, fc, q=0.8, per_oct=2.5, poles4=True):
    """Time-varying low-pass: bank of fixed filters, cross-faded along fc(t)."""
    fc = np.clip(np.broadcast_to(np.asarray(fc, dtype=float), (x.shape[0],)), 30.0, SR * 0.45)
    lo, hi = float(fc.min()), float(fc.max())

    def one(f):
        sos = rlp_sos(f, q)
        if poles4:
            sos = np.vstack([sos, rlp_sos(f, 0.707)])
        return signal.sosfilt(sos, x, axis=0)

    if hi / lo < 1.03:
        return one(np.sqrt(lo * hi))
    nb = max(2, int(np.ceil(np.log2(hi / lo) * per_oct)) + 1)
    cfs = np.geomspace(lo, hi, nb)
    pos = np.log(fc / lo) / np.log(hi / lo) * (nb - 1)
    i0 = np.clip(np.floor(pos).astype(int), 0, nb - 2)
    fr = pos - i0
    out = np.zeros_like(x, dtype=float)
    for k in range(nb):
        w = np.where(i0 == k, 1.0 - fr, 0.0) + np.where(i0 == k - 1, fr, 0.0)
        if not w.any():
            continue
        y = one(cfs[k])
        out += y * (w[:, None] if x.ndim == 2 else w)
    return out


def fnoise(r, n, lo, hi, order=2):
    """Band-limited noise with unit RMS."""
    x = r.standard_normal(n)
    if lo <= 12:
        y = lp(x, hi, order)
    elif hi >= SR * 0.45:
        y = hp(x, lo, order)
    else:
        y = bp(x, lo, hi, order)
    return y / (np.sqrt(np.mean(y * y)) + 1e-12)


def sweep_phase(f0, f1, n, tau):
    """Phase (radians) of an exponential glide f0 -> f1 with time constant tau."""
    t = tarr(n)
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    return TAU * np.cumsum(f) / SR


def sat(x, d):
    return np.tanh(x * d) / np.tanh(d)


def normpk(x, pk=1.0):
    m = float(np.abs(x).max())
    return x * (pk / m) if m > 0 else x


def drive(x, d):
    """Saturate relative to the signal's own peak (keeps the transient-to-tail contrast)."""
    return sat(normpk(x), d)


def fade_io(x, fin=0.002, fout=0.01):
    x = np.array(x, dtype=float)
    n = x.shape[0]
    a = min(n, n_of(fin))
    b = min(n, n_of(fout))
    ra = np.linspace(0.0, 1.0, a, endpoint=False)
    rb = np.linspace(1.0, 0.0, b)
    if x.ndim == 2:
        ra, rb = ra[:, None], rb[:, None]
    x[:a] *= ra
    x[n - b:] *= rb
    return x


def saw(phc, dt):
    """PolyBLEP sawtooth. phc = phase in cycles (unwrapped), dt = f/SR."""
    t = phc % 1.0
    y = 2.0 * t - 1.0
    dt = np.broadcast_to(np.asarray(dt, dtype=float), t.shape)
    m = t < dt
    xx = t[m] / dt[m]
    y[m] -= xx + xx - xx * xx - 1.0
    m = t > 1.0 - dt
    xx = (t[m] - 1.0) / dt[m]
    y[m] -= xx * xx + xx + xx + 1.0
    return y


def square(phc, dt):
    return saw(phc, dt) - saw(phc + 0.5, dt)


def pan_gains(p):
    a = (min(max(float(p), -1.0), 1.0) + 1.0) * np.pi / 4.0
    return float(np.cos(a)), float(np.sin(a))


def add_at(buf, x, i0, gl=1.0, gr=None):
    """Add mono/stereo x into stereo buf at sample i0 (may be out of range)."""
    if gr is None:
        gr = gl
    n = x.shape[0]
    a = max(0, i0)
    b = min(buf.shape[0], i0 + n)
    if b <= a:
        return
    seg = x[a - i0:b - i0]
    if seg.ndim == 1:
        buf[a:b, 0] += seg * gl
        buf[a:b, 1] += seg * gr
    else:
        buf[a:b, 0] += seg[:, 0] * gl
        buf[a:b, 1] += seg[:, 1] * gr


def place(buf, x, t, g=1.0, pan=0.0):
    gl, gr = pan_gains(pan)
    if x.ndim == 2:                       # stereo source: balance, keep centre level
        gl, gr = min(1.0, gl * 1.4142), min(1.0, gr * 1.4142)
    add_at(buf, x, int(round(t * SR)), g * gl, g * gr)


def smooth_gate(n, t0, t1, ramp_in=0.01, ramp_out=0.01):
    """1 inside [t0,t1], 0 outside, linear ramps (ramps lie inside the interval edges)."""
    t = tarr(n)
    a = np.clip((t - t0) / max(ramp_in, 1e-6), 0.0, 1.0)
    b = np.clip((t1 - t) / max(ramp_out, 1e-6), 0.0, 1.0)
    return np.minimum(a, b)


def modes(r, n, base, ratios, tau0, tilt=0.5, jitter=0.02):
    """Sum of decaying inharmonic partials (struck metal / glass)."""
    t = tarr(n)
    y = np.zeros(n)
    for k, ra in enumerate(ratios):
        f = base * ra * (1.0 + r.uniform(-jitter, jitter))
        if f > SR * 0.4:
            continue
        tau = tau0 / (1.0 + tilt * k)
        y += (1.0 / (1.0 + 0.6 * k)) * np.sin(TAU * f * t + r.uniform(0, TAU)) * np.exp(-t / tau)
    return y


def sparks(r, n, density, lo, hi, tau_env):
    """Sparse random clicks through a band-pass: debris / crackle."""
    imp = (r.random(n) < density / SR) * r.uniform(-1.0, 1.0, n)
    y = bp(imp, lo, hi) * np.exp(-tarr(n) / tau_env)
    return normpk(y)


# ----------------------------------------------------------------------------
# sound effects (each returns a mono array, peak-normalised by the bank)
# ----------------------------------------------------------------------------
def sfx_cannon(r):
    n = n_of(0.30)
    t = tarr(n)
    f = r.uniform(0.88, 1.14)
    crack = fnoise(r, n, 1800 * f, 9000) * np.exp(-t / 0.007)
    snap = fnoise(r, n, 450 * f, 3000 * f) * np.exp(-t / 0.026)
    thump = np.sin(sweep_phase(240 * f, 64 * f, n, 0.024)) * np.exp(-t / 0.06)
    tail = fnoise(r, n, 110, 850 * f) * np.exp(-t / 0.085)
    x = 1.0 * crack + 1.1 * snap + 0.9 * thump + 0.3 * tail
    return fade_io(lp(drive(x, 1.7), 9000), 0.0003, 0.04)


def sfx_lance(r):
    n = n_of(0.42)
    t = tarr(n)
    f = r.uniform(0.9, 1.12)
    ph = sweep_phase(2500 * f, 250 * f, n, 0.07)
    car = np.sin(ph + (3.0 * np.exp(-t / 0.06) + 0.6) * np.sin(ph * 2.01))
    body = sat(np.sin(sweep_phase(680 * f, 105 * f, n, 0.09)) * 2.0, 1.5)
    fizz = fnoise(r, n, 3000, 9000) * np.exp(-t / 0.03)
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.11)
    x = (0.75 * car + 0.8 * body) * env + 0.3 * fizz
    return fade_io(lp(drive(x, 1.6), 8000), 0.0005, 0.05)


def sfx_lance_charged(r):
    n = n_of(1.6)
    t = tarr(n)
    f = r.uniform(0.95, 1.05)
    ph = sweep_phase(3000 * f, 68 * f, n, 0.22)
    car = np.sin(ph + 4.0 * np.exp(-t / 0.3) * np.sin(ph * 1.5) + 1.5 * np.sin(ph * 0.5))
    sub = np.sin(sweep_phase(135, 31, n, 0.35)) * np.exp(-t / 0.55)
    crack = fnoise(r, n, 1200, 9000) * np.exp(-t / 0.02)
    imp = (r.random(n) < 0.004) * r.uniform(0.3, 1.0, n)
    gate = np.minimum(signal.lfilter([1.0], [1.0, -0.995], imp), 1.0)
    crackle = fnoise(r, n, 1800, 8000) * gate * np.exp(-t / 0.5)
    roar = fnoise(r, n, 140, 2400) * np.exp(-t / 0.35)
    x = 0.9 * car * np.exp(-t / 0.4) + 1.5 * sub + 1.2 * crack + 0.7 * crackle + 0.8 * roar
    return fade_io(lp(drive(x, 2.6), 8500), 0.0005, 0.25)


def sfx_charge(dur, rate, r):
    """Rising whine; lasts exactly dur seconds, pitch scaled by rate."""
    n = n_of(dur)
    t = tarr(n)
    u = t / max(dur, 1e-3)
    f = 140.0 * rate * 2.0 ** (3.2 * u ** 1.4)
    ph = np.cumsum(f) / SR
    whine = 0.6 * np.sin(TAU * ph) + 0.3 * np.sin(TAU * ph * 2.0) + 0.2 * np.sin(TAU * ph * 3.01)
    trem = 1.0 - 0.35 * (0.5 + 0.5 * np.sin(TAU * np.cumsum((10.0 + 40.0 * u) * rate) / SR))
    hum = sat(np.sin(TAU * 55 * rate * t) + 0.5 * np.sin(TAU * 110.4 * rate * t), 1.5)
    shim = fnoise(r, n, 1800 * rate + 200, 7000 * rate + 800) * u ** 2
    x = (whine * trem + 0.5 * hum * (0.4 + 0.6 * u) + 0.3 * shim) * (0.08 + 0.92 * u ** 1.6)
    return fade_io(normpk(x), min(0.03, dur / 4), min(0.006, dur / 8))


def sfx_hit_shield(r):
    n = n_of(0.34)
    t = tarr(n)
    part = modes(r, n, r.uniform(1250, 1950), [1, 1.47, 2.09, 2.83, 3.6], 0.09, tilt=0.5)
    zap = np.sin(sweep_phase(4200, 900, n, 0.03)) * np.exp(-t / 0.03)
    buzz = fnoise(r, n, 2500, 8000) * (0.5 + 0.5 * np.sign(np.sin(TAU * r.uniform(70, 120) * t))) \
        * np.exp(-t / 0.07)
    x = 0.8 * part + 0.6 * zap + 0.45 * buzz
    return fade_io(lp(x, 8500), 0.0005, 0.04)


def sfx_hit_hull(r):
    n = n_of(0.36)
    t = tarr(n)
    clank = modes(r, n, r.uniform(380, 620), [1, 2.32, 2.76, 4.07, 5.4, 6.9, 8.93], 0.12, tilt=0.4)
    burst = fnoise(r, n, 900, 5000) * np.exp(-t / 0.006)
    thud = np.sin(sweep_phase(160, 70, n, 0.02)) * np.exp(-t / 0.04)
    x = 0.8 * clank + 1.0 * burst + 0.7 * thud
    if r.random() < 0.6:                                   # ricochet whine
        f0 = r.uniform(2200, 3200)
        fr = f0 * (0.5 + 0.5 * np.exp(-t / 0.12)) * (1.0 + 0.02 * np.sin(TAU * 31 * t))
        x += 0.22 * np.sin(TAU * np.cumsum(fr) / SR) * np.exp(-t / 0.09) * (1 - np.exp(-t / 0.01))
    return fade_io(lp(drive(x, 1.5), 9000), 0.0003, 0.04)


def sfx_hit_wall(r):
    n = n_of(0.3)
    t = tarr(n)
    thud = fnoise(r, n, 60, 420) * np.exp(-t / 0.05) \
        + 0.8 * np.sin(sweep_phase(125, 58, n, 0.03)) * np.exp(-t / 0.05)
    deb = sparks(r, n, 220, 900, 4200, 0.1)
    dust = fnoise(r, n, 1500, 6000) * np.exp(-t / 0.025)
    x = 1.0 * thud + 0.45 * deb + 0.3 * dust
    if r.random() < 0.4:
        fr = r.uniform(1800, 2600) * (0.6 + 0.4 * np.exp(-t / 0.1))
        x += 0.12 * np.sin(TAU * np.cumsum(fr) / SR) * np.exp(-t / 0.07)
    return fade_io(lp(x, 7000), 0.0003, 0.04)


def sfx_shield_break(r):
    n = n_of(0.8)
    t = tarr(n)
    x = np.zeros(n)
    for _ in range(16):                                    # glassy shards sliding down
        m = n - n_of(r.uniform(0.0, 0.25))
        tt = tarr(m)
        fr = r.uniform(1800, 6500) * (0.55 + 0.45 * np.exp(-tt / 0.25))
        x[n - m:] += r.uniform(0.3, 1.0) * np.sin(TAU * np.cumsum(fr) / SR) \
            * np.exp(-tt / r.uniform(0.05, 0.2))
    x = normpk(x)
    ph = sweep_phase(900, 90, n, 0.25)
    buzz = np.sin(ph + 3.0 * np.sin(ph * 0.5)) * np.exp(-t / 0.3)
    nz = normpk(tv_lp(r.standard_normal(n), 7000 * np.exp(-t / 0.2) + 400) * np.exp(-t / 0.25))
    x = 0.7 * x + 0.6 * buzz + 0.8 * nz + 0.3 * sparks(r, n, 400, 2000, 8000, 0.3)
    return fade_io(lp(drive(x, 1.8), 8500), 0.0005, 0.1)


def sfx_explosion_small(r):
    n = n_of(1.6)
    t = tarr(n)
    crack = fnoise(r, n, 800, 7000) * np.exp(-t / 0.012)
    boom = np.sin(sweep_phase(140, 38, n, 0.08)) * np.exp(-t / 0.35)
    body = normpk(tv_lp(r.standard_normal(n), 150 + 3500 * np.exp(-t / 0.18)) * np.exp(-t / 0.4))
    rumble = fnoise(r, n, 30, 160) * np.exp(-t / 0.6) * 0.4
    x = 1.1 * crack + 1.2 * boom + 1.4 * body + rumble + 0.3 * sparks(r, n, 120, 1500, 6000, 0.5)
    return fade_io(lp(drive(x, 2.2), 9000), 0.0003, 0.3)


def sfx_explosion_big(r):
    n = n_of(3.7)
    t = tarr(n)
    x = np.zeros(n)
    for t0, g, f0 in [(0.0, 1.0, 105), (r.uniform(0.14, 0.22), 0.6, 130), (r.uniform(0.4, 0.56), 0.5, 90)]:
        i0 = n_of(t0) if t0 > 0 else 0
        m = n - i0
        tt = tarr(m)
        crack = fnoise(r, m, 600, 8000) * np.exp(-tt / 0.015)
        boom = np.sin(sweep_phase(f0, 27, m, 0.12)) * np.exp(-tt / 0.9)
        body = normpk(tv_lp(r.standard_normal(m), 90 + 5000 * np.exp(-tt / 0.5)) * np.exp(-tt / 0.9))
        x[i0:] += g * (1.0 * crack + 1.6 * boom + 1.4 * body)
    deb = np.zeros(n)
    for _ in range(34):                                    # debris rattle: metal pings
        i0 = n_of(r.uniform(0.25, 2.7))
        m = min(n - i0, n_of(0.25))
        if m < 100:
            continue
        g = r.uniform(0.3, 1.0) * np.exp(-i0 / SR / 1.2)
        deb[i0:i0 + m] += g * (modes(r, m, r.uniform(500, 2600), [1, 2.4, 3.9], r.uniform(0.02, 0.07))
                               + 0.5 * fnoise(r, m, 1500, 6000) * np.exp(-tarr(m) / 0.004))
    rumble = fnoise(r, n, 25, 120) * np.exp(-t / 1.3)
    fire = sparks(r, n, 150, 300, 3000, 1.2)
    x = x + 0.5 * normpk(deb) + 0.7 * rumble + 0.35 * fire
    return fade_io(lp(drive(x, 2.6), 9000), 0.0003, 0.6)


def sfx_footstep(r):
    n = n_of(0.34)
    t = tarr(n)
    f = r.uniform(0.9, 1.12)
    thud = np.sin(sweep_phase(120 * f, 52 * f, n, 0.025)) * np.exp(-t / 0.065) \
        + 0.8 * fnoise(r, n, 50, 420) * np.exp(-t / 0.045)
    clank = modes(r, n, r.uniform(700, 1100), [1, 1.9, 2.8, 4.3], 0.05) * 0.35
    u = np.clip((t - 0.06) / 0.2, 0.0, 1.0)                # servo creak after the impact
    fs = (240 + 110 * np.sin(np.pi * u)) * f
    creak = bp(saw(np.cumsum(fs) / SR, fs / SR), 300, 2500) * np.sin(np.pi * u) ** 2 * 0.15
    return fade_io(lp(drive(thud + clank + creak, 1.6), 7000), 0.0005, 0.05)


def sfx_land(r):
    n = n_of(0.85)
    t = tarr(n)
    thud = np.sin(sweep_phase(135, 40, n, 0.05)) * np.exp(-t / 0.2)
    crash = fnoise(r, n, 150, 3500) * np.exp(-t / 0.09)
    metal = modes(r, n, r.uniform(260, 340), [1, 1.7, 2.6, 3.9, 5.2], 0.2) * 0.4
    hiss = fnoise(r, n, 2500, 8000) * (1 - np.exp(-t / 0.05)) * np.exp(-t / 0.25) * 0.22
    x = 1.2 * thud + 1.1 * crash + metal + hiss + 0.3 * sparks(r, n, 150, 600, 3000, 0.3)
    return fade_io(lp(drive(x, 2.2), 8000), 0.0003, 0.2)


def sfx_dash(r):
    n = n_of(0.55)
    t = tarr(n)
    hump = np.exp(-((t - 0.07) / 0.09) ** 2)
    wh = tv_lp(hp(r.standard_normal(n), 250), 600 + 4200 * hump, q=1.5)
    env = (1 - np.exp(-t / 0.015)) * np.exp(-t / 0.15)
    roar = fnoise(r, n, 70, 350) * (1 + 0.4 * np.sin(TAU * r.uniform(32, 44) * t)) * np.exp(-t / 0.2)
    return fade_io(normpk(wh * env) + 0.6 * normpk(roar), 0.002, 0.12)


def sfx_jump(r):
    n = n_of(0.65)
    t = tarr(n)
    pop = np.sin(sweep_phase(170, 60, n, 0.02)) * np.exp(-t / 0.05) + fnoise(r, n, 800, 5000) * np.exp(-t / 0.006)
    u = t / t[-1]
    roar = tv_lp(hp(r.standard_normal(n), 120), 350 + 2600 * u ** 0.6, q=1.2)
    flut = 1 + 0.35 * np.sin(TAU * r.uniform(40, 55) * t + 2 * np.sin(TAU * 7 * t))
    env = (1 - np.exp(-t / 0.03)) * np.exp(-t / 0.28)
    return fade_io(0.9 * normpk(pop) + normpk(roar * flut * env), 0.0005, 0.15)


def sfx_thruster_bed(r):
    """Long looping jet roar bed (unit-ish RMS); sliced per event."""
    n = n_of(9.0)
    w = r.standard_normal(n)
    x = lp(bp(w, 80, 1300, 1), 3200) + 0.3 * fnoise(r, n, 45, 220) * 0.2 + 0.35 * bp(w, 330, 520, 2) \
        + 0.02 * hp(w, 2500)
    fl = lp(r.standard_normal(n), 28.0)
    fl /= np.abs(fl).max()
    x = x * (1.0 + 0.45 * fl)
    return x / np.sqrt(np.mean(x * x))


def sfx_overheat(r):
    n = n_of(1.25)
    t = tarr(n)
    x = np.zeros(n)
    f1, f2 = 1040.0, 1108.0
    tone = lp(square(f1 * t, f1 / SR) + square(f2 * t, f2 / SR), 4500)
    for k in range(3):
        g = smooth_gate(n, 0.15 * k, 0.15 * k + 0.09, 0.004, 0.012)
        x += tone * g * 0.5
    hiss = fnoise(r, n, 3000, 9500) * np.clip((t - 0.3) / 0.08, 0, 1) * np.exp(-np.maximum(t - 0.3, 0) / 0.33)
    return fade_io(x + 0.5 * hiss, 0.002, 0.1)


def sfx_reload(r):
    n = n_of(0.55)
    x = np.zeros(n)

    def hit(t0, base, tau, nb_lo, nb_hi, g):
        i0 = n_of(t0) if t0 > 0 else 0
        m = n - i0
        tt = tarr(m)
        x[i0:] += g * (modes(r, m, base, [1, 1.6, 2.7, 3.4, 5.1], tau)
                       + 0.9 * fnoise(r, m, nb_lo, nb_hi) * np.exp(-tt / 0.005))
    hit(0.0, r.uniform(170, 220), 0.06, 300, 2500, 1.0)                  # clunk
    hit(0.24, r.uniform(800, 1100), 0.035, 1200, 6000, 0.8)              # clack
    hit(0.37, r.uniform(1800, 2300), 0.015, 2500, 7000, 0.3)             # latch
    t = tarr(n)
    u = np.clip((t - 0.04) / 0.19, 0, 1)
    fs = 180 + 260 * u
    x += 0.12 * bp(saw(np.cumsum(fs) / SR, fs / SR), 400, 3000) * np.sin(np.pi * u) ** 2
    return fade_io(lp(x, 8000), 0.0003, 0.05)


def sfx_beep(r):
    n = n_of(0.16)
    t = tarr(n)
    f = m2f(84)                                             # C6
    x = np.sin(TAU * f * t) + 0.18 * np.sin(TAU * 2 * f * t) + 0.3 * np.sin(TAU * f / 2 * t)
    return x * smooth_gate(n, 0.0, 0.15, 0.004, 0.035)


def _brass(midis, n, r, cut_hi=2600.0, cut_lo=900.0, att=0.03):
    t = tarr(n)
    x = np.zeros(n)
    for m in midis:
        f = m2f(m)
        for d in (-0.006, 0.0, 0.007):
            fv = f * (1 + d)
            x += saw(r.random() + fv * t, fv / SR)
    cut = cut_lo + (cut_hi - cut_lo) * (1 - np.exp(-t / att)) * np.exp(-t / 0.9)
    return tv_lp(x / (3 * len(midis)), cut, q=1.1)


def sfx_engage(r):
    n = n_of(1.6)
    t = tarr(n)
    horn = _brass([41, 48, 53, 65], n, r) * (1 - np.exp(-t / 0.02)) * smooth_gate(n, 0, 1.45, 0.001, 0.45)
    boom = np.sin(sweep_phase(150, 36, n, 0.06)) * np.exp(-t / 0.35)
    crash = normpk(tv_lp(r.standard_normal(n), 300 + 7000 * np.exp(-t / 0.2)) * np.exp(-t / 0.3))
    return fade_io(drive(1.6 * normpk(horn) + 1.2 * boom + 0.6 * crash, 2.0), 0.0005, 0.2)


def _bell(f, n, idx=2.5, tau=0.12, ratio=3.51):
    t = tarr(n)
    return np.sin(TAU * f * t + idx * np.exp(-t / 0.05) * np.sin(TAU * f * ratio * t)) * np.exp(-t / tau)


def sfx_ui_kill(r):
    n = n_of(0.5)
    x = _bell(m2f(84), n)
    i0 = n_of(0.085)
    x[i0:] += 1.1 * _bell(m2f(89), n - i0, tau=0.16)
    return fade_io(lp(x, 7500), 0.001, 0.05)


def sfx_ui_alert(r):
    n = n_of(0.9)
    t = tarr(n)
    x = np.zeros(n)
    for k in range(6):
        f = m2f(78) if k % 2 == 0 else m2f(72)              # Gb5 / C5 tritone
        g = smooth_gate(n, 0.14 * k, 0.14 * k + 0.11, 0.005, 0.02)
        x += g * (square(f * t, f / SR) * 0.5 + np.sin(TAU * f * t))
    return fade_io(lp(x, 3200) * (1 + 0.2 * np.sin(TAU * 18 * t)), 0.002, 0.05)


def sfx_ui_victory(r):
    n = n_of(2.3)
    x = np.zeros(n)
    for t0, dur, ms in [(0.0, 0.15, [65]), (0.14, 0.15, [72]), (0.28, 0.24, [77]),
                        (0.52, 1.75, [65, 72, 77, 84])]:    # open fifths: fits Db and F harmony
        i0 = n_of(t0) if t0 > 0 else 0
        m = min(n - i0, n_of(dur))
        tt = tarr(m)
        env = (1 - np.exp(-tt / 0.012)) * (np.exp(-tt / 0.75) if dur > 1 else 1.0)
        x[i0:i0 + m] += fade_io(_brass(ms, m, r, cut_hi=3200, cut_lo=1100, att=0.02) * env, 0.002, 0.03) \
            * (1.7 if len(ms) > 1 else 1.0)
    i0 = n_of(0.52)
    x[i0:] += 0.05 * _bell(m2f(96), n - i0, idx=1.5, tau=0.6)
    return fade_io(x, 0.001, 0.3)


def sfx_slowmo_in(r):
    n = n_of(0.9)
    t = tarr(n)
    tone = sat(np.sin(sweep_phase(230, 36, n, 0.2)) * 1.5, 1.2) * (1 - np.exp(-t / 0.015)) * np.exp(-t / 0.38)
    nz = normpk(tv_lp(r.standard_normal(n), 150 + 7000 * np.exp(-t / 0.14)) * np.exp(-t / 0.28))
    return fade_io(tone + 0.7 * nz, 0.002, 0.2)


def sfx_slowmo_out(r, dur=0.85):
    """Reverse whoosh; swells for dur seconds, climax ~35 ms before its end."""
    n = n_of(dur)
    t = tarr(n)
    u = t / t[-1]
    f = 40 + 220 * u ** 2.5
    tone = np.sin(TAU * np.cumsum(f) / SR) * u ** 2
    nz = normpk(tv_lp(r.standard_normal(n), 150 + 6500 * u ** 3) * u ** 2.5)
    return normpk(fade_io(tone + 0.8 * nz, 0.05, 0.035))


# type -> (synth, variants, level, reverb send, bus)
# bus: 'w' world (levelled by the bus compressor), 'h' hero moments (world, not compressed), 'u' UI
SFX_SPEC = {
    'cannon':          (sfx_cannon, 4, 0.80, 0.22, 'w'),
    'lance':           (sfx_lance, 4, 0.65, 0.25, 'w'),
    'lance_charged':   (sfx_lance_charged, 3, 1.10, 0.40, 'h'),
    'charge':          (None, 1, 0.50, 0.15, 'w'),
    'hit_shield':      (sfx_hit_shield, 4, 0.38, 0.25, 'w'),
    'hit_hull':        (sfx_hit_hull, 4, 0.60, 0.25, 'w'),
    'hit_wall':        (sfx_hit_wall, 4, 0.28, 0.30, 'w'),
    'shield_break':    (sfx_shield_break, 3, 0.70, 0.35, 'w'),
    'explosion_small': (sfx_explosion_small, 3, 0.95, 0.45, 'h'),
    'explosion_big':   (sfx_explosion_big, 3, 1.15, 0.50, 'h'),
    'footstep':        (sfx_footstep, 4, 0.70, 0.20, 'w'),
    'land':            (sfx_land, 3, 1.10, 0.35, 'w'),
    'dash':            (sfx_dash, 3, 0.50, 0.25, 'w'),
    'jump':            (sfx_jump, 3, 0.55, 0.25, 'w'),
    'thruster':        (sfx_thruster_bed, 3, 0.16, 0.20, 'w'),
    'overheat':        (sfx_overheat, 2, 0.42, 0.10, 'w'),
    'reload':          (sfx_reload, 3, 0.42, 0.20, 'w'),
    'beep':            (sfx_beep, 1, 0.42, 0.04, 'u'),
    'engage':          (sfx_engage, 1, 0.90, 0.25, 'u'),
    'ui_kill':         (sfx_ui_kill, 1, 0.42, 0.05, 'u'),
    'ui_alert':        (sfx_ui_alert, 1, 0.36, 0.05, 'u'),
    'ui_victory':      (sfx_ui_victory, 1, 0.60, 0.15, 'u'),
    'slowmo_in':       (sfx_slowmo_in, 2, 0.70, 0.10, 'u'),
    'slowmo_out':      (sfx_slowmo_out, 2, 0.60, 0.10, 'u'),
}
# slowed heavy sounds lose their sub (a 30 Hz boom at rate 0.3 is 9 Hz): add a stretched boom at natural pitch
SLOW_BOOM = {'explosion_big': 0.7, 'explosion_small': 0.55, 'lance_charged': 0.45, 'land': 0.4}
RMS_NORMALISED = ('thruster',)


def build_bank():
    bank = {}
    for typ, (fn, nv, _lvl, _send, _bus) in SFX_SPEC.items():
        vs = []
        if fn is not None:
            for v in range(nv):
                x = fn(rng_for('sfx/%s/%d' % (typ, v)))
                vs.append(x if typ in RMS_NORMALISED else normpk(x))
        bank[typ] = vs
    return bank


def make_ir(name, dur, tau, lo=120.0, hi=6000.0, bright=0.8, n_er=7):
    """Synthetic stereo room response: decaying filtered noise + a few early reflections."""
    r = rng_for(name)
    n = n_of(dur)
    t = tarr(n)
    ir = np.zeros((n, 2))
    for c in range(2):
        w = r.standard_normal(n)
        x = lp(w, 1100) * np.exp(-t / tau) + bright * bp(w, 1100, hi) * np.exp(-t / (tau * 0.45))
        x = hp(x, lo) * np.clip(t / 0.015, 0.0, 1.0)
        x /= np.sqrt(np.sum(x * x))
        for _ in range(n_er):
            x[n_of(r.uniform(0.009, 0.075))] += r.uniform(0.08, 0.2) * r.choice([-1.0, 1.0])
        ir[:, c] = x * np.minimum(1.0, (dur - t) / 0.05)
    return ir / np.sqrt(np.sum(ir * ir) / 2.0)


def convolve_ir(x, ir):
    n = x.shape[0]
    out = np.empty_like(x)
    for c in range(2):
        out[:, c] = signal.fftconvolve(x[:, c], ir[:, c])[:n]
    return out


def stretch(x, rate):
    """Play slower and lower by `rate` (0.2..1), band-limited."""
    k = int(round(min(max(rate, 0.2), 1.0) * 20))
    if k >= 20:
        return x
    return signal.resample_poly(x, 20, k)


MAX_EVENT_LEN = 7.0


def slow_boom(rq):
    """Slow-motion impact layer: audible-pitch sub sweep whose decay is stretched by the rate."""
    n = n_of(min(4.5, 1.3 / rq))
    t = tarr(n)
    y = np.sin(sweep_phase(98.0, 31.0, n, 0.14 / np.sqrt(rq))) * np.exp(-t / (0.42 / rq ** 0.8))
    return fade_io(y * (1.0 - np.exp(-t / 0.004)), 0.0, 0.3)


def slow_play(x, rq, t0, slowmo):
    """Play x slowed by rq from video time t0.  If t0 lies inside a slow-motion interval the
    sound returns to normal speed when that interval ends (the rest of the tail is not slowed).
    Returns (y, cacheable)."""
    if rq >= 1.0:
        return x, True
    t_exit = None
    for a, b, _s in slowmo:
        if a - 0.05 <= t0 < b:
            t_exit = b
    if t_exit is not None:
        n1 = int((t_exit - t0) * rq * SR)                    # source samples used up while slowed
        if n1 < len(x) - 64:
            head = stretch(x[:n1 + 256], rq)[:int(round(n1 / rq))]
            tail = x[n1:] * (0.6 + 0.4 * np.exp(-tarr(len(x) - n1) / 0.03))   # the aftermath sits back a little
            return np.concatenate([head, tail]), False
    y = stretch(x, rq)
    if len(y) > n_of(MAX_EVENT_LEN):
        y = fade_io(y[:n_of(MAX_EVENT_LEN)], 0.0, 1.5)
    return y, True


def render_sfx(events, N, slowmo, log, hole=None):
    """Mix all events. Returns (world_dry, hero_dry, world_send, ui_dry, counts).
    hole = (t0, t1, depth): tails of world sounds that began before t0 dip by `depth` during [t0, t1]
    (the breath before the final blow); sounds that start inside the hole are untouched."""
    bank = build_bank()
    hero = np.zeros((N, 2))
    dry = np.zeros((N, 2))
    send = np.zeros((N, 2))
    ui = np.zeros((N, 2))
    cache = {}
    last_v = {}
    counts = {}
    unknown = {}
    vr = rng_for('sfx/variant-picks')
    for ev in events:
        try:
            typ = ev.get('type')
            t = float(ev.get('t', 0.0))
            gain = min(max(float(ev.get('gain', 1.0)), 0.0), 1.5)
            pan = float(ev.get('pan', 0.0))
            rate = min(max(float(ev.get('rate', 1.0)), 0.2), 1.0)
            dur = float(ev['dur']) if ev.get('dur') is not None else None
            if not all(np.isfinite(v) for v in (t, gain, pan, rate, dur if dur is not None else 0.0)):
                raise ValueError
        except (TypeError, ValueError, AttributeError):
            unknown['<malformed>'] = unknown.get('<malformed>', 0) + 1
            continue
        if typ not in SFX_SPEC:
            unknown[typ] = unknown.get(typ, 0) + 1
            continue
        if not (-10.0 < t < N / SR) or gain <= 0.0:
            continue
        _fn, nv, lvl, snd, bus = SFX_SPEC[typ]
        counts[typ] = counts.get(typ, 0) + 1
        rq = 1.0 if bus == 'u' else int(round(rate * 20)) / 20.0   # UI / non-diegetic sounds are never slowed
        if typ == 'slowmo_out':                               # swell so that it peaks as slow motion ends
            d = 0.85
            for a, b, _s in slowmo:
                if a < t < b + 0.05:
                    d = min(max(b - t + 0.035, 0.3), 1.6)
            key = (typ, round(d, 2))
            if key not in cache:
                cache[key] = sfx_slowmo_out(rng_for('sfx/slowmo_out/0'), round(d, 2))
            x = cache[key]
        elif typ == 'charge':
            d = min(max(dur if dur else 0.9 / rate, 0.05), 20.0)
            key = (typ, round(d, 3), rq)
            if key not in cache:
                cache[key] = sfx_charge(d, rq, rng_for('sfx/charge'))
            x = cache[key]
        elif typ == 'thruster':
            d = min(max(dur if dur else 0.5, 0.05), 30.0)
            v = int(vr.integers(nv))
            bed = bank[typ][v]
            n_src = n_of(d * rq) + 64
            off = int(vr.integers(0, len(bed)))
            idx = (off + np.arange(n_src)) % len(bed)
            x = stretch(bed[idx], rq)[:n_of(d)]
            x = fade_io(x, min(0.08, d / 3), min(0.15, d / 3))
        else:
            v = int(vr.integers(nv))
            if nv > 1 and v == last_v.get(typ):
                v = (v + 1 + int(vr.integers(nv - 1))) % nv
            last_v[typ] = v
            key = (typ, v, rq)
            if key in cache:
                x = cache[key]
            else:
                x, keep = slow_play(bank[typ][v], rq, t, slowmo)
                if typ in SLOW_BOOM and rq < 0.8:
                    bm = slow_boom(rq) * SLOW_BOOM[typ]
                    y = np.zeros(max(len(x), len(bm)))
                    y[:len(x)] = x
                    y[:len(bm)] += bm
                    x = y
                if typ == 'lance_charged' and rq < 0.8:       # a slowed shot must recede before what it hits
                    x = x * (rq ** 0.35) * np.exp(-tarr(len(x)) / 1.2)
                if keep:
                    cache[key] = x
        if hole is not None and bus != 'u' and t < hole[0] and t + len(x) / SR > hole[0] - 0.05:
            k0 = max(0, int((hole[0] - 0.05 - t) * SR))
            k1 = min(len(x), int((hole[1] - t) * SR))
            if k1 > k0:
                tl = t + np.arange(k0, k1) / SR
                d = np.clip((tl - hole[0] + 0.05) / 0.05, 0.0, 1.0) * np.clip((hole[1] - tl) / 0.004, 0.0, 1.0)
                x = x.copy()
                x[k0:k1] *= 1.0 - hole[2] * d
        g = gain * lvl * 10 ** (vr.uniform(-0.7, 0.7) / 20.0)
        gl, gr = pan_gains(pan)
        i0 = int(round(t * SR))
        add_at(ui if bus == 'u' else hero if bus == 'h' else dry, x, i0, g * gl, g * gr)
        if snd > 0:
            add_at(send, x, i0, g * gl * snd, g * gr * snd)
    for typ, c in sorted(unknown.items(), key=lambda kv: str(kv[0])):
        log('WARNING: ignored %d event(s) of unknown type %r' % (c, typ))
    return dry, hero, send, ui, counts


def mov_rms(x, win):
    """Moving RMS over both channels (never negative under the root)."""
    p = uniform_filter1d(np.mean(x * x, axis=1), size=n_of(win), mode='constant')
    return np.sqrt(np.maximum(p, 0.0))


def bus_compress(x, thr_db, ratio, win=0.08, smooth=0.06, makeup_db=0.0):
    """Slow RMS leveller (vectorised): tames dense combat without killing transients."""
    lev = 20.0 * np.log10(np.maximum(mov_rms(x, win), 1e-6))
    gr = np.minimum(0.0, (thr_db - lev) * (1.0 - 1.0 / ratio))
    gr = uniform_filter1d(gr, size=n_of(smooth), mode='nearest')
    return x * (10.0 ** ((gr + makeup_db) / 20.0))[:, None]


# ----------------------------------------------------------------------------
# music: instruments
# ----------------------------------------------------------------------------
def d_kick(r):
    n = n_of(0.42)
    t = tarr(n)
    x = np.sin(sweep_phase(200, 52, n, 0.032)) * np.exp(-t / 0.15)
    click = fnoise(r, n, 1500, 7000) * np.exp(-t / 0.004) * 0.5
    return fade_io(sat((x + click) * 1.3, 1.8), 0.0003, 0.05)


def d_kick_soft(r):
    n = n_of(0.4)
    t = tarr(n)
    x = np.sin(sweep_phase(95, 41, n, 0.03)) * np.exp(-t / 0.13)
    return fade_io(lp(x, 220), 0.002, 0.05)


def d_snare(r):
    n = n_of(0.4)
    t = tarr(n)
    tone = np.sin(sweep_phase(270, 185, n, 0.02)) * np.exp(-t / 0.07)
    nz = fnoise(r, n, 1200, 7500) * np.exp(-t / 0.11)
    clap = np.zeros(n)
    for d in (0.0, 0.011, 0.023):
        clap += fnoise(r, n, 900, 3500) * np.exp(-np.maximum(t - d, 0) / 0.012) * (t >= d)
    clap += 0.4 * fnoise(r, n, 900, 3500) * np.exp(-t / 0.09) * (t >= 0.023)
    return fade_io(lp(sat(0.8 * tone + 0.7 * nz + 0.6 * clap, 1.5), 9000), 0.0003, 0.05)


def d_hat(r, dec):
    n = n_of(max(0.06, dec * 5.0))
    t = tarr(n)
    met = sum(np.sign(np.sin(TAU * f * t)) for f in (2105, 3157, 4379, 5713, 7145, 8637)) / 6.0
    x = hp(0.6 * met + 0.5 * r.standard_normal(n), 6500)
    return fade_io(lp(x, 11500) * np.exp(-t / dec), 0.0003, 0.01)


def d_metal(r, base, tau):
    n = n_of(min(1.6, tau * 6.0))
    t = tarr(n)
    x = modes(r, n, base, [1, 1.41, 2.13, 2.92, 3.67, 5.19], tau, tilt=0.35) \
        + 0.6 * fnoise(r, n, 1500, 6000) * np.exp(-t / 0.004)
    return fade_io(lp(x, 7500), 0.0003, 0.05)


def d_tom(r, f):
    n = n_of(0.36)
    t = tarr(n)
    x = np.sin(sweep_phase(f * 1.7, f, n, 0.03)) * np.exp(-t / 0.12) \
        + 0.2 * fnoise(r, n, 200, 2000) * np.exp(-t / 0.01)
    return fade_io(x, 0.0005, 0.05)


def m_impact(r, dur=3.5, sub_tau=0.9):
    n = n_of(dur)
    t = tarr(n)
    sub = np.sin(sweep_phase(78, 31, n, 0.25)) * np.exp(-t / sub_tau)
    thump = np.sin(sweep_phase(190, 45, n, 0.04)) * np.exp(-t / 0.14)
    crash = tv_lp(r.standard_normal((n, 2)), 300 + 8500 * np.exp(-t / 0.45)) * np.exp(-t / 0.7)[:, None]
    out = 0.55 * crash / np.abs(crash).max()
    out += (0.8 * sub + 0.9 * thump)[:, None]
    return fade_io(out, 0.0003, 0.4)


def m_riser(r, dur, f_lo=300.0, f_hi=9000.0, tone_midi=41, octs=2.0):
    n = n_of(dur)
    t = tarr(n)
    u = t / dur
    nz = tv_lp(hp(r.standard_normal((n, 2)), 200), f_lo * (f_hi / f_lo) ** u, q=2.0) * (u ** 2.2)[:, None]
    nz /= np.abs(nz).max()
    f = m2f(tone_midi) * 2.0 ** (octs * u ** 1.5)
    ph = np.cumsum(f) / SR
    tone = saw(ph, f / SR) + saw(ph * 1.008 + 0.3, f / SR) + saw(ph * 0.5 + 0.1, f / SR * 0.5)
    tone = tv_lp(tone / 3.0, 400 + 3000 * u ** 2, q=1.2)
    trem = 1.0 - 0.5 * u * (0.5 + 0.5 * np.sin(TAU * np.cumsum(4 + 20 * u ** 2) / SR))
    tone = tone * trem * u ** 1.8
    tone /= np.abs(tone).max()
    return fade_io(0.7 * nz + 0.6 * tone[:, None], 0.05, 0.004)


def m_downlifter(r, dur):
    n = n_of(dur)
    t = tarr(n)
    nz = tv_lp(r.standard_normal((n, 2)), 120 + 7000 * np.exp(-t / (dur * 0.18)), q=1.5)
    nz *= np.exp(-t / (dur * 0.3))[:, None]
    nz /= np.abs(nz).max()
    f = 36 + 190 * np.exp(-t / (dur * 0.15))
    tone = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.35))
    return fade_io(0.6 * nz + 0.9 * tone[:, None], 0.002, dur * 0.3)


def m_revcrash(r, dur):
    n = n_of(dur)
    u = tarr(n) / dur
    x = tv_lp(hp(r.standard_normal((n, 2)), 1500), 2000 + 7000 * u) * np.exp((u - 1.0) * 5.0)[:, None]
    return fade_io(x / np.abs(x).max(), 0.01, 0.003)


_NOTES = {}


def synth_note(midi, dur, kind):
    key = (midi, round(dur, 4), kind)
    if key in _NOTES:
        return _NOTES[key]
    f = m2f(midi)
    if kind in ('pluck', 'pluckdark'):
        n = n_of(dur + 0.25)
        t = tarr(n)
        ph = f * t
        o = saw(ph, f / SR) + 0.7 * square(ph * 0.5 + 0.25, f / SR / 2) + 0.5 * saw(ph * 1.006 + 0.4, f / SR)
        cut = 350 + 3000 * np.exp(-t / 0.06) if kind == 'pluck' else 260 + 1100 * np.exp(-t / 0.05)
        y = tv_lp(o * 0.4, cut, q=2.0) * (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.16)
    elif kind == 'lead':
        n = n_of(dur + 0.12)
        t = tarr(n)
        ph = np.cumsum(f * (1 + 0.004 * np.sin(TAU * 5.5 * t) * np.clip(t / 0.2, 0, 1))) / SR
        o = saw(ph, f / SR) + saw(ph * 1.007 + 0.33, f / SR) + saw(ph * 0.994 + 0.71, f / SR) \
            + 0.5 * square(ph * 0.5, f / SR / 2)
        y = tv_lp(o * 0.3, 700 + 3600 * np.exp(-t / 0.18), q=1.6)
        y = y * (1 - np.exp(-t / 0.004)) * (0.6 + 0.4 * np.exp(-t / 0.2)) * smooth_gate(n, -1, dur + 0.1, 0.001, 0.1)
    else:                                                   # bell
        n = n_of(dur + 1.2)
        t = tarr(n)
        y = np.sin(TAU * f * t + 1.8 * np.exp(-t / 0.25) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t / 0.5) \
            + 0.3 * np.sin(TAU * 2 * f * t) * np.exp(-t / 0.3)
    y = fade_io(y, 0.0005, 0.02)
    _NOTES[key] = y
    return y


def pad(midis, dur, r, cut, q=0.9, voices=3, det=0.007, att=0.3, rel=0.4, width=0.8):
    """Detuned-saw chord pad, stereo. cut: Hz or callable(t)->Hz."""
    n = n_of(dur + rel)
    t = tarr(n)
    out = np.zeros((n, 2))
    for m in midis:
        f = m2f(m)
        for v in range(voices):
            d = det * (2.0 * v / (voices - 1) - 1.0) if voices > 1 else 0.0
            fv = f * (1.0 + d + r.uniform(-0.001, 0.001))
            s = saw(r.random() + fv * t, fv / SR)
            gl, gr = pan_gains(width * (2 * r.random() - 1))
            out[:, 0] += s * gl
            out[:, 1] += s * gr
    out /= np.sqrt(len(midis) * voices)
    out = tv_lp(out, cut(t) if callable(cut) else cut, q=q)
    env = np.clip(t / max(att, 1e-3), 0, 1) ** 1.5 * np.clip((dur + rel - t) / max(rel, 1e-3), 0, 1)
    return out * env[:, None]


def render_bass(notes, n, cut, cut_env=1.5, q=1.5, drive=1.8, sub=0.45, det=0.008, octave=0.0):
    """Reese-style bass. notes: sorted (start_sample, length, midi, accent). Mono, length n."""
    f = np.full(n, m2f(notes[0][2]) if notes else 50.0)
    amp = np.zeros(n)
    fenv = np.zeros(n)
    for s, ln, m, acc in notes:
        s = max(0, int(s))
        e = min(n, s + int(ln))
        if e <= s:
            continue
        f[s:] = m2f(m)
        k = np.arange(e - s) / SR
        a = np.minimum(1.0, k / 0.004) * (0.7 + 0.3 * np.exp(-k / 0.09)) * np.minimum(1.0, (e - s - np.arange(e - s)) / (0.008 * SR))
        amp[s:e] = np.maximum(amp[s:e], a * (0.75 + 0.25 * acc))
        fenv[s:e] = np.exp(-k / 0.11) * (0.5 + 0.5 * acc)
    f = uniform_filter1d(f, size=n_of(0.004), mode='nearest')
    ph = np.cumsum(f) / SR
    dt = f / SR
    o = saw(ph, dt) + saw(ph * (1 + det) + 0.31, dt) + saw(ph * (1 - det) + 0.67, dt)
    if octave > 0:
        o = o + octave * (saw(ph * 2 + 0.2, dt * 2) + square(ph * 2.003 + 0.5, dt * 2))
    y = tv_lp(o / 3.0, np.asarray(cut) * (1.0 + cut_env * fenv), q=q)
    y = hp(sat(y * drive, 1.2), 70.0)
    return y * amp + sub * np.sin(TAU * ph) * uniform_filter1d(amp, size=n_of(0.006), mode='nearest')


class Grid:
    def __init__(self, t0, bpm):
        self.t0 = t0
        self.beat = 60.0 / bpm
        self.bar = 4.0 * self.beat
        self.step = self.beat / 4.0

    def t(self, bar, step=0.0):
        return self.t0 + bar * self.bar + step * self.step


# ----------------------------------------------------------------------------
# music: arrangement.  Key: F minor (victory resolves bVI - bVII - I major).
# ----------------------------------------------------------------------------
# 4-bar progression: (bass midi, pad chord)  Fm | Fm | Db | Eb
PROG = [(29, [53, 56, 60]), (29, [53, 56, 60]), (37, [49, 53, 56]), (39, [51, 55, 58])]
# motif: per bar (16th step, semitones above F4, length in steps)
MOTIF = [
    [(0, 0, 3), (3, 3, 3), (6, 7, 2), (8, 5, 3), (11, 3, 3), (14, 2, 2)],
    [(0, 0, 3), (3, 3, 3), (6, 7, 2), (8, 10, 3), (11, 8, 3), (14, 7, 2)],
    [(0, 0, 3), (3, 3, 3), (6, 7, 2), (8, 5, 3), (11, 3, 3), (14, 2, 2)],
    [(0, 2, 3), (3, 5, 3), (6, 10, 2), (8, 12, 4), (12, 10, 2), (14, 7, 2)],
]


def choose_bpm(t_eng, t_fk):
    """Tempo in 120..132 such that first_kill lands on a bar line (else half bar, else 126)."""
    span = t_fk - t_eng
    if span > 4.0:
        for unit in (240.0, 120.0, 60.0):                   # bar, half bar, beat
            c = [unit * k / span for k in range(1, 400) if 120.0 <= unit * k / span <= 132.0]
            if c:
                return min(c, key=lambda b: abs(b - 126.0))
    return 126.0


def dip_curve(N, times, depth, pre=0.03, hold=0.15, rel=0.35):
    g = np.ones(N)
    for tm in times:
        a = max(0, int((tm - pre) * SR))
        b = min(N, int((tm + hold + rel) * SR))
        if b <= a:
            continue
        tt = np.arange(a, b) / SR - tm
        d = np.where(tt < 0, 1.0 + tt / pre, np.where(tt < hold, 1.0, np.clip(1.0 - (tt - hold) / rel, 0.0, 1.0)))
        g[a:b] = np.minimum(g[a:b], 1.0 - depth * np.clip(d, 0.0, 1.0))
    return g


def make_kit():
    r = rng_for('kit')
    return {
        'kick': normpk(d_kick(r)), 'ksoft': normpk(d_kick_soft(r)), 'snare': normpk(d_snare(r)),
        'hc': normpk(d_hat(r, 0.02), 0.8), 'ho': normpk(d_hat(r, 0.1), 0.8),
        'metal': [normpk(d_metal(r, b, tau)) for b, tau in ((420, 0.25), (610, 0.18), (880, 0.3), (310, 0.4))],
        'tom': [normpk(d_tom(r, f)) for f in (70, 95, 130)],
    }


def build_groove(N, g, kit, bar0, nbars, stage_of, t_cut, octave=0.0, fill=True, tag='A'):
    """Driving groove on grid g from bar0 for nbars; nothing is placed at or after t_cut.
    Returns (drums, tonal, send) full-length stereo buffers."""
    drums = np.zeros((N, 2))
    tonal = np.zeros((N, 2))
    send = np.zeros((N, 2))
    r = rng_for('groove/' + tag)
    t_a = g.t(bar0)
    i_a = int(round(t_a * SR))
    n_loc = max(1, min(N, int(round(t_cut * SR))) - i_a)
    pump = np.ones(n_loc)
    cut = np.full(n_loc, 300.0)
    notes = []
    cut_of = {0: 380.0, 1: 600.0, 2: 950.0, 3: 1500.0}

    def ok(t):
        return t < t_cut - 1e-4

    for b in range(nbars):
        bb = bar0 + b
        if not ok(g.t(bb)):
            break
        st = stage_of(b)
        root, chord = PROG[b % 4]
        a = max(0, int(round(g.t(bb) * SR)) - i_a)
        cut[a:] = cut_of[st]
        for s in (0, 4, 8, 12):                              # kick, four on the floor
            tk = g.t(bb, s)
            if ok(tk):
                place(drums, kit['kick'], tk, 0.8)
                k0 = int(round(tk * SR)) - i_a
                k1 = min(n_loc, k0 + n_of(0.32))
                if k1 > k0 >= 0:
                    pump[k0:k1] = np.minimum(pump[k0:k1], 1.0 - 0.8 * np.exp(-np.arange(k1 - k0) / (0.085 * SR)))
        if st >= 3 and b % 2 == 1 and ok(g.t(bb, 14)):
            place(drums, kit['kick'], g.t(bb, 14), 0.55)
        for s in range(16):                                  # hats
            th = g.t(bb, s)
            if not ok(th):
                continue
            if st == 0:
                if s % 4 == 2:
                    place(drums, kit['hc'], th, 0.27, 0.15)
            elif st >= 2 and s % 8 == 2:
                place(drums, kit['ho'], th, 0.22, -0.2)
            else:
                place(drums, kit['hc'], th, (0.2, 0.11, 0.31, 0.13)[s % 4] * (1.15 if st >= 3 else 1.0),
                      0.25 if s % 2 else -0.1)
        if st >= 1:                                          # snare/clap on 2 and 4
            for s in (4, 12):
                if ok(g.t(bb, s)):
                    place(drums, kit['snare'], g.t(bb, s), 0.7 if st == 1 else 0.8)
                    place(send, kit['snare'], g.t(bb, s), 0.14)
            if st >= 2 and b % 2 == 1 and ok(g.t(bb, 15)):
                place(drums, kit['snare'], g.t(bb, 15), 0.2)
        if st >= 2:                                          # metallic percussion
            pat = [(3, 0.34, -0.55, 0), (10, 0.3, 0.55, 1)] if b % 2 == 0 else \
                [(6, 0.3, 0.45, 2), (11, 0.27, -0.45, 1), (15, 0.22, 0.2, 0)]
            for s, gg, pn, mi in pat:
                if ok(g.t(bb, s)):
                    place(drums, kit['metal'][mi], g.t(bb, s), gg, pn)
                    place(send, kit['metal'][mi], g.t(bb, s), gg * 0.4, pn)
        for s in range(16):                                  # rolling off-kick bass
            if s % 4 == 0 or not ok(g.t(bb, s)):
                continue
            midi = root + (12 if s % 8 == 7 else 0)
            if s == 15 and b % 4 == 3:
                midi = root + 10
            notes.append((int(round(g.t(bb, s) * SR)) - i_a, int(g.step * SR * 0.9), midi,
                          1.0 if s % 4 == 2 else 0.35))
        for k, (s, semi, ln) in enumerate(MOTIF[b % 4]):     # the motif
            tn = g.t(bb, s)
            if not ok(tn):
                continue
            pn = 0.25 if k % 2 else -0.25
            kind = 'pluckdark' if st == 0 else 'pluck'
            x = synth_note(65 + semi, ln * g.step, kind)
            place(tonal, x, tn, 1.05 if st == 0 else 1.0, pn)
            place(send, x, tn, 0.28, pn)
            if st >= 2:                                      # lead an octave up + dotted-8th echoes
                y = synth_note(77 + semi, ln * g.step, 'lead')
                lg = 0.36 if st == 2 else 0.45
                place(tonal, y, tn, lg, -pn * 0.5)
                place(send, y, tn, lg * 0.45, -pn * 0.5)
                for e, eg in ((3, 0.36), (6, 0.16)):
                    if ok(tn + e * g.step):
                        place(tonal, y, tn + e * g.step, lg * eg, 0.7 if e == 3 else -0.7)
        if st >= 2:                                          # chord pad, pumped by the kick
            dur = min(g.bar, t_cut - g.t(bb)) - 0.02
            if dur > 0.2:
                p = pad(chord + [chord[0] + 12], dur, r, 900.0 if st == 2 else 1500.0, att=0.05, rel=0.06)
                k0 = int(round(g.t(bb) * SR)) - i_a
                pm = pump[k0:k0 + len(p)]
                p[:len(pm)] *= (0.35 + 0.65 * pm)[:, None]
                place(tonal, p[:len(pm)], g.t(bb), 0.3 if st == 2 else 0.34)
                place(send, p[:len(pm)], g.t(bb), 0.08)
        if st >= 3:                                          # off-beat chord stabs
            for s in (6, 14):
                if ok(g.t(bb, s)):
                    sb = pad([c + 12 for c in chord], 0.07, r, lambda t: 800 + 3500 * np.exp(-t / 0.05),
                             q=1.3, att=0.003, rel=0.12)
                    place(tonal, sb, g.t(bb, s), 0.3)
                    place(send, sb, g.t(bb, s), 0.1)
    if notes:
        cut = cut * (1.0 + 0.3 * np.sin(TAU * tarr(n_loc) / (2.0 * g.bar) - np.pi / 2))   # slow filter sweep
        bass = render_bass(notes, n_loc, cut, cut_env=1.4 + 0.8 * (octave > 0), octave=octave) * pump
        add_at(tonal, bass, i_a, 0.52, 0.52)
    if fill and t_cut - t_a > 2 * g.bar:                     # snare roll + reverse crash into the cut
        for k in range(8):
            tf = t_cut - (8 - k) * g.step
            place(drums, kit['snare'], tf, 0.18 + 0.055 * k, 0.1)
            if k % 2 == 1:
                place(drums, kit['tom'][2 - (k // 3) % 3], tf, 0.35, -0.3)
        rc = m_revcrash(r, 1.2)
        place(drums, rc, t_cut - 1.2, 0.22)
    return drums, tonal, send


def chord_hit(r, midis, tau, rel):
    p = pad(midis, 0.3, r, lambda t: 500 + 6000 * np.exp(-t / 0.5), q=1.0, voices=5, det=0.011,
            att=0.004, rel=rel, width=1.0)
    return p * np.exp(-tarr(len(p)) / tau)[:, None]


def render_music(mk, slowmo, N, log):
    """Returns (main, impact) stereo buses and the tempo."""
    t_title, t_eng, t_fk, t_sk = mk['title'], mk['engage'], mk['first_kill'], mk['second_kill']
    t_fc, t_fkill, t_vic, t_end = mk['final_charge'], mk['final_kill'], mk['victory'], mk['end']
    bpm = choose_bpm(t_eng, t_fk)
    gA = Grid(t_eng, bpm)                                    # downbeat on engage
    gB = Grid(t_sk, bpm)                                     # downbeat on second_kill
    kit = make_kit()
    r = rng_for('music')
    main = np.zeros((N, 2))
    imp = np.zeros((N, 2))
    send = np.zeros((N, 2))
    send_imp = np.zeros((N, 2))

    # ---- 1. title -> engage: drone, low pulse, distant metal, riser ---------
    d_len = t_eng - t_title
    if d_len > 0.5:
        sec = np.zeros((N, 2))
        ssend = np.zeros((N, 2))
        dr = pad([29, 41, 48, 56], d_len, rng_for('drone'),
                 lambda t: 160.0 * (1100.0 / 160.0) ** (np.clip(t / d_len, 0, 1) ** 2), q=1.2,
                 att=min(2.0, d_len * 0.4), rel=0.08)
        dr *= (1.0 + 0.15 * np.sin(TAU * 0.4 * tarr(len(dr))))[:, None]
        place(sec, dr, t_title, 0.55)
        place(ssend, dr, t_title, 0.15)
        nb = int(np.floor((d_len - 0.3) / gA.beat))
        for k in range(1, nb + 1):                           # pulse on beats, counted back from engage
            place(sec, kit['ksoft'], t_eng - k * gA.beat, 0.4 + 0.5 * (1.0 - k / (nb + 1.0)))
        for k in range(2, nb, 3):                            # distant metallic hits
            tt = t_eng - k * gA.beat + 2 * gA.step
            pn = -0.6 if k % 2 else 0.6
            place(sec, kit['metal'][k % 4], tt, 0.12, pn)
            place(ssend, kit['metal'][k % 4], tt, 0.3, pn)
        cd = mk['countdown']
        tr0 = max(t_title + 0.3, min(cd[0] if cd else t_eng - 3.0, t_eng - 2.0))
        if t_eng - tr0 > 0.6:                                # riser through the countdown
            rz = m_riser(rng_for('riser/intro'), t_eng - tr0, f_hi=7000.0, octs=1.0)
            place(sec, rz, tr0, 0.5)
            place(ssend, rz, tr0, 0.15)
        for k in range(8):
            place(sec, kit['tom'][k % 3], t_eng - (8 - k) * gA.step, 0.16 + 0.05 * k, 0.4 if k % 2 else -0.4)
        duck = dip_curve(N, list(mk['lands']) + list(cd), 0.45)
        gate = (smooth_gate(N, -1.0, t_eng, 0.001, 0.012) * duck)[:, None]
        main += sec * gate
        send += ssend * gate
    place(imp, m_impact(rng_for('imp/engage')), t_eng, 0.9)
    ch = chord_hit(r, [41, 48, 53, 56, 60], 0.6, 1.4)
    place(imp, ch, t_eng, 0.7)
    place(send_imp, ch, t_eng, 0.25)

    # ---- 2. engage -> first_kill: driving groove, layers stack up ----------
    if t_fk - t_eng > 1.0:
        nA = int(np.ceil((t_fk - t_eng) / gA.bar - 1e-6))
        slen = 4 if nA <= 16 else 8
        dA, tA, sA = build_groove(N, gA, kit, 0, nA, lambda b: min(b // slen, 3), t_fk, tag='A')
        gate = smooth_gate(N, -1.0, t_fk, 0.001, 0.012)[:, None]
        main += (dA + tA) * gate
        send += sA * gate
    # ---- 3. first_kill: hard stop + downlifter, then sparse / tense --------
    place(imp, m_downlifter(rng_for('down/fk'), 2.4), t_fk, 0.6)
    place(imp, m_impact(rng_for('imp/fk'), dur=2.5, sub_tau=0.6), t_fk, 0.45)
    span = t_sk - t_fk
    t_mid = 0.5 * (t_fk + t_sk)
    if span > 2.0:
        sec = np.zeros((N, 2))
        ssend = np.zeros((N, 2))

        def P(t):                                            # build progress 0..1 from the midpoint
            return float(np.clip((t - t_mid) / (t_sk - t_mid), 0.0, 1.0))

        b_first = int(np.ceil((t_fk + min(1.2, span * 0.15) - t_sk) / gB.bar - 1e-6))
        i_a = int(round(t_fk * SR))
        n_loc = max(1, int(round(t_sk * SR)) - i_a)
        notes = []
        for b in range(b_first, 0):
            tb = gB.t(b)
            p0, p1 = P(tb), P(tb + gB.bar)
            if p0 < 0.3:                                     # heartbeat, half-time feel
                for s, gg in ((0, 0.95), (3, 0.6), (8, 0.85), (11, 0.5)):
                    place(sec, kit['ksoft'], gB.t(b, s), gg)
            else:                                            # kick returns, four on the floor
                for s in (0, 4, 8, 12):
                    place(sec, kit['kick'], gB.t(b, s), 0.3 + 0.55 * P(gB.t(b, s)))
            if p1 > 0:                                       # hats creep in
                for s in range(0, 16, 2 if p0 < 0.6 else 1):
                    pp = P(gB.t(b, s))
                    if pp > 0:
                        place(sec, kit['hc'], gB.t(b, s), (0.04 + 0.2 * pp) * (1.0 if s % 4 == 2 else 0.55), 0.2)
                for k, (s, semi, ln) in enumerate(MOTIF[b % 4]):   # motif fades back in
                    pp = P(gB.t(b, s))
                    if pp > 0:
                        x = synth_note(65 + semi, ln * gB.step, 'pluckdark' if pp < 0.6 else 'pluck')
                        place(sec, x, gB.t(b, s), 0.95 * pp ** 0.7, 0.25 if k % 2 else -0.25)
                        place(ssend, x, gB.t(b, s), 0.15 * pp, 0.0)
            if b == -2:
                for s in (4, 12):
                    place(sec, kit['snare'], gB.t(b, s), 0.3)
            if b == -1:                                      # accelerating snare roll
                hits = [0, 2, 4, 6, 8, 9, 10, 11] + [12 + 0.5 * k for k in range(8)]
                for k, s in enumerate(hits):
                    place(sec, kit['snare'], gB.t(b, s), 0.16 + 0.5 * (k / len(hits)) ** 1.5, 0.1)
            if p0 == 0 and (b - b_first) % 2 == 1:           # lonely distant metal
                place(sec, kit['metal'][3], gB.t(b, 6), 0.1, -0.5)
                place(ssend, kit['metal'][3], gB.t(b, 6), 0.22, -0.5)
            if p0 < 0.3:                                     # long filtered bass note (b2 for unease)
                midi = 30 if (b - b_first) % 4 == 3 else 29
                notes.append((int(round(tb * SR)) - i_a, int(gB.bar * SR * 0.98), midi, 0.3))
            else:                                            # pulsing 8ths
                for s in range(0, 16, 2):
                    notes.append((int(round(gB.t(b, s) * SR)) - i_a, int(gB.step * SR * 1.7),
                                  PROG[b % 4][0], 1.0 if s % 4 == 2 else 0.4))
        tl = i_a / SR + tarr(n_loc)
        pr = np.clip((tl - t_mid) / (t_sk - t_mid), 0.0, 1.0)
        cut = np.where(tl < t_mid, 130.0 + 70.0 * np.clip((tl - t_fk) / (t_mid - t_fk), 0, 1),
                       200.0 * (1500.0 / 200.0) ** (pr ** 1.5))
        if notes:
            bass = render_bass(notes, n_loc, cut, cut_env=0.8, drive=1.5, sub=0.6)
            add_at(sec, bass, i_a, 0.5, 0.5)
        up = pad([84, 85, 79], max(0.5, span - 1.3), rng_for('pad/uneasy'), 2600.0, voices=2, det=0.004,
                 att=min(2.5, span * 0.3), rel=0.25)
        up = hp(up, 400.0) * (1.0 + 0.3 * np.sin(TAU * 0.23 * tarr(len(up))))[:, None]
        place(sec, up, t_fk + 0.9, 0.085)
        place(ssend, up, t_fk + 0.9, 0.08)
        d_b = t_sk - t_mid
        sw = pad([53, 56, 60, 65], d_b, rng_for('pad/build'),
                 lambda t: 300.0 * (4000.0 / 300.0) ** (np.clip(t / d_b, 0, 1) ** 2), att=d_b * 0.9, rel=0.02)
        place(sec, sw, t_mid, 0.3)
        d_r = min(2 * gB.bar, d_b)
        place(sec, m_riser(rng_for('riser/build'), d_r, octs=1.0), t_sk - d_r, 0.42)
        place(sec, m_revcrash(r, min(1.2, d_b)), t_sk - min(1.2, d_b), 0.25)
        gate = smooth_gate(N, t_fk, t_sk, 0.02, 0.006)[:, None]
        main += sec * gate
        send += ssend * gate
    # ---- 4. second_kill -> final_charge: the comeback ----------------------
    place(imp, m_impact(rng_for('imp/sk')), t_sk, 0.85)
    ch = chord_hit(r, [41, 48, 53, 56, 60, 65], 0.6, 1.4)
    place(imp, ch, t_sk, 0.7)
    place(send_imp, ch, t_sk, 0.25)
    if t_fc - t_sk > 1.0:
        nB = int(np.ceil((t_fc - t_sk) / gB.bar - 1e-6))
        dB, tB, sB = build_groove(N, gB, kit, 0, nB, lambda b: 3, t_fc, octave=0.5, fill=False, tag='B')
        main += dB * smooth_gate(N, -1.0, t_fc, 0.001, 0.01)[:, None]
        main += tB * smooth_gate(N, -1.0, t_fc + 0.25, 0.001, 0.25)[:, None]
        send += sB * smooth_gate(N, -1.0, t_fc, 0.001, 0.01)[:, None]
    # ---- 5. final_charge -> final_kill: riser, then a hole, then the hit ---
    if t_fc - t_sk > 2.0:
        place(main, m_revcrash(r, 0.8), t_fc - 0.8, 0.22)
    place(imp, m_downlifter(rng_for('down/fc'), 1.2), t_fc, 0.3)
    t_hole = t_fkill - 0.25
    d5 = t_hole - t_fc
    if d5 > 0.4:
        sec = np.zeros((N, 2))
        rz = m_riser(rng_for('riser/final'), d5, f_lo=250.0, f_hi=10000.0, octs=2.0)
        place(sec, rz, t_fc, 1.1)
        pd = pad([36, 48, 55, 58, 61], d5, rng_for('pad/tension'),
                 lambda t: 250.0 * (5000.0 / 250.0) ** (np.clip(t / d5, 0, 1) ** 1.5), voices=3, det=0.01,
                 att=d5 * 0.95, rel=0.01)
        place(sec, pd, t_fc, 0.75)
        tt, iv = t_fc, gB.beat
        while tt < t_hole - 0.05:                            # accelerating pulse
            place(sec, kit['ksoft'], tt, 0.5 + 0.5 * (tt - t_fc) / d5)
            tt += iv
            iv = max(gB.step * 0.5, iv * 0.86)
        gate = smooth_gate(N, t_fc, t_hole, 0.01, 0.04)[:, None]
        main += sec * gate * 0.6
        imp += sec * gate * 0.5                              # this half skips the slow-motion low-pass
        send += sec * gate * 0.2
    place(imp, m_impact(rng_for('imp/final'), dur=4.5, sub_tau=1.3), t_fkill, 1.1)
    ch = chord_hit(r, [29, 41, 48, 53, 56, 60, 65], 1.0, min(3.0, max(0.5, t_vic - t_fkill + 1.0)))
    place(imp, ch, t_fkill, 0.95)
    place(send_imp, ch, t_fkill, 0.4)
    # ---- 6. victory -> end: bVI - bVII - I, slow, weary, decays to nothing --
    Tv = t_end - t_vic
    if Tv > 1.0:
        tc = [t_vic, t_vic + 0.25 * Tv, t_vic + 0.5 * Tv]
        voic = [(37, [56, 61, 65, 68], 77), (39, [58, 63, 67, 70], 79), (41, [53, 60, 65, 69, 72], 81)]
        rv = rng_for('victory')
        for i, (bs, chd, mel) in enumerate(voic):
            last = i == 2
            dur = (t_end - tc[i]) if last else (tc[i + 1] - tc[i])
            tau = max(0.3, (dur - 0.3) / 4.2) if last else 1e9
            p = pad(chd, dur, rv, lambda t: 500.0 + 2300.0 * (1 - np.exp(-t / 0.25)), att=0.1,
                    rel=0.01 if last else 0.45)
            lo = pad([bs, bs - 12] if last else [bs], dur, rv, 320.0, voices=2, det=0.004, att=0.03,
                     rel=0.01 if last else 0.3, width=0.0)
            tt = tarr(len(lo))
            lo += (0.7 * np.sin(TAU * m2f(bs - 12 if last else bs) * tt) * np.minimum(1, tt / 0.02))[:, None] \
                * np.clip((dur - tt) / 0.3, 0, 1)[:, None]
            ld = synth_note(mel, dur if not last else min(dur, 1.6), 'lead')
            dec = np.exp(-tarr(len(p)) / tau)[:, None]
            place(main, p * dec, tc[i], 0.3)
            place(send, p * dec, tc[i], 0.15)
            place(main, lo * np.exp(-tarr(len(lo)) / tau)[:, None], tc[i], 0.27)
            place(main, ld, tc[i], 0.16)
            place(send, ld, tc[i], 0.1)
            place(main, kit['tom'][0], tc[i], 0.5)
            place(main, kit['ksoft'], tc[i], 0.6)
            place(send, kit['tom'][0], tc[i], 0.2)
        cr = m_impact(rng_for('imp/victory'), dur=min(3.0, 0.5 * Tv), sub_tau=0.5)
        place(main, cr, tc[2], 0.3)
        for k, m in enumerate((77, 81, 84, 89)):             # motif echo, now major
            tb = tc[2] + 0.12 * (Tv * 0.5) * (k + 1)
            if tb < t_end - 0.8:
                x = synth_note(m, 0.3, 'bell') * np.exp(-tarr(len(synth_note(m, 0.3, 'bell'))) / max(0.2, tau * 0.8))
                place(main, x, tb, 0.1, 0.4 if k % 2 else -0.4)
                place(send, x, tb, 0.08, 0.0)
    # ---- reverb, pre-impact hole, slow-motion treatment ---------------------
    ir = make_ir('ir/music', 2.4, 0.5, lo=200.0, hi=7000.0, bright=0.7)
    main += 0.9 * convolve_ir(send, ir)
    imp += 0.9 * convolve_ir(send_imp, ir)
    hole = dip_curve(N, [t_hole], 0.97, pre=0.04, hold=0.245, rel=0.004)
    main *= hole[:, None]
    i_h = int(round(t_fkill * SR))
    imp[:i_h] *= hole[:i_h, None]
    m = np.zeros(N)
    for iv in slowmo:
        m = np.maximum(m, smooth_gate(N, iv[0] - 0.075, iv[1] + 0.075, 0.15, 0.15))
    if m.any():
        dark = lp(main, 1000.0, 2)
        main = main * (1.0 - m)[:, None] + dark * (0.75 * m)[:, None]
    return main, imp, bpm


# ----------------------------------------------------------------------------
# input handling
# ----------------------------------------------------------------------------
def get_markers(data, D, log):
    raw = data.get('markers')
    raw = raw if isinstance(raw, dict) else {}
    missing = []

    def num(k, dflt):
        try:
            v = float(raw[k])
            if not np.isfinite(v):
                raise ValueError
            return v
        except (KeyError, TypeError, ValueError):
            missing.append(k)
            return float(dflt)

    def lst(k, dflt):
        try:
            return sorted(float(v) for v in raw[k] if np.isfinite(float(v)))
        except (KeyError, TypeError, ValueError):
            missing.append(k)
            return list(dflt)

    mk = {'title': num('title', 0.0), 'engage': num('engage', 0.112 * D)}
    mk['first_kill'] = num('first_kill', 0.456 * D)
    mk['second_kill'] = num('second_kill', 0.70 * D)
    fkill = num('final_kill', 0.888 * D)
    mk['final_charge'] = num('final_charge', fkill - 2.2)
    mk['final_kill'] = fkill
    mk['victory'] = num('victory', min(fkill + 2.1, 0.5 * (fkill + D)))
    mk['end'] = min(num('end', D), D)
    order = ['title', 'engage', 'first_kill', 'second_kill', 'final_charge', 'final_kill', 'victory', 'end']
    prev = 0.0
    for i, k in enumerate(order):                            # keep them ordered and inside the file
        mk[k] = min(max(mk[k], prev + (0.05 if i else 0.0)), D)
        prev = mk[k]
    eng = mk['engage']
    mk['lands'] = [t for t in lst('lands', []) if 0 <= t <= D]
    mk['countdown'] = [t for t in lst('countdown', [eng - 3.0, eng - 2.0, eng - 1.0]) if mk['title'] <= t < eng]
    if missing:
        log('WARNING: markers missing/invalid, using defaults for: ' + ', '.join(missing))
    return mk


def get_slowmo(data, D):
    out = []
    for iv in data.get('slowmo') or []:
        try:
            a, b = float(iv[0]), float(iv[1])
            s = float(iv[2]) if len(iv) > 2 else 0.25
        except (TypeError, ValueError, IndexError):
            continue
        if b > a and a < D and b > 0:
            out.append((max(a, 0.0), min(b, D), s))
    return out


# ----------------------------------------------------------------------------
# mastering
# ----------------------------------------------------------------------------
def high_shelf(x, fc, gain_db):
    """RBJ high shelf (slope 1)."""
    a_ = 10 ** (gain_db / 40.0)
    w = TAU * fc / SR
    al = np.sin(w) / 2.0 * np.sqrt(2.0)
    c = np.cos(w)
    sq = 2.0 * np.sqrt(a_) * al
    b = np.array([a_ * ((a_ + 1) + (a_ - 1) * c + sq), -2 * a_ * ((a_ - 1) + (a_ + 1) * c), a_ * ((a_ + 1) + (a_ - 1) * c - sq)])
    a = np.array([(a_ + 1) - (a_ - 1) * c + sq, 2 * ((a_ - 1) - (a_ + 1) * c), (a_ + 1) - (a_ - 1) * c - sq])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0)


def soft_clip(x, knee, ceil):
    ax = np.abs(x)
    over = ax > knee
    y = x.copy()
    y[over] = np.sign(x[over]) * (knee + (ceil - knee) * np.tanh((ax[over] - knee) / (ceil - knee)))
    return y


def limiter(x, ceiling, look=0.003, release=0.12):
    """Look-ahead peak limiter (block-rate gain, instant attack via look-ahead, smooth release)."""
    B = 24
    N = x.shape[0]
    nb = (N + B - 1) // B
    pk = np.zeros(nb * B)
    pk[:N] = np.abs(x).max(axis=1)
    g = np.minimum(1.0, ceiling / np.maximum(pk.reshape(nb, B).max(axis=1), 1e-9))
    k = max(2, int(round(look * SR / B)))
    g = minimum_filter1d(g, size=2 * k + 1, mode='nearest')
    c = 1.0 - np.exp(-B / (release * SR))
    env = np.empty(nb)
    e = 1.0
    for i, tg in enumerate(g.tolist()):
        e = tg if tg < e else e + (tg - e) * c
        env[i] = e
    env = uniform_filter1d(env, size=2 * (k - 1) + 1, mode='nearest')
    gs = uniform_filter1d(np.repeat(env, B)[:N], size=B, mode='nearest')
    return x * gs[:, None], gs


TARGET_ST_RMS_DB = -15.0      # 75th percentile of 0.4 s RMS (i.e. typical busy passage) before clip/limit
LEVELLER_THR_DB = -11.5       # sustained level above this is compressed 2.5:1 ahead of the clip/limit stage


def master(mix, t_end, log):
    N = mix.shape[0]
    mix = high_shelf(hp(mix, 28.0, 2), 6500.0, 2.0)          # no DC / infrasonics; a little air
    mid = 0.5 * (mix[:, 0] + mix[:, 1])
    side = 0.5 * (mix[:, 0] - mix[:, 1])
    side = signal.sosfiltfilt(signal.butter(2, 120.0, 'high', fs=SR, output='sos'), side)   # mono sub-bass
    mix = np.stack([mid + side, mid - side], axis=1)
    st = mov_rms(mix, 0.4)
    ref = float(np.percentile(st[::480], 75))
    gain = 10 ** (TARGET_ST_RMS_DB / 20.0) / max(ref, 1e-9)
    mix = bus_compress(mix * gain, thr_db=LEVELLER_THR_DB, ratio=2.5, win=0.1, smooth=0.08)   # tame sustained overs
    ceiling = 10 ** ((PEAK_DBFS - 0.05) / 20.0)
    pre_pk = float(np.abs(mix).max())
    knee = 0.75 * ceiling
    over = float(np.mean(np.abs(mix) > knee))
    clipped = soft_clip(mix, knee, 1.2 * ceiling)
    resid = db(np.sqrt(np.mean((clipped - mix) ** 2) / np.mean(mix ** 2)))
    mix = clipped
    mix, gs = limiter(mix, ceiling)
    t = tarr(N)
    mix = mix * (np.clip((t_end - 1.0 / SR - t) / 0.3, 0.0, 1.0) ** 2)[:, None]   # last 0.3 s -> exact zero
    pk = float(np.abs(mix).max())
    if not np.isfinite(mix).all():
        raise RuntimeError('audio.py: non-finite samples in the mix')
    if pk > ceiling:
        mix = mix * (ceiling / pk)
    log('master: auto gain %+.1f dB, pre-limit peak %+.1f dBFS; soft clip touches %.2f%% of samples '
        '(residual %.1f dB re mix); limiter max GR %.1f dB, mean GR %.2f dB'
        % (db(gain), db(pre_pk), 100.0 * over, resid, -db(gs.min()), -float(np.mean(20 * np.log10(gs)))))
    return mix


MUSIC_GAIN = 0.7
SFX_OVER_MUSIC_DB = -2.5     # combat SFX level (p90 short-term RMS) relative to the un-ducked groove
PRE_IMPACT_SFX_DIP = 0.85     # tails of earlier SFX drop to 15% in the 0.25 s before final_kill
SPARSE_SFX_DB = 3.0           # SFX bus dip after first_kill (back to 0 dB at second_kill)
SFX_GAIN = 1.0
SC_DEPTH = 4.0                # side-chain: music gain = 1 / (1 + SC_DEPTH * sfx_env), floor 0.56 (-5 dB)


def render(data, log=print):
    D = float(data.get('duration') or 0.0)
    if not D > 0:
        raise SystemExit('audio.py: "duration" missing or not positive')
    N = int(round(D * SR))
    mk = get_markers(data, D, log)
    slowmo = get_slowmo(data, D)
    events = [e for e in (data.get('events') or []) if isinstance(e, dict)]
    t0 = time.time()
    hole = (mk['final_kill'] - 0.25, mk['final_kill'], PRE_IMPACT_SFX_DIP)
    dry, hero, snd, ui, counts = render_sfx(events, N, slowmo, log, hole)
    ir = make_ir('ir/arena', 1.2, 0.28, lo=150.0, hi=5500.0, bright=0.8)
    # "chatter" (guns, hits, steps, + all reverb) is levelled; hero moments (explosions, charged lance) are not
    chat = bus_compress(hp(dry + 0.55 * convolve_ir(snd, ir), 32.0), thr_db=-17.0, ratio=3.0)
    hero = hp(hero, 28.0)
    t1 = time.time()
    main, imp, bpm = render_music(mk, slowmo, N, log)
    t2 = time.time()
    # balance: busy combat chatter (90th pct of 0.4 s RMS) is set against the un-ducked groove level
    chat_gain = 1.0
    i0, i1, i2 = (int(mk[k] * SR) for k in ('engage', 'first_kill', 'final_kill'))
    if i1 - i0 > SR and i2 - i0 > SR:
        ref_m = MUSIC_GAIN * float(np.sqrt(np.mean(main[i0:i1] ** 2)))
        p90 = float(np.percentile(mov_rms(chat, 0.4)[i0:i2:480], 90))
        if p90 > 1e-4 and ref_m > 1e-4:
            chat_gain = float(np.clip(ref_m * 10 ** (SFX_OVER_MUSIC_DB / 20.0) / p90, 0.5, 2.8))
    log('sfx chatter bus auto gain %+.1f dB' % db(chat_gain))
    chat *= chat_gain
    t_fk, t_sk = mk['first_kill'], mk['second_kill']
    tt = tarr(N)
    if t_sk - t_fk > 4.0:                                    # battle recedes while the hero is alone
        t_mid = 0.5 * (t_fk + t_sk)
        a = np.clip((tt - t_fk - 0.8) / 1.5, 0.0, 1.0) * np.clip((t_sk - tt) / (t_sk - t_mid), 0.0, 1.0)
        chat *= (10 ** (-SPARSE_SFX_DB * a / 20.0))[:, None]
    world = (chat + hero) * (np.clip((mk['end'] - tt) / 1.2, 0.0, 1.0) ** 1.5)[:, None]   # no SFX tail over the end
    sfx = world + ui
    env = uniform_filter1d(mov_rms(sfx, 0.06), size=n_of(0.18), mode='constant')
    duck = np.maximum(0.56, 1.0 / (1.0 + SC_DEPTH * env))
    mix = MUSIC_GAIN * (main * duck[:, None] + imp) + SFX_GAIN * sfx
    out = master(mix, mk['end'], log)
    log('events: %d used (%s)' % (sum(counts.values()), ', '.join('%s %d' % kv for kv in sorted(counts.items()))))
    log('tempo %.2f BPM, key F minor; sfx %.1f s, music %.1f s, mix+master %.1f s'
        % (bpm, t1 - t0, t2 - t1, time.time() - t2))
    stems = {'music': MUSIC_GAIN * (main * duck[:, None] + imp), 'sfx': SFX_GAIN * sfx}
    return out, stems


def write_wav(path, x):
    pcm = np.round(np.clip(x, -1.0, 1.0) * 32767.0).astype('<i2')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.part'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    os.replace(tmp, path)
    return pcm


def report(pcm, stems, log, step=2.0):
    x = pcm.astype(np.float64) / 32768.0
    log('section RMS dBFS (mix | music | sfx) per %.0f s:' % step)
    n = n_of(step)
    for a in range(0, len(x), n):
        row = [db(np.sqrt(np.mean(x[a:a + n] ** 2)))]
        row += [db(np.sqrt(np.mean(stems[k][a:a + n] ** 2))) for k in ('music', 'sfx')]
        log('  %5.1f-%5.1f s  %6.1f | %6.1f | %6.1f' % (a / SR, min(len(x), a + n) / SR, row[0], row[1], row[2]))
    log('channels RMS L %.1f dBFS, R %.1f dBFS; DC %.5f; last 50 ms peak %d LSB'
        % (db(np.sqrt(np.mean(x[:, 0] ** 2))), db(np.sqrt(np.mean(x[:, 1] ** 2))),
           float(np.abs(x.mean(axis=0)).max()), int(np.abs(pcm[-n_of(0.05):]).max())))
    log('FINAL: %d samples (%.3f s), peak %.2f dBFS, integrated RMS %.2f dBFS'
        % (len(x), len(x) / SR, db(np.abs(pcm).max() / 32768.0), db(np.sqrt(np.mean(x ** 2)))))


# ----------------------------------------------------------------------------
# selftest: a plausible fake match in the real event format
# ----------------------------------------------------------------------------
def fake_events(seed=7):
    r = np.random.default_rng(seed)
    D = 68.0
    mk = {'title': 0.0, 'lands': [3.1, 3.5, 3.9, 4.3], 'countdown': [4.6, 5.6, 6.6], 'engage': 7.6,
          'first_kill': 31.0, 'second_kill': 47.5, 'final_charge': 58.2, 'final_kill': 60.4,
          'victory': 62.5, 'end': 68.0}
    slowmo = [[30.4, 33.0, 0.25], [59.0, 61.5, 0.2]]
    ev = []

    def rate_at(t):
        for a, b, s in slowmo:
            if a <= t < b:
                return s
        return 1.0

    def add(t, typ, gain, pan, dur=None, rate=None):
        e = {'t': round(float(t), 4), 'type': typ, 'gain': round(float(np.clip(gain, 0.0, 1.0)), 3),
             'pan': round(float(np.clip(pan, -1.0, 1.0)), 3), 'rate': rate if rate else rate_at(t)}
        if dur is not None:
            e['dur'] = round(float(dur), 3)
        ev.append(e)

    pans = [-0.6, -0.2, 0.25, 0.65]
    for i, tl in enumerate(mk['lands']):
        add(0.3 + 0.15 * i, 'thruster', 0.55, pans[i], dur=tl - 0.3 - 0.15 * i)
        add(tl, 'land', 0.85, pans[i])
    for tc in mk['countdown']:
        add(tc, 'beep', 0.8, 0.0)
    add(mk['engage'], 'engage', 1.0, 0.0)
    deaths = [mk['final_kill'] + 3.0, mk['first_kill'], mk['second_kill'], mk['final_kill']]
    for m in range(4):
        dist = r.uniform(0.45, 0.95) if m else 0.95          # mech 0 is the hero, near the camera
        pan = pans[m]
        # weapons: bursts of cannon at 9 shots/s, some lance volleys
        t = mk['engage'] + r.uniform(0.3, 1.2)
        heat = 0
        while t < min(deaths[m], mk['final_charge']) - 0.2:
            pan = float(np.clip(pan + r.uniform(-0.15, 0.15), -0.95, 0.95))
            tgt = float(np.clip(-pan + r.uniform(-0.3, 0.3), -1, 1))
            if r.random() < 0.8:
                for _ in range(int(r.integers(8, 22))):
                    if t >= deaths[m]:
                        break
                    add(t, 'cannon', dist * r.uniform(0.75, 1.0), pan)
                    u = r.random()
                    if u < 0.8:
                        typ = 'hit_wall' if u < 0.35 else ('hit_shield' if u < 0.6 else 'hit_hull')
                        add(t + r.uniform(0.06, 0.2) / rate_at(t), typ, r.uniform(0.3, 0.8), tgt)
                    t += (1.0 / 9.0) / rate_at(t)
                heat += 1
            else:
                for _ in range(int(r.integers(1, 4))):
                    add(t, 'lance', dist * r.uniform(0.8, 1.0), pan)
                    add(t + 0.1 / rate_at(t), 'hit_shield' if r.random() < 0.6 else 'hit_hull', r.uniform(0.4, 0.9), tgt)
                    t += 0.4 / rate_at(t)
            if heat >= 4 and r.random() < 0.5:
                add(t, 'overheat', dist * 0.8, pan)
                heat = 0
                t += 1.3 / rate_at(t)
            elif r.random() < 0.25:
                add(t + 0.1, 'reload', dist * 0.7, pan)
            t += r.uniform(0.2, 0.7) / rate_at(t)
        # movement: footsteps, dashes, jumps
        t = mk['engage'] + r.uniform(0.0, 0.4)
        while t < deaths[m] - 0.1 and t < mk['victory']:
            u = r.random()
            if u < 0.86:
                add(t, 'footstep', dist * r.uniform(0.5, 0.8), pans[m] + r.uniform(-0.2, 0.2))
                t += r.uniform(0.38, 0.5) / rate_at(t)
            elif u < 0.93:
                add(t, 'dash', dist * 0.8, pans[m])
                t += 0.7 / rate_at(t)
            else:
                add(t, 'jump', dist * 0.8, pans[m])
                d = r.uniform(0.5, 1.0)
                add(t + 0.15, 'thruster', dist * 0.6, pans[m], dur=d)
                add(t + 0.2 + d, 'land', dist * 0.8, pans[m])
                t += (d + 0.6) / rate_at(t)
    for k, tk in enumerate((mk['first_kill'], mk['second_kill'], mk['final_kill'])):
        pn = (0.3, -0.4, 0.1)[k]
        add(tk - 2.4 - 0.3 * k, 'shield_break', 0.8, pn)
        add(tk, 'explosion_big', 1.0, pn)
        add(tk + 0.3, 'ui_kill', 0.8, 0.0, rate=1.0)
    add(18.2, 'shield_break', 0.7, -0.5)
    for te, pn in ((14.3, -0.7), (24.8, 0.6), (41.2, 0.4), (53.0, -0.3)):
        add(te, 'explosion_small', r.uniform(0.6, 0.9), pn)
    add(33.3, 'ui_alert', 0.8, 0.0)
    add(mk['final_charge'], 'charge', 0.9, 0.0, dur=mk['final_kill'] - 0.15 - mk['final_charge'], rate=0.4)
    add(mk['final_kill'] - 0.15, 'lance_charged', 1.0, 0.0)
    add(mk['victory'], 'ui_victory', 0.9, 0.0)
    add(40.0, 'not_a_real_type', 0.5, 0.0)                   # must be ignored with a warning
    for a, b, _s in slowmo:
        add(a, 'slowmo_in', 0.9, 0.0, rate=1.0)
        add(b - 0.8, 'slowmo_out', 0.8, 0.0, rate=1.0)
    ev = [e for e in ev if 0.0 <= e['t'] < D]
    ev.sort(key=lambda e: e['t'])
    return {'duration': D, 'markers': mk, 'slowmo': slowmo, 'events': ev}


def main(argv):
    t0 = time.time()
    if len(argv) == 2 and argv[0] == '--selftest':
        data = fake_events()
        out = argv[1]
        fake = os.path.join(os.path.dirname(os.path.abspath(out)), 'audio_events_fake.json')
        with open(fake, 'w') as f:
            json.dump(data, f)
        print('selftest: %d fake events -> %s' % (len(data['events']), fake))
    elif len(argv) == 2:
        with open(argv[0]) as f:
            data = json.load(f)
        out = argv[1]
    else:
        print(__doc__)
        return 2
    mix, stems = render(data)
    pcm = write_wav(out, mix)
    report(pcm, stems, print)
    print('wrote %s in %.1f s' % (out, time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
