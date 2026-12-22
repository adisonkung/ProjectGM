"""Sylvara S1 Emerald Piercer — thorn vines wind round one arrow; it goes through, and behind the target a tree
rises straight out of the floor, flowers and lets its leaves go (user 2026-12-22: upright, not out of the target's back). Arrow, vines and tree come
from Blender (b_thorn.py)."""
import math
import random

import numpy as np

import blend
import kit
from extra import hoop, mach
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, relit, sample, shock, smooth, sparks, sstep)
from sylvara import GLOW, GOLD, LEAF, LIT, PALE, SAP, leafy, soft

INK = hexc('07160a')
AMBER = [(0, GOLD * 0), (.2, GOLD * .4), (.8, GOLD * 1.5), (2, PALE * 5), (4, PALE * 9)]
F = 1 / 40
NOCK, FLY, TREE = (230, 220, 118, 110), (330, 140, 236, 70), (300, 270, 140, 226)
LOOSE = .38                                                                 # the arrow leaves the string
ROOT = (12, 34)                                                             # the tree stands a step behind the target: px to the right of its feet, px away from us
FALL = .66                                                                  # the leaves let go
grown = lambda t: 1.02 * out3(clamp(t / .42))
gone = lambda t: smooth(prog(t, .74, 1.08))


class HD(kit.HD):
    burn = (.07, .08, .03)


def leaf(L, x, y, s, a, dead, alpha):
    """a leaf that can fade, lit a little from inside so it stays clear of the grass"""
    N, A = leafy()
    relit(L, N, A, x, y, s / 120, a, soft(hexc('10a048') * (1 - dead) + LIT * .5 * dead, LIT, .22, .8), alpha)


def nock(ts, px=2.0):
    """origin = the arrowhead on the bow; released at .38"""
    rng = random.Random(4)
    lv = [(rng.uniform(0, TAU), rng.uniform(56, 104), rng.uniform(0, .55), rng.uniform(.35, .55), rng.uniform(13, 20), rng.uniform(0, 6)) for _ in range(22)]
    sp = Spray(50, 5, (90, 360), (.12, .30), a=(-.9, .9), grav=60, flat=1)
    for t in ts:
        L = HD(*NOCK, px)
        u, after = clamp(t / LOOSE), max(0, t - LOOSE)
        e = 1 - smooth(prog(after, 0, .14))
        L.add((np.exp(-((L.X / 58) ** 2 + (L.Y / 44) ** 2) * 1.6) * (.06 + .26 * u) * e)[..., None] * LIT)
        if after == 0:
            blend.lay(L, 'sylvara-nock', t, smooth(clamp(t / .06)))
            blade(L, (-50, 0), (26 + 4 * u, 0), 3 + 3 * u, .9 * u ** 2, t, GLOW, 3)
            for i in range(3):
                z = (u * 1.7 + i / 3) % 1
                hoop(L, 40 - 40 * z ** .8, 0, 46 * (1 - z) ** .8 + 6, 3 + 5 * (1 - z), 1.1 * math.sin(math.pi * z) * (.3 + .9 * u), t, GLOW, i + 1, .32, dark=INK)
        for a, rr, b, lf, s, ph in lv:
            v = (u - b) / lf
            if 0 < v < 1 and after == 0:
                q = rr * (1 - v) ** 1.3
                leaf(L, math.cos(a + 2.4 * v) * q, math.sin(a + 2.4 * v) * q * .8, s * (1 - .45 * v), ph + v * 7, 0, clamp(v * 5) * clamp((1 - v) * 5))
        if after > 0:
            z = clamp(after / .16)
            hoop(L, 10 + 34 * out3(z), 0, 20 + 48 * out3(z), 10 * (1 - z) + 1.5, 1.9 * (1 - z) ** 1.4, t, GLOW, 3, .32, dark=INK)
            sparks(L, sp.at(after, 6, 0), GLOW)
        flare(L, 14, 0, 50 + 80 * u, (.4 + 1.6 * u ** 2.5) * e, GLOW, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    """origin = the middle of the arrow"""
    for i in idx:
        L = HD(*FLY, px)
        t, last = i * .05, i == n - 1
        e = .35 if last else 1.0
        tail = 80 + 130 * min(1, i / 4)
        s = 20 - L.X
        u = np.clip(s / tail, 0, 1.2)
        n1 = sample('ridge', s / 210 - t * 3, L.Y / 46 + .3, 5)
        v = L.Y / (4 + 20 * u ** .7)
        b = sstep(-6, 10, s) * np.exp(-v ** 2 * 1.5) * np.clip(1 - u, 0, 1) ** .7
        L.cover(b, INK + LEAF * .12, .65 * e)
        L.add(heat(b * (n1 ** 1.5 * 1.9 + .14) * e, GLOW))
        mach(L, 78, 0, .52, 210, 1.0 * e, t, GLOW, 5, 7, INK)
        blade(L, (-tail * .8, 0), (20, 0), 4.5, 1.0 * e, t, AMBER, 4)
        if not last:
            blend.lay(L, 'sylvara-fly', i, gain=.90)
            flare(L, 60, 0, 72, 1.2, GLOW, (0, math.pi / 2))
        r = random.Random(int(i))
        for _ in range(5):
            leaf(L, r.uniform(-tail, -20), r.uniform(-30, 30), r.uniform(12, 17), r.uniform(0, 6), 0, e)
        yield L


def tree(ts, px=2.0):
    """origin = the target's feet. back = the tree and its light, front = the arrow going through and leaves blown past"""
    rng = random.Random(2)
    sp = Spray(100, 9, (140, 560), (.18, .46), a=(-1.0, 1.0), grav=130, flat=1)
    up = Spray(80, 4, (30, 150), (.4, .9), a=(-math.pi * .9, -math.pi * .1), born=(.05, .5), spread=(34, 6), grav=-50, size=(.4, 1.1))
    drift = Spray(70, 6, (10, 60), (.35, .7), a=(-math.pi, .4), born=(FALL, 1.0), spread=(60, 46), grav=20, size=(.4, 1.0))
    lv = [(rng.uniform(-70, 60), rng.uniform(-170, -90), rng.uniform(40, 150), rng.uniform(50, 120), rng.uniform(12, 19), rng.uniform(0, TAU), rng.uniform(-7, 7), rng.uniform(0, .16), rng.uniform(.32, .46)) for _ in range(20)]
    HEART = -33                                                               # the target's body
    X, Y = ROOT[0], -ROOT[1] * .34
    for t in ts:
        B, L = HD(*TREE, px), HD(*TREE, px)
        c, u, g = 1 - prog(t, 0, .26), grown(t), gone(t)
        live = smooth(clamp(u * 1.5)) * (1 - g)
        for i in range(2):                                                    # the floor answers first
            z = clamp((t - .05 * i) / .50)
            if 0 < z < 1:
                shock(B, X, Y + 4, 14 + 88 * out3(z), 12 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t, GLOW, .34, i + 3)
        halo = np.exp(-(((B.X - X) / 84) ** 2 + ((B.Y + 112) / 74) ** 2) * 1.5)
        B.add((halo * (.08 + .34 * live + .34 * math.exp(-((t - .36) / .12) ** 2)))[..., None] * (LIT * .5 + SAP * .35))
        rays(B, X, -112, 118, .42 * math.exp(-((t - .40) / .16) ** 2) + .08 * live, t, AMBER, 7, inner=.55)
        v = (B.X - X) / (9 + 7 * (1 - u))                                     # sap shooting up inside it
        m = np.exp(-v ** 2) * sstep(Y + 6, Y - 8, B.Y) * sstep(Y - 150 * clamp(t / .20) - 20, Y - 150 * clamp(t / .20) + 20, B.Y)
        B.add(heat(m * 1.5 * (1 - prog(t, .10, .42)) * (.4 + sample('ridge', B.X / 60, B.Y / 120 + t * 3, 3)), GLOW))
        rest = None if g <= 0 else sstep(g * 1.3 - .14, g * 1.3 + .05, sample('fine', B.X / 110, B.Y / 110, 4) * .65 + .35 * np.clip((Y - B.Y) / 190, 0, 1))
        before = B.a.copy()
        blend.lay(B, 'sylvara-tree', t, mask=rest, gain=1.05)
        if rest is not None:
            B.add(heat(np.exp(-((rest - .5) / .25) ** 2) * np.clip(B.a - before, 0, 1) * 1.6, GLOW))
        sparks(B, up.at(t, X, Y - 10), GLOW, 2.2)
        if c > 0:                                                             # through the target, straight on
            blade(L, (-120, HEART), (-120 + 270 * out3(clamp(t / .08)), HEART), 11 * c ** 1.2 + .4, 1.6 * c, t, GLOW, 3, INK)
            rays(L, 0, HEART, 84, 1.1 * c ** 2, t, GLOW, 8, .9, inner=.2)
            flare(L, 0, HEART, 130, 2.1 * c ** 2.6, GLOW, (0, math.pi / 2))
        z = clamp(t / .34)
        if z < 1:
            hoop(L, 8 + 20 * out3(z), HEART, 18 + 48 * out3(z), 9 * (1 - z) + 2, 1.7 * (1 - z) ** 1.5, t, GLOW, 3, .36, dark=INK)
        sparks(L, sp.at(t, 0, HEART), GLOW)
        for x, y, vx, vy, s, ph, w, bo, lf in lv:                             # and at the end leaves drift past in front
            f = t - FALL - bo
            if 0 < f < lf:
                leaf(L, X + x + vx * f + 9 * math.sin(f * 11 + ph), y + vy * f + 60 * f * f, s, ph + w * f, .35, smooth(clamp(f / .08)) * (1 - smooth(clamp(f / lf * 2 - 1))))
        sparks(L, drift.at(t, X + 10, -100), AMBER, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylvara-s1-nock': dict(fn=nock, ts=S(0, 21 * F), ms=25),
    'sylvara-s1-thorn': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'sylvara-s1-tree': dict(fn=tree, ts=S(0, 35 / 30, 1 / 30), ms=1000 / 30, split=True),
}
