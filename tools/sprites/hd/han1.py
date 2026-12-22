"""Han S1 Mountain Breaker — his staff grows into a pillar of gold, comes down, and a mountain breaks out of the floor."""
import math

import numpy as np

import kit
from blend import lay
from kit import (Debris, Fluid, Sim, Spray, arc, clamp, cracks, fire, flare, hexc, out3, prog, rays, rocks, sample, shock, smoke, smooth, sparks, sstep)

INK, BROWN, AMBER, GOLD, PALE = hexc('140903'), hexc('5a2c08'), hexc('ff8a10'), hexc('ffc95a'), hexc('fff4d6')
SUN = [(0, BROWN * 0), (.12, BROWN * .7), (.4, AMBER * .6), (.8, AMBER * 1.4 + GOLD * .2), (1.4, GOLD * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
SWINGBOX, MOUNT = (420, 330, 170, 285), (440, 340, 215, 265)                 # frame boxes, shared with b_ground.py
HIT, SWING = .325, .11                                                      # from ANTICIPATION_PEAK: contact, start of the swing


class HD(kit.HD):
    burn = (.16, .13, .07)


def pose(t):
    s = prog(t, SWING, HIT)
    return math.radians(-122 - 8 * smooth(prog(t, 0, SWING)) + 146 * s ** 1.8)


HAND = (-22, -58)


def swing(ts, px=2.0):
    """origin = his feet"""
    w, h, ox, oy = SWINGBOX
    sp = Spray(90, 3, (30, 150), (.14, .36), born=(0, .25), grav=-20, flat=1, spread=(40, 60))
    for t in ts:
        L = HD(w, h, ox, oy, px)
        g = smooth(clamp(t / .11))
        a, k = pose(t), .42 + .58 * g
        tip = (HAND[0] + 200 * k * math.cos(a), HAND[1] + 200 * k * math.sin(a))
        mid = (HAND[0] + 100 * k * math.cos(a), HAND[1] + 100 * k * math.sin(a))
        L.add((np.exp(-(((L.X - mid[0]) / 90) ** 2 + ((L.Y - mid[1]) / 90) ** 2) * 1.8) * .26 * g)[..., None] * AMBER)
        if t > SWING:
            a0 = pose(max(SWING, t - .10))
            arc(L, *HAND, 214 * k, a + .06, max(.12, a - a0) * 1.4, 120, 1.25, t, SUN, (INK, BROWN * .8), 3, edge=2.8, drift=2.2, cover=.6)
        lay(L, 'han-staff', t, gain=.70)
        flare(L, *tip, 80, 1.9 * math.exp(-abs(t - .11) * 26), SUN, (0, math.pi / 2))
        sparks(L, sp.at(t, *mid), SUN, 2)
        yield L


def mountain(ts, px=2.0):
    """origin = the floor under the target"""
    w, h, ox, oy = MOUNT
    sp = Spray(240, 5, (140, 560), (.26, .74), a=(math.pi * .98, math.pi * 2.02), born=(0, .06), grav=330, spread=(40, 6))
    st = Debris(60, 9, (140, 480), (3.5, 11), a=(-math.pi + .2, -.2), spread=90, born=(0, .05), grav=380)
    s2 = Debris(40, 19, (30, 190), (4, 10), a=(-math.pi + .2, -.2), spread=70, born=(.40, .52), grav=360)

    def feed(f, t):
        if t < .10:
            m = np.exp(-((f.X / 100) ** 2 + ((f.Y + 2) / 16) ** 2)) * sstep(.2, .7, sample('fine', f.X / 170, .4 + t, 2))
            f.splat(m * .8, .30, .8, f.X * 4.2, -330 * np.exp(-(f.X / 80) ** 2) - 40)
        if .42 < t < .54:
            m = np.exp(-((f.X / 80) ** 2 + ((f.Y + 44) / 44) ** 2)) * sstep(.4, .8, sample('fine', f.X / 120, f.Y / 120 - t, 4))
            f.splat(m * .5, .22, .1, None, 60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=300, cool=4.2, fade=1.6, churn=1700, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .60, .88))
        L.add((np.exp(-((L.X / 125) ** 2 + (L.Y / 46) ** 2) * 1.3) * (1.0 * hit + .30 * end) * (.4 + .9 * sample('fine', L.X / 160, L.Y / 60, 3)))[..., None] * AMBER)
        cracks(L, 0, 0, 165, clamp(t / .13), (1.6 * hit + .55) * end, SUN, 21, 11, flat=.38, width=3.8, dark=end)
        for i in range(2):
            z = clamp((t - .05 * i) / .44)
            if 0 < z < 1:
                shock(L, 0, 0, 30 + (165 - 30 * i) * out3(z), 24 * (1 - z) + 3, (2.0 - .6 * i) * (1 - z) ** 1.5, t, SUN, flat=.38, seed=5 + i)
        lay(L, 'han-mountain', t, 1 - smooth(prog(t, .58, .66)), gain=1.25)
        fire(L, fl, SUN, .75, t, 1.7)
        smoke(L, fl, hexc('3b2a1c'), hexc('b9905e') * .9, .66 * end, .7 + 1.4 * hit)
        c = 1 - prog(t, 0, .20)
        rays(L, 0, -8, 165, 1.4 * c ** 1.5, t, SUN, 12, .72)
        flare(L, 0, -8, 220, 2.7 * c ** 2, SUN, (0, math.pi / 2))
        rocks(L, st.at(t, 0, -4, 8, (.62, .84)) + s2.at(t, 0, -50, 8, (.72, .88)), np.array([1.15, 1.0, .8]), GOLD * (1.0 * hit + .15), (0, -10, 20), rim=GOLD * .6 * math.exp(-t * 2.2), albedo=(.20, .14, .09))
        sparks(L, sp.at(t, 0, -4, 26), SUN)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'han-s1-staff': dict(fn=swing, ts=S(0, HIT, HIT / 11), ms=HIT * 1000 / 11),
    'han-s1-mountain': dict(fn=mountain, ts=S(0, 26 * F), ms=1000 / 30),
}
