"""Raven S1 Crimson Double Cleave — two crescents of blood light cross, and splinters of blood crystal fly off them."""
import math

import numpy as np

import kit
from blend import lay
from kit import (Fluid, Sim, Spray, arc, clamp, fire, flare, out3, prog, rays, smoke, smooth, sparks)
from raven import BLOOD, FIRE, RED, WINE

F = 1 / 30
ONE, TWO = (300, 270, 150, 140), (400, 340, 200, 190)                         # frame boxes, shared with b_wings.py
# the two cuts lie on wide circles and cross on the body: centre x, y, radius, start, sweep, turn, width; splinters shed and how fast
ONE_, TWO_ = (-190, 138, 242, -1.21, 1.08, 1, 88), (-196, -146, 252, 1.21, 1.12, -1, 108)
SLASH = (((*ONE_[:6], 60, 640),), ((*TWO_[:6], 60, 820), (*ONE_[:6], 24, 460)))


class HD(kit.HD):
    burn = (.20, .055, .035)


def slash(t, L, cx, cy, R, a0, sweep, turn, W, life, seed, e=1.3):
    u = out3(clamp(t / .13))
    fade = 1 - smooth(prog(t, .10, life))
    if fade > 0:
        arc(L, cx, cy, R, a0 + turn * sweep * u, sweep * .95 * u * (1 - .45 * prog(t, .12, life)) + .08, W, e, t, FIRE, (WINE, BLOOD * .7), seed, .92, turn, fade, 3.0, .85, 1.8)


def one(ts, px=2.0):
    """origin = the target's body: the first chop"""
    w, h, ox, oy = ONE
    sp = Spray(110, 5, (90, 420), (.18, .5), a=(-.9, 1.7), grav=220)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        hit = math.exp(-t * 7)
        L.add((np.exp(-((L.X / 70) ** 2 + (L.Y / 64) ** 2) * 1.6) * .42 * hit)[..., None] * RED)
        lay(L, 'raven-ruby-a', t)
        slash(t, L, *ONE_, .46, 3, 1.45)
        c = 1 - prog(t, 0, .20)
        rays(L, 14, 0, 84, 1.2 * c ** 1.5, t, FIRE, 5, .9)
        flare(L, 14, 0, 120, 2.2 * c ** 2.2, FIRE, (.9, .9 + math.pi / 2))
        sparks(L, sp.at(t, 14, 0), FIRE)
        yield L


def two(ts, px=2.0):
    """origin = the target's body: the second chop closes the cross"""
    w, h, ox, oy = TWO
    sp = Spray(210, 6, (120, 560), (.22, .66), born=(0, .05), grav=230)

    def feed(f, t):
        if t < .10:
            f.splat(np.exp(-((f.X / 34) ** 2 + (f.Y / 36) ** 2)) * .7, .28, .9, f.X * 10, f.Y * 8 - 90)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=180, cool=4.6, fade=1.7, churn=1800, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .42, .76))
        L.add((np.exp(-((L.X / 110) ** 2 + (L.Y / 95) ** 2) * 1.5) * (.70 * hit + .06 * end))[..., None] * RED)
        smoke(L, fl, WINE * .9, BLOOD * .9, .55 * (1 - smooth(prog(t, .20, .46))), .7 + 1.8 * hit)
        fire(L, fl, FIRE, .7, t, 1.7)
        lay(L, 'raven-ruby-b', t)
        slash(t + .03, L, *ONE_, .58, 3, 1.3)         # cut one flares again: the cross is closed
        slash(t, L, *TWO_, .60, 6, 1.6)
        c = 1 - prog(t, 0, .24)
        if c > 0:
            rays(L, 16, 0, 128, 1.45 * c ** 1.5, t, FIRE, 9, .9)
            flare(L, 16, 0, 180, 2.8 * c ** 2.2, FIRE, (.9, -.72))
        sparks(L, sp.at(t, 14, 0), FIRE)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'raven-s1-one': dict(fn=one, ts=S(0, 16 * F), ms=1000 / 30),
    'raven-s1-two': dict(fn=two, ts=S(0, 23 * F), ms=1000 / 30),
}
