"""Nyra S1 Amethyst Rush — the crystal tears through the air, folds space around the target, and the geode goes off."""
import math
import random

import numpy as np

import kit
from extra import crystal, hoop, mach
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, cracks, fire, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep, vortex)

VOID, PLUM, VIOLET, LILAC, PALE = hexc('07030f'), hexc('3a0f78'), hexc('9a35ff'), hexc('d9a4ff'), hexc('fbf1ff')
ARC = [(0, PLUM * 0), (.12, PLUM * .8), (.4, VIOLET * .6), (.8, VIOLET * 1.4 + LILAC * .2), (1.4, LILAC * 2.3), (2.6, PALE * 5), (4, PALE * 9)]
GEM = (hexc('260a55'), hexc('8a45d8'), hexc('f3dcff'))
CLOTH = (VOID, PLUM * .8, LILAC * .5, [(0, VIOLET * 0), (.5, VIOLET * .8), (1, LILAC * 1.4)])
F = 1 / 30


class HD(kit.HD):
    burn = (.14, .09, .14)


def gem(L, x, y, a, ln, w, t, gain, seed=5):
    """double-pointed amethyst"""
    c, s = math.cos(a), math.sin(a)
    crystal(L, (x + c * 1, y + s * 1), (x - c * ln * .42, y - s * ln * .42), w, GEM, ARC, t, seed + 1, gain, 1, .30)
    crystal(L, (x - c * 1, y - s * 1), (x + c * ln * .58, y + s * ln * .58), w, GEM, ARC, t, seed, gain, 1, .38)


def focus(ts, px=2.0):
    """origin = the crystal beside her: an iris of arcane light opens behind it and winds up"""
    rng = random.Random(3)
    for t in ts:
        L = HD(200, 180, 100, 90, px)
        u = clamp(t / .54)
        L.add((np.exp(-((L.X / 50) ** 2 + (L.Y / 54) ** 2) * 1.6) * (.08 + .30 * u))[..., None] * VIOLET)
        vortex(L, 0, 0, 78 * (1.1 - .35 * u), 1.0 * math.sin(math.pi * min(1, .1 + u * .85)) ** .7, t, ARC, 3, 4, 3.4, .92, .16, 2.4)
        for i, r in enumerate((58, 42, 27)):                                  # shutter blades
            q = smooth(clamp(u * 1.6 - i * .2))
            for k in range(6):
                a = k * TAU / 6 + t * (2.2 if i % 2 else -2.8) + i
                b = a + .75 * q
                p = np.stack([np.cos(np.linspace(a, b, 12)) * r, np.sin(np.linspace(a, b, 12)) * r], 1)
                if q > .1:
                    ok, uu, d = L.path(p, 5)
                    L.add(heat(np.where(ok, np.exp(-(d / (1.3 * np.sin(np.pi * np.clip(uu, .02, .98)) + .15)) ** 2), 0) * 1.5 * q, ARC))
        if u > .35:
            for _ in range(2):
                a = rng.uniform(0, TAU)
                lightning(L, (math.cos(a) * 60, math.sin(a) * 60), (math.cos(a) * 12, math.sin(a) * 12), rng, 9, .9 * u, ARC, .6, 1, 4)
        flare(L, 0, 0, 40 + 60 * u, .4 + 1.3 * u ** 3, ARC, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    for i in idx:
        L = HD(360, 140, 262, 70, px)
        t, e = i * .05, .35 if i == n - 1 else 1.0
        tail = 80 + 150 * min(1, i / (n - 2))
        s = 34 - L.X
        u = np.clip(s / tail, 0, 1.2)
        v = L.Y / (5 + 24 * u ** .6)
        c, n1 = sample('cloud', s / 160 - t * 2.6, L.Y / 70, 3), sample('ridge', s / 190 - t * 3, L.Y / 52 + .3, 5)
        b = (s > 0) * np.exp(-v ** 2 * 1.4) * np.clip(1 - u, 0, 1) ** .7
        L.cover(b * sstep(.2, .6, c), VOID * 1.6 + PLUM * .4, .82 * e)
        L.add(heat(b * (n1 ** 1.7 * 2.0 + .2 * c) * e, ARC))
        for j in range(3):                                                    # ribbons wound around the wake
            k = np.linspace(0, 1, 60)
            ph = k * 9 - i * 1.25 + j * TAU / 3
            p = np.stack([8 - k * tail * .92, np.sin(ph) * (9 + 17 * k)], 1)
            silk(L, p, (1.2 + 4.2 * np.abs(np.cos(ph))) * np.sin(np.pi * np.clip(k * .92 + .06, 0, 1)) ** .6, t, CLOTH, j + 2, .10 + .5 * (e < 1), 1.3, 1.0)
        mach(L, 62, 0, .62, 170, 1.1 * e, t, ARC, 5, 7, VOID)
        if e == 1:
            gem(L, 6, 0, 0, 104, 14, t, 1.3)
            flare(L, 62, 0, 84, 1.9, ARC, (0, math.pi / 2))
            r = random.Random(int(i) + 2)
            for _ in range(2):
                lightning(L, (r.uniform(-10, 40), 0), (r.uniform(-90, -40), r.uniform(-30, 30)), r, 9, .8, ARC, .6, 1, 4)
        r = random.Random(int(i))
        sparks(L, [(x, y, x - r.uniform(8, 24), y * 1.1, r.uniform(.25, .7), r.uniform(.4, 1) * e) for x, y in ((r.uniform(-tail, 30), r.uniform(-26, 26)) for _ in range(24))], ARC, 2)
        yield L


BOOM = .15


def geode(ts, px=2.0):
    """origin = the target's body"""
    w, h, ox, oy = 380, 310, 180, 160
    rng = random.Random(12)
    ring = [(i * TAU / 11 + rng.uniform(-.1, .1), rng.uniform(26, 40), rng.uniform(5, 7.5), i) for i in range(11)]
    out = []
    for i in range(15):
        a = i * TAU / 15 + rng.uniform(-.16, .16)
        out.append((a, rng.uniform(56, 104) * (1 + .22 * math.cos(a)) * (1 if i % 3 else 1.12), rng.uniform(8, 14), i))
    out.sort(key=lambda q: -q[1])
    sp = Spray(190, 5, (120, 560), (.22, .62), born=(0, .05), grav=150)
    mot = [(rng.uniform(-90, 100), rng.uniform(-70, 60), rng.uniform(40, 120), rng.uniform(0, .25), rng.uniform(.4, .9), rng.uniform(0, 6)) for _ in range(60)]

    def feed(f, t):
        if BOOM < t < BOOM + .09:
            f.splat(np.exp(-((f.X / 36) ** 2 + (f.Y / 34) ** 2)) * .7, .30, 1.0, f.X * 13, f.Y * 12)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=110, cool=4.6, fade=1.6, churn=1700, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        if t < BOOM:                                                          # space folds in: a black heart, shards called to it
            u = t / BOOM
            L.add((np.exp(-((L.X / 90) ** 2 + (L.Y / 80) ** 2) * 1.6) * .35)[..., None] * VIOLET)
            vortex(L, 0, 0, 138 * (1.05 - .45 * u), 1.5, t, ARC, 5, 4, 4.2, .74, .16, 3.2)
            for a0, ln, wd, i in ring:
                a = a0 + 2.6 * u ** 2
                r = 104 * (1 - u ** 2.2) + 20
                x, y = math.cos(a) * r, math.sin(a) * r * .70
                c, s = -math.cos(a), -math.sin(a) * .7
                crystal(L, (x - c * ln * .5, y - s * ln * .5), (x + c * ln * .6, y + s * ln * .6), wd * min(1, .3 + u * 3), GEM, ARC, t, i + 2, 1.2, 1, .45)
            rho = np.hypot(L.X, L.Y)
            R = 12 + 20 * smooth(u) - 14 * u ** 6
            L.cover(np.clip((R - rho) * .6 + .5, 0, 1), VOID, .97)
            L.add(heat(np.exp(-((rho - R - 1) / 2.0) ** 2) * 2.4 + np.exp(-np.maximum(rho - R, 0) / 7) * (rho > R) * .8, ARC))
            c0 = 1 - prog(t, 0, .09)
            flare(L, -8, 0, 120, 2.0 * c0 ** 2, ARC, (0, math.pi / 2))
            yield L
            continue
        q = t - BOOM
        hit, end = math.exp(-q * 6), 1 - smooth(prog(q, .34, .66))
        L.add((np.exp(-((L.X / 110) ** 2 + (L.Y / 95) ** 2) * 1.5) * (.75 * hit + .10 * end))[..., None] * VIOLET)
        smoke(L, fl, VOID * 1.6, PLUM * 1.5, .80 * end, .8 + 2 * hit)
        fire(L, fl, ARC, .8, t, 1.7)
        gone = smooth(prog(q, .24, .54))
        for a, ln, wd, i in out:
            v = q - .003 * (i % 5)
            if v <= 0 or gone >= 1:
                continue
            g = out3(clamp(v / .09)) + .08 * math.sin(math.pi * clamp(v / .2)) + .18 * gone
            c, s = math.cos(a), math.sin(a) * .9
            r0 = 6 + 26 * gone
            crystal(L, (c * r0, s * r0), (c * (r0 + ln * g), s * (r0 + ln * g)), wd * min(1, .4 + .7 * g), GEM, ARC, t, i + 4, .75 + 1.6 * hit + .8 * gone, 1, .56, gone=gone)
        c = 1 - prog(q, 0, .22)
        rays(L, 0, 0, 150, 1.5 * c ** 1.5, t, ARC, 7, .9)
        flare(L, 0, 0, 200, 2.8 * c ** 2.2, ARC, (0, math.pi / 2))
        for i in range(2):
            z = clamp((q - .05 * i) / .36)
            if 0 < z < 1:
                hoop(L, 0, 0, 24 + (140 - 24 * i) * out3(z), 14 * (1 - z) + 2, (2.0 - .6 * i) * (1 - z) ** 1.5, t, ARC, 4 + i, .95 if i == 0 else .4)
        r = random.Random(int(t * 30))
        if hit > .12:
            for _ in range(3):
                a = r.uniform(0, TAU)
                lightning(L, (math.cos(a) * 18, math.sin(a) * 18), (math.cos(a) * 120, math.sin(a) * 100), r, 16, 1.5 * hit, ARC, .8, 2, 5)
        sparks(L, sp.at(q), ARC)
        sparks(L, [(x + 5 * math.sin(q * 6 + p), y - v * (q - b) - 5, x + 5 * math.sin(q * 6 + p), y - v * (q - b), s, .9 * math.sin(math.pi * clamp((q - b) / .42))) for x, y, v, b, s, p in mot if q > b], ARC, 2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'nyra-s1-focus': dict(fn=focus, ts=S(0, 16 * F), ms=1000 / 30),
    'nyra-s1-comet': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'nyra-s1-geode': dict(fn=geode, ts=S(0, 25 * F), ms=1000 / 30),
}
