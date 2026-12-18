import numpy as np, sys
sys.path.insert(0, 'src')
from layout import *
import sim
from PIL import Image, ImageDraw
phis, psis, free = sim.contact_table()
img = Image.fromarray((free.T[::-1] * 255).astype(np.uint8)).resize((NF_ := 644, 600), Image.NEAREST)
img.save('build/dbg_table.png')
# for each row list blocked intervals
for i in (0, 20, 40, 60, 80, 100, 120, 140, 160):
    f = free[i]
    b = np.nonzero(~f)[0]
    if len(b) == 0:
        print(i, 'all free'); continue
    brk = np.nonzero(np.diff(b) > 1)[0]
    starts = np.concatenate([[b[0]], b[brk + 1]]); ends = np.concatenate([b[brk], [b[-1]]])
    print('phi %+.2f deg blocked psi(deg):' % np.degrees(phis[i]), ['%.2f-%.2f' % (s * 24 / 1200, e * 24 / 1200) for s, e in zip(starts, ends)])
# draw geometry at several states
S = 420
def draw(phi, psi, fn):
    im = Image.new('RGB', (1400, 1000), 'white'); d = ImageDraw.Draw(im)
    def tp(p): return [(700 + S * x, 900 - S * y) for x, y in p]
    for k in range(N_ESC):
        d.polygon(tp(rot2(tooth_xy(k), OMEGA0 - psi)), outline='black', fill=(230, 200, 120))
    for w in ('entry', 'exit'):
        d.polygon(tp(rot2(stone_xy(w), -phi, PIV)), outline='red', fill=(255, 150, 150))
    d.ellipse([700 - 3, 900 - S * D_EP - 3, 700 + 3, 900 - S * D_EP + 3], fill='blue')
    im.save(fn)
d = sim.simulate(tsim=30.0)
th, s, tk = d['theta'], d['s'], d['ticks']
print('ticks', np.round(tk[-12:], 4))
# states around the last tick
i0 = int(tk[-3] / d['dt'])
for off in (-300, -150, -80, -40, -20, -10, -5, 0, 5, 10, 20, 60, 200):
    i = i0 + off
    phi = fork_angle(th[i]) if abs(th[i]) < THETA_E else np.sign(th[i]) * BANK
    print(off, 'theta %.2f phi %.2f s %.3f' % (np.degrees(th[i]), np.degrees(phi), np.degrees(s[i]) % 24))
    if off in (-300, -80, -20, 0, 20, 200):
        draw(phi, s[i], 'build/dbg_esc_%+d.png' % off)
