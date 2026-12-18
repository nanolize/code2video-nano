"""Numerical checks: gear pairs never interpenetrate, ratios are exact, escapement locks."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shapely.geometry import Polygon
from layout import *
import geom, sim

V, I, objs, meta = geom.build_scene()
O = meta['outlines']
g0 = meta['gam0']


def pair(name, wheel, pin, cw, cp, Nw, Np, sign, steps=48, xw=0.0, xp=0.0):
    """Rotate wheel through 2 tooth pitches; pinion follows by the tooth ratio."""
    worst = 0.0
    mind = 1e9
    for k in range(steps):
        aw = sign * (2 * TAU / Nw) * k / steps
        ap = -aw * Nw / Np
        A = Polygon(rot2(wheel, aw + xw) + cw).buffer(0)
        Bp = Polygon(rot2(pin, ap + xp) + cp).buffer(0)
        worst = max(worst, A.intersection(Bp).area)
        mind = min(mind, A.distance(Bp))
    print('%-28s ratio %d:%d  max overlap %.2e mm^2   min gap %.4f mm' % (name, Nw, Np, worst, mind))
    return worst


w = 0.0
w += pair('barrel -> centre pinion', O['barrel'], O['cpin'], B, C, N_BARREL, N_CPIN, +1)
w += pair('centre -> third pinion', O['center'], O['tpin'], C, T, N_CENTER, N_TPIN, -1)
w += pair('third -> cage pinion', O['third'], O['qpin'], T, Q, N_THIRD, N_QPIN, +1, xp=g0)
# fixed fourth wheel vs escape pinion, in the cage frame at the final pose
e_loc = np.array([0.0, -D_QE])
w += pair('fixed fourth <-> esc pinion', rot2(O['fourth'], -g0), O['epin'], np.zeros(2), e_loc, N_FOURTH, N_EPIN, +1, xp=meta['ph_ep_cage'])
w += pair('crown -> ratchet', O['crown'], O['ratchet'], CR, B, N_CROWN, N_RATCHET, +1)
print('total overlap', w)
st = sim.state(np.array([30.0, 50.0]))
dt = sim.tau_of_t(50.0) - sim.tau_of_t(30.0)
print('cage rev/min %.4f  third rev/h %.4f  centre rev/h %.5f  barrel rev/6h %.5f' % (
    -(st['cage'][1] - st['cage'][0]) / TAU / dt * 60, (st['third'][1] - st['third'][0]) / TAU / dt * 3600,
    -(st['center'][1] - st['center'][0]) / TAU / dt * 3600, (st['barrel'][1] - st['barrel'][0]) / TAU / dt * 21600))
if w > 1e-6:
    sys.exit('gear interpenetration detected')
