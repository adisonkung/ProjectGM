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
        c = base * (.35 + sky * 1.1)[..., None] + rim * (lam ** 3 * att * 1.6 * wet)[..., None]
        return c.astype(np.float32), heat((s * .55 + lam ** 7 * att * 1.8) * glow, stops)
    return f
