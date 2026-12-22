"""A drawn candle flame, shared by the effects that have one."""
import numpy as np

from extra import cover, window
from kit import heat, sample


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
