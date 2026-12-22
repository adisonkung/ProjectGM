"""Garrick S1 Brace for Impact — a lion shield as tall as a door comes down behind him and bites into the ground; two more slide out of
it and lock: a wall. While he braces, only its outline stays, drawn in cold light, breathing. The shields are modelled in b_guard.py."""
import math

import numpy as np

import blend
import kit
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smooth, sparks, sstep

NIGHT, STEEL, AZURE, ICE, GOLD, PALE = hexc('0a1020'), hexc('8fa0b8'), hexc('2f7dff'), hexc('a9dcff'), hexc('d9a24a'), hexc('f6fbff')
COLD = [(0, AZURE * 0), (.12, AZURE * .35), (.4, AZURE * .95), (.8, AZURE * 1.5 + ICE * .3), (1.4, ICE * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
STONE = hexc('5a5248')
F = 1 / 30
DOWN = .167                                                                  # it hits the ground when the skill takes effect


class HD(kit.HD):
    burn = (.09, .11, .14)


BOX, GUARD = (300, 312, 150, 266), (190, 200, 95, 170)
H0, H1 = 158, 116                                                            # the shield behind him, the two that lock on


def pose(t):
    """(x, foot, height, angle, light, is it there) of the three shields: shared with the Blender scene"""
    q = t - DOWN
    y = -92 * (1 - clamp(t / DOWN) ** 2.2) + (3.0 * math.sin(clamp(q / .10) * math.pi) if q > 0 else 0)
    hit = math.exp(-(q / .05) ** 2) if q > -.03 else 0
    slide = out3(clamp((q - .05) / .15)) if q > 0 else 0
    side = math.exp(-((q - .20) / .05) ** 2)
    return [(0, y, H0, 0, hit, t < .97)] + [(s * 66 * slide, y - 5, H1, s * .13 * slide, side, slide > .02 and t < .97) for s in (-1, 1)]


def flames(L, side, e, t, rx=56, ry=19, seed=3, ph=None):
    """low blue fire on a ring round his feet; ph 0..1 closes the loop"""
    X = np.clip(L.X / rx, -1, 1)
    yb = side * np.sqrt(np.clip(1 - X * X, 0, 1)) * ry
    up = (yb - L.Y)
    c, d = (math.cos(ph * TAU) * .12, math.sin(ph * TAU) * .12) if ph is not None else (t * .4, t * 1.6)
    n = sample('ridge', L.X / 62 + seed * .2 + c, L.Y / 90 + d, seed)
    m = sample('cloud', L.X / 80 + c * 2, .3 + d * .6, seed + 1)
    h = 8 + 26 * m
    q = up / h
    i = (q > -.12) * np.clip(1 - np.maximum(q, 0), 0, 1) ** 1.6 * np.exp(-np.maximum(-q, 0) * 9) * (.25 + 1.6 * n ** 1.8) * (np.abs(L.X) < rx * .995)
    L.add(heat(i * e, COLD))


def wall_(ts, px=2.0):
    """origin = his feet; it lands at t = DOWN"""
    db = Debris(22, 5, (60, 230), (1.8, 5), spread=60, grav=460)
    sp = Spray(120, 6, (70, 330), (.18, .5), a=(-math.pi, .05), born=(DOWN - .01, DOWN + .03), grav=420, flat=.9, spread=(54, 5))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        q = t - DOWN
        hit = math.exp(-(q / .05) ** 2) if q > -.03 else 0
        a = clamp((t + .01) / .05)
        gone = smooth(prog(t, .62, .96))
        keep = None if gone <= 0 else sstep(gone * 1.2 - .12, gone * 1.2 + .05, sample('fine', B.X / 90, B.Y / 90, 5) * .7 + .3 * np.clip(-B.Y / 160, 0, 1))
        B.add((np.exp(-((B.X / 86) ** 2 + ((B.Y + 60) / 84) ** 2)) * (.10 + .55 * hit) * a * (1 - gone))[..., None] * AZURE)
        if q > 0:
            cracks(B, 0, 0, 96, out3(clamp(q / .10)), (.9 * math.exp(-q * 5) + .35) * (1 - gone), COLD, 6, 11, dark=1 - gone)
            z = clamp(q / .40)
            shock(B, 0, 0, 24 + 92 * out3(z), 15 * (1 - z) + 2, 1.6 * (1 - z) ** 1.3, t, COLD, .34, 3)
        rays(B, 0, -20, 140, .95 * hit, t, COLD, 4, inner=.25)
        blend.lay(B, 'garrick-shields', max(t, 0), a, 1.25, mask=keep, deep=.04)
        if gone > 0:
            B.add(heat(np.exp(-((keep - .45) / .24) ** 2) * .8 * (1 - gone) * (B.a > .05), COLD))
        if q > .16:
            k = math.exp(-((q - .20) / .045) ** 2)
            for s in (-1, 1):
                flare(B, s * 40, -78, 54, 1.0 * k, COLD, (0, math.pi / 2))
        if gone > 0:
            blend.shine(B, 'garrick-outline', 0, 1.0 * gone)
        if q > 0:
            f = clamp(q / .1)
            flames(B, -1, .9 * f, t, 74, 25)
            flames(L, 1, .9 * f * (1 - .4 * gone), t, 74, 25, 5)
            rocks(L, db.at(q, 0, 0, 14, (.5, .8), .3 * hit), .32, AZURE * .8, (0, -16, 30), ICE * .5, STONE * .5)
        flare(L, 0, -4, 150, 1.6 * hit, COLD, (0,))
        sparks(L, sp.at(t, 0, -2, 30), COLD, 2.0)
        yield B, L


LOOP = 36


def guard(ts, px=2.0):
    """for as long as he braces: the outline and the fire line, one breath per loop"""
    for t in ts:
        ph = t / LOOP
        B, L = HD(*GUARD, px), HD(*GUARD, px)
        br = .5 - .5 * math.cos(ph * TAU)
        f = .60 + .70 * sample('ridge', B.X / 110 + .3, B.Y / 130 + .16 * math.sin(ph * TAU), 4)   # light wanders over it
        blend.shine(B, 'garrick-outline', 0, .52 + .30 * br, f)
        flames(B, -1, .62, 0, 60, 20, 3, ph)
        flames(L, 1, .62, 0, 60, 20, 5, ph)
        for i in range(9):                                                    # motes
            b = (ph + i / 9 * 3.7) % 1
            a = i * 2.4
            C = L if math.sin(a) > 0 else B
            C.add(heat(np.exp(-(((C.X - math.cos(a) * 58) ** 2 + (C.Y - math.sin(a) * 19 + 64 * b) ** 2) / 1.7)) * 1.6 * math.sin(math.pi * b), COLD))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'garrick-s1-wall': dict(fn=wall_, ts=S(0, 30 * F), ms=1000 / 30, split=True),
    'garrick-s1-guard': dict(fn=guard, ts=list(range(LOOP)), ms=40, split=True),
}
