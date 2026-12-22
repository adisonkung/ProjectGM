"""Bai Long S2 Sweeping Moon — the spear drags the moon itself down through the column: a crescent of pale moon rock,
cratered and lit from its rim, with the river running in its wake. Draft: the crescent is drawn in code (sketch.py)."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)
from extra import cover

INK, NAVY, BLUE, SKY, PEARL = hexc('04101f'), hexc('12306e'), hexc('4aa8ff'), hexc('bfe6ff'), hexc('fffdf2')
MOON = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .6), (.8, BLUE * .9 + SKY * .5), (1.4, SKY * 2.4), (2.6, PEARL * 5), (4, PEARL * 9)]
WATER = (NAVY * .5 + BLUE * .3, BLUE * .5 + SKY * .35, PEARL * .95, [(0, BLUE * 0), (.5, SKY * .7), (1, PEARL * 1.6)])
F = 1 / 40
CX, CY, R, W = 6, 6, 104, 34                                                 # the sweep turns about his hands
A0, A1 = -1.42, 1.30
_r = random.Random(8)
CRATERS = [(_r.uniform(.04, .96), _r.uniform(.10, .90), _r.choice((2.2, 3, 3.6, 5, 7.5))) for _ in range(58)]


class HD(kit.HD):
    burn = (.12, .13, .14)


def crescent(L, head, tail, t, gone, e, dx=0.0):
    """the moon's own edge between the angles tail .. head; u 0..1 along the whole sweep"""
    X, Y = L.X - CX - dx, L.Y - CY
    rho, ang = np.hypot(X, Y), np.arctan2(Y, X)
    u = (ang - tail) / max(head - tail, .05)
    prof = W * np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** .72 * clamp((head - tail) / .7) + 1e-3
    v = (R - rho) / prof                                                     # 0 at the outer rim, 1 at the inner hollow
    a = np.clip((R - rho) * L.k + .5, 0, 1) * np.clip((prof - (R - rho)) * L.k * .7 + .5, 0, 1) * (u > 0) * (u < 1)
    if not a.any():
        return a
    s = ang * R                                                              # px along the rim
    hgt = np.zeros_like(rho)
    for cu, cv, cr in CRATERS:
        ds, dv = s - (A0 + (A1 - A0) * cu) * R, (R - rho) - cv * W * math.sin(math.pi * cu) ** .72
        q = np.hypot(ds, dv) / cr
        hgt += np.where(q < 1, -.55 * (1 - q * q), 0) * cr * .35 + np.exp(-((q - 1.08) / .20) ** 2) * cr * .13
    hgt += 3.4 * sample('cloud', s / 120, rho / 120, 4) + 1.5 * sample('fine', s / 90, rho / 90, 6)
    gs, gr = np.gradient(hgt, axis=1) * L.k, np.gradient(hgt, axis=0) * L.k
    nx, ny = X / np.maximum(rho, 1), Y / np.maximum(rho, 1)
    lit = np.clip(.30 + 1.05 * (1 - np.clip(v, 0, 1)) ** 1.25 - (gs * nx + gr * ny) * .42, .02, 1.6)
    mare = sstep(.42, .66, sample('cloud', s / 150 + .3, rho / 110 + .1, 9))
    col = (PEARL * .74 + SKY * .10) * lit[..., None] * (1 - .42 * mare[..., None]) + NAVY * .55 * np.clip(v, 0, 1)[..., None]
    if gone > 0:
        n = sample('fine', X / 100, Y / 100, 3) * .7 + .3 * (1 - u)
        a = a * sstep(gone * 1.25 - .12, gone * 1.25 + .04, n)
        L.add(heat(np.exp(-((n - gone * 1.25) / .06) ** 2) * (a > .02) * 1.4, MOON))
    cover(L, np.s_[:, :], a, col.astype(np.float32))
    L.add(heat((np.exp(-np.maximum(R - rho, 0) / 1.5) * 2.6 + np.exp(-np.maximum(R - rho, 0) / 7) * .55) * a * e, MOON))
    return a


def sweep(ts, px=2.0):
    """origin = his hands. back = the moonlight he stands against, front = the crescent"""
    sp = Spray(90, 4, (80, 360), (.16, .44), a=(-.9, 1.5), born=(.02, .16), grav=300, flat=1)
    rng = random.Random(2)
    drops = [(rng.uniform(.1, .95), rng.uniform(-6, 26), rng.uniform(60, 200), rng.uniform(.6, 1.7), rng.uniform(.25, .5), rng.uniform(-.5, .5)) for _ in range(54)]
    for t in ts:
        L = HD(270, 330, 96, 168, px)
        go = smooth(clamp(t / .125))
        head = A0 + .30 + (A1 - A0 - .30) * go
        gone = smooth(prog(t, .26, .60))
        e = 1.0 + 1.6 * math.exp(-((t - .11) / .05) ** 2)
        halo = np.exp(-((np.hypot(L.X - CX, L.Y - CY) - R + 8) / 34) ** 2) * sstep(-1.35, -.5, np.arctan2(L.Y - CY, L.X - CX)) * sstep(head + .1, head - .7, np.arctan2(L.Y - CY, L.X - CX))
        L.add((halo * .20 * e * (1 - gone) * smooth(clamp(t / .06)))[..., None] * SKY)
        for i in range(4):                                                    # the river it drags behind it, falling away
            k = np.linspace(0, 1, 60)
            a = head - .05 - k * (head - A0 + .25) * (.92 - .08 * i)
            rr = R - 26 - i * 8 - 16 * k * (1 + 1.5 * t) + 5 * np.sin(k * 9 - t * 24 + i * 2)
            p = np.stack([CX + np.cos(a) * rr, CY + np.sin(a) * rr + 120 * max(0, t - .12) ** 2 * (1 + i * .4)], 1)
            silk(L, p, (10 - i * 1.5) * np.sin(np.pi * np.clip(k * .92 + .06, 0, 1)) ** .8, t, WATER, i + 3, .16 + .10 * i + .9 * gone, 1.1, 1.1)
        crescent(L, head, A0 - .06 + .55 * smooth(prog(t, .10, .30)), t, gone, e)
        if t < .16:                                                           # the point of the spear leading it
            x, y = CX + math.cos(head) * R, CY + math.sin(head) * R
            flare(L, x, y, 84, 2.0 * (1 - prog(t, .10, .16)), MOON, (head + math.pi / 2, head))
        z = prog(t, .11, .34)
        if 0 < z < 1:
            shock(L, 66, 62, 22 + 66 * out3(z), 15 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, MOON, .36, 3)
        for u, dr, vy, s, lf, wx in drops:                                    # beads of it, round as pearls
            q = (t - .05 - .10 * u) / lf
            if 0 < q < 1:
                a = A0 + (A1 - A0) * u
                x, y = CX + math.cos(a) * (R - dr) + (40 + 60 * wx) * q * lf * 2, CY + math.sin(a) * (R - dr) + vy * .5 * q * lf + 260 * (q * lf) ** 2
                m = np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (s * 1.3) ** 2))
                L.add(heat(m * 2.2 * (1 - q) ** .5, MOON))
        sparks(L, sp.at(t, 96, 10), MOON, 1.8)
        yield L


def hit(ts, px=2.0):
    """origin = a struck body: a short cut of moonlight, moon dust falls"""
    sp = Spray(70, 7, (90, 340), (.14, .38), a=(-1.6, 1.0), grav=340, flat=1)
    for t in ts:
        L = HD(180, 180, 84, 94, px)
        c = 1 - prog(t, 0, .24)
        u = out3(clamp(t / .07))
        for s, a, o in ((3, .95, 0), (5, 1.20, .03)):
            d = np.array([math.cos(a), math.sin(a)])
            blade(L, -d * 58, -d * 58 + d * 118 * u, 8 * c ** .8 + .3, 1.6 * c, t, MOON, s, INK, 9)
        rays(L, 0, 0, 62, 1.1 * c ** 2.2, t, MOON, 4, inner=.2)
        flare(L, 0, 0, 92, 1.6 * c ** 2.4, MOON, (0, math.pi / 2))
        z = clamp(t / .30)
        shock(L, 0, 38, 10 + 44 * out3(z), 11 * (1 - z) + 1.5, 1.4 * (1 - z) ** 1.4, t, MOON, .36, 2)
        sparks(L, sp.at(t), MOON)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-s2-moon': dict(fn=sweep, ts=S(0, 25 * F), ms=25),
    'bailong-s2-cut': dict(fn=hit, ts=S(0, 14 * F), ms=25),
}
