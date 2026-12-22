"""Aren S2 Battle Spirit — seven golden swords rise behind him, open like a crown and burn away into
a golden aura, which is all that stays while the spirit lasts (user 2026-12-22: no floating swords). The swords come from Blender (b_relics.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, smooth, sparks, sstep)

INK, RUST, AMBER, GOLD, PALE = hexc('150a02'), hexc('7a3e08'), hexc('ff9a1c'), hexc('ffd35c'), hexc('fff7dc')
SOUL = [(0, RUST * 0), (.12, RUST * .5), (.4, AMBER * .28 + GOLD * .30), (.8, AMBER * .35 + GOLD * 1.1), (1.4, GOLD * 2.7), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30


class HD(kit.HD):
    burn = (.14, .13, .06)


FAN = [(-1.18, 82), (-.80, 94), (-.40, 104), (0, 112), (.40, 104), (.80, 94), (1.18, 82)]
MID = -26                                                                   # the swords turn about his back


BOX = (320, 310, 160, 205)


def fan(t):
    """the seven swords, shared with the Blender scene: [(hilt x, y, length, angle off the vertical, roll about its own axis)], outermost first"""
    up = out3(clamp(t / .16))
    o = clamp((t - .12) / .24)
    op = 1 - (1 - o) ** 3 * math.cos(o * 5.5)                                 # swings open past its mark and back
    lift = 26 * smooth(prog(t, .66, 1.05))
    out = []
    for i in (0, 6, 1, 5, 2, 4, 3):
        a, ln = FAN[i]
        a2, r = a * op, 26 * op + lift
        out.append((math.sin(a2) * r, MID - math.cos(a2) * r + 62 * (1 - up) + 12 * (1 - op), ln, a2, (i - 3) * .16 + 5.5 * (1 - out3(clamp(t / .42)))))
    return out


def rise(ts, px=2.0):
    """behind him; origin = his middle, feet 49 px lower"""
    ash = Spray(120, 12, (20, 120), (.25, .55), a=(-math.pi, 0), born=(.66, .92), spread=(4, 4), grav=-150, size=(.4, 1.2))
    rng = random.Random(3)
    along = [(rng.randrange(7), rng.random()) for _ in range(120)]
    for t in ts:
        L = HD(*BOX, px)
        o = clamp((t - .12) / .24)
        op = 1 - (1 - o) ** 3 * math.cos(o * 5.5)
        away = prog(t, .62, 1.04)
        sh = smooth(away)
        e = 1.0 + 1.6 * math.exp(-((t - .16) / .07) ** 2) + 1.1 * math.exp(-((t - .40) / .08) ** 2)
        L.add((np.exp(-((L.X / 100) ** 2 + ((L.Y + 45) / 100) ** 2) * 1.4) * (.02 + .06 * e) * (1 - sh))[..., None] * GOLD)
        v = L.X / (20 - 9 * o) * (1 + .25 * np.sin(L.Y / 22 - t * 30))        # a shaft of light he stands in
        m = np.exp(-v ** 2) * sstep(-200, -90, L.Y) * sstep(56, 34, L.Y)
        L.add(heat(m * 1.0 * (1 - prog(t, .08, .42)) * (.5 + .9 * sample('ridge', L.X / 60, L.Y / 200 + t * 2.5, 3)), SOUL))
        rays(L, 0, MID, 150, (.3 + 1.2 * math.exp(-((t - .40) / .10) ** 2)) * op * (1 - sh), t, SOUL, 5, inner=.55, n=1.0)
        F_ = fan(t)
        st = L.streaks([(x + math.sin(a) * ln * .22, y - math.cos(a) * ln * .22, x + math.sin(a) * ln * .97, y - math.cos(a) * ln * .97, 7, .5) for x, y, ln, a, _ in F_])
        L.add(heat(L.blur(st, 3.5) * .55 * e * (1 - sh), SOUL))               # each blade in its own light
        rho = np.hypot(L.X, L.Y - MID) / 175
        k = 1.35 * (1 - away) - rho * .75 - .35 * sample('fine', L.X / 90, L.Y / 90 + t, 4) + .02          # burnt away from the points down
        before = L.a.copy()
        blend.lay(L, 'aren-swords', t, smooth(clamp(t / .07)), .74, mask=None if away <= 0 else sstep(-.03, .05, k))
        if away > 0:
            L.add(heat(np.exp(-((k - .01) / .05) ** 2) * np.clip(L.a - before, 0, 1) * 3.0, SOUL))
        for i, (x, y, ln, a, _) in enumerate(F_):                             # a glint runs up every blade
            u = (t - .34 - .035 * abs(i - 6) * .5) / .20
            if 0 < u < 1:
                flare(L, x + math.sin(a) * ln * (.22 + .78 * u), y - math.cos(a) * ln * (.22 + .78 * u), 34, 1.5 * math.sin(math.pi * u), SOUL, (a, a + math.pi / 2))
        it = []
        for q, (n, u) in zip(ash.at(t), along):
            x, y, ln, a, _ = F_[n]
            dx, dy = x + math.sin(a) * ln * (.2 + .8 * u), y - math.cos(a) * ln * (.2 + .8 * u)
            it.append((q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy, *q[4:]))
        sparks(L, it, SOUL, 2.4)
        yield L


def flash(ts, px=2.0):
    """in front of him: the raised sword catches the light, embers go up"""
    sp = Spray(90, 6, (60, 300), (.35, .85), a=(-math.pi * .95, -math.pi * .05), spread=(34, 6), grav=-40, size=(.4, 1.1), born=(0, .25))
    for t in ts:
        L = HD(230, 290, 115, 195, px)
        for d, g in ((0, 1.6), (.36, 1.3)):
            c = math.exp(-((t - d - .05) / .05) ** 2)
            flare(L, 26, -84, 130, 1.5 * g * c, SOUL, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 40), SOUL, 2.4)
        yield L


LOOP = 2.4


def tongues(L, items, u):
    """curved flames, each living its own life, seamless over the loop: the brightest wins. items = (x, y, lean, height, width, phase, lives per loop)"""
    m = np.zeros_like(L.X)
    for x, y, lean, h, w, ph, k in items:
        q = (ph + u * k) % 1
        hh = h * (.35 + .75 * math.sin(math.pi * q) ** .8)
        yy = y - 26 * q
        up = (yy - L.Y) / hh                                                  # 0 at its root, 1 at its point
        c = np.clip(up, 0, 1)
        dx = L.X - x * (1 - .10 * q) - lean * (np.sin(c * 2.2) * 1.1 - .5 * c) - 3.2 * np.sin(up * 4.2 - q * 8 + ph * 6) * c
        f = np.exp(-np.abs(dx / (w * np.clip(1 - up, .02, 1) ** .75 * np.clip(up * 3.2 + .55, .1, 1) + .25)) ** 2.4) * sstep(-.30, .12, up) * np.clip(1 - up, 0, 1) ** .45
        m = np.maximum(m, f * math.sin(math.pi * q) ** .7)
    return m


def aura(ts, px=2.0):
    """the spirit itself, for as long as it lasts: golden fire that wraps him from the feet and streams off his shoulders. back = the fire, front = thin licks and embers"""
    rng = random.Random(5)
    p = [(rng.uniform(-30, 30), rng.uniform(-10, 50), rng.random(), rng.choice((1, 2)), rng.uniform(44, 92), rng.uniform(.3, .95), rng.uniform(0, TAU)) for _ in range(42)]
    side = [(0, 46), (19, 44), (24, 26), (25, 6), (23, -12), (14, -30), (0, -38)]                 # his outline: foot, hip, shoulder, crown
    ys, xs = np.array([q[1] for q in side], float), np.array([q[0] for q in side], float)

    def ring(n, r, h, w, s0):
        out = []
        for i in range(n):
            g, q = (-1) ** i, (i + rng.random()) / n
            y = 46 - 84 * q ** .85
            x = float(np.interp(-y, -ys, xs)) * r
            lean = 4 + 9 * (1 - abs(q - .45)) - 13 * max(0, q - .45) / .55           # out at the hips, home again over his crown
            out.append((g * x, y, g * lean * r, h * rng.uniform(.75, 1.25) * (.8 + .5 * q), w * rng.uniform(.8, 1.25), rng.random(), rng.choice((2, 3))))
        return out
    far, mid, near = ring(30, 1.18, 50, 10.5, 1), ring(26, .92, 40, 7.0, 2), ring(9, .95, 26, 3.6, 3)
    crown = lambda n, h, w: [((i - (n - 1) / 2) * 22 / n + rng.uniform(-2, 2), rng.uniform(-40, -14), rng.uniform(-3, 3), h * rng.uniform(.75, 1.2), w * rng.uniform(.8, 1.2), (i * .382 + .1) % 1, 2) for i in range(n)]
    far += crown(9, 62, 10.5)                                                  # these close the flame above his head
    mid += crown(8, 48, 7.0)
    near = [q for q in near if q[1] > 0]
    for t in ts:
        B, L = HD(190, 220, 95, 150, px), HD(190, 220, 95, 150, px)
        u = t / LOOP
        a = u * TAU
        br = 1 + .10 * math.sin(a * 2)
        B.add((np.exp(-((B.X / 46) ** 2 + ((B.Y - 2) / 66) ** 2) * 1.5) * .20 * br)[..., None] * GOLD)
        m = tongues(B, far, u)
        n = sample('cloud', B.X / 110, B.Y / 190 + 2 * u, 3)
        B.cover(sstep(.05, .7, m), RUST * .7 + AMBER * .20, .34)              # a warm body, so it holds on bright grass
        B.add(heat((m ** 1.5 * .42 + np.exp(-((m - .34) / .16) ** 2) * .30) * (.55 + .8 * n) * br, SOUL))
        m = tongues(B, mid, u)
        B.add(heat((m ** 1.3 * .95) * (.55 + .8 * n) * br, SOUL))
        L.add(heat(tongues(L, near, u) ** 1.4 * .85, SOUL))
        it = []
        for x, y, ph, k, v, s, b in p:
            q = (ph + u * k) % 1
            X, Y = x + 7 * math.sin(b + q * 7), y - v * q * 1.4
            it.append((X, Y, X + 1.2 * math.cos(b + q * 7), Y + 3.0, s, math.sin(math.pi * q) ** .8))
        sparks(L, it, SOUL, 2.2)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-s2-swords': dict(fn=rise, ts=S(0, 33 * F), ms=1000 / 30),
    'aren-s2-flash': dict(fn=flash, ts=S(0, 27 * F), ms=1000 / 30),
    'aren-s2-aura': dict(fn=aura, ts=[i * LOOP / 36 for i in range(36)], ms=LOOP * 1000 / 36, split=True),
}
