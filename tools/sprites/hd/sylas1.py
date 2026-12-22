"""Sylas S1 Dusk Mark — a small eclipse forms on the crossbow; the bolt carries it over and it closes on the target as a sight. (draft)"""
import math
import random

import numpy as np

import kit
from extra import hoop, mach
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, vortex)
from sketch import needle
from sylas import DUSK, ICE, INK, NAVY
from sylas2 import CLOTH

STEEL = (INK * 1.5, NAVY * 1.1, ICE * .8)
F = 1 / 40


class HD(kit.HD):
    burn = (.10, .13, .15)


def eclipse(L, x, y, r, e, t, spin=0.0, sq=1.0, ray=1.0, bite=.16):
    """a black sun: dead disc, thin fire at its limb, one bright bead, streamers"""
    dx, dy = (L.X - x) / sq, L.Y - y
    rho, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    q = (rho - r) / r
    st = sample('ridge', th / TAU * 2 + spin, rho / 260 - t * .25, 5)
    s2 = sample('fine', th / TAU * 3 - spin, rho / 200 - t * .2, 6)
    lean = .5 + .5 * np.cos(th - 2.4 - spin * TAU)                            # thicker on one side, like a real crescent of light
    cor = np.where(q > 0, np.exp(-q / (.10 + .34 * s2 * ray)) * (.30 + 1.6 * st ** 1.5) + np.exp(-q / .05) * 1.4, 0) * (.45 + .9 * lean)
    halo = np.exp(-np.maximum(q, 0) ** 2 * 1.8) * .16 * (q > 0)
    L.cover(np.exp(-np.maximum(q, 0) * 2.2) * min(1, e), INK, .72)
    disc = np.clip((r - rho) * L.k * .7 + .5, 0, 1)
    L.cover(disc * min(1, e * 1.5), hexc('02060f') + NAVY * .10 * (np.clip(rho / r, 0, 1) ** 4)[..., None], 1)
    L.void = np.clip((r - 1.0 - rho) / 3, 0, 1) * .94 * min(1, e * 1.5)
    L.add(heat((cor + halo) * e, DUSK))
    a = 2.4 + spin * TAU
    bx, by = x + math.cos(a) * r * sq, y + math.sin(a) * r
    L.add(heat(np.exp(-(((L.X - bx) ** 2 + (L.Y - by) ** 2) / (r * bite) ** 2)) * 3.2 * e, DUSK))


def fangs(L, x, y, r0, r1, w, e, rot, t):
    """four sight blades pointing at the middle"""
    for i in range(4):
        a = rot + i * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        needle(L, (x + c * r1, y + s * r1), (x + c * r0, y + s * r0), w, STEEL, DUSK, t, 1.0 * e, min(1, e))


def charge(ts, px=2.0):
    """origin = the crossbow tip; released at .31"""
    rng = random.Random(7)
    dust = [(rng.uniform(0, TAU), rng.uniform(44, 92), rng.uniform(0, .5), rng.uniform(.35, .5), rng.uniform(1.4, 2.8)) for _ in range(30)]
    sp = Spray(60, 5, (120, 420), (.10, .28), a=(-.6, .6), grav=10, flat=1)
    for t in ts:
        L = HD(220, 200, 100, 100, px)
        u, after = clamp(t / .31), max(0, t - .31)
        if after == 0:
            r = 4 + 17 * smooth(u) + .8 * math.sin(t * 60) * u
            vortex(L, 10, 0, 76, (.25 + .8 * u) * smooth(clamp(t / .08)), t, DUSK, 3, 2, 3.0, 1.0, .20, 1.8)
            for a, rr, b, lf, sw in dust:
                v = (u - b) / lf
                if 0 < v < 1:
                    q = np.linspace(0, .18, 12)
                    d = rr * (1 - np.clip(v - q, 0, 1)) ** 1.4
                    p = np.stack([10 + np.cos(a + sw * (v - q)) * d, np.sin(a + sw * (v - q)) * d], 1)
                    L.add(heat(L.streaks([(*p[i], *p[i + 1], 1.3 * (1 - i / 12), math.sin(math.pi * v) * (1 - i / 12)) for i in range(11)]) * 2, DUSK))
            eclipse(L, 10, 0, r, .5 + .8 * u, t, .12 * t, 1, .6 + .7 * u)
            fangs(L, 10, 0, r + 7, r + 30, 2.0 * u + .2, u, t * 4, t)
            L.add(heat(np.exp(-((np.hypot(L.X - 10, L.Y) - r) / 1.2) ** 2) * 2.0 * u ** 3, DUSK))
        else:                                                                 # it snaps shut into the bolt
            z = clamp(after / .16)
            hoop(L, 12 + 34 * out3(z), 0, 22 + 40 * out3(z), 10 * (1 - z) + 1.5, 1.9 * (1 - z) ** 1.4, t, DUSK, 3, .32, dark=INK)
            rays(L, 10, 0, 64, 1.2 * (1 - z) ** 1.8, t, DUSK, 4, .8)
            flare(L, 10, 0, 120, 2.3 * (1 - z) ** 2.2, DUSK, (0, math.pi / 2))
            sparks(L, sp.at(after, 8, 0), DUSK)
        yield L


def fly(idx, n=8, px=2.0):
    """origin = the eclipse on the bolt's head"""
    for i in idx:
        L = HD(330, 150, 244, 75, px)
        t, last = i * .06, i == n - 1
        e = .35 if last else 1.0
        tail = 90 + 110 * min(1, i / 4)
        for j in range(3):
            k = np.linspace(0, 1, 44)
            y = np.sin(k * 6 - i * 1.5 + j * 2.1) * (5 + 15 * k) * (1 if j % 2 else -1)
            silk(L, np.stack([-8 - k * tail * (.9 + .12 * j), y], 1), 6.4 * np.sin(np.pi * np.clip(k * .9 + .08, 0, 1)) ** .7, t, CLOTH, j + 2, .22 + .4 * last, 1.2, .9)
        blade(L, (-tail, 0), (30, 0), 7, 1.1 * e, t, DUSK, 4, INK)
        mach(L, 58, 0, .60, 200, 1.0 * e, t, DUSK, 5, 7, INK)
        if not last:
            needle(L, (-58, 0), (54, 0), 3.4, STEEL, DUSK, t, 1.4)
            eclipse(L, 0, 0, 15, 1.25, t, i * .13, .82, 1.3)
            needle(L, (4, 0), (56, 0), 3.0, STEEL, DUSK, t, 1.5)
            fangs(L, 0, 0, 20, 38, 2.2, 1.0, i * .5, t)
            flare(L, 52, 0, 74, 1.6, DUSK, (0, math.pi / 2))
        yield L


def brand(ts, px=2.0):
    """origin = the target's body: the eclipse opens, four blades close, only the mark is left"""
    sp = Spray(110, 9, (150, 560), (.16, .44), grav=60, flat=.95)
    for t in ts:
        L = HD(290, 270, 145, 145, px)
        c, end = 1 - prog(t, 0, .22), 1 - smooth(prog(t, .46, .74))
        op = out3(clamp(t / .13))
        sh = smooth(prog(t, .30, .60))
        r = (8 + 40 * op) * (1 - .74 * sh)
        for i in range(2):
            z = clamp((t - .04 * i) / .40)
            if 0 < z < 1:
                shock(L, 0, 46, 18 + 92 * out3(z), 13 * (1 - z) + 2, 1.4 * (1 - z) ** 1.4, t, DUSK, .34, i + 3)
        if c > 0:
            rays(L, 0, 0, 100, 1.2 * c ** 2, t, DUSK, 5, inner=.32)
        sparks(L, sp.at(t), DUSK)
        eclipse(L, 0, 0, r, (1.0 + 1.0 * c) * end, t, .05 + t * .10, 1, 1.5 * (1 - .5 * sh))
        cl = smooth(prog(t, .16, .245))                                       # the sight snaps in
        if t > .05:
            f = 88 - 46 * cl
            fangs(L, 0, 0, f * (1 - .55 * sh), (f + 50) * (1 - .62 * sh), 5.2 * (1 - .5 * sh), smooth(prog(t, .05, .12)) * end * 1.2, -.10 * (1 - cl), t)
        k = math.exp(-((t - .25) / .035) ** 2)
        flare(L, 0, 0, 170, 1.7 * k + 1.6 * c ** 3, DUSK, (0, math.pi / 2))
        z = clamp((t - .235) / .26)
        if 0 < z < 1:
            hoop(L, 0, 0, 44 + 34 * out3(z), 9 * (1 - z) + 1.5, 1.9 * (1 - z) ** 1.5, t, DUSK, 5, 1.0, dark=INK)
        yield L


LOOP = 2.2


def mark_in(ts, px=2.0):
    for t in ts:
        L = HD(130, 130, 65, 65, px)
        u = smooth(clamp(t / .28))
        eclipse(L, 0, 0, 22 - 12.5 * u, 1.0 * smooth(clamp(t / .05)), 0, .30 * (1 - u), 1, .7)
        fangs(L, 0, 0, 34 - 21 * u, 58 - 34 * u, 3.0 - 1.1 * u, smooth(clamp(t / .05)), .7 * (1 - u) ** 2, 0)
        flare(L, 0, 0, 54, 1.5 * math.exp(-((t - .28) / .05) ** 2), DUSK, (0, math.pi / 2))
        yield L


def mark(ts, px=2.0):
    """what stays: a coin-sized eclipse between four blades; loops"""
    for t in ts:
        L = HD(72, 72, 36, 36, px)
        a = t / LOOP * TAU
        eclipse(L, 0, 0, 9.5, .85 + .20 * math.sin(a * 2), 0, 0, 1, .7 + .25 * math.sin(a))
        br = 1.4 * (.5 - .5 * math.cos(a * 2))
        fangs(L, 0, 0, 13 + br, 24 + br, 1.9, .9, 0, 0)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylas-s1-eclipse': dict(fn=charge, ts=S(0, 20 * F), ms=25),
    'sylas-s1-moonbolt': dict(fn=fly, ts=list(range(8)), ms=60, sym=True),
    'sylas-s1-brand': dict(fn=brand, ts=S(0, 23 / 30, 1 / 30), ms=1000 / 30),
    'sylas-s1-mark-in-hd': dict(fn=mark_in, ts=S(0, 14 * F), ms=25),
    'sylas-s1-mark-hd': dict(fn=mark, ts=[i * LOOP / 22 for i in range(22)], ms=100),
}
