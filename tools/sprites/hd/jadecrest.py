"""Jadecrest Guardian, the white tiger with a mane of jade. Everything of his is jade, bamboo and the wind that follows a tiger. The solids are Blender models
(b_jade.py).
Jade Earth Stomp — the marked floor is the print of a paw as wide as three lanes; it is pressed into the stone and four claws of jade
come up out of its toes. Jade Pounce — he goes up in a whirl of bamboo leaves; where he lands a grove of jade bamboo shoots up in a ring,
bends away from the blow and is mown down by the wind. Jade Guardian Roar — a disc of jade as
high as a house climbs behind him over the karst peaks and the bamboo of his forest while he draws breath; at the roar it blazes, the grove is
thrown away from him and the sound runs over the whole floor. His mane burns with jade fire as long as his fury lasts, and every hero who
heard him carries a ring of heavy jade round the ankles."""
import math
import random

import cv2
import numpy as np

import blend
import kit
import titan as T
from kit import (TAU, arc, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from extra import hoop
from titan import job

FL = .46
LOOK = .84                                                                    # how the marked floor is seen: three lanes are as deep as three columns are wide
PRINTBOX = (300, 280, 140, 142)                                               # frames of the Blender scenes (b_jade.py): width, height, origin
CLAWBOX = (400, 380, 190, 265)
RINGBOX = (860, 610, 430, 460)
SHOOTBOX = (270, 146, 135, 80)
FORESTBOX = (840, 400, 420, 370)
PEAKBOX = (800, 330, 400, 310)
DISCBOX = (330, 330, 165, 165)
YOKEBOX = (100, 56, 50, 28)
STILL = .50                                                                   # by then the claws stand still
BOWS = (-.36, -.32, -.28, -.24, -.20, -.15, -.10, -.05, 0, .06, .15, .28, .42, .56, .70, .85, 1.0, 10.12, 10.28, 10.45, 10.62, 10.80, 10.92)        # poses of the forest: how it leans, then how it grows
JADE_, SEA, DEEP, MINT, WHITE = hexc('3fe39a'), hexc('0f9a6a'), hexc('03261d'), hexc('d2ffe6'), hexc('fbfffb')
GOLD, AMBER, UMBER, STRAW = hexc('f4c65a'), hexc('c9831f'), hexc('2e1a06'), hexc('fff0bf')
GREEN = [(0, JADE_ * 0), (.10, DEEP * .9), (.34, SEA * .45), (.72, SEA * .8 + JADE_ * .45), (1.2, JADE_ * 2.0), (1.9, JADE_ * 2.3 + MINT * 2.0), (3.2, WHITE * 8)]
SUN = [(0, GOLD * 0), (.10, UMBER * .8), (.34, AMBER * .5), (.72, AMBER * .8 + GOLD * .5), (1.2, GOLD * 2.0), (1.9, GOLD * 2.3 + STRAW * 1.8), (3.2, WHITE * 7)]
MIX = [(0, MINT * 0), (.12, DEEP * .8), (.40, SEA * .7), (.9, MINT * .9), (1.6, MINT * 1.9), (3.0, WHITE * 6)]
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


def shards(L, items, gain=1.0):
    """broken jade turning in the air, in the form Debris.at gives it"""
    for x, y, r, i, pose, al, _ in items:
        blend.put(L, 'jade-chips', (int(i) % 4) * 12 + int(pose * 12) % 12, x, y, r / 9, i * 1.7, al, gain)


def print_(B, e, alpha, t):
    """his paw, sunk into the floor, jade light at the bottom of it"""
    if alpha <= .01:
        return
    blend.lay(B, 'jade-print', 0, alpha, .75)
    n = sample('cloud', B.X / 110 + t * .10, B.Y / 80 - t * .06, 7)
    r = sample('ridge', B.X / 130 + .06 * n - t * .10, B.Y / 100 + t * .07, 9)
    blend.shine(B, 'jade-print', 1, .62 * e * alpha, (.45 + .9 * n)[...])
    w = (sample('cloud', B.X / 130, B.Y / 130, 5) - .5) * 9
    d, _ = paw(B.X + w * .6, B.Y + w)
    B.add(heat((sstep(4, 14, d) * .8 * r ** 2.4 + .5 * np.exp(-((d + 1.0) / 1.5) ** 2)) * e * alpha, GREEN))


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
        T.rubble(L, [(x, y - hh * abs(math.sin((t - b) * 9 + x)) * .5 * k - 2, s, kd, (po + t * .4) % 1, clamp((t - b) * 5), 0) for x, y, b, s, kd, po, hh in st if t > b], 'stone', .5)
        for a, q0, b, l, sz, c, bend, tu in lf:
            z = (t - b) / l
            if 0 < z < 1:
                u = z ** 1.2
                x, y = math.cos(a + bend * u) * q0 * (1 - .8 * u), math.sin(a + bend * u) * q0 * .8 * (1 - .8 * u) - 26 * math.sin(math.pi * u)
                T.leaf(L, x, y, sz, a + bend * u * 3 + tu, math.sin(tu + 9 * t), LEAF[c], math.sin(math.pi * z), .25 * k, GREEN)
        yield B, L


CLAWS = [(34, -84, 118, 16, 34), (74, -30, 150, 19, 46), (74, 30, 142, 19, 46), (34, 88, 112, 16, 34)]                                  # x, y of the root, height, width, how far it leans on
HEEL = [(-70, -42, 74, 12, -30), (-84, 6, 92, 14, -40), (-66, 50, 70, 12, -28), (-30, -8, 58, 10, 10)]


ITEMS = [(q, .04 + .035 * i, i) for i, q in enumerate(CLAWS)] + [(q, .11 + .03 * i, 7 + i) for i, q in enumerate(HEEL)]          # which claw, when it comes, its number


def paw_slam(ts, px=1.25):
    """1.3 s: the print goes down, four claws come up out of the toes"""
    sp = Spray(190, 5, (90, 470), (.2, .65), a=(-math.pi, 0), size=(.25, 1.0), born=(0, .14), grav=260, spread=(80, 90))
    db = Debris(46, 7, (90, 360), (2, 7.5), a=(-math.pi * .95, -math.pi * .05), spread=100, grav=440, born=(0, .10))
    ch = Debris(26, 17, (120, 420), (3, 8.5), a=(-math.pi * .9, -math.pi * .1), spread=90, grav=440, born=(.04, .22))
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
        print_(B, .9 + 1.3 * hit, smooth(clamp(t / .06)) * (1 - gone), t)
        rays(B, 0, 0, 190, .9 * hit, t, GREEN, 5, .84)
        q = min(t, STILL)
        for A, nm in ((B, 'jade-claws-far'), (L, 'jade-claws-near')):
            if gone > 0:
                n = sample('fine', A.X / 70, A.Y / 70, 7) * .6 + .4 * np.clip(1 + (A.Y - 60) / 200, 0, 1)
                blend.burnt(A, nm, q, 1 - n, gone, GREEN, 1, .80)
            else:
                blend.lay(A, nm, q, 1, .80)
            blend.shine(A, nm, 10 + q, (.40 + 1.5 * math.exp(-t * 5)) * (1 - gone))
        for (x, y, h, w, ln), b, i in ITEMS:                                  # light where each of them breaks through
            s = t - b
            if s > 0:
                A = B if y < -20 else L
                g = np.exp(-(((A.X - x) / (w * 2.0)) ** 2 + ((A.Y - y - 6) / (w * .8)) ** 2))
                A.add(heat(g * (.22 + 1.1 * math.exp(-s * 6)) * (1 - gone), GREEN))
        T.puffs(B, ds.at(t - .02, 0, 0, False, .55), DUST)
        T.puffs(L, ds.at(t - .02, 0, 0, True, .55), DUST)
        T.rubble(L, db.at(t, 0, 10, 60, (.75, 1.1)), 'stone', .55)
        shards(L, ch.at(t, 0, 10, 60, (.75, 1.1)), .8)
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


def shoot_state(q, t):
    return out3(clamp((t - .05 - .18 * q['r']) / .22)) * (1 + .06 * math.sin(t * 20 + q['s']) * clamp((.6 - t) * 9))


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
        for A, nm in ((B, 'jade-shoots-far'), (L, 'jade-shoots-near')):
            blend.lay(A, nm, t, 1, .70)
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


RING = ring_of(26, 262, 108, 8, ((190, 292), (78, 124)), .13) + ring_of(12, 318, 128, 19, ((220, 330), (70, 110)), .06)
RING.sort(key=lambda q: q['y'])


MOWN = .74                                                                    # the wind goes through it


def cane_cut(q):
    return .34 + .30 * q['r']


def cane_state(q, t):
    """how much of a stalk has come up, how far it bends, sways, how bright it is, and what became of its upper half"""
    s = t - .02 - .12 * q['r']
    if s <= 0:
        return 0, 0, 0, 0, None
    up = out3(clamp(s / .16)) * (1 + .05 * math.exp(-s * 7) * math.sin(s * 30))
    bend = math.cos(q['a']) * (74 * math.exp(-s * 2.6) * out3(clamp(s / .10)) + 10)
    c = t - MOWN - .10 * ((q['a'] / TAU + .25) % 1)
    side = 1 if math.cos(q['a']) >= 0 else -1
    cut = (cane_cut(q), side * (34 * c + 90 * c * c), 26 * c - 520 * c * c, side * 1.9 * c) if c > 0 else None
    return up, bend, 4 * math.sin(t * 7 + q['s']) * (1 - math.exp(-t * 6)), math.exp(-s * 6), cut


def land(ts, px=1.25):
    """origin = under his body, 1.5 s: the grove shoots up round him, bends from the blow and is mown down"""
    sp = Spray(190, 6, (110, 520), (.2, .65), a=(-math.pi, 0), size=(.25, 1.0), born=(0, .08), grav=240, spread=(150, 30))
    db = Debris(40, 7, (120, 400), (2, 7), a=(-math.pi * .95, -math.pi * .05), spread=170, grav=440, born=(0, .06))
    ch = Debris(34, 27, (90, 330), (3, 8), a=(-math.pi * .9, -math.pi * .1), spread=240, grav=420, born=(MOWN, MOWN + .16))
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
        cutt = t - MOWN
        if -.10 < cutt < .34:                                                 # the wind that mows it: one turn round him
            for A, fr in ((B, False), (L, True)):
                gale(A, 0, -70, 330, 1.5 * math.sin(math.pi * clamp((cutt + .10) / .44)), t * 2.2, fr, .42, 12, 7, 3)
        for A, nm in ((B, 'jade-ring-far'), (L, 'jade-ring-near')):
            if gone > 0:
                n = sample('fine', A.X / 80, A.Y / 80, 7) * .8 + .2 * sample('cloud', A.X / 260, A.Y / 200, 8)
                blend.burnt(A, nm, t, n, gone, GREEN, 1, .62)
            else:
                blend.lay(A, nm, t, 1, .62)
        T.puffs(B, ds.at(t - .02, 0, 0, False, .5), DUST)
        T.puffs(L, ds.at(t - .02, 0, 6, True, .5), DUST)
        T.rubble(L, db.at(t, 0, 0, 60, (.75, 1.1)), 'stone', .55)
        shards(L, ch.at(t, 0, -60, 60, (.6, .9)), .8)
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
DX, DY, DR, HOLE = -6, -226, 134, .33                                         # the jade disc behind him: middle, radius, its hole


def dusk(B, k, t, swell=1.0):
    """evening over the jade mountains: the disc needs the dark"""
    dx, dy = B.X - DX, B.Y - DY - 40
    rho, th = np.hypot(dx / 1.42, dy * 1.05), np.arctan2(dy, dx) / TAU
    n = sample('cloud', th * 2 + t * .04, rho / 300 - t * .05, 4)
    m = sstep(1.0, .40, rho / (252 * swell) + (n - .5) * .34) * sstep(16, -40, B.Y + 30 * (n - .5))
    near = np.exp(-(rho / 150) ** 2)
    B.cover(m * k, DEEP * (.22 + .34 * n[..., None]) + SEA * (.015 + .10 * near)[..., None], .96)


KARST = [(-318, 30, 142, 130), (-280, 34, 192, 150), (-238, 27, 150, 60), (-196, 36, 262, 140), (-156, 25, 186, 70), (-124, 20, 128, 50), (-222, 22, 104, 40),
         (110, 20, 122, 50), (142, 27, 188, 80), (182, 36, 240, 140), (222, 25, 160, 60), (258, 33, 204, 150), (300, 28, 138, 120), (204, 20, 98, 40)]      # x, half width, height, how far back


def peaks(B, k, t, up, e):
    """karst towers in the haze; lit on the side of the disc"""
    m = sstep(384, 250, np.abs(B.X - 4)) * sstep(6, -26, B.Y)                # they are lost in the haze to either side
    n = sample('cloud', B.X / 260 - t * .05, B.Y / 90, 5)
    blend.lay(B, 'jade-peaks', 0, k, .40 + .75 * e, dy=(1 - up) * 210, mask=m * (.45 + .55 * sstep(-20, -120, B.Y + 60 * (n - .5))))


_BOSS = {}


def relief(q):
    """the face of the disc, for the Blender model: a raised lip outside and inside, a gold groove beside each, rows of grain between them. q = points per atlas px"""
    if q in _BOSS:
        return _BOSS[q]
    n = int((DR + 4) * q)
    v, u = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32) / q
    rho, th = np.hypot(u, v), np.arctan2(v, u)
    lip = sstep(DR, DR - 3, rho) * sstep(DR - 15, DR - 12, rho) + sstep(DR * HOLE + 12, DR * HOLE + 9, rho) * sstep(DR * HOLE, DR * HOLE + 3, rho)
    h = 3.2 * lip
    for j in range(5):                                                       # commas of grain, every row set between the last
        rr = DR * HOLE + 21 + j * 11.2
        m = round(TAU * rr / 13.5)
        a = np.mod(th * m / TAU + .5 * (j % 2), 1) - .5
        d = np.hypot(a * TAU * rr / m, rho - rr)
        tail = np.hypot((a - .22) * TAU * rr / m, (rho - rr - 2.4) * 1.3)
        h = h + 2.6 * np.exp(-(d / 3.3) ** 2) + 1.3 * np.exp(-(tail / 2.2) ** 2)
    N = kit.from_height(cv2.GaussianBlur(h, (0, 0), .5 * q) * q)
    gold = np.exp(-((rho - (DR - 18)) / 1.2) ** 2) + np.exp(-((rho - (DR * HOLE + 14.5)) / 1.1) ** 2)
    a = np.clip((DR - rho) * q + .5, 0, 1) * np.clip((rho - DR * HOLE) * q + .5, 0, 1)
    _BOSS[q] = N, a, gold, h / 4, rho, th
    return _BOSS[q]


def disc(B, y, k, t, e, count, hit=0.0):
    """a bi of jade as high as a house stands behind him, light comes through it. count = how many of the nine studs on its lip are lit"""
    r = np.hypot(B.X - DX, B.Y - y) - DR
    for w, g in ((6, .95), (26, .42), (80, .17)):
        B.add(heat(np.exp(-np.maximum(r, 0) / w) * sstep(-2, 1, r) * g * e * k, GREEN))
    ring_ = np.exp(-((r - 40 - 4 * math.sin(t * 1.4)) / 2.0) ** 2) * (.4 + .6 * sample('cloud', np.arctan2(B.Y - y, B.X - DX) / TAU * 2, np.float32(.3), 4))
    B.add(heat(ring_ * .34 * e * k, GREEN))
    X, Y = B.X - DX, B.Y - y
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    blend.put(B, 'jade-disc', 0, DX, y, 1, 0, k, .62 + .25 * e)
    blend.put(B, 'jade-disc', 1, DX, y, 1, 0, k, .10 + .34 * e + .95 * hit, only_light=True)
    sweep = np.exp(-((np.mod(th / TAU - t * .16, 1) - .5) / .07) ** 2)        # a gleam goes round it
    B.add(heat(sweep * (rho < DR) * (rho > DR * HOLE) * .16 * e * k, GREEN))
    eye = np.exp(-(rho / (DR * HOLE * .92)) ** 4)                              # the hole is where the light is
    ey2 = sample('ridge', th / TAU * 5 + t * .3, rho / 90 - t * .8, 5)
    B.cover(np.exp(-(rho / (DR * HOLE)) ** 8) * k, DEEP * .5, .9)
    B.add(heat(eye * k * (.10 + e ** 1.8 * (.55 + 1.3 * ey2) + 1.9 * hit), GREEN))
    for i in range(9):
        z = clamp(count - i)
        an = -math.pi / 2 + TAU * i / 9
        x_, y_ = DX + math.cos(an) * (DR - 7), y + math.sin(an) * (DR - 7)
        if z > 0:
            f = math.exp(-max(count - i - .6, 0) * 2.2) * smooth(z)
            B.add(heat((np.exp(-((B.X - x_) ** 2 + (B.Y - y_) ** 2) / 4.2 ** 2) * (1.5 + 1.2 * f) + np.exp(-np.hypot(B.X - x_, B.Y - y_) / 9) * .30) * k * z, SUN))
            flare(B, x_, y_, 30 + 60 * f, (.35 + 1.2 * f) * k * z, SUN, (0, math.pi / 2))


_g = random.Random(21)
FOREST = [(x, _g.uniform(-30, -12), h, _g.uniform(5.2, 7.6), 40 + i, _g.uniform(-14, 14)) for i, (x, h) in enumerate(((-318, 214), (-286, 268), (-262, 236), (-236, 300), (-212, 252), (-188, 206), (194, 228), (222, 288), (246, 250), (276, 306), (302, 240), (330, 200)))]
FOREST += [(x, _g.uniform(-46, -36), h, _g.uniform(3.4, 4.6), 70 + i, _g.uniform(-12, 12)) for i, (x, h) in enumerate(((-340, 190), (-302, 250), (-274, 292), (-248, 244), (-200, 270), (208, 262), (236, 232), (262, 296), (290, 262), (318, 214)))]


def grove(B, t, bow, k, stand, e):
    """the bamboo of his forest, black before the light. bow = how far it leans away from him"""
    if stand > .08:
        blend.lay(B, 'jade-forest', 10 + stand if stand < .96 else bow, k, .55 + .55 * e, mask=sstep(414, 372, np.abs(B.X)))


def mist(B, k, t, w=400):
    n = sample('cloud', B.X / 260 - t * .10, B.Y / 80, 6)
    q = .8 * sample('cloud', B.X / 110 + t * .06, B.Y / 70, 8)
    m = np.exp(-((B.Y + 20 - 26 * (n - .5)) / 24) ** 2) * sstep(1.02, .45, np.abs(B.X - 6) / w + .24 * q) * sstep(.10, .55, n + .10) * k
    B.cover(m, DEEP * .55 + hexc('9fc7b6')[None, None] * (.03 + .20 * n)[..., None], .84)


def scene(B, t, k, up, e, count, bow, stand, t0=0.0, hit=0.0, swell=1.0):
    dusk(B, k, t + t0, swell)
    peaks(B, k, t + t0, up, e)
    disc(B, DY + 170 * (1 - up), clamp(k * 1.5), t + t0, e, count, hit)
    for yy, w, sp in ((-150, 9, .05), (-292, 7, -.06)):                       # clouds draw across it
        n = sample('cloud', B.X / 300 + (t + t0) * sp + yy * .01, (B.Y - yy) / 100, 9)
        m = np.exp(-((B.Y - yy - 16 * (n - .5)) / w) ** 2) * sstep(.42, .80, n) * np.exp(-((B.X - DX) / 230) ** 2) * k
        B.cover(m, DEEP * .6 + hexc('a9d3c1')[None, None] * (.05 + .26 * n ** 1.5)[..., None], .70)
    grove(B, t + t0, bow, k, stand, e)
    mist(B, k, t + t0)


def floor_(B, k, t, r=230):
    g = sample('cloud', B.X / 200 - t * .12, B.Y / 70, 6)
    B.add(heat(np.exp(-((B.X - 10) / r) ** 2 - (B.Y / (r * .36)) ** 2) * (.08 + .30 * g ** 1.4) * sstep(66, 18, B.Y) * k, GREEN))


def gather(ts, px=1.0):
    """origin = his feet, 1.6 s: the disc climbs behind his forest, its nine studs count the breath he draws; wind and light run to his jaws"""
    r = random.Random(6)
    lf = [(r.uniform(-1.1, 1.1), r.uniform(120, 330), r.uniform(0, 1.3), r.uniform(.28, .50), r.uniform(.6, 1.8)) for _ in range(190)]
    lv = [(r.uniform(-1.0, 1.0), r.uniform(170, 340), r.uniform(0, 1.0), r.uniform(.45, .75), r.uniform(6, 11), r.randrange(4), r.uniform(0, TAU)) for _ in range(46)]
    fl = [(r.uniform(-250, 260), r.uniform(-20, 50), r.uniform(0, 1.0), r.uniform(.5, .9), r.uniform(-30, 10), r.uniform(.5, 1.5)) for _ in range(90)]
    for t in ts:
        B, L = HD(800, 470, 400, 400, px), HD(800, 470, 400, 400, px)
        k = smooth(clamp(t / .55))
        up = out3(clamp((t - .05) / 1.15))
        x, y = jaws(t)
        last = smooth(prog(t, 1.28, 1.56))
        e = .34 + .56 * smooth(prog(t, .35, 1.5)) + .25 * last
        scene(B, t, k, up, e, 9.4 * clamp((t - .30) / 1.18), -.30 * smooth(prog(t, .5, 1.5)) + .03 * math.sin(t * 4), out3(clamp(t / .75)))
        floor_(B, k, t)
        X, Y = L.X - x, L.Y - y
        for i in range(3):                                                    # rings of air swallowed one after the other
            z = (t * 1.7 + i / 3) % 1
            hoop(L, x + 26 + 190 * (1 - z), y + 20 * (1 - z), 16 + 96 * (1 - z), 7, .85 * math.sin(math.pi * z) * k, t, GREEN if i else MIX, 4 + i, .34, 0, DEEP * .5)
        it = []
        for v, q0, b, l, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (x + 16 + q0 * (1 - u) ** 1.2, y + v * (26 + q0 * .55) * (1 - u))
                it.append((*f(max(0, z - .10)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .75 * (.4 + .6 * k)))
        sparks(L, it, GREEN, 1.3)
        it = []
        for x0, y0, b, l, bend, w in fl:                                      # over the ground it comes from every side
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (x0 * (1 - u) + (x + 10) * u, y0 * (1 - u) + y * u ** 2.2 + bend * math.sin(math.pi * u))
                it.append((*f(max(0, z - .08)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .7))
        sparks(L, it[::2], GREEN, 1.2)
        sparks(B, it[1::2], GREEN, 1.2)
        for v, q0, b, l, sz, c, tu in lv:
            z = (t - b) / l
            if 0 < z < 1:
                T.leaf(L, x + 18 + q0 * (1 - z) ** 1.2, y + v * (26 + q0 * .55) * (1 - z), sz * (1 - .5 * z), tu + 6 * z, math.sin(tu + 12 * t), LEAF[c], math.sin(math.pi * z), .25, GREEN)
        vortex(L, x + 20, y, 26 + 40 * k, .85 * k, t * 1.2, GREEN, 6, 3, 2.4, 1.0, .10, 1.0)
        L.add(heat(np.exp(-((X - 18) ** 2 + Y ** 2) / (8 + 16 * k + 8 * last) ** 2) * (.6 * k + 1.5 * last), GREEN))
        flare(L, x + 20, y, 170 * last + 20, 1.2 * last, GREEN, (0, math.pi / 2))
        yield B, L


def call(ts, px=1.0):
    """the roar. Origin = his feet, 1.65 s: the disc blazes, the bamboo is thrown away from him, the sound goes out in rings through the air and over the whole floor"""
    sp = Spray(230, 5, (160, 760), (.25, .8), a=(-.7, .9), size=(.3, 1.3), born=(0, .35), grav=40)
    lv = T.Leaves(130, 4, (240, 860), (6, 12), (.7, 1.3), a=(-.75, .85), spread=(30, 40), born=(0, .45), grav=30, cols=LEAF)
    l2 = T.Leaves(60, 9, (200, 620), (6, 11), (.7, 1.2), a=(math.pi - .7, math.pi + .5), spread=(60, 60), born=(0, .25), grav=20, cols=LEAF)
    ds = T.Dust(30, 5, 90, 190, (14, 30), (.6, 1.2), FL, 30)
    for t in ts:
        B, L = HD(1040, 540, 420, 410, px), HD(1040, 540, 420, 410, px)
        end = 1 - smooth(prog(t, 1.0, 1.58))
        hit = math.exp(-t * 4.2)
        hold = smooth(clamp(t / .08)) * (1 - smooth(prog(t, .75, 1.10)))      # as long as he roars
        bow = out3(clamp(t / .15)) * (.60 + .30 * math.exp(-t * 2) + .10 * math.sin(t * 23)) * (.15 + .85 * hold) - .30 * math.exp(-t * 14)
        scene(B, t, end, 1.0, (1.05 + .8 * hit) * (.3 + .7 * end), 9.4 + 3 * t, max(-.36, min(1, bow)), 1.0, 1.6, hit * .8 + .25 * hold, 1 + .10 * out3(clamp(t / .3)))
        th, rho = np.arctan2(B.Y - DY, B.X - DX) / TAU, np.hypot(B.X - DX, B.Y - DY)          # shafts of green light open like a fan round the disc
        n = sample('ridge', th * 4 + t * .03, np.float32(.37), 5) * sample('cloud', th * 7 - t * .05, np.float32(.6), 6)
        fan = sstep(DR - 2, DR + 14, rho) * np.exp(-np.maximum(rho - DR, 0) / (70 + 130 * out3(clamp(t / .3)))) * sstep(.16, .55, n) * np.clip((6 - B.Y) / 40, 0, 1)
        B.add(heat(fan * (.35 + 1.0 * hit) * end, GREEN))
        floor_(B, (1.0 + .9 * hit) * end, t + 2, 290)
        # the voice: a horn of torn air before his jaws, and the rings that leave it
        u, v = (L.X - MX - 6) / 430, L.Y - MY + 22 * np.clip((L.X - MX) / 430, 0, 2)
        hh = 14 + 190 * np.maximum(u, 0) ** .82
        q = v / hh
        on = sstep(0, .05, u) * sstep(1.05, .45, u) * sstep(1.05, .70, np.abs(q)) * hold
        n1, n2 = sample('ridge', u * .8 - t * 2.6, q * .30 + .2, 5), sample('ridge', u * 1.7 - t * 3.6, q * .6 + .6, 6)
        B.cover(on * .55, DEEP * .5, .45)
        B.add(heat(on * (.10 + .85 * n1 ** 1.7 + .6 * n2 ** 2.2), GREEN))
        for i in range(8):
            z = clamp((t - .11 * i) / .62)
            if 0 < z < 1:
                w = out3(z) * .55 + z * .45
                hoop(L if i % 2 == 0 else B, MX + 14 + 430 * w, MY - 12 * w, 14 + 182 * w ** .85, 15 * (1 - z) + 5, 1.8 * (1 - z) ** .8 * clamp(z * 9), t, GREEN if i % 3 else MIX, 3 + i, .30, 0, DEEP * .5)
        for i in range(5):                                                    # and over the floor, wide enough for everybody who stands there
            z = clamp((t - .02 - .17 * i) / .80)
            if 0 < z < 1:
                shock(B, 20, 2, 60 + 520 * out3(z), 34 * (1 - z) + 6, 1.7 * (1 - z) ** 1.1, t, GREEN if i % 2 == 0 else MIX, .30, 5 + i)
        T.puffs(B, ds.at(t, 20, 0, False, .5), DUST)
        T.puffs(L, ds.at(t, 20, 4, True, .5), DUST)
        L.add(heat(np.exp(-((L.X - MX - 10) ** 2 + (L.Y - MY) ** 2) / (15 + 24 * hit) ** 2) * (2.2 * hit + .8 * hold), GREEN))
        flare(L, MX + 10, MY, 300, 1.6 * hit + .3 * hold, GREEN, (0, math.pi / 2))
        rays(L, MX + 10, MY, 190, 1.0 * hit, t, GREEN, 6)
        lv.draw(L, t, MX + 20, MY, .25, GREEN)
        l2.draw(B, t, -40, -150, .2, GREEN)
        sparks(L, sp.at(t, MX + 20, MY), GREEN, 1.6)
        yield B, L


# ------------------------------------------------------------------ what the roar leaves: on himself ...
T0 = 1.2                                                                     # both loops repeat after this
BACK = [(-150, -168), (-128, -132), (-108, -134), (-87, -146), (-67, -166), (-47, -176), (-27, -186), (-7, -202), (13, -224), (34, -248), (54, -252), (74, -262), (94, -276), (114, -284), (135, -272), (150, -262)]
_f = random.Random(17)
TONGUES = [((i + _f.random()) / 40, _f.uniform(40, 84), _f.random(), _f.choice((1, 1, 2)), _f.uniform(6.0, 11.0), _f.uniform(-.3, .3), _f.random() < .22) for i in range(40)]


def ridge_of(q):
    x = -62 + 206 * q
    return x, float(np.interp(x, [p[0] for p in BACK], [p[1] for p in BACK]))


def tongue(q, ph):
    """one flame of the mane at the phase ph of the loop: rises, is bent back by its own speed"""
    s, ln, b, f, w, lean, _ = q
    x, y = ridge_of(s)
    ln = ln * (.45 + .95 * s)
    k = np.linspace(0, 1, 30)
    an = -math.pi / 2 - .75 - .55 * k + lean + (.12 + .50 * k) * np.sin(TAU * (k * .85 - ph * f + b))
    X, Y = x + np.cumsum(np.cos(an)) * ln / 30, y + 12 + np.cumsum(np.sin(an)) * ln / 30
    beat = .78 + .22 * math.sin(TAU * (ph * f + b * 2))
    return np.stack([X, Y], 1), w * beat * np.clip(k / .16, .4, 1) * (1 - k) ** .8 * (1 + .22 * np.sin(k * 8 - TAU * ph * f + b * 9)) + .05


def fury(on, off):
    """his mane burns with jade fire while the buff holds, and the floor under him answers. Origin = his feet"""
    def fn(ts, px=1.25):
        r = random.Random(2)
        mo = [(r.uniform(-150, 170), r.random(), r.uniform(90, 210), r.uniform(.6, 1.7), r.randrange(1, 3), r.uniform(-14, 34)) for _ in range(46)]
        for t in ts:
            B, L = HD(500, 490, 250, 390, px), HD(500, 490, 250, 390, px)
            e = smooth(clamp(t / .35)) if on else 1 - smooth(clamp(t / .5)) if off else 1.0
            ph = t / T0
            burst = math.exp(-t * 5) if on else 0
            g = np.zeros_like(B.X)                                             # a glow along the whole of his back, first of all
            ok, u, d = B.path([ridge_of(i / 30) for i in range(31)], 60)
            c = sample('cloud', B.X / 170 + ph, B.Y / 150 + ph, 7)
            g = np.exp(-(np.abs(d) / 26) ** 1.4) * ok
            B.cover(g * sstep(.15, .55, c + .15) * e, DEEP * 1.1, .50)
            B.add(heat(g * (.22 + .5 * c) * e, GREEN))
            for q in TONGUES:
                p, w = tongue(q, ph)
                A = L if q[6] else B
                m = clamp(e * 1.6 - .6 * q[2])
                if m <= .02:
                    continue
                n = max(4, int(30 * (.35 + .65 * m)))
                ok_, u_, d_ = A.path(p[:n], float(w.max()) * 1.6 + 9)
                pw = np.interp(u_, np.linspace(0, 1, n), w[:n] * (.5 + .5 * m) * (1 + .5 * burst)).astype(np.float32) + 1e-3
                lk = sample('ridge', u_ * .8 - ph * q[3] + q[2], d_ / 40, int(q[2] * 9) + 1)
                v = np.abs(d_ + 3.2 * (lk - .4)) / pw
                f_ = np.clip((1.08 - v) * pw * A.k * .45 + .3, 0, 1) * ok_
                A.cover(f_ * m, DEEP * .8, .60)
                A.add(heat(f_ * m * ((1 - u_) ** 1.3 * (.55 + .9 * np.exp(-(v / .5) ** 2)) + .30 * (1 - u_) + .75 * np.exp(-((v - .92) / .14) ** 2) * (1 - .6 * u_)) * (.62 + .7 * lk + .9 * burst), GREEN))
                A.add(heat(np.exp(-np.maximum(np.abs(d_) - pw, 0) / 3.6) * ok_ * (1 - u_) * (.20 + .5 * burst) * m, GREEN))
            rho, th = np.hypot(B.X / 176, B.Y / 70), np.arctan2(B.Y / 70, B.X / 176) / TAU
            z = sample('ridge', th * 3 + ph, rho * .5, 4)
            for A, fr in ((B, False), (L, True)):                             # a ring of light on the floor, cut by three claws on either side
                half = (A.Y > 0) if fr else (A.Y <= 0)
                band = np.exp(-((rho - 1) * 70 / 2.0) ** 2) * (.35 + 1.0 * z) + .55 * np.exp(-((rho - .90) * 70 / 1.1) ** 2)
                A.add(heat(band * half * e * .95, GREEN))
                A.add(heat(np.exp(-((rho - 1) * 70 / 12) ** 2) * half * e * (.07 + .10 * z), GREEN))
            it = []
            for x, b, h, w, mm, y0 in mo:
                q = (b + ph * mm) % 1
                yy = y0 - h * q
                it.append((x + 5 * math.sin(q * 7 + x), yy, x + 5 * math.sin(q * 7.3 + x), yy - 3.0, w, math.sin(math.pi * q) * e))
            sparks(L, it[::2], GREEN, 1.4)
            sparks(B, it[1::2], GREEN, 1.4)
            if on:
                for i in range(2):
                    z = clamp((t - .06 * i) / .45)
                    if 0 < z < 1:
                        shock(B, 0, 0, 60 + 150 * out3(z), 22 * (1 - z) + 3, 1.6 * (1 - z), t, GREEN, .40, 6 + i)
            yield B, L
    return fn


# ------------------------------------------------------------------ ... and on every hero who heard it
def yoke(A, near, y, wide, e, alpha, t):
    """a heavy ring of dark jade round the ankles, gold at its joints, light in its grooves"""
    blend.put(A, 'jade-yoke', near, 0, y, wide, 0, alpha, .80)
    blend.put(A, 'jade-yoke', 10 + near, 0, y, wide, 0, alpha, .75 * e, only_light=True)


def dread(on, off):
    """origin = a hero's feet: the ring drops on him; as long as it lies there his strength runs down into the floor"""
    def fn(ts, px=1.5):
        r = random.Random(5)
        dr = [(r.uniform(-24, 24), r.random(), r.uniform(26, 46), r.uniform(.6, 1.5), r.randrange(1, 3), r.random() < .5) for _ in range(20)]
        db = Debris(9, 7, (40, 120), (1.0, 2.6), spread=26, grav=320)
        for t in ts:
            B, L = HD(150, 190, 75, 145, px), HD(150, 190, 75, 145, px)
            ph = t / T0
            fall = clamp(t / .16) if on else 1
            e = clamp(t / .10) if on else 1 - smooth(clamp(t / .4)) if off else 1.0
            y = -4 - (92 * (1 - fall ** 2.2)) + (2.5 * math.exp(-(t - .16) * 10) * math.sin((t - .16) * 40) if on and t > .16 else 0)
            rho = np.hypot(B.X / 38, (B.Y + 2) / 16)
            n = sample('cloud', B.X / 80 + ph, B.Y / 50, 5)
            B.cover(np.exp(-rho ** 3) * sstep(.1, .5, n + .2) * e * fall, DEEP * .5, .62)              # his shadow has turned green
            B.add(heat(np.exp(-((rho - 1.12) * 16 / 1.6) ** 2) * (.35 + .8 * sample('ridge', np.arctan2(B.Y / 16, B.X / 38) / TAU * 3 - ph, .3, 4)) * e * fall, GREEN))
            wide = 1 + (.10 * smooth(clamp(t / .4)) if off else 0)
            yoke(B, 0, y, wide, .7 + .3 * math.sin(TAU * ph), e, t)
            yoke(L, 1, y, wide, .7 + .3 * math.sin(TAU * ph), e, t)
            for A, fr in ((B, False), (L, True)):
                it = []
                for x, b, h, w, mm, f in dr:                                  # it runs down, never up
                    if f != fr:
                        continue
                    q = (b + ph * mm) % 1
                    yy = -8 - h * (1 - q)
                    it.append((x, yy - 9 * (1 - q) - 3, x, yy, w, math.sin(math.pi * q) * .8 * e * (fall if on else 1)))
                sparks(A, it, GREEN, 1.3)
            if on and t > .15:
                w = t - .15
                z = clamp(w / .30)
                shock(B, 0, 0, 24 + 36 * out3(z), 9 * (1 - z) + 1.5, 1.5 * (1 - z), t, GREEN, .42, 4)
                shards(L, db.at(w, 0, -2, 4, (.18, .30)), .8)
                L.add(heat(np.exp(-((L.X / 34) ** 2 + ((L.Y + 3) / 9) ** 2)) * .9 * math.exp(-w * 14), GREEN))
            yield B, L
    return fn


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
    'jade-pounce-crouch': job(crouch, 1.2, 20), 'jade-pounce-mark': job(mark, 1.2, 20), 'jade-pounce-trail': job(trail, .6, 24, split=False), 'jade-pounce-land': job(land, 1.5, 20),
    'jade-roar-gather': job(gather, 1.6, 15), 'jade-roar-call': job(call, 1.65, 20),
    'jade-fury-on': job(fury(True, False), .5, 24), 'jade-fury': job(fury(False, False), T0, 20), 'jade-fury-off': job(fury(False, True), .5, 20),
    'jade-dread-on': job(dread(True, False), .5, 24), 'jade-dread': job(dread(False, False), T0, 15), 'jade-dread-off': job(dread(False, True), .4, 20),
    'jade-struck': job(struck, .45, 28, split=False),
}
