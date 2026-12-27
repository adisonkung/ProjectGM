"""Goblin King, F7, below half his life. Thorn Fury — the briars he rules burst out of the ground, whip over his head and lie down again as
a living wreath round his feet; the five points of his crown take fire and he burns with red rage until the fight is over.

The briars are stand-ins (standin.py) until the Blender version."""
import math
import random

import numpy as np

import kit
import titan as T
from goblinking import BLOOD, COAL, EMBER, GOLD, MOLTEN, PALE, RUBY, WINE
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from standin import bark, thorn
from vapor import flames

F = 1 / 30
FL = .40
T0 = 1.6                                                                      # the loop repeats after this
ON = 1.2                                                                      # length of the opening
STEM, TIP = hexc('4a2420') * 1.1, hexc('ffb27a') * .9
RAGE = [(0, RUBY * 0), (.10, WINE * .55), (.32, RUBY * .55), (.68, RUBY * 1.25 + EMBER * .35), (1.15, RUBY * 1.4 + GOLD * 1.5), (1.9, GOLD * 2.4 + PALE * 1.6), (3.2, PALE * 7)]


class HD(kit.HD):
    burn = (.18, .09, .03)


# ------------------------------------------------------------------ the wreath
WRX = 92
_r = random.Random(5)
STRANDS = [(TAU * i / 3, 5.4 - .7 * i, 40 + i, 5 + i % 2) for i in range(3)]                          # phase of the braid, half width, seed, turns
HOOKS = [[(TAU * (j + _r.uniform(-.3, .3)) / 17, _r.choice((-1, 1)), _r.uniform(10, 17)) for j in range(17)] for _ in range(3)]


def strand(i, ph, n=240, grow=1.0):
    """strand i of the braided wreath: a closed ring on the ground that breathes. -> x, y, depth, angle"""
    b, w, sd, m = STRANDS[i]
    a = np.linspace(0, TAU * grow, n) + .6 + i * 2.1
    br = m * a + b
    r = WRX + 7.5 * np.cos(br) + 2.2 * np.sin(3 * a + TAU * ph + i)
    z = 8.5 + 7.0 * np.sin(br) + 1.8 * np.sin(2 * a - TAU * ph + i * 2)
    return np.stack([np.cos(a) * r, np.sin(a) * r * FL - z], 1), np.sin(br), a


def wreath(B, L, ph, e, light):
    """far half on B, near half on L"""
    if e < .04:
        return
    for A, front in ((B, False), (L, True)):
        A.cover(np.exp(-((np.hypot(A.X, (A.Y - 3) / FL) - WRX) / 13) ** 2) * ((A.Y > 0) if front else (A.Y <= 0)) * .55 * e, COAL * .7)
        seg = []
        for i in range(3):
            p, dep, a = strand(i, ph, grow=max(.02, e))
            on = (np.sin(a) > 0) == front
            cut = np.flatnonzero(np.diff(on.astype(int) * 2 + (dep > 0)) != 0) + 1
            for c in np.split(np.arange(len(a)), cut):
                if on[c[0]] and len(c) > 1:
                    c = np.arange(max(0, c[0] - 2), min(len(a), c[-1] + 3))
                    seg.append((dep[c].mean() + (0 if not front else 0), i, c, p, a))
        for dep, i, c, p, a in sorted(seg, key=lambda s: s[0]):
            _, w, sd, m = STRANDS[i]
            tip = np.minimum(1, (len(p) - 1 - c) / 12) if e < 1 else np.ones(len(c))
            for ha, side, ln in HOOKS[i]:                                       # thorns of this piece
                k = ((ha - a[c[0]]) % TAU)
                if k < a[c[-1]] - a[c[0]]:
                    j = c[0] + int(np.searchsorted(a[c], a[c[0]] + k))
                    j = min(j, len(p) - 2)
                    t0 = math.atan2(*(p[j + 1] - p[j - 1])[::-1])
                    out = t0 + side * 1.15
                    if math.sin(out) > .35:                                     # they look up and outward, never into the ground
                        out = t0 - side * 1.15
                    thorn(A, p[j][0], p[j][1], ln * min(1, e * 1.3), out, max(1.6, w * .55), STEM * 1.3, TIP)
            bark(A, p[c], np.maximum(w * tip, .3), STEM, seed=sd, rough=.9, kcol=(1.5, 1.2, 1.0), amb=(.40, .32, .34), under=RUBY * (.7 + 1.1 * light), foot=6, reach=26,
                 stops=RAGE, sap=.95 + 1.6 * light, run=ph + i / 3, twist=3.0)


# ------------------------------------------------------------------ the crown of fire
CROWN = [(15 + 13 * i, -119 + 3.2 * i * i * .5, (58, 44, 34)[abs(i)], (8.5, 6.6, 5.2)[abs(i)], -math.pi / 2 + .30 * i, 1 + abs(i) % 2, 3 + i) for i in range(-2, 3)]
CAPE = [(-52 + 11 * i, -70 - 9 * i - (i % 3) * 5, 46 + 7 * ((i * 5) % 4), 9.5 + (i % 3) * 1.5, -math.pi / 2 - .55 + .05 * i, 1 + i % 2, 11 + i * 1.7) for i in range(7)]


def crown(L, ph, e, burst):
    """the points of his own crown stand in flames, half as high as he is"""
    flames(L, sorted(CROWN, key=lambda q: q[2]), ph, e, RAGE, WINE * .7, burst)
    x, y = 15, -114
    q = np.hypot((L.X - x) / 27, (L.Y - y) / 7.0)
    n = sample('ridge', np.arctan2((L.Y - y) / 7, (L.X - x) / 27) / TAU * 2 + ph, q * .3, 4)
    L.add(heat(np.exp(-((q - 1) / .13) ** 2) * (.5 + 1.1 * n) * e * sstep(-.9, .3, (L.Y - y) / 7), RAGE))
    L.add(heat(np.exp(-(((L.X - x) / 34) ** 2 + ((L.Y - y + 22) / 34) ** 2)) * (.16 + .5 * burst) * e, RAGE))


_r = random.Random(9)
MOTES = [(_r.uniform(-100, 100), _r.random(), _r.uniform(70, 190), _r.uniform(.5, 1.5), _r.randrange(1, 3), _r.uniform(-26, 34)) for _ in range(44)]


def aura(B, L, ph, e, burst=0.0, vines=1.0):
    beat = .5 + .5 * math.cos(TAU * ph)
    rho = np.hypot(B.X, B.Y / FL)
    th = np.arctan2(B.Y / FL, B.X) / TAU
    n = sample('ridge', th * 3 + ph, rho / 260, 5)
    B.cover(np.exp(-(rho / 96) ** 4) * .35 * e, COAL)
    B.add(heat((np.exp(-(rho / 84) ** 2) * (.14 + .55 * n ** 1.5) + np.exp(-((rho - WRX) / 16) ** 2) * .22) * e * (.8 + .35 * beat + burst), RAGE))
    B.add((np.exp(-(((B.X + 4) / 82) ** 2 + ((B.Y + 66) / 74) ** 2)) * (.20 + .06 * beat) * e)[..., None] * RUBY)
    flames(B, CAPE, ph, e, RAGE, WINE * .7, burst)
    wreath(B, L, ph, vines, .5 * beat + burst)
    crown(L, ph, e, burst)
    for A, k in ((B, 0), (L, 1)):
        it = []
        for x, b, h, w, m, y0 in MOTES[k::2]:
            q = (b + ph * m) % 1
            yy = y0 * FL - h * q
            xx = lambda s: x * (1 - .25 * s) + 7 * math.sin(s * 7 + x)
            it.append((xx(q - .03), yy + h * .03, xx(q), yy, w, math.sin(math.pi * q) * e))
        sparks(A, it, RAGE, 1.7)


def fury(ts, px=1.25):
    for t in ts:
        B, L = HD(330, 310, 165, 246, px), HD(330, 310, 165, 246, px)
        aura(B, L, t / T0, 1.0)
        yield B, L


# ------------------------------------------------------------------ the outbreak
_r = random.Random(31)
WHIPS = [(TAU * (i + .5) / 9 + _r.uniform(-.12, .12), _r.uniform(128, 182), _r.uniform(5.0, 7.4), 60 + i, _r.uniform(0, .07), _r.uniform(-.25, .25)) for i in range(9)]


def whip(q, t):
    """a briar that shoots up out of the ground, arches over him and falls outward"""
    a, h, w, sd, lag, bow = q
    u = out3(clamp((t - .16 - lag) / .20))
    fall = smooth(prog(t, .46 + lag, .86 + lag))
    n = 46
    k = np.linspace(0, 1, n) * max(u, .02)
    c, s = math.cos(a), math.sin(a)
    r0 = 46 + 40 * fall
    lean = -1.0 * (1 - fall) * k ** 2 * 26 + fall * 88 * np.sin(k * 1.7) + 5 * np.sin(k * 7 - t * 9 + sd)
    z = h * np.sin(k * (1.45 + 1.2 * fall)) / 1.0 * (1 - .86 * fall)
    x = c * (r0 + lean) + bow * 60 * k ** 2 * (1 - fall)
    y = s * (r0 + lean) * FL + 2 - z
    return np.stack([x, y], 1), (w * (1 - np.linspace(0, 1, n)) ** .75 + .5) * (u > .02)


def outbreak(ts, px=1.25):
    """origin = his feet; ends in the state the loop begins with"""
    db = Debris(56, 6, (110, 330), (1.8, 6), spread=100, grav=430, born=(.14, .24))
    sp = Spray(170, 7, (120, 460), (.25, .75), a=(-math.pi - .1, .1), born=(.14, .24), grav=240, flat=.95, spread=(60, 10))
    dst = T.Dust(34, 5, 70, 85, (12, 24), (.5, .95), FL)
    r = random.Random(4)
    inn = [(r.uniform(0, TAU), r.uniform(90, 190), r.uniform(0, .06), r.uniform(.4, 1.3)) for _ in range(90)]
    for t in ts:
        B, L = HD(460, 330, 230, 262, px), HD(460, 330, 230, 262, px)
        hit = math.exp(-((t - .17) / .055) ** 2) if t < .17 else math.exp(-(t - .17) / .12)
        rise = smooth(prog(t, .20, .55))
        cracks(B, 0, 4, 165, out3(clamp((t - .06) / .22)), (.5 + 1.6 * hit) * (1 - smooth(prog(t, .7, 1.15))), RAGE, 6, 12, FL, dark=.9 * (1 - smooth(prog(t, .75, 1.18))), width=3.4)
        it = []
        for a, d, b, w in inn:                                                  # the ground gives him its fire
            z = (t - b) / .17
            if 0 < z < 1:
                f = lambda q: (math.cos(a) * d * (1 - q ** 1.6), math.sin(a) * d * FL * (1 - q ** 1.6) - 60 * q ** 2)
                it.append((*f(max(0, z - .18)), *f(z), w, z ** .5))
        sparks(L, it, RAGE, 1.6)
        rays(B, 4, -70, 230, 1.5 * hit * (t > .10) + .35 * rise * (1 - smooth(prog(t, .6, 1.1))), t * .5, RAGE, 5, inner=.08, n=1.2)
        T.puffs(B, dst.at(t - .16, front=False, alpha=.7), hexc('8a6a58') * .8)
        vines = smooth(prog(t, .52, 1.08))
        aura(B, L, (t - ON) / T0, rise, .9 * hit * (t > .17), vines)
        for q in sorted(WHIPS, key=lambda q: math.sin(q[0])):
            gone = smooth(prog(t, .80 + q[4], 1.06 + q[4]))
            if t < .16 + q[4] or gone >= 1:
                continue
            p, w = whip(q, t)
            A = B if math.sin(q[0]) < 0 else L
            n = len(p)
            rr = random.Random(q[3])
            for j in range(4, n - 5, 5):
                t0 = math.atan2(*(p[j + 1] - p[j - 1])[::-1])
                sd = 1 if (j // 5) % 2 else -1
                thorn(A, p[j][0], p[j][1], rr.uniform(9, 15) * clamp(w[j] / 3), t0 + sd * 1.05, max(1.2, w[j] * .55), STEM * 1.3, TIP, (1 - gone))
            bark(A, p, w, STEM, seed=q[3], rough=.9, kcol=(1.5, 1.2, 1.0), amb=(.40, .32, .34), under=RUBY * 1.6, foot=6, reach=60, stops=RAGE, sap=1.5 + 2 * hit, run=t * 1.4, twist=3.0, gone=gone)
        for b, s in ((.17, 1.0), (.25, .65), (.36, .4)):
            z = clamp((t - b) / .5)
            if 0 < z < 1:
                shock(B if s < 1 else L, 0, 2, 26 + 185 * out3(z), 22 * (1 - z) + 3, 2.0 * s * (1 - z) ** 1.4, t, RAGE, FL, 3)
        T.puffs(L, dst.at(t - .16, front=True, alpha=.55), hexc('8a6a58') * .8)
        flare(L, 15, -128, 170, 1.5 * math.exp(-((t - .34) / .07) ** 2), RAGE, (0, math.pi / 2))
        kit.rocks(L, db.at(t, 0, 0, 10, fade=(.7, 1.0)), .5, RUBY, (0, 0, 30), albedo=(.15, .11, .09))
        sparks(L, sp.at(t, 0, 0, floor=40), RAGE, 1.9)
        yield B, L


JOBS = {
    'goblin-king-fury-on': T.job(outbreak, ON, 24),
    'goblin-king-fury': T.job(fury, T0, 20),
}
