"""Mirelle S2 Glassbind — frost draws a snow crystal under the enemies while she reads; then ribs of clear ice shoot up round
them, bow inward and lock like a cage, stand for a breath and burst. The ice comes from Blender (b_ice.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

INK, NAVY, ICE, FROST, PALE = hexc('06101f'), hexc('1c4a86'), hexc('63c3f4'), hexc('cdf2ff'), hexc('fdffff')
COLD = [(0, NAVY * 0), (.12, NAVY * .8), (.4, ICE * .65), (.8, ICE * 1.1 + FROST * .3), (1.4, FROST * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
RX, RY = 82, 40                                                              # the 2 x 2 on the ground, seen from the side
LOCK, BURST = .17, .56
CAGE, CUFF = (280, 250, 140, 184), (120, 90, 60, 62)


class HD(kit.HD):
    burn = (.10, .12, .14)


def seal(ts, px=2.0):
    """origin = the middle of the area on the ground; the cage comes at 1.0"""
    rng = random.Random(3)
    fl = [(rng.uniform(0, TAU), rng.uniform(.2, 1), rng.uniform(14, 40), rng.uniform(0, .75), rng.uniform(.4, .7), rng.uniform(.8, 1.9)) for _ in range(40)]
    for t in ts:
        L = HD(230, 150, 115, 96, px)
        u = clamp((t - .05) / .85)
        end = 1 - smooth(prog(t, .98, 1.18))
        e = (.55 + .45 * u + 1.2 * math.exp(-((t - .98) / .07) ** 2)) * end
        X, Y = L.X / RX, L.Y / RY
        rho, th = np.hypot(X, Y), np.arctan2(Y, X)
        n = sample('fine', X * .35 + .2, Y * .35, 5)
        front = u * 1.15 + .22 * (n - .5)
        rime = sstep(front, front - .16, rho) * sstep(1.12, .92, rho)          # rime creeping out over the grass
        L.cover(rime, FROST * (.34 + .5 * sample('ridge', X * .5, Y * .5, 7))[..., None] + ICE * .10, .46 * end)
        a = np.mod(th + math.pi / 6, math.pi / 3) - math.pi / 6                # six arms, folded onto one
        x, y = rho * np.cos(a), np.abs(rho * np.sin(a))
        m = np.exp(-(y / .016) ** 2) * (x < 1.0)
        for p, ln in ((.28, .20), (.46, .30), (.64, .24), (.80, .14)):
            s = (x - p) - y * .58
            m = np.maximum(m, np.exp(-(s / .014) ** 2) * (y < ln) * (x > p - .01))
        m = np.maximum(m, np.exp(-((rho - .30) / .010) ** 2) * .7)
        ring = np.exp(-((rho - 1.0) / .016) ** 2) + .5 * np.exp(-((rho - .90) / .010) ** 2)
        run = np.mod((th + math.pi / 2) / TAU, 1) < smooth(clamp(u * 1.25)) * 1.001
        g = (m * sstep(front, front - .05, rho) + ring * run) * e
        tip = np.exp(-((rho - front) / .05) ** 2) * rime * (1 - u) * .8
        L.add(heat(g * (.45 + 1.5 * sample('ridge', X * .9, Y * .6, 4) ** 1.3) + L.blur(g, 2.2) * .35 + tip, COLD))
        L.add((rime * .06 * e)[..., None] * ICE)
        for a_, r, v, b, lf, s in fl:
            q = (t - b) / lf
            if 0 < q < 1:
                p = r * u
                L.add(heat(np.exp(-(((L.X - math.cos(a_ + q) * RX * p) ** 2 + (L.Y - math.sin(a_ + q) * RY * p + v * q) ** 2) / (.8 * s) ** 2)) * 1.6 * math.sin(math.pi * q) * end, COLD))
        yield L


def ribs():
    """(foot angle, height, width, lean along the ring, start)"""
    r = random.Random(12)
    out = []
    for i in range(12):
        a = TAU * (i + .5 + r.uniform(-.18, .18)) / 12
        out.append((a, r.uniform(108, 138) * (1.0 if math.sin(a) < 0 else .92), r.uniform(5.6, 8.0), r.uniform(-.25, .25), r.uniform(0, .045), i))
    return out


RIBS = ribs()


def cage(ts, px=2.0):
    """origin = the middle of the area on the ground. back / front of the cage either side of those inside"""
    sp = Spray(120, 5, (70, 380), (.18, .50), a=(-math.pi, 0), born=(0, .05), spread=(70, 10), grav=360, flat=1)
    sb = Spray(150, 6, (90, 460), (.18, .46), born=(BURST, BURST + .04), spread=(56, 34), grav=330, flat=.9)
    for t in ts:
        B, L = HD(*CAGE, px), HD(*CAGE, px)
        burst = max(0, t - BURST)
        out = 1 - smooth(prog(burst, .06, .40))
        flash = 1.9 * math.exp(-((t - LOCK) / .045) ** 2)
        light = .62 + flash * .8 + 1.4 * math.exp(-((t - BURST) / .04) ** 2) + .10 * math.sin(t * 26)
        z = clamp(t / .36)
        shock(B, 0, 0, 40 + 78 * out3(z), 18 * (1 - z) + 2, 1.7 * (1 - z) ** 1.3, t, COLD, RY / RX, 3)
        g = np.exp(-(((B.X / RX) ** 2 + (B.Y / RY) ** 2)) * 1.1)
        B.cover(g * sstep(.25, .6, sample('fine', B.X / 90, B.Y / 50, 6) + .25), FROST * .55, .50 * out)
        B.add((g * .20 * light * out)[..., None] * ICE)
        blend.lay(B, 'mirelle-cage-far', t, .96, 1.0 + .35 * flash)
        L.cover(np.exp(-((L.X / 74) ** 2 + ((L.Y + 52) / 60) ** 2) ** 2) * smooth(prog(t, LOCK - .06, LOCK + .04)) * (burst <= 0), FROST * .6, .10)   # cold breath held inside
        blend.lay(L, 'mirelle-cage-near', t, .92, 1.08 + .35 * flash)
        if t < BURST + .02:
            y = -122
            rays(L, 0, y, 60, .8 * flash, t, COLD, 5, inner=.2)
            flare(L, 0, y, 60 + 60 * min(1, flash), (.35 + 1.0 * flash) * smooth(clamp((t - LOCK + .05) / .06)), COLD, (0, math.pi / 2))
        if burst > 0:
            c = 1 - prog(burst, 0, .20)
            rays(L, 0, -48, 120, 1.0 * c ** 2.2, t, COLD, 8, inner=.25)
            z = clamp(burst / .34)
            shock(B, 0, 0, 60 + 66 * out3(z), 15 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, COLD, RY / RX, 5)
        sparks(L, sp.at(t, 0, -4), COLD, 1.8)
        sparks(L, sb.at(t, 0, -50), COLD, 2.0)
        yield B, L


def bind(ts, px=2.0):
    """origin = the feet of a rooted enemy: a cuff of ice grows round the ankles, holds and cracks"""
    sp = Spray(50, 3, (50, 230), (.14, .34), born=(.80, .84), grav=300, flat=.8, spread=(18, 4))
    for t in ts:
        L = HD(*CUFF, px)
        gone = prog(t, .80, 1.0)
        e = .75 + 1.4 * math.exp(-(t / .06) ** 2) + 1.0 * math.exp(-((t - .82) / .05) ** 2)
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 15) ** 2)) * .24 * e * (1 - gone))[..., None] * ICE)
        blend.lay(L, 'mirelle-cuff', t, 1, 1.05 + .3 * (e - .75))
        z = clamp(t / .26)
        shock(L, 0, 0, 14 + 24 * out3(z), 8 * (1 - z) + 1, 1.3 * (1 - z) ** 1.3, t, COLD, .38, 2)
        sparks(L, sp.at(t, 0, -6), COLD, 2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mirelle-s2-seal': dict(fn=seal, ts=S(0, 36 * F), ms=1000 / 30),
    'mirelle-s2-cage': dict(fn=cage, ts=S(0, 28 * F), ms=1000 / 30, split=True),
    'mirelle-s2-cuff': dict(fn=bind, ts=S(0, 30 * F), ms=1000 / 30),
}
