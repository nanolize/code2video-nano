import sys, os, numpy as np
sys.path.insert(0, 'src')
import render as RR
from camera import camera
R = RR.Renderer(960, 540, 8)
img = R.render(180, 6.0)
acc = np.frombuffer(R.f_acc.read(components=4, dtype='f4'), 'f4').reshape(540, 960, 4)
print('acc mean', acc.mean((0, 1)), 'max', acc.max((0, 1)), 'nonzero frac', (acc[..., 3] > 0).mean())
d = np.frombuffer(R.f_sh[0].read(attachment=-1, dtype='f4', components=1), 'f4')
print('shadow depth min/max/mean', d.min(), d.max(), d.mean(), 'frac<1', (d < 1).mean())
c = camera(6.0)
print('cam', c)
print('V bbox', R.sc.V[:, :3].min(0), R.sc.V[:, :3].max(0))
