"""Sylvara Ultimate Emerald Skyfall — one arrow goes up and the forest answers: a crown of leaves opens over the enemies and
emerald arrows pour out of it without a pause (user 2026-12-10: one shower), each one flowers where it strikes.
Draft: arrows, leaves and flowers are drawn in code."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)
from extra import cover, hoop, window
from sketch import needle

INK, PINE, LEAF, LIME, PALE = hexc('03140a'), hexc('0d5a2c'), hexc('2fd267'), hexc('c4ff9a'), hexc('fdffe9')
BLOOM, HONEY = hexc('ffd9ef'), hexc('ffd87a')
WILD = [(0, PINE * 0), (.12, PINE * .9), (.4, LEAF * .75), (.8, LEAF * 1.3 + LIME * .3), (1.4, LIME * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
GEM = (PINE * .55, LEAF * .60, PALE * .9)
CLOTH = (PINE * .6, LEAF * .45, LIME * .7, [(0, LEAF * 0), (.5, LEAF * .9), (1, LIME * 1.6)])
F = 1 / 30
RX, RY = 118, 56                                                             # the 3 x 2 on the ground
TOP = -238                                                                   # where the crown of leaves hangs
LOOP = .8


class HD(kit.HD):
    burn = (.12, .13, .08)


def leaf(L, x, y, a, ln, w, turn=1.0, light=1.0, alpha=1.0):
    if ln < 1.5 or alpha <= .02:
        return
    sl = window(L, (x - ln, y - ln), (x + ln, y + ln))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    c, s = math.cos(a), math.sin(a)
    u, v = (X * c + Y * s) / ln + .5, -X * s + Y * c
    prof = w * max(.16, abs(turn)) * np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** .8), 0, 1) + 1e-3
    al = np.clip((prof - np.abs(v)) * L.k * .9 + .5, 0, 1) * (u > 0) * (u < 1) * alpha
    q = v / prof
    lit = np.where(q * np.sign(turn + 1e-6) < 0, .95, .40) * light
    vein = np.abs(np.sin((u * 6 + np.abs(q)) * 3.1)) ** 8
    col = PINE * .5 + LEAF * (.62 * np.clip(lit - .15 * vein, 0, 1.4))[..., None] + LIME * (np.clip(lit - .7, 0, 1) * .8)[..., None]
    cover(L, sl, al, col.astype(np.float32))
    L.light[sl] += heat((np.exp(-(v / .7) ** 2) * .45 + np.exp(-((1 - np.abs(q)) * prof / .7) ** 2) * .28) * al * light, WILD)


def arrow(L, x, y, a, ln, e, t, alpha=1.0, head=1.0, stuck=False):
    """point at (x, y), flying along a: an emerald head, a living shaft, two leaves for fletching"""
    d = np.array([math.cos(a), math.sin(a)])
    p = np.array([x, y])
    b = p - d * ln
    n = np.array([-d[1], d[0]])
    for sg in (-1, 1):
        for k in (.0, .16):
            q = b + d * ln * (.10 + k) + n * sg * 3.4
            leaf(L, q[0] - d[0] * 3, q[1] - d[1] * 3, a + math.pi - sg * .42, 15, 3.0, sg, 1.1, alpha)
    blade(L, tuple(b), tuple(p - d * 8), 2.0, .8 * e * alpha, t, WILD, 3, PINE)
    if not stuck:                                                            # else the head is in the ground
        needle(L, tuple(p - d * 23 * head), tuple(p), 5.2 * head, GEM, WILD, t, 1.0 * e, alpha)


def flower(L, x, y, r, u, light, alpha=1.0, seed=0):
    """a small white wild rose, seen a little from above; u = how far it is open"""
    if u <= 0 or alpha <= .02:
        return
    sl = window(L, (x - r * 1.3, y - r), (x + r * 1.3, y + r))
    if sl is None:
        return
    X, Y = (L.X[sl] - x) / r, (L.Y[sl] - y) / (r * .62)
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) + seed
    lobe = (.62 + .38 * np.abs(np.cos(th * 2.5)) ** .7) * u
    al = np.clip((lobe - rho) * r * L.k * .7 + .5, 0, 1) * alpha
    sh = .45 + .55 * np.clip(rho / max(u, .1), 0, 1) - .25 * np.abs(np.sin(th * 2.5)) ** 6
    cover(L, sl, al, (PALE * .98 * sh[..., None] + BLOOM * .30 * np.clip(1 - rho * 1.4, 0, 1)[..., None]).astype(np.float32) * light)
    L.light[sl] += (np.exp(-(rho / .22) ** 2) * alpha * u)[..., None] * HONEY * 2.2 * light


def ascent(ts, px=2.0):
    """origin = the arrow on the string, pointing up; loosed at 0"""
    sp = Spray(70, 4, (60, 300), (.14, .40), a=(-2.4, -.4), born=(0, .05), grav=160, flat=1)
    A = -1.02                                                                # the way it goes
    d = np.array([math.cos(A), math.sin(A)])
    n = np.array([-d[1], d[0]])
    rng = random.Random(6)
    lv = [(rng.uniform(0, 1), rng.uniform(0, TAU), rng.uniform(9, 24), rng.uniform(.25, .5), rng.uniform(9, 15), rng.uniform(0, 6)) for _ in range(26)]
    for t in ts:
        L = HD(300, 380, 70, 330, px)
        s = 960 * t + 500 * t * t
        c = 1 - prog(t, 0, .24)
        hoop(L, 0, 0, 14 + 46 * out3(1 - c), 10 * c + 1.5, 1.9 * c ** 1.4, t, WILD, 3, .32, A, INK)
        flare(L, 0, 0, 120, 2.0 * c ** 2, WILD, (A, A + math.pi / 2))
        for i in range(3):                                                    # three ribbons of wind wound round its way
            k = np.linspace(0, 1, 70)
            m = (s - 14) * k
            ph = m / 34 - t * 16 + i * TAU / 3
            w = (6 + 13 * (1 - k)) * np.sin(np.pi * np.clip(k * .92 + .05, 0, 1)) ** .6
            p = d * m[:, None] + n * (np.sin(ph) * w)[:, None]
            silk(L, p, (1.0 + 3.6 * np.abs(np.cos(ph))) * np.sin(np.pi * np.clip(k * .94 + .04, 0, 1)) ** .7, t, CLOTH, i + 2, .10 + 1.0 * smooth(prog(t, .14, .46)), 1.2, 1.1)
        fade = 1 - smooth(prog(t, .10, .42))
        blade(L, (0, 0), tuple(d * max(20, s)), 5, 1.3 * fade, t, WILD, 4, INK)
        for u, ph, r, lf, z, w in lv:
            q = (t - u * .16) / lf
            if 0 < q < 1:
                m = u * 330
                x, y = d * m + n * math.sin(ph + q * 5) * r * (1 + q)
                leaf(L, x, y + 60 * q * q, w + q * 7, z, z * .24, math.cos(ph + q * 9), 1.1, clamp((1 - q) * 3))
        if s < 400:
            arrow(L, *(d * (s + 30)), A, 66, 1.3, t, 1, 1.25)
        sparks(L, sp.at(t), WILD, 2)
        yield L


def ground(ts, px=2.0, loop=True):
    """origin = the middle of the area. a ring of wild grass and flowers that lights up under the shower"""
    r = random.Random(4)
    tuft = [(TAU * (i + r.uniform(-.4, .4)) / 44, r.uniform(.90, 1.10), r.uniform(12, 24), r.uniform(-.5, .5), r.uniform(0, TAU), r.uniform(0, .7)) for i in range(44)]
    ros = [(TAU * (i + r.uniform(-.3, .3)) / 9, r.uniform(.88, 1.06), r.uniform(8.5, 12.5), r.uniform(0, TAU), r.uniform(.2, .8)) for i in range(9)]
    for t in ts:
        L = HD(310, 190, 155, 108, px)
        grow = clamp(t / .30) if not loop else 1.0
        a = (t / LOOP * TAU) if loop else t * TAU / LOOP
        X, Y = L.X / RX, L.Y / RY
        rho, th = np.hypot(X, Y), np.arctan2(Y, X)
        k = smooth(grow)
        n = sample('cloud', X * .4 + .1 * math.cos(a) * .25, Y * .3 + .1 * math.sin(a) * .25, 5)
        g = sstep(1.05 * k + .01, .55 * k, rho)
        L.cover(g, PINE * .30 + LEAF * .10 * n[..., None], .40)
        L.add(heat(g * (.04 + .16 * n ** 2 + .22 * sample('ridge', X * .5 + .06 * math.cos(a), Y * .5 + .06 * math.sin(a), 7) ** 2), WILD))
        ring = np.exp(-((rho - 1.0 * k) / .022) ** 2) * (.5 + 1.0 * sample('ridge', th / TAU * 3, .3 + .08 * math.sin(a), 3)) + .4 * np.exp(-((rho - .86 * k) / .012) ** 2)
        L.add(heat(ring * 1.05, WILD))
        for i in range(2):                                                    # vines plaited along it
            q = np.linspace(0, TAU, 220)
            w = 1.0 + .045 * np.sin(q * 11 + i * math.pi)
            p = np.stack([np.cos(q) * RX * w * k, np.sin(q) * RY * w * k], 1)
            ok, _, dd = L.path(p, 4)
            L.cover(np.clip((1.7 - np.abs(dd)) * L.k + .5, 0, 1) * ok, PINE * .7 + LEAF * .22 * (dd < 0)[..., None])
        for b, rr, h, ln, ph, s0 in sorted(tuft, key=lambda q: math.sin(q[0])):
            u = clamp(k * 1.6 - s0) if not loop else 1
            x, y = math.cos(b) * RX * rr, math.sin(b) * RY * rr
            sway = .16 * math.sin(a + ph)
            leaf(L, x + ln * h * .4, y - h * u * .45, -math.pi / 2 + ln + sway, h * u, 2.7, 1 if ln > 0 else -1, .9)
        for b, rr, z, sd, s0 in sorted(ros, key=lambda q: math.sin(q[0])):
            flower(L, math.cos(b) * RX * rr, math.sin(b) * RY * rr - 3, z, clamp(k * 1.8 - s0) if not loop else 1, 1 + .15 * math.sin(a + sd), 1, sd)
        yield L


_r = random.Random(17)
FALL = []                                                                    # (x, y on the ground, when it lands, lean)
for _i in range(30):
    _a, _d = _r.uniform(0, TAU), math.sqrt(_r.random()) * .92
    FALL.append((math.cos(_a) * _d * RX, math.sin(_a) * _d * RY, (_i + _r.random()) / 30, _r.uniform(-.03, .03)))
AIR, STUCK = .17, .30                                                        # seconds on the way down / standing in the ground
CROWN = [(_r.uniform(0, TAU), _r.uniform(.55, 1.12), _r.uniform(15, 26), _r.uniform(0, TAU), _r.choice((1, 1, 2)), _r.uniform(-7, 7)) for _ in range(70)]


def rain(ts, px=2.0):
    """origin = the middle of the area on the ground; loops. the crown of leaves above, thirty arrows a loop"""
    for t in ts:
        L = HD(330, 400, 165, 318, px)
        a0 = t / LOOP * TAU
        X, Y = L.X / 104, (L.Y - TOP) / 27
        rho, th = np.hypot(X, Y), np.arctan2(Y, X)
        sw = sample('ridge', th / TAU + .35 * np.log(rho + .05) + t / LOOP, rho * .5, 6)      # light turning in the opening
        hole = sstep(1.0, .55, rho)
        L.cover(hole, PINE * .22, .62)
        L.add(heat(hole * (sw ** 2 * 1.4 + .12), WILD))
        L.add(heat(np.exp(-((rho - .98) / .05) ** 2) * (.4 + sw) * 1.1, WILD))
        for front in (False, True):
            for b, rr, z, ph, k, w in CROWN:
                q = b + a0 * (1 if k == 1 else 1)
                if (math.sin(q) > 0) == front:
                    leaf(L, math.cos(q) * 108 * rr, TOP + math.sin(q) * 28 * rr + 3 * math.sin(a0 * k + ph), q + math.pi / 2 + .5 * math.sin(ph) + .25 * math.sin(a0 * k + ph), z, z * .26, math.cos(ph + a0 * k), .75 + .35 * math.sin(q))
        shaft = np.exp(-(L.X / 92) ** 4) * sstep(TOP - 4, TOP + 40, L.Y) * sstep(RY, -20, L.Y)
        L.add(heat(shaft * sample('ridge', L.X / 190, L.Y / 900 - t / LOOP, 8) ** 2 * .34, WILD))                # green daylight coming down
        items = []
        for x, y, u, ln in FALL:
            s = (t / LOOP - u) % 1 * LOOP                                     # since it landed; the last AIR s of the loop it is in the air
            if s > LOOP - AIR:
                items.append((y, x, u, ln, s - LOOP))
            elif s < STUCK + .12:
                items.append((y, x, u, ln, s))
        for y, x, u, ln, s in sorted(items):
            A = math.pi / 2 + ln
            if s < 0:
                k = 1 + s / AIR
                yy = TOP + 6 + (y - TOP - 6) * k
                xx = x * (.74 + .26 * k)
                blade(L, (xx - math.cos(A) * 150 * min(1, k * 2), max(TOP, yy - 150 * min(1, k * 2))), (xx, yy), 2.6, .85, t, WILD, 3, INK)
                arrow(L, xx, yy, A, 48, 1.3, t)
                continue
            al = 1 - smooth(prog(s, STUCK - .06, STUCK + .12))
            c = 1 - prog(s, 0, .16)
            z = clamp(s / .22)
            shock(L, x, y, 6 + 24 * out3(z), 7 * (1 - z) + 1, 1.7 * (1 - z) ** 1.4, t, WILD, .40, 3)
            arrow(L, x, y + 9, A, 46, .8 + .8 * c, t, al, 1, True)
            cover(L, np.s_[:, :], np.exp(-(((L.X - x) / 9) ** 2 + ((L.Y - y - 5) / 4) ** 2)) * al * .8, np.broadcast_to(PINE * .25, L.c.shape))
            flower(L, x, y + 2, 11, out3(clamp((s - .02) / .12)), 1 + c, al, x)
            if c > 0:
                rays(L, x, y - 6, 34, 1.1 * c ** 2, t, WILD, 4, inner=.1)
                flare(L, x, y - 4, 56, 1.7 * c ** 2, WILD, (0, math.pi / 2))
        yield L


def burst(ts, px=2.0):
    """origin = the feet in a struck cell: petals and leaves thrown up"""
    rng = random.Random(8)
    fl = [(rng.uniform(-2.7, -.44), rng.uniform(70, 230), rng.uniform(8, 14), rng.uniform(0, 6), rng.uniform(-9, 9), rng.uniform(.28, .44), rng.random() < .45) for _ in range(16)]
    sp = Spray(40, 5, (80, 330), (.12, .32), a=(-math.pi, 0), grav=300, flat=1)
    for t in ts:
        L = HD(130, 130, 65, 96, px)
        c = 1 - prog(t, 0, .26)
        z = clamp(t / .30)
        shock(L, 0, 0, 10 + 34 * out3(z), 10 * (1 - z) + 1.2, 1.6 * (1 - z) ** 1.4, t, WILD, .40, 3)
        rays(L, 0, -8, 54, 1.0 * c ** 2.2, t, WILD, 4, inner=.12)
        for a, v, z, ph, w, lf, pt in fl:
            q = t / lf
            if q < 1:
                x, y = math.cos(a) * v * t, -4 + math.sin(a) * v * t + 260 * t * t
                if pt:
                    flower(L, x, y, z * .55, 1, 1.1, clamp((1 - q) * 3), ph + w * t)
                else:
                    leaf(L, x, y, ph + w * t, z, z * .27, math.cos(ph + w * t * 1.4), 1.1, clamp((1 - q) * 3))
        flare(L, 0, -10, 80, 1.6 * c ** 2.4, WILD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), WILD, 2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylvara-ult-loose': dict(fn=ascent, ts=S(0, 15 * F), ms=1000 / 30),
    'sylvara-ult-meadow-in': dict(fn=lambda ts, px=2.0: ground(ts, px, False), ts=S(0, 9 * F), ms=1000 / 30),
    'sylvara-ult-meadow': dict(fn=ground, ts=[i * LOOP / 12 for i in range(12)], ms=LOOP * 1000 / 12),
    'sylvara-ult-skyfall': dict(fn=rain, ts=[i * LOOP / 24 for i in range(24)], ms=1000 / 30),
    'sylvara-ult-strike': dict(fn=burst, ts=S(0, 13 * F), ms=1000 / 30),
}
