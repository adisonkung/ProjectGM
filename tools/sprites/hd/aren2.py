"""Aren S2 Battle Spirit — seven golden swords rise behind him and open like a crown; five stay while the spirit lasts. (draft)"""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, bevel, blade, clamp, flare, heat, hexc, metal, out3, prog, rays, relit, sample, shape, smooth, sparks, sstep)

INK, RUST, AMBER, GOLD, PALE = hexc('150a02'), hexc('7a3e08'), hexc('ff9a1c'), hexc('ffd35c'), hexc('fff7dc')
SOUL = [(0, RUST * 0), (.12, RUST * .5), (.4, AMBER * .28 + GOLD * .30), (.8, AMBER * .35 + GOLD * 1.1), (1.4, GOLD * 2.7), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30


class HD(kit.HD):
    burn = (.14, .13, .06)


_S = None


def sword():
    """a knight's sword, point up: normals, silhouette, (blade, fuller, gem)"""
    global _S
    if _S is None:
        W, H, c = 120, 460, 60
        bl = [(c, 4), (c + 13, 34), (c + 15, 300), (c - 15, 300), (c - 13, 34)]
        gd = [(c - 50, 296), (c - 20, 304), (c, 298), (c + 20, 304), (c + 50, 296), (c + 56, 306), (c + 46, 318), (c + 18, 322), (c, 330), (c - 18, 322), (c - 46, 318), (c - 56, 306)]
        gr = [(c - 7, 322), (c + 7, 322), (c + 6, 404), (c - 6, 404)]
        a = np.linspace(0, TAU, 28)
        pm = np.stack([c + np.cos(a) * 15, 418 + np.sin(a) * 15], 1)
        A = shape((W, H), [bl, gd, gr, pm])
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        B = shape((W, H), [bl])
        ridge = -np.abs(x - c) * .75 * B                                       # diamond section
        full = np.exp(-((x - c) / 3.4) ** 2) * (y > 60) * (y < 290)
        wrap = 1.6 * np.sin(y * .55 + x * .25) * shape((W, H), [gr])
        N = bevel(A, 7, .9, ridge - full * 3.5 + wrap)
        gem = np.exp(-(((x - c) / 6) ** 2 + ((y - 312) / 6) ** 2) ** 2) + np.exp(-(((x - c) / 6) ** 2 + ((y - 418) / 6) ** 2) ** 2)
        _S = N, A, np.dstack([B, full * B, gem]).astype(np.float32)
    return _S


def soul_sword(L, x, y, ln, a, e, t, alpha=1.0, seed=0, key=(0, 0), grow=1.0, sheen=-9.0):
    """hilt at (x, y), the point `a` radians off the vertical; made of light with a metal skin. sheen = where a glint runs, 0 hilt .. 1 point"""
    N, A, E = sword()
    k = ln / 460
    dx, dy = math.sin(a), -math.cos(a)
    f = metal(GOLD * .56 + AMBER * .04, GOLD * .5, (key[0], key[1] - 120), np.array([1.0, .90, .70]) * .78, 1.1, GOLD * .22, .25, 5, 60)

    def shade(n, X, Y, m):
        b = np.clip(m[..., 0], 0, 1)
        u = ((X - x) * dx + (Y - y) * dy) / ln
        c = f(n, X, Y)
        rim = np.clip(1 + n[..., 1], 0, 1) ** 2
        vein = sample('ridge', (X * dy - Y * dx) / 60 + seed * .2, u * 1.4 - t * .9, seed)
        q = rim * .16 + np.clip(m[..., 1], 0, 1) * (.30 + 1.2 * vein) + np.clip(m[..., 2], 0, 1) * 2.4 + b * vein ** 2 * .2 + np.exp(-((u - sheen) / .07) ** 2) * 2.2 * b
        return c, heat(q * e, SOUL)
    m = None if grow >= 1 else lambda X, Y: sstep(grow + .04, grow - .04, ((X - x) * dx + (Y - y) * dy) / ln)
    mid = ln * .5 - ln * .05
    relit(L, N, A, x + dx * mid, y + dy * mid, k, a, shade, alpha, extra=E, mask=m)
    pts = [(x + dx * ln * q, y + dy * ln * q) for q in (0.2, .97)]
    st = L.streaks([(*pts[0], *pts[1], 9 * ln / 100, .5 * alpha)])
    L.add(heat(L.blur(st, 3.5) * .50 * e, SOUL))


FAN = [(-1.18, 82), (-.80, 94), (-.40, 104), (0, 112), (.40, 104), (.80, 94), (1.18, 82)]
MID = -26                                                                   # the swords turn about his back


def rise(ts, px=2.0):
    """behind him; origin = his middle, feet 49 px lower"""
    w, h, ox, oy = 320, 310, 160, 205
    for t in ts:
        L = HD(w, h, ox, oy, px)
        up = out3(clamp(t / .16))
        o = clamp((t - .12) / .24)
        op = 1 - (1 - o) ** 3 * math.cos(o * 5.5)                             # swings open past its mark and back
        sh = smooth(prog(t, .78, 1.06))
        e = 1.0 + 1.6 * math.exp(-((t - .16) / .07) ** 2) + 1.1 * math.exp(-((t - .40) / .08) ** 2)
        L.add((np.exp(-((L.X / 100) ** 2 + ((L.Y + 45) / 100) ** 2) * 1.4) * (.02 + .06 * e) * (1 - sh))[..., None] * GOLD)
        v = L.X / (20 - 9 * o) * (1 + .25 * np.sin(L.Y / 22 - t * 30))                                                # a shaft of light he stands in
        m = np.exp(-v ** 2) * sstep(-200, -90, L.Y) * sstep(56, 34, L.Y)
        L.add(heat(m * 1.0 * (1 - prog(t, .08, .42)) * (.5 + .9 * sample('ridge', L.X / 60, L.Y / 200 + t * 2.5, 3)), SOUL))
        rays(L, 0, MID, 150, (.3 + 1.2 * math.exp(-((t - .40) / .10) ** 2)) * op * (1 - sh), t, SOUL, 5, inner=.55, n=1.0)
        for i in (0, 6, 1, 5, 2, 4, 3):
            a, ln = FAN[i]
            a2 = a * op
            r = 26 * op * (1 - .35 * sh)
            low = 62 * (1 - up)
            k = 1 - .42 * sh
            soul_sword(L, math.sin(a2) * r, MID - math.cos(a2) * r + low + 12 * (1 - op), ln * k, a2, e * .9, t, smooth(clamp(t / .07)) * (1 - .35 * sh), i, (0, MID), 1.0, (t - .36 - .035 * abs(i - 3)) / .22)
        yield L


def flash(ts, px=2.0):
    """in front of him: the raised sword catches the light, embers go up"""
    sp = Spray(90, 6, (60, 300), (.35, .85), a=(-math.pi * .95, -math.pi * .05), spread=(34, 6), grav=-40, size=(.4, 1.1), born=(0, .25))
    for t in ts:
        L = HD(230, 290, 115, 195, px)
        for d, g in ((0, 1.6), (.36, 1.3)):
            c = math.exp(-((t - d - .05) / .05) ** 2)
            flare(L, 26, -84, 130, 1.5 * g * c, SOUL, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 40), SOUL, 2.4)
        yield L


LOOP = 2.4
IDLE = [(-1.02, 58), (-.52, 67), (0, 74), (.52, 67), (1.02, 58)]


def crown(ts, px=2.0):
    """five swords hang behind his shoulders; loops"""
    for t in ts:
        L = HD(200, 190, 100, 128, px)
        a = t / LOOP * TAU
        L.add((np.exp(-((L.X / 62) ** 2 + ((L.Y + 40) / 58) ** 2) * 1.5) * (.04 + .02 * math.sin(a)))[..., None] * GOLD)
        for i in (0, 4, 1, 3, 2):
            b, ln = IDLE[i]
            r = 25 + 1.8 * math.sin(a + i * 1.25)
            soul_sword(L, math.sin(b) * r, MID - math.cos(b) * r, ln, b + .02 * math.sin(a + i), .95, 0, .95, i, (0, MID), 1.0, np.mod(t / LOOP + .2 * abs(i - 2) * .5, 1) * 3 - .6)
        yield L


def embers(ts, px=2.0):
    """the spirit burning off him, in front; loops"""
    rng = random.Random(5)
    p = [(rng.uniform(-26, 26), rng.uniform(-6, 48), rng.random(), rng.choice((1, 2)), rng.uniform(34, 70), rng.uniform(.3, .85), rng.uniform(0, TAU)) for _ in range(34)]
    fl = [(rng.uniform(-24, 24), rng.uniform(22, 50), rng.random(), rng.choice((2, 3)), rng.uniform(16, 30), rng.uniform(3.0, 5.0)) for _ in range(12)]
    for t in ts:
        L = HD(110, 160, 55, 104, px)
        u = t / LOOP
        for x, y, ph, k, h, w in fl:
            q = (ph + u * k) % 1
            hh = h * (.4 + .8 * math.sin(math.pi * q))
            yy = y - 30 * q
            up = (yy - L.Y) / hh
            dx = L.X - x * (1 - .3 * q) - 4 * np.sin(up * 3 + q * 9 + ph * 6) * np.clip(up, 0, 1)
            m = np.exp(-(dx / (w * np.clip(1 - up, .02, 1) ** .8 + .2)) ** 2) * sstep(-.16, .10, up) * np.clip(1 - up, 0, 1) ** .7 * math.sin(math.pi * q)
            L.add(heat(m * (.18 + 1.2 * sample('ridge', L.X / 46 + ph, (L.Y + 60 * q) / 60, 3)), SOUL))
        it = []
        for x, y, ph, k, v, s, a in p:
            q = (ph + u * k) % 1
            X, Y = x + 7 * math.sin(a + q * 7), y - v * q * 1.4
            it.append((X, Y, X + 1.2 * math.cos(a + q * 7), Y + 3.0, s, math.sin(math.pi * q) ** .8))
        sparks(L, it, SOUL, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-s2-swords': dict(fn=rise, ts=S(0, 33 * F), ms=1000 / 30),
    'aren-s2-flash': dict(fn=flash, ts=S(0, 27 * F), ms=1000 / 30),
    'aren-s2-crown': dict(fn=crown, ts=[i * LOOP / 36 for i in range(36)], ms=LOOP * 1000 / 36),
    'aren-s2-embers': dict(fn=embers, ts=[i * LOOP / 36 for i in range(36)], ms=LOOP * 1000 / 36),
}
