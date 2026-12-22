"""Sylvara S2 Verdant Snare — a thorn lash, then living vines knot around the target, flower while it is held and scatter petals."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, clamp, cracks, curve, flare, from_height, heat, hexc, out3, prog, rays, relit, sample, shape, shock, smooth, sparks, sstep, tube)

BARK, LEAF, LIT, SAP, PALE = hexc('2c5a22'), hexc('3f9a2c'), hexc('a6f04a'), hexc('d8ff70'), hexc('fbffe0')
ROSE, PINK, WINE, GOLD = hexc('ff3563'), hexc('ff96a8'), hexc('7a0e2c'), hexc('ffd45e')
GLOW = [(0, LEAF * 0), (.12, LEAF * .45), (.4, LEAF * .6 + LIT * .25), (.8, LIT * 1.3), (1.4, SAP * 2.6), (2.6, PALE * 5), (4, PALE * 8)]
BLUSH = [(0, ROSE * 0), (.3, ROSE * .5), (.9, PINK * 1.6), (2, PALE * 5)]
AMB = np.array([.95, 1.05, .85], np.float32)
LOOP = TAU / 5
F = 1 / 30


class HD(kit.HD):
    burn = (.12, .14, .04)


# control points around the target's feet (0, 0), y up is negative; width, behind the target?, when it starts
VINES = [
    ([(-56, 12), (-66, -26), (-34, -56), (12, -46), (36, -20), (14, -2)], 8.6, False, 0),
    ([(50, 14), (60, -32), (28, -72), (-16, -62), (-36, -34), (-10, -16)], 8.0, False, .05),
    ([(18, 18), (44, -6), (22, -30), (-18, -26), (-38, -50), (-12, -84)], 6.6, False, .10),
    ([(-28, -8), (-54, -44), (-28, -92), (12, -98), (34, -78)], 7.6, True, .02),
    ([(36, -10), (44, -58), (18, -102), (-16, -112), (-34, -92)], 7.0, True, .07),
    ([(0, -12), (-14, -64), (6, -106), (34, -114)], 6.0, True, .12),
]
BLOOMS = [(-40, -50, 17.5, .00), (32, -68, 20, .08), (-8, -92, 15.5, .16), (18, -28, 14, .22), (-24, -16, 12, .28), (46, -30, 11.5, .33), (-46, -84, 11, .30)]


_S = {}


def petal():
    if 'p' not in _S:
        y, x = np.mgrid[0:120, 0:120].astype(np.float32)
        u, v = x / 119, (y - 59.5) / 59.5
        w = .82 * np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** .72), 0, 1) ** .62 * (1 - .12 * np.exp(-((u - .98) / .05) ** 2))
        A = np.clip((w - np.abs(v)) * 40, 0, 1) * (u > .02)
        q = np.abs(v) / np.maximum(w, .05)
        h = 26 * (1 - q ** 2) * u + 30 * u ** 2 - 16 * sstep(.75, 1, u) * u - 5 * np.exp(-(v / .05) ** 2) * (1 - u) + 2.5 * np.cos(v * 22 + u * 3) * u
        _S['p'] = from_height(kit.cv2.GaussianBlur(h, (0, 0), 1.2)), A
        w = .52 * np.sin(np.pi * np.clip(u, 0, 1) ** .85) ** 1.0
        A = np.clip((w - np.abs(v)) * 40, 0, 1)
        vein = np.abs(np.mod(u * 7 - np.abs(v) * 4.5, 1) - .5)
        h = 20 * np.abs(v) + 14 * np.sin(np.pi * u) - 4 * np.exp(-(v / .035) ** 2) - 2.4 * np.exp(-(vein / .10) ** 2)
        _S['l'] = from_height(kit.cv2.GaussianBlur(h, (0, 0), 1.0)), A
    return _S['p']


def leafy():
    petal()
    return _S['l']


def soft(col, key, glow=0.0, trans=.5):
    """thin plant matter: light also comes through it"""
    def f(n, X, Y):
        lam = np.clip(-n[..., 0] * .38 + n[..., 2] * .62 - n[..., 1] * .62, 0, 1)[..., None]
        back = np.clip(n[..., 0] * .3 - n[..., 2] * .7, 0, 1)[..., None]
        r = (np.clip(1 + n[..., 1], 0, 1) ** 2)[..., None]
        return (col * (.16 + 1.05 * lam ** 1.3) * AMB + col * back * trans * key + r * key * .10 + (lam ** 10) * .25).astype(np.float32), (glow * col * (.4 + r) if glow else None)
    return f


def leaf(L, x, y, s, a, dead, fl):
    N, A = leafy()
    c = LEAF * (1 - dead) * 1.05 + hexc('6b5320') * dead
    relit(L, N, A, x + math.cos(a) * s * .5, y + math.sin(a) * s * .5, s / 120, a, soft(c, LIT * (1 - dead), 0, .7), 1, sx=1, flip=False)


def flower(L, x, y, r, u, rot, t, glow=0.0):
    if u <= .02:
        return
    N, A = petal()
    s = r * (out3(u) * 1.06 if u < 1 else 1)
    L.add((np.exp(-(((L.X - x) / (r * 1.7)) ** 2 + ((L.Y - y) / (r * 1.7)) ** 2)) * (.04 + .16 * glow))[..., None] * ROSE)
    L.cover(np.exp(-(((L.X - x) / (s * .9)) ** 2 + ((L.Y - y - 1.5) / (s * .8)) ** 2) * 1.4), WINE * .2, .55)
    for ring, (n, k, col) in enumerate(((6, 1.0, ROSE * .80 + WINE * .1), (6, .76, ROSE * .95), (5, .54, ROSE * .5 + PINK * .55), (4, .34, PINK * 1.05))):
        op = clamp(u * 1.6 - ring * .15)
        if op <= 0:
            continue
        for i in range(n):
            a = rot + TAU * i / n + ring * .55 + .03 * math.sin(t * 5 + i)
            ln = s * k * (.35 + .65 * op)
            relit(L, N, A, x + math.cos(a) * ln * .52, y + math.sin(a) * ln * .46, ln / 120, math.atan2(math.sin(a) * .88, math.cos(a)), soft(col, PINK, .10 + glow * .6, .6))
    d = np.hypot(L.X - x, (L.Y - y) / .9) / (s * .17)
    L.cover(sstep(1.1, .8, d), GOLD * .8, clamp(u * 2 - .6))
    L.add(heat(np.exp(-d ** 2) * (.7 + 1.2 * glow) * clamp(u * 2 - .6), [(0, GOLD * 0), (1, GOLD * 2.2), (2, PALE * 5)]))


def vine(L, pts, w0, u, seed, t, wither, sway, key):
    """grown fraction u; thorns, leaves and a second strand twisted around it"""
    n = 90
    full = curve(pts, n)
    m = max(4, int(n * u))
    p = full[:m].copy()
    k = np.linspace(0, 1, n)[:m]
    p[:, 0] += np.sin(k * 6 + sway) * 1.7 * k
    p[:, 1] += np.cos(k * 5 + sway) * 1.1 * k
    tip = np.clip((k[-1] - k) * 5, 0, 1) ** .7
    w = w0 / 2 * np.clip(k * 9 + .4, 0, 1) * (1 - .60 * k) * np.maximum(tip, .04) * (1 - .55 * wither)
    d = np.gradient(p, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    col = BARK * (1 - wither) + hexc('4b3a1c') * wither
    lit = LIT * (1.0 - .9 * wither)
    rng = random.Random(seed)
    th = []
    for i in range(4, m - 3, 5):
        s = 1 if (i // 5) % 2 else -1
        ln = (w[i] * 1.5 + 4.2) * rng.uniform(.8, 1.25)
        b = p[i] + nn[i] * s * w[i] * .6
        q = np.linspace(0, 1, 9)[:, None]
        th.append((b + nn[i] * s * ln * q + d[i] * ln * .75 * q ** 1.7, (1.7 + w[i] * .16) * (1 - q[:, 0]) ** .8 + .05))
    for q, ww in th:
        tube(L, q, ww, hexc('c9d98a') * (1 - wither) + hexc('6b5a30') * wither, key, (0, -30), AMB, seed, .2, .8)
    for i in range(9, m - 5, 13):                                                  # leaves behind the stem
        s = 1 if rng.random() < .5 else -1
        g = clamp((u * n - i) / 14)
        a = math.atan2(*(nn[i] * s * .9 + d[i] * .8)[::-1]) + .10 * math.sin(sway + i) + 1.0 * wither
        leaf(L, p[i][0], p[i][1], 17 * g * rng.uniform(.75, 1.15) * (1 - .35 * wither), a, wither, False)
    tube(L, p, w, col, key, (0, -30), AMB, seed + 1, 1.2, .35, rim=lit * .55)
    tw = np.sin(k * 30 + seed) * w * .75
    ft = np.cos(k * 30 + seed)
    tube(L, p + nn * tw[:, None], np.maximum(w * .34 * np.clip(ft * 2 + .6, 0, 1), .02), col * 1.35, key, (0, -30), AMB, seed + 5, .8, .5, rim=lit * .4)
    return p, k


def ground(L, t, e, wither, burst):
    rho = np.hypot(L.X, L.Y / .34)
    n = sample('fine', L.X / 160, L.Y / 52, 3)
    br = .5 + .5 * math.sin(t * 5)
    L.cover(np.exp(-(rho / 66) ** 2) * (.5 + .5 * n) * e, hexc('0b1406'), .62 * (1 - wither))
    L.add((np.exp(-(rho / 92) ** 2) * (.26 + .10 * br + 1.1 * burst) * e * (1 - wither) * (.35 + .95 * n))[..., None] * LIT)
    cracks(L, 0, 0, 86 * max(e, .01), 1.0 * e, (.45 + .25 * br + 1.3 * burst) * (1 - wither), GLOW, 9, 9, width=2.4, dark=e * (1 - wither))


def draw(L, t, front, end, whip, lash_only=False):
    """t = seconds after the arrow lands, end = when the root ends; every held motion repeats after LOOP"""
    wither = smooth(prog(t, end - .02, end + .30))
    gone = prog(t, end + .10, end + .52)
    key = LIT * (.9 + .25 * math.sin(t * 5)) * (1 - wither) + SAP * 1.6 * math.exp(-t * 5)
    if not front:
        ground(L, t, out3(clamp(t / .16)), max(wither, gone), math.exp(-t * 7))
    if gone < 1:
        A = HD(L.w, L.h, L.ox, L.oy, L.px)
        for i, (pts, w, back, lag) in enumerate(VINES):
            if back == front:
                continue
            u = out3(prog(t, .10 + lag, .50 + lag))
            if u > .03:
                vine(A, pts, w, u, i + 3, t, wither, t * 5 + i * 1.3, key)
        if front:
            for i, (x, y, r, lag) in enumerate(BLOOMS):
                u = prog(t, .50 + lag, .82 + lag)
                g = .10 + .07 * math.sin(t * 5 + i)
                if u > 0 and t < end + .04:
                    flower(A, x + 1.2 * math.sin(t * 5 + i), y, r, u, i * .9, t, g + .8 * math.sin(math.pi * clamp(u)) * (u < 1))
        m = 1.0
        if gone > 0:
            m = sstep(gone * 1.2 - .1, gone * 1.2 + .06, sample('fine', L.X / 120, L.Y / 120, 6))
        L.cover(A.a * m, np.where(A.a[..., None] > .01, A.c / np.maximum(A.a[..., None], .01), 0))
        L.add(A.light * (m[..., None] if gone > 0 else 1))
    if front:
        it = []
        rng = random.Random(8)
        for i in range(34):                                                       # spores: whole turns per loop, so they repeat too
            a0, r0, ph, per = rng.uniform(0, TAU), rng.uniform(20, 74), rng.random(), rng.choice((1, 1, 2))
            u = (t / LOOP * per + ph) % 1
            if t < .25 + ph * .3:
                continue
            x, y = math.cos(a0 + 1.2 * u) * r0, -4 - 118 * u + math.sin(a0 + 1.2 * u) * r0 * .3
            e = math.sin(math.pi * u) * (1 - gone) * (1 - wither * .6)
            it.append((x, y + 1.6, x, y, rng.uniform(.5, 1.0), .85 * e))
        sparks(L, it, GLOW, 1.7)


def petals(L, t, end):
    """the flowers let go: petals on a turning gust"""
    v = t - end
    if v <= 0:
        return
    N, A = petal()
    rng = random.Random(6)
    for i, (x, y, r, _) in enumerate(BLOOMS):
        c = 1 - prog(v, 0, .16)
        if c > 0:
            rays(L, x, y, r * 2.6, .55 * c ** 1.5, t, BLUSH, 3 + i, 1)
        for j in range(12):
            a, sp, sz, bo, ph, w = rng.uniform(-math.pi, .3), rng.uniform(50, 210), rng.uniform(6, 11), rng.uniform(0, .05), rng.uniform(0, 6), rng.uniform(-9, 9)
            s = v - bo
            al = 1 - smooth(prog(s, .42, .80))
            if s <= 0 or al <= 0:
                continue
            d = sp * (1 - math.exp(-s * 3.2)) / 3.2 * 1.6
            X = x + math.cos(a) * d + 46 * s * s + 7 * math.sin(s * 9 + ph)
            Y = y + math.sin(a) * d * .85 + 42 * s * s + 5 * math.cos(s * 7 + ph)
            relit(L, N, A, X, Y, sz / 120, ph + w * s, soft(ROSE * .9 if j % 3 else PINK, PINK, .16, .7), al, sx=.35 + .65 * abs(math.cos(ph + s * 8)))


def knot(front, T0, end=99.0):
    def fn(ts, px=2.0):
        """origin = the target's feet"""
        for t in ts:
            L = HD(360, 260, 170, 205, px)
            draw(L, t, front, end, False)
            if front and end < 90:
                petals(L, t, end)
            yield L
    return fn


def lash(ts, px=2.0):
    """origin = the target's feet: a thorn whip comes over from the caster's side, cracks on the ground and is dragged back"""
    sp = Spray(130, 5, (110, 420), (.18, .46), a=(math.pi * .95, math.pi * 2.05), born=(.09, .13), grav=260)
    st = kit.Debris(24, 7, (90, 270), (2.4, 6), a=(-math.pi + .2, -.2), spread=26, born=(.09, .12))
    for t in ts:
        L = HD(400, 290, 235, 215, px)
        g, back = out3(prog(t, 0, .13)), smooth(prog(t, .24, .48))
        full = curve([(-190, 4), (-172, -78), (-112, -138), (-38, -108), (4, -46), (12, 0)], 110)
        a0, a1 = int(110 * .85 * back), max(5, int(110 * g))
        q = t - .10
        if a1 - a0 > 6 and back < 1:
            p = full[a0:a1].copy()
            k = np.linspace(0, 1, len(p))
            p[:, 1] += 8 * np.sin(k * 9 - t * 38) * k * (1 - g) + 16 * back * k
            # the sweep of the lash
            ok, u, d = L.path(p, 46)
            tail = np.exp(-np.clip(d, 0, 99) / 15) * (d > 0) + np.exp(np.minimum(d, 0) / 3) * (d <= 0)
            z = sample('ridge', u * .9 - t * 2, d / 90, 4)
            L.add(heat(ok * tail * (.2 + 1.5 * z ** 1.5) * u ** 1.5 * (1 - prog(t, .10, .26)) * 1.3, GLOW))
            A = HD(L.w, L.h, L.ox, L.oy, px)
            vine(A, [tuple(v) for v in p[np.linspace(0, len(p) - 1, 9).astype(int)]], 12, 1, 21, t, 0, t * 30, LIT * 1.4 + SAP * math.exp(-abs(q) * 14))
            f = 1 - smooth(prog(t, .34, .48))
            L.cover(A.a * f, np.where(A.a[..., None] > .01, A.c / np.maximum(A.a[..., None], .01), 0))
            L.add(A.light * f)
        if q > 0:
            c = 1 - prog(q, 0, .18)
            hit = math.exp(-q * 7)
            L.add((np.exp(-((L.X / 95) ** 2 + ((L.Y + 6) / 42) ** 2) * 1.6) * .8 * hit)[..., None] * LIT)
            z = clamp(q / .32)
            if z < 1:
                shock(L, 4, 0, 16 + 92 * out3(z), 18 * (1 - z) + 3, 1.7 * (1 - z) ** 1.5, t, GLOW, seed=5)
            rays(L, 6, -6, 108, 1.2 * c ** 1.5, t, GLOW, 9, .75)
            flare(L, 6, -8, 130, 2.2 * c ** 2, GLOW, (0, math.pi / 2))
            kit.rocks(L, st.at(t, 6, -2, 5, (.32, .46)), np.array([.8, .8, .6]), LIT * (1.8 * hit + .3), (0, -8, 10), rim=LIT * hit, albedo=(.16, .12, .07))
            sparks(L, sp.at(t, 6, -4, 20), GLOW)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
ST = LOOP / 25
JOBS = {
    'sylvara-s2-whip': dict(fn=lash, ts=S(0, .48), ms=1000 / 30),
    'sylvara-s2-vine-in-back': dict(fn=knot(False, 0), ts=S(0, LOOP, ST), ms=ST * 1000),
    'sylvara-s2-vine-in-front': dict(fn=knot(True, 0), ts=S(0, LOOP, ST), ms=ST * 1000),
    'sylvara-s2-vine-back': dict(fn=knot(False, LOOP), ts=S(LOOP, 2 * LOOP, ST), ms=ST * 1000),
    'sylvara-s2-vine-front': dict(fn=knot(True, LOOP), ts=S(LOOP, 2 * LOOP, ST), ms=ST * 1000),
    'sylvara-s2-vine-out-back': dict(fn=knot(False, 0, 2 * LOOP), ts=S(2 * LOOP, 2 * LOOP + 16 * F), ms=1000 / 30),
    'sylvara-s2-vine-out-front': dict(fn=knot(True, 0, 2 * LOOP), ts=S(2 * LOOP, 2 * LOOP + 26 * F), ms=1000 / 30),
}
