"""Nyra S2 Amethyst Eruption — the ground splits over the rune (2026-12-12, kept) and a crown of amethyst shoots up, the tall points in
the middle, the low ones leaning out to the sides; it goes to light and flies apart. The crystals come from Blender (b_curse.py).
No round stone halves beside it (user 2026-12-22)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Debris, Spray, clamp, cracks, flare, hexc, out3, prog, rays, rocks, shock, smooth, sparks

VOID, PLUM, VIOLET, LILAC, PALE = hexc('0d0618'), hexc('3a1466'), hexc('8f3df0'), hexc('d9a4ff'), hexc('fbf0ff')
ARC = [(0, PLUM * 0), (.12, PLUM * .8), (.4, VIOLET * .65), (.8, VIOLET * 1.2 + LILAC * .25), (1.4, LILAC * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
STONE = hexc('3a3040')
F = 1 / 30
HIT = .05
RX, RY = 82, 40


class HD(kit.HD):
    burn = (.13, .10, .16)


BOX, PX = (290, 270, 145, 212), 1.25
_r = random.Random(9)
BIG = [(-36, 86, 10, -.32), (-17, 132, 13.5, -.13), (8, 160, 16.5, .04), (28, 118, 12, .21), (45, 76, 9, .42), (-3, 84, 9, -.05), (18, 74, 8, .16),
       (-60, 72, 9.5, -.52), (66, 80, 10, .56), (-82, 46, 7.5, -.78), (88, 50, 7.5, .80), (-48, 50, 6.5, -.62), (54, 46, 6.5, .30)]          # x, height, radius, lean
SMALL = [(a + _r.uniform(-.1, .1), _r.uniform(.45, .98), _r.uniform(18, 40), _r.uniform(3.6, 6.5), i) for i, a in enumerate(np.linspace(.1, TAU + .1, 22, endpoint=False))]   # angle, distance, height, radius
BITS = [(x, -6 - 130 * (1 - abs(x) / 96) * _r.random(), _r.uniform(-190, 190), _r.uniform(-240, 30), _r.uniform(7, 19), _r.uniform(2.4, 5), _r.uniform(0, TAU), _r.uniform(-10, 10), _r.uniform(.24, .42), i) for i, x in enumerate(_r.uniform(-80, 80) for _ in range(54))]


def state(t):
    """the blow, the light it ends in, how far the crystals are gone, their light: shared with the Blender scene"""
    hit = math.exp(-((t - HIT - .01) / .035) ** 2)
    br, gone = smooth(prog(t, .46, .62)), smooth(prog(t, .58, .66))
    return hit, br, gone, .40 + 1.4 * hit + .95 * br * (1 - gone) + .08 * math.sin(t * 28)


def crystals(ts, px=2.0):
    """origin = the middle of the area on the ground; the hit comes at t = HIT"""
    db = Debris(26, 5, (90, 340), (2, 6.5), spread=70, grav=560)
    sp = Spray(150, 6, (90, 480), (.18, .5), a=(-math.pi, 0), born=(.03, .09), grav=420, flat=1, spread=(50, 12))
    s2 = Spray(110, 9, (40, 260), (.2, .5), born=(.60, .70), grav=120, flat=.9, spread=(44, 50))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        hit, br, gone, e = state(t)
        cracks(B, 0, 0, 104, out3(clamp((t + .01) / .12)) * (1 - smooth(prog(t, .74, .98))), (.7 + 1.2 * hit) * (1 - smooth(prog(t, .5, .95))), ARC, 4, 11, RY / RX)
        z = clamp((t - .02) / .36)
        if z > 0:
            shock(B, 0, 0, 44 + 78 * out3(z), 20 * (1 - z) + 2, 1.8 * (1 - z) ** 1.3, t, ARC, RY / RX, 3)
        g = np.exp(-(((B.X / RX) ** 2 + (B.Y / RY) ** 2)) * 1.0)
        B.add((g * .34 * e * (1 - gone))[..., None] * VIOLET)
        rays(B, 0, -26, 170, 1.25 * hit + .8 * math.exp(-((t - .60) / .05) ** 2), t, ARC, 5, inner=.16)
        for C, side in ((B, 'far'), (L, 'near')):
            blend.lay(C, f'nyra-crystals-{side}', t, 1, 1.0, deep=.10)
        rocks(L, db.at(t, 0, 0, 16, (.55, .85), .4 * hit), .30, VIOLET * .9, (0, -20, 30), LILAC * .5, STONE * .6)
        flare(L, 0, -20, 150, 1.4 * hit + .7 * math.exp(-((t - .60) / .045) ** 2), ARC, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), ARC, 1.9)
        sparks(L, s2.at(t, 0, -52), ARC, 1.8)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'nyra-s2-crystals': dict(fn=crystals, ts=S(0, 32 * F), ms=1000 / 30, split=True)}
