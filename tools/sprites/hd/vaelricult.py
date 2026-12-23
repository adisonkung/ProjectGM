"""Vaelric Ultimate Funeral of a Thousand Blades — black and red beats up round him in waves, faster and faster, until he steps through a slit
in the air. A great black sun stands up over the field and stays there. Every phantom (kept as they are) cuts once, and the six cuts stay too:
burning gashes across the face of the sun. Then its fire sinks, he shuts his sword, all six go off, and one stroke from the sky to the ground
parts the sun. The blades come down and stand there as gravestones. (user 2026-12-23: the breaking pane of glass that was here looked like his
S2; then: the cuts are not to be drawn into the sun, and no swords round it.) Blades and rock are ray-traced in b_eclipse.py."""
import math
import random

import numpy as np

import kit
from blend import burnt, lay as render
from kit import TAU, Fluid, Sim, Spray, arc, blade, clamp, fire, flare, heat, hexc, out3, prog, rays, sample, shock, smoke, smooth, sparks, sstep

INK, GORE, CRIM, ROSE, SILVER, PALE = hexc('08050a'), hexc('3c0410'), hexc('c30f28'), hexc('ff6a72'), hexc('b9b4c6'), hexc('fff2f2')
REQ = [(0, GORE * 0), (.12, GORE * 1.1), (.4, CRIM * .8), (.8, CRIM * 1.6), (1.4, CRIM * 2 + ROSE * 1.2), (2.6, PALE * 4.5), (4, PALE * 9)]
GLASS = [(0, SILVER * 0), (.2, SILVER * .12 + CRIM * .05), (.6, SILVER * .5 + ROSE * .2), (1.2, PALE * 1.6), (2.4, PALE * 5)]
F = 1 / 30
FLAT = .34
BEATS = (0, .18, .36, .58, .82, 1.05)                                        # the phantoms strike, after 1.92 s of the clip
BREAK = 2.01                                                                 # and he shuts his blade


class HD(kit.HD):
    burn = (.13, .08, .09)


SHADE = [(0, GORE * 0), (.6, GORE * .35), (1.4, GORE * 1.1), (3, CRIM * .8)]
GO = .74                                                                      # he steps through, .8 + .74 s of the clip
CHARGE = [(i / 8, 6.4 + 1.1 * math.sin(i * 2.1), i * 2.7, 2.2 + .5 * math.sin(i * 1.3) ** 2) for i in range(8)]
PULSE = (0, .20, .37, .51, .62)                                               # the beats come closer together


_r = random.Random(9)
DRIFT = [(_r.uniform(0, TAU), _r.uniform(38, 92), _r.uniform(-104, -6), _r.uniform(0, .30), _r.uniform(.6, 1.15), [_r.uniform(0, 6) for _ in range(3)], [_r.uniform(-9, 9) for _ in range(3)]) for _ in range(46)]


def drifting(t):
    """splinters of black glass at time t: (x, y, depth, size, turn) or None"""
    out = []
    for a, R, h, b, s, w0, w in DRIFT:
        z = t - b
        if z <= 0 or t > GO + .10:
            out.append(None)
            continue
        up = out3(clamp(z / .42))
        q = smooth(prog(t, GO - .12, GO + .08))                               # the slit takes them
        an = a + 2.4 * z + 5.0 * z * z
        r = R * (1 - .92 * q)
        y = (h * up - 2) * (1 - q) + (-62 + h * .25) * q
        out.append((math.cos(an) * r, y + math.sin(an) * r * FLAT, math.sin(an) * r, s * min(1, z * 9) * (1 - .8 * q), [p + v * z * (1 + z) for p, v in zip(w0, w)]))
    return out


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
        if t < GO + .10:
            render(B, 'vaelric-drift-far', t)
            render(L, 'vaelric-drift-near', t)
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


_r = random.Random(3)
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
        g = g + np.exp(-(((X - x * 184) ** 2 + (Y - y * 112) ** 2) / s)) * 1.6 * b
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


# ------------------------------------------------------------------ the black sun
SUN = np.array([0., -136.])                                                  # over the target's feet
LOW = np.array([0., -44.])                                                   # the body the phantoms strike
MID = np.array([0., -74.])                                                   # and where their cuts cross, between it and the sun
BOX9 = (560, 430, 280, 300)
TILT, ROLL = .25, -.10
CUT = []                                                                     # both ends of every cut and how much it bends
for _i, (_a, _l, _b) in enumerate(((-.42, 198, 34), (.50, 192, -34), (-.05, 214, 26), (1.02, 158, -26), (-1.10, 156, 28), (.17, 226, -40))):
    _m = MID + np.array([(-14, 12, 4, -30, 34, 0)[_i], (0, -6, 24, -6, -4, -32)[_i]])
    _d = np.array([math.cos(_a), math.sin(_a)]) * _l
    CUT.append((_m - _d, _m + _d, _b) if _i % 2 else (_m + _d, _m - _d, _b))
HEFT = (1.0, .85, .8, .95, .85, 1.35)                                       # the last is the heaviest
QUIET = 1.80                                                                 # the breath before he shuts his blade: its light goes out


def bow(i, n=30):
    """the line of cut i"""
    a, b, h = CUT[i]
    u = np.linspace(0, 1, n)[:, None]
    d = (b - a) / np.hypot(*(b - a))
    return a + (b - a) * u + np.array([-d[1], d[0]]) * h * (4 * u * (1 - u) - .5)


def grown(t):
    """the black sun at time t: px per horizon radius, reach of its disc, light, shake. It stands up with the first cut and stays"""
    z = clamp((t - .02) / .40)
    S = 20 * out3(z) * (1 + .22 * math.sin(math.pi * z) * (1 - z))
    hush = smooth(prog(t, QUIET, BREAK - .05))
    beat = sum(math.exp(-(t - b - .05) / .08) for b in BEATS if t > b + .05)
    return S * (1 + .03 * beat), smooth(clamp((t - .06) / .5)), (1.0 + .55 * beat) * (1 - .55 * hush), math.sin(t * 80) * 1.6 * beat


def gash(L, i, z, t, light=1.0, gone=0.0, ink=True, glow=True):
    """cut i, z seconds after it was made: a razor of white that opens, then a wound in the air that goes on burning. Two passes: ink, then light"""
    a, b, h = CUT[i]
    d = b - a
    ln = float(np.hypot(*d))
    d = d / ln
    u = ((L.X - a[0]) * d[0] + (L.Y - a[1]) * d[1]) / ln
    f = clamp(z / .05) * 1.04
    ok = (u > 0) & (u < min(1, f))
    if not ok.any():
        return
    v = -(L.X - a[0]) * d[1] + (L.Y - a[1]) * d[0] - h * (4 * u * (1 - u) - .5)
    q = -v if d[0] > 0 else v                                                 # up
    ok = ok & (np.abs(q) < 60)
    k = np.clip(u, 0, 1) ** (.72 if i % 2 else 1.4)                                          # thickest past the middle, and drawn out to a hair
    lens = np.clip(4 * k * (1 - k), 0, 1) ** 1.15 * ok * HEFT[i]
    hot = math.exp(-z / .075) + .7 * max(0, light - 1)
    brush = np.clip(.75 * sample('ridge', u * ln / 420 + i * .31, q / 62 + i * .7, 3 + i) + .45 * sample('cloud', u * ln / 150 + i, q / 70, 5) - .08, 0, 1)
    if gone:                                                                  # it breaks up along its length
        lens = lens * sstep(gone * 1.3 - .16, gone * 1.3 + .02, sample('cloud', u * ln / 130, q / 90 + i, 6))
    if ink:                                                                   # a stroke of a dry brush under it
        w = lens * (19 + 12 * hot)
        m = np.clip((w * (.10 + 1.25 * brush) + 2.2 * np.clip(lens * 6, 0, 1) - np.where(q > 0, q * 2.2, -q)) * .6, 0, 1) * np.clip(lens * 9, 0, 1)
        L.cover(m * .90 * min(1, light * 1.4), INK * .8 + GORE * (.35 * brush)[..., None])
    if glow:
        w = lens * (5.0 + 13 * hot) + 1e-3
        n = sample('ridge', u * ln / 230 - t * .8 + i * .3, q / 34, 2 + i)
        c = np.exp(-(np.abs(q) / (.50 + .95 * lens + 3.6 * hot * lens)) ** 1.8) * np.clip(lens * 4, 0, 1)
        run = np.exp(-(((u - ((t * 1.15 + i * .37) % 1.5) + .2) / .07) ** 2))  # a gleam runs along the edge
        body = np.exp(-(q / w) ** 2) * (lens > .02) * (.5 + 1.5 * n ** 1.6)
        X, Y = L.X / 62, (L.Y + t * 118) / 74
        fl = sample('ridge', X + i, Y, 4 + i) * .6 + sample('cloud', X * 1.6, Y * 1.3, 7) * .55
        H = lens * (30 + 16 * hot)
        lick = np.clip(1 - np.maximum(q, 0) / (H * np.clip(fl * 1.9 - .45, .02, 1.3) + 1e-3), 0, 1) * (q > -1) * (lens > .03)
        L.add(heat((c * (1.25 + 3.0 * hot + 1.5 * run) + body * (.42 + 1.5 * hot) + lick ** 1.3 * (.22 + .95 * fl)) * light, REQ))


def swallowed(p, u, k):
    """a thing at p (n, 2) on its way into the hole: u 0..1, k = the sense in which it goes round"""
    d = p - SUN
    a, r = np.arctan2(d[:, 1] / .55, d[:, 0]), np.hypot(d[:, 0], d[:, 1] / .55)
    u = np.clip(u, 0, 1)
    a, r = a + k * 3.4 * u ** 1.6, r * (1 - u) ** 1.25
    f = .55 - .20 * u
    return SUN + np.stack([np.cos(a) * r, np.sin(a) * r * f], 1)


_r = random.Random(21)
ROCK = [(_r.uniform(0, TAU), _r.uniform(44, 176), _r.uniform(0, .9), _r.uniform(.75, 1.15), _r.uniform(3.2, 11.5), [_r.uniform(0, 6) for _ in range(3)], [_r.uniform(-5, 5) for _ in range(3)]) for _ in range(44)]
_r = random.Random(8)
EMBER = [(_r.randrange(6), _r.uniform(.06, .94), _r.uniform(.10, 1.75), _r.uniform(.30, .60), _r.uniform(30, 96), _r.uniform(-16, 16), _r.uniform(.5, 1.5)) for _ in range(190)]      # what rises off the burning cuts


def lifted(t):
    """broken ground on its way up: (x, y, depth toward us, size, turn) or None"""
    out = []
    for a, R, b, lf, s, w0, w in ROCK:
        z = (t - b - .12) / lf
        if not 0 < z < 1:
            out.append(None)
            continue
        q = smooth(z) ** 1.25
        an = a + 2.6 * q + 1.6 * q ** 4
        r = R * (1 - q) ** .8
        out.append((math.cos(an) * r, (4 + math.sin(an) * r * FLAT) * (1 - q) + SUN[1] * q, math.sin(an) * r, s * min(1, z * 8) * (1 - .75 * q ** 2), [p + v * z * (1 + z) for p, v in zip(w0, w)]))
    return out


def ground_shade(B, t, lim, k, e, seed=2):
    rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
    lim = lim * (1 + .14 * (sample('cloud', th * 3, np.float32(.6 + t * .2), seed) - .5))
    n = sample('ridge', th * 3 - t * .25, rho / 150 + t * .8, 6)
    g = np.clip((lim - rho) / 44, 0, 1)
    B.cover(g * .74 * k, INK + GORE * (.30 * n)[..., None])
    B.add(heat((g * n ** 2.6 * .9 + np.exp(-((rho - lim + 14) / 6) ** 2) * n ** 1.5 * .7) * e * k, REQ))


def within(B, L):
    """the glow round the sun ends in an oval, what goes up fades into the sky and the disc thins out to the sides: nothing may show the edge of the picture"""
    y = B.Y - SUN[1]
    oval = sstep(1.0, .55, np.hypot(B.X / 276, np.where(y < 0, -y / 164, y / 262)))
    for C, m in ((B, oval), (L, smooth(np.clip((L.Y + 296) / 60, 0, 1)) * smooth(np.clip((279 - np.abs(L.X)) / 52, 0, 1)))):
        C.light *= m[..., None]
        C.c *= m[..., None]
        C.a *= m
    return B, L


def eclipse(ts, px=1.25):
    """origin = the target's feet, t = 0 when the first phantom strikes: the black sun stands over the field, and six cuts burn before it"""
    from eclipse import sun
    sp = [Spray(80, 9 + i, (110, 560), (.14, .38), born=(b + .03, b + .07), grav=60, flat=.8, spread=(90, 24)) for i, b in enumerate(BEATS)]
    r = random.Random(4)
    dust = [(np.array([[r.uniform(-1, 1) * 232, r.uniform(-150, 30)]]), r.uniform(.10, 1.60), r.uniform(.30, .55), r.uniform(.7, 1.7)) for _ in range(80)]
    for t in ts:
        B, L = HD(*BOX9, px), HD(*BOX9, px)
        S, size, e, sh = grown(t)
        up = smooth(clamp(t / .35))
        made = sum(smooth(clamp((t - b - .03) / .12)) for b in BEATS) / 6
        hush = smooth(prog(t, QUIET, BREAK - .05))
        ground_shade(B, t, 120 + 85 * made, min(1, .35 + up), (.5 + .75 * made) * (1 - .5 * hush))
        q = np.hypot((B.X - SUN[0]) / 1.25, B.Y - SUN[1])                     # day goes out round it
        B.cover(np.exp(-(q / (84 + 58 * up)) ** 2.4) * (.30 + .54 * up) * clamp(t / .12), INK * .7 + GORE * .16)
        if S > .5:
            B.add((np.exp(-(q / (30 + 6 * S)) ** 2) * .30 * e * up)[..., None] * CRIM)
            rays(B, *SUN, 250, (.35 + .3 * made) * e * up * (1 - .7 * hush), t * .5, REQ, 5, inner=.24)
        render(B, 'vaelric-lifted-far', t, 1.0, 1.0)
        if S > .5:
            sun(L, float(SUN[0] + sh), float(SUN[1]), S, e, t, REQ, INK, TILT, ROLL, size)
        render(L, 'vaelric-lifted-near', t, 1.0, 1.0)
        dust_ = []
        for p, b, lf, s in dust:                                              # loose sparks go up to it
            z = (t - b) / lf
            if 0 < z < 1 and t < BREAK - .06:
                v = np.linspace(max(0, z - .16), z, 6)
                Q = swallowed(np.repeat(p, 6, 0), v ** 1.5, 1)
                g = math.sin(math.pi * z) ** .6
                dust_ += [(*Q[q], *Q[q + 1], s * (.12 + .30 * q / 4), g * (.10 + .90 * (q / 4) ** 1.6)) for q in range(5)]
        sparks(B, dust_, REQ, 1.4)
        now = [(i, t - b) for i, b in enumerate(BEATS) if t > b]
        last = min((z for _, z in now), default=1)
        lit = (1 + .55 * math.exp(-last / .06)) * (1 - .42 * hush)           # each new cut makes the others flare
        for i, z in now:
            gash(L, i, z, t, lit if z > last else 1, glow=False)
        for i, z in now:
            gash(L, i, z, t, lit if z > last else 1, ink=False)
        for i, z in now:
            a, b, h = CUT[i]
            d = (b - a) / np.hypot(*(b - a))
            if z < .14:                                                       # the point of the blade
                P = bow(i, 40)[min(39, int(z / .05 * 39))]
                flare(L, *P, 190, 1.9 * math.exp(-((z - .04) / .03) ** 2), REQ, (math.atan2(d[1], d[0]), math.pi / 2 + math.atan2(d[1], d[0])))
            sparks(L, sp[i].at(t, *LOW), REQ, 2.0)
            v = (z - .04) / .30                                               # a ring of pressed air from where it struck
            if 0 < v < 1:
                shock(B, 0, 0, 30 + (120 + 14 * i) * out3(v), 16 * (1 - v) + 2, 1.5 * (1 - v) ** 1.3, t, REQ, FLAT, 3 + i)
        em = []
        for i, u, b, lf, vy, sx, s in EMBER:
            z = (t - max(b, BEATS[i] + .08)) / lf
            if 0 < z < 1:
                x, y = bow(i, 24)[int(u * 23)]
                x, y = x + sx * z * 1.4 + 3 * math.sin(z * 9 + u * 30), y - vy * z * lf * 2
                em.append((x, y, x - sx * .04, y + vy * .07, s * .55, math.sin(math.pi * z) ** .7))
        sparks(L, em, REQ, 1.7)
        yield within(B, L)


# ------------------------------------------------------------------ one stroke, and the burial
SEAM = np.array([33., -298.]), np.array([-14., 26.])                         # from the sky through the sun into the ground
_r = random.Random(33)
GRAVES = []                                                                  # his blades come down round the dead: x, how far away, length, lean, when, turn, buried
for _i in range(46):
    for _ in range(200):
        _x, _y = _r.uniform(-222, 222), _r.uniform(-150, 250)
        if (_x / 222) ** 2 + (_y / 250) ** 2 < 1 and (abs(_x) > 34 or abs(_y) > 60) and all(math.hypot(_x - g[0], (_y - g[1]) * .5) > 17 for g in GRAVES):
            break
    GRAVES.append((_x, _y, _r.uniform(64, 118), (_r.uniform(-.24, .24), _r.uniform(-.16, .16)), .07 + .20 * _r.random() + .10 * math.hypot(_x, _y) / 250, _r.uniform(-.9, .9), _r.uniform(.20, .30)))
FALL = .10
GONE = (.92, 1.34)
GREAT = (4, 26, 262, (.055, .02), 0.0, .12, .17)                            # and where the stroke went in, one as tall as a tree


def seam_side(L, off=0.0):
    a, b = SEAM
    d = (b - a) / np.hypot(*(b - a))
    return (L.X - a[0]) * -d[1] + (L.Y - a[1]) * d[0] + off, d


def burial(ts, px=1.25):
    """the stroke parts the black sun, what it had swallowed comes out at once, and his thousand blades fall as gravestones; t = 0 with the damage"""
    from eclipse import sun
    a, b = SEAM
    sp = Spray(240, 5, (160, 860), (.20, .60), born=(0, .04), grav=200, flat=.85, spread=(30, 60))
    em = Spray(300, 9, (10, 120), (.30, .55), size=(.4, 1.3), born=(.32, 1.05), grav=-150, flat=.6, spread=(210, 56), streak=.03)
    down = Spray(150, 8, (90, 420), (.3, .6), size=(.3, 1.2), born=(.0, .10), grav=460, flat=.8, spread=(24, 24))

    def feed(f, t):
        k = math.exp(-((t - .03) / .05) ** 2)
        if k > .02:                                                           # out of the seam and over the ground
            s, d = seam_side(f)
            u = ((f.X - a[0]) * d[0] + (f.Y - a[1]) * d[1]) / np.hypot(*(b - a))
            g = np.exp(-(s / 15) ** 2) * (u > .25) * (u < 1.02) * k
            f.splat(g, .55, 1.5, np.sign(s) * -1100, 40)
            f.splat(np.exp(-((f.X / 90) ** 2 + ((f.Y + 8) / 12) ** 2)) * k, .7, 1.2, f.X * 5, -300)
    sm = Sim(Fluid(*BOX9, res=1.5, swirl=13, rise=120, cool=3.6, fade=5.0, churn=900, seed=4), feed, t0=-.03)
    s0, z0, e0, _ = grown(BREAK - .001)
    for t in ts:
        B, L = HD(*BOX9, px), HD(*BOX9, px)
        fl = sm.to(t)
        hit = math.exp(-(t / .06) ** 2)
        out = 1 - smooth(prog(t, *GONE))
        ground_shade(B, t, 205 + 26 * out3(clamp(t / .2)), out, .8 + 2.0 * hit)
        kit.cracks(B, 0, 2, 205, out3(clamp(t / .16)), 1.5 * out * (.5 + 1.2 * math.exp(-t / .25) + .22 * math.sin(t * 13) ** 2), REQ, 5, 11, FLAT, dark=out)
        q = np.hypot((B.X - SUN[0]) / 1.25, B.Y - SUN[1])
        B.cover(np.exp(-(q / 134) ** 2.4) * .75 * (1 - smooth(prog(t, .05, .40))), INK * .8 + GORE * .3)
        B.add((np.exp(-((B.X / 230) ** 2 + ((B.Y + 60) / 170) ** 2)) * (1.1 * hit + .26 * math.exp(-t / .16)))[..., None] * CRIM)
        rays(B, *SUN, 330, 2.0 * (1 - prog(t, 0, .30)) ** 2, t, REQ, 5, inner=.18)
        left = 1 - smooth(prog(t, .16, .46))                                  # its smoke is gone before the blades stand still
        if left > 0:
            smoke(B, fl, INK * .7, GORE * 1.0, .80 * left, 1.0)
            fire(B, fl, REQ, 1.15 * left, t, 1.6, INK * .6)
        sky = smooth(np.clip((B.Y + 266) / 50, 0, 1))                         # they fall out of nowhere
        render(B, 'vaelric-graves-far', t, 1.0, 1.0, mask=sky) if out >= 1 else sink(B, 'vaelric-graves-far', t)
        s, d = seam_side(L)
        part = out3(clamp(t / .34))
        half = 1 - smooth(prog(t, .10, .34))
        if half > 0:                                                          # each half slides its own way and burns down
            for k in (-1, 1):
                o = np.array([d[1], -d[0]]) * k * (6 + 74 * part) + d * k * 34 * part
                m = np.clip((-(s + (o[0] * d[1] - o[1] * d[0])) * k) * L.k * .8 + .5, 0, 1).astype(np.float32)
                n = sample('cloud', (L.X - o[0]) / 150, (L.Y - o[1]) / 150, 3)
                m = m * sstep(1 - half - .15, 1 - half + .12, n + .10)
                sun(L, float(SUN[0] + o[0]), float(SUN[1] + o[1]), s0 * (1 + .30 * part), 1.4 + 2.2 * hit, t + BREAK, REQ, INK, TILT, ROLL + k * .30 * part, min(1, z0 + .5 * part), mask=m, black=clamp(half * 1.8 - .5))
                edge = np.exp(-((s + (o[0] * d[1] - o[1] * d[0])) / 1.6) ** 2) * np.exp(-(np.hypot(L.X - SUN[0] - o[0], L.Y - SUN[1] - o[1]) / (s0 * 5.2)) ** 4)
                L.add(heat(edge * 2.4 * half, REQ))
        render(L, 'vaelric-graves-near', t, 1.0, 1.0, mask=sky) if out >= 1 else sink(L, 'vaelric-graves-near', t)
        for x, y, ln, lean, w, turn, bur in GRAVES:                           # each strikes a spark
            z = (t - w) / .16
            if 0 < z < 1:
                C = L if y < 0 else B
                gx, gy = x, -y * FLAT
                g = np.exp(-(((C.X - gx) / (5 + 26 * z)) ** 2 + ((C.Y - gy) / (2 + 9 * z)) ** 2))
                C.add(heat(g * (1 - z) ** 2 * 1.8, REQ))
                blade(C, (gx - lean[0] * 170, gy - 170), (gx, gy + 2), 3.4 * (1 - z), .9 * (1 - z), t + x, REQ, 7)
        if t < .26:                                                           # the six cuts go off with it
            for k in (True, False):
                for i in range(6):
                    gash(L, i, 9, t + BREAK, .58 + 1.5 * math.exp(-(t / .05) ** 2), clamp((t - .03) / .22), ink=k, glow=not k)
        c = 1 - smooth(prog(t, .05, .26))                                     # the stroke itself
        if c > 0:
            u = clamp((t + .02) / .035)
            blade(L, a - d * 6, a + (b - a + d * 12) * u, 34 * c + .4, 2.1 * c, t, REQ, 4, GORE * .4)
            blade(L, a - d * 6, a + (b - a + d * 12) * u, 9 * c + .2, 2.2 * c, t + 3, REQ, 6)
        flare(L, *SUN, 420, 2.3 * hit, REQ, (0, math.atan2(d[1], d[0])))
        flare(L, *LOW, 260, 1.6 * hit, REQ, (0,))
        for i in range(3):
            z = clamp((t - .07 * i) / .46)
            if 0 < z < 1:
                shock(L if i else B, 0, 0, 20 + (232 - 26 * i) * out3(z), 24 * (1 - z) + 2, 2.0 * (1 - z) ** 1.3, t, REQ, FLAT, 4 + i)
        z = clamp(t / .36)
        if 0 < z < 1:                                                         # and the air itself is thrown back
            rr, th = np.hypot(L.X - SUN[0], L.Y - SUN[1]), np.arctan2(L.Y - SUN[1], L.X) / TAU
            R = 40 + 215 * out3(z)
            n = sample('ridge', th * 5, rr / 260 - t, 8)
            L.add(heat(np.where(rr < R, np.exp(-(R - rr) / (26 * (1 - z) + 3)), np.exp(-(rr - R) / 1.6)) * (.15 + 1.4 * n ** 1.6) * (1 - z) ** 1.4 * 1.5, REQ))
        sparks(L, down.at(t, *SUN, floor=20), REQ, 2.0)
        sparks(L, sp.at(t, 6, -100), REQ, 2.2)
        sparks(L, em.at(t, 0, -30), REQ, 1.7)
        yield within(B, L)


def sink(L, name, t):
    """the gravestones go out from the top down, in embers"""
    k = prog(t, *GONE)
    n = sample('cloud', L.X / 170, L.Y / 230, 4) * .55 + .45 * np.clip((L.Y + 120) / 180, 0, 1)
    burnt(L, name, t, n, k, REQ, 1.0, 1.0, rim=1.3)


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'vaelric-ult-surge': dict(fn=surge, ts=S(0, 1.12, 1.12 / 34), ms=1120 / 34, split=True),
    'vaelric-ult-eclipse': dict(fn=eclipse, ts=S(0, 2.01, 2.01 / 60), ms=2010 / 60, split=True),
    'vaelric-ult-burial': dict(fn=burial, ts=S(0, 42 * F), ms=1000 / 30, split=True),
}
