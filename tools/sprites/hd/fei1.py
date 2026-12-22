"""Fei S1 Swift Volley — each arrow turns into a jade swallow that dives on its own target. (draft)"""
import math
import random

import numpy as np

import kit
from extra import hoop
from fei2 import AMBER, CLOTH, DEEP, GOLD, INK, IVORY, JADE, MINT, SUN, WIND
from kit import (TAU, Spray, arc, blade, clamp, curve, flare, heat, out3, prog, rays, silk, smooth, sparks, tube)
from sketch import feather, needle

F = 1 / 40
TAIL = (DEEP * .8, JADE * .55 + MINT * .12, IVORY * .7, CLOTH[3])
SHAFT = (SUN * .35, SUN * .9, IVORY * .8)


class HD(kit.HD):
    burn = (.12, .14, .09)


def plume(base, tip, key, glow, t):
    """jade vane fading to ivory at the hem, the shaft alight"""
    def f(n, X, Y, s):
        d = np.hypot(X - key[0], Y - key[1])
        q = np.clip(d / 58, 0, 1)[..., None]
        up = np.clip(n[..., 2:3] * .6 + .55, 0, 1.2)
        c = (base * (1 - q) + tip * q) * up
        rim = np.clip(1 + n[..., 1:2], 0, 1) ** 2
        return c.astype(np.float32), heat((s * .9 + rim[..., 0] * .55 + .10) * glow, WIND)
    return f


def swallow(L, x, y, size, flap, t, glow=1.0, alpha=1.0, spread=1.0, bank=0.0):
    """flying toward +x; flap -1 (wings down) .. 1 (up)"""
    k = size
    R = lambda a, r: np.array([x + (math.cos(a) * r[0] - math.sin(a) * r[1]) * k, y + (math.sin(a) * r[0] + math.cos(a) * r[1]) * k])
    f = spread * (.86 + .24 * flap)                                           # a beat shows as the span opening and closing
    for s, dim in ((-1, .78), (1, 1.0)):                                      # far wing, near wing
        arm = curve([(9, 2 * s), (13, 13 * s * f), (8, 25 * s * f), (-3, 35 * s * f)], 40)
        todo = [(11 + 26 * q, 27 + 4 * q, .10 + .34 * q, 1.25) for q in np.linspace(0, 1, 7)]                 # secondaries: place on the arm, length, spread angle, tone
        todo += [(24 + 15 * q, 32 + 32 * q ** 1.2, .50 + .62 * q, 1.0) for q in np.linspace(0, 1, 7)]         # primaries sweep to a point
        for at, ln, a, tone in todo:
            p = arm[int(min(39, at))]
            ang = math.pi - s * a * (.55 + .45 * f)
            c = R(bank, (p[0] + math.cos(ang) * ln * .46, p[1] + math.sin(ang) * ln * .46))
            feather(L, c[0], c[1], ln * k * 1.12, ang + bank, plume((DEEP * 1.0 + JADE * .22) * dim * tone, (JADE * .45 + MINT * .55) * dim * tone, (x, y), glow * dim, t), alpha, .95, flip=s < 0)
        ed = np.array([R(bank, q) for q in arm[::3]])
        ok, u, d = L.path(ed, 5)
        L.cover(np.where(ok, np.clip(2.6 - np.abs(d), 0, 1), 0) * alpha, MINT * .55 * dim)
        L.add(heat(np.where(ok, np.exp(-(d / 1.0) ** 2), 0) * 1.3 * glow * dim * alpha, WIND))
    for s in (-1, 1):                                                         # the forked tail
        q = np.linspace(0, 1, 36)
        p = np.array([R(bank, (-12 - 58 * v, s * (2 + 17 * v ** 1.7) + 2.5 * math.sin(v * 5 - t * 26))) for v in q])
        silk(L, p, 4.4 * k * np.sin(np.pi * np.clip(q * .82 + .16, 0, 1)) ** .9, t, TAIL, 3 + s, 0, 1.2 * alpha, 1.0)
    body = np.array([R(bank, (22 - 40 * v, .6 * math.sin(v * 3))) for v in np.linspace(0, 1, 30)])
    v = np.linspace(0, 1, 30)
    tube(L, body, 6.6 * k * np.sin(np.pi * np.clip(v * .84 + .10, 0, 1)) ** .8, DEEP * .7 + JADE * .35, MINT * .9, (x + 20, y - 20), np.array([.85, 1, .9]), 3, .35, .9, rim=JADE * .8, alpha=alpha)
    a, b = R(bank, (18, 1.5)), R(bank, (34, 2.6))
    L.cover(L.poly(np.array([a + (0, -2.2 * k), b, a + (0, 2.2 * k)])) * alpha, GOLD * .9)
    e = R(bank, (15, -1.8))
    L.add(heat(np.exp(-(((L.X - e[0]) ** 2 + (L.Y - e[1]) ** 2) / (1.5 * k) ** 2)) * 2.4 * alpha, AMBER))


def loose(ts, px=2.0):
    """origin = the arrowhead on the bow: the string sings, a gust and a few plucked feathers"""
    sp = Spray(40, 5, (90, 380), (.10, .26), a=(-.6, .6), grav=20, flat=1)
    for t in ts:
        L = HD(190, 150, 70, 75, px)
        u = clamp(t / .28)
        for i, (x, r) in enumerate(((-6, 20), (22, 32))):
            z = clamp((u - i * .10) / .8)
            if 0 < z < 1:
                hoop(L, x + 20 * out3(z), 0, r * (.4 + .85 * out3(z)), 8 * (1 - z) + 1.5, 1.7 * (1 - z) ** 1.4, t, WIND if i else AMBER, i + 1, dark=INK)
        c = 1 - prog(t, 0, .16)
        for s in (-1, 1):                                                     # two commas of wind roll off the limbs
            arc(L, -6, 0, 40 + 14 * u, s * (.15 + .9 * u) , 1.5, 13, 1.2 * (1 - u), t, WIND, (INK, DEEP), 4 + s, 1.0, s, 1 - .8 * u)
        rays(L, 4, 0, 46, .8 * c ** 1.6, t, WIND, 4, .8)
        flare(L, 6, 0, 84, 1.7 * c ** 2, AMBER, (0, math.pi / 2))
        sparks(L, sp.at(t, 4, 0), WIND)
        yield L


def fly(idx, n=8, px=2.0):
    """origin = the bird's breast"""
    for i in idx:
        L = HD(250, 150, 176, 75, px)
        t, last = i * .05, i == n - 1
        e = .35 if last else 1.0
        tail = 60 + 90 * min(1, i / 3)
        for s in (-1, 1):                                                     # the two lines its wingtips cut
            k = np.linspace(0, 1, 50)
            p = np.stack([-34 - k * tail * .8, s * (56 - 22 * k) * (.86 + .24 * math.cos(i * 1.55)) + np.sin(k * 7 - i * 1.3) * 5 * k], 1)
            silk(L, p, 2.6 * (1 - k) ** .7, t, CLOTH, 5 + s, .1 + .5 * last, 1.3, 1.0)
        blade(L, (-tail - 10, 0), (30, 0), 5, .85 * e, t, WIND, 4, INK)
        if not last:
            flap = math.cos(i * 1.55)
            swallow(L, 0, 0, .92, flap, t, 1.0, 1.0, .62 + .38 * min(1, i / 2))
            needle(L, (-6, 1), (46, 1), 2.0, SHAFT, AMBER, t, 1.1)
            flare(L, 44, 1, 46, 1.3, AMBER, (0, math.pi / 2))
        r = random.Random(int(i) + 3)
        sparks(L, [(x, y, x - r.uniform(6, 18), y, r.uniform(.2, .6), r.uniform(.4, 1) * e) for x, y in ((r.uniform(-tail, 10), r.uniform(-34, 34)) for _ in range(14))], WIND, 2)
        yield L


def hit(ts, px=2.0):
    """origin = the target's body: the bird goes through, feathers and two cuts stay in the air"""
    sp = Spray(70, 7, (110, 480), (.16, .42), a=(-1.0, 1.0), grav=110, flat=1)
    rng = random.Random(5)
    fl = [(rng.uniform(-1.5, 1.5) + (math.pi if i % 4 == 0 else 0), rng.uniform(120, 420), rng.uniform(26, 40), rng.uniform(0, TAU), rng.uniform(-7, 7), rng.uniform(5, 10), rng.uniform(.34, .60)) for i in range(17)]
    for t in ts:
        L = HD(250, 210, 104, 100, px)
        c = 1 - prog(t, 0, .24)
        g = out3(clamp(t / .09))
        if c > 0:
            for a, s in ((-.50, 2), (.42, 5)):
                d = np.array([math.cos(a), math.sin(a)])
                blade(L, -d * 62, -d * 62 + d * 134 * g, 10 * c ** .8 + .4, 1.6 * c, t, WIND, s, INK, 4 if a < 0 else -4)
            rays(L, 0, 0, 74, 1.0 * c ** 2, t, WIND, 6, inner=.2)
            flare(L, 0, 0, 104, 2.0 * c ** 2.6, AMBER, (0, math.pi / 2))
        z = clamp(t / .30)
        if z < 1:
            hoop(L, 14 + 20 * z, 0, 16 + 46 * out3(z), 9 * (1 - z) + 1.5, 1.6 * (1 - z) ** 1.5, t, WIND, 2, .46, dark=INK)
        for a, v, s, ph, w, tw, lf in fl:
            q = t / lf
            if q < 1:
                d = v * (1 - math.exp(-t * 6)) / 6
                x, y = 4 + math.cos(a) * d, math.sin(a) * d * .85 + 60 * t * t
                feather(L, x, y, s, ph + w * t, plume(DEEP + JADE * .35, JADE * .4 + MINT * .7, (0, 0), 1.0 + 1.4 * c, t), 1 - smooth(clamp(q * 2 - 1)), max(.35, abs(math.cos(tw * t + ph))))
        sparks(L, sp.at(t), WIND)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'fei-s1-loose': dict(fn=loose, ts=S(0, 11 * F), ms=25),
    'fei-s1-swallow': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'fei-s1-plume': dict(fn=hit, ts=S(0, 23 * F), ms=25),
}
