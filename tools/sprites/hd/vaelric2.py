"""Vaelric S2 Hollow Requiem — three cuts are three chords. Behind the enemies the pipes of a black organ come up out of the ground, one
rank for every cut; on the last they all sound at once: red light stands up out of every pipe and rolls over the ground."""
import math

import numpy as np

import kit
from kit import Spray, blade, clamp, flare, heat, hexc, out3, prog, relit, sample, shock, smooth, sparks, sstep
from sketch import candle, lathe, solids, wall

INK, GORE, CRIM, ROSE, SILVER, PALE = hexc('08050a'), hexc('3c0410'), hexc('c30f28'), hexc('ff6a72'), hexc('b9b4c6'), hexc('fff2f2')
REQ = [(0, GORE * 0), (.12, GORE * 1.1), (.4, CRIM * .8), (.8, CRIM * 1.6), (1.4, CRIM * 2 + ROSE * 1.2), (2.6, PALE * 4.5), (4, PALE * 9)]
F = 1 / 30
CUTS = (0, .25, .50)
BASE = -30                                                                   # it stands behind the middle lane


class HD(kit.HD):
    burn = (.13, .08, .09)


PIPE = [(0, .86), (.012, 1.0), (.022, .90), (.76, .90), (.775, 1.0), (.785, .96), (.80, .84), (.985, .40), (1.0, .40)]
PN, PA = lathe(PIPE, (44, 560), 1.0)
# x, height, radius, which chord; the ranks fall from the towers to the middle and rise again
PIPES = [(s * (104 - 15 * i), 152 - 17 * i + 5 * (i == 0), 6.6 - .35 * i, k) for s, k in ((-1, 0), (1, 1)) for i in range(5)] + [(x, 178 - abs(x) * 1.35, 7.4 - abs(x) * .035, 2) for x in (-28, -14, 0, 14, 28)]


def rise(k, t):
    b = CUTS[k]
    u = clamp((t - b + .02) / .13)
    return 1 - (1 - u) ** 3 + .05 * math.sin(clamp((t - b - .09) / .12) * math.pi)


def tin(e, base):
    """old polished tin: a tall bright line on the left, a red one from the candles on the right"""
    def f(n, X, Y):
        w = sample('fine', X / 40, Y / 160, 3)
        hi = np.exp(-((n[..., 0] + .46) / .16) ** 2) * (.55 + .7 * w) + .16 * np.clip(-n[..., 0] + .2, 0, 1)
        lo = np.exp(-((n[..., 0] - .62) / .20) ** 2)
        up = np.clip(n[..., 2], 0, 1)
        q = np.clip((base - Y) / 150, 0, 1)
        return (INK * 1.5 + SILVER * (.035 + hi * (.30 + .35 * q) + up * .5)[..., None] + CRIM * (lo * (.32 + 1.1 * e) * (1 - .5 * q) + .05)[..., None]).astype(np.float32)
    return f


def organ(L, t):
    gone = smooth(prog(t, .86, 1.12))
    keep = lambda X, Y: (Y < BASE + 1.5) * (1 if gone <= 0 else sstep(gone * 1.2 - .12, gone * 1.2 + .05, sample('fine', X / 80, Y / 80, 5) * .75 + .25 * np.clip((Y - BASE) / -180, 0, 1)))
    ring = [math.exp(-((t - b - .02) / .07) ** 2) for b in CUTS]
    full = clamp((t - .50) / .05) * (1 - smooth(prog(t, .74, .98)))
    # the case: pointed gables of black iron behind the pipes
    for x, w, h, k in ((-74, 82, 118, 0), (74, 82, 118, 1), (0, 84, 152, 2)):
        r = rise(k, t)
        if r <= 0:
            continue
        a = w / 2
        poly = [(x - a, 0), (x + a, 0), (x + a, h * .62), (x + a * .55, h * .80), (x, h), (x - a * .55, h * .80), (x - a, h * .62)]
        solids(L, wall(poly, 0, 8, INK * 2.0), kcol=(1.0, .55, .60), amb=(.36, .30, .42), rim=CRIM * .9, mask=keep, seed=3 + k, shift=(0, BASE - 4 + (h + 40) * (1 - r)))
        for s in (-1, 1):
            q = [(x + s * a, 0), (x + s * (a + 4), 0), (x + s * (a + 4), h * .70), (x + s * (a + 1), h * .96), (x + s * (a - 2), h * .70)]
            solids(L, wall(q if s > 0 else q[::-1], -4, 8, INK * 3), kcol=(1.2, .7, .74), amb=(.42, .36, .5), rim=CRIM * 1.2, mask=keep, seed=9, shift=(0, BASE - 4 + (h + 40) * (1 - r)))
    for x, h, rad, k in sorted(PIPES, key=lambda q: -q[1]):
        r = rise(k, t)
        if r <= 0:
            continue
        y = BASE + (h + 30) * (1 - r)
        e = ring[k] + .55 * ring[min(2, k + 1)] * (k < 2) + full
        kx, sc = rad * 2 / 44, h / 560
        # relit keeps one scale: the sprite is drawn by its height, the width is squeezed
        relit(L, PN, PA, x + 1.4 * e * math.sin(t * 90 + x), y - h / 2, sc, 0, tin(e, BASE), 1.0, sx=kx / sc, mask=keep)
        m = keep(L.X, L.Y) * 1.0
        my = y - h * .235                                                    # the mouth
        for dy, w_, c in ((0, rad * .62, None),):
            slot = np.clip((w_ - np.abs(L.X - x)) * L.k * .7 + .5, 0, 1) * np.clip((3.4 + .8 * np.abs(L.X - x) / rad * 0 - np.abs(L.Y - my)) * L.k * .7 + .5, 0, 1) * m
            L.cover(slot, INK * .3)
            L.add(heat(slot * (.25 + 1.6 * e) + np.exp(-(((L.X - x) / (w_ + 1)) ** 2 + ((L.Y - my + 5.2) / .7) ** 2)) * m * (.45 + e), REQ))
        top = y - h
        if e > .02 and y < BASE + 30:                                         # what it sings
            up = 30 + 88 * min(1, e) * (.7 + .5 * math.sin(x * 3.1 + 1) ** 2)
            v = (top - L.Y) / up
            n = sample('ridge', (L.X - x) / 60 + k * .3, L.Y / 170 + t * 2.4, 4)
            col = np.exp(-((L.X - x) / (rad * (.55 + .7 * np.clip(v, 0, 1)))) ** 2) * (v > -.02) * np.clip(1 - v, 0, 1) ** 1.3
            L.add(heat(col * (.35 + 1.7 * n ** 2) * min(1.3, e) * (1 - gone), REQ))
    for x in (-116, -45, 45, 116):                                            # candles on the case
        k = 0 if x < -50 else 1 if x > 50 else 2
        r = rise(k, t)
        if r > .5 and gone < .6:
            candle(L, x, BASE - 58 + 60 * (1 - r), 8, (1 - gone) * (.8 + .5 * full), t, REQ, int(x))


def requiem(ts, px=2.0):
    """origin = the middle of the ground that is struck; the hits come at 0, .25 and .50"""
    sp = [Spray(60 + 40 * (k == 2), 5 + k, (90, 380), (.15, .42), born=(b, b + .04), grav=260, flat=.7, spread=(50, 30)) for k, b in enumerate(CUTS)]
    lines = [((-128, -74), (116, 26), 8, 7), ((122, -84), (-112, 34), 9, -8), ((-140, -26), (142, -30), 14, 26)]
    for t in ts:
        B, L = HD(330, 300, 165, 232, px), HD(330, 300, 165, 232, px)
        full = math.exp(-((t - .54) / .08) ** 2)
        end = 1 - smooth(prog(t, .86, 1.14))
        g = np.exp(-((B.X / 120) ** 2 + ((B.Y - BASE) / 34) ** 2))
        B.add((g * (.20 + .75 * full) * end * clamp(t / .08))[..., None] * CRIM)
        organ(B, t)
        for k, b in enumerate(CUTS):
            z = clamp((t - b) / (.34 + .10 * (k == 2)))
            if 0 < z < 1:
                shock(B, 0, BASE + 14, 40 + (70 + 50 * (k == 2)) * out3(z), 15 * (1 - z) + 2, (1.0 + .8 * (k == 2)) * (1 - z) ** 1.3, t, REQ, .42, 3 + k)
            p, q, w, bow = lines[k]
            u, c = clamp((t - b + .025) / .05), 1 - smooth(prog(t, b + .05, b + .24 + .06 * (k == 2)))
            if u > .4 and c > 0:
                r = tuple(a + (d - a) * u for a, d in zip(p, q))
                blade(L, p, r, w * c + .4, 1.6 * c, t + k, REQ, 4 + k, GORE * .5, bow)
            e = math.exp(-((t - b) / .035) ** 2) if t > b - .02 else 0
            flare(L, (12, -10, 0)[k], (-20, -24, -28)[k], 110 + 60 * (k == 2), 1.4 * e, REQ, (0, math.pi / 2))
            sparks(L, sp[k].at(t, 0, -24), REQ, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'vaelric-s2-requiem': dict(fn=requiem, ts=S(0, 35 * F), ms=1000 / 30, split=True)}
