import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
DUR = 64; SR = 44100; TAU = 2 * np.pi; N_SAMPLES = int(round(DUR * SR))
TB, TW = [0, 32, 40, 46, 64], [0, 32, 33, 34.5, 52.5]  # film time -> watch time: 1x, 1/8x, 1/4x, 1x
WIND = [12, 14, 16, 18]  # 1 s crown strokes, 8 ratchet teeth each (16th notes at 120 BPM)
rng = np.random.default_rng(7)
span = lambda d: np.arange(int(round(d * SR))) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, fc, btype='low'): return lfilter(*butter(2, np.array(fc) / (.5 * SR), btype=btype), x)
mix = np.zeros((2, N_SAMPLES)); wet = np.zeros((2, N_SAMPLES))
def put(x, t0, g=1, pan=.5, rv=.3):
    i = max(0, int(round(t0 * SR))); n = max(0, min(len(x), N_SAMPLES - i))
    if n:
        s = np.array([[1 - pan], [pan]]) * x[:n] * g
        mix[:, i:i+n] += s; wet[:, i:i+n] += s * rv
def click(f, k=1):  # escapement beat: unlock, impulse, drop; k = slow-motion stretch
    t = span(.09 * k); x = 0 * t
    for o, g in (0, .3), (.004, .55), (.011, 1):
        u = np.maximum(t - o * k, 0); e = (t >= o * k) * np.exp(-u * 260 / k ** .6)
        x += g * e * (np.sin(TAU * f / k ** .45 * u) + .5 * np.sin(TAU * 2.3 * f / k ** .45 * u))
    return x + filt(rng.standard_normal(len(t)), [f * .6 / k ** .45, f * 1.6], 'band') * np.exp(-t * 400 / k) * 1.5
def bell(m, d):
    t = span(d); f = hz(m)
    return (np.sin(TAU * f * t) + .45 * np.sin(TAU * 2.76 * f * t) * np.exp(-9 * t) + .2 * np.sin(TAU * 5.4 * f * t) * np.exp(-18 * t)) * np.exp(-t * 5 / d) * np.minimum(t * 400, 1)
def pad(ms, d, fc):
    t = span(d); x = sum(((t * hz(m) * r) % 1 - .5) for m in ms for r in (.996, 1, 1.005))
    return filt(x, fc) * np.minimum(t / 1.2, 1) * np.minimum((d - t) / 1.2, 1) / len(ms)
def bass(m, d):
    t = span(d); f = hz(m)
    return (np.sin(TAU * f * t) + .35 * filt((t * f) % 1 - .5, 500)) * np.exp(-t * 3 / d) * np.minimum(t * 300, 1)
def kick(d=.35, f0=120, f1=42):
    t = span(d); return np.sin(TAU * (f1 * t + (f0 - f1) * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 7 / d * .35 * 7)
def riser(d):
    t = span(d); u = t / d; n = rng.standard_normal(len(t))
    return (filt(n, 900) * (1 - u) + filt(n, 2500, 'high') * u) * u ** 2.5
CH = [(38, 62, 65, 69, 74), (34, 58, 62, 65, 70), (41, 60, 65, 69, 72), (36, 60, 64, 67, 72)]  # Dm Bb F C, 2 bars each
for b in range(31):  # one 2 s bar at a time
    t0 = 2 * b; r, *ch = CH[b // 2 % 4]; slow = 16 <= b < 20
    if b % 2 == 0 and b < 30: put(pad(ch[:3] + [r + 12], 4.6, 500 if slow else 700 + 60 * b), t0, .5 if b < 23 else .8, .5, .5)
    arp = [ch[i % 4] + 12 * (i // 4 % 2) for i in (0, 2, 1, 3, 2, 4, 3, 5)]
    if 2 <= b < 4 or 20 <= b < 23: [put(bell(arp[i] + 12, 1.6), t0 + i * .5 * (1 if b < 20 else .5), .16 + .02 * (b - 20) * (b > 4), .3 + .1 * i % .4) for i in range(4 if b < 20 else 8)]
    if 6 <= b < 16: [put(bell(arp[i % 8] + 12, .7), t0 + i * .25, .13, .35 + .3 * (i % 2)) for i in range(8)]
    if 23 <= b: [put(bell(arp[i % 8] + 12 + 12 * (i % 16 > 11), .5), t0 + i * .125, .11, .25 + .5 * (i % 2)) for i in range(16)]
    if 23 <= b and b % 2 == 0: [put(bell(m + 24, 2.5), t0 + o, .2, .5, .6) for o, m in zip((0, 1, 1.5, 2, 3), (ch[2], ch[3], ch[2], ch[1], ch[2]))]
    if 10 <= b < 16 or 23 <= b:
        [put(bass(r - 12 * (r > 38), .45), t0 + i * .25, .5 if i % 2 == 0 else .3, .5, .05) for i in range(8)]
        [put(kick(), t0 + i * .5, .7 if b >= 23 else .45, .5, .05) for i in range(4)]
    if slow: put(kick(1.8, 70, 30), t0, 1, .5, .4); put(bell(r + 36, 3), t0, .18, .5, .8)
put(riser(4), 8, .25, .5, .5); put(riser(2), 44, .3, .5, .5); put(riser(1), 61, .15, .5, .5)
[put(bell(m, 4), 62, g, p, .8) for m, g, p in ((38, .5, .5), (50, .4, .5), (62, .3, .4), (66, .3, .6), (69, .3, .3), (74, .3, .7), (86, .15, .5))]
put(kick(1.5, 90, 34), 62, .9); put(kick(1.2, 80, 34), 12, .6); put(kick(1.5, 90, 34), 46, .9)
TICKS = np.interp(np.arange(1, 4 * TW[-1]) / 4, TW, TB)  # film time of every beat of the 14400 vph escapement
for n, t in enumerate(TICKS):
    k = 1 / np.interp(t + 1e-6, TB[:-1], [1, .125, .25, 1], right=1) if 32 <= t < 46 else 1
    if t < 63: put(click(3400 if n % 2 else 2700, k), t, (.3 if t < 8 or t > 56 else .22) * k ** .4, .42 + .16 * (n % 2), .15 + .06 * k)
for k, t0 in enumerate(WIND):
    [put(click(5200 + 250 * k + 40 * j, .6), t0 + (j + 1) / 8, .26, .7, .2) for j in range(8)]
ir = rng.standard_normal((2, int(2.2 * SR))) * np.exp(-span(2.2) * 3.2) * np.minimum(span(2.2) * 60, 1)
mix += np.stack([filt(fftconvolve(wet[c], ir[c])[:N_SAMPLES], 6000) for c in (0, 1)]) * .02
mix *= np.minimum(1, (DUR - span(DUR)) / 1.2)
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (mix.T / peak * .56 * 32767).astype(np.int16))  # -5 dBFS: headroom for AAC overshoot
