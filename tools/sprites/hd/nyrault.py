"""Nyra Ultimate Arcane Catastrophe — a seal opens in the sky, a mountain of amethyst comes through it point first, buries
itself among a crown of smaller crystals, and goes to pieces. The crystals come from Blender (b_ice.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, flare, heat, hexc, lightning, out3, prog, rays, rocks, sample, shock, smoke,
                 smooth, sparks, sstep)

VOID, PLUM, VIOLET, LILAC, PALE = hexc('0d0618'), hexc('3a1466'), hexc('8f3df0'), hexc('d9a4ff'), hexc('fbf0ff')
ARC = [(0, PLUM * 0), (.12, PLUM * .8), (.4, VIOLET * .65), (.8, VIOLET * 1.2 + LILAC * .25), (1.4, LILAC * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
SKY = -262                                                                   # how high the seal hangs over the target's feet
DROP = .455                                                                  # STRIKE_START to the hit
OPEN = .755                                                                  # the seal is shown this long before the hit
GX, GY = 92, 25
MOUNT = (190, 300, 95, 286)                                                  # the mountain by itself, its point on the origin


class HD(kit.HD):
    burn = (.13, .10, .16)


def glyphs(L, r, w, spin, e, n, seed, u):
    """letters on a ring seen from below: short strokes, never the same twice"""
    X, Y = L.X / GX, (L.Y - SKY) / GY
    rho, th = np.hypot(X, Y), np.mod(np.arctan2(Y, X) / TAU + spin, 1)
    c = np.floor(th * n)
    a, v = (th * n - c - .5) * 2, (rho - r) / w
    h = lambda k: np.mod(np.sin((c + 1) * (12.9 + k * 7.7) + seed) * 437.58, 1)
    ink = np.maximum.reduce([
        (np.abs(a - (h(1) - .5) * .8) < .13) * (np.abs(v) < .55 + .4 * h(2)),
        (np.abs(v - (h(3) - .5) * 1.2) < .17) * (np.abs(a) < .30 + .35 * h(4)),
        (np.abs(np.hypot(a * 1.1, v - (h(5) - .5)) - .42) < .13) * (h(6) > .5) * 1.0])
    return ink * (np.abs(v) < 1) * (th < u) * e


def gate(ts, px=2.0):
    """origin = the target's feet; opens at 0, the crystal leaves it from .30 on, shut by 1.0"""
    rng = random.Random(3)
    for t in ts:
        L = HD(260, 150, 130, 350, px)
        u = smooth(clamp(t / .30))
        shut = smooth(prog(t, .62, .95))
        e = (.55 + .6 * u + 1.2 * math.exp(-((t - .32) / .07) ** 2)) * (1 - shut)
        X, Y = L.X / GX, (L.Y - SKY) / GY
        rho = np.hypot(X, Y)
        k = u * (1 - .85 * shut)
        hole = sstep(.80 * k, .80 * k - .16, rho)
        swirl = sample('ridge', np.arctan2(Y, X) / TAU + .55 * np.log(rho + .05) + t * .5, rho * .4 - t * .3, 5)
        L.cover(hole, VOID * .5 + PLUM * (.35 * swirl ** 1.5 * np.clip(rho * 1.4, 0, 1))[..., None], .96)
        L.add(heat(hole * swirl ** 2.2 * 1.5 * e * (.35 + rho), ARC))
        for r, w in ((.84, .016), (1.0, .020), (1.24, .016)):
            L.add(heat(np.exp(-((rho - r * k) / w) ** 2) * (.7 + 1.1 * sample('ridge', np.arctan2(Y, X) / TAU * 3 + t * .3, r, 3)) * 1.5 * e, ARC))
        L.add(heat(glyphs(L, 1.12 * k, .085 * k + .001, t * .10, 1.25 * e, 30, 2, 1.2) + glyphs(L, .92 * k, .055 * k + .001, -t * .16, 1.0 * e, 42, 5, 1.2), ARC))
        for i in range(8):                                                    # diamonds set on the outer ring
            a = i * TAU / 8 + t * .5
            x, y = math.cos(a) * GX * 1.24 * k, SKY + math.sin(a) * GY * 1.24 * k
            blend.put(L, 'nyra-lone', i, x, y, .46 * k, 0, 1 - shut, 1.3)
        L.add((np.exp(-((rho / 1.5) ** 2)) * .30 * e)[..., None] * PLUM)
        if .05 < t < .75:                                                     # what leaks out of it
            for _ in range(2):
                a = rng.uniform(0, TAU)
                x, y = math.cos(a) * GX * .9 * k, SKY + math.sin(a) * GY * .9 * k
                lightning(L, (x, y), (x * rng.uniform(.9, 1.35), y + rng.uniform(20, 58)), rng, 9, .8 * e, ARC, .6, 1, 4)
        yield L


def fall(ts, px=2.0):
    """origin = the target's feet, which the point reaches at .455"""
    rng = random.Random(6)
    lone = [((-1) ** i * rng.uniform(40, 84), 14 + 15 * i + rng.uniform(-6, 6), rng.uniform(.55, 1.05), rng.randrange(8), rng.uniform(0, .08)) for i in range(11)]
    for t in ts:
        L = HD(230, 460, 115, 430, px)
        u = clamp(t / .20)
        v = clamp((t - .20) / (DROP - .20))
        tip = SKY + 78 * out3(u) + (-SKY - 78) * v ** 2.4
        speed = v ** 1.4
        top = sstep(SKY - 4, SKY + 7, L.Y + 3 * np.sin(L.X / 9 + t * 20))     # nothing of it shows above the seal
        A = HD(230, 460, 115, 430, px)
        if speed > .05:                                                       # the air it drives before it
            s = tip - A.Y
            wake = np.exp(-(A.X / (16 + 26 * np.clip(s / 220, 0, 1))) ** 2) * sstep(-4, 20, s) * np.exp(-np.maximum(s, 0) / 190)
            n = sample('ridge', A.X / 60, A.Y / 420 + t * 4, 4)
            A.add(heat(wake * n ** 1.6 * 2.0 * speed, ARC))
            for sg in (-1, 1):
                k = np.linspace(0, 1, 50)
                p = np.stack([sg * (3 + 60 * k ** .7) * (1 + .1 * math.sin(t * 60)), tip + 4 - 190 * k], 1)
                ok, uu, d = A.path(p, 7)
                A.add(heat(np.exp(-(d / (1.2 + 3 * uu)) ** 2) * ok * (1 - uu) ** 1.2 * 2.2 * speed, ARC))
        for x, dy, z, sd, b in lone:                                         # splinters that come with it
            blend.put(A, 'nyra-lone', sd + t * 12, x * (1 - .25 * v), tip - dy - 20 * (1 - v) + 40 * b, z, .10 * (x > 0) - .05, clamp((t - b) / .08), 1.0 + .4 * speed)
        blend.lay(A, 'nyra-mount', t, 1, 1.05 + .35 * speed, dx=-10, dy=tip + 5)
        L.c, L.a = A.c * top[..., None], A.a * top
        L.light = A.light * top[..., None]
        flare(L, 0, tip, 60 + 110 * speed, .5 + 1.5 * speed, ARC, (0, math.pi / 2))
        g = np.exp(-((L.X / (18 + 60 * v)) ** 2 + ((L.Y - 2) / (6 + 12 * v)) ** 2))
        L.cover(g * v, VOID * .6, .55)                                        # its shadow finds the spot
        L.add(heat(np.exp(-((np.hypot(L.X, (L.Y - 2) / .30) - 96 * (1 - .75 * v)) / 2.2) ** 2) * 1.1 * smooth(clamp(t / .2)), ARC))
        yield L


BOX = (380, 420, 190, 344)
STAND = .40                                                                  # it stands this long, then breaks


def impact(ts, px=2.0):
    """origin = the target's feet. back = the crystals behind those who are hit, front = what comes up before them"""
    deb = Debris(26, 7, (120, 420), (3, 9), spread=60)
    sp = Spray(190, 8, (160, 760), (.16, .55), a=(-math.pi, 0), born=(0, .05), spread=(26, 6), grav=420, flat=1)
    sb = Spray(170, 9, (90, 520), (.18, .50), born=(STAND, STAND + .04), spread=(30, 90), grav=280, flat=.9)
    w, h, ox, oy = BOX

    def feed(f, t):
        if t < .07:
            m = np.exp(-((f.X / 34) ** 2 + ((f.Y + 4) / 9) ** 2))
            f.splat(m * .8, .8, .9, None, -40)
            f.u += np.sign(f.X) * np.exp(-((f.Y + 6) / 14) ** 2) * np.exp(-(f.X / 60) ** 2) * 190
    sm = Sim(Fluid(w, h, ox, oy, res=.9, rise=60, cool=4.5, fade=1.7, churn=1100, swirl=10), feed)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        fl = sm.to(t)
        br = max(0, t - STAND)
        out = 1 - smooth(prog(br, .08, .42))
        hit = math.exp(-(t / .05) ** 2)
        light = .75 + 2.2 * hit + 1.8 * math.exp(-((t - STAND) / .045) ** 2) + .5 * clamp(t / STAND) ** 3 * (br <= 0)
        cracks(B, 0, 3, 134, out3(clamp(t / .12)), (.75 + 1.4 * hit) * out, ARC, 4, 12, .36, out, 2.8)
        z = clamp(t / .42)
        shock(B, 0, 3, 34 + 132 * out3(z), 28 * (1 - z) + 3, 2.1 * (1 - z) ** 1.3, t, ARC, .36, 3)
        z2 = clamp((t - .07) / .40)
        if z2 > 0:
            shock(B, 0, 3, 20 + 96 * out3(z2), 16 * (1 - z2) + 2, 1.3 * (1 - z2) ** 1.4, t, ARC, .36, 8)
        smoke(B, fl, VOID * 1.4, PLUM * .9 + VIOLET * .08, .62 * out, 1.0)
        B.add((np.exp(-((B.X / 92) ** 2 + ((B.Y + 76) / 120) ** 2)) * .20 * light * out)[..., None] * PLUM)
        blend.lay(B, 'nyra-crash-far', t, 1, 1.0 + .30 * (light - .75))
        if br <= 0:                                                          # it cracks from the point up
            u = smooth(prog(t, .10, STAND))
            rr = random.Random(2 + int(t * 15))
            for i in range(3):
                x = rr.uniform(-24, 24)
                lightning(B, (x * .4, 0), (x + rr.uniform(-10, 10), -30 - 130 * u * rr.uniform(.6, 1)), rr, 12, .9 * u, ARC, .6, 2, 5)
        blend.lay(L, 'nyra-crash-near', t, 1, 1.05 + .30 * (light - .75))
        rocks(L, deb.at(t, 0, 2, 8, (.5, .8)), .55, VIOLET, (0, -10, 40), rim=LILAC * .5, albedo=(.10, .08, .13))
        if t < .30:
            c = 1 - t / .30
            rays(L, 0, -10, 190, 1.25 * c ** 2.2, t, ARC, 4, inner=.10)
            flare(L, 0, -6, 250, 2.6 * c ** 3, ARC, (0, math.pi / 2))
        if br > 0:
            c = 1 - prog(br, 0, .24)
            rays(L, 0, -88, 170, 1.1 * c ** 2.2, t, ARC, 9, inner=.16)
            flare(L, 0, -88, 190, 1.7 * c ** 3, ARC, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0, 14), ARC, 2.4)
        sparks(L, sb.at(t, 0, -90), ARC, 2.2)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'nyra-ult-gate': dict(fn=gate, ts=S(0, 30 * F), ms=1000 / 30),
    'nyra-ult-fall': dict(fn=fall, ts=[(i + .5) * .035 for i in range(13)], ms=35),
    'nyra-ult-crash': dict(fn=impact, ts=S(0, 27 * F), ms=1000 / 30, split=True),
}
