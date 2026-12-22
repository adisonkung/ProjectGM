"""Mirelle S1 Frost Needle — a spear of glass ice grows inside a snow crest, and blooms into an ice flower in the target."""
import math
import random

import numpy as np

import kit
from extra import crystal, hoop
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smoke, smooth, sparks, sstep)

DEEP, BLUE, ICE, WHITE = hexc('0a2f78'), hexc('2f9dff'), hexc('a9e6ff'), hexc('f4fdff')
FROST = [(0, DEEP * 0), (.12, DEEP * .8), (.4, BLUE * .7), (.8, BLUE * 1.2 + ICE * .4), (1.4, ICE * 2.4), (2.6, WHITE * 5), (4, WHITE * 9)]
GLASS = (hexc('0b3a86'), hexc('62bdf2'), hexc('f2fcff'))
F = 1 / 30


class HD(kit.HD):
    burn = (.12, .13, .14)


def crest(L, x, y, r, u, e, t, rot=0.0, sq=1.0):
    """a six-armed snow crystal drawn in light; u = how far it has grown"""
    it = []
    for i in range(6):
        a = rot + i * TAU / 6
        f = lambda d, s: (x + (math.cos(a) * d - math.sin(a) * s) * sq, y + math.sin(a) * d + math.cos(a) * s)
        R = r * u
        it.append((*f(4, 0), *f(R, 0), 1.3, .95))
        for k, ln in ((.34, .20), (.55, .30), (.76, .20), (.92, .10)):
            if u > k:
                q = min(1, (u - k) * 4) * r * ln
                for s in (-1, 1):
                    it.append((*f(R * k, 0), *f(R * k + q * .8, s * q * .75), 1.0, .8))
        for k in (.30, .62):
            if u > k:
                b = a + TAU / 6
                g = lambda d: (x + math.cos(b) * d * sq, y + math.sin(b) * d)
                it.append((*f(R * k, 0), *g(R * k), .7, .5))
    m = L.streaks(it)
    L.add(heat((m * 1.7 + L.blur(m, 2.2) * 1.1) * e, FROST))


def snow(L, pts, t, e=1.0):
    """small tumbling flakes"""
    it = []
    for x, y, s, a, en in pts:
        for j in range(3):
            c, q = math.cos(a + j * TAU / 6) * s, math.sin(a + j * TAU / 6) * s
            it.append((x - c, y - q, x + c, y + q, .35, en))
    if it:
        L.add(heat(L.streaks(it) * 2.2 * e, FROST))


def gather(ts, px=2.0):
    """origin = her raised hand"""
    rng = random.Random(4)
    fl = [(rng.uniform(0, TAU), rng.uniform(46, 84), rng.uniform(.9, 2.6), rng.uniform(0, .5), rng.uniform(.22, .4)) for _ in range(54)]
    for t in ts:
        L = HD(200, 180, 90, 90, px)
        u = clamp(t / .5)
        L.add((np.exp(-((L.X / 52) ** 2 + (L.Y / 52) ** 2) * 1.6) * (.10 + .26 * u))[..., None] * BLUE)
        crest(L, -8, 0, 62, smooth(clamp(u * 1.5)), (.55 + .7 * u) * (1 - .4 * prog(t, .42, .5)), t, .5 + t * .9, .62)
        pts = []
        for a, r, s, bo, lf in fl:
            q = (t - bo) / lf
            if 0 < q < 1:
                rr, aa = r * (1 - q) ** 1.3 + 4, a + 2.6 * q
                pts.append((math.cos(aa) * rr, math.sin(aa) * rr * .85, s, aa * 2, .4 + .6 * q))
        snow(L, pts, t)
        g = smooth(clamp(u * 1.35 - .25))
        if g > .02:
            for i, (y, ln, w) in enumerate(((-9, 34, 4), (10, 30, 3.6), (0, 62, 7.5))):
                crystal(L, (-ln * .55 * g, y * g), (ln * .75 * g, y * g * .5), w * g, GLASS, FROST, t, 6 + i, 1.0 + .5 * u, 1, .55)
        flare(L, 40 * g, 0, 30 + 44 * u, .4 + 1.3 * u ** 3, FROST, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    for i in idx:
        L = HD(340, 120, 250, 60, px)
        t, e = i * .05, .35 if i == n - 1 else 1.0
        tail = 70 + 130 * min(1, i / (n - 2))
        s = 30 - L.X
        u = np.clip(s / tail, 0, 1.2)
        v = L.Y / (4 + 20 * u ** .7)
        c = sample('cloud', s / 170 - t * 2.4, L.Y / 80, 3)
        n1 = sample('ridge', s / 210 - t * 2.8, L.Y / 60 + .3, 5)
        b = (s > 0) * np.exp(-v ** 2 * 1.4) * np.clip(1 - u, 0, 1) ** .8
        L.cover(b * sstep(.25, .7, c), ICE * .55 + BLUE * .15, .55 * e)      # frozen breath hanging behind it
        L.add(heat(b * (n1 ** 1.6 * 1.5 + .25 * c) * e, FROST))
        blade(L, (-tail * .9, 0), (30, 0), 5, .8 * e, t, FROST, 4)
        for k in range(3):                                                    # splinters turning around the shaft
            a = i * .75 + k * TAU / 3
            y, z = 21 * math.cos(a), math.sin(a)
            if e == 1:
                crystal(L, (-52 - 6 * z, y), (-22 - 6 * z, y * .8), 2.0 + .7 * z, GLASS, FROST, t, 20 + k, .9, .75 + .25 * z, .5)
        if e == 1:
            crystal(L, (-58, 0), (54, 0), 7.2, GLASS, FROST, t, 5, 1.25, 1, .40)
            hoop(L, -2 - 10 * (i % 3), 0, 17 + 3 * (i % 3), 5, .9, t, FROST, 3, .34)
            flare(L, 48, 0, 74, 1.8, FROST, (0, math.pi / 2))
        r = random.Random(int(i))
        snow(L, [(r.uniform(-tail, 10), r.uniform(-20, 20), r.uniform(.8, 2.2), r.uniform(0, 3), r.uniform(.3, 1) * e) for _ in range(20)], t)
        yield L


def bloom(ts, px=2.0):
    """origin = the target's body: petals of ice burst out of the wound, stand, then shatter"""
    w, h, ox, oy = 360, 300, 170, 155
    rng = random.Random(8)
    pet = []
    for i in range(16):
        a = i * TAU / 16 + rng.uniform(-.13, .13)
        big = i % 2 == 0
        k = 1 + .35 * math.cos(a)                                             # longer along the shot
        pet.append((a, (rng.uniform(74, 98) if big else rng.uniform(42, 62)) * k, (9.5 if big else 6.5) * rng.uniform(.85, 1.15), i, big))
    pet.sort(key=lambda q: (q[4], -abs(math.sin(q[0]))), reverse=True)
    sp = Spray(150, 5, (90, 460), (.2, .55), born=(0, .05), grav=170)
    bits = [(rng.choice(pet), rng.uniform(.25, 1), rng.uniform(20, 120), rng.uniform(-60, 30), rng.uniform(0, TAU), rng.uniform(-7, 7), rng.uniform(3, 10)) for _ in range(46)]
    flakes = [(rng.uniform(-110, 130), rng.uniform(-90, 20), rng.uniform(1, 2.6), rng.uniform(0, 3), rng.uniform(20, 60)) for _ in range(46)]

    def feed(f, t):
        if t < .10:
            f.splat(np.exp(-((f.X / 34) ** 2 + (f.Y / 30) ** 2)) * .6, .22, .3, f.X * 11 + 60, f.Y * 9)
        if .36 < t < .46:
            f.splat(np.exp(-((f.X / 70) ** 2 + (f.Y / 60) ** 2)) * sstep(.4, .8, sample('fine', f.X / 120, f.Y / 120 - t, 4)) * .5, .16, 0, None, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=-30, cool=5, fade=1.7, churn=1100, swirl=11), feed)
    BR = .38
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, br = math.exp(-t * 7), math.exp(-abs(t - BR) * 16) * (t > BR - .03)
        L.add((np.exp(-((L.X / 95) ** 2 + (L.Y / 85) ** 2) * 1.5) * (.55 * hit + .10 + .3 * br) * (1 - prog(t, .5, .8)))[..., None] * BLUE)
        crest(L, 0, 0, 122, out3(clamp(t / .16)), 1.5 * (1 - smooth(prog(t, .06, .42))) + .5 * br, t, .52, .92)
        smoke(L, fl, ICE * .30 + BLUE * .1, ICE * .9, .55 * (1 - prog(t, .5, .85)), 1.0)
        if t < BR + .04:
            for a, ln, wd, i, big in pet:
                v = t - .008 - .004 * (i % 4)
                if v <= 0:
                    continue
                g = out3(clamp(v / .10)) + .07 * math.sin(math.pi * clamp(v / .22))
                r0 = 9
                c, s = math.cos(a), math.sin(a) * .92
                crystal(L, (c * r0, s * r0), (c * (r0 + ln * g), s * (r0 + ln * g)), wd * min(1, .4 + g * .7), GLASS, FROST, t, i + 2, .75 + 1.4 * hit + 1.2 * br, 1, .50, gone=.55 * prog(t, BR - .02, BR + .05))
        else:
            q = t - BR
            for (a, ln, wd, i, big), at, vr, vy, ro, w_, s in bits:            # shards of the petals fly off and wink out
                r = 9 + ln * at + vr * q * 2.2
                x, y = math.cos(a) * r, math.sin(a) * r * .92 + vy * q + 230 * q * q
                z = ro + w_ * q
                al = 1 - smooth(prog(q, .16, .36))
                if al > 0:
                    crystal(L, (x - math.cos(z) * s, y - math.sin(z) * s), (x + math.cos(z) * s, y + math.sin(z) * s), s * .38, GLASS, FROST, t, i + 3, 1.1, al, .5)
        c = 1 - prog(t, 0, .20)
        rays(L, 0, 0, 120, 1.3 * c ** 1.5, t, FROST, 5, .9)
        flare(L, 0, 0, 160, 2.5 * c ** 2.2 + 1.2 * br, FROST, (0, math.pi / 2))
        for i, t0 in enumerate((0, BR)):
            z = clamp((t - t0) / .34)
            if 0 < z < 1:
                hoop(L, 0, 0, 20 + (118 - 10 * i) * out3(z), 10 * (1 - z) + 2, (1.7 - .4 * i) * (1 - z) ** 1.5, t, FROST, 4 + i, .95)
        sparks(L, sp.at(t), FROST)
        q = prog(t, .12, .3) * (1 - prog(t, .6, .82))
        snow(L, [(x + 8 * math.sin(t * 5 + a), y + v * t, s, a + t * 2, .8 * q) for x, y, s, a, v in flakes], t)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mirelle-s1-gather': dict(fn=gather, ts=S(0, 15 * F), ms=1000 / 30),
    'mirelle-s1-spear': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'mirelle-s1-bloom': dict(fn=bloom, ts=S(0, 25 * F), ms=1000 / 30),
}
