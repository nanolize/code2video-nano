#!/usr/bin/env python
"""Abyssal Bloom -- procedural stereo underwater soundtrack (pure NumPy/SciPy math).

Act 1 (0-4 s)  : warm low-passed ocean-current swell + shimmering caustic pads (Dmaj9)
Act 2 (4-8 s)  : glassy water-harp pulses + whale-like harmonic glides over a B-minor drone
Act 3 (8-12 s) : deep abyssal chord swell (Dsus4add9 -> D major) resolving gently, fade out
All randomness comes from fixed seeds, so the output is bit-for-bit deterministic.
"""
import sys

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
DUR = 12.0
N = int(SR * DUR)
T = np.arange(N) / SR
XF = 0.7          # act crossfade length (matches the picture)
TAU = 2.0 * np.pi


def sstep(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def lowpass(x, fc, order=2):
    sos = signal.butter(order, fc, btype='low', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=-1)


def highpass(x, fc, order=2):
    sos = signal.butter(order, fc, btype='high', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=-1)


def bandpass(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype='band', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=-1)


def stereo(mono, pan):
    """Equal-power pan, pan in [-1, 1] (scalar or array)."""
    a = (np.asarray(pan) + 1.0) * 0.25 * np.pi
    return np.stack([mono * np.cos(a), mono * np.sin(a)])


def warm_tone(freq, t, detune_cents=5.0, harmonics=6, rolloff=1.6, phase=0.0):
    """Stereo additive tone: slightly detuned L/R copies of a soft harmonic stack."""
    out = np.zeros((2, t.size))
    for ch, sgn in enumerate((-1.0, 1.0)):
        f = freq * 2.0 ** (sgn * detune_cents / 1200.0)
        for h in range(1, harmonics + 1):
            if f * h > 9000:
                break
            out[ch] += np.sin(TAU * f * h * t + phase + 1.7 * h + ch) / h ** rolloff
    return out


def ocean_bed(rng, cutoff, swell_hz, phase):
    """Low-passed brown-noise current with a slow swell, decorrelated in stereo."""
    w = rng.standard_normal((2, N))
    brown = highpass(np.cumsum(w, axis=-1), 18.0)
    brown = lowpass(brown, cutoff, 2)
    brown = 0.75 * brown.mean(axis=0, keepdims=True) + 0.5 * brown      # mostly-mono low end
    brown = highpass(brown, 38.0)
    brown /= np.max(np.abs(brown)) + 1e-9
    swell = 0.55 + 0.45 * np.sin(TAU * swell_hz * T + phase)
    swell2 = 0.55 + 0.45 * np.sin(TAU * swell_hz * 0.63 * T + phase + 1.9)
    return brown * np.stack([swell, swell2])


def act1(rng):
    out = 0.36 * ocean_bed(rng, 300.0, 0.24, -1.2)
    # mid "wash" of the current
    wash = lowpass(highpass(rng.standard_normal((2, N)), 250.0), 1100.0, 2)
    wash *= (0.5 + 0.5 * np.sin(TAU * 0.31 * T + np.array([[0.0], [2.2]]))) * 0.035
    out += wash
    # warm pad: D major 9
    chord = [146.83, 220.00, 277.18, 329.63, 369.99]
    pad = np.zeros((2, N))
    for i, f in enumerate(chord):
        lfo = 0.62 + 0.38 * np.sin(TAU * (0.27 + 0.11 * i) * T + 1.3 * i)
        pad += warm_tone(f, T, detune_cents=6.0, harmonics=5, rolloff=1.8, phase=0.9 * i) * lfo * (0.9 - 0.1 * i)
    pad = lowpass(pad, 1500.0, 2) * 0.085
    out += pad
    # caustic shimmer: high partials flickering like light on the reef
    shim = np.zeros((2, N))
    for i, f in enumerate([1174.66, 1479.98, 1760.00, 2217.46, 2637.02, 2959.96]):
        rate = 4.3 + 1.37 * i
        trem = np.clip(np.sin(TAU * rate * T + 2.1 * i) * np.sin(TAU * (0.41 + 0.07 * i) * T + i), 0.0, 1.0) ** 2
        pan = np.sin(TAU * (0.13 + 0.05 * i) * T + i * 1.1) * 0.8
        shim += stereo(np.sin(TAU * f * T + i) * trem, pan) / (1.0 + 0.35 * i)
    out += shim * 0.040
    return out * sstep(0.0, 1.1, T)[None, :]


def pluck(freq, n, bright=1.0):
    """Glassy 'water-harp' pluck: droplet chirp onset + inharmonic bell partials."""
    t = np.arange(n) / SR
    chirp = 1.0 + 0.035 * np.exp(-t / 0.012)
    ph = TAU * np.cumsum(freq * chirp) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.55)
    s = np.sin(ph) + 0.32 * bright * np.sin(2.0 * ph + 0.4) * np.exp(-t / 0.30)
    s += 0.14 * bright * np.sin(3.01 * ph) * np.exp(-t / 0.16) + 0.07 * np.sin(5.42 * ph) * np.exp(-t / 0.07)
    return s * env


def whale(t0, dur, f_pts, amp):
    """Whale-like call: smooth pitch glide through f_pts with harmonics and vibrato."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    f = np.interp(u, np.linspace(0, 1, len(f_pts)), f_pts)
    f = signal.savgol_filter(f, 8001, 3)
    f *= 1.0 + 0.012 * np.sin(TAU * 5.2 * t) * sstep(0.2, 0.6, u)
    ph = TAU * np.cumsum(f) / SR
    env = np.sin(np.pi * u) ** 1.5
    s = np.sin(ph) + 0.55 * np.sin(2 * ph + 0.5) * (0.5 + 0.5 * np.sin(TAU * 0.8 * t))
    s += 0.28 * np.sin(3 * ph + 1.1) * u + 0.10 * np.sin(4 * ph) * u * u
    out = np.zeros(N)
    i0 = int(t0 * SR)
    m = min(n, N - i0)
    out[i0:i0 + m] = (s * env * amp)[:m]
    return out


def act2(rng):
    out = 0.20 * ocean_bed(rng, 200.0, 0.19, 0.6)
    # twilight drone: B minor (B2 + F#3 + D4)
    drone = np.zeros((2, N))
    for i, f in enumerate([123.47, 185.00, 293.66]):
        lfo = 0.6 + 0.4 * np.sin(TAU * (0.21 + 0.09 * i) * T + 2.0 * i)
        drone += warm_tone(f, T, detune_cents=7.0, harmonics=4, rolloff=2.0, phase=i) * lfo * (1.0 - 0.25 * i)
    out += lowpass(drone, 900.0, 2) * 0.075
    # water-harp arpeggio (B minor pentatonic / add9), ping-ponging across the stereo field
    scale = [493.88, 587.33, 739.99, 880.00, 987.77, 1108.73, 1318.51, 1479.98]
    harp = np.zeros((2, N))
    step = 0.25
    k = 0
    t0 = 3.75
    pattern = [0, 2, 4, 3, 5, 2, 6, 4, 1, 3, 5, 7, 4, 2, 5, 3, 0, 4]
    while t0 < 8.3:
        note = scale[pattern[k % len(pattern)]]
        if k % 4 == 3:
            note *= 0.5
        n = int(1.6 * SR)
        i0 = int((t0 + 0.012 * rng.standard_normal()) * SR)
        m = min(n, N - i0)
        vel = 0.55 + 0.45 * rng.random()
        pan = 0.75 * (1 if k % 2 == 0 else -1) * (0.6 + 0.4 * rng.random())
        harp[:, i0:i0 + m] += stereo(pluck(note, n, bright=vel)[:m] * vel, pan)
        k += 1
        t0 += step if k % 6 else step * 2.0
    # dotted-eighth ping-pong echo
    dly = int(0.375 * SR)
    echo = np.zeros_like(harp)
    echo[0, dly:] = harp[1, :-dly] * 0.42
    echo[1, dly:] = harp[0, :-dly] * 0.42
    echo[0, 2 * dly:] += harp[0, :-2 * dly] * 0.20
    echo[1, 2 * dly:] += harp[1, :-2 * dly] * 0.20
    out += (harp + echo) * 0.105
    # whale-like harmonic glides
    w1 = whale(4.35, 2.3, [196.0, 233.0, 330.0, 311.0, 247.0], 0.11)
    w2 = whale(6.20, 2.1, [165.0, 147.0, 123.5, 185.0, 220.0], 0.10)
    w1 = lowpass(w1, 1400.0, 2)
    w2 = lowpass(w2, 1200.0, 2)
    out += stereo(w1, -0.45 + 0.5 * sstep(4.35, 6.65, T)) + stereo(w2, 0.5 - 0.6 * sstep(6.2, 8.3, T))
    return out


def act3(rng):
    out = 0.26 * ocean_bed(rng, 140.0, 0.16, 2.4)
    res = sstep(9.9, 10.9, T)                      # suspension -> resolution
    swell = sstep(7.6, 9.7, T) * (0.82 + 0.18 * np.sin(TAU * 0.23 * T))
    chord = np.zeros((2, N))
    # sustained roots / fifth
    for f, a, hmc in ((36.71, 1.00, 3), (73.42, 0.85, 5), (110.00, 0.55, 5), (220.00, 0.30, 4)):
        chord += warm_tone(f, T, detune_cents=5.0, harmonics=hmc, rolloff=1.7) * a
    # sus4 -> major third (G3 -> F#3) and add9 -> root (E4 -> D4): the gentle resolution
    for f_a, f_b, a in ((196.00, 185.00, 0.42), (329.63, 293.66, 0.26), (392.00, 369.99, 0.14)):
        chord += warm_tone(f_a, T, 6.0, 4, 1.9) * a * (1.0 - res) + warm_tone(f_b, T, 6.0, 4, 1.9) * a * res
    chord = lowpass(chord, 520.0 + 900.0 * sstep(8.0, 10.5, T).mean(), 2)
    out += chord * swell[None, :] * 0.115
    # sub-bass beating like a distant pressure wave
    sub = np.sin(TAU * 36.71 * T) * (0.6 + 0.4 * np.sin(TAU * 0.35 * T)) * swell
    out += np.stack([sub, sub]) * 0.085
    # resonant airy texture tuned to the chord
    air = rng.standard_normal((2, N))
    tex = bandpass(air, 280.0, 300.0, 2) + 0.7 * bandpass(air, 430.0, 450.0, 2) + 0.5 * bandpass(air, 580.0, 600.0, 2)
    out += tex * swell[None, :] * 0.055
    # two soft glass chimes land on the resolution
    for t0, f, pan, a in ((10.35, 587.33, -0.4, 0.060), (10.80, 880.00, 0.4, 0.045), (11.15, 739.99, 0.0, 0.035)):
        n = int(1.5 * SR)
        i0 = int(t0 * SR)
        m = min(n, N - i0)
        out[:, i0:i0 + m] += stereo(pluck(f, n, 0.6)[:m] * a, pan)
    return out


def reverb(x, rng, seconds=2.6, wet=0.30):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((2, n)) * np.exp(-t / 0.75)[None, :]
    ir = lowpass(ir, 3200.0, 1)
    ir[:, :int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[None, :]
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    wet_sig = np.stack([signal.fftconvolve(x[c], ir[c])[:N] for c in range(2)])
    return x + wet * wet_sig


def synth():
    stems = [act1(np.random.default_rng(1101)), act2(np.random.default_rng(2202)), act3(np.random.default_rng(3303))]
    # equal-power crossfades centred on the act boundaries
    x1 = sstep(4.0 - XF / 2, 4.0 + XF / 2, T)
    x2 = sstep(8.0 - XF / 2, 8.0 + XF / 2, T)
    g1 = np.cos(0.5 * np.pi * x1)
    g2 = np.sin(0.5 * np.pi * x1) * np.cos(0.5 * np.pi * x2)
    g3 = np.sin(0.5 * np.pi * x2)
    mix = stems[0] * g1 + stems[1] * g2 + stems[2] * g3
    mix = reverb(mix, np.random.default_rng(4404))
    mix = highpass(mix, 24.0, 2)
    mix = lowpass(mix, 9000.0, 2)                  # underwater: no harsh top end
    mix /= np.max(np.abs(mix)) + 1e-9
    mix = np.tanh(mix * 1.6) / np.tanh(1.6)        # gentle glue saturation
    env = sstep(0.0, 0.08, T) * (1.0 - sstep(DUR - 0.62, DUR - 0.01, T))
    mix *= env[None, :] * 0.89
    return mix


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'out/audio.wav'
    mix = synth()
    pcm = np.round(np.clip(mix.T, -1.0, 1.0) * 32767.0).astype('<i2')
    wavfile.write(path, SR, pcm)


if __name__ == '__main__':
    main()
