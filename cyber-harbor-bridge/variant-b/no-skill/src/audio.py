#!/usr/bin/env python3
"""Procedural synthwave soundtrack for CYBER HARBOR BRIDGE (12.0 s, 44.1 kHz stereo).

Act 1 (0-4 s)  : dark rain ambience + warm analog bass pulse, riser into the cut
Act 2 (4-8 s)  : driving 16th-note arpeggio lead, four-on-the-floor kick, snare, hats
Act 3 (8-12 s) : wide triumphant super-saw pad chords + shimmering drone chimes, fade out
Deterministic: fixed RNG seed, no external assets.
"""
import sys, wave
import numpy as np
from scipy import signal

SR = 44100
DUR = 12.0
N = int(SR * DUR)
BEAT = 0.5                      # 120 BPM -> every act is exactly 8 beats
rng = np.random.default_rng(20261217)
t_all = np.arange(N) / SR


def midi(n):
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


def polyblep_saw(freq, n, phase0=0.0):
    dt = freq / SR
    ph = (phase0 + dt * np.arange(n)) % 1.0
    y = 2.0 * ph - 1.0
    a = ph < dt
    x = ph[a] / dt
    y[a] -= x + x - x * x - 1.0
    b = ph > 1.0 - dt
    x = (ph[b] - 1.0) / dt
    y[b] -= x * x + x + x + 1.0
    return y


def polyblep_square(freq, n, phase0=0.0):
    return polyblep_saw(freq, n, phase0) - polyblep_saw(freq, n, phase0 + 0.5)


def lp(x, fc, order=2):
    sos = signal.butter(order, min(fc, SR * 0.45), btype='low', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def hp(x, fc, order=2):
    sos = signal.butter(order, fc, btype='high', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def bp(x, f1, f2, order=2):
    sos = signal.butter(order, [f1, f2], btype='band', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def env_ad(n, a, d, curve=1.0):
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-np.maximum(t - a, 0) / d * curve)
    return e


def fade_edges(x, n_in=32, n_out=256):
    x = x.copy()
    n_in = min(n_in, len(x)); n_out = min(n_out, len(x))
    x[:n_in] *= np.linspace(0, 1, n_in)
    x[-n_out:] *= np.linspace(1, 0, n_out)
    return x


class Bus:
    def __init__(self):
        self.buf = np.zeros((N, 2))

    def add(self, sig, t0, gain=1.0, pan=0.0):
        """sig mono (n,) or stereo (n,2); pan in [-1,1] (equal power)."""
        i0 = int(round(t0 * SR))
        if i0 >= N:
            return
        n = min(len(sig), N - i0)
        if sig.ndim == 1:
            th = (pan + 1) * np.pi / 4
            self.buf[i0:i0 + n, 0] += sig[:n] * gain * np.cos(th)
            self.buf[i0:i0 + n, 1] += sig[:n] * gain * np.sin(th)
        else:
            self.buf[i0:i0 + n] += sig[:n] * gain


dry = Bus()      # drums / bass (little reverb)
mus = Bus()      # melodic parts (sidechained in act 2)
amb = Bus()      # ambience
rev = Bus()      # reverb send

# ---------------------------------------------------------------- ambience: rain over the harbor
noise = rng.standard_normal((N, 2))
rain_hi = bp(noise, 2500, 9000) * 0.5 + hp(noise, 6000) * 0.25
rain_lo = lp(rng.standard_normal((N, 2)), 400) * 1.2
swell = 0.8 + 0.2 * np.sin(2 * np.pi * 0.23 * t_all)[:, None]
rain_env = np.interp(t_all, [0, 0.5, 3.6, 4.2, 7.8, 8.3, 11.3, 12.0], [0.0, 1.0, 1.0, 0.42, 0.42, 0.55, 0.5, 0.0])[:, None]
amb.buf += (rain_hi * 0.16 + rain_lo * 0.10) * swell * rain_env
# individual droplets
for _ in range(260):
    t0 = rng.uniform(0.1, 11.6)
    f = rng.uniform(1800, 5200)
    n = int(SR * 0.03)
    tt = np.arange(n) / SR
    drop = np.sin(2 * np.pi * (f + 2500 * tt / 0.03) * tt) * np.exp(-tt / 0.006)
    amb.add(drop, t0, 0.035 * rng.uniform(0.3, 1.0) * float(np.interp(t0, [0, 4, 4.2, 12], [1, 1, 0.45, 0.45])), rng.uniform(-1, 1))
# distant low thunder-like swell at the open
n = int(SR * 3.5); tt = np.arange(n) / SR
rumble = lp(rng.standard_normal(n), 70, 4) * np.minimum(tt / 0.4, 1) * np.exp(-tt / 1.2)
amb.add(rumble, 0.0, 2.2, 0.0)

# ---------------------------------------------------------------- instruments
def kick(gain=1.0, length=0.36, punch=1.0):
    n = int(SR * length); tt = np.arange(n) / SR
    f = 46 + 120 * np.exp(-tt / 0.028) * punch
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-tt / 0.16)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-tt / 0.004) * 0.25
    return fade_edges(np.tanh((body + click) * 1.6) * gain, 8, 400)


def snare(gain=1.0, length=0.34, big=False):
    n = int(SR * length); tt = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * 186 * tt) + 0.6 * np.sin(2 * np.pi * 331 * tt)) * np.exp(-tt / 0.07)
    nz = bp(rng.standard_normal(n), 900, 9000) * np.exp(-tt / (0.16 if big else 0.085))
    if big:   # gated-reverb flavour
        gate = np.where(tt < 0.22, 1.0, np.exp(-(tt - 0.22) / 0.02))
        nz = nz * 0.7 + bp(rng.standard_normal(n), 500, 6000) * gate * 0.45
    return fade_edges((tone * 0.55 + nz * 0.9) * gain, 8, 300)


def hat(gain=1.0, open_=False):
    n = int(SR * (0.22 if open_ else 0.06)); tt = np.arange(n) / SR
    nz = hp(rng.standard_normal(n), 7500, 4) * np.exp(-tt / (0.07 if open_ else 0.014))
    return fade_edges(nz * gain, 4, 100)


def bass_note(note, length, cutoff=700.0, drive=1.0):
    n = int(SR * length); f = midi(note)
    raw = polyblep_saw(f, n) * 0.6 + polyblep_square(f * 0.5, n) * 0.35 + np.sin(2 * np.pi * f * np.arange(n) / SR) * 0.5
    dark = lp(raw, 180)
    bright = lp(raw, cutoff, 3)
    e_f = np.exp(-np.arange(n) / SR / 0.09)
    e_a = env_ad(n, 0.004, length * 0.9, 0.7)
    return fade_edges(np.tanh((dark + (bright - dark) * e_f) * drive) * e_a, 16, 350)


def lead_note(note, length, cutoff=3600.0):
    n = int(SR * length); f = midi(note)
    raw = polyblep_saw(f * 1.004, n, 0.1) + polyblep_saw(f * 0.996, n, 0.6) + 0.5 * polyblep_square(f * 2.0, n, 0.3)
    y = lp(raw, cutoff, 2)
    return fade_edges(y * env_ad(n, 0.003, length * 0.55, 1.0) * 0.4, 16, 300)


def supersaw(notes, length, cutoff_env, attack=0.25, release=0.5, voices=7):
    n = int(SR * length)
    out = np.zeros((n, 2))
    for note in notes:
        f = midi(note)
        for v in range(voices):
            det = 2 ** ((v - (voices - 1) / 2) * 0.085 / 12 * 2)
            pan = (v / (voices - 1)) * 2 - 1
            s = polyblep_saw(f * det, n, rng.uniform())
            th = (pan * 0.9 + 1) * np.pi / 4
            out[:, 0] += s * np.cos(th); out[:, 1] += s * np.sin(th)
    out /= (len(notes) * voices) ** 0.5
    lo, hi = cutoff_env
    a = lp(out, lo, 2); b = lp(out, hi, 2)
    mix = np.linspace(0, 1, n)[:, None] ** 0.8
    y = a + (b - a) * mix
    tt = np.arange(n) / SR
    e = np.minimum(tt / attack, 1.0) * np.minimum((length - tt) / release, 1.0).clip(0, 1)
    return y * e[:, None]


def chime(note, length=1.6):
    n = int(SR * length); f = midi(note); tt = np.arange(n) / SR
    y = np.zeros(n)
    for ratio, amp, dec in [(1.0, 1.0, 0.55), (2.0, 0.35, 0.35), (2.76, 0.28, 0.22), (5.4, 0.16, 0.12), (8.93, 0.07, 0.06)]:
        if f * ratio < SR * 0.45:
            y += amp * np.sin(2 * np.pi * f * ratio * tt + rng.uniform(0, 6.28)) * np.exp(-tt / dec)
    return fade_edges(y * np.minimum(tt / 0.002, 1.0), 8, 400)


def riser(length, f0=400, f1=9000, gain=1.0):
    n = int(SR * length); tt = np.arange(n) / SR
    nz = rng.standard_normal((n, 2))
    out = np.zeros((n, 2))
    K = 24
    for k in range(K):       # block-wise sweeping band-pass
        a, b = int(n * k / K), int(n * (k + 1) / K)
        fc = f0 * (f1 / f0) ** ((k + 0.5) / K)
        seg = bp(nz[max(0, a - 2000):b], fc * 0.7, min(fc * 1.4, SR * 0.45))
        out[a:b] = seg[-(b - a):]
    return out * (tt / length)[:, None] ** 2.2 * gain


def impact(gain=1.0):
    n = int(SR * 2.4); tt = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-tt / 0.08)) / SR) * np.exp(-tt / 0.55)
    crash = hp(rng.standard_normal((n, 2)), 3500) * np.exp(-tt / 0.6)[:, None] * 0.35
    out = crash + (np.tanh(sub * 1.5) * 0.9)[:, None]
    return out * gain


# ---------------------------------------------------------------- ACT 1 : rain ambience + warm analog bass pulse
A1, E2, F1, G1, C2, A2 = 33, 40, 29, 31, 36, 45
seq1 = [A1] * 8 + [A1] * 4 + [F1, F1, G1, G1]
for i, nt in enumerate(seq1):
    t0 = i * 0.25
    prog = i / 15.0
    g = 0.34 + 0.22 * prog
    acc = 1.0 if i % 2 == 0 else 0.72
    dry.add(bass_note(nt, 0.24, cutoff=260 + 900 * prog ** 1.5, drive=1.2), t0, g * acc, 0.0)
    if i % 4 == 0:
        dry.add(bass_note(nt - 12 if nt > 30 else nt, 0.45, cutoff=160), t0, 0.22, 0.0)
# heartbeat kick enters softly
for b in range(8):
    dry.add(kick(0.30 + 0.05 * b, punch=0.6), b * BEAT, 1.0, 0.0)
# dark pad (A minor) swelling
pad1 = supersaw([45, 52, 57, 60], 4.3, (220, 900), attack=1.8, release=0.5)
mus.add(pad1, 0.0, 0.26); rev.add(pad1, 0.0, 0.22)
# riser + snare roll into the cut
r1 = riser(1.3, 500, 9000, 0.17); amb.add(r1, 2.7); rev.add(r1, 2.7, 0.5)
for k in range(8):
    dry.add(snare(0.10 + 0.045 * k, 0.12), 3.5 + k * 0.0625, 1.0, 0.1)

# ---------------------------------------------------------------- ACT 2 : driving arp + drums
chords2 = [(4.0, [57, 60, 64], A1), (5.0, [57, 60, 64], A1), (6.0, [53, 57, 60], F1), (7.0, [55, 59, 62], G1)]
dry.add(impact(0.55), 4.0)
for b in range(8):
    t0 = 4.0 + b * BEAT
    dry.add(kick(0.95), t0, 1.0, 0.0)
    if b % 2 == 1:
        s = snare(0.62, 0.36, big=True)
        dry.add(s, t0, 1.0, 0.05); rev.add(s, t0, 0.22)
for i in range(32):
    t0 = 4.0 + i * 0.125
    if i % 4 == 2:
        dry.add(hat(0.26, True), t0, 1.0, 0.25)
    else:
        dry.add(hat(0.17 if i % 2 == 0 else 0.10), t0, 1.0, -0.2 if i % 2 else 0.2)
for k in range(8):      # fill into act 3
    dry.add(snare(0.16 + 0.05 * k, 0.11), 7.5 + k * 0.0625, 1.0, -0.1)
arp_pat = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 4, 3, 2, 1]
for (t0c, tri, root) in chords2:
    tones = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[0] + 24, tri[1] + 24]
    for i in range(8):
        t0 = t0c + i * 0.125
        j = int(round((t0 - 4.0) / 0.125))
        # bass: octave-jumping sixteenths
        bn = root + (12 if i % 4 == 2 else 0)
        dry.add(bass_note(bn, 0.12, cutoff=1500, drive=1.5), t0, 0.50 if i % 2 == 0 else 0.40, 0.0)
        # lead arp with ping-pong delay
        nt = tones[arp_pat[j % 16]]
        prog = (t0 - 4.0) / 4.0
        ln = lead_note(nt, 0.20, cutoff=2400 + 3200 * prog)
        pan = -0.35 if j % 2 == 0 else 0.35
        mus.add(ln, t0, 0.42, pan); rev.add(ln, t0, 0.16, pan)
        mus.add(ln, t0 + 0.375, 0.17, -pan * 2); mus.add(ln, t0 + 0.75, 0.08, pan * 2)
    pd = supersaw(tri, 1.08, (700, 1800), attack=0.03, release=0.12, voices=5)
    mus.add(pd, t0c, 0.16); rev.add(pd, t0c, 0.08)
r2 = riser(1.2, 700, 11000, 0.20); amb.add(r2, 6.8); rev.add(r2, 6.8, 0.5)

# ---------------------------------------------------------------- ACT 3 : triumphant pads + drone chimes
imp = impact(0.95); dry.add(imp, 8.0); rev.add(imp, 8.0, 0.25)
pads3 = [(8.0, 2.05, [48, 55, 60, 64, 67, 74], C2), (10.0, 1.05, [53, 60, 65, 69, 72, 79], F1 + 12), (11.0, 1.0, [48, 55, 60, 64, 67, 72, 76], C2)]
for (t0, ln_, notes, root) in pads3:
    p = supersaw(notes, ln_ + 0.25, (1300, 5200), attack=0.05, release=0.3)
    mus.add(p, t0, 0.40); rev.add(p, t0, 0.30)
    for i in range(int(round(ln_ / 0.25))):
        dry.add(bass_note(root, 0.24, cutoff=900, drive=1.3), t0 + i * 0.25, 0.44 if i % 2 == 0 else 0.30, 0.0)
for b, kind in enumerate(['k', 'h', 's', 'h', 'k', 'k', 's', 'h']):
    t0 = 8.0 + b * BEAT
    if kind == 'k':
        dry.add(kick(0.9, 0.42), t0, 1.0, 0.0)
    if kind == 's':
        s = snare(0.72, 0.42, big=True); dry.add(s, t0, 1.0, 0.0); rev.add(s, t0, 0.35)
    dry.add(hat(0.13), t0, 1.0, 0.2); dry.add(hat(0.20, True), t0 + 0.25, 1.0, -0.2)
penta = [84, 86, 88, 91, 93, 96, 98, 100]
chime_seq = [0, 3, 2, 5, 4, 7, 5, 3, 1, 4, 3, 6, 5, 7, 4, 2, 0, 3, 5, 7, 6, 4, 5, 3, 2, 4, 3, 5, 7, 5, 4, 7]
for i, k in enumerate(chime_seq):
    t0 = 8.0 + i * 0.125
    nt = penta[k] - (2 if (10.0 <= t0 < 11.0 and penta[k] % 12 == 4) else 0)   # E -> D colour over the F chord... keeps it consonant
    c = chime(nt, 1.4)
    pan = float(np.sin(i * 1.7))
    g = 0.085 if i % 2 == 0 else 0.055
    mus.add(c, t0, g, pan * 0.8); rev.add(c, t0, g * 1.6, -pan * 0.8)

# ---------------------------------------------------------------- mix
tm = t_all % BEAT
duck2 = 1.0 - 0.55 * np.exp(-tm / 0.11)
duck = np.where((t_all >= 4.0) & (t_all < 8.0), duck2, 1.0)
duck = np.where(t_all >= 8.0, 1.0 - 0.30 * np.exp(-(t_all % 1.0) / 0.16), duck)
mus.buf *= duck[:, None]

# reverb: exponentially decaying stereo noise IR
ir_n = int(SR * 2.2); it = np.arange(ir_n) / SR
ir = rng.standard_normal((ir_n, 2)) * np.exp(-it / 0.55)[:, None]
ir = hp(lp(ir, 7000), 250)
ir /= np.sqrt((ir ** 2).sum(axis=0)).max()
send = rev.buf + mus.buf * 0.18 + amb.buf * 0.10
wet = np.stack([signal.fftconvolve(send[:, c], ir[:, c])[:N] for c in range(2)], axis=1)

mix = dry.buf * 0.95 + mus.buf * 1.0 + amb.buf * 1.0 + wet * 0.55
mix = hp(mix, 24)
# master fades: in over 0.25 s, out over the final 0.6 s (matches picture fade to black)
g = np.interp(t_all, [0, 0.25, 11.4, 11.97, 12.0], [0, 1, 1, 0, 0])
g = np.where(t_all > 11.4, np.cos(np.clip((t_all - 11.4) / 0.57, 0, 1) * np.pi / 2) ** 2, g)
mix *= g[:, None]
peak = np.abs(mix).max()
mix = np.tanh(mix / peak * 1.6) / np.tanh(1.6) * 0.89
pcm = np.round(np.clip(mix, -1, 1) * 32767).astype('<i2')

out = sys.argv[1] if len(sys.argv) > 1 else 'out/audio.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f'[audio] wrote {out}: {N / SR:.2f}s stereo {SR} Hz, peak {np.abs(mix).max():.3f}')
