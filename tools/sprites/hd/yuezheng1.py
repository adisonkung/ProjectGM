"""Yue Zheng S1 Iron Wall Taunt — a war drum as tall as a man stands up behind him between two banners. Two mallets of fire fall
on it as he throws the shield forward: everybody in reach hears it. The banners stay as long as he stands guard."""
import math
import random

import cv2
import numpy as np

import kit
from extra import window
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, hexc, out3, prog, rays, sample, shock, smoke, smooth, sparks,
                 sstep)
from sketch import box, solids
from yuezheng import COAL, CRIM, FIRE, FLAME, PALE, RED

F = 1 / 30
BEAT, BEAT2 = .272, .46                                                      # the taunt goes out; an echo of it
LACQ, GILT, HIDE = hexc('a01310') * .75, hexc('e0a23c') * .75, hexc('f1d9a8') * .8
LOOP = 1.6
DX, DY, R = -4, -70, 45                                                      # middle and radius of the skin


class HD(kit.HD):
    burn = (.14, .10, .06)


_FACE = None


def face():
    """what is painted on the skin: a tiger, looking at you. 256 x 256: (ink, red)"""
    global _FACE
    if _FACE is None:
        S = 512
        ink, red = np.zeros((S, S), np.uint8), np.zeros((S, S), np.uint8)
        P = lambda pts, s: np.round((np.array([[256 + s * x * 2.0, 256 + y * 2.0] for x, y in pts])) * 16).astype(np.int32)
        fill = lambda m, pts, v=255: [cv2.fillPoly(m, [P(pts, s)], v, cv2.LINE_AA, 4) for s in (1, -1)]
        for pts in ([(4, -88), (15, -84), (10, -62), (3, -58)], [(20, -84), (44, -74), (30, -56), (12, -52), (22, -66)], [(52, -70), (74, -50), (52, -42), (30, -44), (50, -54)],
                    [(82, -40), (94, -14), (72, -20), (56, -30), (76, -30)], [(98, -2), (98, 26), (80, 10), (66, 4), (86, 4)], [(94, 38), (84, 60), (70, 40), (58, 30), (76, 34)],
                    [(76, 70), (58, 86), (52, 66), (46, 54), (60, 60)]):       # stripes run in from the rim
            fill(ink, pts)
        fill(ink, [(8, -34), (22, -42), (48, -40), (66, -28), (50, -30), (28, -28), (14, -18)])                                                # brow
        fill(red, [(16, -14), (30, -24), (52, -20), (58, -10), (44, -2), (26, -2)])                                                            # eye
        fill(ink, [(33, -18), (40, -18), (41, -5), (34, -5)])
        fill(red, [(0, 6), (16, 4), (20, 14), (8, 24), (0, 27)])                                                                               # nose
        fill(ink, [(0, 28), (5, 30), (22, 36), (42, 28), (52, 34), (44, 58), (24, 74), (0, 78)])                                               # mouth
        fill(red, [(0, 52), (14, 50), (22, 58), (12, 70), (0, 72)])
        for pts in ([(20, 37), (30, 34), (27, 56)], [(7, 32), (13, 34), (11, 42)], [(24, 73), (33, 66), (27, 56)]):
            fill(ink, pts, 0)
            fill(red, pts, 0)
        _FACE = np.dstack([cv2.resize(m, (256, 256), interpolation=cv2.INTER_AREA) for m in (ink, red)]).astype(np.float32) / 255
    return _FACE


def drum(L, x, y, r, t, jolt, e, keep):
    """the drum itself: barrel, studs, skin; jolt = how hard the skin is ringing"""
    sl = window(L, (x - r - 26, y - r - 8), (x + r + 12, y + r + 8))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    sq = .90
    rho = np.hypot(X / sq, Y)
    k = keep(L.X[sl], L.Y[sl])
    back = np.hypot((X + 17) / sq, Y)                                         # the barrel runs back to the left
    lim = r * 1.0
    c = np.clip(np.abs(Y) / r, 0, 1)
    far = -17 - sq * np.sqrt(np.clip(lim ** 2 - Y ** 2, 0, None))
    barrel = np.clip((np.minimum(np.where((X < 0) & (X > far), lim + 3 * np.sin(np.clip((X - far) / 40, 0, 1) * math.pi) - np.abs(Y), -9), 9)) * L.k * .5 + .5, 0, 1)
    barrel = np.maximum(barrel, np.clip((lim - back) * L.k * .5 + .5, 0, 1)) * k
    lum = .25 + .9 * np.exp(-((Y / r + .52) / .22) ** 2) + .25 * (1 - c) + .5 * np.exp(-((Y / r - .72) / .2) ** 2) * e
    grain = .8 + .4 * sample('fine', X / 160, Y / 50, 3)
    cover3(L, sl, barrel, LACQ * (lum * grain)[..., None] + PALE * (np.exp(-((Y / r + .56) / .06) ** 2) * .22)[..., None])
    for rr, col, w in ((r + 3.4, GILT * .8, 0), (r, GILT, 0)):                # a gilt hoop
        a = np.clip((rr - rho) * L.k * .7 + .5, 0, 1) * k
        s = .5 + .5 * np.clip(-(X * .5 + Y) / r, -1, 1)
        cover3(L, sl, a, col * (.35 + 1.1 * s ** 2)[..., None])
    th = np.arctan2(Y, X / sq) / TAU
    for q, n in ((r - 1.2, 34),):                                             # studs all round
        u = np.mod(th * n, 1) - .5
        d = np.hypot(u * TAU * q / n, rho - q)
        a = np.clip((2.3 - d) * L.k * .7 + .5, 0, 1) * k
        cover3(L, sl, a, GILT * (.6 + 1.6 * np.clip(1 - np.hypot(u * TAU * q / n + .7, rho - q + .8) / 2, 0, 1) ** 2)[..., None])
    skin = np.clip((r - 4.5 - rho) * L.k * .7 + .5, 0, 1) * k
    wob = jolt * 2.6 * np.sin(rho * .42 - t * 60)                              # rings run over the hide
    f = face()
    m = 256 / (2 * (r - 4.5)) * .97
    q = cv2.remap(f, ((X / sq * (1 + wob * .012)) * m + 128).astype(np.float32), ((Y * (1 + wob * .012)) * m + 128).astype(np.float32), cv2.INTER_LINEAR)
    hide = HIDE * (.55 + .5 * np.clip(-Y / r * .5 + .5, 0, 1) + .25 * (sample('cloud', X / 70, Y / 70, 5) - .5) + wob * .10)[..., None]
    hide = hide * (1 - .35 * sstep(r * .6, r, rho))[..., None]
    hide = hide * (1 - q[..., :1] * .96) + COAL * q[..., :1]
    hide = hide * (1 - q[..., 1:]) + LACQ * 1.1 * q[..., 1:]
    cover3(L, sl, skin, hide)
    glow = q[..., 0] * .10 + q[..., 1] * 1.0
    L.light[sl] += heat((glow * e * .8 + np.exp(-((rho - r + 2) / 2.0) ** 2) * .5 * e) * k + skin * jolt * .55 * np.exp(-(rho / (r * .8)) ** 2), FLAME)


def cover3(L, sl, a, col):
    a = np.clip(a, 0, 1)
    b = a[..., None]
    L.light[sl] *= 1 - b
    L.c[sl] = L.c[sl] * (1 - b) + b * col
    L.a[sl] = L.a[sl] * (1 - a) + a


def frame(L, rise, keep, e):
    """the stand: two posts with curled heads, a crossbeam under the drum, feet"""
    f, y = [], 4
    for s in (-1, 1):
        x = DX - 5 + s * 57
        f += box(x, y, 0, 26, 12, 7, LACQ * .8) + box(x, y, 7, 8, 8, 108, LACQ) + box(x, y, 26, 10.5, 10, 4, GILT) + box(x, y, 96, 10.5, 10, 4, GILT)
        f += box(x, y, 115, 12, 11, 5, GILT) + box(x + s * 1.5, y, 120, 8, 7, 9, GILT * .9, .3)
    f += box(DX - 5, y, 16, 114, 6, 6, LACQ * .85) + box(DX - 5, y, 107, 114, 6, 6, LACQ * .85)
    solids(L, f, kcol=(1.7, 1.4, 1.1), amb=(.42, .30, .30), rim=(1.3, .8, .4), grain=.25, mask=lambda X, Y: keep(X, Y), shift=(0, rise),
           lit=[(DX, -40, 20, FIRE * (1.2 + 2 * e), 70)])


def banner(L, x, top, h, w, t, side, alpha=1.0, seed=0, keep=None):
    """a war flag on its pole at x, flying to `side`; loops in LOOP seconds"""
    sl = window(L, (x - w - 12, top - 26), (x + w + 12, 8))
    X, Y = L.X[sl], L.Y[sl]
    k = 1.0 if keep is None else keep(X, Y)
    pole = np.clip((1.9 - np.abs(X - x)) * L.k * .7 + .5, 0, 1) * (Y > top - 10) * (Y < 2) * alpha * k
    ph = TAU * t / LOOP + seed
    u = (X - x) * side / w
    uc = np.clip(u, 0, 1.1)
    dy = uc * (7 * np.sin(uc * 5.2 - ph * 2) + 3.5 * np.sin(uc * 9 - ph * 3 + 1)) + uc ** 2 * 10
    v = (Y - top - dy) / h
    tooth = np.abs(np.mod(v * 5 + .12 * np.sin(ph * 2 + v * 9), 1) - .5) * 2   # tongues of flame at the free edge
    lim = .80 + .20 * tooth ** .8 - .10 * np.abs(v - .5)
    a = np.clip((lim - u) * w * L.k * .5 + .5, 0, 1) * (u > 0) * np.clip(v * h * L.k * .5 + .5, 0, 1) * np.clip((1 - v) * h * L.k * .5 + .5, 0, 1) * alpha * k
    sh = .5 + .5 * np.cos(uc * 5.2 - ph * 2 + .9) * .8 + .25 * np.cos(uc * 9 - ph * 3 + 1.6)
    col = CRIM * .55 + (RED * .62 + CRIM * .2) * np.clip(sh, 0, 1.2)[..., None]
    trim = np.exp(-(((lim - u) * w - 3.2) / 1.5) ** 2) + np.exp(-((np.minimum(v, 1 - v) * h - 3.0) / 1.2) ** 2)
    c = np.hypot((u - .40) * w, (v - .5) * h)
    claw = sum(np.exp(-(((u - .40) * w - q * 5 - (v - .5) * h * .22) / 1.5) ** 2) * (np.abs((v - .5) * h) < 10 - abs(q) * 2) for q in (-1, 0, 1))
    g = np.clip(trim + np.exp(-((c - 14.5) / 1.3) ** 2) + claw, 0, 1) * (u < lim)
    col = col * (1 - g[..., None]) + GILT * (.45 + .9 * np.clip(sh, 0, 1.2))[..., None] * g[..., None]
    cover3(L, sl, a, col)
    L.light[sl] += heat((g * .22 * sh + np.clip(sh, 0, 1) ** 6 * .10) * a, FLAME)
    cover3(L, sl, pole, GILT * (.30 + 1.1 * np.clip(1 - np.abs(X - x + .6) / 1.6, 0, 1))[..., None])
    q = np.clip(1 - np.abs(X - x) / (3.6 * np.clip((Y - top + 25) / 9, 0, 1) * np.clip((top - 8 - Y) / 6, 0, 1) + 1e-3), 0, 1)
    cover3(L, sl, np.clip(q * 5, 0, 1) * (Y > top - 25) * (Y < top - 8) * alpha * k, GILT * (.6 + 1.4 * q)[..., None])


def mallet(L, x0, y0, x1, y1, r, e, t):
    """a mallet: a dark haft with a ball of fire for a head at (x1, y1)"""
    d = np.hypot(L.X - x1, L.Y - y1)
    L.cover(L.poly(kit_line(x0, y0, x1, y1, 2.4)) * min(1, e), LACQ * .8)
    n = sample('ridge', (L.X - x1) / 40, (L.Y - y1) / 40 - t * 2, 4)
    L.cover(np.clip((r - d) * L.k * .5 + .5, 0, 1) * min(1, e), CRIM + FIRE * .3)
    L.add(heat((np.exp(-(d / r) ** 4) * (.8 + 1.6 * n) + np.exp(-(d / (r * 1.8)) ** 2) * .5) * e, FLAME))


def kit_line(x0, y0, x1, y1, w):
    d = np.array([x1 - x0, y1 - y0], np.float32)
    n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * w / 2
    return np.array([[x0, y0] + n, [x1, y1] + n, [x1, y1] - n, [x0, y0] - n])


def swing(t, b):
    """0 = drawn back, 1 = on the skin"""
    return clamp((t - b + .11) / .11) ** 3 * (t <= b) + (1 - smooth(prog(t, b, b + .16))) * (t > b)


def call(ts, px=1.5):
    """origin = his feet, t = 0 when he begins to move"""
    w, h, ox, oy = 470, 260, 235, 200
    db = Debris(30, 5, (50, 190), (1.4, 4.2), spread=120, grav=460, born=(BEAT, BEAT + .03))
    sp = Spray(120, 6, (120, 460), (.16, .46), born=(BEAT, BEAT + .03), grav=240)
    r = random.Random(5)
    mot = [(r.uniform(-110, 110), r.uniform(-120, 0), r.uniform(30, 90), r.uniform(.1, .9), r.uniform(.25, .5), r.uniform(.7, 1.6)) for _ in range(90)]

    def feed(f, t):
        if t < .16:                                                           # it comes up out of fire
            m = np.exp(-(((f.X - DX) / 62) ** 2 + ((f.Y + 6) / 9) ** 2)) * sstep(.4, .8, sample('fine', f.X / 90 + t * 2, f.Y / 60, 7))
            f.splat(m, .03, 1.2, None, -150)
        if .74 < t < 1.0:
            m = np.exp(-((np.hypot(f.X - DX, (f.Y - DY)) - 40 * (1 - prog(t, .74, 1.0) * .5)) / 9) ** 2) * sstep(.45, .8, sample('fine', f.X / 60, f.Y / 60 + t, 7))
            f.splat(m * .6, .03, 1.1, None, -60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=560, cool=4.6, fade=2.6, churn=900, swirl=12), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        b1, b2 = (math.exp(-((t - b) / .05) ** 2) if t > b - .02 else 0 for b in (BEAT, BEAT2))
        ring = max(math.exp(-(t - BEAT) * 7) if t > BEAT else 0, .6 * math.exp(-(t - BEAT2) * 8) if t > BEAT2 else 0)
        up = 1 - (1 - clamp(t / .17)) ** 3
        rise = 150 * (1 - up) + 2.2 * ring * math.sin(t * 90)
        gone = smooth(prog(t, .76, 1.10))
        burnt = lambda X, Y: np.clip((4 - Y) * L.k * .4 + .5, 0, 1) * (1.0 if gone <= 0 else sstep(gone * 1.3 - .12, gone * 1.3 + .04, sample('fine', X / 90, Y / 90, 5) * .7 + .3 * np.clip(-Y / 140, 0, 1)))
        out = 1 - gone
        B.add((np.exp(-(((B.X - DX) / 100) ** 2 + ((B.Y - DY) / 74) ** 2)) * (.22 * up * out + .35 * b1))[..., None] * RED)
        rays(B, DX, DY, 190, 1.15 * b1 + .5 * b2 + .14 * up * out, t, FLAME, 4, inner=.24)
        cracks(B, 0, 2, 96, out3(clamp((t - BEAT) / .12)) if t > BEAT else 0, .9 * out, FLAME, 7, 11, dark=out)
        if t < BEAT + .034:                                                    # later the banners belong to the guard
            for s in (-1, 1):
                banner(B, DX - 5 + s * 80, -128 + 150 * (1 - up), 74, 46, t - BEAT + LOOP, s, 1, s, lambda X, Y: np.clip((3 - Y) * L.k * .4 + .5, 0, 1))
        smoke(B, fl, COAL, CRIM * .5, .7)
        frame(B, rise, burnt, ring)
        drum(B, DX, DY + rise, R * (1 + .03 * ring), t, ring, .35 + 1.3 * ring, burnt)
        fire(B, fl, FLAME, 1.0, t, 1.6, body=COAL)
        for b, s in ((BEAT, -1), (BEAT, 1), (BEAT2, 1)):                       # the mallets
            k = swing(t, b)
            a = clamp((t - b + .15) / .05) * (1 - prog(t, b + .10, b + .20))
            if a > 0:
                x1, y1 = DX + s * (74 - 60 * k), DY - 44 + 42 * k
                mallet(B, DX + s * 70, DY + 34 - 8 * k, x1, y1, 8.5, a * (1 + 1.2 * (t > b) * math.exp(-(t - b) * 30)), t)
        flare(B, DX, DY, 150, 1.5 * b1 + .7 * b2, FLAME, (0, math.pi / 2))
        for b, g in ((BEAT, 1.0), (BEAT + .07, .6), (BEAT2, .55)):             # what everybody hears
            z = clamp((t - b) / .42)
            if 0 < z < 1:
                shock(B, 0, 2, 26 + 176 * out3(z), 20 * (1 - z) + 2, 1.6 * g * (1 - z) ** 1.3, t, FLAME, .34, 3)
                q = np.hypot(L.X - DX, L.Y - DY)
                rr = 30 + 118 * out3(z)
                n = sample('ridge', np.arctan2(L.Y - DY, L.X - DX) / TAU * 3, q / 200 - t, 5)
                L.add(heat((np.exp(-((q - rr) / (4.5 * (1 - z) + 1)) ** 2) * (.3 + 1.2 * n) * .9 * g * (1 - z) ** 1.4) * sstep(12, -10, L.Y), FLAME))
        kit.rocks(L, db.at(t, 0, 0, 6, fade=(.8, 1.05)), .5, FIRE * 1.4, (0, -6, 30), albedo=(.12, .08, .07))
        sparks(L, sp.at(t, DX, DY, floor=10), FLAME, 2.2)
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 6 * math.sin(z * 5 + x)) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z), FLAME))
        yield B, L


def guard(ts, px=1.5):
    """while he stands guard: the two banners, and embers walking round him. Loops"""
    r = random.Random(9)
    emb = [(r.uniform(0, TAU), r.uniform(.84, 1.08), r.randint(1, 2), r.uniform(0, 1), r.uniform(18, 60), r.uniform(.8, 1.7)) for _ in range(46)]
    for t in ts:
        B, L = HD(300, 190, 150, 164, px), HD(300, 190, 150, 164, px)
        u = t / LOOP
        rho, th = np.hypot(B.X, B.Y / .34), np.arctan2(B.Y / .34, B.X) / TAU
        n = sample('ridge', th * 3 - u, rho / 170 + .2, 5)
        ring = np.exp(-((rho - 64) / 2.2) ** 2) * (.25 + 1.3 * n) + np.exp(-np.clip(64 - rho, 0, 99) / 15) * (rho < 64) * n ** 2 * .55
        front = B.Y > 0
        for A, side in ((B, ~front), (L, front)):
            A.add(heat(ring * side * .9, FLAME))
        for s in (-1, 1):
            banner(B, DX - 5 + s * 80, -128, 74, 46, t, s, 1, s)
            B.add(heat(np.exp(-(((B.X - DX + 5 - s * 80) / 12) ** 2 + (B.Y / 3) ** 2)) * .7, FLAME))
        for a, k, w, ph, hgt, s in emb:
            z = (u + ph) % 1
            b = a + TAU * u * 0 + z * 1.4
            x, y = math.cos(b) * 64 * k, math.sin(b) * 64 * k * .34
            A = L if math.sin(b) > 0 else B
            A.add(heat(np.exp(-(((A.X - x) ** 2 + (A.Y - y + hgt * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z), FLAME))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'yuezheng-s1-call': dict(fn=call, ts=S(0, 35 * F), ms=1000 / 30, split=True),
    'yuezheng-s1-guard': dict(fn=guard, ts=[LOOP * i / 32 for i in range(32)], ms=50, split=True),
}
