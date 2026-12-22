"""Garrick S2 Hammerfall — an iron hammer the size of a gate falls with his own, and three lanes of floor heave up."""
import math
import random

import numpy as np

import kit
from blend import lay
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, clamp, cracks, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smoke, smooth, sparks, sstep)

INK, NAVY, BLUE, SKY, ICE = hexc('050b18'), hexc('123a7a'), hexc('2f80ff'), hexc('9fd2ff'), hexc('f2f9ff')
GOLD, AMBER = hexc('ffd27a'), hexc('d98a1e')
STEEL = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.5 + SKY * .2), (1.4, SKY * 2.6), (2.6, ICE * 5), (4, ICE * 9)]
FORGE = [(0, AMBER * 0), (.15, AMBER * .4), (.5, AMBER * 1.1), (1.0, GOLD * 2.2), (2.2, ICE * 5), (4, ICE * 9)]
F = 1 / 30
FALL, QUAKE = (470, 350, 235, 300), (420, 400, 195, 250)                      # frame boxes, shared with b_ground.py
HIT, DROP = .347, .23                                                       # from ANTICIPATION_PEAK: contact, start of the fall
AT = 78                                                                      # the hammer lands this far ahead of his feet


class HD(kit.HD):
    burn = (.12, .12, .12)


PIV = (AT - 158 * 1.0, -52)


def pose(t):
    s = prog(t, DROP, HIT)
    return math.radians(-104 - 12 * smooth(prog(t, 0, DROP)) + 116 * s ** 1.8)


def fall(ts, px=2.0):
    """origin = his feet: the hammer gathers over him, then comes down with the blow"""
    w, h, ox, oy = FALL
    sp = Spray(70, 3, (30, 130), (.14, .34), born=(0, .2), grav=-20, flat=1, spread=(60, 40))
    for t in ts:
        L = HD(w, h, ox, oy, px)
        a = pose(t)
        g = smooth(clamp(t / .17))
        k = .9 + .1 * g
        c = (PIV[0] + 158 * k * math.cos(a), PIV[1] + 158 * k * math.sin(a))
        L.add((np.exp(-(((L.X - c[0]) / 80) ** 2 + ((L.Y - c[1]) / 80) ** 2) * 1.8) * .30 * math.sin(math.pi * clamp(t / .24)))[..., None] * BLUE)
        if t > DROP:
            a0 = pose(max(DROP, t - .09))
            arc(L, *PIV, 214 * k, a + .16, max(.12, a - a0) * 1.5, 110, 1.1, t, STEEL, (INK, NAVY * .7), 3, edge=2.4, drift=2.2, cover=.6)
        rng = random.Random(5)
        for i in range(16):                                                 # threads of light forge the shape
            an, r = rng.uniform(0, TAU), rng.uniform(80, 130)
            v = clamp(t / .2 - i * .016)
            if 0 < v < 1:
                q = np.linspace(0, min(1, v / .36), 24)
                uu = v - q * .35
                rr = r * (1 - uu) ** 1.6
                p = np.stack([c[0] + np.cos(an + 1.6 * uu) * rr, c[1] + np.sin(an + 1.6 * uu) * rr * .85], 1)
                if np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > 2:
                    ok, ku, d = L.path(p, 6)
                    L.add(heat(np.where(ok, np.exp(-(d / (1.2 * (1 - ku) + .2)) ** 2) * (1 - ku) * sstep(0, .06, ku), 0) * math.sin(math.pi * v) * 1.7, STEEL if i % 3 else FORGE))
        z = sample('fine', L.X / 120, L.Y / 120 + t * .4, 8) * .7 + sample('cloud', L.X / 200, L.Y / 200, 4) * .3
        lay(L, 'garrick-hammer', t, gain=.62, mask=sstep((1 - g) * 1.25 - .10, (1 - g) * 1.25 + .06, z) if g < 1 else None)
        flare(L, *c, 80, 1.7 * math.exp(-abs(t - .17) * 24), STEEL, (0, math.pi / 2))
        sparks(L, sp.at(t, *c), STEEL, 2)
        yield L


def quake(ts, px=2.0):
    """origin = the floor where it lands; the lanes above and below break too"""
    w, h, ox, oy = QUAKE
    sp = Spray(200, 5, (140, 520), (.24, .7), a=(math.pi * .98, math.pi * 2.02), born=(0, .05), grav=330, spread=(30, 40))
    gs = Spray(110, 6, (180, 640), (.2, .55), a=(math.pi * 1.02, math.pi * 1.98), born=(0, .03), grav=300, spread=(18, 4))
    st = Debris(46, 9, (120, 420), (3, 9), a=(-math.pi + .2, -.2), spread=60, born=(0, .04), grav=380)

    def feed(f, t):
        if t < .09:
            m = np.exp(-((f.X / 62) ** 2 + (f.Y / 74) ** 2)) * sstep(.25, .75, sample('fine', f.X / 150, f.Y / 150, 2))
            f.splat(m * .8, .30, .5, f.X * 5.5, f.Y * 2 - 190)
    sm = Sim(Fluid(w, h, ox, oy, res=1.3, rise=120, cool=4.5, fade=1.7, churn=1500, swirl=13), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .52, .84))
        u = clamp(t / .13)
        L.add((np.exp(-((L.X / 100) ** 2 + (L.Y / 96) ** 2) * 1.4) * (.9 * hit + .14 * end) * (.4 + .9 * sample('fine', L.X / 160, L.Y / 90, 3)))[..., None] * BLUE)
        cracks(L, 0, 0, 128, u, (1.5 * hit + .5) * end, STEEL, 17, 10, flat=.72, width=3.6, dark=end)
        cracks(L, 0, 0, 80, u, (1.3 * hit + .3) * end, FORGE, 6, 7, flat=.6, width=2.2, dark=end * .6)
        for i in range(2):
            z = clamp((t - .05 * i) / .42)
            if 0 < z < 1:
                shock(L, 0, 0, 24 + (138 - 26 * i) * out3(z), 22 * (1 - z) + 3, (2.0 - .6 * i) * (1 - z) ** 1.5, t, STEEL if i == 0 else FORGE, flat=.62, seed=5 + i)
        lay(L, 'garrick-quake', t, end)
        smoke(L, fl, hexc('5a5f6e') * .5, hexc('a9afc0') * .9, .62 * end, .7 + 1.2 * hit)
        d = smooth(prog(t, .06, .40))
        if d < 1:
            z = sample('fine', L.X / 120, L.Y / 120 + t * .4, 8) * .7 + sample('cloud', L.X / 200, L.Y / 200, 4) * .3
            lay(L, 'garrick-hammer', HIT, gain=.62, dx=-AT, mask=sstep(d * 1.25 - .10, d * 1.25 + .06, z))
        c = 1 - prog(t, 0, .20)
        rays(L, 0, -4, 150, 1.4 * c ** 1.5, t, STEEL, 12, .7)
        flare(L, 0, -4, 210, 2.6 * c ** 2, FORGE, (0, math.pi / 2))
        rocks(L, st.at(t, 0, -4, 40, (.56, .80)), np.array([1.0, 1.05, 1.2]), SKY * (1.8 * hit + .6), (0, -10, 20), rim=SKY * .9 * math.exp(-t * 2.5), albedo=(.14, .14, .17))
        sparks(L, sp.at(t, 0, -4), STEEL)
        sparks(L, gs.at(t, 0, -4), FORGE)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'garrick-s2-hammer': dict(fn=fall, ts=S(0, HIT, HIT / 11), ms=HIT * 1000 / 11),
    'garrick-s2-quake': dict(fn=quake, ts=S(0, 25 * F), ms=1000 / 30),
}
