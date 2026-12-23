"""Vaelric Ultimate Funeral of a Thousand Blades — black and red beats up round him in waves, faster and faster, until he steps through a slit
in the air. Every phantom (kept as they are) cuts once at the target, and the light of the cut does not stay: it is drawn up into a black sun
over the field that grows with each of them, his blades round it like rays, the broken ground rising toward it. Then its fire goes out, he
shuts his sword, and one stroke from the sky to the ground parts the sun. The blades come down and stand there as gravestones.
(user 2026-12-23: the breaking pane of glass that was here looked like his S2.) Blades and rock are ray-traced in b_eclipse.py."""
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
SUN = np.array([0., -122.])                                                  # over the target's feet
LOW = np.array([0., -44.])                                                   # where the phantoms' blades meet
BOX9 = (540, 400, 270, 270)
TILT, ROLL = .25, -.10
CUT = []                                                                     # both ends of every cut and how much it bends
for _i, (_a, _l, _b) in enumerate(((-.42, 168, 26), (.50, 164, -26), (-.06, 184, 30), (.98, 132, -20), (-1.12, 128, 22), (.16, 190, -34))):
    _m = LOW + np.array([_r.uniform(-10, 10), _r.uniform(-8, 8)])
    _d = np.array([math.cos(_a), math.sin(_a)]) * _l
    CUT.append((_m - _d, _m + _d, _b) if _i % 2 else (_m + _d, _m - _d, _b))
QUIET = 1.80                                                                 # the breath before he shuts his blade: its light goes out


def bow(i, n=30):
    """the line of cut i"""
    a, b, h = CUT[i]
    u = np.linspace(0, 1, n)[:, None]
    d = (b - a) / np.hypot(*(b - a))
    return a + (b - a) * u + np.array([-d[1], d[0]]) * h * (4 * u * (1 - u) - .5)


def grown(t):
    """the black sun at time t: px per horizon radius, reach of its disc, light, shake"""
    S = sum(k * out3(clamp((t - b - .10) / .16)) * (1 + .30 * math.sin(clamp((t - b - .10) / .30) * math.pi)) for k, b in zip((4.2, 1.9, 1.9, 2.0, 2.0, 2.6), BEATS))
    size = clamp(.35 + .13 * sum(smooth(clamp((t - b - .10) / .22)) for b in BEATS[1:]))
    hush = smooth(prog(t, QUIET, BREAK - .05))
    beat = sum(math.exp(-(t - b - .12) / .07) for b in BEATS if t > b + .12)
    return S * (1 - .16 * hush), size * (1 - .45 * hush), (.95 + .55 * beat + .7 * smooth(prog(t, 1.25, QUIET))) * (1 - .72 * hush), math.sin(t * 80) * (1.6 * beat + 1.4 * smooth(prog(t, 1.3, QUIET))) * (1 - hush)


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
WHEEL = 14                                                                   # his blades stand round the sun like its rays
SWARM = [(_r.uniform(0, TAU), _r.uniform(9.6, 14.6), _r.uniform(-.7, .7), _r.uniform(32, 52), _r.uniform(0, .9), _r.uniform(0, 6)) for _ in range(34)]      # and a swarm of small ones runs with the disc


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


def rays_of_steel(t):
    """the great blades round the sun: (angle, distance of the pommel, length, how much is there, roll)"""
    out = []
    S, size, e, sh = grown(t)
    turn = -.35 * t - 1.5 * max(0, t - 1.25) ** 2
    hush = smooth(prog(t, QUIET, BREAK - .02))
    for i in range(WHEEL):
        born = BEATS[min(5, i * 6 // WHEEL)] + .14 + .02 * (i % 3)            # they come with the cuts, now here, now across
        z = (t - born) / .20
        if z <= 0:
            out.append(None)
            continue
        g = out3(clamp(z))
        ln = 96 if i % 2 else 76
        out.append((math.tau * (i * 5 % WHEEL) / WHEEL + turn, 2.62 * S + 13 + 70 * (1 - g) - 9 * hush + 5 * math.sin(t * 9 + i) * (1 - hush), ln, g, .5 * math.sin(i * 2.3)))
    return out


def swarm(t):
    """the small blades in the plane of the disc: (radius in horizon radii, angle, height, length, seen, roll)"""
    S, size, e, sh = grown(t)
    out = []
    for a, r, h, ln, b, ro in SWARM:
        g = out3(clamp((t - .30 - b) / .25))
        hush = smooth(prog(t, QUIET, BREAK - .02))
        rr = r * (1 + 1.2 * (1 - g)) * (.55 + .45 * size)
        out.append((rr, a - (1.9 + 1.4 * max(0, t - 1.2)) * t * (11 / r) ** 1.2, h, ln * (.55 + .45 * min(1, S / 13)), g * (1 - hush * .2), ro))
    return out


def ground_shade(B, t, lim, k, e, seed=2):
    rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
    lim = lim * (1 + .14 * (sample('cloud', th * 3, np.float32(.6 + t * .2), seed) - .5))
    n = sample('ridge', th * 3 - t * .25, rho / 150 + t * .8, 6)
    g = np.clip((lim - rho) / 44, 0, 1)
    B.cover(g * .74 * k, INK + GORE * (.30 * n)[..., None])
    B.add(heat((g * n ** 2.6 * .9 + np.exp(-((rho - lim + 14) / 6) ** 2) * n ** 1.5 * .7) * e * k, REQ))


def within(B, L):
    """the glow round the sun ends in an oval and what goes up fades into the sky: nothing may show the edge of the picture"""
    y = B.Y - SUN[1]
    oval = sstep(1.0, .55, np.hypot(B.X / 266, np.where(y < 0, -y / 146, y / 262)))
    for C, m in ((B, oval), (L, smooth(np.clip((L.Y + 266) / 60, 0, 1)))):
        C.light *= m[..., None]
        C.c *= m[..., None]
        C.a *= m
    return B, L


def eclipse(ts, px=1.25):
    """origin = the target's feet, t = 0 when the first phantom strikes: every cut feeds the black sun over the field"""
    from eclipse import sun
    sp = [Spray(60, 9 + i, (90, 460), (.14, .36), born=(b + .03, b + .07), grav=60, flat=.8, spread=(80, 26)) for i, b in enumerate(BEATS)]
    r = random.Random(4)
    dust = [(np.array([[r.uniform(-1, 1) * 232, r.uniform(-150, 30)]]), r.uniform(.10, 1.60), r.uniform(.30, .55), r.uniform(.8, 2.2)) for _ in range(230)]
    for t in ts:
        B, L = HD(*BOX9, px), HD(*BOX9, px)
        S, size, e, sh = grown(t)
        made = sum(smooth(clamp((t - b - .03) / .12)) for b in BEATS) / 6
        hush = smooth(prog(t, QUIET, BREAK - .05))
        ground_shade(B, t, 70 + 135 * made, min(1, .35 + made), (.35 + .9 * made) * (1 - .7 * hush))
        q = np.hypot((B.X - SUN[0]) / 1.25, B.Y - SUN[1])                     # day goes out round it
        B.cover(np.exp(-(q / (60 + 74 * made)) ** 2.4) * (.34 + .52 * made) * clamp(t / .15), INK * .7 + GORE * .16)
        if S > .5:
            B.add((np.exp(-(q / (30 + 7 * S)) ** 2) * .30 * e * made)[..., None] * CRIM)
            rays(B, *SUN, 150 + 5 * S, (.25 + .4 * made) * e * (1 - hush), t * .5, REQ, 5, inner=.24)
        render(B, 'vaelric-lifted-far', t, 1.0, 1.0)
        render(L, 'vaelric-lifted-near', t, 1.0, 1.0)
        if t > .10:
            render(L, 'vaelric-wheel', t, 1.0, 1.0)
            render(L, 'vaelric-swarm-far', t, 1.0, 1.0)
        c = SUN + np.array([sh, 0])
        if S > .5:
            sun(L, float(c[0]), float(c[1]), S, e, t, REQ, INK, TILT, ROLL, size)
        if t > .10:
            render(L, 'vaelric-swarm-near', t, 1.0, 1.0)
        dust_ = {False: [], True: []}
        for p, b, lf, s in dust:                                              # everything loose goes the same way
            z = (t - b) / lf
            if 0 < z < 1 and t < BREAK - .06:
                v = np.linspace(max(0, z - .20), z, 7)
                Q = swallowed(np.repeat(p, 7, 0), v ** 1.5, 1)
                g = math.sin(math.pi * z) ** .6
                dust_[Q[-1][1] > SUN[1]] += [(*Q[q], *Q[q + 1], s * (.12 + .30 * q / 5), g * (.10 + .90 * (q / 5) ** 1.6)) for q in range(6)]
        for C, side in ((B, False), (L, True)):
            sparks(C, dust_[side], REQ, 1.6)
        for i, b in enumerate(BEATS):
            z = t - b
            P = bow(i)
            d = (CUT[i][1] - CUT[i][0]) / np.hypot(*(CUT[i][1] - CUT[i][0]))
            u, k = clamp((z - .012) / .05), 1 - smooth(prog(z, .06, .17))
            if u > 0 and k > 0:                                               # the cut: a bent razor of white
                e0 = CUT[i][0] - d * 10
                blade(L, e0, e0 + (CUT[i][1] - CUT[i][0] + d * 20) * u, 15 * k + .3, 1.5 * k, t + i, REQ, 4 + i, GORE * .5, bow=-CUT[i][2] * u)
            z2 = (z - .07) / .36
            if 0 < z2 < 1:                                                    # and its light runs up into the hole
                lag = np.linspace(0, .30, len(P)) if i % 2 else np.linspace(.30, 0, len(P))
                for j, (w, en, dl) in enumerate(((7.5, .55, .0), (3.0, 1.0, .02), (1.2, 1.0, .05), (1.2, .8, -.05))):
                    Q = swallowed(P + np.array([0, (j - 1.5) * 7 * (j > 0)]), np.clip((z2 - lag - dl) / .70, 0, 1) ** 1.35, 1)
                    f = (1 - z2) ** .5
                    m = L.streaks([(*Q[v], *Q[v + 1], w * (.35 + .65 * f) * math.sin(math.pi * (v + .7) / len(P)) ** .6, en * f) for v in range(len(P) - 1)])
                    L.add(heat((L.blur(m, 2.2) if j == 0 else m) * (1.0 if j == 0 else 2.3), REQ))
            flare(L, float(LOW[0]), float(LOW[1]), 150, 1.4 * math.exp(-((z - .05) / .03) ** 2), REQ, (math.atan2(d[1], d[0]), math.pi / 2 + math.atan2(d[1], d[0])))
            sparks(L, sp[i].at(t, *LOW), REQ, 2.0)
            v = (z - .12) / .26                                               # it swells: a ring of pressed air
            if 0 < v < 1:
                w = np.abs(np.hypot(L.X - SUN[0], L.Y - SUN[1]) - (2.6 * S + 120 * out3(v)))
                L.add(heat(np.exp(-(w / (5 * (1 - v) + 1)) ** 2) * (1 - v) ** 1.5 * .8 * (.4 + sample('ridge', np.arctan2(L.Y - SUN[1], L.X) / TAU * 3, np.float32(v), 3)), REQ))
        yield within(B, L)


# ------------------------------------------------------------------ one stroke, and the burial
SEAM = np.array([30., -270.]), np.array([-14., 26.])                         # from the sky through the sun into the ground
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
        render(B, 'vaelric-graves-far', t, 1.0, 1.0) if out >= 1 else sink(B, 'vaelric-graves-far', t)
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
        render(L, 'vaelric-graves-near', t, 1.0, 1.0) if out >= 1 else sink(L, 'vaelric-graves-near', t)
        for x, y, ln, lean, w, turn, bur in GRAVES:                           # each strikes a spark
            z = (t - w) / .16
            if 0 < z < 1:
                C = L if y < 0 else B
                gx, gy = x, -y * FLAT
                g = np.exp(-(((C.X - gx) / (5 + 26 * z)) ** 2 + ((C.Y - gy) / (2 + 9 * z)) ** 2))
                C.add(heat(g * (1 - z) ** 2 * 1.8, REQ))
                blade(C, (gx - lean[0] * 170, gy - 170), (gx, gy + 2), 3.4 * (1 - z), .9 * (1 - z), t + x, REQ, 7)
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
