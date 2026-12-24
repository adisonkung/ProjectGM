"""Elder Treant, F10. Heavy Root Slam — what he strikes into the ground comes up in front of him: three roots as thick as trunks swim through
the earth like serpents, in one arch after another. Entangling Roots — he drives his hands into the soil and a hand of wood closes
round every hero he chose; sap beats in its fingers for as long as it holds.

The roots, the hand and the turf are Blender models (b_roots.py) laid into the light drawn here."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import burnt, lay, put, shine
from kit import (TAU, Debris, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

F = 1 / 30
FL = .46
UP = math.sqrt(1 - FL * FL)
LIME, LEAF, SUN, PALE = hexc('a6de2c'), hexc('4c8c14'), hexc('ffd85a'), hexc('fdffdc')
SAP = [(0, LIME * 0), (.12, LEAF * .22), (.34, LEAF * .50 + LIME * .10), (.72, LIME * .95 + SUN * .25), (1.2, LIME * 1.8 + SUN * 1.6), (1.9, SUN * 3.2 + PALE * 1.6), (3.2, PALE * 8)]
SOIL, EARTH = hexc('1c120a') * .8, hexc('6b482c') * .62
LEAVES = (hexc('e2cf3c') * .95, hexc('a9c22e') * .85, hexc('6f9a26') * .8)


class HD(kit.HD):
    burn = (.10, .16, .04)


# ------------------------------------------------------------------ Heavy Root Slam
def slam_gather(ts, px=1.5):
    """origin = his feet, 1.5 s: he lifts a foot; light runs down his legs into the ground and the turf begins to work"""
    r = random.Random(2)
    lv = T.Leaves(26, 3, (20, 80), (5, 9), (.7, 1.2), spread=(120, 14), born=(.1, 1.1), grav=-30, cols=LEAVES)
    st = [(r.uniform(-120, 130), r.uniform(-14, 26), r.uniform(12, 50), r.uniform(.4, 1.1), r.uniform(1.6, 4.4), r.randrange(6), r.random(), r.uniform(-.5, .5)) for _ in range(22)]
    for t in ts:
        B, L = HD(380, 200, 170, 140, px), HD(380, 200, 170, 140, px)
        k = smooth(clamp(t / 1.2))
        cracks(B, 10, 4, 160, out3(k), .75 * k, SAP, 7, 10, FL, dark=k, width=3.8)
        B.add((np.exp(-(((B.X - 10) / 125) ** 2 + ((B.Y - 4) / (125 * FL)) ** 2)) * .12 * k)[..., None] * LIME)
        for i, (y, sd) in enumerate(((-58, 5), (6, 6), (64, 7))):           # something heavy moves under the grass
            u = clamp((t - .5 - .08 * i) / .9)
            if u > 0:
                x = 20 + 90 * u
                h = 9 * math.sin(math.pi * min(1, u * 1.2) * .5)
                d = np.exp(-(((B.X - x) / 34) ** 2 + ((B.Y - y + 4) / 9) ** 2))
                B.cover(d * .85, EARTH * (.5 + .9 * sample('fine', B.X / 60, B.Y / 60, sd))[..., None])
                for j in range(4):
                    put(B, 'treant-sods', (2 * i + j) % 6, x - 27 + 18 * j, y - h * (1 - abs(j - 1.5) / 2.4), .78 + .1 * (j % 2), .16 * (j - 1.5) + .07 * math.sin(t * 30 + j), clamp(u * 6))
                B.add(heat(np.exp(-(((B.X - x) / 30) ** 2 + ((B.Y - y - 3) / 3) ** 2)) * .8 * u, SAP))
        for z in (.55, .95, 1.30):
            u = (t - z) / .34
            if 0 < u < 1:
                shock(B, 10, 4, 24 + 110 * out3(u), 12, .7 * math.sin(math.pi * u), t, SAP, FL, 3)
        kit.rocks(L, [(x, y - v * max(0, t - b) ** 1.3, s, kd, (po + sp * t) % 1, clamp((t - b) / .1), .15 * k) for x, y, v, b, s, kd, po, sp in st if t > b], .6, SUN, (0, 0, 40), albedo=(.14, .11, .07))
        lv.draw(L, t, 0, 10, .10, SAP)
        yield B, L


# lane height, x where it breaks out, arches (span, height), thickness, seed, lag
SERPENT = ((-70, -64, ((104, 92), (84, 62)), 19, 5, .05), (-2, -58, ((112, 104), (88, 70)), 24, 9, .0), (62, -70, ((104, 74), (90, 52)), 19, 14, .08))
SLAM = (420, 300, 200, 196)
NP = 150


def serpent(i, t):
    """root i at time t, for the model and for the light on it: points of the world, radii, how far its head and its tail have come, sap"""
    y, x0, arches, w, sd, lag = SERPENT[i]
    head = clamp((t - lag) / .40) ** .8 * 1.22                              # the tip runs ahead; the body stays behind it
    tail = .95 * smooth(prog(t, 1.02 + lag, 1.52))
    x = x0 + 12 * out3(clamp(t / 1.2))
    out, tot, m = [], sum(q[0] for q in arches), NP // len(arches)
    for j, (sp, h) in enumerate(arches):                                    # true arches over the ground; one swells while the root runs through it
        s = np.linspace(0, 1, m)
        u = clamp((head - (x - x0) / tot) * 2.1)
        g = out3(u) * (1 + .12 * math.sin(math.pi * u))
        z = (h * (.55 + .45 * g) + 26) * np.sin(math.pi * s) ** .78 - 26
        out.append(np.stack([x + sp * s + 4 * np.sin(s * 9 + j), -y / FL + (16 - 10 * j) * np.sin(s * 5.2 + sd + j * 2) * np.sin(math.pi * s), z / UP], 1))
        x += sp * .93
    P = np.concatenate(out)
    k = np.linspace(0, 1, len(P))
    W = w * np.clip((head - k) / .34, 0, 1) ** .7 * (np.clip((k - tail) / .22, 0, 1) ** .7 if tail > 0 else 1) * (1 - .40 * k) * (1 + .07 * np.sin(k * 40 + sd))
    return P, W, head, tail, (1.3 + 5.0 * math.exp(-t * 2.2)) * (1 - smooth(prog(t, 1.10, 1.55)))


def slam(ts, px=1.25):
    """origin = the middle of the 3 x 3 cells in front of him"""
    db = Debris(96, 6, (110, 360), (2, 7), spread=170, grav=460, born=(0, .34))
    lv = T.Leaves(64, 8, (90, 330), (5, 10), (.7, 1.35), spread=(120, 40), born=(.02, .32), grav=120, cols=LEAVES)
    dst = T.Dust(44, 5, 80, 100, (13, 25), (.6, 1.1), FL)
    for t in ts:
        B, L = HD(*SLAM, px), HD(*SLAM, px)
        hit = math.exp(-(t / .06) ** 2)
        out = 1 - smooth(prog(t, 1.10, 1.52))
        left = 1 - smooth(prog(t, 1.40, 1.56))
        hot = math.exp(-t * 2.2)
        for i, (y, x0, ar, w, sd, lag) in enumerate(SERPENT):               # furrows, and the shadow of the roots in them
            run = out3(clamp((t - lag) / .30))
            q = sstep(17, 6, np.abs(B.Y - y - 3) + 12 * (sample('cloud', B.X / 80, B.Y / 60, sd) - .5)) * sstep(0, 14, B.X - x0 + 8) * sstep(0, 26, x0 + 214 * run - B.X)
            B.cover(q * .9 * out, SOIL + EARTH * (.6 * sample('fine', B.X / 60, B.Y / 40, sd))[..., None])
            B.add(heat(q * np.exp(-((B.Y - y - 3) / 6) ** 2) * (sample('ridge', B.X / 80, B.Y / 60 - t * .3, sd) ** 1.4) * (.4 + 1.9 * hot) * out, SAP))
        rays(B, -84, -6, 200, 1.1 * hit + .3 * hot * math.exp(-t * 4), t, SAP, 5, flat=.9, inner=.05)
        T.puffs(B, dst.at(t, front=False, alpha=.75), hexc('b8a070') * .85)
        lay(B, 'treant-serpents-far', t, left)
        lay(L, 'treant-serpents-near', t, left)
        for i, (y, x0, ar, w, sd, lag) in enumerate(SERPENT):               # light bursts out of every place where one breaks the ground
            for a in range(len(ar) + 1):
                hole = x0 + sum(q[0] * .93 for q in ar[:a]) + (4 if a == 0 else 8)
                u = (t - lag - .02 - .14 * a) / .4
                if u > 0:
                    (L if i else B).add(heat(np.exp(-(((L.X - hole) / 20) ** 2 + ((L.Y - y - 4) / 6) ** 2)) * 1.4 * math.exp(-u * 1.8), SAP))
        for b, s in ((0, 1.0), (.08, .6)):
            z = clamp((t - b) / .5)
            if 0 < z < 1:
                shock(L, -60, 0, 30 + 190 * out3(z), 20 * (1 - z) + 2, 1.5 * s * (1 - z) ** 1.5, t, SAP, .55, 3)
        T.puffs(L, dst.at(t, front=True, alpha=.65), hexc('b8a070') * .85)
        flare(L, -84, -8, 170, 1.5 * hit, SAP, (0, math.pi / 2))
        kit.rocks(L, db.at(t, -10, 0, 20, fade=(.8, 1.2)), .6, SUN, (0, -6, 36), albedo=(.15, .11, .07))
        lv.draw(L, t, 0, 0, .25 * hot, SAP, floor=30)
        yield B, L


_r = random.Random(6)
STABS = [(_r.uniform(-1, 1), _r.uniform(30, 58), _r.uniform(3.6, 5.8)) for _ in range(8)]                       # lean, height, thickness


def splinter(ts, px=1.5):
    """on every hero it hits: roots stab up at the feet, chips and leaves fly. Origin = the feet"""
    db = Debris(26, 6, (90, 260), (1.4, 4), spread=22, grav=430)
    lv = T.Leaves(16, 8, (90, 240), (5, 8), (.4, .75), spread=(14, 6), born=(0, .06), grav=160, cols=LEAVES)
    for t in ts:
        L = HD(170, 130, 85, 100, px)
        hit = math.exp(-(t / .05) ** 2)
        L.cover(np.exp(-((L.X / 30) ** 2 + (L.Y / 11) ** 2) ** 2) * .85 * (1 - smooth(prog(t, .30, .56))), SOIL)
        lay(L, 'treant-splinters', t, 1 - smooth(prog(t, .48, .56)))
        L.add(heat(np.exp(-((L.X / 26) ** 2 + ((L.Y + 6) / 16) ** 2)) * 1.6 * hit, SAP))
        shock(L, 0, 0, 14 + 46 * out3(clamp(t / .3)), 9, 1.2 * (1 - clamp(t / .3)) ** 1.3, t, SAP, FL, 4)
        kit.rocks(L, db.at(t, 0, 0, 6, fade=(.35, .55)), .6, SUN, (0, 0, 30), albedo=(.15, .11, .07))
        lv.draw(L, t, 0, -10, .15, SAP)
        yield L


# ------------------------------------------------------------------ Entangling Roots
def roots_call(ts, px=1.25):
    """origin = his feet, 2 s: sap light rains up into his raised hands and runs back down through him into the ground"""
    r = random.Random(7)
    mo = [(r.uniform(-130, 130), r.uniform(-16, 24), r.uniform(.0, 1.5), r.uniform(.45, .8), r.choice((-1, 1)), r.uniform(.6, 1.5), r.uniform(0, 6)) for _ in range(120)]
    lv = T.Leaves(30, 3, (20, 70), (5, 9), (.8, 1.4), spread=(110, 60), born=(.1, 1.4), grav=-24, cols=LEAVES)
    for t in ts:
        B, L = HD(400, 330, 200, 265, px), HD(400, 330, 200, 265, px)
        k = smooth(clamp(t / 1.7))
        cracks(B, 0, 4, 150, out3(clamp(t / 1.3)), .5 * k, SAP, 11, 9, FL, dark=k, width=4.4)
        rg = np.hypot(B.X, (B.Y - 4) / FL)                                  # roots swell under the grass and carry the light away
        out = sstep(16, -6, rg - 196 * out3(clamp((t - .15) / 1.4)))
        B.cover(np.exp(-((rg - 40) / 90) ** 2) * out * .30, SOIL)
        lay(B, 'treant-veins', 0, dy=4, mask=out)
        shine(B, 'treant-veins', 1, (.5 + .6 * k), out * (.35 + 1.5 * np.exp(-((np.mod(rg / 110 - t * 1.4, 1) - .5) / .17) ** 2)))
        rho = np.hypot(B.X, (B.Y - 4) / FL)
        B.add(heat(np.exp(-(rho / 62) ** 2) * .45 * k, SAP))
        hx, hy = 72, -184                                                   # his hands, lifted
        gr = smooth(clamp((t - .35) / 1.2))
        for s in (-1, 1):
            q = np.hypot(L.X - s * hx, L.Y - hy)
            n = sample('ridge', np.arctan2(L.Y - hy, L.X - s * hx) / TAU * 2 + t * .4, q / 90 - t * .5, 3)
            L.add(heat(np.exp(-((q - 15) / 9) ** 2) * (.15 + 1.1 * n) * gr * .9, SAP))
            q = np.hypot(B.X - s * hx, B.Y - hy)
            B.add(heat(np.exp(-(q / (22 + 12 * gr)) ** 2) * 1.3 * gr, SAP))
        it = []
        for x, y, b, lf, s, w, ph in mo:
            z = (t - b) / lf
            if 0 < z < 1:
                f = lambda q: (x + (s * hx - x) * q ** 1.6 + 16 * math.sin(math.pi * q) * math.sin(ph), y + (hy - y) * q ** 1.2)
                it.append((*f(max(0, z - .07)), *f(z), w, math.sin(math.pi * z) ** .6))
        sparks(L, it, SAP, 1.2)
        lv.draw(L, t, 0, -60, .12, SAP)
        for z in (.7, 1.2, 1.65):
            u = (t - z) / .4
            if 0 < u < 1:
                shock(B, 0, 4, 150 * out3(u), 11, .9 * (1 - u), t, SAP, FL, 3)
        yield B, L


# angle round the hero, reach, length, thickness, seed: four fingers behind and beside him, the thumb in front
HAND = ((-2.62, 45, 96, 10.5, 3), (-1.95, 41, 112, 11.5, 4), (-1.18, 41, 110, 11.5, 5), (-.50, 45, 92, 10.2, 6), (.95, 46, 84, 12.0, 7))
GRIP = .52                                                                    # how far it closes: the hero stays in sight between the claws
LOOP = 2.4


FIST = (230, 216, 115, 172)
POSES = [i / 14 for i in range(15)] + [1 + (i + 1) / 6 for i in range(6)] + [2 + (i + 1) / 8 for i in range(8)]


def pose_of(q):
    """0..1 it breaks out and closes, 1..2 it squeezes, 2..3 it lets go: out, shut, squeeze, sap, beat"""
    if q <= 1:
        t = q * .46
        return clamp(t / .20), GRIP * smooth(prog(t, .16, .42)), 0.0, 2.2 - 1.0 * q, q * .6
    if q <= 2:
        return 1.0, GRIP, q - 1, 1.2 + 1.2 * (q - 1), .6 + .5 * (q - 1)
    return 1.0, GRIP * (1 - .55 * (q - 2)), 0.0, 1.2 * (3 - q), .6


def finger3(a, seed, up, shut, squeeze=0.0):
    """one finger of wood in the round: points of the world and radii of the finger, then of its claw"""
    ro, h, w = next((r_, h_, w_) for a_, r_, h_, w_, s_ in HAND if s_ == seed)
    up = clamp(up * 1.15 - .05 * (seed - 3))
    n, thumb = 110, seed == 7
    k = np.linspace(0, 1, n)
    j1, j2 = (.44, .74) if thumb else (.40, .70)
    turn = np.interp(k, [0, j1 - .04, j1 + .04, j2 - .04, j2 + .04, 1], [0, .10, .95, 1.05, 1.60, 1.75] if thumb else [0, .06, .80, .88, 1.72, 1.95])
    ang = .42 * (1 - shut) + .10 - turn * (.22 + .80 * shut + .05 * squeeze)
    step = h * 1.30 / n
    rr, zz = ro + np.cumsum(np.sin(ang)) * step, np.cumsum(np.cos(ang)) * step
    zz = zz - (1 - out3(up)) * h * 1.25
    side = np.cumsum(np.clip(turn - .3, 0, 2)) * step * .42 * shut if thumb else 0
    c, s = math.cos(a), math.sin(a)
    if thumb:
        rr = np.maximum(rr, ro * .72)
    P = np.stack([c * rr - side + 2.4 * np.sin(k * 11 + seed), -s * rr / 1.0 + 2.4 * np.cos(k * 9 + seed), (zz - 5) / UP], 1)
    W = w * np.interp(k, [0, .08, j1 - .14, j1 - .02, j1 + .04, j1 + .14, j2 - .08, j2, j2 + .06, .9, 1], [1.42, 1.12, .80, 1.14, 1.12, .76, .78, 1.02, .90, .62, .50])
    d = P[-1] - P[-6]
    d /= np.linalg.norm(d) + 1e-6
    inward = np.array([-c, s, 0.0]) if not thumb else np.array([-1.0, .2, 0])
    e = np.linspace(0, 1, 40)[:, None]
    L0 = 25 if not thumb else 21
    C = P[-4] + d * L0 * e + (np.array([0, 0, -1.0]) * .7 + inward * .5) * (e ** 2) * L0 * .42
    return P, W, C, W[-1] * 1.12 * np.clip(1 - e[:, 0], 0, 1) ** .62 + .15


def fist(B, L, q, up, sap, gone=0.0):
    """the ground it came out of, and the hand itself in pose q"""
    rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
    B.cover(sstep(66 * up, 46 * up, rho + 18 * (sample('cloud', th * 3, rho / 90, 2) - .5)) * .9 * (1 - gone), SOIL + EARTH * (.5 * sample('fine', B.X / 50, B.Y / 40, 3))[..., None])
    B.add(heat(np.exp(-(rho / 38) ** 2) * (.25 + .7 * sample('ridge', B.X / 60, B.Y / 40 + 0, 5)) * sap * (1 - gone), SAP))
    n = .6 * sample('fine', B.X / 80, B.Y / 80, 4) + .4 * np.clip((B.Y + 150) / 160, 0, 1)
    burnt(B, 'treant-hand-far', q, n, gone, SAP, rim=.8)
    burnt(L, 'treant-hand-near', q, n, gone, SAP, rim=.8)


def grasp(ts, px=1.5):
    """origin = the hero's feet; the hand breaks out and closes. 1 s"""
    db = Debris(34, 6, (90, 290), (1.6, 5), spread=60, grav=440)
    lv = T.Leaves(26, 8, (80, 260), (5, 9), (.5, .95), spread=(50, 10), born=(0, .12), grav=130, cols=LEAVES)
    dst = T.Dust(22, 5, 40, 46, (9, 16), (.45, .8), FL)
    for t in ts:
        B, L = HD(230, 210, 115, 162, px), HD(230, 210, 115, 162, px)
        hit = math.exp(-(t / .06) ** 2)
        jolt = math.exp(-((t - .43) / .05) ** 2)
        sap = .45 + 1.6 * math.exp(-t * 3.5) + .9 * jolt
        T.puffs(B, dst.at(t, front=False), hexc('b8a070') * .85)
        fist(B, L, t / .46 if t < .43 else 1 + .8 * jolt, out3(clamp(t / .12)), sap)
        L.add(heat(np.exp(-((L.X / 44) ** 2 + ((L.Y + 10) / 26) ** 2)) * 1.3 * hit, SAP))
        shock(L, 0, 0, 26 + 78 * out3(clamp(t / .42)), 13, 1.5 * (1 - clamp(t / .42)) ** 1.4, t, SAP, FL, 4)
        if t > .4:
            shock(L, 0, 0, 40 + 60 * out3(clamp((t - .42) / .4)), 9, 1.1 * (1 - clamp((t - .42) / .4)) ** 1.4, t, SAP, FL, 5)
        T.puffs(L, dst.at(t, front=True, alpha=.65), hexc('b8a070') * .85)
        kit.rocks(L, db.at(t, 0, 0, 8, fade=(.6, .9)), .6, SUN, (0, 0, 30), albedo=(.15, .11, .07))
        lv.draw(L, t, 0, -14, .2 * math.exp(-t * 3), SAP, floor=20)
        yield B, L


def hold(ts, px=1.5):
    """as long as the root lasts: it tightens once in every loop"""
    r = random.Random(9)
    mo = [(r.uniform(-50, 50), r.uniform(-90, 8), r.random(), r.uniform(.8, 1.7), r.randrange(1, 3)) for _ in range(16)]
    for t in ts:
        B, L = HD(230, 210, 115, 162, px), HD(230, 210, 115, 162, px)
        u = t / LOOP
        sq = .5 - .5 * math.cos(TAU * u)
        sap = .45 + .55 * sq
        fist(B, L, 1 + sq, 1, sap)
        for x, y, ph, s, n in mo:
            z = (u * n + ph) % 1
            L.add(heat(np.exp(-(((L.X - x - 5 * math.sin(z * 6 + ph * 9)) ** 2 + (L.Y - y + 26 * z) ** 2) / s ** 2)) * 1.2 * math.sin(math.pi * z), SAP))
        yield B, L


def wither(ts, px=1.5):
    """it lets go and falls to chips and leaves"""
    lv = T.Leaves(44, 5, (10, 80), (5, 9), (.5, .95), spread=(46, 44), born=(0, .25), grav=60, cols=LEAVES)
    for t in ts:
        B, L = HD(230, 210, 115, 162, px), HD(230, 210, 115, 162, px)
        gone = smooth(prog(t, .04, .62))
        fist(B, L, 2 + clamp(t / .6), 1, .4 + .8 * math.exp(-t * 6), gone)
        lv.draw(L, t, 0, -50, .1, SAP, floor=30)
        yield B, L


JOBS = {
    'elder-treant-slam-gather': T.job(slam_gather, 1.5, 20),
    'elder-treant-slam': T.job(slam, 47 * F, 24),
    'elder-treant-splinter': T.job(splinter, 17 * F, 24, split=False),
    'elder-treant-roots-call': T.job(roots_call, 2, 16),
    'elder-treant-grasp': T.job(grasp, 1, 24),
    'elder-treant-hold': dict(fn=hold, ts=[LOOP * i / 24 for i in range(24)], ms=LOOP * 1000 / 24, split=True),
    'elder-treant-wither': T.job(wither, 21 * F, 24),
}
