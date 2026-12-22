"""Vaelric S2 Hollow Requiem — he does not cut the enemies, he cuts the place they stand in. The first two cuts leave tears in the air
with a red night behind them, and the air round them cracks like glass; the third breaks the whole pane. For a breath one looks through
the hole, then it shuts on itself."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, smooth, sparks, sstep
from sketch import lines, pane

INK, GORE, CRIM, ROSE, SILVER, PALE = hexc('08050a'), hexc('3c0410'), hexc('c30f28'), hexc('ff6a72'), hexc('b9b4c6'), hexc('fff2f2')
REQ = [(0, GORE * 0), (.12, GORE * 1.1), (.4, CRIM * .8), (.8, CRIM * 1.6), (1.4, CRIM * 2 + ROSE * 1.2), (2.6, PALE * 4.5), (4, PALE * 9)]
GLASS = [(0, SILVER * 0), (.2, SILVER * .12 + CRIM * .05), (.6, SILVER * .5 + ROSE * .2), (1.2, PALE * 1.6), (2.4, PALE * 5)]
F = 1 / 30
CUTS = (0, .25, .50)
MID, RX, RY = np.array([2.0, -46.0]), 124, 80
LINES = [((-126, -100), (118, 20)), ((122, -108), (-116, 20)), ((-150, -30), (152, -50))]
SHUT = (.90, 1.06)


class HD(kit.HD):
    burn = (.13, .08, .09)


def clip_poly(p, a, n):
    """the part of a convex polygon where (x - a) . n <= 0"""
    out = []
    for i in range(len(p)):
        q, r = p[i], p[(i + 1) % len(p)]
        dq, dr = float((q - a) @ n), float((r - a) @ n)
        if dq <= 0:
            out.append(q)
        if dq * dr < 0:
            out.append(q + (r - q) * dq / (dq - dr))
    return out


def near(p, k):
    """distance of a point to cut k"""
    a, b = (np.array(q, float) for q in LINES[k])
    d = (b - a) / np.hypot(*(b - a))
    return abs(float((p - a) @ np.array([-d[1], d[0]])))


def cells(seed=5):
    """the pane as it will break: splinters along the cuts, big plates between them -> (corners round their middle, middle, distance out 0..1)"""
    r = random.Random(seed)
    pts = []
    for k in range(3):                                                        # both lips of every cut
        a, b = (np.array(q, float) for q in LINES[k])
        d = b - a
        n = np.array([-d[1], d[0]]) / np.hypot(*d)
        for i in range(11):
            pts.append(a + d * (.08 + .84 * (i + r.uniform(.1, .9)) / 11) + n * r.choice((-1, 1)) * r.uniform(5, 15))
    for i in range(34):
        a, d = r.uniform(0, TAU), r.random() ** .5
        pts.append(MID + np.array([math.cos(a) * d * RX, math.sin(a) * d * RY]))
    rim = [MID + np.array([math.cos(TAU * i / 15) * RX * r.uniform(.84, 1.10), math.sin(TAU * i / 15) * RY * r.uniform(.84, 1.10)]) for i in range(15)]
    out = []
    for i, c in enumerate(pts):
        p = rim
        for j, o in enumerate(pts):
            if i != j and len(p) > 2:
                p = clip_poly(p, (c + o) / 2, o - c)
        if len(p) > 2:
            p = np.array(p)
            m = p.mean(0)
            out.append((p - m, m, float(np.hypot(*((m - MID) / (RX, RY))))))
    return out, np.array(rim)


CELLS, RIM = cells()


def mouth(seed=3, n=52):
    """the outline of the hole: torn, with a long point where every cut ran out"""
    r = random.Random(seed)
    ends = [np.array(q, float) - MID for l in LINES for q in l]
    out = []
    for i in range(n):
        a = TAU * i / n
        d = np.array([math.cos(a) * RX, math.sin(a) * RY])
        k = r.uniform(.70, .84) if i % 2 else r.uniform(.84, .97)
        for e in ends:
            da = abs((math.atan2(e[1] / RY, e[0] / RX) - a + math.pi) % TAU - math.pi)
            k = max(k, float(np.hypot(e[0] / RX, e[1] / RY)) * 1.02 * (1 - da / .22))
        out.append(MID + d * k)
    return np.array(out)


HOLE = mouth()
_r = random.Random(8)
FLY = [(_r.uniform(.7, 1.35), _r.uniform(-26, 26), _r.uniform(-26, 26), _r.uniform(-7, 7), _r.uniform(3, 11) * _r.choice((-1, 1)), _r.uniform(0, TAU), _r.random() < .45, _r.uniform(.30, .52)) for _ in CELLS]
STAR = [(_r.uniform(-1, 1), _r.uniform(-1, 1), _r.uniform(.5, 1.3), _r.uniform(.5, 1)) for _ in range(70)]


def night(L, m, t, e=1.0):
    """what is behind the world, inside mask m"""
    X, Y = L.X - float(MID[0]), L.Y - float(MID[1])
    a = np.arctan2(Y * 1.5, X)
    d = np.hypot(X, Y * 1.5)
    L.cover(m, INK * .25, 1.0)
    n = sample('ridge', a / TAU * 2 + d / 340 - t * .5, d / 190 + t * .9, 5)
    c = sample('cloud', X / 150 + t * .1, Y / 110, 3)
    L.add(heat(m * (n ** 2.6 * 1.0 * np.clip(d / 60, .25, 1.1) + sstep(.45, .85, c) * .34) * e, REQ))
    moon = np.hypot(X - 22, Y + 10)                                           # a hollow sun
    L.add(heat(m * (np.exp(-((moon - 21) / 1.8) ** 2) * 1.3 + np.exp(-np.clip(moon - 21, 0, 99) / 11) * (moon > 21) * .5) * e, REQ))
    L.cover(m * sstep(20.5, 19.5, moon), INK * .10, 1.0)
    for x, y, s, b in STAR:
        L.add(heat(m * np.exp(-(((X - x * RX) ** 2 + (Y - y * RY) ** 2) / s)) * 1.7 * b * e, GLASS))


def tear(L, k, t, w, e, shut=0.0):
    """a slit along cut k, w = half its width"""
    a, b = (np.array(q, float) for q in LINES[k])
    d = b - a
    ln = float(np.hypot(*d))
    dx, dy = (float(q) / ln for q in d)
    X, Y = L.X - float(a[0]), L.Y - float(a[1])
    u, v = (X * dx + Y * dy) / ln, -X * dy + Y * dx
    open_ = np.clip(1 - np.abs(u * 2 - 1), 0, 1) ** .75 * (.55 + .9 * sample('fine', u * 1.3 + k * .3, np.float32(.2) + 0 * u, 4 + k))
    wd = w * open_ + 1e-3
    m = np.clip((wd - np.abs(v)) * L.k * .9 + .5, 0, 1) * (u > 0) * (u < 1) * (w > .2)
    night(L, m, t, .9)
    L.add(heat((np.exp(-((np.abs(v) - wd) / 1.1) ** 2) * 1.5 + np.exp(-np.abs(np.abs(v) - wd) / 5) * .22) * (u > 0) * (u < 1) * np.clip(open_ * 2, 0, 1) * e, REQ))


def cracks_(L, t, hot):
    """the joints between the plates, running out from the cuts that were made"""
    sl = np.s_[0:L.H, 0:L.W]
    it = []
    for (p, m, far), fl in zip(CELLS, FLY):
        q = p + m
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            c = (a + b) / 2
            e = 0.0
            for k in (0, 1):
                if t > CUTS[k]:
                    reach = 62 * out3(clamp((t - CUTS[k]) / .16))
                    d = near(c, k)
                    e = max(e, clamp((reach - d) / 22) * (.30 + .75 * math.exp(-(t - CUTS[k]) / .10)))
            e = max(e, hot)
            if e > .03:
                it.append((*a, *b, .7 + .9 * hot, e * (.55 + .45 * math.sin(c[0] * 3 + c[1]) ** 2)))
    if it:
        lines(L, sl, it, GLASS, 1.15)


def shard(L, p, c, turn, th, ax, alpha, t, seed):
    """one plate of broken air: turn = in the picture, th = how far it has rolled about the axis ax"""
    u = np.array([math.cos(ax), math.sin(ax)])
    n = np.array([-u[1], u[0]])
    k = math.cos(th)
    q = np.outer(p @ u, u) + np.outer((p @ n) * k, n)
    s, o = math.sin(turn), math.cos(turn)
    q = q @ np.array([[o, s], [-s, o]]) + c
    if abs(k) < .06:
        return
    th_ = np.array([.8, 1.0]) * 2.4 * math.sin(th)                            # its thickness, seen from the side
    sl, m = pane(L, q + th_)
    if sl is None or min(m.shape) < 4:
        return
    L.c[sl] = L.c[sl] * (1 - .7 * m[..., None] * alpha) + (GORE * .8 + INK) * (.7 * m[..., None] * alpha)
    L.a[sl] = L.a[sl] * (1 - .7 * m * alpha) + .7 * m * alpha
    L.light[sl] *= 1 - .7 * m[..., None] * alpha
    sl, m = pane(L, q)
    if sl is None or min(m.shape) < 4:
        return
    X, Y = L.X[sl] - float(c[0]), L.Y[sl] - float(c[1])
    face = abs(k)
    glint = math.exp(-((th * 1.0 % math.pi - 1.0) / .20) ** 2)
    band = np.exp(-(((X * .7 + Y + 14 * math.sin(th * 1.3 + seed)) / 6) ** 2)) + .5 * np.exp(-(((X * .7 + Y - 9 + 14 * math.sin(th * 1.3 + seed)) / 2) ** 2))
    refl = sample('cloud', X / 90 + seed * .37 + th * .15, Y / 90, 3)
    a = m * alpha * (.40 + .22 * refl)
    L.c[sl] = L.c[sl] * (1 - a[..., None]) + (SILVER * (.10 + .24 * refl * face)[..., None] + CRIM * (.10 * (1 - refl))[..., None]) * a[..., None]
    L.a[sl] = L.a[sl] * (1 - a) + a
    L.light[sl] *= 1 - a[..., None]
    L.light[sl] += heat(m * alpha * (band * (.22 + .5 * face) + glint * 1.0 + .05), GLASS)
    it = []
    for i in range(len(q)):
        a_, b_ = q[i], q[(i + 1) % len(q)]
        d = b_ - a_
        g = (-d[1] * -.5 + d[0] * -.85) / (np.hypot(*d) + 1e-6)
        it.append((*a_, *b_, .7, alpha * (.22 + .72 * clamp(g))))
    lines(L, sl, it, GLASS, 1.1)
    lines(L, sl, [(x0 + 1, y0 + 1, x1 + 1, y1 + 1, .8, e_ * .6) for x0, y0, x1, y1, _, e_ in it], REQ, .9)


def requiem(ts, px=1.5):
    """origin = the middle of the ground that is struck; the hits come at 0, .25 and .50"""
    sp = [Spray(60 + 60 * (k == 2), 5 + k, (90, 420), (.15, .42), born=(b, b + .04), grav=220, flat=.8, spread=(50, 26)) for k, b in enumerate(CUTS)]
    dust = Spray(170, 9, (40, 300), (.25, .60), size=(.3, 1.1), born=(.5, .53), grav=150, flat=.8, spread=(96, 50), streak=.010)
    for t in ts:
        B, L = HD(400, 320, 200, 206, px), HD(400, 320, 200, 206, px)
        q = t - CUTS[2]
        close = clamp((t - SHUT[0]) / (SHUT[1] - SHUT[0])) ** 1.7
        bang = math.exp(-(q / .05) ** 2) if q > -.03 else 0
        g = np.exp(-((B.X / 130) ** 2 + ((B.Y - 4) / 40) ** 2))
        B.add((g * (.10 + .5 * bang + .20 * (q > 0) * (1 - close)))[..., None] * CRIM)
        if q < 0:
            for k in (0, 1):
                z = t - CUTS[k]
                if z > 0:
                    w = 10.5 * out3(clamp(z / .10)) * (1 + .10 * math.sin(t * 30 + k))
                    tear(L, k, t, w, 1 + 1.3 * math.exp(-z / .06))
            cracks_(L, t, .9 * smooth(prog(t, .44, .50)))
        else:
            a = 1 - smooth(prog(t, 1.02, 1.08))
            sq = np.array([1 - .35 * close, 1 - close])                       # it shuts like an eye
            hole = MID + (HOLE - MID) * sq * (1 + .04 * math.sin(t * 9)) * (.72 + .28 * out3(clamp(q / .06)))
            if close < 1:
                sl, m = pane(B, hole)
                full = np.zeros((B.H, B.W), np.float32)
                full[sl] = m
                rays(B, *MID, 210, .9 * bang + .16 * (1 - close), t, REQ, 5, inner=.42)
                night(B, full, t, 1.0 + 1.2 * bang + 1.2 * close)
                it = [(*hole[i], *hole[(i + 1) % len(hole)], 1.3, .8) for i in range(len(hole))]
                lines(B, np.s_[0:B.H, 0:B.W], it, REQ, 1.5 + 1.2 * close)
            for i, ((p, c, far), (v, dx, dy, spin, roll, ax, front, lf)) in enumerate(zip(CELLS, FLY)):
                C = L if front else B
                d = (c - MID) / (np.hypot(*(c - MID)) + 1e-3)
                if far > .74:                                                 # the frame keeps its teeth until it shuts
                    if close < 1:
                        c2 = MID + (c - MID) * sq * (1.02 + .02 * math.sin(t * 7 + i))
                        shard(B if i % 3 else L, p * (.80 * (1 - .5 * close)), c2, .05 * spin * out3(clamp(q / .2)), .45 * math.sin(i * 2.1 + t * 3) + .06 * roll * out3(clamp(q / .2)), ax, .9 * a, t, i)
                    continue
                z = q / lf
                if z >= 1:
                    continue
                go = 1 - (1 - z) ** 2
                c2 = c + d * 128 * v * go * np.array([1.0, .74]) + np.array([dx, dy]) * go + np.array([0, 118 * z * z])
                shard(C, p * (1 - .25 * z), c2, spin * go * .5, roll * go * .8 + .15, ax, min(1, (1 - z) * 2.6), t, i)
            sparks(L, dust.at(t, *MID), GLASS, 2.2)
            k = math.exp(-((t - SHUT[1]) / .035) ** 2)                         # the last of it is a line
            blade(B, (MID[0] - 96, MID[1] + 4), (MID[0] + 96, MID[1] - 4), 5 * k + .2, 1.9 * k, t, REQ, 7)
            flare(L, *MID, 150, 1.3 * k, REQ, (0,))
        for k, b in enumerate(CUTS):
            u, c = clamp((t - b + .025) / .05), 1 - smooth(prog(t, b + .04, b + .20 + .06 * (k == 2)))
            if u > .4 and c > 0:
                p, e = LINES[k]
                blade(L, p, tuple(x + (y - x) * u for x, y in zip(p, e)), (7 + 5 * (k == 2)) * c + .3, 1.05 * c, t + k, REQ, 4 + k, GORE * .6, 5 * (-1) ** k)
            e = math.exp(-((t - b) / .035) ** 2) if t > b - .02 else 0
            flare(L, *((10, -36), (0, -40), MID)[k], 100 + 90 * (k == 2), 1.2 * e, REQ, (0, math.pi / 2))
            sparks(L, sp[k].at(t, 0, -40), REQ, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'vaelric-s2-requiem': dict(fn=requiem, ts=S(0, 34 * F), ms=1000 / 30, split=True)}
