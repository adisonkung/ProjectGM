"""The twelve artifact effects (user 2026-12-27: the last effects that still had their old look). Every one shows the treasure itself for a moment and what it
does; they go off in the middle of everything else, so none is wider than two and a half cells or longer than a second. Origin = the feet of the one it
happens to. The treasures are small models (b_charms.py) or renders of earlier skills in other colours; everything that shines is drawn here."""
import math
import random

import numpy as np

import blend
import kit
from blend import put
from extra import hoop
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, blade, clamp, cracks, curve, fire, flare, heat, hexc, lightning, out3, prog, rays, rocks, sample, shock, silk, smoke, smooth, sparks, sstep, strands, vortex)

F = 1 / 30


class HD(kit.HD):
    burn = (.10, .08, .08)


def lamp(dark, mid, light, white='ffffff'):
    d, m, l, w = (hexc(c) for c in (dark, mid, light, white))
    return [(0, d * 0), (.12, d * .8), (.4, m * .7), (.8, m * 1.3 + l * .3), (1.4, l * 2.4), (2.6, w * 5), (4, w * 9)]


FIRE = lamp('5a0c02', 'ff5a0c', 'ffc04a', 'fff8e0')
GOLD = lamp('5a3608', 'f0a52a', 'ffe08a', 'fffbe6')
BOLT = lamp('0a1a6a', '2f7cff', 'a8dcff')
VIOLET = lamp('220a5a', '8a3cff', 'dcb0ff')
BLOOD = lamp('4a0210', 'f01c3a', 'ff9a8a', 'fff0e6')
JADE = lamp('03402a', '1fc97e', 'b0ffd8', 'f6fff0')
ROSE = lamp('5a1238', 'ff6aa8', 'ffd0e4', 'fff8f8')
SOUL = lamp('06305a', '2cb0ff', 'b4f2ff')
SAPPHIRE = lamp('0a1470', '2a6cff', '9ad4ff')
NIGHT, NAVY, PINE, TAR, UMBER = hexc('0a0216'), hexc('050a22'), hexc('02160e'), hexc('140206'), hexc('1a0a02')
T = lambda n: [(i + .5) * F for i in range(n)]


def dyed(old, new, stops):
    """a render of an earlier skill in other colours: its brightness picks them from stops"""
    if new not in blend._LOAD:
        blend.frame(old, 0)
        ts, im, px, box = blend._LOAD[old]
        im = im.astype(np.float32)
        a = im[..., 3:4]
        v = im[..., :3].max(-1) / np.maximum(a[..., 0], 1e-3)
        blend._LOAD[new] = ts, np.concatenate([heat(v, stops) * a, a], -1), px, box
    return new


def tint(d, m, l):
    return [(0, hexc(d) * .25), (.18, hexc(d)), (.55, hexc(m)), (1.0, hexc(l)), (2.4, hexc(l) * 1.8 + .3)]


def motes(L, t, seed, n, x, y, rise, stops, born=(0, .5), life=(.35, .6), size=1.2, gain=2.2, sway=5):
    """sparks that float up"""
    r, it = random.Random(seed), []
    for _ in range(n):
        x0, y0, v, b, lf, ph, s = r.uniform(*x), r.uniform(*y), r.uniform(*rise), r.uniform(*born), r.uniform(*life), r.uniform(0, 6), r.uniform(.5, 1)
        z = (t - b) / lf
        if 0 < z < 1:
            q = t - b
            X, Y = x0 + sway * math.sin(ph + q * 6), y0 - v * q
            it.append((X, Y + .8 + v * .018, X, Y, size * s * .85, math.sin(math.pi * z) ** .9 * r.uniform(.35, 1)))
    sparks(L, it, stops, gain * .62)


def half(L, near, y0, flat, r):
    """mask of the near or the far half of a ring lying on its side"""
    return sstep(-1.5, 1.5, (L.Y - y0) * (1 if near else -1))


def ringed(B, L, x, y, r, w, e, t, stops, flat=.30, seed=1, dark=None, even=False):
    """a flat ring of light round a body: the far half goes behind it. even: a clean band instead of a torn front"""
    for C, near in ((B, False), (L, True)):
        m = half(C, near, y, flat, r)
        q = type(C)(C.w, C.h, C.ox, C.oy, C.px)
        rho = np.hypot(C.X - x, (C.Y - y) / flat)
        if even:
            n = sample('cloud', np.arctan2((C.Y - y) / flat, C.X - x) / TAU * 4 + t, rho / 300, seed)
            k = r - rho
            q.add(heat((np.exp(-(k / (w * .30 + .5)) ** 2) * 1.5 + np.where(k > 0, np.exp(-np.maximum(k, 0) / (w * 1.5)), np.exp(np.minimum(k, 0) / (w * .4))) * .45) * (.45 + .9 * n) * e, stops))
        else:
            shock(q, x, y, r, w, e, t, stops, flat, seed)
        if dark is not None:
            C.cover(np.exp(-((r - rho) / (w * 1.1)) ** 2) * min(1, e) * m, dark, .45)
        C.add(q.light * m[..., None])


# ------------------------------------------------------------------ the pearl of the fire dragon
def pearl(ts, px=1.5):
    """it falls with a mane of fire and lands at .16; the fire runs round in a coil and goes out"""
    BOX = (270, 250, 140, 208)
    HIT = .16
    way = lambda t: (-74 * (1 - clamp(t / HIT)) ** 1.0, -8 - 152 * (1 - clamp(t / HIT) ** 1.25))
    sp = Spray(64, 5, (110, 420), (.20, .48), a=(-math.pi + .1, -.1), born=(HIT, HIT + .05), grav=520, flat=.9)
    db = Debris(13, 4, (90, 240), (2.6, 5.6), a=(-math.pi + .3, -.3), grav=520, spread=26, born=(HIT, HIT + .02))

    def feed(f, t):
        if t < HIT + .02:
            x, y = way(t)
            x2, y2 = way(max(0, t - .03))
            d = np.hypot(f.X - x, f.Y - y)
            f.splat(np.exp(-(d / 11) ** 2) * sstep(.1, .6, sample('fine', f.X / 40, f.Y / 40 - t * 6, 3) + .3), .10, 1.6, (x2 - x) * 7, (y2 - y) * 7)
        if HIT < t < HIT + .22:                                              # a serpent of fire that runs round the place
            z = (t - HIT) / .22
            for k in range(3):
                a = k * TAU / 3 + z * 5.4
                r = 20 + 62 * out3(z)
                x, y = math.cos(a) * r, -5 + math.sin(a) * r * .36
                m = np.exp(-(((f.X - x) / 11) ** 2 + ((f.Y - y) / 7) ** 2))
                f.splat(m, .08 * (1 - z), 1.5 * (1 - z * .5), -math.sin(a) * 260 + math.cos(a) * 120, math.cos(a) * 95 - 60)
        if HIT < t < HIT + .06:
            d = np.hypot(f.X, (f.Y + 12) * 1.2)
            f.splat(np.exp(-((d - 16 - (t - HIT) * 420) / 9) ** 2) * sstep(.25, .6, sample('fine', np.arctan2(f.Y + 12, f.X) / TAU * 3, t * 4, 7)), .10, 1.7, f.X * 9, (f.Y + 12) * 9 - 60)
    sm = Sim(Fluid(*BOX, res=1.5, rise=560, cool=4.0, fade=3.0, churn=1500, swirl=15), feed)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        fl = sm.to(t)
        q = t - HIT
        # the ground
        if q > 0:
            z = clamp(q / .34)
            g = 1 - smooth(prog(q, .26, .50))
            d = np.hypot(B.X, (B.Y + 2) / .36)
            B.cover(np.exp(-(d / (34 + 40 * out3(z))) ** 2) * g, UMBER, .62)
            cracks(B, 0, -2, 78, out3(clamp(q / .10)), 2.2 * math.exp(-q * 4.5) * g, FIRE, 5, 10, .36, dark=g)
            vortex(B, 0, -2, 88, 1.5 * math.exp(-q * 5.5) * g, t, FIRE, 3, 2, 3.2, .36, .10, 1.6)
            shock(B, 0, -2, 14 + 84 * out3(z), 15 * (1 - z) + 2, 1.9 * (1 - z) ** 1.3, t, FIRE, .36, 2)
            shock(B, 0, -2, 6 + 60 * out3(clamp(q / .26)), 7 * (1 - z) + 1, 1.3 * (1 - z), t, GOLD, .36, 5)
        # the fall
        x, y = way(t)
        if q < .02:
            tx, ty = way(max(0, t - .10))
            blade(L, (tx + (tx - x) * .3, ty + (ty - y) * .3), (x, y), 13, 1.5, t, FIRE, 3, UMBER, bow=6, ragged=9)
        smoke(L, fl, UMBER, hexc('ff7a2a') * .5, .72 * (1 - smooth(prog(q, .24, .46))))
        k = smooth(prog(q, .20, .48))
        side = sstep(.95 * k, .95 * k + .22, np.clip(fl.on(L, fl.t), 0, 3)) * (1 - k)
        fire(L, fl, FIRE, 1.35, t, 1.9, body=UMBER, side=side)
        if q < .02:                                                           # two whiskers of gold wind round its tail
            for s in (0, 1):
                n = np.linspace(0, 1, 40)
                bx, by = np.array([way(max(0, t - .11 * v))[0] for v in n]), np.array([way(max(0, t - .11 * v))[1] for v in n])
                w = (13 * np.sin(n * math.pi) ** .8) * np.sin(n * 9 + s * math.pi - t * 40)
                p = np.stack([bx + w * .88, by + w * .46], 1)
                silk(L, p, 2.6 * np.sin(np.linspace(.1, math.pi, 40)) ** .7, t, (UMBER, hexc('f09a1c'), hexc('ffe9a0'), GOLD), s + 2, light=1.5)
            put(L, 'charm-pearl', int(t * 40) % 4, x, y, .82, t * 9, 1, 1.15)
            flare(L, x, y, 56, 1.0, FIRE, (0, math.pi / 2))
        if q > 0:
            flare(L, 0, -14, 150, 2.4 * math.exp(-q * 16), FIRE, (0, math.pi / 2, .6))
            rays(L, 0, -14, 84, 1.7 * math.exp(-q * 11), t, FIRE, 4, .8)
            rocks(L, db.at(q + HIT, 0, -4, 0, (.50, .62), 0), hexc('201008') * .8, hexc('ff8a30') * 1.5, (0, -20, 30), FIRE[3][1] * .4)
        sparks(L, sp.at(t, 0, -8), FIRE, 2.6)
        yield B, L


# ------------------------------------------------------------------ the eye of the thunder god
def eye(ts, px=1.5):
    """it is open the moment it is seen; the bolt is already there"""
    BOX, Y = (210, 236, 105, 196), -146
    sp = Spray(40, 8, (90, 330), (.14, .34), a=(-math.pi, 0), born=(0, .05), grav=420, flat=.9)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        o = smooth(clamp(.35 + t / .06)) * (1 - smooth(prog(t, .42, .56)))
        gone = smooth(prog(t, .50, .64))
        z = clamp(t / .34)
        # the ground
        g = 1 - smooth(prog(t, .34, .60))
        B.cover(np.exp(-(np.hypot(B.X, (B.Y + 2) / .36) / 46) ** 2) * g, NAVY, .5)
        shock(B, 0, -2, 10 + 72 * out3(z), 12 * (1 - z) + 1.6, 1.8 * (1 - z) ** 1.3, t, BOLT, .36, 3)
        r = random.Random(int(t * 60) * 7 + 1)
        for i in range(7):                                                    # it runs off over the ground
            a = i * TAU / 7 + r.uniform(-.3, .3)
            ln = r.uniform(34, 74) * (.5 + .5 * out3(clamp(t / .10)))
            lightning(B, (0, -2), (math.cos(a) * ln, -2 + math.sin(a) * ln * .36), r, 6, 1.0 * math.exp(-t * 5.5) * g, BOLT, .9, 1, 4)
        # a wreath of storm behind the eye
        d = np.hypot(L.X / 66, (L.Y - Y) / 37)
        n = .62 * sample('cloud', L.X / 150 + t * .25, L.Y / 95, 4) + .38 * sample('cloud', L.X / 62 - t * .4, L.Y / 44, 6)
        cl = sstep(.10, .95, 1.12 * (1 - d ** 1.6) + .85 * (n - .5)) * (1 - gone) * clamp(.4 + t / .06)
        L.cover(cl, NAVY * (.7 + 1.6 * n[..., None]) + BOLT[2][1] * (.22 * sstep(.45, .85, n) * (.35 + math.exp(-t * 6)))[..., None], .86)
        # the bolt, and two more on its way
        for t0, e, w in ((-.02, 1.6, 2.3), (.115, .95, 1.5), (.225, .75, 1.2)):
            q = t - t0
            if 0 <= q < .11:
                r = random.Random(int((t0 + 1) * 100) + int(t * 30))
                k = e * (1 - q / .11) ** .8
                lightning(L, (0, Y + 6), (r.uniform(-3, 3), -4), r, 17, k, BOLT, w, 4, 5)
                if t0 < 0:
                    lightning(L, (0, Y + 6), (r.uniform(-5, 5), -4), r, 12, k * .6, BOLT, .9, 2, 5)
                    blade(L, (0, Y), (0, 4), 15 * k, 1.0 * k, t, BOLT, 2, NAVY)
        flare(L, 0, -8, 120, 2.2 * math.exp(-t * 14), BOLT, (0, math.pi / 2))
        rays(L, 0, -12, 62, 1.6 * math.exp(-t * 10), t, BOLT, 6, .7)
        r = random.Random(int(t * 30) + 50)
        for i in range(3):                                                    # what is left crawls over the body
            if .06 < t < .46:
                y = r.uniform(-62, -12)
                lightning(L, (r.uniform(-22, -8), y), (r.uniform(8, 24), y + r.uniform(-16, 16)), r, 7, .8 * (1 - prog(t, .1, .46)), BOLT, .9, 0, 4)
        L.add((np.exp(-(d / .8) ** 2) * .42 * (1 - gone) * (.5 + math.exp(-t * 8)))[..., None] * BOLT[2][1])
        put(L, 'charm-eye', o, 0, Y, .66 + .10 * math.exp(-t * 16), 0, (1 - gone) * clamp(.55 + t / .05), 1.0 + .7 * math.exp(-t * 9))
        if o > .2:
            flare(L, 0, Y, 74, 1.0 * math.exp(-t * 7) * o, BOLT, (0,))
        sparks(L, sp.at(t, 0, -6), BOLT, 2.5)
        yield B, L


# ------------------------------------------------------------------ the fang of the night
def fang(ts, px=1.5):
    """one great fang of amethyst comes round in an arc and is through at .05; the cut burns black and violet, the fang goes up in shadow"""
    BOX = (216, 226, 104, 178)
    CX, CY, R, S = -36, -66, 70, 1.12
    A = lambda t: math.radians(-128 + 158 * clamp((t + .028) / .078) ** .9)
    sp = Spray(44, 3, (90, 330), (.14, .36), a=(-.9, 2.2), born=(.02, .06), grav=260, flat=.9)

    def feed(f, t):
        if t < .12:                                                           # shadow pours off the way it came
            d = np.hypot(f.X - CX, f.Y - CY)
            a = np.arctan2(f.Y - CY, f.X - CX)
            m = np.exp(-((d - R + 9) / 9) ** 2) * sstep(math.radians(-120), math.radians(-60), a) * sstep(A(t) + .1, A(t) - .2, a)
            f.splat(m * sstep(.25, .6, sample('fine', d / 40, a * 1.5 + t * 4, 4)), .24, .35, -np.sin(a) * 120 + np.cos(a) * 60, np.cos(a) * 120)
    sm = Sim(Fluid(*BOX, res=1.6, rise=170, cool=2.0, fade=2.6, churn=1400, swirl=17), feed)
    for t in ts:
        L = HD(*BOX, px)
        fl = sm.to(t)
        smoke(L, fl, NIGHT, VIOLET[2][1] * .55, .90 * (1 - smooth(prog(t, .26, .54))))
        h = A(t)
        gone = smooth(prog(t, .10, .42))
        arc(L, CX, CY, R + 4 + 6 * gone, h, min(2.6, h - math.radians(-128)) * (1 - .82 * gone) + .05, 30 * (1 - .35 * gone), 1.75 * (1 - .7 * gone), t, VIOLET, (NIGHT, VIOLET[2][1] * .35), 5, 1, 1, 1 - gone, 2.6, .94)
        rest = smooth(prog(t, .14, .34))
        if rest < 1:
            tip = (CX + math.cos(h) * R, CY + math.sin(h) * R)
            d = h + math.pi / 2 - .16
            ln = 80.5 * S
            x, y = tip[0] - math.cos(d) * ln, tip[1] - math.sin(d) * ln
            n = sample('fine', L.X / 46, L.Y / 46, 9)
            q = HD(*BOX, px)
            put(q, 'charm-fang', t < .10, x, y, S, d - math.radians(104.4), 1, np.array([.80, .62, 1.0], np.float32) * (1 + .5 * math.exp(-t * 14)))
            k = sstep(rest * 1.3 - .16, rest * 1.3 + .04, n) if rest > 0 else np.ones_like(n)          # it is eaten by the dark, violet at the rim
            k = k * sstep(10, 40, (L.X - x) * math.cos(d) + (L.Y - y) * math.sin(d) + 16 * (n - .5))                # and comes out of it
            m = (q.a * k)[..., None]
            L.light *= 1 - m
            L.c = L.c * (1 - m) + q.c * k[..., None]
            L.a = L.a * (1 - m[..., 0]) + m[..., 0]
            if rest > 0:
                L.add(heat(q.a * k ** .3 * np.exp(-((n - rest * 1.3 + .04) / .06) ** 2) * 1.5, VIOLET))
        q = t - .035
        if q > 0:
            c = 1 - smooth(prog(q, .16, .42))
            blade(L, (-24, -16), (36, -54), 5.5 * c ** .7 + .2, .80 * c * (.45 + .55 * math.exp(-q * 8)), t, VIOLET, 4, NIGHT, bow=-7)
            flare(L, 8, -38, 96, 1.7 * math.exp(-q * 15), VIOLET, (-.55, math.pi / 2 - .55))
            z = clamp(q / .24)
            hoop(L, 8, -38, 10 + 40 * out3(z), 8 * (1 - z) + 1.2, 1.2 * (1 - z) ** 1.5, t, VIOLET, 5, .92, dark=NIGHT)
        sparks(L, sp.at(t, 6, -40), VIOLET, 2.4)
        yield L


# ------------------------------------------------------------------ the rose of blood
def thorn(ts, px=1.5):
    """a briar draws tight round the one who struck, a rose opens on it and lets its petals go"""
    BOX = (190, 180, 95, 126)
    for s in ('near', 'far'):
        dyed(f'lucien-thorns-{s}', f'relic-briar-{s}', tint('24030a', '8c0c20', 'e8505a'))
    pet = dyed('linxue-petal', 'relic-petal', tint('1c0106', '9c0820', 'f0404e'))
    r = random.Random(12)
    P = [(r.uniform(0, TAU), r.uniform(60, 170), r.uniform(.30, .52), r.uniform(0, 6), r.uniform(-8, 8), r.uniform(.36, .60)) for _ in range(18)]
    sp = Spray(34, 6, (80, 280), (.14, .32), born=(.02, .07), grav=240, flat=.9)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        k = 1 + 1.1 * (1 - out3(clamp((t + .03) / .09)))
        a = clamp((t + .03) / .05) * (1 - smooth(prog(t, .38, .56)))
        for C, side in ((B, 'far'), (L, 'near')):
            for y, s, ph in ((-24, 1.05, 0), (-50, .92, .5)):
                put(C, f'relic-briar-{side}', .35, 0, y + 79 * s * k, s * k, .10 * math.sin(ph * 9) * (1 if ph else -1), a, 1.0 + 1.6 * math.exp(-t * 11))
        q = t - .02
        if q > 0:
            z = clamp(q / .24)
            flare(L, 0, -40, 110, 1.9 * math.exp(-q * 13), BLOOD, (0, math.pi / 2, math.pi / 4))
            for i in range(13):                                               # thorns shoot out of the flower
                an = i * TAU / 13 + .2 + .1 * math.sin(i * 5)
                c = 1 - smooth(prog(q, .10, .30))
                ln = (24 + 9 * (i % 3)) * out3(clamp(q / .06)) * (.4 + .6 * c)
                ux, uy = math.cos(an), math.sin(an) * .95
                b0, w = 14, 4.2 * c
                p = [(ux * b0 - uy * w, -40 + uy * b0 + ux * w), (ux * (b0 + ln * .5) - uy * w * .42, -40 + uy * (b0 + ln * .5) + ux * w * .42), (ux * (b0 + ln) - uy * 2.5, -40 + uy * (b0 + ln) + ux * 2.5),
                     (ux * (b0 + ln * .5) + uy * w * .62, -40 + uy * (b0 + ln * .5) - ux * w * .62), (ux * b0 + uy * w, -40 + uy * b0 - ux * w)]
                m = L.poly(p) * c
                g = np.clip(((L.X * ux + (L.Y + 40) * uy) - b0) / max(ln, 1), 0, 1)
                L.cover(m, hexc('30040c') + (hexc('d81430') - hexc('30040c')) * g[..., None] ** 1.5, .97)
                L.add(heat(L.streaks([(*p[0], *p[1], .8, .5 * c), (*p[1], *p[2], .8, 1.0 * c)]) * (.9 + 1.4 * math.exp(-q * 10)), BLOOD))
            rays(L, 0, -40, 58, 1.3 * math.exp(-q * 12), t, BLOOD, 5)
            hoop(L, 0, -40, 12 + 46 * out3(z), 8 * (1 - z) + 1.2, 1.3 * (1 - z) ** 1.5, t, BLOOD, 5, .94, dark=TAR)
            o = smooth(clamp(q / .20))
            gone = smooth(prog(q, .30, .46))
            put(L, 'charm-rose', o, 0, -40, (.36 + .26 * out3(clamp(q / .20))) * (1 + .15 * gone), .5 - t * .9, clamp(q / .03) * (1 - gone), np.array([.82, .42, .48], np.float32) * (1 + 1.6 * math.exp(-q * 13)))
        for an, v, s, ph, w, lf in P:
            u = (t - .20) / lf
            if 0 < u < 1:
                d = 14 + v * (t - .20) * (1 - .45 * u)
                put(L, pet, (ph / TAU + u * 1.4) % 1, math.cos(an) * d, -40 + math.sin(an) * d * .9 + 60 * (t - .20) ** 2, s, ph + w * u, min(1, u * 8) * min(1, (1 - u) * 3), 1.0)
        sparks(L, sp.at(t, 0, -40), BLOOD, 2.4)
        yield B, L


# ------------------------------------------------------------------ the eternal aegis
def aegis(ts, px=1.5):
    """the shield comes down before the wounded, light runs round its edge; it stays as a glow and rises as stars"""
    BOX = (210, 212, 105, 160)
    LAND = .10
    sp = Spray(34, 5, (60, 220), (.20, .42), born=(LAND, LAND + .04), grav=120, flat=.9)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        u = clamp(t / LAND)
        q = t - LAND
        gone = smooth(prog(t, .62, .94))
        e = math.exp(-max(0, q) * 9) * (q > 0)
        y = -44 - 66 * (1 - u ** 1.7)
        # behind: a fan of light and the ring on the ground
        if q > 0:
            z = clamp(q / .40)
            rays(B, 0, -46, 92, .95 * (1 - gone) * (.35 + .65 * math.exp(-q * 4)), t * .25, GOLD, 5, 1.0, inner=.30)
            B.add((np.exp(-((B.X / 52) ** 2 + ((B.Y + 44) / 60) ** 2) * 1.4) * .30 * (1 - gone))[..., None] * SAPPHIRE[2][1])
            ringed(B, L, 0, -2, 16 + 58 * out3(z), 11 * (1 - z) + 1.6, 1.7 * (1 - z) ** 1.2, t, SAPPHIRE, .34, 3, NAVY)
            ringed(B, L, 0, -2, 46, 3.0, 1.0 * (1 - gone) * clamp(q / .1), t, GOLD, .34, 6, even=True)
        al = clamp(t / .05) * (1 - .42 * smooth(prog(q, .16, .34))) * (1 - gone)
        if u < 1:
            for x in (-34, 0, 34):
                blade(L, (x, y - 104 + abs(x) * .6), (x, y + 6), 15, .8 * u, t, SAPPHIRE, 2 + abs(x), NAVY)
        put(L, 'charm-ward', q > 0 and q < .40, 0, y - 10 * gone, (.98 + .30 * (1 - u)) * (1 + .05 * e), 0, al, .95 + 1.1 * e)
        if 0 < q < .42:                                                       # light that runs down both edges and meets at the point
            z = clamp(q / .30)
            for s in (-1, 1):
                w = curve([(0, -80), (s * 30, -83), (s * 29, -52), (s * 17, -22), (0, 3)], 60)
                j = int(z * 59)
                i0 = max(0, j - 16)
                if j > i0 + 1:
                    n = j - i0
                    L.add(heat(L.streaks([(*w[i0 + m], *w[i0 + m + 1], 2.4 * m / n, (m / n) ** 1.5 * (1 - prog(q, .28, .42))) for m in range(n)]) * 2.8, GOLD))
        flare(L, 0, y, 130, 2.1 * e, GOLD, (0, math.pi / 2))
        if q > .1:
            z = (q - .14) / .30                                               # a gleam goes over the glass
            if 0 < z < 1:
                g = np.exp(-(((L.X * .8 + (L.Y + 44) * .5) - (-46 + 92 * z)) / 5) ** 2) * sstep(30, 22, np.abs(L.X)) * sstep(44, 30, np.abs(L.Y + 44))
                L.add((g * .8 * math.sin(math.pi * z))[..., None] * SAPPHIRE[4][1])
        motes(L, t, 9, 34, (-46, 46), (-86, -6), (30, 84), GOLD, (.40, .72), (.26, .44), 1.5, 2.4)
        sparks(L, sp.at(t, 0, -44), SAPPHIRE, 2.2)
        yield B, L


# ------------------------------------------------------------------ the heart of the jade mountain
def heart(ts, px=1.5):
    """peaks of jade stand up behind him, chips of it circle his body, his heart beats twice as stone"""
    BOX = (240, 190, 120, 146)
    r = random.Random(3)
    CH = [(i * TAU / 9 + r.uniform(-.2, .2), r.uniform(34, 46), r.uniform(-64, -14), r.uniform(.42, .72), r.randrange(48), r.uniform(-3, 3)) for i in range(9)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        up = out3(clamp(t / .26))
        gone = smooth(prog(t, .66, .98))
        beat = sum(math.exp(-((t - b) / .055) ** 2) * k for b, k in ((.24, 1.0), (.36, .55), (.60, .8)))
        # the mountain comes out of the mist and goes back into it
        n = .6 * sample('cloud', B.X / 170 + t * .10, B.Y / 80, 5) + .4 * sample('cloud', B.X / 70 - t * .16, B.Y / 38, 7)
        B.cover(np.exp(-((B.X / 92) ** 2 + ((B.Y + 6) / 26) ** 2)) * .5 * (1 - gone), PINE, .8)
        q = HD(*BOX, px)
        put(q, 'jade-peaks', 0, 0, 6 + 92 * (1 - up) + 30 * gone, .30, 0, clamp(t / .06), .55 + .85 * beat + .35 * (1 - up))
        m = (sstep(6, -26, B.Y + 34 * (n - .5)) * (1 - gone))[..., None]          # their feet are lost in the mist
        B.light *= 1 - q.a[..., None] * m
        B.c = B.c * (1 - q.a[..., None] * m) + q.c * m
        B.a = B.a * (1 - q.a * m[..., 0]) + q.a * m[..., 0]
        B.add((sstep(.25, 1.0, n) * np.exp(-((B.Y + 12) / 17) ** 2) * sstep(114, 40, np.abs(B.X)) * .62 * up * (1 - gone))[..., None] * JADE[3][1])
        z = clamp((t - .02) / .42)
        ringed(B, L, 0, -2, 20 + 74 * out3(z), 13 * (1 - z) + 1.8, 1.7 * (1 - z) ** 1.2, t, JADE, .34, 3, PINE)
        ringed(B, L, 0, -2, 44 + 3 * beat, 3.2, (.9 + .9 * beat) * (1 - gone) * up, t, JADE, .34, 7, even=True)
        # chips on their round
        for a, rr, y, s, i, w in CH:
            an = a + t * (3.4 + .3 * w)
            c = math.sin(an)
            rise = out3(clamp((t - .03) / .22))
            put(L if c > 0 else B, 'jade-chips', (i // 12 * 12 + int(i + t * 22) % 12), math.cos(an) * rr * (.5 + .5 * rise), (y * rise) + c * 11, s * (1 + .18 * c), a * 3 + w * t, (1 - gone) * clamp(t / .08), .95 + .9 * beat)
        # the beat
        for b in (.24, .60):
            q = t - b
            if 0 < q < .30:
                v = q / .30
                hoop(L, 0, -42, 8 + 46 * out3(v), 9 * (1 - v) + 1.4, 1.35 * (1 - v) ** 1.4, t, JADE, 4, .92, dark=PINE)
        flare(L, 0, -42, 92, 1.25 * beat, JADE, (0, math.pi / 2))
        L.add((np.exp(-((L.X / 17) ** 2 + ((L.Y + 40) / 34) ** 2)) * (.12 + .42 * beat) * (1 - gone) * up)[..., None] * JADE[3][1])
        m = .6 * sample('cloud', L.X / 150 - t * .16, L.Y / 60 + .4, 8) + .4 * sample('cloud', L.X / 60 + t * .2, L.Y / 30, 9)
        L.add((sstep(.22, 1.0, m) * np.exp(-((L.Y + 3) / 9) ** 2) * sstep(104, 30, np.abs(L.X)) * .42 * up * (1 - gone))[..., None] * JADE[4][1])
        motes(L, t, 5, 26, (-60, 60), (-30, 0), (40, 120), JADE, (.05, .62), (.3, .5), 1.4, 2.2)
        yield B, L


# ------------------------------------------------------------------ the lotus of rebirth
def lotus(ts, px=1.5):
    """it opens round the feet; dew lifts from it, gathers over the head and falls back as life"""
    BOX = (190, 200, 95, 158)
    r = random.Random(8)
    DEW = [(r.uniform(-30, 30), r.uniform(.12, .46), r.uniform(.36, .52), r.uniform(1.5, 3.0), r.uniform(0, 6)) for _ in range(15)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        o = smooth(clamp(t / .36))
        gone = smooth(prog(t, .74, .98))
        e = 1 - gone
        z = clamp(t / .50)
        ringed(B, L, 0, -1, 14 + 66 * out3(z), 8 * (1 - z) + 2.0, 1.4 * (1 - z) ** 1.2, t, JADE, .34, 3, PINE, True)
        z2 = clamp((t - .20) / .50)
        if z2 > 0:
            ringed(B, L, 0, -1, 10 + 58 * out3(z2), 6 * (1 - z2) + 1.6, 1.1 * (1 - z2) ** 1.2, t, ROSE, .34, 5, even=True)
        B.cover(np.exp(-(np.hypot(B.X / 50, (B.Y + 1) / 17)) ** 2) * o * e, PINE, .5)
        B.add((np.exp(-((B.X / 36) ** 2 + ((B.Y + 40) / 58) ** 2) * 1.3) * .42 * o * e)[..., None] * ROSE[2][1])
        put(B, 'linxue-cradle-far', o, 0, 2, .74, 0, clamp(t / .05) * e, .86 + .35 * math.exp(-((t - .34) / .10) ** 2))
        put(L, 'linxue-cradle-near', o, 0, 2, .74, 0, clamp(t / .05) * e, .86 + .35 * math.exp(-((t - .34) / .10) ** 2))
        for x, b, lf, s, ph in DEW:                                           # round drops with a light in them
            v = (t - b) / lf
            if 0 < v < 1:
                X, Y = x * (1 - .75 * v ** 2) + 3 * math.sin(ph + v * 7), -8 - 92 * out3(v) * (1 - .10 * v)
                a = math.sin(math.pi * min(1, v * 1.05)) ** .6
                d = np.hypot(L.X - X, L.Y - Y) / s
                L.cover(np.clip((1 - d) * s * L.k * .5 + .5, 0, 1) * a, ROSE[3][1] * .30 + JADE[4][1] * .16, .5)
                L.add(heat((np.exp(-((d - .85) / .22) ** 2) * .9 + np.exp(-(np.hypot(L.X - X + s * .35, L.Y - Y + s * .35) / (s * .3)) ** 2) * 2.6 + np.exp(-(d / 2.2) ** 2) * .35) * a, ROSE))
        q = t - .52
        if q > -.10:                                                          # a small crown of light over the head, then it goes through the body
            k = smooth(clamp((q + .10) / .10)) * (1 - smooth(prog(q, .04, .16)))
            flare(L, 0, -98, 86, 1.9 * k, ROSE, (0, math.pi / 2))
        if q > 0:
            v = clamp(q / .24)
            y = -98 + 96 * v
            L.add((np.exp(-((L.Y - y) / 9) ** 2) * np.exp(-(L.X / 17) ** 2) * .42 * (1 - v) ** .6)[..., None] * ROSE[3][1])
            ringed(B, L, 0, y, 17 + 16 * v, 3.4, 1.7 * (1 - v) ** .8, t, ROSE, .32, 3, even=True)
        motes(L, t, 4, 30, (-40, 40), (-20, 0), (50, 130), ROSE, (.10, .62), (.3, .48), 1.4, 2.2)
        yield B, L


# ------------------------------------------------------------------ the bell of the dawn
def bell(ts, px=1.5):
    """two tolls: the sound comes down over the ally as rings of gold and closes round the feet"""
    BOX, Y = (190, 232, 95, 190), -156
    TOLL = (.12, .44)
    quill = dyed('lucien-quill', 'relic-plume', tint('8a6a3a', 'fff0c8', 'fffdf0'))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        al = smooth(clamp(t / .07)) * (1 - smooth(prog(t, .78, 1.0)))
        sw = .46 * math.sin((t - .04) / .32 * math.pi) * (1 - .35 * t)
        hit = sum(math.exp(-max(0, t - b) * 9) * (t >= b) for b in TOLL)
        # the first light of the day falls from it
        for C, k in ((B, .9), (L, .28)):
            y = (C.Y - Y - 44) / 112
            w = 13 + 30 * np.clip(y, 0, 1)
            n = sample('ridge', C.X / (w * 5) + .3, .2 + t * .15, 6)
            C.add(heat(np.exp(-(C.X / w) ** 4) * sstep(0, .12, y) * sstep(1.12, .85, y) * (.25 + .5 * n) * k * al * (.55 + .6 * hit), GOLD))
        for i, b in enumerate(TOLL):
            for j in range(3):                                                # three rings to a toll
                q = t - b - j * .055
                if 0 < q < .40:
                    v = q / .40
                    y = Y + 50 + 104 * v ** .9
                    ringed(B, L, 0, y, 13 + 36 * out3(v), 4.4 * (1 - v) + 1.8, (1.7 - .4 * j) * (1 - v) ** .9 * (1 if i else .85), t, GOLD, .30, 3 + j, UMBER if j == 0 else None, True)
        q = t - .52
        if q > 0:                                                             # the ward it leaves
            z = clamp(q / .30)
            ringed(B, L, 0, -2, 62 - 20 * out3(z), 4 + 6 * (1 - z), 1.8 * smooth(clamp(q / .08)) * (1 - smooth(prog(q, .24, .48))), t, GOLD, .34, 9, UMBER, True)
        c, s = math.cos(sw), math.sin(sw)
        for side in (-1, 1):                                                  # small wings at its shoulders
            for i in range(5):
                a = -1.15 + i * .34 + .14 * math.sin(t * 13)
                px_, py_ = side * 9, 26
                x, y = px_ * c - py_ * s, px_ * s + py_ * c
                ln = 30 - 3.4 * i
                an = (a if side > 0 else math.pi - a) + sw * .5
                put(B, quill, 6, x + math.cos(an) * ln * .55, Y + y + math.sin(an) * ln * .55, ln / 46, an, al, 1.0 + .5 * hit)
        put(L, 'charm-bell', max(-1, min(1, -2.6 * math.cos((t - .04) / .32 * math.pi))) * -1, 0, Y, .74, sw, al, .95 + .55 * hit)
        flare(L, -s * 50, Y + 50 * c, 104, 1.6 * hit * al, GOLD, (0, math.pi / 2))
        motes(L, t, 6, 34, (-34, 34), (-104, -20), (-90, -30), GOLD, (.14, .70), (.26, .44), 1.4, 2.2)
        yield B, L


# ------------------------------------------------------------------ the lantern of souls
def lantern(ts, px=1.5):
    """what clings to him is drawn out as black smoke and burns up in the lantern; then its light goes over him"""
    BOX, Y = (190, 226, 95, 186), -168
    FULL = .46
    r = random.Random(5)
    W = [(r.uniform(-26, 26), r.uniform(-58, -6), r.uniform(0, .16), r.uniform(-1, 1), i % 2 * 2 - 1) for i in range(8)]
    SP = [(i * TAU / 7 + .3, r.uniform(.8, 1.15), r.uniform(0, 6)) for i in range(7)]
    def feed(f, t):
        if t < .40:
            for x0, y0, b, bend, s in W:
                u = clamp((t - b) / .27)
                if 0 < u < 1:
                    p = curve([(x0, y0), (x0 + s * 24, y0 - 22), (s * 26 * abs(bend) + 8 * s, -88), (s * 7, Y + 56), (0, Y + 44)], 60)
                    j = min(57, int(u ** 1.15 * 58))
                    x, y = p[j]
                    vx, vy = (p[j + 1] - p[j]) * 210
                    m = np.exp(-(((f.X - x) / 6.4) ** 2 + ((f.Y - y) / 6.4) ** 2)) * sstep(.15, .7, sample('fine', f.X / 34 + b * 9, f.Y / 34 - t * 5, 5))
                    f.splat(m, .20, .22, vx, vy)
        d = np.hypot(f.X, f.Y - Y - 40)                                       # the lantern draws it in
        if t < .50:
            k = np.exp(-((d - 22) / 18) ** 2) * .22
            f.u += k * (-f.X / (d + 4)) * 46
            f.v += k * (-(f.Y - Y - 40) / (d + 4)) * 46
            f.d *= 1 - .5 * np.exp(-(d / 12) ** 2)
    sm = Sim(Fluid(*BOX, res=1.6, rise=60, cool=2.0, fade=1.6, churn=900, swirl=16), feed)
    for t in ts:
        L = HD(*BOX, px)
        al = smooth(clamp(t / .08)) * (1 - smooth(prog(t, .84, 1.03)))
        e = math.exp(-max(0, t - FULL) * 6) * (t >= FULL)
        sway = .16 * math.sin(t * 6.4) * (1 - .4 * t)
        lx, ly = -math.sin(sway) * 40, Y + 40
        L.add((np.exp(-(np.hypot(L.X - lx, L.Y - ly) / 44) ** 2) * (.22 + .5 * e) * al)[..., None] * SOUL[2][1])
        fl = sm.to(t)
        smoke(L, fl, NIGHT * .5, VIOLET[2][1] * .30 + .015, .93 * (1 - smooth(prog(t, FULL - .06, FULL + .06))), side=1.15)
        L.add(heat(np.clip(fl.on(L, fl.t), 0, 1) * .40 * (1 - smooth(prog(t, FULL - .10, FULL))), VIOLET))
        put(L, 'charm-lantern', int(t * 20) % 4, 0, Y, .74, sway, al, np.array([1.0, .86, .66], np.float32) * (.86 + .5 * e) + np.array([0, .04, .22], np.float32))
        flare(L, lx, ly, 120, 1.6 * e + .16 * al, SOUL, (0, math.pi / 2))
        q = t - FULL
        if q > 0:
            z = clamp(q / .34)                                                # the clear light sinks through him
            y = ly + 26 + (134 - 10) * z
            L.add((np.exp(-((L.Y - y + 16) / 24) ** 2) * np.exp(-(L.X / 20) ** 2) * .40 * (1 - z) ** .5)[..., None] * SOUL[3][1])
            shock(L, 0, y, 18 + 12 * z, 4, 1.5 * (1 - z) ** .7, t, SOUL, .32, 3)
            v = clamp(q / .50)
            hoop(L, lx, ly, 12 + 54 * out3(v), 9 * (1 - v) + 1.4, 1.5 * (1 - v) ** 1.5, t, SOUL, 6, 1.0, dark=NAVY)
            for a, d, ph in SP:                                               # souls set free
                k = clamp(q / .56)
                if k < 1:
                    R = 20 + 40 * out3(k) * d
                    X, Yy = lx + math.cos(a + k * 1.6) * R, ly + 8 + math.sin(a + k * 1.6) * R * .62 - 20 * k
                    f = sample('fine', L.X / 16 + ph, L.Y / 22 + t * 3, 3)
                    dy = (L.Y - Yy)
                    b_ = np.exp(-(((L.X - X + 2.2 * np.sin(dy * .24 + t * 20 + ph) * np.clip(-dy / 12, 0, 1)) / (3.6 * np.clip(1 + dy / 17, .05, 1))) ** 2)) * sstep(-17, -5, dy) * sstep(5.5, 2.5, dy)
                    L.add(heat(b_ * (.35 + .65 * f) * 1.15 * math.sin(math.pi * min(1, k * 1.1 + .12)), SOUL))
        motes(L, t, 8, 26, (-26, 26), (-96, -8), (24, 70), SOUL, (.50, .72), (.26, .42), 1.4, 2.4)
        yield L


# ------------------------------------------------------------------ the hourglass of fate
def glass(ts, px=1.5):
    """the hands race back round the dial, the sand climbs, and at the full hour it all goes into him"""
    BOX, Y, R = (170, 224, 85, 184), -118, 44
    FULL = .66
    for t in ts:
        L = HD(*BOX, px)
        al = smooth(clamp(t / .08)) * (1 - smooth(prog(t, FULL + .02, FULL + .20)))
        e = math.exp(-abs(t - FULL) * 11)
        run = smooth(clamp(t / FULL))
        shrink = 1 - .55 * smooth(prog(t, FULL, FULL + .20))
        rr = R * out3(clamp(t / .14)) * shrink
        L.cover(np.exp(-(np.hypot(L.X, L.Y - Y) / (rr * .92 + 1)) ** 6) * al, NIGHT, .58)
        L.add((np.exp(-(np.hypot(L.X, L.Y - Y) / (rr * .9 + 1)) ** 2) * .32 * al)[..., None] * VIOLET[2][1])
        vortex(L, 0, Y, rr * 1.02 + 2, .85 * al, -t * 1.6, VIOLET, 4, 3, -2.0, 1.0, .16, -1.0)
        hoop(L, 0, Y, rr + 2.5, 3.0, 1.7 * al, -t, VIOLET, 3, 1.0, dark=NIGHT)
        hoop(L, 0, Y, rr - 8.5, 1.5, .8 * al, t, GOLD, 5, 1.0)
        it, spin = [], -run * 5.0
        for i in range(60):                                                   # the dial turns the wrong way
            a = i * TAU / 60 + spin * .32
            big = i % 5 == 0
            r0, r1 = rr - (7.4 if big else 3.4), rr - 1.2
            it.append((math.cos(a) * r0, Y + math.sin(a) * r0, math.cos(a) * r1, Y + math.sin(a) * r1, 1.3 if big else .55, 1.0 if big else .5))
        L.add(heat(L.streaks(it) * 1.15 * al, GOLD))
        for a, ln, w, n in ((spin * 3.6 - 1.2, rr * .84, 1.7, 11), (spin * .55 - 2.2, rr * .60, 2.3, 6)):      # hands, with the time they have wiped out behind them
            for j in range(n - 1, 0, -1):
                b = a + j * .085 * (1 - run * .5)
                blade(L, (0, Y), (math.cos(b) * ln * 1.02, Y + math.sin(b) * ln * 1.02), 1.6, .32 * (1 - j / n) ** 1.4 * al, t, VIOLET, 2)
            c, s_ = math.cos(a), math.sin(a)
            m = L.poly([(-c * 7 - s_ * w * .5, Y - s_ * 7 + c * w * .5), (c * ln * .72 - s_ * w, Y + s_ * ln * .72 + c * w), (c * ln, Y + s_ * ln), (c * ln * .72 + s_ * w, Y + s_ * ln * .72 - c * w), (-c * 7 + s_ * w * .5, Y - s_ * 7 - c * w * .5)])
            L.cover(m * al, GOLD[2][1] * .9, 1)
            L.add(heat(m * .55 * al, GOLD))
        put(L, 'charm-glass', clamp((t - .10) / (FULL - .14)), 0, Y, .84 * (.86 + .14 * out3(clamp(t / .12))) * (.6 + .4 * shrink), -.10 * math.sin(t * 9) * (1 - run), al, .92 + .6 * e)
        flare(L, 0, Y, 130, 1.5 * e * (t > FULL - .1), VIOLET, (0, math.pi / 2))
        q = t - FULL
        if q > 0:
            z = clamp(q / .26)
            y = Y + 112 * z ** .8
            for j in range(3):
                yy = y - 15 * j
                if yy > Y + 20:
                    shock(L, 0, yy, 27 - 5 * z, 4, (1.6 - .4 * j) * (1 - z) ** .7, t, VIOLET, .32, 4 + j)
            L.add((np.exp(-((L.Y - y + 14) / 26) ** 2) * np.exp(-(L.X / 19) ** 2) * .40 * (1 - z) ** .6)[..., None] * VIOLET[3][1])
        motes(L, t, 7, 30, (-30, 30), (-88, -20), (50, 120), VIOLET, (.02, .66), (.26, .42), 1.4, 2.3, 4)
        motes(L, t, 17, 16, (-22, 22), (-70, -10), (-10, 30), GOLD, (FULL, FULL + .10), (.16, .28), 1.4, 2.4, 4)
        yield L


# ------------------------------------------------------------------ the core of a broken star
def star(ts, px=1.5):
    """splinters of it come back from all sides, lock into a star, and its light runs down into him"""
    BOX, Y = (190, 230, 95, 188), -118
    LOCK = .24
    shard = dyed('nyra-lone', 'relic-splinter', tint('0a1260', '2a74ff', 'c4ecff'))
    core = dyed('elira-star', 'relic-star', [(0, hexc('02062c') * .4), (.25, hexc('04105a')), (.70, hexc('1450e8')), (1.15, hexc('5ab4ff')), (2.6, hexc('d8f4ff') * 1.6)])
    gilt = 'elira-star'
    r = random.Random(6)
    P = [(i * TAU / 12 + r.uniform(-.15, .15), r.uniform(56, 82), r.uniform(.42, .74), r.randrange(8), r.uniform(0, .05), r.uniform(.7, 1.3)) for i in range(12)]
    sp = Spray(44, 9, (70, 280), (.16, .40), born=(LOCK, LOCK + .04), grav=60, flat=1)
    for t in ts:
        L = HD(*BOX, px)
        q = t - LOCK
        e = math.exp(-max(0, q) * 9) * (q > 0)
        gone = smooth(prog(t, .52, .74))
        L.cover(np.exp(-(np.hypot(L.X, L.Y - Y) / 40) ** 4) * smooth(clamp(t / .12)) * (1 - gone), NAVY, .42)
        vortex(L, 0, Y, 66, .75 * smooth(clamp(t / .12)) * (1 - clamp(q / .10)), t, SAPPHIRE, 3, 2, 2.2, 1.0, .10, 1.3)
        for a, d, s, i, b, w in P:
            u = clamp((t - b) / (LOCK - b)) ** 1.8
            if u < 1:
                an = a + 1.9 * u * w
                R = d * (1 - u) + 4
                x, y = math.cos(an) * R, Y + math.sin(an) * R
                blade(L, (x + math.cos(an - .35) * 26, y + math.sin(an - .35) * 26), (x, y), 3.4 * s, .55 * clamp(t / .06), t, SAPPHIRE, i, NAVY)
                put(L, shard, i, x, y, s, an + math.pi / 2, clamp(t / .05), 1.15)
        if q > 0:
            k = out3(clamp(q / .09))
            tw = .9 * (1 - out3(clamp(q / .45)))
            z = clamp(q / .36)
            hoop(L, 0, Y, 12 + 50 * out3(z), 9 * (1 - z) + 1.4, 1.7 * (1 - z) ** 1.5, t, SAPPHIRE, 5, 1.0, dark=NAVY)
            rays(L, 0, Y, 74, .95 * math.exp(-q * 9), t, SAPPHIRE, 3, inner=.18)
            put(L, gilt, 0, 0, Y, .60 * k, math.pi / 4 + tw, (1 - gone), .66 + .4 * e)
            put(L, core, 0, 0, Y, .84 * k * (1 + .12 * e), tw, (1 - gone), .92 + .6 * e)
            flare(L, 0, Y, 170, 1.25 * e + .16 * (1 - gone), SAPPHIRE, (tw, tw + math.pi / 2))
            v = clamp((q - .06) / .22)                                        # down into him
            if v > 0:
                y1 = Y + 12 + 96 * smooth(v)
                y0 = Y + 12 + 96 * smooth(clamp((q - .20) / .26))
                if y1 - y0 > 3:
                    blade(L, (0, y0 - 8), (0, y1 + 8), 8, .85, -t, SAPPHIRE, 4, NAVY)
                    for i in range(3):                                          # rings that slide down the ray
                        yy = y0 + (y1 - y0) * (i + .5) / 3
                        shock(L, 0, yy, 11 + 3 * i, 3, 1.1, t, SAPPHIRE, .32, 3 + i)
            z = clamp((q - .22) / .26)
            if z > 0:
                hoop(L, 0, -40, 8 + 34 * out3(z), 7 * (1 - z) + 1.2, 1.5 * (1 - z) ** 1.3, t, SAPPHIRE, 6, .94)
                flare(L, 0, -40, 80, 1.5 * (1 - z) ** 2, SAPPHIRE, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, Y), SAPPHIRE, 2.5)
        motes(L, t, 3, 22, (-24, 24), (-70, -8), (30, 80), SAPPHIRE, (.44, .62), (.18, .30), 1.4, 2.4)
        yield L


# ------------------------------------------------------------------ the chalice of the blood moon
def cup(ts, px=1.5):
    """under a red crescent the blood of the fallen winds up into the cup; when it is full it spills as light over him"""
    BOX, Y = (190, 236, 95, 192), -134
    FULL = .48
    moon = dyed('sickle-moon', 'relic-crescent', tint('2c020a', '8a0c1e', 'e04048'))
    for t in ts:
        L = HD(*BOX, px)
        al = smooth(clamp(t / .08)) * (1 - smooth(prog(t, .82, 1.02)))
        e = math.exp(-max(0, t - FULL) * 7) * (t >= FULL)
        fill = smooth(clamp((t - .12) / (FULL - .12)))
        L.cover(np.exp(-(np.hypot(L.X / 40, (L.Y - Y - 2) / 42)) ** 4) * al, TAR, .46)
        L.add((np.exp(-(np.hypot(L.X, L.Y - Y + 4) / 40) ** 2) * (.34 + .3 * e) * al)[..., None] * BLOOD[2][1])
        put(L, moon, 0, 0, Y - 12, .62 + .05 * e, .30 - .25 * t, al, .58 + .5 * e)
        for k in range(3):                                                    # it winds up round him in threads, a heavy drop at the head of each
            u = clamp((t - .03 * k) / .42)
            if 0 < u and t < FULL + .08:
                n = np.linspace(0, 1, 150)
                th = k * TAU / 3 + 2.2 + n * (6.2 + .5 * k)
                rad = 44 * (1 - n) ** .55 * (.35 + .65 * np.minimum(1, n * 5)) + 5
                top = Y - 5
                p = np.stack([np.cos(th) * rad, -2 + (top + 2) * n ** .92 + np.sin(th) * rad * .30], 1)
                hi = smooth(clamp(u / .92)) ** .8
                lo = max(0, hi - .46 + .10 * u)
                near = np.sin(th) > -.12
                s = np.clip((n - lo) / max(hi - lo, .02), 0, 1)
                w = (3.6 - 1.4 * n) * s ** 1.5 * np.minimum(1, (1 - s) * 9) ** .6 * ((n > lo) & (n < hi))
                for vis, lt in ((~near, .45), (near, 1.05)):
                    strands(L, p, np.where(vis, w * (.75 if lt < 1 else 1), 0), t, (hexc('1c0208'), hexc('9a0a1e'), hexc('ff6a5a'), BLOOD), k + 2, light=lt, gain=.7 * lt)
                j = int(clamp(hi) * 149)
                flare(L, p[j, 0], p[j, 1], 22, .9 * (hi < .99), BLOOD, (0, math.pi / 2))
        put(L, 'charm-cup', fill, 0, Y, .84, .05 * math.sin(t * 8), al, .95 + .75 * e)
        L.add((np.exp(-((L.X / 13) ** 2 + ((L.Y - Y + 1) / 4) ** 2)) * (.5 * fill + 1.6 * e) * al)[..., None] * BLOOD[4][1])
        flare(L, 0, Y - 2, 130, 2.1 * e, BLOOD, (0, math.pi / 2))
        q = t - FULL
        if q > 0:                                                             # it runs over: a curtain of light round the body
            z, f = smooth(clamp(q / .20)), smooth(prog(q, .16, .40))
            y0, y1 = Y + 4 + 128 * f, Y + 4 + 128 * z
            w = 12 + 15 * np.clip((L.Y - Y) / 120, 0, 1)
            n = sample('ridge', L.X / 60 + .4, L.Y / 260 - t * 2.4, 5)
            m = np.exp(-(np.abs(L.X) / w) ** 3) * sstep(y0 - 12, y0 + 12, L.Y) * sstep(y1 + 8, y1 - 8, L.Y)
            L.add(heat(m * (.22 + 1.3 * n ** 1.6) * .9, BLOOD))
            v = clamp((q - .16) / .34)
            if v > 0:
                shock(L, 0, -2, 10 + 46 * out3(v), 9 * (1 - v) + 1.4, 1.5 * (1 - v) ** 1.3, t, BLOOD, .34, 4)
        motes(L, t, 11, 34, (-32, 32), (-80, -4), (34, 100), BLOOD, (FULL + .06, FULL + .30), (.22, .40), 1.5, 2.4)
        yield L


J = lambda fn, n, **k: dict(fn=fn, ts=T(n), ms=1000 / 30, **k)
JOBS = {
    'artifact-pearl': J(pearl, 21, split=True), 'artifact-eye': J(eye, 20, split=True), 'artifact-fang': J(fang, 17), 'artifact-thorn': J(thorn, 22, split=True),
    'artifact-aegis': J(aegis, 29, split=True), 'artifact-heart': J(heart, 30, split=True), 'artifact-lotus': J(lotus, 30, split=True), 'artifact-toll': J(bell, 31, split=True),
    'artifact-lamp': J(lantern, 32), 'artifact-glass': J(glass, 28), 'artifact-star': J(star, 23), 'artifact-cup': J(cup, 31),
}
