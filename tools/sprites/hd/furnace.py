"""Ancient Forge Guardian, Furnace Breath. The air in front of him runs into his throat until the furnace behind his teeth is white; then it
opens: a flood of fire three lanes wide with iron still liquid in it, down to the edge of the board. What falls on the ground stays a
while as slag, black crust over a glowing pool."""
import math
import random

import numpy as np

from forge import COAL, HD, LAVA, MAROON, RED
from kit import TAU, clamp, flare, heat, out3, prog, sample, smooth, sparks, sstep
from blend import lay
from titan import job, rubble

DROP = 64                                                                    # the lane he stands in runs this far below his mouth


def draw(ts, px=1.5):
    """origin = his mouth, .8 s: he breathes in"""
    r = random.Random(3)
    lf = [(r.uniform(-.95, .95), r.uniform(90, 240), r.uniform(0, .55), r.uniform(.18, .32), r.uniform(-.5, .5), r.uniform(.4, 1.6)) for _ in range(150)]
    dr = [(r.uniform(-8, 12), r.uniform(.2, .7), r.uniform(.8, 1.7)) for _ in range(12)]
    for t in ts:
        B, L = HD(360, 240, 100, 120, px), HD(360, 240, 100, 120, px)
        k = smooth(clamp(t / .7))
        last = smooth(prog(t, .55, .78))
        X, Y = B.X, B.Y
        rho, th = np.hypot(X, Y), np.arctan2(Y, X)
        cone = np.exp(-(th / .85) ** 4) * (X > -4)
        n = sample('ridge', th / TAU * 5, rho / 240 + t * 1.6, 5)             # heat streams in
        B.add(heat(cone * np.exp(-(rho / 120) ** 2) * (.10 + 1.0 * n ** 1.8) * k * .85, LAVA))
        for i in range(3):                                                   # rings that close on the throat
            z = (t * 1.9 + i / 3) % 1
            R = 92 * (1 - z) + 8
            x = 100 * (1 - z)
            e = math.sin(math.pi * z) * k
            q = np.hypot((X - x) / .36, Y) - R * .72
            B.add(heat(np.exp(-(q / 2.2) ** 2) * (.4 + 1.2 * n) * e * .7, LAVA))
        g = np.exp(-(((L.X - 2) / (15 + 9 * last)) ** 2 + (L.Y / (11 + 8 * last)) ** 2))
        L.add(heat(g * (.7 * k + 1.5 * last), LAVA))
        it = []
        for a, q0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (math.cos(a + bend * u) * q0 * (1 - u) ** .8, math.sin(a + bend * u) * q0 * (1 - u) ** .8)
                it.append((*f(max(0, z - .07)), *f(z), w * .6, math.sin(math.pi * min(1, z * 1.1)) * .9))
        sparks(L, it, LAVA, 1.3)
        it = []
        for x, b, w in dr:                                                   # iron drips from his jaw
            s = t - b
            if s > 0:
                y = 8 + 300 * s * s
                it.append((x, y - 5 - 20 * s, x, y, w, clamp(1.2 - s * 2)))
        sparks(L, it, LAVA, 1.8)
        flare(L, 2, 0, 170 * (.3 + .7 * last), 1.3 * last, LAVA, (0, math.pi / 2))
        yield B, L


W_ = 440


def tongue(q, X, Y, x, y, rx, ry, ang, seed, hot):
    """one ball of the flood, torn by noise and drawn out along its way; the hottest wins, so every ball keeps its edge"""
    H, W = q.shape
    px = (W - 1) / float(X[0, -1] - X[0, 0])
    R = max(rx, ry) * 1.25
    i0, i1 = max(0, int((x - R - X[0, 0]) * px)), min(W, int((x + R - X[0, 0]) * px) + 1)
    j0, j1 = max(0, int((y - R - Y[0, 0]) * px)), min(H, int((y + R - Y[0, 0]) * px) + 1)
    if i1 <= i0 or j1 <= j0:
        return
    dx, dy = X[j0:j1, i0:i1] - x, Y[j0:j1, i0:i1] - y
    c, s = math.cos(ang), math.sin(ang)
    u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
    n = sample('cloud', u * .30 + seed * .37, v * .34 + seed * .71, 4) - .5
    m = sample('ridge', u * .26 + seed * .53, v * .52 + seed * .19, 5)
    rho = np.sqrt(u * u + v * v)
    d = 1.02 - rho + 1.15 * n * (1 + .4 * (u < 0))                           # its back is torn more than its brow
    e = np.clip(d * 2.1, 0, 1) * sstep(1.24, 1.05, rho) * hot * (.30 + .62 * np.clip(d, 0, 1) + .62 * m ** 2)
    np.maximum(q[j0:j1, i0:i1], e, out=q[j0:j1, i0:i1])


def blast(ts, px=1.25):
    """origin = his mouth, x = forward; the game draws it out to the edge of the board. .8 s, the hit is at .3 s.
    Balls of fire leave his mouth in a fan, swell, tear into tongues and roll up into smoke"""
    r = random.Random(5)
    ir = [(r.uniform(-1, 1), r.uniform(.75, 1.5), r.random(), r.uniform(.6, 2.6), r.uniform(-1, 1)) for _ in range(110)]
    lu = [(r.uniform(-.95, .95), r.uniform(.8, 1.3), r.random(), r.uniform(2.4, 6.5), r.uniform(-1, 1), r.randrange(3), r.random(), r.uniform(1.5, 4)) for _ in range(34)]
    END, N = .56, 210
    pf = [(END * (i + r.random()) / N, r.gauss(0, .55), r.uniform(.82, 1.18), r.uniform(.75, 1.25), r.uniform(-1, 1), r.uniform(0, 40), r.uniform(.8, 1.1)) for i in range(N)]
    way = lambda z: W_ * 1.12 * (1 - (1 - z) ** 1.5)                         # fast out of the mouth, slower where it spreads
    wide = lambda x: 5 + 104 * clamp((x + 6) / 200) ** .85
    mid = lambda x: 27 * smooth(clamp(x / 190))
    for t in ts:
        B, L = HD(W_, 380, 0, 150, px), HD(W_, 380, 0, 150, px)
        for A in (B, L):
            A.open_x = True
        X, Y = B.X, B.Y
        q, c, k = (np.zeros(B.X.shape, np.float32) for _ in range(3))
        for b, a, v, s, g, sd, h in pf:
            z = (t - b) / (.40 / v)
            if not 0 < z < 1.18:
                continue
            x = way(min(z, 1)) + max(0, z - 1) * 120
            a1 = max(-1.05, min(1.05, a))
            y = mid(x) + a1 * wide(x) - 26 * z ** 3 * (1 - .5 * a1) + 12 * g * z
            R = (9 + 47 * clamp(x / 230) ** .8) * s
            cool = 1 - smooth(prog(z, .62, 1.16))
            ang = math.atan2(a1 * 104 / 200 * (1 if x < 200 else .15), 1) + .3 * g * z
            hot = h * (1.22 - .40 * z - .34 * abs(a1)) * cool
            tongue(q, X, Y, x, y, R * (1.75 - .6 * z), R * (.78 + .2 * z), ang, sd, hot)
            if z < .62 and abs(a) < .55:
                tongue(c, X, Y, x, y - 2, R * 1.35, R * .42, ang, sd + 7, h * (1.35 - 1.5 * z))
            if z > .45:
                tongue(k, X, Y, x - 10, y - 14 - 34 * (z - .45), R * 1.35, R * 1.05, ang, sd + 3, 1.0 * min(1, (z - .45) * 6) * (1 - smooth(prog(z, .95, 1.18))))
        B.cover(sstep(.10, .70, k), COAL * 1.5 + MAROON * (.10 + .22 * sample('cloud', X / 160, Y / 120 - t, 4))[..., None], .82)
        B.cover(sstep(.05, .32, q), MAROON * .55 + RED * .05, .94)
        B.add(heat(np.clip(q, 0, 1.5) ** 2.3 * .92, LAVA))
        L.add(heat(np.clip(c - .32, 0, 1.4) ** 1.7 * .95, LAVA))
        front, tail = way(clamp(t / .36)), -60 + W_ * 1.25 * smooth(prog(t, END, .80)) ** 1.4
        for y, w in ((DROP - 80, .8), (DROP, 1.0), (DROP + 80, .9)):         # the ground under it takes fire
            g = np.exp(-((Y - y) / 9) ** 2) * sstep(70, 210, X) * sstep(0, 60, front - X) * sstep(0, 80, X - tail)
            B.add(heat(g * (.10 + 1.0 * sample('ridge', X / 260 - t * 1.4, Y / 60, 11) ** 1.5) * w, LAVA))
        it = []
        for a, s, b, wd, g in ir:                                            # iron, still liquid
            z = (t * 1.5 * s + b) % 1
            x = z * W_ * 1.02
            if x > front - 10 or x < tail or t < .02:
                continue
            it.append((x - 12 * s, mid(x) + a * wide(x) * 1.06 + 26 * g * z - 1.6 * g, x, mid(x) + a * wide(x) * 1.06 + 26 * g * z, wd * .28, (.5 + .5 * abs(a)) * clamp(z * 9)))
        sparks(L, it, LAVA, 2.0)
        pc = []
        for a, s, b, rr, g, kd, po, sp in lu:                                # and lumps of slag, turning over
            z = (t * 1.35 * s + b) % 1
            x = z * W_ * 1.02
            if front - 14 > x > tail and t > .02:
                pc.append((x, mid(x) + a * wide(x) * .92 + 30 * g * z + 26 * z * z, rr * (.6 + .6 * z), kd, (po + sp * z) % 1, clamp(z * 7), 0))
        rubble(L, pc[::2], 'slag', 1.3)
        rubble(B, pc[1::2], 'slag', 1.2)
        m = math.exp(-((t - .05) / .06) ** 2) + .6 * (t < END)
        L.add(heat(np.exp(-((X / 30) ** 2 + (Y / 11) ** 2)) * 1.4 * m, LAVA))
        yield B, L


PR, POOLBOX = 62, (190, 150, 95, 108)


def pool_state(t):
    """how far it has spread, how far it has gone cold"""
    return out3(clamp(t / .16)), smooth(prog(t, .95, 1.8))


def slag(ts, px=1.5):
    """origin = the hero's feet, 1.8 s"""
    r = random.Random(4)
    em = [(r.uniform(-52, 52), r.uniform(-16, 18), r.random(), r.uniform(26, 78), r.uniform(.5, 1.7), r.choice((1, 2))) for _ in range(40)]
    fl = [(r.uniform(-44, 44), r.uniform(-13, 15), r.uniform(9, 19), r.uniform(0, 1), r.choice((2, 3))) for _ in range(13)]
    bb = [(r.uniform(-36, 36), r.uniform(-10, 12), r.uniform(.1, 1.5), r.uniform(5, 9)) for _ in range(9)]
    for t in ts:
        B, L = HD(190, 150, 95, 108, px), HD(190, 150, 95, 108, px)
        k, cool = pool_state(t)
        X, Y = B.X, B.Y
        out = 1 - smooth(prog(t, 1.52, 1.79))
        hot = 1 - .60 * cool
        B.cover(np.exp(-(np.hypot(X, Y / .42) / 80) ** 4) * k, COAL * .8, .55 * out)
        B.add(heat(np.exp(-(np.hypot(X, Y / .42) / 74) ** 4) * k * .30 * hot * out, LAVA))
        lay(B, 'furnace-pool', t, out)
        for x, y, b, s in bb:                                                # bubbles
            q = (t - b) / .26
            if 0 < q < 1:
                d = np.hypot(X - x, (Y - y) / .55)
                B.add(heat(np.exp(-((d - s * q) / 1.2) ** 2) * (1 - q) * 1.4 * hot, LAVA))
        for i, (x, y, h, p, m) in enumerate(fl):                             # low flames
            A = B if y < 3 else L
            e = k * (1 - cool) ** .6 * clamp((t - .1) * 8)
            hh = h * (.7 + .3 * math.sin((t * m + p) * TAU)) * e + .1
            v = np.clip((y - A.Y) / hh, 0, 1.3)
            sway = 4 * v * np.sin(v * 4 - t * 9 + i)
            q = np.exp(-(((A.X - x - sway) / (6.5 * np.clip(1.05 - v, 0.02, 1) ** .8)) ** 2)) * (A.Y < y + 1) * np.clip(1 - v, 0, 1) ** .5
            A.add(heat(q * (.45 + .8 * sample('ridge', A.X / 60, A.Y / 60 + t * 1.8, 5)) * e, LAVA))
        it = []
        for x, y, b, h, w, m in em:
            q = (b + t / 1.8 * m) % 1
            it.append((x + 6 * math.sin(q * 7 + x), y - h * q, x + 6 * math.sin(q * 7.3 + x), y - h * q - 2, w, math.sin(math.pi * q) * k * (1 - .8 * cool)))
        sparks(L, it, LAVA, 1.7)
        yield B, L


JOBS = {
    'furnace-draw': job(draw, .8, 24),
    'furnace-blast': job(blast, .8, 24, open=True),
    'furnace-slag': job(slag, 1.8, 15),
}
