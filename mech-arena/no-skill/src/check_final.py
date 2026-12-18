"""Self-check of the delivered film: container facts, decoded audio peak, per-frame luma scan
(black frames, exact repeats, single-frame glitches).  usage: check_final.py out/final.mp4 [ffmpeg_dir]"""
import json, subprocess, sys, os
import numpy as np

path = sys.argv[1]
ffdir = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('FFMPEG_BIN', '')
FF, FP = os.path.join(ffdir, 'ffmpeg'), os.path.join(ffdir, 'ffprobe')
info = json.loads(subprocess.check_output([FP, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))
for s in info['streams']:
    keys = ('codec_type', 'codec_name', 'profile', 'width', 'height', 'pix_fmt', 'r_frame_rate', 'avg_frame_rate', 'nb_frames', 'duration', 'color_space',
            'color_primaries', 'color_transfer', 'color_range', 'sample_rate', 'channels', 'bit_rate')
    print({k: s[k] for k in keys if k in s})
print('format duration', info['format']['duration'], 'size %.1f MB' % (int(info['format']['size']) / 1e6), 'bit_rate', info['format'].get('bit_rate'))

# ---- audio: decode the AAC track and measure
raw = subprocess.check_output([FF, '-v', 'error', '-i', path, '-vn', '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'])
a = np.frombuffer(raw, '<f4').reshape(-1, 2)
pk = float(np.abs(a).max())
rms = float(np.sqrt((a.astype(np.float64) ** 2).mean()))
print('audio decoded: %.3f s, peak %.2f dBFS, rms %.2f dBFS' % (len(a) / 48000.0, 20 * np.log10(pk + 1e-12), 20 * np.log10(rms + 1e-12)))
up = np.abs(__import__('scipy.signal', fromlist=['resample_poly']).resample_poly(a, 4, 1, axis=0)).max()
print('audio true peak (4x): %.2f dBFS' % (20 * np.log10(up + 1e-12)))
win = 48000
sil = [i for i in range(0, len(a) - win, win) if np.abs(a[i:i + win]).max() < 1e-4]
print('silent 1 s windows at (s):', [i // 48000 for i in sil])

# ---- video: gray 320x180 scan
W, H = 320, 180
p = subprocess.Popen([FF, '-v', 'error', '-i', path, '-an', '-vf', 'scale=%d:%d,format=gray' % (W, H), '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'],
                     stdout=subprocess.PIPE)
means, diffs, prev = [], [], None
frames = []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    f = np.frombuffer(b, np.uint8).astype(np.int16)
    means.append(f.mean())
    diffs.append(0.0 if prev is None else float(np.abs(f - prev).mean()))
    frames.append(f)
    prev = f
p.wait()
means, diffs = np.array(means), np.array(diffs)
n = len(means)
print('video frames decoded', n)
dark = [i for i in range(n) if means[i] < 6.0]
print('dark frames (mean<6):', (dark[0], dark[-1], len(dark)) if dark else None, ' ranges:', [i for i in dark if 60 < i < n - 60][:20])
rep = [i for i in range(1, n) if diffs[i] == 0.0]
print('exact repeats of previous frame:', len(rep), rep[:20])
# single-frame glitch: frame i far from both neighbours while the neighbours are close to each other
gl = []
for i in range(1, n - 1):
    d_nb = float(np.abs(frames[i + 1] - frames[i - 1]).mean())
    if diffs[i] > 12 and diffs[i + 1] > 12 and d_nb < 0.35 * min(diffs[i], diffs[i + 1]):
        gl.append((i, round(diffs[i], 1), round(diffs[i + 1], 1), round(d_nb, 1)))
print('single-frame glitch candidates:', gl[:20])
big = np.argsort(-diffs)[:25]
print('largest frame-to-frame changes (frame, YDIF):', sorted((int(i), round(float(diffs[i]), 1)) for i in big))
print('luma mean min/median/max: %.1f %.1f %.1f' % (means.min(), np.median(means), means.max()))
bright = [i for i in range(n) if means[i] > 200]
print('very bright frames (mean>200):', len(bright), bright[:20])
