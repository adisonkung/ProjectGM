"""Grand Training Sentinel, boss of the training grounds: cream stone, gold rims, the square spiral of his shoulder plates, a turquoise heart.
Training Slam — the drill floor lies under the turf; he strikes it and its slabs leap up on both sides, row after row, each with the
spiral burning in it. Trial Pulse — a ring of eight carved stones closes round his heart like a gate; when it is whole he stamps, the
ring flies apart and a breaker of turquoise light rolls down the lane both ways."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from sketch import screen, solids
from titan import job

FL = .46
TURQ, SEA, DEEP, MINT, GOLD, WHITE = hexc('38f0dc'), hexc('0fa8b4'), hexc('04363e'), hexc('d6fff6'), hexc('ffc24a'), hexc('fffaf0')
JADE = [(0, TURQ * 0), (.10, DEEP * .8), (.34, SEA * .42), (.72, SEA * .7 + TURQ * .55), (1.2, TURQ * 2.0), (1.9, TURQ * 2.4 + MINT * 2.0), (3.2, WHITE * 8)]
STONE, BRASS, SHADE = hexc('d9cdb8') * .74, hexc('d08a2a') * .80, hexc('7a6a54') * .6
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


SW, SD, SH = 66, 128, 15                                                    # a slab: wide, deep (it is seen flat), thick
SLABS = []
_r = random.Random(5)
for _side in (-1, 1):
    for _j, _x in enumerate((74, 152)):
        for _l, _y in enumerate((-80, 0, 80)):
            SLABS.append(dict(s=_side, x=_side * _x + _r.uniform(-3, 3), y=_y + _r.uniform(-3, 3), b=.015 + .075 * _j + .012 * abs(_l - 1) + _r.uniform(0, .02), h=_r.uniform(.72, 1.28), a=_r.uniform(.78, 1.2), w=_r.uniform(-.10, .10), i=len(SLABS)))


def slab(L, q, hop, a, b, e, alpha=1.0, gone=0.0):
    """a flagstone in the air: hop = how high, a = tipped outwards, b = towards the viewer"""
    w, d, h = SW / 2, SD / 2, SH
    c = np.array([(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)], np.float32)
    bev = 5.0
    lo = turn(c, a, b)
    mid = turn(c + np.array([0, 0, h - 4]), a, b)
    top = turn(np.array([(-w + bev, -d + bev * 2.6, h), (w - bev, -d + bev * 2.6, h), (w - bev, d - bev * 2.6, h), (-w + bev, d - bev * 2.6, h)], np.float32), a, b)
    shift = (q['x'], q['y'] - hop)
    f = [([lo[i], lo[(i + 1) % 4], mid[(i + 1) % 4], mid[i]], SHADE * 1.35, None) for i in range(4)]
    f += [([mid[i], mid[(i + 1) % 4], top[(i + 1) % 4], top[i]], BRASS * 1.25, None) for i in range(4)]
    f += [(list(top), STONE * 1.18, None), (list(lo[::-1]), SHADE * .6, None)]
    mask = None
    if gone > 0:
        mask = lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, 4 + q['i']))
    solids(L, f, kcol=(1.75, 1.65, 1.45), amb=(.46, .50, .60), alpha=alpha, mask=mask, seed=3 + q['i'], shift=shift, grain=.34, lit=[(0, 0, -60, TURQ * 1.4 * e, 70)])
    n = np.cross(top[1] - top[0], top[2] - top[0])
    if (n * np.array([0, -.94, .34])).sum() > 0 and gone < .5:                 # the spiral lies in the upper face
        u = SPIRAL * np.array([w - bev - 3, d - bev * 2.6 - 7]) * q['s'] ** 0
        p = screen(turn(np.stack([u[:, 0], u[:, 1], np.full(len(u), h + .3)], 1).astype(np.float32), a, b)) + np.asarray(shift, np.float32)
        it = [(*p[i], *p[i + 1], 2.6, 1.0) for i in range(len(p) - 1)]
        m = L.streaks(it)
        L.cover(L.blur(m, .5), DEEP * .5, .85 * (1 - gone))
        m = L.streaks([(*z[:4], 1.4, 1.0) for z in it])
        L.add(heat((m * 1.25 + L.blur(m, 2.2) * .55) * e * (1 - gone), JADE))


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
        kit.rocks(L, rk, .7, TURQ, (0, 0, 10), albedo=(.42, .38, .30))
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
        for q in sorted(SLABS, key=lambda q: (q['y'], -abs(q['x']))):
            z = t - q['b']
            A = B                                                             # who stands on a slab stays in front of it
            up = clamp(z / .10)
            fall = smooth(prog(z, .34, .66))
            v = out3(up) * (1 - fall ** 1.5)
            wob = 1 + .10 * math.exp(-z * 9) * math.sin(z * 40) if z > 0 else 1
            gone = smooth(prog(z, .62, .98))
            if z <= 0 or gone >= 1:
                continue
            g = np.exp(-(((B.X - q['x']) / 46) ** 2 + ((B.Y - q['y']) / 26) ** 2))
            B.cover(g * v, DEEP * .2, .80)
            B.add(heat(g * (.9 * math.exp(-z * 7) + .30 * v), JADE))
            bounce = 4 * math.exp(-((z - .70) / .05) ** 2)
            slab(A, q, (30 * q['h'] * math.sin(math.pi * .5 * up) * (1 - fall) ** .8 + bounce), (q['s'] * .66 * q['a'] + q['w']) * v * wob, (.10 + .16 * q['h']) * v, .50 + 1.1 * math.exp(-z * 6), 1.0, gone)
        for i, (s, y) in enumerate((s, y) for s in (-1, 1) for y in (-80, 0, 80)):
            T.puffs(B if y <= 0 else L, [(a, b, rr, al * .62, kk, tu) for a, b, rr, al, kk, tu in ds[i].at(t - .03, s * 112, y + 8)], DUST)
        kit.rocks(L, [p for s, y, d in db for p in d.at(t, s * 100, y, y + 10, (.7, 1.05), glow=.2 * hit)], .7, TURQ, (0, -10, 30), albedo=(.42, .38, .30))
        sparks(L, sp.at(t, 0, 0, 130), JADE, 1.5)
        flare(L, 0, -10, 190, 1.2 * hit, JADE, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ Trial Pulse
CX, CY, RR = 8, -112, 80                                                    # the ring stands round the heart in his chest


def segment(L, i, r, a, push, e, t, spin, alpha=1.0, gone=0.0, tilt=0.0):
    """one eighth of the gate: a carved arch stone, gold on its rims, light in its spiral"""
    half = TAU / 16 * .90
    R0, R1 = r - 14, r + 14
    n = 7
    cx, cz = CX + math.cos(a) * push, -CY + math.sin(a) * push
    P = lambda rr, aa: (cx + math.cos(aa) * rr, (cz + math.sin(aa) * rr) / .94)
    A = [a - half + 2 * half * j / (n - 1) for j in range(n)]
    f = []
    y0, y1 = -10, 10
    for j in range(n - 1):
        a0, a1 = A[j], A[j + 1]
        for ra, rb, col in ((R0, R0 + 4, BRASS * 1.2), (R0 + 4, R1 - 4, STONE * 1.15), (R1 - 4, R1, BRASS * 1.3)):
            q = [P(ra, a1), P(ra, a0), P(rb, a0), P(rb, a1)]
            f.append(([(x, y0, z) for x, z in q][::-1], col, None))
            f.append(([(x, y0, z) for x, z in q], col, None))
        for rr in (R0, R1):
            q = [P(rr, a0), P(rr, a1)]
            w = [(q[0][0], y0, q[0][1]), (q[1][0], y0, q[1][1]), (q[1][0], y1, q[1][1]), (q[0][0], y1, q[0][1])]
            f += [(w, BRASS * .8, None), (w[::-1], BRASS * .8, None)]
    for aa in (A[0], A[-1]):
        q = [P(R0, aa), P(R1, aa)]
        w = [(q[0][0], y0, q[0][1]), (q[1][0], y0, q[1][1]), (q[1][0], y1, q[1][1]), (q[0][0], y1, q[0][1])]
        f += [(w, SHADE * 1.2, None), (w[::-1], SHADE * 1.2, None)]
    mask = (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 70, Y / 70, 5 + i))) if gone > 0 else None
    solids(L, f, kcol=(1.7, 1.6, 1.4), amb=(.46, .50, .60), alpha=alpha, mask=mask, seed=11 + i, grain=.30, lit=[(CX, -40, -CY, TURQ * 1.6 * e, 60)])
    # the spiral in the middle of the stone, and light in the joint
    mx, my = CX + math.cos(a) * (push + r), CY - math.sin(a) * (push + r)
    s = SPIRAL * 10.5
    ca, sa = math.cos(-a + math.pi / 2), math.sin(-a + math.pi / 2)
    p = np.stack([mx + s[:, 0] * ca - s[:, 1] * sa, my + 3.4 + s[:, 0] * sa + s[:, 1] * ca], 1)
    L.cover(L.streaks([(*p[j], *p[j + 1], 2.0, 1.0) for j in range(len(p) - 1)]), DEEP * .5, .8 * (1 - gone) * alpha)
    m = L.streaks([(*p[j], *p[j + 1], .9, 1.0) for j in range(len(p) - 1)])
    L.add(heat((m * 1.1 + L.blur(m, 1.4) * .25) * min(1.3, e) * (1 - gone) * alpha, JADE))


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
        spin = 1.2 * t + 1.4 * last
        for i in range(8):
            b = .04 + .075 * i
            z = clamp((t - b) / .20)
            if z <= 0:
                continue
            push = 86 * (1 - z) ** 2 + 3.5 * (1 - last)
            jolt = math.exp(-((t - b - .20) / .05) ** 2)
            segment(B, i, RR, TAU * i / 8 + .4 + spin * .5, push, .40 + .9 * jolt + .8 * last, t, 0, clamp(z * 4))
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
        B, L = HD(440, 330, 220, 250, px), HD(440, 330, 220, 250, px)
        hit = math.exp(-t * 7)
        gone = smooth(prog(t, .28, .72))
        rays(B, CX, CY, 190, 1.0 * hit, t, JADE, 6)
        for i in range(8):
            segment(B, i, RR, TAU * i / 8 + .4 + (1.2 + 1.4) * .5 + .5 * t, 6 + 92 * out3(clamp(t / .5)), .7 + 1.3 * hit, t, 0, 1.0, gone)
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


def breaker(ts, px=1.5):
    """a wave that travels with its frame: origin = the ground under its crest, it runs towards +x"""
    r = random.Random(6)
    st = [(r.uniform(-20, 34), r.random(), r.uniform(20, 58), r.uniform(1.8, 5), r.randrange(6), r.random(), r.uniform(.8, 1.4)) for _ in range(20)]
    fo = [(r.random(), r.uniform(-1, 1), r.uniform(20, 90), r.uniform(.4, 1.3), r.uniform(0, TAU)) for _ in range(70)]
    for t in ts:
        B, L = HD(330, 190, 235, 135, px), HD(330, 190, 235, 135, px)
        ph = t / W0
        X, Y = B.X, B.Y
        # the body: a breaker of light, hollow in front, its lip thrown forward; everything inside flows, and closes after one round
        H = 96
        v = np.clip(-Y / H, 0, 1.4)
        front = 26 - 44 * np.maximum(np.sin(math.pi * np.clip(v, 0, 1)), 0) ** 1.2 + 34 * np.clip(v, 0, 1.2) ** 3 + 2.4 * np.sin((v * 3 + ph) * TAU)
        back = 128 * np.clip(1 - v, 0, 1) ** .9 + 30
        u = (front - X) / back
        n1 = sample('ridge', (X + .7 * Y) / 256 + ph, (Y - .25 * X) / 128, 7)
        n2 = sample('cloud', X / 256 + ph, Y / 128, 8)
        n3 = sample('ridge', X / 128 + ph, Y / 64 + .2, 9)
        inside = sstep(-.02, .04, u) * np.clip(1 - u, 0, 1) ** .55 * sstep(1.12, .92, v + .20 * (n2 - .5)) * sstep(4, -3, Y)
        inside = inside * sstep(-.05, .30, 1.05 - u - .55 * (1 - n2))
        B.cover(inside, DEEP * .55 + SEA * (.22 + .75 * n2 * np.clip(1 - u, 0, 1))[..., None] + TURQ * (.16 * n3 ** 2)[..., None], .92)
        B.add(heat(inside * (.14 + 1.9 * n1 ** 2 + 1.0 * n3 ** 2.4) * (.55 + .8 * v), JADE))
        edge = np.exp(-np.abs(X - front) / 3.2) * sstep(1.10, .94, v) * sstep(5, -2, Y)
        B.add(heat(edge * (.7 + .9 * n1), JADE))
        lx, ly = 48 + 3 * math.sin(ph * TAU), -H * .92                       # the lip curls over and breaks into foam
        q = np.hypot((X - lx + 20) / 1.5, Y - ly) - 14
        lip = np.exp(-(q / 5.5) ** 2) * sstep(-6, 10, X - lx + 26) * sstep(.2, .55, n2 + .35)
        B.cover(lip, MINT * .80, .75)
        B.add(heat(lip * (.35 + 1.0 * n3), JADE))
        foam = np.exp(-((v - .93 - .06 * n2) / .06) ** 2) * sstep(-34, 14, X) * sstep(56, 34, X)
        B.cover(foam * sstep(.35, .6, n3 + .2), MINT * .85, .8)
        # the lane under it
        g = np.exp(-(Y / 15) ** 2) * sstep(-230, -60, X) * sstep(56, 28, X)
        B.cover(g * .7, DEEP * .3, .7)
        B.add(heat(g * (.15 + 1.3 * sample('ridge', X / 256 + ph, Y / 90, 9)), JADE))
        rk = []
        for x, b, h, s, kd, po, w in st:                                     # flagstone chips ride before it
            q = (b + ph) % 1
            rk.append((x + 34 - 96 * q, -h * 4 * q * (1 - q) - 2, s, kd, (po + q * 2) % 1, clamp(q * 8) * clamp((1 - q) * 5), .25))
        kit.rocks(L, rk, .7, TURQ, (20, -40, 30), albedo=(.42, .38, .30))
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
