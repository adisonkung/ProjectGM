"""Fire and vapour that repeat with a phase, for effects that stay on a unit: pure functions of ph, so frame 0 follows the last one."""
import math

import cv2
import numpy as np

from extra import cover, window
from kit import TAU, heat, sample, sstep


def flames(A, items, ph, e, stops, dark, burst=0.0):
    """tongues of fire: [(x, y, length, half width, angle, how often, seed)]"""
    for x, y, ln, w, an, f, sd in items:
        n = 30
        k = np.linspace(0, 1, n)
        m = max(5, int(n * (.3 + .7 * e)))
        a = an + (.10 + .55 * k) * np.sin(TAU * (k * .9 - ph * f + sd * .37))
        beat = .80 + .20 * math.sin(TAU * (ph * f + sd * .61))
        ll = ln * (.86 + .14 * math.sin(TAU * (ph * f + sd * .23))) * (1 + .4 * burst)
        p = np.stack([x + np.cumsum(np.cos(a)) * ll / n, y + np.cumsum(np.sin(a)) * ll / n], 1)
        ww = w * beat * np.clip(k / .14, .45, 1) * (1 - k) ** .75 * (1 + .20 * np.sin(k * 8 - TAU * ph * f + sd * 3)) + .05
        ok, u, d = A.path(p[:m], float(ww.max()) * 1.6 + 8)
        pw = np.interp(u, np.linspace(0, 1, m), ww[:m] * (.5 + .5 * e) * (1 + .5 * burst)).astype(np.float32) + 1e-3
        lk = sample('ridge', u * .8 - ph * f + sd * .19, d / 40, int(sd) % 7 + 1)
        v = np.abs(d + 3.0 * (lk - .4)) / pw
        q = np.clip((1.08 - v) * pw * A.k * .45 + .3, 0, 1) * ok * min(1, e * 1.5)
        A.cover(q, dark, .62)
        A.add(heat(q * ((1 - u) ** 1.2 * (.62 + 1.0 * np.exp(-(v / .5) ** 2)) + .30 * (1 - u) + .80 * np.exp(-((v - .90) / .15) ** 2) * (1 - .6 * u)) * (.66 + .7 * lk + .9 * burst), stops))
        A.add(heat(np.exp(-np.maximum(np.abs(d) - pw, 0) / 4) * ok * (1 - u) * (.20 + .5 * burst) * min(1, e * 1.5), stops))


def plume(A, x, y, h, w0, w1, drift, ph, e, col, lit, stops=None, glow=0.0, seed=1, rise=1, alpha=.85, thick=.0, scale=70):
    """smoke that climbs from (x, y) to the height h (or falls, h < 0), leaning by drift, w0 wide at its foot and w1 at its head"""
    ww = max(w0, w1)
    sl = window(A, (x - ww * 1.3 + min(0, drift) - 8, min(y - h * 1.08, y - w0 * .8)), (x + ww * 1.3 + max(0, drift) + 8, max(y + w0 * .8, y - h * 1.08)))
    if sl is None or e <= .01:
        return
    X, Y = A.X[sl], A.Y[sl]
    v = np.clip((y - Y) / h, -.15, 1.1)
    vv = np.clip(v, 0, 1)
    xc = x + drift * vv ** 1.25 + (3 + 9 * vv) * np.sin(vv * 4.2 - TAU * ph + seed)
    w = w0 + (w1 - w0) * vv ** .75
    s = (X - xc) / w
    wx = sample('cloud', s * .22 + seed * .31, v * abs(h) / (scale * 2.6) - ph * rise, seed) - .5
    n = .74 * sample('cloud', s * w / (scale * 1.9) + wx * .30 + seed * .17, Y / (scale * 2.0) * (1 if h > 0 else -1) + ph * rise + wx * .18, seed + 1) \
        + .26 * sample('fine', s * w / (scale * 1.3) + wx * .4, Y / (scale * 1.4) * (1 if h > 0 else -1) + ph * rise * 2 + .3, seed + 2)
    env = np.clip(1 - s * s, 0, 1) ** .7 * sstep(-.12, .06, v) * sstep(1.04, .42, v)
    d = sstep(.38 - thick, .90 - thick, n + .42 * env - .22) * sstep(0, .25, env)
    k = A.k
    d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), max(.5, .9 * k))
    g = np.gradient(cv2.GaussianBlur(d, (0, 0), 1.7 * k), axis=0) * k * 7
    sh = np.clip(.34 + g + .35 * (n - .5), .06, 1.2)[..., None]
    a = d * (.55 + .45 * (1 - vv)) * e
    cover(A, sl, a * alpha, np.asarray(col, np.float32) + np.asarray(lit, np.float32) * sh)
    if stops is not None and glow:
        A.light[sl] += heat(d * (np.exp(-vv * 2.6) * .9 + np.clip(-g * 1.6 + .10, 0, 1) * (1 - vv) ** .7) * glow * e, stops)
