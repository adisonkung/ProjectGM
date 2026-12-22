"""Han S2 Iron Body — the golden bell: a bronze temple bell drops over him, tolls, and its gilding flies off.
The bell and the gold leaf come from Blender (b_relics.py)."""
import math

import numpy as np

import blend
import kit
from extra import hoop
from han1 import GOLD, SUN
from kit import (Debris, Fluid, Sim, Spray, clamp, flare, heat, hexc, out3, prog, rocks, sample, shock, smoke, smooth, sparks, sstep)

F = 1 / 30
LAND = .165                                                                 # lands as the buff goes on
FL, CE = .34, .94                                                           # how a ground circle flattens, how a height shortens


BOX, R, H = (320, 330, 160, 262), 66, 138
FLAKE = .60                                                                 # when the gilding starts to lift


def pose(t):
    """mouth height on the canvas, rock, toll 0..1, opacity, how far it has flaked away"""
    a = t - LAND
    y = 6 - 175 * (1 - clamp(t / LAND) ** 1.9) if a < 0 else 6 - 9 * math.exp(-a * 16) * abs(math.sin(a * 34))
    toll = math.exp(-a * 6.5) if a > 0 else 0
    return y, .055 * toll * math.sin(a * 24) if a > 0 else .02, toll, smooth(clamp(t / .07)), smooth(prog(t, .62, 1.02))


class HD(kit.HD):
    burn = (.14, .11, .05)


def flake(L, y, gone, e):
    """what is still there of the gilding, and light along the edge where it lifts"""
    if gone <= 0:
        return None
    k = sample('fine', L.X / 150 + .3, L.Y / 150, 7) * .65 + .35 * np.clip((L.Y - y + H) / H, 0, 1) - gone * 1.3
    return sstep(-.15, .05, k), heat(np.exp(-((k - .01) / .045) ** 2) * 1.5 * e, SUN)


def drop(ts, px=2.0):
    """origin = Han's feet"""
    w, h, ox, oy = BOX
    sp = Spray(120, 5, (120, 460), (.18, .5), a=(-math.pi * 1.0, 0), born=(LAND, LAND + .04), grav=420, flat=.55, spread=(58, 6))
    fl2 = Spray(90, 8, (12, 70), (.4, .9), a=(-math.pi, 0), born=(.62, .95), spread=(46, 70), grav=-46, size=(.4, 1.2))
    db = Debris(22, 4, (90, 300), (4, 9), spread=70, born=(LAND, LAND + .02))

    def feed(f, t):
        if LAND < t < LAND + .07:
            for s in (-1, 1):
                f.splat(np.exp(-(((f.X - s * 62) / 14) ** 2 + ((f.Y - 4) / 8) ** 2)) * .8, .7, 0, s * 420, -40)
    sm = Sim(Fluid(w, h, ox, oy, res=1.2, rise=0, cool=4, fade=1.7, churn=500, swirl=5), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        a = t - LAND
        fl = sm.to(t)
        y, _, toll, al, gone = pose(t)
        for q in range(3):                                                    # the note rolls out over the ground
            z = clamp((a - .13 * q) / .52)
            if 0 < z < 1:
                shock(B, 0, 8, 62 + 84 * out3(z), 14 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4 * (1 - .22 * q), t, SUN, FL, q + 2)
        smoke(B, fl, hexc('8a6a3c') * .35, hexc('d8b880') * .62, .30 * (1 - prog(t, .7, 1.05)), 1.0 + toll)
        rest, edge = flake(L, y, gone, 1) or (None, None)
        blend.lay(B, 'han-bell-far', t, al, .8, mask=rest)
        if a > -.02:
            g = np.exp(-((L.X / 46) ** 2 + ((L.Y + 52) / 60) ** 2) * 1.5)      # light held inside
            B.add((g * (.30 + .9 * toll) * (1 - gone))[..., None] * GOLD)
        before = L.a.copy()
        blend.lay(L, 'han-bell-near', t, al, mask=(1 if rest is None else rest) * (1 - .62 * smooth(prog(a, .12, .36)) * np.exp(-((L.X / 44) ** 2 + ((L.Y - y + 44) / 58) ** 2) ** 2)))
        if edge is not None:
            L.add(edge * (L.a - before)[..., None] * 1.6)
        if t > FLAKE:
            blend.lay(L, 'han-flakes', t)
        if a > 0:
            for q in range(3):                                                # and through the air
                z = clamp((a - .13 * q) / .46)
                if 0 < z < 1:
                    hoop(L, 0, y - 58, 74 + 62 * out3(z), 8 * (1 - z) + 1.5, 1.05 * (1 - z) ** 1.6 * (1 - .2 * q), t, SUN, q + 5, 1.0)
            flare(L, 0, 2, 190, 2.1 * math.exp(-a * 15), SUN, (0,))
            rocks(L, db.at(t, 0, 4, 16, (.62, .92)), np.array([.6, .5, .4]), GOLD * (.5 + 2 * toll), (0, -30, 30), rim=GOLD * .3, albedo=(.20, .15, .10))
            sparks(L, sp.at(t, 0, 8), SUN)
        sparks(L, fl2.at(t, 0, -56), SUN, 2.2)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'han-s2-bell': dict(fn=drop, ts=S(0, 33 * F), ms=1000 / 30, split=True)}
