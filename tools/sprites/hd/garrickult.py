"""Garrick Ultimate Hold the Gate — a gatehouse of dark stone comes up out of the ground behind him, two round towers and an arch; with
the skill its iron portcullis falls and the ground rings. Blue fire burns on the towers, the lion hangs over the arch."""
import math
import random

import numpy as np

import kit
from garrick1 import AZURE, COLD, ICE, NIGHT, STEEL, STONE, plate
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smooth, sparks, sstep
from sketch import SINE, COSE, box, candle, drum, solids, wall

F = 1 / 30
SHUT = .50                                                                   # the portcullis is down: the skill takes effect
ROCK, DARK = hexc('6b7488') * .62, hexc('3a4256') * .55
TOWER, WIDTH, ARCH = 108, 72, 34                                             # x of the towers, half width of the wall between them, half width of the arch
BACK = 30                                                                    # how far behind him it stands


class HD(kit.HD):
    burn = (.09, .11, .14)


def merlons(x0, x1, n, y, d, z, col):
    s = (x1 - x0) / (2 * n - 1)
    return [f for i in range(n) for f in box(x0 + s * (2 * i + .5), y, z, s, d, 10, col)]


def masonry():
    f = []
    for s in (-1, 1):
        x = s * TOWER
        f += drum(x, BACK, 0, 12, 37, 34, 18, DARK) + drum(x, BACK, 12, 112, 31, 29, 18, ROCK) + drum(x, BACK, 112, 122, 29, 37, 18, DARK) + drum(x, BACK, 122, 130, 37, 37, 18, ROCK)
        for i in range(10):                                                   # battlements round the top
            a = TAU * (i + .5) / 10
            f += box(x + math.cos(a) * 33, BACK + math.sin(a) * 33, 130, 9, 9, 11, ROCK)
        for z, dx in ((46, -s * 6), (84, s * 4)):                             # loopholes
            f += box(x + dx, BACK - 30, z, 3.4, 4, 17, NIGHT * .2, em=AZURE * .10)
    a = np.linspace(0, math.pi, 13)
    arch = [(math.cos(q) * ARCH, 46 + math.sin(q) * 30) for q in a]
    poly = [(-WIDTH - 8, 0), (-ARCH, 0)] + arch[::-1] + [(ARCH, 0), (WIDTH + 8, 0), (WIDTH + 8, 102), (-WIDTH - 8, 102)]
    f += wall(poly, BACK - 12, BACK + 12, ROCK)
    for i in range(12):                                                       # the stones of the arch
        q0, q1 = a[i] + .02, a[i + 1] - .02
        f += wall([(math.cos(q0) * ARCH, 46 + math.sin(q0) * 30), (math.cos(q0) * (ARCH + 10), 46 + math.sin(q0) * 40), (math.cos(q1) * (ARCH + 10), 46 + math.sin(q1) * 40), (math.cos(q1) * ARCH, 46 + math.sin(q1) * 30)], BACK - 16, BACK - 11, DARK * 1.25)
    for s in (-1, 1):
        f += box(s * (ARCH + 6), BACK - 13, 0, 12, 8, 46, DARK * 1.2)
    f += box(0, BACK, 102, WIDTH * 2 + 16, 30, 7, DARK)
    f += merlons(-WIDTH - 4, WIDTH + 4, 7, BACK - 11, 7, 109, ROCK)
    return f


STONES = masonry()


def iron(drop):
    """the portcullis; drop 0 up in the wall .. 1 down"""
    f, up = [], (1 - drop) * 62
    for i in range(7):
        x = (i - 3) * 10
        f += box(x, BACK - 2, up + 5, 3.6, 3.6, 82, STEEL * .22)
        f += wall([(x - 1.8, up + 5), (x, up - 3), (x + 1.8, up + 5)], BACK - 4, BACK, STEEL * .35)
    for z in (16, 32, 48, 64):
        f += box(0, BACK - 4, up + z, 68, 3, 3.4, STEEL * .28)
    return f


def gate(ts, px=1.25):
    """origin = his feet, t = 0 as he lifts the hammer"""
    db = Debris(34, 5, (70, 260), (2, 7), spread=130, grav=420)
    d2 = Debris(20, 8, (50, 200), (1.6, 4.4), spread=34, grav=460, born=(SHUT - .01, SHUT + .02))
    sp = Spray(150, 6, (80, 380), (.18, .5), a=(-math.pi, .05), born=(SHUT - .01, SHUT + .03), grav=420, flat=.9, spread=(36, 5))
    r = random.Random(4)
    mot = [(r.uniform(-140, 140), r.uniform(-130, 0), r.uniform(30, 90), r.uniform(.2, 1.4), r.uniform(.3, .6), r.uniform(.8, 1.8)) for _ in range(60)]
    for t in ts:
        B, L = HD(400, 270, 200, 206, px), HD(400, 270, 200, 206, px)
        up = clamp(t / .40)
        up = 1 - (1 - up) ** 2.6
        q = t - SHUT
        hit = math.exp(-(q / .05) ** 2) if q > -.03 else 0
        shake = 1.6 * math.sin(t * 95) * (1 - up) + 1.2 * math.sin(t * 110) * hit
        gone = smooth(prog(t, 1.26, 1.62))
        base = -BACK * SINE + 2
        keep = lambda X, Y: ((Y < base + 14) * 1.0) * (1 if gone <= 0 else sstep(gone * 1.25 - .14, gone * 1.25 + .05, sample('fine', X / 110, Y / 110, 5) * .72 + .28 * np.clip(-Y / 150, 0, 1)))
        sh = (shake, (1 - up) * 160)
        B.add((np.exp(-((B.X / 150) ** 2 + ((B.Y + 40) / 80) ** 2)) * (.10 * up + .55 * hit) * (1 - gone))[..., None] * AZURE)
        z = clamp(t / .45)
        cracks(B, 0, base, 150, out3(z), (.9 * (1 - z) + .3) * (1 - gone), COLD, 6, 13, .30, dark=1 - gone)
        rays(B, 0, -30, 200, .9 * hit, t, COLD, 4, inner=.25)
        lamps = [(s * 60, -30, 60, AZURE * (1.4 + 3 * hit), 70) for s in (-1, 1)]
        m = keep(B.X, B.Y)                                                    # the dark behind the bars, with a light far inside
        hole = B.poly([(x + sh[0], -(zz * COSE + (BACK - 10) * SINE) + sh[1]) for x, zz in [(-ARCH, 0)] + [(math.cos(a) * ARCH, 46 + math.sin(a) * 30) for a in np.linspace(math.pi, 0, 14)] + [(ARCH, 0)]]) * m
        solids(B, STONES, kcol=(1.35, 1.42, 1.6), amb=(.40, .47, .66), rim=ICE * .9, mask=keep, seed=4, lit=lamps, shift=sh)
        B.cover(hole, NIGHT * .35)
        B.add(heat(hole * np.exp(-(((B.X) / 22) ** 2 + ((B.Y + 22) / 34) ** 2)) * (.34 + 1.3 * hit) * up, COLD))
        drop = clamp((t - .38) / (SHUT - .38)) ** 2
        inside = lambda X, Y: keep(X, Y) * (hole_at(X, Y, sh))
        solids(B, iron(drop), kcol=(1.3, 1.4, 1.7), amb=(.45, .52, .75), rim=ICE * 1.3, mask=inside, seed=6, lit=[(0, 10, 30, AZURE * 3, 50)], shift=sh)
        if gone < .8:
            plate(B, sh[0], -(76 * COSE + (BACK - 18) * SINE) + sh[1], 52, 0, .4 + 1.4 * hit, (0, -60), 1 - gone, keep)
        for s in (-1, 1):                                                     # beacons
            x, y = s * TOWER + sh[0], -(134 * COSE + BACK * SINE) + sh[1]
            e = clamp((t - .20) / .2) * (1 - gone)
            for k in range(5):
                candle(B, x + (k - 2) * 7, y + 3 * (k % 2), 26 + 9 * ((k * 7) % 3) + 12 * hit, e * (.52 + .5 * hit), t + k, COLD, k + s * 3)
            B.add((np.exp(-(((B.X - x) / 34) ** 2 + ((B.Y - y + 12) / 30) ** 2)) * .22 * e)[..., None] * AZURE)
        z = clamp(q / .46)
        if z > 0:
            shock(B, 0, 0, 34 + 134 * out3(z), 20 * (1 - z) + 2, 1.9 * (1 - z) ** 1.2, t, COLD, .36, 3)
            shock(L, 0, 8, 20 + 96 * out3(z), 11 * (1 - z) + 2, .8 * (1 - z) ** 1.6, t, COLD, .36, 7)
        rocks(L, db.at(t, 0, 0, 16, (.55, .85), .25 * hit), .34, AZURE * .7, (0, -20, 40), ICE * .4, STONE * .6)
        if q > 0:
            rocks(L, d2.at(t, 0, -4, 14, (1.0, 1.3), .3 * hit), .34, AZURE * .8, (0, -10, 30), ICE * .5, STONE * .5)
        flare(L, 0, -10, 190, 1.7 * hit, COLD, (0, math.pi / 2))
        for x, y, v, b, lf, s in mot:
            k = (t - b) / lf
            if 0 < k < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * k) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * k), COLD))
        sparks(L, sp.at(t, 0, -4, 30), COLD, 2.0)
        yield B, L


def hole_at(X, Y, sh):
    x = X - sh[0]
    z = (-(Y - sh[1]) - (BACK - 10) * SINE) / COSE
    return ((np.abs(x) < ARCH) & (z < 46 + 30 * np.sqrt(np.clip(1 - (x / ARCH) ** 2, 0, 1)))) * 1.0


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'garrick-ult-gate': dict(fn=gate, ts=S(0, 49 * F), ms=1000 / 30, split=True)}
