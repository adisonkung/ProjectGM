"""Nyra S2 Amethyst Eruption — out of the rune (2026-12-12, kept) a dark stone swells up, splits, and falls open: a geode, banded like
agate, full of amethyst. Its crystals shoot out of the ground between the halves and go to light. Draft: stone and crystals in code."""
import math
import random

import numpy as np
from scipy.spatial import cKDTree

import kit
from extra import cover, window
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smooth, sparks, sstep
from sketch import crystal

VOID, PLUM, VIOLET, LILAC, PALE = hexc('0d0618'), hexc('3a1466'), hexc('8f3df0'), hexc('d9a4ff'), hexc('fbf0ff')
ARC = [(0, PLUM * 0), (.12, PLUM * .8), (.4, VIOLET * .65), (.8, VIOLET * 1.2 + LILAC * .25), (1.4, LILAC * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
AME = (PLUM * .75, VIOLET * .62 + PLUM * .3, PALE * .85)
STONE = hexc('3a3040')
F = 1 / 30
HIT = .05
RX, RY = 82, 40


class HD(kit.HD):
    burn = (.13, .10, .16)


_CELLS = np.random.default_rng(7)
PTS = np.concatenate([(_CELLS.normal(0, .30, (70, 2))), np.stack([np.cos(np.linspace(0, TAU, 30, endpoint=False)) * .62, np.sin(np.linspace(0, TAU, 30, endpoint=False)) * .62], 1) + _CELLS.normal(0, .02, (30, 2))])
TREE = cKDTree(PTS)
DIR = _CELLS.uniform(-1, 1, (len(PTS), 2))
LUM = _CELLS.uniform(0, 1, len(PTS))


def half(L, x, y, r, face, turn, side, e, gone, t):
    """one half of the geode with its cut face toward us. face 0..1 = how far it has fallen open; (x, y) = the middle of the face"""
    sq = .16 + .74 * face
    c, s = math.cos(turn), math.sin(turn)
    sl = window(L, (x - r * 1.5, y - r * 1.5), (x + r * 1.5, y + r * 1.5))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    X, Y = X * c + Y * s, -X * s + Y * c
    # the round back of the stone shows on the outer side
    bx = X - side * r * .30 * (1 - face * .55)
    ang = np.arctan2(Y, bx)
    lump = 1 + .13 * (sample('cloud', np.cos(ang) * .12 + .5 + side * .2, np.sin(ang) * .12 + .3, 4) - .5) * 2
    rb = np.hypot(bx / (.86 + .10 * face), Y) / (r * lump)
    al = np.clip((1 - rb) * r * L.k * .8 + .5, 0, 1)
    keep = 1.0 if gone <= 0 else sstep(gone * 1.2 - .12, gone * 1.2 + .05, sample('fine', L.X[sl] / 110, L.Y[sl] / 110, 5))
    h = np.sqrt(np.clip(1 - rb * rb, 0, 1))
    tx = sample('fine', X / 90, Y / 90, 6)
    lit = np.clip(.30 - .75 * Y / r * h - .20 * side * bx / r + .55 * (tx - .5), 0, 1.2)
    cover(L, sl, al * keep, VOID * .8 + STONE * (lit * 1.5 * (.5 + .7 * tx))[..., None])
    L.light[sl] += heat(np.clip(1 - h, 0, 1) ** 3 * al * keep * .22 * e, ARC)
    # the cut face
    u, v = X / (r * sq), Y / r
    a = np.arctan2(v, u)
    w = 1 + .10 * (sample('cloud', np.cos(a) * .13 + .2, np.sin(a) * .13 + side * .3, 8) - .5) * 2
    q = np.hypot(u, v) / (w * .93)
    fa = np.clip((1 - q) * r * sq * L.k * .9 + .5, 0, 1) * keep
    band = np.mod(q * 8.5 + .5 * sample('cloud', u * .15, v * .15, 9), 1)
    bi = np.floor(q * 8.5 + .5 * sample('cloud', u * .15, v * .15, 9))
    pick = np.mod(np.sin(bi * 12.99 + 1.3) * 437.5, 1)
    ag = (VOID * 1.4 + STONE * .5)[None, None] * (pick < .30)[..., None] + (LILAC * .30 + VIOLET * .16)[None, None] * ((pick >= .30) & (pick < .62))[..., None] + (PALE * .52)[None, None] * (pick >= .62)[..., None]
    ag = ag * (.55 + .6 * np.clip(.7 - v * .6, 0, 1))[..., None] * (.82 + .18 * np.cos(band * TAU))[..., None]
    crust = q > .90
    col = np.where(crust[..., None], VOID * .9 + STONE * .75 * tx[..., None], ag)
    d, i = TREE.query(np.stack([u.ravel() / .93, v.ravel() / .93], 1), k=2)
    i0, gap = i[:, 0].reshape(u.shape), (d[:, 1] - d[:, 0]).reshape(u.shape)
    rel = np.stack([u / .93, v / .93], -1) - PTS[i0]
    n = np.clip(.45 + 2.2 * (rel * DIR[i0]).sum(-1) + .5 * (LUM[i0] - .5) - .25 * v, 0, 1)
    core = q < .60
    depth = np.clip(q / .60, 0, 1)
    gem = VOID * .8 + (PLUM * .9 + VIOLET * .55) * (n * (.35 + .75 * depth))[..., None] + PALE * (n ** 6 * .8)[..., None]
    col = np.where(core[..., None], gem, col)
    cover(L, sl, fa, col.astype(np.float32))
    en = np.where(core, np.exp(-(gap / .035) ** 2) * .55 + n ** 5 * .9 + (1 - depth) ** 1.4 * (.9 + 1.0 * e) + .10, np.exp(-((q - .605) / .018) ** 2) * .8 + np.exp(-((q - .985) / .02) ** 2) * .35)
    L.light[sl] += heat(en * fa * (.45 + .75 * e), ARC)


def geode(ts, px=2.0):
    """origin = the middle of the area on the ground; the hit comes at t = HIT"""
    r = random.Random(9)
    big = [(-36, 86, 10, -.32), (-17, 132, 13.5, -.13), (8, 160, 16.5, .04), (28, 118, 12, .21), (45, 76, 9, .42), (-3, 84, 9, -.05), (18, 74, 8, .16)]
    small = [(a + r.uniform(-.1, .1), r.uniform(.45, .98), r.uniform(18, 40), r.uniform(3.6, 6.5), i) for i, a in enumerate(np.linspace(.1, TAU + .1, 22, endpoint=False))]
    bits = [(r.uniform(-46, 46), r.uniform(-136, -6), r.uniform(-190, 190), r.uniform(-240, 30), r.uniform(7, 19), r.uniform(2.4, 5), r.uniform(0, TAU), r.uniform(-10, 10), r.uniform(.24, .42), i) for i in range(34)]
    db = Debris(26, 5, (90, 340), (2, 6.5), spread=70, grav=560)
    sp = Spray(150, 6, (90, 480), (.18, .5), a=(-math.pi, 0), born=(.03, .09), grav=420, flat=1, spread=(50, 12))
    s2 = Spray(110, 9, (40, 260), (.2, .5), born=(.60, .70), grav=120, flat=.9, spread=(44, 50))
    for t in ts:
        B, L = HD(290, 270, 145, 212, px), HD(290, 270, 145, 212, px)
        rise = out3(clamp((t + .02) / .055))
        op = clamp((t - .035) / .13)
        op = 1 - (1 - op) ** 2.2 + .06 * math.sin(clamp((t - .16) / .12) * math.pi)
        hit = math.exp(-((t - HIT - .01) / .035) ** 2)
        br = smooth(prog(t, .46, .62))                                         # the crystals take light and break
        gone = smooth(prog(t, .60, .76))
        crumble = smooth(prog(t, .68, 1.02))
        e = .40 + 1.4 * hit + .95 * br * (1 - gone) + .08 * math.sin(t * 28)
        cracks(B, 0, 0, 104, out3(clamp((t + .01) / .12)) * (1 - smooth(prog(t, .74, .98))), (.7 + 1.2 * hit) * (1 - smooth(prog(t, .5, .95))), ARC, 4, 11, RY / RX)
        z = clamp((t - .02) / .36)
        if z > 0:
            shock(B, 0, 0, 44 + 78 * out3(z), 20 * (1 - z) + 2, 1.8 * (1 - z) ** 1.3, t, ARC, RY / RX, 3)
        g = np.exp(-(((B.X / RX) ** 2 + (B.Y / RY) ** 2)) * 1.0)
        B.add((g * .34 * e * (1 - gone))[..., None] * VIOLET)
        rays(B, 0, -26, 170, 1.25 * hit + .8 * math.exp(-((t - .60) / .05) ** 2), t, ARC, 5, inner=.16)
        # the two halves, falling away to either side
        for side in (-1, 1):
            x = side * (14 + 62 * op)
            y = 12 - 46 * rise + 16 * op + 14 * crumble
            half(B, x, y, 41 * (.55 + .45 * rise), op, side * (.10 + .50 * op), side, e, crumble, t)
        # crystals out of the ground between them
        for i, (x, h, w, ln) in enumerate(big):
            k = out3(clamp((t - .035 - .012 * (i % 4)) / .09))
            if k > 0 and gone < 1:
                crystal(B, (x * .8, 6), (x * .8 + ln * h, 6 - h * k), w, AME, ARC, t, i + 3, e * .85, 1, gone=gone, body=.97)
        for a, rr, h, w, i in sorted(small, key=lambda q: math.sin(q[0])):
            k = out3(clamp((t - .045 - .01 * (i % 5)) / .09))
            if k > 0 and gone < 1:
                x, y = math.cos(a) * RX * rr, math.sin(a) * RY * rr
                hh = h * (.62 if math.sin(a) > 0 else 1)
                crystal(L if math.sin(a) > .25 else B, (x, y + 3), (x + math.cos(a) * hh * .55, y - hh * k), w, AME, ARC, t, i + 20, e * .75, 1, gone=gone)
        if t > .56:
            for x, y, vx, vy, s, w, ph, om, lf, i in bits:
                q = (t - .58) / lf
                if 0 < q < 1:
                    d = t - .58
                    an = ph + om * d
                    c = np.array([math.cos(an), math.sin(an)]) * s * .5
                    X, Y = x + vx * d, y + vy * d + 380 * d * d
                    crystal(L, (X - c[0], Y - c[1]), (X + c[0], Y + c[1]), w * (1 - .4 * q), AME, ARC, t, i, 1.1, clamp((1 - q) * 3), .45)
        rocks(L, db.at(t, 0, 0, 16, (.55, .85), .4 * hit), .30, VIOLET * .9, (0, -20, 30), LILAC * .5, STONE * .6)
        flare(L, 0, -20, 150, 1.4 * hit + .7 * math.exp(-((t - .60) / .045) ** 2), ARC, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), ARC, 1.9)
        sparks(L, s2.at(t, 0, -52), ARC, 1.8)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'nyra-s2-geode': dict(fn=geode, ts=S(0, 32 * F), ms=1000 / 30, split=True)}
