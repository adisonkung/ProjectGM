"""Han Ultimate Unshakable Mountain — as he lifts the staff its outline is brushed into the air in gold; as he plants it the mountain is
there: five pillars of rock with pines on their ledges, a sea of cloud between them and the sun coming up behind. While he
stands firm a ring of its teeth and the gold outline stay round him."""
import math
import random

import cv2
import numpy as np

import kit
from blend import lay as render
from han1 import AMBER, GOLD, SUN
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

F = 1 / 30
FLAT = .34
LOOP = 2.4
BOX, RING = (420, 300, 210, 246), (300, 230, 150, 192)
CLOUD, WARM = hexc('fff6e4') * 1.0, hexc('ffd08a')


class HD(kit.HD):
    burn = (.13, .11, .06)


# x, height, half width, seed, pines, haze, lag, far; back to front
RANGE = ((-112, 96, 20, 3, 2, .20, .13), (104, 112, 21, 8, 2, .20, .11), (-60, 150, 25, 5, 3, .09, .06), (56, 168, 27, 12, 3, .09, .05), (-4, 206, 33, 21, 4, .0, .0))
FOOT = (-12, -9, -5, -3, 0)


def pillar(L, i, sink=0.0, mask=1.0, glow=0.0, t=0.0, lum=1.0):
    """pillar i of the range, foot on the ground; sink = how much of it is still under it"""
    T = HD(L.w, L.h, L.ox, L.oy, L.px)
    m = mask * np.clip((FOOT[i] + 2 - L.Y) * L.k * .4 + .5, 0, 1)
    render(T, 'han-peaks', i, dy=sink, mask=m)
    hz = RANGE[i][5]                                                          # the air between us and the far ones
    a = T.a[..., None]
    L.light *= 1 - a
    L.c = L.c * (1 - a) + (T.c * 1.3 * (1 - hz) + hexc('f0b878') * .75 * hz * a) * lum
    L.a = L.a * (1 - T.a) + T.a
    if glow > 0:
        T = HD(L.w, L.h, L.ox, L.oy, L.px)
        render(T, 'han-peaks', i + 5, dy=sink, mask=m)
        L.add(T.c * (glow * (.6 + .8 * sample('cloud', L.X / 60, L.Y / 60 + t, 3)))[..., None])


def clouds(L, y, thick, wide, u, seed, alpha, n=1):
    """a bank of cloud lying at height y; u = place in a loop (it drifts by whole tiles)"""
    X, Y = L.X, L.Y - y
    q = sample('cloud', X / 230 + u * n + seed * .3, Y / 150 + seed * .2, seed) * .62 + sample('fine', X / 120 - u * n, Y / 90 + seed * .1, seed + 1) * .38
    env = np.exp(-(X / wide) ** 4) * np.exp(-(np.where(Y > 0, Y / (thick * .55), Y / thick)) ** 2)
    d = sstep(.38, .78, q * .55 + env * .62) * sstep(.05, .5, env)
    gy, gx = np.gradient(L.blur(d, 2.2))
    lit = np.clip(.55 + (gy * 1.0 + gx * .5) * L.k * 9, 0, 1.4)
    L.cover(d * alpha, (hexc('b7a894') * .62 + (CLOUD * .80 + WARM * .12) * (lit * .72)[..., None]), .94)


_O = None


def outline():
    """the edge of the whole range as one drawing: (400 x 260 atlas px at 2 px), foot at (200, 236)"""
    global _O
    if _O is None:
        L = HD(400, 260, 200, 236, 2.0)
        for i in range(5):
            M = HD(400, 260, 200, 236, 2.0)
            render(M, 'han-peaks', i)
            a = ((M.a > .5) & (M.c[..., 0] > M.c[..., 1] * 1.04)).astype(np.uint8)            # the rock, not its pines
            el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
            a = cv2.morphologyEx(cv2.morphologyEx(a, cv2.MORPH_CLOSE, el(19)), cv2.MORPH_OPEN, el(21))
            a = sstep(.42, .58, cv2.GaussianBlur(a.astype(np.float32), (0, 0), 5))
            L.a = np.where(a > .5, 0, L.a)
            e = np.abs(cv2.GaussianBlur(a, (0, 0), 1.3) - cv2.GaussianBlur(a, (0, 0), 3.6)) * 3.0
            L.a = np.maximum(L.a, np.clip(e, 0, 1) * sstep(-8, -26, L.Y))
        _O = L.a.copy()
    return _O


def brush(L, u, e, t, k=1.0, ink=0.0):
    """the outline in gold light, painted from the ground up; u = how much of it, ink = the dark stroke under it that keeps it readable on bright grass"""
    o = outline()
    mx, my = ((L.X / k + 200) * 2).astype(np.float32), ((L.Y / k + 236) * 2).astype(np.float32)
    a = cv2.remap(o, mx, my, cv2.INTER_LINEAR)
    h = -L.Y / k / 215
    n = sample('ridge', L.X / 90, L.Y / 90 + .3, 6)
    on = sstep(u + .02, u - .06, h + .10 * (n - .5))
    head = np.exp(-((h + .10 * (n - .5) - u) / .05) ** 2) * (u < 1.05)
    if ink:
        L.cover(np.clip(L.blur(a, 2.2) * 2.4, 0, 1) * on * ink, hexc('6b3a10') * .5)
    L.add(heat(a * (on * (.55 + .7 * n) + head * 2.2) * e, SUN))


def gather(ts, px=1.5):
    """origin = his feet, t = 0 at CHARGE_START; the staff comes down at .68"""
    r = random.Random(4)
    st = [(r.uniform(-120, 120), r.uniform(-10, 16), r.uniform(24, 90), r.uniform(.08, .40), r.uniform(1.4, 4.6), r.randrange(6), r.random(), r.uniform(-.6, .6)) for _ in range(34)]
    mot = [(r.uniform(-120, 120), r.uniform(-20, 10), r.uniform(60, 190), r.uniform(.0, .5), r.uniform(.25, .45), r.uniform(.7, 1.7)) for _ in range(90)]
    for t in ts:
        L = HD(360, 270, 180, 232, px)
        k = smooth(clamp(t / .62))
        out = 1 - smooth(prog(t, .68, .78))
        L.add((np.exp(-((L.X / 120) ** 2 + ((L.Y + 60) / 90) ** 2)) * .16 * k * out)[..., None] * AMBER)
        cracks(L, 0, 2, 120, k * .8, .8 * k * out, SUN, 9, 11, dark=k * out)
        brush(L, 1.12 * k, (.35 + .75 * k) * out, t)
        kit.rocks(L, [(x, y - v * max(0, t - b) ** 1.2 * (1 + .4 * k), s, kd, (po + sp * t) % 1, clamp((t - b) / .08) * out, .25 * k) for x, y, v, b, s, kd, po, sp in st if t > b], .55, GOLD * 1.3, (0, 0, 40), albedo=(.17, .13, .10))
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z) * out, SUN))
        yield L


def peaks(ts, px=1.25):
    """origin = his feet, t = 0 as the staff is planted (28 px ahead)"""
    db = Debris(74, 6, (90, 330), (2, 7.5), spread=230, grav=460, born=(0, .16))
    sp = Spray(130, 7, (90, 440), (.2, .55), a=(-math.pi - .05, .1), born=(0, .03), grav=320, flat=.9)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        hit = math.exp(-(t / .06) ** 2)
        gone = smooth(prog(t, 1.20, 1.58))
        out = 1 - gone
        rise = lambda lag: 1 - (1 - clamp((t - lag + .02) / .26)) ** 2.4 * math.cos(clamp((t - lag) / .26) * .9)
        fade = 1.0 if gone <= 0 else sstep(gone * 1.25 - .15, gone * 1.25 + .05, sample('cloud', B.X / 90, B.Y / 90, 5) * .62 + .38 * np.clip(1 + B.Y / 220, 0, 1))
        u = t / LOOP
        k = out3(clamp(t / .5)) * (1 - smooth(prog(t, 1.02, 1.26)))
        sx, sy = 34, -150 + 50 * (1 - out3(clamp((t - .05) / .6)))
        rho = np.hypot(B.X - sx, B.Y - sy)
        disc = np.clip((40 - rho) * B.k * .4 + .5, 0, 1) * min(1, k * 2.2)                    # the sun behind it
        rays(B, sx, sy, 215, (.42 + .5 * hit) * k, t * .4, SUN, 4, inner=.20, n=1.4)
        B.cover(disc * .95, hexc('ff7a14') * .9 + (hexc('ffc248') * .9 - hexc('ff7a14') * .5) * np.clip((sy + 34 - B.Y) / 70, 0, 1)[..., None])
        B.add(heat((np.exp(-((rho - 39) / 2.2) ** 2) * .8 + np.exp(-(rho / 40) ** 4) * .08) * k, SUN))
        for i, (_, h, _, _, _, _, lag) in enumerate(RANGE):
            g = rise(lag)
            if t < lag:
                continue
            pillar(B, i, (1 - g) * h * 1.12 + 1.5 * math.sin(t * 100 + i) * (1 - g), fade, 1.6 * math.exp(-t * 3.2) + .20, t, 1 + .6 * hit)
            if i == 1:
                clouds(B, -34, 24, 165, u, 3, .92 * k * clamp((t - .15) / .2))
            if i == 3:
                clouds(B, -18, 20, 150, u, 6, .90 * k * clamp((t - .15) / .2))
        clouds(B, 2, 15, 170, -u, 9, .88 * k * clamp((t - .12) / .2))
        cracks(L, 28, 0, 130, out3(clamp(t / .12)), 1.1 * math.exp(-t * 2.4) * out, SUN, 9, 11, dark=.0)
        for b, s in ((0, 1.0), (.09, .6)):
            z = clamp((t - b) / .55)
            if 0 < z < 1:
                shock(L, 28, 0, 20 + 176 * out3(z), 22 * (1 - z) + 2, 1.6 * s * (1 - z) ** 1.4, t, SUN, FLAT, 3)
        z = clamp(t / .7)                                                      # dust rolls off with it
        q, th = np.hypot(L.X - 10, L.Y / FLAT), np.arctan2(L.Y / FLAT, L.X - 10) / TAU
        n = sample('cloud', th * 3, q / 160 - t, 4)
        L.cover(np.exp(-((q - 60 - 130 * out3(z)) / 26) ** 2) * sstep(.42, .75, n) * .55 * (1 - z) * (L.Y > -8), hexc('cbb08a') * .7)
        rays(L, 28, 0, 130, 1.1 * hit, t, SUN, 5, inner=.1)
        flare(L, 28, -2, 150, 1.6 * hit, SUN, (0, math.pi / 2))
        kit.rocks(L, db.at(t, 6, 0, 6, fade=(.7, 1.1)), .55, GOLD * 1.3, (28, -6, 36), albedo=(.17, .13, .10))
        sparks(L, sp.at(t, 28, 0, floor=12), SUN, 2.0)
        yield B, L


_r = random.Random(6)
TEETH = [(TAU * (i + .5) / 9 + _r.uniform(-.1, .1), _r.uniform(22, 34), _r.uniform(6.5, 9), 40 + i) for i in range(9)]


def ward(ts, px=1.5):
    """as long as nothing moves him: teeth of the mountain round his feet, cloud between them, its outline breathing behind. Loops"""
    for t in ts:
        B, L = HD(*RING, px), HD(*RING, px)
        u = t / LOOP
        br = .5 + .5 * math.cos(TAU * u)
        brush(B, 2, .80 + .30 * br, 0, .74, ink=.42)
        for A, front in ((B, False), (L, True)):
            render(A, 'han-teeth', int(front))
            T = HD(A.w, A.h, A.ox, A.oy, A.px)
            render(T, 'han-teeth', 2 + front)
            A.add(T.c * (.18 + .55 * (.5 + .5 * np.cos(TAU * u - np.arctan2(A.Y / FLAT, A.X) * 2)) ** 2)[..., None])      # the gold in them runs round
            rho, th = np.hypot(A.X, A.Y / FLAT), np.arctan2(A.Y / FLAT, A.X) / TAU
            n = sample('cloud', th * 2 + u, rho / 150 + .2, 4) * .6 + sample('fine', th * 3 - u, rho / 90, 6) * .4
            m = np.exp(-((rho - 64) / 17) ** 2) * sstep(.40, .72, n) * ((A.Y > 0) == front)
            A.cover(m * .62, hexc('b7a894') * .55 + CLOUD * (.30 + .5 * n)[..., None])
            A.add(heat(np.exp(-((rho - 76) / 1.6) ** 2) * (.25 + .8 * sample('ridge', th * 3 - u, np.float32(.4), 5)) * ((A.Y > 0) == front), SUN))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'han-ult-gather': dict(fn=gather, ts=S(0, 24 * F), ms=1000 / 30),
    'han-ult-peaks': dict(fn=peaks, ts=S(0, 48 * F), ms=1000 / 30, split=True),
    'han-ult-ward': dict(fn=ward, ts=[LOOP * i / 32 for i in range(32)], ms=75, split=True),
}
