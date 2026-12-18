import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter
DUR = 12; SR = 44100; TAU = 2 * np.pi; N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(7)
span = lambda d: np.arange(int(round(d * SR))) / SR
saw = lambda m, t, det=0: 2 * ((440 * 2 ** ((m - 69) / 12) * (1 + det) * t) % 1) - 1
def filt(x, fc, btype='low'): return lfilter(*butter(2, np.array(fc) / (.5 * SR), btype=btype), x)
mix = np.zeros((2, N_SAMPLES))
def put(x, t0, g=1, pan=.5):
    i = max(0, int(round(t0 * SR))); n = max(0, min(len(x), N_SAMPLES - i))
    if n: mix[0, i:i+n] += x[:n] * g * (1 - pan); mix[1, i:i+n] += x[:n] * g * pan
T = span(DUR)
A, F, C, G = (33, 57, 60, 64), (29, 53, 57, 60), (36, 55, 60, 64), (31, 55, 59, 62)
CH = [A] * 6 + [F, F, A, F, C, G]  # one chord per second: act1 | act2 | act3
rain = rng.standard_normal((2, N_SAMPLES))
mix += (filt(rain, [2500, 9000], 'band') * .5 + filt(rain, 250) * 1.2) * np.interp(T, [0, .6, 4, 5, DUR], [0, .3, .3, .1, .1])
t = span(.25); hat = filt(rng.standard_normal(len(t)), 7000, 'high') * np.exp(-60 * t)
snare = filt(rng.standard_normal(len(t)), [1500, 6000], 'band') * np.exp(-18 * t) + np.sin(TAU * 180 * t) * np.exp(-25 * t)
kick = np.sin(TAU * (45 * t + 4 * (1 - np.exp(-30 * t)))) * np.exp(-9 * t)
for k in range(48):  # 8th-note grid, 120 BPM
    t0 = k * .25; ch = CH[k // 4]; act = k // 16
    put(filt(saw(ch[0], t) + saw(ch[0], t, .006), 320) * np.exp(-5 * t), t0, .5)
    if act:
        put(hat, t0, .12 + .1 * (k % 2), .65)
        if k % 2 == 0: put(kick, t0, .8)
        if k % 4 == 2: put(snare, t0, .5 if act == 1 else .25, .45)
    if act == 1:
        for j in range(2):  # 16th arp + ping-pong echo
            i = 2 * k + j; x = filt(saw(ch[1 + i % 3] + 12 + 12 * (i // 3 % 2), t), 3200) * np.exp(-10 * t)
            put(x, t0 + j * .125, .3, .3 + .4 * (i % 2)); put(x, t0 + j * .125 + .1875, .1, .7 - .4 * (i % 2))
    if act == 2:
        c = span(.9); m = 81 + rng.choice([0, 3, 5, 7, 10, 12, 15])
        put((np.sin(TAU * 440 * 2 ** ((m - 69) / 12) * c) + .3 * np.sin(TAU * 1214 * 2 ** ((m - 69) / 12) * c)) * np.exp(-6 * c), t0, .1, rng.random())
        if k % 4 == 0:
            p = span(1.25); env = np.minimum(p / .12, 1) * np.minimum((1.25 - p) / .25, 1)
            for pan, det in (0, .004), (1, -.004):
                put(filt(sum(saw(n + o, p, det * s) for n in ch[1:] for o in (0, 12) for s in (1, -.5)), 2200) * env, t0, .07, pan)
mix *= np.interp(T, [0, .05, DUR - .6, DUR], [0, 1, 1, 0])
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (mix.T / max(peak, 1) * .88 * 32767).astype(np.int16))
