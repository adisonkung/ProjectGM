"""Sylvara S1 Emerald Piercer — thorn vines wind round one arrow; it goes through and a tree of light grows out of the wound. (draft)"""
import math
import random

import cv2
import numpy as np

import kit
from extra import hoop, mach
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, relit, sample, smooth, sparks, sstep, tube)
from sketch import crystal, needle
from sylvara import AMB, BARK, GLOW, GOLD, LEAF, LIT, PALE, SAP, leaf, leafy, soft

INK = hexc('07160a')
AMBER = [(0, GOLD * 0), (.2, GOLD * .4), (.8, GOLD * 1.5), (2, PALE * 5), (4, PALE * 9)]
GEM = (hexc('06401f'), hexc('27c25a'), hexc('e6ffd0'))
F = 1 / 40


class HD(kit.HD):
    burn = (.12, .14, .05)


def lit_leaf(L, x, y, s, a, warm, glow, alpha=1.0):
    """a leaf of light: lime at the stalk side of the tree, gold at its edge"""
    N, A = leafy()
    c = hexc('0d8f3e') * (1 - warm) + (hexc('3fd04a') * .8 + SAP * .06) * warm
    relit(L, N, A, x + math.cos(a) * s * .5, y + math.sin(a) * s * .5, s / 120, a, soft(c, SAP, .30 + 1.3 * glow, .8), alpha)


def helix(L, x0, x1, r0, r1, turns, phase, w, front, t, glow=1.0, seed=1):
    """a thorny vine wound round the shaft; only its near or its far half"""
    k = np.linspace(0, 1, 90)
    a = phase + k * turns * TAU
    r = r0 + (r1 - r0) * k
    p = np.stack([x0 + (x1 - x0) * k + np.cos(a) * r * .22, np.sin(a) * r], 1)
    near = np.cos(a) > 0
    ok = near if front else ~near
    i = 0
    while i < 90:                                                            # runs of visible points
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < 90 and ok[j + 1]:
            j += 1
        if j - i > 3:
            q = p[max(0, i - 1):min(90, j + 2)]
            kk = k[max(0, i - 1):min(90, j + 2)]
            dim = 1.0 if front else .5
            tube(L, q, w * (.5 + .5 * np.sin(np.pi * np.clip(kk * .9 + .06, 0, 1))), BARK * 1.6 * dim, LIT * .9, (x1, 0), AMB * dim, seed, .8, .5, rim=SAP * .5 * dim)
            for m in range(i, j, 7):
                d = np.array([-(p[min(89, m + 1)] - p[m])[1], (p[min(89, m + 1)] - p[m])[0]])
                d = d / (np.hypot(*d) + 1e-6) * (1 if m % 2 else -1)
                b = p[m] + d * w * .5
                tg = np.array([d[1], -d[0]])
                L.cover(L.poly(np.array([b + tg * 1.5, b + d * w * 1.5 - tg * 1.5, b - tg * 1.5])), LIT * .55 * dim + BARK * .4)
        i = j + 1


def nock(ts, px=2.0):
    """origin = the arrowhead on the bow; released at .38"""
    rng = random.Random(4)
    lv = [(rng.uniform(0, TAU), rng.uniform(56, 104), rng.uniform(0, .55), rng.uniform(.35, .55), rng.uniform(13, 20), rng.uniform(0, 6)) for _ in range(22)]
    sp = Spray(50, 5, (90, 360), (.12, .30), a=(-.9, .9), grav=60, flat=1)
    for t in ts:
        L = HD(230, 220, 118, 110, px)
        u, after = clamp(t / .38), max(0, t - .38)
        e = 1 - smooth(prog(after, 0, .14))
        L.add((np.exp(-((L.X / 58) ** 2 + (L.Y / 44) ** 2) * 1.6) * (.06 + .26 * u) * e)[..., None] * LIT)
        if after == 0:
            r = 21 * (1 - .55 * u)
            helix(L, -58, 6, r * 1.2, r * .5, 1.7, -t * 11, 3.2 * smooth(clamp(u * 1.6)) + .3, False, t)
            needle(L, (-60, 0), (14 + 12 * u, 0), 1.6 + 2.0 * u, GEM, GLOW, t, .5 + 1.0 * u, .4 + .6 * u)
            helix(L, -58, 6, r * 1.2, r * .5, 1.7, -t * 11, 3.2 * smooth(clamp(u * 1.6)) + .3, True, t)
            crystal(L, (-4, 0), (12 + 16 * u, 0), 6.5 * smooth(u) + .4, GEM, GLOW, t, 3, .6 + .9 * u, 1, .45)
            for i in range(3):
                z = (u * 1.7 + i / 3) % 1
                hoop(L, 40 - 40 * z ** .8, 0, 46 * (1 - z) ** .8 + 6, 3 + 5 * (1 - z), 1.1 * math.sin(math.pi * z) * (.3 + .9 * u), t, GLOW, i + 1, .32, dark=INK)
        for a, rr, b, lf, s, ph in lv:
            v = (u - b) / lf
            if 0 < v < 1 and after == 0:
                q = rr * (1 - v) ** 1.3
                L2 = 1 + v
                leaf(L, math.cos(a + 2.4 * v) * q, math.sin(a + 2.4 * v) * q * .8, s * (1 - .45 * v), ph + v * 7, 0, clamp(v * 5) * clamp((1 - v) * 5))
        if after > 0:
            z = clamp(after / .16)
            hoop(L, 10 + 34 * out3(z), 0, 20 + 48 * out3(z), 10 * (1 - z) + 1.5, 1.9 * (1 - z) ** 1.4, t, GLOW, 3, .32, dark=INK)
            sparks(L, sp.at(after, 6, 0), GLOW)
        flare(L, 14, 0, 50 + 80 * u, (.4 + 1.6 * u ** 2.5) * e, GLOW, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    """origin = the middle of the arrow"""
    for i in idx:
        L = HD(330, 140, 236, 70, px)
        t, last = i * .05, i == n - 1
        e = .35 if last else 1.0
        tail = 80 + 130 * min(1, i / 4)
        s = 20 - L.X
        u = np.clip(s / tail, 0, 1.2)
        n1 = sample('ridge', s / 210 - t * 3, L.Y / 46 + .3, 5)
        v = L.Y / (4 + 20 * u ** .7)
        b = sstep(-6, 10, s) * np.exp(-v ** 2 * 1.5) * np.clip(1 - u, 0, 1) ** .7
        L.cover(b, INK + LEAF * .12, .65 * e)
        L.add(heat(b * (n1 ** 1.5 * 1.9 + .14) * e, GLOW))
        mach(L, 66, 0, .56, 210, 1.2 * e, t, GLOW, 5, 7, INK)
        if not last:
            helix(L, -76, 30, 17, 6, 2.2, -i * 1.25, 3.4, False, t, 1, 2)
            helix(L, -76, 30, 17, 6, 2.2, -i * 1.25 + math.pi, 3.4, False, t, 1, 5)
        blade(L, (-tail * .8, 0), (60, 0), 4.5, 1.0 * e, t, AMBER, 4)
        if not last:
            needle(L, (-70, 0), (46, 0), 3.2, GEM, GLOW, t, 1.3)
            crystal(L, (18, 0), (66, 0), 8.5, GEM, GLOW, t, 3, 1.6, 1, .42)
            helix(L, -76, 30, 17, 6, 2.2, -i * 1.25, 3.4, True, t, 1, 2)
            helix(L, -76, 30, 17, 6, 2.2, -i * 1.25 + math.pi, 3.4, True, t, 1, 5)
            flare(L, 62, 0, 84, 1.8, GLOW, (0, math.pi / 2))
        r = random.Random(int(i))
        for _ in range(5):
            leaf(L, r.uniform(-tail, -20), r.uniform(-30, 30), r.uniform(12, 17), r.uniform(0, 6), 0, e)
        yield L


def grow(seed=7):
    """the branches: (points, start 0..1, width) fanned toward +x, and where the leaves sit"""
    rng = random.Random(seed)
    out, tips = [], []

    def limb(p, a, ln, w, born, depth):
        n = 14
        pts = [np.array(p, np.float32)]
        bend = rng.uniform(-.05, .05)
        for i in range(n):
            a += bend + rng.uniform(-.09, .09)
            pts.append(pts[-1] + np.array([math.cos(a), math.sin(a)]) * ln / n)
            if depth < 3 and i in (4, 7, 10):
                if rng.random() < (.95, .85, .6)[depth]:
                    s = 1 if (i // 3 + depth) % 2 else -1
                    limb(pts[-1], a + s * rng.uniform(.45, .85), ln * rng.uniform(.48, .66), w * .60, born + (i + 1) / n * .42 * ln / 120, depth + 1)
            if (depth == 2 and i in (7, 11)) or (depth == 1 and i in (8, 12)) or (depth == 3 and i == 9):
                tips.append((*pts[-1], a + rng.choice((-1, 1)) * rng.uniform(.4, 1.1), born + (i + 1) / n * .42 * ln / 120, rng.uniform(13, 20)))
        tips.append((*pts[-1], a, born + .42 * ln / 120, rng.uniform(15, 22)))
        out.append((np.array(pts), born, .42 * ln / 120, w))
    for a, ln, w in ((-.05, 134, 7.4), (-.60, 112, 6.0), (.52, 104, 5.8), (-1.20, 80, 4.4), (1.12, 70, 4.2)):
        limb((6, 0), a, ln, w, 0, 0)
    return out, tips


def tree(ts, px=2.0):
    """origin = the target's body"""
    limbs, tips = grow()
    sp = Spray(110, 9, (140, 620), (.18, .48), a=(-1.1, 1.1), grav=130, flat=1)
    rng = random.Random(2)
    fall = [(rng.uniform(-30, 60), rng.uniform(40, 130), rng.uniform(-6, 6), rng.uniform(0, 6)) for _ in tips]
    for t in ts:
        L = HD(330, 290, 108, 150, px)
        c = 1 - prog(t, 0, .26)
        u = out3(clamp(t / .24)) * 1.05
        gone = smooth(prog(t, .44, .74))
        glow = 1.2 * math.exp(-t * 3.2) + .42
        L.add((np.exp(-(((L.X - 50) / 100) ** 2 + (L.Y / 90) ** 2) * 1.5) * (.20 + .5 * c) * (1 - gone))[..., None] * LEAF)
        dark, core = np.zeros((L.H, L.W), np.uint8), np.zeros((L.H, L.W), np.uint8)
        nx = np.zeros((L.H, L.W), np.float32)
        for pts, born, dur, w in limbs:
            q = clamp((u - born) / dur)
            if q <= 0:
                continue
            m = q * (len(pts) - 1)
            for i in range(int(math.ceil(m))):
                f = min(1, m - i)
                a, b = pts[i], pts[i] + (pts[i + 1] - pts[i]) * f
                k = 1 - (i / len(pts)) * .72
                A, Bq = (tuple(int(v) for v in np.round(L.to(z) * 16)) for z in (a, b))
                ww = w * k * min(1, .35 + q)
                cv2.line(dark, A, Bq, 255, max(1, int(ww * L.k)), cv2.LINE_AA, 4)
                cv2.line(core, A, Bq, int(150 + 105 * k), max(1, int(ww * L.k * .34)), cv2.LINE_AA, 4)
        d, g = dark.astype(np.float32) / 255, core.astype(np.float32) / 255
        if gone > 0:
            mk = sstep(gone * 1.25 - .12, gone * 1.25 + .05, sample('fine', L.X / 100, L.Y / 100, 4) * .7 + .3 * (1 - np.clip(np.hypot(L.X, L.Y) / 150, 0, 1)))
            d, g = d * mk, g * mk
        gy, gx = np.gradient(cv2.GaussianBlur(d, (0, 0), 1.3 * L.k))
        lit = np.clip(.5 + (gy * .8 + gx * .4) * 9, 0, 1.4)
        L.cover(np.clip(L.blur(d, 1.6) * 1.3, 0, 1), INK, .7)
        L.cover(d, (BARK * 1.0 + LEAF * .5) * lit[..., None] * (.8 + glow), .97)
        L.add(heat((g * 1.8 + L.blur(g, 2.2) * .8) * glow * (.55 + .9 * sample('ridge', L.X / 90 - t * .8, L.Y / 90, 3)), GLOW))
        for (x, y, a, born, s), (vx, vy, w, ph) in zip(tips, fall):
            q = clamp((u - born) / .16)
            if q <= 0:
                continue
            f = max(0, t - .46 - .10 * (ph / 6))
            far = clamp((math.hypot(x, y) - 50) / 95)
            lit_leaf(L, x + vx * f + 8 * math.sin(f * 9 + ph) * f, y + vy * f, s * .92 * out3(q), a + w * f, far, 1.3 * math.exp(-max(0, u - born - .1) * 3) * (1 - prog(t, 0, .5)) + .25, 1 - smooth(prog(t, .56, .84)))
        if c > 0:
            blade(L, (-120, 0), (150 * out3(clamp(t / .08)), 0), 12 * c ** 1.2 + .4, 1.6 * c, t, GLOW, 3, INK)
            rays(L, 0, 0, 96, 1.2 * c ** 2, t, GLOW, 8, .9)
            flare(L, 0, 0, 150, 2.4 * c ** 2.6, GLOW, (0, math.pi / 2))
        for i in range(2):
            z = clamp((t - .035 * i) / .36)
            if 0 < z < 1:
                hoop(L, 6 + 44 * i * out3(z), 0, 20 + 56 * out3(z), 10 * (1 - z) + 2, 1.8 * (1 - z) ** 1.5, t, GLOW, i + 3, .36, dark=INK)
        sparks(L, sp.at(t), GLOW)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylvara-s1-nock': dict(fn=nock, ts=S(0, 21 * F), ms=25),
    'sylvara-s1-thorn': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'sylvara-s1-tree': dict(fn=tree, ts=S(0, 26 / 30, 1 / 30), ms=1000 / 30),
}
