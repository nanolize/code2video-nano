"""Procedural soundtrack: wind, rain, sea, wave impacts, thunder, fog horn and a low score.
Everything is synthesised with numpy/scipy from the same timeline as the picture.
Usage: audio.py work/events.json work/audio.wav"""
import sys, os, json, wave
import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

SR = 48000
N = int(TL.DUR * SR)
T = np.arange(N) / SR
rng = np.random.default_rng(2026)


def white(n=N):
    return rng.standard_normal(n)


def colored(beta, n=N):
    """1/f^beta noise."""
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    X *= f ** (-beta / 2.0)
    x = np.fft.irfft(X, n)
    return x / (np.abs(x).max() + 1e-9)


def bp(x, lo, hi, order=2):
    if lo <= 0:
        sos = signal.butter(order, hi, 'lowpass', fs=SR, output='sos')
    elif hi >= SR / 2 - 1:
        sos = signal.butter(order, lo, 'highpass', fs=SR, output='sos')
    else:
        sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def lfo(rate, n=N, lo=0.0, hi=1.0):
    """slow random modulation in [lo, hi] with spectral content below `rate` Hz (cubic spline through random knots)."""
    from scipy.interpolate import CubicSpline
    dur = n / SR
    m = max(6, int(dur * rate * 2) + 6)
    knots = np.linspace(-1.0 / rate, dur + 1.0 / rate, m)
    x = CubicSpline(knots, rng.random(m))(np.arange(n) / SR)
    x = (x - x.min()) / (x.max() - x.min() + 1e-9)
    return lo + (hi - lo) * x


def smooth_avg(x, k):
    from scipy.ndimage import uniform_filter1d
    return uniform_filter1d(x, size=k, mode='nearest')


def curve(keys):
    ts = [k[0] for k in keys]; vs = [k[1] for k in keys]
    return np.interp(T, ts, vs)


def tl(fn):
    """sample a timeline function at 100 Hz and interpolate."""
    tt = np.arange(0, TL.DUR + 0.01, 0.01)
    return np.interp(T, tt, [fn(x) for x in tt])


def pan(x, p):
    """p in [-1, 1] -> stereo (equal power)."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], -1)


def place(buf, x, t0):
    i = int(t0 * SR)
    if i >= N:
        return
    if i < 0:
        x = x[-i:]; i = 0
    n = min(len(x), N - i)
    buf[i:i + n] += x[:n]


def reverb(x, secs=2.6, wet=0.3, lp=3500.0):
    n = int(secs * SR)
    out = np.zeros_like(x)
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / (secs / 6.0))
        ir = bp(ir, 0, lp)
        ir[:int(0.012 * SR)] *= 0.0
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, ch] = signal.fftconvolve(x[:, ch], ir)[:len(x)]
    return x * (1 - wet) + out * wet


storm = tl(TL.storm)
rain_amt = tl(TL.rain_amt)
# per-shot proximity curves (smoothed across the cuts)
def shot_curve(vals, ramp=0.25):
    keys = []
    for (a, b), v in zip(TL.SHOTS, vals):
        keys += [(a + ramp, v), (b - ramp, v)]
    return curve(keys)


def make_wind():
    out = np.zeros((N, 2))
    gust = lfo(0.22, lo=0.45, hi=1.0) * lfo(0.9, lo=0.75, hi=1.0)
    for ch in range(2):
        x = np.zeros(N)
        for fc, bw, g in ((170, 0.9, 1.0), (330, 0.8, 0.8), (560, 0.7, 0.55), (900, 0.6, 0.36), (1500, 0.6, 0.22), (2600, 0.7, 0.12)):
            b = bp(white(), fc / 2 ** (bw / 2), fc * 2 ** (bw / 2))
            x += g * b * lfo(0.35, lo=0.35, hi=1.0)
        out[:, ch] = x
    # whistling: narrow noise bands whose pitch wanders (wind in the gallery railings)
    for k in range(4):
        f = lfo(0.18, lo=420 + 170 * k, hi=760 + 260 * k)
        ph = 2 * np.pi * np.cumsum(f) / SR
        am = bp(white(), 0, 9.0) ; am = am / (np.abs(am).max() + 1e-9)
        w = np.sin(ph + 2.5 * np.cumsum(am) / SR * 40) * lfo(0.3, lo=0.0, hi=1.0) ** 2
        out += pan(w * 0.10, rng.uniform(-0.7, 0.7))
    lvl = shot_curve([0.80, 0.85, 0.80, 1.0, 0.45]) * (0.25 + 0.75 * storm)
    return out * (gust * lvl)[:, None] * 1.05


def make_rain():
    out = np.zeros((N, 2))
    for ch in range(2):
        x = bp(white(), 2200, 11000) * 0.6 + bp(white(), 5000, 9000) * 0.5 + bp(white(), 700, 2200) * 0.25
        out[:, ch] = x * lfo(0.5, lo=0.75, hi=1.0)
    # individual heavy drops on the lens / nearby
    drops = np.zeros((N, 2))
    nd = int(TL.DUR * 55)
    for _ in range(nd):
        t0 = rng.uniform(0, TL.DUR)
        if rng.random() > np.interp(t0, T[::4800], rain_amt[::4800]):
            continue
        n = int(SR * rng.uniform(0.004, 0.015))
        d = rng.standard_normal(n) * np.exp(-np.arange(n) / (n / 4.0))
        d = bp(d, rng.uniform(900, 2500), rng.uniform(4000, 9000))
        place(drops, pan(d * rng.uniform(0.2, 1.0), rng.uniform(-1, 1)), t0)
    out = out * 0.17 + drops * 0.22
    return out * (rain_amt ** 0.8)[:, None]


def make_sea():
    out = np.zeros((N, 2))
    period = 9.8
    for ch in range(2):
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * T / period + ch * 0.6 + 1.0) * lfo(0.15, lo=0.5, hi=1.0)
        low = bp(colored(1.6), 35, 320) * 3.0
        mid = bp(white(), 300, 2400) * 0.5
        hiss = bp(white(), 1800, 7000) * 0.22
        swell2 = np.roll(swell, int(0.9 * SR))
        out[:, ch] = low * (0.6 + 0.4 * swell) + mid * swell2 ** 2 + hiss * swell2 ** 3
    lvl = shot_curve([1.0, 1.0, 0.95, 0.55, 0.60]) * (0.35 + 0.65 * storm)
    return out * lvl[:, None] * 0.95


def make_crashes(events):
    out = np.zeros((N, 2))
    prox = shot_curve([0.16, 0.30, 1.0, 0.50, 0.30])
    for ev in events:
        t0 = ev['t'] + 0.12
        s = ev['strength']
        g = s * float(np.interp(t0, T[::480], prox[::480]))
        if g < 0.02:
            continue
        dur = 4.5
        n = int(dur * SR); tt = np.arange(n) / SR
        boom = bp(rng.standard_normal(n), 0, 170, 3) * (1 - np.exp(-tt / 0.025)) * np.exp(-tt / (0.45 + 0.25 * s)) * 5.0
        thump = np.sin(2 * np.pi * (52 * tt - 9 * tt ** 2 * (tt < 1.2))) * np.exp(-tt / 0.32) * 1.4
        body = bp(rng.standard_normal(n), 180, 1400) * (1 - np.exp(-tt / 0.06)) * np.exp(-tt / (0.8 + 0.4 * s)) * 1.1
        wash = bp(rng.standard_normal(n), 900, 7500) * (1 - np.exp(-tt / 0.22)) * np.exp(-tt / (1.3 + 0.6 * s)) * 0.75
        # spray falling back on the water a little later
        fall = bp(rng.standard_normal(n), 2500, 9000) * np.exp(-((tt - 1.9 - 0.5 * s) / 0.7) ** 2) * 0.35
        x = boom + thump + body + wash + fall
        imp = TL.IMPACTS[ev['rock']]
        p = float(np.clip((imp[0] - 10.0) / 90.0, -0.8, 0.8))
        place(out, pan(x * g, p), t0)
    return out * 0.34


def make_thunder():
    out = np.zeros((N, 2))
    for ev in TL.LIGHTNING:
        a = ev['amp']
        t0 = ev['t'] + ev['delay']
        dur = 8.0
        n = int(dur * SR); tt = np.arange(n) / SR
        near = min(1.0, a / 1.2)
        # rumble: several overlapping low bursts (echoes off cloud and sea)
        env = np.zeros(n)
        for k in range(9):
            tk = rng.uniform(0, 2.6) if k else 0.0
            env += rng.uniform(0.35, 1.0) * (tt >= tk) * (1 - np.exp(-np.maximum(tt - tk, 0) / 0.05)) * np.exp(-np.maximum(tt - tk, 0) / rng.uniform(0.5, 1.6))
        env *= np.exp(-tt / 3.2)
        rum = bp(colored(1.2, n), 22, 150 + 120 * near, 2) * env * 4.0
        sub = np.sin(2 * np.pi * 38 * tt + 3 * np.sin(2 * np.pi * 0.7 * tt)) * np.exp(-tt / 1.4) * 0.6 * near
        x = rum + sub
        if a > 0.6:
            # the crack: sharp broadband tear followed by crackles
            ck = np.zeros(n)
            for k in range(7):
                tk = 0.0 if k == 0 else rng.uniform(0.02, 0.75)
                m = (tt >= tk)
                ck += rng.uniform(0.4, 1.0) * (1.0 if k else 1.6) * m * np.exp(-np.maximum(tt - tk, 0) / rng.uniform(0.03, 0.12))
            x += bp(rng.standard_normal(n), 250, 5200) * ck * 1.2 * near
            x += bp(rng.standard_normal(n), 90, 700) * (1 - np.exp(-tt / 0.01)) * np.exp(-tt / 0.6) * 1.6 * near
        px = float(np.clip(ev['pos'][0] / 2500.0, -0.8, 0.8))
        st = np.stack([x * (0.75 - 0.25 * px), np.roll(x, int(0.011 * SR)) * (0.75 + 0.25 * px)], -1)
        place(out, st * (0.25 + 0.75 * a) * (0.30 if ev.get('micro') else 1.0), t0)
    return out * 0.42


def tone_stack(f0, n, harm, lpf=None):
    tt = np.arange(n) / SR
    x = np.zeros(n)
    for h, a in harm:
        if f0 * h < SR / 2 - 2000:
            x += a * np.sin(2 * np.pi * f0 * h * tt + rng.uniform(0, 6.28))
    return x


def make_horn():
    out = np.zeros((N, 2))
    for t0, g in ((1.4, 0.55), (51.2, 0.42)):
        dur = 3.4
        n = int(dur * SR); tt = np.arange(n) / SR
        env = np.clip(tt / 0.35, 0, 1) * np.clip((dur - tt) / 0.9, 0, 1)
        vib = 1 + 0.004 * np.sin(2 * np.pi * 4.3 * tt)
        x = np.zeros(n)
        for f0, a in ((73.42, 1.0), (110.0, 0.7)):
            ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
            for h in range(1, 14):
                x += a / h ** 1.15 * np.sin(h * ph + h * 0.3)
        x = bp(x, 0, 520, 2) * env
        place(out, pan(x * g, 0.15), t0)
    return reverb(out, secs=3.2, wet=0.55, lp=1500) * 0.13


def make_music():
    out = np.zeros((N, 2))
    A = 440.0
    def f(note):       # midi -> Hz
        return A * 2 ** ((note - 69) / 12.0)
    # chord plan: (start, end, midi notes)
    D2, A2, D3, F3, A3 = 38, 45, 50, 53, 57
    chords = [
        (0.0, 12.5, [26, 38, 45, 50, 53]),                # Dm (with D1)
        (11.5, 19.5, [34, 41, 50, 53, 57]),               # Bb
        (18.5, 23.5, [33, 40, 45, 50, 52]),               # Asus4
        (22.5, 29.5, [26, 38, 45, 50, 53, 57]),           # Dm
        (28.5, 32.5, [34, 41, 46, 50, 53]),               # Bb
        (31.5, 35.5, [36, 43, 48, 52, 55]),               # C
        (34.5, 40.5, [29, 41, 48, 53, 57]),               # F
        (39.5, 44.5, [31, 43, 50, 55, 58]),               # Gm
        (43.5, 49.3, [33, 45, 52, 57, 61]),               # A  (dominant)
        (48.8, 55.5, [26, 38, 45, 50, 54, 57]),           # D major
        (54.5, 60.5, [26, 43, 47, 50, 55, 59]),           # G/D
        (59.5, 66.0, [26, 38, 45, 50, 54, 57, 62]),       # D major
    ]
    inten = curve([(0, 0.0), (2.5, 0.45), (11, 0.6), (15, 0.9), (22.5, 0.8), (23.2, 1.0), (34.5, 1.0), (36, 0.7), (48, 0.85),
                   (49.2, 0.55), (56, 0.75), (62, 0.7), (66, 0.0)])
    harm = [(h, 1.0 / h ** 1.25) for h in range(1, 13)]
    for (a, b, notes) in chords:
        n = int((b - a) * SR); tt = np.arange(n) / SR
        env = np.clip(tt / 1.6, 0, 1) * np.clip((b - a - tt) / 1.6, 0, 1)
        env = env * env * (3 - 2 * env)
        for k, note in enumerate(notes):
            for det, pn in ((-0.07, -0.6), (0.0, 0.0), (0.06, 0.6)):
                f0 = f(note + det)
                x = tone_stack(f0, n, harm)
                trem = 1 + 0.10 * np.sin(2 * np.pi * (0.17 + 0.05 * k) * tt + k)
                g = 0.9 if note < 40 else 0.5 / (1 + 0.25 * (k - 1))
                place(out, pan(x * env * trem * g, pn * 0.7), a)
    out[:, 0] = bp(out[:, 0], 0, 900, 2); out[:, 1] = bp(out[:, 1], 0, 900, 2)
    bright = np.zeros_like(out)
    # sub drone on D with slow beating
    sub = (np.sin(2 * np.pi * 36.71 * T) + 0.6 * np.sin(2 * np.pi * 36.95 * T + 1.0) + 0.5 * np.sin(2 * np.pi * 73.42 * T + 0.5)) * 0.9
    out += np.stack([sub, sub], -1) * 0.40
    out *= inten[:, None]
    # tension: tremolo minor-second cluster before the big moments
    tens = np.zeros(N)
    ten_env = curve([(0, 0), (12.5, 0), (14.9, 0.7), (15.4, 0.15), (18.5, 0.2), (22.8, 0.9), (23.2, 0.25), (30.0, 0.35), (34.6, 0.8), (35.2, 0.0), (44.0, 0.0), (48.9, 0.9), (49.2, 0.0), (66, 0)])
    for note in (69, 70, 76):
        tens += tone_stack(f(note), N, [(1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15)]) * (0.6 + 0.4 * np.sin(2 * np.pi * 11.0 * T + note))
    bright += np.stack([tens, np.roll(tens, 400)], -1) * ten_env[:, None] * 0.05
    # low drums on the cuts / impacts, heartbeat under the reef shot
    def drum(g, f0=58.0, dec=0.5):
        n = int(1.6 * SR); tt = np.arange(n) / SR
        x = np.sin(2 * np.pi * (f0 * tt - 14 * tt ** 2 * (tt < 0.6))) * np.exp(-tt / dec)
        x += bp(rng.standard_normal(n), 60, 900) * np.exp(-tt / 0.03) * 0.5
        return np.stack([x, x], -1) * g
    for t0, g in ((12.0, 0.8), (15.2, 1.0), (23.0, 1.0), (25.65, 1.0), (33.05, 0.9), (35.0, 0.8), (49.0, 0.9)):
        place(out, drum(g), t0)
    for t0 in np.arange(23.75, 34.6, 1.5):
        place(out, drum(0.38, 48.0, 0.3), t0)
        place(out, drum(0.22, 48.0, 0.25), t0 + 0.32)
    # dawn: soft bell melody in D major
    mel = [(50.6, 69), (52.3, 74), (54.0, 78), (55.7, 76), (57.4, 71), (58.6, 74), (60.2, 81), (61.8, 78), (63.3, 74)]
    for t0, note in mel:
        n = int(5.0 * SR); tt = np.arange(n) / SR
        x = (np.sin(2 * np.pi * f(note) * tt) + 0.35 * np.sin(2 * np.pi * 2 * f(note) * tt) * np.exp(-tt / 0.6)
             + 0.12 * np.sin(2 * np.pi * 3.01 * f(note) * tt) * np.exp(-tt / 0.3)) * np.exp(-tt / 1.5) * np.clip(tt / 0.012, 0, 1)
        x += 0.5 * np.sin(2 * np.pi * f(note - 12) * tt) * np.exp(-tt / 2.0) * np.clip(tt / 0.03, 0, 1)
        place(bright, pan(x * 0.16, rng.uniform(-0.4, 0.4)), t0)
    mix = out * 0.20 + reverb(bright, secs=3.5, wet=0.5, lp=5000)
    return reverb(mix, secs=2.8, wet=0.22, lp=2500) * 0.36


def main():
    ev_path = sys.argv[1]; out_path = sys.argv[2]
    with open(ev_path) as fh:
        events = json.load(fh)['events']
    layers = dict(wind=make_wind(), rain=make_rain(), sea=make_sea(), crash=make_crashes(events),
                  thunder=make_thunder(), horn=make_horn(), music=make_music())
    mix = np.zeros((N, 2))
    for k, v in layers.items():
        print(f'{k:8s} rms {20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9):6.1f} dB  peak {20 * np.log10(np.abs(v).max() + 1e-9):6.1f} dB')
        mix += v
    # duck the ambience a little under the thunder so it reads
    th = np.abs(layers['thunder']).sum(-1)
    k = int(0.25 * SR)
    envt = smooth_avg(th, k)
    duck = 1.0 / (1.0 + 2.2 * envt)
    mix = (mix - layers['thunder']) * duck[:, None] + layers['thunder']
    mix = np.stack([bp(mix[:, 0], 24, SR / 2, 2), bp(mix[:, 1], 24, SR / 2, 2)], -1)
    fade = np.interp(T, [0, 2.0, TL.DUR - 2.6, TL.DUR - 0.15, TL.DUR], [0, 1, 1, 0, 0])
    mix *= fade[:, None]
    # gentle bus compression + soft clip, then normalise to -4 dBFS (AAC encoding overshoots a little)
    lvl = np.sqrt(smooth_avg((mix ** 2).sum(-1), 4800) + 1e-9)
    ref = np.percentile(lvl, 90)
    gain = np.minimum(1.0, (ref / np.maximum(lvl, 1e-6)) ** 0.45)
    mix *= gain[:, None]
    pk = np.abs(mix).max()
    mix = np.tanh(mix / pk * 1.6) / np.tanh(1.6)
    mix *= 10 ** (-4.0 / 20) / np.abs(mix).max()
    print('final peak dBFS', 20 * np.log10(np.abs(mix).max()), 'rms', 20 * np.log10(np.sqrt(np.mean(mix ** 2))))
    pcm = np.round(mix * 32767).astype('<i2')
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out_path, len(pcm) / SR, 's')


if __name__ == '__main__':
    main()
