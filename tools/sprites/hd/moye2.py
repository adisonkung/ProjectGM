"""Mo Ye S2 Phantom Step — she does not run, she comes apart: a swarm of black butterflies streams away from where she stood, gathers
behind the target, is a pair of great wings for one breath, and is her again. The cut throws the last of them out of the wound."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, blade, clamp, flare, heat, out3, prog, rays, sample, shock, smooth, sparks, sstep
from moyeult import BLOOD, CRIM, INK

F = 1 / 40
FLAPS, VIEWS = 10, 3                                                         # phases and views of the small renders
WINGS = (300, 250, 150, 140)


class HD(kit.HD):
    burn = (.14, .10, .12)


def butterfly(L, x, y, span, angle, beat, red, alpha=1.0, view=0):
    """(x, y) = its middle, span = one wing in atlas px, angle = where the head points (0 = up), beat = phase of its wings; modelled in b_swarm.py"""
    i = int(beat / TAU * FLAPS) % FLAPS + FLAPS * (view % VIEWS)
    blend.put(L, 'moye-fly-red' if red else 'moye-fly-black', i, x, y, span / 28 * 1.12, angle, alpha, 1.05 if red else .95)


def spread(t):
    """the great wings: (length of a fore wing, how far they stand up, light in the glass, lift): shared with the Blender scene"""
    op = out3(clamp((t + .02) / .09))
    gone = smooth(prog(t, .20, .46))
    g = math.exp(-((t - .06) / .05) ** 2)
    return 104 * (.5 + .5 * op), 1.05 * (1 - op) + .16 + .42 * math.sin(math.pi * clamp((t - .10) / .16)), .35 + 2.4 * g + 1.6 * gone, -4 + 8 * gone


_r = random.Random(4)
SWARM = [(_r.uniform(-13, 13), _r.uniform(-40, 36), _r.uniform(0, .11), _r.uniform(210, 320), _r.uniform(-46, 38), _r.uniform(0, TAU), _r.uniform(9, 19), _r.uniform(16, 26), _r.random() < .22, _r.uniform(.22, .34)) for _ in range(42)]   # from, when, how far, lane, phase, size, beat, red, life
HOME = [(TAU * i / 26 + _r.uniform(-.1, .1), _r.uniform(66, 128), _r.uniform(0, .035), _r.uniform(8, 17), _r.uniform(0, TAU), _r.uniform(18, 26), _r.random() < .25) for i in range(26)]
LOOSE = [(_r.uniform(-1, 1), _r.uniform(-1, .7), _r.uniform(30, 90), _r.uniform(50, 150), _r.uniform(.30, .52), _r.uniform(8, 17), _r.uniform(0, TAU), _r.uniform(14, 22), _r.random() < .25, _r.uniform(0, .10)) for _ in range(30)]


def shadow(L, u, seed=2):
    """what is left of her outline"""
    n = sample('fine', L.X / 70, L.Y / 70, seed)
    m = np.exp(-(np.abs(L.X / 15) ** 2.4 + np.abs((L.Y + 1) / 40) ** 3)) * sstep(u - .08, u + .1, n)
    L.cover(m, INK * 1.2, .92)
    L.add(heat(m * np.exp(-((n - u) / .06) ** 2) * 1.3, BLOOD))


def flight(ts, px=2.0):
    """origin = her body where she stood, t = 0 when she is gone; they fly to +x"""
    for t in ts:
        L = HD(420, 210, 70, 112, px)
        shadow(L, smooth(clamp(t / .20)))
        c = clamp(t / .06) * (1 - smooth(prog(t, .10, .34)))
        blade(L, (-14, 2), (90 + 700 * t, -4), 7 * c + .3, .8 * c, t, BLOOD, 3, INK)
        blade(L, (4, -20), (60 + 560 * t, -26), 3.6 * c + .3, .5 * c, t, BLOOD, 5)
        for x, y, b, d, lane, ph, s, beat, red, lf in SWARM:
            q = (t - b) / lf
            if not 0 < q < 1:
                continue
            u = q * q * (1.5 - .5 * q)
            X = x + d * u + 6 * math.sin(ph + q * 9)
            Y = y * (1 - .6 * u) + lane * math.sin(math.pi * q ** .8) * .9 + 7 * math.sin(ph * 2 + q * 13)
            a = min(1, q * 7) * (1 - smooth(clamp((q - .68) / .32)))
            butterfly(L, X, Y, s, math.pi / 2 + .5 * math.sin(ph + q * 11), ph + t * beat, red, a, int(ph * 7))
        flare(L, 0, 0, 70, 1.2 * math.exp(-(t / .035) ** 2), BLOOD, (0,))
        yield L


def wings(ts, px=2.0):
    """origin = her body behind the target, t = 0 when she is back; she strikes at .05"""
    for t in ts:
        L = HD(350, 284, 175, 174, px)                                        # wider than the render: the last of them fly off
        op = out3(clamp((t + .02) / .09))
        gone = smooth(prog(t, .20, .46))
        g = math.exp(-((t - .06) / .05) ** 2)
        L.add((np.exp(-((L.X / 46) ** 2 + (L.Y / 50) ** 2)) * (.30 * op * (1 - gone) + .5 * g))[..., None] * CRIM)
        rays(L, 0, -8, 116, .7 * g, t, BLOOD, 4, inner=.2)
        if gone < 1:
            keep = sstep(gone * 1.15 - .1, gone * 1.15 + .06, sample('fine', L.X / 80, L.Y / 80, 6) * .7 + .3 * np.clip(1 - np.hypot(L.X, L.Y) / 120, 0, 1)) if gone > 0 else None
            blend.lay(L, 'moye-great', max(t, 0), min(1, op * 1.2), .95, mask=keep)
            if gone > 0:
                L.add(heat(np.exp(-((keep - .45) / .25) ** 2) * .9 * (1 - gone) * (L.a > .05), BLOOD))
        for a, d, b, s, ph, beat, red in HOME:                                  # they come home
            q = clamp((t - b + .03) / .09)
            if q < 1:
                r = d * (1 - q) ** 1.4
                butterfly(L, math.cos(a + 1.4 * q) * r, math.sin(a + 1.4 * q) * r * .85, s * (1 - .4 * q), a - math.pi / 2, ph + t * beat, red, min(1, (1 - q) * 3), int(ph * 7))
        for x, y, vx, vy, lf, s, ph, beat, red, b in LOOSE:                     # and the wings let some go
            q = (t - .20 - b) / lf
            if 0 < q < 1:
                butterfly(L, x * 84 + x * vx * q, y * 60 - vy * q * (.6 + .4 * q), s, .6 * math.sin(ph + q * 6) + x * .5, ph + t * beat, red, min(1, q * 6) * (1 - q) ** .7, int(ph * 7))
        yield L


def wound(ts, px=2.0):
    """origin = the body of the target, t = 0 on the hit: two blades cross, the wound lets the black ones out"""
    sp = Spray(110, 4, (80, 420), (.15, .42), born=(0, .05), grav=200, flat=.9)
    r = random.Random(8)
    out = [(r.uniform(0, TAU), r.uniform(90, 240), r.uniform(.30, .56), r.uniform(8, 17), r.uniform(0, TAU), r.uniform(18, 26), r.random() < .3) for _ in range(24)]
    for t in ts:
        L = HD(280, 250, 140, 130, px)
        e = math.exp(-(t / .05) ** 2)
        for k, (p, q, w) in enumerate((((-92, -58), (78, 52), 9.0), ((86, -64), (-80, 60), 11.0))):
            u, c = clamp((t + .03 - .035 * k) / .05), 1 - smooth(prog(t, .06 + .03 * k, .30 + .04 * k))
            if u > .2 and c > 0:
                q2 = tuple(a + (b - a) * u for a, b in zip(p, q))
                blade(L, p, q2, w * c + .4, 1.7 * c, t + k, BLOOD, 3 + k, INK, 10 * (-1) ** k)
        z = clamp(t / .30)
        shock(L, 0, 48, 14 + 58 * out3(z), 12 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, BLOOD, .32, 4)
        rays(L, 0, 0, 96, 1.2 * e, t, BLOOD, 6, inner=.14)
        for a, v, lf, s, ph, beat, red in out:
            q = (t - .01) / lf
            if 0 < q < 1:
                d = v * lf * (1 - (1 - q) ** 2)
                butterfly(L, math.cos(a) * d + 5 * math.sin(ph + q * 9), math.sin(a) * d * .8 - 34 * q * q, s, a + math.pi / 2 + .4 * math.sin(ph + q * 8), ph + t * beat, red, min(1, q * 8) * (1 - q) ** .7, int(ph * 7))
        flare(L, 0, 0, 120, 1.9 * e, BLOOD, (.58, -.62))
        sparks(L, sp.at(t), BLOOD, 2.1)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'moye-s2-flight': dict(fn=flight, ts=S(0, 22 * F), ms=25),
    'moye-s2-wings': dict(fn=wings, ts=S(0, 30 * F), ms=25),
    'moye-s2-wound': dict(fn=wound, ts=S(0, 24 * F), ms=25),
}
