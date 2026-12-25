"""Grand Training Sentinel, boss of the training grounds: cream stone, gold rims, the square spiral of his shoulder plates, a turquoise heart.
Training Slam — the drill floor lies under the turf; he strikes it and its slabs leap up on both sides, row after row, each with the
spiral burning in it. Trial Pulse — a ring of eight carved stones closes round his heart like a gate; when it is whole he stamps, the
ring flies apart and a breaker of turquoise light rolls down the lane both ways."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import burnt, lay
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from titan import job, rubble

FL = .46
TURQ, SEA, DEEP, MINT, GOLD, WHITE = hexc('38f0dc'), hexc('0fa8b4'), hexc('04363e'), hexc('d6fff6'), hexc('ffc24a'), hexc('fffaf0')
JADE = [(0, TURQ * 0), (.10, DEEP * .8), (.34, SEA * .42), (.72, SEA * .7 + TURQ * .55), (1.2, TURQ * 2.0), (1.9, TURQ * 2.4 + MINT * 2.0), (3.2, WHITE * 8)]
DUST = hexc('c9b898') * .60


class HD(kit.HD):
    burn = (.12, .10, .08)


def spiral():
    """the square spiral on his plates, one stroke inside -1..1"""
    q = [(-1.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0), (-1.0, .45), (.45, .45), (.45, -.45), (-.45, -.45), (-.45, 0.0), (0.0, 0.0)]
    return np.array(q, np.float32) * .74


SPIRAL = spiral()


# ------------------------------------------------------------------ Training Slam
def turn(p, a, b):
    """about the long axis (outwards by a), then towards the viewer by b"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
    y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
    return np.stack([x, y, z], -1)


SW, SD, SH = 66, 128, 19                                                    # a slab: wide, deep (it is seen flat), thick
SLABS = []
_r = random.Random(5)
for _side in (-1, 1):
    for _j, _x in enumerate((74, 152)):
        for _l, _y in enumerate((-80, 0, 80)):
            SLABS.append(dict(s=_side, x=_side * _x + _r.uniform(-3, 3), y=_y + _r.uniform(-3, 3), b=.015 + .075 * _j + .012 * abs(_l - 1) + _r.uniform(0, .02), h=_r.uniform(.72, 1.28), a=_r.uniform(.78, 1.2), w=_r.uniform(-.10, .10), i=len(SLABS)))


SLAMBOX = (560, 420, 280, 250)
UP = math.sqrt(1 - FL * FL)


def slab_state(q, t):
    """how far a flagstone is out, its lean outwards and towards the viewer (radians), the height of its middle in the world, is it there"""
    z = t - q['b']
    if z <= 0:
        return 0, 0, 0, 0, False
    up = clamp(z / .10)
    fall = smooth(prog(z, .34, .66))
    v = out3(up) * (1 - fall ** 1.5)
    wob = 1 + .10 * math.exp(-z * 9) * math.sin(z * 40)
    tip, near = (q['s'] * .60 * q['a'] + q['w']) * v * wob, (.10 + .13 * q['h']) * v
    hop = 30 * q['h'] * math.sin(math.pi * .5 * up) * (1 - fall) ** .8 + 4 * math.exp(-((z - .70) / .05) ** 2)
    return v, tip, near, -SH * .30 + hop / UP + 30 * abs(math.sin(tip)) + 34 * abs(math.sin(near)), True


def floor_lines(B, e, u, t):
    """the joints of the buried floor, alight: u = how far they have run out from him"""
    it = []
    for s in (-1, 1):
        for y in (-122, -41, 40, 121):
            x1 = 34 + 160 * clamp(u * 1.15)
            it.append((s * 34, y, s * x1, y, 1.5, .85))
        for x in (34, 113, 192):
            k = clamp((u * 1.15 * 160 - (x - 34)) / 40)
            if k > 0:
                it.append((s * x, -41 - 81 * k + 0, s * x, 40 + 81 * k, 1.5, .85))
    m = B.streaks([(*q[:4], 2.6, 1.0) for q in it])
    n = sample('ridge', B.X / 130 + t * .2, B.Y / 130, 6)
    g = sstep(.22, .55, sample('fine', B.X / 90, B.Y / 90, 12) + .25 * u)     # the turf still hides a part of them
    B.cover(B.blur(m, .8) * g, DEEP * .22, .85 * min(1, e * 1.6))
    m = B.streaks([(*q[:4], 1.0, 1.0) for q in it]) * g
    B.add(heat((m * (.25 + 1.2 * n) + B.blur(m, 2.4) * .40) * e, JADE))


def raise_fists(ts, px=1.25):
    """origin = his feet, 1.2 s: the floor under the turf shows its joints, stones begin to dance"""
    r = random.Random(3)
    st = [(r.choice((-1, 1)) * r.uniform(40, 185), r.uniform(-112, 112), r.uniform(.2, .9), r.uniform(1.6, 4.4), r.randrange(6), r.random(), r.uniform(12, 40)) for _ in range(46)]
    for t in ts:
        B, L = HD(460, 330, 230, 185, px), HD(460, 330, 230, 185, px)
        k = smooth(clamp(t / 1.1))
        floor_lines(B, .35 + .75 * k, out3(clamp(t / .75)), t)
        g = np.exp(-((np.abs(B.X) - 113) / 92) ** 4 - (B.Y / 132) ** 4)
        B.add(heat(g * .16 * k * (.4 + 1.2 * sample('cloud', B.X / 150, B.Y / 110 - t * .4, 7)), JADE))
        for q in SLABS:                                                       # each spiral shows through the grass
            z = smooth(clamp((t - .35 - abs(q['x']) * .0022) / .4))
            u = SPIRAL * np.array([SW * .40, SW * .30])
            m = B.streaks([(q['x'] + u[i, 0], q['y'] + u[i, 1], q['x'] + u[i + 1, 0], q['y'] + u[i + 1, 1], 1.5, z) for i in range(len(u) - 1)])
            B.add(heat((m * .8 + B.blur(m, 2.0) * .4) * (.5 + .7 * k), JADE))
        rk = [(x, y - hh * abs(math.sin((t - b) * 9 + x)) * .5 * k - 2, s, kd, (po + t * .4) % 1, clamp((t - b) * 5), .15) for x, y, b, s, kd, po, hh in st if t > b]
        rubble(L, rk, 'stone')
        sparks(L, [(x + 6, y - 50 * ((t * .8 + po) % 1), x + 6, y - 50 * ((t * .8 + po) % 1) - 3, .5 + s * .15, k * math.sin(math.pi * ((t * .8 + po) % 1))) for x, y, b, s, kd, po, hh in st], JADE, 1.3)
        yield B, L


def slam(ts, px=1.25):
    """origin = his feet, 1.2 s"""
    db = [(s, y, Debris(16, 5 + i, (90, 330), (2, 7), a=(-math.pi * .72, -.1) if s > 0 else (-math.pi + .1, -math.pi * .28), spread=90, grav=440, born=(.02, .14))) for i, (s, y) in enumerate((s, y) for s in (-1, 1) for y in (-70, 8, 86))]
    sp = Spray(200, 5, (90, 460), (.2, .65), a=(-math.pi, 0), size=(.25, .9), born=(0, .16), grav=260, spread=(190, 100))
    ds = [T.Dust(9, 30 + i, 30, 66, (13, 26), (.55, 1.0), .5, 30) for i in range(6)]
    for t in ts:
        B, L = HD(560, 420, 280, 250, px), HD(560, 420, 280, 250, px)
        hit = math.exp(-t * 6)
        floor_lines(B, (1.5 * hit + .5) * (1 - smooth(prog(t, .5, 1.05))), 1.0, t)
        cracks(B, 0, 4, 120, clamp(t / .08), 1.3 * hit + .2 * (1 - smooth(prog(t, .5, 1.0))), JADE, 5, 10, FL, dark=1 - smooth(prog(t, .6, 1.1)), width=3.6)
        for i in range(2):
            z = clamp((t - .05 * i) / .45)
            if 0 < z < 1:
                shock(B, 0, 4, 40 + 190 * out3(z), 26 * (1 - z) + 3, 1.5 * (1 - z), t, JADE, .62, 5 + i)
        for q in SLABS:                                                       # the beds they leave
            v = slab_state(q, t)[0]
            z = t - q['b']
            if z > 0:
                g = np.clip((1 - np.maximum(np.abs(B.X - q['x']) / (SW * .52), np.abs(B.Y - q['y']) / 38)) * 9, 0, 1)
                B.cover(g * v, hexc('120c06') + DEEP * .15, .88)
                B.add(heat(np.exp(-(((B.X - q['x']) / 44) ** 2 + ((B.Y - q['y']) / 34) ** 2)) * (.9 * math.exp(-z * 7) + .22 * v), JADE))
        gone = smooth(prog(t, .78, 1.14))                                    # who stands on a flagstone stays in front of it
        n = .8 * sample('fine', B.X / 90, B.Y / 90, 4) + .2 * np.clip(np.abs(B.X) / 200, 0, 1)
        burnt(B, 'sentinel-floor', t, n, gone, JADE, rim=.6)
        for i, (s, y) in enumerate((s, y) for s in (-1, 1) for y in (-80, 0, 80)):
            T.puffs(B if y <= 0 else L, [(a, b, rr, al * .62, kk, tu) for a, b, rr, al, kk, tu in ds[i].at(t - .03, s * 112, y + 8)], DUST)
        pc = [p for s, y, d in db for p in d.at(t, s * 100, y, y + 10, (.7, 1.05))]
        rubble(L, pc[::2], 'soil')
        rubble(L, pc[1::2], 'stone')
        sparks(L, sp.at(t, 0, 0, 130), JADE, 1.5)
        flare(L, 0, -10, 190, 1.2 * hit, JADE, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ Trial Pulse
CX, CY, RR = 8, -112, 80                                                    # the ring stands round the heart in his chest


GW = 28                                                                      # how broad the ring is
GATEBOX, BURSTBOX = (330, 250, 165, 120), (480, 400, 240, 190)


def gate_state(i, t):
    """stone i of the ring: how far it has come, its distance from its place, its angle, the light in it"""
    last = smooth(prog(t, .74, .97))
    b = .04 + .075 * i
    z = clamp((t - b) / .20)
    return z, 86 * (1 - z) ** 2 + 3.5 * (1 - last), TAU * i / 8 + .4 + .5 * (1.2 * t + 1.4 * last), .30 * z + .9 * math.exp(-((t - b - .20) / .05) ** 2) + .8 * last


def gate(ts, px=1.5):
    """origin = his feet, 1 s: eight stones fly in one after another and close round his heart"""
    r = random.Random(4)
    lf = [(r.uniform(0, TAU), r.uniform(90, 160), r.uniform(0, .7), r.uniform(.22, .38), r.uniform(.6, 1.4), r.uniform(.4, 1.3)) for _ in range(110)]
    for t in ts:
        B, L = HD(350, 290, 175, 232, px), HD(350, 290, 175, 232, px)
        k = smooth(t)
        last = smooth(prog(t, .74, .97))
        rho = np.hypot(B.X - CX, B.Y - CY)
        n = sample('cloud', np.arctan2(B.Y - CY, B.X - CX) / TAU * 2 + t * .2, rho / 200, 5)
        B.cover(np.exp(-(rho / 96) ** 4) * k * (.35 + .4 * n), DEEP * .5, .62)
        vortex(B, CX, CY, RR * 1.05, .75 * k, t * 1.1, JADE, 5, 4, 2.0, 1.0, .10, 1.0)
        B.add(heat(np.exp(-((rho - RR + 15) / 3.0) ** 2) * (.5 + 1.2 * n) * k + np.exp(-((rho - RR - 16) / 2.0) ** 2) * .7 * last, JADE))
        lay(B, 'sentinel-lock', t, dx=CX, dy=CY)
        g = np.exp(-((L.X - CX) ** 2 + (L.Y - CY) ** 2) / (15 + 12 * k) ** 2)
        L.add(heat(g * (.55 * k + .9 * last), JADE))
        it = []
        for a, q0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (CX + math.cos(a + bend * u) * q0 * (1 - u) ** .8, CY + math.sin(a + bend * u) * q0 * (1 - u) ** .8)
                it.append((*f(max(0, z - .08)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it[::2], JADE, 1.1)
        sparks(B, it[1::2], JADE, 1.2)
        rf = np.hypot(B.X, B.Y / FL)
        B.add(heat((np.exp(-((rf - 74) / 3) ** 2) * .5 + np.exp(-(rf / 86) ** 2) * .22) * k, JADE))
        flare(L, CX, CY, 150 * (.3 + .7 * last), 1.3 * last, JADE, (0, math.pi / 2))
        yield B, L


def burst(ts, px=1.5):
    """origin = his feet, .8 s: the stamp; the gate flies apart"""
    sp = Spray(120, 5, (90, 460), (.2, .6), size=(.3, 1.1), born=(0, .06), grav=80, flat=.95)
    for t in ts:
        B, L = HD(480, 400, 240, 302, px), HD(480, 400, 240, 302, px)
        hit = math.exp(-t * 7)
        gone = smooth(prog(t, .28, .72))
        rays(B, CX, CY, 190, 1.0 * hit, t, JADE, 6)
        burnt(B, 'sentinel-fling', t, .8 * sample('fine', B.X / 80, B.Y / 80, 5) + .1, gone, JADE, rim=.6, dx=CX, dy=CY)
        cracks(B, 0, 4, 116, clamp(t / .07), 1.2 * hit + .2 * (1 - gone), JADE, 8, 9, FL, dark=1 - smooth(prog(t, .4, .75)), width=3.2)
        for i in range(2):
            z = clamp((t - .06 * i) / .5)
            if 0 < z < 1:
                shock(B, 0, 4, 30 + 150 * out3(z), 22 * (1 - z) + 3, 1.6 * (1 - z), t, JADE, FL, 5 + i)
        flare(L, CX, CY, 210, 1.6 * hit, JADE, (0, math.pi / 2))
        L.add(heat(np.exp(-((L.X - CX) ** 2 + (L.Y - CY) ** 2) / 34 ** 2) * .9 * hit, JADE))
        sparks(L, sp.at(t, CX, CY), JADE, 1.7)
        yield B, L


W0 = .5                                                                      # the breaker repeats after this


WAVEBOX = (330, 190, 235, 135)


def breaker(ts, px=1.5):
    """a wave that travels with its frame: origin = the ground under its crest, it runs towards +x"""
    r = random.Random(6)
    st = [(r.uniform(-20, 34), r.random(), r.uniform(20, 58), r.uniform(1.8, 5), r.randrange(6), r.random(), r.uniform(.8, 1.4)) for _ in range(20)]
    fo = [(r.random(), r.uniform(-1, 1), r.uniform(20, 90), r.uniform(.4, 1.3), r.uniform(0, TAU)) for _ in range(70)]
    for t in ts:
        B, L = HD(330, 190, 235, 135, px), HD(330, 190, 235, 135, px)
        ph = t / W0
        H = 88
        X, Y = B.X, B.Y
        # the lane under it
        g = np.exp(-(Y / 15) ** 2) * sstep(-230, -60, X) * sstep(56, 28, X)
        B.cover(g * .7, DEEP * .3, .7)
        B.add(heat(g * (.15 + 1.3 * sample('ridge', X / 256 + ph, Y / 90, 9)), JADE))
        g = np.exp(-(((B.X - 6) / 70) ** 2 + ((B.Y + 38) / 46) ** 2))            # light goes through it
        B.add(heat(g * .30, JADE))
        lay(B, 'sentinel-surf', t, dx=-20)                                    # the lip runs ahead of what strikes
        rk = []
        for x, b, h, s, kd, po, w in st:                                     # flagstone chips ride before it
            q = (b + ph) % 1
            rk.append((x + 34 - 96 * q, -h * 4 * q * (1 - q) - 2, s, kd, (po + q * 2) % 1, clamp(q * 8) * clamp((1 - q) * 5), .25))
        rubble(L, rk, 'stone')
        it = []
        for b, a, d, w, p in fo:
            q = (b + ph) % 1
            x, y = 40 - d * q * 1.8 + 8 * math.sin(p), -H * (.55 + .42 * a) * (1 - .3 * q)
            it.append((x + 7, y + 1, x, y + 14 * q * q, w, math.sin(math.pi * q)))
        sparks(L, it, JADE, 1.3)
        yield B, L


JOBS = {
    'sentinel-slam-raise': job(raise_fists, 1.2, 16),
    'sentinel-slam': job(slam, 1.2, 24),
    'sentinel-gate': job(gate, 1.0, 20),
    'sentinel-gate-burst': job(burst, .8, 24),
    'sentinel-breaker': job(breaker, W0, 24),
}
