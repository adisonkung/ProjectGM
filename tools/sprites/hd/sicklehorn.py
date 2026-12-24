"""Sicklehorn, F13, a stag whose antlers have grown into sickles. Moon Snare — a horned moon fills between his antlers while threads of light spread
through the soil; under every hero he looked at six horns come up and close over him, threads spun from tip to tip, and hold for as long
as the root lasts. Crescent Gore — he drops his head and charges without moving: antlers three
lanes wide run under the turf behind a horned moon of light, and their tines break out one after another, every one a sickle."""
import math
import random

import cv2
import numpy as np

import kit
from extra import cover, window
from kit import (TAU, Debris, Spray, clamp, curve, flare, from_height, heat, hexc, out3, prog, relit, sample, shock, smooth, sparks, sstep, tube)
from titan import job

FL = .46
AQUA, TEAL, VIOLET, INK, ICE, PEARL = hexc('5ff5ff'), hexc('1a9fd6'), hexc('8a4dff'), hexc('0a0a26'), hexc('dcfdff'), hexc('f4f6ff')
GLOW = [(0, AQUA * 0), (.10, VIOLET * .16), (.32, VIOLET * .34 + TEAL * .22), (.70, TEAL * .9 + VIOLET * .35), (1.15, AQUA * 2.0), (1.9, AQUA * 2.4 + ICE * 2.0), (3.2, ICE * 8)]
HORN, BONE = hexc('4a3a5e') * .8, hexc('d6cbe0') * .92


class HD(kit.HD):
    burn = (.10, .12, .12)


# ------------------------------------------------------------------ a horned moon of moonstone
_M = {}


def crescent_sprite(thick):
    """a sickle of stone: both horns up, ground to an edge on the outside; normals, silhouette, (edge, veins)"""
    if thick not in _M:
        n = 420
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        X, Y = (x - n / 2) / (n * .46), (y - n / 2) / (n * .46)
        r1 = 1 - np.hypot(X, Y)                                             # inside the outer circle
        c, R = -.42 + .30 * thick, .98 - .40 * thick
        r2 = np.hypot(X, Y - c) - R                                          # outside the inner one
        d = np.minimum(r1, r2)
        A = np.clip(d * n * .46 + .5, 0, 1)
        # it is highest where the grinding of both sides meets, nearer to the inner side
        h = np.minimum(r1 * .85, r2 * 1.9)
        h = np.clip(h, 0, None) * n * .46
        ch = .6 * (sample('fine', X * .5, Y * .5, 3) - .5) * 3.0 + 2.6 * np.clip(sample('ridge', X * .45 + .3, Y * .45, 6) - .6, 0, 1)
        N = from_height(cv2.GaussianBlur((h + ch).astype(np.float32), (0, 0), 1.6))
        ed = np.exp(-np.maximum(r1, 0) / .022)
        v = np.clip(sample('ridge', X * .55, Y * .55, 9) - .62, 0, 1) * 2.4
        _M[thick] = N, A.astype(np.float32), np.dstack([ed, v]).astype(np.float32)
    return _M[thick]


def crescent(L, x, y, r, a, t, e=1.0, alpha=1.0, gone=0.0, thick=.5, sx=1.0, below=None, seed=1):
    """(x, y) = the middle of its outer circle; a = 0: horns up"""
    N, A, E = crescent_sprite(thick)
    n = A.shape[0]

    def f(nr, X, Y, q):
        lam = np.clip(nr[..., 0] * -.40 + nr[..., 1] * -.45 + nr[..., 2] * .72, 0, 1)
        sky = np.clip(nr[..., 2] * .5 + .5, 0, 1)
        g = .74 + .5 * sample('fine', X / 60, Y / 60, seed)
        hz = np.clip(.45 * nr[..., 2] - .3 * nr[..., 0] - .84 * nr[..., 1], 0, 1) ** 18
        c = (hexc('8f9fd6') * .8) * (sky * .42)[..., None] + PEARL * (.95 * lam ** 1.5)[..., None] + VIOLET * (.12 * (1 - sky))[..., None]
        c = c * g[..., None] + ICE * hz[..., None] * .8
        return c.astype(np.float32), heat((q[..., 0] * 1.5 + q[..., 1] * .85 + .05) * e, GLOW)

    def mask(X, Y):
        m = 1.0 if below is None else np.clip((below - Y) * L.k * .5 + .5, 0, 1)
        if gone > 0:
            m = m * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 70, Y / 70, seed))
        return m if not np.isscalar(m) else np.ones_like(X)
    relit(L, N, A, x, y, r / (n * .46), a, f, alpha, sx=sx, mask=mask, extra=E)


def threads(L, seed, reach, u, e, t, n=11, stops=GLOW, width=1.0):
    """fungus threads running through the soil: soft, winding, forking; u = how far"""
    r = random.Random(seed)
    it = []
    for i in range(n):
        a = TAU * (i + r.uniform(-.3, .3)) / n
        ln = reach * r.uniform(.6, 1.05)
        for f in range(3):
            if f:
                a0, b0 = a + r.uniform(-.7, .7), r.uniform(.25, .6)
            else:
                a0, b0 = a, 0.0
            px = py = 0.0
            aa, wob = a, r.uniform(0, TAU)
            m = 22
            for j in range(m):
                q = j / m
                if q > b0:
                    aa = a0 + .42 * math.sin(q * 9 + wob)
                nx, ny = px + math.cos(aa) * ln / m, py + math.sin(aa) * ln / m
                if b0 <= q and q < u * 1.05:
                    k = min(1, (u * 1.05 - q) * 6)
                    flow = .55 + .45 * math.cos((q * 2.2 - t * 1.4 + i * .37) * TAU)
                    it.append((px, py * FL, nx, ny * FL, width * (1.5 if f == 0 else .9) * (1 - .6 * q), k * flow * (1 - q) ** .5))
                px, py = nx, ny
    m = L.streaks(it)
    L.cover(L.blur(m, 1.5) * 1.2, INK, .5 * min(1, e))
    L.add(heat((m * 1.2 + L.blur(m, 2.2) * .8) * e, stops))


def cap(L, x, foot, h, w, e, seed=1):
    """a small shining mushroom"""
    if h < 1.5:
        return
    sl = window(L, (x - w * 1.3, foot - h - w), (x + w * 1.3, foot + 2))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - foot
    stem = np.clip((w * .16 - np.abs(X - .8 * np.sin(Y / 5 + seed))) * L.k + .5, 0, 1) * (Y < 0) * (Y > -h)
    cover(L, sl, stem, ICE * .42)
    v = (-Y - h) / (w * .78)
    q = np.sqrt(np.clip(1 - np.clip(v, 0, 1) ** 2, 0, 1)) * w
    m = np.clip((q - np.abs(X)) * L.k + .5, 0, 1) * np.clip((v + .10 * (1 - (X / w) ** 2)) * w * L.k + .5, 0, 1) * (v < 1)
    cover(L, sl, m, TEAL * (.35 + .5 * np.clip(v - X / w * .4, 0, 1))[..., None] + VIOLET * .10)
    L.light[sl] += heat((m * (.35 + .8 * np.exp(-np.maximum(v, 0) / .22)) + np.exp(-((X / (w * 1.2)) ** 2 + ((Y + h * .8) / (w * .9)) ** 2)) * .25) * e, GLOW)


CAPS = [(random.Random(40 + i).uniform(0, TAU), random.Random(80 + i).uniform(40, 118), 5 + 8 * random.Random(120 + i).random(), 4 + 4.5 * random.Random(160 + i).random(), .2 + 1.1 * random.Random(200 + i).random()) for i in range(26)]
HX, HY = 24, -104                                                            # between the antlers while he lifts his head


def moonrise(ts, px=1.5):
    """origin = his feet, 1.8 s"""
    r = random.Random(5)
    lf = [(r.uniform(0, TAU), r.uniform(60, 130), r.uniform(0, 1.35), r.uniform(.35, .6), r.uniform(.5, 1.3), r.uniform(.4, 1.3)) for _ in range(120)]
    for t in ts:
        B, L = HD(340, 260, 170, 205, px), HD(340, 260, 170, 205, px)
        k = smooth(clamp(t / 1.6))
        last = smooth(prog(t, 1.45, 1.78))
        g = sample('cloud', B.X / 170 - t * .1, B.Y / 60, 4)
        rho = np.hypot(B.X, B.Y / FL)
        B.cover(np.exp(-(rho / 128) ** 2) * k * (.35 + .5 * g), INK, .62)
        threads(B, 5, 142, out3(clamp(t / 1.3)), .55 + .6 * k, t)
        for a, q, h, w, b in sorted(CAPS, key=lambda c: math.sin(c[0])):
            u = out3(clamp((t - b) / .35))
            y = math.sin(a) * q * FL
            cap(L if y > 4 else B, math.cos(a) * q, y, h * u, w * (.5 + .5 * u), .8 + .5 * math.sin(t * 4 + a * 5), int(a * 10))
        # night round the horns, and the moon in it
        dx, dy = B.X - HX, B.Y - HY
        rr = np.hypot(dx, dy)
        n = sample('cloud', np.arctan2(dy, dx) / TAU * 2 + t * .1, rr / 200 - t * .1, 6)
        B.cover(np.exp(-(rr / 62) ** 2) * sstep(.2, .7, n + .4 * np.exp(-(rr / 40) ** 2)) * k, INK + VIOLET * (.10 * n)[..., None], .85)
        B.add(heat(np.exp(-(rr / 58) ** 2) * (.30 * k + .5 * last), GLOW))
        crescent(B, HX, HY, 42 * (.35 + .65 * out3(clamp(t / .9))), .10 * math.sin(t * 2), t, (.5 + .6 * k + 1.0 * last), clamp(t / .35), 1 - clamp(t / .7 + .1), .5)
        it = []
        for a, q0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (HX + math.cos(a + bend * u) * q0 * (1 - u) ** .8, HY + math.sin(a + bend * u) * q0 * (1 - u) ** .8)
                it.append((*f(max(0, z - .07)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it[::2], GLOW, 1.1)
        sparks(B, it[1::2], GLOW, 1.2)
        flare(L, HX, HY + 26, 110 * (.4 + .6 * last), 1.1 * last, GLOW, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ the snare
HORNS = [(-1, -34, -11, 92, 0), (1, 34, -11, 92, 1), (-1, -16, -19, 104, 2), (1, 16, -19, 104, 3), (-1, -36, 12, 66, 4), (1, 36, 12, 66, 5)]


def bone(L, y, h):
    """dark where it leaves the ground, bone further up"""
    z = sstep(.02, .62, (y - L.Y) / h + .10 * (sample('fine', L.X / 60, L.Y / 60, 4) - .5))[..., None]
    return HORN * (1 - z) + BONE * z


def horn(L, side, x, y, h, i, up, sway, e, gone=0.0, drop=0.0):
    """one sickle of antler: out of the ground, out, and over"""
    if up <= .03:
        return None
    hh = h * (1 - .1 * drop)
    p = curve([(x, y + 3), (x + side * 11, y - hh * .30), (x + side * 10, y - hh * .64), (x - side * 5, y - hh * .92), (x - side * abs(x) * (.78 if h > 80 else .42), y - hh * (1.02 if h > 80 else 1.10))], 46)
    n = max(4, int(46 * clamp(up)))
    p = p[:n].copy()
    k = np.linspace(0, 1, 46)[:n]
    p[:, 0] += side * (sway * 3 * k ** 2 + 24 * drop * k ** 1.6)
    p[:, 1] += 26 * drop * k ** 1.5
    w = (8.2 if h > 80 else 7.4) * (1 - k) ** .62 * (1 + .06 * np.sin(k * 60)) + .35
    m = np.clip((y + 3 - L.Y) * L.k * .5 + .5, 0, 1)
    if gone > 0:
        m = m * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', L.X / 70, L.Y / 70, 3 + i))
    q = tube(L, p, w, bone(L, y, hh), ICE * .10, (0, -20), np.array([.95, .90, 1.15]), 11 + i, .8, .9, None, None, m)
    if q is not None:
        u, v, a = q
        L.add(heat(a * (np.exp(-((v * side - .72) / .20) ** 2) * (.05 + .95 * sstep(.25, .9, u)) + .62 * sstep(.80, 1.0, u)) * e, GLOW))   # its inner side is ground sharp and shines
    return p[-1]


def snare(mode, T0=1.5):
    def fn(ts, px=2.0):
        r = random.Random(6)
        mo = [(r.uniform(-34, 34), r.uniform(-8, 14), r.random(), r.uniform(40, 84), r.uniform(.4, 1.2)) for _ in range(22)]
        sp = Spray(70, 4, (60, 280), (.2, .5), a=(-math.pi, 0), born=(0, .10), grav=140, spread=(34, 10))
        for t in ts:
            B, L = HD(180, 170, 90, 135, px), HD(180, 170, 90, 135, px)
            on, off = mode == 'on', mode == 'off'
            ph = t / T0
            gone = smooth(prog(t, .12, .52)) if off else 0.0
            e = (.85 + .25 * math.cos(ph * TAU)) if mode == 'hold' else (.95 + 1.2 * math.exp(-((t - .26) / .08) ** 2)) if on else (1 + 1.2 * math.exp(-t * 9)) * (1 - gone)
            up = out3(clamp(t / .20)) if on else 1.0
            rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
            z = sample('ridge', th * 3 + ph, rho / 170, 5)
            B.cover(np.exp(-(rho / 46) ** 2) * min(1, up * 1.4) * (1 - gone), INK, .72)
            threads(B, 9, 62, 1.0 if not on else out3(clamp(t / .28)), .9 * e, ph * (1 / 1.4), 9)
            B.add(heat((np.exp(-((rho - 45) / 2.6) ** 2) * (.35 + 1.1 * z)) * e * up, GLOW))
            tips = {}
            for s, x, y, h, i in HORNS:
                sw = math.sin(ph * TAU + i) if mode == 'hold' else 0
                tips[i] = horn(L if y > 0 else B, s, x, y, h, i, up * (1 if h > 80 else clamp((t - .05) / .15 + .0) if on else 1), sw, e, gone, gone)
            spin = clamp((t - .16) / .20) if on else 1.0
            if spin > 0 and gone < .7:                                       # threads from tip to tip, sagging, with a drop of light in each
                pairs = ((0, 1), (2, 3), (0, 3), (2, 1), (0, 4), (1, 5), (4, 1), (5, 0))
                it = []
                for j, (a, b) in enumerate(pairs):
                    if tips.get(a) is None or tips.get(b) is None:
                        continue
                    q = np.linspace(0, 1, 16)[:, None]
                    p = tips[a] * (1 - q) + tips[b] * q
                    p[:, 1] += np.sin(q[:, 0] * math.pi) * (7 + 3 * (j % 3) + 1.4 * math.sin(ph * TAU + j))
                    m = max(2, int(16 * spin))
                    it += [(*p[i], *p[i + 1], .75, .62 * (1 - gone)) for i in range(m - 1)]
                    c = (ph + j * .13) % 1 if mode == 'hold' else .5
                    d = p[int(c * 15)]
                    it.append((*d, d[0] + .1, d[1], 2.2, math.sin(math.pi * c) * (1 - gone)))
                g = L.streaks(it)
                L.add(heat((g * 1.2 + L.blur(g, 1.8) * .7) * e, GLOW))
            for i in range(9):
                a = TAU * i / 9 + .3
                x, y = math.cos(a) * (44 + 6 * (i % 2)), math.sin(a) * (44 + 6 * (i % 2)) * FL
                u = (out3(clamp((t - .08 - .02 * i) / .2)) if on else 1.0) * (1 - gone)
                cap(L if y > 2 else B, x, y, (7 + 3 * (i % 3)) * u, (4.2 + 1.2 * (i % 2)) * (.4 + .6 * u), e * .9, i)
            it = []
            for x, y, b, h, w in mo:
                q = (b + ph) % 1
                it.append((x + 4 * math.sin(q * 6 + x), y - h * q, x + 4 * math.sin(q * 6.2 + x), y - h * q - 1.6, w, math.sin(math.pi * q) * (.8 if mode == 'hold' else clamp(t * 4) if on else 1 - gone)))
            sparks(L, it, GLOW, 1.4)
            if on:
                sparks(L, sp.at(t, 0, -4), GLOW, 1.8)
                q = clamp((t - .02) / .34)
                if 0 < q < 1:
                    shock(B, 0, 0, 14 + 52 * out3(q), 11 * (1 - q) + 2, 1.7 * (1 - q), t, GLOW, FL, 5)
                flare(L, 0, -84, 70, 1.1 * math.exp(-((t - .22) / .06) ** 2), GLOW, (0, math.pi / 2))
            if off:
                sparks(L, sp.at(t, 0, -46), GLOW, 1.5)
            yield B, L
    return fn


# ------------------------------------------------------------------ Crescent Gore
def lower(ts, px=1.5):
    """origin = his feet, 1 s: he scrapes the ground; the light runs down his antlers to their points"""
    r = random.Random(3)
    lf = [(r.uniform(0, TAU), r.uniform(60, 120), r.uniform(0, .7), r.uniform(.22, .4), r.uniform(.4, 1.2)) for _ in range(70)]
    gr = [(r.uniform(-60, -8), r.uniform(-6, 12), r.uniform(0, .8), r.uniform(.25, .5), r.uniform(-130, -40), r.uniform(-120, -30), r.uniform(1, 2.6), r.randrange(6), r.random()) for _ in range(26)]
    for t in ts:
        B, L = HD(300, 210, 150, 150, px), HD(300, 210, 150, 150, px)
        k = smooth(t)
        X0, Y0 = 34 + 14 * k, -96 + 62 * k                                  # his antlers come down
        threads(B, 7, 96, out3(k), .7 * k, t, 9)
        rho = np.hypot(B.X - X0, B.Y - Y0)
        B.add(heat(np.exp(-(rho / 54) ** 2) * .34 * k, GLOW))
        crescent(B, X0, Y0, 30 + 8 * k, 1.25 + .45 * k, t, .6 + 1.0 * k, .85 * clamp(t / .3), 1 - clamp(t / .6 + .1), .42)
        it = []
        for a, q0, b, l, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (X0 + math.cos(a + u) * q0 * (1 - u) ** .8, Y0 + math.sin(a + u) * q0 * (1 - u) ** .8 * .8)
                it.append((*f(max(0, z - .08)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it, GLOW, 1.1)
        rk = [(x + vx * (t - b), y + vy * (t - b) + 260 * (t - b) ** 2, s, kd, (po + 2 * t) % 1, clamp((b + l - t) * 9), .1) for x, y, b, l, vx, vy, s, kd, po in gr if b < t < b + l]
        kit.rocks(L, rk, .6, AQUA, (0, 0, 30), albedo=(.13, .10, .08))
        flare(L, X0 + 22, Y0 + 14, 90 * k, 1.0 * smooth(prog(t, .7, .98)), GLOW, (0, math.pi / 2))
        yield B, L


# the antlers run under the turf; only their tines break out, in three lanes, one after another: x, y, height, when, small tines (where, side)
_r = random.Random(17)
TINES = []
for _l, _y in enumerate((-78, 0, 74)):
    for _j, _x in enumerate((-96, -34, 34, 100)):
        TINES.append((_x + _r.uniform(-9, 9) + 10 * (_l == 1), _y + _r.uniform(-7, 7), (72, 98, 116, 104)[_j] * _r.uniform(.92, 1.08) * (1 if _y <= 0 else .84), .012 + .034 * _j + .012 * _l, 40 + 4 * _l + _j))


def tine(L, q, t, e, gone=0.0):
    """a sickle of bone as tall as a man, hooked forward, with one or two smaller ones on its stem"""
    x, y, h, b, sd = q
    up = out3(clamp((t - b) / .11)) * (1 + .05 * math.exp(-((t - b - .13) / .03) ** 2))
    if up <= .04:
        return
    m = np.clip((y + 3 + 3 * (sample('fine', L.X / 50, np.float32(.3), sd) - .5) - L.Y) * L.k * .5 + .5, 0, 1)
    if gone > 0:
        m = m * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', L.X / 80, L.Y / 80, sd))
    col = bone(L, y, h * .8)
    hh = h * up

    def limb(p, w, g, i):
        k = np.linspace(0, 1, len(p))
        r = tube(L, p, w * (1 - k) ** .60 * (1 + .05 * np.sin(k * 46 + i)) + .3, col, ICE * .14, (x, y - h * .3), np.array([.98, .94, 1.16]), sd + i, .9, 1.0, None, None, m)
        if r is not None:
            u, v, a = r
            L.add(heat(a * (np.exp(-((v - .72) / .20) ** 2) * (.04 + .96 * sstep(.2, .9, u)) + .7 * sstep(.76, 1.0, u)) * e * g, GLOW))
    p = curve([(x - 4, y + 5), (x - 13, y - hh * .36), (x - 9, y - hh * .70), (x + hh * .15, y - hh * .97), (x + hh * .46, y - hh * .99)], 50)
    rg = random.Random(sd)
    for i, at in enumerate((.34, .56)[:1 + (h > 90)]):
        c = p[int(at * 49)]
        ln = h * rg.uniform(.24, .32) * clamp((up - .35) * 2)
        if ln > 3:
            sg = 1 if i == 0 else -1                                          # the lower one points forward, the upper one back
            limb(curve([c, (c[0] + sg * ln * .45, c[1] - ln * .02), (c[0] + sg * ln * .86, c[1] - ln * .26), (c[0] + sg * ln * 1.02, c[1] - ln * .62)], 24), 5.0, .9, 5 + i)
    limb(p, 10.5 if h > 90 else 9, 1.0, 0)


def gore(ts, px=1.25):
    """origin = the middle of the 3 x 3 cells, 1.15 s: antlers three lanes wide run under the turf and their tines break out"""
    sp = Spray(220, 4, (120, 600), (.25, .75), a=(-math.pi * .72, .1), size=(.25, .9), born=(0, .12), grav=300, spread=(90, 80))
    db = Debris(60, 7, (140, 440), (2.2, 7.5), a=(-math.pi * .7, -.1), spread=230, grav=460, born=(0, .10))
    r = random.Random(8)
    du = [(r.uniform(-120, 130), r.uniform(-190, 60), r.uniform(.4, 1.5), r.uniform(0, .4)) for _ in range(150)]
    for t in ts:
        B, L = HD(460, 400, 215, 262, px), HD(460, 400, 215, 262, px)
        gone = smooth(prog(t, .50, 1.05))
        g = sample('fine', B.X / 90, B.Y / 60, 4)
        for i, (y, b) in enumerate(((-74, .02), (0, 0), (74, .04))):         # what they plough up
            q = clamp((t - b) / .20)
            x = -130 + 268 * out3(q)
            u = (B.X + 130) / (x + 130 + 1e-3)
            f = np.exp(-((B.Y - y - 4 * np.sin(B.X / 26 + i)) / (9 * np.clip(u, 0, 1) ** .4 * np.clip((1.02 - u) * 5, 0, 1) ** .5 + .5)) ** 2) * (u > 0) * sstep(1.02, .84, u) * sstep(0, .12, u)
            B.cover(f * sstep(.10, .55, g + .25) * (1 - .9 * gone), hexc('171018'), .85)
            B.add(heat(f * (.10 + 1.2 * g ** 2.4) * (1.2 * math.exp(-t * 5) + .26 * (1 - gone)), GLOW))
        # the charge itself: a horned moon of light that runs before them, three lanes high
        w = clamp(t / .34)
        if w < 1:
            cx = -120 + 190 * out3(w)
            for j, (rr, e) in enumerate(((132, 1.0), (108, .6))):
                kit.arc(L if j == 0 else B, cx - 74 - 14 * j, -34, rr, math.radians(74), 2.6, 62 - 14 * j, 1.35 * e * (1 - w) ** .8, t, GLOW, (INK, VIOLET * .3), 5 + j, 1.0, 1, 1.0, 2.0, .5)
        for q in sorted(TINES, key=lambda q: q[1]):
            z = clamp((t - q[3]) / .30)
            if 0 < z < 1:                                                    # turf bursts round each of them
                rho = np.hypot(B.X - q[0], (B.Y - q[1]) / FL)
                B.add(heat(np.exp(-(rho / (14 + 26 * z)) ** 2) * 1.0 * (1 - z) ** 1.5, GLOW))
            tine(B if q[1] <= 8 else L, q, t, .60 + 1.1 * math.exp(-max(0, t - q[3]) * 7), smooth(clamp(gone * 1.25 - .02 * (q[4] % 4))))
        for i, y in enumerate((-60, 56)):
            z = clamp((t - .05) / .5)
            if 0 < z < 1:
                shock(B, 30, y, 20 + 110 * out3(z), 18 * (1 - z) + 3, 1.3 * (1 - z), t, GLOW, FL, 7 + i)
        flare(L, 74, -30, 200, 1.1 * math.exp(-((t - .10) / .07) ** 2), GLOW, (-.5, math.pi / 2 - .5))
        kit.rocks(L, db.at(t, -10, 10, 60, (.6, .95)), .55, AQUA, (0, -30, 30), albedo=(.13, .10, .09))
        sparks(L, sp.at(t, -20, -10, 96), GLOW, 1.7)
        if gone > 0:                                                         # they fall to dust that drifts on
            it = []
            for x, y, wd, b in du:
                z = clamp(gone * 1.4 - b)
                if 0 < z < 1:
                    it.append((x + 60 * z, y - 30 * z, x + 60 * z + 3, y - 30 * z - 1, wd, math.sin(math.pi * z)))
            sparks(L, it, GLOW, 1.2)
        yield B, L


JOBS = {
    'sicklehorn-moonrise': job(moonrise, 1.8, 20),
    'sicklehorn-snare-on': job(snare('on'), .45, 24),
    'sicklehorn-snare': job(snare('hold'), 1.5, 16),
    'sicklehorn-snare-off': job(snare('off'), .6, 24),
    'sicklehorn-gore-lower': job(lower, 1.0, 20),
    'sicklehorn-gore': job(gore, 1.15, 24),
}
