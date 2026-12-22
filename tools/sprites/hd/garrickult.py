"""Garrick Ultimate Hold the Gate — the city he guards comes up behind him: a gatehouse under slate roofs, walls that run out to both
sides, two stone knights before the gate. With the skill the portcullis falls, the knights open their eyes, the lion banners drop, and
the dead of the garrison stand to on the walls, shield by shield."""
import math
import random

import numpy as np

import kit
from garrick1 import AZURE, COLD, ICE, NIGHT, STEEL, STONE, plate
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smooth, sparks, sstep
from sketch import COSE, SINE, box, candle, drum, lit, solids, statue, wall

F = 1 / 24
SHUT = .50                                                                   # the portcullis is down: the skill takes effect
ROCK, DARK, SLATE, GILT = hexc('75809a') * .60, hexc('3c4560') * .55, hexc('24375e') * .75, hexc('d9a24a') * .7
ARCH, BACK, LOW = 29, 34, 92                                                 # half width of the gate, how far behind him it stands, height of the long walls
BASE = -BACK * SINE + 2
MARBLE = {1: (hexc('c99b4c') * .55, .7), 5: (hexc('bfe4ff'), 0), 8: (hexc('8c96ac') * .62, .25), 9: (hexc('555d70') * .55, .2), 3: (hexc('4c566e') * .55, .05), 2: (hexc('8c96ac') * .6, .2), 4: (hexc('30384a'), .1)}
GHOST = {1: (hexc('9ad0ff') * .3, .6), 2: (hexc('27509a') * .5, .3), 3: (hexc('1c3a70') * .5, 0), 4: (hexc('0c1a38'), 0), 5: (hexc('f0faff'), 0), 8: (hexc('7fb4f0') * .45, .7), 9: (hexc('3a66b0') * .4, 0), 6: (AZURE, 0), 7: (AZURE, 0)}


class HD(kit.HD):
    burn = (.09, .11, .14)


def merlons(x0, x1, n, y, d, z, col, h=10):
    s = (x1 - x0) / (2 * n - 1)
    return [f for i in range(n) for f in box(x0 + s * (2 * i + .5), y, z, s, d, h, col)]


def tower(x, r, h, roof, y=BACK, loops=True):
    f = drum(x, y, 0, 14, r + 6, r + 3, 18, DARK) + drum(x, y, 14, h - 16, r, r - 2, 18, ROCK) + drum(x, y, h * .52, h * .52 + 4, r + 1.5, r + 1.5, 18, DARK)
    f += drum(x, y, h - 16, h - 5, r - 2, r + 6, 18, DARK) + drum(x, y, h - 5, h, r + 6, r + 6, 18, ROCK)
    n = 10
    for i in range(n):
        a = TAU * (i + .5) / n
        f += box(x + math.cos(a) * (r + 2), y + math.sin(a) * (r + 2), h, r * .30, r * .30, 11, ROCK)
    if loops:
        for z, dx in ((h * .30, -5), (h * .68, 5)):
            f += box(x + dx, y - r + .5, z, 3.6, 4, 18, NIGHT * .2, em=AZURE * .16)
    if roof:
        f += drum(x, y, h + 2, h + 14, r - 5, r - 5, 14, DARK) + drum(x, y, h + 13, h + 17, r + 2, r + 3, 18, GILT * .7)
        f += drum(x, y, h + 17, h + 17 + roof, r + 2, .6, 14, SLATE)
        f += drum(x, y, h + 15 + roof, h + 24 + roof, 1.6, .4, 6, GILT)
    return f


def curtain(s, x0, x1):
    """the long wall between two towers on one side"""
    a, b = sorted((s * x0, s * x1))
    m = (a + b) / 2
    f = box(m, BACK + 6, 0, b - a, 20, LOW - 9, ROCK) + box(m, BACK + 4, 0, b - a, 26, 9, DARK) + box(m, BACK + 4, LOW - 9, b - a, 25, 9, DARK)
    for i in range(7):                                                        # corbels under the walk
        f += box(a + (b - a) * (i + .5) / 7, BACK - 6, LOW - 16, 5, 6, 8, DARK * 1.2)
    return f + merlons(a + 2, b - 2, 6, BACK - 5, 7, LOW, ROCK)


def gatehouse():
    f = []
    q = np.linspace(0, math.pi, 13)
    arch = [(math.cos(a) * ARCH, 50 + math.sin(a) * 28) for a in q]
    W = 50
    f += wall([(-W, 0), (-ARCH, 0)] + arch[::-1] + [(ARCH, 0), (W, 0), (W, 128), (-W, 128)], BACK - 12, BACK + 14, ROCK)
    for i in range(12):
        a, b = q[i] + .02, q[i + 1] - .02
        f += wall([(math.cos(a) * ARCH, 50 + math.sin(a) * 28), (math.cos(a) * (ARCH + 9), 50 + math.sin(a) * 38), (math.cos(b) * (ARCH + 9), 50 + math.sin(b) * 38), (math.cos(b) * ARCH, 50 + math.sin(b) * 28)], BACK - 16, BACK - 11, DARK * 1.3)
    for s in (-1, 1):
        f += box(s * (ARCH + 5.5), BACK - 13, 0, 11, 8, 50, DARK * 1.25)
    f += box(0, BACK - 1, 128, W * 2 + 4, 34, 8, DARK) + merlons(-W, W, 5, BACK - 14, 8, 136, ROCK, 11)
    f += wall([(-30, 136), (30, 136), (30, 158), (0, 182), (-30, 158)], BACK + 4, BACK + 12, ROCK * .9)           # a gable behind the battlements
    f += wall([(-36, 154), (-30, 154), (0, 178), (30, 154), (36, 154), (0, 188)], BACK, BACK + 14, SLATE) + drum(0, BACK + 6, 186, 198, 2, .5, 6, GILT)
    f += box(0, BACK + 3.4, 143, 7, 1.5, 15, NIGHT * .2, em=AZURE * .3)
    return f


# (faces, delay, x of its middle): the gate comes first, the walls run out from it
PARTS = [(curtain(s, 110, 214), .10, s * 160) for s in (-1, 1)] + [(tower(s * 232, 22, 118, 0), .17, s * 232) for s in (-1, 1)] + [(gatehouse(), 0, 0)] + [(tower(s * 82, 31, 158, 58), .04, s * 82) for s in (-1, 1)]


def iron(drop):
    f, up = [], (1 - drop) * 62
    for i in range(7):
        x = (i - 3) * 8.6
        f += box(x, BACK - 2, up + 5, 3.4, 3.4, 82, STEEL * .22) + wall([(x - 1.7, up + 5), (x, up - 3), (x + 1.7, up + 5)], BACK - 4, BACK, STEEL * .35)
    for z in (16, 32, 48, 64):
        f += box(0, BACK - 4, up + z, 60, 3, 3.2, STEEL * .28)
    return f


def courses(shift):
    """the joints between the blocks, drawn on every wall that faces us"""
    def f(X, Y):
        z = -(Y - shift[1])
        row = np.floor(z / 8.4)
        a = np.abs(np.mod(z, 8.4) - .7) < .55
        b = np.abs(np.mod(X - shift[0] + 7.5 * (row % 2), 15) - .7) < .5
        return 1 - .34 * np.maximum(a, b)
    return f


def hole_at(X, Y, sh):
    x, z = X - sh[0], (-(Y - sh[1]) - (BACK - 10) * SINE) / COSE
    return ((np.abs(x) < ARCH) & (z < 50 + 28 * np.sqrt(np.clip(1 - (x / ARCH) ** 2, 0, 1)))) * 1.0


def banner(L, x, top, h, w, t, u, e, keep):
    """a long flag with the lion shield on it; u = how far it has dropped"""
    if u <= 0:
        return
    v = (L.Y - top) / h
    sway = 2.2 * np.sin(v * 5 - t * 6 + x) * v
    q = (L.X - x - sway) / w
    tail = 1 - .10 * (1 - np.abs(q))
    m = np.clip((1 - np.abs(q)) * w * L.k + .5, 0, 1) * (v > 0) * np.clip((u * tail - v) * h * L.k + .5, 0, 1) * keep
    fold = .62 + .38 * np.sin(q * 5 + v * 6 - t * 5 + x)
    L.cover(m, AZURE * .10 * fold[..., None] + hexc('0f2a66') * (.8 * fold)[..., None], .97)
    edge = np.exp(-((np.abs(q) - .86) / .07) ** 2) + np.exp(-((u * tail - v) * h / 2.2 - 1.2) ** 2)
    c = np.hypot((L.X - x - sway) / 1.0, (L.Y - top - h * .42) / 1.12)
    ray = np.abs(np.mod(np.arctan2(L.X - x - sway, -(L.Y - top - h * .42)) / TAU * 11, 1) - .5) * 2
    lion = (c < w * (.44 + .22 * ray)) * (c > w * .30) + np.exp(-((c - w * .20) / 1.0) ** 2)
    g = np.clip(edge + lion, 0, 1) * m
    L.cover(g, GILT * (1.2 * fold)[..., None], .95)
    L.add(heat((g * .30 * fold + m * .03) * e, COLD))


def gate(ts, px=1.25):
    """origin = his feet, t = 0 as he lifts the hammer"""
    db = Debris(60, 5, (70, 260), (2, 7), spread=430, grav=420, born=(0, .22))
    d2 = Debris(20, 8, (50, 200), (1.6, 4.4), spread=34, grav=460, born=(SHUT - .01, SHUT + .02))
    sp = Spray(150, 6, (80, 380), (.18, .5), a=(-math.pi, .05), born=(SHUT - .01, SHUT + .03), grav=420, flat=.9, spread=(36, 5))
    r = random.Random(4)
    mot = [(r.uniform(-250, 250), r.uniform(-150, 0), r.uniform(30, 90), r.uniform(.2, 1.4), r.uniform(.3, .6), r.uniform(.8, 1.8)) for _ in range(90)]
    knight, soldier = lit('knight', 0, MARBLE, kcol=(1.2, 1.25, 1.4), amb=(.34, .40, .56)), lit('soldier', 0, GHOST, kcol=(1.0, 1.2, 1.6), amb=(.3, .45, .8))
    for t in ts:
        B, L = HD(570, 330, 285, 268, px), HD(570, 330, 285, 268, px)
        q = t - SHUT
        hit = math.exp(-(q / .05) ** 2) if q > -.03 else 0
        gone = smooth(prog(t, 1.24, 1.60))
        end = 1 - gone
        fade = lambda X, Y: 1.0 if gone <= 0 else sstep(gone * 1.25 - .14, gone * 1.25 + .05, sample('fine', X / 110, Y / 110, 5) * .72 + .28 * np.clip(-Y / 220, 0, 1))
        rise = lambda lag: 1 - (1 - clamp((t - lag) / .36)) ** 2.6
        jar = lambda lag: 1.6 * math.sin(t * 95 + lag * 60) * (1 - rise(lag)) * (t > lag) + 1.3 * math.sin(t * 110) * hit
        B.add((np.exp(-((B.X / 220) ** 2 + ((B.Y + 60) / 96) ** 2)) * (.12 * rise(0) + .42 * hit) * end)[..., None] * AZURE)
        z = clamp(t / .45)
        cracks(B, 0, BASE, 235, out3(z), (.9 * (1 - z) + .3) * end, COLD, 6, 15, .24, dark=end)
        rays(B, 0, -60, 260, .8 * hit, t, COLD, 4, inner=.25)
        lamps = [(s * 70, -30, 60, AZURE * (1.2 + 3 * hit), 80) for s in (-1, 1)]
        gsh = (0, 0)
        for faces, lag, mid in PARTS:
            u = rise(lag)
            sh = (jar(lag), (1 - u) * 250)
            block = courses(sh)
            keep = lambda X, Y, b=block: (Y < BASE + 14) * fade(X, Y) * 1.0
            if mid == 0:
                gsh = sh
                hole = (hole_at(B.X, B.Y, sh) * (B.Y < BASE + 4)) * fade(B.X, B.Y)
                B.cover(hole, NIGHT * .35)
                B.add(heat(hole * np.exp(-((B.X / 20) ** 2 + ((B.Y + 24) / 34) ** 2)) * (.40 + 1.3 * hit) * u, COLD))
                drop = clamp((t - .38) / (SHUT - .38)) ** 2
                solids(B, iron(drop), kcol=(1.3, 1.4, 1.7), amb=(.45, .52, .75), rim=ICE * 1.3, mask=lambda X, Y: keep(X, Y) * hole_at(X, Y, gsh), seed=6, lit=[(0, 10, 30, AZURE * 3, 50)], shift=sh)
            solids(B, faces, kcol=(1.45, 1.50, 1.66), amb=(.36, .43, .62), rim=ICE * .8, mask=keep, seed=4, lit=lamps, shift=sh, tint=block)
            y0 = BASE + sh[1]
            if abs(mid) == 160 and gone < .9:                                 # the garrison
                s = 1 if mid > 0 else -1
                for i in range(6):
                    b = SHUT - .02 + .045 * i
                    a = smooth(clamp((t - b) / .10)) * end
                    if a > 0:
                        x = s * (121 + 16.4 * i)
                        k = math.exp(-((t - b - .05) / .06) ** 2)
                        statue(B, soldier, x, y0 - (LOW - 8) * COSE - 8 * SINE + 9 * (1 - a), .46, COLD, 1.5, AZURE * .8, 2.2, .95 + 1.6 * k, a, flip=s < 0, ghost=.30)
                solids(B, merlons(*sorted((s * 112, s * 212)), 6, BACK - 5, 7, LOW, ROCK), kcol=(1.45, 1.50, 1.66), amb=(.36, .43, .62), rim=ICE * .8, mask=keep, seed=4, lit=lamps, shift=sh, tint=block)
            if abs(mid) == 160:
                banner(B, mid, y0 - 78 * COSE + 6, 62, 13, t, out3(clamp((t - SHUT + .02) / .16)), 1 + 1.4 * hit, fade(B.X, B.Y))
            if abs(mid) == 82:
                banner(B, mid + sh[0], y0 - 132 * COSE + 8, 84, 13, t, out3(clamp((t - SHUT + .04) / .18)), 1 + 1.4 * hit, fade(B.X, B.Y))
                v = (B.X - mid) * 1.0                                          # a pennant on the roof
                top = y0 - (158 + 78) * COSE
                w = 26
                p = np.clip(v / w, 0, 1)
                m = (v > 0) * (v < w) * np.clip((5.2 * (1 - p) - np.abs(B.Y - top - 4 - 2.4 * np.sin(p * 6 - t * 13) * p)) * B.k + .5, 0, 1) * fade(B.X, B.Y) * (B.Y < BASE + 4)
                B.cover(m, AZURE * .22)
                B.add(heat(m * .22, COLD))
            if abs(mid) == 232:                                               # beacons at the far ends
                x, y = mid + sh[0], y0 - 122 * COSE
                e = clamp((t - .34) / .2) * end
                for k in range(5):
                    candle(B, x + (k - 2) * 6, y + 3 * (k % 2), 24 + 8 * ((k * 7) % 3) + 12 * hit, e * (.52 + .5 * hit), t + k, COLD, k + int(mid))
                B.add((np.exp(-(((B.X - x) / 32) ** 2 + ((B.Y - y + 12) / 28) ** 2)) * .22 * e)[..., None] * AZURE)
        if gone < .8:                                                         # the city's shield over the gate
            plate(B, gsh[0], -(92 * COSE + (BACK - 18) * SINE) + gsh[1], 46, 0, .4 + 1.4 * hit, (0, -70), 1 - gone, lambda X, Y: (Y < BASE + 14) * fade(X, Y) * 1.0)
        u = 1 - (1 - clamp((t - .08) / .38)) ** 2.6                             # the two knights before it
        for s in (-1, 1):
            wake = smooth(prog(q, -.02, .05))
            statue(B, knight, s * 60 + jar(.08), BASE + 10 + 190 * (1 - u), .70, COLD, 1.05, AZURE * (.9 + 2.4 * hit), 2.6 * wake + 2 * hit, .22 + 1.0 * hit, 1, lambda X, Y: (Y < BASE + 13) * fade(X, Y) * 1.0, flip=s < 0)
            if q > -.02:
                flare(B, s * 60, BASE + 10 - 168 * .70, 46, .8 * math.exp(-(q / .10) ** 2), COLD, (0,))
        z = clamp(q / .46)
        if z > 0:
            shock(B, 0, 0, 40 + 196 * out3(z), 22 * (1 - z) + 2, 1.9 * (1 - z) ** 1.2, t, COLD, .30, 3)
            shock(L, 0, 8, 20 + 110 * out3(z), 11 * (1 - z) + 2, .8 * (1 - z) ** 1.6, t, COLD, .34, 7)
        rocks(L, db.at(t, 0, BASE + 6, 18, (.55, .85), .25 * hit), .34, AZURE * .7, (0, -20, 40), ICE * .4, STONE * .6)
        if q > 0:
            rocks(L, d2.at(t, 0, -4, 14, (1.0, 1.3), .3 * hit), .34, AZURE * .8, (0, -10, 30), ICE * .5, STONE * .5)
        flare(L, 0, -10, 230, 1.6 * hit, COLD, (0, math.pi / 2))
        for x, y, v, b, lf, s in mot:
            k = (t - b) / lf
            if 0 < k < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * k) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * k), COLD))
        sparks(L, sp.at(t, 0, -4, 30), COLD, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'garrick-ult-gate': dict(fn=gate, ts=S(0, 39 * F), ms=1000 / 24, split=True)}
