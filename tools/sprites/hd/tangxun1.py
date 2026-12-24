"""Tang Xun S1 Piercing Fang — a drill of jade wind around a spirit fang."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, curve, flare, glass, heat, hexc, out3, prog, rays, rocks, sample, shock, smooth, smoke, sparks,
                 sstep, vortex)

INK, DEEP, JADE, MINT, PALE = hexc('021a17'), hexc('0a6b55'), hexc('10d79a'), hexc('86ffd0'), hexc('e9fff4')
WIND = [(0, DEEP * 0), (.12, DEEP * .5), (.4, JADE * .55), (.8, JADE * 1.3 + MINT * .15), (1.4, MINT * 2.3), (2.6, PALE * 5), (4, PALE * 8)]
TUSK = (INK * 1.6, WIND)
F = 1 / 30
SPAN = 320


class HD(kit.HD):
    burn = (.07, .14, .11)


def drill(L, x0, x1, r_of, spin, e, seed=1, strands=2.0, body=.55, alpha=None, twist=.030):
    """wind wound around the x axis from x0 (tail) to x1 (point): a cone seen from the side, so filaments wrap over it in 3D"""
    s = x1 - L.X
    r = r_of(s) + 1e-3
    v = L.Y / r
    ok = ((s > 0) & (np.abs(v) < 1)) * sstep(x0, x0 + 26, L.X)
    if not (ok > 0).any():
        return
    vc = np.clip(v, -1, 1)
    tail = np.clip((L.X - x0) / max(1.0, (x1 - x0) * .55), 0, 1)
    for back, g in ((True, .32), (False, 1.0)):
        phi = np.arcsin(vc) / TAU
        phi = .5 - phi if back else phi
        ph = phi * strands / 2 + s * twist * strands / 6 - spin
        n = sample('ridge', ph, s / 420 + seed * .3, seed)
        c = sample('cloud', ph * 1.0 + .3, s / 300 - spin * .3, seed + 2)
        band = np.clip(.5 + .5 * np.cos(ph * TAU * 2 * 2 / strands), 0, 1) ** 2.2
        d = sstep(1 - tail * 1.15, 1.25 - tail * .9, c + .28 * band)
        i = (n ** 1.7 * 1.7 + band * .75 * (.35 + c)) * d
        if not back:
            i += np.abs(vc) ** 9 * .9 * d * tail
            m = ok * d
            L.cover(m * np.clip(.35 + band, 0, 1) * np.clip(tail * 1.6, 0, 1), INK * 1.3 + DEEP * .30 * c[..., None], body)
        L.add(heat(i * ok * g * e * (alpha if alpha is not None else 1), WIND))


def tusk(L, tip, ln, h, t, gain=1.0, a=0.0, alpha=1.0):
    """the fang itself: a slightly hooked spike of glassy jade"""
    k = np.linspace(0, 1, 40)
    p = np.stack([-ln * (1 - k), -h * .30 * np.sin(np.pi * k) * .8], 1)
    c, s = math.cos(a), math.sin(a)
    p = np.stack([p[:, 0] * c - p[:, 1] * s + tip[0], p[:, 0] * s + p[:, 1] * c + tip[1]], 1)
    w = h / 2 * np.clip(k * 6, 0, 1) ** .5 * (1 - k) ** .75
    glass(L, p, w, TUSK, t, 2, gain, alpha)


def fang(L, pts, widths, t, seed, gain, tear):
    """a hooked tooth whose root melts into light"""
    A = HD(L.w, L.h, L.ox, L.oy, L.px, L.ss)
    glass(A, pts, widths, TUSK, t, seed, gain, 1, tear)
    _, u, _ = A.path(pts, float(np.max(widths)) + 6)
    m = sstep(.02, .55, u)
    L.cover(A.a * m, np.where(A.a[..., None] > .01, A.c / np.maximum(A.a[..., None], .01), 0))
    L.add(A.light * m[..., None])


def coil(ts, px=2.0):
    """origin = his raised hand: threads of wind wind in and leave a fang on the palm"""
    sp = Spray(60, 3, (30, 90), (.2, .4), born=(0, .3), grav=0)
    for t in ts:
        L = HD(210, 170, 100, 85, px)
        u = clamp(t / .44)
        L.add((np.exp(-((L.X / 60) ** 2 + (L.Y / 50) ** 2) * 1.8) * (.10 + .22 * u))[..., None] * JADE)
        vortex(L, 0, 0, 82 * (1.05 - .35 * u), 1.0 * math.sin(math.pi * min(1, u * 1.05)) ** .6, t, WIND, 2, 3, 3.6, .72, .10, 2.6, -.25)
        vortex(L, 0, 0, 46, .9 * u, t + .3, WIND, 5, 2, 2.2, .8, .08, 3.8, .3)
        it = []
        for a, v, sz, lf, bo, _, _ in sp.p:                                # specks pulled into the palm
            q = (t - bo) / lf
            if 0 < q < 1:
                f = lambda z: (math.cos(a + 2.2 * z) * 76 * (1 - z) ** 1.4, math.sin(a + 2.2 * z) * 56 * (1 - z) ** 1.4)
                it.append((*f(max(0, q - .08)), *f(q), sz, q ** .5))
        sparks(L, it, WIND, 2.2)
        g = smooth(clamp(u * 1.35 - .2))
        if g > .02:
            drill(L, -34 * g, 46 * g, lambda s: 3 + 19 * g * np.clip(s / 70, 0, 1) ** .7, t * 3.2, 1.0 * g, 3)
            tusk(L, (44 * g, 0), 62 * g, 21 * g, t, 1.1)
        flare(L, 6, 0, 40 + 40 * u, .5 + 1.1 * u ** 3, WIND, (0, math.pi / 2))
        yield L


def rings(L, x, r, w, e, t, seed, sq=.34):
    """a pressure ring standing across the flight axis"""
    dx, dy = (L.X - x) / sq, L.Y
    rho, th = np.hypot(dx, dy), np.arctan2(dy, dx) / TAU
    n = sample('ridge', th * 3, rho / 200 - t, seed)
    q = (r - rho) / w
    i = np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.5), np.exp(np.minimum(q, 0) * 10)) * (.3 + 1.6 * n ** 1.4)
    L.add(heat(i * e, WIND))


def blast(ts, px=2.0):
    """origin = his hand, on the release"""
    sp = Spray(70, 5, (120, 420), (.12, .34), a=(-.75, .75), born=(0, .03), grav=40, flat=1)
    sm = Sim(Fluid(230, 150, 70, 75, rise=8, cool=5, fade=3.2, churn=700), lambda f, t: f.splat(np.exp(-(((f.X - 10) / 22) ** 2 + (f.Y / 14) ** 2)) * .5, .10, .7, 420, None) if t < .06 else None)
    for t in ts:
        L = HD(230, 150, 70, 75, px)
        fl = sm.to(t)
        u = clamp(t / .4)
        smoke(L, fl, INK, DEEP * .8, .5, 1 - u)
        for i, (x, r) in enumerate(((0, 24), (30, 36), (66, 47))):
            v = clamp((u - i * .08) / .7)
            if 0 < v < 1:
                rings(L, x + 26 * out3(v), r * (.35 + .8 * out3(v)), 9 * (1 - v) + 2, 1.7 * (1 - v) ** 1.5, t, i + 1)
        c = 1 - prog(t, 0, .16)
        rays(L, 4, 0, 74, 1.1 * c ** 1.4, t, WIND, 4, .8)
        flare(L, 6, 0, 120, 2.0 * c ** 2, WIND, (0, math.pi / 2))
        sparks(L, sp.at(t, 6, 0), WIND)
        yield L


def fly(idx, n=9, px=2.0):
    """projectile, origin = just behind the point; frames 0 .. n-2 fly, the last one is the end of the line"""
    for i in idx:
        L = HD(330, 120, 260, 60, px)
        if i == n - 1:
            drill(L, -120, 30, lambda s: 9 + 20 * np.clip(s / 120, 0, 1), 3.1, .55, 1)
            yield L
            continue
        tail = 90 + 150 * i / (n - 2)
        sp = i * .43
        L.add((np.exp(-(np.clip(-L.X - 10, 0, 999) / (tail * .8)) ** 2 - np.clip(L.X - 10, 0, 999) ** 2 / 900 - (L.Y / 26) ** 2) * .30)[..., None] * JADE)
        v = np.abs(L.Y) / (2 + 30 * np.clip((L.X + tail) / 95, 0, 1) ** .62)
        L.cover(sstep(1.1, .7, v) * sstep(-tail, -tail + 80, L.X) * sstep(56, 20, L.X), hexc('04261f'), .62)
        drill(L, -tail, 52, lambda s: 2 + 30 * np.clip(s / 95, 0, 1) ** .62 * (1 - .35 * np.clip((s - 90) / 170, 0, 1)), sp, 1.15, 1)
        tusk(L, (50, 0), 104, 32, i * .05, 1.35)
        drill(L, -tail * .5, 56, lambda s: 1 + 15 * np.clip(s / 80, 0, 1) ** .7, sp * 1.7 + .4, .8, 4, body=0)
        rng = random.Random(int(i))
        sparks(L, [(x, y, x - rng.uniform(8, 26), y * 1.12, rng.uniform(.25, .7), rng.uniform(.4, 1)) for x, y in ((rng.uniform(-tail, 30), rng.uniform(-30, 30)) for _ in range(26))], WIND, 2.0)
        flare(L, 50, 0, 64, 1.8, WIND, (0, math.pi / 2))
        yield L


SLIM = .75                                                                    # the corridor is as wide as the drill (bake.SIZE)


def wake(ts, px=2.0):
    """hand -> target: the drilled corridor, tearing itself apart"""
    for t in ts:
        L = HD(SPAN + 40, 130, 10, 65, px)
        u = clamp(t / .5)
        x = L.X / SPAN
        ends = sstep(0, .10, x) * (1 - sstep(.93, 1.0, x))
        R = SLIM * (13 + 26 * out3(u) + 5 * np.sin(x * 9 - t * 7))
        v = L.Y / R
        for back, g in ((True, .4), (False, 1)):
            phi = np.arcsin(np.clip(v, -1, 1)) / TAU
            phi = .5 - phi if back else phi
            ph = phi * 1 + L.X * .0065 + t * 2.4
            n = sample('ridge', ph, L.X / 420 - t * .5, 1)
            c = sample('cloud', ph + .4, L.X / 330 - t * .4, 3)
            d = sstep(u * 1.05 - .12, u * 1.05 + .18, c * .9 + n * .25) * (np.abs(v) < 1) * ends
            if not back:
                L.cover(d * np.clip(1 - np.abs(v), 0, 1) ** .5, INK * 1.4 + DEEP * .3 * c[..., None], .38 * (1 - u))
            L.add(heat((n ** 1.6 * 1.7 + np.abs(np.clip(v, -1, 1)) ** 8 * .6) * d * g * (1 - u) ** .8 * 1.2, WIND))
        q = np.abs(L.Y + 2 * np.sin(L.X / 30 - t * 20)) / (5.5 * SLIM * (1 - u) ** 2 + .3)
        L.add(heat(np.exp(-q ** 1.3) * ends * 3.2 * (1 - u) ** 2, WIND))
        rng = random.Random(2)
        sparks(L, [(a, b * (1 + 1.6 * u), a + 10 * (1 - u) + 2, b * (1 + 1.6 * u), rng.uniform(.25, .7), (1 - u) * rng.uniform(.3, 1)) for a, b in ((rng.uniform(12, SPAN - 12), rng.uniform(-22 * SLIM, 22 * SLIM)) for _ in range(70))], WIND, 2.2)
        yield L


def bite(ts, px=2.0):
    """origin = the pierced body: two fangs close on it, then the gust tears out behind"""
    w, h, ox, oy = 290, 210, 100, 105
    sp = Spray(120, 7, (120, 430), (.18, .5), a=(-1.0, 1.0), grav=120, flat=1, spread=(5, 14))
    chips = Debris(16, 5, (90, 260), (2.5, 6), a=(-1.2, .5), spread=14)

    def feed(f, t):
        if t < .10:
            f.splat(np.exp(-(((f.X - 8) / 20) ** 2 + (f.Y / 24) ** 2)) * .45, .10, .8, 460, None)
    sm = Sim(Fluid(w, h, ox, oy, rise=10, cool=5.5, fade=2.4, churn=1500, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        u = clamp(t / .6)
        L.add((np.exp(-((L.X / 80) ** 2 + (L.Y / 62) ** 2) * 1.8) * .42 * math.exp(-t * 8))[..., None] * JADE)
        smoke(L, fl, INK * 1.2, DEEP * 1.3, .62, 1.0 + 1.5 * math.exp(-t * 6))
        # wind drilling out of the back
        g = out3(clamp(t / .16))
        fade = 1 - smooth(prog(t, .10, .50))
        xx = L.X
        reach = 172 * g
        R = 13 + 40 * np.clip(xx / 170, 0, 1) ** .8 * (.6 + .6 * u)
        v = L.Y / R
        ph = np.arcsin(np.clip(v, -1, 1)) / TAU + xx * .008 - t * 2.8
        n, c = sample('ridge', ph, xx / 380 - t * 1.2, 1), sample('cloud', ph + .2, xx / 260 - t, 2)
        q = np.clip(xx / max(reach, 1), 0, 1)
        d = sstep(-6, 14, xx) * (np.abs(v) < 1) * sstep(q ** 1.6 * .8 + (1 - fade) - .12, q ** 1.6 * .8 + (1 - fade) + .16, c + .25 * n) * (1 - sstep(reach * .55, reach, xx + 40 * (c - .5)))
        L.cover(d * .8, INK * 1.4 + DEEP * .4 * c[..., None], .5 * fade)
        L.add(heat((n ** 1.6 * 1.9 + np.abs(np.clip(v, -1, 1)) ** 8 * .5) * d * fade * 1.3, WIND))
        for i in range(3):
            z = clamp((t - .035 * i) / .36)
            if 0 < z < 1:
                rings(L, 8 + 48 * i * out3(z), (22 + 58 * out3(z)) * (1 - .1 * i), 11 * (1 - z) + 2, 1.9 * (1 - z) ** 1.6, t, i + 3, .38)
        # the jaws
        b = clamp(t / .085)
        hold = 1 - smooth(prog(t, .13, .30))
        if hold > 0:
            sh = 1 - b ** 2.5
            for up in (-1, 1):
                for x0, ln, wd, bend in ((-26, 74, 11, 26), (4, 60, 8.5, 20), (30, 44, 6, 14)):
                    k = np.linspace(0, 1, 40)
                    y = up * ((1 - k) * ln - 6 + sh * 40)
                    x = x0 - bend * (1 - k) ** 2 + 8 * k                     # hooked back like a snake's
                    fang(L, np.stack([x, y], 1), wd * np.clip(1 - k, 0, 1) ** .62, t, x0 + 40, 1.5 * clamp(b * 2.2), 1.1 * (1 - hold))
        c1 = 1 - prog(t, .05, .24)
        if t > .04:
            rays(L, 0, 0, 100, 1.2 * c1 ** 1.5, t, WIND, 5, .9)
            flare(L, 0, 0, 130, 2.4 * c1 ** 2.4, WIND, (0, math.pi / 2))
        rocks(L, chips.at(t, 0, 0, 60, (.35, .6)), JADE * .3 + .3, MINT * (1.4 * math.exp(-t * 4) + .5), (0, 0, 20), rim=MINT * 1.2, albedo=DEEP * 1.4)
        sparks(L, sp.at(t), WIND)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'tangxun-s1-coil': dict(fn=coil, ts=S(0, 13 * F), ms=1000 / 30),
    'tangxun-s1-blast': dict(fn=blast, ts=S(0, .4), ms=1000 / 30),
    'tangxun-s1-drill': dict(fn=fly, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s1-wake': dict(fn=wake, ts=S(0, .5), ms=1000 / 30, span=True),
    'tangxun-s1-bite': dict(fn=bite, ts=S(0, .6), ms=1000 / 30),
}
