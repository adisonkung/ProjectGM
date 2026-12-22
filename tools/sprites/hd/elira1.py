"""Elira S1 — the lantern of the hearth. The gem of her staff catches like a wick; over the ally a gold lantern swings in,
its doors open and the light of home pours down, with a ring of small flames at the feet. Draft: the lantern is drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, bevel, clamp, flare, heat, hexc, metal, out3, prog, rays, relit, sample, shape, shock, smooth, sparks, sstep
from sketch import candle

RUST, AMBER, GOLD, CREAM, PALE = hexc('4a2404'), hexc('eda02a'), hexc('ffc95a'), hexc('fff0c4'), hexc('fffaf0')
SKYB = hexc('8fd4ff')
DAWN = [(0, RUST * 0), (.12, AMBER * .55), (.4, AMBER * .95 + GOLD * .1), (.8, GOLD * 1.5), (1.4, CREAM * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
TOP = -160                                                                  # the hook the lantern hangs from, over the feet
ROPE = 6


class HD(kit.HD):
    burn = (.10, .10, .10)


W, H = 220, 340
SC = .215                                                                   # sprite px -> atlas px


def frame():
    """the lantern without its doors: ring, ogee roof, posts, foot. origin of the sprite = its middle"""
    c = W / 2
    ell = lambda x, y, rx, ry, n=40: [(x + math.cos(a) * rx, y + math.sin(a) * ry) for a in np.linspace(0, TAU, n, endpoint=False)]
    roof = [(c - 6, 52), (c - 12, 66), (c - 20, 76), (c - 34, 88), (c - 66, 106), (c - 88, 116), (c - 94, 128), (c + 94, 128), (c + 88, 116), (c + 66, 106), (c + 34, 88), (c + 20, 76), (c + 12, 66), (c + 6, 52)]
    rim = [(c - 80, 128), (c - 76, 142), (c + 76, 142), (c + 80, 128)]
    foot = [(c - 76, 268), (c - 90, 280), (c - 90, 292), (c - 52, 300), (c - 30, 310), (c - 10, 316), (c - 5, 334), (c + 5, 334), (c + 10, 316), (c + 30, 310), (c + 52, 300), (c + 90, 292), (c + 90, 280), (c + 76, 268)]
    posts = [[(c + s * 74, 140), (c + s * 62, 140), (c + s * 62, 270), (c + s * 74, 270)] for s in (-1, 1)]
    a = shape((W, H), [ell(c, 28, 24, 24), roof, rim, foot, *posts], [ell(c, 28, 15, 15)])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    rib = 2.0 * np.cos((x - c) / 11) * (y > 60) * (y < 128) + 1.6 * np.cos(y / 2.6) * (y > 268) * (y < 300)
    return bevel(a, 11, 1.1, rib), a


def door():
    """one shutter: a thin frame with a sun cut into it; hinge at the left edge"""
    w, h = 64, 130
    ell = lambda x, y, r, n=30: [(x + math.cos(a) * r, y + math.sin(a) * r) for a in np.linspace(0, TAU, n, endpoint=False)]
    a = shape((w, h), [[(1, 1), (w - 1, 1), (w - 1, h - 1), (1, h - 1)]], [[(9, 9), (w - 9, 9), (w - 9, 40), (9, 40)], [(9, 92), (w - 9, 92), (w - 9, h - 9), (9, h - 9)], ell(w / 2, 66, 17)])
    a = np.maximum(a, shape((w, h), [ell(w / 2, 66, 6), [(w / 2 - 2, 44), (w / 2 + 2, 44), (w / 2 + 2, 90), (w / 2 - 2, 90)], [(10, 64), (w - 10, 64), (w - 10, 68), (10, 68)]]))
    return bevel(a, 6, 1.0), a


LAMP, DOOR = frame(), door()
BRASS = hexc('d79a3a') * .95


def lamp(L, t, e, open_, alpha):
    """hangs from (0, TOP) and swings"""
    sw = .30 * math.exp(-t * 2.6) * math.cos(t * 9.5)
    s, c = math.sin(sw), math.cos(sw)
    at = lambda x, y: (x * c - y * s, TOP + ROPE + x * s + y * c)              # sprite px from the top middle, in atlas px
    fx, fy = at(0, 205 * SC)
    # the fire inside, seen through the open front
    q = L.poly([at(-68 * SC, 140 * SC), at(68 * SC, 140 * SC), at(68 * SC, 270 * SC), at(-68 * SC, 270 * SC)])
    L.cover(q, RUST * .55 + AMBER * .22, .92 * alpha)
    d2 = ((L.X - fx) / 9.5) ** 2 + ((L.Y - fy) / 11) ** 2
    L.add(heat(q * (np.exp(-d2) * .75 + .16) * e * alpha, DAWN))
    candle(L, *at(0, 262 * SC), 26, 1.15 * min(e, 1.3) * alpha, t, DAWN, 3, RUST)
    sh = metal(BRASS, CREAM * .5, (fx, fy), .85, 1.0, rim=GOLD * .15, wear=.30, reach=34)
    dn, da = DOOR
    for k in (-1, 1):                                                       # doors: hinged on the posts, swinging toward us and out
        th = open_ * 2.35
        w = math.cos(th)
        hx = k * 70 * SC
        cx = hx - k * 32 * SC * w * (1 + .10 * math.sin(th))
        x, y = at(cx, 205 * SC)
        if abs(w) > .06:
            relit(L, dn, da, x, y, SC, sw, sh, alpha, flip=k > 0, sx=w * (1 + .10 * math.sin(th)))
    x, y = at(0, H / 2 * SC)
    relit(L, LAMP[0], LAMP[1], x, y, SC, sw, sh, alpha)
    return fx, fy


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
        B, L = HD(150, 200, 75, 172, px), HD(150, 200, 75, 172, px)
        a = smooth(clamp((t + .03) / .07)) * (1 - smooth(prog(t, .92, 1.14)))
        op = out3(clamp((t - .05) / .16)) * (1 - .55 * smooth(prog(t, .78, .98)))
        e = (.55 + .85 * op + 1.3 * math.exp(-((t - .12) / .05) ** 2) + .10 * math.sin(t * 31)) * (1 - prog(t, .84, 1.12))
        fall = clamp((t - .06) / .13)                                         # how far the light has poured
        # the light coming down
        for C, g in ((B, 1.0), (L, .42)):
            v = clamp(1) * (C.Y - (TOP + 44)) / (-TOP - 44)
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
        fx, fy = lamp(L, max(t, 0), e, op, a)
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
