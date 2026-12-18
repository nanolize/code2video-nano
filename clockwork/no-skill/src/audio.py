"""Synthesised soundtrack (numpy only).  75 BPM; every escapement tick comes from the
simulation's tick list, so tick sounds, drums and picture share one clock:
  quarter-speed section -> ticks on the beats, half speed -> eighths, real time -> sixteenths."""
import os
import sys
import wave
import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *
import sim

SR = 48000
N = int(round(DUR * SR))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(2024)

NOTE = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'Bb': 10, 'B': 11}


def hz(name):
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + 12 * (o + 1) - 69) / 12.0)


class Bus:
    def __init__(self):
        self.b = np.zeros((N, 2))

    def add(self, sig, t, gain=1.0, pan=0.0):
        i = int(round(t * SR))
        if i >= N:
            return
        if i < 0:
            sig = sig[-i:]
            i = 0
        n = min(len(sig), N - i)
        if n <= 0:
            return
        if sig.ndim == 1:
            l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            self.b[i:i + n, 0] += sig[:n] * gain * l * 1.4142
            self.b[i:i + n, 1] += sig[:n] * gain * r * 1.4142
        else:
            self.b[i:i + n] += sig[:n] * gain


def lp(x, fc, order=2):
    sos = signal.butter(order, fc / (SR / 2), 'low', output='sos')
    return signal.sosfilt(sos, x, axis=0)


def hp(x, fc, order=2):
    sos = signal.butter(order, fc / (SR / 2), 'high', output='sos')
    return signal.sosfilt(sos, x, axis=0)


def bp(x, f0, f1, order=2):
    sos = signal.butter(order, [f0 / (SR / 2), f1 / (SR / 2)], 'band', output='sos')
    return signal.sosfilt(sos, x, axis=0)


def adsr(n, a, d, s, r):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na, endpoint=False)
    nd = min(nd, n - na)
    e[na:na + nd] = np.linspace(1, s, nd, endpoint=False)
    nr = min(nr, n)
    e[n - nr:] *= np.linspace(1, 0, nr)
    return e


def saw(f, dur, fc=3000.0, detune=0.0, vib=0.0, phase=0.0):
    """Band-limited additive saw with a gentle low-pass roll-off."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f * 2 ** (detune / 1200.0)
    ph = 2 * np.pi * f * t + phase
    if vib:
        ph = ph + vib * f / 5.5 * np.sin(2 * np.pi * 5.5 * t)
    K = int(min(28, 9000 // f))
    out = np.zeros(n)
    for k in range(1, K + 1):
        out += np.sin(k * ph) / k / (1 + (k * f / fc) ** 2)
    return out * 0.6


# ---------------------------------------------------------------- escapement ticks
def tick_sound(rate, kind):
    st = float(np.clip(rate ** -0.5, 0.75, 2.0))       # slow motion -> longer and deeper
    fs = 1.0 / st
    n = int(0.11 * st * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(50 + kind)
    base = np.array([2650.0, 3900.0, 5600.0, 7900.0]) * (1.0 if kind == 0 else 0.87) * fs
    amps = np.array([1.0, 0.8, 0.55, 0.3])
    decs = np.array([0.0075, 0.005, 0.0035, 0.0025]) * st
    body = np.zeros(n)
    for f, a, d in zip(base, amps, decs):
        body += a * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / d)
    nz = hp(r.standard_normal(n), 2500 * fs) * np.exp(-t / (0.0016 * st))
    hit = body + 0.7 * nz
    thock = np.sin(2 * np.pi * (210.0 if kind == 0 else 170.0) * fs * t) * np.exp(-t / (0.022 * st)) * 0.55
    out = np.zeros(n + int(0.15 * SR))
    if rate < 1.5:
        g_unlock, g_imp = 0.011 / rate, 0.005 / rate    # unlock -> impulse -> drop/lock
        pre = min(g_unlock, 0.06)
        o0 = int((0.07 - pre) * SR)
        o1 = int((0.07 - min(g_imp, 0.03)) * SR)
        out[o0:o0 + n] += 0.10 * hit
        out[o1:o1 + n] += 0.17 * hit
    o2 = int(0.07 * SR)
    out[o2:o2 + n] += hit + thock * (1.0 if rate < 1.5 else 0.3)
    return out, 0.07


def ticks_track(bus_dry):
    tv, idx, rate = sim.tick_events()
    cache = {}
    for t, i, r in zip(tv, idx, rate):
        key = (int(round(np.log2(max(r, 0.2)) * 4)), int(i % 2))
        if key not in cache:
            cache[key] = tick_sound(2 ** (key[0] / 4.0), key[1])
        s, off = cache[key]
        g = 1.0 if r < 1.5 else r ** -0.55
        # level per section: sparse slow ticks are featured, sixteenths sit in the groove
        if r < 0.3:
            g *= 1.0
        elif r < 0.7:
            g *= 0.8
        elif r < 1.5:
            g *= 0.62 if t > T_REAL else 0.8
            if t > T_REAL and int(round(t / 0.2)) % 4 == 0:
                g *= 1.25                                   # accent on the beat
        pan = 0.18 if i % 2 else -0.18
        bus_dry.add(s, t - off, g * 0.5, pan)
    return tv, rate


def ratchet_clicks(bus):
    ck = sim.click_events()
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    for j, tc in enumerate(ck):
        r = np.random.default_rng(900 + j)
        f = 1.0 + 0.04 * r.standard_normal()
        prog = (tc - 10.4) / 8.8
        s = (np.sin(2 * np.pi * 2100 * f * (1 + 0.25 * prog) * t) * np.exp(-t / 0.006)
             + 0.6 * np.sin(2 * np.pi * 3350 * f * t) * np.exp(-t / 0.004)
             + 0.5 * hp(r.standard_normal(n), 3000) * np.exp(-t / 0.0015)
             + 0.5 * np.sin(2 * np.pi * 420 * t) * np.exp(-t / 0.012))
        bus.add(s, tc, 0.20 * (0.8 + 0.2 * r.random()), 0.25 + 0.1 * r.standard_normal())
    # crown strokes: soft mechanical "zip" under each stroke
    for (t0, du, ang) in sim.wind_strokes():
        m = int((du + 0.05) * SR)
        e = np.sin(np.linspace(0, np.pi, m)) ** 1.5
        z = bp(rng.standard_normal(m), 500, 1800) * e
        bus.add(z, t0, 0.05, 0.3)


# ---------------------------------------------------------------- instruments
def kick():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    f = 42 + 85 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.16) + 0.25 * hp(rng.standard_normal(n), 1500) * np.exp(-t / 0.004)


def snare():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    nz = bp(rng.standard_normal(n), 900, 6500) * np.exp(-t / 0.075)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05)
    return 0.8 * nz + 0.5 * tone


def hat(dec=0.02):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000, 4) * np.exp(-t / dec)


def boom(dur=2.6, f0=62.0, f1=30.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.25)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.33))
    return s + 0.3 * lp(rng.standard_normal(n), 300) * np.exp(-t / 0.08)


def crash(dur=2.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 3500, 2) * np.exp(-t / (dur * 0.28)) * (1 - np.exp(-t / 0.002))


def bell(f, dur=2.4, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    idx = 2.2 * bright * np.exp(-t / 0.18) + 0.25
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * 3.5 * f * t)) * np.exp(-t / (dur * 0.3))
    s += 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (dur * 0.18))
    return s * (1 - np.exp(-t / 0.0015))


def pluck(f, dur=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.5), (3, 0.33), (4, 0.2), (5, 0.12)):
        s += a * np.sin(2 * np.pi * k * f * t) * np.exp(-t / (0.16 / k ** 0.7))
    return s * (1 - np.exp(-t / 0.002))


def riser(dur, power=2.2):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    cents = [300, 600, 1200, 2400, 4800, 8000]
    for j, fc in enumerate(cents):
        w = np.exp(-((u * (len(cents) - 1) - j) / 0.9) ** 2)
        out += bp(nz, fc * 0.7, fc * 1.4) * w
    return out * u ** power


CH = {
    'Dm': ['D2', 'D3', 'A3', 'D4', 'F4', 'A4'], 'Dm9': ['D2', 'D3', 'A3', 'E4', 'F4', 'A4'],
    'Bb': ['Bb1', 'Bb2', 'F3', 'Bb3', 'D4', 'F4'], 'F': ['F2', 'F3', 'C4', 'F4', 'A4', 'C5'],
    'C': ['C2', 'C3', 'G3', 'C4', 'E4', 'G4'], 'Gm': ['G1', 'G2', 'D3', 'G3', 'Bb3', 'D4'],
    'Asus': ['A1', 'A2', 'E3', 'A3', 'D4', 'E4'], 'A': ['A1', 'A2', 'E3', 'A3', 'C#4', 'E4'],
    'D': ['D2', 'D3', 'A3', 'D4', 'F#4', 'A4'],
}
# (start beat, beats, chord) -- 4 beats per bar, 21 bars
PROG = [(0, 12, 'Dm9'), (12, 4, 'Bb'), (16, 4, 'Gm'), (20, 2, 'Asus'), (22, 2, 'A'),
        (24, 4, 'Dm'), (28, 4, 'Bb'), (32, 4, 'C'),
        (36, 4, 'Dm'), (40, 4, 'Bb'), (44, 4, 'Gm'),
        (48, 4, 'Dm'), (52, 4, 'F'), (56, 2, 'C'), (58, 2, 'A'),
        (60, 4, 'Dm'), (64, 4, 'Bb'), (68, 4, 'F'), (72, 4, 'C'),
        (76, 2, 'Gm'), (78, 2, 'Asus'), (80, 4, 'D')]


def chord_at(beat):
    for (b0, nb, c) in PROG:
        if b0 <= beat < b0 + nb:
            return c
    return 'D'


def section_gain(t, pts):
    return float(np.interp(t, [p[0] for p in pts], [p[1] for p in pts]))


def build():
    dry, wet = Bus(), Bus()       # wet goes through the reverb
    drums, tick_bus = Bus(), Bus()

    # ---------------- pad
    pad_env = [(0, 0.0), (2.5, 0.75), (9.6, 0.8), (19.2, 1.0), (28.8, 0.9), (38.4, 0.85), (48, 1.0), (60.8, 1.0), (64, 0.9), (67.2, 0.7)]
    for (b0, nb, c) in PROG:
        t0, du = b0 * BEAT, nb * BEAT + 0.9
        notes = CH[c]
        for j, nm in enumerate(notes[1:]):
            f = hz(nm)
            for v, det in enumerate((-7, 0, 6)):
                s = saw(f, du, fc=1500 + 900 * (t0 > 47), detune=det + 2 * j, phase=rng.uniform(0, 6.28))
                s *= adsr(len(s), 0.7, 0.3, 0.85, 1.1)
                g = 0.045 * section_gain(t0 + 0.5, pad_env) / (1 + 0.25 * j)
                wet.add(s, t0, g, pan=(-0.7, 0.0, 0.7)[v] * (0.5 + 0.1 * j))
                dry.add(s, t0, g * 0.6, pan=(-0.7, 0.0, 0.7)[v] * (0.5 + 0.1 * j))
    # ---------------- sub / bass
    for (b0, nb, c) in PROG:
        f = hz(CH[c][0])
        t0 = b0 * BEAT
        if t0 < 9.5:
            s = np.sin(2 * np.pi * f * np.arange(int((nb * BEAT + 0.5) * SR)) / SR)
            s *= adsr(len(s), 1.5, 0.1, 1.0, 1.5)
            dry.add(s, t0, 0.11)
        elif t0 < T_REAL - 0.01 or t0 >= 60.79:
            du = nb * BEAT
            n = int((du + 0.3) * SR)
            tt = np.arange(n) / SR
            s = (np.sin(2 * np.pi * f * tt) + 0.35 * lp(saw(f * 2, du + 0.3, fc=500), 400)) * adsr(n, 0.05, 0.3, 0.8, 0.35)
            dry.add(s, t0, 0.17 if t0 >= T_SLOW - 0.01 else 0.13)
        else:                                           # climax: eighth-note bass line
            for e in range(nb * 2):
                ff = f * (2.0 if e % 4 == 3 else 1.0)
                s = (np.sin(2 * np.pi * ff * np.arange(int(0.42 * SR)) / SR) + 0.5 * lp(saw(ff * 2, 0.42, fc=700), 600)) * adsr(int(0.42 * SR), 0.008, 0.12, 0.6, 0.08)
                dry.add(s, t0 + e * BEAT / 2, 0.19)

    # ---------------- bells: music-box motif (intro, breakdown, final)
    motif = [(1.0, 'A5'), (2.5, 'F5'), (4.0, 'D5'), (5.0, 'E5'), (6.5, 'A5'), (8.0, 'D6'), (9.5, 'A5'), (10.5, 'F5')]
    for (b, nm) in motif:
        wet.add(bell(hz(nm)), b * BEAT, 0.085, pan=0.3 * np.sin(b))
        dry.add(bell(hz(nm)), b * BEAT, 0.03, pan=0.3 * np.sin(b))
    for (b, nm) in [(76.0, 'D6'), (77.0, 'Bb5'), (78.0, 'A5'), (79.0, 'E5'), (79.5, 'G5')]:
        wet.add(bell(hz(nm)), b * BEAT, 0.09, pan=0.25 * np.sin(b))
    for nm, g in (('D5', 0.12), ('A5', 0.1), ('F#6', 0.07), ('D6', 0.1), ('D4', 0.1)):
        wet.add(bell(hz(nm), 3.4), 80 * BEAT, g)
        dry.add(bell(hz(nm), 3.4), 80 * BEAT, g * 0.5)
    # escapement section: sparse plucked answer on the off-beats
    for bar in range(9, 12):
        c = CH[chord_at(bar * 4)]
        for k, (b, deg) in enumerate([(1.5, 3), (2.5, 4), (3.5, 5), (3.75, 4)]):
            f = hz(c[deg]) * 2
            wet.add(pluck(f, 0.9), (bar * 4 + b) * BEAT, 0.07, pan=0.4 * (-1) ** k)
            dry.add(pluck(f, 0.9), (bar * 4 + b) * BEAT, 0.05, pan=0.4 * (-1) ** k)
    # ---------------- arpeggio: eighths in the balance section, sixteenths in the climax
    for beat8 in range(48 * 2, 60 * 2):
        b = beat8 / 2.0
        c = CH[chord_at(b)]
        deg = [2, 3, 4, 5, 4, 3, 4, 5][beat8 % 8]
        g = 0.05 * section_gain(b * BEAT, [(38.4, 0.5), (44, 0.9), (48, 1.0)])
        wet.add(pluck(hz(c[deg]) * 2), b * BEAT, g, pan=0.5 * (-1) ** beat8)
        dry.add(pluck(hz(c[deg]) * 2), b * BEAT, g, pan=0.5 * (-1) ** beat8)
    for beat16 in range(60 * 4, 76 * 4):
        b = beat16 / 4.0
        c = CH[chord_at(b)]
        deg = [2, 4, 3, 5, 4, 5, 3, 4, 2, 4, 3, 5, 4, 5, 4, 3][beat16 % 16]
        g = 0.05 * (1.2 if beat16 % 4 == 0 else 0.85)
        wet.add(pluck(hz(c[deg]) * 2, 0.35), b * BEAT, g * 0.8, pan=0.6 * (-1) ** beat16)
        dry.add(pluck(hz(c[deg]) * 2, 0.35), b * BEAT, g, pan=0.6 * (-1) ** beat16)
    # ---------------- lead strings
    def lead(nm, b, beats, g=0.08):
        f = hz(nm)
        du = beats * BEAT + 0.25
        s = sum(saw(f * o, du, fc=2600, detune=d, vib=0.004, phase=rng.uniform(0, 6.28)) for o, d in ((1, -6), (1, 6), (0.5, 0), (2, 3)))
        s = s * adsr(len(s), 0.14, 0.2, 0.85, 0.3)
        wet.add(s, b * BEAT, g * 0.8)
        dry.add(s, b * BEAT, g * 0.5)
    for (b, beats, nm) in [(48, 4, 'A4'), (52, 4, 'C5'), (56, 2, 'E5'), (58, 2, 'E5')]:
        lead(nm, b, beats, 0.035)
    for (b, beats, nm) in [(60, 2, 'F5'), (62, 1, 'E5'), (63, 1, 'D5'), (64, 2, 'D5'), (66, 2, 'F5'),
                           (68, 2, 'A5'), (70, 1, 'G5'), (71, 1, 'F5'), (72, 2, 'E5'), (74, 1, 'G5'), (75, 1, 'C6'),
                           (76, 2, 'Bb5'), (78, 2, 'A5')]:
        lead(nm, b, beats, 0.075 if b < 76 else 0.045)
    lead('D5', 80, 3.5, 0.05)
    lead('F#5', 80, 3.5, 0.05)
    lead('A5', 80, 3.5, 0.05)

    # ---------------- drums
    K, Sn = kick(), snare()
    for beat in range(36, 48):                      # escapement: a deep kick with ticks 1 and 3
        if beat % 2 == 0:
            drums.add(K, beat * BEAT, 0.42)
    for beat in range(48, 60):                      # balance: kick 1,3 + soft hat on eighths
        if beat % 2 == 0:
            drums.add(K, beat * BEAT, 0.46)
        if beat % 4 == 2 and beat >= 52:
            drums.add(Sn, beat * BEAT, 0.12)
        for e in (0, 1):
            drums.add(hat(0.012), (beat + e / 2) * BEAT, 0.035 + 0.02 * e, pan=0.3)
    for beat in range(60, 76):                      # tourbillon: full groove
        pos = beat % 4
        if pos in (0, 2):
            drums.add(K, beat * BEAT, 0.6)
        if pos in (1, 3):
            drums.add(Sn, beat * BEAT, 0.3)
            wet.add(Sn, beat * BEAT, 0.07)
        if pos == 3:
            drums.add(K, (beat + 0.75) * BEAT, 0.4)
        for s16 in range(4):
            drums.add(hat(0.010 if s16 % 2 else 0.018), (beat + s16 / 4) * BEAT, 0.03 + 0.015 * (s16 == 2), pan=-0.35)
    for s16 in range(8):                            # fill into the climax
        drums.add(Sn, (58 + s16 / 4) * BEAT, 0.06 + 0.03 * s16)
    for s16 in range(8):                            # fill into the final chord
        drums.add(Sn, (78 + s16 / 4) * BEAT, 0.04 + 0.022 * s16)
    # ---------------- impacts, risers, whooshes
    for t, g in ((T_REL, 0.5), (T_REAL, 0.5), (T_END_TICK, 0.55)):
        dry.add(boom(), t, g)
        wet.add(crash(), t, 0.11)
        dry.add(crash(), t, 0.05)
    dry.add(boom(1.8, 50, 28), T_SLOW, 0.4)
    r = riser(3.2)
    wet.add(r, T_REL - 3.2, 0.05)
    r = riser(2.4)
    wet.add(r, T_REAL - 2.4, 0.07)
    r = riser(3.2, 3.0)
    wet.add(r, T_END_TICK - 3.2, 0.055)
    n = int(1.6 * SR)                               # dive through the dial
    w = bp(rng.standard_normal(n), 250, 2200) * np.exp(-((np.arange(n) / SR - 0.8) / 0.33) ** 2)
    wet.add(w, 8.95, 0.14)
    # time-lapse: rising / falling tone that follows the watch rate
    tt = np.arange(int((T_SLOW - T_REL) * SR)) / SR + T_REL
    rate = np.maximum(sim.rate_of_t(tt), 0.25)
    fz = 55.0 * rate ** 0.42
    ph = 2 * np.pi * np.cumsum(fz) / SR
    amp = np.clip((rate - 1.2) / 30.0, 0, 1) ** 0.5
    whine = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * amp
    wet.add(whine, T_REL, 0.035)
    dry.add(whine, T_REL, 0.03)

    ratchet_clicks(tick_bus)
    ticks_track(tick_bus)

    # ---------------- reverb + mix
    n_ir = int(2.6 * SR)
    t_ir = np.arange(n_ir) / SR
    ir = np.stack([rng.standard_normal(n_ir), rng.standard_normal(n_ir)], 1) * np.exp(-t_ir / 0.55)[:, None]
    ir = lp(ir, 5200)
    ir[:int(0.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    send = wet.b + 0.20 * tick_bus.b + 0.12 * drums.b
    rev = np.stack([signal.fftconvolve(send[:, c], ir[:, c])[:N] for c in range(2)], 1)
    bed = hp(dry.b + 0.72 * rev + drums.b, 24)
    # ticks get their own soft ceiling, so the lock hit keeps its edge over the unlock and
    # impulse clicks and is never ducked by the music
    tk = 0.6 * np.tanh(0.74 * tick_bus.b / 0.6)
    # slow limiter on the music bed only (booms): 40 ms hold + 20 ms smoothing, no overshoot
    g = np.minimum(1.0, 1.0 / np.maximum(np.abs(bed).max(1), 1e-9))
    g = uniform_filter1d(minimum_filter1d(g, int(0.04 * SR)), int(0.02 * SR))
    # master fades
    t = np.arange(N) / SR
    fade = np.clip(t / 1.2, 0, 1) * np.clip((DUR - 0.05 - t) / 2.2, 0, 1) ** 1.3
    mix = (bed * g[:, None] + tk) * fade[:, None]
    mix = np.tanh(1.25 * mix)                         # soft clip: no pumping, transients stay in place
    mix *= 10 ** (-4.0 / 20) / np.abs(mix).max()      # WAV peak -4 dBFS (AAC adds overshoot)
    return mix, dict(dry=dry.b, rev=rev, drums=drums.b, ticks=tick_bus.b)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'audio.wav')
    mix, stems = build()
    pcm = np.int16(np.round(np.clip(mix, -1, 1) * 32767))
    with wave.open(out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out, 'peak dBFS %.2f' % (20 * np.log10(np.abs(mix).max())))
    secs = [(0, 9.6), (9.6, 19.2), (19.2, 28.8), (28.8, 38.4), (38.4, 48), (48, 60.8), (60.8, 67.2)]
    print('RMS dBFS per section:   mix | ' + ' | '.join(stems.keys()))
    for a, b in secs:
        sl = slice(int(a * SR), int(b * SR))
        row = ['%6.1f' % (20 * np.log10(np.sqrt((mix[sl] ** 2).mean()) + 1e-9))]
        row += ['%6.1f' % (20 * np.log10(np.sqrt((s[sl] ** 2).mean()) + 1e-9)) for s in stems.values()]
        print('  %5.1f-%5.1f  ' % (a, b) + ' | '.join(row))


if __name__ == '__main__':
    main()
