import numpy as np
from functools import lru_cache
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
DUR = 66; SR = 44100; FPS = 60; TAU = 2 * np.pi; N_SAMPLES = int(round(DUR * SR)); BAR = 2  # 120 BPM, 4/4
rng = np.random.default_rng(11)
span = lambda d: np.arange(int(round(d * SR))) / SR
noise = lambda d: rng.standard_normal(int(round(d * SR)))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, fc, btype='low'): return lfilter(*butter(2, np.asarray(fc) / (.5 * SR), btype=btype), x)
def saw(m, d, det=.1): t = span(d); return sum(2 * ((hz(m + s) * t + p) % 1) - 1 for s, p in ((det, 0), (-det, .4), (0, .7))) / 3
sweep = lambda f: np.sin(TAU * np.cumsum(f) / SR)
@lru_cache(None)
def pluck(m): return filt(saw(m, .5) * np.exp(-span(.5) * 9), 4500)
@lru_cache(None)
def bass(m, d):
    t = span(d); x = saw(m, d, .05) + .5 * np.sin(TAU * hz(m) * t); lo = filt(x, 180)
    return (lo + np.exp(-t * 12) * (filt(x, 1500) - lo)) * np.minimum(t * 200, 1) * np.minimum((d - t) * 60, 1)
@lru_cache(None)
def pad(ch, d): t = span(d); return filt(sum(saw(m, d, .14) for m in ch), 1800) * np.minimum(t / .5, 1) * np.minimum((d - t) / .4, 1)
@lru_cache(None)
def lead(m, d):
    t = span(d); p = hz(m) * (t + 2e-4 * np.sin(TAU * 5.5 * t))
    return filt(2 * (p % 1) + 2 * (p * 1.007 % 1) - 2, 4500) * np.minimum(t * 60, 1) * np.minimum((d - t) * 25, 1) * .5
def hat(o): t = span(.3 if o else .06); return filt(noise(len(t) / SR), 8000, 'high') * np.exp(-t * (12 if o else 70))
def riser(d): x = span(d) / d; return (filt(noise(d), 2500, 'high') * .5 + sweep(150 * 8 ** x) * .25) * x ** 2
def boom(): t = span(2.5); return sweep(38 + 60 * np.exp(-t * 6)) * np.exp(-t * 2) + filt(noise(2.5), 6000, 'high') * np.exp(-t * 2.5) * .4
CH = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]; RB = [33, 29, 36, 31]  # Am F C G
MEL = [(0, 1.5, 76), (1.5, .5, 74), (2, 2, 72), (4, 1.5, 69), (5.5, .5, 72), (6, 2, 77), (8, 1, 79), (9, 1, 76), (10, 1, 74), (11, 1, 72),
       (12, 1.5, 74), (13.5, .5, 71), (14, 2, 74)]  # beat, beats, midi over the 4-bar cycle

def make(spd, dist, alt, pan, cuts):  # per-frame car speed, camera-car distance, camera altitude, car pan (-1..1); shot starts (s)
    B = {k: np.zeros((2, N_SAMPLES)) for k in 'paldf'}  # pad+bass, arp, lead, drums, fx
    duck = np.ones(N_SAMPLES)
    def put(x, t0, g=1, pan=.5, b='p'):
        i = max(0, int(round(t0 * SR))); n = max(0, min(len(x), N_SAMPLES - i))
        if n: B[b][0, i:i + n] += x[:n] * g * (1 - pan); B[b][1, i:i + n] += x[:n] * g * pan
    t = span(.4); K = sweep(45 + 130 * np.exp(-t * 30)) * np.exp(-t * 8); t = span(.3)
    SN = filt(noise(.3), 1500, 'high') * (np.exp(-t * 14) + .35 * (t < .2)) + np.sin(TAU * 190 * t) * np.exp(-t * 25)
    for b in range(32):
        t0 = b * BAR; ch = CH[b % 4]; sec = b // 4; full = sec in (2, 3, 6, 7); roll = b in (7, 23, 27)
        for pn in (.15, .85): put(pad(ch, BAR + .3), t0 + pn * .014, .22, pn)
        if sec == 4: put(bass(RB[b % 4], 1.9), t0, .5)
        for q in range(16):  # 16th-note grid
            t = t0 + q * .125
            if (full or sec == 5 or b in (6, 7)) and q % 4 == 0:
                put(K, t, .8, .5, 'd'); i = int(t * SR); duck[i:i + len(K)] = np.minimum(duck[i:i + len(K)], 1 - .6 * np.exp(-span(.4) / .1))
            if roll and (q % 2 == 0 or q >= 8): put(SN, t, .12 + .03 * q, .5, 'd')
            elif (full or b == 22) and q % 8 == 4: put(SN, t, .5, .5, 'd')
            if full or sec in (4, 5) and q % 2 == 0: put(hat(q % 4 == 2), t, .15 if q % 2 else .24, .62, 'd')
            if sec not in (0, 4) and q % 2 == 0: put(bass(RB[b % 4] + 12 * (q in (4, 10, 14)), .22), t, .42 * min(1, .4 + .15 * (b - 4)))
            if sec not in (0, 4) or b >= 2 and q % 4 == 0: put(pluck(ch[q % 3] + 12 * (q // 3 % 2) + 12), t, .5, .3 + .4 * (q % 2), 'a')
        for bt, d, m in MEL:
            if bt // 4 == b % 4 and sec in (3, 4, 7): put(lead(m + 12 * (sec == 7), d * .5 - .02), t0 + bt % 4 * .5, .36 if sec == 4 else .5, .5, 'l')
    put(pad((57, 60, 64, 69, 76), 2), 64, .3); put(bass(33, 1.9), 64, .5)
    ts = np.arange(N_SAMPLES) / SR; I = lambda a: np.interp(ts, np.arange(len(a)) / FPS, a)
    rn = I(np.clip((710 - alt) / 120, 0, 1)); cl = I(np.clip(1.3 - abs(alt - 825) / 100, 0, 1))  # under / inside the cloud deck
    for t0, d in ((14, 2), (46, 2), (53, 3)): put(riser(d), t0, .5, .5, 'f')
    for t0 in (16, 48, 56, 64, np.argmax(alt < 715) / FPS): put(boom(), t0, .6, .5, 'f')
    # engine: harmonic stack whose pitch follows speed, with Doppler from the camera-relative radial velocity
    vr = np.gradient(dist) * FPS
    for c in cuts: vr[max(int(c * FPS) - 1, 0):int(c * FPS) + 1] = 0
    ph = TAU * np.cumsum((36 + .8 * I(spd)) / (1 + I(np.clip(vr, -170, 170)) / 340)) / SR
    eng = filt(sum(a * np.sin(h * ph + p) for h, a, p in ((1, .5, 0), (2, .7, 1), (3, .5, 2), (4, .35, .5), (6.02, .3, 3), (9.05, .25, 1), (12.1, .15, 2))) * (1 + .25 * np.sin(TAU * 31 * ts)), [70, 3500], 'band')
    eng = (eng + filt(noise(DUR), [900, 5000], 'band') * (.25 + I(spd) / 150)) * I(np.clip(14 / (dist + 10), 0, 1)) * .5
    p = I(.5 + .35 * pan); B['f'] += eng * np.stack([1 - p, p])
    for c in (0, 1):  # rain under the clouds, wind above and inside them
        B['f'][c] += filt(noise(DUR), [1800, 9000], 'band') * rn * (.05 + .06 * I(np.exp(-alt / 40))) + filt(noise(DUR), 500) * (.12 * (1 - rn) + .2 * cl) * (.5 + I(spd) / 200)
    m = (B['a'] + B['l']).sum(0) * .5; n = int(.375 * SR)  # ping-pong echo on arp + lead
    for k in range(1, 6): B['a'][k % 2, k * n:] += m[:-k * n] * .45 ** k
    mus = (B['p'] + B['a'] + B['l'] * .8) * duck + B['d']
    mus += np.stack([fftconvolve(c, noise(2.2) * np.exp(-span(2.2) * 3))[:N_SAMPLES] for c in B['p'] * .5 + B['a'] * .6 + B['l'] * .8 + B['d'] * .2]) * .004
    mus = mus * (1 - .85 * cl) + filt(mus, 500) * .85 * cl  # muffled inside the clouds
    mix = filt(np.tanh((mus + B['f']) * 1.1) * np.minimum(ts / .5, 1) * np.clip((DUR - .1 - ts) / 1.6, 0, 1), 12000)
    peak = float(np.max(np.abs(mix)))
    assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
    wavfile.write('build/audio.wav', SR, (mix.T / peak * .6 * 32767).astype(np.int16))  # -4.4 dBFS: AAC overshoots soft-clipped drum hits, decoded peak measures -2.9 dBFS
