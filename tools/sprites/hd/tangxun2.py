"""Tang Xun S2 Severing Chain — two spirit chains nail and bind the target, the third blade cuts everything apart."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Fluid, Sim, Spray, arc, bevel, blade, chain, clamp, flare, heat, hexc, links, metal, out3, prog, rays, relit, sample, shape, smoke, smooth, sparks,
                 sstep)
from tangxun1 import DEEP, INK, JADE, MINT, PALE, SPAN, WIND, F, rings

STEEL = hexc('6f9c92')
AMB = np.array([.75, 1.05, 1.0], np.float32)


class HD(kit.HD):
    burn = (.07, .14, .11)


def steel(t, hot=0.0, key_from=None):
    m = metal(STEEL, MINT * 1.2, key_from or (0, 0), AMB, 1.15, rim=JADE * 1.0, reach=80)

    def f(n, X, Y):
        z = sample('ridge', X / 130 - t * .8, Y / 70, 4)
        e = z ** 2.4 * (.55 + 1.6 * hot) + hot * .9
        return m(n, X, Y), heat(e, WIND)
    return f


_K = None


def kunai():
    """a leaf-bladed throwing knife, point toward +x; 300 x 96 sprite px"""
    global _K
    if _K is None:
        b = shape((300, 96), [[(292, 48), (226, 24), (150, 12), (120, 40), (120, 56), (150, 84), (226, 72)]])
        g = shape((300, 96), [[(124, 39), (52, 40), (52, 56), (124, 57)], [(130, 26), (118, 26), (114, 70), (130, 70)]])
        y, x = np.mgrid[0:96, 0:300].astype(np.float32)
        r = np.hypot(x - 32, y - 48)
        ring = np.clip(9 - np.abs(r - 20) + .5, 0, 1)
        d = np.abs(y - 48) / (1 + np.interp(x[0], [120, 150, 226, 292], [10, 36, 24, 1]))[None]
        h = np.where(b > .5, 26 * (1 - np.clip(d, 0, 1)), 0) + np.where(g > .5, 9 + 1.6 * np.cos(x * .5), 0)
        h = np.maximum(h, np.sqrt(np.maximum(81 - (r - 20) ** 2, 0)))
        _K = kit.from_height(kit.cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.0)), np.maximum.reduce([b, g, ring])
    return _K


def wind_line(L, x0, x1, y, w, t, e):
    """speed: thin sheets of wind along the shot"""
    x = (L.X - x0) / max(x1 - x0, 1)
    v = (L.Y - y) / w
    n = sample('ridge', L.X / 420 - t * 1.6, v * .20, 2)
    i = np.where((x > 0) & (x < 1), np.exp(-v * v * 1.6) * n ** 1.8 * np.clip(x, 0, 1) ** 1.2, 0)
    L.add(heat(i * e, WIND))


def nail(idx, n=9, px=2.0):
    """projectile, origin = behind the point; the chain grows out of the hand behind it"""
    N, A = kunai()
    for i in idx:
        i = int(i)
        L = HD(300, 90, 245, 45, px)
        t = i * .05
        tail = 70 + 130 * i / (n - 2)
        last = i == n - 1
        L.add((np.exp(-(np.clip(-L.X, 0, 999) / tail) ** 2 - (np.clip(L.X - 14, 0, 999) / 16) ** 2 - (L.Y / 15) ** 2) * .30)[..., None] * JADE)
        wind_line(L, -tail, 40, 0, 15, t, 1.5)
        x = np.linspace(-tail, -26, 60)
        y = 3.5 * np.sin(x / 17 + i * 1.3) * np.clip(-(x + 26) / 60, 0, 1)
        chain(L, np.stack([x, y], 1), steel(t, .5 * last), phase=i * 7, size=.82)
        if not last:
            relit(L, N, A, 6, 0, .235, 0, steel(t, .22, (30, -20)))
            flare(L, 40, 0, 46, 1.4, WIND, (0, math.pi / 2))
            r = random.Random(i)
            sparks(L, [(a, b, a - r.uniform(8, 24), b * 1.1, r.uniform(.25, .6), r.uniform(.4, 1)) for a, b in ((r.uniform(-tail, 20), r.uniform(-13, 13)) for _ in range(16))], WIND, 2.0)
        yield L


def cutter(idx, n=9, px=2.0):
    """projectile: a spinning crescent of wind and shadow"""
    for i in idx:
        i = int(i)
        L = HD(300, 150, 220, 75, px)
        t = i * .05
        last = i == n - 1
        L.add((np.exp(-(np.clip(-L.X, 0, 999) / 105) ** 2 - (np.clip(L.X, 0, 999) / 40) ** 2 - (L.Y / 44) ** 2) * .34)[..., None] * JADE)
        wind_line(L, -90 - 14 * i, 10, 0, 34, t, 1.2)
        for q, e in ((2, .22), (1, .45)):                                        # after-images
            arc(L, -24 - q * 25, 0, 55 - 3 * q, math.radians(74), math.radians(148), 40, e, t - q * .02, WIND, None, 4, turn=1)
        arc(L, -24, 0, 57, math.radians(76), math.radians(152), 46, 1.0 if last else 1.35, t, WIND, (INK * 1.5, DEEP * .6), 1, turn=1, edge=3.4, drift=2.4)
        arc(L, -30, 0, 52, math.radians(-76), math.radians(120), 26, .8, t, WIND, None, 6, turn=-1, edge=2.0, drift=2.4)
        r = random.Random(i + 40)
        sparks(L, [(a, b, a - r.uniform(10, 30), b * 1.05, r.uniform(.25, .75), r.uniform(.4, 1)) for a, b in ((r.uniform(-150, 20), r.uniform(-50, 50)) for _ in range(30))], WIND, 2.0)
        yield L


def tether(bow, broken=False):
    def fn(ts, px=2.0):
        """hand -> target: a taut chain with light racing along it; broken = the links fly apart from the cut near the target"""
        rng = random.Random(3 + int(bow))
        m = int(SPAN / (11.2 * .92))
        jit = [(rng.uniform(-90, 40), rng.uniform(-170, 40), rng.uniform(-13, 13), rng.random()) for _ in range(m + 1)]
        for t in ts:
            L = HD(SPAN + 40, 190 if broken else 110, 10, 95 if broken else 55, px)
            k = np.linspace(0, 1, 160)
            if not broken:
                amp = 9 * math.exp(-t * 9)
                y = bow * np.sin(k * math.pi) + amp * np.sin(k * math.pi * 5 - t * 60)
                p = np.stack([k * SPAN, y], 1)
                yy = np.interp(L.X / SPAN, k, y)
                run = (t * 3.6) % 1.25
                pulse = np.exp(-((L.X / SPAN - run) / .10) ** 2)
                gl = np.exp(-((L.Y - yy) / 7) ** 2) * sstep(0, 6, L.X) * sstep(SPAN, SPAN - 6, L.X)
                z = sample('ridge', L.X / 330 - t * 1.4, (L.Y - yy) / 90, 3)
                L.add(heat(gl * (.12 + .95 * z ** 1.6 + 1.5 * pulse) * .9, WIND))
                st = steel(t, .10 + .9 * math.exp(-t * 10), (run * SPAN, -6))
                chain(L, p, st, phase=3, size=.92)
                L.add(heat(np.exp(-((L.Y - yy) / 2.6) ** 2) * pulse * 1.6, WIND))
            else:
                sp = links()
                for i in range(m):
                    x = (i + .5) / m * SPAN
                    y0 = bow * math.sin(x / SPAN * math.pi)
                    late = abs(x / SPAN - .86) * .14
                    v = max(0.0, t - late)
                    jx, jy, js, ph = jit[i]
                    al = 1 - smooth(prog(v, .16, .42))
                    N, A = sp[i % 2]
                    roll = abs(math.cos(ph * 6 + v * 16))
                    relit(L, N, A, x + jx * v, y0 + jy * v + 330 * v * v, .138, js * v, steel(t, math.exp(-v * 8), (.86 * SPAN, -10)), al, sx=1 - .35 * roll * min(1, v * 8))
                c = math.exp(-t * 9)
                d = np.exp(-((L.Y - bow * np.sin(np.clip(L.X / SPAN, 0, 1) * math.pi)) / (5 + 26 * t)) ** 2) * sstep(0, 12, L.X) * sstep(SPAN, SPAN - 8, L.X)
                L.add(heat(d * sample('ridge', L.X / 260 - t * 2, L.Y / 120, 6) ** 1.6 * 2.0 * c, WIND))
                q = random.Random(9)
                it = []
                for _ in range(60):
                    x, a, s0, lf = q.uniform(10, SPAN), q.uniform(-math.pi, math.pi), q.uniform(40, 190), q.uniform(.16, .42)
                    u = (t - abs(x / SPAN - .86) * .14) / lf
                    if 0 < u < 1:
                        f_ = lambda z: (x + math.cos(a) * s0 * z, bow * .7 + math.sin(a) * s0 * z + 220 * z * z)
                        it.append((*f_(max(0, u * lf - .02)), *f_(u * lf), q.uniform(.25, .7), 1 - u))
                sparks(L, it, WIND)
            yield L
    return fn


def bind(ring):
    def fn(ts, px=2.0):
        """origin = the target's body: a loop of chain whips around it and pulls tight; yields (behind, in front)"""
        tilt, y0 = (.20, -.24)[ring], (9, -9)[ring]
        sp = Spray(70, 4 + ring, (90, 330), (.12, .34), born=(.03, .07), grav=160)
        for t in ts:
            g = out3(clamp(t / .12))
            R = 74 - 30 * g
            rot = (1 - g) * 2.6 * (1, -1)[ring] + t * .6 + .03 * math.sin(t * 70)
            n = max(8, int(TAU * R * .80 / 11.2))
            c, s = math.cos(tilt), math.sin(tilt)
            out = []
            for front in (False, True):
                L = HD(230, 180, 115, 90, px)
                x, y = L.X * c + (L.Y - y0) * s, -L.X * s + (L.Y - y0) * c
                rho, th = np.hypot(x, y / .36), np.arctan2(y / .36, x)
                hs = sstep(-2, 2, y) if front else 1 - sstep(-2, 2, y)
                z = sample('ridge', th / TAU * 3 + t * 2.2 * (1, -1)[ring], rho / 110, 5 + ring)
                L.add(heat(np.exp(-((rho - R) / 9) ** 2) * (.15 + 1.2 * z ** 1.6) * (.65 + 1.3 * math.exp(-t * 7)) * hs, WIND))
                it = sorted(range(n), key=lambda i: math.sin(rot + i * TAU / n))
                for i in it:
                    a = rot + i * TAU / n
                    if (math.sin(a) > 0) != front:
                        continue
                    px_, py_ = math.cos(a) * R, math.sin(a) * R * .36
                    dx, dy = -math.sin(a), math.cos(a) * .36
                    fs = math.hypot(dx, dy)
                    X, Y = px_ * c - py_ * s, px_ * s + py_ * c + y0
                    an = math.atan2(dx * s + dy * c, dx * c - dy * s)
                    N, A = links()[i % 2]
                    relit(L, N, A, X, Y, .150, an, steel(t, 1.0 * math.exp(-t * 9) + .08, (0, -10)), clamp(g * 1.6), sx=max(.42, fs))
                if front:
                    e = 1 - prog(t, .02, .17)
                    if t > .015:
                        flare(L, -20 * (1, -1)[ring], y0, 84, 1.9 * e ** 1.8, WIND, (tilt, tilt + math.pi / 2))
                        rays(L, 0, y0, 62, .7 * e ** 1.5, t, WIND, 5 + ring, .8)
                    sparks(L, sp.at(t, 0, y0), WIND)
                out.append(L)
            yield out
    return fn


def sever(ts, px=2.0):
    """origin = the target's body: one cut of shadow and wind, the chain loops burst off it"""
    w, h, ox, oy = 340, 270, 170, 140
    rng = random.Random(12)
    fl_ = [(rng.uniform(0, TAU), rng.uniform(120, 330), rng.uniform(-15, 15), rng.random(), i % 2) for i in range(30)]
    sp = Spray(210, 6, (130, 520), (.18, .60), grav=230)

    def feed(f, t):
        if t < .07:
            r = np.hypot(f.X, f.Y) + 1
            f.splat(np.exp(-(r / 34) ** 2) * .5, .22, .8, f.X / r * 380, f.Y / r * 330)
    sm = Sim(Fluid(w, h, ox, oy, rise=60, cool=5, fade=2.2, churn=1900, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-t * 7)
        L.add((np.exp(-((L.X / 90) ** 2 + (L.Y / 72) ** 2) * 1.8) * .6 * hit)[..., None] * JADE)
        smoke(L, fl, INK * 1.3, DEEP * 1.2, .7, .7 + 1.6 * hit)
        for i in range(2):
            z = clamp((t - .03 * i) / .40)
            if 0 < z < 1:
                kit.shock(L, 0, 4, 20 + (104 - 18 * i) * out3(z), 20 * (1 - z) + 3, 1.7 * (1 - z) ** 1.5, t, WIND, flat=.42 + .2 * i, seed=5 + i)
        u = clamp(t / .42)
        if u < 1:                                                                # the cut: a crescent across the body
            hd = math.radians(-100 + 104 * out3(clamp(t / .08)))
            arc(L, -72, 112, 141, hd, math.radians(28 + 82 * out3(clamp(t / .09)) - 40 * u), 74 * (1 - .4 * u), 1.7 * (1 - u) ** .8, t, WIND, (INK * 1.4, DEEP * .7), 2,
                fade=1 - smooth(prog(t, .14, .42)), edge=3.6, drift=2.0)
        c = 1 - prog(t, 0, .20)
        rays(L, 0, 0, 130, 1.3 * c ** 1.5, t, WIND, 8, .9)
        flare(L, 0, 0, 170, 2.6 * c ** 2, WIND, (math.radians(32), math.radians(122)))
        for a, v, sp_, ph, k in fl_:
            s = v * (1 - math.exp(-t * 3.6)) / 3.6 * 1.5
            x, y = math.cos(a) * (30 + s), math.sin(a) * (13 + s * .8) - 44 * t + 250 * t * t
            N, A = links()[k]
            relit(L, N, A, x, y, .150, a + sp_ * t, steel(t, math.exp(-t * 6)), 1 - smooth(prog(t, .36, .72)), sx=1 - .4 * abs(math.cos(ph * 6 + t * 15)))
        sparks(L, sp.at(t), WIND)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
T = 1000 / 30
JOBS = {
    'tangxun-s2-nail': dict(fn=nail, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s2-cutter': dict(fn=cutter, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s2-chain-a': dict(fn=tether(-10), ts=S(0, 15 * F), ms=T, span=True),
    'tangxun-s2-chain-b': dict(fn=tether(9), ts=S(0, 8 * F), ms=T, span=True),
    'tangxun-s2-snap-a': dict(fn=tether(-10, True), ts=S(0, .5), ms=T, span=True),
    'tangxun-s2-snap-b': dict(fn=tether(9, True), ts=S(0, .5), ms=T, span=True),
    'tangxun-s2-bind-a': dict(fn=bind(0), ts=S(0, 15 * F), ms=T, split=True),
    'tangxun-s2-bind-b': dict(fn=bind(1), ts=S(0, 8 * F), ms=T, split=True),
    'tangxun-s2-sever': dict(fn=sever, ts=S(0, .75), ms=T),
}
