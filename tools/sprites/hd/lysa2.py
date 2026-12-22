"""Lysa S2 Guard Blessing — a rose window of emerald glass and gold opens behind the ally, lights pane by pane, then stays as a halo.
The window comes from Blender (b_relics.py)."""
import math

import numpy as np

import blend
import kit
from kit import (TAU, Spray, clamp, flare, heat, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from lysa3 import GOLD, HOLY, JADE, LIFE, MINT

F = 1 / 30


class HD(kit.HD):
    burn = (.05, .06, .05)


LOOP, C = 4.0, -34                                                         # C = height of the window's middle over the feet
CAST, BLESS, HALO = (150, 150, 75, 75), (250, 270, 125, 190), (130, 130, 65, 96)


def state(which, t):
    """the window, shared with the Blender scene: middle, radius, turn, lit(pane phase, ring) and opacity"""
    if which == 'cast':
        u = clamp(t / .5)
        e = math.sin(math.pi * clamp(u * 1.05)) ** .7
        return 0, 0, 30 * out3(clamp(t / .22)) + 1, -.6 + t * 1.6, lambda k, g: .5 + .8 * e + 0 * k, .92 * smooth(clamp((1 - u) * 4))
    if which == 'bless':
        op, sh = out3(clamp(t / .20)), smooth(prog(t, .86, 1.14))
        front, peak = clamp((t - .10) / .42) * 1.25, math.exp(-((t - .60) / .10) ** 2)
        r = (16 + 76 * op + 5 * math.exp(-((t - .20) / .06) ** 2)) * (1 - .52 * sh)
        lit = lambda k, g: np.clip((front - k * .85 - g * .05) * 7, 0, 1) * (.72 + .8 * peak) + .9 * np.exp(-((front - k * .85 - g * .05 - .06) / .05) ** 2)
        return 0, C, r, -1.1 * (1 - out3(clamp(t / .55))), lit, smooth(clamp(t / .08)) * (1 - .20 * sh)
    a = t / LOOP
    return 0, C, 44 + 1.0 * math.sin(a * TAU * 2), a * TAU / 12, lambda k, g: .42 + .85 * np.exp(-((np.mod(k - a + .5, 1) - .5) / .10) ** 2) + .16 * math.sin(a * TAU * 2), .80


def cast(ts, px=2.0):
    """origin = the crystal of her staff"""
    sp = Spray(40, 4, (30, 150), (.25, .5), grav=-60, size=(.3, .9))
    for t in ts:
        L = HD(*CAST, px)
        u = clamp(t / .5)
        e = math.sin(math.pi * clamp(u * 1.05)) ** .7
        blend.lay(L, 'lysa-rose-cast', t, state('cast', t)[5])
        flare(L, 0, 0, 74, 1.2 * e, LIFE, (0, math.pi / 2))
        sparks(L, sp.at(t), HOLY, 1.8)
        yield L


def bless(ts, px=2.0):
    """origin = the ally's feet; back = the window, front = falling light and the seal closing"""
    sp = Spray(70, 9, (40, 210), (.35, .8), a=(-math.pi, 0), born=(.30, .55), spread=(40, 10), grav=-50, size=(.4, 1.1))
    for t in ts:
        B, L = HD(*BLESS, px), HD(*BLESS, px)
        op = out3(clamp(t / .20))
        sh = smooth(prog(t, .86, 1.14))
        front = clamp((t - .10) / .42) * 1.25
        peak = math.exp(-((t - .60) / .10) ** 2)
        B.add((np.exp(-((B.X / 92) ** 2 + ((B.Y - C) / 92) ** 2) * 1.3) * (.10 + .30 * peak + .14 * op) * (1 - sh * .7))[..., None] * JADE)
        rays(B, 0, C, 120, (.35 * op + 1.1 * peak) * (1 - sh), t, HOLY, 4, inner=.62)
        blend.lay(B, 'lysa-rose-bless', t, state('bless', t)[5])
        # colour thrown on the floor by the glass
        q = np.hypot(L.X / 70, (L.Y - 6) / 24)
        n = sample('cloud', L.X / 60, L.Y / 30, 6)
        B.add((np.clip(1 - q, 0, 1) ** 1.2 * (.3 + n) * .75 * clamp(front) * (1 - sh))[..., None] * (JADE * .8 + GOLD * .3))
        for x0, w, h in ((-34, 9, 0), (-8, 12, 1), (22, 8, 2), (42, 6, 3)):   # shafts through it, onto the ally
            v = (L.X - x0 - (L.Y - C) * .16) / w
            m = np.exp(-v ** 2) * sstep(-96, -40, L.Y) * sstep(18, -10, L.Y) * clamp(front - .1 * h) * (1 - prog(t, .70, .95))
            L.add((m * (.16 + .30 * peak) * (.6 + .8 * sample('cloud', v * .2 + h, L.Y / 200 + t * .3, 3)))[..., None] * (MINT if h % 2 else GOLD))
        z = clamp((t - .58) / .34)                                            # all panes alight: it closes on the ally
        if 0 < z < 1:
            i = np.exp(-((np.hypot(L.X, L.Y - C) - (78 - 40 * smooth(z))) / (1 + 2.2 * (1 - z))) ** 2) * (1 - z) ** .8
            L.add(heat(i * .8 * (.4 + sample('ridge', np.arctan2(L.Y - C, L.X) / TAU * 3, z * .3, 3)), HOLY))
            shock(L, 0, 2, 16 + 74 * out3(z), 10 * (1 - z) + 1.5, 1.4 * (1 - z) ** 1.3, t, LIFE, .34, 3)
        flare(L, 0, C, 150, 1.4 * peak, HOLY, (0, math.pi / 2))
        sparks(L, sp.at(t), HOLY, 1.8)
        yield B, L


def halo(ts, px=2.0):
    """the window left behind the ally, a light walking round its panes; loops"""
    for t in ts:
        L = HD(*HALO, px)
        L.add((np.exp(-((L.X / 56) ** 2 + ((L.Y - C) / 56) ** 2) * 1.4) * .16)[..., None] * JADE)
        blend.lay(L, 'lysa-rose-halo', t, state('halo', t)[5])
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lysa-s2-spark': dict(fn=cast, ts=S(0, 16 * F), ms=1000 / 30),
    'lysa-s2-rose': dict(fn=bless, ts=S(0, 36 * F), ms=1000 / 30, split=True),
    'lysa-s2-halo': dict(fn=halo, ts=[i * LOOP / 40 for i in range(40)], ms=100),
}
