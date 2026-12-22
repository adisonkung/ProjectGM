"""Code-drawn stand-ins for solid things in a draft: crystals, spikes, feathers. The final version gets its solids from Blender (blend.py)."""
import math

import cv2
import numpy as np

from extra import cover, window
from kit import clamp, from_height, heat, relit, sample, sstep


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


def candle(L, x, y, h, e, t, stops, seed=0, body=None):
    """a small flame standing at (x, y)"""
    w = h * .27
    sl = window(L, (x - h * 1.3, y - h * 1.9), (x + h * 1.3, y + h * .9))
    if sl is None or e <= .01:
        return
    X, Y = L.X[sl] - x, y - L.Y[sl]
    u = Y / h
    sway = (sample('cloud', np.float32(seed * .37 + t * .5), u * .06 - t * .8, 2) - .5) * w * 2.4 * np.clip(u, 0, 1.3) ** 1.4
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
        w = np.clip(u * 1.02, 0, 1) ** (.62 + .16 * kind) * np.clip((1 - u) / .30, 0, 1) ** .52 * (.92, .70, .80, 1)[kind]
        w = w * (1 + .10 * np.sin(u * 17 + kind) * u) + 1e-3
        if kind == 3:                                                       # a long one with a point
            w = .56 * np.clip(u / .38, 0, 1) ** .75 * np.clip((1 - u) / .62, 0, 1) ** .9 + 1e-3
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
