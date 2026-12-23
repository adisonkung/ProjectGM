"""Code-drawn stand-ins for solid things in a draft: crystals, spikes, feathers, masonry, butterflies. The final version gets its solids from Blender (blend.py)."""
import math

import cv2
import numpy as np

from extra import cover, window
from kit import TAU, clamp, from_height, heat, relit, sample, sstep


class part:
    """a window of the canvas as a canvas of its own: `with part(L, points, pad) as q:` (None if it lies outside)"""

    def __init__(self, L, pts, pad):
        p = np.asarray(pts, np.float32)
        self.L, self.sl = L, window(L, p.min(0) - pad, p.max(0) + pad)

    def __enter__(self):
        if self.sl is None:
            return None
        import copy
        L, sl = self.L, self.sl
        q = self.q = copy.copy(L)
        q.X, q.Y, q.c, q.a, q.light = L.X[sl], L.Y[sl], L.c[sl], L.a[sl], L.light[sl]
        q.H, q.W = q.a.shape
        q.ox, q.oy = L.ox - sl[1].start / L.k, L.oy - sl[0].start / L.k
        return q

    def __exit__(self, *_):
        if self.sl is not None:
            L, q = self.L, self.q
            L.c[self.sl], L.a[self.sl], L.light[self.sl] = q.c, q.a, q.light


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
        c = base * (.30 + sky * 1.1)[..., None] + rim * (lam ** 3 * att * 1.6 * wet)[..., None]
        return c.astype(np.float32), heat((s * .55 + lam ** 7 * att * 1.8) * glow, stops)
    return f


def lathe(profile, size, scale):
    """a turned solid seen from the side: profile = [(z from the top 0..1, radius 0..1)] -> normals, silhouette, height map 0..1"""
    W, H = size
    z = (np.arange(H) + .5) / H
    p = np.asarray(profile, np.float32)
    r = np.interp(z, p[:, 0], p[:, 1]).astype(np.float32) * W / 2 * scale
    r = cv2.GaussianBlur(r[:, None], (1, 5), 0)[:, 0] if H > 5 else r
    x = (np.arange(W) + .5 - W / 2)[None, :]
    q = np.clip(x / np.maximum(r[:, None], 1e-3), -1, 1)
    A = np.clip(r[:, None] - np.abs(x) + .5, 0, 1).astype(np.float32)
    dr = np.gradient(r)[:, None]
    ny = -np.sqrt(np.maximum(1 - q * q, 0))
    n = np.dstack([q, ny, np.broadcast_to(-dr, q.shape)]).astype(np.float32)   # it widens downward: the surface looks up
    n[..., 2] = dr.repeat(W, 1) * 1.0
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-3)
    return n, A


def candle(L, x, y, h, e, t, stops, seed=0, body=None, per=None):
    """a small flame standing at (x, y); per = it repeats after that many seconds"""
    w = h * .27
    sl = window(L, (x - h * 1.3, y - h * 1.9), (x + h * 1.3, y + h * .9))
    if sl is None or e <= .01:
        return
    X, Y = L.X[sl] - x, y - L.Y[sl]
    u = Y / h
    s0, s1 = (seed * .37 + t * .5, t * .8) if per is None else (seed * .37 + .3 * math.sin(TAU * t / per), max(1, round(.8 * per)) * t / per)
    sway = (sample('cloud', np.float32(s0), u * .06 - s1, 2) - .5) * w * 2.4 * np.clip(u, 0, 1.3) ** 1.4
    prof = w * np.sqrt(np.clip((u + .16) * 1.9, 0, 1)) * np.clip(1 - u, 0, 1) ** .95 + 1e-3
    q = np.abs(X - sway) / prof
    m = np.exp(-(q * 1.05) ** 2.4) * (u > -.16) * (u < 1)
    if body is not None:
        cover(L, sl, m * .5 * min(1, e), body)
    halo = np.exp(-((X / (h * .42)) ** 2 + ((Y - h * .35) / (h * .5)) ** 2))
    L.light[sl] += heat((m * (.30 + 1.5 * np.clip(1 - np.abs(u - .16) * 1.7, 0, 1) ** 1.5) + halo * .13) * e, stops)


def gore(L, pts, widths, t, pal, stops, e=1.0, seed=1, speed=2.6):
    """a rope of something thick and wet: pal = (deep, base, sheen)"""
    w = float(np.max(widths))
    if w < .3:
        return
    ok, u, d = L.path(pts, w * 1.7 + 2)
    if not ok.any():
        return
    ww = np.interp(u, np.linspace(0, 1, len(pts)), widths).astype(np.float32) + 1e-3
    n = sample('cloud', u * 1.3 - t * speed * .5, seed * .3 + d * 0, seed)
    ww = ww * (.80 + .42 * n)
    v = np.clip(d / ww, -1.2, 1.2)
    a = np.clip((ww - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok * (ww > .15)
    r = np.sqrt(np.clip(1 - v * v, 0, 1))
    deep, base, sheen = (np.asarray(c, np.float32) for c in pal)
    lam = np.clip(.62 * r - .55 * v, 0, 1)
    L.cover(a, deep + base * (lam ** 1.2)[..., None] + sheen * (np.exp(-((v + .42) / .16) ** 2) * sstep(.42, .75, sample('ridge', u * 1.4 - t * speed, np.float32(seed * .3), seed)) * .9)[..., None])
    L.add(heat((np.clip(np.abs(v), 0, 1) ** 5 * .34 * a + np.where((np.abs(v) > 1) & ok, np.exp(-(np.abs(d) - ww) / 2.0), 0) * .10 * np.clip(ww - .8, 0, 1)) * e, stops))


def drop(L, x, y, w, ln, pal, stops, alpha=1.0):
    """a falling drop: round below, drawn out above; (x, y) = its lowest point"""
    sl = window(L, (x - w * 2, y - ln - w), (x + w * 2, y + w))
    if sl is None or alpha <= .02:
        return
    u = np.clip((y - L.Y[sl]) / (ln + 1e-3), -1, 1)
    p = w * np.where(u < .22, np.sqrt(np.clip(1 - ((u - .22) / .22) ** 2, 0, 1)), np.clip((1 - u) / .78, 0, 1) ** 1.3) + 1e-3
    v = (L.X[sl] - x) / p
    a = np.clip((1 - np.abs(v)) * p * L.k * .8 + .4, 0, 1) * (u > 0) * (p > .12) * alpha
    deep, base, sheen = (np.asarray(c, np.float32) for c in pal)
    r = np.sqrt(np.clip(1 - v * v, 0, 1))
    cover(L, sl, a, deep + base * np.clip(.35 + .5 * r - .35 * v, 0, 1)[..., None])
    L.light[sl] += heat(a * np.exp(-(((v + .35) / .3) ** 2 + ((u - .30) / .14) ** 2)) * 1.1, stops)


def pane(L, poly, pad=3):
    """a filled polygon and only the window it needs"""
    p = np.asarray(poly, np.float32)
    sl = window(L, p.min(0) - pad, p.max(0) + pad)
    if sl is None:
        return None, None
    o = np.array([sl[1].start, sl[0].start], np.float32)
    m = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), np.uint8)
    cv2.fillPoly(m, [np.round((L.to(p) - o) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return sl, m.astype(np.float32) / 255


def lines(L, sl, items, stops, gain=1.0):
    """[(x0, y0, x1, y1, width, energy)] inside a window from pane()"""
    o = np.array([sl[1].start, sl[0].start], np.float32)
    m = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), np.uint8)
    for x0, y0, x1, y1, w, e in sorted(items, key=lambda q: q[5]):
        a, b = (np.round((L.to(q) - o) * 16).astype(int) for q in ((x0, y0), (x1, y1)))
        cv2.line(m, tuple(int(v) for v in a), tuple(int(v) for v in b), int(255 * min(1, e)), max(1, int(round(w * L.k))), cv2.LINE_AA, 4)
    L.light[sl] += heat(m.astype(np.float32) / 255 * gain, stops)


def pour(L, pts, widths, t, stops, body, e=1.0, seed=1, speed=2.6):
    """a stream of glowing liquid"""
    w = float(np.max(widths))
    if w < .3:
        return
    ok, u, d = L.path(pts, w * 1.6 + 2)
    if not ok.any():
        return
    ww = np.interp(u, np.linspace(0, 1, len(pts)), widths).astype(np.float32) + 1e-3
    v = d / ww
    n = sample('ridge', u * .9 - t * speed, v * .16 + seed * .3, seed)
    v = v + (n - .5) * .35
    a = np.clip((1 - np.abs(v)) * ww * L.k * .8 + .5, 0, 1) * ok * (ww > .15)
    L.cover(a, body, .85 * min(1, e))
    q = np.exp(-((np.abs(v) - .78) / .20) ** 2) * .8 + np.exp(-((v + .30) / .14) ** 2) * 1.3 + n ** 2 * 1.1 + .22
    L.add(heat(q * a * e + np.where((np.abs(v) > 1) & ok, np.exp(-(np.abs(v) - 1) * ww / 2), 0) * .2 * e, stops))


def flesh(L, caps, pal, stops, key=(-.5, -.62, .60), gone=0.0, seed=1, glow=0.0, alpha=1.0, soft=.30):
    """rounded limbs grown together, wet: caps = [(x0, y0, x1, y1, r0, r1, height)]; pal = (deep, base, sheen)"""
    S = np.zeros((L.H, L.W), np.float32)
    A = np.zeros((L.H, L.W), np.float32)
    for x0, y0, x1, y1, r0, r1, z in caps:
        R = max(r0, r1) + 2
        sl = window(L, (min(x0, x1) - R, min(y0, y1) - R), (max(x0, x1) + R, max(y0, y1) + R))
        if sl is None:
            continue
        dx, dy = x1 - x0, y1 - y0
        X, Y = L.X[sl] - x0, L.Y[sl] - y0
        k = np.clip((X * dx + Y * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
        d = np.hypot(X - dx * k, Y - dy * k)
        r = r0 + (r1 - r0) * k
        A[sl] = np.maximum(A[sl], np.clip((r - d) * L.k * .8 + .5, 0, 1))
        S[sl] += np.where(d < r, np.exp(np.minimum(soft * (z + np.sqrt(np.maximum(r * r - d * d, 0))), 40)), 0)
    if not A.any():
        return
    h = np.where(S > 0, np.log(np.maximum(S, 1e-6)) / soft, 0)
    h = h + 1.5 * (sample('ridge', L.X / 200, L.Y / 330, seed) - .5) + .9 * (sample('cloud', L.X / 60, L.Y / 110, seed + 1) - .5)
    h = L.blur(h.astype(np.float32), .7)
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * L.k, -gy * L.k, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + 1)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    key = np.asarray(key) / np.linalg.norm(key)
    lam = np.clip(nx * key[0] + ny * key[1] + nz * key[2], 0, 1)
    hv = key + np.array([0, 0, 1])
    hv = hv / np.linalg.norm(hv)
    sp = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1)
    if gone > 0:
        A = A * sstep(gone * 1.25 - .16, gone * 1.25 + .04, sample('fine', L.X / 80, L.Y / 130, seed + 2) * .75 + .25 * clamp01((L.Y + 180) / 260))
    deep, base, sheen = (np.asarray(c, np.float32) for c in pal)
    col = deep + base * (lam ** 1.3)[..., None] + sheen * (sp ** 46 * 1.5 + sp ** 12 * .05)[..., None]
    L.cover(A * alpha, col)
    fr = np.clip(1 - nz, 0, 1) ** 1.6
    vein = np.clip(sample('ridge', L.X / 60, L.Y / 80, seed + 3) - .62, 0, 1) * 2.2
    L.add(heat((fr * .42 + vein * glow + np.clip(gone * 3, 0, 1) * vein * .8) * A * alpha, stops))


def clamp01(x):
    return np.clip(x, 0, 1)


_PETAL = {}


def petal_sprite(kind=0):
    """an orchid petal, claw at the left: normals, silhouette, (rim, veins)"""
    if kind not in _PETAL:
        W, H = 128, 84
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        u, v = x / W, (y - H / 2) / (H / 2)
        w = np.clip(u * 1.02, 0, 1) ** (.62 + .16 * kind) * np.clip((1 - u) / .30, 0, 1) ** .52 * (.92, .70, .80, 1, 1)[kind]
        w = w * (1 + .10 * np.sin(u * 17 + kind) * u) + 1e-3
        if kind == 3:                                                       # a long one with a point
            w = .56 * np.clip(u / .38, 0, 1) ** .75 * np.clip((1 - u) / .62, 0, 1) ** .9 + 1e-3
        if kind == 4:                                                       # a lotus petal: broad, with a small point
            w = .94 * np.clip(u / .52, 0, 1) ** .72 * np.clip((1 - u) / .48, 0, 1) ** .66 + 1e-3
        A = np.clip((w - np.abs(v)) * H / 2 + .5, 0, 1).astype(np.float32)
        s = np.clip(v / w, -1, 1)
        h = (np.cos(s * 1.5) * 11 + 7 * np.sin(u * 3.0) + 2.2 * np.sin(s * 5 + u * 9)) * w
        vein = np.exp(-((np.mod(s * 3.5 * (1 + .25 * u) + 100, 1) - .5) / .13) ** 2) * np.clip(u * 3, 0, 1)
        rim = np.exp(-((1 - np.abs(s)) * w * H / 2 / 4.5) ** 2) + np.exp(-((1 - u) / .05) ** 2)
        _PETAL[kind] = from_height(cv2.GaussianBlur((h + vein * .9).astype(np.float32), (0, 0), 1.2)), A, np.clip(rim, 0, 1).astype(np.float32) + 2 * np.round(np.clip(vein, 0, 1) * 15) / 15
    return _PETAL[kind]


def petal(L, x, y, ln, angle, pal, stops, turn=1.0, kind=0, alpha=1.0, glow=.6):
    """pal = (dark, mid, sheen); turn = how much of its face shows"""
    if alpha <= .01 or ln < 1:
        return
    N, A, E = petal_sprite(kind)
    k = max(.10, abs(turn))
    if k < .98:
        hh = max(6, int(84 * k))
        N, A, E = (cv2.resize(q, (128, hh), interpolation=cv2.INTER_AREA) for q in (N, A, E))
    dark, mid, sheen = (np.asarray(c, np.float32) for c in pal)

    def f(n, X, Y, e):
        up = np.clip(n[..., 2] * .8 - n[..., 0] * .35 + .30, 0, 1)
        vn, rm = np.clip(np.floor(e / 2 * 15) / 15, 0, 1), np.clip(np.mod(e, 2), 0, 1)
        c = dark + mid * (up ** 1.3 * (.9 if turn > 0 else .5))[..., None] + sheen * (np.clip(up, 0, 1) ** 9 * .55)[..., None]
        return c.astype(np.float32), heat((rm * .75 + vn * .14) * glow, stops)
    relit(L, N, A, x, y, ln / 128, angle, f, alpha, extra=E)


# ------------------------------------------------------------------ hard-edged solids, seen like the board: x right, y away, z up
SINE, COSE = .34, .94


def screen(p):
    p = np.asarray(p, np.float32)
    return np.stack([p[..., 0], -(p[..., 2] * COSE + p[..., 1] * SINE)], -1)


def box(x, y, z, w, d, h, col, taper=1.0, em=None):
    """x, y = middle, z = foot; taper = how wide the top is against the foot"""
    a, b = w / 2, d / 2
    lo = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)]
    hi = [(x + (p - x) * taper, y + (q - y) * taper, z + h) for p, q, _ in lo]
    return [([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]], col, em) for i in range(4)] + [(hi, col, em)]


def drum(x, y, z0, z1, r0, r1, n, col, em=None):
    c = [(math.cos(TAU * (i + .5) / n), math.sin(TAU * (i + .5) / n)) for i in range(n)]
    lo, hi = [(x + p * r0, y + q * r0, z0) for p, q in c], [(x + p * r1, y + q * r1, z1) for p, q in c]
    return [([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]], col, em) for i in range(n)] + ([(hi, col, em)] if r1 > .5 else [])


def wall(poly, y0, y1, col, em=None):
    """a flat piece standing up, cut out along `poly` (x, z), counter-clockwise seen from the front; y0 = its near face"""
    n = len(poly)
    out = [([(x, y1, z) for x, z in poly][::-1], col, em), ([(x, y0, z) for x, z in poly], col, em)]
    return out[:1] + [([(poly[i][0], y1, poly[i][1]), (poly[(i + 1) % n][0], y1, poly[(i + 1) % n][1]), (poly[(i + 1) % n][0], y0, poly[(i + 1) % n][1]), (poly[i][0], y0, poly[i][1])][::-1], col, em) for i in range(n)] + out[1:]


def solids(L, faces, key=(-.55, -.62, .56), kcol=(1.6, 1.55, 1.5), amb=(.42, .46, .60), rim=(.9, .95, 1.1), alpha=1.0, mask=None, grain=.45, seed=1, lit=None, shift=(0, 0), tint=None):
    """[(points, colour, light)] back to front: stone and iron with worn edges. mask(X, Y) 0..1; lit = [(x, y, z, colour, reach)] lamps"""
    key = np.asarray(key, np.float32) / np.linalg.norm(key)
    view = np.array([0, -COSE, SINE], np.float32)
    kcol, amb, rim = (np.asarray(c, np.float32) for c in (kcol, amb, rim))
    todo = []
    for pts, col, em in faces:
        p = np.asarray(pts, np.float32)
        n = np.cross(p[1] - p[0], p[2] - p[0]) if len(p) < 5 else sum(np.cross(p[i] - p[0], p[(i + 1) % len(p)] - p[0]) for i in range(1, len(p) - 1))
        n = n / max(float(np.linalg.norm(n)), 1e-6)
        if (n * view).sum() <= .002:
            continue
        todo.append((float((p.mean(0) * -view).sum()), p, n, col, em))
    if not todo:
        return
    todo.sort(key=lambda q: -q[0])
    s = 2
    allp = np.concatenate([screen(q[1]) for q in todo]) + np.asarray(shift, np.float32)
    sl = window(L, allp.min(0) - 2, allp.max(0) + 2)
    if sl is None:
        return
    o = np.array([sl[1].start, sl[0].start], np.float32)
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    ids = np.zeros((h * s, w * s), np.int32)
    C, E = np.zeros((len(todo) + 1, 3), np.float32), np.zeros((len(todo) + 1, 3), np.float32)
    for i, (_, p, n, col, em) in enumerate(todo, 1):
        q = (L.to(screen(p) + np.asarray(shift, np.float32)) - o) * s
        cv2.fillPoly(ids, [np.round(q * 16).astype(np.int32)], i, cv2.LINE_8, 4)
        c = np.asarray(col, np.float32) * (amb * (.55 + .45 * n[2]) + kcol * max(0.0, float((n * key).sum())))
        for lx, ly, lz, lc, reach in lit or ():
            v = np.array([lx, ly, lz], np.float32) - p.mean(0)
            dist = float(np.linalg.norm(v)) + 1e-3
            c = c + np.asarray(col) * np.asarray(lc) * max(0.0, float((n * v).sum()) / dist) / (1 + (dist / reach) ** 2)
        C[i] = c
        if em is not None:
            E[i] = em
    A = (ids > 0).astype(np.float32)
    img, emi = C[ids], E[ids]
    edge = np.zeros(ids.shape, np.float32)                                   # worn corners catch the light
    e1 = (ids[:-1] != ids[1:])
    e2 = (ids[:, :-1] != ids[:, 1:])
    edge[1:][e1] = 1
    edge[:, 1:][e2] = np.maximum(edge[:, 1:][e2], .8)
    edge = cv2.GaussianBlur(edge, (0, 0), .55 * L.k * s * .5)
    f = lambda a: cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    A, img, emi, edge = f(A), f(img), f(emi), f(edge)
    X, Y = L.X[sl], L.Y[sl]
    g = 1 - grain + 2 * grain * sample('fine', (X - shift[0]) / 70, (Y - shift[1]) / 70, seed) * (.5 + sample('cloud', (X - shift[0]) / 120, (Y - shift[1]) / 120, seed + 1))
    if tint is not None:                                                     # tint(X, Y): block joints and the like, over every face
        g = g * tint(X, Y)
    img = img * g[..., None] + rim * (edge * A * .16 * g)[..., None]
    m = alpha if mask is None else alpha * mask(X, Y)
    a = np.clip(A * m, 0, 1)[..., None]
    L.light[sl] *= 1 - a
    L.c[sl] = L.c[sl] * (1 - a) + img * m[..., None] if not np.isscalar(m) else L.c[sl] * (1 - a) + img * m
    L.a[sl] = L.a[sl] * (1 - a[..., 0]) + a[..., 0]
    L.light[sl] += emi * (m[..., None] if not np.isscalar(m) else m)


# ------------------------------------------------------------------ butterflies
_WING = None


def wing_sprite():
    """one side of a black butterfly, body at the left edge, head up: normals, silhouette, (veins, glass between them, rim)"""
    global _WING
    if _WING is None:
        S = 420
        from kit import curve
        up = curve([(6, 214), (70, 120), (190, 44), (320, 10), (398, 22), (404, 84), (372, 150), (330, 196), (232, 224), (110, 226), (6, 224)], 120)
        dn = curve([(6, 216), (120, 214), (232, 226), (298, 262), (312, 306), (276, 338), (262, 372), (268, 412), (240, 396), (214, 356), (160, 348), (96, 308), (40, 256), (6, 226)], 120)
        A = np.zeros((S, S), np.float32)
        ve, rim = np.zeros((S, S), np.uint8), np.zeros((S, S), np.float32)
        for poly, root, ends in ((up, (10, 214), [(330, 16), (396, 40), (400, 96), (366, 156), (316, 200), (226, 222)]), (dn, (10, 222), [(236, 230), (300, 268), (306, 312), (268, 344), (250, 398), (206, 350), (150, 342), (92, 302)])):
            m = np.zeros((S, S), np.uint8)
            cv2.fillPoly(m, [np.round(poly * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            m = m.astype(np.float32) / 255
            d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)
            rim = np.where(m > .5, np.exp(-(d / 15) ** 2), rim)
            v = np.zeros((S, S), np.uint8)
            mid = [(root[0] + (e[0] - root[0]) * .46, root[1] + (e[1] - root[1]) * .46 + 8 * math.sin(i)) for i, e in enumerate(ends)]
            for a, b in zip(mid, ends):
                p = curve([root, a, b], 24)
                for i in range(23):
                    cv2.line(v, tuple(int(q * 16) for q in p[i]), tuple(int(q * 16) for q in p[i + 1]), 255, max(2, int(6 - i * .16)), cv2.LINE_AA, 4)
            for a, b in zip(mid, mid[1:]):
                cv2.line(v, tuple(int(q * 16) for q in a), tuple(int(q * 16) for q in b), 220, 3, cv2.LINE_AA, 4)
            for f in (.70, .86):
                q = [(root[0] + (e[0] - root[0]) * f, root[1] + (e[1] - root[1]) * f) for e in ends]
                for a, b in zip(q, q[1:]):
                    cv2.line(v, tuple(int(k * 16) for k in a), tuple(int(k * 16) for k in b), 130, 2, cv2.LINE_AA, 4)
            ve = np.where(m > .5, v, ve)
            A = np.maximum(A, m)
        ve = ve.astype(np.float32) / 255
        h = cv2.GaussianBlur(ve * 7 + rim * 4, (0, 0), 1.6)
        _WING = from_height(h), A, np.dstack([ve, np.clip(1 - rim * 1.1 - ve, 0, 1), rim]).astype(np.float32)
    return _WING


def lace(dark, glass, stops, glow=1.0, clear=.55):
    """a shader for butterfly(): ink veins, glass lit from behind"""
    dark, glass = np.asarray(dark, np.float32), np.asarray(glass, np.float32)

    def f(n, X, Y, s):
        lam = np.clip(-.4 * n[..., 0] + .75 * n[..., 2] + .2, 0, 1)
        fl = .55 + .9 * sample('cloud', X / 60, Y / 60, 4)
        c = dark * (.5 + 1.6 * lam)[..., None] * (1 - s[..., 1:2] * clear) + glass * (s[..., 1] * clear * fl)[..., None]
        return c.astype(np.float32), heat((s[..., 1] * .34 * fl + np.clip(s[..., 2] - s[..., 0], 0, 1) ** 2 * .26 + lam ** 6 * .5) * glow, stops)
    return f


def butterfly(L, x, y, span, angle, flap, shade, alpha=1.0, mask=None):
    """(x, y) = its body, span = one wing in atlas px, angle = where the head points (0 = up), flap 0 shut .. 1 flat"""
    N, A, E = wing_sprite()
    k = span / 420
    c, s = math.cos(angle), math.sin(angle)
    for side in (1, -1):
        w = max(.10, flap)
        dx, dy = side * 210 * k * w, -8 * k
        relit(L, N, A, x + dx * c - dy * s, y + dx * s + dy * c, k, angle, shade, alpha, flip=side < 0, sx=w, mask=mask, extra=E)


# ------------------------------------------------------------------ sculptures of colossus.py, lit once and laid many times
_LIT = {}


def lit(name, i, pal, key=(-.55, -.55, .63), kcol=(1.5, 1.4, 1.25), amb=(.30, .28, .34), under=(0, -70, -30), reach=130, lames=0.0):
    """-> (foot of the figure in sprite px, px per unit, alpha, colour under the sky, colour under the fire at its feet, eyes and edges). pal: material -> (colour, gloss 0..1)"""
    k = (name, i, lames)
    if k in _LIT:
        return _LIT[k]
    import colossus
    m = colossus.load()[name][i].astype(np.float32)
    _, _, sc, ox, oy, _, _ = colossus.SHOTS[name]
    n, p, mat, ao = m[..., :3].copy(), m[..., 3:6], np.round(m[..., 6]).astype(int), m[..., 7]
    A = (mat > 0).astype(np.float32)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    if lames:                                                                 # small plates laced in rows
        on = (mat == 2) & (y > -46) & (z < 208)
        row = z / 7.5
        col = x / 6.2 + .5 * (np.floor(row) % 2)
        fz, fx = row - np.floor(row), col - np.floor(col)
        n[..., 2] += np.where(on, (fz - .35) * 1.1 * lames, 0)
        n[..., 0] += np.where(on, (fx - .5) * .7 * lames, 0)
        ao = ao * np.where(on & ((fz < .13) | (fx < .10)), .42, 1)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-3)
    key = np.asarray(key) / np.linalg.norm(key)
    C, G = np.zeros((*A.shape, 3), np.float32), np.zeros_like(A)
    for q, (c, g) in pal.items():
        C[mat == q], G[mat == q] = c, g
    wear = .72 + .5 * sample('fine', x / 60 + y / 90, z / 60, 7) * (.6 + .8 * sample('cloud', x / 90, z / 90 + y / 80, 3))
    C = C * wear[..., None]

    def light(d, col, pw=1.0):
        lam = np.clip((n * d).sum(-1), 0, 1)
        h = d + np.array([0, -1, 0], np.float32)
        h = h / np.linalg.norm(h, axis=-1, keepdims=True)
        sp = np.clip((n * h).sum(-1), 0, 1)
        return (C * (lam * (1 - .45 * G))[..., None] + (C * .75 + .10) * (G * (sp ** 34 * 2.6 + sp ** 9 * .55))[..., None]) * np.asarray(col, np.float32) * pw
    up = np.clip(n[..., 2] * .5 + .5, 0, 1)
    refl = sstep(-.10, .30, n[..., 2]) * .8 + sstep(.5, .95, n[..., 2]) * 1.1
    sky = (C * (np.asarray(amb, np.float32) * (.35 + up[..., None] * .9)) + C * (G * refl * .55)[..., None]) * (ao ** 1.3)[..., None]
    sky = sky + light(np.broadcast_to(np.float32(key), n.shape), kcol) * (.25 + .75 * ao)[..., None]
    sky = sky + light(np.broadcast_to(np.float32([.86, .30, .42]), n.shape), np.asarray(kcol) * .55) * ao[..., None]
    d = np.asarray(under, np.float32) - p
    r = np.linalg.norm(d, axis=-1, keepdims=True)
    fire = light((d / np.maximum(r, 1e-3)).astype(np.float32), 2.2) * (ao ** .7 / (1 + (r[..., 0] / reach) ** 2))[..., None]
    rim = np.clip(1 + n[..., 1], 0, 1) ** 2.4 * A * ao
    E = np.dstack([(mat == 5) * 1.0, rim, np.clip(z / 260, 0, 1)]).astype(np.float32)
    s = 3                                                                     # nothing beyond the outline may bleed in
    for q in (sky, fire):
        w = cv2.GaussianBlur(A, (0, 0), s)[..., None]
        q[A == 0] = (cv2.GaussianBlur(q, (0, 0), s) / np.maximum(w, 1e-3))[A == 0]
    _LIT[k] = (ox, oy), sc, cv2.GaussianBlur(A, (0, 0), .6), sky.astype(np.float32), fire.astype(np.float32), E
    return _LIT[k]


def statue(L, fig, x, foot, scale, stops, sky=1.0, fire=(0, 0, 0), eyes=1.0, rim=0.0, alpha=1.0, mask=None, flip=False, ghost=0.0):
    """lays a lit figure; fire = colour of the light at its feet; mask(X, Y) 0..1; ghost 1 = only its light"""
    (ox, oy), sc, A, C, U, E = fig
    k = scale / sc * L.k
    cx, cy = L.to((x, foot))
    f = -1 if flip else 1
    h, w = A.shape
    x0, x1 = sorted((cx - ox * k * f, cx + (w - ox) * k * f))
    a0, b0, a1, b1 = max(0, int(x0)), max(0, int(cy - oy * k)), min(L.W, int(x1) + 1), min(L.H, int(cy + (h - oy) * k) + 1)
    if a1 <= a0 or b1 <= b0 or alpha <= .01:
        return
    q = min(1.0, k)
    M = np.array([[k / q * f, 0, cx - ox * k * f - a0], [0, k / q, cy - oy * k - b0]], np.float32)
    put = lambda i: cv2.warpAffine(cv2.resize(i, None, fx=q, fy=q, interpolation=cv2.INTER_AREA) if q < 1 else i, M, (a1 - a0, b1 - b0), flags=cv2.INTER_LINEAR)
    sl = np.s_[b0:b1, a0:a1]
    X, Y = L.X[sl], L.Y[sl]
    a = put(A) * alpha
    if mask is not None:
        a = a * mask(X, Y)
    e = put(E)
    if ghost < 1:
        a3 = np.clip(a * (1 - ghost), 0, 1)[..., None]
        L.light[sl] *= 1 - a3
        L.c[sl] = L.c[sl] * (1 - a3) + (put(C) * sky + put(U) * np.asarray(fire, np.float32)) * a3
        L.a[sl] = L.a[sl] * (1 - a3[..., 0]) + a3[..., 0]
    n = .5 + .9 * sample('ridge', X / 90, Y / 90 + eyes * .3, 5)
    L.light[sl] += heat((e[..., 0] * eyes * 1.6 + e[..., 1] * rim * n) * a, stops)
