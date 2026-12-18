"""QA helper: frame statistics (black frames, flashes, cuts) and storyboard sheets of an mp4.
usage: qa.py video.mp4 prefix [sheet_step_seconds]"""
import os, sys, subprocess
import numpy as np
from PIL import Image

FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')
src, prefix = sys.argv[1], sys.argv[2]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.6
W, H = 480, 270
cmd = [FFMPEG, '-v', 'error', '-i', src, '-vf', 'scale=%d:%d:flags=area' % (W, H), '-fps_mode', 'passthrough',
       '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
raw = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
n = len(fr)
fps = 30.0
lum = fr.astype(np.float32).mean(axis=3)
mean = lum.mean(axis=(1, 2))
dif = np.abs(np.diff(lum, axis=0)).mean(axis=(1, 2))
print('frames', n, ' duration %.3f s' % (n / fps))
print('mean luma: min %.1f (frame %d)  max %.1f (frame %d)' % (mean.min(), mean.argmin(), mean.max(), mean.argmax()))
inner = np.arange(n)[(np.arange(n) > 60) & (np.arange(n) < n - 80)]
print('darkest frames away from the fades:', [(int(i), round(float(mean[i]), 1)) for i in inner[np.argsort(mean[inner])[:5]]])
# single-frame flashes: luma deviates from both neighbours in the same direction
dev = mean[1:-1] - 0.5 * (mean[:-2] + mean[2:])
k = np.argsort(-np.abs(dev))[:8]
print('largest one-frame luma deviations:', [(int(i + 1), round((i + 1) / fps, 3), round(float(dev[i]), 2)) for i in k])
k = np.argsort(-dif)[:24]
print('largest frame-to-frame differences (frame, time, diff):')
for i in sorted(k):
    print('   %5d  %7.3f  %6.2f' % (i + 1, (i + 1) / fps, dif[i]))
# repeated frames (render stalls return the previous frame)
rep = np.where(dif < 0.02)[0]
print('near-identical consecutive frames:', len(rep), [int(i + 1) for i in rep[:20]])
np.save(prefix + '_dif.npy', dif)
# storyboard sheets
times = np.arange(step / 2, n / fps, step)
cols, rows = 4, 3
per = cols * rows
for s in range(0, len(times), per):
    sheet = Image.new('RGB', (cols * W, rows * H))
    for j, t in enumerate(times[s:s + per]):
        i = min(int(round(t * fps)), n - 1)
        sheet.paste(Image.fromarray(fr[i]), ((j % cols) * W, (j // cols) * H))
    fn = '%s_story_%d.png' % (prefix, s // per)
    sheet.save(fn)
    print('sheet', fn, 'times', np.round(times[s:s + per], 1))
