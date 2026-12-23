"""Bai Long Ultimate Nine Dragon Sequence — the white dragon he already rides with, now with a body: pearl scales, a gold belly, antlers, claws
and a mane. It keeps its way (out of the ground, three times round him, a breath, up over the sky, down on the spear), and where it goes
into the ground eight dragons of water stand up round the place: nine. (draft)"""
import math
import random

import numpy as np

import kit
from busts import bust, serpent
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep, tube)
from sketch import part

INK, NAVY, BLUE, SKY, PEARL = hexc('04101f'), hexc('0b3f86'), hexc('1f9dff'), hexc('9fe4ff'), hexc('f6fdff')
GOLD = hexc('ffdc8c')
RIVER = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.2 + SKY * .4), (1.4, SKY * 2.4), (2.6, PEARL * 5), (4, PEARL * 9)]
MANE = (NAVY * .55, BLUE * .50 + SKY * .10, SKY * .9, [(0, BLUE * 0), (.5, BLUE * 1.0), (1, SKY * 1.6)])
SKIN = (NAVY * .5 + SKY * .16, PEARL * 1.18, SKY, GOLD * 1.35, hexc('b01030'))
WET = (NAVY * .7, BLUE * .75 + SKY * .30, SKY, SKY * 1.3, NAVY)
STREAM = (NAVY * .75, BLUE * 1.0 + SKY * .55, BLUE * .30 + SKY * .18, SKY * .25)
BODY = (NAVY * .45 + BLUE * .10 + SKY * .10, PEARL * 1.75, SKY * .30 + GOLD * .28, GOLD * .50)
HIT = [1.13, 1.37, 1.81, 2.03, 2.855]                                         # twirl, twirl, breath, breath, the spear in the ground
SLAM = np.array([88.0, -2.0])
LEN, NECK, TAIL = 384.0, 16.4, 1.2
SC = .268
FLAT = .34
BOX = (560, 440, 230, 356)


class HD(kit.HD):
    burn = (.10, .12, .14)


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def nose(t):
    """its way through the air, from his feet, and which side of him it is on (the path of the effect the user approved, bailong_ult_vfx_hybrid.py)"""
    ss = lambda a, b: smooth(clamp((t - a) / (b - a)))
    if t < 1.77:
        u = clamp((t - .97) / .80)
        g = ss(.97, 1.685)
        if t < .97:
            v = clamp((t - .08) / .89)
            turns = 1.25 * v * v * (1.62 - .62 * v)
        else:
            turns = 1.25 + 1.75 * (1 - (1 - u) ** 1.4) - .87 * u * (1 - u) ** 3
        a = -math.pi / 2 + TAU * turns
        r = 100 - 21 * g
        return r * math.cos(a) - 40 * g, -41 - 96 * g + math.sin(a) * (28 + 5 * g), math.sin(a)
    if t < 2.10:
        k = ss(1.77, 1.86) - .55 * ss(1.95, 2.25)
        return -40 + 22 * k, -170 + 12 * k, -1.0
    if t < 2.71:
        knots = [2.10, 2.22, 2.33, 2.43, 2.53, 2.63, 2.71]
        pts = np.array([(-20, -168, -1), (-22, -160, -1), (74, -80, .85), (34, -37, 1), (-58, -45, -.85), (-115, -132, -1), (-80, -234, -.85), (16, -279, 1), (122, -262, 1)], float)
        n = int(np.searchsorted(knots, t, side='right') - 1)
        q = _cr(*pts[n:n + 4], (t - knots[n]) / (knots[n + 1] - knots[n]))
        return float(q[0]), float(q[1]), float(np.clip(q[2], -1, 1))
    if t < HIT[-1]:
        u = (t - 2.71) / (HIT[-1] - 2.71)
        return 16 + 72 * (1 - (1 - u) ** 2.25), -279 + 277 * (.10 * u + .90 * u ** 2.1), 1.0
    q = SLAM + np.array([20, 1170]) * (t - HIT[-1])
    return float(q[0]), float(q[1]), 1.0


_T = np.arange(.06, 3.45, .0025)
_P = np.array([nose(t) for t in _T])
_K = np.exp(-.5 * (np.arange(-12, 13) / 4.5) ** 2)
_P = np.stack([np.convolve(np.r_[np.full(12, _P[0, j]), _P[:, j], np.full(12, _P[-1, j])], _K / _K.sum(), 'valid') for j in range(3)], 1)
_S = np.r_[0, np.cumsum(np.hypot(*np.diff(_P[:, :2], axis=0).T))]


def spine(t, step=5.0):
    """points from the neck back to the tail, 5 px apart: (x, y, side), and how far along the body 0..1"""
    s1 = float(np.interp(t, _T, _S)) - 40                                     # the head is 40 px long before the neck
    d = np.arange(0, LEN + .1, step)
    d = d[s1 - d > 0]
    if len(d) < 6:
        return None
    return np.stack([np.interp(s1 - d, _S, _P[:, j]) for j in range(3)], 1), d / LEN


def heading(t):
    s1 = float(np.interp(t, _T, _S))
    a, b = (np.array([np.interp(s1 - q, _S, _P[:, j]) for j in range(2)]) for q in (0, 34))
    return a - b


def width(u):
    return TAIL + (NECK - TAIL) * np.clip(1 - u, 0, 1) ** .62 * np.clip(.80 + u * 3.2, 0, 1)


def puff(L, x, y, r, e, seed, t):
    """a scrap of cloud"""
    with part(L, [(x, y)], r * 1.5) as q:
        if q:
            X, Y = (q.X - x) / r, (q.Y - y) / (r * .62)
            n = sample('cloud', q.X / 90 + seed * .3, q.Y / 60 + seed * .7 - t * .1, 3)
            m = sstep(1.25, .35, np.hypot(X, Y) + (n - .5) * 1.5)
            lit = np.clip(.5 - Y * .5 + (n - .5), 0, 1)
            q.cover(m * e, NAVY * .5 + SKY * (.16 + .55 * lit)[..., None] + PEARL * (.22 * lit ** 2)[..., None])


def leg(L, p, u, n, k, t, side, glow, cut):
    """a short leg with claws, laid back against the stream"""
    i = int(k * (n - 1))
    if i + 4 >= n:
        return
    c = p[i, :2]
    d = p[i + 4, :2] - p[i, :2]
    d = d / (np.hypot(*d) + 1e-6)
    m = np.array([-d[1], d[0]]) * side
    w = float(width(np.float32(u[i])))
    sw = math.sin(t * 16 + k * 9) * .18
    a = c + m * w * .6
    b = a + (m * (.95 + sw) + d * .55) * w * 1.35
    e = b + (d * (1.0 - sw) - m * .10) * w * 1.35
    if not cut(np.float32(e[0]), np.float32(e[1])):
        return
    q = kit.curve([a, b, e], 14)
    with part(L, q, 16) as C:
        if not C:
            return
        tube(C, q, np.linspace(w * .50, w * .26, 14), PEARL * .80, SKY * .5, (float(c[0]), float(c[1]) - 50), SKY * .55 + NAVY * .2, 3, .35, .5)
        for j in (-1, 0, 1):
            f = e + (d * math.cos(j * .6) + m * math.sin(j * .6)) * w * .72
            z = kit.curve([e, (e + f) / 2 + m * j * 1.2, f], 8)
            tube(C, z, np.linspace(1.9, .3, 8), GOLD, GOLD * .5, (float(c[0]), float(c[1]) - 50), GOLD * .7, 4, 0, .8)


def dragon(B, L, t, glow=1.0, jaw=.25, gone=0.0):
    """tail first, so it lies over itself where it should; what is behind him goes to B"""
    got = spine(t)
    if got is None:
        return
    p, u = got
    n = len(p)
    under = t > HIT[-1] - .05
    cut = (lambda X, Y: np.clip((3 - Y) * .8, 0, 1)) if under or t < .5 else (lambda X, Y: np.ones_like(X))
    fl = heading(t)[0] < 0
    back = 1 if not fl else -1
    ch = 15
    last = float(u[-1])
    ends = (lambda k: sstep(last, last - .20, k)) if last < .985 else None   # still coming out of the water: the rest of it is not there yet
    for j in range(n - 2, -1, -ch):                                           # stretches of 75 px
        i0, i1 = max(0, j - ch), min(n - 1, j + 1)
        q = p[i0:i1 + 1]
        if len(q) < 4 or q[:, 1].min() > 6:
            continue
        C = L if q[:, 2].mean() > 0 else B
        for k in (.20, .56):
            if i0 <= int(k * 76) < i1 and int(k * 76) < n - 5:
                leg(C, p, u, n, int(k * 76) / (n - 1), t, -back, glow, cut)
        with part(C, q[:, :2], 34) as D:
            if D:
                serpent(D, q[:, :2], width(u[i0:i1 + 1]), t, BODY, RIVER, glow * .85, gone, 1, u[i0], u[i1], 6.0, .9, -back, ends, False, cut)
    C = L if p[0, 2] > 0 else B
    v = heading(t)
    a = math.atan2(v[1], v[0])
    if ends is not None and p[-1, 1] < 6:                                     # water runs off where it comes out
        q = p[-14:, :2]
        with part(L if p[-1, 2] > 0 else B, q, 34) as W:
            if W:
                for i in range(4):
                    k = np.linspace(0, 1, len(q))
                    silk(W, q + np.outer(np.sin(k * 7 + i * 1.7 - t * 14) * 9, [0, 1]) + [0, (i - 1.5) * 6], 5.5 * np.sin(np.pi * np.clip(k * .9 + .08, 0, 1)) ** .7, t, MANE, i + 3, .12, 1.3, 1.0)
    if n > 74:                                                                # the plume of the tail
        e, d = p[-1, :2], p[-1, :2] - p[-4, :2]
        d = d / (np.hypot(*d) + 1e-6)
        m = np.array([-d[1], d[0]])
        D = L if p[-1, 2] > 0 else B
        if e[1] < 4:
            for i in range(5):
                k = np.linspace(0, 1, 18)
                f = (i - 2) * .30
                q = e - d * 6 + np.outer(k, d * math.cos(f) + m * math.sin(f)) * (46 - 5 * abs(i - 2)) + np.outer(np.sin(k * 5 - t * 18 + i) * 6 * k, m)
                with part(D, q, 12) as W:
                    if W:
                        silk(W, q, 5.4 * np.sin(np.pi * np.clip(k * .88 + .10, 0, 1)) ** .8, t, MANE, i + 3, .05 + .9 * gone, 1.2, .8)
    hx, hy = p[0, 0] + math.cos(a) * 12, p[0, 1] + math.sin(a) * 12
    if hy > 14:
        return
    c, s = math.cos(a), math.sin(a)
    up = np.array([s, -c]) * (1 if not fl else -1)                            # where the crown of its head looks
    fwd = np.array([c, s])
    for i in range(9):                                                        # mane
        k = np.linspace(0, 1, 26)
        f = (i - 4) * .27
        r = 50 + 8 * (i % 3)
        q = np.array([hx, hy]) - fwd * 4 + up * (4 - i * 1.2) + np.outer(k * r, -fwd * math.cos(f)) + np.outer(k * r * .75, up * math.sin(-f) * 1.0) + np.outer(np.sin(k * 6 - t * 20 + i) * 6 * k, up)
        with part(C, q, 14) as W:
            if W:
                silk(W, q, 6.6 * np.sin(np.pi * np.clip(k * .86 + .12, 0, 1)) ** .8 * np.clip((6 - q[:, 1]) * .3, 0, 1), t, MANE, i + 5, .06 + .9 * gone, 1.1 + .3 * glow, .8)
    ang = math.atan2(v[1], abs(v[0])) * (1 if not fl else -1)
    bust(C, 'dragon', jaw, hx, hy, SC, ang, SKIN, RIVER, (hx + fwd[0] * 40, hy + 30), glow, 1, fl, None if not under else cut)
    for s_ in (-1, 1):                                                        # whiskers
        k = np.linspace(0, 1, 26)
        q = np.array([hx, hy]) + fwd * 30 + np.outer(-k * 66, fwd) + np.outer(s_ * (3 + 20 * np.sin(k * 2.4)) + np.sin(k * 7 - t * 22) * 4 * k, up)
        with part(C, q, 6) as W:
            if W:
                silk(W, q, 1.9 * (1 - k) ** .6 * np.clip((6 - q[:, 1]) * .3, 0, 1), t, (GOLD * .3, GOLD * .7, PEARL * .5, MANE[3]), 9, .9 * gone, 1.2, .6)


_r = random.Random(4)
CLOUD = [(_r.uniform(.05, .98), _r.uniform(-26, 26), _r.uniform(-14, 18), _r.uniform(9, 24), i) for i in range(26)]


def clouds(B, L, t, e):
    got = spine(t)
    if got is None:
        return
    p, u = got
    for k, dx, dy, r, i in CLOUD:
        j = int(k * 76)
        if j < len(p) - 1 and p[j, 1] < -4:
            C = L if p[j, 2] > .1 else B
            puff(C, p[j, 0] + dx, p[j, 1] + dy, r, .62 * e * min(1, (len(p) - j) / 8), i, t)


def pool(L, t, r, e, alpha):
    """the ground he stands on: a whirl of deep water"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    lim = r * (1 + .10 * (sample('cloud', th * 3, np.float32(t * .2), 5) - .5))
    m = np.clip((lim - rho) / 9, 0, 1) * alpha
    n = sample('ridge', th * 3 + 1.1 * np.log(rho / 40 + .3) - t * 1.3, rho / 210, 5)
    L.cover(m * .80, INK * .8 + NAVY * (.35 + .9 * n)[..., None])
    L.add(heat((m * n ** 2.2 * 1.15 + np.exp(-((rho - lim + 4) / 3.5) ** 2) * alpha * (.25 + .8 * n)) * e, RIVER))


def charge(ts, px=1.25):
    """origin = his feet, the clock of the clip"""
    sp = Spray(90, 4, (60, 300), (.25, .55), a=(-math.pi, 0), born=(.06, .16), grav=300, flat=1.1, spread=(60, 8))
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(20, 82), r.uniform(.05, .95), r.uniform(.3, .6), r.uniform(80, 210), r.uniform(.8, 1.9)) for _ in range(110)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        k = out3(clamp(t / .30))
        out = 1 - smooth(prog(t, 1.45, 1.80))
        pool(B, t, 86 * k * (1 + .15 * smooth(prog(t, .9, 1.2))), 1, out)
        z = clamp((t - .05) / .4)
        shock(B, 0, 0, 14 + 96 * out3(z), 15 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, RIVER, FLAT, 3)
        for a, R, b, lf, v, s in mot:                                         # drops lifted off the ground
            q = (t - b) / lf
            if 0 < q < 1:
                C = L if math.sin(a) > 0 else B
                X, Y = math.cos(a + q) * R, math.sin(a + q) * R * FLAT - v * q
                C.add(heat(np.exp(-(((C.X - X) / s) ** 2 + ((C.Y - Y) / (s * 2.4)) ** 2)) * 1.6 * math.sin(math.pi * q) ** .7 * out, RIVER))
        e = 1 + .8 * math.exp(-((t - .81) / .08) ** 2) + sum(1.1 * math.exp(-((t - h) / .05) ** 2) for h in HIT[:2])
        clouds(B, L, t, 1)
        dragon(B, L, t, .8 * e, .30 + .5 * math.exp(-((t - .81) / .10) ** 2))
        for i, h in enumerate(HIT[:2]):                                       # the spear goes round: two rings of river light
            z = clamp((t - h + .06) / .30)
            if 0 < z < 1:
                for C, s in ((B, -1), (L, 1)):
                    rho, th = np.hypot(C.X, (C.Y + 40) / .36), np.arctan2((C.Y + 40) / .36, C.X)
                    n = sample('ridge', th / TAU * 2 - t * 2, rho / 160, 5 + i)
                    q = (74 + 46 * out3(z) - rho) / (20 * (1 - z) + 3)
                    w = np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.5), np.exp(np.minimum(q, 0) * 12)) * (.3 + 1.5 * n ** 1.4) * ((C.Y + 40) * s > 0)
                    C.cover(np.clip(w, 0, 1) * (1 - z) * .5, NAVY)
                    C.add(heat(w * 1.9 * (1 - z) ** 1.3, RIVER))
                flare(L, 78, -36, 130, 1.5 * math.exp(-((t - h) / .035) ** 2), RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0), RIVER, 1.7)
        yield B, L


def breath(ts, px=1.25):
    """it breathes on whoever stands before him: hits at 1.81 and 2.03"""
    sp = Spray(150, 7, (80, 380), (.18, .45), a=(-2.8, .4), born=(1.80, 2.08), grav=260, flat=1, spread=(16, 10))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        on = smooth(clamp((t - 1.755) / .05)) * (1 - smooth(prog(t, 2.06, 2.16)))
        clouds(B, L, t, 1)
        dragon(B, L, t, .95 + .5 * on, .3 + .7 * on)
        x, y, _ = nose(t)
        v = heading(t)
        m = np.array([x, y + 7]) - v / (np.hypot(*v) + 1e-6) * 4
        to = np.array([104., -14.])
        if on > .02:
            d = to - m
            ln = float(np.hypot(*d))
            d /= ln
            reach = clamp((t - 1.755) / .055) * 1.04
            for C, g, wd in ((B, .8, 1.25), (L, 1.0, 1.0)):
                u = ((C.X - m[0]) * d[0] + (C.Y - m[1]) * d[1]) / ln
                w = (4 + 30 * np.clip(u, 0, 1.1) ** .8) * wd
                q = (-(C.X - m[0]) * d[1] + (C.Y - m[1]) * d[0]) / w + .35 * (sample('cloud', u * .9 - t * 3.2, np.float32(.4) + 0 * u, 3) - .5)
                n = sample('ridge', u * 1.1 - t * 3.4, q * .32 + .3, 6)
                f = sample('fine', u * 1.6 - t * 4.2, q * .5, 4)
                a = np.exp(-(np.abs(q) * 1.05) ** 3) * (u > 0) * sstep(reach + .02, reach - .08, u) * on
                C.cover(a * .75 * g, NAVY * .8 + BLUE * .25)
                C.add(heat(a * (.25 + 1.6 * n ** 1.5 + .7 * f ** 2 + np.exp(-(q / .22) ** 2) * 1.7 * np.clip(1.2 - u, 0, 1)) * g * 1.15, RIVER))
            p = np.exp(-(((L.X - m[0]) / 11) ** 2 + ((L.Y - m[1]) / 11) ** 2))
            L.add(heat(p * 2.4 * on, RIVER))
        for i, h in enumerate(HIT[2:4]):
            z = clamp((t - h) / .30)
            if t > h and z < 1:
                shock(L, to[0], 0, 14 + 74 * out3(z), 15 * (1 - z) + 2, 1.9 * (1 - z) ** 1.4, t, RIVER, FLAT, 5 + i)
                rays(L, to[0], to[1], 96, 1.3 * (1 - z) ** 2.2, t, RIVER, 4 + i, .9, inner=.12)
            flare(L, to[0], to[1], 150, 1.8 * math.exp(-((t - h) / .035) ** 2), RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t, *to), RIVER, 1.9)
        yield B, L


def climb(ts, px=1.25):
    """round him once more, up over the sky and down"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        fall = smooth(prog(t, 2.71, 2.85))
        clouds(B, L, t, 1 - .5 * fall)
        dragon(B, L, t, .9 + .9 * fall, .25 + .6 * fall)
        if fall > 0:                                                          # the air splits before it
            x, y, _ = nose(t)
            v = heading(t)
            v = v / (np.hypot(*v) + 1e-6)
            for s in (-1, 1):
                k = np.linspace(0, 1, 24)
                q = np.array([x, y]) + v * 9 + np.outer(-k * 150, v) + np.outer(s * (4 + 40 * k ** .7), [-v[1], v[0]])
                it = [(*q[i], *q[i + 1], 2.4 * (1 - k[i]), .8 * (1 - k[i])) for i in range(23)]
                sparks(L, it, RIVER, 1.5 * fall)
        yield B, L


_r = random.Random(12)
EIGHT = []
for _i in range(8):
    _a = TAU * (_i + .5) / 8 + _r.uniform(-.12, .12)
    EIGHT.append((_a, _r.uniform(78, 104), (_r.uniform(108, 146) if math.sin(_a) < 0 else _r.uniform(66, 88)), _r.uniform(0, TAU), .012 * ((_i * 3) % 8)))


def rise8(B, L, t):
    """eight dragons of water stand up out of the wave"""
    for a, R, h, ph, b in sorted(EIGHT, key=lambda q: math.sin(q[0])):
        q = t - HIT[-1] - .05 - b
        if q <= 0:
            continue
        up = out3(clamp(q / .24))
        gone = smooth(prog(q, .46, .84))
        if gone >= 1:
            continue
        C = L if math.sin(a) > 0 else B
        x0, y0 = SLAM[0] + math.cos(a) * R, math.sin(a) * R * FLAT
        out = 1 if math.cos(a) > 0 else -1
        k = np.linspace(0, 1, 40)
        hh = h * up * (1 + .04 * math.sin(q * 9 + ph))
        x = x0 + out * (16 * np.sin(k * 3.6 + ph * .1) * k + 30 * k ** 3) + 5 * np.sin(k * 7 - q * 9 + ph) * k
        y = y0 - hh * np.sin(k * math.pi * .60) / math.sin(math.pi * .60) * (1 - .06 * k)
        p = np.stack([x, y], 1)
        q_ = p[::-1]
        w = np.interp(k, [0, .25, .8, 1], [8.4, 9.0, 11.5, 17]) * (.5 + .5 * up)
        with part(C, p, 30) as D:
            if D:
                serpent(D, q_, w, t, STREAM, RIVER, 1.0, .95 * gone, int(ph * 3), row=5.2, fin=1.0, side=-out, ends=lambda u: sstep(1.0, .90, u), caps=False)
        for i in range(5):                                                    # its mane
            z = np.linspace(0, 1, 14)
            f = (i - 2) * .34
            d = p[-1] - p[-5]
            d = d / (np.hypot(*d) + 1e-6)
            m = np.array([d[1], -d[0]]) * out
            o = p[-1] + np.outer(-z * 24 * up, d * math.cos(f)) + np.outer(z * 24 * up * math.sin(f + .5), m)
            with part(C, o, 8) as D:
                if D:
                    silk(D, o, 3.6 * np.sin(np.pi * np.clip(z * .86 + .12, 0, 1)) ** .8 * (1 - gone), t, MANE, i, .1 + .8 * gone, 1.2, .9)
        v = p[-1] - p[-5]
        fl = v[0] < 0
        ang = math.atan2(v[1], abs(v[0])) * (1 if not fl else -1)
        e = p[-1] + v / (np.hypot(*v) + 1e-6) * 5
        bust(C, 'dragon', .45 + .5 * math.sin(q * 6 + ph) ** 2, e[0], e[1], .165 * (.4 + .6 * up), ang, WET, RIVER, (e[0], e[1] + 40), 1.1, 1 - gone, fl)
        for i in range(12):                                                   # foam at its foot
            z = (q * 2.2 + i / 12) % 1
            C.add(heat(np.exp(-(((C.X - x0 - (i - 5.5) * 4.2 * (1 + z)) / 3) ** 2 + ((C.Y - y0 + 16 * math.sin(math.pi * z)) / 3) ** 2)) * 1.3 * (1 - z) * (1 - gone), RIVER))


def slam(ts, px=1.25):
    """the spear is in the ground at 2.855 and the dragon goes in after it"""
    H0 = HIT[-1]
    sp = Spray(230, 5, (140, 640), (.25, .75), a=(-math.pi, 0), born=(H0, H0 + .10), grav=640, flat=1.2, spread=(24, 6))
    db = Debris(30, 6, (150, 460), (2, 6.5), a=(-math.pi * .95, -math.pi * .05), born=(H0, H0 + .05), spread=70)
    r = random.Random(7)
    rain = [(r.uniform(-150, 190), r.uniform(.12, .7), r.uniform(.25, .45), r.uniform(150, 260), r.uniform(.8, 1.6)) for _ in range(130)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        q = t - H0
        out = 1 - smooth(prog(q, .62, 1.0))
        hit = math.exp(-(q / .06) ** 2)
        sx = float(SLAM[0])
        for C, front in ((B, False), (L, True)):                              # the wave runs out over the ground
            X, Y = C.X - sx, C.Y / FLAT
            rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
            R = 30 + 126 * out3(clamp(q / .30))
            if not front:
                lim = R * (1 + .10 * (sample('cloud', th * 3, np.float32(t * .3), 5) - .5))
                m = np.clip((lim - rho) / 8, 0, 1) * out
                n = sample('ridge', th * 3 - t * .4, rho / 150 - t * .8, 5)
                C.cover(m * .82, INK * .7 + NAVY * (.4 + .9 * n)[..., None])
                C.add(heat(m * n ** 2.4 * 1.2 + np.exp(-((rho - lim + 4) / 4) ** 2) * out * (.3 + .8 * n), RIVER))
            h = 30 * math.exp(-q / .16) + 4                                   # its crest, standing up
            n = sample('ridge', th * 5, rho / 90 - t * 2, 6)
            y0 = np.sin(np.arccos(np.clip(X / R, -1, 1))) * R * FLAT * (1 if front else -1)
            k = (y0 - C.Y) / (h * (.5 + 1.0 * n))
            w = (np.abs(X) < R) * (k > 0) * np.clip(1 - k, 0, 1) * (1 - smooth(prog(q, .20, .42)))
            C.cover(w ** .6 * .8, NAVY * .9 + BLUE * .25)
            C.add(heat(w * (.3 + 1.5 * n ** 1.5) + np.exp(-((k - .85) / .2) ** 2) * (w > 0) * .8, RIVER))
        cracks(B, sx, 0, 96, clamp(q / .10), 1.2 * out, RIVER, 5, 10, dark=out)
        col = (1 - smooth(prog(q, .12, .46)))                                 # the pillar where it went in
        if col > 0:
            w = (16 + 30 * out3(clamp(q / .12))) * (1 + .6 * np.exp((B.Y + 6) / 26) * (B.Y < 4))
            n = sample('ridge', (B.X - sx) / 70, B.Y / 200 + t * 2.6, 4)
            c = sample('fine', (B.X - sx) / 60 + 3, B.Y / 160 + t * 3.0, 6)
            hgt = 270 * out3(clamp((q + .02) / .12))
            a = np.exp(-(np.abs(B.X - sx) / w) ** 3) * (B.Y < 5) * sstep(hgt + 10, hgt - 70, -B.Y + 60 * (c - .5)) * col
            B.cover(a * .78, NAVY * .9 + BLUE * .2)
            B.add(heat(a * (.25 + 1.5 * n ** 1.4 + .8 * c ** 2), RIVER))
        rays(B, sx, -30, 230, 1.7 * hit, t, RIVER, 6, inner=.08)
        rise8(B, L, t)
        dragon(B, L, t, 1 + hit, .9)
        flare(L, sx, -14, 280, 2.2 * hit, RIVER, (0, math.pi / 2))
        z = clamp(q / .34)
        shock(L, sx, 0, 24 + 150 * out3(z), 20 * (1 - z) + 2, 1.9 * (1 - z) ** 1.3, t, RIVER, FLAT, 3)
        kit.rocks(L, db.at(t, sx, 0, 12, (H0 + .45, H0 + .8), .2), .55, SKY * 1.4, albedo=(.10, .13, .18))
        sparks(L, sp.at(t, sx, -4), RIVER, 1.9)
        for x, b, lf, v, s in rain:                                           # what went up comes down as rain
            u = (q - b) / lf
            if 0 < u < 1:
                y = -190 + v * u
                sparks(L if s > 1.2 else B, [(x, y - 13, x + 1, y, s, .55 * math.sin(math.pi * u))], RIVER, 1.4)
        yield B, L


S = lambda a, b, d=1 / 30: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-ult-charge9': dict(fn=charge, ts=S(0, 1.75, 1.75 / 60), ms=1750 / 60, split=True),
    'bailong-ult-breath9': dict(fn=breath, ts=S(1.75, 2.15, 1 / 40), ms=25, split=True),
    'bailong-ult-climb9': dict(fn=climb, ts=S(2.15, 2.85, 1 / 40), ms=25, split=True),
    'bailong-ult-slam9': dict(fn=slam, ts=S(2.85, 3.85, 1 / 30), ms=1000 / 30, split=True),
}
