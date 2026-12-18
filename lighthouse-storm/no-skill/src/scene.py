"""Procedural scene data: island heightfield, lighthouse mesh, noise textures, lightning bolts, prepass."""
import json, os
import numpy as np
import timeline as TL
import ocean as OC

TER_N = 1024
TER_SIZE = 640.0          # metres, centred on origin
TER_ORG = -TER_SIZE / 2


def spectral_noise(shape, beta, kmin, kmax, rng, aniso=None):
    """tileable noise via random-phase power-law spectrum; returns ~N(0,1)."""
    freqs = [np.fft.fftfreq(n, d=1.0 / n) for n in shape]
    grids = np.meshgrid(*freqs, indexing='ij')
    if aniso is not None:
        grids = [g * a for g, a in zip(grids, aniso)]
    k = np.sqrt(sum(g * g for g in grids))
    amp = np.where((k >= kmin) & (k <= kmax), np.maximum(k, 1e-6) ** (-beta / 2.0), 0.0)
    ph = rng.standard_normal(shape) + 1j * rng.standard_normal(shape)
    f = np.real(np.fft.ifftn(ph * amp))
    f -= f.mean(); f /= f.std() + 1e-12
    return f


def bake_noise3(n=128, seed=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n, n, 4), np.float32)
    a = spectral_noise((n, n, n), 3.6, 1, 40, rng)
    b = spectral_noise((n, n, n), 3.0, 2, 56, rng)
    c = spectral_noise((n, n, n), 2.6, 3, 64, rng)
    d = spectral_noise((n, n, n), 2.2, 4, 64, rng)
    out[..., 0] = np.clip(0.5 + 0.2 * a, 0, 1)
    out[..., 1] = np.clip(0.5 + 0.2 * b, 0, 1)
    out[..., 2] = np.clip(1.0 - np.abs(c) * 0.75, 0, 1)      # ridged / billowy
    out[..., 3] = np.clip(0.5 + 0.2 * d, 0, 1)
    return (out * 255).astype(np.uint8)


def bake_foam_tex(n=1024, seed=5):
    rng = np.random.default_rng(seed)
    a = spectral_noise((n, n), 2.2, 6, 200, rng)
    b = spectral_noise((n, n), 2.6, 3, 90, rng)
    lace = np.clip(1.0 - np.abs(a) * 1.15, 0, 1) ** 2.0 * 0.65 + np.clip(1.0 - np.abs(b) * 1.0, 0, 1) ** 1.5 * 0.35
    blob = np.clip(0.5 + 0.22 * spectral_noise((n, n), 3.0, 2, 60, rng), 0, 1)
    streak = np.clip(0.5 + 0.24 * spectral_noise((n, n), 2.6, 2, 220, rng, aniso=(1.0, 9.0)), 0, 1)   # long along x(u)
    fine = np.clip(0.5 + 0.22 * spectral_noise((n, n), 1.6, 20, 400, rng), 0, 1)
    out = np.stack([lace, blob, streak, fine], -1)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- island
def bake_terrain(seed=21):
    rng = np.random.default_rng(seed)
    n = TER_N
    xs = TER_ORG + (np.arange(n) + 0.5) * TER_SIZE / n
    X, Z = np.meshgrid(xs, xs, indexing='xy')            # arrays [z, x]
    n1 = spectral_noise((n, n), 3.4, 2, 40, rng)         # broad
    n2 = spectral_noise((n, n), 2.6, 6, 160, rng)        # crags
    n3 = spectral_noise((n, n), 2.2, 20, 400, rng)       # fine
    n4 = spectral_noise((n, n), 3.2, 2, 30, rng)
    # coast outline: elongated blob with a seaward tip toward +z, noisy edge
    cx, cz = -8.0, -62.0
    ang = np.arctan2(X - cx, Z - cz)
    rx, rz = 92.0, 176.0
    rr = np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)
    d = (1.0 - rr) * 120.0                               # ~metres inside coast (positive inside)
    d += 16.0 * n1 + 5.0 * n2 + 6.0 * np.sin(ang * 5.0 + 1.3)
    # plateau height
    top = 39.0 + 4.0 * n4 + 1.0 * n2 + 9.0 * TL.smooth(40, -220, Z) * 1.0
    wall = 9.0 + 3.0 * n1                                # horizontal width of the cliff
    u = np.clip(d / np.maximum(wall, 4.0), 0, 1)
    prof = u ** 0.55 * (1 - 0.18 * (1 - u)) + 0.0
    # rock strata terracing on the face
    h = top * np.clip(prof, 0, 1)
    # benches: terrace the face so ledges break up the vertical gullies
    stp = 7.0 + 2.0 * n4
    hs = h / stp + 0.35 * n1
    fr = hs - np.floor(hs)
    ht = (np.floor(hs) + TL.smooth(0.12, 0.88, fr) - 0.35 * n1) * stp
    face = (u > 0.02) * (u < 0.98)
    h = np.where(face, 0.45 * h + 0.55 * ht, h)
    h = h + 1.0 * np.sin(h * 0.9 + 3.0 * n1) * face * 0.6
    h += (1.4 * n2 + 0.5 * n3) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 6 + 0.25, 0, 1)
    # talus / wave-cut platform at the toe
    toe = np.clip((d + 14.0) / 14.0, 0, 1)
    h = np.maximum(h, -6.0 + (4.2 + 2.4 * n1) * toe ** 2 + (2.2 * n2 + 1.2 * n3) * toe)
    sea = -5.0 - 0.10 * np.clip(-d, 0, 400) + 1.0 * n2
    h = np.where(d < -14.0, sea, np.maximum(h, sea))
    # reef rocks
    for (rxk, rzk, rad, hh) in TL.ROCKS:
        dist = np.hypot(X - rxk, Z - rzk) * np.clip(1.0 + 0.22 * n2 + 0.10 * n1, 0.4, 2.0)
        bump = hh * np.clip(1.0 - (dist / rad) ** 2.2, -1, 1)
        bump = np.where(bump > 0, np.abs(bump) ** 0.7 * hh ** 0.3, bump * 0.6)
        bump += 0.5 * n3 * (dist < rad * 1.2)
        h = np.maximum(h, np.where(dist < rad * 1.8, bump, -99))
    # flatten around the lighthouse
    lx, lz = TL.LH_XZ
    dl = np.hypot(X - lx, Z - lz)
    w = TL.smooth(26.0, 9.0, dl)
    base_y = 39.5
    h = h * (1 - w * (d > 6)) + base_y * w * (d > 6)
    h = h.astype(np.float32)
    return h, base_y


def terrain_mesh(h):
    n = TER_N
    cell = TER_SIZE / n
    gz, gx = np.gradient(h, cell)
    nrm = np.stack([-gx, np.ones_like(gx), -gz], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    xs = TER_ORG + (np.arange(n) + 0.5) * cell
    X, Z = np.meshgrid(xs, xs, indexing='xy')
    verts = np.stack([X, h, Z, nrm[..., 0], nrm[..., 1], nrm[..., 2]], -1).reshape(-1, 6).astype(np.float32)
    i = np.arange(n - 1); I, J = np.meshgrid(i, i, indexing='xy')
    a = (J * n + I).ravel(); b = a + 1; c = a + n; d2 = c + 1
    idx = np.stack([a, c, b, b, c, d2], -1).astype(np.uint32).ravel()
    return verts, idx


# ---------------------------------------------------------------- lighthouse
def _lathe(profile, seg, mat, y0):
    """profile: list of (r, y). returns verts [x,y,z,nx,ny,nz,mat,v] and indices."""
    P = np.array(profile, np.float64)
    m = len(P)
    th = np.linspace(0, 2 * np.pi, seg + 1)
    # normals from profile tangent
    t = np.gradient(P, axis=0)
    nr = t[:, 1]; ny = -t[:, 0]
    ln = np.hypot(nr, ny) + 1e-9; nr /= ln; ny /= ln
    V = []
    for i in range(m):
        for j in range(seg + 1):
            c, s = np.cos(th[j]), np.sin(th[j])
            V.append([P[i, 0] * c, P[i, 1] + y0, P[i, 0] * s, nr[i] * c, ny[i], nr[i] * s, mat, P[i, 1]])
    I = []
    for i in range(m - 1):
        for j in range(seg):
            a = i * (seg + 1) + j; b = a + 1; c2 = a + seg + 1; d = c2 + 1
            I += [a, c2, b, b, c2, d]
    return np.array(V, np.float32), np.array(I, np.uint32)


def _box(c, half, mat, rot=0.0):
    cx, cy, cz = c; hx, hy, hz = half
    V = []; I = []
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
             ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
             ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    cr, sr = np.cos(rot), np.sin(rot)
    for nrm, up, rt in faces:
        nrm = np.array(nrm, float); up = np.array(up, float); rt = np.array(rt, float)
        h3 = np.array([hx, hy, hz])
        base = len(V)
        for su, sv in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            p = nrm * h3 + su * rt * h3 + sv * up * h3
            px = p[0] * cr + p[2] * sr; pz = -p[0] * sr + p[2] * cr
            nx = nrm[0] * cr + nrm[2] * sr; nz = -nrm[0] * sr + nrm[2] * cr
            V.append([cx + px, cy + p[1], cz + pz, nx, nrm[1], nz, mat, p[1] + hy])
        I += [base, base + 1, base + 2, base + 1, base + 3, base + 2]
    return np.array(V, np.float32), np.array(I, np.uint32)


def lighthouse_mesh(base_y):
    """materials: 0 stone, 1 painted tower, 2 dark metal, 3 lantern glass, 4 lit window, 5 roof slate, 6 cottage wall."""
    parts = []
    seg = 72
    y0 = base_y - 0.6
    parts.append(_lathe([(5.4, 0.0), (5.4, 1.5), (5.0, 1.8), (4.25, 1.8)], seg, 0, y0))
    prof = [(4.25 - 1.45 * (i / 24.0) ** 0.85, 1.8 + 22.4 * i / 24.0) for i in range(25)]
    parts.append(_lathe(prof, seg, 1, y0))
    parts.append(_lathe([(2.8, 23.6), (3.5, 24.2), (4.0, 24.2), (4.0, 24.55), (2.4, 24.55)], seg, 2, y0))   # gallery deck
    parts.append(_lathe([(3.92, 24.55), (3.92, 25.65), (3.84, 25.65), (3.84, 24.55)], seg, 2, y0))            # parapet
    parts.append(_lathe([(2.35, 24.55), (2.35, 26.1), (2.2, 26.1)], seg, 1, y0))                              # murette
    parts.append(_lathe([(2.2, 26.1), (2.2, 29.1)], seg, 3, y0))                                             # glass
    parts.append(_lathe([(2.2, 29.1), (2.6, 29.15), (2.5, 29.5), (1.9, 30.3), (1.0, 30.95), (0.3, 31.3), (0.3, 31.6),
                         (0.45, 31.75), (0.3, 31.95), (0.08, 32.0), (0.06, 33.4), (0.0, 33.4)], seg, 2, y0))  # roof + finial
    # mullions on the glass
    for i in range(12):
        a = 2 * np.pi * i / 12
        parts.append(_box((2.22 * np.cos(a), y0 + 27.6, 2.22 * np.sin(a)), (0.06, 1.5, 0.06), 2, rot=-a))
    # keeper's cottage
    cx, cz = -15.0, -9.0
    parts.append(_box((cx, base_y + 1.7, cz), (6.0, 2.3, 3.6), 6, rot=0.35))
    # gable roof as two slanted boxes
    cr, sr = np.cos(0.35), np.sin(0.35)
    for sgn in (-1, 1):
        V, I = _box((0, 0, 0), (6.4, 0.16, 2.5), 5)
        tilt = sgn * 0.62
        y = V[:, 1] * np.cos(tilt) - V[:, 2] * np.sin(tilt); z = V[:, 1] * np.sin(tilt) + V[:, 2] * np.cos(tilt)
        ny = V[:, 4] * np.cos(tilt) - V[:, 5] * np.sin(tilt); nz = V[:, 4] * np.sin(tilt) + V[:, 5] * np.cos(tilt)
        V[:, 1] = y + 5.15; V[:, 2] = z + sgn * 1.85; V[:, 4] = ny; V[:, 5] = nz
        x = V[:, 0] * cr + V[:, 2] * sr; z2 = -V[:, 0] * sr + V[:, 2] * cr
        nx = V[:, 3] * cr + V[:, 5] * sr; nz2 = -V[:, 3] * sr + V[:, 5] * cr
        V[:, 0] = x + cx; V[:, 2] = z2 + cz; V[:, 3] = nx; V[:, 5] = nz2; V[:, 1] += base_y
        parts.append((V, I))
    # gable end fill (thin box) and chimney
    parts.append(_box((cx, base_y + 4.6, cz), (5.9, 0.9, 1.4), 6, rot=0.35))
    parts.append(_box((cx + 3.5 * cr, base_y + 6.6, cz - 3.5 * sr), (0.45, 1.0, 0.45), 0, rot=0.35))
    # lit windows on the seaward (+z) wall
    for off in (-2.8, 1.6):
        wx = cx + off * cr + 3.66 * sr; wz = cz - off * sr + 3.66 * cr
        parts.append(_box((wx, base_y + 2.0, wz), (0.55, 0.7, 0.05), 4, rot=0.35))
    V = []; I = []; base = 0
    for v, i in parts:
        v = v.copy()
        V.append(v); I.append(i + base); base += len(v)
    V = np.concatenate(V); I = np.concatenate(I)
    lx, lz = TL.LH_XZ
    V[:, 0] += lx; V[:, 2] += lz
    return V, I, y0


# ---------------------------------------------------------------- lightning bolt
def make_bolt(ev):
    rng = np.random.default_rng(ev['seed'])
    top = np.array(ev['pos'], float); top[1] = 760.0
    bot = np.array(ev['ground'], float)
    segs = []     # (p0, p1, brightness)

    def channel(a, b, disp, depth, bright):
        pts = [a, b]
        for _ in range(depth):
            new = [pts[0]]
            for i in range(len(pts) - 1):
                m = 0.5 * (pts[i] + pts[i + 1])
                m = m + rng.standard_normal(3) * disp * np.array([1.0, 0.35, 1.0])
                new += [m, pts[i + 1]]
            pts = new; disp *= 0.52
        return pts

    main = channel(top, bot, 85.0, 7, 1.0)
    for i in range(len(main) - 1):
        segs.append((main[i], main[i + 1], 1.0))
    nb = 9
    for _ in range(nb):
        i = int(rng.integers(8, len(main) - 20))
        a = main[i]
        frac = 1.0 - i / len(main)
        ln = (0.18 + 0.35 * rng.random()) * np.linalg.norm(top - bot) * frac
        d = np.array([rng.standard_normal() * 0.9, -0.75 - 0.5 * rng.random(), rng.standard_normal() * 0.9]); d /= np.linalg.norm(d)
        b = a + d * ln
        br = channel(a, b, ln * 0.13, 5, 0.3)
        for j in range(len(br) - 1):
            fade = 1.0 - j / len(br)
            segs.append((br[j], br[j + 1], 0.32 * fade + 0.03))
        if rng.random() < 0.6:
            k = int(rng.integers(4, len(br) - 6))
            d2 = d + rng.standard_normal(3) * 0.6; d2[1] = -abs(d2[1]) - 0.3; d2 /= np.linalg.norm(d2)
            b2 = br[k] + d2 * ln * 0.45
            br2 = channel(br[k], b2, ln * 0.06, 4, 0.2)
            for j in range(len(br2) - 1):
                segs.append((br2[j], br2[j + 1], 0.14 * (1.0 - j / len(br2)) + 0.02))
    arr = np.zeros((len(segs), 7), np.float32)
    for i, (p0, p1, b) in enumerate(segs):
        arr[i, 0:3] = p0; arr[i, 3:6] = p1; arr[i, 6] = b
    return arr


# ---------------------------------------------------------------- prepass (events + camera bob)
def prepass(path, log=print, force=False):
    """Chooses the ocean time offset so big crests hit the hero rock on cue, then records spray events
    and the long-wave height under the nominal camera for every frame."""
    if os.path.exists(path) and not force:
        with open(path) as f:
            d = json.load(f)
        if d.get('version') == 9 and d.get('nframes') == TL.NFRAMES:
            OC.T_OFFSET = d['t_offset']
            return d
    oc = OC.Ocean()
    c0 = oc.c[0]
    hero = TL.IMPACTS[0]
    OC.T_OFFSET = 0.0
    # search window for the offset
    ts = np.arange(0.0, 900.0, 0.2)
    hh = np.array([c0.height_at(t, [(hero[0], hero[1])])[0] for t in ts])
    best, bs = 0.0, -1e9
    t1, t2 = TL.HERO_T
    i1 = int(round(t1 / 0.2))
    for i, t in enumerate(ts):
        if t + t1 + 14 > ts[-1]:
            break
        a = hh[i + i1]
        if not (a >= hh[i + i1 - 2] and a >= hh[i + i1 + 2] and a > 3.0):
            continue
        w = hh[i + i1 + 27: i + i1 + 38]                  # a second crest 5.4-7.4 s later
        k = i + i1 + 27 + int(np.argmax(w))
        if not (hh[k] >= hh[k - 2] and hh[k] >= hh[k + 2]):
            continue
        s = a + 0.9 * hh[k]
        if s > bs:
            bs, best = s, t
    OC.T_OFFSET = float(best)
    log(f'prepass: t_offset={best:.1f} hero heights {bs:.2f}')
    pts = [(p[0], p[1]) for p in TL.IMPACTS]
    H = np.zeros((TL.NFRAMES, len(pts))); CH = np.zeros(TL.NFRAMES)
    for f in range(TL.NFRAMES):
        t = f / TL.FPS
        pos, _, _, _ = TL.camera_nominal(t)
        r = c0.height_at(t, pts + [(pos[0], pos[2])])
        a = TL.wave_amp(t)[0]
        H[f] = np.array(r[:-1]) * a; CH[f] = r[-1] * a
    events = []
    for j, p in enumerate(TL.IMPACTS):
        h = H[:, j]
        last = -99.0
        for f in range(3, TL.NFRAMES - 3):
            if h[f] >= h[f - 1] and h[f] > h[f + 1] and h[f] > 0.9:
                t = f / TL.FPS
                if t - last < 2.4:
                    continue
                last = t
                s = float(np.clip(h[f] / 3.0, 0.3, 1.4) * p[3] / 1.2)
                if j == 0 and 23.0 < t < 36.0 and h[f] > 2.0:
                    s = max(s, 1.5 if abs(t - TL.HERO_T[0]) < 1.0 else 1.3)
                events.append(dict(t=round(t - 0.25, 3), rock=j, strength=round(s, 3), h=round(float(h[f]), 2)))
    events.sort(key=lambda e: e['t'])
    # smoothed camera bob (gaussian, sigma 0.35 s) within each shot
    bob = np.zeros(TL.NFRAMES)
    k = np.exp(-0.5 * (np.arange(-30, 31) / 10.5) ** 2); k /= k.sum()
    for (a, b) in TL.SHOTS:
        fa, fb = int(round(a * TL.FPS)), int(round(b * TL.FPS))
        seg = np.pad(CH[fa:fb], 30, mode='edge')
        bob[fa:fb] = np.convolve(seg, k, mode='valid')
    d = dict(version=9, nframes=TL.NFRAMES, t_offset=float(best), events=events, bob=[round(float(x), 4) for x in bob])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w') as f:
        json.dump(d, f)
    os.replace(path + '.tmp', path)
    return d


if __name__ == '__main__':
    import sys, time
    t0 = time.time()
    d = prepass(sys.argv[1] if len(sys.argv) > 1 else 'work/events.json', force=True)
    print('events', len(d['events']), 'in', round(time.time() - t0, 1), 's')
    for e in d['events']:
        print(e)
