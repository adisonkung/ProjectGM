"""Lysa's Ultimate, Second Prayer — a rose window of light opens under the fallen ally, wings close around them and unfold as they rise."""
import math
import random

import numpy as np

import kit
from extra import feather, wing
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)

INK, DEEP, JADE, MINT, PALE, GOLD, SUN = hexc('032a24'), hexc('0a7f69'), hexc('25dfb0'), hexc('b4ffe6'), hexc('fbfff4'), hexc('ffdf8e'), hexc('f2ab3a')
LIFE = [(0, DEEP * 0), (.12, DEEP * .5), (.4, JADE * .55), (.8, JADE * 1.0 + MINT * .35), (1.4, MINT * 2.2 + GOLD * .4), (2.6, PALE * 5), (4, PALE * 8)]
HOLY = [(0, SUN * 0), (.15, SUN * .4), (.5, SUN * .9 + GOLD * .2), (1.0, GOLD * 2.0), (2.2, PALE * 5), (4, PALE * 9)]
F = 1 / 30
RISE = .55                                                                   # the ally comes back


class HD(kit.HD):
    burn = (.12, .14, .10)


def rose(L, x, y, r, u, e, t, flat=.36, seed=2):
    """a rose window lying on the floor: tracery drawn by light, panes glowing faintly inside"""
    dx, dy = L.X - x, (L.Y - y) / flat
    rho, th = np.hypot(dx, dy) / r, np.arctan2(dy, dx) / TAU
    spin = t * .035
    grow = sstep(0, .10, u * 1.12 - rho)
    line = lambda d, w: np.exp(-(d / w) ** 2)
    i = line(rho - .98, .016) + .7 * line(rho - .90, .009) + .8 * line(rho - .40, .012) + .8 * line(rho - .13, .02)
    n = 12
    c = np.mod((th + spin) * n, 1) - .5                                       # pointed petals between the inner and the outer ring
    q = np.clip((rho - .40) / .50, 0, 1)
    wd = .46 * np.maximum(np.sin(np.pi * np.clip(q, 0, 1) ** .8), 0) ** .7
    ins = (rho > .40) & (rho < .90)
    i = i + ins * line(np.abs(c) - wd, .035 / (.4 + rho)) * .9
    c2 = np.mod((th - spin) * 6, 1) - .5
    q2 = np.clip((rho - .13) / .27, 0, 1)
    in2 = (rho > .13) & (rho < .40)
    i = i + in2 * line(np.abs(c2) - .42 * np.maximum(np.sin(np.pi * q2), 0) ** .8, .05) * .9
    c3 = np.mod((th + spin) * 24, 1) - .5
    i = i + line(np.hypot(c3 * rho * TAU / 24, rho - .94), .014) * 1.4
    pane = ins * (np.abs(c) < wd) * (.35 + .9 * sample('cloud', th * 3 + spin, rho * .5, seed)) + in2 * (np.abs(c2) < .42 * np.maximum(np.sin(np.pi * q2), 0) ** .8) * .7
    L.cover((ins | in2 | (rho < .13)) * grow * (rho < .98), INK * .9 + DEEP * .5 * pane[..., None], .42 * min(1, e))
    L.add(heat(pane * grow * .42 * e, LIFE))
    L.add(heat(i * grow * 1.5 * e, HOLY))


def plume(front, glow):
    def f(n, X, Y, s):
        sky = np.clip(n[..., 2] * .6 + .55, 0, 1)
        v = sample('ridge', X / 90, Y / 120, 4)
        lit = np.clip(n[..., 2], 0, 1)[..., None]
        c = JADE * .30 + (MINT * .80 + GOLD * .14) * sky[..., None] + PALE * .9 * lit ** 2
        return (c * front).astype(np.float32), heat((.10 + .45 * v ** 2 + lit[..., 0] ** 4 * .7) * glow, LIFE) + heat(s * 1.0 * glow, HOLY)
    return f


def revive(ts, px=2.0):
    """origin = the ally's feet; yields (behind the ally, in front)"""
    w, h, ox, oy = 360, 330, 180, 272
    rng = random.Random(7)
    motes = [(rng.uniform(-105, 105), rng.uniform(-26, 26), rng.uniform(60, 190), rng.uniform(0, 1.0), rng.uniform(.4, .8), rng.uniform(.3, .9), rng.uniform(0, 6)) for _ in range(130)]
    sheds = [(rng.uniform(-110, 110), rng.uniform(-150, -40), rng.uniform(14, 24), rng.uniform(0, 6), rng.uniform(-2, 2), rng.uniform(1.5, 4), rng.uniform(0, .12), rng.uniform(14, 34)) for _ in range(16)]
    sp = Spray(130, 5, (90, 420), (.3, .8), a=(math.pi, TAU), born=(0, .06), grav=90)
    thr = [(i * TAU / 9, rng.uniform(.8, 1.1)) for i in range(9)]
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        q = t - RISE
        end = 1 - smooth(prog(t, 1.02, 1.36))
        u = clamp(t / .40)
        pop = math.exp(-abs(q) * 9) if q > 0 else 0
        B.add((np.exp(-((L.X / 120) ** 2 + (L.Y / 44) ** 2) * 1.4) * (.16 + .5 * pop) * u * end)[..., None] * JADE)
        rose(B, 0, 0, 128, smooth(u), (.75 + 1.3 * pop + .15 * math.sin(t * 9)) * end, t)
        # the shaft of light
        col = smooth(clamp(t / .5)) * (1 - prog(q, .10, .55))
        wid = 13 + 9 * smooth(clamp(t / .5)) + 34 * out3(clamp(q / .12)) * (q > 0)
        v = np.abs(L.X) / wid
        n = sample('ridge', L.X / 60, L.Y / 260 + t * 1.4, 4)
        up = sstep(4, -10, L.Y) * np.clip(1 + L.Y / 262, 0, 1) ** .6
        B.add(heat((np.exp(-v ** 2 * 1.5) * (.35 + 1.5 * n ** 1.5) + np.exp(-(v * 4) ** 2) * 1.1) * up * col * (.8 + .7 * pop), LIFE))
        if q > -.30:                                                          # wings: folded as a cocoon, thrown open on the return
            o = out3(clamp((q + .02) / .20)) if q > -.02 else 0
            beat = .10 * math.sin(clamp((q - .2) / .5) * TAU)
            al = smooth(prog(q, -.30, -.10)) * (1 - smooth(prog(q, .42, .74)))
            g = .5 + 1.4 * pop + .3 * (1 - o)
            for s in (-1, 1):
                wing(B if o > .15 else L, 0, -46 - 12 * o, s, clamp(o - max(0, beat)), lambda row: plume(.75 + .2 * row, g * (1 + .3 * row)), al * (1 if o > .15 else .85), 1.32 if o > .15 else .95, 3 * beat, 1.75)
        if t < RISE:
            for a0, k in thr:                                                 # threads of life wind up off the window
                p_ = clamp(t / .52 * k)
                z = np.linspace(max(0, p_ - .55), p_, 40)
                a = a0 + z * 4.4
                r = 112 * (1 - z) ** .8 + 11
                p = np.stack([np.cos(a) * r, np.sin(a) * r * .36 - z ** 1.4 * 96], 1)
                if np.ptp(p[:, 0]) + np.ptp(p[:, 1]) < 2:
                    continue
                for C, front in ((B, False), (L, True)):
                    ok, uu, d = C.path(p, 6)
                    side = np.interp(uu, np.linspace(0, 1, 40), np.sin(a)) > 0
                    C.add(heat(np.where(ok & (side == front), np.exp(-(d / (1.5 * uu + .2)) ** 2) * uu ** 1.5, 0) * 1.9, LIFE if int(a0 * 10) % 2 else HOLY))
        if q > 0:
            c = 1 - prog(q, 0, .22)
            rays(L, 0, -46, 140, 1.1 * c ** 1.8, t, HOLY, 6, 1)
            flare(L, 0, -46, 190, 2.2 * c ** 2.4, HOLY, (0, math.pi / 2))
            for i in range(2):
                z = clamp((q - .06 * i) / .5)
                if 0 < z < 1:
                    shock(B, 0, 0, 24 + (140 - 24 * i) * out3(z), 20 * (1 - z) + 3, (1.7 - .5 * i) * (1 - z) ** 1.5, t, LIFE if i else HOLY, flat=.36, seed=3 + i)
            sparks(L, sp.at(q, 0, -44), HOLY)
            for x, y, s, ph, w_, tw, bo, vy in sheds:                         # feathers let go
                k = q - bo - .10
                if k > 0:
                    feather(L, x + 12 * math.sin(k * 3 + ph), y + vy * k + 40 * k * k, s, ph + w_ * k, plume(.9, .8), smooth(clamp(k / .1)) * (1 - prog(k, .30, .60)), math.cos(tw * k + ph))
        it = []
        for x, y, v, bo, lf, sz, ph in motes:
            k = (t - bo) / lf
            if 0 < k < 1:
                yy = y - v * (t - bo)
                xx = x * (1 - .35 * k) + 6 * math.sin(t * 4 + ph)
                it.append((xx, yy + 5, xx, yy, sz, math.sin(math.pi * k)))
        sparks(L, it, LIFE, 2.2)
        yield B, L


def prayer(ts, px=2.0):
    """origin = Lysa's feet: her own, smaller window while she prays"""
    rng = random.Random(3)
    motes = [(rng.uniform(-70, 70), rng.uniform(-18, 18), rng.uniform(60, 150), rng.uniform(0, .8), rng.uniform(.35, .6), rng.uniform(.25, .7)) for _ in range(60)]
    for t in ts:
        L = HD(230, 210, 115, 172, px)
        u, end = clamp(t / .4), 1 - smooth(prog(t, .86, 1.13))
        pk = math.exp(-abs(t - .60) * 8)
        L.add((np.exp(-((L.X / 74) ** 2 + (L.Y / 28) ** 2) * 1.4) * (.14 + .4 * pk) * u * end)[..., None] * JADE)
        rose(L, 0, 0, 82, smooth(u), (.7 + 1.0 * pk) * end, t, seed=4)
        v = np.abs(L.X) / (9 + 16 * pk)
        n = sample('ridge', L.X / 50, L.Y / 200 + t * 1.4, 4)
        L.add(heat((np.exp(-v ** 2 * 1.5) * (.3 + 1.3 * n ** 1.5)) * sstep(4, -10, L.Y) * np.clip(1 + L.Y / 165, 0, 1) ** .7 * smooth(clamp(t / .5)) * end * (.45 + .9 * pk), LIFE))
        sparks(L, [(x, y - v_ * (t - b) + 5, x, y - v_ * (t - b), s, math.sin(math.pi * clamp((t - b) / lf)) * end) for x, y, v_, b, lf, s in motes if 0 < t - b < lf], LIFE, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lysa-ult-prayer': dict(fn=prayer, ts=S(0, 34 * F), ms=1000 / 30),
    'lysa-ult-revive': dict(fn=revive, ts=S(0, 41 * F), ms=1000 / 30, split=True),
}
