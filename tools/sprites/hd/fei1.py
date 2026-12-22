"""Fei S1 Swift Volley — each arrow turns into a jade swallow that dives on its own target.
The bird and its feathers come from Blender (b_beasts.py)."""
import math
import random

import numpy as np

import blend
import kit
from extra import hoop
from fei2 import AMBER, DEEP, INK, JADE, WIND
from kit import (TAU, Spray, arc, blade, clamp, flare, out3, prog, rays, heat, sparks)

F = 1 / 40
FLY, HITBOX = (250, 200, 176, 100), (250, 210, 104, 100)
FLAP = lambda i: math.cos(i * TAU / 7)



def tip(i, s):
    """height of a wingtip on the canvas at beat i (s = 1 the near wing), as the Blender bird holds it"""
    f = FLAP(i)
    d = math.radians(10 + 30 * f)
    return .8 * (.788 * s * (4 + 110 * math.cos(d)) - .616 * (110 * math.sin(d) - 30 * f))


class HD(kit.HD):
    burn = (.12, .14, .09)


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
        L = HD(*FLY, px)
        t, last = i * .05, i == n - 1
        e = .35 if last else 1.0
        tail = 60 + 90 * min(1, i / 3)
        for s in (-1, 1):                                                     # the two lines its wingtips cut
            k = np.linspace(0, 1, 50)
            y = [tip(i - 1.6 * q, s) * (1 - .30 * q) for q in k]              # each hangs where its tip has been
            ok, u, d = L.path(np.stack([-30 - k * tail * .8, y], 1), 4)
            m = np.exp(-(d / (1.5 * (1 - u) ** .6 + .25)) ** 2) * ok * (1 - u) ** .7 * e
            L.cover(m, np.array([.42, .82, .66], np.float32), .72)             # pale air, not a dark hair
            L.add(heat(m ** 2 * .8, WIND))
        blade(L, (-tail - 10, 0), (30, 0), 5, .85 * e, t, WIND, 4, INK)
        if not last:
            flap = FLAP(i)
            L.add((np.exp(-((L.X / 46) ** 2 + (L.Y / 52) ** 2) * 1.8) * (.22 + .05 * flap))[..., None] * JADE)
            blend.lay(L, 'fei-swallow', i, gain=.95)
            flare(L, 38, 2, 58, 1.2, AMBER, (0, math.pi / 2))
        r = random.Random(int(i) + 3)
        sparks(L, [(x, y, x - r.uniform(6, 18), y, r.uniform(.2, .6), r.uniform(.4, 1) * e) for x, y in ((r.uniform(-tail, 10), r.uniform(-34, 34)) for _ in range(14))], WIND, 2)
        yield L


def hit(ts, px=2.0):
    """origin = the target's body: the bird goes through, feathers and two cuts stay in the air"""
    sp = Spray(70, 7, (110, 480), (.16, .42), a=(-1.0, 1.0), grav=110, flat=1)
    for t in ts:
        L = HD(*HITBOX, px)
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
        blend.lay(L, 'fei-feathers', t)
        sparks(L, sp.at(t), WIND)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'fei-s1-loose': dict(fn=loose, ts=S(0, 11 * F), ms=25),
    'fei-s1-swallow': dict(fn=fly, ts=list(range(8)), ms=50, sym=True),
    'fei-s1-plume': dict(fn=hit, ts=S(0, 23 * F), ms=25),
}
