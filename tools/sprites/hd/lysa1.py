"""Lysa S1 Mend — a laurel of gold leaf winds up round the ally with the light of the prayer below it, closes over the head
as a crown and lets its leaves go. Draft: the leaves are drawn in code."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from extra import cover, window

INK, FOREST, JADE, MINT, PALE = hexc('02120b'), hexc('0b5a38'), hexc('27d98a'), hexc('b6ffd9'), hexc('fffdee')
BRONZE, GOLD, SUN = hexc('6a4310'), hexc('e2a63a'), hexc('fff0b8')
PRAYER = [(0, FOREST * 0), (.12, FOREST * .8), (.4, JADE * .7), (.8, JADE * 1.3 + MINT * .3), (1.4, MINT * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
GILT = [(0, BRONZE * 0), (.3, GOLD * .6), (.8, GOLD * 1.6), (1.5, SUN * 3), (3, PALE * 8)]
F = 1 / 30


class HD(kit.HD):
    burn = (.12, .12, .08)


def leaf(L, x, y, a, ln, w, shade, alpha=1.0, green=0.0, glint=0.0):
    """a lanceolate leaf of beaten gold from its stalk at (x, y): two faces either side of the midrib"""
    if ln < 1.5 or alpha <= .02:
        return
    r = ln + w
    sl = window(L, (x - r, y - r), (x + r, y + r))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    c, s = math.cos(a), math.sin(a)
    u, v = (X * c + Y * s) / ln, -X * s + Y * c
    prof = w * np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** .72), 0, 1) ** .9 + 1e-3
    al = np.clip((prof - np.abs(v)) * L.k * .9 + .5, 0, 1) * (u > 0) * (u < 1) * alpha
    q = v / prof
    vein = np.abs(np.sin((u * 7 + np.abs(q) * 1.6) * 3.1)) ** 8 * (np.abs(q) < .85)
    lit = np.where(q < 0, .95 - .35 * np.abs(q), .30 + .30 * np.abs(q)) * shade - .22 * vein
    base = GOLD * (1 - green) + (JADE * .55 + FOREST * .3) * green
    col = BRONZE * .35 + base * np.clip(lit, .05, 1.4)[..., None] + SUN * (np.clip(lit - .62, 0, 1) ** 1.5 * .9)[..., None]
    cover(L, sl, al, col.astype(np.float32))
    L.light[sl] += heat((np.exp(-(v / .7) ** 2) * .35 + np.exp(-((1 - np.abs(q)) * prof / .7) ** 2) * (.25 + .5 * (q < 0)) + glint) * al * shade, GILT)


def cast(ts, px=2.0):
    """origin = the crystal on her staff; released at .16"""
    rng = random.Random(5)
    ml = [(rng.uniform(0, TAU), rng.uniform(26, 52), rng.uniform(0, .4), rng.uniform(.4, .6), rng.uniform(1.4, 2.6)) for _ in range(20)]
    for t in ts:
        L = HD(130, 130, 65, 65, px)
        u, after = clamp(t / .16), max(0, t - .16)
        e = 1 - smooth(prog(after, .02, .26))
        L.add((np.exp(-((L.X ** 2 + L.Y ** 2) / 30 ** 2)) * .26 * u * e)[..., None] * JADE)
        if after == 0:
            for a, r, b, lf, sw in ml:
                v = (u - b) / lf
                if 0 < v < 1:
                    q = np.linspace(0, .22, 10)
                    d = r * (1 - np.clip(v - q, 0, 1)) ** 1.4
                    p = np.stack([np.cos(a + sw * (v - q)) * d, np.sin(a + sw * (v - q)) * d], 1)
                    L.add(heat(L.streaks([(*p[i], *p[i + 1], 1.3 * (1 - i / 10), math.sin(math.pi * v) * (1 - i / 10)) for i in range(9)]) * 2, PRAYER))
        for i in range(8):                                                    # a small wreath opens on it
            a = i * TAU / 8 + t * 2.4
            leaf(L, math.cos(a) * 9, math.sin(a) * 9, a + 1.05, 15 * smooth(u) * (1 + .5 * out3(clamp(after / .2))), 4.2, 1.0, e, .15, .3 * u)
        z = clamp(after / .22)
        if after > 0:
            shock(L, 0, 0, 12 + 34 * out3(z), 8 * (1 - z) + 1.2, 1.4 * (1 - z) ** 1.4, t, PRAYER, 1.0, 3)
        flare(L, 0, 0, 44 + 44 * u, (.6 + 1.7 * u ** 2) * e ** 2, PRAYER, (0, math.pi / 2))
        yield L


BOX = (150, 210, 75, 176)


def mend(ts, px=2.0):
    """origin = the ally's feet, t = 0 as the heal lands. back / front of the wreath either side of the ally"""
    rng = random.Random(9)
    n = 26
    lv = [(i * TAU / n + rng.uniform(-.05, .05), rng.uniform(.85, 1.12), rng.uniform(-.16, .16), i % 2) for i in range(n)]
    fly = [(rng.uniform(0, TAU), rng.uniform(16, 44), rng.uniform(-34, -4), rng.uniform(-6, 6), rng.uniform(0, 6), rng.uniform(.8, 1.2), rng.uniform(0, .10)) for _ in range(n)]
    mt = [(rng.uniform(-30, 30), rng.uniform(-60, 0), rng.uniform(30, 86), rng.uniform(0, .5), rng.uniform(.35, .6), rng.uniform(.5, 1.3), rng.uniform(0, 6)) for _ in range(48)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        rise = smooth(clamp(t / .46))
        y = -8 - 92 * rise
        r = 33 * out3(clamp(t / .10)) * (1 - .36 * smooth(prog(t, .34, .52)))
        spin = 1.2 + 7.5 * (1 - (1 - clamp(t / .62)) ** 2) / 1.6
        free = max(0, t - .60)                                                # the leaves let go
        e = 1 + 1.8 * math.exp(-(t / .05) ** 2) + 1.5 * math.exp(-((t - .50) / .06) ** 2)
        out = 1 - smooth(prog(t, .55, .95))
        # the prayer under the wreath: a curtain of light on the cylinder it has climbed
        for C, sg in ((B, -1), (L, 1)):
            q = np.clip(1 - (C.X / 34) ** 2, 0, 1) ** .5
            lo, hi = y + 6, 2 + 0 * C.Y
            s = np.arcsin(np.clip(C.X / 34, -1, 1)) / TAU * sg
            th = sample('ridge', s * 2.2 + t * .25, C.Y / 420 - t * .5, 5) ** 1.6 + .5 * sample('ridge', s * 5 - t * .2, C.Y / 600, 9) ** 2
            band = sstep(lo - 5, lo + 6, C.Y) * sstep(5, -4, C.Y - sg * q * 9) * np.exp(-np.clip(C.Y - lo, 0, 400) / 46)
            m = band * (.18 + 1.35 * th) * (.35 + .65 * (1 - q) ** .7) * (np.abs(C.X) < 34) * out * (1 - .45 * (sg > 0))
            C.cover(np.clip(m * .5, 0, 1), FOREST * .7, .40)
            C.add(heat(m * 1.05 * (.7 + .3 * e), PRAYER))
        B.add((np.exp(-((B.X / 36) ** 2 + ((B.Y + 44) / 56) ** 2)) * .16 * out * (.6 + .4 * e))[..., None] * JADE)
        z = clamp(t / .40)
        shock(B, 0, 0, 10 + 40 * out3(z), 10 * (1 - z) + 1.4, 1.6 * (1 - z) ** 1.3, t, PRAYER, .32, 3)
        items = []
        for i, ((a, k, tilt, side), f) in enumerate(zip(lv, fly)):
            q = max(0, free - f[6])
            th = a + spin
            x, yy, dep = math.cos(th) * r, y + math.sin(th) * r * .34, math.sin(th)
            tx, ty = -math.sin(th), math.cos(th) * .34
            an = math.atan2(ty + (-.55 if side else .30) - tilt, tx)
            ln = 21 * k * (.62 + .38 * math.hypot(tx, ty)) * out3(clamp((t - .012 * (i % 6)) / .12))
            sh = .72 + .34 * dep
            if q > 0:
                x += math.cos(f[0]) * f[1] * q * 1.6
                yy += f[2] * q + 60 * q * q
                an += f[3] * q
                sh *= .7 + .5 * abs(math.sin(f[4] + 8 * q))
            items.append((dep, x, yy, an, ln, 5.4 * k * (1 if q <= 0 else abs(math.cos(f[4] + 7 * q)) * .8 + .2), sh, 1 - smooth(clamp(q / (.30 * f[5]))), .55 * (i % 5 == 0)))
        for C, sel in ((B, False), (L, True)):                                # the band it is woven on
            k = np.linspace(0, math.pi, 40) + (0 if sel else math.pi)
            p = np.stack([np.cos(k) * r, y + np.sin(k) * r * .34], 1)
            if free <= .06 and r > 4:
                ok, _, d = C.path(p, 4)
                C.cover(np.clip((1.3 - np.abs(d)) * C.k + .5, 0, 1) * ok, BRONZE + GOLD * .5)
            for dep, x, yy, an, ln, w, sh, al, gr in sorted(items):
                if (dep > 0) == sel:
                    leaf(C, x, yy, an, ln, w, sh * (.8 + .22 * e), al, gr, .10 * (e - 1))
        for x, y0, v, b, lf, s, ph in mt:
            q = (t - b) / lf
            if 0 < q < 1:
                X, Y = x + 5 * math.sin(ph + q * 6), y0 - v * q
                L.add(heat(np.exp(-(((L.X - X) ** 2 + (L.Y - Y) ** 2) / (1.2 * s) ** 2)) * 2.2 * math.sin(math.pi * q), PRAYER if ph < 4 else GILT))
        z = prog(t, .47, .72)
        if 0 < z < 1:                                                         # it closes: a crown for an instant
            rays(B, 0, y, 58, 1.2 * (1 - z) ** 1.6, t, GILT, 5, inner=.22)
            flare(L, 0, y, 104, 1.8 * (1 - z) ** 2, GILT, (0, math.pi / 2))
        c = 1 - prog(t, 0, .18)
        flare(L, 0, -42, 110, 1.7 * c ** 2, PRAYER, (0, math.pi / 2))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lysa-s1-staff': dict(fn=cast, ts=S(0, 13 * F), ms=1000 / 30),
    'lysa-s1-laurel': dict(fn=mend, ts=S(0, 31 * F), ms=1000 / 30, split=True),
}
