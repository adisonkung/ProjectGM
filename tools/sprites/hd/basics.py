"""Three basic attacks, a taste of what the others could get. They come every second, so they are small and over at once: Han's staff goes round him
with dust and chips of stone, Mirelle flicks a splinter of ice that breaks into a flower of frost, Sylvara's arrow takes leaves along. The solids are ray-traced in b_basics.py."""
import math
import random

import numpy as np

import kit
from blend import lay as render, put
from extra import hoop, mach
from han1 import BROWN, SUN
from kit import TAU, Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, smooth, sparks, sstep
from mirelle1 import BLUE, FROST, ICE, snow
from sylvara import GLOW, LIT
from sylvara1 import AMBER

F = 1 / 40
INK = hexc('140903')


class HD(kit.HD):
    burn = (.10, .09, .06)


SWEEP, DARTBOX, CHIPBOX = (270, 170, 116, 128), (110, 60, 66, 30), (150, 130, 68, 62)
HIT = .16                                                                    # after .20 of the clip: the staff is at the enemy
REACH = (66, -44)


def sweep(ts, px=1.5):
    """origin = his feet, t = 0 at .20 of the clip: once round him at the height of his hands"""
    sp = Spray(46, 4, (120, 430), (.10, .28), a=(-1.2, .8), born=(HIT, HIT + .02), grav=200, flat=1)
    ds = Spray(36, 8, (30, 150), (.2, .4), a=(-math.pi, 0), born=(.04, .2), grav=-30, flat=.5, spread=(50, 5))
    for t in ts:
        B, L = HD(270, 170, 116, 128, px), HD(270, 170, 116, 128, px)
        u = clamp((t - .02) / .245)
        head = math.pi * 1.02 - TAU * 1.04 * u ** 1.25                         # from behind his back, across the front, at the enemy when it hits
        fade = 1 - smooth(prog(t, .24, .46))
        cx, cy, sq = 4, -50, .33
        for C, s in ((B, -1), (L, 1)):
            half = sstep(-1.5, 1.5, (C.Y - cy) * s)
            arc(C, cx, cy, 80, head, .8 + 3.2 * u, 46, 1.9 * fade, t, SUN, (INK * 1.6, BROWN * 1.1), 3, sq, -1, fade, 2.8, .80, side=half)
        for i in range(14):                                                   # dust lifted off the ground by the wind of it
            a = head + i * .30
            z = clamp((t - .05 - .010 * i) / .34)
            if 0 < z < 1 and i * .30 < 3 * u:
                C = L if math.sin(a) > 0 else B
                X, Y, r = math.cos(a) * (62 + 26 * z), math.sin(a) * (62 + 26 * z) * .33 - 9 * z, 9 + 15 * z
                n = sample('cloud', C.X / 60 + i * .3, C.Y / 50 - t, 3)
                C.cover(sstep(1.1, .3, np.hypot((C.X - X) / r, (C.Y - Y) / (r * .55)) + (n - .5) * 1.2) * .34 * (1 - z) ** 1.2, hexc('b99462') * .62)
        sparks(B, ds.at(t), SUN, 1.1)
        q = t - HIT
        if q > 0:
            x, y = REACH
            z = clamp(q / .20)
            flare(L, x, y, 84, 1.7 * (1 - clamp(q / .12)) ** 2, SUN, (0, math.pi / 2))
            rays(L, x, y, 56, 1.3 * (1 - z) ** 2, t, SUN, 5, .9, inner=.12)
            hoop(L, x + 14 * out3(z), y, 8 + 28 * out3(z), 7 * (1 - z) + 1.5, 1.6 * (1 - z) ** 1.4, t, SUN, 3, .42, dark=INK * 1.4)
            sparks(L, sp.at(t, x, y), SUN, 2.0)
            render(L, 'han-gravel', t)
        yield B, L


def shard(idx, n=8, px=2.0):
    """origin = the middle of the splinter"""
    for i in idx:
        L = HD(230, 76, 168, 38, px)
        t, e = i * .05, .3 if i == n - 1 else 1.0
        tail = 40 + 90 * min(1, i / 4)
        s = 14 - L.X
        u = np.clip(s / tail, 0, 1.2)
        n1 = sample('ridge', s / 170 - t * 3, L.Y / 40 + .3, 5)
        c = sample('cloud', s / 120 - t * 2.4, L.Y / 60, 3)
        b = (s > 0) * np.exp(-(L.Y / (2.4 + 11 * u ** .7)) ** 2 * 1.4) * np.clip(1 - u, 0, 1) ** .8
        L.cover(b * sstep(.2, .7, c), ICE * .5 + BLUE * .18, .5 * e)
        L.add(heat(b * (n1 ** 1.6 * 1.6 + .2 * c) * e, FROST))
        if e == 1:
            render(L, 'mirelle-needle', i % 7, 1, 1.15)
            flare(L, 25, 0, 40, 1.1, FROST, (0, math.pi / 2))
        r = random.Random(int(i))
        snow(L, [(r.uniform(-tail, 6), r.uniform(-11, 11), r.uniform(.7, 1.8), r.uniform(0, 3), r.uniform(.3, 1) * e) for _ in range(12)], t)
        yield L


def flake(L, x, y, r, turn, alpha, gain, sq=1.0):
    """the snowflake of winterglass, small; sq < 1: seen from the side"""
    T = HD(2 * r + 12, 2 * r + 12, r + 6, r + 6, L.px)
    put(T, 'mirelle-small', .3, 0, 0, r / 38, turn)
    import cv2
    im = np.dstack([T.c, T.a]).astype(np.float32)
    k = L.k
    M = np.float32([[sq, 0, (L.ox + x - (r + 6) * sq) * k], [0, 1, (L.oy + y - r - 6) * k]])
    im = cv2.warpAffine(im, M, (L.W, L.H), flags=cv2.INTER_AREA)
    L.c = L.c * (1 - im[..., 3:] * alpha) + im[..., :3] * alpha * gain
    L.a = L.a * (1 - im[..., 3] * alpha) + im[..., 3] * alpha


def flick(ts, px=2.0):
    """origin = her fingertip; the splinter leaves at .20"""
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(16, 34), r.uniform(0, .10), r.uniform(.6, 1.6)) for _ in range(20)]
    for t in ts:
        L = HD(92, 92, 46, 46, px)
        u, q = clamp(t / .18), t - .20
        out = 1 - smooth(prog(q, .02, .18))
        flake(L, 0, 0, (13 + 8 * out3(clamp(q / .16))) * out3(u), .3 + t * 2.2, out, .9 + .8 * u, .62)
        for a, R, b, s in mot:
            z = (t - b) / .14
            if 0 < z < 1:
                k = R * (1 - z) ** 1.3
                snow(L, [(math.cos(a + z * 2) * k * .6, math.sin(a + z * 2) * k, s, a, z)], t)
        if 0 < q < .2:
            z = q / .2
            hoop(L, 5 + 14 * out3(z), 0, 7 + 20 * out3(z), 5 * (1 - z) + 1, 1.5 * (1 - z) ** 1.5, t, FROST, 3, .34)
        flare(L, 2, 0, 44, (.35 * u + 1.3 * math.exp(-(q / .04) ** 2)) * out, FROST, (0, math.pi / 2))
        yield L


def chip(ts, px=2.0):
    """origin = the middle of the target: the splinter breaks into a small flower of frost"""
    r = random.Random(8)
    mist = [(r.uniform(-48, 60), r.uniform(-34, 44), r.uniform(.7, 1.9), r.uniform(0, 6)) for _ in range(26)]
    sp = Spray(40, 5, (70, 300), (.12, .3), grav=160, flat=1)
    for t in ts:
        L = HD(150, 130, 68, 62, px)
        z = clamp(t / .30)
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 28) ** 2)) * .45 * (1 - z) ** 2)[..., None] * BLUE)
        flake(L, 0, 0, 20 + 22 * out3(z), .2 + z * .3, .62 * (1 - z) ** 1.2, 1.4)
        render(L, 'mirelle-frost', t, 1, 1.1)
        snow(L, [(x * out3(z), y * out3(z) + 60 * t * t, s * (1 - z) ** .5, p, 1) for x, y, s, p in mist], t)
        flare(L, 0, 0, 84, 1.9 * (1 - clamp(t / .11)) ** 2, FROST, (0, math.pi / 2))
        hoop(L, 5 * z, 0, 9 + 32 * out3(z), 6 * (1 - z) + 1, 1.3 * (1 - z) ** 1.5, t, FROST, 4, .75)
        sparks(L, sp.at(t), FROST, 2.0)
        yield L


def leaf(L, x, y, s, a, k, alpha=1.0):
    """k: how far it has turned over in the air"""
    put(L, 'sylvara-leaf', (k * 16) % 16, x, y, s / 14, a, alpha, .85)


def shaft(idx, n=8, px=2.0):
    """origin = the middle of the arrow"""
    for i in idx:
        L = HD(230, 70, 168, 35, px)
        t, e = i * .05, .3 if i == n - 1 else 1.0
        tail = 40 + 92 * min(1, i / 4)
        s = 8 - L.X
        u = np.clip(s / tail, 0, 1.2)
        n1 = sample('ridge', s / 170 - t * 3, L.Y / 40 + .3, 5)
        b = sstep(-4, 8, s) * np.exp(-(L.Y / (2 + 9 * u ** .7)) ** 2 * 1.5) * np.clip(1 - u, 0, 1) ** .7
        L.cover(b, hexc('07160a') * 1.4, .45 * e)
        L.add(heat(b * (n1 ** 1.5 * 1.7 + .10) * e, GLOW))
        mach(L, 36, 0, .36, 110, .8 * e, t, GLOW, 5, 4, None)
        if e == 1:
            render(L, 'sylvara-plain', i % 7, 1, 1.1)
            flare(L, 32, 0, 36, .8, GLOW, (0, math.pi / 2))
        r = random.Random(int(i) + 2)
        for _ in range(3):
            leaf(L, r.uniform(-tail, -26), r.uniform(-13, 13), r.uniform(8, 11), r.uniform(0, 6), r.random(), e)
        yield L


def loose(ts, px=2.0):
    """origin = the grip of the bow, the arrow leaves at t = .02"""
    r = random.Random(6)
    lv = [(r.uniform(-1.2, 1.2), r.uniform(40, 130), r.uniform(8, 12), r.uniform(0, 6), r.uniform(-9, 9)) for _ in range(5)]
    for t in ts:
        L = HD(110, 90, 36, 45, px)
        z = clamp((t - .01) / .20)
        if z > 0:
            hoop(L, 4 + 30 * out3(z), 0, 8 + 24 * out3(z), 6 * (1 - z) + 1.2, 1.6 * (1 - z) ** 1.4, t, GLOW, 3, .32, dark=hexc('07160a'))
            hoop(L, 1 + 13 * out3(z), 0, 5 + 14 * out3(z), 4 * (1 - z) + 1, 1.2 * (1 - z) ** 1.5, t, AMBER, 5, .32)
        flare(L, 3, 0, 58, 1.4 * math.exp(-((t - .03) / .035) ** 2), GLOW, (0, math.pi / 2))
        for a, v, s, ph, w in lv:
            leaf(L, 4 + math.cos(a) * v * t, math.sin(a) * v * t + 70 * t * t, s, ph + w * t * .4, ph / 6 + w * t * .3, clamp(t / .04) * (1 - smooth(prog(t, .12, .26))))
        yield L


def pluck(ts, px=2.0):
    """origin = the middle of the target: it goes in, and a handful of leaves comes off"""
    r = random.Random(4)
    lv = [(r.uniform(-1.3, 1.3), r.uniform(70, 230), r.uniform(9, 14), r.uniform(0, 6), r.uniform(-11, 11)) for _ in range(16)]
    sp = Spray(44, 9, (90, 360), (.12, .3), a=(-1.1, 1.1), grav=150, flat=1)
    for t in ts:
        L = HD(170, 120, 66, 58, px)
        z = clamp(t / .28)
        L.add((np.exp(-((L.X / 32) ** 2 + (L.Y / 24) ** 2)) * .35 * (1 - z) ** 2)[..., None] * LIT)
        c = 1 - prog(t, 0, .18)
        if c > 0:
            blade(L, (-52, 0), (-52 + 128 * out3(clamp(t / .06)), 0), 6.5 * c ** 1.2 + .3, 1.5 * c, t, GLOW, 3, hexc('07160a'))
        rays(L, 0, 0, 56, 1.3 * (1 - z) ** 2, t, GLOW, 7, .9, inner=.14)
        hoop(L, 4 + 20 * out3(z), 0, 8 + 27 * out3(z), 6 * (1 - z) + 1.2, 1.5 * (1 - z) ** 1.5, t, GLOW, 3, .36, dark=hexc('07160a'))
        flare(L, 0, 0, 76, 1.8 * (1 - clamp(t / .11)) ** 2, AMBER, (0, math.pi / 2))
        sparks(L, sp.at(t), GLOW, 2.0)
        for a, v, s, ph, w in lv:
            q = v * t * (1 - .9 * min(t, .5))
            leaf(L, math.cos(a) * q, math.sin(a) * q + 90 * t * t, s, ph + w * t * .4, ph / 6 + w * t * .3, clamp(t / .03) * (1 - smooth(prog(t, .20, .38))))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'han-atk-sweep': dict(fn=sweep, ts=S(0, .55), ms=25, split=True),
    'mirelle-atk-flick': dict(fn=flick, ts=S(0, .40), ms=25),
    'mirelle-atk-shard': dict(fn=shard, ts=list(range(8)), ms=50, sym=True),
    'mirelle-atk-chip': dict(fn=chip, ts=S(0, .35), ms=25),
    'sylvara-atk-loose': dict(fn=loose, ts=S(0, .275), ms=25),
    'sylvara-atk-shaft': dict(fn=shaft, ts=list(range(8)), ms=50, sym=True),
    'sylvara-atk-pluck': dict(fn=pluck, ts=S(0, .40), ms=25),
}
