"""Goblin King, F7. Crown Quake — embers of the ground gather in his hammer; where it lands the earth itself puts on a crown: a ring of rock
spires with molten gold in their seams. Crimson Rally — a throne of thorns grows out of the ground behind him, a ruby takes fire at
its head, and at his shout the briars open like gates where his guard steps out.

Rock, throne, standards and briars are Blender models (b_crown.py) laid into the light drawn here."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import burnt, lay, shine
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

F = 1 / 30
FL = .46                                                                      # three lanes deep: the ground is seen steeply
GOLD, PALE, EMBER, COAL, RUBY, WINE = hexc('ffb43a'), hexc('fff0c8'), hexc('ff5a10'), hexc('140805'), hexc('ff1c38'), hexc('8c0620')
MOLTEN = [(0, EMBER * 0), (.10, hexc('6e1a04') * .6), (.30, EMBER * .6), (.62, EMBER * .8 + GOLD * .8), (1.1, GOLD * 2.4), (1.9, GOLD * 3.4 + PALE * 1.4), (3.2, PALE * 8)]
BLOOD = [(0, RUBY * 0), (.12, WINE * .7), (.36, RUBY * .7), (.75, RUBY * 1.7), (1.3, RUBY * 2.4 + GOLD * 1.1), (2.0, GOLD * 2 + PALE * 3), (3.2, PALE * 8)]
UP = math.sqrt(1 - FL * FL)


class HD(kit.HD):
    burn = (.18, .11, .03)


# ------------------------------------------------------------------ Crown Quake
def hammer(t):
    """where the head of his hammer is during the cast"""
    return (54, -36) if t < .405 else (12, -122)


def quake_charge(ts, px=1.5):
    """origin = his feet, 1.35 s"""
    r = random.Random(3)
    em = [(r.uniform(-120, 120), r.uniform(-18, 26), r.uniform(.0, 1.0), r.uniform(.26, .44), r.uniform(-60, 60), r.uniform(.5, 1.2)) for _ in range(150)]
    st = [(r.uniform(-96, 120), r.uniform(-14, 24), r.uniform(14, 60), r.uniform(.25, .9), r.uniform(1.6, 4.4), r.randrange(6), r.random(), r.uniform(-.5, .5)) for _ in range(26)]

    def feed(f, t):
        hx, hy = hammer(t)
        if t > .30:
            q = np.exp(-(((f.X - hx) / 13) ** 2 + ((f.Y - hy) / 12) ** 2))
            f.splat(q, .5, 1.0 + .5 * t, None, None)
    sim = Sim(Fluid(200, 220, 90, 200, 1.4, 12, 230, 3.4, 2.6, 4, churn=300), feed)
    for t in ts:
        B, L = HD(320, 250, 160, 205, px), HD(320, 250, 160, 205, px)
        k = smooth(clamp(t / 1.1))
        hx, hy = hammer(t)
        if .33 < t < .47:                                                   # lifting it
            u = smooth(prog(t, .33, .47))
            hx, hy = 54 + (12 - 54) * u + 34 * math.sin(math.pi * u), -36 - 86 * u
        cracks(B, 0, 4, 135, out3(k), .55 * k, MOLTEN, 5, 9, FL, dark=k, width=3.6)
        B.add((np.exp(-((B.X / 110) ** 2 + ((B.Y - 4) / (110 * FL)) ** 2)) * .30 * k)[..., None] * EMBER)
        for z in (.45, .85, 1.18):                                          # the ground shivers with every breath he takes
            u = (t - z) / .34
            if 0 < u < 1:
                shock(B, 0, 4, 140 * (1 - .8 * out3(u)), 12, .8 * math.sin(math.pi * u), t, MOLTEN, FL, 3)
        kit.rocks(L, [(x, y - v * max(0, t - b) ** 1.4, s, kd, (po + sp * t) % 1, clamp((t - b) / .1), .5 * k) for x, y, v, b, s, kd, po, sp in st if t > b], .5, GOLD, (0, 0, 40), albedo=(.16, .13, .10))
        it = []
        for x, y, b, lf, bend, w in em:                                     # embers run up into the hammer
            z = (t - b) / lf
            if 0 < z < 1:
                p = lambda q: (x + (hx - x) * q ** 1.7 + bend * math.sin(math.pi * q) * .6, y + (hy - y) * q ** 1.15)
                it.append((*p(max(0, z - .10)), *p(z), w, math.sin(math.pi * z) ** .5))
        sparks(L, it, MOLTEN, 1.5)
        fl = sim.to(t)
        rho = np.hypot(L.X - hx, L.Y - hy)
        open_ = 1 - .72 * np.exp(-(rho / 14) ** 4)                           # the iron head shows inside the fire
        fire(L, fl, MOLTEN, 1.05 * k, t, side=open_)
        B.add(heat(np.exp(-(np.hypot(B.X - hx, B.Y - hy) / (24 + 14 * k)) ** 2) * (.30 + .75 * k), MOLTEN))
        L.add(heat(np.exp(-(np.abs(L.X - hx - 2) + np.abs(L.Y - hy)) / 3.2) * 1.7 * k, MOLTEN))
        if t > .9:
            flare(L, hx, hy, 90 * prog(t, .9, 1.3), .9, MOLTEN, (0.0, math.pi / 2, .7))
        yield B, L


_r = random.Random(11)
CROWN = []                                                                    # angle, height, half width, seed, lean, lag, flip
for _i in range(12):
    _a = TAU * (_i + .5) / 12 + math.pi / 2
    _back = -math.sin(_a)                                                     # 1 = far side
    _tall = _i % 2 == 0
    _far = _back > -.05
    CROWN.append((_a, ((128 if _tall else 80) if _far else (56 if _tall else 38)) * _r.uniform(.94, 1.06), (25 if _tall else 19) * (1 if _far else .82), 20 + _i, .34 * math.cos(_a) + _r.uniform(-.03, .03),
                  _r.uniform(0, .05) + .03 * abs(math.cos(_a)), _i % 3 == 0))


CROWNBOX = (400, 290, 200, 205)
CROWN_POSES = [i / 15 for i in range(16)]


def quake(ts, px=1.25):
    """origin = the middle of the 3 x 3 cells in front of him; the hammer lands 26 px behind it"""
    hx, hy = -26, 2
    db = Debris(84, 6, (120, 380), (2, 7), spread=150, grav=470, born=(0, .10))
    dst = T.Dust(46, 5, 96, 95, (13, 25), (.55, 1.0), FL)
    sp = Spray(190, 7, (120, 520), (.2, .6), a=(-math.pi - .05, .05), born=(0, .05), grav=360, flat=.95)
    for t in ts:
        B, L = HD(400, 290, 200, 205, px), HD(400, 290, 200, 205, px)
        hit = math.exp(-(t / .055) ** 2)
        hot = math.exp(-t * 2.1)
        gone = smooth(prog(t, .98, 1.42))
        out = 1 - gone
        run = out3(clamp(t / .14))
        # the floor inside the crown: split earth, gold welling up
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        B.cover(sstep(118 * run, 92 * run, rho + 26 * (sample('cloud', th * 3, rho / 160, 2) - .5)) * .82 * out, COAL * 1.4 + hexc('3a2415') * .5 * sample('fine', B.X / 90, B.Y / 50, 4)[..., None])
        cracks(B, 0, 0, 122, run * 1.1, (.55 + 1.9 * hot) * out, MOLTEN, 8, 13, FL, dark=.9 * out, width=4.2)
        n = sample('ridge', B.X / 120 + .1 * t, B.Y / 70, 6)
        B.add(heat(np.exp(-(rho / 66) ** 2) * (.25 + 1.0 * n) * (hot * 1.5 + .22) * out, MOLTEN))
        rays(B, 0, -6, 190, 1.5 * hit + .55 * hot * math.exp(-t * 3), t, MOLTEN, 5, flat=.9, inner=.06)
        T.puffs(B, dst.at(t, front=False), hexc('c8ab84') * .95)
        # the crown: out of the ground with the blow, back into it at the end
        p = clamp(t / .25) if t < .9 else 1 - .55 * gone
        left = 1 - smooth(prog(t, 1.30, 1.46))
        for A, half in ((B, 'king-crown-far'), (L, 'king-crown-near')):
            lay(A, half, p, left, dy=30 * gone ** 2)
            shine(A, half, 10 + p, (.55 + 1.5 * hot) * out)
        for a, h, w, sd, ln, lag, fp in CROWN:                              # light and earth thrown up at the foot of every point
            u = (t - .02 - lag) / .15
            if u > 0:
                x, y = math.cos(a) * 104, math.sin(a) * 104 * FL + 4
                L.add(heat(np.exp(-(((L.X - x) / 15) ** 2 + ((L.Y - y) / 7) ** 2)) * 1.0 * math.exp(-u * 1.3), MOLTEN))
        T.puffs(L, dst.at(t, front=True, alpha=.7), hexc('c8ab84') * .95)
        for b, s in ((0, 1.0), (.07, .7), (.16, .4)):
            z = clamp((t - b) / .5)
            if 0 < z < 1:
                shock(L, 0, 0, 24 + 152 * out3(z), 20 * (1 - z) + 2, 2.0 * s * (1 - z) ** 1.5, t, MOLTEN, FL, 3)
        if t < .5:                                                          # a column of light in the middle of it
            e = math.exp(-t * 7)
            v = np.abs(L.X) / (34 * (1 + 1.6 * t))
            m = sample('ridge', L.X / 90, L.Y / 190 + t * 2.2, 4)
            L.add(heat(np.exp(-v ** 2) * np.clip(1 + L.Y / 185, 0, 1) ** .8 * sstep(16, 0, L.Y) * (.35 + 1.5 * m) * e * 1.7, MOLTEN))
        flare(L, hx, hy - 4, 190, 2.0 * hit, MOLTEN, (0, math.pi / 2))
        kit.rocks(L, db.at(t, -6, 0, 10, fade=(.7, 1.1), glow=.8 * hot), .5, GOLD * 1.3, (0, -6, 36), albedo=(.16, .13, .10))
        sparks(L, sp.at(t, -4, 0, floor=34), MOLTEN, 2.0)
        yield B, L


# ------------------------------------------------------------------ Crimson Rally
FAN = []                                                                      # angle from upright, length, width, bow, seed, lag, gold
for _i in range(11):
    _a = (_i - 5) / 5
    FAN.append((_a * 1.18, 142 - 44 * abs(_a) ** 1.4 - (16 if _i % 2 else 0), 7.0 - 2.4 * abs(_a), _a * 26 + (8 if _i % 2 else -8), 50 + _i, .04 + .16 * abs(_a), _i % 2 == 0))


THRONEBOX = (420, 300, 210, 256)
THRONE_POSES = [(i + .5) / 25 for i in range(25)] + [1.0]
BANNER_POSES = [.45 + (i + .5) / 24 for i in range(13)] + [10 + i / 24 for i in range(24)]


def throne_at(B, t, up, e, gone=0.0):
    """the back of the throne, grown as far as up, with the light of its ruby; gone: it burns from the points down"""
    n = .55 * sample('fine', B.X / 90, B.Y / 90, 4) + .45 * np.clip((B.Y + 240) / 250, 0, 1)
    burnt(B, 'king-banners', up if up < 1 else 10 + (t - 1.05) % 1, n, clamp(gone * 1.25) if up > .45 else 1, BLOOD)
    if up > .02:
        burnt(B, 'king-throne', up, n, gone, BLOOD)
    g = smooth(clamp((up - .5) / .4)) * (1 - gone)
    if g > .02:
        q = np.hypot(B.X, B.Y + 78)
        B.add(heat((np.exp(-(q / 34) ** 2) * .42 + np.exp(-(q / 11) ** 2) * .55) * e * g, BLOOD))
        flare(B, 0, -78, 58 + 26 * e, .55 * e * g, BLOOD, (0.0, math.pi / 2))


def throne(ts, px=1.25):
    """origin = his feet, 2 s: it has grown by 1.1 s, and the light in it climbs until he shouts"""
    r = random.Random(5)
    em = [(r.uniform(-130, 130), r.uniform(-10, 14), r.uniform(.2, 1.7), r.uniform(.5, .9), r.uniform(80, 210), r.uniform(.35, .9), r.uniform(0, 6)) for _ in range(90)]
    for t in ts:
        B, L = HD(420, 300, 210, 256, px), HD(420, 300, 210, 256, px)
        up = clamp(t / 1.05)
        e = .25 + .75 * smooth(clamp((t - .7) / 1.1)) + .10 * math.sin(t * 17)
        k = smooth(clamp(t / .6))
        cracks(B, 0, 6, 120, out3(k), .9 * k, BLOOD, 4, 10, FL, dark=k, width=3.2)
        rays(B, 0, -84, 235, .62 * smooth(clamp((t - .8) / .9)), t * .35, BLOOD, 6, inner=.10, n=1.3)
        B.add((np.exp(-((B.X / 150) ** 2 + ((B.Y + 92) / 120) ** 2)) * .30 * smooth(clamp((t - .5) / 1.0)))[..., None] * WINE)
        throne_at(B, t, up, e)
        for z in (1.02, 1.42, 1.80):                                        # he calls; the air beats
            u = (t - z) / .42
            if 0 < u < 1:
                shock(B, 0, 6, 40 + 130 * out3(u), 12, .95 * (1 - u) ** 1.3, t, BLOOD, FL, 4)
        it = []
        for x, y, b, lf, v, w, ph in em:
            z = (t - b) / lf
            if 0 < z < 1:
                p = lambda q: (x + 7 * math.sin(q * 6 + ph), y - v * q * lf)
                it.append((*p(max(0, z - .05)), *p(z), w, math.sin(math.pi * z) * .9))
        sparks(L, it, BLOOD, 1.3)
        yield B, L


def decree(ts, px=1.25):
    """origin = his feet, from the shout on: the ruby bursts into light, the throne burns off as embers"""
    sp = Spray(150, 8, (60, 300), (.35, .9), born=(0, .25), grav=-40, flat=1, spread=(110, 60))
    for t in ts:
        B, L = HD(420, 300, 210, 256, px), HD(420, 300, 210, 256, px)
        hit = math.exp(-(t / .07) ** 2)
        gone = smooth(prog(t, .22, .86))
        out = 1 - gone
        rays(B, 0, -84, 260, (.62 + 1.5 * hit) * out, .7 + t * .35, BLOOD, 6, inner=.08, n=1.3)
        B.add((np.exp(-((B.X / 150) ** 2 + ((B.Y + 92) / 120) ** 2)) * .30 * out)[..., None] * WINE)
        cracks(B, 0, 6, 120, 1, .9 * out, BLOOD, 4, 10, FL, dark=out, width=3.2)
        throne_at(B, 2 + t, 1, 1 + 1.2 * hit, gone)
        for b, s in ((0, 1), (.10, .6)):
            u = (t - b) / .55
            if 0 < u < 1:
                shock(B, 0, 6, 40 + 170 * out3(u), 18 * (1 - u) + 2, 1.9 * s * (1 - u) ** 1.4, t, BLOOD, FL, 4)
        flare(B, 0, -84, 230, 1.9 * hit, BLOOD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -90), BLOOD, 1.7 * clamp(t * 8))
        yield B, L


_r = random.Random(23)
GATE = [(TAU * (i + .5) / 9 + _r.uniform(-.15, .15), _r.uniform(54, 74), _r.uniform(3.4, 4.6), 70 + i, _r.uniform(0, .05)) for i in range(9)]


GATEBOX = (200, 190, 100, 150)


def gate_state(t):
    return smooth(prog(t, .20, .48)), smooth(prog(t, .55, .85))


def briar3(a, h, w, sd, lag, t):
    """one briar of the gate in the round: points of the world, radii. It shoots up over the cell like a bud, then folds open"""
    opn, gone = gate_state(t)
    q = clamp((t - lag) / .20)
    n = 44
    k = np.linspace(0, 1, n) * max(out3(q), .02)
    swing = -.95 * (1 - opn) + 1.5 * opn                                    # in over the middle, then out and down
    rr = 27 + h * .42 * (np.sin(k * 1.9) * (.5 + swing * k))
    e = 1.45 + .85 * opn
    zz = h * 1.12 * np.sin(k * e) / math.sin(min(e, math.pi / 2)) * (1 - .9 * gone) - 5
    c, s = math.cos(a), math.sin(a)
    P = np.stack([c * rr + 5 * np.sin(k * 5 + sd), -s * rr, zz / UP], 1)
    return P, (w * (1 - k) ** .8 + .7) * np.minimum(1, (n - np.arange(n)) / 6) * (q > .02) * (1 - gone) ** .5


def gate(ts, px=1.5):
    """origin = the cell a guard steps out of (at .32 s): briars shoot up closed like a bud, then fold open"""
    sp = Spray(60, 4, (60, 260), (.2, .5), a=(-math.pi - .1, .1), born=(0, .06), grav=300)
    db = Debris(20, 9, (70, 210), (1.4, 4), spread=30, grav=430)
    for t in ts:
        B, L = HD(200, 190, 100, 150, px), HD(200, 190, 100, 150, px)
        up = out3(clamp(t / .20))
        opn = smooth(prog(t, .20, .48))
        gone = smooth(prog(t, .55, .85))
        e = math.exp(-(max(0, t - .16) / .22) ** 2) * clamp(t / .1)
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        B.cover(sstep(46 * up, 34 * up, rho + 14 * (sample('cloud', th * 3, rho / 90, 2) - .5)) * .8 * (1 - gone), COAL)
        cracks(B, 0, 0, 58, up, 1.3 * (1 - gone), BLOOD, 6, 9, FL, dark=1 - gone, width=2.6)
        v = np.abs(B.X) / (20 + 10 * opn)
        m = sample('ridge', B.X / 70, B.Y / 150 + t * 2.4, 4)
        B.add(heat(np.exp(-v ** 2) * np.clip(1 + B.Y / 132, 0, 1) * sstep(12, 0, B.Y) * (.45 + 1.4 * m) * e * 1.9, BLOOD))
        n = .7 * sample('fine', B.X / 70, B.Y / 70, 4) + .3 * np.clip((B.Y + 130) / 140, 0, 1)
        burnt(B, 'king-gate-far', t, n, gone * .9, BLOOD, rim=1.0)
        burnt(L, 'king-gate-near', t, n, gone * .9, BLOOD, rim=1.0)
        shock(L, 0, 0, 20 + 60 * out3(clamp(t / .35)), 10, 1.4 * (1 - clamp(t / .35)) ** 1.3, t, BLOOD, FL, 4)
        kit.rocks(L, db.at(t, 0, 0, 5, fade=(.45, .7)), .5, RUBY, (0, 0, 30), albedo=(.16, .12, .10))
        sparks(L, sp.at(t, 0, 0, floor=14), BLOOD, 1.8)
        yield B, L


JOBS = {
    'goblin-king-quake-charge': T.job(quake_charge, 1.35, 24),
    'goblin-king-quake': T.job(quake, 44 * F, 24),
    'goblin-king-throne': T.job(throne, 2, 20),
    'goblin-king-decree': T.job(decree, 27 * F, 24),
    'goblin-king-gate': T.job(gate, 26 * F, 24),
}
