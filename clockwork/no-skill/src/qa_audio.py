"""QA helper: decoded audio peak of the mp4 and tick/beat alignment.
usage: qa_audio.py final.mp4"""
import os, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *
import sim
from scipy import signal

FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
raw = subprocess.run([FFMPEG, '-v', 'error', '-i', sys.argv[1], '-map', '0:a:0', '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'],
                     stdout=subprocess.PIPE, check=True).stdout
x = np.frombuffer(raw, np.float32).reshape(-1, 2)
SR = 48000
print('decoded audio: %.3f s, peak %.2f dBFS, RMS %.1f dBFS' % (len(x) / SR, 20 * np.log10(np.abs(x).max()), 20 * np.log10(np.sqrt((x ** 2).mean()))))
# true-peak estimate (4x oversampling)
up = signal.resample_poly(x[:, 0], 4, 1), signal.resample_poly(x[:, 1], 4, 1)
print('true peak (4x): %.2f dBFS' % (20 * np.log10(max(np.abs(up[0]).max(), np.abs(up[1]).max()))))
print('silence at start/end: first 50 ms peak %.1f dBFS, last 50 ms peak %.1f dBFS' % (
    20 * np.log10(np.abs(x[:2400]).max() + 1e-9), 20 * np.log10(np.abs(x[-2400:]).max() + 1e-9)))
# tick alignment: high-passed envelope onsets near the simulated tick times
m = x.mean(axis=1)
sos = signal.butter(4, 3500, 'hp', fs=SR, output='sos')
h = np.abs(signal.sosfiltfilt(sos, m))
env = np.convolve(h, np.ones(48) / 48, 'same')            # 1 ms smoothing
tv, idx, rate = sim.tick_events()
for (a, b, name) in ((28.8, 38.4, '0.25x (ticks on beats)'), (38.4, 48.0, '0.5x (eighths)'), (48.0, 64.2, '1x (sixteenths)')):
    sel = tv[(tv >= a - 1e-3) & (tv < b - 1e-3)]
    offs = []
    for t in sel:
        i = int(round(t * SR))
        w = env[i - 1440:i + 1440]                         # +-30 ms window
        # onset = first sample reaching half of the window maximum
        k = np.argmax(w >= 0.5 * w.max())
        offs.append((k - 1440) / SR * 1000)
    offs = np.array(offs)
    grid = sel / (BEAT / 4)
    print('%-24s %3d ticks: onset - tick time  median %+.2f ms  (5..95%%: %+.2f .. %+.2f)   max |tick - 16th grid| %.3f ms' % (
        name, len(sel), np.median(offs), np.percentile(offs, 5), np.percentile(offs, 95), np.abs(grid - np.round(grid)).max() * BEAT / 4 * 1000))
# beat grid energy: kick band energy on beats vs off-beats in the drum sections
sos = signal.butter(4, [40, 110], 'bp', fs=SR, output='sos')
lo = np.abs(signal.sosfiltfilt(sos, m))
elo = np.convolve(lo, np.ones(960) / 960, 'same')
beats = np.arange(28.8, 64.0, BEAT)
on = np.array([elo[int((t + 0.02) * SR)] for t in beats])
off = np.array([elo[int((t + BEAT / 2 + 0.02) * SR)] for t in beats])
print('low band (40-110 Hz) level 20 ms after beats vs after off-beats: %.1f dB' % (20 * np.log10(on.mean() / off.mean())))
