"""Sylvara Ultimate Emerald Skyfall — one arrow goes up and the forest answers: a crown of leaves opens over the enemies and
emerald arrows pour out of it without a pause (user 2026-12-10: one shower), each one flowers where it strikes.
Arrows, leaves and flowers come from Blender (b_flora.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)
from extra import hoop

INK, PINE, LEAF, LIME, PALE = hexc('03140a'), hexc('0d5a2c'), hexc('2fd267'), hexc('c4ff9a'), hexc('fdffe9')
WILD = [(0, PINE * 0), (.12, PINE * .9), (.4, LEAF * .75), (.8, LEAF * 1.3 + LIME * .3), (1.4, LIME * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
CLOTH = (PINE * .6, LEAF * .45, LIME * .7, [(0, LEAF * 0), (.5, LEAF * .9), (1, LIME * 1.6)])
F = 1 / 30
RX, RY = 118, 56                                                             # the 3 x 2 on the ground
TOP = -238                                                                   # where the crown of leaves hangs
LOOP = .8
AIM = -1.02                                                                  # the way her arrow goes up
CRX, CRY = 108, 28                                                           # the crown
CROWNBOX, GROUND = (300, 130, 150, 62), (310, 190, 155, 108)
DART, LOOSE, BIT = (40, 90, 20, 78), (130, 130, 65, 65), (50, 50, 25, 25)
CROWN_IN, CROWN_OUT = 9, 15                                                  # frames at 30 fps; the loop has 24
CROWN_TS = [((i + .5) * F, 'in') for i in range(CROWN_IN)] + [(.3 + i * LOOP / 24, 'loop') for i in range(24)] + [((i + .5) * F, 'out') for i in range(CROWN_OUT)]
GROUND_TS = [((i + .5) * F, (i + .5) / 9) for i in range(9)] + [(.3 + i * LOOP / 12, 1.0) for i in range(12)]
crown_in = lambda t: out3(clamp(t / .28))


class HD(kit.HD):
    burn = (.12, .13, .08)


def ascent(ts, px=2.0):
    """origin = the arrow on the string, pointing up; loosed at 0"""
    sp = Spray(70, 4, (60, 300), (.14, .40), a=(-2.4, -.4), born=(0, .05), grav=160, flat=1)
    d = np.array([math.cos(AIM), math.sin(AIM)])
    n = np.array([-d[1], d[0]])
    rng = random.Random(6)
    lv = [(rng.uniform(0, 1), rng.uniform(0, TAU), rng.uniform(9, 24), rng.uniform(.25, .5), rng.uniform(.32, .62), rng.uniform(0, 6), rng.random() < .25) for _ in range(34)]
    for t in ts:
        L = HD(300, 380, 70, 330, px)
        s = 960 * t + 500 * t * t
        c = 1 - prog(t, 0, .24)
        hoop(L, 0, 0, 14 + 46 * out3(1 - c), 10 * c + 1.5, 1.9 * c ** 1.4, t, WILD, 3, .32, AIM, INK)
        flare(L, 0, 0, 120, 2.0 * c ** 2, WILD, (AIM, AIM + math.pi / 2))
        for i in range(3):                                                    # three ribbons of wind wound round its way
            k = np.linspace(0, 1, 70)
            m = (s - 14) * k
            ph = m / 34 - t * 16 + i * TAU / 3
            w = (6 + 13 * (1 - k)) * np.sin(np.pi * np.clip(k * .92 + .05, 0, 1)) ** .6
            p = d * m[:, None] + n * (np.sin(ph) * w)[:, None]
            silk(L, p, (1.0 + 3.6 * np.abs(np.cos(ph))) * np.sin(np.pi * np.clip(k * .94 + .04, 0, 1)) ** .7, t, CLOTH, i + 2, .10 + 1.0 * smooth(prog(t, .14, .46)), 1.2, 1.1)
        fade = 1 - smooth(prog(t, .10, .42))
        blade(L, (0, 0), tuple(d * max(20, s)), 5, 1.3 * fade, t, WILD, 4, INK)
        for u, ph, r, lf, z, w, pt in lv:
            q = (t - u * .16) / lf
            if 0 < q < 1:
                m = u * 330
                x, y = d * m + n * math.sin(ph + q * 5) * r * (1 + q)
                blend.put(L, 'sylvara-petal' if pt else 'sylvara-leaf', (ph * 3 + q * 13) % 16, x, y + 60 * q * q, z, w, clamp((1 - q) * 3), 1.15)
        if s < 400:
            blend.put(L, 'sylvara-dart-loose', int(t * 60) % 6, *(d * (s + 14)), 1.0, 0, 1, 1.15)
            flare(L, *(d * (s + 50)), 74, 1.1, WILD, (AIM, AIM + math.pi / 2))
        sparks(L, sp.at(t), WILD, 2)
        yield L


def ground(ts, px=2.0):
    """origin = the middle of the area. ts = places in GROUND_TS. the light inside the ring; the ring is a render"""
    for i in ts:
        t, grow = GROUND_TS[int(i)]
        L = HD(*GROUND, px)
        a = t / LOOP * TAU
        X, Y = L.X / RX, L.Y / RY
        rho = np.hypot(X, Y)
        k = smooth(grow)
        n = sample('cloud', X * .4 + .1 * math.cos(a) * .25, Y * .3 + .1 * math.sin(a) * .25, 5)
        g = sstep(1.05 * k + .01, .55 * k, rho)
        L.cover(g, PINE * .30 + LEAF * .10 * n[..., None], .40)
        L.add(heat(g * (.04 + .16 * n ** 2 + .22 * sample('ridge', X * .5 + .06 * math.cos(a), Y * .5 + .06 * math.sin(a), 7) ** 2), WILD))
        L.add(heat(np.exp(-((rho - .88 * k) / .012) ** 2) * .5 + np.exp(-((rho - k) / .07) ** 2) * .30, WILD))
        blend.lay(L, 'sylvara-meadow', i, 1, 1.1)
        yield L


_r = random.Random(17)
FALL = []                                                                    # (x, y on the ground, when it lands, which)
for _i in range(30):
    _a, _d = _r.uniform(0, TAU), math.sqrt(_r.random()) * .92
    FALL.append((math.cos(_a) * _d * RX, math.sin(_a) * _d * RY, (_i + _r.random()) / 30, _i))
AIR, STUCK = .17, .30                                                        # seconds on the way down / standing in the ground


def opening(L, k, t):
    """what is seen through the crown: green daylight turning. k = how far it is open"""
    if k <= .02:
        return
    X, Y = L.X / (CRX * .96 * k), (L.Y - TOP) / (CRY * .96 * k)
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    sw = sample('ridge', th / TAU * 2 + .7 * np.log(rho + .05) + t / LOOP, rho * .5, 6)
    hole = sstep(1.0, .55, rho)
    L.cover(hole, PINE * .22, .62 * min(1, k * 1.3))
    L.add(heat(hole * (sw ** 2 * 1.4 + .12) * k, WILD))
    L.add(heat(np.exp(-((rho - .98) / .05) ** 2) * (.4 + sw) * .8 * k, WILD))
    shaft = np.exp(-(L.X / 92) ** 4) * sstep(TOP - 4, TOP + 40, L.Y) * sstep(RY, -20, L.Y)
    L.add(heat(shaft * sample('ridge', L.X / 190, L.Y / 900 - t / LOOP, 8) ** 2 * .34 * k, WILD))


def arrows(L, t, first=-9.0, last=9.0):
    """the shower at time t of its loop; only arrows that leave the crown between first and last"""
    items = []
    for x, y, u, i in FALL:
        for lap in (-1, 0, 1):
            land = (u + lap) * LOOP
            s = t - land
            if -AIR < s < STUCK + .12 and first <= land - AIR <= last:
                items.append((y, x, i, s, land))
    for y, x, i, s, land in sorted(items):
        if s < 0:
            k = 1 + s / AIR
            yy = TOP + 6 + (y - TOP - 6) * k
            xx = x * (.74 + .26 * k)
            al = 1 if first < -1 else clamp((t - land + AIR) / .05)
            blade(L, (xx, max(TOP, yy - 34 - 120 * min(1, k * 2))), (xx, yy - 30), 2.4, .9 * al, t, WILD, 3, INK)
            blend.put(L, 'sylvara-dart', (i + int(t * 40)) % 6, xx, yy, 1.18, 0, al, 1.25)
            L.add(heat(np.exp(-(((L.X - xx) / 6) ** 2 + ((L.Y - yy + 9) / 12) ** 2)) * .7 * al, WILD))
            continue
        al = 1 - smooth(prog(s, STUCK - .06, STUCK + .12))
        c = 1 - prog(s, 0, .16)
        z = clamp(s / .22)
        shock(L, x, y, 6 + 24 * out3(z), 7 * (1 - z) + 1, 1.7 * (1 - z) ** 1.4, t, WILD, .40, 3)
        blend.put(L, 'sylvara-dart-stuck', i % 4, x, y, 1.12, .05 * math.sin(s * 60) * c, al, 1.08 + .6 * c)
        blend.put(L, 'sylvara-rose', 9 * out3(clamp((s - .02) / .12)), x, y + 1, .62, 0, al, .95 + .4 * c)
        if c > 0:
            rays(L, x, y - 6, 34, 1.1 * c ** 2, t, WILD, 4, inner=.1)
            flare(L, x, y - 4, 56, 1.7 * c ** 2, WILD, (0, math.pi / 2))


RAIN = (330, 400, 165, 318)


def rain(ts, px=2.0):
    """origin = the middle of the area on the ground. ts = places in CROWN_TS: the crown opens and the first arrows leave it,
    the loop, then the last ones land while the crown falls apart"""
    for i in ts:
        L = HD(*RAIN, px)
        t, mode = CROWN_TS[int(i)]
        if mode == 'in':
            opening(L, crown_in(t), t)
        elif mode == 'loop':
            opening(L, 1, t)
        else:
            opening(L, 1 - smooth(prog(t, 0, .26)), .6 + t)
        blend.lay(L, 'sylvara-crown', i, 1, 1.1, dy=TOP)
        if mode == 'in':
            arrows(L, t - .3, -.3 - AIR * .8, 0)
        elif mode == 'loop':
            arrows(L, (t - .3) % LOOP)
        else:
            arrows(L, 2.7 % LOOP + t, -9, 2.7 % LOOP)
        yield L


def burst(ts, px=2.0):
    """origin = the feet in a struck cell: petals and leaves thrown up"""
    rng = random.Random(8)
    fl = [(rng.uniform(-2.7, -.44), rng.uniform(70, 230), rng.uniform(.40, .72), rng.uniform(0, 16), rng.choice((-1, 1)) * rng.uniform(20, 44), rng.uniform(.28, .44), rng.random() < .55) for _ in range(20)]
    sp = Spray(40, 5, (80, 330), (.12, .32), a=(-math.pi, 0), grav=300, flat=1)
    for t in ts:
        L = HD(130, 130, 65, 96, px)
        c = 1 - prog(t, 0, .26)
        z = clamp(t / .30)
        shock(L, 0, 0, 10 + 34 * out3(z), 10 * (1 - z) + 1.2, 1.6 * (1 - z) ** 1.4, t, WILD, .40, 3)
        rays(L, 0, -8, 54, 1.0 * c ** 2.2, t, WILD, 4, inner=.12)
        for a, v, z, ph, w, lf, pt in fl:
            q = t / lf
            if q < 1:
                blend.put(L, 'sylvara-petal' if pt else 'sylvara-leaf', (ph + w * t) % 16, math.cos(a) * v * t, -4 + math.sin(a) * v * t + 260 * t * t, z, ph, clamp((1 - q) * 3), 1.1)
        flare(L, 0, -10, 80, 1.6 * c ** 2.4, WILD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), WILD, 2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylvara-ult-loose': dict(fn=ascent, ts=S(0, 15 * F), ms=1000 / 30),
    'sylvara-ult-meadow-in': dict(fn=ground, ts=list(range(9)), ms=1000 / 30),
    'sylvara-ult-meadow': dict(fn=ground, ts=list(range(9, 21)), ms=LOOP * 1000 / 12),
    'sylvara-ult-open': dict(fn=rain, ts=list(range(9)), ms=1000 / 30),
    'sylvara-ult-skyfall': dict(fn=rain, ts=list(range(9, 33)), ms=LOOP * 1000 / 24),
    'sylvara-ult-close': dict(fn=rain, ts=list(range(33, 48)), ms=1000 / 30),
    'sylvara-ult-strike': dict(fn=burst, ts=S(0, 13 * F), ms=1000 / 30),
}
