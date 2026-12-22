"""Fei S2 Piercing Shot — the wind is drawn into one arrow; it breaks the air on the way and goes straight through."""
import math
import random

import numpy as np

import kit
from extra import hoop, mach, needle, window, cover
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep, tube)

INK, DEEP, JADE, MINT, IVORY, GOLD, SUN = hexc('03211a'), hexc('0c6a4d'), hexc('1fd18c'), hexc('a6ffd8'), hexc('fffdf0'), hexc('ffd873'), hexc('f0a42c')
WIND = [(0, DEEP * 0), (.12, DEEP * .5), (.4, JADE * .55), (.8, JADE * 1.1 + MINT * .3), (1.4, MINT * 2.1 + GOLD * .3), (2.6, IVORY * 5), (4, IVORY * 8)]
AMBER = [(0, SUN * 0), (.15, SUN * .4), (.5, SUN * 1.1), (1.0, GOLD * 2.2), (2.2, IVORY * 5), (4, IVORY * 9)]
SHAFT = (hexc('4a2f10'), hexc('d9a441'), hexc('fff2c4'))
CLOTH = (INK, DEEP * 1.1, MINT * .55, [(0, JADE * 0), (.5, JADE * .8), (1, MINT * 1.4)])
F = 1 / 30
SPAN = 320


class HD(kit.HD):
    burn = (.12, .14, .09)


def leaf(L, x, y, s, a, turn, light=1.0, alpha=1.0):
    """one bamboo leaf, flat side catching the light"""
    c, q = math.cos(a), math.sin(a)
    sl = window(L, np.array([x - s, y - s]), np.array([x + s, y + s]))
    if sl is None or alpha <= .01:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = (X * c + Y * q) / s, (-X * q + Y * c) / s
    w = .20 * max(.15, abs(turn)) * np.clip(1 - u * u, 0, 1) ** .8 * (1 - .35 * u) + 1e-4
    m = np.clip((w - np.abs(v)) * s * L.k * .8 + .5, 0, 1) * (np.abs(u) < 1)
    b = np.where(v < 0, 1.0, .55) * (.7 + .3 * math.copysign(1, turn))
    cover(L, sl, m * alpha, (SUN * .22 + GOLD * .85 * b[..., None]) * light)
    L.light[sl] += heat(m * np.exp(-(v * s / .5) ** 2) * .55 * alpha * light, AMBER)


class Leaves:
    def __init__(self, n, seed, speed, size, a=(0, TAU), life=(.4, .8), swirl=2.0, spread=(6, 10)):
        r = random.Random(seed)
        self.sw = swirl
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(0, TAU), r.uniform(-9, 9), r.uniform(4, 11), r.uniform(*life), r.uniform(-spread[0], spread[0]), r.uniform(-spread[1], spread[1])) for _ in range(n)]

    def draw(self, L, t, x, y, light=1.0):
        for a, v, s, ph, w, tw, lf, dx, dy in self.p:
            q = t / lf
            if not 0 < q < 1:
                continue
            d = v * (1 - math.exp(-t * 5)) / 5
            b = a + self.sw * t * (1 if ph > 3 else -1)
            leaf(L, x + dx + math.cos(b) * d, y + dy + math.sin(b) * d * .8 + 30 * t * t, s, ph + w * t, math.cos(tw * t + ph), light * (1 + 1.2 * math.exp(-t * 6)), 1 - smooth(clamp(q * 2 - 1)))


def great_bow(L, x, y, H, pull, t, glow, gone=0.0):
    """a recurve bow of jade and gold light, taller than two men, that draws with him"""
    fx = pull * .42
    tips = []
    A = HD(L.w, L.h, L.ox, L.oy, L.px, L.ss)
    for s in (-1, 1):
        p = curve([(0, 0), (9, s * H * .10), (13 - fx * .2, s * H * .24), (4 - fx * .7, s * H * .38), (-4 - fx * 1.0, s * H * .47), (5 - fx * 1.25, s * H * .535), (13 - fx * 1.3, s * H * .555)], 60)
        p = p + np.array([x, y], np.float32)
        k = np.linspace(0, 1, 60)
        tube(A, p, 7.2 * (1 - k) ** .55 + 1.7, DEEP * .8 + JADE * .5, MINT * .9, (x + 40, y), np.array([.85, 1.0, .9]), 2, .5, .9, rim=JADE * .9)
        ok, u, d = A.path(p, 10)
        ww = 7.2 * (1 - u) ** .55 + 1.7
        A.add(heat(np.where(ok & (np.abs(d) < ww), np.exp(-(d / 1.0) ** 2) * (.7 + .6 * np.sin(u * 40 - t * 26)) * sstep(.12, .2, u), 0) * 1.3 * glow, WIND))
        for q, w in ((.02, 9), (.16, 9), (.40, 7.6), (.62, 6.4), (.80, 5), (.965, 4.4)):      # gold collars
            i = int(q * 59)
            tg = p[min(59, i + 1)] - p[max(0, i - 1)]
            tg = tg / (np.hypot(*tg) + 1e-6)
            nn = np.array([-tg[1], tg[0]])
            m = A.poly(np.array([p[i] + nn * w - tg * 2, p[i] + nn * w + tg * 2, p[i] - nn * w + tg * 2, p[i] - nn * w - tg * 2]))
            v = ((A.X - p[i][0]) * nn[0] + (A.Y - p[i][1]) * nn[1]) / w
            A.cover(m, SUN * .35 + GOLD * (np.clip(1 - np.abs(v + .35) * 1.4, 0, 1) ** 1.5 * 1.3)[..., None], .98)
        tips.append(p[52])
    n = np.array([x - pull, y])
    st = A.streaks([(*tips[0], *n, .8, .95), (*tips[1], *n, .8, .95)])
    A.add(heat((st * 2.2 + A.blur(st, 1.6) * 1.2) * glow, AMBER))
    m = np.ones_like(L.X) if gone <= 0 else sstep(gone * 1.2 - .12, gone * 1.2 + .05, sample('fine', L.X / 110, L.Y / 110, 8) * .7 + sample('cloud', L.X / 180, L.Y / 180, 4) * .3)
    L.cover(A.a * m, np.where(A.a[..., None] > .01, A.c / np.maximum(A.a[..., None], .01), 0))
    L.add(A.light * m[..., None])


LOOSE = .43


def draw(ts, px=2.0):
    """origin = the arrowhead on the drawn bow: everything around is pulled in along the shaft"""
    rng = random.Random(4)
    ln = [(rng.uniform(0, TAU), rng.uniform(60, 118), rng.uniform(0, .62), rng.uniform(.3, .5), rng.uniform(1.2, 2.6)) for _ in range(40)]
    lv = [(rng.uniform(0, TAU), rng.uniform(56, 104), rng.uniform(0, .55), rng.uniform(.4, .6), rng.uniform(10, 15), rng.uniform(0, 6)) for _ in range(12)]
    for t in ts:
        L = HD(270, 270, 130, 135, px)
        u = clamp(t / LOOSE)
        after = t - LOOSE
        if after < 0:
            great_bow(L, -8, 0, 208 * (.72 + .28 * out3(clamp(t / .2))), 48 * smooth(clamp(u * 1.15)), t, .5 + 1.0 * u, 1 - smooth(clamp(t / .16)))
        else:                                                                 # the string snaps home, the bow rings and comes apart
            great_bow(L, -8, 0, 208, -7 * math.exp(-after * 9) * math.cos(after * 70), t, 1.6 * math.exp(-after * 5) + .3, smooth(prog(after, .06, .30)))
            z = clamp(after / .28)
            hoop(L, 6 + 40 * out3(z), 0, 24 + 66 * out3(z), 12 * (1 - z) + 2, 2.0 * (1 - z) ** 1.4, t, AMBER, 3, .30, dark=INK)
            flare(L, 4, 0, 130, 2.4 * (1 - clamp(after / .14)) ** 2, AMBER, (0, math.pi / 2))
            yield L
            continue
        L.add((np.exp(-((L.X / 62) ** 2 + (L.Y / 46) ** 2) * 1.6) * (.08 + .24 * u))[..., None] * JADE)
        for i in range(4):                                                    # rings run down to the head, each tighter
            z = (u * 2.1 + i / 4) % 1
            hoop(L, 74 - 74 * z ** .8, 0, 50 * (1 - z) ** .8 + 5, 3 + 5 * (1 - z), 1.25 * math.sin(math.pi * z) * (.4 + .9 * u), t, WIND if i % 2 else AMBER, i + 1, .32, dark=INK)
        for a, r, bo, lf, sw in ln:
            v = (u - bo) / lf
            if not 0 < v < 1:
                continue
            q = np.linspace(0, min(1, v / .3), 24)
            uu = v - q * .29
            rr = r * (1 - uu) ** 1.5
            p = np.stack([np.cos(a + sw * uu) * rr * 1.1, np.sin(a + sw * uu) * rr * .72], 1)
            if np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > 2:
                ok, ku, d = L.path(p, 6)
                L.add(heat(np.where(ok, np.exp(-(d / (1.4 * (1 - ku) + .2)) ** 2) * (1 - ku) * sstep(0, .06, ku), 0) * math.sin(math.pi * v) * 1.7, WIND))
        for a, r, bo, lf, s, ph in lv:
            v = (u - bo) / lf
            if 0 < v < 1:
                rr = r * (1 - v) ** 1.3
                leaf(L, math.cos(a + 2.2 * v) * rr, math.sin(a + 2.2 * v) * rr * .75, s * (1 - .5 * v), ph + v * 7, math.cos(ph + v * 9), 1 + v, math.sin(math.pi * v))
        needle(L, (-52, 0), (12 + 8 * u, 0), 1.6 + 2.6 * u, SHAFT, AMBER, t, .5 + 1.2 * u, .3 + .7 * u)
        flare(L, 8, 0, 44 + 70 * u, .5 + 1.7 * u ** 2.5, AMBER, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    for i in idx:
        L = HD(420, 170, 318, 85, px)
        t, e = i * .05, .35 if i == n - 1 else 1.0
        tail = 90 + 170 * min(1, i / (n - 2))
        s = 40 - L.X
        u = np.clip(s / tail, 0, 1.2)
        v = L.Y / (3 + 17 * u ** .7)
        n1 = sample('ridge', s / 230 - t * 3, L.Y / 46 + .3, 5)
        b = (s > 0) * np.exp(-v ** 2 * 1.5) * np.clip(1 - u, 0, 1) ** .7
        L.cover(b, INK * 1.5 + DEEP * .5, .55 * e)
        L.add(heat(b * (n1 ** 1.6 * 1.9 + .12) * e, WIND))
        for j in range(2):
            k = np.linspace(0, 1, 60)
            ph = k * 8 - i * 1.3 + j * math.pi
            p = np.stack([4 - k * tail * .95, np.sin(ph) * (7 + 20 * k)], 1)
            silk(L, p, (1.0 + 4.0 * np.abs(np.cos(ph))) * np.sin(np.pi * np.clip(k * .92 + .06, 0, 1)) ** .6, t, CLOTH, j + 2, .12 + .5 * (e < 1), 1.3, 1.0)
        mach(L, 64, 0, .66, 230, 1.35 * e, t, WIND, 5, 8, INK)
        mach(L, 34, 0, .50, 150, 1.0 * e, t + .4, AMBER, 8, 5)
        for q in range(3):
            z = (i * .21 + q / 3) % 1
            hoop(L, 20 - 170 * z, 0, 20 + 34 * z, 6, 1.0 * (1 - z) * e, t, WIND, q + 1, .28, dark=INK)
        blade(L, (-tail * .8, 0), (56, 0), 4.5, 1.1 * e, t, AMBER, 4)
        if e == 1:
            needle(L, (-46, 0), (64, 0), 4.0, SHAFT, AMBER, t, 1.4)
            for q in (-1, 1):
                L.cover(L.poly(np.array([(-44, 0), (-26, 0), (-42, 8 * q), (-54, 9 * q)])), (IVORY * (.45 if q > 0 else .85)), .95)
            flare(L, 60, 0, 96, 2.1, AMBER, (0, math.pi / 2))
        r = random.Random(int(i))
        for _ in range(5):
            leaf(L, r.uniform(-tail, -20), r.uniform(-34, 34), r.uniform(9, 14), r.uniform(0, 6), r.uniform(-1, 1), 1.2, e)
        yield L


def wake(ts, px=2.0):
    """bow -> target: the corridor the shot cut through the air"""
    lv = Leaves(1, 1, (0, 1), (1, 2))
    rng = random.Random(6)
    drift = [(rng.uniform(16, SPAN - 16), rng.uniform(-16, 16), rng.uniform(10, 15), rng.uniform(0, 6), rng.uniform(-8, 8), rng.uniform(4, 9), rng.uniform(-40, 40)) for _ in range(20)]
    for t in ts:
        L = HD(SPAN + 40, 150, 10, 75, px)
        u = clamp(t / .5)
        x = L.X / SPAN
        ends = sstep(0, .10, x) * (1 - sstep(.93, 1.0, x))
        for sgn in (-1, 1):
            y = sgn * (5 + 30 * out3(u) * (.7 + .3 * np.sin(x * 11 - t * 5)))
            q = np.abs(L.Y - y) / (1.2 + 5 * (1 - u))
            n = sample('ridge', L.X / 210 - t * 1.5, sgn * .3 + L.Y / 90, 2)
            L.add(heat(np.exp(-q ** 1.3) * (.4 + 1.4 * n) * ends * 1.5 * (1 - u) ** 1.1, WIND))
        q = np.abs(L.Y) / (2.8 * (1 - u) ** 2 + .3)
        L.add(heat(np.exp(-q ** 1.3) * ends * 3.4 * (1 - u) ** 2, AMBER))
        for i in range(5):
            z = clamp((t - .02 * i) / .42)
            if 0 < z < 1:
                hoop(L, 40 + 58 * i, 0, 9 + 42 * out3(z), 7 * (1 - z) + 1.5, 1.5 * (1 - z) ** 1.5, t, WIND, i + 1, .30, dark=INK)
        for a, b, s, ph, w_, tw, vy in drift:
            leaf(L, a + 14 * t, b * (1 + 2 * u) + vy * t + 40 * t * t, s, ph + w_ * t, math.cos(tw * t + ph), 1.2, sstep(0, .12, t) * (1 - prog(t, .3, .5)))
        yield L


def pierce(ts, px=2.0):
    """origin = the target's body"""
    w, h, ox, oy = 420, 270, 140, 135
    sp = Spray(170, 11, (140, 640), (.18, .52), a=(-.95, .95), born=(0, .05), grav=140, flat=1)
    gs = Spray(80, 12, (260, 820), (.14, .36), a=(-.30, .30), grav=40, flat=1)
    lv = Leaves(26, 5, (260, 950), (11, 18), a=(-1.5, 1.5), life=(.45, .85))

    def feed(f, t):
        if t < .09:
            f.splat(np.exp(-(((f.X - 10) / 24) ** 2 + (f.Y / 22) ** 2)) * .6, .20, .5, 520, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=0, cool=5, fade=2.0, churn=1500, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .30, .66))
        L.add((np.exp(-(((L.X - 20) / 110) ** 2 + (L.Y / 72) ** 2) * 1.6) * .5 * hit)[..., None] * JADE)
        smoke(L, fl, INK * 1.4, DEEP * 1.5, .60 * end, .9 + 1.6 * hit)
        g = out3(clamp(t / .12))                                              # a lance of light out of the back
        fade = 1 - smooth(prog(t, .08, .46))
        mach(L, 40 + 200 * g, 0, .85, 240, 1.7 * fade, t, WIND, 5, 13, INK * 1.4)
        for i in range(4):
            z = clamp((t - .028 * i) / .38)
            if 0 < z < 1:
                hoop(L, 10 + 52 * i * out3(z), 0, (22 + 62 * out3(z)) * (1 - .11 * i), 11 * (1 - z) + 2, 2.1 * (1 - z) ** 1.5, t, WIND if i % 2 == 0 else AMBER, i + 3, .34, dark=INK)
        c = 1 - prog(t, 0, .30)
        if c > 0:
            blade(L, (-130, 0), (60 + 210 * g, 0), 13 * c ** 1.3 + .5, 1.6 * c, t, AMBER, 3, INK)
            rays(L, 0, 0, 120, 1.4 * c ** 1.8, t, AMBER, 8, .9)
            flare(L, 0, 0, 180, 2.8 * c ** 2.6, AMBER, (0, math.pi / 2))
        lv.draw(L, t, 8, 0)
        sparks(L, sp.at(t), WIND)
        sparks(L, gs.at(t), AMBER)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'fei-s2-draw': dict(fn=draw, ts=S(0, 22 * F), ms=1000 / 30),
    'fei-s2-shot': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'fei-s2-wake': dict(fn=wake, ts=S(0, 15 * F), ms=1000 / 30, span=True),
    'fei-s2-pierce': dict(fn=pierce, ts=S(0, 20 * F), ms=1000 / 30),
}
