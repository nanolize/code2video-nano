"""Tessendorf FFT ocean: JONSWAP spectrum with directional spreading, split in 3 cascades."""
import numpy as np
import scipy.fft as sfft
from timeline import G, WIND_DIR

N = 512
L = (1510.0, 173.0, 23.0)                 # patch sizes (m)
BANDS = ((0.0, 2 * np.pi / 17.0), (2 * np.pi / 17.0, 2 * np.pi / 2.1), (2 * np.pi / 2.1, 2 * np.pi / 0.10))
HS = 8.4                                   # significant wave height (m) of the full storm
TP = 9.8                                   # peak period (s)
CHOP = 1.2                                 # horizontal displacement factor (lambda)
T_OFFSET = 0.0                             # set by prepass so a big crest hits the hero rock on cue


def _jonswap_k(k, th):
    """2-D variance spectrum Psi(kx,kz) (unnormalised)."""
    w = np.sqrt(G * np.maximum(k, 1e-9))
    wp = 2 * np.pi / TP
    sig = np.where(w <= wp, 0.07, 0.09)
    r = np.exp(-((w - wp) ** 2) / (2 * sig ** 2 * wp ** 2))
    S = (G ** 2) / np.maximum(w, 1e-6) ** 5 * np.exp(-1.25 * (wp / np.maximum(w, 1e-6)) ** 4) * 3.3 ** r
    # S(w) dw = S(k) dk ; dw/dk = g/(2w) ; Psi = S(k)/k * D(theta)
    Sk = S * G / (2 * np.maximum(w, 1e-6)) / np.maximum(k, 1e-9)
    # directional spreading cos^2s, narrower at the peak, broad for short waves
    s = 1.5 + 12.0 * np.minimum(1.0, (wp / np.maximum(w, 1e-6)) ** 2.5)
    wind_th = np.arctan2(WIND_DIR[2], WIND_DIR[0])
    c = np.abs(np.cos(0.5 * (th - wind_th)))
    D = c ** (2 * s)
    # normalisation of D over theta (approx via gamma ratio)
    from scipy.special import gammaln
    norm = np.exp(gammaln(s + 1) - gammaln(s + 0.5)) / (2 * np.sqrt(np.pi))
    # a little energy for small waves travelling everywhere (confused sea)
    D = D * norm * 0.92 + 0.08 / (2 * np.pi)
    # extra small-scale energy boost so the capillary/chop cascades read on screen
    Sk = Sk * (1.0 + 0.6 * np.clip((k - 0.3) / 3.0, 0, 1))
    return Sk * D


class Cascade:
    def __init__(self, idx, rng, scale):
        self.L = L[idx]
        n = N
        dk = 2 * np.pi / self.L
        f = np.fft.fftfreq(n, d=1.0 / n) * dk
        kx, kz = np.meshgrid(f, f, indexing='xy')     # array[z, x]
        k = np.hypot(kx, kz)
        th = np.arctan2(kz, kx)
        lo, hi = BANDS[idx]
        psi = _jonswap_k(k, th)
        mask = (k >= lo) & (k < hi) & (k > 0)
        mask[n // 2, :] = False; mask[:, n // 2] = False
        psi = np.where(mask, psi, 0.0)
        xi = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n)))
        self.h0 = (xi * np.sqrt(psi * dk * dk) * 0.5 * scale).astype(np.complex64)
        # conj(h0(-k))
        self.h0c = np.conj(np.roll(np.flip(self.h0, (0, 1)), 1, (0, 1))).astype(np.complex64)
        self.w = np.sqrt(G * k).astype(np.float32)
        ik = np.where(k > 0, 1.0 / np.maximum(k, 1e-9), 0.0)
        self.kx = kx.astype(np.float32); self.kz = kz.astype(np.float32)
        # packed multipliers (two real fields per complex ifft)
        self.m1 = (1.0 + kx * ik).astype(np.complex64)                      # h + i Dx
        self.m2 = (-1j * kz * ik - kx).astype(np.complex64)                 # Dz + i dh/dx
        self.m3 = (1j * (kz + kx * kx * ik)).astype(np.complex64)           # dh/dz + i dDx/dx
        self.m4 = (kz * kz * ik + 1j * kx * kz * ik).astype(np.complex64)   # dDz/dz + i dDx/dz
        self.var = float(2 * np.sum(np.abs(self.h0) ** 2))
        self.slope_var = float(2 * np.sum(np.abs(self.h0) ** 2 * k * k))

    def spectrum(self, t):
        e = np.exp((-1j * (t + T_OFFSET)) * self.w).astype(np.complex64)
        return self.h0 * e + self.h0c * np.conj(e)

    def fields(self, t):
        """returns texA (Dx,h,Dz,dDx/dz) and texB (dh/dx, dh/dz, dDx/dx, dDz/dz) as float32 [N,N,4]."""
        H = self.spectrum(t)
        n2 = float(N * N)
        f1 = sfft.ifft2(H * self.m1, workers=4) * n2
        f2 = sfft.ifft2(H * self.m2, workers=4) * n2
        f3 = sfft.ifft2(H * self.m3, workers=4) * n2
        f4 = sfft.ifft2(H * self.m4, workers=4) * n2
        A = np.empty((N, N, 4), np.float32); B = np.empty((N, N, 4), np.float32)
        A[..., 0] = f1.imag; A[..., 1] = f1.real; A[..., 2] = f2.real; A[..., 3] = f4.imag
        B[..., 0] = f2.imag; B[..., 1] = f3.real; B[..., 2] = f3.imag; B[..., 3] = f4.real
        return A, B

    def height_at(self, t, pts):
        """direct evaluation of the height at a few points (prepass). pts [P,2] (x,z)."""
        if not hasattr(self, '_nz'):
            self._nz = np.nonzero((np.abs(self.h0) + np.abs(self.h0c)).ravel() > 0)[0]
            self._h0 = self.h0.ravel()[self._nz].astype(np.complex128); self._h0c = self.h0c.ravel()[self._nz].astype(np.complex128)
            self._w = self.w.ravel()[self._nz].astype(np.float64)
            self._kx = self.kx.ravel()[self._nz].astype(np.float64); self._kz = self.kz.ravel()[self._nz].astype(np.float64)
        e = np.exp((-1j * (t + T_OFFSET)) * self._w)
        H = self._h0 * e + self._h0c * np.conj(e)
        out = []
        for x, z in pts:
            out.append(float(np.real(np.sum(H * np.exp(1j * (self._kx * x + self._kz * z))))))
        return out


class Ocean:
    def __init__(self, seed=7):
        rng = np.random.default_rng(seed)
        cs = [Cascade(i, rng, 1.0) for i in range(3)]
        var = sum(c.var for c in cs)
        scale = (HS / 4.0) / np.sqrt(var)
        rng = np.random.default_rng(seed)
        self.c = [Cascade(i, rng, scale) for i in range(3)]
        self.foam = np.zeros((N, N), np.float32)
        self.jthr = None

    def step(self, t, amp, dt):
        """compute all cascades; update accumulated foam on the big cascade."""
        out = [c.fields(t) for c in self.c]
        A0, B0 = out[0]
        A1, B1 = out[1]
        a0 = amp[0] * CHOP
        J = (1 + a0 * B0[..., 2]) * (1 + a0 * B0[..., 3]) - (a0 * A0[..., 3]) ** 2
        if self.jthr is None:
            self.jthr = float(np.percentile(J, 9.0))
        src = np.clip((self.jthr + 0.03 * (amp[0] - 1.0) * 6 - J) * 5.0, 0.0, 1.0)
        self.foam = np.maximum(self.foam * np.exp(-dt / 7.0), src).astype(np.float32)
        return out

    def height_near(self, fields, amp, x, z, rad=7.0):
        """max surface height (cascade 0+1) in a small neighbourhood (camera clearance)."""
        A0 = fields[0][0]; A1 = fields[1][0]
        best = -1e9
        for dx in (-rad, 0.0, rad):
            for dz in (-rad, 0.0, rad):
                h = 0.0
                for A, Lc, a in ((A0, L[0], amp[0]), (A1, L[1], amp[1])):
                    u = int(((x + dx) / Lc % 1.0) * N) % N; v = int(((z + dz) / Lc % 1.0) * N) % N
                    h += a * A[v, u, 1]
                best = max(best, h)
        return best
