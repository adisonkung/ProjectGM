"""Elira Ultimate Hearthlight Sanctuary — a chapel of light: ribs of gold grow out of the grass round everybody and close over them, a star
takes fire where they meet, and its light runs down through panes of stained glass, blue as morning at the top and clear where people stand.
When it is over the star lifts off and the gold and the glass go up after it. The gold, the glass and the star are ray-traced in b_chapel.py."""
import math
import random

import numpy as np

import kit
from blend import burnt, lay as render, shine
from elira1 import AMBER, CREAM, DAWN, GOLD, PALE, RUST, SKYB
from kit import TAU, Spray, arc, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import candle

F = 1 / 30
FLAT = .40
R, H = 206, 196                                                              # half the width on the ground, height of the crown
LOOP = 2.6                                                                   # twice in what the opening leaves of six seconds
BOX = (520, 412, 260, 304)
AZURE, ROSEG = hexc('2f86e8'), hexc('ff9ab0')
MORN = [(0, AZURE * 0), (.12, AZURE * .45), (.4, AZURE * .8 + SKYB * .2), (.8, SKYB * 1.5), (1.4, SKYB * 1.4 + PALE * 1.4), (2.6, PALE * 5), (4, PALE * 9)]
BRASS = hexc('c98a2c')
N = 10


class HD(kit.HD):
    burn = (.10, .10, .10)


def prof(h):
    """half the width at height h 0..1: a dome that stands a little upright before it closes"""
    return np.interp(h, [0, .12, .26, .40, .54, .67, .79, .89, .96, 1.0], [1, 1.005, .985, .935, .845, .72, .56, .385, .22, .06])


def rib(a, top=1.0, n=60):
    h = np.linspace(0, 1, n) * top
    r = R * prof(h)
    return np.stack([math.cos(a) * r, math.sin(a) * r * FLAT - h * H], 1), h


def high(L, name):
    """how high above the ground each pixel of a render is, 0..1 at the crown"""
    T = kit.HD(L.w, L.h, L.ox, L.oy, L.px)
    render(T, name, 0)
    return T.blur(T.c[..., 0], 1.2) / np.maximum(T.blur(T.a, 1.2), 1e-3), np.clip(T.a, 0, 1)       # blurred, so thin edges read like their middle


def wear(L, h):
    """the order in which it goes up in sparks: from the crown down"""
    return clip01(.12 + .80 * (1.08 - h) + .5 * (sample('fine', L.X / 160, L.Y / 160, 5) - .5))


def clip01(x):
    return np.clip(x, 0, 1)


def gold(L, side, e, top=1.0, alpha=1.0, gone=0.0):
    """ribs, tracery and lantern; top: how far they have grown"""
    h, a = high(L, 'elira-goldmap-' + side)
    m = np.ones_like(h)
    if side == 'near':                                                        # hardly there where people stand behind them
        m = 1 - .45 * sstep(.10, .16, h) * (1 - sstep(.45, .60, h))
    edge = 0
    if top < 1:
        z = top * 1.24
        m = m * sstep(z + .012, z - .012, h)
        edge = a * np.exp(-((h - z) / .022) ** 2)
    if gone > 0:
        burnt(L, 'elira-gold-' + side, 0, wear(L, h), gone, DAWN, alpha, e, mask=m, rim=1.2)
    else:
        render(L, 'elira-gold-' + side, 0, alpha, e, mask=m)
    if top < 1:
        L.add(heat(edge * 2.6, DAWN))


def panes(L, side, e, t, down=1.0, gone=0.0):
    """stained glass; down: how far the light has run down from the crown to fill it"""
    h, a = high(L, 'elira-glassmap-' + side)
    m = np.ones_like(h)
    if down < 1:
        z = 1.05 - .85 * down
        m = sstep(z - .02, z + .02, h)
        L.add(heat(a * np.exp(-((h - z) / .015) ** 2) * (.15 + .85 * sstep(.42, .66, h)) * (1 - down) ** .5 * 1.8, MORN))
    name = 'elira-glass-' + side
    if gone > 0:
        burnt(L, name, 0, wear(L, h), gone, MORN, 1, e, mask=m, rim=1.0)
        return
    render(L, name, 0, 1, e, mask=m)
    walk = .5 + .5 * np.sin(TAU * (t / LOOP) + L.X / 46 + h * 5)              # the light walks round in it
    n = sample('cloud', L.X / 90, L.Y / 90, 7)
    shine(L, name, 0, 1.0, m * walk ** 6 * (.25 + .9 * n) * .55)
    q = np.abs(L.X) / (R * prof(np.clip(-L.Y / H, 0, 1)))
    L.add(heat(a * m * q ** 12 * .30 * e, MORN))


def fall(L, t, e):
    """the light it lets fall on those inside"""
    h = np.clip(-L.Y / H, 0, 1)
    q = np.abs(L.X) / (R * prof(h))
    n = sample('cloud', L.X / 150, L.Y / 400, 3)
    L.add(heat(np.clip((1 - q) * 8, 0, 1) * sstep(0, 70, -L.Y) * (1 - sstep(.30, .62, h)) * (.08 + .16 * n) * np.clip(1.2 - q, 0, 1) * e, DAWN))


def halo(B, L, t, e, alpha=1.0, r=1.11):
    """two ribbons of light that keep walking round the place, one of gold and one of morning"""
    for C, front in ((B, False), (L, True)):
        side = np.clip(C.Y + 1.5, 0, 1) if front else np.clip(.5 - C.Y, 0, 1)
        for i, (st, body) in enumerate(((DAWN, (AMBER * .30, GOLD * .9)), (MORN, (AZURE * .55, SKYB * .8)))):
            arc(C, 0, 0, R * r, TAU * t / LOOP + math.pi * i, 2.9, 34, 2.6 * e * alpha, 0, st, body, 3 + i, FLAT, 1, 1.0, 3.2, .85 * alpha, side=side)


def floor(L, r, t, e, alpha, glass=1.0):
    """the light on the ground: a sun with the bars of the lantern in it"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    m = np.clip((r - rho) / 6, 0, 1) * alpha
    bars = np.exp(-(np.abs(np.mod(th * N / TAU, 1) - .5) - .0) ** 2 / .0016) * sstep(.12, .5, rho / R)
    ring = sum(np.exp(-((rho - R * k) / w) ** 2) * g for k, w, g in ((.34, 1.6, .9), (.62, 1.3, .6), (.655, .9, .5)))
    petal = np.abs(np.sin(th * N / 2)) * 36 + 70
    rose = np.exp(-((rho - petal) / 1.8) ** 2) * .8
    n = sample('cloud', X / 200, Y / 200, 4)
    L.cover(m * (.10 + .20 * np.exp(-(rho / (R * .55)) ** 2) + .10 * n), CREAM * .74 + GOLD * .30)
    L.add(heat((np.exp(-(rho / (R * .75)) ** 2) * .17 + (ring + rose) * .55 + bars * .13) * m * e, DAWN))
    k = np.floor(th * N / TAU)                                                # the colours of the windows lie on the grass
    x, y = (np.mod(th * N / TAU, 1) - .5) * rho * TAU / N, rho - R * .80
    win = np.exp(-(np.hypot(x / 21, y / 21)) ** 6)
    leaf = .5 + .5 * np.cos(np.arctan2(y, x) * 8 + k)
    soft = m * win * glass * (.75 + .25 * np.sin(TAU * t / LOOP + k * 1.9))
    L.add((soft * (.10 + .26 * leaf))[..., None] * np.where((np.mod(k, 2) == 0)[..., None], AZURE * .8 + SKYB * .3, ROSEG * .8 + AZURE * .2) * .8)


_r = random.Random(4)
MOTE = [(_r.uniform(-1, 1), _r.uniform(-.85, .85), _r.random(), _r.randint(1, 2), _r.uniform(.8, 1.9), _r.uniform(0, TAU), _r.uniform(4, 13)) for _ in range(90)]


def motes(B, L, t, e, up=0.0):
    """warm snow going up; every one rises a whole number of times in the loop"""
    for x, y, ph, n, s, q, sw in MOTE:
        z = (ph + n * t / LOOP) % 1
        C = L if y > 0 else B
        X, Y = x * R * .86 * (1 - .5 * z) + sw * math.sin(TAU * z * 1.0 + q), y * R * FLAT * .9 - 178 * z - up
        C.add(heat(np.exp(-(((C.X - X) ** 2 + (C.Y - Y) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .7 * e, DAWN))


def star(L, y, t, alpha=1.0, fire=1.0):
    """the star that burns over the crown, turning on its long point"""
    if fire <= 0:
        return
    Y = y - 50
    L.add((np.exp(-((L.X / 104) ** 2 + ((L.Y - Y) / 84) ** 2)) * .26 * fire)[..., None] * GOLD)
    rays(L, 0, Y, 104, .55 * fire, 0, DAWN, 4, inner=.30)
    render(L, 'elira-star', (t / LOOP) % 1, alpha, 1 + .5 * fire, 0, Y, scale=.74 * min(1, fire) ** .5)
    L.add(heat(np.exp(-((L.X / 8) ** 2 + ((L.Y - Y) / 9) ** 2)) * (1.0 + .15 * math.sin(TAU * t / LOOP * 2)) * min(1.6, fire), DAWN))
    flare(L, 0, Y, 118, .75 * fire, DAWN, (0, math.pi / 2))


def lamps(L, front, t, e, grow=1.0):
    """a small flame at the foot of every rib"""
    for i in range(N):
        a = TAU * i / N + 1e-4
        if (math.sin(a) > 0) == front:
            x, y = math.cos(a) * R, math.sin(a) * R * FLAT
            candle(L, x, y - 7, 18 * grow, .62 * e, t, DAWN, i, RUST, LOOP)
            L.add((np.exp(-(((L.X - x) / 22) ** 2 + ((L.Y - y) / 9) ** 2)) * .22 * e)[..., None] * GOLD)


def lantern(B, L, t, e=1.0, top=1.0, fl=1.0, alpha=1.0, fire=1.0, down=1.0, gone=0.0):
    floor(B, R * fl, t, e, alpha, down * alpha)
    if down > 0:
        panes(B, 'far', .9 + .1 * e, t, down, gone)
        fall(B, t, e * down * alpha)
    lamps(B, False, t, e * alpha * sstep(0, .1, top))
    gold(B, 'far', .72 + .15 * e, top, 1, gone)
    if down > 0:
        panes(L, 'near', .9 + .1 * e, t, down, gone)
    gold(L, 'near', .72 + .15 * e, top, 1, gone)
    lamps(L, True, t, e * alpha * sstep(0, .1, top))
    star(L, -H, t, 1, fire)


def rise(ts, px=1.25):
    """origin = the middle of the sanctuary on the ground, t = 0 as it opens; shut at .52, whole at .8"""
    sp = Spray(120, 5, (60, 330), (.25, .6), a=(0, TAU), born=(.52, .56), grav=120, flat=.8, spread=(10, 8))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        top = out3(clamp((t - .04) / .48)) if t < .52 else 1
        snap = math.exp(-((t - .54) / .06) ** 2)
        lantern(B, L, t - .8, 1 + 1.2 * snap + .5 * (t < .52), top, out3(clamp(t / .30)), 1, smooth(clamp((t - .50) / .10)) * (1 + 1.4 * snap), clamp((t - .52) / .24))
        halo(B, L, t - .8, 1 + snap, smooth(prog(t, .30, .62)))
        z = clamp(t / .45)
        shock(B, 0, 0, 20 + (R + 14) * out3(z), 20 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, DAWN, FLAT, 3)
        if t < .50:                                                           # the light runs up inside the ribs
            for i in range(N):
                a = TAU * i / N + 1e-4
                C = L if math.sin(a) > 0 else B
                p, _ = rib(a, min(1, top * 1.24))
                C.add(heat(np.exp(-(((C.X - p[-1, 0]) ** 2 + (C.Y - p[-1, 1]) ** 2) / 30)) * 2.4, DAWN))
        rays(L, 0, -H - 30, 240, .8 * snap, t, DAWN, 6, inner=.1)
        flare(L, 0, -H - 50, 240, 1.2 * snap, DAWN, (0, math.pi / 2))
        if t > .54:                                                           # and falls over everybody
            z = clamp((t - .54) / .26)
            y = -H + (H + 30) * z
            B.add(heat(np.exp(-((B.Y - y) / 14) ** 2) * np.clip(1 - np.abs(B.X) / (R * prof(np.clip(-B.Y / H, 0, 1))), 0, 1) ** .4 * .9 * (1 - z), DAWN))
        sparks(L, sp.at(t, 0, -H - 30), DAWN, 1.9)
        motes(B, L, t - .8, clamp((t - .3) / .5))
        yield B, L


def hold(ts, px=1.25):
    """as long as the field lies there. Loops"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        lantern(B, L, t, 1 + .06 * math.sin(TAU * t / LOOP * 2))
        halo(B, L, t, 1)
        motes(B, L, t, 1)
        yield B, L


def leave(ts, px=1.25):
    """the flame lifts off; the gold turns to sparks from the crown down"""
    r = random.Random(9)
    dust = []
    for i in range(N):
        a = TAU * i / N + 1e-4
        p, h = rib(a)
        for _ in range(26):
            k = r.randrange(len(p))
            dust.append((p[k, 0], p[k, 1], .02 + .34 * (1 - h[k]) * r.uniform(.8, 1.1), r.uniform(24, 90), r.uniform(-18, 18), r.uniform(.3, .55), r.uniform(.8, 2.0), math.sin(a) > 0))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        a = 1 - smooth(prog(t, .18, .55))
        gone = clamp(t / .42)
        lantern(B, L, t, 1 + .8 * math.exp(-t / .1), 1, 1, a, 0, 1, gone + 1e-3)
        up = 150 * (t / .8) ** 1.7
        e = 1 - smooth(prog(t, .5, .8))
        halo(B, L, t, 1, 1 - smooth(prog(t, .05, .45)), 1.11 + .1 * smooth(t / .5))
        star(L, -H - up * .40, t, e, (1 + .6 * math.exp(-t / .1)) * e)
        for x, y, b, v, w, lf, s, front in dust:
            z = (t - b) / lf
            if 0 < z < 1:
                C = L if front else B
                C.add(heat(np.exp(-(((C.X - x - w * z) ** 2 + (C.Y - y + v * z) ** 2) / s ** 2)) * 2.0 * (1 - z) ** .7 * min(1, z * 8), DAWN))
        motes(B, L, t, 1 - t / .8, 50 * t)
        yield B, L


def gather(ts, px=1.5):
    """origin = her feet, t = 0 at CHARGE_START: a ring of small flames wakes round her, what they give goes up as one light at .42"""
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(26, 64), r.uniform(0, .30), r.uniform(.2, .34), r.uniform(.8, 1.8), r.uniform(-10, 60)) for _ in range(60)]
    for t in ts:
        L = HD(200, 300, 100, 240, px)
        out = 1 - smooth(prog(t, .46, .70))
        k = smooth(clamp(t / .30))
        rho = np.hypot(L.X, L.Y / .36)
        L.add(heat((np.exp(-(rho / 46) ** 2) * .34 * k + np.exp(-((rho - 52) / 1.6) ** 2) * .8 * k * (.5 + .7 * sample('ridge', np.arctan2(L.Y, L.X) / TAU * 2, rho / 200, 4))) * out, DAWN))
        go = clamp((t - .40) / .24)
        y = -96 - 20 * k - 150 * go ** 1.6
        for i in sorted(range(9), key=lambda i: math.sin(TAU * i / 9 + .3)):
            a = TAU * i / 9 + .3
            q = out3(clamp((t - .025 * i) / .12)) * out
            candle(L, math.cos(a) * 52, math.sin(a) * 52 * .36, 20 * q + 3, .7 * q, t, DAWN, i, RUST)
        e = k * (1 - smooth(prog(t, .55, .68)))
        for i in range(2):                                                    # their light winds up to it
            v = np.linspace(0, 1, 44)
            a = v * TAU * 1.3 + i * math.pi + t * 6
            top = clamp(t / .34)
            p = np.stack([np.cos(a) * 46 * (1 - v) ** .8, -v * 112 * top + np.sin(a) * 15 * (1 - v)], 1)
            m = L.streaks([(*p[j], *p[j + 1], 1.6 * (1 - .5 * v[j]), (.35 + .5 * (math.sin(a[j]) > 0)) * out * math.sin(math.pi * min(1, v[j] + .06))) for j in range(43)])
            L.add(heat(m * 1.1 + L.blur(m, 2.2) * .8, DAWN))
        candle(L, 0, y + 16, 40 * (.3 + .7 * k), 1.5 * e, t, DAWN, 2, RUST)
        L.add(heat(np.exp(-(((L.X) / 15) ** 2 + ((L.Y - y) / 17) ** 2)) * .8 * e, DAWN))
        flare(L, 0, y, 100, (.6 * k + 1.3 * math.exp(-((t - .42) / .05) ** 2)) * e, DAWN, (0, math.pi / 2))
        if go > 0:
            L.add(heat(np.exp(-(L.X / 2.4) ** 2) * (L.Y > y) * np.exp(-np.maximum(L.Y - y, 0) / 60) * 1.0 * e, DAWN))
        for a, R2, b, lf, s, dy in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                q = R2 * (1 - z) ** 1.2
                L.add(heat(np.exp(-(((L.X - math.cos(a + z * 2) * q) ** 2 + (L.Y + 104 - dy * (1 - z) - math.sin(a + z * 2) * q * .7) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .6, DAWN))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'elira-ult-gather': dict(fn=gather, ts=S(0, 21 * F), ms=1000 / 30),
    'elira-ult-rise': dict(fn=rise, ts=S(0, .8), ms=1000 / 30, split=True),
    'elira-ult-hold': dict(fn=hold, ts=[LOOP * i / 36 for i in range(36)], ms=LOOP / 36 * 1000, split=True),
    'elira-ult-leave': dict(fn=leave, ts=S(0, 24 * F), ms=1000 / 30, split=True),
}
