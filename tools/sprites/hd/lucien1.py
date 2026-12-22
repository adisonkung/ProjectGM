"""Lucien S1 Black Benediction — a chalice of black iron tips over the ally and pours out a light that is half blood, half gold;
the price comes back to him as a crown of thorns. Chalice, wine and thorns come from Blender (b_hearth.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, sample, shock, smooth, sparks, sstep

INK, BLOOD, CRIM, GOLD, CREAM, PALE = hexc('0c0406'), hexc('4c0610'), hexc('d21a30'), hexc('ffb850'), hexc('ffe6b4'), hexc('fff8ee')
GRACE = [(0, BLOOD * 0), (.12, BLOOD * 1.2), (.4, CRIM * .9), (.8, CRIM * .9 + GOLD * .7), (1.4, GOLD * 2.4), (2.6, CREAM * 5), (4, PALE * 9)]
F = 1 / 30
BOX, CROWN = (170, 210, 85, 178), (110, 130, 55, 118)


class HD(kit.HD):
    burn = (.13, .10, .10)


def pose(t):
    """the cup's mouth, its tilt, how much of it is there; how far the wine has run, how far it has stopped; its light: shared with the Blender scene"""
    a = smooth(clamp((t + .03) / .08)) * (1 - smooth(prog(t, .88, 1.08)))
    tip = smooth(clamp((t - .02) / .14)) * (1 - .82 * smooth(prog(t, .66, .86)))
    return -21 + 4 * tip, -140 + 5 * tip - 3 * math.sin(t * 4), .10 + 1.62 * tip, a, clamp((t - .10) / .09), smooth(prog(t, .64, .80)), 1 + 1.2 * math.exp(-((t - .16) / .05) ** 2)


def bless(ts, px=2.0):
    """origin = the feet of the ally; healed at t = 0"""
    sp = Spray(90, 5, (30, 170), (.18, .45), a=(-math.pi, 0), born=(.12, .62), grav=260, flat=1, spread=(12, 4))
    r = random.Random(6)
    mot = [(r.uniform(0, TAU), r.uniform(14, 46), r.uniform(50, 110), r.uniform(.14, .82), r.uniform(.3, .5), r.uniform(.7, 1.6)) for _ in range(46)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        x, y, an, a, flow, off, e = pose(t)
        # light that rises round the ally from the pool at the feet
        g = np.exp(-((B.X / 44) ** 2 + (B.Y / 16) ** 2))
        up = clamp((t - .16) / .14) * (1 - smooth(prog(t, .78, 1.06)))
        B.add((g * .42 * up)[..., None] * (CRIM * .6 + GOLD * .6))
        for C, k in ((B, 1.0), (L, .45)):
            rr = C.X / 36
            h = clamp(1) * (-C.Y) / 92
            n = sample('ridge', C.X / 110 + .2, C.Y / 150 + t * .9, 3)
            m = np.exp(-(np.abs(rr) * 1.1) ** 4) * sstep(-.02, .06, h) * np.clip(1 - h, 0, 1) ** 1.2
            C.add(heat(m * (.06 + 1.1 * n ** 2.2) * up * k, GRACE))
        rho, th = np.hypot(B.X, B.Y / .36), np.arctan2(B.Y / .36, B.X)
        n = sample('ridge', th / TAU * 2 + t * .2, rho / 160 - t * .5, 5)
        disc = sstep(44, 40, rho) * up
        B.cover(disc, BLOOD * .8 + CRIM * .25 * n[..., None], .72)             # the pool
        B.add(heat((np.exp(-((rho - 42) / 1.5) ** 2) * 1.1 + disc * n ** 2 * .9 + np.exp(-((rho - 33) / .8) ** 2) * .45) * up, GRACE))
        z = clamp((t - .18) / .36)
        if z > 0:
            shock(B, 0, 0, 10 + 48 * out3(z), 9 * (1 - z) + 1.5, 1.3 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        c = flow * (1 - off)
        if c > 0:                                                             # the light round the stream
            L.add(heat(np.exp(-(L.X / 13) ** 2) * sstep(-132, -112, L.Y) * sstep(-20, -80, L.Y) * .16 * c * e, GRACE))
        blend.lay(L, 'lucien-chalice', t, a, .86, deep=.10)
        if c > 0:
            L.add(heat(np.exp(-((L.X / 12) ** 2 + ((L.Y + 80) / 6) ** 2)) * 1.1 * c, GRACE))
        flare(L, x + 8, y + 2, 46, .55 * a * (1 - off) * e, GRACE, (0, math.pi / 2))
        for a_, r_, v, b, lf, s_ in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                C = L if math.sin(a_) > 0 else B
                C.add(heat(np.exp(-(((C.X - math.cos(a_ + q * 1.5) * r_ * .9) ** 2 + (C.Y - math.sin(a_) * r_ * .3 + v * q) ** 2) / (.95 * s_) ** 2)) * 1.6 * math.sin(math.pi * q), GRACE))
        sparks(L, sp.at(t, 0, -76), GRACE, 1.8)
        yield B, L


_r = random.Random(3)
VINES = [(_r.uniform(0, TAU), _r.choice((-1, 1)) * _r.randint(5, 7), _r.uniform(.8, 1.3), _r.uniform(1.25, 1.75)) for _ in range(4)]   # phase, turns, swing, thickness
_r = random.Random(9)
SPIKES = [(TAU * i / 26 + _r.uniform(-.10, .10), _r.uniform(8, 16), _r.uniform(-.2, 2.2), _r.uniform(-.6, .6)) for i in range(26)]        # angle, length, up, lean


def crown(t):
    """height, radius, how much of it is there, how far it has burnt away, its light: shared with the Blender scene"""
    dn, gone = out3(clamp(t / .20)), smooth(prog(t, .42, .68))
    return -104 + 27 * dn, 30 - 10.5 * dn, smooth(clamp(t / .07)), gone, .35 + 1.7 * math.exp(-((t - .20) / .06) ** 2) + .9 * gone


def thorns(ts, px=2.0):
    """origin = his feet: the crown of thorns comes down on him and burns in"""
    sp = Spray(44, 5, (20, 120), (.2, .45), born=(.18, .24), grav=60, flat=.7, spread=(16, 3))
    em = Spray(50, 8, (14, 70), (.25, .5), born=(.42, .60), grav=-90, flat=.5, spread=(20, 4))
    for t in ts:
        B, L = HD(*CROWN, px), HD(*CROWN, px)
        y, R, a, gone, e = crown(t)
        for C, side in ((B, 'far'), (L, 'near')):
            C.add((np.exp(-((C.X / 24) ** 2 + ((C.Y - y) / 12) ** 2)) * .20 * e * (1 - gone))[..., None] * CRIM)
            n = sample('fine', C.X / 60, C.Y / 60, 4)
            keep = sstep(gone * 1.2 - .1, gone * 1.2 + .06, n)
            blend.lay(C, f'lucien-thorns-{side}', t, a, .95, mask=keep, deep=.08)
            if gone > 0:                                                      # the edge of what is left glows
                m = HD(*CROWN, px)
                blend.lay(m, f'lucien-thorns-{side}', t, a)
                C.add(heat(np.clip(m.a, 0, 1) * np.exp(-((n - gone * 1.2 + .02) / .05) ** 2) * 1.8, GRACE))
        z = clamp((t - .19) / .26)
        if z > 0:
            q = np.hypot(L.X, (L.Y - y) / .36)
            L.add(heat(np.exp(-((q - R - 26 * out3(z)) / 2.2) ** 2) * 1.0 * (1 - z), GRACE))
        flare(L, 0, y + 4, 40, 1.0 * math.exp(-((t - .20) / .05) ** 2), GRACE, (0,))
        sparks(L, sp.at(t, 0, y), GRACE, 1.8)
        sparks(L, em.at(t, 0, y), GRACE, 1.4)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lucien-s1-chalice': dict(fn=bless, ts=S(0, 33 * F), ms=1000 / 30, split=True),
    'lucien-s1-thorns': dict(fn=thorns, ts=S(0, 21 * F), ms=1000 / 30, split=True),
}
