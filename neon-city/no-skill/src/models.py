"""Code-built meshes: the hero flying car and hologram shapes (globe, ring band, koi)."""
import numpy as np


def _smooth_normals(V, T):
    n = np.zeros_like(V)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def loft(stations, M=28, cx=0.0):
    """stations: list of (z, cy, half_w, half_h, exponent). Returns V, T, UV."""
    a = np.linspace(0, 2 * np.pi, M, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    rings, uvs = [], []
    ns = len(stations)
    for i, (z, cy, hw, hh, n) in enumerate(stations):
        x = cx + hw * np.sign(ca) * np.abs(ca) ** (2.0 / n)
        y = cy + hh * np.sign(sa) * np.abs(sa) ** (2.0 / n)
        rings.append(np.stack([x, y, np.full(M, z)], 1))
        uvs.append(np.stack([np.full(M, i / (ns - 1.0)), a / (2 * np.pi)], 1))
    V = np.concatenate(rings); UV = np.concatenate(uvs)
    T = []
    for i in range(ns - 1):
        for j in range(M):
            a0, a1 = i * M + j, i * M + (j + 1) % M
            T += [(a0, a0 + M, a1), (a1, a0 + M, a1 + M)]
    # end caps
    for i in (0, ns - 1):
        c = len(V)
        V = np.concatenate([V, [[cx, stations[i][1], stations[i][0]]]])
        UV = np.concatenate([UV, [[i / (ns - 1.0), 0.0]]])
        for j in range(M):
            T.append((c, i * M + j, i * M + (j + 1) % M))
    return V, np.array(T), UV


def _expand(V, T, mat, N=None, UV=None):
    N = _smooth_normals(V, T) if N is None else N
    out = np.zeros((len(T) * 3, 9), dtype=np.float32)
    idx = T.reshape(-1)
    out[:, 0:3] = V[idx]; out[:, 3:6] = N[idx]; out[:, 6] = mat
    if UV is not None:
        out[:, 7:9] = UV[idx]
    return out


def box(c, h, mat, shear_z=0.0):
    c = np.array(c, dtype=np.float64); h = np.array(h, dtype=np.float64)
    faces = []
    for ax in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[ax] = s
            u = np.zeros(3); u[(ax + 1) % 3] = 1
            v = np.zeros(3); v[(ax + 2) % 3] = 1
            q = [n - u - v, n + u - v, n + u + v, n - u + v]
            for tri in ((0, 1, 2), (0, 2, 3)):
                for k in tri:
                    p = c + q[k] * h
                    p[2] += shear_z * (q[k][1] * h[1])
                    faces.append(np.concatenate([p, n, [mat, 0, 0]]))
    return np.array(faces, dtype=np.float32)


def hero_car():
    """Returns float32 (n, 9): pos, normal, material, pad2.  x right, y up, z forward; ~5.3 m long.
    materials: 0 paint, 1 glass, 2 red light, 3 white light, 4 engine, 5 dark metal, 6 accent strip."""
    parts = []
    hull = [(-2.55, 0.44, 0.70, 0.24, 3.0), (-2.2, 0.43, 0.96, 0.34, 3.2), (-1.4, 0.41, 1.06, 0.41, 3.4),
            (-0.4, 0.39, 1.08, 0.41, 3.4), (0.6, 0.35, 1.02, 0.35, 3.2), (1.6, 0.29, 0.86, 0.25, 3.0),
            (2.3, 0.23, 0.56, 0.15, 2.6), (2.68, 0.21, 0.20, 0.06, 2.2)]
    parts.append(_expand(*loft(hull)[:2], 0))
    canopy = [(-1.55, 0.70, 0.28, 0.08, 2.4), (-0.95, 0.80, 0.60, 0.29, 2.4), (-0.15, 0.80, 0.66, 0.35, 2.4),
              (0.7, 0.68, 0.56, 0.25, 2.4), (1.32, 0.55, 0.30, 0.08, 2.4)]
    parts.append(_expand(*loft(canopy)[:2], 1))
    for sx in (-1, 1):
        pod = [(-2.78, 0.44, 0.30, 0.30, 2.0), (-2.5, 0.44, 0.36, 0.36, 2.0), (-1.5, 0.44, 0.36, 0.36, 2.0),
               (-0.95, 0.44, 0.27, 0.27, 2.0), (-0.75, 0.44, 0.10, 0.10, 2.0)]
        parts.append(_expand(*loft(pod, M=20, cx=sx * 1.36)[:2], 5))
        # engine nozzle disc (emissive), slightly behind the pod's rear cap
        disc = [(-2.80, 0.44, 0.24, 0.24, 2.0), (-2.79, 0.44, 0.24, 0.24, 2.0)]
        parts.append(_expand(*loft(disc, M=20, cx=sx * 1.36)[:2], 4))
        parts.append(box((sx * 1.12, 0.42, -1.7), (0.22, 0.05, 0.62), 0))            # pylon
        parts.append(box((sx * 0.72, 1.02, -2.05), (0.03, 0.26, 0.40), 0, shear_z=-0.9))   # tail fin
        parts.append(box((sx * 0.72, 1.29, -2.30), (0.035, 0.02, 0.40), 6))          # fin tip light
        parts.append(box((sx * 0.40, 0.235, 2.36), (0.13, 0.035, 0.05), 3))          # headlight
        parts.append(box((sx * 1.085, 0.40, -0.35), (0.012, 0.022, 1.55), 6))        # side accent strip
    parts.append(box((0.0, 0.50, -2.57), (0.62, 0.04, 0.03), 2))                     # tail light bar
    parts.append(box((0.0, 0.17, -0.3), (0.55, 0.03, 1.4), 6))                       # belly glow strip
    return np.concatenate(parts, 0)


def uv_sphere(nu=64, nv=32):
    u = np.linspace(0, 1, nu + 1); v = np.linspace(0, 1, nv + 1)
    U, Vv = np.meshgrid(u, v)
    th, ph = U * 2 * np.pi, (Vv - 0.5) * np.pi
    P = np.stack([np.cos(ph) * np.cos(th), np.sin(ph), np.cos(ph) * np.sin(th)], -1).reshape(-1, 3)
    UV = np.stack([U, Vv], -1).reshape(-1, 2)
    T = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            T += [(a, a + 1, a + nu + 1), (a + 1, a + nu + 2, a + nu + 1)]
    out = _expand(P, np.array(T), 0, N=P.copy(), UV=UV)
    return out[:, [0, 1, 2, 3, 4, 5, 7, 8]]


def ring_band(n=96, hh=0.09):
    a = np.linspace(0, 2 * np.pi, n + 1)
    P, UV, N = [], [], []
    for i, ang in enumerate(a):
        for s in (-1, 1):
            P.append((np.cos(ang), s * hh, np.sin(ang))); UV.append((i / float(n), (s + 1) / 2.0)); N.append((np.cos(ang), 0, np.sin(ang)))
    T = []
    for i in range(n):
        b = i * 2
        T += [(b, b + 1, b + 2), (b + 1, b + 3, b + 2)]
    out = _expand(np.array(P), np.array(T), 0, N=np.array(N), UV=np.array(UV))
    return out[:, [0, 1, 2, 3, 4, 5, 7, 8]]


def koi():
    """Unit-length fish along +z (head at +0.5). uv.x = along body (0 tail .. 1 head)."""
    st = []
    for z in np.linspace(-0.42, 0.5, 26):
        s = (z + 0.42) / 0.92
        w = 0.105 * np.sin(np.pi * s ** 0.75) ** 0.8 + 0.006
        h = 0.14 * np.sin(np.pi * s ** 0.7) ** 0.75 + 0.008
        st.append((z, 0.0, w, h, 2.0))
    V, T, UV = loft(st, M=20)
    parts = [_expand(V, T, 0, UV=UV)]

    def fin(pts, u0):
        pts = np.array(pts, dtype=np.float64)
        tri = []
        for i in range(1, len(pts) - 1):
            tri.append((0, i, i + 1))
        n = np.tile(np.array([[1.0, 0, 0]]), (len(pts), 1))
        uv = np.stack([np.full(len(pts), u0), np.linspace(0, 1, len(pts))], 1)
        return _expand(pts, np.array(tri), 1, N=n, UV=uv)
    parts.append(fin([(0, 0, -0.40), (0, 0.17, -0.60), (0, 0.05, -0.52), (0, 0.0, -0.50), (0, -0.05, -0.52), (0, -0.17, -0.60)], 0.0))
    parts.append(fin([(0, 0.12, 0.12), (0, 0.22, 0.0), (0, 0.19, -0.14), (0, 0.10, -0.18)], 0.6))
    for sx in (-1, 1):
        parts.append(fin([(sx * 0.08, -0.04, 0.22), (sx * 0.24, -0.10, 0.12), (sx * 0.22, -0.11, 0.04), (sx * 0.08, -0.06, 0.10)], 0.75))
    out = np.concatenate(parts, 0)
    return out[:, [0, 1, 2, 3, 4, 5, 7, 8, 6]]     # pos, nrm, uv, part


if __name__ == '__main__':
    print(hero_car().shape, uv_sphere().shape, ring_band().shape, koi().shape)
