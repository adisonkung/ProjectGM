"""Elder Treant, F10. Heavy Root Slam — what he strikes into the ground comes up in front of him: three roots as thick as trunks swim through
the earth like serpents, in one arch after another. Entangling Roots — he drives his hands into the soil and a hand of wood closes
round every hero he chose; sap beats in its fingers for as long as it holds."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

F = 1 / 30
FL = .46
LIME, LEAF, SUN, PALE = hexc('a6de2c'), hexc('4c8c14'), hexc('ffd85a'), hexc('fdffdc')
SAP = [(0, LIME * 0), (.12, LEAF * .22), (.34, LEAF * .50 + LIME * .10), (.72, LIME * .95 + SUN * .25), (1.2, LIME * 1.8 + SUN * 1.6), (1.9, SUN * 3.2 + PALE * 1.6), (3.2, PALE * 8)]
WOOD, OLD, MOSS = hexc('a06c44') * .92, hexc('7a4c30') * .85, hexc('7c9a2c') * .80
SOIL, TURF, EARTH = hexc('1c120a') * .8, hexc('5f8a2a') * .60, hexc('6b482c') * .62
LEAVES = (hexc('e2cf3c') * .95, hexc('a9c22e') * .85, hexc('6f9a26') * .8)
KW = dict(kcol=(1.65, 1.5, 1.2), amb=(.36, .42, .40), moss=MOSS)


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
                    T.slab(B, x - 26 + 17 * j, y - h * (1 - abs(j - 1.5) / 2.4), 13, 5.5, .35 * (j - 1.5) + .1 * math.sin(t * 30 + j), 10 * i + j, TURF, EARTH, LIME * .10)
                B.add(heat(np.exp(-(((B.X - x) / 30) ** 2 + ((B.Y - y - 3) / 3) ** 2)) * .8 * u, SAP))
        for z in (.55, .95, 1.30):
            u = (t - z) / .34
            if 0 < u < 1:
                shock(B, 10, 4, 24 + 110 * out3(u), 12, .7 * math.sin(math.pi * u), t, SAP, FL, 3)
        kit.rocks(L, [(x, y - v * max(0, t - b) ** 1.3, s, kd, (po + sp * t) % 1, clamp((t - b) / .1), .15 * k) for x, y, v, b, s, kd, po, sp in st if t > b], .6, SUN, (0, 0, 40), albedo=(.14, .11, .07))
        lv.draw(L, t, 0, 10, .10, SAP)
        yield B, L


# lane height, x where it breaks out, arches (span, height), thickness, seed, lag
SERPENT = ((-70, -64, ((104, 92), (84, 62)), 21, 5, .05), (-2, -58, ((112, 104), (88, 70)), 27, 9, .0), (62, -70, ((104, 74), (90, 52)), 21, 14, .08))


def way(y, x0, arches, t, head):
    """the path of one root: true arches over the ground with short stretches underneath; an arch swells while the root runs through it"""
    out = []
    x, tot = x0, sum(q[0] for q in arches)
    for i, (sp, h) in enumerate(arches):
        s = np.linspace(0, 1, 74)
        u = clamp((head - (x - x0) / tot) * 2.1)
        g = out3(u) * (1 + .12 * math.sin(math.pi * clamp(u * 1.0)))
        out.append(np.stack([x + sp * s + 4 * np.sin(s * 9 + i), y + 26 - (h * (.55 + .45 * g) + 26) * np.sin(math.pi * s) ** .78], 1))
        x += sp * .93
    return np.concatenate(out).astype(np.float32)


def slam(ts, px=1.25):
    """origin = the middle of the 3 x 3 cells in front of him"""
    db = Debris(96, 6, (110, 360), (2, 7), spread=170, grav=460, born=(0, .34))
    lv = T.Leaves(64, 8, (90, 330), (5, 10), (.7, 1.35), spread=(120, 40), born=(.02, .32), grav=120, cols=LEAVES)
    dst = T.Dust(44, 5, 80, 100, (13, 25), (.6, 1.1), FL)
    r = random.Random(4)
    slabs = [(i, j, r.uniform(-15, 15), r.uniform(10, 19), r.uniform(.4, 1.1) * r.choice((-1, 1)), r.uniform(26, 70), r.randrange(99)) for i in range(3) for j in range(3) for _ in range(4)]
    for t in ts:
        B, L = HD(420, 300, 200, 196, px), HD(420, 300, 200, 196, px)
        hit = math.exp(-(t / .06) ** 2)
        gone = smooth(prog(t, 1.10, 1.55))
        out = 1 - gone
        hot = math.exp(-t * 2.2)
        rho, th = np.hypot(B.X, B.Y / .62), np.arctan2(B.Y / .62, B.X) / TAU
        for i, (y, x0, ar, w, sd, lag) in enumerate(SERPENT):               # furrows
            run = out3(clamp((t - lag) / .30))
            q = sstep(17, 6, np.abs(B.Y - y - 3) + 12 * (sample('cloud', B.X / 80, B.Y / 60, sd) - .5)) * sstep(0, 14, B.X - x0 + 8) * sstep(0, 26, x0 + 214 * run - B.X)
            B.cover(q * .9 * out, SOIL + EARTH * (.7 * sample('fine', B.X / 60, B.Y / 40, sd))[..., None])
            B.add(heat(q * np.exp(-((B.Y - y - 3) / 6) ** 2) * (sample('ridge', B.X / 80, B.Y / 60 - t * .3, sd) ** 1.4) * (.5 + 2.0 * hot) * out, SAP))
        rays(B, -84, -6, 200, 1.1 * hit + .3 * hot * math.exp(-t * 4), t, SAP, 5, flat=.9, inner=.05)
        T.puffs(B, dst.at(t, front=False, alpha=.75), hexc('b8a070') * .85)
        for i in (0, 1, 2):
            y, x0, ar, w, sd, lag = SERPENT[i]
            A = B if i == 0 else L
            head = clamp((t - lag) / .40) ** .8 * 1.22                      # the tip runs ahead; the body stays behind it
            p = way(y, x0 + 12 * out3(clamp(t / 1.2)), ar, t, head)
            m = len(p)
            tail = 1.05 * smooth(prog(t, 1.02 + lag, 1.52)) * .9
            k = np.linspace(0, 1, m)
            on = np.flatnonzero((k <= head) & (k >= tail))
            if len(on) < 6:
                continue
            # width: heavy in the middle, drawn out toward the head
            ww = w * np.clip((head - k) / .34, 0, 1) ** .7 * (np.clip((k - tail) / .22, 0, 1) ** .7 if tail > 0 else 1) * (1 - .42 * k) * (1 + .07 * np.sin(k * 40 + sd))
            kw = dict(KW, under=LIME * (1.2 * hot + .25), foot=y + 6, reach=34, stops=SAP, sap=(1.0 + 1.8 * hot) * out, run=t * 1.6, below=y + 7, gone=gone * .8)
            # thin roots run along the trunk
            up = p[on].copy()
            T.bark(A, up, ww[on], WOOD, seed=sd, knots=.10, **kw)
            nn = np.gradient(up, axis=0)
            nn = np.stack([nn[:, 1], -nn[:, 0]], 1) / (np.hypot(nn[:, 0], nn[:, 1])[:, None] + 1e-6)
            for j in (0, 1):
                T.bark(A, up + nn * (np.sin(k[on] * 15 + j * 3 + sd) * ww[on] * .60)[:, None], ww[on] * .27, OLD, seed=sd + 20 + j, **kw)
            for q0 in np.arange(.06, 1, .085):                              # twigs with leaves break out of its back
                if tail < q0 < head - .16:
                    j = int(q0 * (m - 1))
                    if p[j, 1] < y - 30:
                        g = clamp((head - .16 - q0) / .18)
                        ang = -math.pi / 2 + .9 * math.sin(q0 * 50 + sd)
                        ln = (15 + 9 * math.sin(q0 * 31)) * g
                        bx, by = p[j] + np.array([0, -ww[j] * .7])
                        tw = curve([(bx, by), (bx + math.cos(ang) * ln * .5 + 2, by + math.sin(ang) * ln * .5), (bx + math.cos(ang) * ln, by + math.sin(ang) * ln)], 8)
                        T.bark(A, tw, np.linspace(1.9, .5, 8), OLD, seed=j, gone=gone, **KW)
                        for z in (.55, .8, 1.0):
                            T.leaf(A, *(tw[int(z * 7)] + np.array([3 * math.sin(z * 9 + j), -2])), 8.5 * g, ang + math.sin(z * 20 + j) * 1.1, .75 + .25 * math.sin(t * 5 + j), LEAVES[j % 3], (1 - gone))
            x = x0
            for a in range(len(ar) + 1):                                    # turf thrown aside where it breaks the ground
                hole = x0 + sum(q[0] * .93 for q in ar[:a]) + (4 if a == 0 else 8)
                u = (t - lag - .02 - .14 * a) / .4
                if u > 0:
                    e = math.exp(-u * 1.6)
                    A.add(heat(np.exp(-(((A.X - hole) / 20) ** 2 + ((A.Y - y - 4) / 6) ** 2)) * 1.5 * e, SAP))
                    for ii, jj, dx, sz, tl, v, s2 in slabs:
                        if ii == i and jj == a:
                            z = min(1, u * 1.7)
                            yy = y + 6 - v * 4 * z * (1 - z) * .9
                            T.slab(A, hole + dx * (.6 + 1.0 * z), yy, sz * .8, sz * .36, tl * (.3 + z), s2, TURF, EARTH, LIME * .25 * e, alpha=1 - gone)
        for b, s in ((0, 1.0), (.08, .6)):
            z = clamp((t - b) / .5)
            if 0 < z < 1:
                shock(L, -60, 0, 30 + 190 * out3(z), 20 * (1 - z) + 2, 1.5 * s * (1 - z) ** 1.5, t, SAP, .55, 3)
        T.puffs(L, dst.at(t, front=True, alpha=.65), hexc('b8a070') * .85)
        flare(L, -84, -8, 170, 1.5 * hit, SAP, (0, math.pi / 2))
        kit.rocks(L, db.at(t, -10, 0, 20, fade=(.8, 1.2)), .6, SUN, (0, -6, 36), albedo=(.15, .11, .07))
        lv.draw(L, t, 0, 0, .25 * hot, SAP, floor=30)
        yield B, L


def splinter(ts, px=1.5):
    """on every hero it hits: roots stab up at the feet, chips and leaves fly. Origin = the feet"""
    db = Debris(26, 6, (90, 260), (1.4, 4), spread=22, grav=430)
    lv = T.Leaves(16, 8, (90, 240), (5, 8), (.4, .75), spread=(14, 6), born=(0, .06), grav=160, cols=LEAVES)
    r = random.Random(6)
    sp = [(r.uniform(-1, 1), r.uniform(26, 52), r.uniform(3.2, 5.2), i) for i in range(7)]
    for t in ts:
        L = HD(170, 130, 85, 100, px)
        gone = smooth(prog(t, .30, .56))
        hit = math.exp(-(t / .05) ** 2)
        L.cover(np.exp(-((L.X / 30) ** 2 + (L.Y / 11) ** 2) ** 2) * .85 * (1 - gone), SOIL)
        for a, ln, w, i in sorted(sp, key=lambda q: -abs(q[0])):
            u = out3(clamp((t - .008 * i) / .10)) * (1 - .3 * gone)
            p = curve([(a * 16, 5), (a * 24, -ln * .45 * u), (a * 34 + 4 * math.sin(i), -ln * u)], 16)
            T.bark(L, p, np.linspace(w, .5, 16), WOOD, seed=i, below=5, gone=gone, stops=SAP, sap=1.2 * (1 - gone), run=t * 3, under=LIME, reach=24, **KW)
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
    veins = []
    for i in range(13):
        a = TAU * (i + r.uniform(-.25, .25)) / 13
        q = r.uniform(95, 180)
        veins.append(([(0, 4)] + [(math.cos(a + .34 * math.sin(k * 6 + i)) * q * k, 4 + math.sin(a + .34 * math.sin(k * 6 + i)) * q * k * FL) for k in (.3, .55, .8, 1)], i))
    for t in ts:
        B, L = HD(400, 330, 200, 265, px), HD(400, 330, 200, 265, px)
        k = smooth(clamp(t / 1.7))
        e = .5 + .5 * k
        cracks(B, 0, 4, 150, out3(clamp(t / 1.3)), .5 * k, SAP, 11, 9, FL, dark=k, width=4.4)
        for pts, i in veins:                                                # roots swell under the grass and carry the light away
            q = out3(clamp((t - .25 - .03 * i) / 1.2))
            if q > .05:
                p = curve(pts, 40)[:max(4, int(40 * q))]
                T.bark(B, p, np.linspace(4.4, .9, 40)[:len(p)], OLD * .8, seed=i, knots=.2, stops=SAP, sap=2.2 * e, run=t * 1.4, under=LIME * .4, foot=10, reach=60, **KW)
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
HAND = ((-2.62, 43, 104, 12.5, 3), (-1.95, 40, 122, 13.5, 4), (-1.18, 40, 120, 13.5, 5), (-.50, 43, 100, 12.0, 6), (.95, 45, 92, 14.5, 7))
GRIP = .37                                                                    # how far it closes: the hero stays in sight between the claws
LOOP = 2.4
NAIL = hexc('d9b98a') * .85


def finger(A, a, ro, h, w, seed, up, shut, t, sap, gone=0.0, squeeze=0.0):
    """one finger of wood out of the ground: up = how far out, shut = how far it has closed over him"""
    if up <= .04:
        return
    c, s = math.cos(a), math.sin(a)
    n = 60
    k = np.linspace(0, 1, n)
    thumb = seed == 7
    j1, j2 = (.40, .70) if not thumb else (.44, .74)
    # three bones and two hard joints
    turn = np.interp(k, [0, j1 - .03, j1 + .03, j2 - .03, j2 + .03, 1], [0, .06, .80, .88, 1.72, 1.95] if not thumb else [0, .10, .95, 1.05, 1.60, 1.75])
    ang = .42 * (1 - shut) + .10 - turn * (.22 + .80 * shut + .04 * squeeze)
    step = h * 1.30 / n
    rr, zz = ro + np.cumsum(np.sin(ang)) * step, np.cumsum(np.cos(ang)) * step
    rise = (1 - out3(up)) * h * 1.15
    # the thumb does not fold over the middle but across him, toward the fingers on the far side
    side = np.cumsum(np.clip(turn - .3, 0, 2)) * step * .42 * shut if thumb else 0
    x, y = c * rr - side, s * (rr if not thumb else np.maximum(rr, ro * .72)) * FL - zz + rise
    foot = s * ro * FL + 6
    ww = w * np.interp(k, [0, .08, j1 - .14, j1 - .02, j1 + .04, j1 + .14, j2 - .08, j2, j2 + .06, .88, 1], [1.30, 1.05, .74, 1.08, 1.06, .70, .74, .98, .84, .56, .30])
    pts = np.stack([x, y], 1)
    kw = dict(KW, under=LIME * .5 * sap, foot=foot, reach=40, stops=SAP, sap=1.7 * sap, run=t, below=foot, gone=gone)
    d = np.gradient(pts, axis=0)
    nn = np.stack([d[:, 1], -d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6)
    m = int(n * .86)
    T.bark(A, pts[:m], ww[:m], WOOD, seed=seed, knots=.05, **kw)
    for j in (0, 1):                                                        # sinews
        T.bark(A, pts[:m] + nn[:m] * (np.sin(k[:m] * 8 + j * 2.6 + seed) * ww[:m] * .55)[:, None], ww[:m] * .27, OLD, seed=seed + 10 + j, **kw)
    # the claw: pale heartwood, hooked
    e = pts[m - 3:m + 1]
    dr = pts[m] - pts[m - 4]
    dr = dr / (np.hypot(*dr) + 1e-6)
    hook = np.array([dr[1], -dr[0]]) * (1 if c < 0 else -1) * (1 if not thumb else -1)
    L0 = 24 if not thumb else 20
    cl = curve([pts[m - 3], pts[m] + dr * L0 * .35, pts[m] + dr * L0 * .72 - hook * 2.5, pts[m] + dr * L0 - hook * 7], 16)
    T.bark(A, cl, np.linspace(ww[m] * 1.02, .4, 16), NAIL, seed=seed + 30, rough=.45, kcol=(1.7, 1.55, 1.3), amb=(.40, .42, .40), gone=gone, below=foot)
    if gone < .4 and shut > .16:
        for q0 in (j1, j2):                                                 # leaves on the knuckles
            i = int(q0 * n)
            for z in range(3):
                T.leaf(A, x[i] + c * 6 + 5 * math.sin(z * 2 + seed), y[i] - 8 - 2 * z, 9, -1.2 + z * .9 + .15 * math.sin(TAU * t + z + seed), .8, LEAVES[(z + seed) % 3], clamp((shut - .16) * 6) * (1 - gone * 2.5))


def wrist(B, L, up, t, sap, gone=0.0):
    """the ground it came out of: broken turf, roots that run into it"""
    rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
    B.cover(sstep(66 * up, 46 * up, rho + 18 * (sample('cloud', th * 3, rho / 90, 2) - .5)) * .9 * (1 - gone), SOIL + EARTH * (.5 * sample('fine', B.X / 50, B.Y / 40, 3))[..., None])
    B.add(heat(np.exp(-(rho / 38) ** 2) * (.25 + .7 * sample('ridge', B.X / 60, B.Y / 40 + 0, 5)) * sap * (1 - gone), SAP))
    if up > .5:
        for i, (a, ro, h, w, sd) in enumerate(HAND):                        # the roots of the fingers run together under his feet
            c, z = math.cos(a), math.sin(a)
            T.bark(B, curve([(c * ro * 1.05, 5 + z * ro * FL), (c * ro * .5, 7 + z * ro * FL * .5), (4 * c, 7)], 14) * np.array([1, .86], np.float32), np.linspace(w * .95, w * .7, 14), WOOD * .8, seed=40 + i, knots=.1, stops=SAP, sap=1.2 * sap, run=t, gone=gone, alpha=clamp(up * 2 - 1), **KW)
    r = random.Random(8)
    for i in range(11):
        a = TAU * (i + r.uniform(-.2, .2)) / 11
        A = B if math.sin(a) < .25 else L
        q = 58 * up * r.uniform(.9, 1.12)
        T.slab(A, math.cos(a) * q, 2 + math.sin(a) * q * FL, r.uniform(8, 13), r.uniform(3.8, 5.6), .55 * math.cos(a) * r.uniform(.5, 1.2), i, TURF, EARTH, LIME * .05 * sap, alpha=1 - gone)


def grasp(ts, px=1.5):
    """origin = the hero's feet; the hand breaks out and closes. 1 s"""
    db = Debris(34, 6, (90, 290), (1.6, 5), spread=60, grav=440)
    lv = T.Leaves(26, 8, (80, 260), (5, 9), (.5, .95), spread=(50, 10), born=(0, .12), grav=130, cols=LEAVES)
    dst = T.Dust(22, 5, 40, 46, (9, 16), (.45, .8), FL)
    for t in ts:
        B, L = HD(230, 210, 115, 162, px), HD(230, 210, 115, 162, px)
        hit = math.exp(-(t / .06) ** 2)
        up = clamp(t / .20)
        shut = smooth(prog(t, .16, .42))
        jolt = math.exp(-((t - .43) / .05) ** 2)
        sap = .45 + 1.6 * math.exp(-t * 3.5) + .9 * jolt
        wrist(B, L, out3(clamp(t / .12)), 0, sap)
        T.puffs(B, dst.at(t, front=False), hexc('b8a070') * .85)
        for a, ro, h, w, sd in sorted(HAND, key=lambda q: math.sin(q[0])):
            finger(B if math.sin(a) < .3 else L, a, ro, h, w, sd, clamp((t - .015 * (sd - 3)) / .20), GRIP * shut * (1 + .10 * jolt), t / LOOP, sap)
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
        wrist(B, L, 1, 0, sap)
        for a, ro, h, w, sd in sorted(HAND, key=lambda q: math.sin(q[0])):
            finger(B if math.sin(a) < .3 else L, a, ro, h, w, sd, 1, GRIP, u, sap, squeeze=sq)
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
        for a, ro, h, w, sd in sorted(HAND, key=lambda q: math.sin(q[0])):
            finger(B if math.sin(a) < .3 else L, a, ro, h, w, sd, 1, GRIP * (1 - .5 * smooth(clamp(t / .6))), t / LOOP, .5 + 1.2 * math.exp(-t * 6), gone=gone)
        wrist(B, L, 1, 0, .4, gone)
        lv.draw(L, t, 0, -50, .1, SAP, floor=30)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'elder-treant-slam-gather': dict(fn=slam_gather, ts=S(0, 1.5, 1 / 24), ms=1000 / 24, split=True),
    'elder-treant-slam': dict(fn=slam, ts=S(0, 47 * F), ms=1000 / 30, split=True),
    'elder-treant-splinter': dict(fn=splinter, ts=S(0, 17 * F), ms=1000 / 30),
    'elder-treant-roots-call': dict(fn=roots_call, ts=S(0, 2, 1 / 24), ms=1000 / 24, split=True),
    'elder-treant-grasp': dict(fn=grasp, ts=S(0, 1), ms=1000 / 30, split=True),
    'elder-treant-hold': dict(fn=hold, ts=[LOOP * i / 36 for i in range(36)], ms=LOOP * 1000 / 36, split=True),
    'elder-treant-wither': dict(fn=wither, ts=S(0, 21 * F), ms=1000 / 30, split=True),
}
