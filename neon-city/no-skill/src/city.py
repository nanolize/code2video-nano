"""Procedural megacity: buildings (stacked boxes), signs, light sprites, traffic lanes, light map.
Deterministic (fixed seed). Buildings are capped/removed where they would touch the flight
corridor of the hero car or any camera position."""
import numpy as np
from scipy.ndimage import gaussian_filter
import timeline as TL

P = 100.0          # block pitch
SW = 15.0          # half street width
NC = 46            # cells i,j in [-NC, NC)
EXT = NC * P       # 4600 m half extent
LM_RES = 2048

NEON = np.array([
    (1.00, 0.08, 0.50),   # hot pink
    (0.05, 0.85, 1.00),   # cyan
    (1.00, 0.32, 0.04),   # orange
    (0.55, 0.18, 1.00),   # violet
    (0.15, 1.00, 0.45),   # green
    (1.00, 0.80, 0.15),   # yellow
    (1.00, 0.06, 0.08),   # red
    (0.20, 0.42, 1.00),   # blue
])

# atlas layer ranges (must match signs.py)
L_WORD = (0, 20)      # horizontal words
L_GLYPH = (20, 36)    # vertical invented-script signs
L_ICON = (36, 48)     # pictograms
L_AD = (48, 64)       # full colour billboards

CANYON_L = {-15: 620, -14: 945, -13: 540, -12: 705, -11: 985, -10: 600, -9: 765, -8: 1010, -7: 585, -6: 725}
CANYON_R = {-15: 700, -14: 565, -13: 915, -12: 640, -11: 520, -10: 870, -9: 605, -8: 690, -7: 965, -6: 545}
# sky bridges across the canyon street x=0: (z, y)
SKYBRIDGES = [(-1150.0, 392.0), (-850.0, 372.0), (-650.0, 352.0), (-1050.0, 78.0), (-750.0, 70.0)]
# pedestrian bridges over the low boulevard x=1000: z positions
LOWBRIDGES = [152.0, 351.0, 468.0]


def _vnoise(x, z, seed, n=64):
    r = np.random.RandomState(seed).rand(n, n)
    xi = np.floor(x).astype(int); zi = np.floor(z).astype(int)
    fx = x - xi; fz = z - zi
    fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz)
    a = r[xi % n, zi % n]; b = r[(xi + 1) % n, zi % n]
    c = r[xi % n, (zi + 1) % n]; d = r[(xi + 1) % n, (zi + 1) % n]
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def base_height(x, z):
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    core = np.exp(-((x - 400.0) ** 2 + (z + 300.0) ** 2) / (2 * 1500.0 ** 2))
    n = _vnoise(x / 700.0 + 13.1, z / 700.0 + 7.7, 3)
    n2 = _vnoise(x / 230.0 + 3.3, z / 230.0 + 9.1, 5)
    return 40.0 + 300.0 * core * (0.5 + 0.9 * n) + 70.0 * n * n2 + 40 * n2


def district_hue(x, z):
    """Dominant neon colour index of a district."""
    n = _vnoise(np.asarray(x) / 520.0 + 31.0, np.asarray(z) / 520.0 + 17.0, 9)
    return n


def gen_city(seed=7):
    rng = np.random.RandomState(seed)
    boxes, signs, sprites = [], [], []
    megatops = []
    lm_pts = []           # (x, z, r, g, b)

    # ---- corridor samples for capping
    ts = np.arange(0, TL.DUR + 1e-6, 1 / 60.0)
    carp = TL.car_state(ts)[0]
    camp = np.array([TL.camera(t)[0] for t in ts])
    cellmap = {}
    for src, (hm, vm) in ((carp, (12.0, 16.0)), (camp, (6.0, 7.0))):
        for p in src:
            key = (int(np.floor(p[0] / P)), int(np.floor(p[2] / P)))
            cellmap.setdefault(key, []).append((p[0], p[1], p[2], hm, vm))
    for k in list(cellmap.keys()):
        cellmap[k] = np.array(cellmap[k])

    def cap_for(x0, x1, z0, z1):
        cap = 1e9
        i0, i1 = int(np.floor((x0 - 15) / P)), int(np.floor((x1 + 15) / P))
        j0, j1 = int(np.floor((z0 - 15) / P)), int(np.floor((z1 + 15) / P))
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                a = cellmap.get((i, j))
                if a is None:
                    continue
                m = (a[:, 0] > x0 - a[:, 3]) & (a[:, 0] < x1 + a[:, 3]) & (a[:, 2] > z0 - a[:, 3]) & (a[:, 2] < z1 + a[:, 3])
                if m.any():
                    cap = min(cap, float((a[m, 1] - a[m, 4]).min()))
        return cap

    def near_path(p, r):
        key = (int(np.floor(p[0] / P)), int(np.floor(p[2] / P)))
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                a = cellmap.get((key[0] + di, key[1] + dj))
                if a is None:
                    continue
                d = np.sqrt(((a[:, :3] - np.asarray(p)) ** 2).sum(1))
                if (d < r).any():
                    return True
        return False

    def add_box(c, h, seed_, kind, p0=0.3, p1=-1.0, p2=0.0, p3=0.0):
        boxes.append((c[0], c[1], c[2], h[0], h[1], h[2], seed_, kind, p0, p1, p2, p3))

    def add_sprite(p, size, col, kind=0.0, blink=0.0):
        sprites.append((p[0], p[1], p[2], 0, 0, 0, 0.0, 1.0, blink, size, col[0], col[1], col[2], kind, 0.0, 0.0))

    def add_sign(c, R, U, layer, tint, kind, inten=1.0, nlayers=1.0):
        signs.append((c[0], c[1], c[2], R[0], R[1], R[2], U[0], U[1], U[2], layer, tint[0], tint[1], tint[2], kind,
                      rng.uniform(0, 100), inten, nlayers, 0.0))

    def neon_for(x, z):
        n = float(district_hue(x, z))
        base = int(n * 3.999)        # district picks a pair from 4 schemes
        scheme = [(0, 1, 3), (1, 7, 0), (2, 5, 6), (3, 0, 4)][base]
        if rng.rand() < 0.72:
            return int(scheme[rng.randint(0, 3)])
        return int(rng.randint(0, len(NEON)))

    def facade_signs(fc, n, W, TH, dens, y_base=0.0):
        """fc: centre of the facade at ground level, n: outward normal (xz), W: width, TH: tier height."""
        nv = np.array([n[0], 0.0, n[1]])
        tv = np.cross(np.array([0.0, 1.0, 0.0]), nv)       # viewer's right
        ncol = int(W // 9.0)
        if ncol < 1:
            return
        rows = [(4.5, 10.0), (11.0, 19.0), (20.5, 33.0), (35.0, 56.0), (59.0, 92.0), (96.0, 142.0), (148.0, 215.0), (222.0, 300.0)]
        for (ya, yb) in rows:
            if yb > TH - 2.0:
                break
            prob = dens * (1.0 if ya < 34 else (0.55 if ya < 95 else 0.32))
            c = 0
            while c < ncol:
                if rng.rand() >= prob:
                    c += 1
                    continue
                ci = neon_for(fc[0], fc[2])
                tint = NEON[ci]
                rh = yb - ya
                span = 1
                r = rng.rand()
                u0 = (c - ncol / 2.0) * 9.0
                if ya < 34:
                    if r < 0.42:                      # horizontal word sign
                        span = min(ncol - c, rng.randint(1, 3))
                        w = span * 9.0 - 1.6
                        h = min(rh * 0.62, w * 0.36)
                        cc = fc + tv * (u0 + span * 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * 0.55
                        add_sign(cc, tv * w / 2, np.array([0, h / 2, 0]), rng.randint(*L_WORD), tint, 0.0, rng.uniform(0.8, 1.5))
                        sz = w
                    elif r < 0.80:                    # vertical blade sign (perpendicular to the wall)
                        w = rng.uniform(2.2, 3.4)
                        h = rh * 0.94
                        cc = fc + tv * (u0 + 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * (w / 2 + 0.7)
                        add_sign(cc, nv * w / 2, np.array([0, h / 2, 0]), rng.randint(*L_GLYPH), tint, 0.0, rng.uniform(0.9, 1.6))
                        sz = h
                    else:                             # icon
                        s = min(rh * 0.9, 7.0)
                        cc = fc + tv * (u0 + 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * 0.55
                        add_sign(cc, tv * s / 2, np.array([0, s / 2, 0]), rng.randint(*L_ICON), tint, 0.0, rng.uniform(0.9, 1.5))
                        sz = s
                else:
                    if r < 0.62:                      # big LED billboard
                        span = min(ncol - c, rng.randint(2, 5))
                        w = span * 9.0 - 2.0
                        h = min(rh * 0.95, w * 1.5)
                        cc = fc + tv * (u0 + span * 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * 0.6
                        add_sign(cc, tv * w / 2, np.array([0, h / 2, 0]), rng.randint(*L_AD), (1.0, 1.0, 1.0), 1.0,
                                 rng.uniform(0.7, 1.1), float(rng.randint(1, 4)))
                        tint = NEON[ci] * 0.5 + 0.3
                        sz = max(w, h) * 1.2
                    elif r < 0.9:                     # giant blade sign
                        w = rng.uniform(3.6, 5.5)
                        h = min(rh * 0.95, 46.0)
                        cc = fc + tv * (u0 + 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * (w / 2 + 0.8)
                        add_sign(cc, nv * w / 2, np.array([0, h / 2, 0]), rng.randint(*L_GLYPH), tint, 0.0, rng.uniform(1.0, 1.6))
                        sz = h
                    else:                             # hologram panel floating off the wall
                        span = min(ncol - c, 2)
                        w = span * 9.0 - 1.0
                        h = min(rh * 0.9, w * 1.4)
                        cc = fc + tv * (u0 + span * 4.5) + np.array([0, ya + rh * 0.5, 0]) + nv * 3.5
                        add_sign(cc, tv * w / 2, np.array([0, h / 2, 0]),
                                 rng.randint(L_GLYPH[0], L_ICON[1]), tint, 2.0, rng.uniform(0.8, 1.2))
                        sz = max(w, h)
                if near_path(signs[-1][0:3], 5.0 + 0.5 * sz * 0.0):
                    signs.pop()
                else:
                    gp = np.array(signs[-1][0:3]) + nv * 1.2
                    add_sprite(gp, sz * 1.25, tint * 0.055 * signs[-1][15], 5.0)
                    lm_pts.append((gp[0] + nv[0] * 6, gp[2] + nv[2] * 6, *(tint * sz * signs[-1][15] * np.exp(-gp[1] / 70.0))))
                c += span

    def add_building(x0, x1, z0, z1, H, outer, dens, mega=False, kind=None):
        seed_ = rng.uniform(1.0, 999.0)
        pl = rng.uniform(0.10, 0.55) if not mega else rng.uniform(0.3, 0.6)
        accent = float(rng.randint(0, len(NEON))) if rng.rand() < (0.85 if mega else 0.28) else -1.0
        wstyle = float(rng.choice([0, 0, 0, 1, 1, 2]))
        wtint = float(rng.choice([0, 0, 0, 1, 1, 2, 3]))
        kind = (1.0 if mega else 0.0) if kind is None else kind
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        hx, hz = (x1 - x0) / 2, (z1 - z0) / 2
        nt = 1 + int(H > 55 and rng.rand() < 0.75) + int(H > 150 and rng.rand() < 0.6) + int(mega)
        if nt == 1:
            fr = [1.0]
        else:
            fr = rng.uniform(0.6, 1.4, nt); fr[0] *= rng.uniform(0.8, 2.2); fr /= fr.sum()
        y = 0.0
        base_th = None
        for k in range(nt):
            th = H * fr[k]
            add_box((cx, y + th / 2, cz), (hx, th / 2, hz), seed_, kind, pl, accent, wstyle, wtint)
            if k == 0:
                base_th = th
                bx, bz, bhx, bhz = cx, cz, hx, hz
            y += th
            if k < nt - 1:
                sx, sz_ = rng.uniform(0.62, 0.92), rng.uniform(0.62, 0.92)
                ox, oz = rng.uniform(-1, 1) * hx * (1 - sx), rng.uniform(-1, 1) * hz * (1 - sz_)
                cx += ox; cz += oz; hx *= sx; hz *= sz_
        # roof details
        nd = rng.randint(0, 3) if not mega else 3
        for _ in range(nd):
            w, d, hh = rng.uniform(1.5, hx * 0.5 + 1.5), rng.uniform(1.5, hz * 0.5 + 1.5), rng.uniform(1.5, 6.0)
            px, pz = cx + rng.uniform(-1, 1) * (hx - w), cz + rng.uniform(-1, 1) * (hz - d)
            add_box((px, y + hh / 2, pz), (w, hh / 2, d), seed_, 2.0)
        if mega or (H > 120 and rng.rand() < 0.45):
            ah = rng.uniform(60, 110) if mega else rng.uniform(8, 30)
            aw = 1.6 if mega else 0.35
            px, pz = cx + rng.uniform(-0.5, 0.5) * hx, cz + rng.uniform(-0.5, 0.5) * hz
            add_box((px, y + ah / 2, pz), (aw, ah / 2, aw), seed_, 2.0)
            add_sprite((px, y + ah + 0.5, pz), 3.4 if mega else 2.0, (2.0, 0.07, 0.045), 1.0, rng.uniform(0, 10))
            if mega:
                megatops.append((px, y + ah, pz, cx, y, cz, hx, hz))
                for sx_ in (-1, 1):
                    for sz__ in (-1, 1):
                        add_sprite((cx + sx_ * hx, y + 1.0, cz + sz__ * hz), 2.2, (1.2, 0.05, 0.03), 0.0)
        # signs on the base tier's street-facing faces
        if dens > 0 and base_th is not None:
            faces = [((bx - bhx, 0, bz), (-1, 0), 2 * bhz, outer[0]), ((bx + bhx, 0, bz), (1, 0), 2 * bhz, outer[1]),
                     ((bx, 0, bz - bhz), (0, -1), 2 * bhx, outer[2]), ((bx, 0, bz + bhz), (0, 1), 2 * bhx, outer[3])]
            for fc, n, W, o in faces:
                if o:
                    facade_signs(np.array(fc, dtype=np.float64), n, W, base_th, dens)
        return y

    def in_sign_street(i, j):
        return (1 <= i <= 7) and j in (-3, -2)

    def in_boulevard(i, j):
        return i in (9, 10) and -1 <= j <= 5

    # ---- blocks
    for i in range(-NC, NC):
        for j in range(-NC, NC):
            if i in (8, 9) and j in (-3, -2):
                continue                                   # hologram plaza
            x0, z0 = i * P + SW, j * P + SW
            x1, z1 = (i + 1) * P - SW, (j + 1) * P - SW
            # wider hero avenues
            if -30 <= j <= -4:
                if i == -1: x1 -= 14.0
                if i == 0: x0 += 14.0
            if 1 <= i <= 7:
                if j == -3: z1 -= 7.0
                if j == -2: z0 += 7.0
            if -1 <= j <= 6:
                if i == 9: x1 -= 7.0
                if i == 10: x0 += 7.0
            bcx, bcz = i * P + 50, j * P + 50
            Hb = float(base_height(bcx, bcz))
            dcore = np.hypot(bcx - 400, bcz + 300)
            dens = 0.10 + 0.22 * np.exp(-(dcore / 1600.0) ** 2)
            if dcore > 3400:
                dens = 0.05
            special = None
            if i == -1 and j in CANYON_L:
                special = CANYON_L[j]
            elif i == 0 and j in CANYON_R:
                special = CANYON_R[j]
            elif (i, j) == TL.CLIMB_TOWER:
                special = 640.0
            if special is not None:
                add_building(x0, x1, z0, z1, special, (1, 1, 1, 1), 0.34, mega=True)
                continue
            if in_sign_street(i, j):
                Hb = max(Hb, 300.0) * rng.uniform(0.95, 1.35); dens = 0.85
            elif in_boulevard(i, j):
                Hb = max(Hb, 190.0) * rng.uniform(0.9, 1.4); dens = 0.8
            elif (7 <= i <= 10) and (-4 <= j <= -1):
                dens = 0.7; Hb = max(Hb, 220.0)
            elif i in (-2, 1) and -16 <= j <= -5:
                Hb = max(Hb, 260.0) * rng.uniform(0.9, 1.5)
            mega = (dcore < 2300) and (rng.rand() < 0.035) and not in_sign_street(i, j) and not in_boulevard(i, j) \
                and not (abs(bcx - 1000) < 420 and abs(bcz - 800) < 520)
            r = rng.rand()
            lots = []
            if mega or r < 0.30:
                lots.append((x0, x1, z0, z1, (1, 1, 1, 1)))
            elif r < 0.62:
                g = rng.uniform(0.38, 0.62)
                if rng.rand() < 0.5:
                    xm = x0 + (x1 - x0) * g
                    lots += [(x0, xm - 2.5, z0, z1, (1, 0, 1, 1)), (xm + 2.5, x1, z0, z1, (0, 1, 1, 1))]
                else:
                    zm = z0 + (z1 - z0) * g
                    lots += [(x0, x1, z0, zm - 2.5, (1, 1, 1, 0)), (x0, x1, zm + 2.5, z1, (1, 1, 0, 1))]
            else:
                gx, gz = rng.uniform(0.4, 0.6), rng.uniform(0.4, 0.6)
                xm, zm = x0 + (x1 - x0) * gx, z0 + (z1 - z0) * gz
                lots += [(x0, xm - 2.5, z0, zm - 2.5, (1, 0, 1, 0)), (xm + 2.5, x1, z0, zm - 2.5, (0, 1, 1, 0)),
                         (x0, xm - 2.5, zm + 2.5, z1, (1, 0, 0, 1)), (xm + 2.5, x1, zm + 2.5, z1, (0, 1, 0, 1))]
            for (a0, a1, b0, b1, outer) in lots:
                ins = rng.uniform(0.0, 3.0, 4) * (1 - np.array(outer)) * 0 + rng.uniform(0.0, 2.5, 4)
                a0i, a1i, b0i, b1i = a0 + ins[0], a1 - ins[1], b0 + ins[2], b1 - ins[3]
                if mega:
                    H = rng.uniform(520, 990)
                else:
                    H = Hb * rng.uniform(0.45, 1.3)
                cap = cap_for(a0i, a1i, b0i, b1i)
                was_mega = mega
                if cap < H:
                    H = cap
                    was_mega = False
                if H < 9.0:
                    continue
                add_building(a0i, a1i, b0i, b1i, H, outer, dens, mega=was_mega)

    # ---- sky bridges over the canyon and low bridges over the boulevard
    for (z, y) in SKYBRIDGES:
        add_box((0.0, y, z), (31.0, 6.0, 7.0), 500.0 + z, 3.0, 0.8, 1.0, 1.0, 1.0)
        for sx in (-1, 1):
            add_sprite((sx * 10.0, y - 6.5, z), 4.0, (0.3, 1.2, 1.5), 0.0)
    for z in LOWBRIDGES:
        add_box((1000.0, 18.5, z), (24.0, 2.2, 3.2), 700.0 + z, 3.0, 0.9, 0.0, 1.0, 0.0)

    # ---- street lamps
    lamps = []
    for k in range(-NC, NC + 1):
        for b in range(-NC, NC):
            for off in (32.0, 68.0):
                s = b * P + off
                for side in (-12.5, 12.5):
                    lamps.append((k * P + side, 9.0, s))
                    lamps.append((s, 9.0, k * P + side))
    lamps = np.array(lamps)
    dh = district_hue(lamps[:, 0], lamps[:, 2])
    lcol = np.where((dh[:, None] > 0.5), np.array([[1.0, 0.55, 0.22]]), np.array([[0.55, 0.85, 1.0]])) * 0.30
    lamp_spr = np.zeros((len(lamps), 16), dtype=np.float32)
    lamp_spr[:, 0:3] = lamps
    lamp_spr[:, 7] = 1.0
    lamp_spr[:, 9] = 2.4
    lamp_spr[:, 10:13] = lcol
    lamp_spr[:, 13] = 0.0

    # ---- traffic: (base xyz, dir xyz, speed, length, phase, ...) moving sprites + boxes
    cars_spr, cars_box = [], []

    def add_lane(axis, coord, y, lat, direction, speed, spacing, a=-EXT, b=EXT, flying=True):
        L = b - a
        n = int(L / spacing)
        ph = np.sort(rng.uniform(0, L, n))
        d = np.array([0.0, 0.0, 1.0]) if axis == 'z' else np.array([1.0, 0.0, 0.0])
        base = np.array([coord + lat, y, a]) if axis == 'z' else np.array([a, y, coord + lat])
        if direction < 0:
            base = base + d * L
        dv = d * direction
        hx = (1.05, 0.62, 2.4) if axis == 'z' else (2.4, 0.62, 1.05)
        for p in ph:
            sp = speed * rng.uniform(0.92, 1.08)
            hue = rng.rand()
            cars_box.append((base[0], base[1], base[2], hx[0], hx[1], hx[2], rng.uniform(1, 999), 4.0, 0, -1, 0, 0,
                             dv[0], dv[1], dv[2], sp, L, p))
            hl = (0.60, 0.58, 0.52) if hue < 0.8 else (0.52, 0.6, 0.68)
            s = 1.5 if flying else 1.15
            cars_spr.append((base[0], base[1], base[2], dv[0], dv[1], dv[2], sp, L, p + 2.5, s, hl[0], hl[1], hl[2], 3.0, 0, 0))
            cars_spr.append((base[0], base[1], base[2], dv[0], dv[1], dv[2], sp, L, p - 2.5, s, 0.62, 0.03, 0.02, 4.0, 0, 0))
            if flying:
                cars_spr.append((base[0], base[1] - 0.8, base[2], dv[0], dv[1], dv[2], sp, L, p, 1.9, 0.10, 0.5, 0.7, 0.0, 0, 0))

    def lane_ok(axis, coord, y, lat):
        for src, hm, vm in ((carp, 16.0, 20.0), (camp, 9.0, 9.0)):
            c = src[:, 0] if axis == 'z' else src[:, 2]
            if ((np.abs(c - (coord + lat)) < hm) & (np.abs(src[:, 1] - y) < vm)).any():
                return False
        return True

    # ground traffic on every street
    for k in range(-NC, NC + 1):
        for axis in ('z', 'x'):
            for (lat, dr) in ((-4.6, 1), (4.6, -1)) if axis == 'z' else ((4.6, 1), (-4.6, -1)):
                add_lane(axis, k * P, 0.68, lat, dr, rng.uniform(14, 24), rng.uniform(34, 70), flying=False)
    # flying lanes
    zlev, xlev = (110.0, 200.0, 330.0, 455.0), (70.0, 150.0, 262.0, 395.0)
    nl = 0
    for _ in range(400):
        axis = 'z' if rng.rand() < 0.5 else 'x'
        k = rng.randint(-30, 31)
        coord = k * P
        if (axis == 'z' and k in (0, 10)) or (axis == 'x' and k == -2):
            continue
        y = (zlev if axis == 'z' else xlev)[rng.randint(0, 4)] + rng.uniform(-6, 6)
        dr = 1 if rng.rand() < 0.5 else -1
        lat = 5.5 * dr * (1 if axis == 'z' else -1)
        if not lane_ok(axis, coord, y, lat):
            continue
        add_lane(axis, coord, y, lat, dr, rng.uniform(34, 62), rng.uniform(55, 130))
        nl += 1
        if nl >= 170:
            break
    # hand-placed lanes in the hero canyon (x=0): below and above the flight line
    add_lane('z', 0.0, 122.0, 5.5, 1, 52.0, 60.0, a=-2400, b=2500)
    add_lane('z', 0.0, 128.0, -5.5, -1, 50.0, 60.0, a=-2400, b=2500)
    add_lane('z', 0.0, 322.0, 6.0, 1, 58.0, 70.0, a=-1230, b=2500)
    add_lane('z', 0.0, 330.0, -6.0, -1, 55.0, 70.0, a=-1230, b=2500)
    add_lane('x', -200.0, 292.0, -5.5, 1, 50.0, 75.0)
    add_lane('x', -200.0, 300.0, 5.5, -1, 50.0, 75.0)

    boxes = np.array(boxes, dtype=np.float32)
    boxes = np.concatenate([boxes, np.zeros((len(boxes), 6), dtype=np.float32)], 1)
    boxes[:, 16] = 1.0
    cars_box = np.array(cars_box, dtype=np.float32)
    signs = np.array(signs, dtype=np.float32)
    sprites = np.concatenate([np.array(sprites, dtype=np.float32), lamp_spr, np.array(cars_spr, dtype=np.float32)], 0)

    # ---- light map (neon spill used for ground / facade / fog glow)
    lm = np.zeros((LM_RES, LM_RES, 3), dtype=np.float64)
    pts = np.array(lm_pts)
    u = np.clip(((pts[:, 0] + EXT) / (2 * EXT) * LM_RES).astype(int), 0, LM_RES - 1)
    v = np.clip(((pts[:, 1] + EXT) / (2 * EXT) * LM_RES).astype(int), 0, LM_RES - 1)
    np.add.at(lm, (v, u), pts[:, 2:5])
    lm = gaussian_filter(lm, (2.2, 2.2, 0)) * 0.9 + gaussian_filter(lm, (9.0, 9.0, 0)) * 2.2
    lm = (lm * 0.012).astype(np.float32)

    return dict(boxes=boxes, cars_box=cars_box, signs=signs, sprites=sprites, lightmap=lm,
                megatops=np.array(megatops, dtype=np.float64))


if __name__ == '__main__':
    import time
    t = time.time()
    c = gen_city()
    print('gen %.1fs' % (time.time() - t))
    for k, v in c.items():
        print(k, v.shape, v.dtype)
    print('lightmap max/mean', c['lightmap'].max(), c['lightmap'].mean())
    b = c['boxes']
    print('tiers kind0', (b[:, 7] == 0).sum(), 'mega', (b[:, 7] == 1).sum(), 'max top', (b[:, 1] + b[:, 4]).max())
