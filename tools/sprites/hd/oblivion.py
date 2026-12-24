"""Forest Oblivion, F20, the last boss. Oblivion Pulse — for four seconds the light of the wood runs into the crystal in his chest until it hangs
there as a black sun with a burning rim, three rings of cyan closing round it one after another; then the night breaks out of it and rolls
over all three lanes. Corrupted Root Eruption — the marked ground dies and turns to a black mirror; a lance of twisted roots as high as a
house drives up through it, crystals of the core caught in its coils.

The rings, the splinters of the core and the lance are Blender models (b_void.py, b_roots.py) laid into the light drawn here."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import burnt, lay, put
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)

F = 1 / 30
FL = .46
UP = math.sqrt(1 - FL * FL)
CYAN, ICE, VIOLET, PLUM, VOID, ROSE = hexc('35d6ff'), hexc('d8fbff'), hexc('8a3cff'), hexc('2c0a5a'), hexc('05020c'), hexc('ff5ad0')
CORE = [(0, VIOLET * 0), (.10, PLUM * .8), (.32, VIOLET * .62), (.68, VIOLET * .75 + CYAN * .9), (1.15, CYAN * 2.4), (1.9, CYAN * 2.6 + ICE * 2.2), (3.2, ICE * 8)]
ROT = [(0, VIOLET * 0), (.10, PLUM * .8), (.34, VIOLET * .7), (.75, VIOLET * 1.5 + ROSE * .35), (1.2, VIOLET * 1.4 + CYAN * 1.6), (1.9, CYAN * 2.4 + ICE * 2), (3.2, ICE * 8)]


class HD(kit.HD):
    burn = (.10, .10, .10)


# ------------------------------------------------------------------ Oblivion Pulse
def black_sun(B, L, x, y, r, e, t, spin=1.0):
    """light runs round a hole; nothing comes out of it"""
    for A, w in ((B, 1.0),):
        rho = np.hypot(A.X - x, A.Y - y)
        A.add(heat(np.exp(-np.maximum(rho - r, 0) / (r * .55)) * .62 * e, CORE))
    rho, th = np.hypot(L.X - x, L.Y - y), np.arctan2(L.Y - y, L.X - x) / TAU
    a = np.clip((r - rho) * L.k * .6 + .5, 0, 1)
    L.cover(a, VOID)
    n = sample('ridge', th * 2 - t * .8 * spin, rho / (r * 5) + t * .2, 3)
    q = (rho - r) / (r * .16)
    rim = np.where(q > 0, np.exp(-np.maximum(q, 0) * .9), np.exp(np.minimum(q, 0) * 3.4))
    L.add(heat(rim * (.75 + 1.5 * n) * e * (1 + .35 * np.cos((th - t * .55) * TAU)), CORE))
    L.void = np.maximum(L.void if L.void is not None else 0, a * .92)


PULSEBOX = (440, 330, 220, 190)
RINGBOX = (280, 280, 140, 140)
RINGS = ((47, 5, 12), (66, 7, 13), (87, 9, 14))                              # radius, plates, breadth: when the last one is closed it goes off
THORN = (4, 5, 15)


def closes(j, i, n):
    """when block i of ring j falls into its place"""
    return .55 + .95 * j + .95 * (i + 1) / n


def ring_turn(j, t):
    return (-1) ** j * (.55 + .30 * t) + j * 2.1


def ring_light(j, t):
    """a ring flares up when it is whole, and all of them before the end"""
    d = t - closes(j, RINGS[j][1] - 1, RINGS[j][1])
    return 2.0 * math.exp(-(d / .12) ** 2) + (.35 if d > 0 else 0) + 1.1 * smooth(prog(t, 3.3, 3.95))


def power(t):
    return smooth(clamp(t / 3.6)) * .8 + 1.4 * smooth(prog(t, 3.2, 3.95))


def splinter(L, i, x, y, turn, scale=1.0, alpha=1.0):
    """one splinter of the core, turning over"""
    put(L, 'oblivion-shards', 16 * (i % 3) + int(turn * 16 / TAU + i * 5) % 16, x, y, scale, turn * .3 + i, alpha)


def gather(ts, px=1.25):
    """origin = the crystal in his chest, 4 s"""
    r = random.Random(6)
    lf = [(r.uniform(0, TAU), r.uniform(120, 235), r.uniform(0, 3.4), r.uniform(.6, 1.0), r.uniform(.8, 1.8) * r.choice((1, 1, -1)), r.uniform(.4, 1.3)) for _ in range(330)]
    ch = [(r.uniform(0, TAU), r.uniform(70, 150), r.uniform(.3, 2.6), r.uniform(1.8, 5.0), r.randrange(6), r.random(), r.uniform(.35, .8)) for _ in range(30)]
    for t in ts:
        B, L = HD(440, 330, 220, 190, px), HD(440, 330, 220, 190, px)
        k = smooth(clamp(t / 3.6))
        last = smooth(prog(t, 3.2, 3.95))
        rr = 9 + 20 * k + 5 * last + .8 * math.sin(t * 21) * k
        # night gathers behind him
        rho, th = np.hypot(B.X, B.Y), np.arctan2(B.Y, B.X) / TAU
        n = sample('cloud', th * 2 + t * .10 + 8 / (rho + 30), rho / 200 + t * .16, 4)
        d = np.exp(-(rho / (70 + 75 * k)) ** 2) * sstep(.20, .75, n + .35 * np.exp(-(rho / 70) ** 2))
        B.cover(d * .80 * k, VOID + PLUM * (.30 * n)[..., None])
        vortex(B, 0, 0, 120 + 60 * k, .85 * k, t * (.7 + .5 * k), ROT, 5, 4, 2.2, .82, .12, 1.0)
        # and light runs in
        it = []
        for a, q0, b, l, bend, w in lf:
            z = (t - b) / (l * (1.15 - .4 * k))
            if 0 < z < 1:
                f = lambda u: (math.cos(a + bend * u ** 1.4) * q0 * (1 - u) ** .75, math.sin(a + bend * u ** 1.4) * q0 * .8 * (1 - u) ** .75)
                it.append((*f(max(0, z - .06)), *f(z), w, (.35 + .65 * z) * min(1, z * 6)))
        sparks(L, [q for i, q in enumerate(it) if i % 3], CORE, 1.25)
        sparks(B, [q for i, q in enumerate(it) if i % 3 == 0], ROT, 1.3)
        for j, (a, q0, b, s, kd, po, sp) in enumerate(ch):                  # splinters of the core go round it
            if t > b:
                a = a + t * sp
                near = math.sin(a) >= 0
                q = q0 - 45 * k + 26
                splinter(L if near else B, j, math.cos(a) * q, math.sin(a) * q * .62, t * (2 + sp * 3) + po * 6, (.55 + s * .13) * (1.0 if near else .82), clamp((t - b) / .4))
        # three rings of black stone shut round it, one a second: when the last one is closed it goes off
        rho = np.hypot(L.X, L.Y)
        lay(L, 'oblivion-lock', t, clamp((t - .15) * 8))
        for j, (R, n_, w) in enumerate(RINGS):
            e = ring_light(j, t)
            L.add(heat(np.exp(-((rho - R) / (4 + 5 * min(e, 1.5))) ** 2) * .28 * e, CORE))
            d = t - closes(j, n_ - 1, n_)                                   # the blow of a ring that is whole
            if 0 < d < .3:
                L.add(heat(np.exp(-((rho - R - 10 - 110 * out3(d / .3)) / 4) ** 2) * .9 * (1 - d / .3), CORE))
        if t > 1.2:                                                         # it strikes out at the wood
            rg = random.Random(int(t * 14))
            for _ in range(1 + int(2.2 * k)):
                a = rg.uniform(0, TAU)
                R = rg.uniform(80, 150)
                lightning(B if rg.random() < .5 else L, (math.cos(a) * rr, math.sin(a) * rr), (math.cos(a + .3) * R, math.sin(a + .3) * R * .8), rg, 15, .75 * k, ROT, 1.1, 2)
        if last > 0:
            flare(L, 0, 0, 170 * last, .9 * last, CORE, (0.0, math.pi / 2))
        black_sun(B, L, 0, 0, rr, .8 + .7 * k + .8 * last, t)
        yield B, L


STREAM = ((-.62, 9, 72, 1.1, 21, CORE), (-.24, 14, 96, 1.5, 34, ROT), (.05, 11, 83, 1.3, 47, CORE), (.36, 14, 104, 1.2, 58, ROT), (.68, 8, 66, 1.6, 63, CORE))


def tide(ts, px=1.25):
    """the night itself, three lanes high. Origin = its near end, x = forward; the game draws it out to the edge of the board"""
    r = random.Random(3)
    W_, HH = 480, 122
    mo = [(r.uniform(0, W_), r.uniform(-HH, HH) * .92, r.uniform(.6, 2.0), r.uniform(.3, 1.0), r.random()) for _ in range(64)]
    sh = [(r.uniform(0, W_), r.uniform(-HH, HH) * .80, r.uniform(.35, .75), r.uniform(.7, 1.5), r.uniform(5, 15) * r.choice((-1, 1))) for _ in range(22)]
    for t in ts:
        B, L = HD(W_, 330, 0, 165, px), HD(W_, 330, 0, 165, px)
        for A in (B, L):
            A.open_x = True
        front = W_ * 1.25 * out3(clamp(t / .26))
        gone = smooth(prog(t, .50, 1.05))
        hh = HH * (1 - gone) ** .8 * (.62 + .38 * out3(clamp(t / .14))) * (1 + .03 * math.sin(t * 46)) + .1
        out = (1 - gone) ** .7
        X, Y = B.X, B.Y
        neck = np.clip(.20 + X / 130, 0, 1) ** .7                           # it comes out of the crystal and is as wide as the field two cells on
        born = sstep(4, 64, X)
        lim0 = np.maximum(hh * neck, .5)
        Y2 = Y + 46 * neck * (sample('cloud', X / 330 - t * 1.7, Y / 210 + .2, 4) - .5) + 13 * (sample('cloud', X / 120 - t * 3.2, Y / 90, 6) - .5)   # its banks curl like smoke
        v = np.abs(Y2) / lim0
        ahead = sstep(0, 34, front - X - 26 * v ** 2 + 30 * (sample('cloud', Y / 190 + .2, np.float32(t * .8), 7) - .5)) * born
        a = np.clip((1 - v) * lim0 * B.k * .18 + .5, 0, 1) * ahead
        s1 = sample('ridge', X / 420 - t * 2.6, Y2 / 150 + .2, 8)
        s2 = sample('cloud', X / 300 - t * 2.0, Y2 / 110, 9)
        B.cover(a * .95 * min(1, out * 1.25), VOID * 1.2 + PLUM * (.75 * s2 ** 1.6)[..., None])
        B.add(heat(a * (np.clip(s1 - .56, 0, 1) ** 1.3 * 2.4 * (.35 + .65 * v)) * out, ROT))
        dd = (1 - v) * lim0
        n = sample('ridge', X / 380 - t * 2.4, Y2 / 110, 5)
        edge = np.where(dd > 0, np.exp(-np.maximum(dd, 0) / 11), np.exp(np.minimum(dd, 0) / 3.4)) * ahead
        L.add(heat(edge * (.30 + 1.9 * n ** 1.5) * 1.1 * out, CORE))
        lead = np.exp(-((front - X - 26 * v ** 2 - 10) / 13) ** 2) * (v < 1.02) * (front < W_ * 1.2) * born
        L.add(heat(lead * (.45 + 1.7 * sample('ridge', X / 200 - t * 2, Y / 110, 11)), CORE))
        for j, (y0, amp, f, sp, sd, col) in enumerate(STREAM):              # threads of the core's own light are drawn along in it, no two alike
            sway = amp * (np.sin(X / f - t * 9 * sp + sd) + .55 * np.sin(X / (f * .43) - t * 13 * sp + sd * 2.1) + .25 * np.sin(X / (f * .21) - t * 17 + sd * 3.3))
            yy = (y0 * HH * .86 + sway) * lim0 / HH
            for q in range(4):                                              # each is a bundle that frays and closes again
                fray = (q - 1.5) * (5 + 5 * np.sin(X / (f * .9) - t * 7 + sd + 1.7))
                on = np.clip(.5 + .9 * np.sin(X / (f * 1.3) - t * 12 * sp + sd * 1.4 + q * .7), 0, 1) ** 1.5
                w = .5 + (2.6 if q == 1 else .9) * on
                g = np.exp(-((Y - yy - fray) / w) ** 2) * on * ahead
                (L if j % 2 else B).add(heat(g * (1.15 if q == 1 else .50) * out, col))
        for j, (x, y, sp, k, w) in enumerate(sh):                           # it carries splinters of the core with it
            xx = 30 + (x + t * 620 * sp) % (W_ - 30)
            if xx < front - 20:
                lane = min(1, .2 + xx / 130)
                splinter(L if j % 3 else B, j, xx, (y + 12 * math.sin(t * 9 + j)) * hh / HH * lane, w * t + j, k * (.6 + .4 * lane), min(1, out * 1.6) * min(1, (xx - 20) / 50, max(0, (W_ - 8 - xx) / 40)))
        it = []
        for x, y, w, sp, ph in mo:
            xx = (x + t * 900 * sp) % W_
            if xx < front - 12:
                it.append((xx - 16 * sp, y * hh / HH * min(1, .2 + xx / 130), xx, y * hh / HH * min(1, .2 + xx / 130), w * .42, .60 * out * min(1, xx / 60)))
        sparks(L, it, CORE, 1.1)
        far = sstep(0, 1, (W_ - 8 - X) / 46 + .9 * (sample('cloud', X / 90 - t * 2.4, Y / 70, 12) - .5))      # at the edge of the board it frays into smoke
        for A in (B, L):
            A.c *= far[..., None]
            A.light *= far[..., None]
            A.a *= far
        yield B, L


def burst(ts, px=1.25):
    """what stays at his chest: the rings fly apart, the black sun empties itself"""
    sp = Spray(170, 5, (90, 520), (.25, .8), size=(.4, 1.5), born=(0, .10), grav=0, flat=1)
    r = random.Random(7)
    fl = [(r.uniform(0, TAU), r.uniform(160, 640), r.uniform(.6, 1.25), r.uniform(-14, 14)) for _ in range(26)]
    for t in ts:
        B, L = HD(440, 330, 220, 190, px), HD(440, 330, 220, 190, px)
        hit = math.exp(-(t / .07) ** 2)
        gone = smooth(prog(t, .48, .95))
        out = 1 - gone
        rho = np.hypot(B.X, B.Y)
        n = sample('cloud', np.arctan2(B.Y, B.X) / TAU * 2 + t * .2, rho / 200 - t * .8, 4)
        B.cover(np.exp(-(rho / (120 + 60 * t)) ** 2) * sstep(.25, .8, n + .2) * .75 * out, VOID + PLUM * (.3 * n)[..., None])
        rays(B, 0, 0, 215, (1.2 * hit + .5 * out * math.exp(-t * 2)), t * 1.4, CORE, 5, inner=.12)
        for b, s in ((0, 1.0), (.07, .7), (.16, .5)):
            u = (t - b) / .5
            if 0 < u < 1:
                r_ = np.hypot(L.X, L.Y)
                R = 30 + 165 * out3(u)
                th = np.arctan2(L.Y, L.X) / TAU
                m = sample('ridge', th * 3 + b, r_ / 160 - t, 5)
                L.add(heat(np.exp(-((r_ - R) / (9 * (1 - u) + 1.4)) ** 2) * (.35 + 1.6 * m) * 1.5 * s * (1 - u) ** 1.3, CORE))
        black_sun(B, L, 0, 0, max(1.0, (34 + 8 * hit) * (1 - gone)), (1.5 + 1.2 * hit) * out, t, 2.0)
        flare(L, 0, 0, 210, 1.8 * hit + .4 * out * math.exp(-t * 4), CORE, (0, math.pi / 2))
        rim = sstep(0, 1, np.minimum(np.minimum(L.X + 218, 218 - L.X) / 46, np.minimum(L.Y + 188, 138 - L.Y) / 40))      # what flies out of the picture is gone before its edge
        lay(L, 'oblivion-fling', t, 1 - smooth(prog(t, .34, .62)), mask=rim)
        for j, (a, v, s, w) in enumerate(fl):
            q = (1 - math.exp(-3 * t)) / 3 * v
            splinter(L, j, math.cos(a) * q, math.sin(a) * q * .8 + 60 * t * t, w * t, s, clamp((.85 - t) * 4))
        sparks(L, sp.at(t, 0, 0), CORE, 1.6)
        yield B, L


# ------------------------------------------------------------------ Corrupted Root Eruption
def mark(ts, px=1.5):
    """origin = the cell, 1.5 s: the ground dies, a mirror of night opens; the rim closes in as time runs out"""
    r = random.Random(4)
    mo = [(r.uniform(-54, 54), r.uniform(-20, 22), r.uniform(0, 1.2), r.uniform(.4, .8), r.uniform(20, 70), r.uniform(.7, 1.8)) for _ in range(46)]
    for t in ts:
        B = HD(210, 170, 105, 115, px)
        k = out3(clamp(t / .55))
        u = clamp(t / 1.5)
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        wob = 12 * (sample('cloud', th * 3 + .1 * t, rho / 90, 3) - .5)
        R = 62 * k
        pool = np.clip((R - rho - wob) * B.k * .22 + .5, 0, 1)
        n = sample('ridge', B.X / 110 + .10 * math.sin(t), B.Y / 60 - t * .16, 5)
        c = sample('cloud', B.X / 90 - t * .1, B.Y / 40, 6)
        B.cover(sstep(R + 26, R - 4, rho + wob * 1.6) * .55 * k, hexc('1a1420') * .7)                     # withered grass
        B.cover(pool * .97, VOID * 1.3 + PLUM * (.45 * c ** 1.6)[..., None])
        B.add(heat(pool * np.clip(n - .55, 0, 1) ** 1.2 * (1.3 + 2.4 * u), ROT))
        q = rho + wob - R
        B.add(heat(np.exp(-(q / 2.4) ** 2) * (.6 + .9 * n) * k + np.where(q < 0, np.exp(q / 10), 0) * .35 * k, ROT))
        # the time that is left
        R2 = 62 - 50 * u
        B.add(heat(np.exp(-((rho - R2) / 1.7) ** 2) * (.7 + .8 * u) * pool, CORE))
        cracks(B, 0, 0, 96, out3(clamp(t / 1.3)), .55 + .7 * u, ROT, 8, 9, FL, dark=.9, width=2.2)
        for x, y, b, lf, v, s in mo:
            z = (t - b) / lf
            if 0 < z < 1:
                B.add(heat(np.exp(-((B.X - x) ** 2 / s ** 2 + ((B.Y - y + v * z) / (s * 1.8)) ** 2)) * 1.2 * math.sin(math.pi * z), ROT))
        if t > .78:                                                         # the first tips push at the surface
            B.add(heat(np.exp(-(rho / 26) ** 2) * .8 * smooth(prog(u, .5, 1)), ROT))
            lay(B, 'oblivion-tips', t)
        yield B


_r = random.Random(17)
LANCES = [(TAU * (i + .5) / 9 + _r.uniform(-.2, .2), _r.uniform(40, 72), _r.uniform(6, 9), 80 + i, _r.uniform(.0, .06)) for i in range(9)]


LANCE = (240, 290, 120, 235)
# splinters of the core: place on the lance, angle round it, length, half width, when it breaks out
SHARDS = ((.25, 2.75, 40, 8.6, .10), (.34, .30, 48, 10.0, .13), (.46, 2.95, 40, 8.2, .16), (.57, .15, 32, 6.8, .18), (.68, 2.7, 24, 5.4, .20), (.30, 1.55, 30, 7.0, .15), (.52, 1.35, 24, 5.6, .17))


def lance3(t):
    """the lance in the round: points of the world, radii, how hot, how far it has turned"""
    k = np.linspace(0, 1, 170)
    up = out3(clamp(t / .15)) * (1 + .05 * math.sin(math.pi * clamp(t / .3)))
    ht = 234                                                                  # it starts well under the ground
    z = ht * (k - 1 + up) - 26
    P = np.stack([13 * np.sin(k * 4.2) * (1 - .3 * k) + 4 * np.sin(k * 11), 8 * np.cos(k * 5) * (1 - k), z / UP - 3], 1)
    return P, 21 * (1 - k * .90) ** .85 * (1 + .16 * np.sin(k * 14)) * (1 + .42 * np.exp(-((k - .11) / .07) ** 2)), math.exp(-t * 2.4), 1.2 * out3(clamp(t / .5))


def spire(ts, px=1.5):
    """origin = the cell, from the moment it breaks through; it holds until .75 s and crumbles into ash"""
    db = Debris(52, 6, (110, 380), (1.8, 5.5), spread=44, grav=460, born=(0, .06))
    sp = Spray(120, 7, (110, 470), (.22, .7), a=(-math.pi + .35, -.35), size=(.4, 1.4), born=(0, .06), grav=240, flat=1, spread=(12, 4))
    ash = [(random.Random(i).uniform(-34, 34), random.Random(i + 99).uniform(-170, 0), random.Random(i + 7).uniform(.0, .3), random.Random(i + 3).uniform(.4, .7), random.Random(i + 5).uniform(-26, 40)) for i in range(70)]
    dst = T.Dust(26, 5, 30, 62, (10, 18), (.5, .9), FL)
    for t in ts:
        B, L = HD(240, 290, 120, 235, px), HD(240, 290, 120, 235, px)
        hit = math.exp(-(t / .055) ** 2)
        hot = math.exp(-t * 2.4)
        gone = smooth(prog(t, .74, 1.12))
        out = 1 - gone
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        wob = 14 * (sample('cloud', th * 3, rho / 90, 3) - .5)
        B.cover(np.clip((60 - rho - wob) * B.k * .2 + .5, 0, 1) * .95 * out, VOID * 1.3)
        cracks(B, 0, 0, 104, 1, (.7 + 1.6 * hot) * out, ROT, 8, 11, FL, dark=.9 * out, width=3.0)
        B.add(heat(np.exp(-(rho / 40) ** 2) * (1.6 * hot + .3) * (.4 + sample('ridge', B.X / 80, B.Y / 50, 4)) * out, ROT))
        rays(B, 0, -30, 170, 1.2 * hit, t, CORE, 5, inner=.08)
        # a column of the core's light goes up ahead of it
        v = np.abs(B.X) / (17 + 26 * t)
        m = sample('ridge', B.X / 60, B.Y / 170 + t * 2.6, 4)
        B.add(heat(np.exp(-v ** 2) * np.clip(1 + B.Y / 225, 0, 1) ** .7 * sstep(10, 0, B.Y) * (.4 + 1.5 * m) * 1.7 * math.exp(-t * 6), CORE))
        T.puffs(B, dst.at(t, front=False, alpha=.7), hexc('3a3048') * .9, glow=.25, stops=ROT)
        n = .6 * sample('fine', B.X / 80, B.Y / 80, 4) + .4 * np.clip((B.Y + 215) / 225, 0, 1)
        burnt(B, 'oblivion-lance-far', t, n, gone, ROT, rim=1.1)
        burnt(L, 'oblivion-lance-near', t, n, gone, ROT, rim=1.1)
        L.add(heat(np.exp(-((L.X / 40) ** 2 + ((L.Y + 6) / 16) ** 2)) * 1.7 * hit, CORE))
        for b, s in ((0, 1.0), (.08, .6)):
            z = clamp((t - b) / .42)
            if 0 < z < 1:
                shock(L, 0, 0, 20 + 84 * out3(z), 14 * (1 - z) + 2, 1.7 * s * (1 - z) ** 1.4, t, ROT, FL, 4)
        T.puffs(L, dst.at(t, front=True, alpha=.6), hexc('3a3048') * .9, glow=.25, stops=ROT)
        kit.rocks(L, db.at(t, 0, 0, 10, fade=(.6, .9), glow=.5 * hot), .45, VIOLET * 1.4, (0, -6, 30), albedo=(.10, .09, .13))
        sparks(L, sp.at(t, 0, -4), CORE, 1.8)
        for x, y, b, lf, dr in ash:                                         # ash and sparks go up from it
            z = (t - .72 - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - dr * z) ** 2 + (L.Y - y + 34 * z) ** 2) / 2.2)) * 1.1 * math.sin(math.pi * z), ROT))
        yield B, L


JOBS = {
    'oblivion-pulse-gather': T.job(gather, 4, 16),
    'oblivion-pulse-tide': T.job(tide, 32 * F, 24, open=True),
    'oblivion-pulse-burst': T.job(burst, 29 * F, 24),
    'oblivion-root-mark': T.job(mark, 1.5, 16, split=False),
    'oblivion-root-spire': T.job(spire, 35 * F, 24),
}
