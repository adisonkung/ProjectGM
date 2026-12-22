"""A drawn candle flame, a rope of something wet, and polygons with their edges: small things several effects draw."""
import cv2
import numpy as np

from extra import cover, window
from kit import heat, sample, sstep

SINE, COSE = .34, .94                                                       # the board's tilt: canvas y = -height * COSE - distance * SINE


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
