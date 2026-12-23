"""Bai Long Ultimate Nine Dragon Sequence — a white dragon with a small thorned head and a long thin body (b_wyrm.py). It comes out of the ground,
goes three times round him, breathes, climbs over the sky and comes down on the spear, and where it goes into the ground all of it comes back
out: two blasts, a dome of pressed air, a pillar, the ground thrown up in splinters."""
import math
import random

import numpy as np

import kit
from blend import lay as render
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep, strands)
from sketch import part

INK, NAVY, BLUE, SKY, PEARL = hexc('04101f'), hexc('0b3f86'), hexc('1f9dff'), hexc('9fe4ff'), hexc('f6fdff')
GOLD = hexc('ffdc8c')
RIVER = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.2 + SKY * .4), (1.4, SKY * 2.4), (2.6, PEARL * 5), (4, PEARL * 9)]
MANE = (NAVY * .55, BLUE * .50 + SKY * .10, SKY * .9, [(0, BLUE * 0), (.5, BLUE * 1.0), (1, SKY * 1.6)])
WATER = (NAVY * .5 + BLUE * .35, BLUE * .55 + SKY * .35, PEARL * .95, [(0, BLUE * 0), (.5, SKY * .7), (1, PEARL * 1.6)])
HIT = [1.13, 1.37, 1.81, 2.03, 2.855]                                         # twirl, twirl, breath, breath, the spear in the ground
SLAM = np.array([88.0, -2.0])
PREY = np.array([104.0, -14.0])                                               # what it breathes on
LEN, NECK, TAIL = 640.0, 11.5, .9                                             # a small head on a long thin body (user 2026-12-23): six heads and more
K = NECK / 17.5                                                               # what lies on the body is drawn for a neck of 17.5
FLAT = .34
BOX = (560, 440, 230, 356)
CRATER = (440, 250, 220, 180)                                                 # frame of the ground round the spear in b_wyrm.py


class HD(kit.HD):
    burn = (.10, .12, .14)


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def nose(t):
    """its way through the air, from his feet, and which side of him it is on (the path of the effect the user approved, bailong_ult_vfx_hybrid.py)"""
    ss = lambda a, b: smooth(clamp((t - a) / (b - a)))
    if t < 1.77:
        u = clamp((t - .97) / .80)
        g = ss(.97, 1.685)
        if t < .97:
            v = clamp((t - .08) / .89)
            turns = 1.25 * v * v * (1.62 - .62 * v)
        else:
            turns = 1.25 + 1.75 * (1 - (1 - u) ** 1.4) - .87 * u * (1 - u) ** 3
        a = -math.pi / 2 + TAU * turns
        r = 100 - 21 * g
        return r * math.cos(a) - 40 * g, -41 - 96 * g + math.sin(a) * (28 + 5 * g), math.sin(a)
    if t < 2.10:
        k = .7 * ss(1.77, 1.88) + .3 * clamp((t - 1.84) / .26)                # never back on its own way: the body behind it would fold
        return -40 + 18 * k, -170 + 10 * k, -1.0
    if t < 2.71:
        knots = [2.10, 2.22, 2.33, 2.43, 2.53, 2.63, 2.71]
        pts = np.array([(-20, -168, -1), (-22, -160, -1), (74, -80, .85), (34, -37, 1), (-58, -45, -.85), (-115, -132, -1), (-80, -234, -.85), (16, -279, 1), (122, -262, 1)], float)
        n = int(np.searchsorted(knots, t, side='right') - 1)
        q = _cr(*pts[n:n + 4], (t - knots[n]) / (knots[n + 1] - knots[n]))
        return float(q[0]), float(q[1]), float(np.clip(q[2], -1, 1))
    if t < HIT[-1]:
        u = (t - 2.71) / (HIT[-1] - 2.71)
        return 16 + 72 * (1 - (1 - u) ** 2.25), -279 + 277 * (.10 * u + .90 * u ** 2.1), 1.0
    q = SLAM + np.array([40, 2420]) * (t - HIT[-1])                           # all of it is under within UNDER
    return float(q[0]), float(q[1]), 1.0


def _smooth(A, sd):
    """a Gaussian along the rows of A; sd in rows"""
    n = int(sd * 3)
    k = np.exp(-.5 * (np.arange(-n, n + 1) / sd) ** 2)
    return np.stack([np.convolve(np.r_[2 * q[0] - q[n:0:-1], q, 2 * q[-1] - q[-2:-n - 2:-1]], k / k.sum(), 'valid') for q in A.T], 1)


def _length(A):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]


DEEP = 92.0                                                                   # how far before and behind him it passes: the ring round him is a true circle
_T = np.arange(.12, 3.45, .0025)
_P = _smooth(np.array([nose(t) for t in _T]), 4.5)
_z = DEEP - 34 * np.array([smooth(clamp((t - 2.12) / .16)) for t in _T])      # nearer to him in the great loop
_W = np.stack([_P[:, 0], -_P[:, 2] * _z, -_P[:, 1]], 1)                       # the way in the world of the Blender scene: x, away from us, up
_g = (_W[40] - _W[0]) / np.linalg.norm(_W[40] - _W[0])
_u = np.linspace(0, 1, 60, endpoint=False)[:, None]                           # before that: straight up out of the water behind him, and over
_A = _W[0] + np.array([-70, 26, -132])
_W = np.vstack([_A + np.array([0, 0, 1]) * np.linspace(-860, -4, 140)[:, None], (1 - _u) ** 3 * _A + 3 * (1 - _u) ** 2 * _u * (_A + np.array([0, 0, 104])) + 3 * (1 - _u) * _u ** 2 * (_W[0] - _g * 70) + _u ** 3 * _W[0], _W])
_L = _length(_W)                                                              # even steps of 1 px, and no bend tighter than the body can take
_S = np.arange(0, _L[-1], 1.0)
_W = _smooth(np.stack([np.interp(_S, _L, _W[:, i]) for i in range(3)], 1), 17)
_W[:, 2] += 4.5 * np.sin(_S / 36) * np.clip((_S - _L[200]) / 160, 0, 1) * np.clip((np.interp(2.70, _T, _L[200:]) - _S) / 160, 0, 1)      # it swims: long low waves
_F = _length(_W)
_N = np.interp(_L[200:], _S, _F)                                              # where its nose is at the times _T
_S = _F
_G = np.gradient(_W, axis=0)
_G /= np.linalg.norm(_G, axis=1, keepdims=True)
_U = np.zeros_like(_G)                                                        # its back looks up and a little toward us, and turns over slowly where the way stands on end
_o = np.array([0, -.42, .91])
_q = _o - _G[0] * (_G[0] @ _o)
for _i, _g in enumerate(_G):
    _q = _q - _g * (_g @ _q)
    _q /= np.linalg.norm(_q)
    _r = _o - _g * (_g @ _o)
    _a = math.atan2(float(np.cross(_q, _r) @ _g), float(_q @ _r))
    _a = max(-.011, min(.011, _a * .05)) * min(1, float(np.linalg.norm(_r)) * 1.6)
    _q = _q * math.cos(_a) + np.cross(_g, _q) * math.sin(_a)
    _U[_i] = _q
HEAD = 26.0                                                                   # px per unit of the head sculpture
UNDER = HIT[-1] + .30                                                         # the last of it is in the ground


def tip(t):
    """how far along the way its nose is; it breaks out of the water in the first third of a second"""
    kick = 6 * (smooth(prog(t, 1.79, 1.84)) - smooth(prog(t, 1.96, 2.12)))    # its breath throws it back
    return float(np.interp(t, _T, _N)) - 175 * (1 - out3(clamp((t - .03) / .42))) - kick


def gone(t):
    """... and its neck"""
    return tip(t) - 1.29 * HEAD


def way(s):
    """centre, tangent, up, side (world) at the distances s along the way"""
    c, g, u = (np.stack([np.interp(s, _S, A[:, i]) for i in range(3)], 1) for A in (_W, _G, _U))
    return c, g, u, np.cross(u, g)


def _at(s):
    return np.stack([np.interp(s, _S, q) for q in (_W[:, 0], -_W[:, 2], -_W[:, 1] / DEEP)], -1)


def spine(t, step=5.0):
    """points from the neck back to the tail, 5 px apart: (x, y, side), and how far along the body 0..1"""
    d = np.arange(0, LEN + .1, step)
    return _at(gone(t) - d), d / LEN


def heading(t):
    return (_at(tip(t)) - _at(tip(t) - 34))[:2]


def head(t):
    """centre of the head, where it looks and its up (world). It bows to the one it breathes on"""
    (c,), (f,), (u,), _ = way(np.array([gone(t)]))
    o = c + f * .42 * HEAD
    k = .55 * smooth(prog(t, 1.75, 1.83)) * (1 - smooth(prog(t, 2.05, 2.15)))
    a = np.array([PREY[0], 0, -PREY[1]]) - o
    f = f * (1 - k) + a / np.linalg.norm(a) * k
    f /= np.linalg.norm(f)
    u = u - f * (f @ u)
    return o, f, u / np.linalg.norm(u)


def mouth(t):
    """between its open jaws (canvas)"""
    o, f, u = head(t)
    f = f + np.array([0, -.30, 0])                                            # b_wyrm.py turns the face a little our way
    f /= np.linalg.norm(f)
    p = o + (f * .84 - (u - f * (f @ u)) * .40) * HEAD
    return np.array([p[0], -p[2]])


def mood(t):
    """(jaw, glow) of the dragon at time t of the clip"""
    if t < 1.75:
        e = 1 + .8 * math.exp(-((t - .81) / .08) ** 2) + sum(1.1 * math.exp(-((t - h) / .05) ** 2) for h in HIT[:2])
        return .30 + .5 * math.exp(-((t - .81) / .10) ** 2), .8 * e
    if t < 2.15:
        on = smooth(clamp((t - 1.755) / .05)) * (1 - smooth(prog(t, 2.06, 2.16)))
        return .3 + .7 * on, .95 + .5 * on
    if t < HIT[-1]:
        fall = smooth(prog(t, 2.71, 2.85))
        return .25 + .6 * fall, .9 + .9 * fall
    return .9, 1 + math.exp(-((t - HIT[-1]) / .055) ** 2)


def width(u):
    return TAIL + (NECK - TAIL) * np.clip(1 - u, 0, 1) ** .62 * np.clip(.80 + u * 3.2, 0, 1)


def puff(L, x, y, r, e, seed, t):
    """a scrap of cloud"""
    with part(L, [(x, y)], r * 1.5) as q:
        if q:
            X, Y = (q.X - x) / r, (q.Y - y) / (r * .62)
            n = sample('cloud', q.X / 90 + seed * .3, q.Y / 60 + seed * .7 - t * .1, 3)
            m = sstep(1.25, .35, np.hypot(X, Y) + (n - .5) * 1.5)
            lit = np.clip(.5 - Y * .5 + (n - .5), 0, 1)
            q.cover(m * e, NAVY * .5 + SKY * (.16 + .55 * lit)[..., None] + PEARL * (.22 * lit ** 2)[..., None])


def dragon(B, L, t, job):
    """the rendered dragon, what is behind him on B; light and water torn off it"""
    if t >= UNDER:
        return
    p, u = spine(t)
    wet = t < 1.0                                                             # it is still coming up out of the water behind him
    line = 3 if t > 2.70 else 400                                              # it goes into the ground only with the slam
    ground = lambda C: np.clip(((-11 if wet and C is B else line) - C.Y) * .8, 0, 1)
    for i in range(3):                                                        # ropes of river water wound round the body
        k = np.linspace(0, 1, len(p))
        a = k * 21 - t * 19 + i * 2.1
        n = np.gradient(p[:, :2], axis=0)
        n = np.stack([-n[:, 1], n[:, 0]], 1) / (np.hypot(n[:, 0], n[:, 1])[:, None] + 1e-6)
        q = p[:, :2] + n * (np.sin(a) * (25 + 4 * i) * K * np.sin(np.pi * np.clip(k * .92 + .06, 0, 1)) ** .6)[:, None]
        w = 2.7 * np.sin(np.pi * np.clip(k * .94 + .04, 0, 1)) ** .8 * np.clip(((-8 if wet else line) - q[:, 1]) * .3 + (p[:, 2] > 0) * 9 * wet, 0, 1)
        far = np.cos(a) < 0
        for C, on in ((B, p[:, 2] <= 0), (L, p[:, 2] > 0)):
            if (on & far).sum() > 3:
                strands(C, q, w * (on & far), t, WATER, i + 2, .24, 1.0, .7)
    for C, side in ((B, 'far'), (L, 'near')):
        render(C, f'bailong-wyrm-{job}-{side}', t, gain=1.45, mask=ground(C), deep=.13)
    out = np.flatnonzero((p[:, 1] > -11) & (p[:, 2] < 0)) if wet else ()
    if len(out) and out[0] > 0:                                               # the water it brings up with it
        x, y = float(p[out[0], 0]), -13.0
        for i in range(9):
            k = np.linspace(0, 1, 22)
            a = math.tau * i / 9 + .3
            h = 24 + 12 * math.sin(i * 2.4 + t * 17)
            q = np.stack([x + math.cos(a) * (16 + 30 * k ** 1.2), y + math.sin(a) * 7 - np.sin(k * 2.75) * h], 1)
            silk(B, q, 5.0 * np.sin(np.pi * np.clip(k * .85 + .10, 0, 1)) ** .7, t, WATER, i + 3, .10, 1.2, 1.0)
        shock(B, x, y, 26 + 6 * math.sin(t * 19), 7, .9, t, RIVER, FLAT, 5)


_r = random.Random(4)
CLOUD = [(_r.uniform(.05, .98), _r.uniform(-26, 26), _r.uniform(-14, 18), _r.uniform(9, 24), i) for i in range(26)]


def clouds(B, L, t, e):
    p, u = spine(t)
    for k, dx, dy, r, i in CLOUD:
        j = int(k * len(p) * .9)
        if j < len(p) - 1 and p[j, 1] < (-4 if t > 1 or p[j, 2] > 0 else -30):
            C = L if p[j, 2] > .1 else B
            puff(C, p[j, 0] + dx, p[j, 1] + dy, r, .62 * e, i, t)


def pool(L, t, r, e, alpha):
    """the ground he stands on: a whirl of deep water"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    lim = r * (1 + .10 * (sample('cloud', th * 3, np.float32(t * .2), 5) - .5))
    m = np.clip((lim - rho) / 9, 0, 1) * alpha
    n = sample('ridge', th * 3 + 1.1 * np.log(rho / 40 + .3) - t * 1.3, rho / 210, 5)
    L.cover(m * .80, INK * .8 + NAVY * (.35 + .9 * n)[..., None])
    L.add(heat((m * n ** 2.2 * 1.15 + np.exp(-((rho - lim + 4) / 3.5) ** 2) * alpha * (.25 + .8 * n)) * e, RIVER))


def charge(ts, px=1.25):
    """origin = his feet, the clock of the clip"""
    sp = Spray(90, 4, (60, 300), (.25, .55), a=(-math.pi, 0), born=(.06, .16), grav=300, flat=1.1, spread=(60, 8))
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(20, 82), r.uniform(.05, .95), r.uniform(.3, .6), r.uniform(80, 210), r.uniform(.8, 1.9)) for _ in range(110)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        k = out3(clamp(t / .30))
        out = 1 - smooth(prog(t, 1.45, 1.80))
        pool(B, t, 86 * k * (1 + .15 * smooth(prog(t, .9, 1.2))), 1, out)
        z = clamp((t - .05) / .4)
        shock(B, 0, 0, 14 + 96 * out3(z), 15 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, RIVER, FLAT, 3)
        for a, R, b, lf, v, s in mot:                                         # drops lifted off the ground
            q = (t - b) / lf
            if 0 < q < 1:
                C = L if math.sin(a) > 0 else B
                X, Y = math.cos(a + q) * R, math.sin(a + q) * R * FLAT - v * q
                C.add(heat(np.exp(-(((C.X - X) / s) ** 2 + ((C.Y - Y) / (s * 2.4)) ** 2)) * 1.6 * math.sin(math.pi * q) ** .7 * out, RIVER))
        clouds(B, L, t, 1)
        dragon(B, L, t, 'charge')
        for i, h in enumerate(HIT[:2]):                                       # the spear goes round: two rings of river light
            z = clamp((t - h + .06) / .30)
            if 0 < z < 1:
                for C, s in ((B, -1), (L, 1)):
                    rho, th = np.hypot(C.X, (C.Y + 40) / .36), np.arctan2((C.Y + 40) / .36, C.X)
                    n = sample('ridge', th / TAU * 2 - t * 2, rho / 160, 5 + i)
                    q = (74 + 46 * out3(z) - rho) / (20 * (1 - z) + 3)
                    w = np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.5), np.exp(np.minimum(q, 0) * 12)) * (.3 + 1.5 * n ** 1.4) * ((C.Y + 40) * s > 0)
                    C.cover(np.clip(w, 0, 1) * (1 - z) * .5, NAVY)
                    C.add(heat(w * 1.9 * (1 - z) ** 1.3, RIVER))
                flare(L, 78, -36, 130, 1.5 * math.exp(-((t - h) / .035) ** 2), RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0), RIVER, 1.7)
        yield B, L


def breath(ts, px=1.25):
    """it breathes on whoever stands before him: hits at 1.81 and 2.03"""
    sp = Spray(150, 7, (80, 380), (.18, .45), a=(-2.8, .4), born=(1.80, 2.08), grav=260, flat=1, spread=(16, 10))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        on = smooth(clamp((t - 1.755) / .05)) * (1 - smooth(prog(t, 2.06, 2.16)))
        clouds(B, L, t, 1)
        dragon(B, L, t, 'breath')
        m, to = mouth(t), PREY
        if on > .02:
            d = to - m
            ln = float(np.hypot(*d))
            d /= ln
            reach = clamp((t - 1.755) / .055) * 1.04
            for C, g, wd in ((B, .8, 1.25), (L, 1.0, 1.0)):
                u = ((C.X - m[0]) * d[0] + (C.Y - m[1]) * d[1]) / ln
                w = (3 + 30 * np.clip(u, 0, 1.1) ** .8) * wd
                q = (-(C.X - m[0]) * d[1] + (C.Y - m[1]) * d[0]) / w + .35 * (sample('cloud', u * .9 - t * 3.2, np.float32(.4) + 0 * u, 3) - .5)
                n = sample('ridge', u * 1.1 - t * 3.4, q * .32 + .3, 6)
                f = sample('fine', u * 1.6 - t * 4.2, q * .5, 4)
                a = np.exp(-(np.abs(q) * 1.05) ** 3) * (u > 0) * sstep(reach + .02, reach - .08, u) * on
                C.cover(a * .75 * g, NAVY * .8 + BLUE * .25)
                C.add(heat(a * (.25 + 1.6 * n ** 1.5 + .7 * f ** 2 + np.exp(-(q / .22) ** 2) * 1.7 * np.clip(1.2 - u, 0, 1)) * g * 1.15, RIVER))
            p = np.exp(-(((L.X - m[0]) / 7.5) ** 2 + ((L.Y - m[1]) / 7.5) ** 2))
            L.add(heat(p * 2.4 * on, RIVER))
        for i, h in enumerate(HIT[2:4]):
            z = clamp((t - h) / .30)
            if t > h and z < 1:
                shock(L, to[0], 0, 14 + 74 * out3(z), 15 * (1 - z) + 2, 1.9 * (1 - z) ** 1.4, t, RIVER, FLAT, 5 + i)
                rays(L, to[0], to[1], 96, 1.3 * (1 - z) ** 2.2, t, RIVER, 4 + i, .9, inner=.12)
            flare(L, to[0], to[1], 150, 1.8 * math.exp(-((t - h) / .035) ** 2), RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t, *to), RIVER, 1.9)
        yield B, L


def climb(ts, px=1.25):
    """round him once more, up over the sky and down"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        fall = smooth(prog(t, 2.71, 2.85))
        clouds(B, L, t, 1 - .5 * fall)
        dragon(B, L, t, 'climb')
        if fall > 0:                                                          # the air splits before it
            x, y, _ = nose(t)
            v = heading(t)
            v = v / (np.hypot(*v) + 1e-6)
            for s in (-1, 1):
                k = np.linspace(0, 1, 24)
                q = np.array([x, y]) + v * 9 + np.outer(-k * 150, v) + np.outer(s * (4 + 40 * k ** .7), [-v[1], v[0]])
                it = [(*q[i], *q[i + 1], 2.4 * (1 - k[i]), .8 * (1 - k[i])) for i in range(23)]
                sparks(L, it, RIVER, 1.5 * fall)
        yield B, L


_r = random.Random(12)
SLABS = []                                                                    # the ground stands up in splinters: angle, distance, height, half width, lean, kind
for _i in range(26):
    _a = TAU * _i / 26 + _r.uniform(-.10, .10)
    SLABS.append((_a, _r.uniform(48, 104), _r.uniform(26, 74) * (1.15 if math.sin(_a) < 0 else .62), _r.uniform(6, 13), _r.uniform(.30, .75), _i))
SECOND = .17                                                                  # the rest of the dragon goes off under the first blast


def slabs(B, L, q, out):
    """what the blast lifts out of the ground"""
    for C, side in ((B, 'far'), (L, 'near')):
        render(C, f'bailong-ground-{side}', q, min(1, out * 2.2), .95, dx=float(SLAM[0]), deep=.10)


def dome(B, L, q, r, e, seed):
    """the front of the blast: a shell of pressed air standing on the ground"""
    if e <= .01:
        return
    sx = float(SLAM[0])
    X, Y = (L.X - sx) / r, L.Y / (r * .86)
    rho = np.hypot(X, Y)
    th = np.arctan2(Y, X) / TAU
    up = (L.Y < np.sqrt(np.clip(1 - X ** 2, 0, 1)) * r * FLAT)
    n = sample('ridge', th * 4, rho * .7 - q * 2, seed)
    shell = np.where(rho < 1, np.exp(-(1 - rho) / .10), np.exp(-(rho - 1) / .008)) * up
    L.cover(shell * min(1, e) * .30, BLUE * .4 + SKY * .2)
    L.add(heat(shell * (.35 + 1.5 * n ** 1.5) * e + np.exp(-((rho - .985) / .012) ** 2) * up * 1.0 * e, RIVER))


def slam(ts, px=1.25):
    """the spear is in the ground at 2.855, the dragon goes in after it, and all of it comes back out as one blast"""
    H0, sx = HIT[-1], float(SLAM[0])
    sp = Spray(300, 5, (160, 860), (.25, .80), a=(-math.pi * 1.02, .02 * math.pi), born=(H0, H0 + .05), grav=560, flat=1.05, spread=(26, 6))
    sp2 = Spray(260, 6, (120, 720), (.30, .75), a=(-math.pi * 1.02, .02 * math.pi), born=(H0 + SECOND, H0 + SECOND + .06), grav=420, flat=1.15, spread=(60, 14))
    db = [Debris(34, 6, (200, 560), (2.4, 9), a=(-math.pi * .97, -math.pi * .03), born=(H0, H0 + .04), spread=80, grav=420), Debris(26, 7, (260, 640), (2, 7), a=(-math.pi * .85, -math.pi * .15), born=(H0 + SECOND, H0 + SECOND + .04), spread=90, grav=420)]
    r = random.Random(7)
    ember = [(r.uniform(-190, 170), r.uniform(-250, -70), r.uniform(.34, .72), r.uniform(.28, .5), r.uniform(20, 80), r.uniform(.8, 2.0), r.uniform(0, TAU)) for _ in range(140)]

    def feed(f, t):
        q = t - H0
        for b, lf, rx, ry, vy, k in ((0, .07, 52, 30, 420, 11), (SECOND, .10, 84, 46, 520, 8)):
            if b <= q < b + lf:
                w = .55 + .9 * sample('cloud', f.X / 90 + q * 6, f.Y / 70, 6)      # it comes out in lumps
                m = np.clip(np.exp(-(((f.X - sx) / rx) ** 2 + ((f.Y + ry * .6) / ry) ** 2)) * w, 0, 1)
                f.splat(m, .50, 2.3, (f.X - sx) * k, -vy * (.35 + .8 * w) * (1 - .4 * np.clip(np.abs(f.X - sx) / rx, 0, 1)))
    sm = Sim(Fluid(*BOX, res=1.0, swirl=13, rise=300, cool=1.9, fade=1.3, churn=1500, seed=4), feed, t0=H0 - 1 / 90)
    roll = [(r.uniform(0, TAU), r.uniform(.75, 1.15), r.uniform(20, 38), r.uniform(-5, 7), r.uniform(0, .09), i) for i in range(34)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        q = t - H0
        out, air = 1 - smooth(prog(q, .60, 1.0)), (1 - smooth(prog(q, .32, .68))) ** 1.4
        hit, hit2 = math.exp(-(q / .055) ** 2), math.exp(-((q - SECOND) / .055) ** 2)
        fl = sm.to(t)
        X, Y = B.X - sx, B.Y / FLAT                                           # the ground: a crater full of light
        rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
        R = 24 + 96 * out3(clamp(q / .12)) + 34 * out3(clamp((q - SECOND) / .14))
        lim = R * (1 + .22 * (sample('cloud', th * 3, np.float32(.4), 5) - .5))
        n = sample('ridge', th * 3 - q * .3, rho / 150 - q * 1.1, 5)
        m = np.clip((lim - rho) / 10, 0, 1) * out
        B.cover(m * .88, INK * .8 + NAVY * (.25 + .7 * n)[..., None])
        B.add(heat(m * (n ** 2.0 * 1.1 + np.exp(-(rho / 46) ** 2) * (1.0 + 1.4 * hit2)) + np.exp(-((rho - lim + 3) / 3.4) ** 2) * out * (.3 + .8 * n), RIVER))
        cracks(B, sx, 0, 178, clamp(q / .16), 1.7 * out, RIVER, 5, 14, dark=out)
        slabs(B, L, q, out)
        big = 1 - smooth(prog(q, .30, .62))                                   # the pillar
        if big > 0:
            wd = (13 + 26 * out3(clamp(q / .10)) + 20 * out3(clamp((q - SECOND) / .10))) * (1 + .9 * np.exp((B.Y + 4) / 22) * (B.Y < 4)) * (.35 + .65 * big)
            c = sample('fine', (B.X - sx) / 70 + 3, B.Y / 170 + t * 3.2, 6)
            nn = sample('ridge', (B.X - sx) / 80, B.Y / 220 + t * 3.0, 4)
            hgt = 400 * out3(clamp((q + .02) / .09))
            sky = sstep(-350, -215, B.Y)
            a = np.exp(-(np.abs(B.X - sx) / wd) ** 2.6) * (B.Y < 5) * sstep(hgt + 10, hgt - 90, -B.Y + 70 * (c - .5)) * big * sky
            B.cover(a * .80, NAVY * .8 + BLUE * .35)
            B.add(heat(a * (.55 + 1.5 * nn ** 1.4 + .9 * c ** 2 + 1.3 * np.exp(-((B.X - sx) / (wd * .32)) ** 2)), RIVER))
            for i in range(5):                                                # rings of pressed air run up it
                z = clamp((q - .03 - .055 * i) / .30)
                if 0 < z < 1:
                    y, rr = -34 - 62 * i - 20 * z, (30 + 9 * i) + (78 - 7 * i) * out3(z)
                    for C, sgn in ((B, -1), (L, 1)):
                        D = HD(*BOX, px)
                        shock(D, sx, y, rr, 15 * (1 - z) + 2.5, 2.3 * (1 - z) ** 1.2, t, RIVER, FLAT * .8, 5 + i)
                        half = ((C.Y - y) * sgn > 0)[..., None]
                        C.light += D.light * half
        for a, d, rr, dy, b, i in sorted(roll, key=lambda q_: math.sin(q_[0])):   # dust rolls out along the ground
            z = clamp((q - .02 - b) / .62)
            if 0 < z < 1:
                D = 26 + 150 * d * out3(z)
                puff(L if math.sin(a) > .05 else B, sx + math.cos(a) * D, math.sin(a) * D * FLAT - 8 - 22 * z + dy, rr * (.45 + .85 * out3(z)), .85 * (1 - z) ** 1.1 * min(1, z * 9), i, t)
        smoke(B, fl, NAVY * .55, BLUE * .42 + SKY * .34, .86 * air, 1 + 1.4 * hit + 1.6 * hit2, 1.0)
        fire(B, fl, RIVER, 1.9 * air, t, 1.15, NAVY * .8 + BLUE * .15) if air > .02 else None
        rays(B, sx, -30, 270, 2.0 * (1 - prog(q, 0, .16)) ** 2 * (q > -.01), t, RIVER, 6, inner=.06)
        rays(B, sx, -64, 290, 2.0 * (1 - prog(q, SECOND, SECOND + .26)) ** 2 * (q > SECOND - .01), t + 2, RIVER, 9, inner=.08)
        if q < .30:
            dragon(B, L, t, 'slam')
        for b, s_, e in ((0, 1.0, 1.35), (SECOND, 1.22, 1.6)):
            z = clamp((q - b) / .26)
            if 0 < z < 1:
                dome(B, L, q, 34 + 188 * s_ * out3(z), e * (1 - z) ** 1.4, 4)
        for i in range(4):                                                    # rings over the ground
            z = clamp((q - .085 * i) / .40)
            if 0 < z < 1:
                shock(L, sx, 0, 24 + 200 * out3(z), 24 * (1 - z) + 2, 2.1 * (1 - z) ** 1.3, t, RIVER, FLAT, 3 + i)
        if .02 < q < .50:                                                     # lightning walks out of the crater
            rr = random.Random(int(q * 24))
            for i in range(4):
                a = rr.uniform(0, TAU)
                d = rr.uniform(90, 178)
                lightning(L if math.sin(a) > 0 else B, (sx + math.cos(a) * 26, math.sin(a) * 26 * FLAT - 10), (sx + math.cos(a) * d, math.sin(a) * d * FLAT), rr, 26, .85 * (1 - prog(q, .3, .5)), RIVER, 1.0, 2)
        flare(L, sx, -16, 330, 2.7 * hit, RIVER, (0, math.pi / 2))
        flare(L, sx, -58, 380, 2.6 * hit2, RIVER, (0, math.pi / 2, math.pi / 4, -math.pi / 4))
        for d in db:
            kit.rocks(L, d.at(t, sx, 0, 12, (H0 + .55, H0 + .95), .3), .55, SKY * 1.7, key_from=(sx, -30, 40), albedo=(.12, .15, .20))
        sparks(L, sp.at(t, sx, -6), RIVER, 2.1)
        sparks(L, sp2.at(t, sx, -30), RIVER, 2.1)
        for x, y, b, lf, v, s, ph in ember:                                   # light comes down like snow
            u = (q - b) / lf
            if 0 < u < 1:
                C = L if s > 1.3 else B
                C.add(heat(np.exp(-(((C.X - sx - x - 8 * math.sin(ph + u * 5)) ** 2 + (C.Y - y - v * u) ** 2) / s ** 2)) * 1.8 * math.sin(math.pi * u) ** .7, RIVER))
        yield B, L


S = lambda a, b, d=1 / 30: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-ult-charge9': dict(fn=charge, ts=S(0, 1.75, 1.75 / 60), ms=1750 / 60, split=True),
    'bailong-ult-breath9': dict(fn=breath, ts=S(1.75, 2.15, 1 / 40), ms=25, split=True),
    'bailong-ult-climb9': dict(fn=climb, ts=S(2.15, 2.85, 1 / 40), ms=25, split=True),
    'bailong-ult-slam9': dict(fn=slam, ts=S(2.85, 3.85, 1 / 30), ms=1000 / 30, split=True),
}
