"""Fei Ultimate Fivefold Spirit Arrow — while she draws, a phoenix of jade and gold unfolds behind her, wing by wing, and spreads the five
plumes of its tail. She lets go: the bird goes into the bow, and every plume flies as an arrow of its own."""
import math
import random

import numpy as np

import kit
from fei2 import AMBER, DEEP, GOLD, INK, IVORY, JADE, MINT, SUN, WIND
from kit import (TAU, Fluid, Sim, Spray, clamp, curve, fire, flare, heat, out3, prog, rays, sample, silk, smooth, sparks, sstep)
from sketch import feather, pane, quill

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


def wing(L, root, spec, side, o, t, e, gone, seed):
    """side 1 = to the right; o = how far it is open"""
    length, base, fs = spec
    beat = 5 * math.sin(t * 5.2 + seed) * o
    a = math.radians(base - 16 * (1 - o) - beat * .5)
    r = random.Random(seed)
    for row, x, an, ln, i in fs:
        q0, q1 = r.uniform(.0, .30), r.uniform(-1, 1)
        k = .25 + .75 * o
        px, py = x * length * k * math.cos(a), x * length * k * math.sin(a) - 9 * math.sin(x * math.pi) * o
        ang = an * o + (1 - o) * (62 + 10 * x) - beat * (.4 + .6 * x)
        al = min(1, o * 5)
        A0 = math.radians(ang)
        cx, cy = px + math.cos(A0) * ln * .46 * k, py + math.sin(A0) * ln * .46 * k
        X, Y = root[0] + side * cx, root[1] + cy
        A = A0 if side > 0 else math.pi - A0
        if gone > 0:                                                          # it goes into the bow
            z = clamp((gone - q0) / .62)
            z = z * z * (3 - 2 * z)
            w = 26 * q1 * math.sin(z * math.pi)
            dx, dy = BOW[0] - X, BOW[1] - Y
            d = math.hypot(dx, dy) + 1e-3
            X, Y = X + dx * z - dy / d * w, Y + dy * z + dx / d * w
            A = A * (1 - z) + math.atan2(dy, dx) * z
            ln = ln * (1 - .72 * z)
            al *= 1 - z ** 3
        if al <= .02:
            continue
        gold = (0, .03, .10, .75)[row]
        feather(L, X, Y, ln * (.6 + .4 * o), A, plume_shade(gold, e * (1 + 2.2 * gone), CORE, True), al, 1.75 - .8 * min(1, gone * 2), flip=side < 0)


def plume_shade(gold, e, key, tips=False):
    """jade that turns to gold towards the tips; burning edges"""
    base = (DEEP * .70 + JADE * .42) * (1 - gold) + (SUN * .75 + GOLD * .30) * gold
    f = quill(base, MINT * (1 - gold) + IVORY * gold, WIND, key, 120, .30 * e, 1.0)

    def g(n, X, Y, s):
        c, l = f(n, X, Y, s)
        up = np.clip(n[..., 2] * .8 - n[..., 0] * .2 + .2, 0, 1)
        far = sstep(84, 146, np.hypot(X - key[0], Y - key[1]))[..., None] * (1 if tips else .5)
        c = c * (1 - far) + (SUN * .8 + GOLD * .5) * far * (.35 + .9 * up)[..., None]
        vane = .5 + .9 * sample('ridge', X / 50, Y / 50, 6)
        return c + (JADE * (1 - gold) * .34 + GOLD * gold * .4) * (up ** 2)[..., None], l + heat((np.clip(-n[..., 2] - .10, 0, 1) ** 1.5 * .8 + up ** 6 * .28) * vane * e, WIND) + heat(far[..., 0] * up ** 3 * .5 * e, AMBER)
    return g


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


def plume(L, pts, t, e, i, alpha=1.0):
    """a tail plume: gold rib, jade barbs, an eye at the end"""
    if alpha <= .05:
        return
    n = len(pts)
    k = np.linspace(0, 1, n)
    w = 2.2 + 13 * (.2 + .8 * alpha) * k ** 1.3 * np.clip((1.02 - k) / .10, 0, 1) ** .5
    silk(L, pts, w, t * .7, (INK, DEEP * .8 + JADE * .22, MINT * .7, LIVE), 3 + i, .10 + .5 * (1 - alpha), 1.0, 1.0 * e)
    m = L.streaks([(*a, *b, 1.3 * (1.1 - q * .7), .9) for a, b, q in zip(pts, pts[1:], k)])
    L.cover(m * .9 * alpha, GOLD * .9)
    L.add(heat(m * .45 * e * alpha, AMBER))
    x, y = pts[-4]
    d = pts[-1] - pts[-6]
    a = math.atan2(d[1], d[0])
    c, s = math.cos(a), math.sin(a)
    u, v = ((L.X - x) * c + (L.Y - y) * s) / 13.5, (-(L.X - x) * s + (L.Y - y) * c) / 9
    rho = np.hypot(u - .1 * v * v, v)
    for r, col in ((1.0, JADE * .55 + DEEP * .4), (.80, GOLD * .85), (.62, DEEP * .7), (.42, SUN * .9), (.20, IVORY)):
        L.cover(np.clip((r - rho) * 10 * L.k * .4 + .5, 0, 1) * alpha, col)
    L.add(heat((np.exp(-((rho - .74) / .12) ** 2) * .5 + np.exp(-(rho / .22) ** 2) * 1.0 + np.exp(-(rho / 1.5) ** 2) * .16) * e * alpha, LIVE))


def body(L, t, o, e, alpha):
    """breast, neck and head, turned to the right"""
    if alpha <= .02 or o <= .02:
        return
    s = .4 + .6 * o
    nod = 3 * math.sin(t * 3.1)
    P = lambda x, y: CORE + np.array([x, y]) * s
    sp = curve([P(-22, 22), P(-4, 14), P(12, -2), P(9, -24), P(8, -42), P(20, -56 + nod * .4), P(32, -58 + nod)], 60)
    k = np.linspace(0, 1, 60)
    w = np.interp(k, [0, .16, .34, .55, .74, .88, 1], [5, 15.5, 14.5, 7.4, 5.0, 6.6, 3.0]) * s
    ok, u, d = L.path(sp, 20)
    ww = np.interp(u, k, w).astype(np.float32)
    v = d / ww
    a = np.clip((ww - np.abs(d)) * L.k * .7 + .5, 0, 1) * ok * alpha
    row = u * 24
    sc = np.abs(np.mod(v * 2.4 + .5 * (np.floor(row) % 2), 1) - .5) * 2
    scale = np.exp(-((np.mod(row, 1) - .2 - .55 * sc ** 2) / .15) ** 2)
    r = np.sqrt(np.clip(1 - v * v, 0, 1))
    lum = np.clip(.35 + .7 * r - .45 * v, 0, 1.3)
    g = sstep(.30, .85, u)[..., None]
    col = ((DEEP * .8 + JADE * .30) * (1 - g) + (SUN * .7 + GOLD * .5) * g) * (lum * (1 - .45 * scale))[..., None]
    L.cover(a, col)
    L.add(heat((scale * .30 + np.exp(-((v + .45) / .16) ** 2) * .4 + np.exp(-((np.abs(v) - .95) / .10) ** 2) * .4) * a * e, LIVE))
    for j in range(5):                                                        # the crest
        b = P(22 - j * 2.2, -61 + nod + j * .8)
        an = math.radians(-128 - j * 17 + 5 * math.sin(t * 4 + j))
        q = np.array([b + np.array([math.cos(an - .25 * z), math.sin(an - .25 * z)]) * z * (27 - 2.4 * j) * s for z in np.linspace(0, 1, 9)])
        m = L.streaks([(*x, *y, 1.2, .9) for x, y in zip(q, q[1:])])
        L.cover(m * alpha, GOLD)
        L.add(heat((m * .5 + np.exp(-(((L.X - q[-1][0]) ** 2 + (L.Y - q[-1][1]) ** 2) / 6.5)) * 1.2) * e * alpha, LIVE))
    h = P(33, -58 + nod)
    sl, m = pane(L, [h + np.array(q) * s for q in ((-3, -4), (3, -4), (9, -1.5), (11.5, 4.5), (7, 2.5), (-2, 3.5))])
    if sl is not None:
        b = (m * alpha)[..., None]
        L.light[sl] *= 1 - b
        L.c[sl] = L.c[sl] * (1 - b) + b * (GOLD * 1.1 + IVORY * .2)
        L.a[sl] = L.a[sl] * (1 - b[..., 0]) + b[..., 0]
    ex, ey = P(27, -60 + nod)
    L.cover(np.clip((2.3 - np.hypot(L.X - ex, L.Y - ey)) * L.k * .7, 0, 1) * alpha, INK)
    L.add(heat(np.exp(-(((L.X - ex) ** 2 + (L.Y - ey) ** 2) / 1.8)) * 2.4 * e * alpha, AMBER))


def phoenix(ts, px=1.25):
    """origin = her feet, t = 0 at CHARGE_START; it goes at 1.25"""
    w, h, ox, oy = 440, 350, 240, 296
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
        o2 = 1 - (1 - clamp((t - .20) / .72)) ** 3
        gone = clamp((t - LOOSE + .16) / .26)
        al = 1 - smooth(prog(gone, .55, 1))
        go = math.exp(-((t - LOOSE - .01) / .045) ** 2)
        ch = smooth(prog(t, .5, LOOSE))
        end = 1 - smooth(prog(t, LOOSE, LOOSE + .16))
        B.add((np.exp(-(((B.X + 20) / 130) ** 2 + ((B.Y + 100) / 100) ** 2)) * (.10 + .12 * ch) * o * end)[..., None] * JADE)
        rays(B, CORE[0], CORE[1] - 10, 190, (.18 + .30 * ch) * o * end, t * .5, LIVE, 5, inner=.3)
        fire(B, fl, LIVE, .8 * end, t, 1.6, body=INK, side=.8)
        e = .7 + .7 * ch
        for i in (0, 4, 1, 3, 2):
            z = 1 - (1 - clamp((t - .24 - .06 * abs(i - 2)) / .66)) ** 3
            if z > .03:
                plume(B, tail(i, t, z, gone), t, e, i, clamp(z * 4) * al)
        wing(B, CORE + np.array([6, -6]), FAR, 1, o2, t, e * .8, gone, 5)
        body(B, t, o, e, (1 - smooth(clamp(gone / .5))))
        wing(B, CORE + np.array([-6, -4]), NEAR, -1, o, t, e, gone, 3)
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
        L = HD(230, 92, 186, 46, px)
        u = (186 - (L.X + 186)) / 186                                         # 0 at the point .. 1 at the end of the trail
        n = sample('ridge', L.X / 150 + t * 6, L.Y / 34, 4)
        c = sample('cloud', L.X / 120 + t * 5, L.Y / 50 + .3, 6)
        w = 17 * np.clip(u * 3.2, 0, 1) ** .6 * np.clip(1 - u, 0, 1) ** .55 * (.55 + .9 * c) + .4
        q = np.abs(L.Y + 3 * np.sin(u * 9 + t * 30) * u) / w
        on = (u > .02) & (u < 1)
        L.cover(np.exp(-(q * 1.1) ** 2) * on * .55 * np.clip(1.3 - u * 1.3, 0, 1), DEEP * .5)
        L.add(heat((np.exp(-(q * 1.4) ** 2) * (.3 + 2.6 * n ** 1.6) * np.clip(1.25 - u, 0, 1) + np.exp(-(np.abs(L.Y) / (1.1 + 2.0 * u)) ** 1.5) * 1.1 * np.clip(1 - u * 1.5, 0, 1)) * on, LIVE))
        f = np.stack([np.linspace(-92, -12, 30), 1.6 * np.sin(np.linspace(0, 5, 30) + t * 30) * np.linspace(1, 0, 30)], 1)
        silk(L, f, 11 * np.sin(np.linspace(0, 1, 30) ** 1.5 * math.pi) ** .8 + .3, t * 2, (INK, DEEP * .8 + JADE * .3, MINT * .8, LIVE), 5, .08, 1.1, 1.3)
        m = L.streaks([(-96, 0, -4, 0, 1.4, .9)])
        L.cover(m, GOLD)
        for r, col in ((1.0, GOLD * .8), (.72, DEEP + JADE * .3), (.42, IVORY)):
            L.cover(np.clip((r - np.hypot((L.X + 30) / 11, L.Y / 6.6)) * 7 * L.k * .4 + .5, 0, 1), col)
        head = L.poly([(5, 0), (-13, -6), (-9, 0), (-13, 6)])                    # the point
        L.cover(head, GOLD * 1.1 + IVORY * .3)
        L.add(heat(head * .9 + np.exp(-((L.X / 7) ** 2 + (L.Y / 5) ** 2)) * 1.6, LIVE))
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
            feather(L, x, y, ln, a + w * t * .5, plume_shade(.75 if g else .15, 1.6, (0, 0)), al, .8 + .9 * abs(math.cos(ph + t * 9)))
        sparks(L, sp.at(t), LIVE, 2.1)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'fei-ult-phoenix': dict(fn=phoenix, ts=S(0, 45 * F), ms=1000 / 30, split=True),
    'fei-ult-plume': dict(fn=arrow, ts=[FLY * i / 8 for i in range(8)], ms=50),
    'fei-ult-bloom': dict(fn=bloom, ts=S(0, 14 * F), ms=1000 / 30),
}
