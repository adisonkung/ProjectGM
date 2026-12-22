"""Garrick S2 Hammerfall — an iron hammer the size of a gate falls with his own, and three lanes of floor heave up."""
import math
import random

import cv2
import numpy as np

import kit
from extra import slab
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, clamp, cracks, curve, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, rocks, sample, shape, shock,
                 smoke, smooth, sparks, sstep)

INK, NAVY, BLUE, SKY, ICE = hexc('050b18'), hexc('123a7a'), hexc('2f80ff'), hexc('9fd2ff'), hexc('f2f9ff')
GOLD, AMBER = hexc('ffd27a'), hexc('d98a1e')
STEEL = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.5 + SKY * .2), (1.4, SKY * 2.6), (2.6, ICE * 5), (4, ICE * 9)]
FORGE = [(0, AMBER * 0), (.15, AMBER * .4), (.5, AMBER * 1.1), (1.0, GOLD * 2.2), (2.2, ICE * 5), (4, ICE * 9)]
F = 1 / 30
HIT, DROP = .347, .23                                                       # from ANTICIPATION_PEAK: contact, start of the fall
AT = 78                                                                      # the hammer lands this far ahead of his feet
Q, SW, SH, PX, PY = 3.2, 212, 124, 12, 60


class HD(kit.HD):
    burn = (.12, .12, .12)


_H = None


def hammer_sprite():
    """war hammer, haft along +x, striking face toward +y: normals, silhouette, (gold, runes, face)"""
    global _H
    if _H is None:
        W, H = int(SW * Q), int(SH * Q)
        T = lambda p: (np.asarray(p, np.float32) + (PX, PY)) * Q
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        ax, ay = x / Q - PX, y / Q - PY
        body = shape((W, H), [T([(134, -30), (182, -30), (182, 30), (134, 30)])])
        up = shape((W, H), [T([(128, -52), (188, -52), (192, -46), (192, -34), (182, -26), (134, -26), (124, -34), (124, -46)])])
        lo = shape((W, H), [T([(128, 52), (188, 52), (194, 44), (194, 32), (182, 24), (134, 24), (122, 32), (122, 44)])])
        hw = 4.6 + .7 * np.cos(ax * .8) * (ax < 90)
        haft = np.clip((hw - np.abs(ay)) * Q + .5, 0, 1) * sstep(-4, -3, ax) * (1 - sstep(199, 200, ax))
        dist = lambda A: cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5) / Q
        h = np.sqrt(np.clip(hw ** 2 - ay ** 2, 0, None)) * (haft > .5)
        h = np.maximum(h, (np.minimum(dist(body), 5) * .9 + 5) * (body > .5))
        for A in (up, lo):
            h = np.maximum(h, (np.minimum(dist(A), 6) * 1.1 + 7) * (A > .5))
        band = ((np.abs(np.abs(ay) - 20) < 2.6) * body + (np.abs(np.abs(ay) - 30) < 1.6) * np.maximum(up, lo) + (np.abs(ax - 100) < 3) * haft + (ax < 3) * haft)
        rr = np.hypot(ax - 158, ay)
        boss = np.clip((14 - rr) * Q + .5, 0, 1)
        h = np.maximum(h, (12 + np.sqrt(np.clip(15 ** 2 - rr ** 2, 0, None)) * .5) * (boss > .5))
        h += 1.4 * band
        # the crest: a shield with a cross of light
        sx, sy = ax - 158, ay
        crest = ((np.abs(sx) < 1.6) | (np.abs(sy + 1.5) < 1.6)) * (rr < 10) + np.exp(-((rr - 11.5) / .8) ** 2)
        rune = np.zeros_like(h)
        for x0 in (132, 145, 158, 171, 184):                                 # carved lozenges round both faces
            for s in (-1, 1):
                q = np.abs(ax - x0) / 3.6 + np.abs(s * ay - 41) / 5.5
                rune = np.maximum(rune, np.exp(-((q - .8) / .16) ** 2) + (q < .28))
        rune = cv2.GaussianBlur(np.clip(rune + crest, 0, 1).astype(np.float32), (0, 0), .8)
        h += .5 * sample('fine', x / 280, y / 280, 2) + .7 * (sample('cloud', x / 600, y / 600, 7) > .84) - rune * 1.0
        A = np.maximum.reduce([body, up, lo, haft, boss])
        N = from_height(cv2.GaussianBlur((h * Q).astype(np.float32), (0, 0), 1.3))
        E = np.dstack([np.clip(np.maximum(band, boss), 0, 1), rune * np.maximum.reduce([body, up, lo, boss]), np.exp(-np.abs(ay - 51) / 2.5) * lo]).astype(np.float32)
        _H = N, A.astype(np.float32), E
    return _H


def hammer(L, piv, a, k, t, glow=1.0, erode=0.0, alpha=1.0):
    N, A, E = hammer_sprite()
    off = np.array([SW / 2 - PX, SH / 2 - PY]) * k
    c = np.array(piv) + np.array([off[0] * math.cos(a) - off[1] * math.sin(a), off[0] * math.sin(a) + off[1] * math.cos(a)])
    iron = metal(hexc('56617a'), BLUE * 1.2 + SKY * .2, (c[0] + 60, c[1] + 70), np.array([.62, .72, .95]), 1.1, rim=BLUE * .8, wear=.45, reach=130)
    gold = metal(hexc('c98a2e'), GOLD, (c[0] + 60, c[1] + 70), np.array([1.0, .9, .75]), 1.3, rim=GOLD * .4, wear=.3, reach=130)

    def shade(n, X, Y, e):
        g = np.clip(e[..., 0:1], 0, 1)
        v = sample('ridge', X / 110, Y / 110 - t, 5)
        return iron(n, X, Y) * (1 - g) + gold(n, X, Y) * g, heat((e[..., 1] * (1.4 + 1.6 * v) + e[..., 2] * 1.8 * glow) * glow, STEEL)
    m = None
    if erode > 0:
        def m(X, Y):
            z = sample('fine', X / 120, Y / 120 + t * .4, 8) * .7 + sample('cloud', X / 200, Y / 200, 4) * .3
            return sstep(erode * 1.25 - .10, erode * 1.25 + .06, z)
    relit(L, N, A, c[0], c[1], k / Q, a, shade, alpha, mask=m, extra=E)


PIV = (AT - 158 * 1.0, -52)


def pose(t):
    s = prog(t, DROP, HIT)
    return math.radians(-104 - 12 * smooth(prog(t, 0, DROP)) + 116 * s ** 1.8)


def fall(ts, px=2.0):
    """origin = his feet: the hammer gathers over him, then comes down with the blow"""
    w, h, ox, oy = 470, 350, 235, 300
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
        hammer(L, PIV, a, k, t, .7 + 1.0 * math.exp(-abs(t - .17) * 18) + .8 * prog(t, DROP, HIT), 1 - g if g < 1 else 0)
        flare(L, *c, 80, 1.7 * math.exp(-abs(t - .17) * 24), STEEL, (0, math.pi / 2))
        sparks(L, sp.at(t, *c), STEEL, 2)
        yield L


def quake(ts, px=2.0):
    """origin = the floor where it lands; the lanes above and below break too"""
    w, h, ox, oy = 420, 400, 195, 250
    rng = random.Random(14)
    rows = []
    for lane, (y0, k) in enumerate(((-80, .8), (0, 1.15), (80, .8))):          # three broken heaps, one in each lane
        for i in range(8):
            a = TAU * (i + rng.uniform(-.25, .25)) / 8 + lane
            r = rng.uniform(.75, 1.1) * (1 if i % 2 else .55)
            x, y = 52 * k * r * math.cos(a), y0 + 25 * k * r * math.sin(a)
            rows.append((x, y, rng.uniform(17, 27) * k, rng.uniform(9, 15) * k, rng.uniform(.15, .55) * (1 if x > 0 else -1), (8 + 22 * rng.random()) * k * (1.1 - .5 * r), lane * 8 + i))
    rows.sort(key=lambda q: q[1])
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
        for x, y, wd, th, tilt, rise, sd in rows:
            v = t - .012 - .0011 * math.hypot(x, y)
            if v <= 0:
                continue
            pop = out3(clamp(v / .10)) + .22 * math.sin(math.pi * clamp(v / .26))
            slab(L, x, y, wd, th * min(1, pop), tilt * pop * (.6 + .4 * end), rise * pop * (.35 + .65 * end), (hexc('3a3a40'), hexc('9a968f')), (BLUE * 2.0 + SKY * .6) * (hit + .12), (0, 6), sd, end, .42,
                 (.9 * hit + .22) * end, STEEL)
        smoke(L, fl, hexc('5a5f6e') * .5, hexc('a9afc0') * .9, .62 * end, .7 + 1.2 * hit)
        d = smooth(prog(t, .06, .40))
        if d < 1:
            hammer(L, (-158, -52), 0, 1.0, t, 1.0 + 1.6 * hit + d, d)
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
