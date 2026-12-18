"""List cut-like frame changes (mean abs luma diff on 320x180 gray) and the gaps between them."""
import subprocess, sys, os
import numpy as np
path = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 28.0
FF = os.path.join(os.environ.get('FFDIR', ''), 'ffmpeg')
W, H = 320, 180
p = subprocess.Popen([FF, '-v', 'error', '-i', path, '-an', '-vf', 'scale=%d:%d,format=gray' % (W, H), '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
prev, d = None, []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    f = np.frombuffer(b, np.uint8).astype(np.int16)
    d.append(0.0 if prev is None else float(np.abs(f - prev).mean()))
    prev = f
d = np.array(d)
cuts = [i for i in range(len(d)) if d[i] > thr]
print('cuts (frame:YDIF, gap to previous):')
last = None
for c in cuts:
    print('  %5d  %6.2fs  ydif %.1f  gap %s' % (c, c / 60.0, d[c], '-' if last is None else c - last), '<-- SHORT' if last is not None and c - last < 40 else '')
    last = c
