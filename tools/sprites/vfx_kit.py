"""Shared drawing kit for the reference-inspired VFX samples (tools/sprites/vfx_ref_samples.py).

Everything is drawn from shapes in code: tapered ribbons, polygons, small 3D models and noise. Coordinates are atlas px
relative to the effect's origin (x forward, y down); a canvas is baked at S = 1.5 drawn px per atlas px like the other
code-drawn hero strips (FxDef scale 4 / 9), supersampled x2. Normal blending: dark rims keep the light readable on grass.
"""
import math

import cv2
import numpy as np

S = 1.5
SS = 2
K = S * SS  # supersampled px per atlas px


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, a, b):
    """0..1 progress of t through [a, b]"""
    return clamp((t - a) / (b - a))


def smooth(u):
    return u * u * (3 - 2 * u)


def out3(u):
    return 1 - (1 - u) ** 3


def noise(w, h, cell, seed, octaves=3):
    """smooth fractal noise 0..1, features about `cell` px"""
    rng = np.random.default_rng(seed)
    acc, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)), np.float32)
        acc += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= 0.5
        cell = max(2, cell / 2)
    acc /= tot
    lo, hi = np.percentile(acc, (2, 98))
    return np.clip((acc - lo) / (hi - lo), 0, 1)


_NOISE = {}


class Layer:
    """premultiplied RGBA buffer; origin (ox, oy) in atlas px from the top-left corner"""

    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.W, self.H = round(w * S) * SS, round(h * S) * SS
        self.c = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)

    # -- masks
    def px(self, pts):
        p = np.asarray(pts, np.float32)
        return np.stack([(p[..., 0] + self.ox) * K, (p[..., 1] + self.oy) * K], -1)

    def mask(self):
        return np.zeros((self.H, self.W), np.uint8)

    def poly(self, *polys):
        m = self.mask()
        for p in polys:
            cv2.fillPoly(m, [np.round(self.px(p) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return m.astype(np.float32) / 255

    def ribbon_poly(self, pts, widths):
        p = np.asarray(pts, np.float32)
        d = np.gradient(p, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6)
        w = np.asarray(widths, np.float32)[:, None] / 2
        return np.concatenate([p + n * w, (p - n * w)[::-1]])

    def ribbon(self, pts, widths):
        """tapered stroke; drawn as quads so self-overlapping curves stay solid"""
        p = np.asarray(pts, np.float32)
        if len(p) < 2:
            return np.zeros((self.H, self.W), np.float32)
        r = self.ribbon_poly(p, widths)
        n = len(p)
        m = self.mask()
        q = np.round(self.px(r) * 16).astype(np.int32)
        for i in range(n - 1):
            cv2.fillConvexPoly(m, np.array([q[i], q[i + 1], q[2 * n - 2 - i], q[2 * n - 1 - i]]), 255, cv2.LINE_AA, 4)
        return m.astype(np.float32) / 255

    def dots(self, items):
        """[(x, y, r, a)] soft-edged discs"""
        m = np.zeros((self.H, self.W), np.float32)
        for x, y, r, a in items:
            if a <= 0 or r <= 0:
                continue
            cx, cy = self.px([x, y])
            R = r * K
            x0, x1 = max(0, int(cx - R - 2)), min(self.W, int(cx + R + 3))
            y0, y1 = max(0, int(cy - R - 2)), min(self.H, int(cy + R + 3))
            if x0 >= x1 or y0 >= y1:
                continue
            yy, xx = np.ogrid[y0:y1, x0:x1]
            d = np.clip(R - np.hypot(xx - cx, yy - cy) + 0.5, 0, 1).astype(np.float32) * a
            m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], d)
        return m

    def blob(self, x, y, rx, ry, power=2.0):
        """smooth elliptical falloff"""
        cx, cy = self.px([x, y])
        yy, xx = np.ogrid[0:self.H, 0:self.W]
        d = np.sqrt(((xx - cx) / (rx * K)) ** 2 + ((yy - cy) / (ry * K)) ** 2).astype(np.float32)
        return np.clip(1 - d, 0, 1) ** power

    def noise(self, cell, seed, shift=(0, 0)):
        """noise field that can drift by (dx, dy) atlas px"""
        key = (self.W, self.H, cell, seed)
        if key not in _NOISE:
            _NOISE[key] = noise(self.W, self.H, cell * K, seed)
        n = _NOISE[key]
        return np.roll(n, (int(shift[1] * K), int(shift[0] * K)), (0, 1))

    def blur(self, m, sigma):
        s = sigma * K
        f = 4 if s > 10 else 2 if s > 5 else 1
        if f == 1:
            return cv2.GaussianBlur(m, (0, 0), s)
        small = cv2.resize(m, (self.W // f, self.H // f), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(small, (0, 0), s / f), (self.W, self.H), interpolation=cv2.INTER_LINEAR)

    # -- painting
    def over(self, mask, color, alpha=1.0):
        a = np.clip(mask * alpha, 0, 1)
        self.c = self.c * (1 - a[..., None]) + a[..., None] * color
        self.a = self.a * (1 - a) + a

    def ramp(self, e, stops, alpha=1.0, solid=0.35):
        """energy field -> colour through stops [(e, colour)], opaque once e passes `solid`"""
        xs = np.array([s[0] for s in stops], np.float32)
        col = np.stack([np.interp(e, xs, [s[1][i] for s in stops]) for i in range(3)], -1).astype(np.float32)
        a = np.clip(e / solid, 0, 1) * alpha
        self.c = self.c * (1 - a[..., None]) + a[..., None] * col
        self.a = self.a * (1 - a) + a

    def image(self):
        """straight RGBA uint8 at S px per atlas px"""
        p = cv2.resize(np.dstack([self.c, self.a]), (self.W // SS, self.H // SS), interpolation=cv2.INTER_AREA)
        a = p[..., 3:]
        c = np.where(a > 1e-4, p[..., :3] / np.maximum(a, 1e-4), 0)
        return (np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8)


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


def bolt(p0, p1, rng, amp=5, depth=4):
    """jagged lightning path"""
    pts = [np.array(p0, np.float32), np.array(p1, np.float32)]
    for _ in range(depth):
        nxt = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            d = b - a
            m = (a + b) / 2 + np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * rng.uniform(-amp, amp)
            nxt += [m, b]
        pts, amp = nxt, amp * 0.55
    return np.array(pts, np.float32)
