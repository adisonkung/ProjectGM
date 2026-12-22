"""Elira S2 — wings. A pair of great white wings opens behind the ally, sweeps round and shuts in front like a shield; a small
sun seals them. The feathers let go when the first force of the blow would be over. Draft: feathers drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, shock, smooth, sparks
from sketch import feather, quill

DUSK, AZURE, GOLD, CREAM, PALE = hexc('2c3a5c'), hexc('86c6ff'), hexc('ffc95a'), hexc('fff0c4'), hexc('fffdf6')
HOLY = [(0, GOLD * 0), (.12, GOLD * .5), (.4, GOLD * .95), (.8, GOLD * 1.2 + CREAM * .5), (1.4, CREAM * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
SHUT = .32                                                                  # when the wings meet


class HD(kit.HD):
    burn = (.10, .10, .11)


def plan():
    """[(row, open (x, y, angle, length), shut (...), lag, seed)] of the right wing, far feathers first; angles in degrees, y down"""
    lerp = lambda a, b, k: a + (b - a) * k
    top = lambda k: (lerp(39, 3, k), -66 - 15 * math.sin(min(1, .18 + k * .95) * math.pi) ** .8)     # the folded arm, from the wrist to the breast
    out = []
    n = 10
    for i in range(n):                                                      # primaries: the long blades of the shield
        k = i / (n - 1)
        x, y = top(k * .9)
        out.append((0, (lerp(66, 44, k), lerp(-116, -110, k), lerp(-76, 16, k), lerp(68, 56, k)), (x, y + 6, lerp(103, 91, k), lerp(54, 86, k)), .05 * (1 - k), i))
    for i in range(9):                                                      # secondaries
        k = i / 8
        x, y = top(k * .95)
        out.append((1, (lerp(47, 5, k), lerp(-108, -62, k), lerp(20, 84, k), lerp(50, 34, k)), (x + 1, y + 3, lerp(101, 91, k), lerp(37, 60, k)), .04 * (1 - k), i + 20))
    for j, ln, sh in ((2, 32, 36), (3, 22, 22)):                              # coverts, two rows over the arm
        m = 11
        for i in range(m):
            k = i / (m - 1)
            x, y = top(k)
            out.append((j, (lerp(68, 5, k), lerp(-117, -58, k) - 12 * math.sin(k * math.pi), lerp(-34, 84, k), ln),
                        (x + 1.5, y + (1 if j == 2 else -1), lerp(100, 90, k), sh * lerp(.75, 1.1, k)), .03 * (1 - k), i + 40 * j))
    return out


PLAN = plan()
WHITE = [hexc(c) for c in ('b4c4ea', 'd6def6', 'f0f0fb', 'fffaf0')]


def wing(B, L, t, side, let):
    r = random.Random(3)
    born = clamp((t + .02) / .08)
    for lay, o, s, lag, seed in PLAN:
        f = smooth(clamp((t - .10 - lag) / (SHUT - .15)))
        breathe = 1.6 * math.sin(t * 7 + seed) * (1 - f) + .9 * math.sin(t * 6) * f
        x, y, an, ln = (a + (b - a) * f for a, b in zip(o, s))
        y -= 13 * math.sin(f * math.pi)                                       # they come round in an arc, wide of the body
        x += 16 * math.sin(f * math.pi)
        g = .25 + .75 * out3(born)
        x, y = x * g, -58 + (y + 58) * g
        q = prog(t, let + r.uniform(0, .16), let + r.uniform(.30, .42))         # letting go
        x += q * r.uniform(6, 34)
        y -= q * r.uniform(8, 46) - 0
        an += breathe + q * r.uniform(-50, 50)
        al = min(1, born * 1.3) * (1 - q ** 1.5)
        if al <= .02:
            continue
        a = math.radians(an)
        cx, cy = x + math.cos(a) * ln * .5, y + math.sin(a) * ln * .5
        C = L if f > .5 else B
        sh = quill(WHITE[lay] * (.80 + .14 * f), CREAM * .8, HOLY, (0, -46), 70, .50 + .9 * math.exp(-((t - SHUT) / .05) ** 2) + q * .8, .9)
        if side > 0:
            feather(C, cx, cy, ln, a, sh, al, .92)
        else:
            feather(C, -cx, cy, ln, math.pi - a, sh, al, .92, flip=True)


def guard(ts, px=2.0):
    """origin = the feet of the ally, t = 0 when the shield comes"""
    sp = Spray(70, 4, (40, 260), (.2, .55), born=(SHUT - .02, SHUT + .03), grav=70, spread=(10, 16))
    r = random.Random(8)
    mot = [(r.uniform(-44, 44), r.uniform(-110, 0), r.uniform(16, 50), r.uniform(.05, .95), r.uniform(.3, .5), r.uniform(.6, 1.4)) for _ in range(46)]
    for t in ts:
        B, L = HD(230, 220, 115, 186, px), HD(230, 220, 115, 186, px)
        end = 1 - smooth(prog(t, .98, 1.26))
        hit = math.exp(-((t - SHUT) / .05) ** 2)
        g = np.exp(-((B.X / 46) ** 2 + (B.Y / 16) ** 2))
        B.add((g * (.26 + .5 * hit) * end * clamp(t / .1))[..., None] * GOLD)
        rays(B, 0, -62, 116, (.45 * math.exp(-(t / .08) ** 2) + .42 * hit + .05) * end, t, HOLY, 3, inner=.3)
        z = clamp((t - SHUT) / .34)
        if z > 0:
            shock(B, 0, 0, 20 + 46 * out3(z), 10 * (1 - z) + 1.5, 1.3 * (1 - z) ** 1.3, t, HOLY, .36, 3)
        wing(B, L, t, -1, .82)
        wing(B, L, t, 1, .82)
        # the seal where they meet
        s = out3(clamp((t - SHUT + .03) / .08)) * (1 - smooth(prog(t, .76, .92)))
        if s > 0:
            y = -44
            rr, th = np.hypot(L.X, L.Y - y), np.arctan2(L.Y - y, L.X)
            R = 10.5 * (1.5 - .5 * s)
            star = np.abs(np.mod(th / TAU * 8, 1) - .5) * 2
            tip = R + 2.5 + 7.5 * star ** 2.2 * (.72 + .28 * (np.mod(np.floor(th / TAU * 8 + .0), 2)))
            m = np.exp(-((rr - R) / .85) ** 2) + np.exp(-((rr - R * .62) / .6) ** 2) * .7 + (rr < tip) * (rr > R) * .55 + np.exp(-(rr / 3.4) ** 2) * 1.2
            L.add(heat(m * s * (1.0 + .5 * hit), HOLY))
            flare(L, 0, y, 40 + 50 * hit, (.25 + .8 * hit) * s, HOLY, (0, math.pi / 2))
        for x, y, v, b, lf, z_ in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * q) ** 2) / (.95 * z_) ** 2)) * 1.6 * math.sin(math.pi * q), HOLY))
        sparks(L, sp.at(t, 0, -46), HOLY, 1.8)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'elira-s2-wings': dict(fn=guard, ts=S(0, 38 * F), ms=1000 / 30, split=True)}
