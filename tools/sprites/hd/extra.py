"""Light shared by the third set of skill effects: sonic cones and hoops. Their solid parts come from Blender (blend.py)."""
import math

import numpy as np

from kit import TAU, heat, sample, sstep


def window(L, lo, hi):
    x0, y0 = np.maximum(0, np.floor(L.to(lo))).astype(int)
    x1, y1 = np.minimum((L.W, L.H), np.ceil(L.to(hi))).astype(int)
    return None if x1 <= x0 or y1 <= y0 else np.s_[y0:y1, x0:x1]


def cover(L, sl, a, col):
    a = np.clip(a, 0, 1)[..., None]
    L.light[sl] *= 1 - a
    L.c[sl] = L.c[sl] * (1 - a) + a * col
    L.a[sl] = L.a[sl] * (1 - a[..., 0]) + a[..., 0]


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
    wd = width * (.6 + 1.1 * np.maximum(s, 0) / ln)
    i = np.where(q > 0, np.exp(-np.maximum(q, 0) / wd) * (.35 + 1.5 * n ** 1.5), np.exp(np.minimum(q, 0) / .7)) * ok * sstep(.10, .5, c + .5 * (1 - s / ln))
    if dark is not None:
        L.cover(np.where(q > 0, np.exp(-np.maximum(q, 0) / (wd * 1.8)), 0) * ok, dark, .5 * min(1, e))
    L.add(heat(i * e * 1.4, stops))
