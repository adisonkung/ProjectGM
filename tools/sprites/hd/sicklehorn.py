"""Sicklehorn, F13, a stag whose antlers have grown into sickles. Moon Snare — a horned moon fills between his antlers while threads of light spread
through the soil; under every hero he looked at six sickles of bone come up and close over him, threads spun from tip to tip, and hold for as long
as the root lasts. Crescent Gore — he drops his head and charges without moving: antlers three
lanes wide run under the turf behind a horned moon of light, and their tines break out one after another, every one a sickle."""
import math
import random

import numpy as np

import kit
from blend import lay, put
from kit import (TAU, Debris, Spray, clamp, curve, flare, heat, hexc, out3, prog, sample, shock, smooth, sparks, sstep)
from titan import job, rubble

FL = .46
AQUA, TEAL, VIOLET, INK, ICE, PEARL = hexc('5ff5ff'), hexc('1a9fd6'), hexc('8a4dff'), hexc('0a0a26'), hexc('dcfdff'), hexc('f4f6ff')
GLOW = [(0, AQUA * 0), (.10, VIOLET * .16), (.32, VIOLET * .34 + TEAL * .22), (.70, TEAL * .9 + VIOLET * .35), (1.15, AQUA * 2.0), (1.9, AQUA * 2.4 + ICE * 2.0), (3.2, ICE * 8)]


class HD(kit.HD):
    burn = (.10, .12, .12)


# ------------------------------------------------------------------ what Blender models (b_sickle)
UP = math.sqrt(1 - FL * FL)
NH = 90                                                                      # points along a horn
SNAREBOX = (190, 180, 95, 140)
GOREBOX = (460, 400, 215, 262)
SNARE_POSES = [i / 10 for i in range(11)] + [10 + (i + .5) / 24 for i in range(24)] + [20 + i / 8 for i in range(9)]
HORNS = [(-1, -37, -10, 92, 0), (1, 37, -10, 92, 1), (-1, -16, -18, 106, 2), (1, 16, -18, 106, 3), (-1, -35, 13, 62, 4), (1, 35, 13, 62, 5)]


def horn_up(i, q):
    """how far horn i is out of the ground when the snare is at q (0..1 = .30 s)"""
    return out3(clamp((q - (.0, .04, .10, .14, .20, .24)[i]) / .66))


def horn3(i, up, sway=0.0, drop=0.0):
    """one sickle of the snare in the round: out of the ground, outwards, and over to the middle"""
    s, x, y, h, _ = HORNS[i]
    X, Y = x, -y / FL
    R = math.hypot(X, Y)
    far = h > 80
    c = curve([(0, -6), (12, h * .28), (12, h * .62), (-4, h * .93), (-R * (.80 if far else .42), h * (1.03 if far else 1.12))], NH)
    k = np.linspace(0, 1, NH) * max(up, .03)                                 # it pushes out with its point first
    j = np.arange(NH)
    rr, zz = np.interp(k * (NH - 1), j, c[:, 0]), np.interp(k * (NH - 1), j, c[:, 1])
    rr = rr + sway * 2.4 * k ** 2 + 30 * drop * k ** 1.6
    zz = zz - 34 * drop * k ** 1.5 - 18 * drop ** 2
    e = np.linspace(0, 1, NH)
    return np.stack([X + X / R * rr, Y + Y / R * rr, zz / UP], 1), (6.8 if far else 6.2) * np.clip(1 - e, 0, 1) ** .66 * (.55 + .45 * up) + .12


def seen(p):
    """a point of the world on the canvas"""
    return np.array([p[0], -p[1] * FL - p[2] * UP])


def tine3(q, up):
    """a sickle as tall as a man, hooked forward"""
    x, y, h, b, sd = q
    c = curve([(-4, -8), (-14, h * .34), (-9, h * .69), (h * .16, h * .97), (h * .50, h * 1.0)], NH)
    k = np.linspace(0, 1, NH) * max(up, .03)
    j = np.arange(NH)
    X, Z = np.interp(k * (NH - 1), j, c[:, 0]), np.interp(k * (NH - 1), j, c[:, 1])
    e = np.linspace(0, 1, NH)
    return np.stack([x + X, -y / FL + 10 * math.sin(sd) * k ** 1.4, Z / UP], 1), (10.8 if h > 90 else 9.2) * np.clip(1 - e, 0, 1) ** .64 * (.5 + .5 * min(1, up)) + .12


def crescent(L, x, y, r, turn, yaw, e=1.0, alpha=1.0, n=None, gone=0.0):
    """the horned moon; (x, y) = the middle of its outer circle, turn = in the picture, yaw -1..1 = how it faces"""
    if gone <= 0:
        return put(L, 'sickle-moon', yaw, x, y, r / 47, turn, alpha, .7 + .5 * e)
    T = type(L)(L.w, L.h, L.ox, L.oy, L.px)
    put(T, 'sickle-moon', yaw, x, y, r / 47, turn, alpha, .7 + .5 * e)
    q = sample('fine', L.X / 70, L.Y / 70, 5) * .75 + .25 * np.clip((y + r - L.Y) / (2 * r), 0, 1)
    k = gone * 1.35 - .05
    m = sstep(k - .08, k + .07, q)[..., None]
    L.c, L.light = L.c * (1 - T.a[..., None] * m) + T.c * m, L.light * (1 - T.a[..., None] * m)
    L.a = L.a * (1 - T.a * m[..., 0]) + T.a * m[..., 0]
    L.add(heat(np.clip(T.a, 0, 1) * np.exp(-((q - k) / .05) ** 2) * 1.2 * alpha, GLOW))


def threads(L, seed, reach, u, e, t, n=11, stops=GLOW, width=1.0):
    """fungus threads running through the soil: soft, winding, forking; u = how far"""
    r = random.Random(seed)
    it = []
    for i in range(n):
        a = TAU * (i + r.uniform(-.3, .3)) / n
        ln = reach * r.uniform(.6, 1.05)
        for f in range(3):
            if f:
                a0, b0 = a + r.uniform(-.7, .7), r.uniform(.25, .6)
            else:
                a0, b0 = a, 0.0
            px = py = 0.0
            aa, wob = a, r.uniform(0, TAU)
            m = 22
            for j in range(m):
                q = j / m
                if q > b0:
                    aa = a0 + .42 * math.sin(q * 9 + wob)
                nx, ny = px + math.cos(aa) * ln / m, py + math.sin(aa) * ln / m
                if b0 <= q and q < u * 1.05:
                    k = min(1, (u * 1.05 - q) * 6)
                    flow = .55 + .45 * math.cos((q * 2.2 - t * 1.4 + i * .37) * TAU)
                    it.append((px, py * FL, nx, ny * FL, width * (1.5 if f == 0 else .9) * (1 - .6 * q), k * flow * (1 - q) ** .5))
                px, py = nx, ny
    m = L.streaks(it)
    L.cover(L.blur(m, 1.5) * 1.2, INK, .5 * min(1, e))
    L.add(heat((m * 1.2 + L.blur(m, 2.2) * .8) * e, stops))


def cap(L, x, foot, u, e, seed=1):
    """a few small shining mushrooms, u = how far they have come up"""
    if u < .06:
        return
    L.add(heat(np.exp(-(((L.X - x) / 13) ** 2 + ((L.Y - foot + 5) / 9) ** 2)) * .30 * e * u, GLOW))
    put(L, 'sickle-shrooms', seed % 5, x, foot, u * (.78 + .22 * ((seed * 37) % 5) / 4), 0, 1.0, .7 + .5 * e)


CAPS = [(random.Random(40 + i).uniform(0, TAU), random.Random(80 + i).uniform(40, 118), 5 + 8 * random.Random(120 + i).random(), 4 + 4.5 * random.Random(160 + i).random(), .2 + 1.1 * random.Random(200 + i).random()) for i in range(26)]
HX, HY = 24, -104                                                            # between the antlers while he lifts his head


def moonrise(ts, px=1.5):
    """origin = his feet, 1.8 s"""
    r = random.Random(5)
    lf = [(r.uniform(0, TAU), r.uniform(60, 130), r.uniform(0, 1.35), r.uniform(.35, .6), r.uniform(.5, 1.3), r.uniform(.4, 1.3)) for _ in range(120)]
    for t in ts:
        B, L = HD(340, 260, 170, 205, px), HD(340, 260, 170, 205, px)
        k = smooth(clamp(t / 1.6))
        last = smooth(prog(t, 1.45, 1.78))
        g = sample('cloud', B.X / 170 - t * .1, B.Y / 60, 4)
        rho = np.hypot(B.X, B.Y / FL)
        B.cover(np.exp(-(rho / 128) ** 2) * k * (.35 + .5 * g), INK, .62)
        threads(B, 5, 142, out3(clamp(t / 1.3)), .55 + .6 * k, t)
        for a, q, h, w, b in sorted(CAPS, key=lambda c: math.sin(c[0])):
            u = out3(clamp((t - b) / .35))
            y = math.sin(a) * q * FL
            cap(L if y > 4 else B, math.cos(a) * q, y, u * (.6 + .4 * h / 13), .8 + .5 * math.sin(t * 4 + a * 5), int(a * 10))
        # night round the horns, and the moon in it
        dx, dy = B.X - HX, B.Y - HY
        rr = np.hypot(dx, dy)
        n = sample('cloud', np.arctan2(dy, dx) / TAU * 2 + t * .1, rr / 200 - t * .1, 6)
        B.cover(np.exp(-(rr / 62) ** 2) * sstep(.2, .7, n + .4 * np.exp(-(rr / 40) ** 2)) * k, INK + VIOLET * (.10 * n)[..., None], .85)
        B.add(heat(np.exp(-(rr / 58) ** 2) * (.30 * k + .5 * last), GLOW))
        crescent(B, HX, HY, 44 * (.35 + .65 * out3(clamp(t / .9))), .08 * math.sin(t * 2), -.9 + 1.0 * out3(clamp(t / 1.5)), .3 + .7 * k + 1.0 * last, clamp(t / .35), gone=1 - clamp(t / .7 + .1))
        it = []
        for a, q0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (HX + math.cos(a + bend * u) * q0 * (1 - u) ** .8, HY + math.sin(a + bend * u) * q0 * (1 - u) ** .8)
                it.append((*f(max(0, z - .07)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it[::2], GLOW, 1.1)
        sparks(B, it[1::2], GLOW, 1.2)
        flare(L, HX, HY + 26, 110 * (.4 + .6 * last), 1.1 * last, GLOW, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ the snare
def snare(mode, T0=1.5):
    def fn(ts, px=2.0):
        r = random.Random(6)
        mo = [(r.uniform(-34, 34), r.uniform(-8, 14), r.random(), r.uniform(40, 84), r.uniform(.4, 1.2)) for _ in range(22)]
        sp = Spray(70, 4, (60, 280), (.2, .5), a=(-math.pi, 0), born=(0, .10), grav=140, spread=(34, 10))
        db = Debris(26, 5, (70, 230), (1.4, 3.8), spread=70, grav=420, born=(0, .10))
        for t in ts:
            B, L = HD(190, 180, 95, 140, px), HD(190, 180, 95, 140, px)
            on, off = mode == 'on', mode == 'off'
            ph = t / T0
            q = min(1, t / .30) if on else 10 + ph % 1 if not off else 20 + clamp(t / .52)
            gone = smooth(prog(t, .14, .54)) if off else 0.0
            e = (.85 + .25 * math.cos(ph * TAU)) if mode == 'hold' else (.95 + 1.2 * math.exp(-((t - .26) / .08) ** 2)) if on else (1 + 1.2 * math.exp(-t * 9)) * (1 - gone)
            up = out3(clamp(t / .20)) if on else 1.0
            rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
            z = sample('ridge', th * 3 + ph, rho / 170, 5)
            B.cover(np.exp(-(rho / 46) ** 2) * min(1, up * 1.4) * (1 - gone), INK, .72)
            threads(B, 9, 64, 1.0 if not on else out3(clamp(t / .28)), .9 * e, ph * (1 / 1.4), 9)
            B.add(heat((np.exp(-((rho - 46) / 2.6) ** 2) * (.35 + 1.1 * z)) * e * up, GLOW))
            for i in range(9):
                a = TAU * i / 9 + .3
                x, y = math.cos(a) * (50 + 7 * (i % 2)), math.sin(a) * (50 + 7 * (i % 2)) * FL
                if y <= 2:
                    cap(B, x, y, (out3(clamp((t - .08 - .02 * i) / .2)) if on else 1.0) * (1 - gone), e * .9, i)
            n = sample('fine', B.X / 70, B.Y / 70, 3)
            m = sstep(gone * 1.25 - .14, gone * 1.25 + .04, n) if gone > 0 else np.ones_like(B.X)
            lay(B, 'sickle-snare-far', q, 1.0, 1.0, mask=m)
            lay(L, 'sickle-snare-near', q, 1.0, 1.0, mask=m)
            spin = clamp((t - .20) / .18) if on else 1.0
            if spin > 0 and gone < .7:                                       # threads from point to point, sagging, with a drop of light in each
                tips = []
                for i in range(6):
                    P, _ = horn3(i, horn_up(i, min(q, 1)), math.sin(TAU * ph + i) * (mode == 'hold'), clamp(q - 20) if off else 0)
                    tips.append(seen(P[-3]))
                it = []
                for j, (a, b) in enumerate(((0, 1), (2, 3), (0, 3), (2, 1), (0, 4), (1, 5), (4, 1), (5, 0))):
                    f = np.linspace(0, 1, 16)[:, None]
                    p = tips[a] * (1 - f) + tips[b] * f
                    p[:, 1] += np.sin(f[:, 0] * math.pi) * (7 + 3 * (j % 3) + 1.4 * math.sin(ph * TAU + j))
                    k = max(2, int(16 * spin))
                    it += [(*p[i], *p[i + 1], .75, .62 * (1 - gone)) for i in range(k - 1)]
                    c = (ph + j * .13) % 1 if mode == 'hold' else .5
                    d = p[int(c * 15)]
                    it.append((*d, d[0] + .1, d[1], 2.2, math.sin(math.pi * c) * (1 - gone)))
                g = L.streaks(it)
                L.add(heat((g * 1.2 + L.blur(g, 1.8) * .7) * e, GLOW))
            for i in range(9):
                a = TAU * i / 9 + .3
                x, y = math.cos(a) * (50 + 7 * (i % 2)), math.sin(a) * (50 + 7 * (i % 2)) * FL
                if y > 2:
                    cap(L, x, y, (out3(clamp((t - .08 - .02 * i) / .2)) if on else 1.0) * (1 - gone), e * .9, i)
            it = []
            for x, y, b, h, w in mo:
                f = (b + ph) % 1
                it.append((x + 4 * math.sin(f * 6 + x), y - h * f, x + 4 * math.sin(f * 6.2 + x), y - h * f - 1.6, w, math.sin(math.pi * f) * (.8 if mode == 'hold' else clamp(t * 4) if on else 1 - gone)))
            sparks(L, it, GLOW, 1.4)
            if on:
                rubble(L, db.at(t, 0, 0, 8, (.30, .45)), 'soil')
                sparks(L, sp.at(t, 0, -4), GLOW, 1.8)
                f = clamp((t - .02) / .34)
                if 0 < f < 1:
                    shock(B, 0, 0, 14 + 52 * out3(f), 11 * (1 - f) + 2, 1.7 * (1 - f), t, GLOW, FL, 5)
                flare(L, 0, -92, 70, 1.1 * math.exp(-((t - .27) / .05) ** 2), GLOW, (0, math.pi / 2))
            if off:
                sparks(L, sp.at(t, 0, -46), GLOW, 1.5)
            yield B, L
    return fn


# ------------------------------------------------------------------ Crescent Gore
def lower(ts, px=1.5):
    """origin = his feet, 1 s: he scrapes the ground; the light runs down his antlers to their points"""
    r = random.Random(3)
    lf = [(r.uniform(0, TAU), r.uniform(60, 120), r.uniform(0, .7), r.uniform(.22, .4), r.uniform(.4, 1.2)) for _ in range(70)]
    gr = [(r.uniform(-60, -8), r.uniform(-6, 12), r.uniform(0, .8), r.uniform(.25, .5), r.uniform(-130, -40), r.uniform(-120, -30), r.uniform(1, 2.6), r.randrange(6), r.random()) for _ in range(26)]
    for t in ts:
        B, L = HD(300, 210, 150, 150, px), HD(300, 210, 150, 150, px)
        k = smooth(t)
        X0, Y0 = 34 + 14 * k, -96 + 62 * k                                  # his antlers come down
        threads(B, 7, 96, out3(k), .7 * k, t, 9)
        rho = np.hypot(B.X - X0, B.Y - Y0)
        B.add(heat(np.exp(-(rho / 54) ** 2) * .34 * k, GLOW))
        crescent(B, X0, Y0, 32 + 8 * k, 1.25 + .45 * k, .7 - .9 * k, .5 + 1.0 * k, clamp(t / .3), gone=1 - clamp(t / .6 + .1))
        it = []
        for a, q0, b, l, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (X0 + math.cos(a + u) * q0 * (1 - u) ** .8, Y0 + math.sin(a + u) * q0 * (1 - u) ** .8 * .8)
                it.append((*f(max(0, z - .08)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it, GLOW, 1.1)
        rk = [(x + vx * (t - b), y + vy * (t - b) + 260 * (t - b) ** 2, s, kd, (po + 2 * t) % 1, clamp((b + l - t) * 9), .1) for x, y, b, l, vx, vy, s, kd, po in gr if b < t < b + l]
        rubble(L, rk, 'soil')
        flare(L, X0 + 22, Y0 + 14, 90 * k, 1.0 * smooth(prog(t, .7, .98)), GLOW, (0, math.pi / 2))
        yield B, L


# the antlers run under the turf; only their tines break out, in three lanes, one after another: x, y, height, when, small tines (where, side)
_r = random.Random(17)
TINES = []
for _l, _y in enumerate((-78, 0, 74)):
    for _j, _x in enumerate((-96, -34, 34, 100)):
        TINES.append((_x + _r.uniform(-9, 9) + 10 * (_l == 1), _y + _r.uniform(-7, 7), (72, 98, 116, 104)[_j] * _r.uniform(.92, 1.08) * (1 if _y <= 0 else .84), .012 + .034 * _j + .012 * _l, 40 + 4 * _l + _j))


def gore(ts, px=1.25):
    """origin = the middle of the 3 x 3 cells, 1.15 s: antlers three lanes wide run under the turf and their tines break out"""
    sp = Spray(220, 4, (120, 600), (.25, .75), a=(-math.pi * .72, .1), size=(.25, .9), born=(0, .12), grav=300, spread=(90, 80))
    db = Debris(60, 7, (140, 440), (2.2, 7.5), a=(-math.pi * .7, -.1), spread=230, grav=460, born=(0, .10))
    r = random.Random(8)
    du = [(r.uniform(-120, 130), r.uniform(-190, 60), r.uniform(.4, 1.5), r.uniform(0, .4)) for _ in range(150)]
    for t in ts:
        B, L = HD(460, 400, 215, 262, px), HD(460, 400, 215, 262, px)
        gone = smooth(prog(t, .50, 1.05))
        g = sample('fine', B.X / 90, B.Y / 60, 4)
        for i, (y, b) in enumerate(((-74, .02), (0, 0), (74, .04))):         # what they plough up
            q = clamp((t - b) / .20)
            x = -130 + 268 * out3(q)
            u = (B.X + 130) / (x + 130 + 1e-3)
            f = np.exp(-((B.Y - y - 4 * np.sin(B.X / 26 + i)) / (9 * np.clip(u, 0, 1) ** .4 * np.clip((1.02 - u) * 5, 0, 1) ** .5 + .5)) ** 2) * (u > 0) * sstep(1.02, .84, u) * sstep(0, .12, u)
            B.cover(f * sstep(.10, .55, g + .25) * (1 - .9 * gone), hexc('171018'), .85)
            B.add(heat(f * (.10 + 1.2 * g ** 2.4) * (1.2 * math.exp(-t * 5) + .26 * (1 - gone)), GLOW))
        # the charge itself: a horned moon of light that runs before them, three lanes high
        w = clamp(t / .34)
        if w < 1:
            cx = -120 + 190 * out3(w)
            for j, (rr, e) in enumerate(((132, 1.0), (108, .6))):
                kit.arc(L if j == 0 else B, cx - 74 - 14 * j, -34, rr, math.radians(74), 2.6, 62 - 14 * j, 1.35 * e * (1 - w) ** .8, t, GLOW, (INK, VIOLET * .3), 5 + j, 1.0, 1, 1.0, 2.0, .5)
        for q in sorted(TINES, key=lambda q: q[1]):
            z = clamp((t - q[3]) / .30)
            if 0 < z < 1:                                                    # turf bursts round each of them
                rho = np.hypot(B.X - q[0], (B.Y - q[1]) / FL)
                B.add(heat(np.exp(-(rho / (14 + 26 * z)) ** 2) * 1.0 * (1 - z) ** 1.5, GLOW))
        for A, nm in ((B, 'sickle-tines-far'), (L, 'sickle-tines-near')):
            n = sample('fine', A.X / 80, A.Y / 80, 5)
            lay(A, nm, t, 1.0, 1.0, mask=sstep(gone * 1.25 - .14, gone * 1.25 + .04, n) if gone > 0 else np.ones_like(A.X))
        for i, y in enumerate((-60, 56)):
            z = clamp((t - .05) / .5)
            if 0 < z < 1:
                shock(B, 30, y, 20 + 110 * out3(z), 18 * (1 - z) + 3, 1.3 * (1 - z), t, GLOW, FL, 7 + i)
        flare(L, 74, -30, 200, 1.1 * math.exp(-((t - .10) / .07) ** 2), GLOW, (-.5, math.pi / 2 - .5))
        rubble(L, db.at(t, -10, 10, 60, (.6, .95)), 'soil')
        sparks(L, sp.at(t, -20, -10, 96), GLOW, 1.7)
        if gone > 0:                                                         # they fall to dust that drifts on
            it = []
            for x, y, wd, b in du:
                z = clamp(gone * 1.4 - b)
                if 0 < z < 1:
                    it.append((x + 60 * z, y - 30 * z, x + 60 * z + 3, y - 30 * z - 1, wd, math.sin(math.pi * z)))
            sparks(L, it, GLOW, 1.2)
        yield B, L


JOBS = {
    'sicklehorn-moonrise': job(moonrise, 1.8, 20),
    'sicklehorn-snare-on': job(snare('on'), .45, 24),
    'sicklehorn-snare': job(snare('hold'), 1.5, 16),
    'sicklehorn-snare-off': job(snare('off'), .6, 24),
    'sicklehorn-gore-lower': job(lower, 1.0, 20),
    'sicklehorn-gore': job(gore, 1.15, 24),
}
