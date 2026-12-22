"""Vaelric S1 Phantom Crossing — a pane of black glass stands where the target is; he goes through it. It holds together for
one breath, then hangs in the air in shards that still show a red dusk. The glass comes from Blender (b_glass.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, flare, hexc, out3, prog, rays, smoke, smooth, sparks)

INK, NIGHT, CRIM, SCAR, PALE = hexc('040205'), hexc('17070f'), hexc('8d0a1e'), hexc('ff2d3f'), hexc('fff1ee')
BLOOD = [(0, CRIM * 0), (.12, CRIM * .7), (.4, CRIM * 1.3), (.8, SCAR * 1.3), (1.4, SCAR * 2.6 + PALE * .4), (2.6, PALE * 5), (4, PALE * 9)]
SILVER = [(0, NIGHT * 0), (.3, CRIM * .4 + PALE * .05), (.8, SCAR * .5 + PALE * .6), (1.5, PALE * 2.4), (3, PALE * 7)]
F = 1 / 40
WD, HT, TOP = 41, 62, -20                                                    # half width, half height and middle of the pane
BREAK = .10                                                                  # the last of the three hits


BOX = (280, 230, 118, 128)
drift = lambda q: .16 * (1 - math.exp(-q / .055)) + .52 * max(0, q - .10)     # flies apart, hangs, then goes on


class HD(kit.HD):
    burn = (.14, .10, .11)


def clip_poly(p, a, n):
    """the part of a convex polygon where (x - a) . n <= 0"""
    out = []
    for i in range(len(p)):
        q, r = p[i], p[(i + 1) % len(p)]
        dq, dr = float((q - a) @ n), float((r - a) @ n)
        if dq <= 0:
            out.append(q)
        if dq * dr < 0:
            out.append(q + (r - q) * dq / (dq - dr))
    return out


def shards(n=40, seed=5):
    """the pane broken from the wound outward: (corners round their middle, middle)"""
    r = random.Random(seed)
    pts = []
    for i in range(n):
        d, a = r.random() ** .95, r.uniform(0, TAU)
        pts.append(np.array([math.cos(a) * d * WD * 1.12, TOP + 14 + math.sin(a) * d * HT * 1.15]))
    pane = [np.array(q, float) for q in ((-WD * .80, TOP - HT * .86), (0, TOP - HT * 1.08), (WD * .80, TOP - HT * .86), (WD, TOP - HT * .3), (WD * .92, TOP + HT), (-WD * .92, TOP + HT), (-WD, TOP - HT * .3))]
    out = []
    for i, c in enumerate(pts):
        p = pane
        for j, o in enumerate(pts):
            if i != j and len(p) > 2:
                p = clip_poly(p, (c + o) / 2, o - c)
        if len(p) > 2:
            p = np.array(p)
            m = p.mean(0)
            out.append((p - m, m))
    return out


PANE = shards()


def cross(ts, px=2.0):
    """origin = the target's body, t = 0 on the first of the three hits"""
    sp = Spray(110, 3, (140, 560), (.12, .40), a=(-.75, .75), born=(0, BREAK + .03), grav=170, flat=1, spread=(12, 30))
    dust = Spray(130, 9, (40, 230), (.25, .60), size=(.3, 1.1), grav=120, flat=1, spread=(30, 44), streak=.010)
    w, h, ox, oy = BOX

    def feed(f, t):
        if t < .13:
            f.splat(np.exp(-(((f.X + 30 - 420 * t) / 34) ** 2 + ((f.Y + 6) / 10) ** 2)) * .55, .30, .55, 330, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.3, rise=20, cool=5, fade=3.2, churn=1500, swirl=13), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = max(0, t - BREAK)
        e = 1 + 2.2 * math.exp(-(t / .035) ** 2) + 1.8 * math.exp(-(q / .05) ** 2) * (q > 0)
        smoke(L, fl, INK, CRIM * .30, .80 * (1 - prog(t, .16, .34)), 1.2)
        L.add((np.exp(-(((L.X / 52) ** 2 + ((L.Y - TOP) / 74) ** 2) * 1.3)) * .16 * e * (1 - prog(t, .25, .6)))[..., None] * CRIM)
        blend.lay(L, 'vaelric-mirror', t, smooth(clamp((t + .02) / .04)), .95 + .35 * (e - 1), deep=.12)
        c = 1 - prog(t, 0, .34)
        u = out3(clamp(t / .05))
        blade(L, (-128, -4), (-128 + 262 * u, -10), 8.5 * c ** .7 + .3, 2.0 * c, t, BLOOD, 5, INK, 6)       # his line, straight through
        flare(L, 2, -7, 130, 1.7 * (1 - prog(t, 0, .09)) ** 2, BLOOD, (0, math.pi / 2))
        if q > 0:
            z = 1 - prog(q, 0, .16)
            rays(L, 0, -8, 92, 1.3 * z ** 2, t, BLOOD, 4, 1, .9, inner=.18)
            sparks(L, dust.at(q, 4, TOP + 10), SILVER, 2.4)
        sparks(L, sp.at(t, 6, -6), BLOOD, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'vaelric-s1-mirror': dict(fn=cross, ts=S(0, 28 * F), ms=25)}
