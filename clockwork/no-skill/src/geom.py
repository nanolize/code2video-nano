"""Procedural geometry of the watch: every part is built from tooth counts / dimensions."""
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity
import mapbox_earcut as earcut
from layout import *

NV = 17   # pos3 nrm3 obj1 f0(3) rough2 fin4 flag1

# ---- materials: f0 colour, flag (0 metal, 1 ruby, 2 lacquer/paint, 3 dial) -------------
MAT = dict(
    gold=dict(f0=(1.00, 0.74, 0.34)),
    rose=dict(f0=(0.98, 0.66, 0.46)),
    brass=dict(f0=(0.93, 0.70, 0.33)),
    steel=dict(f0=(0.60, 0.61, 0.63)),
    rhod=dict(f0=(0.70, 0.71, 0.74)),
    plate=dict(f0=(0.46, 0.47, 0.50)),
    dark=dict(f0=(0.10, 0.10, 0.11)),
    blued=dict(f0=(0.05, 0.11, 0.50)),
    spring=dict(f0=(0.30, 0.38, 0.62)),
    ruby=dict(f0=(0.74, 0.012, 0.055), flag=1),
    dial=dict(f0=(0.035, 0.085, 0.30), flag=3),
    black=dict(f0=(0.02, 0.02, 0.025)),
)
POL = (0.035, 0.035)
F_POL = (0, 0, 0, 0)
F_WALL = (8, 0, 0, 0)


def F_CIRC(c=(0, 0)):
    return (1, c[0], c[1], 0)


def F_RAD(c=(0, 0)):
    return (5, c[0], c[1], 0)


class Builder:
    def __init__(self):
        self.V, self.I, self.n = [], [], 0
        self.objs = {'world': 0}
        self.xf = None                       # optional (2x2 R, 2 t) applied to xy

    def oid(self, name):
        if name not in self.objs:
            self.objs[name] = len(self.objs)
        return self.objs[name]

    def add(self, P, N, tris, obj, mat, rough, fin):
        P = np.asarray(P, np.float32).reshape(-1, 3).copy()
        N = np.asarray(N, np.float32).reshape(-1, 3).copy()
        fin = np.array(fin, np.float32)
        if self.xf is not None:
            R, t = self.xf
            P[:, :2] = P[:, :2] @ R.T + t
            N[:, :2] = N[:, :2] @ R.T
            fin = fin.copy()
            if fin[0] in (1, 5):
                fin[1:3] = R @ fin[1:3] + t
            if fin[0] in (2, 3):
                fin[3] += np.arctan2(R[1, 0], R[0, 0])
        V = np.zeros((len(P), NV), np.float32)
        V[:, 0:3] = P
        V[:, 3:6] = N
        V[:, 6] = self.oid(obj)
        V[:, 7:10] = mat['f0']
        V[:, 10:12] = rough
        V[:, 12:16] = fin
        V[:, 16] = mat.get('flag', 0)
        self.V.append(V)
        self.I.append(np.asarray(tris, np.int64).reshape(-1) + self.n)
        self.n += len(P)

    def place(self, c=(0, 0), ang=0.0):
        ca, sa = np.cos(ang), np.sin(ang)
        self.xf = (np.array([[ca, -sa], [sa, ca]]), np.asarray(c, float))

    def unplace(self):
        self.xf = None

    def arrays(self):
        return np.concatenate(self.V), np.concatenate(self.I).astype(np.int32)


# ---- primitives ---------------------------------------------------------------------
def _ring(pts):
    pts = np.asarray(pts, float)
    if np.allclose(pts[0], pts[-1]):
        pts = pts[:-1]
    d = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1)
    pts = pts[d > 1e-7]
    e = np.roll(pts, -1, 0) - pts
    L = np.linalg.norm(e, axis=1, keepdims=True)
    ns = np.stack([e[:, 1], -e[:, 0]], 1) / L
    npv = np.roll(ns, 1, 0)
    dot = (ns * npv).sum(1)
    avg = ns + npv
    avg /= np.maximum(np.linalg.norm(avg, axis=1, keepdims=True), 1e-9)
    miter = (ns + npv) / np.maximum(1 + dot, 0.4)[:, None]
    smooth = dot > np.cos(rad(38))
    return pts, ns, avg, miter, smooth


def extrude(b, poly, z0, z1, obj, mat, top=F_POL, rtop=POL, wall=F_WALL, rwall=(0.06, 0.22),
            bevel=0.03, rbev=(0.03, 0.03), bottom=False, mat_bev=None):
    if poly.is_empty:
        return
    if isinstance(poly, MultiPolygon) or poly.geom_type == 'GeometryCollection':
        for g in poly.geoms:
            if g.geom_type == 'Polygon':
                extrude(b, g, z0, z1, obj, mat, top, rtop, wall, rwall, bevel, rbev, bottom, mat_bev)
        return
    poly = orient(poly, 1.0)
    rings = [np.asarray(poly.exterior.coords)] + [np.asarray(r.coords) for r in poly.interiors]
    capv, ends = [], []
    zb = z1 - bevel
    for rg in rings:
        pts, ns, avg, miter, smooth = _ring(rg)
        n = len(pts)
        if n < 3:
            continue
        ins = pts - bevel * miter
        capv.append(ins)
        ends.append((ends[-1] if ends else 0) + n)
        i0 = np.arange(n)
        i1 = (i0 + 1) % n
        na = np.where(smooth[i0, None], avg[i0], ns[i0])
        nb = np.where(smooth[i1, None], avg[i1], ns[i0])
        z = np.zeros(n)
        o = np.ones(n)
        # wall quads
        P = np.concatenate([np.c_[pts[i0], z + z0], np.c_[pts[i1], z + z0], np.c_[pts[i1], z + zb], np.c_[pts[i0], z + zb]])
        N = np.concatenate([np.c_[na, z], np.c_[nb, z], np.c_[nb, z], np.c_[na, z]])
        q = np.arange(n)
        tris = np.concatenate([np.c_[q, q + n, q + 2 * n], np.c_[q, q + 2 * n, q + 3 * n]])
        b.add(P, N, tris, obj, mat, rwall, wall)
        if bevel > 0:
            P = np.concatenate([np.c_[pts[i0], z + zb], np.c_[pts[i1], z + zb], np.c_[ins[i1], z + z1], np.c_[ins[i0], z + z1]])
            s = 0.7071
            N = np.concatenate([np.c_[na * s, o * s], np.c_[nb * s, o * s], np.c_[nb * s, o * s], np.c_[na * s, o * s]])
            b.add(P, N, tris, obj, mat_bev or mat, rbev, F_POL)
    if not capv:
        return
    cv = np.concatenate(capv)
    tri = earcut.triangulate_float64(cv, np.array(ends, np.uint32)).astype(np.int64)
    n = len(cv)
    b.add(np.c_[cv, np.full(n, z1)], np.tile([0, 0, 1.0], (n, 1)), tri, obj, mat, rtop, top)
    if bottom:
        cv2 = np.concatenate([_ring(r)[0] for r in rings])
        b.add(np.c_[cv2, np.full(len(cv2), z0)], np.tile([0, 0, -1.0], (len(cv2), 1)), tri, obj, mat, rwall, F_POL)


def lathe(b, prof, obj, mat, c=(0, 0), rough=POL, fin=F_POL, rflat=None, fflat=None, seg=64, M=None):
    """Revolve profile [(r, z)...] (traversed so the outside is on the right) about z at c.
    M: optional 4x4 applied afterwards (for parts with another axis)."""
    prof = np.asarray(prof, float)
    d = prof[1:] - prof[:-1]
    keep = np.linalg.norm(d, axis=1) > 1e-9
    n2 = np.stack([d[:, 1], -d[:, 0]], 1)
    n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-12)
    ang = np.linspace(0, TAU, seg + 1)
    ca, sa = np.cos(ang), np.sin(ang)
    ns = len(d)
    for j in range(ns):
        if not keep[j]:
            continue
        na, nb = n2[j], n2[j]
        if j > 0 and keep[j - 1] and n2[j] @ n2[j - 1] > np.cos(rad(38)):
            na = n2[j] + n2[j - 1]
            na = na / np.linalg.norm(na)
        if j < ns - 1 and keep[j + 1] and n2[j] @ n2[j + 1] > np.cos(rad(38)):
            nb = n2[j] + n2[j + 1]
            nb = nb / np.linalg.norm(nb)
        (r0, z0), (r1, z1) = prof[j], prof[j + 1]
        P = np.concatenate([np.c_[r0 * ca + c[0], r0 * sa + c[1], np.full(seg + 1, z0)],
                            np.c_[r1 * ca + c[0], r1 * sa + c[1], np.full(seg + 1, z1)]])
        N = np.concatenate([np.c_[na[0] * ca, na[0] * sa, np.full(seg + 1, na[1])],
                            np.c_[nb[0] * ca, nb[0] * sa, np.full(seg + 1, nb[1])]])
        q = np.arange(seg)
        m = seg + 1
        tris = np.concatenate([np.c_[q, q + 1, q + 1 + m], np.c_[q, q + 1 + m, q + m]])
        flat = abs(n2[j, 1]) > 0.95
        rr = rflat if (flat and rflat is not None) else rough
        ff = fflat if (flat and fflat is not None) else fin
        if M is not None:
            P = P @ M[:3, :3].T + M[:3, 3]
            N = N @ M[:3, :3].T
        b.add(P, N, tris, obj, mat, rr, ff)


def disc(c, r, n=96):
    a = np.linspace(0, TAU, n, endpoint=False)
    return Polygon(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def capsule(p0, p1, w, n=12):
    return LineString([tuple(p0), tuple(p1)]).buffer(w / 2, quad_segs=n)


def pol(r, a, c=(0, 0)):
    return np.array([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


# ---- gears --------------------------------------------------------------------------
def gear_outline(N, m, mate, kind='wheel', tf=0.48, ded=None, add_cap=1.5, phase=0.0, nfl=7):
    """Cycloidal watch gearing.  wheel: epicycloidal (ogival) addendum generated by a circle
    of half the mate's pitch radius, radial dedendum.  pinion: radial flanks + round tip.
    Tooth 0 is centred on angle `phase`.  Returns (points, tip radius)."""
    R = N * m / 2
    pts = []
    if kind == 'wheel':
        rho = mate * m / 4
        delta = tf * np.pi / N
        phi = np.linspace(0, np.pi * rho / R, 600)
        x = (R + rho) * np.cos(phi) - rho * np.cos((R + rho) / rho * phi)
        y = (R + rho) * np.sin(phi) - rho * np.sin((R + rho) / rho * phi)
        rr, psi = np.hypot(x, y), np.arctan2(y, x)
        ok = (psi < delta) & (rr < R + add_cap * m)
        k = int(np.argmin(ok)) if not ok.all() else len(ok) - 1
        idx = np.unique(np.linspace(0, max(k - 1, 1), nfl).astype(int))
        fr, fp = rr[idx], psi[idx]
        rtip = fr[-1]
        ded = 1.55 * m if ded is None else ded
        for t in range(N):
            a = phase + TAU * t / N
            pts.append((R - ded, a - np.pi / N))
            pts.append((R - ded, a - delta))
            pts += [(r_, a - delta + p_) for r_, p_ in zip(fr, fp)]
            if fp[-1] < delta - 1e-4:                       # truncated: flat top
                pts += [(r_, a + delta - p_) for r_, p_ in zip(fr[::-1], fp[::-1])]
            else:
                pts += [(r_, a + delta - p_) for r_, p_ in zip(fr[-2::-1], fp[-2::-1])]
            pts.append((R - ded, a + delta))
    else:
        delta = tf * np.pi / N
        ar = R * np.sin(delta)
        Rc = R * np.cos(delta)
        ded = 1.75 * m if ded is None else ded
        rtip = Rc + ar
        beta = np.linspace(-np.pi / 2, np.pi / 2, 9)
        for t in range(N):
            a = phase + TAU * t / N
            pts.append((R - ded, a - np.pi / N))
            pts.append((R - ded, a - delta))
            for bb in beta:
                xx, yy = Rc + ar * np.cos(bb), ar * np.sin(bb)
                pts.append((np.hypot(xx, yy), a + np.arctan2(yy, xx)))
            pts.append((R - ded, a + delta))
    pts = np.array(pts)
    return np.c_[pts[:, 0] * np.cos(pts[:, 1]), pts[:, 0] * np.sin(pts[:, 1])], rtip


def mesh_phase(alpha, Nw, tfw, Np, tfp, wheel_ccw):
    """Phases (tooth-centre angles) so that the wheel's driving flank touches the driven
    flank on the line of centres (direction alpha from wheel to pinion)."""
    dw, dp = tfw * np.pi / Nw, tfp * np.pi / Np
    if wheel_ccw:
        return alpha - dw, alpha + np.pi - dp
    return alpha + dw, alpha + np.pi + dp


TF_W, TF_P = 0.47, 0.36


def spoked(outline, r_rim, r_hub, n_arms, arm_w, a0=0.0, fillet=0.12):
    poly = Polygon(outline).buffer(0)
    ann = disc((0, 0), r_rim, 128).difference(disc((0, 0), r_hub, 48))
    arms = unary_union([affinity.rotate(box(0, -arm_w / 2, r_rim + 0.2, arm_w / 2), np.degrees(a0) + 360.0 * k / n_arms,
                                        origin=(0, 0)) for k in range(n_arms)])
    win = ann.difference(arms).buffer(-fillet).buffer(fillet, quad_segs=6)
    return poly.difference(win)


# ---- small parts --------------------------------------------------------------------
def screw(b, obj, c, ztop, r=0.42, ang=0.0, mat=None, h=0.22):
    mat = mat or MAT['blued']
    slot = affinity.rotate(box(-r * 1.2, -r * 0.13, r * 1.2, r * 0.13), np.degrees(ang), origin=(0, 0))
    head = disc((0, 0), r, 40).difference(slot)
    head = affinity.translate(head, c[0], c[1])
    extrude(b, head, ztop - h, ztop, obj, mat, top=F_POL, rtop=(0.03, 0.03), wall=F_POL, rwall=(0.05, 0.05),
            bevel=min(0.05, r * 0.14), rbev=(0.03, 0.03))
    lathe(b, [(0, ztop - h * 0.55), (r * 0.98, ztop - h * 0.55)], obj, MAT['black'], c=c, rough=(0.3, 0.3), seg=24)


def jewel(b, obj, c, ztop, r=0.42, chaton=True, pivot=True, screws=0, sa0=0.3):
    """Ruby bearing: domed stone with oil sink, optional gold chaton and chaton screws."""
    rh = 0.17 * r
    prof = [(rh, ztop - 0.20 * r), (rh * 1.6, ztop - 0.05 * r), (0.55 * r, ztop + 0.06 * r),
            (0.85 * r, ztop + 0.02 * r), (r, ztop - 0.07 * r), (r, ztop - 0.5 * r)]
    lathe(b, prof, obj, MAT['ruby'], c=c, rough=(0.03, 0.03), seg=48)
    if pivot:
        lathe(b, [(0, ztop - 0.12 * r), (rh * 0.95, ztop - 0.12 * r)], obj, MAT['steel'], c=c, rough=(0.1, 0.1), seg=16)
    if chaton:
        r2 = r + 0.26
        prof = [(r, ztop - 0.02), (r + 0.05, ztop + 0.03), (r2 - 0.06, ztop + 0.03), (r2, ztop - 0.03), (r2, ztop - 0.3)]
        lathe(b, prof, obj, MAT['gold'], c=c, rough=(0.04, 0.04), rflat=(0.05, 0.14), fflat=F_CIRC(c), seg=64)
    for k in range(screws):
        a = sa0 + TAU * k / screws
        screw(b, obj, pol(r + 0.62, a, c), ztop + 0.05, r=0.2, ang=a * 2.1 + 0.4, h=0.14)


def arbor(b, obj, c, z0, z1, r=0.14, mat=None):
    mat = mat or MAT['steel']
    lathe(b, [(r, z0), (r, z1 - r * 0.4), (r * 0.6, z1), (0, z1)], obj, mat, c=c, rough=(0.05, 0.05), seg=24)


def gear_part(b, obj, outline, z0, z1, mat, fin, rtop=(0.06, 0.26), bevel=0.012, poly=None):
    extrude(b, poly if poly is not None else Polygon(outline).buffer(0), z0, z1, obj, mat, top=fin, rtop=rtop,
            wall=F_POL, rwall=(0.07, 0.07), bevel=bevel, rbev=(0.03, 0.03), bottom=True)


# ---- mainspring (dynamic) --------------------------------------------------------------
MS = dict(ra=0.97, rb=5.02, p=0.165, h=0.115, L=175.0, nt=1.6, z0=0.55, z1=1.92)


def _ms_radius(n, n1, n2, ntot):
    """Radius as a function of turn number: packed at the arbor, open spiral, packed at the wall."""
    ra, rb, p, nt = MS['ra'], MS['rb'], MS['p'], MS['nt']
    ri, ro = ra + n1 * p, rb - n2 * p
    u = np.clip((n - n1) / nt, 0, 1)
    h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
    h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    rt = h00 * ri + h10 * p * nt + h01 * ro + h11 * p * nt
    return np.where(n < n1, ra + n * p, np.where(n > n1 + nt, rb - (ntot - n) * p, rt))


def _ms_len(n1, ntot):
    n2 = ntot - MS['nt'] - n1
    n = np.linspace(0, ntot, 4000)
    r = _ms_radius(n, n1, n2, ntot)
    return np.trapezoid(TAU * r, n)


def ms_solve(ntot):
    lo, hi = 0.2, ntot - MS['nt'] - 0.2
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if _ms_len(mid, ntot) > MS['L']:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def ms_ntot0(n1=1.2):
    """Turn count of the nearly unwound state (n1 turns on the arbor)."""
    lo, hi = 3.0, 40.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _ms_len(n1, mid) < MS['L']:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def mainspring_mesh(ntot, a_inner, center, per_turn=72, nmax=24.0):
    """Ribbon mesh in world coords; fixed vertex count (padded) so the VBO can be updated."""
    n1 = ms_solve(ntot)
    n2 = ntot - MS['nt'] - n1
    npts = int(nmax * per_turn)
    n = np.linspace(0, ntot, npts)
    r = _ms_radius(n, n1, n2, ntot)
    a = a_inner + TAU * n
    ca, sa = np.cos(a), np.sin(a)
    h = MS['h'] / 2
    z0, z1 = MS['z0'], MS['z1']
    cx, cy = center
    V = []
    def ring(rr, z, nx, nz):
        P = np.c_[cx + rr * ca, cy + rr * sa, np.full(npts, z)]
        N = np.c_[nx * ca, nx * sa, np.full(npts, nz)]
        return P, N
    faces = [(ring(r - h, z1, 0, 1), ring(r + h, z1, 0, 1)),          # top
             (ring(r + h, z0, 1, 0), ring(r + h, z1, 1, 0)),          # outer
             (ring(r - h, z1, -1, 0), ring(r - h, z0, -1, 0))]        # inner
    Ps, Ns, Ts = [], [], []
    base = 0
    q = np.arange(npts - 1)
    for (A, Bq) in faces:
        Ps += [A[0], Bq[0]]
        Ns += [A[1], Bq[1]]
        Ts.append(np.c_[q, q + 1, q + 1 + npts, q, q + 1 + npts, q + npts].reshape(-1) + base)
        base += 2 * npts
    P, N = np.concatenate(Ps), np.concatenate(Ns)
    V = np.zeros((len(P), NV), np.float32)
    V[:, 0:3] = P
    V[:, 3:6] = N
    V[:, 6] = 0
    V[:, 7:10] = MAT['spring']['f0']
    V[:, 10:12] = (0.05, 0.16)
    V[:, 12:16] = (8, 0, 0, 0)
    V[:, 16] = 0
    V[:2 * npts, 10:12] = (0.10, 0.10)       # top edge
    V[:2 * npts, 12] = 0
    return V, np.concatenate(Ts).astype(np.int32), n1


# ---- hairspring (animated in the vertex shader) ----------------------------------------
HS = dict(r0=0.52, r1=2.2, turns=11.0, th=0.045, a_stud=rad(90.0))


def hairspring(b):
    """Vertices carry (u, radial offset, z) and a face code; the shader bends the coil."""
    npts = int(HS['turns'] * 110)
    u = np.linspace(0, 1, npts)
    z0, z1 = Z['hs']
    h = HS['th'] / 2
    faces = [((-h, z1), (h, z1), 0), ((h, z0), (h, z1), 1), ((-h, z1), (-h, z0), 2)]
    q = np.arange(npts - 1)
    for (A, Bq, code) in faces:
        P = np.concatenate([np.c_[u, np.full(npts, A[0]), np.full(npts, A[1])], np.c_[u, np.full(npts, Bq[0]), np.full(npts, Bq[1])]])
        N = np.tile([code, 0, 0], (2 * npts, 1))
        tris = np.c_[q, q + 1, q + 1 + npts, q, q + 1 + npts, q + npts]
        b.add(P, N, tris, 'cage', MAT['blued'], (0.05, 0.12) if code else (0.08, 0.08), (9, 0, 0, 0))


# ---- the scene ---------------------------------------------------------------------------
def fork_polys():
    """Pallet fork outline and stones in fork-local coords (pivot at origin, canonical axes)."""
    st = {w: Polygon(stone_xy(w) - PIV) for w in ('entry', 'exit')}
    slot_y = DF - RPIN
    lever = Polygon([(-0.19, 0), (0.19, 0), (0.11, slot_y - 0.22), (-0.11, slot_y - 0.22)])
    head = Polygon([(-0.11, slot_y - 0.25), (0.11, slot_y - 0.25), (0.30, slot_y + 0.02), (0.33, slot_y + 0.17),
                    (0.25, slot_y + 0.19), (0.105, slot_y + 0.10), (0.105, slot_y - 0.11), (-0.105, slot_y - 0.11),
                    (-0.105, slot_y + 0.10), (-0.25, slot_y + 0.19), (-0.33, slot_y + 0.17), (-0.30, slot_y + 0.02)])
    parts = [lever, head, disc((0, 0), 0.24, 32)]
    for w in ('entry', 'exit'):
        pts = np.asarray(st[w].exterior.coords)[:-1]
        top = 0.5 * (pts[2] + pts[3])
        bot = 0.5 * (pts[0] + pts[1])
        grip = top + 0.42 * (bot - top)
        parts.append(capsule((0, 0), top + 0.10 * (bot - top), 0.30))
        clamp = Polygon([pts[3], pts[2], pts[2] + 0.55 * (pts[1] - pts[2]), pts[3] + 0.55 * (pts[0] - pts[3])]).buffer(0.075, quad_segs=4)
        parts.append(clamp)
    body = unary_union(parts)
    body = body.difference(unary_union([st['entry'].buffer(0.004), st['exit'].buffer(0.004)]))
    return body, st


def esc_wheel_poly():
    teeth = [Polygon(tooth_xy(k)) for k in range(N_ESC)]
    rim = disc((0, 0), 0.93, 96).difference(disc((0, 0), 0.74, 96))
    arms = [affinity.rotate(box(0, -0.07, 0.8, 0.07), 90.0 * k + 20, origin=(0, 0)) for k in range(4)]
    hub = disc((0, 0), 0.25, 40)
    return unary_union(teeth + [rim, hub] + arms).buffer(0)


def build_scene():
    b = Builder()
    meta = {}
    G, RH, ST, BR = MAT['gold'], MAT['rhod'], MAT['steel'], MAT['brass']
    BRUSH = (0.06, 0.28)
    # ================= main plate, holder ring =================
    extrude(b, disc((0, 0), RM, 256), -0.8, 0.0, 'world', MAT['plate'], top=(4, 0, 0, 0), rtop=(0.07, 0.24), bevel=0.0)
    lathe(b, [(RM - 0.02, 0.0), (RM + 0.05, 2.6), (RM + 0.25, 2.9), (RM + 1.3, 2.9), (RM + 1.6, 2.5), (RM + 1.6, -0.8)], 'world', G,
          rough=(0.05, 0.05), rflat=(0.05, 0.2), fflat=F_CIRC(), seg=256)

    # ================= barrel =================
    zb0, zb1 = Z['barrel']
    rp_b = N_BARREL * M_BC / 2
    a_bc = np.arctan2(*(C - B)[::-1])
    ph_b, ph_cp = mesh_phase(a_bc, N_BARREL, TF_W, N_CPIN, TF_P, True)      # barrel CCW drives centre pinion
    meta['ph_barrel'] = ph_b
    ol, rt = gear_outline(N_BARREL, M_BC, N_CPIN, 'wheel', TF_W, phase=ph_b)
    ring = Polygon(ol).buffer(0).difference(disc((0, 0), 5.36, 160))
    gear_part(b, 'barrel', None, Z['barrel_teeth'][0], Z['barrel_teeth'][1], BR, F_CIRC(), bevel=0.02, poly=ring)
    lathe(b, [(5.40, zb0), (5.40, zb1 - 0.03), (5.37, zb1), (5.08, zb1), (5.04, zb1 - 0.04), (5.04, 0.47), (1.0, 0.47)], 'barrel', BR,
          rough=(0.07, 0.3), fin=F_WALL, rflat=(0.06, 0.25), fflat=F_CIRC(), seg=192)
    # barrel arbor + ratchet wheel + screw (turn together when winding)
    a_rc = np.arctan2(*(B - CR)[::-1])                                       # crown -> ratchet
    ph_cr, ph_r = mesh_phase(a_rc, N_CROWN, TF_W, N_RATCHET, TF_W, True)     # crown CCW drives ratchet CW
    meta['ph_ratchet'] = ph_r
    lathe(b, [(MS['ra'] - 0.02, 0.3), (MS['ra'] - 0.02, 2.3)], 'ratchet', ST, rough=(0.06, 0.2), fin=F_WALL, seg=64)
    olr, rtr = gear_outline(N_RATCHET, M_RW, N_CROWN, 'wheel', TF_W, phase=ph_r, ded=1.7 * M_RW)
    meta['ratchet_outline'] = olr
    rpoly = spoked(olr, N_RATCHET * M_RW / 2 - 0.62, 0.95, 3, 0.52, a0=0.4, fillet=0.16).difference(disc((0, 0), 0.62, 48))
    gear_part(b, 'ratchet', None, Z['ratchet'][0], Z['ratchet'][1], RH, F_RAD(), rtop=(0.05, 0.30), bevel=0.02, poly=rpoly)
    lathe(b, [(0.62, 2.38), (0.0, 2.38)], 'ratchet', ST, rough=(0.1, 0.1), seg=32)
    screw(b, 'ratchet', (0, 0), 2.62, r=0.56, ang=0.5, h=0.3)
    # crown wheel
    olc, _ = gear_outline(N_CROWN, M_RW, N_RATCHET, 'wheel', TF_W, phase=ph_cr, ded=1.7 * M_RW)
    cpoly = Polygon(olc).buffer(0).difference(disc((0, 0), 0.75, 48))
    gear_part(b, 'crown', None, Z['ratchet'][0], Z['ratchet'][1], RH, F_CIRC(), rtop=(0.05, 0.30), bevel=0.02, poly=cpoly)
    lathe(b, [(0.75, 2.42), (0.0, 2.42)], 'crown', ST, rough=(0.1, 0.1), seg=32)
    screw(b, 'crown', (0, 0), 2.64, r=0.62, ang=1.3, h=0.3)
    lathe(b, [(0.95, 0.0), (0.95, 2.28), (0.0, 2.28)], 'world', ST, c=CR, rough=(0.08, 0.2), fin=F_WALL, seg=48)
    # winding stem + pinion (axis along x)
    Mx = np.eye(4)
    Mx[:3, :3] = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])           # z -> x
    lathe(b, [(0.0, -1.2), (0.38, -1.2), (0.38, 8.6), (0.0, 8.6)], 'stem', ST, rough=(0.05, 0.15), fin=F_POL, seg=32, M=Mx)
    olw, _ = gear_outline(14, 0.115, 14, 'pinion', 0.42)
    b_tmp = Builder()
    extrude(b_tmp, Polygon(olw).buffer(0), -0.5, 0.5, 'stem', ST, bevel=0.03, rtop=(0.06, 0.06), bottom=True, wall=F_POL, rwall=(0.06, 0.06))
    Vt, It = b_tmp.arrays()
    Pt = Vt[:, 0:3] @ Mx[:3, :3].T
    Nt = Vt[:, 3:6] @ Mx[:3, :3].T
    b.add(Pt, Nt, It, 'stem', ST, (0.06, 0.06), F_POL)
    meta['stem_c'] = np.array([CR[0] + 0.25, CR[1] - 1.75, 1.35])
    # click (pawl)
    r_rt = N_RATCHET * M_RW / 2
    a_click = rad(215.0)
    meta['click_tip_ang'] = a_click
    Lc = 1.55
    tip0 = pol(r_rt + 0.0, a_click, B)
    piv = tip0 + Lc * np.array([np.cos(a_click + rad(72)), np.sin(a_click + rad(72))])
    meta['click_piv'] = piv
    meta['click_L'] = Lc
    pawl = Polygon([(-0.32, -0.3), (0.2, -0.36), (Lc - 0.02, -0.035), (Lc + 0.0, 0.0), (Lc - 0.14, 0.14), (0.3, 0.34), (-0.3, 0.32)]).union(disc((0, 0), 0.42, 32))
    extrude(b, pawl, Z['ratchet'][0] + 0.01, Z['ratchet'][1] + 0.02, 'click', ST, top=(2, 0, 0, 0.0), rtop=(0.05, 0.25), bevel=0.035, wall=F_POL, rwall=(0.05, 0.05))
    screw(b, 'click', (0, 0), 2.66, r=0.3, ang=0.9, h=0.2)
    lathe(b, [(0.5, 0.0), (0.5, 2.28), (0.0, 2.28)], 'world', ST, c=piv, rough=(0.08, 0.2), fin=F_WALL, seg=32)

    # ================= centre wheel =================
    a_ct = np.arctan2(*(T - C)[::-1])
    ph_c, ph_tp = mesh_phase(a_ct, N_CENTER, TF_W, N_TPIN, TF_P, False)      # centre wheel CW
    olcw, _ = gear_outline(N_CENTER, M_CT, N_TPIN, 'wheel', TF_W, phase=ph_c)
    rpc = N_CENTER * M_CT / 2
    gear_part(b, 'center', None, Z['center'][0], Z['center'][1], G, F_CIRC(), poly=spoked(olcw, rpc - 0.52, 0.62, 5, 0.34, a0=0.3))
    olp, _ = gear_outline(N_CPIN, M_BC, N_BARREL, 'pinion', TF_P, phase=ph_cp)
    gear_part(b, 'center', olp, Z['cpin'][0], Z['cpin'][1], ST, F_POL, rtop=(0.05, 0.05), bevel=0.02)
    lathe(b, [(0.24, -0.2), (0.24, 7.75), (0.0, 7.75)], 'center', ST, rough=(0.05, 0.12), fin=F_WALL, seg=32)
    meta['outlines'] = dict(barrel=ol, cpin=olp, center=olcw, ratchet=olr, crown=olc)

    # ================= third wheel =================
    a_tq = np.arctan2(*(Q - T)[::-1])
    ph_t, ph_qp = mesh_phase(a_tq, N_THIRD, TF_W, N_QPIN, TF_P, True)        # third wheel CCW
    olt, _ = gear_outline(N_THIRD, M_TQ, N_QPIN, 'wheel', TF_W, phase=ph_t)
    rpt = N_THIRD * M_TQ / 2
    gear_part(b, 'third', None, Z['third'][0], Z['third'][1], G, F_CIRC(), poly=spoked(olt, rpt - 0.5, 0.55, 5, 0.3, a0=0.9))
    oltp, _ = gear_outline(N_TPIN, M_CT, N_CENTER, 'pinion', TF_P, phase=ph_tp)
    gear_part(b, 'third', oltp, Z['tpin'][0], Z['tpin'][1], ST, F_POL, rtop=(0.05, 0.05), bevel=0.012)
    arbor(b, 'third', (0, 0), 0.0, 3.2, r=0.15)
    meta['outlines'].update(third=olt, tpin=oltp)

    # ================= tourbillon =================
    GAM0 = rad(-52.0)                      # cage orientation at the final tick
    meta['gam0'] = GAM0
    e_loc = np.array([0.0, -D_QE])         # escape wheel centre in cage frame
    p_loc = np.array([0.0, -DF])           # pallet pivot in cage frame
    alpha_e = -np.pi / 2
    # fixed fourth wheel (world): in the cage frame it turns CCW and drives the escape pinion
    ph_f_cage, ph_ep_cage = mesh_phase(alpha_e, N_FOURTH, TF_W, N_EPIN, 0.40, True)
    olf, _ = gear_outline(N_FOURTH, M_FE, N_EPIN, 'wheel', TF_W, phase=ph_f_cage + GAM0)
    rpf = N_FOURTH * M_FE / 2
    fpoly = spoked(olf, rpf - 0.75, 1.45, 3, 0.55, a0=np.arctan2(*(T - Q)[::-1]) + np.pi).difference(disc((0, 0), 0.95, 48))
    b.place(Q)
    gear_part(b, 'world', None, Z['fourth'][0], Z['fourth'][1], RH, F_CIRC(), rtop=(0.05, 0.22), poly=fpoly)
    a_t = np.arctan2(*(T - Q)[::-1])
    for k, da in enumerate((np.pi, np.pi - rad(100), np.pi + rad(100))):
        pc = pol(rpf - 0.42, a_t + da)
        lathe(b, [(0.26, 0.0), (0.26, Z['fourth'][0]), (0, Z['fourth'][0])], 'world', ST, c=pc, rough=(0.06, 0.18), fin=F_WALL, seg=32)
        screw(b, 'world', pc, Z['fourth'][1] + 0.1, r=0.24, ang=k * 1.1, h=0.16)
    b.unplace()
    meta['outlines'].update(fourth=olf)
    # ---- cage (object frame: origin Q) ----
    olq, _ = gear_outline(N_QPIN, M_TQ, N_THIRD, 'pinion', TF_P, phase=ph_qp - GAM0)
    meta['outlines'].update(qpin=olq)
    gear_part(b, 'cage', olq, Z['qpin'][0], Z['qpin'][1], ST, F_POL, rtop=(0.05, 0.05), bevel=0.012)
    lathe(b, [(0.2, 0.0), (0.2, Z['cage_lo'][0])], 'cage', ST, rough=(0.05, 0.12), fin=F_WALL, seg=24)
    pil = [pol(5.2, rad(90 + 120 * k)) for k in range(3)]
    zl0, zl1 = Z['cage_lo']
    lo = unary_union([disc((0, 0), 1.15, 64)] + [capsule((0, 0), p, 0.8) for p in pil] + [disc(p, 0.55, 32) for p in pil]
                     + [capsule((0, 0), (0, -5.45), 0.74), disc((0, -5.45), 0.45, 32)])
    lo = lo.buffer(-0.25).buffer(0.25, quad_segs=8).buffer(0.3, quad_segs=8).buffer(-0.3, quad_segs=8)
    extrude(b, lo, zl0, zl1, 'cage', ST, top=F_CIRC(), rtop=(0.05, 0.16), bevel=0.07, bottom=True)
    for p in pil:
        lathe(b, [(0.2, zl1), (0.2, Z['cage_hi'][0])], 'cage', ST, c=p, rough=(0.04, 0.04), seg=24)
        screw(b, 'cage', p, Z['cage_hi'][1] + 0.1, r=0.27, ang=p[0] * 3, h=0.16)
    zh0, zh1 = Z['cage_hi']
    hi = unary_union([disc((0, 0), 0.95, 64)] + [capsule((0, 0), p, 0.62) for p in pil] + [disc(p, 0.5, 32) for p in pil])
    hi = hi.buffer(0.35, quad_segs=8).buffer(-0.35, quad_segs=8)
    hi = hi.difference(disc((0, 0), 0.5, 48))
    extrude(b, hi, zh0, zh1, 'cage', ST, top=F_POL, rtop=(0.04, 0.04), bevel=0.08, bottom=True)
    jewel(b, 'cage', (0, 0), zh1 + 0.02, r=0.3, chaton=True, screws=2, sa0=rad(30))
    jewel(b, 'cage', (0, 0), zl1 + 0.0, r=0.26, chaton=False)
    jewel(b, 'cage', p_loc, zl1, r=0.2, chaton=False)
    jewel(b, 'cage', e_loc, zl1, r=0.2, chaton=False)
    # escapement bridge
    ze0, ze1 = Z['ebridge']
    eb = unary_union([capsule((0, -DF + 0.1), (0, -5.45), 0.4), disc(p_loc, 0.34, 32), disc(e_loc, 0.34, 32), disc((0, -5.45), 0.4, 32)])
    extrude(b, eb, ze0, ze1, 'cage', ST, top=(2, 0, 0, np.pi / 2), rtop=(0.05, 0.2), bevel=0.05, bottom=True)
    lathe(b, [(0.17, zl1), (0.17, ze0)], 'cage', ST, c=(0, -5.45), rough=(0.04, 0.04), seg=24)
    screw(b, 'cage', (0, -5.45), ze1 + 0.09, r=0.24, ang=0.7, h=0.15)
    jewel(b, 'cage', p_loc, ze1 + 0.01, r=0.17, chaton=False)
    jewel(b, 'cage', e_loc, ze1 + 0.01, r=0.17, chaton=False)
    # hairspring stud
    stud = pol(HS['r1'], HS['a_stud'])
    lathe(b, [(0.13, Z['hs'][0] - 0.05), (0.13, zh0)], 'cage', ST, c=stud, rough=(0.04, 0.04), seg=20)
    hairspring(b)

    # ---- escape wheel (own frame at its centre) ----
    ze = Z['esc']
    extrude(b, esc_wheel_poly(), ze[0], ze[1], 'esc', G, top=F_CIRC(), rtop=(0.04, 0.12), wall=F_POL, rwall=(0.04, 0.04), bevel=0.012, bottom=True)
    ole, _ = gear_outline(N_EPIN, M_FE, N_FOURTH, 'pinion', 0.40, phase=0.0)
    meta['outlines'].update(epin=ole)
    meta['ph_ep_cage'] = ph_ep_cage
    gear_part(b, 'epin', ole, Z['epin'][0], Z['epin'][1], ST, F_POL, rtop=(0.05, 0.05), bevel=0.01)
    arbor(b, 'esc', (0, 0), Z['epin'][0], ze1 - 0.02, r=0.085)
    # ---- pallet fork (own frame at the pivot) ----
    body, st = fork_polys()
    extrude(b, body, ze[0] + 0.02, ze[1] - 0.02, 'fork', ST, top=(2, 0, 0, np.pi / 2), rtop=(0.04, 0.14), wall=F_POL, rwall=(0.04, 0.04), bevel=0.014, bottom=True)
    for w in ('entry', 'exit'):
        extrude(b, st[w], Z['stone'][0], Z['stone'][1], 'fork', MAT['ruby'], top=F_POL, rtop=(0.03, 0.03), wall=F_POL, rwall=(0.03, 0.03), bevel=0.022, bottom=True)
    arbor(b, 'fork', (0, 0), zl1, ze1 - 0.02, r=0.07)
    # ---- balance (own frame at its axis) ----
    zb = Z['bal']
    rim = disc((0, 0), 4.3, 192).difference(disc((0, 0), 3.82, 192))
    extrude(b, rim, zb[0], zb[1], 'bal', G, top=F_CIRC(), rtop=(0.05, 0.22), bevel=0.05, wall=F_WALL, rwall=(0.05, 0.2), bottom=True)
    sp = unary_union([box(-3.9, -0.27, 3.9, 0.27), disc((0, 0), 0.7, 48)])
    sp = sp.intersection(disc((0, 0), 3.9, 192)).buffer(0.25, quad_segs=6).buffer(-0.25, quad_segs=6)
    extrude(b, sp, zb[0] + 0.05, zb[1] - 0.08, 'bal', G, top=(2, 0, 0, 0.0), rtop=(0.05, 0.2), bevel=0.05, bottom=True)
    for k in range(14):
        a = TAU * (k + 0.5) / 14
        ca, sa = np.cos(a), np.sin(a)
        Mr = np.eye(4)
        Mr[:3, :3] = np.array([[0, -sa, ca], [0, ca, sa], [-1, 0, 0]])       # z -> radial
        Mr[:3, 3] = (4.28 * ca, 4.28 * sa, 0.5 * (zb[0] + zb[1]))
        lathe(b, [(0.13, 0.0), (0.13, 0.22), (0.10, 0.27), (0.0, 0.27)], 'bal', G if k % 2 else MAT['rose'], rough=(0.04, 0.04), seg=16, M=Mr)
    lathe(b, [(0.12, Z['cage_lo'][1] - 0.05), (0.12, 6.2), (0.05, 6.3), (0.0, 6.3)], 'bal', ST, rough=(0.04, 0.04), seg=24)
    zr = Z['roller']
    lathe(b, [(0.12, zr[0]), (0.72, zr[0]), (0.72, zr[1]), (0.12, zr[1])], 'bal', ST, rough=(0.04, 0.04), rflat=(0.04, 0.12), fflat=F_CIRC(), seg=64)
    lathe(b, [(0.0, Z['stone'][0] - 0.02), (0.085, Z['stone'][0] - 0.02), (0.085, zr[0])], 'bal', MAT['ruby'], c=(0, -RPIN), rough=(0.03, 0.03), seg=24)
    lathe(b, [(0.3, Z['hs'][0] - 0.06), (HS['r0'], Z['hs'][0] - 0.06), (HS['r0'], Z['hs'][1] + 0.05), (0.3, Z['hs'][1] + 0.05)], 'bal', G, rough=(0.04, 0.04),
          rflat=(0.04, 0.12), fflat=F_CIRC(), seg=48)

    # ================= bridges =================
    wedge = Polygon([(0, 0)] + [tuple(pol(14.72, a)) for a in np.linspace(rad(108), rad(243), 120)])
    lb = wedge.difference(unary_union([disc(C, 4.55, 96), disc(B, 6.55, 96), disc(Q, 6.35, 96), disc(T, 4.3, 64)]))
    lb = lb.buffer(-0.5).buffer(0.5, quad_segs=10)
    extrude(b, lb, 0.0, 3.3, 'world', RH, top=(3, 0, 0, rad(24)), rtop=(0.06, 0.24), bevel=0.13, wall=F_WALL, rwall=(0.06, 0.25))
    fing = unary_union([capsule((-6.2, 1.2), (0, 0), 1.5), disc((0, 0), 1.1, 48)]).difference(disc((0, 0), 0.5, 32))
    fing = fing.difference(lb.buffer(-0.3))
    extrude(b, fing, 2.78, 3.3, 'world', RH, top=(3, 0, 0, rad(24)), rtop=(0.06, 0.24), bevel=0.13, wall=F_WALL, rwall=(0.06, 0.25), bottom=True)
    jewel(b, 'world', (0, 0), 3.32, r=0.52, chaton=False, pivot=False)
    lathe(b, [(0.78, 3.28), (0.83, 3.36), (1.0, 3.36), (1.06, 3.3)], 'world', G, rough=(0.04, 0.04), rflat=(0.05, 0.14), fflat=F_CIRC(), seg=64)
    for (cx, cy, r_) in ((-8.9, 3.9, 0.5), (-10.6, -2.6, 0.42), (-6.9, -6.3, 0.36)):
        jewel(b, 'world', (cx, cy), 3.33, r=r_, chaton=True, screws=3, sa0=cx)
    for k, (cx, cy) in enumerate(((-4.3, 12.2), (-12.9, 3.2), (-12.0, -6.4), (-5.6, -11.9), (-6.6, 6.6))):
        screw(b, 'world', (cx, cy), 3.42, r=0.6, ang=0.7 + 1.3 * k, h=0.3)
    # third wheel cock
    foot = np.array([9.6, -5.4])
    tc = unary_union([capsule(T, foot, 1.15), disc(T, 0.6, 40)])
    extrude(b, tc, 3.15, 3.46, 'world', RH, top=(3, 0, 0, rad(-60)), rtop=(0.06, 0.24), bevel=0.09, wall=F_WALL, rwall=(0.06, 0.25), bottom=True)
    ft = unary_union([disc(foot, 1.5, 64), capsule(foot, foot + np.array([2.4, -1.3]), 2.2)]).intersection(disc((0, 0), 14.7, 200))
    extrude(b, ft, 0.0, 3.46, 'world', RH, top=(3, 0, 0, rad(-60)), rtop=(0.06, 0.24), bevel=0.11, wall=F_WALL, rwall=(0.06, 0.25))
    jewel(b, 'world', T, 3.48, r=0.3, chaton=False)
    screw(b, 'world', foot + np.array([0.9, -0.5]), 3.58, r=0.55, ang=2.2, h=0.3)
    # barrel-side decorative plate between crown wheel and edge (keyless cover)
    kc = Polygon([tuple(pol(14.72, a)) for a in np.linspace(rad(-16), rad(13), 40)] + [(10.4, 3.3), (9.9, 0.6), (10.6, -2.6)])
    kc = kc.buffer(-0.4).buffer(0.4, quad_segs=10)
    extrude(b, kc, 0.0, 2.2, 'world', RH, top=(3, 0, 0, rad(80)), rtop=(0.06, 0.24), bevel=0.12, wall=F_WALL, rwall=(0.06, 0.25))
    screw(b, 'world', (12.6, 1.9), 2.32, r=0.5, ang=0.3, h=0.3)
    screw(b, 'world', (12.6, -2.2), 2.32, r=0.5, ang=1.9, h=0.3)

    # ================= dial side (fades in/out) =================
    zd0, zd1 = Z['dial']
    dpoly = disc((0, 0), RM + 0.25, 256).difference(disc((0, 0), 0.55, 48))
    extrude(b, dpoly, zd0, zd1, 'dial', MAT['dial'], top=(7, 0, 0, 0), rtop=(0.10, 0.42), bevel=0.0, wall=F_POL, bottom=True)
    for hmark in range(12):
        a = np.pi / 2 - TAU * hmark / 12
        ca, sa = np.cos(a), np.sin(a)
        b.place((0, 0), a)
        offs = (-0.42, 0.42) if hmark == 0 else (0.0,)
        for o in offs:
            wid = 0.62 if hmark % 3 == 0 else 0.46
            r0_, r1_ = (10.2, 12.9) if hmark % 3 == 0 else (11.1, 12.9)
            extrude(b, box(r0_, o - wid / 2, r1_, o + wid / 2), zd1, zd1 + 0.42, 'dial', MAT['rose'], top=(2, 0, 0, 0.0), rtop=(0.04, 0.10),
                    bevel=0.16, rbev=(0.03, 0.03), wall=F_POL, rwall=(0.04, 0.04))
        b.unplace()
    lathe(b, [(RM - 0.15, zd1), (RM - 0.1, zd1 + 1.2), (RM + 0.5, zd1 + 1.75), (RM + 1.6, zd1 + 1.85), (RM + 2.7, zd1 + 1.45), (RM + 3.3, zd1 + 0.5),
              (RM + 3.5, zd1 - 1.5), (RM + 3.5, -3.0)], 'dial', MAT['rose'], rough=(0.07, 0.30), fin=F_CIRC(), seg=256)
    # hands (local frames at the centre)
    zh = Z['hands']
    hour = Polygon([(-1.6, 0.0), (-0.9, 0.42), (0.0, 0.62), (7.3, 0.07), (7.6, 0.0), (7.3, -0.07), (0.0, -0.62), (-0.9, -0.42)])
    minute = Polygon([(-1.9, 0.0), (-1.0, 0.36), (0.0, 0.52), (11.1, 0.06), (11.4, 0.0), (11.1, -0.06), (0.0, -0.52), (-1.0, -0.36)])
    extrude(b, hour.union(disc((0, 0), 0.9, 48)), zh, zh + 0.16, 'hour', MAT['rose'], top=(2, 0, 0, 0.0), rtop=(0.04, 0.12), bevel=0.13, rbev=(0.03, 0.03), wall=F_POL)
    extrude(b, minute.union(disc((0, 0), 0.8, 48)), zh + 0.3, zh + 0.46, 'minute', MAT['rose'], top=(2, 0, 0, 0.0), rtop=(0.04, 0.12), bevel=0.11, rbev=(0.03, 0.03), wall=F_POL)
    sec = unary_union([Polygon([(-3.6, 0.09), (0, 0.11), (13.0, 0.03), (13.0, -0.03), (0, -0.11), (-3.6, -0.09)]), disc((-3.6, 0), 0.42, 32), disc((0, 0), 0.6, 48)])
    extrude(b, sec, zh + 0.6, zh + 0.7, 'second', MAT['gold'], top=F_POL, rtop=(0.05, 0.05), bevel=0.03, wall=F_POL)
    lathe(b, [(0.36, zh + 0.7), (0.36, zh + 0.86), (0.28, zh + 0.95), (0.0, zh + 0.95)], 'second', MAT['rose'], rough=(0.035, 0.035), seg=48)

    V, I = b.arrays()
    return V, I, b.objs, meta


def dial_texture(size=4096):
    """Printed layer of the dial (minute track + lettering) as an 8-bit mask."""
    from PIL import Image, ImageDraw, ImageFont
    import os
    S = size
    img = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(img)
    sc = S / 32.0                      # px per mm, dial spans +-16 mm

    def P(x, y):
        return (S / 2 + x * sc, S / 2 - y * sc)
    for k in range(300):
        a = np.pi / 2 - TAU * k / 300
        if k % 25 == 0:
            continue
        r0, r1, w = (13.45, 14.25, 0.085) if k % 5 == 0 else (13.9, 14.25, 0.045)
        d.line([P(*pol(r0, a)), P(*pol(r1, a))], fill=255, width=max(1, int(w * sc)))
    for r in (13.35, 14.33):
        d.ellipse([P(-r, r), P(r, -r)], outline=255, width=max(1, int(0.035 * sc)))
    here = os.path.dirname(os.path.abspath(__file__))
    fdir = os.path.join(os.path.dirname(here), 'assets')

    def font(name, mm):
        for dd in (fdir, '/usr/share/fonts/truetype/liberation'):
            p = os.path.join(dd, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, int(mm * sc))
        return ImageFont.load_default()

    def text(s, y, mm, name='LiberationSerif-Regular.ttf', track=0.0):
        f = font(name, mm)
        widths = [d.textlength(ch, font=f) + track * sc for ch in s]
        x = S / 2 - (sum(widths) - track * sc) / 2
        for ch, w in zip(s, widths):
            d.text((x, S / 2 - y * sc), ch, font=f, fill=255, anchor='ls')
            x += w
    text('CHRONOMÈTRE', 6.9, 1.02, track=0.26)
    text('TOURBILLON', 5.55, 0.62, 'LiberationSans-Regular.ttf', track=0.3)
    text('18 000 A/h', -6.6, 0.58, 'LiberationSans-Regular.ttf', track=0.2)
    text('CALIBRE T08  ·  23 RUBIS', -7.6, 0.46, 'LiberationSans-Regular.ttf', track=0.16)
    return np.asarray(img)[::-1].copy()


if __name__ == '__main__':
    import time
    t0 = time.time()
    V, I, objs, meta = build_scene()
    print('verts', len(V), 'tris', len(I) // 3, 'objs', objs, 'time %.1fs' % (time.time() - t0))
    print('B', B, 'T', T, 'CR', CR, 'theta_e deg', np.degrees(THETA_E))
    n0 = ms_ntot0()
    for dn in (0, 1, 2, 3.08):
        print('mainspring ntot %.2f n1 %.2f' % (n0 + dn, ms_solve(n0 + dn)))
    print('bbox', V[:, :3].min(0), V[:, :3].max(0), 'nan', np.isnan(V).any())
