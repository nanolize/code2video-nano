"""Procedural industrial-ruin arena: colliders (used by the game kernel) + navigation grid.

The layout is point-symmetric about the origin so both teams get identical conditions.
All colliders are axis-aligned boxes (cx, cz, hx, hz, h) standing on the ground.
"""
import math
import numpy as np

ARENA = 42.0          # half size of the square arena (m)
CS = 1.5              # nav grid cell size
NG = int(round(2 * ARENA / CS))
WALL_H = 9.0


def make_colliders(seed=11):
    rng = np.random.default_rng(seed)
    half = []

    def add(kind, cx, cz, hx, hz, h, **kw):
        d = dict(kind=kind, cx=float(cx), cz=float(cz), hx=float(hx), hz=float(hz), h=float(h))
        d.update(kw)
        half.append(d)

    # --- hand-placed anchor pieces for one half (z <= 0 side, EMBER's half) ---
    add('ruin', -17.0, -5.5, 5.0, 1.1, 7.5)          # broken wall (L shape)
    add('ruin', -21.0, -9.5, 1.1, 3.2, 5.5)
    add('pillar', 12.0, -8.0, 1.3, 1.3, 11.0, gantry=1)   # gantry legs
    add('pillar', 21.0, -8.0, 1.3, 1.3, 11.0, gantry=2)
    add('container', 3.5, -19.0, 3.1, 1.3, 2.7, tint=0)
    add('container', 10.5, -21.5, 1.3, 3.1, 2.7, tint=1)
    add('container', -8.5, -21.0, 3.1, 1.3, 5.4, tint=2)   # double stack
    add('block', -3.5, -10.5, 2.4, 0.7, 3.0)
    add('block', 28.0, -17.5, 0.7, 2.6, 3.0)
    add('tank', -12.5, -15.0, 1.25, 1.25, 3.1)
    add('tank', 6.5, -8.5, 1.25, 1.25, 3.1)
    add('tank', 31.5, -27.0, 1.25, 1.25, 3.1)
    add('ruin', -31.0, -22.0, 3.0, 3.0, 9.0)
    add('pipe', 21.5, -25.5, 4.6, 1.25, 2.5)
    add('container', -30.0, -4.0, 1.3, 3.1, 2.7, tint=3)
    add('block', -24.0, -30.0, 2.6, 0.7, 3.0)
    add('pillar', 33.0, -9.0, 1.2, 1.2, 7.0)
    add('container', 17.0, -15.5, 3.1, 1.3, 2.7, tint=1)

    # --- a few random small cover pieces (rejection sampled) ---
    tries = 0
    while len(half) < 21 and tries < 400:
        tries += 1
        cx = rng.uniform(-36, 36)
        cz = rng.uniform(-36, -3)
        if rng.random() < 0.5:
            hx, hz, h, kind = (2.2, 0.7, 3.0, 'block') if rng.random() < 0.5 else (0.7, 2.2, 3.0, 'block')
        else:
            hx, hz, h, kind = 1.1, 1.1, float(rng.uniform(4.5, 8.0)), 'pillar'
        ok = math.hypot(cx, cz) > 9.0
        # keep spawn pads clear
        for sx in (-9.0, 9.0):
            if math.hypot(cx - sx, cz + 33.0) < 9.0:
                ok = False
        for o in half:
            if abs(cx - o['cx']) < hx + o['hx'] + 4.6 and abs(cz - o['cz']) < hz + o['hz'] + 4.6:
                ok = False
        if ok:
            add(kind, cx, cz, hx, hz, h)

    cols = [dict(kind='silo', cx=0.0, cz=0.0, hx=3.6, hz=3.6, h=12.0)]
    for o in half:
        cols.append(dict(o))
    for o in half:
        m = dict(o)
        m['cx'] = -o['cx']
        m['cz'] = -o['cz']
        if 'tint' in m:
            m['tint'] = (m['tint'] + 2) % 4
        if 'gantry' in m:
            m['gantry'] = m['gantry'] + 2
        cols.append(m)
    for i, c in enumerate(cols):
        c['id'] = i
    return cols


class World:
    def __init__(self, seed=11):
        self.cols = make_colliders(seed)
        n = len(self.cols)
        self.bmin = np.zeros((n, 3))
        self.bmax = np.zeros((n, 3))
        for i, c in enumerate(self.cols):
            self.bmin[i] = (c['cx'] - c['hx'], 0.0, c['cz'] - c['hz'])
            self.bmax[i] = (c['cx'] + c['hx'], c['h'], c['cz'] + c['hz'])
        self.tanks = [i for i, c in enumerate(self.cols) if c['kind'] == 'tank']
        self._build_nav()
        self._cover_points()

    # ---------------- navigation ----------------
    def cell(self, x, z):
        i = min(NG - 1, max(0, int((x + ARENA) / CS)))
        j = min(NG - 1, max(0, int((z + ARENA) / CS)))
        return i * NG + j

    def cell_center(self, idx):
        i, j = divmod(idx, NG)
        return (-ARENA + (i + 0.5) * CS, -ARENA + (j + 0.5) * CS)

    def _build_nav(self, R=2.0):
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import dijkstra
        xs = -ARENA + (np.arange(NG) + 0.5) * CS
        X, Z = np.meshgrid(xs, xs, indexing='ij')
        blocked = (np.abs(X) > ARENA - R) | (np.abs(Z) > ARENA - R)
        for c in self.cols:
            dx = np.maximum(np.abs(X - c['cx']) - c['hx'], 0.0)
            dz = np.maximum(np.abs(Z - c['cz']) - c['hz'], 0.0)
            blocked |= (dx * dx + dz * dz) < R * R
        self.blocked = blocked
        self.free_flat = ~blocked.reshape(-1)
        rows, colsi, w = [], [], []
        for i in range(NG):
            for j in range(NG):
                if blocked[i, j]:
                    continue
                a = i * NG + j
                for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
                    ii, jj = i + di, j + dj
                    if ii < 0 or jj < 0 or ii >= NG or jj >= NG or blocked[ii, jj]:
                        continue
                    if di and dj and (blocked[i + di, j] or blocked[i, j + dj]):
                        continue
                    rows.append(a)
                    colsi.append(ii * NG + jj)
                    w.append(CS * (1.41421356 if (di and dj) else 1.0))
        g = csr_matrix((w, (rows, colsi)), shape=(NG * NG, NG * NG))
        dist, pred = dijkstra(g, directed=False, return_predecessors=True)
        self.nav_dist = dist.astype(np.float32)
        self.nav_pred = pred.astype(np.int32)
        # nearest free cell for blocked cells (brute force, small)
        free_idx = np.nonzero(self.free_flat)[0]
        fx = -ARENA + (free_idx // NG + 0.5) * CS
        fz = -ARENA + (free_idx % NG + 0.5) * CS
        self.nearest_free = np.arange(NG * NG)
        for idx in np.nonzero(~self.free_flat)[0]:
            cx, cz = self.cell_center(int(idx))
            d2 = (fx - cx) ** 2 + (fz - cz) ** 2
            self.nearest_free[idx] = free_idx[int(np.argmin(d2))]

    def free_cell(self, x, z):
        return int(self.nearest_free[self.cell(x, z)])

    def walkable_line(self, x0, z0, x1, z1):
        d = math.hypot(x1 - x0, z1 - z0)
        n = int(d / 0.7) + 1
        for k in range(1, n + 1):
            t = k / n
            x = x0 + (x1 - x0) * t
            z = z0 + (z1 - z0) * t
            if not self.free_flat[self.cell(x, z)]:
                return False
        return True

    def next_waypoint(self, x, z, gx, gz):
        """Next steering point from (x,z) towards (gx,gz) along the shortest grid path."""
        a = self.free_cell(x, z)
        b = self.free_cell(gx, gz)
        if a == b:
            return gx, gz
        if self.nav_pred[b, a] < 0:
            return gx, gz
        best = None
        cur = a
        for _ in range(10):
            cur = int(self.nav_pred[b, cur])
            if cur < 0:
                break
            cx, cz = self.cell_center(cur)
            if best is None or self.walkable_line(x, z, cx, cz):
                best = (cx, cz)
            else:
                break
            if cur == b:
                if self.walkable_line(x, z, gx, gz):
                    best = (gx, gz)
                break
        return best if best is not None else (gx, gz)

    def _cover_points(self):
        pts = []
        for c in self.cols:
            if c['h'] < 2.4:
                continue
            for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                x = c['cx'] + sx * (c['hx'] + 3.0)
                z = c['cz'] + sz * (c['hz'] + 3.0)
                if abs(x) < ARENA - 2.5 and abs(z) < ARENA - 2.5 and self.free_flat[self.cell(x, z)]:
                    pts.append((x, z))
        self.cover_pts = np.array(pts)

    # ---------------- ray tests ----------------
    def seg_hit(self, p0, p1):
        """p0,p1: (M,3) arrays. Returns (t (M,), box index (M,)); t=inf when clear."""
        d = p1 - p0
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        inv = 1.0 / d
        t1 = (self.bmin[None, :, :] - p0[:, None, :]) * inv[:, None, :]
        t2 = (self.bmax[None, :, :] - p0[:, None, :]) * inv[:, None, :]
        tn = np.minimum(t1, t2).max(axis=2)
        tf = np.maximum(t1, t2).min(axis=2)
        hit = (tf >= np.maximum(tn, 0.0)) & (tn <= 1.0)
        tt = np.where(hit, np.maximum(tn, 0.0), np.inf)
        bi = tt.argmin(axis=1)
        return tt[np.arange(len(bi)), bi], bi

    def los(self, p0, p1):
        """Vectorised line of sight: True where the segment is clear."""
        t, _ = self.seg_hit(np.atleast_2d(np.asarray(p0, float)), np.atleast_2d(np.asarray(p1, float)))
        return ~np.isfinite(t)

    def remove_box(self, i):
        self.bmin[i] = (1e6, 1e6, 1e6)
        self.bmax[i] = (1e6 + 1, 1e6 + 1, 1e6 + 1)
