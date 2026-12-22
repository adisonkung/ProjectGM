"""Aren S1 Rising Slash — his blade goes up and the sun comes up with it: a disc of engraved gold rises out of the ground
behind the target, throws its rays and burns away. The disc comes from Blender (b_glass.py)."""
import math

import numpy as np

import blend
import kit
from kit import (Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)

INK, RUST, AMBER, GOLD, PALE = hexc('150a02'), hexc('7a3e08'), hexc('ff9a1c'), hexc('ffd35c'), hexc('fff7dc')
SOUL = [(0, RUST * 0), (.12, RUST * .5), (.4, AMBER * .45 + GOLD * .15), (.8, AMBER * .5 + GOLD * 1.0), (1.4, GOLD * 2.7), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 40
RAD = 46
DISC = (210, 210, 105, 105)
shine = lambda t: .85 + 1.7 * math.exp(-((t - .12) / .06) ** 2)              # shared with the Blender scene


class HD(kit.HD):
    burn = (.14, .13, .06)


def disc(L, y, e, gone, t):
    """the wrought sun with its middle at height y, cut off by the ground, burning away from its flames inward"""
    X, Y = L.X, L.Y - y
    rho = np.hypot(X, Y)
    m = np.clip((3 - L.Y) * L.k * .5 + .5, 0, 1)
    if gone > 0:
        n = sample('fine', X / 100, Y / 100, 3) * .7 + .3 * np.clip(1 - rho / 90, 0, 1)
        edge = np.exp(-((n - gone * 1.3 + .02) / .045) ** 2)
        m = m * sstep(gone * 1.3 - .10, gone * 1.3 + .02, n)
    a = L.a.copy()
    blend.lay(L, 'aren-sun', t, 1, 1.02 + .40 * (e - .85), dy=y, mask=m.astype(np.float32))
    on = np.clip(L.a - a, 0, 1)
    if gone > 0:
        L.add(heat(edge * np.maximum(on, .0) * 2.4, SOUL))
    L.add(heat((np.exp(-(rho / 9) ** 2) * .9 + np.exp(-((rho - RAD) / 1.6) ** 2) * .35) * m * e * (1 - gone), SOUL))


def sun(ts, px=2.0):
    """behind the target; origin = its feet, t = 0 on the hit"""
    sp = Spray(90, 4, (60, 330), (.25, .62), a=(-math.pi * .92, -math.pi * .08), born=(0, .14), spread=(40, 4), grav=60, flat=1)
    for t in ts:
        L = HD(260, 220, 130, 172, px)
        up = 1 - (1 - clamp(t / .20)) ** 3 * math.cos(clamp(t / .20) * 2.2)
        y = 52 - 88 * up
        gone = smooth(prog(t, .42, .74))
        out = 1 - gone
        e = shine(t)
        sky = sstep(16, -4, L.Y)
        for r, g, n, s in ((150, 1.0, 1.0, 5), (104, .8, 1.6, 8)):            # the day it brings
            A = HD(260, 220, 130, 172, px)
            rays(A, 0, y, r * (.4 + .6 * out3(clamp(t / .16))), g * e * out, t * .5, SOUL, s, inner=.20, n=n)
            L.add(A.light * sky[..., None])
        L.add((np.exp(-((L.X / 74) ** 2 + ((L.Y - y) / 66) ** 2)) * .24 * e * out * sky)[..., None] * GOLD)
        disc(L, y, e, gone, t)
        ln = np.exp(-(np.abs(L.X) / 60) ** 2) * np.exp(-((L.Y - 2) / 1.6) ** 2)
        L.add(heat(ln * 2.6 * e * out * clamp(t / .04), SOUL))                # the horizon, white hot
        z = clamp(t / .34)
        shock(L, 0, 2, 20 + 62 * out3(z), 14 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, SOUL, .30, 3)
        sparks(L, sp.at(t, 0, -6), SOUL, 2.0)
        yield L


def slash(ts, px=2.0):
    """in front: the cut through the body, going up; origin = the target's body"""
    sp = Spray(100, 6, (140, 560), (.14, .40), a=(-2.2, -.7), born=(0, .05), grav=260, flat=1)
    for t in ts:
        L = HD(220, 250, 104, 150, px)
        c = 1 - prog(t, .02, .30)
        k = out3(clamp(t / .07))
        if c > 0:
            arc(L, -46, -26, 82, 1.05 - 2.35 * k, .35 + 1.75 * k * (.4 + .6 * c), 26, 1.35 * c ** .6, t, SOUL, (INK, RUST * .8), 5, 1.12, -1, c ** .5)
        blade(L, (-22, 62), (-22 + 62 * k, 62 - 178 * k), 6 * c ** .8 + .3, 1.5 * c, t, SOUL, 4, INK, -12)
        rays(L, 0, 0, 66, 1.0 * c ** 3, t, SOUL, 4, inner=.18)
        flare(L, 2, -4, 124, 1.9 * (1 - prog(t, 0, .16)) ** 2, SOUL, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 10), SOUL, 2.3)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-s1-sun': dict(fn=sun, ts=S(0, 30 * F), ms=25),
    'aren-s1-cut': dict(fn=slash, ts=S(0, 17 * F), ms=25),
}
