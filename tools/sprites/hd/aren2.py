"""Aren S2 Battle Spirit — seven golden swords rise behind him, open like a crown and burn away into
small golden motes round him, which is all that stays while the spirit lasts (user 2026-12-22: no floating swords, a small aura). The swords come from Blender (b_relics.py)."""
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


LOOP = 3.2


def aura(ts, px=2.0):
    """the spirit itself, for as long as it lasts (user 2026-12-22: small, just golden motes round him): a thin glow close to the body and
    gold dust that circles him as it climbs. back = the glow and the dust behind him, front = the dust before him"""
    rng = random.Random(11)
    dust = [(rng.uniform(0, TAU), rng.uniform(17, 27), rng.uniform(4, 48), rng.uniform(30, 58), rng.random(), rng.choice((1, 1, 2)), rng.choice((-1, 1, 1)) * rng.uniform(.5, .9), rng.choice((.62, .7, .8, .9, 1.05, 1.25))) for _ in range(64)]
    glints = [(rng.uniform(0, TAU), rng.uniform(16, 25), rng.uniform(-34, 36), (i + .5) / 6) for i in range(6)]
    for t in ts:
        B, L = HD(120, 140, 60, 80, px), HD(120, 140, 60, 80, px)
        u = t / LOOP
        br = 1 + .12 * math.sin(u * TAU * 2)
        g = np.exp(-(np.abs(B.X / 24) ** 2 + np.abs((B.Y - 4) / 42) ** 2.4))
        n = sample('cloud', B.X / 80, B.Y / 120 + 2 * u, 3)
        B.cover(g, RUST * .4 + AMBER * .45, .20 * br)                         # holds the gold on bright grass
        B.add((g * (.17 + .07 * n) * br)[..., None] * (GOLD * .7 + AMBER * .3))
        for a, r, y, up, ph, k, turn, s in dust:
            q = (ph + u * k) % 1
            an = a + turn * q * TAU * .8
            C = L if math.sin(an) > 0 else B
            x, y1 = math.cos(an) * r * (1 - .25 * q), y - up * q - 3 * math.sin(an)
            e = math.sin(math.pi * q) ** .7 * (.72 + .28 * math.sin(ph * 40 + u * k * TAU * 5))
            e *= .62 if C is L and abs(x) < 13 else 1                         # keep his face and chest clear
            m = np.exp(-((C.X - x) ** 2 + (C.Y - y1) ** 2) / (1.15 * s) ** 2)
            C.cover(np.exp(-((C.X - x) ** 2 + (C.Y - y1) ** 2) / (2.0 * s + .5) ** 2), RUST * .7 + AMBER * .35, .62 * e)
            C.add(heat(m * 2.5 * e, SOUL))
        for a, r, y, ph in glints:                                            # now and then one catches the light
            q = ((u - ph) % 1) / .16
            if q < 1:
                C = L if math.sin(a) > 0 else B
                flare(C, math.cos(a) * r, y - 5 * q, 15, 1.5 * math.sin(math.pi * q), SOUL, (0, math.pi / 2))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-s2-swords': dict(fn=rise, ts=S(0, 33 * F), ms=1000 / 30),
    'aren-s2-flash': dict(fn=flash, ts=S(0, 27 * F), ms=1000 / 30),
    'aren-s2-aura': dict(fn=aura, ts=[i * LOOP / 64 for i in range(64)], ms=50, split=True),
}
