"""Sylas S2 Reaver Volley — two dusk bolts stay stuck in the target, the third drives through and sets both off."""
import math
import random

import numpy as np

import kit
from extra import hoop, mach, needle
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, blade, clamp, curve, fire, flare, heat, hexc, lightning, out3, prog, rays, rocks, sample, shock, silk, smoke, smooth,
                 sparks, sstep)
from sylas import CYAN, DUSK, ICE, INK, NAVY, TEAL

STEEL = (hexc('06131f'), hexc('1c4a63'), hexc('9fe8f5'))
CLOTH = (INK * .8, NAVY * .8, CYAN * .5, [(0, CYAN * 0), (.5, TEAL * .8), (1, CYAN * 1.4)])
F = 1 / 30


class HD(kit.HD):
    burn = (.09, .13, .14)


def fly(big):
    def f(idx, n=8, px=2.0):
        """origin = just behind the point; the last frame is what is left at the end of the line"""
        W, H = (420, 150) if big else (250, 70)
        ox = W * .72
        g = 1.75 if big else 1.0
        for i in idx:
            L = HD(W, H, ox, H / 2, px)
            t = i * .05
            e = .35 if i == n - 1 else 1.0
            tail = (120 if big else 78) * g * (.55 + .45 * i / (n - 2)) * min(1, .5 + i * .3)
            for j in range(3 if big else 2):                                 # rags of dusk torn off behind it
                k = np.linspace(0, 1, 40)
                y = np.sin(k * 6 + i * 1.7 + j * 2.1) * (4 + 11 * k) * g * (1 if j % 2 else -1)
                p = np.stack([-6 * g - k * tail * (1 + .15 * j), y], 1)
                silk(L, p, (4.6 - j) * g * np.sin(np.pi * np.clip(k * .9 + .08, 0, 1)) ** .7, t, CLOTH, j + 2, .25 + .4 * (e < 1), 1.2, .8)
            blade(L, (-tail * 1.25, 0), (26 * g, 0), 5.5 * g, 1.1 * e, t, DUSK, 4, INK)
            if big:
                mach(L, 44 * g, 0, .62, 190, 1.25 * e, t, DUSK, 5, 8, INK)
                for r, x in ((26, -10), (36, -62), (44, -120)):
                    hoop(L, x + 14 * math.sin(i * 1.3 + x), 0, r, 7, .8 * e, t, DUSK, int(r), .30)
            if e == 1:
                needle(L, (-34 * g, 0), (44 * g, 0), 4.6 * g, STEEL, DUSK, t, 1.3)
                for s in (-1, 1):                                            # vanes
                    v = L.poly(np.array([(-32, 0), (-16, 0), (-30, 8.5 * s), (-40, 9.5 * s)]) * g)
                    L.cover(v, STEEL[1] * (.7 if s > 0 else 1.5), .95)
                flare(L, 38 * g, 0, 46 * g, 1.7, DUSK, (0, math.pi / 2))
            r = random.Random(int(i) + 9)
            sparks(L, [(x, y, x - r.uniform(6, 20) * g, y * 1.1, r.uniform(.2, .6), r.uniform(.4, 1) * e) for x, y in ((r.uniform(-tail, 20), r.uniform(-9, 9) * g) for _ in range(16))], DUSK, 2)
            yield L
    return f


def muzzle(ts, px=2.0):
    """origin = the crossbow tip"""
    sp = Spray(46, 5, (80, 330), (.10, .28), a=(-.7, .7), grav=20, flat=1)
    for t in ts:
        L = HD(170, 130, 52, 65, px)
        u = clamp(t / .26)
        for i, (x, r) in enumerate(((0, 20), (24, 30))):
            z = clamp((u - i * .1) / .8)
            if 0 < z < 1:
                hoop(L, x + 18 * out3(z), 0, r * (.4 + .8 * out3(z)), 8 * (1 - z) + 1.5, 1.8 * (1 - z) ** 1.4, t, DUSK, i + 1)
        c = 1 - prog(t, 0, .14)
        rays(L, 6, 0, 56, 1.2 * c ** 1.4, t, DUSK, 4, .8)
        flare(L, 6, 0, 92, 2.0 * c ** 2, DUSK, (0, math.pi / 2))
        sparks(L, sp.at(t, 4, 0), DUSK)
        yield L


PINS = ((-.16, -10), (.20, 12))                                             # angle, height of the two stuck bolts


def stuck(L, a, y, t, e=1.0, shake=0.0, alpha=1.0):
    a = a + shake
    c, s = math.cos(a), math.sin(a)
    f = lambda u, v=0: (6 + u * c - v * s, y + u * s + v * c)
    needle(L, f(-62), f(14), 4.4, STEEL, DUSK, t, .9 * e, alpha)
    for q in (-1, 1):
        L.cover(L.poly(np.array([f(-60), f(-44), f(-58, 8 * q), f(-68, 9 * q)], np.float32)), STEEL[1] * (.7 if q > 0 else 1.5), .95 * alpha)


def pin(which):
    a, y = PINS[which]

    def f(ts, px=2.0):
        """origin = the target's body; it stays until the third shot"""
        sp = Spray(44, 7 + which, (60, 300), (.14, .38), a=(math.pi * .55, math.pi * 1.45), grav=160)
        rng = random.Random(3 + which)
        for t in ts:
            L = HD(210, 150, 120, 75, px)
            c = 1 - prog(t, 0, .16)
            v = .5 + .5 * math.sin(t * 22)
            L.add((np.exp(-(((L.X - 4) / 30) ** 2 + ((L.Y - y) / 26) ** 2) * 1.5) * (.16 + .14 * v + .8 * c ** 2))[..., None] * TEAL)
            hoop(L, 2, y, 10 + 34 * out3(clamp(t / .3)), 6, 1.6 * (1 - prog(t, 0, .3)) ** 1.5, t, DUSK, 3, .5, dark=INK)
            stuck(L, a, y, t, 1 + .8 * v, .16 * math.exp(-t * 9) * math.sin(t * 85))
            for i in range(3):                                                # the charge crawling along the shaft
                z = (t * 2.6 + i / 3) % 1
                x = -58 + 62 * z
                p = (6 + x * math.cos(a), y + x * math.sin(a))
                flare(L, *p, 16, .8 * math.sin(math.pi * z), DUSK, (a, a + math.pi / 2))
            if rng.random() < .7:
                q = rng.uniform(-50, -8)
                lightning(L, (6 + q * math.cos(a), y + q * math.sin(a)), (rng.uniform(-6, 26), rng.uniform(-30, 30)), rng, 7, .55, DUSK, .5, 1, 4)
            rays(L, 4, y, 50, 1.2 * c ** 1.5, t, DUSK, 6 + which, .9)
            flare(L, 4, y, 84, 2.0 * c ** 2, DUSK, (0, math.pi / 2))
            sparks(L, sp.at(t, 2, y), DUSK)
            yield L
    return f


def burst(ts, px=2.0):
    """origin = the target's body: the third bolt goes through, the stuck ones go off"""
    w, h, ox, oy = 400, 270, 160, 140
    sp = Spray(200, 11, (120, 560), (.2, .62), born=(0, .06), grav=210)
    fw = Spray(90, 12, (260, 720), (.14, .4), a=(-.35, .35), grav=60, flat=1)
    ch = Debris(20, 4, (100, 320), (2.4, 6), spread=20)
    rng = random.Random(6)
    rib = [(rng.uniform(0, TAU), rng.uniform(80, 140), rng.choice((-1, 1)) * rng.uniform(20, 50), rng.uniform(6, 11)) for _ in range(9)]

    def feed(f, t):
        if t < .09:
            m = np.exp(-((f.X / 26) ** 2 + (f.Y / 24) ** 2))
            f.splat(m * .6, .24, 1.0, f.X * 13 + 120, f.Y * 13)
    sm = Sim(Fluid(w, h, ox, oy, res=1.5, rise=60, cool=5, fade=1.8, churn=1700, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, life = math.exp(-t * 6), 1 - smooth(prog(t, .30, .66))
        L.add((np.exp(-((L.X / 110) ** 2 + (L.Y / 80) ** 2) * 1.6) * .6 * hit)[..., None] * TEAL)
        smoke(L, fl, INK * 1.3, NAVY * 1.6, .82 * life, .8 + 2 * hit)
        fire(L, fl, DUSK, .8, t, 1.7)
        for i, (a, ln, bend, wd) in enumerate(rib):                           # dusk cloth blown out of the wound
            k = np.linspace(0, 1, 50)
            st = .8 * smooth(prog(t, .2, .62))
            q = st + (1 - st) * k
            g = out3(clamp(t / .2))
            r, s = 6 + ln * g * q, bend * q ** 1.6 * g + np.sin(q * 5 + i - t * 7) * 11 * q
            p = np.stack([np.cos(a) * r - np.sin(a) * s, (np.sin(a) * r + np.cos(a) * s) * .8], 1)
            silk(L, p, wd * np.clip(k * 4 + .05, 0, 1) * (1 - k) ** .7 * (.4 + .6 * life), t, CLOTH, i + 3, 1.05 * prog(t, .26, .64), 1 + 2 * hit, 1.0 * math.exp(-t * 3))
        for i, (a0, tr) in enumerate(((-2.2, 1), (2.0, -1))):                 # two black-edged crescents
            u = clamp((t - .02 - .03 * i) / .20)
            if u > 0:
                arc(L, -6, 0, 78 + 14 * i, a0 + tr * 3.4 * out3(u), 2.2 * (1 - .4 * prog(t, .2, .5)), 34, 1.25, t, DUSK, (INK, NAVY * .8), 4 + i, .62, tr, life, 2.6)
        for i in range(3):
            z = clamp((t - .03 * i) / .34)
            if 0 < z < 1:
                hoop(L, 26 + (40 + 44 * i) * out3(z), 0, (26 + 44 * out3(z)) * (1 - .12 * i), 9 * (1 - z) + 2, 2.0 * (1 - z) ** 1.5, t, DUSK, i + 2, .36, dark=INK)
        c = 1 - prog(t, 0, .26)
        if c > 0:
            blade(L, (-150, 0), (232, 0), 15 * c ** 1.3 + .5, 1.5 * c, t, DUSK, 3, INK)
            for a, y in PINS:
                rays(L, 4, y, 104 * (.6 + .4 * out3(clamp(t / .08))), 1.25 * c ** 1.6, t, DUSK, 20 + int(y), .9)
            flare(L, 4, 0, 170, 2.8 * c ** 2.2, DUSK, (0, math.pi / 2))
        rocks(L, ch.at(t, 0, 0, 58, (.4, .62)), TEAL * .3 + .3, CYAN * (1.6 * hit + .4), (0, 0, 20), rim=CYAN * 1.1, albedo=NAVY * 1.2)
        sparks(L, sp.at(t) + fw.at(t), DUSK)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylas-s2-bolt3': dict(fn=fly(False), ts=list(range(8)), ms=50, sym=True),
    'sylas-s2-final3': dict(fn=fly(True), ts=list(range(8)), ms=50, sym=True),
    'sylas-s2-muzzle3': dict(fn=muzzle, ts=S(0, 8 * F), ms=1000 / 30),
    'sylas-s2-pin-a': dict(fn=pin(0), ts=S(0, 17 * F), ms=1000 / 30),
    'sylas-s2-pin-b': dict(fn=pin(1), ts=S(0, 10 * F), ms=1000 / 30),
    'sylas-s2-detonate': dict(fn=burst, ts=S(0, 19 * F), ms=1000 / 30),
}
