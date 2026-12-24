"""Goblin King, F7. Crown Quake — embers of the ground gather in his hammer; where it lands the earth itself puts on a crown: a ring of rock
spires with molten gold in their seams. Crimson Rally — a throne of thorns grows out of the ground behind him, a ruby takes fire at
its head, and at his shout the briars open like gates where his guard steps out."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, curve, fire, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep)

F = 1 / 30
FL = .46                                                                      # three lanes deep: the ground is seen steeply
GOLD, PALE, EMBER, COAL, RUBY, WINE = hexc('ffb43a'), hexc('fff0c8'), hexc('ff5a10'), hexc('140805'), hexc('ff1c38'), hexc('8c0620')
MOLTEN = [(0, EMBER * 0), (.10, hexc('6e1a04') * .6), (.30, EMBER * .6), (.62, EMBER * .8 + GOLD * .8), (1.1, GOLD * 2.4), (1.9, GOLD * 3.4 + PALE * 1.4), (3.2, PALE * 8)]
BLOOD = [(0, RUBY * 0), (.12, WINE * .7), (.36, RUBY * .7), (.75, RUBY * 1.7), (1.3, RUBY * 2.4 + GOLD * 1.1), (2.0, GOLD * 2 + PALE * 3), (3.2, PALE * 8)]
STONE = hexc('8f7c68') * .86
STEM, TIP = hexc('432018') * .80, hexc('f0b850') * .95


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
        sh = T.stone(STONE, under=EMBER * 2.6 * (.35 + 1.6 * hot) * out, foot=(0, 6), reach=46, stops=MOLTEN, glow=(.85 + 1.5 * hot) * out, seed=3)
        for a, h, w, sd, ln, lag, fp in sorted(CROWN, key=lambda c: math.sin(c[0])):
            u = (t - .02 - lag) / .15
            if u <= 0:
                continue
            up = clamp(u) ** .6 * (1 + .10 * math.sin(math.pi * clamp(u / 1.6)))
            A = B if math.sin(a) < .12 else L
            x, y = math.cos(a) * 104, math.sin(a) * 104 * FL + 4
            for q, dx, hh in ((0, -.75, .46), (1, .8, .38), (2, 0, 1)):     # two splinters lean on every spire
                s = T.spire(w * (1 if q == 2 else .62), h * hh, sd + 40 * q, .12 * (1 if ln > 0 else -1))
                T.stand(A, s, x + dx * w, y + (0 if q == 2 else 2), sh, lean=ln + (0 if q == 2 else .16 * (dx > 0) - .16 * (dx < 0)), up=min(1.06, up) * (1 - .25 * gone), gone=gone, seed=sd + q, flip=fp)
            if u < 2.2:                                                     # earth thrown up at its foot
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


def throne_at(B, t, up, e, gone=0.0, wave=0.0):
    """the back of the throne: braided briars spread like the rays of a sun, a ruby in gold where they meet"""
    cy = -84                                                                # the knot, behind his shoulders
    kw = dict(kcol=(1.6, 1.35, 1.15), amb=(.36, .30, .34), under=RUBY * 1.6 * e, foot=cy + 10, reach=90, stops=BLOOD, sap=.95 * e, run=t * .9, gone=gone, below=6)
    for sd in (-1, 1):                                                      # standards hang between the outer rays
        q = out3(clamp((up - .30) / .35))                                   # from a beam of wood with gilded ends
        if q > .05:
            bar = np.stack([sd * np.linspace(34, 34 + 78 * q, 16), cy - 24 + np.linspace(0, 17, 16) * q], 1)
            T.bark(B, bar, np.full(16, 3.4), STEM, seed=31 + sd, **kw)
            B.add(heat(np.exp(-((B.X - bar[-1, 0]) ** 2 + (B.Y - bar[-1, 1]) ** 2) / 14) * 1.3 * (1 - gone), MOLTEN))
        for j, (x0, y0, ln, w) in enumerate(((60, cy - 18, 92, 15), (92, cy - 11, 70, 11))):
            q = smooth(clamp((up - .45 - .08 * j) / .45))
            T.cloth(B, sd * x0, y0, w, ln, t, (hexc('24000a') * .6, hexc('b40e26') * .85, hexc('ff8070') * .6), 3 + j + sd, q, gone, stops=MOLTEN, hem=.55, lean=sd * .10)
    # two trunks from the ground up to the knot
    for sd in (-1, 1):
        n = 40
        q = clamp(up / .5)
        if q > .04:
            p = curve([(sd * 62, 10), (sd * 50, -26), (sd * 26, -58), (sd * 6, cy)], n)[:max(5, int(n * q))]
            tp = np.linspace(1, .72, n)[:len(p)] * np.minimum(1, (len(p) - np.arange(len(p))) / 7)
            T.braid(B, p, 12, 3, 1.3 * sd * len(p) / n, STEM, taper=tp, seed=7 + sd, size=.66, **kw)
    for a, ln, w, bow, sd, lag, gold in sorted(FAN, key=lambda f: -abs(f[0])):
        q = out3(clamp((up - .34 - lag) / .46))
        if q < .04:
            continue
        ln = ln * q * (1 + wave * .05)
        c, z = math.sin(a), -math.cos(a)
        nx, ny = -z, c
        pts = curve([(0, cy + 8), (c * ln * .34 + nx * bow * .5, cy + z * ln * .34 + ny * bow * .5), (c * ln * .7 + nx * bow * .6, cy + z * ln * .7 + ny * bow * .6), (c * ln, cy + z * ln)], 34)
        if gold:
            T.braid(B, pts, w * 1.15, 2, 2.2, STEM, taper=np.linspace(1, .34, 34), seed=sd, size=.72, **kw)
        else:
            T.briar(B, pts, np.linspace(w * .62, .9, 34), STEM, TIP, seed=sd, every=15, size=11, grow=q, **kw)
        if gold and gone < .5:                                              # the points of the crown
            from sketch import crystal
            crystal(B, pts[-4], pts[-1] + np.array([c, z]) * 19 * q, 5.6, (hexc('4a2606') * .6, hexc('d99a34') * .95, hexc('fff0c0') * .9), MOLTEN, t, sd, .5 + .5 * e, 1 - gone * 2, cut=.34)
    for r0, lag in ((52, .30), (88, .42)):                                  # hoops of briar weave the rays together
        q = smooth(clamp((up - lag - .2) / .35))
        if q > .05:
            aa = np.linspace(-1.12, 1.12, 46) * q
            rr = r0 * (1 + .05 * np.sin(aa * 9 + r0))
            T.briar(B, np.stack([np.sin(aa) * rr, cy - np.cos(aa) * rr], 1), np.full(46, 2.5) * np.minimum(1, np.minimum(np.arange(46), np.arange(46)[::-1]) / 5 + .2), STEM, TIP, seed=int(r0), every=12, size=8, grow=q, **kw)
    # the ruby
    g = smooth(clamp((up - .5) / .4)) * (1 - gone)
    if g > .02:
        from sketch import crystal
        for i in range(10):
            a = TAU * i / 10 + .3
            crystal(B, (math.cos(a) * 9, cy + math.sin(a) * 9), (math.cos(a) * 21 * g, cy + math.sin(a) * 21 * g), 4.4, (hexc('4a2606') * .6, hexc('d99a34') * .95, hexc('fff0c0') * .9), MOLTEN, t, i, .5, g, cut=.45)
        rho = np.hypot(B.X, (B.Y - cy)) / (13.5 * g)
        th = np.arctan2(B.Y - cy, B.X)
        fc = .5 + .5 * np.cos(np.floor(th / TAU * 8 + .5) * 2.4 + (rho > .55) * 1.7)
        B.cover(np.clip((1 - rho) * 13 * g, 0, 1), hexc('3a0010') * .5 + hexc('e0102c') * (.25 + .9 * fc)[..., None])
        B.add(heat(np.clip((1 - rho) * 13 * g, 0, 1) * (np.exp(-(((B.X + 4) ** 2 + (B.Y - cy + 4) ** 2) / 14)) * 1.8 + .45 * e * fc), BLOOD))
        B.add(heat(np.exp(-(rho / 2.6) ** 2) * .50 * e * g, BLOOD))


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
        throne_at(B, 2 + t, 1, 1 + 1.2 * hit, gone, hit)
        for b, s in ((0, 1), (.10, .6)):
            u = (t - b) / .55
            if 0 < u < 1:
                shock(B, 0, 6, 40 + 170 * out3(u), 18 * (1 - u) + 2, 1.9 * s * (1 - u) ** 1.4, t, BLOOD, FL, 4)
        flare(B, 0, -84, 230, 1.9 * hit, BLOOD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -90), BLOOD, 1.7 * clamp(t * 8))
        yield B, L


_r = random.Random(23)
GATE = [(TAU * (i + .5) / 9 + _r.uniform(-.15, .15), _r.uniform(54, 74), _r.uniform(3.4, 4.6), 70 + i, _r.uniform(0, .05)) for i in range(9)]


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
        for a, h, w, sd, lag in sorted(GATE, key=lambda g: math.sin(g[0])):
            q = clamp((t - lag) / .20)
            if q <= .05:
                continue
            c, s = math.cos(a), math.sin(a)
            A = B if s < 0 else L
            n = 30
            k = np.linspace(0, 1, n)
            r0 = 27
            swing = -.95 * (1 - opn) + 1.5 * opn                            # in over the middle, then out and down
            rr = r0 + h * .42 * (np.sin(k * 1.9) * (.5 + swing * k))
            zz = h * (np.sin(k * (1.45 + .85 * opn)) / math.sin(min(1.45 + .85 * opn, math.pi / 2)))
            pts = np.stack([c * rr + 5 * np.sin(k * 5 + sd), s * rr * FL - zz], 1)[:max(4, int(n * out3(q)))]
            ww = np.linspace(w, .8, n)[:len(pts)] * np.minimum(1, (len(pts) - np.arange(len(pts))) / 5)
            T.briar(A, pts, ww, STEM, TIP, seed=sd, every=11, size=8.5, grow=clamp(q * 1.2), below=s * r0 * FL + 5, kcol=(1.6, 1.35, 1.15), amb=(.36, .30, .34), under=RUBY * 2.0 * (e + .2), foot=0, reach=60, stops=BLOOD, sap=.8 * (1 - gone), run=t * 2, gone=gone)
        shock(L, 0, 0, 20 + 60 * out3(clamp(t / .35)), 10, 1.4 * (1 - clamp(t / .35)) ** 1.3, t, BLOOD, FL, 4)
        kit.rocks(L, db.at(t, 0, 0, 5, fade=(.45, .7)), .5, RUBY, (0, 0, 30), albedo=(.16, .12, .10))
        sparks(L, sp.at(t, 0, 0, floor=14), BLOOD, 1.8)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'goblin-king-quake-charge': dict(fn=quake_charge, ts=S(0, 1.35, 1.35 / 40), ms=1350 / 40, split=True),
    'goblin-king-quake': dict(fn=quake, ts=S(0, 44 * F), ms=1000 / 30, split=True),
    'goblin-king-throne': dict(fn=throne, ts=S(0, 2, 1 / 24), ms=1000 / 24, split=True),
    'goblin-king-decree': dict(fn=decree, ts=S(0, 27 * F), ms=1000 / 30, split=True),
    'goblin-king-gate': dict(fn=gate, ts=S(0, 26 * F), ms=1000 / 30, split=True),
}
