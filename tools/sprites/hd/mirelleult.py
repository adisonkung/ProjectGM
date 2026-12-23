"""Mirelle Ultimate Winterglass Field — one snowflake of glass, twice as tall as a man, grows out of the ice and turns behind the
field like a rose window; the ground is a frozen mirror with the same flower cut into it, and a crown of ice stands round it. When the
field ends the flake cracks and comes down in pieces."""
import math
import random

import cv2
import numpy as np

import kit
from blend import lay as render
from kit import TAU, Spray, clamp, flare, heat, out3, prog, rays, sample, shock, smooth, sparks, sstep
from mirelle2 import COLD, FROST, ICE

F = 1 / 30
FLAT = .34
LOOP = 2.4                                                                    # s; the flake turns by one arm in it
RISE = .8
END = (6 - RISE) / LOOP % 1                                                    # place in the loop when the six seconds are over
TURN = TAU / 6 * END                                                          # how the flake stands then
LET = .10                                                                     # after its end: when the flake lets go
BOX, HAND = (350, 320, 175, 250), (96, 96, 48, 48)
MID, RAD = -112, 88                                                          # the flake: height of its middle, reach of an arm
RIM = 126                                                                    # the crown on the ground


class HD(kit.HD):
    burn = (.09, .12, .14)


def engraving(S, reach):
    """the flower cut into the mirror, S x S px; reach = half the picture in radii of the mirror / .5"""
    y, x = (np.mgrid[0:S, 0:S].astype(np.float32) + .5) / S - .5
    x, y = x / .47 * RIM, y / .47 * RIM
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    k = math.pi / 3
    a = np.mod(th + k / 2, k) - k / 2                                         # one arm of the flower, six times
    px, py = rho * np.cos(a), np.abs(rho * np.sin(a))
    ln = lambda d, w: np.exp(-(d / w) ** 2)
    g = ln(py, 1.2) * (px < RIM * .84)
    for f, q in ((.34, .22), (.52, .28), (.70, .16)):
        s = py / math.sin(math.pi / 3)
        g = np.maximum(g, ln((px - RIM * f - s * math.cos(math.pi / 3)) * .87, 1.1) * (s < RIM * q))
    g = np.maximum(g, ln(px - RIM * .26, 1.1) * (py < RIM * .15))
    return np.maximum(g, ln(rho - RIM * .90 * reach / .94, 1.3) + ln(rho - RIM * .95 * reach / .94, .8) * .6).astype(np.float32)


_r = random.Random(11)
CROWN = []
for _i in range(34):
    _a = TAU * _i / 34 + _r.uniform(-.06, .06)
    _s = math.sin(_a)
    CROWN.append((_a, _r.uniform(.94, 1.05), (_r.uniform(26, 58) if _s < -.15 else _r.uniform(9, 22)) * (1.25 if _i % 5 == 0 else 1), _r.uniform(3.6, 7.0), _r.uniform(-.22, .22), _i))


_r = random.Random(5)
SNOW = [(_r.uniform(-150, 150), _r.uniform(0, 1), _r.randint(1, 2), _r.uniform(-14, 14), _r.uniform(.7, 1.9), _r.uniform(0, TAU), _r.random() < .45) for _ in range(120)]


def snowfall(B, L, u, e):
    """u = place in the loop: every flake falls a whole number of times"""
    for x, ph, n, sw, s, q, near in SNOW:
        z = (u * n + ph) % 1
        y = -232 + 250 * z
        X = x + sw * math.sin(TAU * u + q) + 10 * math.sin(TAU * z + q)
        A = L if near else B
        A.add(heat(np.exp(-(((A.X - X) ** 2 + (A.Y - y) ** 2) / s ** 2)) * 1.1 * math.sin(math.pi * z) ** .6 * e, COLD))


def mist(L, r, u, e, front):
    """cold air creeping over the rim, periodic in u"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    n = sample('cloud', th * 2 + u, rho / 180 - .2, 3) * .6 + sample('fine', th * 3 - u, rho / 120, 5) * .4
    m = np.exp(-((rho - r) / 26) ** 2) * sstep(.45, .8, n) * ((Y > 0) == front)
    L.cover(m * .34 * e, FROST * .75)


def state(job, t):
    """for b_frost.py: how everything stands at time t"""
    q = dict(grow=lambda i, a: 1, gone=0.0, crack=0.0, burst=0.0, floor=1.0, grown=1.2, e=1.0, u=t / LOOP)
    if job == 'rise':
        q.update(grow=lambda i, a: 1 - (1 - clamp((t - .05 - .10 * ((i * 7) % 11) / 11) / .20)) ** 3, floor=out3(clamp(t / .22)), grown=1.15 * smooth(clamp((t - .12) / .40)), u=(t - RISE) / LOOP,
                 e=1 + .9 * math.exp(-(t / .07) ** 2) + 1.1 * math.exp(-((t - .52) / .07) ** 2))
    elif job == 'shatter':
        b = math.exp(-((t - LET) / .05) ** 2)
        q.update(gone=smooth(prog(t, .18, .78)), crack=clamp(t / .09), burst=b, e=1 + b, u=END)
    q['rot'] = TAU / 6 * q['u']
    return q


def field(job, t, B, L, alpha=1.0, burst=0.0):
    q = state(job, t)
    u, e = q['u'] % 1, q['e']
    k = min(1, q['grown'])
    rays(B, 0, MID, 170, .26 * e * alpha * k, 0, COLD, 4, inner=.34)
    B.add((np.exp(-((B.X / 120) ** 2 + ((B.Y + 70) / 84) ** 2)) * .16 * e * alpha)[..., None] * ICE)
    render(B, f'mirelle-{job}-far', t, alpha)
    if job != 'shatter':
        flare(B, 0, MID + 3 * math.sin(TAU * u), 96, .45 * e * alpha * k, COLD, (0, math.pi / 2))
    mist(B, RIM, u, alpha, False)
    render(L, f'mirelle-{job}-near', t, alpha)
    mist(L, RIM, u, alpha, True)


def rise(ts, px=1.5):
    """origin = the middle of the field on the ground, t = 0 as it opens"""
    sp = Spray(150, 5, (80, 380), (.22, .6), a=(-math.pi, .05), born=(0, .12), grav=260, flat=.9, spread=(60, 14))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        hit = math.exp(-(t / .07) ** 2)
        full = math.exp(-((t - .52) / .07) ** 2)
        u = (t - RISE) / LOOP
        field('rise', t, B, L)
        rays(B, 0, MID, 220, .9 * full, t, COLD, 6, inner=.25)
        flare(L, 0, MID, 170, 1.3 * full, COLD, (0, math.pi / 2))
        L.add(heat(np.exp(-((L.X / 70) ** 2 + (L.Y / 16) ** 2)) * 2.2 * hit, COLD))
        z = clamp(t / .5)
        shock(L, 0, 0, 24 + 124 * out3(z), 18 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, COLD, FLAT, 3)
        sparks(L, sp.at(t, 0, 0), COLD, 1.9)
        snowfall(B, L, u % 1, clamp((t - .2) / .5))
        yield B, L


def hold(ts, px=1.5):
    """as long as the field lies there. Loops"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        u = t / LOOP
        field('hold', t, B, L)
        snowfall(B, L, u, 1)
        yield B, L


def shards(seed=3):
    """the flake in pieces: a hexagonal lattice pulled about -> (centre, polygon) in units of its reach"""
    r = random.Random(seed)
    pts = [(x + (y % 2) * .5 + r.uniform(-.28, .28), y * .87 + r.uniform(-.28, .28)) for x in range(-5, 6) for y in range(-6, 7)]
    pts = np.array(pts) * .235
    sub = cv2.Subdiv2D((-400, -400, 1200, 1200))
    for p in pts:
        sub.insert((float(p[0] * 200 + 200), float(p[1] * 200 + 200)))
    f, c = sub.getVoronoiFacetList([])
    out = []
    for poly, m in zip(f, c):
        m = (np.array(m) - 200) / 200
        if np.hypot(*m) < 1.04:
            out.append((m, (poly - 200) / 200))
    return out


_r = random.Random(8)
BITS = [(m, p, (m[0] * 70 + _r.uniform(-34, 34), m[1] * 50 - _r.uniform(20, 110)), _r.uniform(-5, 5), _r.uniform(0, .06), _r.uniform(-95, 95), [_r.gauss(0, 1) for _ in range(3)]) for m, p in shards()]


def fall(bit, t):
    """for b_frost.py: how far a piece has come since the flake let go: (right, down, toward us, size, turn, axis)"""
    _, _, v, w, b, d, ax = bit
    q = max(0, t - LET - b)
    return v[0] * q * 1.5, v[1] * q + 420 * q * q, d * q, 1 - smooth(prog(q, .34, .62)), w * q, ax


def shatter(ts, px=1.5):
    """origin = the middle of the field, t = 0 as it ends"""
    sp = Spray(190, 6, (60, 420), (.25, .7), born=(.08, .14), grav=330, flat=1, spread=(50, 50))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        burst = math.exp(-((t - LET) / .05) ** 2)
        B.add((np.exp(-((B.X / 120) ** 2 + ((B.Y + 80) / 90) ** 2)) * .42 * burst)[..., None] * ICE)
        rays(B, 0, MID, 230, 1.2 * burst, t, COLD, 5, inner=.15)
        field('shatter', t, B, L, 1 - smooth(prog(t, .45, .82)))
        flare(L, 0, MID, 190, 1.7 * burst, COLD, (0, math.pi / 2))
        z = clamp((t - .08) / .5)
        if z > 0:
            shock(L, 0, 0, 30 + 130 * out3(z), 16 * (1 - z) + 2, 1.4 * (1 - z) ** 1.4, t, COLD, FLAT, 4)
        sparks(L, sp.at(t, 0, MID), COLD, 2.0)
        yield B, L


def gather(ts, px=1.5):
    """origin = her feet, t = 0 at CHARGE_START: snow winds up her arm and becomes a small flake over her hand; it goes at 1.04"""
    GO = 1.04
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(40, 86), r.uniform(0, .85), r.uniform(.25, .45), r.uniform(.8, 1.9), r.uniform(-20, 60)) for _ in range(110)]
    for t in ts:
        L = HD(210, 260, 96, 204, px)
        k = smooth(clamp((t - .10) / .70))
        go = math.exp(-((t - GO) / .05) ** 2)
        out = 1 - smooth(prog(t, GO, GO + .22))
        x, y = 12, -112 - 6 * k - 60 * smooth(prog(t, GO - .02, GO + .2))
        rho = np.hypot(L.X, L.Y / FLAT)
        th = np.arctan2(L.Y / FLAT, L.X) / TAU
        R = 52 * out3(clamp(t / .5))
        n = sample('ridge', th * 3 + t * .2, rho / 120, 5)
        L.add(heat((np.exp(-((rho - R) / 1.8) ** 2) * (.4 + n) + (rho < R) * n ** 3 * .9) * out * .9, COLD))
        for i in range(2):                                                    # a stair of snow
            v = np.linspace(0, 1, 40)
            top = clamp(t / .55)
            a = v * TAU * 1.6 + i * math.pi - t * 7
            pts = [(math.cos(q) * (40 - 24 * w), -4 - 104 * w * top + math.sin(q) * 9, w, math.sin(q)) for q, w in zip(a, v)]
            it = [(p[0], p[1], q[0], q[1], 1.7 * (1 - p[2] * .5), (.25 + .55 * (p[3] > 0)) * out * math.sin(math.pi * min(1, p[2] + .05))) for p, q in zip(pts, pts[1:])]
            m = L.streaks(it)
            L.add(heat(m * 1.3 + L.blur(m, 2) * .9, COLD))
        rays(L, x, y, 70 + 40 * k, (.40 * k + 1.0 * go) * out, t * .6, COLD, 4, inner=.24)
        sc = .35 + .65 * k
        render(L, 'mirelle-small', t, out * min(1, k * 8), .62 + 1.2 * go, dx=x, dy=y, scale=sc, mask=sstep(1.1 * k + .04, 1.1 * k - .02, np.hypot(L.X - x, L.Y - y) / (38 * sc)))
        flare(L, x, y, 90, (.35 * k + 1.5 * go) * out, COLD, (0, math.pi / 2))
        for a, R2, b, lf, s, dy in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                rr = R2 * (1 - z) ** 1.2
                L.add(heat(np.exp(-(((L.X - x - math.cos(a - z * 2.4) * rr) ** 2 + (L.Y - y - dy * (1 - z) - math.sin(a - z * 2.4) * rr * .8) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z) ** .6, COLD))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mirelle-ult-gather': dict(fn=gather, ts=S(0, 38 * F), ms=1000 / 30),
    'mirelle-ult-rise': dict(fn=rise, ts=S(0, RISE), ms=1000 / 30, split=True),
    'mirelle-ult-hold': dict(fn=hold, ts=[LOOP * i / 40 for i in range(40)], ms=60, split=True),
    'mirelle-ult-shatter': dict(fn=shatter, ts=S(0, 26 * F), ms=1000 / 30, split=True),
}
