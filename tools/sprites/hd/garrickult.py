"""Garrick Ultimate Hold the Gate — the city he guards comes up behind him: a gatehouse under slate roofs, walls that run out to both
sides, two stone knights before the gate. With the skill the portcullis falls, the knights open their eyes, the lion banners drop, and
the dead of the garrison stand to on the walls, spear by spear. The city itself is built and ray-traced in b_city.py."""
import math
import random

import numpy as np

import blend
import kit
from garrick1 import AZURE, COLD, ICE, STONE
from kit import Debris, Spray, clamp, cracks, flare, heat, out3, prog, rays, rocks, sample, shock, smooth, sparks, sstep
from sketch import COSE, SINE, candle

F = 1 / 24
SHUT = .50                                                                   # the portcullis is down: the skill takes effect
BOX = (570, 342, 285, 280)
BACK, LOW = 34, 88                                                           # how far behind him the city stands, height of the long walls
BASE = -BACK * SINE + 2
KX, KLAG = 60, .08                                                           # the two knights
# (what it is made of, delay, x of its middle): the gate comes first, the walls run out from it
PARTS = [((('curtain', s, 108, 214, BACK, LOW),), .10, s * 160) for s in (-1, 1)] + [((('tower', s * 232, BACK, 21, 122, 0),), .17, s * 232) for s in (-1, 1)] + [((('gatehouse', BACK),), 0, 0)] + [((('tower', s * 82, BACK, 30, 152, 62),), .04, s * 82) for s in (-1, 1)]
MEN = [(s * (122 + 16 * i), SHUT - .02 + .045 * i, s) for s in (-1, 1) for i in range(6)]   # x, when he stands to, which side
FLAGS = [(s * 161, 69, s * 160, 62, SHUT - .02, 16) for s in (-1, 1)]     # x, height of the bar, the part it hangs on, length, when it drops, half width
PENNANTS = [(s * 82, 152 + 25 + 62 + 14) for s in (-1, 1)]


class HD(kit.HD):
    burn = (.09, .11, .14)


def hits(t):
    q = t - SHUT
    return math.exp(-(q / .05) ** 2) if q > -.03 else 0


def sink(t, lag):
    """(trembling to the side, how deep it still sits in the ground) of a part"""
    u = 1 - (1 - clamp((t - lag) / .36)) ** 2.6
    return 1.6 * math.sin(t * 95 + lag * 60) * (1 - u) * (t > lag) + 1.3 * math.sin(t * 110) * hits(t), (1 - u) * 262


def state(t):
    """shared with the Blender scene"""
    return dict(drop=clamp((t - .38) / (SHUT - .38)) ** 2, bright=hits(t), wake=smooth(prog(t - SHUT, -.02, .05)) + 1.2 * hits(t), lamps=clamp((t - .30) / .2) + 1.2 * hits(t), fire=clamp((t - .34) / .2) * (1 + hits(t)))


def gate(ts, px=1.25):
    """origin = his feet, t = 0 as he lifts the hammer"""
    db = Debris(60, 5, (70, 260), (2, 7), spread=430, grav=420, born=(0, .22))
    d2 = Debris(20, 8, (50, 200), (1.6, 4.4), spread=34, grav=460, born=(SHUT - .01, SHUT + .02))
    sp = Spray(150, 6, (80, 380), (.18, .5), a=(-math.pi, .05), born=(SHUT - .01, SHUT + .03), grav=420, flat=.9, spread=(36, 5))
    r = random.Random(4)
    mot = [(r.uniform(-250, 250), r.uniform(-150, 0), r.uniform(30, 90), r.uniform(.2, 1.4), r.uniform(.3, .6), r.uniform(.8, 1.8)) for _ in range(90)]
    dust = [(r.uniform(-250, 250), r.uniform(0, .26), r.uniform(26, 52), r.uniform(.4, .7), r.uniform(0, 9)) for _ in range(34)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        q = t - SHUT
        hit = hits(t)
        gone = smooth(prog(t, 1.24, 1.60))
        end = 1 - gone
        rise = 1 - sink(t, 0)[1] / 262
        B.add((np.exp(-((B.X / 220) ** 2 + ((B.Y + 60) / 96) ** 2)) * (.12 * rise + .42 * hit) * end)[..., None] * AZURE)
        z = clamp(t / .45)
        cracks(B, 0, BASE, 235, out3(z), (.9 * (1 - z) + .3) * end, COLD, 6, 15, .24, dark=end)
        rays(B, 0, -60, 260, .8 * hit, t, COLD, 4, inner=.25)
        keep = None if gone <= 0 else sstep(gone * 1.25 - .14, gone * 1.25 + .05, sample('fine', B.X / 110, B.Y / 110, 5) * .72 + .28 * np.clip(-B.Y / 220, 0, 1))
        if gone < 1:
            blend.lay(B, 'garrick-city', t, 1, 1.0, mask=keep)
            if gone > 0:                                                      # what goes, goes as light
                B.add(heat(np.exp(-((keep - .5) / .25) ** 2) * .7 * end * (B.a > .05), COLD))
        for s in (-1, 1):                                                     # beacons at the far ends
            dx, down = sink(t, .17)
            x, y = s * 232 + dx, -BACK * SINE - (134 - down) * COSE
            e = clamp((t - .34) / .2) * end
            for k in range(5):
                candle(B, x + (k - 2) * 5, y + 2 * (k % 2), 24 + 8 * ((k * 7) % 3) + 12 * hit, e * (.46 + .5 * hit), t + k, COLD, k + s)
            B.add((np.exp(-(((B.X - x) / 32) ** 2 + ((B.Y - y + 12) / 28) ** 2)) * .20 * e)[..., None] * AZURE)
        if q > -.02:
            k = math.exp(-(q / .10) ** 2)
            for s in (-1, 1):
                flare(B, s * KX, -(BACK - 46) * SINE - 168 * .72 * COSE, 46, .8 * k, COLD, (0,))
        for x, b, v, lf, sd in dust:                                          # dust along the foot of the walls
            k = (t - b) / lf
            if 0 < k < 1:
                n = sample('cloud', B.X / 60 + sd, B.Y / 40 + sd * .3 + t * .4, 4)
                m = np.exp(-(((B.X - x) / (14 + 22 * k)) ** 2 + ((B.Y - BASE - 8 + v * .34 * k) / (7 + 11 * k)) ** 2)) * np.clip(n * 1.8 - .4, 0, 1)
                B.cover(m * .55 * (1 - k) ** 1.2, np.array([.30, .34, .42]) * .55, 1)
        z = clamp(q / .46)
        if z > 0:
            shock(B, 0, 0, 40 + 196 * out3(z), 22 * (1 - z) + 2, 1.9 * (1 - z) ** 1.2, t, COLD, .30, 3)
            shock(L, 0, 8, 20 + 110 * out3(z), 11 * (1 - z) + 2, .8 * (1 - z) ** 1.6, t, COLD, .34, 7)
        rocks(B, db.at(t, 0, BASE + 6, 18, (.55, .85), .25 * hit), .34, AZURE * .7, (0, -20, 40), ICE * .4, STONE * .6)
        if q > 0:
            rocks(L, d2.at(t, 0, -4, 14, (1.0, 1.3), .3 * hit), .34, AZURE * .8, (0, -10, 30), ICE * .5, STONE * .5)
        flare(L, 0, -10, 200, 1.6 * hit, COLD, (0, math.pi / 2))
        for x, y, v, b, lf, s in mot:
            k = (t - b) / lf
            if 0 < k < 1:
                B.add(heat(np.exp(-(((B.X - x) ** 2 + (B.Y - y + v * k) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * k), COLD))
        sparks(L, sp.at(t, 0, -4, 30), COLD, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'garrick-ult-gate': dict(fn=gate, ts=S(0, 39 * F), ms=1000 / 24, split=True)}
