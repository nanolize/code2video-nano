"""Frame-level defect scan of the finished film (complements check.py):
   1. one-frame sparkles: a compact saturated blob present in a frame but in neither neighbour
      (what a non-finite HDR pixel looks like after bloom);
   2. cuts: exactly one large frame difference per cut (a blended 'ghost' frame gives two in a row);
   3. frames that differ strongly from both neighbours while the neighbours agree (single bad frame).
   usage: check_frames.py film.mp4"""
import sys, os, subprocess
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL
FF = os.environ.get('FFMPEG', 'ffmpeg')
film = sys.argv[1]
W, H = 960, 540
p = subprocess.Popen([FF, '-v', 'error', '-nostats', '-i', film, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                     stdout=subprocess.PIPE)
frames = []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    frames.append(np.frombuffer(b, np.uint8).reshape(H, W))
p.wait()
n = len(frames)
print('frames', n)
cuts = [int(round(s0 * TL.FPS)) for s0, s1 in TL.SHOTS[1:]]
# mean absolute difference between consecutive frames
md = np.zeros(n)
for i in range(1, n):
    md[i] = np.abs(frames[i].astype(np.int16) - frames[i - 1]).mean()

# 1. sparkles: candidate blobs per frame, then keep those isolated in space and time
cand = {}
for i in range(1, n - 1):
    if i in cuts or i + 1 in cuts:
        continue
    f = frames[i]
    nb = np.maximum(frames[i - 1], frames[i + 1])
    m = (f >= 225) & (nb <= 150)
    if m.sum() < 6:
        continue
    lab, k = ndimage.label(m)
    for j, sl in enumerate(ndimage.find_objects(lab)):
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        area = int((lab[sl] == j + 1).sum())
        if 6 <= area <= 900 and max(hh, ww) <= 3 * min(hh, ww) and area >= 0.45 * hh * ww:
            cand.setdefault(i, []).append((sl[1].start * 2, sl[0].start * 2, area))
sparkles, busy = [], []
for i, bl in sorted(cand.items()):
    if len(bl) > 3:                      # lightning glitter on the sea / rain lit by the beam: many glints per frame
        busy.append(i)
        continue
    for x, y, area in bl:
        if area < 12:
            continue
        near = any(abs(x - x2) < 60 and abs(y - y2) < 60 for k in (i - 2, i - 1, i + 1, i + 2) for x2, y2, _ in cand.get(k, []))
        if not near:                     # the lamp and the bolt foot flicker in place over several frames
            sparkles.append((i, round(i / TL.FPS, 2), x, y, area))
print('frames with many glints (lightning / beam, not judged):', len(busy), busy[:40])
print('isolated one-frame sparkles (frame, t, x, y, area):', sparkles)

# 2. cuts
bad_cuts = []
for c in cuts:
    base = np.median(md[max(c - 12, 1):c - 1])
    after = md[c + 1]
    before = md[c - 1]
    white = frames[c].mean() > 225 and frames[c - 1].mean() > 225 and frames[c].std() < 14      # a cut through a white-out
    ok = white or (md[c] > 2.0 * base and after < 0.6 * md[c] and before < 0.6 * md[c])
    print(f'cut at frame {c} ({c / TL.FPS:.2f}s): diffs before/at/after = {before:.1f} / {md[c]:.1f} / {after:.1f}  (baseline {base:.1f})', 'ok' if ok else 'CHECK')
    if not ok:
        bad_cuts.append(c)

# 3. single frames that disagree with both neighbours while the neighbours agree with each other
odd = []
for i in range(1, n - 1):
    if i in cuts or i + 1 in cuts:
        continue
    a = np.abs(frames[i + 1].astype(np.int16) - frames[i - 1]).mean()
    if md[i] > 6.0 and md[i + 1] > 6.0 and a < 0.35 * min(md[i], md[i + 1]):
        odd.append((i, round(i / TL.FPS, 2), round(md[i], 1), round(md[i + 1], 1), round(a, 1)))
print('frames unlike both neighbours (frame, t, d_prev, d_next, d_neighbours):', odd)
print('RESULT:', 'PASS' if not sparkles and not bad_cuts and not odd else 'CHECK')
