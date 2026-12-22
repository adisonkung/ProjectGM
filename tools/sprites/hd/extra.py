"""Pieces shared by the third set of skill effects: crystals, sonic cones, hoops, feathers, floor slabs."""
import math

import cv2
import numpy as np

from kit import TAU, clamp, curve, from_height, heat, out3, sample, shape, smooth, sstep


def window(L, lo, hi):
    x0, y0 = np.maximum(0, np.floor(L.to(lo))).astype(int)
    x1, y1 = np.minimum((L.W, L.H), np.ceil(L.to(hi))).astype(int)
    return None if x1 <= x0 or y1 <= y0 else np.s_[y0:y1, x0:x1]


def cover(L, sl, a, col):
    a = np.clip(a, 0, 1)[..., None]
    L.light[sl] *= 1 - a
    L.c[sl] = L.c[sl] * (1 - a) + a * col
    L.a[sl] = L.a[sl] * (1 - a[..., 0]) + a[..., 0]


def crystal(L, base, tip, w, pal, stops, t=0.0, seed=1, gain=1.0, alpha=1.0, cut=.70, sun=(-.42, -.74, .52), gone=0.0, body=.96, rough=0.0):
    """a six-sided crystal seen from the side: three flat faces, a slanted point, light caught on its edges. pal = (dark, mid, light)"""
    b, p = np.asarray(base, np.float32), np.asarray(tip, np.float32)
    d = p - b
    ln = float(np.hypot(*d))
    if ln < 2 or w < .5 or alpha <= .01:
        return
    d = d / ln
    sl = window(L, np.minimum(b, p) - w - 3, np.maximum(b, p) + w + 3)
    if sl is None:
        return
    X, Y = L.X[sl] - b[0], L.Y[sl] - b[1]
    u, v = (X * d[0] + Y * d[1]) / ln, -X * d[1] + Y * d[0]
    r = np.random.default_rng(seed)
    e1, e2, sk = r.uniform(-.55, -.25), r.uniform(.12, .42), r.uniform(-.10, .10)
    c2 = cut + sk * v / w
    prof = w * np.where(u > c2, (1 - u) / np.maximum(1 - c2, .05), 1) * np.clip(.62 + u * 2.2, 0, 1) + 1e-3
    if rough:                                                               # stone: the outline and the faces break up
        prof = prof * (1 + rough * (sample('cloud', u * ln / 120 + seed * .37, np.sign(v) * .21 + seed * .11, seed) - .5))
        v = v + rough * 16 * (sample('cloud', v / 90, u * ln / 90 + seed * .2, seed + 1) - .5) * (np.abs(v) < prof * .8)
    a = np.clip((prof - np.abs(v)) * L.k * .8 + .5, 0, 1) * np.clip(u * ln * L.k + .5, 0, 1) * (u < 1) * alpha
    if gone > 0:
        a = a * sstep(gone * 1.2 - .1, gone * 1.2 + .05, sample('fine', X / 110, Y / 110, seed))
    s = v / prof
    f = np.where(s < e1, 0, np.where(s < e2, 1, 2))
    pt = (u > c2).astype(int)
    lam = np.zeros((2, 3), np.float32)
    for i in range(2):
        for j, ph in enumerate((-1.05, -.10, .95)):
            n2 = np.array([-d[1], d[0]]) * math.sin(ph) * (1 if i == 0 else .8) + d * (.55 if i else 0)
            n = np.array([n2[0], n2[1], math.cos(ph)])
            lam[i, j] = clamp(float(n @ np.array(sun)) / float(np.linalg.norm(n))) + r.uniform(0, .12)
    q = lam[pt, f]
    veil = sample('cloud', v / 46 + seed * .3, u * ln / 90 + seed * .17, seed)
    vein = sample('ridge', v / 60 + seed * .21 + .15 * f, u * ln / 130 + t * .25 + seed * .3, seed)
    dark, mid, light = (np.asarray(c, np.float32) for c in pal)
    col = dark + (mid - dark) * np.clip(q * 1.25 + .25 * (veil - .5), 0, 1)[..., None] + light * (np.clip(q, 0, 1) ** 4 * .9)[..., None]
    col = col * (.55 + .45 * np.clip(u * 1.6, 0, 1))[..., None]
    if rough:
        col = col * (.62 + .7 * sample('fine', X / 110, Y / 110, seed + 4))[..., None]
    cover(L, sl, a * body, col)
    px = lambda z: np.exp(-(z * prof / .85) ** 2)
    edge = px(s - e1) * .9 + px(s - e2) * .7 + px(np.abs(s) - .97) * .8 + np.exp(-((u - c2) * ln / .8) ** 2) * .8
    e = (edge * (.35 + .9 * q) + np.clip(vein - .55, 0, 1) ** 1.5 * 2.2 + .10 + np.exp(-((1 - u) * ln / 6) ** 2) * .9) * a * gain
    L.light[sl] += heat(e, stops)


def hoop(L, x, y, r, w, e, t, stops, seed=1, sq=.34, tilt=0.0, dark=None):
    """a pressure ring standing across a flight line"""
    dx, dy = L.X - x, L.Y - y
    if tilt:
        c, s = math.cos(tilt), math.sin(tilt)
        dx, dy = dx * c + dy * s, -dx * s + dy * c
    dx = dx / sq
    rho, th = np.hypot(dx, dy), np.arctan2(dy, dx) / TAU
    n = sample('ridge', th * 3, rho / 200 - t, seed)
    q = (r - rho) / w
    i = np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.5), np.exp(np.minimum(q, 0) * 10)) * (.3 + 1.6 * n ** 1.4)
    if dark is not None:                                                    # holds the ring together on bright ground
        L.cover(np.exp(-((q - .5) / 1.1) ** 2) * min(1, e), dark, .55)
    L.add(heat(i * e, stops))


def mach(L, x, y, slope, ln, e, t, stops, seed=1, width=5.0, dark=None):
    """the cone of split air behind a fast point at (x, y) flying toward +x"""
    s = x - L.X
    ok = (s > 0) * np.clip(1 - s / ln, 0, 1) ** .9
    edge = slope * np.maximum(s, 0) ** .82 + 1.2
    q = edge - np.abs(L.Y - y)
    n = sample('ridge', s / 190 - t * 2.2, np.sign(L.Y - y) * .3 + q / 60, seed)
    c = sample('cloud', s / 150 - t * 1.4, np.sign(L.Y - y) * .4 + q / 70, seed + 1)
    wd = width * (.6 + 1.1 * s / ln)
    i = np.where(q > 0, np.exp(-np.maximum(q, 0) / wd) * (.35 + 1.5 * n ** 1.5), np.exp(np.minimum(q, 0) / .7)) * ok * sstep(.10, .5, c + .5 * (1 - s / ln))
    if dark is not None:
        L.cover(np.where(q > 0, np.exp(-np.maximum(q, 0) / (wd * 1.8)), 0) * ok, dark, .5 * min(1, e))
    L.add(heat(i * e * 1.4, stops))


def needle(L, tail, tip, w, pal, stops, t=0.0, gain=1.0, alpha=1.0):
    """a long two-edged spike: one face lit, one in the shade, a hot spine"""
    b, p = np.asarray(tail, np.float32), np.asarray(tip, np.float32)
    d = p - b
    ln = float(np.hypot(*d)) + 1e-6
    d = d / ln
    sl = window(L, np.minimum(b, p) - w - 3, np.maximum(b, p) + w + 3)
    if sl is None:
        return
    X, Y = L.X[sl] - b[0], L.Y[sl] - b[1]
    u, v = (X * d[0] + Y * d[1]) / ln, -X * d[1] + Y * d[0]
    prof = w * np.clip(u / .62, 0, 1) ** .7 * np.clip((1 - u) / .38, 0, 1) ** .8 + 1e-3
    a = np.clip((prof - np.abs(v)) * L.k * .8 + .5, 0, 1) * (u > 0) * (u < 1) * alpha
    s = v / prof
    vein = sample('ridge', v / 50, u * ln / 160 - t, 3)
    dark, mid, light = (np.asarray(c, np.float32) for c in pal)
    col = np.where((s < 0)[..., None], mid + light * .55, dark + mid * .35) * (.6 + .6 * vein)[..., None]
    cover(L, sl, a, col)
    e = (np.exp(-(v / .8) ** 2) * 1.5 + np.exp(-((np.abs(s) - 1) * prof / .9) ** 2) * .9 + vein ** 2 * .5) * a * gain
    L.light[sl] += heat(e, stops)


_FEATHER = None


def feather_sprite():
    """one flight feather, quill at the left, tip at the right: normals + silhouette (300 x 84, 60 atlas px long at .2)"""
    global _FEATHER
    if _FEATHER is None:
        W, H = 300, 84
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        u = x / W
        mid = H / 2 + 9 * np.sin(u * 2.6 - .4)
        v = y - mid
        up, dn = 15 * np.clip((u - .10) / .16, 0, 1) ** .6 * np.clip((1 - u) / .30, 0, 1) ** .55, 25 * np.clip((u - .10) / .20, 0, 1) ** .6 * np.clip((1 - u) / .42, 0, 1) ** .6
        rag = 5 * sample('fine', u * 1.4, 0 * u + .3, 5) * np.clip(u * 1.5, 0, 1)
        slit = np.zeros_like(u)
        for a, k in ((.44, 1), (.66, -1), (.80, 1), (.58, 1)):
            z = u - a - k * v / W * .9
            slit = np.maximum(slit, np.exp(-(z / .008) ** 2) * (v * k > 7))
        A = np.clip(np.where(v < 0, up - rag + v, dn - rag - v) * .7 + .5, 0, 1) * (1 - slit)
        shaft = np.clip((2.6 * (1 - u) + .9 - np.abs(v)) * .9 + .5, 0, 1) * (u > .01) * (u < .97)
        A = np.maximum(A, shaft)
        barb = np.sin((x - np.abs(v) * 1.5) * .95) * .35 + .9 * sample('fine', (x - np.abs(v) * 1.4) / 160, v / 300, 7)
        h = np.sqrt(np.clip(1 - (v / np.where(v < 0, up + 1, dn + 1)) ** 2, 0, 1)) * 5 + barb * 1.2 + shaft * 4
        _FEATHER = from_height(cv2.GaussianBlur(h, (0, 0), .9)), A.astype(np.float32), shaft.astype(np.float32)
    return _FEATHER


def feather(L, x, y, ln, angle, shade, alpha=1.0, turn=1.0, flip=False):
    """turn = how much of its width shows (a tumbling feather goes edge-on)"""
    from kit import relit
    N, A, S = feather_sprite()
    k = ln / 300
    t = max(.12, abs(turn))
    A2 = cv2.resize(A, (300, max(6, int(84 * t))), interpolation=cv2.INTER_AREA)
    N2 = cv2.resize(N, (300, A2.shape[0]), interpolation=cv2.INTER_AREA)
    S2 = cv2.resize(S, (300, A2.shape[0]), interpolation=cv2.INTER_AREA)
    if flip:
        A2, N2, S2 = A2[::-1].copy(), N2[::-1].copy() * np.array([1, 1, -1], np.float32), S2[::-1].copy()
    relit(L, N2, A2, x, y, k, angle, shade, alpha, extra=S2)


def quill(base, rim, stops, key_from=(0, 0), reach=80, glow=.6, wet=1.0):
    """a shader for feather(): dark vanes, a lit rim, the shaft catching light"""
    base, rim = np.asarray(base, np.float32), np.asarray(rim, np.float32)

    def f(n, X, Y, s):
        dx, dy = key_from[0] - X, key_from[1] - Y
        dist = np.sqrt(dx * dx + dy * dy + 300)
        lam = np.clip((n[..., 0] * dx - n[..., 2] * dy) / dist + .25, 0, 1)
        att = 1 / (1 + (dist / reach) ** 2)
        sky = np.clip(n[..., 2] * .7 + .45, 0, 1)
        c = base * (.35 + sky * 1.1)[..., None] + rim * (lam ** 3 * att * 1.6 * wet)[..., None]
        return c.astype(np.float32), heat((s * .55 + lam ** 7 * att * 1.8) * glow, stops)
    return f


def wing(L, x, y, side, o, shade, alpha=1.0, size=1.0, wave=0.0, broad=.92):
    """a wing seen from the front: arm, long primaries at the wrist, secondaries along it, coverts on top. o: 0 folded .. 1 spread.
    shade(row) -> a feather() shader"""
    k = .30 + .70 * o
    wx, wy = 8 + 40 * k, -50 * k + 6 + 10 * wave
    out = []
    for i in range(9):                                                      # primaries
        q = i / 8
        a = math.radians(-74 + 92 * q + 8 * wave)
        out.append((wx, wy, a * o + math.radians(80 + 4 * q) * (1 - o), (100 - 26 * q) * (.62 + .38 * o), 0))
    for i in range(8):                                                      # secondaries
        q = i / 7
        a = math.radians(24 + 48 * q + 5 * wave)
        out.append((wx + (8 - wx) * q * .92, wy + (4 - wy) * q * .92, a * o + math.radians(86) * (1 - o), (68 - 20 * q) * (.7 + .3 * o), 1))
    for i in range(10):                                                     # coverts
        q = i / 9
        a = math.radians(-58 + 112 * q)
        out.append((wx + (8 - wx) * q, wy + (4 - wy) * q, a * o + math.radians(80) * (1 - o), 36 - 8 * q, 2))
    for bx, by, a, ln, row in out:
        ln *= size
        px, py = bx * size, by * size
        cx, cy = px + math.cos(a) * ln * .46, py + math.sin(a) * ln * .46
        feather(L, x + side * cx, y + cy, ln, a if side > 0 else math.pi - a, shade(row), alpha, broad, side < 0)


def slab(L, x, y, w, h, tilt, rise, pal, key, key_from, seed=1, alpha=1.0, flat=.36, glow=0.0, stops=None):
    """a broken plate of floor heaved up: a lit top and two cut faces. (x, y) = its middle on the ground"""
    r = np.random.default_rng(seed)
    n = 6
    ang = np.sort((np.arange(n) + r.uniform(-.3, .3, n)) / n * TAU)
    P = np.stack([np.cos(ang) * w * r.uniform(.75, 1.1, n), np.sin(ang) * w * r.uniform(.75, 1.1, n)], 1)
    c, s = math.cos(tilt), math.sin(tilt)
    top = np.stack([x + P[:, 0] * c, y - rise + P[:, 1] * flat + P[:, 0] * s], 1)
    low = top + np.array([-s * h * .5, h * c])
    dark, mid = (np.asarray(q, np.float32) for q in pal)
    d = np.array(key_from) - np.array([x, y])
    att = 1 / (1 + (np.hypot(*d) / 80) ** 2)
    tx = sample('fine', L.X / 90 + seed * .3, L.Y / 40 + seed * .2, seed)[..., None]
    side = L.poly(np.concatenate([low, top]).astype(np.float32)) if False else np.maximum.reduce([L.poly(np.array([top[i], top[(i + 1) % n], low[(i + 1) % n], low[i]])) for i in range(n)])
    L.cover(side, dark * (.5 + .9 * tx) + np.asarray(key) * att * .35 * tx, alpha)
    m = L.poly(top)
    L.cover(m, mid * (.55 + .8 * tx) + np.asarray(key) * att * .5 * (.4 + tx), alpha)
    e = np.zeros((L.H, L.W), np.float32)
    rim = L.streaks([(*top[i], *top[(i + 1) % n], .7, .8) for i in range(n)])
    L.add(rim[..., None] * (np.asarray(key) * att * .7 * alpha))
    if glow > 0 and stops is not None:
        cr = np.clip(sample('ridge', L.X / 70 + seed, L.Y / 30, 4) - .55, 0, 1) ** 1.4 * 4
        L.add(heat(cr * m * glow * alpha + side * glow * .25, stops))
