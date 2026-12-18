"""Caliber layout: tooth counts, modules, centres, escapement geometry (all mm / radians).

Going train (18,000 vph, 2.5 Hz):
  barrel 72  -> centre pinion 12      (barrel 1 rev / 6 h)
  centre 80  -> third pinion 10       (centre 1 rev / h, carries minute hand)
  third  75  -> cage pinion 10        (tourbillon cage 1 rev / min)
  fixed fourth 80 <-> escape pinion 8 (escape wheel 10 rev/min relative to cage)
  escape wheel 15 teeth -> 2*15*10 = 300 beats/min = 18,000 vph
"""
import numpy as np

rad = np.radians
TAU = 2 * np.pi

# ---- timeline (video seconds) -------------------------------------------------
BPM = 75.0
BEAT = 60.0 / BPM          # 0.8 s
BAR = 4 * BEAT             # 3.2 s
FPS = 30
DUR = 21 * BAR             # 67.2 s
NFRAMES = int(round(DUR * FPS))
T_REL = 6 * BAR            # 19.2  mainspring released, watch starts
T_SLOW = 9 * BAR           # 28.8  escapement, rate 0.25
T_HALF = 12 * BAR          # 38.4  balance, rate 0.5
T_REAL = 15 * BAR          # 48.0  tourbillon, rate 1
T_END_TICK = 20 * BAR      # 64.0  seconds hand lands on 12
BEAT_HZ = 5.0              # ticks per watch-second
TICK = 1.0 / BEAT_HZ

# ---- gear train ---------------------------------------------------------------
M_BC, N_BARREL, N_CPIN = 0.16, 72, 12
M_CT, N_CENTER, N_TPIN = 0.09, 80, 10
M_TQ, N_THIRD, N_QPIN = 0.10, 75, 10
M_FE, N_FOURTH, N_EPIN = 0.085, 80, 8
N_ESC = 15
M_RW, N_RATCHET, N_CROWN = 0.11, 48, 30

C = np.array([0.0, 0.0])                                   # centre wheel
B = M_BC * (N_BARREL + N_CPIN) / 2 * np.array([np.cos(rad(50)), np.sin(rad(50))])   # barrel
Q = np.array([0.0, -8.0])                                  # tourbillon axis
_dCT = M_CT * (N_CENTER + N_TPIN) / 2
_dTQ = M_TQ * (N_THIRD + N_QPIN) / 2
_y = (_dTQ ** 2 - _dCT ** 2 - Q[1] ** 2) / (2 * -Q[1]) * -1.0
# solve |T-C| = dCT, |T-Q| = dTQ
_ty = (_dCT ** 2 - _dTQ ** 2 + Q[1] ** 2) / (2 * Q[1])
_tx = np.sqrt(_dCT ** 2 - _ty ** 2)
T = np.array([_tx, _ty])                                   # third wheel
_dRC = M_RW * (N_RATCHET + N_CROWN) / 2
_u = np.array([9.0, 1.7]) - B
CR = B + _dRC * _u / np.linalg.norm(_u)                    # crown wheel
RM = 15.0                                                  # movement radius

# ---- z levels -----------------------------------------------------------------
Z = dict(
    barrel=(0.25, 2.05), barrel_teeth=(1.65, 2.05), cpin=(1.6, 2.1),
    center=(2.30, 2.48), tpin=(2.2, 2.62), third=(2.85, 3.0), qpin=(2.75, 3.1),
    ratchet=(2.3, 2.5), fourth=(3.3, 3.48), epin=(3.2, 3.62),
    cage_lo=(3.75, 4.0), esc=(4.45, 4.6), stone=(4.4, 4.66), roller=(4.75, 4.87),
    ebridge=(4.86, 5.02), bal=(5.25, 5.6), hs=(5.76, 5.92), cage_hi=(6.15, 6.4),
    dial=(7.0, 7.3), hands=7.6,
)

# ---- Swiss lever escapement (canonical frame: escape wheel at origin,
#      pallet pivot at (0, D_EP), balance axis at (0, D_EP + DF)) ----------------
RE = 1.5                               # escape wheel tip radius
D_EP = RE / np.cos(rad(30))            # pallets span 2.5 pitches = 60 deg
LP = RE * np.tan(rad(30))              # pivot -> stone distance
D_QE = M_FE * (N_FOURTH + N_EPIN) / 2  # escape wheel centre to cage axis (3.74)
DF = D_QE - D_EP                       # pallet pivot -> balance axis
RPIN = 0.55                            # impulse pin radius on roller
BANK = rad(7.5)                        # fork banking half angle
PITCH = TAU / N_ESC                    # 24 deg
W_P, W_T = 0.15, 0.12                  # pallet / tooth impulse face widths
H_T, H_P, LOCK = 0.075, 0.100, 0.030
DRAW_E, DRAW_X = rad(19.5), rad(4.5)
STONE_H = 0.78
OMEGA0 = rad(120) + (W_P + W_T) / (2 * RE)   # wheel orientation at progress s = 0


def fork_angle(theta):
    """Fork angle (rad, + = tip toward +x) while the impulse pin sits in the fork slot."""
    return np.arctan2(RPIN * np.sin(theta), DF - RPIN * np.cos(theta))


def _solve_theta_e():
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if fork_angle(mid) < BANK:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


THETA_E = _solve_theta_e()             # balance half lift angle (~20.8 deg)


def tooth_local():
    """Club tooth outline in (t, r): t along rotation (CW), r radial from tip circle."""
    return np.array([
        (-W_T / 2, 0.0),                 # heel (outermost)
        (W_T / 2, -H_T),                 # locking corner (leading)
        (W_T / 2 - 0.075, -H_T - 0.11),
        (-0.03, -0.27),
        (-0.24, -0.62),
        (-0.44, -0.62),
        (-0.215, -0.23),
        (-W_T / 2 - 0.02, -0.075),
    ])


def tooth_xy(k=0):
    """Tooth k in wheel-local cartesian coords (wheel orientation 0)."""
    tr = tooth_local()
    rho = RE + tr[:, 1]
    ang = -tr[:, 0] / RE + k * PITCH
    return np.stack([rho * np.cos(ang), rho * np.sin(ang)], 1)


def stone_xy(which):
    """Pallet stone polygon in canonical coords with the fork centred (phi = 0)."""
    A = rad(120) if which == 'entry' else rad(60)
    dr = DRAW_E if which == 'entry' else DRAW_X
    rA = -H_T - LOCK + LP * BANK
    tr = np.array([
        (-W_P / 2, rA),
        (W_P / 2, rA - H_P),
        (W_P / 2 + STONE_H * np.tan(dr), rA + STONE_H),
        (-W_P / 2 + STONE_H * np.tan(dr), rA + STONE_H),
    ])
    c = RE * np.array([np.cos(A), np.sin(A)])
    et = np.array([np.sin(A), -np.cos(A)])
    er = np.array([np.cos(A), np.sin(A)])
    return c + tr[:, :1] * et + tr[:, 1:] * er


def rot2(p, a, c=(0.0, 0.0)):
    c = np.asarray(c)
    ca, sa = np.cos(a), np.sin(a)
    q = np.asarray(p) - c
    return np.stack([q[..., 0] * ca - q[..., 1] * sa, q[..., 0] * sa + q[..., 1] * ca], -1) + c


PIV = np.array([0.0, D_EP])            # pallet pivot (canonical)
OBAL = np.array([0.0, D_EP + DF])      # balance axis (canonical)
