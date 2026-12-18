#!/usr/bin/env python
"""Synthesised soundtrack: synthwave score (100 BPM, A minor) + sound effects driven by the
same timeline as the picture (engine pitch follows car speed with Doppler, wind follows camera
speed, rain below the cloud deck, thunder on the lightning flashes, whooshes at fly-bys)."""
import os, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline as TL
import city as CITY

SR = 48000
DUR = TL.DUR
N = int(round(DUR * SR))
T = np.arange(N) / SR
BEAT = 0.6
BAR = 2.4
S16 = 0.15
rng = np.random.RandomState(2024)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}


def nf(name):
    """'A4' -> Hz"""
    p = name[:-1]; o = int(name[-1])
    return midi(12 * (o + 1) + NOTE[p])


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR * 0.45) / (SR / 2), 'low', output='sos'), x, axis=-1)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x, axis=-1)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1 / (SR / 2), min(f2, SR * 0.45) / (SR / 2)], 'band', output='sos'), x, axis=-1)


def saw_from_freq(f):
    """PolyBLEP sawtooth for a per-sample frequency array."""
    dt = np.maximum(f, 1e-3) / SR
    ph = np.cumsum(dt) % 1.0
    y = 2.0 * ph - 1.0
    m = ph < dt
    x = ph[m] / dt[m]
    y[m] -= x + x - x * x - 1.0
    m = ph > 1.0 - dt
    x = (ph[m] - 1.0) / dt[m]
    y[m] -= x * x + x + x + 1.0
    return y


def note_track(notes, attack=0.004, decay=0.1, sustain=0.6, release=0.03, fdecay=0.08, glide=0.0):
    """notes: (t0, dur, freq, vel). Returns per-sample freq, amplitude env, filter env."""
    f = np.zeros(N); a = np.zeros(N); fe = np.zeros(N)
    last = None
    for (t0, dur, fr, vel) in notes:
        i0 = int(round(t0 * SR)); i1 = min(N, int(round((t0 + dur + release) * SR)))
        if i0 >= N or i1 <= i0:
            continue
        n = i1 - i0
        tt = np.arange(n) / SR
        e = np.minimum(tt / attack, 1.0) * (sustain + (1 - sustain) * np.exp(-tt / decay))
        rel = np.clip((dur + release - tt) / release, 0, 1)
        a[i0:i1] = np.maximum(a[i0:i1], e * rel * vel)
        fe[i0:i1] = np.exp(-tt / fdecay) * vel
        if glide > 0 and last is not None:
            g = np.exp(-tt / glide)
            f[i0:i1] = fr * (last / fr) ** g
        else:
            f[i0:i1] = fr
        last = fr
    # hold frequency through silent gaps so the oscillator phase stays smooth
    idx = np.where(f > 0, np.arange(N), 0)
    np.maximum.accumulate(idx, out=idx)
    f = f[idx]
    f[f <= 0] = 110.0
    return f, a, fe


def synth(notes, detune=(0.0,), lo=300.0, hi=3000.0, sub=0.0, **kw):
    f, a, fe = note_track(notes, **kw)
    x = np.zeros(N)
    for d in detune:
        x += saw_from_freq(f * 2 ** (d / 1200.0))
    x /= len(detune)
    if sub > 0:
        x += sub * np.sin(2 * np.pi * np.cumsum(f * 0.5) / SR)
    y = lp(x, lo) * (1 - fe) + lp(x, hi) * fe
    return y * a


def st(x, pan=0.0):
    """mono -> stereo with constant-power pan (-1..1)."""
    th = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], 0)


def add(buf, sig, t0, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 >= N:
        return
    if i0 < 0:
        sig = sig[-i0:]; i0 = 0
    n = min(len(sig), N - i0)
    th = (pan + 1) * np.pi / 4
    buf[0, i0:i0 + n] += sig[:n] * gain * np.cos(th)
    buf[1, i0:i0 + n] += sig[:n] * gain * np.sin(th)


def make_ir(dur, bright=7000.0, seed=1, pre=0.012):
    r = np.random.RandomState(seed)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = r.randn(2, n)
    ir = lp(x, bright) * np.exp(-tt / (dur / 6.5)) + lp(x, 900.0) * np.exp(-tt / (dur / 4.5)) * 0.6
    ir[:, :int(pre * SR)] *= 0.0
    ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    return ir


def reverb(x, ir, wet=1.0):
    y = np.stack([fftconvolve(x[c], ir[c])[:x.shape[1]] for c in range(2)], 0)
    return y * wet


def delay(x, time, fb=0.4, taps=6, ping=True, damp=3500.0):
    y = np.zeros_like(x)
    cur = x.copy()
    d = int(time * SR)
    for k in range(1, taps + 1):
        cur = lp(cur, damp) * fb
        sh = np.zeros_like(x)
        if d * k < x.shape[1]:
            src = cur[::-1] if (ping and k % 2 == 1) else cur
            sh[:, d * k:] = src[:, :x.shape[1] - d * k]
        y += sh
    return y


# ----------------------------------------------------------------------------------------------
# score
# ----------------------------------------------------------------------------------------------
CH = {
    'Am': dict(root='A1', pad=['A3', 'C4', 'E4', 'B4'], arp=['A3', 'E4', 'A4', 'C5', 'E5', 'C5', 'A4', 'E4']),
    'F': dict(root='F1', pad=['F3', 'A3', 'C4', 'E4'], arp=['F3', 'C4', 'F4', 'A4', 'C5', 'A4', 'F4', 'C4']),
    'C': dict(root='C2', pad=['G3', 'C4', 'E4', 'G4'], arp=['C4', 'G4', 'C5', 'E5', 'G5', 'E5', 'C5', 'G4']),
    'G': dict(root='G1', pad=['G3', 'B3', 'D4', 'A4'], arp=['G3', 'D4', 'G4', 'B4', 'D5', 'B4', 'G4', 'D4']),
    'A': dict(root='A1', pad=['A3', 'C#4', 'E4', 'B4'], arp=['A3', 'E4', 'A4', 'C#5', 'E5', 'C#5', 'A4', 'E4']),
}
PROG = ['Am', 'F', 'C', 'G']
BARS = [PROG[i % 4] for i in range(28)]
BARS[24] = 'Am'                    # bar 25: calm above the clouds
BARS[25], BARS[26], BARS[27] = 'F', 'G', 'A'   # resolution in the major


def bt(bar, beat=0.0):
    """time of (1-based bar, beat 0..4)"""
    return (bar - 1) * BAR + beat * BEAT


def build_music():
    drums = np.zeros((2, N)); bass = np.zeros((2, N)); pad = np.zeros((2, N)); arp = np.zeros((2, N))
    lead = np.zeros((2, N)); bells = np.zeros((2, N)); fx = np.zeros((2, N))
    kicks = []

    # ---- drum voices
    def kick():
        n = int(0.42 * SR); tt = np.arange(n) / SR
        f = 46 + 110 * np.exp(-tt / 0.028)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.16)
        y += hp(rng.randn(n), 2000) * np.exp(-tt / 0.004) * 0.25
        return np.tanh(y * 1.6)

    def snare():
        n = int(0.5 * SR); tt = np.arange(n) / SR
        y = bp(rng.randn(n), 180, 7500) * np.exp(-tt / 0.11) * 0.9
        y += np.sin(2 * np.pi * (185 + 60 * np.exp(-tt / 0.02)) * tt) * np.exp(-tt / 0.07) * 0.7
        # gated reverb tail
        tail = bp(rng.randn(n), 300, 5000) * np.where(tt < 0.26, 0.35, 0.0) * np.exp(-tt / 0.5)
        return y + tail

    def hat(open_=False):
        n = int((0.30 if open_ else 0.06) * SR); tt = np.arange(n) / SR
        return hp(rng.randn(n), 7500, 4) * np.exp(-tt / (0.09 if open_ else 0.016))

    def tom(f0):
        n = int(0.4 * SR); tt = np.arange(n) / SR
        return np.sin(2 * np.pi * np.cumsum(f0 * (0.6 + 0.4 * np.exp(-tt / 0.06))) / SR) * np.exp(-tt / 0.13)

    def crash(dur=2.4):
        n = int(dur * SR); tt = np.arange(n) / SR
        return hp(rng.randn(n), 4500, 2) * np.exp(-tt / (dur / 4.0))

    K, S_, HC, HO = kick(), snare(), hat(), hat(True)

    def groove(bar, level=1.0, busy=False, half=False):
        t0 = bt(bar)
        kb = [0, 2] if not busy else [0, 1.5, 2, 3.5]
        if half:
            kb = [0]
        for b in kb:
            add(drums, K, t0 + b * BEAT, 0.95 * level); kicks.append(t0 + b * BEAT)
        if not half:
            for b in (1, 3):
                add(drums, S_, t0 + b * BEAT, 0.55 * level, 0.05)
        else:
            add(drums, S_, t0 + 2 * BEAT, 0.5 * level, 0.05)
        for s in range(16):
            if half and s % 4 != 2:
                continue
            v = (0.16 if s % 2 == 0 else 0.09) * level
            if busy and s % 4 == 2:
                add(drums, HO, t0 + s * S16, 0.13 * level, 0.25)
            else:
                add(drums, HC, t0 + s * S16, v * (0.8 + 0.4 * rng.rand()), 0.25 if s % 2 else -0.2)

    def fill(bar, start_beat=2.0):
        t0 = bt(bar)
        toms = [tom(175), tom(140), tom(110), tom(88)]
        nn = int((4 - start_beat) * 4)
        for i in range(nn):
            tt_ = t0 + start_beat * BEAT + i * S16
            if i % 2 == 0 or i > nn - 5:
                add(drums, toms[min(3, i * 4 // nn)], tt_, 0.5, -0.5 + i / nn)
            add(drums, S_, tt_, 0.12 + 0.35 * i / nn, 0.0)

    for bar in range(7, 16):
        groove(bar, 1.0, busy=bar >= 11)
    for bar in (16, 17):
        groove(bar, 0.8, half=True)
    for bar in range(18, 25):
        groove(bar, 1.05, busy=True)
    fill(6, 2.0); fill(10, 3.0); fill(15, 3.0); fill(17, 2.0); fill(22, 3.0); fill(24, 2.0)
    for bar in (7, 11, 13, 18, 23):
        add(drums, crash(), bt(bar), 0.22, 0.1)
    # final impact (the car bursts out of the clouds) + slow half-time ending
    add(drums, crash(4.5), bt(26), 0.32, 0.0)
    for bar in (26, 27):
        add(drums, K, bt(bar), 1.0); kicks.append(bt(bar))
        add(drums, S_, bt(bar, 2), 0.5)
        add(drums, K, bt(bar, 2.5), 0.7); kicks.append(bt(bar, 2.5))
    add(drums, K, bt(28), 0.9); kicks.append(bt(28))
    n = int(1.6 * SR); tt = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt / 0.12)) / SR) * np.exp(-tt / 0.5)
    add(drums, boom, bt(26), 0.9)
    # reverse cymbal swells into the drops
    for (t_end, d, g) in ((bt(7), 2.2, 0.26), (bt(18), 1.4, 0.2), (bt(26), 2.3, 0.32), (bt(13), 1.2, 0.15)):
        c = crash(d)[::-1] * np.linspace(0, 1, int(d * SR)) ** 2
        add(fx, c, t_end - d, g, 0.0)

    # ---- bass
    bnotes = []
    for bar in range(5, 29):
        root = nf(CH[BARS[bar - 1]]['root'])
        t0 = bt(bar)
        if bar in (5, 6, 25) or bar >= 26:
            bnotes.append((t0, BAR - 0.05, root, 0.75 if bar != 25 else 0.4))
        elif bar in (16, 17):
            for b in range(4):
                bnotes.append((t0 + b * BEAT, 0.5, root, 0.8))
        else:
            pat = [0, 0, 12, 0, 0, 12, 0, 12, 0, 0, 12, 0, 0, 12, 7, 12]
            for s in range(16):
                bnotes.append((t0 + s * S16, 0.115, root * 2 ** (pat[s] / 12.0), 1.0 if s % 4 == 0 else 0.8))
    b = synth(bnotes, detune=(-6, 6), lo=170, hi=1500, sub=0.7, decay=0.12, sustain=0.75, fdecay=0.07)
    bass += st(b * 0.5)

    # ---- pad (3 detuned saws per chord tone, slow attack)
    padm = np.zeros((2, N))
    for bar in range(1, 29):
        ch = CH[BARS[bar - 1]]
        for k, nm in enumerate(ch['pad']):
            notes = [(bt(bar), BAR - 0.02, nf(nm), 1.0)]
            for c, dts in enumerate(((-9, 0, 7), (-7, 2, 10))):
                y = synth(notes, detune=dts, lo=500, hi=500, attack=0.35, decay=1.0, sustain=0.85, release=0.5)
                padm[c] += y * 0.25
    # filter opens over the piece
    cut = np.interp(T, [0, 9.6, 14.4, 36.0, 40.8, 52.8, 57.6, 60.0, 67.2], [0.15, 0.35, 0.8, 0.9, 1.0, 1.0, 0.25, 1.0, 0.8])
    pad_lo, pad_hi = lp(padm, 650), lp(padm, 4200)
    pad += pad_lo * (1 - cut) + pad_hi * cut * 0.8

    # ---- arpeggio
    anotes = []
    for bar in range(3, 29):
        ch = CH[BARS[bar - 1]]
        t0 = bt(bar)
        if bar in (25,):
            continue
        step = 2 if (bar < 7 or bar >= 26) else 1
        for s in range(0, 16, step):
            v = 0.9 if s % 4 == 0 else 0.65
            if bar < 7:
                v *= 0.5 + 0.1 * (bar - 3)
            anotes.append((t0 + s * S16, 0.11, nf(ch['arp'][s % 8]) * (2 if bar >= 18 and bar < 25 else 1), v))
    a = synth(anotes, detune=(-4, 5), lo=600, hi=5200, decay=0.07, sustain=0.25, fdecay=0.06, release=0.05)
    a2 = st(a * 0.30, -0.25)
    arp += a2 + delay(a2, 0.45, fb=0.42, taps=5) * 0.7

    # ---- lead
    def phrase(bar0, octave=0, var=0):
        P1 = [[('E5', 2), ('D5', 1), ('C5', 1)], [('A4', 2), ('C5', 1), ('D5', 1)],
              [('E5', 2), ('G5', 1.5), ('E5', 0.5)], [('D5', 3), ('B4', 1)]]
        P2 = [[('A5', 2), ('G5', 1), ('E5', 1)], [('F5', 1.5), ('E5', 0.5), ('C5', 2)],
              [('G5', 2), ('E5', 1), ('C5', 1)], [('D5', 2), ('E5', 1), ('G5', 1)]]
        out = []
        for k, barn in enumerate((P1, P2)[var]):
            b = 0.0
            for nm, d in barn:
                out.append((bt(bar0 + k, b), d * BEAT - 0.04, nf(nm) * 2 ** octave, 1.0))
                b += d
        return out
    lnotes = []
    lnotes += phrase(11, 0, 0)[:8]            # bars 11-12 teaser (first two bars of the phrase over C, G -> shifted)
    lnotes = []
    lnotes += phrase(13, 0, 0)[:11]           # bars 13-15
    lnotes += [(bt(15, 0), 2.2, nf('E5'), 1.0), (bt(15, 2), 1.1, nf('G5'), 0.9)] if False else []
    lnotes += phrase(19, 0, 1)                # bars 19-22 (Am F C G)
    lnotes += [(bt(23, 0), 2.3, nf('A5'), 1.0), (bt(24, 0), 1.1, nf('C6'), 0.95), (bt(24, 2), 1.1, nf('E6'), 0.95)]
    lnotes += [(bt(26, 0), 1.1, nf('C6'), 1.0), (bt(26, 2), 1.1, nf('A5'), 0.9),
               (bt(27, 0), 1.1, nf('B5'), 1.0), (bt(27, 2), 1.1, nf('D6'), 0.9),
               (bt(28, 0), 2.6, nf('C#6'), 0.9)]
    lnotes.sort()
    f, a_, fe = note_track(lnotes, attack=0.02, decay=0.4, sustain=0.8, release=0.12, fdecay=0.3, glide=0.035)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.3 * T) * np.clip(np.cumsum(a_ > 0.01) / SR, 0, 1)
    x = (saw_from_freq(f * vib * 2 ** (-7 / 1200)) + saw_from_freq(f * vib * 2 ** (7 / 1200)) + 0.5 * saw_from_freq(f * vib * 0.5)) / 2.5
    y = (lp(x, 1400) * (1 - fe * 0.6) + lp(x, 5200) * fe * 0.6 + lp(x, 2600) * 0.5) * a_
    l2 = st(y * 0.26, 0.12)
    lead += l2 + delay(l2, 0.45, fb=0.45, taps=5) * 0.45

    # ---- FM bells (intro, plaza, above-the-clouds ending)
    def bell(f0, dur=1.6):
        n = int(dur * SR); tt = np.arange(n) / SR
        mod = np.sin(2 * np.pi * f0 * 3.51 * tt) * 2.2 * np.exp(-tt / 0.25)
        return np.sin(2 * np.pi * f0 * tt + mod) * np.exp(-tt / (dur / 4.5)) * np.minimum(tt / 0.002, 1)
    bl = []
    for bar in (1, 2, 3, 4, 5, 16, 17, 25, 26, 27, 28):
        ch = CH[BARS[bar - 1]]
        tones = [nf(nm) * 2 for nm in ch['arp'][2:6]]
        beats = [0, 1.5, 2.5, 3.5] if bar in (16, 17, 26, 27) else [0.5, 2.0, 3.25]
        for i, b_ in enumerate(beats):
            bl.append((bt(bar, b_), tones[(i * 3 + bar) % 4] * (2 if (i + bar) % 3 == 0 else 1), 0.5 + 0.3 * rng.rand()))
    for (t0, f0, v) in bl:
        add(bells, bell(f0), t0, 0.10 * v * (0.6 if t0 < 9.6 else 1.0), rng.uniform(-0.6, 0.6))

    # ---- risers
    def riser(t0, dur, gain):
        n = int(dur * SR); tt = np.arange(n) / SR
        u = tt / dur
        x = rng.randn(n)
        y = bp(x, 300, 900) * (1 - u) + bp(x, 1500, 5000) * u
        tone = saw_from_freq(110 * 2 ** (u * 2.0)) * 0.25
        y = (y + lp(tone, 2500)) * u ** 2
        add(fx, y, t0, gain, 0.0)
    riser(bt(6), BAR, 0.20)
    riser(bt(22, 2), 2 * BEAT, 0.16)
    riser(bt(23), 2 * BAR, 0.22)

    # ---- sidechain pumping from the kick
    sc = np.ones(N)
    for kt in kicks:
        i0 = int(kt * SR)
        n = min(N - i0, int(0.45 * SR))
        if n > 0:
            sc[i0:i0 + n] = np.minimum(sc[i0:i0 + n], 1 - 0.62 * np.exp(-np.arange(n) / SR / 0.11))
    pad *= sc; bass *= (0.35 + 0.65 * sc); arp *= (0.5 + 0.5 * sc)

    # ---- section automation: drop everything but pad/bells in bar 25, soft start
    duck = np.interp(T, [0, 57.5, 57.62, 59.9, 60.0, DUR], [1, 1, 0.0, 0.0, 1, 1])
    for b_ in (bass, arp, lead):
        b_ *= duck
    drums *= np.interp(T, [0, 57.55, 57.62, 59.5, 59.6, DUR], [1, 1, 0.0, 0.0, 1, 1])

    ir_big = make_ir(3.2, 6500, 3)
    ir_small = make_ir(1.1, 8000, 4)
    dry = drums * 0.9 + bass * 1.0 + pad * 0.55 + arp * 0.8 + lead * 0.9 + bells * 0.8 + fx * 0.8
    wet = reverb(pad * 0.55 + lead * 0.9 + bells * 1.2 + arp * 0.5 + fx * 0.7, ir_big, 0.9) \
        + reverb(drums * 0.5, ir_small, 0.5)
    return dry + wet * 0.55


# ----------------------------------------------------------------------------------------------
# sound effects driven by the timeline
# ----------------------------------------------------------------------------------------------
def build_sfx():
    out = np.zeros((2, N))
    ts = TL.TS
    m = (ts >= -0.5) & (ts <= DUR + 0.5)
    tsm = ts[m]
    carP = TL.CAR['P'][m]; spd = TL.CAR['speed'][m]
    camP = TL.CAM['pos'][m]; shot = TL.CAM['shot'][m]
    acc = np.linalg.norm(TL.CAR['A'][m], axis=1)
    d = np.linalg.norm(carP - camP, axis=1)
    # radial velocity (within a shot); zero across cuts
    vr = np.gradient(d, tsm)
    cutm = np.concatenate([[False], shot[1:] != shot[:-1]])
    for i in np.where(cutm)[0]:
        vr[max(0, i - 2):i + 3] = 0.0
    vr = np.clip(vr, -160, 160)
    camV = np.gradient(camP, tsm, axis=0)
    for i in np.where(cutm)[0]:
        camV[max(0, i - 2):i + 3] = camV[max(0, i - 3)]
    cs = np.linalg.norm(camV, axis=1)
    # pan from the car's position relative to the camera
    tgt = TL.CAM['tgt'][m]
    fw = tgt - camP; fw /= np.linalg.norm(fw, axis=1, keepdims=True)
    rt = np.cross(fw, np.array([0.0, 1.0, 0.0])); rt /= np.maximum(np.linalg.norm(rt, axis=1, keepdims=True), 1e-6)
    rel = carP - camP
    pan = np.clip(np.einsum('ij,ij->i', rel, rt) / np.maximum(d, 1.0), -1, 1) * 0.7

    def up(x, smooth=0.01):
        y = np.interp(T, tsm, x)
        k = int(smooth * SR)
        if k > 1:
            y = np.convolve(np.pad(y, (k, k), mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), mode='valid')
        return y
    D = up(d, 0.02); VR = up(vr, 0.03); SPD = up(spd); ACC = up(acc, 0.05); CS = up(cs, 0.03); PAN = up(pan, 0.03)
    CAMY = up(camP[:, 1], 0.03)
    dop = 340.0 / (340.0 + VR)
    gain = 1.0 / (1.0 + (D / 26.0) ** 1.15)
    thr = np.clip(0.45 + (SPD - 70) / 110.0 + ACC / 70.0, 0.3, 1.5)

    # ---- engine: speed -> pitch
    f0 = (52.0 + (SPD - 70.0) * 1.05) * dop
    e = np.zeros(N)
    for mult, dt_, g in ((1.0, 0.0, 1.0), (1.5, 4.0, 0.5), (2.0, -5.0, 0.6), (3.0, 3.0, 0.3)):
        e += saw_from_freq(f0 * mult * 2 ** (dt_ / 1200.0)) * g
    e /= 2.4
    e = lp(e, 420) * (1.3 - 0.5 * np.minimum(thr, 1.3)) + bp(e, 400, 2600) * (0.25 + 0.75 * thr)
    whine = np.sin(2 * np.pi * np.cumsum(f0 * 9.0 * (1 + 0.004 * np.sin(2 * np.pi * 7 * T))) / SR) * 0.05 * thr
    whine += np.sin(2 * np.pi * np.cumsum(f0 * 13.02) / SR) * 0.025 * thr
    jet = bp(rng.randn(N), 250, 1800) * 0.35 * thr ** 1.5
    trem = 1 + 0.06 * np.sin(2 * np.pi * np.cumsum(f0 * 0.25) / SR)
    eng = (e * 0.55 + whine + jet * 0.5) * trem * gain
    thL, thR = np.cos((PAN + 1) * np.pi / 4), np.sin((PAN + 1) * np.pi / 4)
    out[0] += eng * thL * 1.0; out[1] += eng * thR * 1.0

    # ---- wind / air rush from the camera's own speed
    w = rng.randn(2, N)
    wl = lp(w, 500) * 1.2 + bp(w, 500, 2500) * 0.5 * np.clip(CS / 110.0, 0, 1.3)
    wind = wl * (0.02 + 0.10 * np.clip(CS / 100.0, 0, 1.5) ** 1.6)
    # slow gusting
    gust = 0.75 + 0.25 * np.sin(2 * np.pi * 0.31 * T + 1.0) * np.sin(2 * np.pi * 0.13 * T)
    out += wind * gust

    # ---- rain (below the cloud deck) and cloud interior rumble
    rain_amt = np.clip((TL.CLOUD_BASE - 25.0 - CAMY) / 90.0, 0, 1)
    in_cloud = np.clip((CAMY - 620.0) / 40.0, 0, 1) * np.clip((900.0 - CAMY) / 40.0, 0, 1)
    r = rng.randn(2, N)
    rain = hp(r, 2200) * 0.030 + bp(r, 700, 2500) * 0.022
    # drops hitting the hull / lens: sparse ticks
    ticks = (rng.rand(2, N) < 0.0009).astype(float) * rng.rand(2, N)
    ticks = bp(ticks, 1500, 6000) * 1.6
    out += (rain * (0.7 + 0.5 * np.clip(CS / 90, 0, 1.4)) + ticks * 0.5) * rain_amt
    out += lp(rng.randn(2, N), 160) * 0.16 * in_cloud

    # ---- thunder
    for (ft, x, z, s) in TL.FLASHES:
        camt = np.array([np.interp(ft, tsm, camP[:, 0]), np.interp(ft, tsm, camP[:, 2])])
        dist = float(np.hypot(camt[0] - x, camt[1] - z))
        dly = min(dist / 340.0, 2.2)
        n = int(4.5 * SR); tt = np.arange(n) / SR
        nz = rng.randn(2, n)
        near = np.clip(1.2 - dist / 900.0, 0.0, 1.0)
        rum = lp(nz, 110) * np.exp(-tt / 1.3) * (1 + 0.5 * np.sin(2 * np.pi * 1.7 * tt + rng.rand() * 6)) * 2.2
        crack = bp(nz, 300, 3500) * (np.exp(-tt / 0.05) + 0.4 * np.exp(-((tt - 0.18) / 0.04) ** 2)) * near * 0.9
        y = (rum + crack) * s * (0.25 + 0.5 * near)
        i0 = int((ft + dly) * SR)
        nn = min(n, N - i0)
        if nn > 0:
            out[:, i0:i0 + nn] += y[:, :nn]

    # ---- whooshes: passing under bridges, fly-bys at cuts
    def whoosh(t0, dur=0.5, g=0.2, f1=300, f2=3000, pan_=0.0):
        n = int(dur * SR); tt = np.arange(n) / SR
        u = tt / dur
        env = np.sin(np.pi * u) ** 2
        x = rng.randn(n)
        y = (bp(x, f1, f1 * 3) * (1 - u) + bp(x, f2 * 0.5, f2) * u) * env
        add(out, y, t0 - dur / 2, g, pan_)
    cz = np.interp(T[::480], tsm, carP[:, 2]); cx = np.interp(T[::480], tsm, carP[:, 0]); tt_ = T[::480]
    for (z, y) in CITY.SKYBRIDGES:
        i = np.argmin(np.abs(cz - z) + np.abs(cx) * 0.01 + (tt_ > 30) * 1e6)
        whoosh(tt_[i], 0.6, 0.12, 200, 1800)
    for z in CITY.LOWBRIDGES:
        i = np.argmin(np.abs(cz - z) + (tt_ < 42) * 1e6 + (tt_ > 52) * 1e6)
        whoosh(tt_[i], 0.42, 0.26, 300, 3500)
    whoosh(2.25, 1.0, 0.22, 200, 2500, -0.4)       # the car screams past the opening camera
    whoosh(60.05, 0.9, 0.30, 200, 3000, 0.1)       # bursting out of the cloud deck
    for ct in TL.CUTS[1:]:
        whoosh(ct, 0.35, 0.05, 400, 4000)
    return out


def main(out_path):
    music = build_music()
    sfx = build_sfx()
    sfx = sfx * 1.9
    mix = music * 0.9 + sfx * 0.8
    if os.environ.get('AUDIO_DEBUG'):
        for a, b, nm in ((0, 4.8, 'A1'), (4.8, 9.6, 'A2'), (9.6, 14.4, 'dive'), (14.4, 28.8, 'canyon'), (28.8, 36, 'signs'), (36, 40.8, 'plaza'),
                         (40.8, 52.8, 'street'), (52.8, 57.6, 'climb'), (57.6, 60, 'calm'), (60, 62.4, 'burst'), (62.4, 67.2, 'moon')):
            i0, i1 = int(a * SR), int(b * SR)
            rm = lambda x: 20 * np.log10(np.sqrt((x[:, i0:i1] ** 2).mean()) + 1e-9)
            print('  %-7s music %.1f dB  sfx %.1f dB  (peak m %.2f s %.2f)' % (nm, rm(music * 0.9), rm(sfx * 0.8), np.abs(music[:, i0:i1]).max() * 0.9, np.abs(sfx[:, i0:i1]).max() * 0.8))
    # fades to match the picture
    fade = np.clip(T / 1.0, 0, 1) * np.clip((DUR - T) / 2.2, 0, 1) ** 1.5
    mix *= fade
    mix = hp(mix, 28)
    # glue: gentle soft clipping, then normalise the peak to -4 dBFS (AAC adds up to ~2.5 dB)
    rms = np.sqrt((mix ** 2).mean())
    mix = mix / (rms * 5.0)
    mix = np.tanh(mix * 1.15) / 1.15
    peak = np.abs(mix).max()
    mix = mix / peak * 10 ** (-4.0 / 20.0)
    pcm = (mix.T * 32767.0).round().astype('<i2')
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    r = np.sqrt((mix ** 2).mean())
    print('audio: %.2fs, peak %.2f dBFS, rms %.2f dBFS -> %s' % (N / SR, 20 * np.log10(np.abs(mix).max()), 20 * np.log10(r), out_path))
    # per-section loudness (for a sanity check)
    for a, b, nm in ((0, 9.6, 'intro'), (9.6, 14.4, 'dive'), (14.4, 28.8, 'canyon'), (28.8, 36, 'signs'), (36, 40.8, 'plaza'),
                     (40.8, 52.8, 'street'), (52.8, 57.6, 'climb'), (57.6, 60, 'calm'), (60, 67.2, 'moon')):
        seg = mix[:, int(a * SR):int(b * SR)]
        print('  %-7s rms %.1f dB' % (nm, 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'work/audio.wav')
