"""Kael — S1 Sundering Edge (an armour plate cut in two) and S2 Relentless Cross (a cross of burning cuts)."""
import math

import cv2
import numpy as np

import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, bevel, blade, clamp, cracks, fire, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, rocks,
                 sample, shape, shock, smoke, smooth, sparks, sstep)

COAL, BLOOD, EMBER, GOLD, PALE = hexc('140605'), hexc('7a1206'), hexc('ff4a10'), hexc('ffb040'), hexc('fff0cc')
BURN = [(0, EMBER * 0), (.10, BLOOD * .5), (.32, EMBER * .55), (.7, EMBER * 1.5 + GOLD * .15), (1.2, GOLD * 2.6 + EMBER), (2.2, PALE * 4.5), (4, PALE * 9)]
F = 1 / 30
CUT = math.radians(-64)
CD = np.array([math.cos(CUT), math.sin(CUT)])
FLOOR = 40


class HD(kit.HD):
    burn = (.20, .10, .02)


def _plate():
    """a heater shield, 300 x 360 sprite px: domed steel face, riveted border, a sunburst boss"""
    k = np.linspace(0, 1, 60)
    right = np.stack([150 + 128 * np.where(k < .42, 1 - .02 * np.sin(k * 7), np.clip(np.cos(np.clip(k - .42, 0, 1) / .58 * math.pi / 2), 0, 1) ** .72), 26 + 318 * k], 1)
    top = [(150, 12), (210, 24), (272, 20)]
    poly = np.array(top + [tuple(p) for p in right] + [(300 - x, y) for x, y in right[::-1]] + [(28, 20), (90, 24)], np.float32)
    A = shape((300, 360), [poly])
    d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5)
    y, x = np.mgrid[0:360, 0:300].astype(np.float32)
    h = 30 * np.sqrt(np.clip(1 - ((x - 150) / 175) ** 2 - ((y - 150) / 330) ** 2, 0, 1)) * 2.0          # dome
    h += 9 * sstep(0, 9, d) - 10 * sstep(20, 24, d) + 7 * sstep(27, 31, d)                                # raised border, groove
    r, th = np.hypot(x - 150, y - 150), np.arctan2(y - 150, x - 150)
    star = r / (34 + 58 * np.abs(np.cos(th * 4)) ** 5)
    h += 11 * (1 - sstep(.80, 1.0, star)) + 15 * np.sqrt(np.clip(1 - (r / 30) ** 2, 0, 1))
    for i in range(26):                                                                                  # rivets
        q = poly[(i * len(poly)) // 26]
        c = np.array([150, 160]) + (q - np.array([150, 160])) * .915
        h += 6 * np.sqrt(np.clip(1 - ((x - c[0]) ** 2 + (y - c[1]) ** 2) / 36, 0, 1))
    h += .45 * sample('fine', x / 90, y / 260, 2) + .8 * (1 - sstep(0, .06, np.abs(sample('cloud', x / 420, y / 420, 9) - .5)))   # brushed, scratched
    return from_height(cv2.GaussianBlur(h, (0, 0), .9)), A


_P = None


def plate():
    global _P
    if _P is None:
        _P = _plate()
    return _P


def sunder(ts, px=2.0):
    """origin = the target's body: the plate stands for an instant, the cut runs through it, the halves fall away"""
    w, h, ox, oy = 320, 300, 160, 150
    N, A = plate()
    n2 = np.array([-CD[1], CD[0]])
    sp, sp2 = Spray(150, 4, (110, 460), (.2, .62), grav=260), Spray(60, 9, (40, 170), (.35, .75), grav=330, spread=(24, 34))
    chips = Debris(20, 3, (90, 300), (2.0, 5), spread=26, grav=340)

    def feed(f, t):
        if t < .08:
            s = (f.X * CD[0] + f.Y * CD[1])
            v = f.X * n2[0] + f.Y * n2[1]
            f.splat(np.exp(-(v / 9) ** 2 - (s / 74) ** 2) * .4, .07, .9, n2[0] * v * 26, n2[1] * v * 26 - 40)
    sm = Sim(Fluid(w, h, ox, oy, rise=700, cool=5, fade=2.4, churn=1200), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-t * 7)
        L.add((np.exp(-((L.X / 78) ** 2 + (L.Y / 78) ** 2) * 1.6) * .55 * hit)[..., None] * EMBER)
        L.add((np.exp(-((L.X / 92) ** 2 + ((L.Y - FLOOR) / 26) ** 2) * 1.5) * (.6 * hit + .12) * (1 - prog(t, .45, .8)) * (.4 + .9 * sample('fine', L.X / 150, L.Y / 50, 3)))[..., None] * EMBER)
        smoke(L, fl, COAL, BLOOD * .8 + .02, .6, .8 + 1.6 * hit)
        sep = out3(clamp((t - .03) / .5))
        gone = 1 - smooth(prog(t, .46, .78))
        hot = 1 - smooth(prog(t, .06, .62))
        sc = .355 * (1 + .10 * math.exp(-t * 30))
        for side in (-1, 1):
            ang = side * (.05 + .85 * max(0, t - .03)) * (1 if t > .03 else 0)
            c = n2 * side * (30 * sep) + np.array([0, 40 * max(0, t - .1) + 190 * max(0, t - .1) ** 2])
            ca, sa = math.cos(-ang), math.sin(-ang)

            def m(X, Y, c=c, ca=ca, sa=sa, side=side):
                x, y = X - c[0], Y - c[1]
                x, y = x * ca - y * sa, x * sa + y * ca
                s, v = x * CD[0] + y * CD[1], (x * n2[0] + y * n2[1]) * side
                j = 2.6 * (sample('fine', s / 70, .3, 5) - .5) * 2                # the torn lip
                return np.clip((v - j) * L.k + .5, 0, 1)

            mt = metal(hexc('5f6d82'), EMBER * .55 + GOLD * .5, (0, 0), np.array([.86, 1.0, 1.25]) * .95, 1.15, reach=70)

            def shade(n, X, Y, c=c, ca=ca, sa=sa, side=side):
                x, y = X - c[0], Y - c[1]
                x, y = x * ca - y * sa, x * sa + y * ca
                s, v = x * CD[0] + y * CD[1], (x * n2[0] + y * n2[1]) * side
                j = 2.6 * (sample('fine', s / 70, .3, 5) - .5) * 2
                q = np.clip(v - j, 0, 99)
                z = sample('ridge', s / 90, v / 60, 7)
                e = (np.exp(-q / (1.6 + 2.2 * hot)) * 3.2 + np.exp(-q / 11) * z ** 1.5 * 1.3) * hot + .10 * np.exp(-q / 2) * gone
                col = mt(n, X, Y) * (1 - .55 * np.exp(-q / 8))[..., None]
                return col, heat(e, BURN)
            relit(L, N, A, c[0], c[1], sc, ang, shade, gone, mask=m)
        fire(L, fl, BURN, 1.1, t)
        c = prog(t, 0, .30)
        if c < 1:
            ln = 158 * out3(clamp(t / .055 + .3))
            blade(L, -CD * ln, CD * ln, 14 * (1 - c) ** 1.5 + .6, 1.4 * (1 - c) ** 1.2, t, BURN, seed=3, body=COAL)
            rays(L, 0, 0, 100, 1.15 * (1 - prog(t, 0, .18)) ** 1.6, t, BURN, 6, .95)
            flare(L, 0, 0, 130, 2.4 * (1 - prog(t, 0, .15)) ** 1.6, BURN, (CUT, CUT + math.pi / 2))
        rocks(L, chips.at(t, 0, 0, FLOOR + 6, (.5, .78)), np.array([.8, .8, .85]), GOLD * (1.8 * math.exp(-t * 5) + .3), rim=EMBER * math.exp(-t * 3), albedo=(.22, .23, .26))
        sparks(L, sp.at(t) + sp2.at(t), BURN)
        yield L


A1, A2 = math.radians(38), math.radians(-38)


def _burn(L, a, ln, w0, e, t, seed, cool=0.0):
    d = np.array([math.cos(a), math.sin(a)])
    blade(L, -d * ln, d * ln, w0, e, t, BURN, seed=seed, body=COAL, bow=11 if a > 0 else -11, ragged=2.4)


def _cutfeed(a, ln, until, rate=1.0):
    d = np.array([math.cos(a), math.sin(a)])

    def feed(f, t):
        if t < until:
            s, v = f.X * d[0] + f.Y * d[1], -f.X * d[1] + f.Y * d[0]
            b = np.clip(1 - (s / ln) ** 2, 0, 1)
            g = b ** .6 * np.exp(-((v - (11 if a > 0 else -11) * (b - .5)) / 5) ** 2) * sstep(.25, .8, sample('fine', s / 150 - t * .9, t * .8, 4))
            f.splat(np.clip(g * rate, 0, 1), .035, 1.35)
    return feed


def cut(ts, px=2.0):
    """origin = the target's body: cut 1 burns on until cut 2 arrives (0.42 s later)"""
    w, h, ox, oy = 250, 230, 125, 130
    sp = Spray(90, 5, (110, 380), (.16, .42), grav=240)
    sm = Sim(Fluid(w, h, ox, oy, rise=1500, cool=5.2, fade=2.6, churn=1100), _cutfeed(A1, 88, .40))
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        L.add((np.exp(-((L.X / 70) ** 2 + (L.Y / 62) ** 2) * 1.8) * (.42 * math.exp(-t * 9) + .10))[..., None] * EMBER)
        smoke(L, fl, COAL, BLOOD * .5, .45)
        fire(L, fl, BURN, .95, t, body=COAL)
        k = out3(clamp(t / .06 + .25))
        _burn(L, A1, 118 * k * (1 - .22 * smooth(prog(t, .05, .3))), 13 * math.exp(-t * 9) + 5, .55 + .95 * math.exp(-t * 9), t, 2)
        c = 1 - prog(t, 0, .16)
        rays(L, 0, 0, 78, .95 * c ** 1.6, t, BURN, 3, .9)
        flare(L, 0, 0, 100, 2.0 * c ** 1.8, BURN, (A1, A1 + math.pi / 2))
        sparks(L, sp.at(t), BURN)
        yield L


def cross(ts, px=2.0):
    """origin = the target's body: cut 2 closes the cross, it blazes, then bursts along its four arms"""
    w, h, ox, oy = 350, 310, 175, 170
    B = .24
    sp, sp2 = Spray(90, 6, (110, 400), (.16, .42), grav=240), Spray(210, 8, (120, 520), (.24, .62), grav=220)
    stones = Debris(26, 8, (110, 330), (2.5, 7), spread=24)
    f1, f2 = _cutfeed(A1, 90, B + .02, .8), _cutfeed(A2, 96, B + .02)

    def feed(f, t):
        f1(f, t), f2(f, t)
        if B < t < B + .07:
            r = np.hypot(f.X, f.Y) + 1
            arm = np.exp(-(np.minimum(np.abs(-f.X * math.sin(A1) + f.Y * math.cos(A1)), np.abs(-f.X * math.sin(A2) + f.Y * math.cos(A2))) / 11) ** 2)
            m = np.clip(arm * np.exp(-(r / 80) ** 2) * .8, 0, 1)
            f.splat(m, .16, 1.5, f.X / r * 520, f.Y / r * 460)
            m = np.exp(-((f.X / 80) ** 2 + ((f.Y - FLOOR) / 10) ** 2)) * .5
            f.splat(m, .14, .3, f.X * 5, -30)
    sm = Sim(Fluid(w, h, ox, oy, rise=1100, cool=5.0, fade=2.4, churn=1500, swirl=13), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = t - B
        boom = math.exp(-q * 7) if q > 0 else 0
        L.add((np.exp(-((L.X / 95) ** 2 + (L.Y / 85) ** 2) * 1.7) * (.42 * math.exp(-t * 10) + .12 * (t < .6) + .7 * boom))[..., None] * EMBER)
        if q > 0:
            fade = 1 - smooth(prog(q, .25, .56))
            L.add((np.exp(-((L.X / 125) ** 2 + ((L.Y - FLOOR) / 32) ** 2) * 1.6) * (.9 * boom + .16 * fade) * (.4 + .9 * sample('fine', L.X / 150, L.Y / 50, 3)))[..., None] * EMBER)
            cracks(L, 0, FLOOR, 96, clamp(q / .1), (1.3 * math.exp(-q * 5) + .3) * fade, BURN, 21, 9, dark=fade)
            shock(L, 0, FLOOR, 24 + 120 * out3(clamp(q / .36)), 20 * (1 - clamp(q / .4)) + 3, 1.6 * (1 - clamp(q / .4)) ** 1.5, t, BURN, seed=4)
        smoke(L, fl, COAL, BLOOD * .9 + .015, .72 * (1 - smooth(prog(t, .6, .8))), .6 + 2.2 * boom)
        fire(L, fl, BURN, 1.2 + .6 * boom, t, body=COAL)
        ember = 1 - smooth(prog(q, 0, .20)) if q > 0 else 1
        if ember > 0:
            grow = 1 + .5 * out3(clamp(q / .16)) if q > 0 else 1
            blaze = 1 + .9 * smooth(prog(t, .10, B))
            _burn(L, A1, 92 * grow, 3.6 * blaze + 3 * boom, 1.0 * ember * blaze, t, 2)
            k = out3(clamp(t / .06 + .25))
            _burn(L, A2, 124 * k * (1 - .2 * smooth(prog(t, .05, .22))) * grow, (13 * math.exp(-t * 9) + 3.8) * (1 if q < 0 else 1.2) + 2 * (blaze - 1), (1.0 + .5 * math.exp(-t * 12)) * ember * blaze, t + .3, 5)
        c = 1 - prog(t, 0, .13)
        flare(L, 0, 0, 110, 2.0 * c ** 1.8 + 1.0 * smooth(prog(t, .1, B)) * (q < 0), BURN, (A2, A1))
        if q > 0:
            c = 1 - prog(q, 0, .20)
            rays(L, 0, 0, 132 * (.7 + .3 * out3(clamp(q / .06))), 1.5 * c ** 1.5, t, BURN, 8, .92)
            flare(L, 0, 0, 170, 2.6 * c ** 2, BURN, (A2, A1))
            rocks(L, stones.at(q, 0, 0, FLOOR + 4, (.36, .55)), np.array([.6, .5, .45]), GOLD * (2.4 * boom + .5), rim=EMBER * 1.4 * math.exp(-q * 3))
            sparks(L, sp2.at(q), BURN)
        sparks(L, sp.at(t), BURN)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'kael-s1-sunder': dict(fn=sunder, ts=S(0, .8), ms=1000 / 30),
    'kael-s2-cut': dict(fn=cut, ts=S(0, 13 * F), ms=1000 / 30),
    'kael-s2-cross': dict(fn=cross, ts=S(0, .8), ms=1000 / 30),
}
