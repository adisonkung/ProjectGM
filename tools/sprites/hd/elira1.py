"""Elira S1 — the lantern of the hearth. The gem of her staff catches like a wick; over the ally a gold lantern swings in,
its doors open and the light of home pours down, with a ring of small flames at the feet. The lantern comes from Blender (b_hearth.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import candle

RUST, AMBER, GOLD, CREAM, PALE = hexc('4a2404'), hexc('eda02a'), hexc('ffc95a'), hexc('fff0c4'), hexc('fffaf0')
SKYB = hexc('8fd4ff')
DAWN = [(0, RUST * 0), (.12, AMBER * .55), (.4, AMBER * .95 + GOLD * .1), (.8, GOLD * 1.5), (1.4, CREAM * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
TOP, SIZE = -167, 1.2                                                            # the hook the lantern hangs from, over the feet


class HD(kit.HD):
    burn = (.10, .10, .10)


BOX = (150, 200, 75, 172)


def pose(t):
    """swing of the lantern, how far its doors stand open, its fire, how much of it is there: shared with the Blender scene"""
    sw = .30 * math.exp(-t * 2.6) * math.cos(t * 9.5)
    op = out3(clamp((t - .05) / .16)) * (1 - .55 * smooth(prog(t, .78, .98)))
    e = (.55 + .85 * op + 1.3 * math.exp(-((t - .12) / .05) ** 2) + .10 * math.sin(t * 31)) * (1 - prog(t, .84, 1.12))
    return sw, op, e, smooth(clamp((t + .03) / .07)) * (1 - smooth(prog(t, .92, 1.14)))


def fire(t):
    """where its flame hangs"""
    sw = pose(max(t, 0))[0]
    return -math.sin(sw) * 47 * SIZE, TOP + math.cos(sw) * 47 * SIZE


def coil(t, k, n=60):
    """a ribbon of light winding down round the ally: points + depth"""
    u = np.linspace(0, 1, n)
    a = k * math.pi + u * TAU * 1.15 - t * 5.2
    r = 12 + 22 * u ** .7
    return np.stack([np.cos(a) * r, -104 + u * 100 + np.sin(a) * r * .32], 1), np.sin(a)


def bless(ts, px=2.0):
    """origin = the feet of the ally; the heal lands at t = 0"""
    r = random.Random(5)
    mot = [(r.uniform(-30, 30), r.uniform(-100, 0), r.uniform(18, 60), r.uniform(0, .8), r.uniform(.3, .55), r.uniform(.6, 1.5), r.uniform(0, TAU)) for _ in range(44)]
    fl = [(TAU * i / 11 + r.uniform(-.1, .1), r.uniform(13, 20), .10 + .035 * (i % 5)) for i in range(11)]
    sp = Spray(40, 4, (40, 170), (.2, .5), born=(.02, .10), grav=120, spread=(8, 4))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        _, op, e, a = pose(max(t, 0))
        fall = clamp((t - .06) / .13)                                         # how far the light has poured
        # the light coming down
        for C, g in ((B, 1.0), (L, .42)):
            v = clamp(1) * (C.Y - (TOP + 62)) / (-TOP - 62)
            hw = 9 + 25 * np.clip(v, 0, 1) ** .8
            q = np.abs(C.X) / hw
            n = sample('ridge', C.X / hw * .22 + .3, v * .45 - t * 1.5, 3)
            m = np.exp(-(q * 1.15) ** 3) * sstep(0, .06, v) * sstep(fall * 1.1 + .02, fall * 1.1 - .12, v) * (1 - .35 * np.clip(v, 0, 1))
            C.add(heat(m * (.05 + 1.25 * n ** 2.4) * min(e, 1.5) * g, DAWN))
        g = np.exp(-((B.X / 40) ** 2 + (B.Y / 15) ** 2))
        B.add((g * .34 * e * fall)[..., None] * GOLD)
        z = clamp((t - .16) / .36)
        if z > 0:
            shock(B, 0, 0, 12 + 38 * out3(z), 9 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, DAWN, .36, 3)
        rr = np.hypot(B.X, B.Y / .36)                                          # the ring the flames stand on
        B.add(heat(np.exp(-((rr - 44) / 1.3) ** 2) * .8 * e * fall * (.4 + .9 * sample('ridge', np.arctan2(B.Y, B.X) / TAU * 2, rr / 200, 4)), DAWN))
        for k in range(2):                                                   # two threads of light winding down
            p, dep = coil(t, k)
            uu = np.linspace(0, 1, 60)
            w = np.sin(np.clip(uu * 1.04, 0, 1) * math.pi) ** .6 * (uu < fall * 1.1) * (1 - smooth(prog(t, .70, .98)))
            for C, sel in ((B, dep <= .1), (L, dep > -.1)):
                ok, u, d = C.path(p, 7)
                ww = np.interp(u, uu, np.where(sel, w, 0)) * ok
                C.add(heat(ww * (np.exp(-(d / .9) ** 2) * 1.5 + np.exp(-(d / 3.2) ** 2) * .30) * (.5 + .9 * sample('ridge', u * 1.5 - t * 1.5, d / 60, 6)), DAWN))
        for a_, h, b in sorted(fl, key=lambda q: math.sin(q[0])):
            k = out3(clamp((t - b - .08) / .10)) * (1 - smooth(prog(t, .78 + b * .6, 1.02 + b * .6)))
            C = L if math.sin(a_) > 0 else B
            candle(C, math.cos(a_) * 44, math.sin(a_) * 44 * .36 + 1, h * (.4 + .6 * k), 1.15 * k, t, DAWN, a_ * 7, RUST)
        fx, fy = fire(t)
        L.add(heat(np.exp(-(((L.X - fx) / 26) ** 2 + ((L.Y - fy) / 26) ** 2)) * .34 * e * a, DAWN))
        blend.lay(L, 'elira-lantern', t, a, .92, deep=.12)
        flare(L, fx, fy, 30 + 34 * op, .42 * e * a, DAWN, (0, math.pi / 2))
        rays(L, fx, fy, 50, .34 * e * a * op, t, DAWN, 5, inner=.55)
        for x, y, v, b, lf, s, ph in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x - 3 * math.sin(ph + q * 5)) ** 2 + (L.Y - y + v * q) ** 2) / (.95 * s) ** 2)) * 1.7 * math.sin(math.pi * q), DAWN))
        sparks(L, sp.at(t, fx, fy), DAWN, 1.8)
        yield B, L


def wick(ts, px=2.0):
    """origin = the gem of her staff: it takes fire and a thread of light runs up"""
    sp = Spray(30, 7, (20, 110), (.2, .45), born=(.10, .26), grav=-60, spread=(4, 4))
    for t in ts:
        L = HD(120, 120, 60, 74, px)
        u = out3(clamp(t / .16))
        e = u * (1 + 1.2 * math.exp(-((t - .33) / .05) ** 2)) * (1 - smooth(prog(t, .38, .56)))
        for k in range(7):                                                  # sparks drawn into the gem
            q = clamp((t - .02 * k) / .20)
            if 0 < q < 1:
                a = TAU * k / 7 + 2.4 * q
                r = 40 * (1 - q) ** 1.3
                L.add(heat(np.exp(-(((L.X - math.cos(a) * r) ** 2 + (L.Y - math.sin(a) * r * .8) ** 2) / 3.0)) * 2.0 * math.sin(math.pi * q), DAWN))
        candle(L, 0, 6, 34 * (.4 + .6 * u), 1.3 * e, t, DAWN, 2)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / 7) ** 2) * 1.3 * e, DAWN))
        flare(L, 0, 0, 40, 1.1 * e, DAWN, (0, math.pi / 2))
        rr = np.hypot(L.X, L.Y)
        z = clamp((t - .30) / .22)
        L.add(heat(np.exp(-((rr - 8 - 30 * out3(z)) / 1.6) ** 2) * 1.1 * (1 - z) * (z > 0), DAWN))
        sparks(L, sp.at(t), DAWN, 1.8)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'elira-s1-wick': dict(fn=wick, ts=S(0, 17 * F), ms=1000 / 30),
    'elira-s1-lantern': dict(fn=bless, ts=S(0, 35 * F), ms=1000 / 30, split=True),
}
