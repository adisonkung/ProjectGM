"""Han S1 Mountain Breaker — his staff grows into a pillar of gold, comes down, and a mountain breaks out of the floor."""
import math
import random

import cv2
import numpy as np

import kit
from extra import crystal
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, clamp, cracks, fire, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, rocks, sample, shock, smoke,
                 smooth, sparks, sstep)

INK, BROWN, AMBER, GOLD, PALE = hexc('140903'), hexc('5a2c08'), hexc('ff8a10'), hexc('ffc95a'), hexc('fff4d6')
SUN = [(0, BROWN * 0), (.12, BROWN * .7), (.4, AMBER * .6), (.8, AMBER * 1.4 + GOLD * .2), (1.4, GOLD * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
STONE = (hexc('2a1c14'), hexc('8d6b4a'), hexc('ffe2b0') * .55)
F = 1 / 30
HIT, SWING = .325, .11                                                      # from ANTICIPATION_PEAK: contact, start of the swing
Q, SW, SH, PX, PY = 3.2, 250, 36, 30, 18


class HD(kit.HD):
    burn = (.16, .13, .07)


_S = None


def staff_sprite():
    """pillar staff along +x: normals, silhouette, (engraving, caps)"""
    global _S
    if _S is None:
        W, H = int(SW * Q), int(SH * Q)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        ax, ay = x / Q - PX, y / Q - PY
        hw = np.full_like(ax, 7.0)
        cap = ((ax < 0) | (ax > 178)).astype(np.float32)
        hw = np.where(cap > 0, 11.0, hw)
        for c in (4, 44, 88, 132, 174):
            hw = np.where(np.abs(ax - c) < 3.2, 9.4, hw)
        for c in (-18, -8, 186, 196):
            hw = np.where(np.abs(ax - c) < 1.6, 12.6, hw)
        A = np.clip((hw - np.abs(ay)) * Q * .8 + .5, 0, 1) * sstep(-26, -25, ax) * (1 - sstep(206, 207, ax))
        h = np.sqrt(np.clip(hw ** 2 - ay ** 2, 0, None))
        v = np.arcsin(np.clip(ay / hw, -1, 1))
        coil = np.abs(np.mod(ax / 22 + v / 3.1, 1) - .5) * 2                    # a dragon-less spiral of light cut into the shaft
        eng = np.exp(-((coil - .5) / .035) ** 2) * (cap < .5) * (hw < 8) + np.exp(-((np.abs(np.mod(ax, 9) - 4.5) - 2.6) / .6) ** 2) * cap * (np.abs(v) < .9) * .9
        h = h - eng * .9 + .3 * sample('fine', x / 240, y / 240, 2)
        N = from_height(cv2.GaussianBlur((h * Q).astype(np.float32), (0, 0), 1.2))
        _S = N, A.astype(np.float32), np.dstack([eng, cap]).astype(np.float32)
    return _S


def staff(L, piv, a, k, t, glow=1.0, erode=0.0):
    N, A, E = staff_sprite()
    off = np.array([SW / 2 - PX, SH / 2 - PY]) * k
    c = np.array(piv) + np.array([off[0] * math.cos(a) - off[1] * math.sin(a), off[0] * math.sin(a) + off[1] * math.cos(a)])
    red = metal(hexc('7a1f12'), GOLD, (c[0], c[1] + 40), np.array([1.0, .85, .7]), 1.1, rim=AMBER * .7, wear=.4, reach=140)
    gold = metal(hexc('d99a30'), GOLD, (c[0], c[1] + 40), np.array([1.05, .95, .75]), 1.4, rim=GOLD * .5, wear=.3, reach=140)

    def shade(n, X, Y, e):
        g = e[..., 1:2]
        v = sample('ridge', X / 110, Y / 110 - t, 5)
        return red(n, X, Y) * (1 - g) + gold(n, X, Y) * g, heat(e[..., 0] * (1.1 + 1.8 * v) * glow, SUN)
    m = None
    if erode > 0:
        def m(X, Y):
            return sstep(erode * 1.25 - .10, erode * 1.25 + .06, sample('fine', X / 120, Y / 120 + t * .4, 8) * .7 + sample('cloud', X / 200, Y / 200, 4) * .3)
    relit(L, N, A, c[0], c[1], k / Q, a, shade, 1, mask=m, extra=E)


def pose(t):
    s = prog(t, SWING, HIT)
    return math.radians(-122 - 8 * smooth(prog(t, 0, SWING)) + 146 * s ** 1.8)


HAND = (-22, -58)


def swing(ts, px=2.0):
    """origin = his feet"""
    w, h, ox, oy = 420, 330, 170, 285
    sp = Spray(90, 3, (30, 150), (.14, .36), born=(0, .25), grav=-20, flat=1, spread=(40, 60))
    for t in ts:
        L = HD(w, h, ox, oy, px)
        g = smooth(clamp(t / .11))
        a, k = pose(t), .42 + .58 * g
        tip = (HAND[0] + 200 * k * math.cos(a), HAND[1] + 200 * k * math.sin(a))
        mid = (HAND[0] + 100 * k * math.cos(a), HAND[1] + 100 * k * math.sin(a))
        L.add((np.exp(-(((L.X - mid[0]) / 90) ** 2 + ((L.Y - mid[1]) / 90) ** 2) * 1.8) * .26 * g)[..., None] * AMBER)
        if t > SWING:
            a0 = pose(max(SWING, t - .10))
            arc(L, *HAND, 214 * k, a + .06, max(.12, a - a0) * 1.4, 120, 1.25, t, SUN, (INK, BROWN * .8), 3, edge=2.8, drift=2.2, cover=.6)
        staff(L, HAND, a, k, t, .9 + 1.4 * math.exp(-abs(t - .10) * 20) + .7 * prog(t, SWING, HIT))
        flare(L, *tip, 80, 1.9 * math.exp(-abs(t - .11) * 26), SUN, (0, math.pi / 2))
        sparks(L, sp.at(t, *mid), SUN, 2)
        yield L


def mountain(ts, px=2.0):
    """origin = the floor under the target"""
    w, h, ox, oy = 440, 340, 215, 265
    rng = random.Random(23)
    peaks = []
    for i, x in enumerate((-92, -66, -44, -22, 2, 26, 50, 76, 100, -34, 14, 62)):
        c = 1 - abs(x - 6) / 135
        peaks.append((x + rng.uniform(-5, 5), rng.uniform(-14, 16) if i < 9 else rng.uniform(12, 20), (46 + 118 * c ** 1.3) * rng.uniform(.85, 1.1) * (1 if i < 9 else .5), (12 + 12 * c) * (1 if i < 9 else .8),
                      x * .34 + rng.uniform(-8, 8), i))
    peaks.sort(key=lambda q: q[1])
    sp = Spray(240, 5, (140, 560), (.26, .74), a=(math.pi * .98, math.pi * 2.02), born=(0, .06), grav=330, spread=(40, 6))
    st = Debris(60, 9, (140, 480), (3.5, 11), a=(-math.pi + .2, -.2), spread=90, born=(0, .05), grav=380)
    s2 = Debris(40, 19, (30, 190), (4, 10), a=(-math.pi + .2, -.2), spread=70, born=(.40, .52), grav=360)

    def feed(f, t):
        if t < .10:
            m = np.exp(-((f.X / 100) ** 2 + ((f.Y + 2) / 16) ** 2)) * sstep(.2, .7, sample('fine', f.X / 170, .4 + t, 2))
            f.splat(m * .8, .30, .8, f.X * 4.2, -330 * np.exp(-(f.X / 80) ** 2) - 40)
        if .42 < t < .54:
            m = np.exp(-((f.X / 80) ** 2 + ((f.Y + 44) / 44) ** 2)) * sstep(.4, .8, sample('fine', f.X / 120, f.Y / 120 - t, 4))
            f.splat(m * .5, .22, .1, None, 60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=300, cool=4.2, fade=1.6, churn=1700, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .60, .88))
        L.add((np.exp(-((L.X / 125) ** 2 + (L.Y / 46) ** 2) * 1.3) * (1.0 * hit + .30 * end) * (.4 + .9 * sample('fine', L.X / 160, L.Y / 60, 3)))[..., None] * AMBER)
        cracks(L, 0, 0, 165, clamp(t / .13), (1.6 * hit + .55) * end, SUN, 21, 11, flat=.38, width=3.8, dark=end)
        for i in range(2):
            z = clamp((t - .05 * i) / .44)
            if 0 < z < 1:
                shock(L, 0, 0, 30 + (165 - 30 * i) * out3(z), 24 * (1 - z) + 3, (2.0 - .6 * i) * (1 - z) ** 1.5, t, SUN, flat=.38, seed=5 + i)
        gone = smooth(prog(t, .42, .60))
        for x, y, hh, wd, lean, sd in peaks:
            v = t - .010 - abs(x) * .0006
            if v <= 0 or gone >= 1:
                continue
            up = out3(clamp(v / .11)) + .08 * math.sin(math.pi * clamp(v / .24))
            key = np.array([1.0, .8, .55]) * (.35 + 1.5 * hit)
            pal = (STONE[0] + AMBER * .10 * hit, STONE[1] * (.75 + .5 * key), STONE[2])
            crystal(L, (x, y + 4), (x + lean * up, y + 4 - hh * up), wd, pal, SUN, t, sd + 3, .55 * hit + .16, 1.0, .58 + .02 * sd % .1, gone=gone, rough=.20)
        fire(L, fl, SUN, .75, t, 1.7)
        smoke(L, fl, hexc('3b2a1c'), hexc('b9905e') * .9, .66 * end, .7 + 1.4 * hit)
        c = 1 - prog(t, 0, .20)
        rays(L, 0, -8, 165, 1.4 * c ** 1.5, t, SUN, 12, .72)
        flare(L, 0, -8, 220, 2.7 * c ** 2, SUN, (0, math.pi / 2))
        rocks(L, st.at(t, 0, -4, 8, (.62, .84)) + s2.at(t, 0, -50, 8, (.72, .88)), np.array([1.15, 1.0, .8]), GOLD * (2.2 * hit + .8), (0, -10, 20), rim=GOLD * math.exp(-t * 2.2), albedo=(.20, .14, .09))
        sparks(L, sp.at(t, 0, -4, 26), SUN)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'han-s1-staff': dict(fn=swing, ts=S(0, HIT, HIT / 11), ms=HIT * 1000 / 11),
    'han-s1-mountain': dict(fn=mountain, ts=S(0, 26 * F), ms=1000 / 30),
}
