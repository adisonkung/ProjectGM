"""HDR drawing kit for skill effects (user 2026-12-22: the flat code-drawn shapes looked like stickers next to the reference).

Light is painted additively in linear HDR and only turned into colours at the end: hot cores clip to white, bloom spreads from
what is really bright, and filaments / smoke come from noise flows and a small fluid simulation instead of outlined polygons.
Coordinates are atlas px around the effect's origin (x forward, y down). `px` = drawn px per atlas px (2 -> FxDef scale 1 / 3).
"""
import math

import cv2
import numpy as np
from scipy import fft as sfft
from scipy.spatial import cKDTree

TAU = 2 * math.pi


def hexc(h):
    """sRGB hex -> linear"""
    h = h.lstrip('#')
    return np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], np.float32)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, a, b):
    return clamp((t - a) / (b - a))


def smooth(u):
    return u * u * (3 - 2 * u)


def out3(u):
    return 1 - (1 - u) ** 3


def sstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ noise: tileable textures, sampled anywhere
_TEX = {}


def _spectral(n, beta, seed, lo=1.0, hi=1e9):
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n, indexing='ij'))
    a = np.where((f >= lo) & (f <= hi), 1 / np.maximum(f, 1) ** beta, 0)
    x = np.fft.irfft2(a * np.exp(1j * rng.uniform(0, TAU, f.shape)), (n, n))
    r = np.argsort(np.argsort(x.ravel())).reshape(n, n) / (n * n)          # flat histogram: thresholds mean what they say
    return r.astype(np.float32)


def tex(kind, seed=0):
    key = (kind, seed)
    if key not in _TEX:
        n = 512
        if kind == 'cloud':
            t = _spectral(n, 1.9, seed, 2)
        elif kind == 'fine':
            t = _spectral(n, 1.35, seed, 4)
        elif kind == 'ridge':                                              # thin bright veins
            t = 0
            for o, (lo, w) in enumerate(((3, 1.0), (7, .55), (15, .3))):
                t = t + w * (1 - np.abs(2 * _spectral(n, 2.6, seed * 7 + o + 1, lo, lo * 5) - 1)) ** 3
            t = (t / t.max()).astype(np.float32)
        _TEX[key] = t
    return _TEX[key]


def sample(kind, x, y, seed=0):
    """x, y in tiles"""
    t = tex(kind, seed)
    n = t.shape[0]
    x, y = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32))
    return cv2.remap(t, np.mod(x, 1).astype(np.float32) * n, np.mod(y, 1).astype(np.float32) * n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def heat(i, stops):
    """scalar energy -> HDR colour, stops = [(energy, linear colour * gain)]"""
    xs = [s[0] for s in stops]
    return np.stack([np.interp(i, xs, [float(s[1][c]) for s in stops]) for c in range(3)], -1).astype(np.float32)


# ------------------------------------------------------------------ canvas
class HD:
    burn = (.14, .14, .14)                                                  # what an over-bright colour leaks into the other channels
    open_x = False                                                          # a tether runs into both ends of its frame
    void = None                                                             # mask of matter that swallows light: bloom does not wash over it

    def __init__(self, w, h, ox, oy, px=2.0, ss=1):
        self.w, self.h, self.ox, self.oy, self.px, self.ss = w, h, ox, oy, px, ss
        self.k = px * ss
        self.W, self.H = int(round(w * px)) * ss, int(round(h * px)) * ss
        self.light = np.zeros((self.H, self.W, 3), np.float32)
        self.c = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.X = ((np.arange(self.W, dtype=np.float32) + .5) / self.k - ox)[None, :].repeat(self.H, 0)
        self.Y = ((np.arange(self.H, dtype=np.float32) + .5) / self.k - oy)[:, None].repeat(self.W, 1)

    def to(self, p):
        p = np.asarray(p, np.float32)
        return np.stack([(p[..., 0] + self.ox) * self.k, (p[..., 1] + self.oy) * self.k], -1)

    # painting
    def add(self, rgb):
        self.light += rgb

    def cover(self, mask, color, alpha=1.0):
        """solid matter in front of what is already there"""
        a = np.clip(mask * alpha, 0, 1)[..., None]
        self.light *= 1 - a
        self.c = self.c * (1 - a) + a * color
        self.a = self.a * (1 - a[..., 0]) + a[..., 0]

    def blur(self, m, s):
        s *= self.k
        f = max(1, min(8, int(s / 3)))
        if f == 1:
            return cv2.GaussianBlur(m, (0, 0), max(s, .3))
        sm = cv2.resize(m, (max(1, self.W // f), max(1, self.H // f)), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / f, borderType=cv2.BORDER_CONSTANT), (self.W, self.H), interpolation=cv2.INTER_CUBIC)

    def poly(self, *polys):
        m = np.zeros((self.H, self.W), np.uint8)
        for p in polys:
            cv2.fillPoly(m, [np.round(self.to(p) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return m.astype(np.float32) / 255

    def streaks(self, items):
        """[(x0, y0, x1, y1, width, energy 0..1)] -> energy map; the brightest wins"""
        m = np.zeros((self.H, self.W), np.uint8)
        for x0, y0, x1, y1, w, e in sorted(items, key=lambda q: q[5]):
            if e <= 0.02:
                continue
            a, b = (np.round(self.to(q) * 16).astype(int) for q in ((x0, y0), (x1, y1)))
            tmp = int(255 * min(1, e))
            cv2.line(m, tuple(int(v) for v in a), tuple(int(v) for v in b), tmp, max(1, int(round(w * self.k))), cv2.LINE_AA, 4)
        return m.astype(np.float32) / 255

    def path(self, pts, reach):
        """nearest point on a polyline for every pixel within `reach`: (mask, u 0..1 along, signed distance px)"""
        p = np.asarray(pts, np.float32)
        lo, hi = p.min(0) - reach, p.max(0) + reach
        x0, y0 = np.maximum(0, np.floor(self.to(lo))).astype(int)
        x1, y1 = np.minimum((self.W, self.H), np.ceil(self.to(hi))).astype(int)
        u = np.zeros((self.H, self.W), np.float32)
        d = np.full((self.H, self.W), 1e3, np.float32)
        if x1 <= x0 or y1 <= y0:
            return d < reach, u, d
        q = np.stack([self.X[y0:y1, x0:x1].ravel(), self.Y[y0:y1, x0:x1].ravel()], 1)
        dist, i = cKDTree(p).query(q, distance_upper_bound=reach)
        ok = np.isfinite(dist)
        i, q = i[ok], q[ok]
        n = len(p)
        best = np.full(len(q), 1e9, np.float32)
        bu, bs = np.zeros(len(q), np.float32), np.zeros(len(q), np.float32)
        for a in (np.maximum(i - 1, 0), np.minimum(i, n - 2)):
            v = p[a + 1] - p[a]
            l2 = np.maximum((v ** 2).sum(1), 1e-9)
            w = q - p[a]
            f = np.clip((w * v).sum(1) / l2, 0, 1)
            e = w - v * f[:, None]
            dd = np.hypot(e[:, 0], e[:, 1])
            s = np.sign(v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0])
            m = dd < best
            best[m], bu[m], bs[m] = dd[m], ((a + f) / (n - 1))[m], (s * dd)[m]
        uu, dd = np.zeros(len(ok), np.float32), np.full(len(ok), 1e3, np.float32)
        uu[ok], dd[ok] = bu, bs
        u[y0:y1, x0:x1], d[y0:y1, x0:x1] = uu.reshape(y1 - y0, x1 - x0), dd.reshape(y1 - y0, x1 - x0)
        return np.abs(d) < reach, u, d

    def image(self, bloom=1.0, exposure=1.0):
        """tone-mapped straight RGBA; light that covers nothing still carries its own alpha, so normal blending glows"""
        h, w = self.H // self.ss, self.W // self.ss
        L = cv2.resize(self.light, (w, h), interpolation=cv2.INTER_AREA)
        C = cv2.resize(self.c, (w, h), interpolation=cv2.INTER_AREA)
        A = cv2.resize(self.a, (w, h), interpolation=cv2.INTER_AREA)
        hot = np.maximum(L + np.maximum(C - .6, 0) - .25, 0)
        hot = np.minimum(hot, 14)
        if bloom > 0:
            acc = np.zeros_like(L)
            for s, g in ((1.2, .34), (3.5, .20), (9, .11), (20, .055)):
                f = max(1, int(s * self.px / 3))
                sm = cv2.resize(hot, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
                acc += g * cv2.resize(cv2.GaussianBlur(sm, (0, 0), s * self.px / f, borderType=cv2.BORDER_CONSTANT), (w, h), interpolation=cv2.INTER_LINEAR)
            if self.void is not None:
                acc = acc * (1 - cv2.resize(self.void, (w, h), interpolation=cv2.INTER_AREA))[..., None]
            L = L + bloom * np.maximum(acc, 0)
        x = (C + L) * exposure
        over = np.maximum(x.max(-1, keepdims=True) - 1.1, 0)
        x = x + over * np.array(self.burn, np.float32)                                                  # very bright colours burn towards white
        x = np.maximum(1 - np.exp(-1.25 * x), 0) ** (1 / 2.2)
        g = np.maximum(1 - np.exp(-1.25 * L * exposure), 0) ** (1 / 2.2)
        # faint haze would veil the board: it falls off quickly, and all light is gone well before the frame ends
        gm = g.max(-1)
        gm = gm * sstep(.10, .56, gm)
        wx, wy = (np.clip(np.minimum(np.arange(n) + .5, np.arange(n)[::-1] + .5) / (n * .24), 0, 1) for n in (w, h))
        gm = gm * smooth(wy)[:, None] * (1 if self.open_x else smooth(wx)[None, :])
        a = 1 - (1 - np.clip(A, 0, 1)) * (1 - gm)
        m = max(4, int(5 * self.px))
        ex = np.minimum(np.arange(w), np.arange(w)[::-1]) / m
        ey = np.minimum(np.arange(h), np.arange(h)[::-1]) / m
        a = a * smooth(np.clip(ex, 0, 1))[None, :] * smooth(np.clip(ey, 0, 1))[:, None]
        # x is premultiplied by nature (light on black): un-premultiply against the final alpha
        a0 = np.maximum(1 - (1 - np.clip(A, 0, 1)) * (1 - g.max(-1)), 1e-4)
        rgb = np.clip(x / a0[..., None], 0, 1)
        n = np.random.default_rng(1).random(a.shape, np.float32) - .5       # dither: long faint glows would band
        a8 = np.clip(a * 255 + n * (a > .004), 0, 255)
        a8[a8 < 1.5] = 0
        return np.dstack([rgb * 255 + .5, a8 + .5]).clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ fluid
class Fluid:
    """2D smoke: velocity + density + temperature on a grid of `res` cells per atlas px, same origin as the canvas"""

    def __init__(self, w, h, ox, oy, res=1.6, swirl=9.0, rise=60.0, cool=1.6, fade=.9, seed=1, churn=0.0):
        self.W, self.H, self.res, self.ox, self.oy = int(w * res), int(h * res), res, ox, oy
        z = lambda: np.zeros((self.H, self.W), np.float32)
        self.u, self.v, self.d, self.t = z(), z(), z(), z()
        self.swirl, self.rise, self.cool, self.fade = swirl, rise, cool, fade
        self.X = ((np.arange(self.W, dtype=np.float32) + .5) / res - ox)[None, :].repeat(self.H, 0)
        self.Y = ((np.arange(self.H, dtype=np.float32) + .5) / res - oy)[:, None].repeat(self.W, 1)
        self.gx, self.gy = np.meshgrid(np.arange(self.W, dtype=np.float32), np.arange(self.H, dtype=np.float32))
        kx = np.fft.rfftfreq(self.W) * TAU
        ky = np.fft.fftfreq(self.H) * TAU
        self.kx, self.ky = kx[None, :], ky[:, None]
        self.k2 = self.kx ** 2 + self.ky ** 2
        self.k2[0, 0] = 1
        e = np.minimum(np.minimum(self.gx, self.gx[:, ::-1]), np.minimum(self.gy, self.gy[::-1])) / (8 * res)
        self.edge = np.clip(e, 0, 1)
        self.n = 0
        self.seed, self.churn = seed, churn
        q = lambda i: sample('cloud', self.X / 130 + i * .37, self.Y / 130 + i * .61, seed) + .5 * sample('cloud', self.X / 52 + i * .2, self.Y / 52, seed + 1)
        self.curl = []
        for i in range(3):
            gy, gx = np.gradient(cv2.GaussianBlur(q(i), (0, 0), 1.5 * res))
            r = float(np.sqrt((gx * gx + gy * gy).mean()))
            self.curl.append((gy / r, -gx / r))

    def splat(self, mask, dens=0.0, temp=0.0, vx=None, vy=None):
        self.d += mask * dens
        self.t = np.maximum(self.t, mask * temp)
        if vx is not None:
            self.u = self.u * (1 - mask) + mask * vx
        if vy is not None:
            self.v = self.v * (1 - mask) + mask * vy

    def _adv(self, f, dt, mode=cv2.INTER_CUBIC):
        s = dt * self.res
        return cv2.remap(f, self.gx - self.u * s, self.gy - self.v * s, mode, borderMode=cv2.BORDER_CONSTANT)

    def step(self, dt):
        self.n += 1
        w = np.gradient(self.v, axis=1) - np.gradient(self.u, axis=0)
        aw = cv2.GaussianBlur(np.abs(w), (0, 0), 1.5)
        gy, gx = np.gradient(aw)
        m = np.sqrt(gx * gx + gy * gy) + 1e-4
        self.u += dt * self.swirl * (gy / m) * w
        self.v -= dt * self.swirl * (gx / m) * w
        self.v -= dt * self.rise * self.t
        if self.churn:                                                      # eddies, so smoke tears into wisps instead of mushrooms
            a = self.n * dt * 7
            i, f = int(a) % 3, a % 1
            k = dt * self.churn * np.clip(self.d * 2 + self.t, 0, 1)
            self.u += k * (self.curl[i][0] * (1 - f) + self.curl[(i + 1) % 3][0] * f)
            self.v += k * (self.curl[i][1] * (1 - f) + self.curl[(i + 1) % 3][1] * f)
        U, V = sfft.rfft2(self.u), sfft.rfft2(self.v)
        div = (self.kx * U + self.ky * V) / self.k2
        self.u = sfft.irfft2(U - self.kx * div, (self.H, self.W)).astype(np.float32) * self.edge
        self.v = sfft.irfft2(V - self.ky * div, (self.H, self.W)).astype(np.float32) * self.edge
        u, v = self._adv(self.u, dt), self._adv(self.v, dt)
        self.d = np.clip(self._adv(self.d, dt), 0, 4) * math.exp(-self.fade * dt) * self.edge
        self.t = np.clip(self._adv(self.t, dt), 0, 4) * math.exp(-self.cool * dt) * self.edge
        self.u, self.v = u * math.exp(-1.2 * dt), v * math.exp(-1.2 * dt)

    def on(self, L, f):
        return np.maximum(cv2.resize(f, (L.W, L.H), interpolation=cv2.INTER_CUBIC), 0)


def curve(points, n=40):
    """Catmull-Rom through the control points"""
    p = np.asarray(points, np.float32)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    seg = len(p) - 3
    for u in np.linspace(0, seg - 1e-4, n):
        i = int(u)
        f = u - i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out, np.float32)


# ------------------------------------------------------------------ shared pieces
_ROCKS = None


def rocks(L, items, ambient, key, key_from=(0, 0, 30), rim=None, albedo=(.10, .09, .09)):
    """3D stones: [(x, y, radius, kind, pose 0..1, alpha, glow 0..1)] lit by the effect's own light"""
    global _ROCKS
    if _ROCKS is None:
        import os
        z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rocks.npz'))
        _ROCKS = z['n'].astype(np.float32) / 127, z['a'].astype(np.float32) / 255
    N, A = _ROCKS
    alb = np.array(albedo, np.float32)
    for x, y, r, kind, pose, al, glow in items:
        i = (int(kind) % 6) * 24 + int(pose * 24) % 24
        s = max(3, int(round(r * L.k * 2.4 / .8)))
        cx, cy = L.to((x, y))
        X0, Y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
        x0, y0, x1, y1 = max(0, X0), max(0, Y0), min(L.W, X0 + s), min(L.H, Y0 + s)
        if x1 <= x0 or y1 <= y0 or al <= 0.01:
            continue
        ip = cv2.INTER_AREA if s < 96 else cv2.INTER_LINEAR
        n = cv2.resize(N[i], (s, s), interpolation=ip)[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
        a = cv2.resize(A[i], (s, s), interpolation=ip)[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0, None] * al
        d = np.array([key_from[0] - x, -26.0, -(key_from[1] - y) + key_from[2] * .3], np.float32)
        dist = np.linalg.norm(d)
        lam = np.clip((n * (d / dist)).sum(-1, keepdims=True), 0, 1) ** 1.2 / (1 + (dist / 70) ** 2)
        sky = np.clip(n[..., 2:3] * .5 + .5, 0, 1)
        col = alb * (sky * ambient + lam * np.asarray(key) * 14)
        fr = np.clip(1 + n[..., 1:2], 0, 1) ** 2                              # y = toward the viewer is -1
        if rim is not None:
            col = col + fr * lam ** .5 * rim
        if glow > 0:
            col = col + np.clip(sample('ridge', n[..., 0] * .3 + kind * .2, n[..., 2] * .3, 4) - .45, 0, 1)[..., None] ** 1.5 * 9 * glow * np.asarray(key)
        sl = np.s_[y0:y1, x0:x1]
        L.light[sl] *= 1 - a
        L.c[sl] = L.c[sl] * (1 - a) + a * col
        L.a[sl] = L.a[sl] * (1 - a[..., 0]) + a[..., 0]


def blade(L, p0, p1, width, e, t, stops, seed=1, body=None, bow=0.0, ragged=0.0):
    """a straight slash of light: razor core, filaments that run with it, torn ends"""
    p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
    d = p1 - p0
    ln = float(np.hypot(*d)) + 1e-6
    d /= ln
    u = ((L.X - p0[0]) * d[0] + (L.Y - p0[1]) * d[1]) / ln
    v = -(L.X - p0[0]) * d[1] + (L.Y - p0[1]) * d[0]
    env = np.clip(4 * u * (1 - u), 0, 1) ** .8
    v = v - bow * (4 * u * (1 - u) - .5)
    if ragged:
        v = v + ragged * (sample('fine', u * ln / 240 + t * .35, seed * .3, seed) - .5) * 2 * env
    n = sample('ridge', u * ln / 260 - t * 1.6, v / 46 + seed * .17, seed)
    c = sample('cloud', u * ln / 200 - t * 1.2, v / 60 + seed * .3, seed)
    w = width * env * (.55 + .9 * c) + 1e-3
    q = np.abs(v) / w
    core = np.exp(-(np.abs(v) / (width * .13 * env + .28)) ** 1.4)
    i = (core * 4.2 + np.exp(-(q * 1.5) ** 2) * (.35 + 1.9 * n ** 1.8) * 1.2) * (env > 0) * e
    if body is not None:
        L.cover(np.exp(-(q * 1.1) ** 2) * (env > 0) * min(1, e), body, .7)
    L.add(heat(i, stops))


def rays(L, x, y, r, e, t, stops, seed=1, flat=1.0, n=1.0, inner=.0):
    """a burst seen head-on: noise stretched along the radius"""
    dx, dy = L.X - x, (L.Y - y) / flat
    rho = np.hypot(dx, dy) / r
    th = np.arctan2(dy, dx) / TAU
    s = sample('ridge', th * 2 * n + seed * .13, rho * .10 - t * .35 + seed * .3, seed)
    s2 = sample('fine', th * 3 * n + .2, rho * .06 - t * .3, seed + 2)
    k = np.clip(1 - rho / (.30 + .95 * s2), 0, 1)
    i = (k ** 1.6 * (.3 + 2.2 * s ** 1.6) + np.exp(-(rho / .22) ** 2) * 2.4) * e
    if inner:
        i = i * sstep(inner - .12, inner + .06, rho)
    L.add(heat(i, stops))


def flare(L, x, y, r, e, stops, angles=(0, math.pi / 2)):
    """thin lens-like star"""
    i = np.zeros((L.H, L.W), np.float32)
    for k, a in enumerate(angles):
        c, s = math.cos(a), math.sin(a)
        u, v = (L.X - x) * c + (L.Y - y) * s, -(L.X - x) * s + (L.Y - y) * c
        q = r * (1 if k == 0 else .55)
        i += np.exp(-np.abs(u) / (q * .28)) * np.exp(-(v / (.012 * q + .5)) ** 2)
    i += np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (r * .13) ** 2))
    L.add(heat(i * e, stops))


def shock(L, x, y, r, width, e, t, stops, flat=.34, seed=1):
    """a torn ring of light running over the ground"""
    dx, dy = L.X - x, (L.Y - y) / flat
    rho, th = np.hypot(dx, dy), np.arctan2(dy, dx) / TAU
    n = sample('fine', th * 3, rho / 300 - t * .4, seed)
    c = sample('ridge', th * 4, rho / 160 - t * .7, seed)
    q = (r + (n - .5) * width * .9 - rho) / width                           # > 0 behind the front
    i = np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.7), np.exp(np.minimum(q, 0) * 14)) * (.35 + 1.5 * c ** 1.5)
    L.add(heat(i * e, stops))


def cracks(L, x, y, reach, u, e, stops, seed=1, n=9, flat=.34, dark=True, width=2.3):
    """branching fissures in the ground, light welling up from inside; u = how far they have run"""
    rng = np.random.default_rng(seed)
    lines = []
    for i in range(n):
        a = TAU * (i + rng.uniform(-.3, .3)) / n
        ln = reach * rng.uniform(.6, 1.05)
        stack = [(0.0, 0.0, a, ln, 1.0, 0.0)]
        while stack:
            px, py, a, ln, w, born = stack.pop()
            seg = max(3, int(ln / 7))
            pts = [(px, py, w, born)]
            for s in range(seg):
                a += rng.uniform(-.42, .42)
                px, py = px + math.cos(a) * ln / seg, py + math.sin(a) * ln / seg
                w2 = w * (1 - (s + 1) / seg) ** .7
                b = born + (s + 1) * ln / seg / reach
                pts.append((px, py, w2, b))
                if w > .45 and rng.random() < .30:
                    stack.append((px, py, a + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), ln * (1 - s / seg) * rng.uniform(.35, .6), w2 * .65, b))
            lines.append(pts)
    g, m = np.zeros((L.H, L.W), np.uint8), np.zeros((L.H, L.W), np.uint8)
    for pts in lines:
        for p, q in zip(pts, pts[1:]):
            if p[3] > u * 1.15:
                break
            k = min(1.0, (u * 1.15 - p[3]) * 5)
            A = tuple(int(v) for v in np.round(L.to((x + p[0], y + p[1] * flat)) * 16))
            Bq = tuple(int(v) for v in np.round(L.to((x + q[0], y + q[1] * flat)) * 16))
            cv2.line(m, A, Bq, 255, max(1, int(width * 1.9 * p[2] * k * L.k * .8)), cv2.LINE_AA, 4)
            cv2.line(g, A, Bq, int(255 * min(1, .35 + p[2]) * k), max(1, int(width * p[2] * k * L.k * .45)), cv2.LINE_AA, 4)
    if dark:
        L.cover(L.blur(m.astype(np.float32) / 255, .35), np.array([.006, .004, .005], np.float32), .85 * float(dark))
    g = g.astype(np.float32) / 255
    fl = .6 + .8 * sample('cloud', L.X / 90, L.Y / 40, seed)
    L.add(heat((g * 1.5 + L.blur(g, 2.4) * .55) * fl * e, stops))


def silk(L, pts, widths, t, cols, seed=1, tear=0.0, light=1.0, gain=1.0):
    """a satin ribbon: folds shade across it, one hot hem, dissolves through noise. cols = (shadow, base, sheen, stops)"""
    w = float(np.max(widths))
    if w < .3:
        return
    ok, u, d = L.path(pts, w + 1.5)
    if not ok.any():
        return
    n = len(pts)
    ww = np.interp(u, np.linspace(0, 1, n), widths).astype(np.float32) + 1e-3
    v = d / ww
    nz = sample('cloud', u * .8 + seed * .21, v * .10 + seed * .37 + t * .12, seed)
    f = np.cos(v * 2.1 + u * 7 + nz * 3.2 + seed * 2 - t * 4)
    fine = np.cos(v * 6 + u * 11 + nz * 5 + seed)
    sh = .5 + .5 * f
    a = np.clip((ww - np.abs(d)) * L.k + .5, 0, 1) * ok
    if tear > 0:
        a = a * sstep(tear - .12, tear + .05, sample('fine', u * .9 + seed * .3, v * .14, seed) * .75 + .3 * (1 - u))
    sha, base, sheen, stops = cols
    col = sha + (base - sha) * (sh ** 1.2)[..., None] + sheen * (np.clip(f, 0, 1) ** 6 * .8 + np.clip(fine, 0, 1) ** 6 * .22)[..., None]
    L.cover(a, col * light, .97)
    hem = np.exp(-((np.abs(v) - .9) / .10) ** 2) * a
    L.add(heat(hem * gain * (1 - u) ** .5, stops))


def strands(L, pts, widths, t, cols, seed=1, tear=0.0, light=1.0, gain=1.0):
    """a ribbon that is hidden in places (width near 0): every piece that shows tapers to its own ends"""
    on = np.flatnonzero(np.asarray(widths) > .25)
    for c in np.split(on, np.flatnonzero(np.diff(on) > 1) + 1):
        if len(c) > 3:
            k = np.arange(len(c))
            silk(L, pts[c], widths[c] * np.minimum(1, np.minimum(k, k[::-1]) / 4), t, cols, seed + int(c[0]) % 3, tear, light, gain)


class Sim:
    """steps a fluid up to time t; emit(fluid, time) feeds it"""

    def __init__(self, fl, emit, t0=0.0, dt=1 / 90):
        self.fl, self.emit, self.t, self.dt = fl, emit, t0, dt

    def to(self, t):
        while self.t < t - 1e-6:
            self.t += self.dt
            self.emit(self.fl, self.t)
            self.fl.step(self.dt)
        return self.fl


def smoke(L, fl, dark, lit, alpha=.7, light=1.0, side=1.0):
    """the density of a fluid as lit smoke"""
    d = fl.on(L, fl.d)
    g = np.gradient(L.blur(d, 1.4), axis=0) * L.k * 5
    sh = np.clip(.30 + g, 0, 1.3)[..., None]
    L.cover((1 - np.exp(-2.2 * d)) * side, np.asarray(dark) + np.asarray(lit) * sh * light, alpha)


def fire(L, fl, stops, gain=1.0, t=0.0, power=1.7, body=None, side=1.0, seed=6):
    """the temperature of a fluid as flame: filaments inside, dark roots so it holds on bright ground"""
    q = np.clip(fl.on(L, fl.t), 0, 3)
    n = sample('ridge', L.X / 110, L.Y / 90 + t * 1.3, seed)
    e = q ** power * (.45 + 1.3 * n)
    if body is not None:
        L.cover(sstep(.05, .5, q) * side, body, .75)
    L.add(heat(e * gain, stops) * (side[..., None] if hasattr(side, 'shape') else side))


def sparks(L, items, stops, gain=2.6):
    """items: (x0, y0, x1, y1, width, energy)"""
    if items:
        L.add(heat(L.streaks(items) * gain, stops))


class Spray:
    """a burst of sparks with drag and gravity"""

    def __init__(self, n, seed, speed, life, a=(0, TAU), size=(.25, .9), born=(0, .05), grav=190, flat=.8, spread=(0, 0), drag=.55, streak=.024):
        import random
        r = random.Random(seed)
        self.g, self.f, self.dr, self.s = grav, flat, drag, streak
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(*life), r.uniform(*born), r.uniform(-spread[0], spread[0]), r.uniform(-spread[1], spread[1]))
                  for _ in range(n)]

    def at(self, t, x=0, y=0, floor=None):
        out = []
        for a, v, sz, lf, bo, dx, dy in self.p:
            q = (t - bo) / lf
            if not 0 < q < 1:
                continue
            f = lambda s: (x + dx + math.cos(a) * v * s * (1 - self.dr * min(s, .8)), y + dy + math.sin(a) * v * self.f * s * (1 - self.dr * min(s, .8)) + self.g * s * s)
            x1, y1 = f(t - bo)
            x0, y0 = f(max(0, t - bo - self.s))
            if floor is not None and y1 > floor:
                continue
            out.append((x0, y0, x1, y1, sz * (1 - .5 * q), (1 - q) ** .6))
        return out


class Debris:
    """rocks thrown up that land and settle"""

    def __init__(self, n, seed, speed, size, a=(-math.pi - .2, .2), grav=300, flat=.85, spread=30, born=(0, .02)):
        import random
        r = random.Random(seed)
        self.g, self.f = grav, flat
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size) * r.choice((.45, .6, .8, 1)), r.randrange(6), r.random(), r.uniform(-2.2, 2.2), r.uniform(-spread, spread),
                   r.uniform(-14, 15), r.uniform(*born)) for _ in range(n)]

    def at(self, t, x=0, y=0, floor=0, fade=(.6, .85), glow=0.0):
        out = []
        al = 1 - smooth(prog(t, *fade))
        for a, v, r, k, po, sp, dx, dz, bo in self.p:
            s = t - bo
            if s <= 0:
                continue
            px, py = x + dx * .4 + math.cos(a) * v * s * (1 - .3 * min(s, 1)), y + math.sin(a) * v * self.f * s + self.g * s * s
            lim = floor + dz
            if py > lim:                                                    # on the ground
                py, sp = lim, 0
            out.append((px, py, r, k, (po + sp * s) % 1, al, glow))
        return sorted(out, key=lambda q: q[1])


def tube(L, pts, widths, color, key, key_from, ambient, seed=1, rough=1.0, spec=.4, rim=None, alpha=None, side=None):
    """a round stem along a path: per-pixel normals, bark relief, lit by the effect"""
    w = float(np.max(widths))
    if w < .25:
        return None
    ok, u, d = L.path(pts, w + 1)
    if not ok.any():
        return None
    n = len(pts)
    p = np.asarray(pts, np.float32)
    k = np.linspace(0, 1, n)
    ww = np.interp(u, k, widths).astype(np.float32) + 1e-3
    v = np.clip(d / ww, -1, 1)
    tg = np.gradient(p, axis=0)
    tg /= np.hypot(tg[:, 0], tg[:, 1])[:, None] + 1e-6
    tx, ty = np.interp(u, k, tg[:, 0]).astype(np.float32), np.interp(u, k, tg[:, 1]).astype(np.float32)
    ln = float(np.hypot(*np.diff(p, axis=0).T).sum())
    bump = (sample('ridge', u * ln / 120 + seed * .3, v * .10 + seed * .17 + u * ln / 260, seed) - .4) * rough
    vb = np.clip(v + bump * .55, -1, 1)
    nx, ny, nz = -ty * vb, tx * vb, np.sqrt(np.maximum(1 - vb * vb, 0))
    lx, ly = key_from[0] - L.X, key_from[1] - L.Y
    dist = np.sqrt(lx * lx + ly * ly + 700)
    lam = np.clip((nx * lx + ny * ly + nz * 26) / dist, 0, 1)
    att = 1 / (1 + (dist / 75) ** 2)
    sky = np.clip(.5 - ny * .5, 0, 1)
    col = np.asarray(color) * ((sky * (.65 + bump * .8))[..., None] * ambient + (lam * att)[..., None] * np.asarray(key) * 9)
    h = np.clip((-ny * .75 + nz * .65 - nx * .25), 0, 1) ** 22 * spec
    col = col + h[..., None] * ambient * .8
    if rim is not None:
        col = col + (np.abs(vb) ** 4 * att)[..., None] * rim
    a = np.clip((ww - np.abs(d)) * L.k + .5, 0, 1) * ok
    if alpha is not None:
        a = a * (alpha(u, v) if callable(alpha) else alpha)
    if side is not None:
        a = a * side
    L.cover(np.exp(-np.maximum(np.abs(d) - ww, 0) / 1.0) * ok * (a.max() > 0) * .0 + a, col)
    return u, v, a


def glass(L, pts, widths, cols, t, seed=1, gain=1.0, alpha=1.0, tear=0.0, body=.8, clear=.22):
    """a tusk / tail of spirit light: dark translucent inside with drifting veins, bright rim. cols = (body, stops)"""
    w = float(np.max(widths))
    if w < .3:
        return
    ok, u, d = L.path(pts, w * 1.25 + 2)
    n = len(pts)
    ww = np.interp(u, np.linspace(0, 1, n), widths).astype(np.float32) + 1e-3
    v = np.abs(d) / ww
    a = np.clip((ww - np.abs(d)) * L.k + .5, 0, 1) * ok
    c = sample('ridge', u * .7 - t * .5 + seed * .2, d / 60 + seed * .3, seed)
    if tear > 0:
        a = a * sstep(tear - .1, tear + .06, sample('fine', u * .8, d / 90, seed))
    L.cover(a, cols[0], body * alpha)
    e = (np.exp(-((1 - v) / .16) ** 2) * 1.5 + clear + 1.1 * c ** 2 + np.exp(-((d / ww + .35) / .16) ** 2) * .8) * a
    e += np.where((v > 1) & ok, np.exp(-(v - 1) * ww / 1.6), 0) * .25
    L.add(heat(e * gain * alpha, cols[1]))


def vortex(L, x, y, r, e, t, stops, seed=1, arms=3, wind=2.4, flat=1.0, hole=.12, spin=1.0, tilt=0.0):
    """filaments spiralling around a centre"""
    dx, dy = L.X - x, L.Y - y
    if tilt:
        c, s = math.cos(tilt), math.sin(tilt)
        dx, dy = dx * c + dy * s, -dx * s + dy * c
    dy = dy / flat
    rho = np.hypot(dx, dy) / r + 1e-4
    th = np.arctan2(dy, dx) / TAU
    ph = th + wind * np.log(rho) / TAU + t * spin
    n = sample('ridge', ph, rho * .22 + seed * .3, seed)
    m = .5 + .5 * np.cos(ph * TAU * arms)
    env = sstep(hole * .4, hole * 1.8, rho) * np.clip(1 - rho, 0, 1) ** .8
    i = env * (n ** 1.5 * 1.9 * (.35 + .65 * m) + m ** 5 * .55)
    L.add(heat(i * e, stops))
    return i


def lightning(L, a, b, rng, amp, e, stops, width=1.0, forks=2, depth=5):
    """a jagged arc with short forks"""
    def path(p, q, amp, depth):
        pts = [np.array(p, np.float32), np.array(q, np.float32)]
        for _ in range(depth):
            nx = [pts[0]]
            for s, f in zip(pts, pts[1:]):
                d = f - s
                nx += [(s + f) / 2 + np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * rng.uniform(-amp, amp), f]
            pts, amp = nx, amp * .55
        return pts
    main = path(a, b, amp, depth)
    it = [(*p, *q, width, 1.0) for p, q in zip(main, main[1:])]
    for _ in range(forks):
        i = rng.randrange(len(main) // 5, len(main) - 4)
        d = np.subtract(b, a) * rng.uniform(.12, .28)
        c, s = math.cos(rng.uniform(-.9, .9)), math.sin(rng.uniform(-.9, .9))
        f = path(main[i], main[i] + np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c]), amp * .4, 3)
        it += [(*p, *q, width * .6, .55) for p, q in zip(f, f[1:])]
    m = L.streaks(it)
    L.add(heat((m * 3.0 + L.blur(m, 1.6) * 1.6) * e, stops))


def relit(L, N, A, x, y, scale, angle, shade, alpha=1.0, flip=False, sx=1.0, mask=None, extra=None):
    """places a normal-mapped sprite. N (h, w, 3) x right / y away / z up in -1..1, A (h, w); scale = atlas px per sprite px.
    shade(n, X, Y, extra) -> linear colour (and optionally light)"""
    h, w = A.shape
    k = scale * L.k
    c, s = math.cos(angle), math.sin(angle)
    cx, cy = L.to((x, y))
    f = -1 if flip else 1
    M = np.array([[c * k * f * sx, -s * k, 0], [s * k * f * sx, c * k, 0]], np.float32)
    M[:, 2] = np.array([cx, cy]) - M[:, :2] @ np.array([w / 2, h / 2])
    cor = np.abs(M[:, :2]) @ np.array([w / 2, h / 2]) + 2
    x0, y0, x1, y1 = max(0, int(cx - cor[0])), max(0, int(cy - cor[1])), min(L.W, int(cx + cor[0]) + 1), min(L.H, int(cy + cor[1]) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    M2 = M.copy()
    M2[:, 2] -= (x0, y0)
    size = (x1 - x0, y1 - y0)
    fl = cv2.INTER_AREA if k < .6 else cv2.INTER_LINEAR
    src_a, src_n = A, N
    if k < .5:                                                              # shrink first: warping skips px
        q = max(k, .05) * 1.0
        src_a = cv2.resize(A, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
        src_n = cv2.resize(N, (src_a.shape[1], src_a.shape[0]), interpolation=cv2.INTER_AREA)
        S = np.array([[w / src_a.shape[1], 0], [0, h / src_a.shape[0]]], np.float32)
        M2[:, :2] = M2[:, :2] @ S
    a = cv2.warpAffine(src_a, M2, size, flags=cv2.INTER_LINEAR) * alpha
    n = cv2.warpAffine(src_n, M2, size, flags=cv2.INTER_LINEAR)
    nx, nz = n[..., 0] * f, n[..., 2]
    n = np.dstack([nx * c + nz * s, n[..., 1], -nx * s + nz * c])
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-3)
    sl = np.s_[y0:y1, x0:x1]
    if mask is not None:
        a = a * mask(L.X[sl], L.Y[sl])
    if extra is not None:
        r = shade(n, L.X[sl], L.Y[sl], cv2.warpAffine(extra if k >= .5 else cv2.resize(extra, (src_a.shape[1], src_a.shape[0]), interpolation=cv2.INTER_AREA), M2, size, flags=cv2.INTER_LINEAR))
    else:
        r = shade(n, L.X[sl], L.Y[sl])
    col, em = r if isinstance(r, tuple) else (r, None)
    a3 = np.clip(a, 0, 1)[..., None]
    L.light[sl] = L.light[sl] * (1 - a3)
    L.c[sl] = L.c[sl] * (1 - a3) + a3 * col
    L.a[sl] = L.a[sl] * (1 - a3[..., 0]) + a3[..., 0]
    if em is not None:
        L.light[sl] += em * a3


def metal(base, key, key_from, ambient, gloss=1.0, rim=None, wear=.35, seed=3, reach=70):
    """a shader for relit(): brushed metal with a sky / ground reflection and the effect's light"""
    base, key = np.asarray(base), np.asarray(key)

    def f(n, X, Y):
        w = sample('fine', X / 60, Y / 60, seed)[..., None]
        up = n[..., 2:3]
        refl = sstep(-.15, .35, up) * .9 + sstep(.55, .95, up) * 1.6 + .10     # horizon line of a reflection
        dx, dy = key_from[0] - X, key_from[1] - Y
        dist = np.sqrt(dx * dx + dy * dy + 600)
        l = np.dstack([dx / dist, np.full_like(dx, -24) / dist, -dy / dist])
        lam = np.clip((n * l).sum(-1, keepdims=True), 0, 1)
        hv = l + np.array([0, -1, 0], np.float32)
        hv = hv / np.linalg.norm(hv, axis=-1, keepdims=True)
        sp = np.clip((n * hv).sum(-1, keepdims=True), 0, 1) ** 28
        att = (1 / (1 + (dist / reach) ** 2))[..., None]
        c = base * (refl * ambient * gloss * (1 - wear * w) + lam * att * key * 6)
        c = c + sp * att * key * 5 * gloss
        if rim is not None:
            c = c + np.clip(1 + n[..., 1:2], 0, 1) ** 3 * rim
        return c.astype(np.float32)
    return f


def bevel(alpha, width, depth=1.0, bump=None):
    """normal map from a silhouette: the rim slopes over `width` px. alpha (h, w) 0..1"""
    d = cv2.distanceTransform((alpha > .5).astype(np.uint8), cv2.DIST_L2, 5)
    q = np.clip(d / width, 0, 1)
    h = np.sqrt(np.maximum(1 - (1 - q) ** 2, 0)) * width * depth
    if bump is not None:
        h = h + bump
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.1)
    return from_height(h)


def from_height(h):
    gy, gx = np.gradient(h)
    n = np.dstack([-gx, -np.ones_like(gx), gy])
    return (n / np.linalg.norm(n, axis=-1, keepdims=True)).astype(np.float32)


def shape(size, polys, holes=()):
    """anti-aliased silhouette on a (w, h) sprite"""
    m = np.zeros((size[1], size[0]), np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round(np.asarray(p, np.float32) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    for p in holes:
        cv2.fillPoly(m, [np.round(np.asarray(p, np.float32) * 16).astype(np.int32)], 0, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def arc(L, cx, cy, R, head, span, W, e, t, stops, body, seed=1, flat=1.0, turn=1, fade=1.0, edge=2.7, cover=.8, drift=1.1, side=None):
    """a crescent of silk light swept around (cx, cy): razor outer edge, filaments inside, torn tail. head = leading angle"""
    dy = (L.Y - cy) / flat
    dx = L.X - cx
    rho, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    k = np.mod(turn * (head - ang), TAU) / max(span, .05)
    w = W * np.clip(k * span / .85, 0, 1) ** .85 * np.clip(1 - k, 0, 1) ** .62 + 1e-3
    v = (R - rho) / w
    ins = (k < 1) & (v > -.35) & (v < 1.25)
    if side is not None:
        ins = ins * side
    s = k * span * R / 96
    warp = sample('cloud', s * .16 + t * .5, v * .22 + seed * .13, seed) - .5
    f1 = sample('ridge', s * .10 + t * drift + seed * .31, v * .42 + warp * .35, seed)
    f2 = sample('ridge', s * .22 + t * drift * 1.5, v * .9 + warp * .5 + .4, seed + 3)
    soft = sample('cloud', s * .13 + t * drift * .7, v * .35 + .2, seed + 1)
    tear = np.clip(v, 0, 1) ** 1.3 * .78 + np.clip(k, 0, 1) ** 2.2 * .55 + (1 - fade) * 1.1
    dens = sstep(tear - .10, tear + .16, soft * .8 + f1 * .35 + .14) * sstep(-.05, .0, v) * (v < 1.25)
    tail = np.clip(1 - k, 0, 1)
    ed = np.where(v >= 0, np.exp(-np.clip(v, 0, 9) / .045), np.exp(np.minimum(v, 0) / .02)) * tail ** 1.2 * np.clip(k * 40, 0, 1)
    lip = np.exp(-np.abs(v - .10) / .09) * tail
    i = (.10 + .20 * soft + 1.5 * f1 ** 2.0 * tail ** .6 + 1.0 * f2 ** 2.6 * tail) * dens * (.35 + .85 * tail) + (ed * edge + lip * .4) * fade
    if body is not None:
        L.cover(dens * ins, np.asarray(body[0]) + np.asarray(body[1]) * (.25 + .5 * soft)[..., None], cover * min(1, e))
    L.add(heat(i * e * fade, stops) * (ins * 1.0)[..., None])


def spike(L, x, y, h, w, lean, t, seed, cols, gain=1.0, gone=0.0):
    """a shard of light driven up out of the ground"""
    k = np.linspace(0, 1, 30)
    p = np.stack([x + lean * k ** 1.3, y - h * k], 1)
    ww = w * (1 - k) ** .8 * np.clip(k * 6 + .4, 0, 1)
    A = HD(L.w, L.h, L.ox, L.oy, L.px, L.ss)
    glass(A, p, ww, cols, t, seed, gain, 1, 1.1 * gone, .97, .10)
    # facets: one side of the crystal in the shade
    ok, u, d = A.path(p, w + 4)
    A.cover(ok * sstep(.0, 1.2, d + .5) * (A.a > .5), np.asarray(cols[0]) * .22, .72)
    _, u, _ = A.path(p, w + 4)
    m = sstep(.0, .22, u)
    L.cover(A.a * m, np.where(A.a[..., None] > .01, A.c / np.maximum(A.a[..., None], .01), 0))
    L.add(A.light * m[..., None])


# ------------------------------------------------------------------ chain links
_LINK = None


def links():
    """a chain link seen flat (0) and on its edge (1): normals + silhouette, 120 x 72, 15 atlas px long at scale .16"""
    global _LINK
    if _LINK is None:
        y, x = np.mgrid[0:72, 0:120].astype(np.float32)
        x, y = x - 59.5, y - 35.5
        out = []
        for hw, r in ((17, 11.5), (0, 12.5)):
            sx = np.maximum(np.abs(x) - (59 - r - hw - 1), 0)
            c = np.hypot(sx, y) if hw else np.hypot(np.maximum(np.abs(x) - (59 - r - 1), 0), y)
            d = np.abs(c - hw) if hw else c
            h = np.sqrt(np.maximum(r * r - d * d, 0))
            out.append((from_height(cv2.GaussianBlur(h, (0, 0), 1.0)), np.clip(r - d + .5, 0, 1)))
        _LINK = out
    return _LINK


def chain(L, pts, shade, phase=0.0, size=1.0, alpha=1.0, keep=None, extra=None):
    """links threaded along a path (atlas px); alternate links lie flat / on edge"""
    p = np.asarray(pts, np.float32)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    step = 11.2 * size
    sp = links()
    todo = []
    for i, q in enumerate(np.arange(phase % step, s[-1], step)):
        x, y = np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])
        x2, y2 = np.interp(min(q + 2, s[-1]), s, p[:, 0]), np.interp(min(q + 2, s[-1]), s, p[:, 1])
        x1, y1 = np.interp(max(q - 2, 0), s, p[:, 0]), np.interp(max(q - 2, 0), s, p[:, 1])
        if keep is not None and not keep(x, y, q / max(s[-1], 1)):
            continue
        todo.append((i % 2, x, y, math.atan2(y2 - y1, x2 - x1)))
    for f, x, y, a in sorted(todo, key=lambda z: -z[0]):
        N, A = sp[f]
        relit(L, N, A, x, y, .150 * size, a, shade, alpha)
