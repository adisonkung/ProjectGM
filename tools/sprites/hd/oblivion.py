"""Forest Oblivion, F20, the last boss. Oblivion Pulse — for four seconds the light of the wood runs into the crystal in his chest until it hangs
there as a black sun with a burning rim, three rings of cyan closing round it one after another; then the night breaks out of it and rolls
over all three lanes. Corrupted Root Eruption — the marked ground dies and turns to a black mirror; a lance of twisted roots as high as a
house drives up through it, crystals of the core caught in its coils."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, curve, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from sketch import crystal

F = 1 / 30
FL = .46
CYAN, ICE, VIOLET, PLUM, VOID, ROSE = hexc('35d6ff'), hexc('d8fbff'), hexc('8a3cff'), hexc('2c0a5a'), hexc('05020c'), hexc('ff5ad0')
CORE = [(0, VIOLET * 0), (.10, PLUM * .8), (.32, VIOLET * .62), (.68, VIOLET * .75 + CYAN * .9), (1.15, CYAN * 2.4), (1.9, CYAN * 2.6 + ICE * 2.2), (3.2, ICE * 8)]
ROT = [(0, VIOLET * 0), (.10, PLUM * .8), (.34, VIOLET * .7), (.75, VIOLET * 1.5 + ROSE * .35), (1.2, VIOLET * 1.4 + CYAN * 1.6), (1.9, CYAN * 2.4 + ICE * 2), (3.2, ICE * 8)]
GEM = (hexc('062a44') * .8, hexc('2ab4e6') * .9, hexc('e6fdff'))
BARK, SINEW = hexc('5c4668') * .85, hexc('3c2e4a') * .9
KW = dict(kcol=(1.8, 1.8, 2.3), amb=(.36, .36, .58))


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
        kit.rocks(B, [(math.cos(a + t * sp) * (q0 - 45 * k), math.sin(a + t * sp) * (q0 - 45 * k) * .62, s, kd, (po + t * .3) % 1, clamp((t - b) / .4), .4) for a, q0, b, s, kd, po, sp in ch if t > b and math.sin(a + t * sp) < 0], .4, CYAN, (0, 0, 20), albedo=(.10, .09, .13))
        kit.rocks(L, [(math.cos(a + t * sp) * (q0 - 45 * k), math.sin(a + t * sp) * (q0 - 45 * k) * .62, s, kd, (po + t * .3) % 1, clamp((t - b) / .4), .4) for a, q0, b, s, kd, po, sp in ch if t > b and math.sin(a + t * sp) >= 0], .4, CYAN, (0, 0, 20), albedo=(.10, .09, .13))
        # three rings shut round it, one a second: when the last one is closed it goes off
        rho, th = np.hypot(L.X, L.Y), np.arctan2(L.Y, L.X)
        for j in range(3):
            q = clamp((t - .55 - .95 * j) / .95)
            if q <= 0:
                continue
            R = 44 + 17 * j + 2.5 * last
            s = 1 if j % 2 == 0 else -1
            ph = np.mod(s * (th + .35 * t * s) + j * 2.1, TAU) / TAU
            on = sstep(q, q - .012, ph) if q < 1 else 1.0
            seg = .45 + .55 * sstep(.06, .12, np.abs(np.mod(ph * (12 + 6 * j), 1) - .5))          # cut like runes
            line = np.exp(-((rho - R) / (1.5 - .15 * j)) ** 2) + .45 * np.exp(-((rho - R - 4.6) / .7) ** 2)
            tip = np.exp(-(((ph - q) * R * TAU) / 5) ** 2) * np.exp(-((rho - R) / 4) ** 2) * (q < 1)
            done = math.exp(-((t - .55 - .95 * (j + 1)) / .10) ** 2)
            L.add(heat(line * on * seg * (.75 + 1.7 * done + .7 * last) + tip * 2.2, CORE))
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


def tide(ts, px=1.25):
    """the night itself, three lanes high. Origin = its near end, x = forward; the game draws it out to the edge of the board"""
    r = random.Random(3)
    W_, HH = 480, 122
    mo = [(r.uniform(0, W_), r.uniform(-HH, HH) * .92, r.uniform(.6, 2.0), r.uniform(.3, 1.0), r.random()) for _ in range(64)]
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
        for j in range(3):                                                  # ribbons of the core's own light wind through it
            ph = X / 74 - t * 15 + j * TAU / 3
            yy = np.sin(ph) * lim0 * .60
            dep = np.cos(ph)
            w = 3.8 + 2.6 * dep
            g = np.exp(-((Y - yy) / np.maximum(w, .8)) ** 2) * ahead * (.35 + .65 * n)
            (L if j else B).add(heat(g * (1.0 + .5 * dep) * out * 1.05, CORE if j != 1 else ROT))
        it = []
        for x, y, w, sp, ph in mo:
            xx = (x + t * 900 * sp) % W_
            if xx < front - 12:
                it.append((xx - 16 * sp, y * hh / HH * min(1, .2 + xx / 130), xx, y * hh / HH * min(1, .2 + xx / 130), w * .42, .60 * out * min(1, xx / 60)))
        sparks(L, it, CORE, 1.1)
        yield B, L


def burst(ts, px=1.25):
    """what stays at his chest: the rings fly apart, the black sun empties itself"""
    sp = Spray(170, 5, (90, 520), (.25, .8), size=(.4, 1.5), born=(0, .10), grav=0, flat=1)
    db = Debris(40, 7, (90, 330), (1.8, 5), a=(0, TAU), spread=20, grav=120)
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
        kit.rocks(L, db.at(t, 0, 0, 999, fade=(.4, .8), glow=.6), .4, CYAN, (0, 0, 20), albedo=(.10, .09, .13))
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
        if u > .55:                                                         # the first tips push at the surface
            g = smooth(prog(u, .55, 1))
            for i in range(5):
                a = TAU * i / 5 + .4
                x, y = math.cos(a) * 17, math.sin(a) * 17 * FL
                T.bark(B, curve([(x, y + 3), (x * .8, y - 9 * g), (x * .5, y - 20 * g)], 10), np.linspace(4.2, .5, 10) * g, BARK, seed=i, below=y + 3, stops=ROT, sap=1.4, run=t * 2, **KW)
        yield B


_r = random.Random(17)
LANCES = [(TAU * (i + .5) / 9 + _r.uniform(-.2, .2), _r.uniform(40, 72), _r.uniform(6, 9), 80 + i, _r.uniform(.0, .06)) for i in range(9)]


def spire(ts, px=1.5):
    """origin = the cell, from the moment it breaks through; it holds until .75 s and crumbles into ash"""
    db = Debris(52, 6, (110, 380), (1.8, 5.5), spread=44, grav=460, born=(0, .06))
    sp = Spray(120, 7, (110, 470), (.22, .7), a=(-math.pi + .35, -.35), size=(.4, 1.4), born=(0, .06), grav=240, flat=1, spread=(12, 4))
    ash = [(random.Random(i).uniform(-34, 34), random.Random(i + 99).uniform(-170, 0), random.Random(i + 7).uniform(.0, .3), random.Random(i + 3).uniform(.4, .7), random.Random(i + 5).uniform(-26, 40)) for i in range(70)]
    dst = T.Dust(26, 5, 30, 62, (10, 18), (.5, .9), FL)
    n = 70
    k = np.linspace(0, 1, n)
    for t in ts:
        B, L = HD(240, 290, 120, 235, px), HD(240, 290, 120, 235, px)
        hit = math.exp(-(t / .055) ** 2)
        hot = math.exp(-t * 2.4)
        up = out3(clamp(t / .15)) * (1 + .05 * math.sin(math.pi * clamp(t / .3)))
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
        for a, h, w, sd, lag in sorted(LANCES, key=lambda q: math.sin(q[0])):    # lesser thorns lean out round it
            u = clamp((t - .03 - lag) / .13)
            if u <= .03:
                continue
            c, s = math.cos(a), math.sin(a)
            A = B if s < .1 else L
            q = out3(u) * h
            p = curve([(c * 26, s * 26 * FL + 4), (c * 36, s * 36 * FL - q * .5), (c * 54 + 4 * math.sin(sd), s * 54 * FL - q)], 20)
            T.bark(A, p, w * np.linspace(1, .05, 20) ** .8, SINEW, seed=sd, below=s * 26 * FL + 4, stops=ROT, sap=(1.0 + 1.6 * hot) * out, run=t * 2, gone=gone, under=VIOLET * 1.4 * (hot + .3), foot=0, reach=40, **KW)
        ht = 204 * up
        lean = 9
        path = np.stack([lean * k ** 2 + 5 * np.sin(k * 6.5) * (1 - k), 6 - ht * k], 1)
        T.braid(B, path, 28, 5, 1.55, BARK, phase=1.2 * out3(clamp(t / .5)), taper=(1 - k) ** .72 * (1 + .12 * np.sin(k * 14)), seed=30, size=.58, below=6, stops=ROT, sap=(2.0 + 2.6 * hot) * out, run=t * 1.8, gone=gone,
                under=VIOLET * 1.8 * (hot + .25), foot=6, reach=70, knots=.08, **KW)
        for i, (q0, sd, ln, w, lag) in enumerate(((.15, -1, 36, 8.0, .10), (.27, 1, 44, 9.4, .13), (.42, -1, 37, 7.8, .16), (.55, 1, 29, 6.4, .18), (.68, -1, 21, 5.0, .20))):
            g = out3(clamp((t - lag) / .10))                                # splinters of the crystal it has eaten
            if g > .02 and gone < .62:
                x, y = np.interp(q0, k, path[:, 0]), np.interp(q0, k, path[:, 1])
                a = -math.pi / 2 + sd * (.95 - .3 * q0)
                x += sd * 28 * (1 - q0) ** .72 * .55
                crystal(B, (x, y), (x + math.cos(a) * ln * g, y + math.sin(a) * ln * g), w, GEM, CORE, t, 5 + i, (.55 + 1.3 * hot) * out, clamp(1 - gone * 1.6), cut=.6, gone=gone)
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


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'oblivion-pulse-gather': dict(fn=gather, ts=S(0, 4, 1 / 20), ms=50, split=True),
    'oblivion-pulse-tide': dict(fn=tide, ts=S(0, 32 * F), ms=1000 / 30, split=True, open=True),
    'oblivion-pulse-burst': dict(fn=burst, ts=S(0, 29 * F), ms=1000 / 30, split=True),
    'oblivion-root-mark': dict(fn=mark, ts=S(0, 1.5, 1 / 24), ms=1000 / 24),
    'oblivion-root-spire': dict(fn=spire, ts=S(0, 35 * F), ms=1000 / 30, split=True),
}
