"""Lysa S1 Mend — a laurel of gold leaf winds up round the ally with the light of the prayer below it, closes over the head
as a crown and lets its leaves go. The laurel comes from Blender (b_flora.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

INK, FOREST, JADE, MINT, PALE = hexc('02120b'), hexc('0b5a38'), hexc('27d98a'), hexc('b6ffd9'), hexc('fffdee')
BRONZE, GOLD, SUN = hexc('6a4310'), hexc('e2a63a'), hexc('fff0b8')
PRAYER = [(0, FOREST * 0), (.12, FOREST * .8), (.4, JADE * .7), (.8, JADE * 1.3 + MINT * .3), (1.4, MINT * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
GILT = [(0, BRONZE * 0), (.3, GOLD * .6), (.8, GOLD * 1.6), (1.5, SUN * 3), (3, PALE * 8)]
F = 1 / 30


class HD(kit.HD):
    burn = (.12, .12, .08)


def cast(ts, px=2.0):
    """origin = the crystal on her staff; released at .16"""
    rng = random.Random(5)
    ml = [(rng.uniform(0, TAU), rng.uniform(26, 52), rng.uniform(0, .4), rng.uniform(.4, .6), rng.uniform(1.4, 2.6)) for _ in range(20)]
    for t in ts:
        L = HD(*STAFF, px)
        u, after = clamp(t / .16), max(0, t - .16)
        e = 1 - smooth(prog(after, .02, .26))
        L.add((np.exp(-((L.X ** 2 + L.Y ** 2) / 30 ** 2)) * .26 * u * e)[..., None] * JADE)
        if after == 0:
            for a, r, b, lf, sw in ml:
                v = (u - b) / lf
                if 0 < v < 1:
                    q = np.linspace(0, .22, 10)
                    d = r * (1 - np.clip(v - q, 0, 1)) ** 1.4
                    p = np.stack([np.cos(a + sw * (v - q)) * d, np.sin(a + sw * (v - q)) * d], 1)
                    L.add(heat(L.streaks([(*p[i], *p[i + 1], 1.3 * (1 - i / 10), math.sin(math.pi * v) * (1 - i / 10)) for i in range(9)]) * 2, PRAYER))
        blend.lay(L, 'lysa-staff-wreath', t, 1, 1.1 + .5 * u)                 # a small wreath opens on it
        z = clamp(after / .22)
        if after > 0:
            shock(L, 0, 0, 12 + 34 * out3(z), 8 * (1 - z) + 1.2, 1.4 * (1 - z) ** 1.4, t, PRAYER, 1.0, 3)
        flare(L, 0, 0, 44 + 44 * u, (.6 + 1.7 * u ** 2) * e ** 2, PRAYER, (0, math.pi / 2))
        yield L


BOX, STAFF = (150, 210, 75, 176), (130, 130, 65, 65)
_r = random.Random(9)
FLY = [(_r.uniform(0, TAU), _r.uniform(16, 44), _r.uniform(-34, -4), _r.uniform(-6, 6), _r.uniform(0, 6), _r.uniform(.8, 1.2), _r.uniform(0, .10)) for _ in range(34)]


def wreath(t):
    """height (canvas), radius, turn, time since the leaves let go, light: shared with the Blender scene"""
    y = -8 - 92 * smooth(clamp(t / .46))
    r = 33 * out3(clamp(t / .10)) * (1 - .36 * smooth(prog(t, .34, .52)))
    spin = 1.2 + 7.5 * (1 - (1 - clamp(t / .62)) ** 2) / 1.6
    return y, r, spin, max(0, t - .60), 1 + 1.8 * math.exp(-(t / .05) ** 2) + 1.5 * math.exp(-((t - .50) / .06) ** 2)


def mend(ts, px=2.0):
    """origin = the ally's feet, t = 0 as the heal lands. back / front of the wreath either side of the ally"""
    rng = random.Random(9)
    mt = [(rng.uniform(-30, 30), rng.uniform(-60, 0), rng.uniform(30, 86), rng.uniform(0, .5), rng.uniform(.35, .6), rng.uniform(.5, 1.3), rng.uniform(0, 6)) for _ in range(48)]
    dust = Spray(60, 5, (20, 120), (.20, .36), a=(-math.pi, 0), size=(.3, .8), spread=(22, 6), grav=60, flat=1)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        y, r, spin, free, e = wreath(t)
        out = 1 - smooth(prog(t, .55, .95))
        # the prayer under the wreath: a curtain of light on the cylinder it has climbed
        for C, sg in ((B, -1), (L, 1)):
            q = np.clip(1 - (C.X / 34) ** 2, 0, 1) ** .5
            lo = y + 6
            s = np.arcsin(np.clip(C.X / 34, -1, 1)) / TAU * sg
            th = sample('ridge', s * 2.2 + t * .25, C.Y / 420 - t * .5, 5) ** 1.6 + .5 * sample('ridge', s * 5 - t * .2, C.Y / 600, 9) ** 2
            band = sstep(lo - 5, lo + 6, C.Y) * sstep(5, -4, C.Y - sg * q * 9) * np.exp(-np.clip(C.Y - lo, 0, 400) / 46)
            m = band * (.18 + 1.35 * th) * (.35 + .65 * (1 - q) ** .7) * (np.abs(C.X) < 34) * out * (1 - .45 * (sg > 0))
            C.cover(np.clip(m * .5, 0, 1), FOREST * .7, .40)
            C.add(heat(m * 1.05 * (.7 + .3 * e), PRAYER))
        B.add((np.exp(-((B.X / 36) ** 2 + ((B.Y + 44) / 56) ** 2)) * .16 * out * (.6 + .4 * e))[..., None] * JADE)
        z = clamp(t / .40)
        shock(B, 0, 0, 10 + 40 * out3(z), 10 * (1 - z) + 1.4, 1.6 * (1 - z) ** 1.3, t, PRAYER, .32, 3)
        blend.lay(B, 'lysa-laurel-far', t, 1, 1.0 + .25 * (e - 1))
        blend.lay(L, 'lysa-laurel-near', t, 1, 1.12 + .30 * (e - 1))
        if free > 0:                                                          # gold dust where they were
            sparks(L, dust.at(free, 0, y), GILT, 1.6)
        for x, y0, v, b, lf, s, ph in mt:
            q = (t - b) / lf
            if 0 < q < 1:
                X, Y = x + 5 * math.sin(ph + q * 6), y0 - v * q
                L.add(heat(np.exp(-(((L.X - X) ** 2 + (L.Y - Y) ** 2) / (1.2 * s) ** 2)) * 2.2 * math.sin(math.pi * q), PRAYER if ph < 4 else GILT))
        z = prog(t, .47, .72)
        if 0 < z < 1:                                                         # it closes: a crown for an instant
            rays(B, 0, y, 58, 1.2 * (1 - z) ** 1.6, t, GILT, 5, inner=.22)
            flare(L, 0, y, 104, 1.8 * (1 - z) ** 2, GILT, (0, math.pi / 2))
        c = 1 - prog(t, 0, .18)
        flare(L, 0, -42, 110, 1.7 * c ** 2, PRAYER, (0, math.pi / 2))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lysa-s1-staff': dict(fn=cast, ts=S(0, 13 * F), ms=1000 / 30),
    'lysa-s1-laurel': dict(fn=mend, ts=S(0, 31 * F), ms=1000 / 30, split=True),
}
