"""Jadecrest Guardian, the white tiger with a mane of jade. Everything of his is jade, bamboo and the wind that follows a tiger.
Jade Earth Stomp — the marked floor is the print of a paw as wide as three lanes; it is pressed into the stone and four claws of jade
come up out of its toes. Jade Pounce — he goes up in a whirl of bamboo leaves; where he lands a grove of jade bamboo shoots up in a ring,
bends away from the blow and is mown down by the wind. Jade Guardian Roar — nine blades of his mane gather round his jaws like the
mouth of a horn; the roar goes through them as rings of split air and drives them into the ground ahead."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, arc, Debris, Spray, clamp, cracks, curve, flare, glass, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, tube, vortex)
from extra import cover, hoop, window
from sketch import crystal, needle, part
from titan import job

FL = .46
JADE_, SEA, DEEP, MINT, WHITE = hexc('3fe39a'), hexc('0f9a6a'), hexc('03261d'), hexc('d2ffe6'), hexc('fbfffb')
GOLD, AMBER, UMBER, STRAW = hexc('f4c65a'), hexc('c9831f'), hexc('2e1a06'), hexc('fff0bf')
GREEN = [(0, JADE_ * 0), (.10, DEEP * .9), (.34, SEA * .45), (.72, SEA * .8 + JADE_ * .45), (1.2, JADE_ * 2.0), (1.9, JADE_ * 2.3 + MINT * 2.0), (3.2, WHITE * 8)]
SUN = [(0, GOLD * 0), (.10, UMBER * .8), (.34, AMBER * .5), (.72, AMBER * .8 + GOLD * .5), (1.2, GOLD * 2.0), (1.9, GOLD * 2.3 + STRAW * 1.8), (3.2, WHITE * 7)]
MIX = [(0, MINT * 0), (.12, DEEP * .8), (.40, SEA * .7), (.9, MINT * .9), (1.6, MINT * 1.9), (3.0, WHITE * 6)]
PAL = (hexc('04382c') * .8, hexc('1c9d78') * .75, hexc('c8ffe9') * .9)
STONE = (.26, .27, .27)
DUST = hexc('9aa39a') * .50
LEAF = (hexc('2f8f4e') * .8, hexc('57b765') * .8, hexc('1c6b45') * .8, hexc('a8c95a') * .7)


class HD(kit.HD):
    burn = (.12, .14, .12)


def clamp01(v):
    return np.clip(v, 0, 1)


# ------------------------------------------------------------------ the print of the paw
PADS = [(-44, 0, 50, 64, 0.0), (22, -72, 25, 21, -.45), (56, -25, 29, 20, -.12), (56, 27, 29, 20, .12), (22, 74, 25, 21, .45)]          # x, y, half length, half width, turn


def paw(X, Y, grow=1.0):
    """how deep every point lies in the print: > 0 inside, 0 on its rim (in px), and which pad it is"""
    best, who = np.full(X.shape, -1e3, np.float32), np.zeros(X.shape, np.int32)
    for i, (x, y, a, b, r) in enumerate(PADS):
        c, s = math.cos(r), math.sin(r)
        u, v = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c
        if i == 0:                                                            # the heel: three lobes behind, one in front
            th = np.arctan2(v, u)
            k = 1 + .10 * np.cos(3 * th + math.pi) + .05 * np.cos(2 * th)
        else:
            k = 1 - .16 * np.clip(u / a, -1, 1) * 0
        q = np.hypot(u / a, v / b) / k
        d = (1 - q / max(grow, .02)) * min(a, b)
        m = d > best
        best[m], who[m] = d[m], i
    return best, who


def print_(B, e, press, t, dark=1.0, grow=1.0):
    """press 0 only its outline .. 1 sunk into the floor"""
    w = (sample('cloud', B.X / 130, B.Y / 130, 5) - .5) * 9
    d, who = paw(B.X + w * .6, B.Y + w, grow)
    ins = sstep(-.5, 1.2, d)
    wall = np.exp(-(np.maximum(d, 0) / (5 + 6 * press)) ** 1.4) * ins          # the broken edge catches the light on its far side
    n = sample('cloud', B.X / 110 + t * .10, B.Y / 80 - t * .06, 7)
    r = sample('ridge', B.X / 120 + .06 * n - t * .10, B.Y / 90 + t * .07, 9)
    B.cover(ins * press * dark, DEEP * .55, .93)
    gy = np.gradient(B.blur(ins, 2.2), axis=0) * B.k
    lip = np.clip(-gy * 9, 0, 1) * press
    B.cover(lip * dark, np.array(STONE, np.float32) * 1.5, .8)
    out = np.exp(-((d + 1.0) / 1.5) ** 2) + .35 * np.exp(-((d + 1.0) / 5) ** 2)
    B.add(heat((out * (1.1 - .45 * press) + ins * press * (.10 + .34 * n + .95 * r ** 2) + wall * press * .35) * e, GREEN))
    return d


def paw_mark(ts, px=1.25):
    """origin = the marked cells (two columns, three lanes), 1.3 s: claws of light scratch the print into the stone, leaves run together"""
    r = random.Random(3)
    lf = [(r.uniform(0, TAU), r.uniform(90, 170), r.uniform(0, .9), r.uniform(.35, .6), r.uniform(4, 8), r.randrange(4), r.uniform(.6, 1.6), r.uniform(0, TAU)) for _ in range(46)]
    st = [(r.uniform(-90, 90), r.uniform(-100, 100), r.uniform(.2, .8), r.uniform(1.5, 4.2), r.randrange(6), r.random(), r.uniform(10, 34)) for _ in range(34)]
    for t in ts:
        B, L = HD(360, 380, 180, 200, px), HD(360, 380, 180, 200, px)
        k = smooth(clamp(t / 1.2))
        run = clamp(t / .7)
        th = np.mod(np.arctan2(B.Y, B.X + 20) + math.pi * .5, TAU) / TAU
        w = (sample('cloud', B.X / 130, B.Y / 130, 5) - .5) * 9
        d, _ = paw(B.X + w * .6, B.Y + w)
        on = sstep(run + .02, run - .04, th) if run < 1 else 1.0
        line = np.exp(-((d + 1) / 1.8) ** 2) + .4 * np.exp(-((d + 1) / 6) ** 2)
        B.cover(np.exp(-((d + 1) / 3.0) ** 2) * on, DEEP * .3, .75)
        B.add(heat(line * on * (.75 + .55 * k + .2 * math.sin(t * 22) * k), GREEN))
        ins = sstep(0, 3, d) * on
        n = sample('ridge', B.X / 130 - t * .2, B.Y / 110 + t * .1, 9)
        B.cover(ins * k, DEEP * .4, .55)
        B.add(heat(ins * k * (.12 + .75 * n ** 1.6), GREEN))
        if run < 1:                                                           # four points of light draw it
            for i in range(4):
                a = (run - .5 * 0) * TAU - math.pi * .5 - .05 * i
                q = 90 - 9 * i
                flare(L, -20 + math.cos(a) * q, math.sin(a) * q, 26, .9, GREEN, (0, math.pi / 2))
        rk = [(x, y - hh * abs(math.sin((t - b) * 9 + x)) * .5 * k - 2, s, kd, (po + t * .4) % 1, clamp((t - b) * 5), .12) for x, y, b, s, kd, po, hh in st if t > b]
        kit.rocks(L, rk, .7, JADE_, (0, 0, 10), albedo=STONE)
        for a, q0, b, l, sz, c, bend, tu in lf:
            z = (t - b) / l
            if 0 < z < 1:
                u = z ** 1.2
                x, y = math.cos(a + bend * u) * q0 * (1 - .8 * u), math.sin(a + bend * u) * q0 * .8 * (1 - .8 * u) - 26 * math.sin(math.pi * u)
                T.leaf(L, x, y, sz, a + bend * u * 3 + tu, math.sin(tu + 9 * t), LEAF[c], math.sin(math.pi * z), .25 * k, GREEN)
        yield B, L


CLAWS = [(34, -84, 118, 16, 34), (74, -30, 150, 19, 46), (74, 30, 142, 19, 46), (34, 88, 112, 16, 34)]                                  # x, y of the root, height, width, how far it leans on
HEEL = [(-70, -42, 74, 12, -30), (-84, 6, 92, 14, -40), (-66, 50, 70, 12, -28), (-30, -8, 58, 10, 10)]


def claw(A, x, y, h, w, lean, e, t, seed, gone=0.0):
    with part(A, [(x - w - 60, y - h - 10), (x + w + 60, y + 14)], 10) as L:
        if L is not None:
            hooked(L, x, y, h, w, lean, e, t, seed, gone)


def mound(L, x, y, r, alpha, e):
    """torn soil round the foot of something that broke through the floor"""
    sl = window(L, (x - 2.4 * r, y - r), (x + 2.4 * r, y + 1.2 * r))
    if sl is None or alpha <= .02:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y - 1
    n = sample('ridge', X / 34 + x * .013, Y / 22 + y * .017, 3)
    d = np.hypot(X / (1.5 * r), Y / (.55 * r)) + (n - .5) * .7
    a = sstep(1.0, .72, d) * alpha
    cover(L, sl, a, np.array([.030, .042, .036], np.float32) * (1 + 1.6 * n[..., None]) + MINT * (np.clip(n - .62, 0, 1) * .5 * e)[..., None])


def hooked(L, x, y, h, w, lean, e, t, seed, gone=0.0, hook=.42):
    """a hooked claw of jade standing in the floor, veins of gold in it"""
    if h < 4:
        return
    k = np.linspace(0, 1, 34)
    p = np.stack([x + lean * (k * .35 + 1.0 * k ** 2.4), y - h * (k - hook * .34 * k ** 3.2)], 1)
    ww = w * (1 - k) ** .72 * (1 + .12 * np.sin(k * 9 + seed)) * np.clip(k * 9 + .55, 0, 1) + .2
    al = (lambda u, v: sstep(gone * 1.3 - .16, gone * 1.3 + .05, sample('fine', u * .8 + seed * .3, v * .12, seed) * .7 + .3 * (1 - u))) if gone > 0 else None
    q = tube(L, p, ww, hexc('148a64') * .52, JADE_, (x + 6, y - 6), .8, seed, .40, 1.3, MINT * .8, al)
    if q is None:
        return
    u, v, a = q
    mound(L, x, y, w * 1.25, 1 - gone, e)
    vein = sample('ridge', u * .9 + seed * .21, v * .20 + seed * .4 + u * .3, seed + 2)
    rim = np.exp(-((np.abs(v) - .93) / .10) ** 2)
    L.add(heat(a * (rim * .75 + np.exp(-(u / .10) ** 2) * .35 + np.exp(-((v + .28) / .07) ** 2) * .62 + np.exp(-((1 - u) / .10) ** 2) * .9) * e, GREEN))
    L.add(heat(a * np.clip(vein - .62, 0, 1) ** 1.1 * 3.0 * (.35 + .65 * e), SUN))


def paw_slam(ts, px=1.25):
    """1.3 s: the print goes down, four claws come up out of the toes"""
    sp = Spray(190, 5, (90, 470), (.2, .65), a=(-math.pi, 0), size=(.25, 1.0), born=(0, .14), grav=260, spread=(80, 90))
    db = Debris(56, 7, (90, 360), (2, 7.5), a=(-math.pi * .95, -math.pi * .05), spread=100, grav=440, born=(0, .10))
    ds = T.Dust(30, 9, 96, 70, (12, 26), (.5, 1.0), .86, 30)
    lv = T.Leaves(60, 4, (120, 420), (4, 9), (.6, 1.2), a=(-math.pi, 0), spread=(80, 70), born=(0, .14), grav=90, cols=LEAF)
    for t in ts:
        B, L = HD(500, 520, 230, 320, px), HD(500, 520, 230, 320, px)
        hit = math.exp(-t * 7)
        gone = smooth(prog(t, .78, 1.2))
        cracks(B, 0, 0, 176, clamp(t / .09), (1.2 * hit + .20) * (1 - gone), GREEN, 5, 12, .84, dark=1 - gone, width=3.6)
        z = clamp(t / .5)
        if z < 1:
            shock(B, 0, 0, 80 + 150 * out3(z), 26 * (1 - z) + 3, 1.5 * (1 - z), t, GREEN, .84, 4)
        print_(B, (1.0 * (1 - gone) + 1.3 * hit), smooth(clamp(t / .06)) * (1 - gone), t, 1 - gone)
        rays(B, 0, 0, 190, .9 * hit, t, GREEN, 5, .84)
        items = [(q, .04 + .035 * i, i) for i, q in enumerate(CLAWS)] + [(q, .11 + .03 * i, 7 + i) for i, q in enumerate(HEEL)]
        for (x, y, h, w, ln), b, i in sorted(items, key=lambda q: q[0][1]):
            s = t - b
            if s <= 0:
                continue
            up = out3(clamp(s / .12)) * (1 + .10 * math.exp(-s * 9) * math.sin(s * 34)) * (1 - .10 * gone)
            A = B if y < -20 else L
            claw(A, x, y + 6, h * up, w * (.5 + .5 * up), ln * up, .45 + 1.4 * math.exp(-s * 6), t, i, gone)
            g = np.exp(-(((A.X - x) / (w * 2.0)) ** 2 + ((A.Y - y - 6) / (w * .8)) ** 2))
            A.add(heat(g * (.45 + 1.0 * math.exp(-s * 6)) * (1 - gone), GREEN))
        T.puffs(B, ds.at(t - .02, 0, 0, False, .55), DUST)
        T.puffs(L, ds.at(t - .02, 0, 0, True, .55), DUST)
        kit.rocks(L, db.at(t, 0, 10, 60, (.75, 1.1), glow=.2 * hit), .7, JADE_, (0, 0, 30), albedo=STONE)
        lv.draw(L, t, 0, 0, .2, GREEN)
        sparks(L, sp.at(t, 0, 10, 130), GREEN, 1.6)
        yield B, L


def paw_glow(ts, px=1.5):
    """origin = a forepaw in the air, 1.3 s"""
    r = random.Random(4)
    lf = [(r.uniform(0, TAU), r.uniform(26, 52), r.uniform(0, 1.0), r.uniform(.25, .42), r.uniform(.5, 1.2), r.uniform(.6, 1.6)) for _ in range(60)]
    for t in ts:
        L = HD(140, 140, 70, 70, px)
        k = smooth(clamp(t / 1.1))
        vortex(L, 0, 0, 22 + 24 * k, .8 * k, t * 1.1, GREEN, 5, 3, 2.4, 1.0, .10, 1.0)
        L.add(heat(np.exp(-(L.X ** 2 + L.Y ** 2) / (6 + 7 * k) ** 2) * (.35 + .8 * k), GREEN))
        for i in range(4):                                                    # the claws are out
            y = -13 + 8.5 * i
            kit.blade(L, (4, y - 3), (30 + 6 * k, y + 8), 5, .9 * k, t, GREEN, 3 + i, None, 4)
        it = []
        for a, q0, b, l, w, bend in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (math.cos(a + bend * u) * q0 * (1 - u), math.sin(a + bend * u) * q0 * (1 - u))
                it.append((*f(max(0, z - .1)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it, GREEN, 1.2)
        yield (L,)


# ------------------------------------------------------------------ the pounce
def gale(A, x, y, r, e, t, front, flat=.36, lift=0.0, seed=3, n=5):
    """long sweeps of wind turning round him, light and dark like his coat; front = the half towards the viewer"""
    half = sstep(-3, 3, A.Y - y) if front else sstep(3, -3, A.Y - y)
    for i in range(n):
        rr = r * (1 - .11 * i)
        head = t * (4.6 + .5 * i) + 2.4 * i + seed
        arc(A, x, y - lift * i * .6, rr, math.atan2(math.sin(head), math.cos(head)), 2.7 - .18 * i, 44 - 4 * i, e * 1.25 * (.95 if i % 2 == 0 else .7), t, GREEN if i % 3 else MIX, (DEEP * .4, SEA * .5), 3 + i, flat, 1, 1.0, 1.7, .62, 1.3, half)


def crouch(ts, px=1.25):
    """origin = his feet, 1.2 s: the wind that follows a tiger comes to him"""
    r = random.Random(3)
    lf = [(r.uniform(0, TAU), r.uniform(170, 260), r.uniform(0, .8), r.uniform(.4, .7), r.uniform(5, 10), r.randrange(4), r.uniform(1.4, 2.8), r.uniform(0, TAU), r.uniform(10, 120)) for _ in range(76)]
    for t in ts:
        B, L = HD(560, 380, 280, 260, px), HD(560, 380, 280, 260, px)
        k = smooth(clamp(t / 1.0))
        g = np.exp(-((B.X / 190) ** 4 + (B.Y / 80) ** 4))
        n = sample('ridge', B.X / 210 - t * .3, B.Y / 100 + t * .2, 5)
        B.cover(g * k, DEEP * .5, .5)
        B.add(heat(g * k * (.06 + .7 * n ** 1.8), GREEN))
        rr = 250 - 60 * k
        gale(B, 0, 0, rr, .95 * k, t, False, .38, 20)
        gale(L, 0, 0, rr, .85 * k, t, True, .38, 14, n=4)
        for a, q0, b, l, sz, c, bend, tu, hh in lf:
            z = (t - b) / l
            if 0 < z < 1:
                u = z ** 1.15
                aa = a + bend * u
                x, y = math.cos(aa) * q0 * (1 - .45 * u), math.sin(aa) * q0 * .38 * (1 - .45 * u) - hh * math.sin(math.pi * .5 * u)
                T.leaf(L if math.sin(aa) > 0 else B, x, y, sz, aa + 1.6 + tu, math.sin(tu + 8 * t), LEAF[c], math.sin(math.pi * z), .22, GREEN)
        yield B, L


def slim(L, x, y, ln, a, col, alpha=1.0, light=1.0):
    """a bamboo leaf: long, narrow, bent by its own weight; (x, y) = where it is joined on"""
    if alpha <= .02 or ln < 3:
        return
    c, s = math.cos(a), math.sin(a)
    tip = (x + c * ln, y + s * ln)
    sl = window(L, (min(x, tip[0]) - 6, min(y, tip[1]) - 6), (max(x, tip[0]) + 6, max(y, tip[1]) + 14))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y - .16 * ln * np.clip(((L.X[sl] - x) * c + (L.Y[sl] - y) * s) / ln, 0, 1) ** 2
    u, v = (X * c + Y * s) / ln, -X * s + Y * c
    pr = ln * .072 * np.clip(u * 7, 0, 1) ** .6 * np.clip(1 - u, 0, 1) ** .75 + 1e-3
    m = np.clip((pr - np.abs(v)) * L.k * .8 + .4, 0, 1) * (u > 0) * (u < 1) * alpha
    cover(L, sl, m, np.asarray(col) * light * (.75 + .5 * (v < 0) + .5 * np.exp(-(v / .5) ** 2))[..., None])


def bamboo(A, x, y, h, w, lean, e, t, seed, cut=None, gone=0.0, sway=0.0):
    with part(A, [(x - 90 + min(0, 1.6 * lean), y - h - 30), (x + 90 + max(0, 1.6 * lean), y + 60)], 30) as L:
        if L is not None:
            stalk(L, x, y, h, w, lean, e, t, seed, cut, gone, sway)


def stalk(L, x, y, h, w, lean, e, t, seed, cut, gone, sway):
    """a stalk of jade bamboo: green glass tubes, a ring of gold at every joint, a few leaves. cut = (height share where the wind goes through, time since)"""
    if h < 6:
        return
    r = random.Random(seed)
    ln = lambda k: x + lean * k ** 1.8 + sway * k ** 1.5
    tops = [(0.0, 1.0, 0.0, 0.0, 0.0)]
    if cut and cut[1] > 0:
        s = cut[1]
        tops = [(0.0, cut[0], 0, 0, 0), (cut[0], 1.0, 34 * s + 60 * s * s * (1 if lean >= 0 else -1), 60 * s * s + 6 * s, (1.6 if lean >= 0 else -1.6) * s)]
    for i, (k0, k1, dx, dy, ro) in enumerate(tops):
        k = np.linspace(k0, k1, 26)
        p = np.stack([np.array([ln(v) for v in k]), y - h * k], 1)
        if i == 1:
            c = p[0].copy()
            q = p - c
            p = np.stack([q[:, 0] * math.cos(ro) - q[:, 1] * math.sin(ro), q[:, 0] * math.sin(ro) + q[:, 1] * math.cos(ro)], 1) + c + np.array([dx if lean >= 0 else -abs(dx), dy])
        step = 34
        z = k * h / step + r.random()
        joint = np.abs(np.mod(z + .5, 1) - .5) * step
        ww = w * (1 - .45 * k) * (1 + .20 * np.exp(-(joint / 2.4) ** 2)) * (np.clip((1 - k) * h / 14, 0, 1) ** .6 if (i == 1 or len(tops) == 1) else 1) + .15
        g_ = gone if i == 0 else max(gone, clamp(cut[1] / .55))
        al = (lambda u, v, g_=g_, i=i: sstep(g_ * 1.3 - .16, g_ * 1.3 + .05, sample('fine', u * .7 + seed * .3 + i, v * .1, seed))) if g_ > 0 else None
        if i == 0:
            mound(L, x, y, w * 1.9, (1 - g_) * clamp(h / 40), e)
            al = (lambda u, v, f=al: sstep(.0, 5 / (h * (k1 - k0)), u) * (f(u, v) if f else 1))        # it comes out of the soil, it does not stand on it
        m = tube(L, p, ww, hexc('22a57c') * .58, JADE_, (0, y - 30), .9, seed, .12, .9, MINT * .5, al)
        if m is None:
            continue
        u, v, a = m
        kk = k0 + (k1 - k0) * u
        jj = np.abs(np.mod(kk * h / step + (z[0] - k[0] * h / step) + .5, 1) - .5) * step
        L.add(heat(a * (np.exp(-((v + .35) / .12) ** 2) * .42 + np.exp(-((np.abs(v) - .92) / .12) ** 2) * .5 + np.exp(-(kk / .07) ** 2) * .22) * e, GREEN))
        L.add(heat(a * np.exp(-(jj / 1.1) ** 2) * (.5 + .6 * e), SUN))
        for j in range(5 if h > 150 else 3):                                   # leaves at the joints
            q = r.uniform(.38, .98)
            if not k0 <= q <= k1 or g_ > .8:
                continue
            c = p[min(25, int((q - k0) / (k1 - k0) * 25))]
            s_ = r.choice((-1, 1))
            for m_ in range(4):
                a_ = (-.35 + .42 * m_ + .10 * math.sin(t * 5 + seed + m_)) * s_ + (math.pi if s_ < 0 else 0)
                sz = r.uniform(30, 52) * (1 - g_) * min(1, h / 130)
                slim(L, float(c[0]), float(c[1]), sz, a_, LEAF[(seed + m_ + j) % 3], 1 - g_, 1.15)


def ring_of(n, rx, ry, seed, hs, jitter=.10):
    r = random.Random(seed)
    o = []
    for i in range(n):
        a = TAU * (i + r.uniform(-.3, .3)) / n
        q = r.uniform(1 - jitter, 1 + jitter)
        back = math.sin(a) < 0
        o.append(dict(x=rx * q * math.cos(a), y=ry * q * math.sin(a), h=r.uniform(*hs[0]) if back else r.uniform(*hs[1]), w=r.uniform(6.6, 9.6), s=r.randrange(1000), a=a, r=r.random()))
    return sorted(o, key=lambda q: q['y'])


SHOOTS = ring_of(15, 104, 46, 3, ((13, 24), (10, 18)))


def mark(ts, px=1.5):
    """origin = the feet of the one he is after, 1.2 s: young bamboo pushes out of the floor in a ring"""
    for t in ts:
        B, L = HD(300, 200, 150, 120, px), HD(300, 200, 150, 120, px)
        k = smooth(clamp(t / .35))
        rho, th = np.hypot(B.X / 104, B.Y / 46), np.arctan2(B.Y / 46, B.X / 104) / TAU
        n = sample('ridge', th * 3 - t * .7, rho * .4, 5)
        g = np.exp(-((rho - 1) * 46 / 4.0) ** 2)
        B.cover((rho < 1) * k * .8 + g * k * .5, DEEP * .4, .42)
        B.add(heat((g * (.35 + 1.1 * n) + np.exp(-((rho - 1.13) * 46 / 1.0) ** 2) * .8 + (rho < 1) * (.05 + .55 * sample('ridge', B.X / 120 + t * .3, B.Y / 60, 7) ** 2)) * k * (1 + .25 * math.sin(t * 16)), GREEN))
        for i in range(3):                                                    # three stripes sweep round like the marks of claws
            a = -t * 5.5 + TAU * i / 3
            dth = np.mod(th * TAU - a, TAU)
            B.add(heat(np.exp(-((rho - .82) / .06) ** 2) * np.exp(-dth / .55) * 1.1 * k, GREEN))
        for q in SHOOTS:
            up = out3(clamp((t - .05 - .18 * q['r']) / .22)) * (1 + .06 * math.sin(t * 20 + q['s']))
            h = q['h'] * up
            A = B if q['y'] < 0 else L
            if h > 2:
                crystal(A, (q['x'], q['y']), (q['x'] + 3 * math.cos(q['a']), q['y'] - h), 4.6, PAL, GREEN, t, q['s'], .8, 1, .42)
        yield B, L


def trail(ts, px=1.25):
    """origin = his chest, he flies towards +x, .6 s: striped wind and leaves stream off him"""
    r = random.Random(5)
    lf = [(r.uniform(-120, 60), r.uniform(-74, 74), r.uniform(.8, 1.8), r.random(), r.uniform(5, 10), r.randrange(4), r.uniform(0, TAU)) for _ in range(46)]
    for t in ts:
        L = HD(560, 260, 440, 130, px)
        L.open_x = False
        k = smooth(clamp(t / .12)) * (1 - smooth(prog(t, .48, .6)))
        for i, y0 in enumerate((-64, -40, -14, 14, 40, 60)):                    # ribbons of wind, dark and light like his stripes
            q = np.linspace(0, 1, 46)
            x = 78 - (330 + 60 * math.sin(i * 2.1)) * q
            y = y0 * (1 - .55 * q) + 13 * np.sin(q * 7.5 - t * 17 + i * 1.7) * q + 8 * np.sin(q * 15 - t * 23 + i) * q
            ww = (15 - 1.6 * abs(i - 2.5)) * (1 - q) ** .7 * np.clip(q * 9, 0, 1) ** .7 * k + .05
            dark = i % 2 == 0
            kit.silk(L, np.stack([x, y], 1), ww, t * 2, (DEEP * .4, DEEP * 1.2 if dark else SEA * .8, SEA * .7 if dark else MINT * .75, GREEN if dark else MIX), 3 + i, .30 + .25 * math.sin(i), 1.15, 1.7 * k)
        for i in range(3):
            q = np.linspace(0, 1, 40)
            y = (-50 + 48 * i) * (1 - .4 * q) + 10 * np.sin(q * 9 - t * 19 + i * 2.2) * q
            kit.blade(L, (70, (-50 + 48 * i)), (-300, (-50 + 48 * i) * .5), 6, .42 * k, t * 2, GREEN, 5 + i, None, 14 * math.sin(t * 9 + i))
        for x0, y0, v, ph, sz, c, tu in lf:
            z = (ph + t * v) % 1
            T.leaf(L, x0 - 330 * z, y0 + 16 * math.sin(tu + 9 * z), sz, tu + 8 * z, math.sin(tu + 14 * t), LEAF[c], math.sin(math.pi * z) * k, .3, GREEN)
        yield (L,)


GROVE = ring_of(26, 262, 108, 8, ((190, 292), (78, 124)), .13) + ring_of(12, 318, 128, 19, ((220, 330), (70, 110)), .06)
GROVE.sort(key=lambda q: q['y'])


def land(ts, px=1.25):
    """origin = under his body, 1.5 s: the grove shoots up round him, bends from the blow and is mown down"""
    sp = Spray(190, 6, (110, 520), (.2, .65), a=(-math.pi, 0), size=(.25, 1.0), born=(0, .08), grav=240, spread=(150, 30))
    db = Debris(44, 7, (120, 400), (2, 7), a=(-math.pi * .95, -math.pi * .05), spread=170, grav=440, born=(0, .06))
    ds = T.Dust(36, 9, 130, 130, (13, 30), (.5, 1.1), .42, 30)
    lv = T.Leaves(120, 4, (160, 560), (5, 11), (.8, 1.5), a=(-math.pi, 0), spread=(210, 60), born=(0, .24), grav=80, cols=LEAF)
    l2 = T.Leaves(90, 14, (40, 260), (5, 10), (.5, .9), a=(-math.pi, 0), spread=(260, 90), born=(.66, .86), grav=110, cols=LEAF)
    for t in ts:
        B, L = HD(800, 620, 400, 440, px), HD(800, 620, 400, 440, px)
        hit = math.exp(-t * 6)
        gone = smooth(prog(t, 1.0, 1.42))
        cracks(B, 0, 0, 230, clamp(t / .09), (1.2 * hit + .18) * (1 - gone), GREEN, 6, 13, .44, dark=1 - gone, width=4.0)
        for i in range(2):
            z = clamp((t - .06 * i) / .5)
            if 0 < z < 1:
                shock(B, 0, 0, 90 + 230 * out3(z), 34 * (1 - z) + 3, 1.6 * (1 - z), t, GREEN if i == 0 else SUN, .44, 4 + i)
        g = np.exp(-((B.X / 230) ** 2 + (B.Y / 96) ** 2))
        n = sample('ridge', B.X / 210 + t * .2, B.Y / 100, 5)
        B.add(heat(g * (1.3 * hit + (.10 + .6 * n ** 2) * (1 - gone)), GREEN))
        rays(B, 0, -10, 300, 1.0 * hit, t, GREEN, 5, .55)
        cutt = t - .74
        if -.10 < cutt < .34:                                                 # the wind that mows it: one turn round him
            for A, fr in ((B, False), (L, True)):
                gale(A, 0, -70, 330, 1.5 * math.sin(math.pi * clamp((cutt + .10) / .44)), t * 2.2, fr, .42, 12, 7, 3)
        for q in GROVE:
            b = .02 + .12 * q['r']
            s = t - b
            if s <= 0:
                continue
            up = out3(clamp(s / .16)) * (1 + .05 * math.exp(-s * 7) * math.sin(s * 30))
            bend = 74 * math.exp(-s * 2.6) * out3(clamp(s / .10)) + 10
            back = q['y'] < 0
            c = (.34 + .30 * q['r'], cutt - .10 * ((q['a'] / TAU + .25) % 1))
            bamboo(B if back else L, q['x'], q['y'], q['h'] * up, q['w'], math.cos(q['a']) * bend, .35 + 1.3 * math.exp(-s * 6), t, q['s'], c, gone, 4 * math.sin(t * 7 + q['s']) * (1 - hit))
        T.puffs(B, ds.at(t - .02, 0, 0, False, .5), DUST)
        T.puffs(L, ds.at(t - .02, 0, 6, True, .5), DUST)
        kit.rocks(L, db.at(t, 0, 0, 60, (.75, 1.1), glow=.2 * hit), .7, JADE_, (0, 0, 30), albedo=STONE)
        lv.draw(L, t, 0, -20, .22, GREEN, 120)
        l2.draw(L, t, 0, -50, .22, GREEN, 120)
        sparks(L, sp.at(t, 0, 0, 120), GREEN, 1.6)
        yield B, L


# ------------------------------------------------------------------ the roar
_HEAD = [(0, 162, -200), (.6, 173, -162), (1.1, 190, -149), (1.35, 196, -159), (1.51, 209, -208), (1.6, 186, -240)]                    # where his jaws are during the cast


def jaws(t):
    k = [q[0] for q in _HEAD]
    return float(np.interp(t, k, [q[1] for q in _HEAD])), float(np.interp(t, k, [q[2] for q in _HEAD]))


MX, MY = 178, -238                                                           # the open mouth while he roars
R_ = random.Random(12)
BLADES = [dict(a=TAU * i / 9 + .2, ln=R_.uniform(78, 104), w=R_.uniform(8, 10.5), s=20 + i, mx=R_.uniform(10, 96), my=R_.uniform(-262, -205), b=.10 + .09 * i) for i in range(9)]


def horn(q, t, r, open_=1.0, spin=0.0):
    """a blade of the horn: root near the jaws, point forward and outward; the circle is seen from the side"""
    a = q['a'] + spin
    y, z = math.cos(a), math.sin(a)
    root = np.array([14 + 10 * z * .3, y * r * .62])
    tip = np.array([14 + q['ln'] * (.92 - .18 * open_), y * (r * .62 + q['ln'] * (.42 + .30 * open_))])
    return root, tip, z


def breath(ts, px=1.25):
    """origin = his feet, 1.6 s: blades break out of his mane and stand round his jaws; the air runs into them"""
    r = random.Random(6)
    lf = [(r.uniform(-.95, .95), r.uniform(90, 230), r.uniform(0, 1.35), r.uniform(.26, .46), r.uniform(.6, 1.7)) for _ in range(150)]
    lv = [(r.uniform(-.9, .9), r.uniform(130, 250), r.uniform(0, 1.1), r.uniform(.45, .7), r.uniform(5, 9), r.randrange(4), r.uniform(0, TAU)) for _ in range(30)]
    for t in ts:
        B, L = HD(620, 460, 180, 380, px), HD(620, 460, 180, 380, px)
        k = smooth(clamp(t / 1.35))
        x, y = jaws(t)
        last = smooth(prog(t, 1.30, 1.55))
        X, Y = L.X - x, L.Y - y
        cone = sstep(1.0, .55, np.abs(Y) / np.maximum(20 + X * .62, 1)) * (X > 0) * np.exp(-(np.maximum(X, 0) / 230) ** 2)
        n = sample('ridge', X / 300 + t * 2.0, Y / np.maximum(60 + X, 20) * .5, 5)
        B.add(heat(cone * (.05 + .8 * n ** 2) * k, GREEN))
        for i in range(3):                                                    # rings of air swallowed one after the other
            z = (t * 1.7 + i / 3) % 1
            hoop(B, x + 30 + 170 * (1 - z), y + 34 * (1 - z), 18 + 74 * (1 - z), 6, .8 * math.sin(math.pi * z) * k, t, GREEN, 4 + i, .36)
        spin = .9 * t * k + 1.2 * last
        todo = []
        for q in BLADES:
            z = clamp((t - q['b']) / .55)
            if t < q['b']:
                continue
            u = smooth(z)
            ro, ti, dep = horn(q, t, 34 + 12 * k, .25 + .75 * last, spin)
            c = (np.array([q['mx'], q['my']]) * (1 - u) + np.array([x, y]) * u) + np.array([0, -70 * math.sin(math.pi * u)])
            tw = (1 - u) * 5.0
            ca, sa = math.cos(tw), math.sin(tw)
            rot = lambda p: np.array([p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca])
            m = (ro + ti) / 2 * (1 - u)
            todo.append((dep if u > .8 else 1, c + rot(ro - m), c + rot(ti - m), q, z))
        for dep, a, b, q, z in sorted(todo, key=lambda v: v[0]):
            needle(B if dep < 0 else L, a, b, q['w'], PAL, GREEN, t * .3, .5 + .4 * k + .8 * last, clamp(z * 5))
        L.add(heat(np.exp(-((L.X - x - 20) ** 2 + (L.Y - y) ** 2) / (9 + 15 * k) ** 2) * (.5 * k + 1.1 * last), GREEN))
        vortex(L, x + 22, y, 30 + 30 * k, .75 * k, t * 1.2, GREEN, 6, 3, 2.4, 1.0, .10, 1.0)
        it = []
        for v, q0, b, l, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (x + 18 + q0 * (1 - u) ** 1.2, y + v * (24 + q0 * .55) * (1 - u))
                it.append((*f(max(0, z - .10)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .75 * (.4 + .6 * k)))
        sparks(L, it, GREEN, 1.2)
        for v, q0, b, l, sz, c, tu in lv:
            z = (t - b) / l
            if 0 < z < 1:
                T.leaf(L, x + 18 + q0 * (1 - z) ** 1.2, y + v * (24 + q0 * .55) * (1 - z), sz * (1 - .5 * z), tu + 6 * z, math.sin(tu + 12 * t), LEAF[c], math.sin(math.pi * z), .25, GREEN)
        flare(L, x + 22, y, 120 * last + 20, 1.0 * last, GREEN, (0, math.pi / 2))
        rho = np.hypot(B.X / 170, B.Y / 74)
        B.add(heat(np.exp(-((rho - 1) * 74 / 3) ** 2) * .5 * k * (.4 + sample('ridge', np.arctan2(B.Y / 74, B.X / 170) / TAU * 3 + t * .4, .2, 5)), GREEN))
        yield B, L


# where the nine blades go in: middle of the marked cells is 160 + 80 px ahead of him
AX = 240
STUCK = [(-58, -82), (12, -92), (64, -74), (-64, -4), (4, 6), (70, 2), (-52, 80), (16, 88), (66, 76)]


def roar(ts, px=1.25):
    """origin = his feet, 1.3 s"""
    r = random.Random(3)
    sp = Spray(200, 5, (160, 640), (.2, .6), a=(-.35, 1.0), size=(.3, 1.1), born=(0, .30), grav=60)
    ds = [T.Dust(6, 30 + i, 6, 30, (9, 18), (.4, .8), .6, 18) for i in range(9)]
    db = [Debris(7, 50 + i, (60, 230), (1.6, 5), spread=14, grav=420) for i in range(9)]
    lv = T.Leaves(80, 4, (260, 760), (5, 10), (.6, 1.1), a=(-.25, .85), spread=(20, 24), born=(0, .34), grav=30, cols=LEAF)
    for t in ts:
        B, L = HD(640, 560, 130, 390, px), HD(640, 560, 130, 390, px)
        hit = math.exp(-t * 6)
        fade = 1 - smooth(prog(t, .55, .85))
        gone = smooth(prog(t, .95, 1.28))
        # the sound itself: a cone from his jaws to the three marked lanes
        dx, dy = AX + 70 - MX, 0 - MY
        ln = math.hypot(dx, dy)
        ca, sa = dx / ln, dy / ln
        for A, fr in ((B, False), (L, True)):
            u, v = ((A.X - MX) * ca + (A.Y - MY) * sa) / ln, (-(A.X - MX) * sa + (A.Y - MY) * ca)
            hh = 16 + 128 * np.maximum(u, 0) ** .9
            q = v / hh
            on = sstep(-.02, .05, u) * sstep(1.20, .85, u) * sstep(1.05, .75, np.abs(q))
            n = sample('ridge', u * .55 - t * 2.4, q * .30 + .2, 5)
            n2 = sample('ridge', u * 1.1 - t * 3.2, q * .55 + .6, 6)
            if not fr:
                A.cover(on * fade * .8, DEEP * .4, .45)
                A.add(heat(on * fade * (.10 + .95 * n ** 1.7 + .7 * n2 ** 2.2) * (1.1 - .5 * np.clip(u, 0, 1)), GREEN))
            else:
                A.add(heat(on * fade * .9 * np.clip(n2 - .6, 0, 1) * 1.6, GREEN))
        for i in range(7):                                                    # rings of split air, wider and wider
            z = clamp((t - .085 * i) / .42)
            if 0 < z < 1:
                w = .10 + 1.05 * z
                hoop(L if i % 2 else B, MX + dx * w, MY + dy * w, 22 + 128 * w ** .9, 26 * (1 - .5 * z), 1.9 * (1 - z) ** .6 * clamp(z * 8), t, GREEN if i else MIX, 3 + i, .34, math.atan2(sa, ca), DEEP * .4)
        wb = (sample('cloud', B.X / 210, B.Y / 210, 4) - .5) * 60
        g = np.exp(-(((B.X - AX + wb) / 112) ** 4 + ((B.Y - wb) / 122) ** 4))
        n = sample('ridge', B.X / 170 - t * .5, B.Y / 130, 8)
        B.add(heat(g * (.9 * hit * n + (.08 + .75 * n ** 2) * (1 - gone) * clamp(t / .15)), GREEN))
        for i, ((sx, sy), q) in sorted(enumerate(zip(STUCK, BLADES)), key=lambda v: v[1][0][1]):
            b = .05 + .035 * (i % 3) + .03 * (i // 3)
            fl = .13
            s = t - b
            gx, gy = AX + sx, sy
            A = B if sy < -30 else L
            H, W = q['ln'] * 1.12, q['w'] * 1.15
            lean = (-.46 + .10 * (i % 3) + .04 * (i // 3))                                    # they stand slanting, as they came
            if s <= 0:
                ro, ti, dep = horn(q, 0, 46, 1, 1.44 + 1.2)
                needle(L, np.array([MX, MY]) + ro, np.array([MX, MY]) + ti, q['w'], PAL, GREEN, t, 1.5)
                continue
            if s < fl:
                u = s / fl
                c = np.array([MX + 40, MY]) * (1 - u) + np.array([gx, gy - 20]) * u
                d = np.array([gx - MX - 40, gy - 20 - MY], np.float32)
                d = d / np.hypot(*d)
                sparks(L, [(*(c - d * 120), *(c), 5, .8)], GREEN, 1.4)
                needle(L, c - d * H * .5, c + d * H * .5, W, PAL, GREEN, t, 1.6)
                continue
            w = s - fl
            ring_ = .06 * math.exp(-w * 6) * math.sin(w * 70)
            top = np.array([gx + math.sin(lean + ring_) * H, gy - math.cos(lean + ring_) * H])
            cracks(A, gx, gy, 44, clamp(w / .06), (1.2 * math.exp(-w * 5) + .25) * (1 - gone), GREEN, 20 + i, 6, .5, dark=1 - gone, width=2.4)
            z = clamp(w / .35)
            if z < 1:
                shock(A, gx, gy, 8 + 56 * out3(z), 11 * (1 - z) + 2, 1.2 * (1 - z), t, GREEN, .5, 4 + i)
            with part(A, [top, (gx, gy)], 14) as z_:                          # half of the blade is in the floor
                if z_ is not None:
                    keep = (z_.c.copy(), z_.a.copy(), z_.light.copy())
                    d = np.array([gx, gy]) - top
                    needle(z_, top, top + d * 1.42, W, PAL, GREEN, t * .3, .5 + 1.5 * math.exp(-w * 5), 1)
                    m = sstep(gy + 5 + 2 * W * .3, gy + 1, z_.Y) * (sstep(gone * 1.3 - .16, gone * 1.3 + .05, sample('fine', z_.X / 70, z_.Y / 70, 7 + i)) if gone > 0 else 1)
                    for now, was in zip((z_.c, z_.a, z_.light), keep):
                        mm = m if now.ndim == 2 else m[..., None]
                        now[...] = was + (now - was) * mm
            T.puffs(A, ds[i].at(w, gx, gy, None, .5), DUST)
            kit.rocks(A, db[i].at(w, gx, gy, gy + 6, (.55, .85), glow=.2), .7, JADE_, (gx, gy, 10), albedo=STONE)
        L.add(heat(np.exp(-((L.X - MX - 12) ** 2 + (L.Y - MY) ** 2) / (16 + 20 * hit) ** 2) * (2.0 * hit + .6 * fade), GREEN))
        flare(L, MX + 12, MY, 230, 1.6 * hit, GREEN, (0, math.pi / 2))
        rays(L, MX + 12, MY, 150, 1.0 * hit, t, GREEN, 6)
        lv.draw(L, t, MX + 20, MY, .25, GREEN)
        sparks(L, sp.at(t, MX + 20, MY), GREEN, 1.6)
        yield B, L


def struck(ts, px=1.5):
    """origin = a hero's middle, .45 s"""
    sp = Spray(40, 3, (60, 270), (.15, .42), size=(.25, .9), grav=120)
    lv = T.Leaves(12, 5, (60, 220), (4, 7), (.3, .45), a=(0, TAU), spread=(4, 4), born=(0, .03), grav=60, cols=LEAF)
    for t in ts:
        L = HD(200, 190, 100, 95, px)
        e = math.exp(-t * 9)
        rays(L, 0, 0, 72, 1.4 * e, t, GREEN, 4)
        for i in range(3):
            kit.blade(L, (-30 + 13 * i, -34), (4 + 13 * i, 34), 7, 1.6 * math.exp(-max(t - .02 * i, 0) * 9) * (t > .02 * i), t, GREEN, 3 + i, DEEP * .5, 6)
        flare(L, 0, 0, 80, 1.4 * e, SUN, (0, math.pi / 2))
        lv.draw(L, t, 0, 0, .3, GREEN)
        sparks(L, sp.at(t), GREEN, 1.8)
        yield (L,)


JOBS = {
    'jade-paw-mark': job(paw_mark, 1.3, 20), 'jade-paw-slam': job(paw_slam, 1.3, 24), 'jade-paw-glow': job(paw_glow, 1.3, 20, split=False),
    'jade-pounce-crouch': job(crouch, 1.2, 20), 'jade-pounce-mark': job(mark, 1.2, 20), 'jade-pounce-trail': job(trail, .6, 24, split=False), 'jade-pounce-land': job(land, 1.5, 22),
    'jade-roar-breath': job(breath, 1.6, 20), 'jade-roar-wave': job(roar, 1.3, 24), 'jade-struck': job(struck, .45, 28, split=False),
}
