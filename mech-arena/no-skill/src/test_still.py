"""Dev helper: render a few stills of game state at given sim time to tmp/."""
import sys
import time
import numpy as np
from PIL import Image
import game as G
import scene as SC
import gfx
from arena import World

seed = int(sys.argv[1])
times = [float(x) for x in sys.argv[2].split(',')]
w = World()
g = G.Game(seed, w).run()
frames = np.stack(g.frames)
R = gfx.Renderer()
static, slights = SC.build_arena(w)
R.set_static(static)
print('static', {k: len(v) for k, v in static.items()}, 'lights', len(slights))
for ti in times:
    k = min(len(frames) - 1, int(ti / G.DT))
    I = SC.Inst()
    for mid in range(4):
        SC.mech_rig(I, mid, frames[k, mid], dict(t=ti))
    SC.tank_instances(I, w, {}, ti)
    st = frames[k]
    import math
    cams = []
    for mid, (back, side, up, fov) in ((0, (-9.0, 4.0, 5.5, 50)), (1, (8.0, 5.0, 2.2, 45)), (3, (9.0, -4.0, 3.0, 40))):
        a = float(st[mid, 7])
        f = np.array([math.sin(a), 0, math.cos(a)]); l = np.array([math.cos(a), 0, -math.sin(a)])
        p = np.array([st[mid, 0], st[mid, 1], st[mid, 2]], float)
        cams.append((tuple(p + f * back + l * side + np.array([0, up, 0])), tuple(p + np.array([0, 3.4, 0])), fov))
    cams.append(((30, 16, -50), (0, 3, 0), 45))
    for ci, (eye, tgt, fov) in enumerate(cams):
        t0 = time.time()
        sc = dict(view=gfx.look_at(eye, tgt), fov=fov, cam=eye, dyn=I.arrays(), lights=slights, time=ti,
                  teamcol=[SC.TEAM[0]['emi'], SC.TEAM[1]['emi']], frame=0)
        R.render(sc)
        buf = R.read()
        t1 = time.time(); R.render(sc); buf = R.read(); print('pure render+read %.3f' % (time.time() - t1))
        img = Image.frombytes('RGB', (R.W, R.H), buf)
        img.save('../tmp/still_%05.1f_%d.png' % (ti, ci))
        print('t=%.1f cam%d %.3fs mean %.1f' % (ti, ci, time.time() - t0, np.frombuffer(buf, np.uint8).mean()))
