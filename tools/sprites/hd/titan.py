"""What the skills of the tower bosses share: leaves in the wind, dust that rolls out, and the pace of a strip. Their solids are Blender models (b_roots, b_crown, b_spore, b_void, b_grove, b_sickle, b_maw, b_drill, b_slag)."""
import math
import random

import cv2
import numpy as np

from blend import put
from extra import cover, window
from kit import TAU, clamp, from_height, heat, relit, sample, sstep


def job(fn, length, fps, **kw):
    """length in seconds, drawn at about fps pictures a second: slow solids need few"""
    n = round(length * fps)
    return dict(fn=fn, ts=[(i + .5) * length / n for i in range(n)], ms=length * 1000 / n, **{'split': True, **kw})


Q = 2.4                                                                       # sprite px per atlas px
_S = {}


# ------------------------------------------------------------------ wood


# ------------------------------------------------------------------ leaves
def leaf(L, x, y, ln, a, turn, col, alpha=1.0, glow=0.0, stops=None):
    """a small leaf seen under any angle"""
    c, s = math.cos(a), math.sin(a)
    w = ln * .34 * max(.12, abs(turn))
    sl = window(L, (x - ln, y - ln), (x + ln, y + ln))
    if sl is None or alpha <= .02:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = (X * c + Y * s) / ln, -X * s + Y * c
    prof = w * np.clip(1 - (2 * u) ** 2, 0, 1) ** .7 * (1 - .5 * u) + 1e-3
    m = np.clip((prof - np.abs(v)) * L.k * .8 + .4, 0, 1) * (np.abs(u) < .5) * alpha
    lit = (.55 + .6 * np.clip(.5 - v / prof * .6 * np.sign(turn), 0, 1) + .35 * (turn > 0))[..., None] * (1 - .35 * np.exp(-(v / .5) ** 2))[..., None]
    cover(L, sl, m, np.asarray(col) * lit)
    if glow and stops is not None:
        L.light[sl] += heat(m * glow, stops)


class Leaves:
    """leaves thrown up or drifting"""

    def __init__(self, n, seed, speed, size=(4, 8), life=(.6, 1.2), a=(-math.pi, 0), spread=(20, 6), born=(0, .1), grav=70, cols=()):
        r = random.Random(seed)
        self.g, self.cols = grav, cols
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(*life), r.uniform(*born), r.uniform(-spread[0], spread[0]), r.uniform(-spread[1], spread[1]),
                   r.uniform(0, TAU), r.uniform(-7, 7), r.uniform(0, TAU), r.uniform(5, 12), r.randrange(len(cols))) for _ in range(n)]

    def draw(self, L, t, x=0, y=0, glow=0.0, stops=None, floor=None):
        for a, v, sz, lf, bo, dx, dy, ro, sp, tu, ts, c in self.p:
            q = (t - bo) / lf
            if not 0 < q < 1:
                continue
            s = t - bo
            dist = v * (1 - math.exp(-2.6 * s)) / 2.6
            px, py = x + dx + math.cos(a) * dist + 6 * math.sin(s * 5 + tu), y + dy + math.sin(a) * dist + self.g * s * s
            if floor is not None and py > floor + dy:
                py = floor + dy
            leaf(L, px, py, sz, ro + sp * s, math.sin(tu + ts * s), self.cols[c], clamp(q * 10) * clamp((1 - q) * 3), glow, stops)


# ------------------------------------------------------------------ what flies and falls
KINDS = ('soil', 'stone', 'rot', 'slag')


def rubble(L, items, kind, gain=1.0):
    """broken pieces turning in the air, in the form Debris.at gives them: [(x, y, radius, kind, pose 0..1, alpha, glow)]"""
    k = KINDS.index(kind) * 36
    for x, y, r, i, pose, al, _ in items:
        put(L, 'boss-rubble', k + (int(i) % 3) * 12 + int(pose * 12) % 12, x, y, r / 8, i * 1.7, al, gain)


# ------------------------------------------------------------------ dust


_P = {}


def puff_sprite(i):
    """a ball of dust, lit from above: normals, density"""
    if i not in _P:
        n = 128
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        x, y = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
        c = sample('cloud', x * .28 + i * .19, y * .28 + i * .31, 11 + i) * .7 + sample('fine', x * .30 + i * .4, y * .30, 21 + i) * .3
        rho = np.hypot(x, y)
        d = np.clip(1.02 - rho - .62 * (1 - c), 0, 1)
        h = np.sqrt(np.clip(1 - rho ** 2, 0, 1)) * 26 + c * 34
        _P[i] = from_height(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.6)), sstep(.0, .42, d).astype(np.float32)
    return _P[i]


def puffs(L, items, col, lit=(1.0, .95, .88), glow=None, stops=None):
    """[(x, y, radius, alpha, kind, turn)]: smoke and dust as soft balls, the far ones first"""
    col, lit = np.asarray(col, np.float32), np.asarray(lit, np.float32)
    for x, y, r, al, i, a in sorted(items, key=lambda q: q[1]):
        N, A = puff_sprite(int(i) % 6)

        def f(n, X, Y):
            v = np.clip(.40 + .62 * n[..., 2] - .26 * n[..., 0], .10, 1.25)[..., None]
            c = (col * v * lit).astype(np.float32)
            return (c, heat(np.clip(-n[..., 2] + .1, 0, 1) * glow, stops)) if glow else c
        relit(L, N, A, x, y, r / 58, a, f, clamp(al))


class Dust:
    """dust driven outward over the ground from a ring of radius r0"""

    def __init__(self, n, seed, r0, reach, size=(10, 22), life=(.55, 1.0), flat=.46, lift=26, a=(0, TAU)):
        r = random.Random(seed)
        self.flat = flat
        self.p = [(r.uniform(*a), r0 * r.uniform(.7, 1.1), reach * r.uniform(.45, 1.05), r.uniform(*size), r.uniform(*life), r.uniform(0, .06), lift * r.uniform(.2, 1.1), r.randrange(6), r.uniform(0, TAU), r.uniform(-1, 1)) for _ in range(n)]

    def at(self, t, x=0, y=0, front=None, alpha=.8):
        out = []
        for a, r0, rc, sz, lf, bo, up, k, tu, sp in self.p:
            q = (t - bo) / lf
            if not 0 < q < 1 or (front is not None and (math.sin(a) > 0) != front):
                continue
            r = r0 + rc * (1 - (1 - q) ** 2.6)
            out.append((x + math.cos(a) * r, y + math.sin(a) * r * self.flat - up * q - sz * .35, sz * (.55 + .9 * q), alpha * clamp(q * 9) * (1 - q) ** 1.1, k, tu + sp * q))
        return out
