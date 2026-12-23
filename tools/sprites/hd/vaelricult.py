"""Vaelric Ultimate Funeral of a Thousand Cuts — black and red beats up round him in waves, faster and faster, until he steps through a slit
in the air. At the target every phantom (kept as they are) cuts the place itself, as in his S2 but as wide as the whole fight: six wounds
that stay open with a red night behind them. When he shuts his blade all of the space there breaks. (draft)"""
import math
import random

import cv2
import numpy as np

import kit
from kit import TAU, Fluid, Sim, Spray, arc, blade, clamp, fire, flare, heat, hexc, out3, prog, rays, sample, shock, smoke, smooth, sparks, sstep
from sketch import lines, pane, part
from vaelric1 import clip_poly

INK, GORE, CRIM, ROSE, SILVER, PALE = hexc('08050a'), hexc('3c0410'), hexc('c30f28'), hexc('ff6a72'), hexc('b9b4c6'), hexc('fff2f2')
REQ = [(0, GORE * 0), (.12, GORE * 1.1), (.4, CRIM * .8), (.8, CRIM * 1.6), (1.4, CRIM * 2 + ROSE * 1.2), (2.6, PALE * 4.5), (4, PALE * 9)]
GLASS = [(0, SILVER * 0), (.2, SILVER * .12 + CRIM * .05), (.6, SILVER * .5 + ROSE * .2), (1.2, PALE * 1.6), (2.4, PALE * 5)]
F = 1 / 30
FLAT = .34
BEATS = (0, .18, .36, .58, .82, 1.05)                                        # the phantoms strike, after 1.92 s of the clip
BREAK = 2.01                                                                 # and he shuts his blade
class HD(kit.HD):
    burn = (.13, .08, .09)


def sheen(X, Y, seed, slide):
    q = X * .62 + Y * .5
    return np.exp(-((np.mod(q + slide, 74) - 20) / 5.5) ** 2) + .55 * np.exp(-((np.mod(q + slide, 74) - 33) / 1.8) ** 2)


def slab(L, p, e, seed, slide=0.0, body=.9, alpha=1.0, image=None, frame=0.0):
    """a pane of black glass, polygon p: dark, a cold band of reflection, a silver edge. image(X, Y) = red light inside; frame = width of its iron"""
    with part(L, p, 6) as C:
        if C is None:
            return
        sl, m = pane(C, p)
        if sl is None or min(m.shape) < 3:
            return
        X, Y = C.X[sl], C.Y[sl]
        n = sample('cloud', X / 110 + seed * .37, Y / 110, 3)
        a = m * body * alpha
        C.c[sl] = C.c[sl] * (1 - a[..., None]) + (INK * .9 + SILVER * (.03 * n)[..., None] + CRIM * (.03 * (1 - n))[..., None]) * a[..., None]
        C.a[sl] = C.a[sl] * (1 - a) + a
        C.light[sl] *= 1 - a[..., None]
        if image is not None:
            C.light[sl] += heat(m * image(X, Y) * alpha, REQ)
        C.light[sl] += heat(m * sheen(X, Y, seed, slide) * (.05 + .30 * n ** 2) * alpha * e, GLASS)
        q = np.asarray(p)
        it = []
        for i in range(len(q)):
            d = q[(i + 1) % len(q)] - q[i]
            g = (d[1] * .5 + -d[0] * -.85) / (np.hypot(*d) + 1e-6)
            it.append((*q[i], *q[(i + 1) % len(q)], .8 if frame else .7, alpha * (.16 + .75 * clamp(g))))
        if frame:
            mid = q.mean(0)
            f = C.streaks([(a, b, c, d, frame, 1) for a, b, c, d, _, _ in it])
            C.cover(f * alpha, INK * 1.6 + SILVER * (.05 + .10 * sample('fine', C.X / 50, C.Y / 50, seed))[..., None])
            for k, g in ((1 - .5 * frame / 40, .55), (1 + .45 * frame / 40, 1.0)):   # the light runs along both its rims
                lines(C, np.s_[0:C.H, 0:C.W], [(*(mid + (np.array([a, b]) - mid) * k), *(mid + (np.array([c, d]) - mid) * k), .7, w * g) for a, b, c, d, _, w in it], GLASS, 1.2 * e)
        else:
            lines(C, np.s_[0:C.H, 0:C.W], it, GLASS, 1.15 * e)


SHADE = [(0, GORE * 0), (.6, GORE * .35), (1.4, GORE * 1.1), (3, CRIM * .8)]
GO = .74                                                                      # he steps through, .8 + .74 s of the clip
CHARGE = [(i / 8, 6.4 + 1.1 * math.sin(i * 2.1), i * 2.7, 2.2 + .5 * math.sin(i * 1.3) ** 2) for i in range(8)]
PULSE = (0, .20, .37, .51, .62)                                               # the beats come closer together


def surge(ts, px=1.5):
    """origin = his feet, t = 0 at .8 s of the clip"""
    r = random.Random(7)
    mot = [(r.uniform(0, TAU), r.uniform(54, 118), r.uniform(-.05, .56), r.uniform(.16, .30), r.uniform(.8, 2.1), r.uniform(-1.2, 1.2)) for _ in range(110)]
    sp = Spray(120, 5, (80, 460), (.18, .42), born=(GO + .02, GO + .06), grav=60, flat=1, spread=(6, 50))

    def feed(f, t):
        if t < GO - .05:
            g = clamp((t + .1) / .3)
            for i in range(7):                                                # black fire along the ring
                a = TAU * i / 7 + t * 5
                x, y = math.cos(a) * 50, math.sin(a) * 50 * FLAT
                f.splat(np.exp(-(((f.X - x) / 9) ** 2 + ((f.Y - y) / 6) ** 2)) * g, .16, 1.0, -math.sin(a) * 90, -150)
    sm = Sim(Fluid(300, 280, 150, 224, res=1.2, swirl=12, rise=170, cool=3.4, fade=2.6, churn=700, seed=3), feed, t0=-.12)
    for t in ts:
        B, L = HD(300, 280, 150, 224, px), HD(300, 280, 150, 224, px)
        fl = sm.to(t)
        k = smooth(clamp(t / GO))
        q = t - GO
        out = 1 - smooth(prog(q, .0, .26))
        shut = clamp(q / .10)
        rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
        n = sample('ridge', th * 3 + t * .5, rho / 130 - t * .9, 5)
        lim = (70 + 22 * k) * out3(clamp((t + .06) / .2)) * (1 + .24 * (sample('cloud', th * 4, np.float32(.2 + t * .4), 5) - .5)) * (1 - .55 * out3(shut))
        g0 = np.clip((lim - rho) / 14, 0, 1)
        B.cover(g0 * .84 * out, INK * .9 + GORE * (.45 * n)[..., None])
        B.add(heat((g0 * n ** 2.2 * 1.5 * np.clip(rho / 30, .3, 1) + np.exp(-((rho - lim + 5) / 3.6) ** 2) * (.3 + n)) * out, REQ))
        smoke(B, fl, INK * .6, GORE * .7, .85 * out, 1.0)
        fire(B, fl, REQ, .85 * out, t, 1.7, INK * .7)
        for i, b in enumerate(PULSE):                                         # each beat: a ring over the ground and a shell of pressed air
            z = (t - b) / .34
            if 0 < z < 1:
                e = (.9 + .22 * i) * (1 - z) ** 1.3
                for C, s in ((B, -1), (L, 1)):
                    D = HD(300, 280, 150, 224, px)
                    shock(D, 0, 0, 20 + (92 + 7 * i) * out3(z), 20 * (1 - z) + 2.5, 1.9 * e, t, REQ, FLAT, 3 + i)
                    C.light += D.light * ((C.Y * s > 0)[..., None])
                R = 26 + (72 + 6 * i) * out3(z)
                X, Y = B.X / R, (B.Y + 34) / (R * .92)
                rr = np.hypot(X, Y)
                nn = sample('ridge', np.arctan2(Y, X) / TAU * 4, rr - t * 2, 6 + i)
                B.add(heat(np.where(rr < 1, np.exp(-(1 - rr) / .10), np.exp(-(rr - 1) / .012)) * (.2 + 1.2 * nn ** 1.6) * e * .9 * (B.Y < 10), REQ))
        for b, w, a0, span in CHARGE:                                         # waves going up round him
            z = (t / .62 + b) % 1
            if t - z * .62 < -.05:
                continue
            g = math.sin(math.pi * min(1, z * 1.03)) ** .7 * (.5 + .6 * k) * out
            if g <= .03:
                continue
            y, R = 2 - 122 * z ** 1.1, 64 * (.60 + .52 * math.sin(math.pi * min(1, z * .85 + .18))) * (1 - .7 * out3(shut))
            for C, s in ((B, -1), (L, 1)):
                side = sstep(-1.5, 1.5, (C.Y - y) * s)
                arc(C, 0, y + 5, R * 1.02, a0 + w * t * 1.3 - .10, span * 1.1, 62, 1.0, t, SHADE, (INK * .7, GORE * .16), int(a0) + 4, FLAT, 1, .55 + .45 * min(1, g), .5, .95 * min(1, g), side=side)
                arc(C, 0, y, R, a0 + w * t * 1.3, span, 24, 1.5 * g, t, REQ, (INK, GORE * .5), int(a0) + 3, FLAT, 1, .5 + .5 * min(1, g), 2.5, .9 * min(1, g), side=side)
        for a, R2, b, lf, s, w in mot:                                        # and light drawn in to him
            z = (t - b) / lf
            if 0 < z < 1 and t < GO:
                p = [(math.cos(a + w * v) * R2 * (1 - v) ** 1.3, -46 + math.sin(a + w * v) * R2 * .8 * (1 - v) ** 1.3) for v in (max(0, z - .20), z)]
                sparks(L if math.sin(a) > 0 else B, [(*p[0], *p[1], s * .38, math.sin(math.pi * z))], REQ, 1.4)
        beam = (.35 + .9 * k) * (1 - smooth(prog(q, -.02, .05)))              # the star over his head, as before
        y0 = -118 - 10 * k
        B.add(heat(np.exp(-(np.abs(B.X) / (1.6 + 2.4 * k)) ** 1.5) * (B.Y > y0) * (B.Y < 0) * np.clip((B.Y - y0) / 14, 0, 1) * (1 + .5 * sample('ridge', B.X / 40, B.Y / 120 + t * 3, 4)) * beam * 1.2, REQ))
        flare(L, 0, y0, 96 + 40 * k, 1.35 * beam, REQ, (math.pi / 2, 0))
        # gone: a slit in the air takes him
        op = out3(clamp((q + .07) / .07)) * (1 - smooth(prog(q, .05, .20)))
        if op > .01:
            wound(L, np.array([2, 10.]), np.array([-4, -136.]), t, 24 * op, .9 + 1.0 * math.exp(-(q / .05) ** 2), 5, .6)
        c = math.exp(-((q - .02) / .05) ** 2)
        blade(L, (3, 34), (-6, -176), 7 * c + .2, 1.6 * c, t, REQ, 4, GORE * .5) if c > .02 else None
        flare(L, 0, -56, 170, 1.05 * c, REQ, (math.pi / 2, 0))
        rays(L, 0, -56, 130, 1.0 * c, t, REQ, 4, inner=.10)
        z = clamp((q - .02) / .30)
        if 0 < z < 1:
            shock(L, 0, 0, 12 + 106 * out3(z), 13 * (1 - z) + 1.5, 1.7 * (1 - z) ** 1.4, t, REQ, FLAT, 3)
        sparks(L, sp.at(t, 0, -56), REQ, 1.9)
        yield B, L


MID, RX, RY = np.array([0., -64.]), 184, 112                                  # the pane of space that will break
BOX9 = (500, 380, 250, 256)
_r = random.Random(3)
CUT = []                                                                      # both ends of every cut
for _i, (_a, _l) in enumerate(((-.50, 196), (.56, 188), (-.10, 206), (1.02, 142), (-1.20, 134), (.20, 202))):
    _m = MID + np.array([_r.uniform(-14, 14), _r.uniform(-13, 13)])
    _d = np.array([math.cos(_a), math.sin(_a)]) * _l
    CUT.append((_m - _d, _m + _d) if _i % 2 else (_m + _d, _m - _d))


def shatter(seed=5):
    """the pane as it will break: splinters along the six cuts, plates between -> (corners round their middle, middle, distance out 0..1)"""
    r = random.Random(seed)
    pts = []
    for a, b in CUT:
        d = b - a
        n = np.array([-d[1], d[0]]) / np.hypot(*d)
        for i in range(8):
            pts.append(a + d * (.10 + .80 * (i + r.uniform(.1, .9)) / 8) + n * r.choice((-1, 1)) * r.uniform(6, 17))
    for i in range(44):
        a, d = r.uniform(0, TAU), r.random() ** .5
        pts.append(MID + np.array([math.cos(a) * d * RX, math.sin(a) * d * RY]))
    rim = [MID + np.array([math.cos(TAU * i / 17) * RX * r.uniform(.86, 1.08), math.sin(TAU * i / 17) * RY * r.uniform(.86, 1.08)]) for i in range(17)]
    out = []
    for i, c in enumerate(pts):
        p = rim
        for j, o in enumerate(pts):
            if i != j and len(p) > 2 and np.hypot(*(o - c)) < 150:
                p = clip_poly(p, (c + o) / 2, o - c)
        if len(p) > 2 and cv2.contourArea(np.array(p, np.float32)) > 16:
            p = np.array(p)
            m = p.mean(0)
            out.append((p - m, m, float(np.hypot(*((m - MID) / (RX, RY))))))
    return out


PLATES = shatter()


def mouth(seed=3, n=64):
    """the hole that is left: torn, with a long point where every cut ran out"""
    r = random.Random(seed)
    out = []
    for i in range(n):
        a = TAU * i / n
        k = r.uniform(.72, .85) if i % 2 else r.uniform(.86, .98)
        for l in CUT:
            for q in l:
                e = (q - MID) / (RX, RY)
                da = abs((math.atan2(e[1], e[0]) - a + math.pi) % TAU - math.pi)
                k = max(k, float(np.hypot(*e)) * (1 - da / .20))
        out.append(MID + np.array([math.cos(a) * RX, math.sin(a) * RY]) * k)
    return np.array(out)


HOLE = mouth()
STAR = [(_r.uniform(-1, 1), _r.uniform(-1, 1), _r.uniform(.5, 1.5), _r.uniform(.5, 1)) for _ in range(110)]


def night(L, m, t, e=1.0, cx=0.0, cy=-64.0, sun=1.0):
    """what is behind the world, inside mask m"""
    ys, xs = np.nonzero(m > .01)
    if len(xs) == 0:
        return
    sl = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = m[sl]
    X, Y = L.X[sl] - cx, L.Y[sl] - cy
    a, d = np.arctan2(Y * 1.5, X), np.hypot(X, Y * 1.5)
    w = m[..., None]
    L.light[sl] *= 1 - w
    L.c[sl] = L.c[sl] * (1 - w) + INK * .22 * w
    L.a[sl] = L.a[sl] * (1 - m) + m
    n = sample('ridge', a / TAU * 2 + d / 420 - t * .5, d / 220 + t * .9, 5)
    c = sample('cloud', X / 170 + t * .1, Y / 120, 3)
    g = n ** 2.6 * 1.05 * np.clip(d / 70, .25, 1.1) + sstep(.42, .85, c) * .36
    if sun:
        o = np.hypot(X - 8, Y + 14)                                           # a hollow sun
        g = np.where(o < 30, g * .05, g) + (np.exp(-((o - 32) / 2.2) ** 2) * 1.5 + np.exp(-np.clip(o - 32, 0, 99) / 15) * (o > 32) * .55) * sun
    for x, y, s, b in STAR:
        g = g + np.exp(-(((X - x * RX) ** 2 + (Y - y * RY) ** 2) / s)) * 1.6 * b
    L.light[sl] += heat(m * g * e, REQ)


def wound(L, a, b, t, w, e, seed, sun=0.0):
    """a slit in the air from a to b with the red night behind it; w = half its width"""
    d = b - a
    ln = float(np.hypot(*d))
    dx, dy = (float(q) / ln for q in d)
    X, Y = L.X - float(a[0]), L.Y - float(a[1])
    u, v = (X * dx + Y * dy) / ln, -X * dy + Y * dx
    ok = (u > 0) & (u < 1)
    lens = np.clip(1 - np.abs(u * 2 - 1) ** 1.6, 0, 1)
    k = u * ln / 34 + seed * 3.7
    saw = lambda q, s_: np.abs(((q + s_) % 1) - .5) * 2                        # torn: long uneven teeth, each side its own
    up = v < 0
    tooth = np.where(up, saw(k, 0) * .6 + saw(k * 1.7, .3) * .4, saw(k * .9, .4) * .6 + saw(k * 1.9, .1) * .4)
    open_ = lens * (.66 + .50 * tooth)
    wd = w * open_ + 1e-3
    m = np.clip((wd - np.abs(v)) * L.k * .9 + .5, 0, 1) * ok * (w > .2)
    night(L, m, t, .95, sun=sun)
    o = np.abs(v) - wd
    L.add(heat((np.exp(-(o / .85) ** 2) * 1.5 + np.exp(-np.maximum(o, 0) / 8) * (o > 0) * .30) * ok * np.clip(lens * 2.2, 0, 1) * e, REQ))


def fissures(L, t, more):
    """the joints between the plates run out from the cuts that were made"""
    it = []
    for p, m, far in PLATES:
        q = p + m
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            c = (a + b) / 2
            e = 0.0
            for (p0, p1), bt in zip(CUT, BEATS):
                z = t - bt - .05
                if z > 0:
                    d = (p1 - p0) / np.hypot(*(p1 - p0))
                    e = max(e, clamp((54 * out3(clamp(z / .16)) + 70 * more - abs(float((c - p0) @ np.array([-d[1], d[0]])))) / 22) * (.22 + .8 * math.exp(-z / .10) + .75 * more))
            if e > .03:
                it.append((*a, *b, .55 + .45 * more ** 2, e * (.5 + .5 * math.sin(c[0] * 3 + c[1]) ** 2)))
    if it:
        lines(L, np.s_[0:L.H, 0:L.W], it, GLASS, .95 + .35 * more ** 3)


def rifts(ts, px=1.25):
    """origin = the target's feet, t = 0 when the first phantom strikes"""
    sp = [Spray(70, 9 + i, (90, 480), (.14, .40), born=(b + .03, b + .08), grav=160, flat=.8, spread=(70, 34)) for i, b in enumerate(BEATS)]
    r = random.Random(4)
    come = [(r.uniform(0, TAU), r.uniform(.6, 1.25), r.uniform(1.10, 1.78), r.uniform(.18, .34), r.uniform(.8, 2.2)) for _ in range(130)]
    for t in ts:
        B, L = HD(*BOX9, px), HD(*BOX9, px)
        more = smooth(clamp((t - 1.30) / (BREAK - 1.30)))
        made = sum(t > b + .03 for b in BEATS)
        rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU       # the ground under it goes dark
        lim = (60 + 17 * made) * out3(clamp(t / .15)) * (1 + .20 * (sample('cloud', th * 3, np.float32(.6 + t * .2), 5) - .5))
        n = sample('ridge', th * 3, rho / 130 - t * .5, 6)
        B.cover(np.clip((lim - rho) / 20, 0, 1) * .70, INK + GORE * (.4 * n)[..., None])
        B.add(heat(np.clip((lim - rho) / 20, 0, 1) * n ** 2.6 * (.7 + .8 * more) + np.exp(-((rho - lim + 7) / 3.4) ** 2) * (.25 + .8 * n), REQ))
        B.add((np.exp(-((B.X / 150) ** 2 + ((B.Y - MID[1]) / 96) ** 2)) * (.04 * made + .40 * more))[..., None] * CRIM)
        shake = math.sin(t * 74) * 2.2 * more ** 2 + sum(math.sin((t - b) * 90) * 3.0 * math.exp(-(t - b - .05) / .05) for b in BEATS if t > b + .05)
        off = np.array([shake, 0])
        for i, (b, (p, q)) in enumerate(zip(BEATS, CUT)):                     # what stays: the place is open there
            z = t - b - .04
            if z > 0:
                w = (17 + 5 * (i == 5)) * out3(clamp(z / .10)) * (1 + .12 * math.sin(t * 26 + i * 2)) * (1 + .55 * more ** 2)
                wound(B, p + (q - p) * .06 + off, q - (q - p) * .06 + off, t, w, .62 + 1.3 * math.exp(-z / .06) + .5 * more, i, .0)
        fissures(L, t, more)
        for i, (b, (p, q)) in enumerate(zip(BEATS, CUT)):
            u, c = clamp((t - b - .015) / .05), 1 - smooth(prog(t, b + .07, b + .27))
            d = (q - p) / np.hypot(*(q - p))
            if u > 0 and c > 0:                                               # the cut: white, and the air it pushes aside
                e0, e1 = p - d * 16, p - d * 16 + (q - p + d * 32) * u
                blade(L, e0, e1, 10 * c + .3, 1.35 * c, t + i, REQ, 4 + i, GORE * .6, 9 * (-1) ** i)
                nrm = np.array([-d[1], d[0]])
                for s in (-1, 1):
                    k = 10 + 34 * (1 - c)
                    blade(B, e0 + nrm * s * k, e1 + nrm * s * k, 3.2 * c + .2, .42 * c, t + i, REQ, 9 + i, None, 9 * (-1) ** i)
            m = (p + q) / 2
            flare(L, float(m[0]), float(m[1]), 170, 1.5 * math.exp(-((t - b - .055) / .03) ** 2), REQ, (math.atan2(d[1], d[0]), math.pi / 2 + math.atan2(d[1], d[0])))
            sparks(L, sp[i].at(t, float(m[0]), float(m[1])), REQ, 2.0)
        for a, R, b, lf, s in come:                                           # before the end everything is drawn in
            z = (t - b) / lf
            if 0 < z < 1:
                k0, k1 = (R * (1 - v) ** 1.4 for v in (max(0, z - .16), z))
                c0, c1 = (MID + np.array([math.cos(a) * RX, math.sin(a) * RY]) * k for k in (k0, k1))
                sparks(L, [(*c0, *c1, s * .45, math.sin(math.pi * z) ** .6)], REQ, 1.6)
        if more > 0:
            rays(L, *MID, 170, .75 * more ** 2, t * .4, REQ, 5, inner=.30)
            flare(L, *MID, 150, 1.0 * more ** 3, REQ, (0, math.pi / 2))
        yield B, L


_r = random.Random(8)
FLY = [(_r.uniform(.7, 1.35), _r.uniform(-26, 26), _r.uniform(-26, 26), _r.uniform(-7, 7), _r.uniform(3, 11) * _r.choice((-1, 1)), _r.uniform(0, TAU), _r.random() < .5, _r.uniform(.40, .74)) for _ in PLATES]
SHUTS = (.74, .90)


def burst(ts, px=1.25):
    """the whole of it breaks, for a breath one looks through the hole, then it shuts; t = 0 with the damage"""
    sp = Spray(230, 5, (160, 820), (.20, .60), born=(0, .04), grav=220, flat=.8, spread=(90, 50))
    dust = Spray(280, 9, (40, 420), (.3, .8), size=(.3, 1.2), born=(0, .06), grav=150, flat=.8, spread=(150, 80), streak=.010)
    for t in ts:
        B, L = HD(*BOX9, px), HD(*BOX9, px)
        hit = math.exp(-(t / .06) ** 2)
        close = clamp((t - SHUTS[0]) / (SHUTS[1] - SHUTS[0])) ** 1.7
        out = 1 - smooth(prog(t, .70, .98))
        rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
        lim = 176 * (1 + .20 * (sample('cloud', th * 3, np.float32(1.0), 5) - .5))
        n = sample('ridge', th * 3, rho / 130 - t * .5, 6)
        B.cover(np.clip((lim - rho) / 20, 0, 1) * .70 * out, INK + GORE * (.4 * n)[..., None])
        B.add(heat((np.clip((lim - rho) / 20, 0, 1) * n ** 2.6 * (.8 + 1.4 * hit) + np.exp(-((rho - lim + 7) / 3.4) ** 2) * (.25 + .8 * n)) * out, REQ))
        B.add((np.exp(-((B.X / 210) ** 2 + ((B.Y - MID[1]) / 140) ** 2)) * (.9 * hit + .22 * (1 - close)))[..., None] * CRIM)
        rays(B, *MID, 280, 1.9 * (1 - prog(t, 0, .28)) ** 2 + .16 * (1 - close), t, REQ, 5, inner=.30)
        sq = np.array([1 - .30 * close, 1 - close])                           # it shuts like an eye
        if close < 1:
            hole = MID + (HOLE - MID) * sq * (1 + .03 * math.sin(t * 9)) * (.70 + .30 * out3(clamp(t / .07)))
            sl, m = pane(B, hole)
            full = np.zeros((B.H, B.W), np.float32)
            full[sl] = m
            night(B, full, t + BREAK, 1.0 + 1.5 * hit + 1.2 * close, sun=1.0)
            lines(B, np.s_[0:B.H, 0:B.W], [(*hole[i], *hole[(i + 1) % len(hole)], 1.5, .85) for i in range(len(hole))], REQ, 1.5 + 1.2 * close)
        for i, ((p, c, far), (v, dx, dy, spin, roll, ax, front, lf)) in enumerate(zip(PLATES, FLY)):
            d = (c - MID) / (np.hypot(*(c - MID)) + 1e-3)
            u = np.array([math.cos(ax), math.sin(ax)])
            nn = np.array([-u[1], u[0]])
            if far > .76:                                                     # the frame keeps its teeth until it shuts
                if close >= 1:
                    continue
                q, sz, al, k = MID + (c - MID) * sq * (1.02 + .02 * math.sin(t * 7 + i)), .88 * (1 - .5 * close), 1 - smooth(prog(t, SHUTS[1] - .04, SHUTS[1])), math.cos(.45 * math.sin(i * 2.1 + t * 3))
                C, rot = (L if i % 3 == 0 else B), .05 * spin * out3(clamp(t / .2))
            else:
                z = t / lf
                if z >= 1:
                    continue
                go = 1 - (1 - z) ** 2.2
                q = c + d * 178 * v * go * np.array([1.0, .74]) + np.array([dx, dy]) * go + np.array([0, 130 * z * z])
                sz, al, k, rot = (1 - .25 * z) * (1 + (.7 if front else -.2) * go), min(1, (1 - z) * 2.6), math.cos(roll * go * .8 + .15), spin * go * .5
                C = L if front else B
            pp = (np.outer(p @ u, u) + np.outer((p @ nn) * (abs(k) + .06), nn)) * sz
            s_, o = math.sin(rot), math.cos(rot)
            pp = pp @ np.array([[o, s_], [-s_, o]]) + q
            slab(C, pp, 1.1 + 1.3 * math.exp(-((abs(k) - .8) / .1) ** 2) + hit, i, t * 240 + i * 17, .62, al, lambda X, Y: .10 + .55 * hit)
        for i, (p, q) in enumerate(CUT):                                      # the six cuts once more, all together
            c = 1 - smooth(prog(t, .02, .22))
            if c > 0:
                d = (q - p) / np.hypot(*(q - p))
                blade(L if i % 2 else B, p - d * 26, q + d * 26, 11 * c + .3, 1.35 * c, t + i, REQ, 4 + i, GORE * .5, 9 * (-1) ** i)
        flare(L, *MID, 360, 2.4 * hit, REQ, (0, math.pi / 2))
        for i in range(2):
            z = clamp((t - .08 * i) / .42)
            if 0 < z < 1:
                shock(L, 0, 0, 20 + 206 * out3(z), 20 * (1 - z) + 2, 1.8 * (1 - z) ** 1.4, t, REQ, FLAT, 4 + i)
        sparks(L, dust.at(t, *MID), GLASS, 2.2)
        sparks(L, sp.at(t, *MID), REQ, 2.1)
        k = math.exp(-((t - SHUTS[1]) / .035) ** 2)                            # the last of it is a line
        blade(L, (MID[0] - 170, MID[1] + 6), (MID[0] + 170, MID[1] - 6), 6 * k + .2, 2.0 * k, t, REQ, 7)
        flare(L, *MID, 230, 1.5 * k, REQ, (0,))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'vaelric-ult-surge': dict(fn=surge, ts=S(0, 1.12, 1.12 / 34), ms=1120 / 34, split=True),
    'vaelric-ult-rifts': dict(fn=rifts, ts=S(0, 2.01, 2.01 / 60), ms=2010 / 60, split=True),
    'vaelric-ult-burst': dict(fn=burst, ts=S(0, 30 * F), ms=1000 / 30, split=True),
}
