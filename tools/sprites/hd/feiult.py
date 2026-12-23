"""Fei Ultimate Fivefold Spirit Arrow — while she draws, a phoenix of jade and gold unfolds behind her, wing by wing, and spreads the five
plumes of its tail. She lets go: the bird goes into the bow, and every plume flies as an arrow of its own."""
import math
import random

import numpy as np

import kit
from blend import lay as render
from blend import put
from fei2 import AMBER, DEEP, GOLD, INK, IVORY, JADE, MINT
from kit import (TAU, Fluid, Sim, Spray, clamp, curve, fire, flare, heat, out3, prog, rays, sample, smooth, sparks, sstep)

F = 1 / 30
FLAT = .34
LOOSE = 1.25                                                                  # from CHARGE_START to the release
BOW = np.array([28., -45.])                                                  # the tip of the arrow as she kneels
CORE = np.array([-20., -96.])                                                 # the breast of the bird
LIVE = [(0, DEEP * 0), (.12, DEEP * .5), (.4, JADE * .55), (.8, JADE * .8 + GOLD * .6), (1.4, GOLD * 2.0 + MINT * .6), (2.6, IVORY * 5), (4, IVORY * 8)]


class HD(kit.HD):
    burn = (.10, .13, .10)


def fan(length, a0, a1, n, scale, base):
    """one wing: rows of feathers from the arm: [(row, along the arm 0..1, angle, length, id)]; angles in degrees, y down, for a wing that opens to the right"""
    out = []
    for row, m, l0, l1 in ((0, n, 96, 62), (1, n, 66, 46), (2, n + 1, 38, 30), (3, n + 2, 22, 18)):
        for i in range(m):
            k = i / (m - 1)
            an = a0 + (a1 - a0) * k ** .9 + (0, 5, 9, 12)[row]
            out.append((row, 1 - .92 * k, an, (l0 + (l1 - l0) * k) * scale * (1 + .12 * math.sin(k * math.pi)), i + row * 20))
    return length, base, out


# the far wing opens forward, the near one back over her
FAR = fan(56, -78, 26, 10, .92, -48)
NEAR = fan(64, -84, 34, 11, 1.06, -40)


BOX, DART = (440, 350, 240, 296), (230, 92, 186, 46)
FLOWN = 1.36                                                                  # by then all of the bird is in the bow
WINGS = ((0, FAR, 1, (6, -6), .20, 5, -44), (1, NEAR, -1, (-6, -4), .06, 3, 14))  # which, feathers, side, root from the heart, begins, seed, depth
FEATHERS = [(w, row, i) for w, (_, _, fs), *_ in WINGS for row, _, _, _, i in fs]


def leaving(t):
    return clamp((t - LOOSE + .16) / .26)


def feathers(t):
    """for b_phoenix.py: every feather of both wings: (which, x, y, depth, angle, length, gold, opacity, fire, facing)"""
    gone, ch = leaving(t), smooth(prog(t, .5, LOOSE))
    al1 = 1 - smooth(prog(gone, .75, 1))
    for w, (length, base, fs), side, (rx, ry), t0, seed, dep in WINGS:
        o = 1 - (1 - clamp((t - t0) / .72)) ** 3
        beat = 5 * math.sin(t * 5.2 + seed) * o
        a = math.radians(base - 16 * (1 - o) - beat * .5)
        r = random.Random(seed)
        k = .25 + .75 * o
        for row, x, an, ln, i in fs:
            q0, q1 = r.uniform(.0, .30), r.uniform(-1, 1)
            px, py = x * length * k * math.cos(a), x * length * k * math.sin(a) - 9 * math.sin(x * math.pi) * o
            A0 = math.radians(an * o + (1 - o) * (62 + 10 * x) - beat * (.4 + .6 * x))
            X, Y = CORE[0] + rx + side * (px + math.cos(A0) * ln * .46 * k), CORE[1] + ry + py + math.sin(A0) * ln * .46 * k
            A = A0 if side > 0 else math.pi - A0
            al = min(1, o * 5)
            if gone > 0:                                                      # it goes into the bow
                z = clamp((gone - q0) / .62)
                z = z * z * (3 - 2 * z)
                v = 26 * q1 * math.sin(z * math.pi)
                dx, dy = BOW[0] - X, BOW[1] - Y
                d = math.hypot(dx, dy) + 1e-3
                X, Y = X + dx * z - dy / d * v, Y + dy * z + dx / d * v
                to = math.atan2(dy, dx)
                A = A + math.atan2(math.sin(to - A), math.cos(to - A)) * z
                ln = ln * (1 - .72 * z)
                al *= (1 - z ** 3) * al1
            yield (w, row, i), X, Y, dep + 4.5 * row - .22 * (i % 20), A, ln * (.6 + .4 * o) * (1.24, 1.12, 1.05, 1.05)[row], (.0, .05, .35, 1.0)[row], al, (.5 + .8 * ch) * (1 + 2.2 * gone), (side * -.22, -1, .24)


def trail(i, t):
    """for b_phoenix.py: tail plume i: (points, depths, half width, twist, opacity, fire)"""
    gone = leaving(t)
    z = 1 - (1 - clamp((t - .24 - .06 * abs(i - 2)) / .66)) ** 3
    al = clamp(z * 4) * (1 - smooth(prog(gone, .55, 1)))
    if z <= .03 or al <= .02:
        return None, None, 0, 0, 0, 0
    p = tail(i, t, z, gone)
    k = np.linspace(0, 1, len(p))
    return p, -62 - 5 * abs(i - 2) + 12 * np.sin(k * 3 + i + t * 2) * k, 18 * z * (1 - .5 * gone), .55 * math.sin(t * 2.2 + i * 1.7), al, .6 + .9 * smooth(prog(t, .5, LOOSE)) + 1.5 * gone


def trunk(t):
    """for b_phoenix.py: breast and neck: (spine, half widths, opacity, fire, where the head is, its nod, size)"""
    o = 1 - (1 - clamp((t - .06) / .72)) ** 3
    s, nod = .4 + .6 * o, 3 * math.sin(t * 3.1)
    P = lambda x, y: CORE + np.array([x, y]) * s
    sp = curve([P(-24, 24), P(-6, 15), P(11, -2), P(10, -24), P(8, -42), P(17, -55 + nod * .6)], 48)
    w = np.interp(np.linspace(0, 1, 48), [0, .20, .42, .64, .86, 1], [5, 16, 15, 8.4, 5.8, 5.6]) * s
    return sp, w, clamp(o * 6) * (1 - smooth(clamp(leaving(t) / .5))), .7 + .7 * smooth(prog(t, .5, LOOSE)), P(23, -59 + nod), .05 * math.sin(t * 3.1 + .6), s * min(1, o * 3)


def drawn(t):
    """light in its breast, and at the arrowhead"""
    o, ch, go = clamp((t - .06) / .5), smooth(prog(t, .5, LOOSE)), math.exp(-((t - LOOSE - .01) / .045) ** 2)
    return o * (.4 + ch), .3 * o + 1.4 * ch + 3 * go


def streamer(u):
    """a plume in flight, from its loose end to the socket of its point; u = 0..1 of a beat"""
    k = np.linspace(0, 1, 40)
    return np.stack([-106 + 90 * k, (4.5 * np.sin(k * 6.5 - TAU * u) + 2 * np.sin(k * 11 - TAU * u * 2)) * (1 - k) ** 1.1], 1)


def tail(i, t, o, gone):
    """plume i of five, root first: they stand up behind it like an open hand"""
    a = math.radians((-206, -176, -146, -118, -92)[i])
    ln = (128, 146, 156, 150, 134)[i]
    root = CORE + np.array([-12, 16])
    sway = .10 * math.sin(t * 3.2 + i * .9)
    pts = []
    for k in np.linspace(0, 1, 12):
        q = math.radians(-205) * (1 - k) ** 1.5 + (a + sway * k) * (1 - (1 - k) ** 1.5)      # they leave to the back and bend up
        r = ln * o * k
        pts.append(root + np.array([math.cos(q) * r - 8 * math.sin(k * 3) * o, math.sin(q) * r + 14 * math.sin(k * math.pi) * o]))
    p = np.array(pts)
    if gone > 0:                                                              # and whip over into the bow
        z = smooth(clamp((gone - .04 * i) / .8))
        k = np.linspace(0, 1, 12)[:, None]
        tgt = BOW + np.array([[-60, (i - 2) * 9]]) * (1 - k) * (1 - z)
        p = p * (1 - z) + tgt * z + np.array([[0, -46]]) * math.sin(z * math.pi) * (.3 + .7 * k)
    return curve(p, 40)


def phoenix(ts, px=1.25):
    """origin = her feet, t = 0 at CHARGE_START; it goes at 1.25"""
    w, h, ox, oy = BOX
    r = random.Random(4)
    mot = [(r.uniform(-150, 90), r.uniform(-190, 6), r.uniform(-30, 30), r.uniform(20, 80), r.uniform(0, 1.0), r.uniform(.3, .6), r.uniform(.8, 1.9)) for _ in range(130)]
    pull = [(r.uniform(0, TAU), r.uniform(26, 74), r.uniform(.15, 1.0), r.uniform(.18, .3), r.uniform(.7, 1.5)) for _ in range(60)]

    def feed(f, t):
        k = smooth(clamp(t / .5)) * (t < LOOSE)
        n = sample('fine', f.X / 90 + t * 1.3, f.Y / 70, 7)
        m = np.exp(-(((f.X + 24) / 74) ** 2 + ((f.Y + 6) / 9) ** 2)) * sstep(.45, .85, n) + np.exp(-(((f.X - CORE[0]) / 46) ** 2 + ((f.Y - CORE[1] - 10) / 26) ** 2)) * sstep(.55, .9, n) * .7
        f.splat(m * k * .5, .012, .95, None, -90)
    sm = Sim(Fluid(w, h, ox, oy, res=1.2, rise=430, cool=3.2, fade=2.4, churn=700, swirl=11), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        o = 1 - (1 - clamp((t - .06) / .72)) ** 3
        go = math.exp(-((t - LOOSE - .01) / .045) ** 2)
        ch = smooth(prog(t, .5, LOOSE))
        end = 1 - smooth(prog(t, LOOSE, LOOSE + .16))
        B.add((np.exp(-(((B.X + 20) / 130) ** 2 + ((B.Y + 100) / 100) ** 2)) * (.10 + .12 * ch) * o * end)[..., None] * JADE)
        rays(B, CORE[0], CORE[1] - 10, 190, (.18 + .30 * ch) * o * end, t * .5, LIVE, 5, inner=.3)
        fire(B, fl, LIVE, .8 * end, t, 1.6, body=INK, side=.8)
        if t < FLOWN:
            render(B, 'fei-phoenix', t)
        rho, th = np.hypot(L.X, L.Y / FLAT), np.arctan2(L.Y / FLAT, L.X) / TAU     # wind runs round her
        n = sample('ridge', th * 3 - t * .7, rho / 120, 5)
        rg = np.exp(-((rho - 50 * out3(clamp(t / .4))) / 3) ** 2) * (.2 + 1.3 * n) * end * clamp(t / .2)
        B.add(heat(rg * (L.Y < 0), LIVE))
        L.add(heat(rg * (L.Y >= 0), LIVE))
        x, y = BOW                                                            # what gathers at the arrowhead
        L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (3 + 7 * ch) ** 2)) * (.6 + 1.6 * ch) * clamp(t / .3) * end, LIVE))
        flare(L, x, y, 40 + 60 * ch, (.35 + .8 * ch) * clamp(t / .3) * end + 1.9 * go, LIVE, (0, math.pi / 2))
        rays(L, x, y, 110, 1.3 * go, t, LIVE, 4, inner=.12)
        for a, R, b, lf, s in pull:
            z = (t - b) / lf
            if 0 < z < 1 and t < LOOSE:
                rr = R * (1 - z) ** 1.3
                L.add(heat(np.exp(-(((L.X - x - math.cos(a + z * 2) * rr) ** 2 + (L.Y - y - math.sin(a + z * 2) * rr) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .6, LIVE))
        z = clamp((t - LOOSE + .02) / .22)
        if 0 < z < .97:                                                       # the five go
            for i in range(5):
                an = math.radians((i - 2) * 15)
                d = np.array([math.cos(an), math.sin(an)])
                p0 = BOW + d * (10 + 120 * out3(z))
                kit.blade(L, p0 - d * 44 * (1 - z), p0 + d * 36 * (1 - z), 4.5, 1.7 * (1 - z) ** 1.3, t, LIVE, 3 + i)
            q = np.hypot((L.X - x) / .45, L.Y - y)
            L.add(heat(np.exp(-((q - 12 - 54 * out3(z)) / (5 * (1 - z) + 1)) ** 2) * 1.5 * (1 - z) ** 1.3, LIVE))
        for x0, y0, vx, vy, b, lf, s in mot:
            z = (t - .15 - b) / lf
            if 0 < z < 1:
                A = L if s > 1.45 else B
                A.add(heat(np.exp(-(((A.X - x0 - vx * z) ** 2 + (A.Y - y0 + vy * z) ** 2) / s ** 2)) * 1.4 * math.sin(math.pi * z), LIVE if vx > -8 else AMBER))
        yield B, L


FLY = 8 * .05


def arrow(ts, px=2.0):
    """one plume in flight, point at the origin, toward +x: rib of gold, an eye behind the point, wind and fire torn off it"""
    for t in ts:
        L = HD(*DART, px)
        u = (186 - (L.X + 186)) / 186                                         # 0 at the point .. 1 at the end of the trail
        n = sample('ridge', L.X / 150 + t * 6, L.Y / 34, 4)
        c = sample('cloud', L.X / 120 + t * 5, L.Y / 50 + .3, 6)
        w = 17 * np.clip(u * 3.2, 0, 1) ** .6 * np.clip(1 - u, 0, 1) ** .55 * (.55 + .9 * c) + .4
        q = np.abs(L.Y + 3 * np.sin(u * 9 + t * 30) * u) / w
        on = (u > .02) & (u < 1)
        L.cover(np.exp(-(q * 1.1) ** 2) * on * .55 * np.clip(1.3 - u * 1.3, 0, 1), DEEP * .5)
        L.add(heat((np.exp(-(q * 1.4) ** 2) * (.3 + 2.6 * n ** 1.6) * np.clip(1.25 - u, 0, 1) + np.exp(-(np.abs(L.Y) / (1.1 + 2.0 * u)) ** 1.5) * 1.1 * np.clip(1 - u * 1.5, 0, 1)) * on, LIVE))
        render(L, 'fei-dart', round(t / FLY * 8))
        L.add(heat(np.exp(-((L.X / 7) ** 2 + (L.Y / 5) ** 2)) * 1.2, LIVE))
        flare(L, 0, 0, 44, 1.0, LIVE, (0, math.pi / 2))
        yield L


def bloom(ts, px=1.5):
    """origin = the middle of the body that is hit, t = 0 on the hit; the arrow comes from the left"""
    r = random.Random(6)
    fe = [(r.uniform(-1.2, 1.2), r.uniform(60, 190), r.uniform(20, 38), r.uniform(-5, 5), r.uniform(0, TAU), r.random() < .4) for _ in range(9)]
    sp = Spray(80, 5, (90, 420), (.16, .42), a=(-1.5, 1.5), born=(0, .03), grav=160, flat=1)
    for t in ts:
        L = HD(230, 200, 100, 100, px)
        hit = math.exp(-(t / .05) ** 2)
        c = (1 - clamp(t / .4)) ** 1.5
        rays(L, 0, 0, 92, 1.2 * c, t, LIVE, 4, inner=.14)
        flare(L, 0, 0, 104, 1.7 * hit + .3 * c, LIVE, (0, math.pi / 2))
        z = clamp(t / .3)
        q = np.hypot((L.X - 14 * z) / .5, L.Y)
        n = sample('ridge', np.arctan2(L.Y, L.X) / TAU * 3, q / 100 - t, 3)
        L.add(heat(np.exp(-((q - 12 - 52 * out3(z)) / (7 * (1 - z) + 1)) ** 2) * (.4 + 1.3 * n) * (1 - z) ** 1.2 * 1.2, LIVE))
        for a, v, ln, w, ph, g in fe:
            k = clamp(t / .45)
            al = min(1, t / .03) * (1 - smooth(prog(k, .5, 1)))
            x, y = math.cos(a) * v * t * (1 - .8 * t), math.sin(a) * v * t * (1 - .8 * t) + 60 * t * t
            put(L, 'fei-down', int((t * 24 + ph * 2) % 12) + 12 * g, x, y, ln / 40, a + w * t * .5, al, 1 + 1.2 * hit)
        sparks(L, sp.at(t), LIVE, 2.1)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'fei-ult-phoenix': dict(fn=phoenix, ts=S(0, 45 * F), ms=1000 / 30, split=True),
    'fei-ult-plume': dict(fn=arrow, ts=[FLY * i / 8 for i in range(8)], ms=50),
    'fei-ult-bloom': dict(fn=bloom, ts=S(0, 14 * F), ms=1000 / 30),
}
