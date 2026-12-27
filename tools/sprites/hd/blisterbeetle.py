"""Blister Beetle, F11-16. Blister Bite — venom climbs from the blisters on his back into the horn; then two horns of the same black chitin, each as
long as a man, close on the hero from both sides. Where they meet the skin blisters, the blisters swell and go off one after another, and some
keep coming up for as long as he cannot be healed properly."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import drop

FL = .38
T0 = 1.4
VENOM, PLUM, NIGHT, CYAN, PALE = hexc('ff3fa8'), hexc('5a1a78'), hexc('0b0514'), hexc('4ad8ff'), hexc('ffe6f6')
ACID = [(0, VENOM * 0), (.10, PLUM * .35), (.32, PLUM * .55 + VENOM * .10), (.70, PLUM * .3 + VENOM * .72), (1.15, VENOM * 1.35 + PALE * .3), (1.9, VENOM * 1.6 + PALE * 2.2), (3.2, PALE * 7)]
VEIN = [(0, CYAN * 0), (.12, hexc('0a3a5a') * .7), (.36, CYAN * .5), (.75, CYAN * 1.3), (1.3, CYAN * 1.8 + PALE * .8), (3.2, PALE * 7)]
GOO = (hexc('2a0420') * .8, hexc('d0207c') * .9, PALE * 1.0)


class HD(kit.HD):
    burn = (.12, .06, .12)


def blister(L, x, y, r, e, light=0.0, seed=1, squash=.9):
    """a swollen bubble of venom: dark rim, light inside, a window of sky on it"""
    if r < .8 or e <= .02:
        return
    sl = window(L, (x - r * 1.9, y - r * 1.9), (x + r * 1.9, y + r * 1.9))
    if sl is None:
        return
    X, Y = (L.X[sl] - x) / r, (L.Y[sl] - y) / (r * squash)
    rho = np.hypot(X, Y)
    m = np.clip((1 - rho) * r * L.k * .7 + .5, 0, 1) * e
    z = np.sqrt(np.clip(1 - rho * rho, 0, 1))
    n = sample('cloud', X * .16 + seed * .3, Y * .16 + seed * .2, seed)
    cover(L, sl, m * .82, NIGHT + PLUM * (.25 + .5 * n)[..., None] + VENOM * (.42 * z ** 1.5 * (.5 + n))[..., None])
    core = np.exp(-(((X - .12) / .62) ** 2 + ((Y - .24) / .55) ** 2))
    i = m * (core * (.40 + 1.1 * light) + np.exp(-((rho - .93) / .09) ** 2) * .55 + np.exp(-(((X + .36) / .20) ** 2 + ((Y + .42) / .15) ** 2)) * 1.7 + np.exp(-(((X - .40) / .10) ** 2 + ((Y - .46) / .10) ** 2)) * .5)
    L.light[sl] += heat(i, ACID)
    L.light[sl] += heat(np.exp(-((np.maximum(rho - 1, 0)) / .32) ** 1.3) * (rho > 1) * (.10 + .38 * light) * e, ACID)


def horn(L, x, side, open_, e, light, sink=0.0):
    """one jaw of black chitin: it stands in the ground beside the hero and hooks in over the chest, with teeth on the inner edge. side -1 = left"""
    n = 90
    k = np.linspace(0, 1, n)
    a = 1.95 * k ** .92                                                         # it bends inward all the way to the point
    ln = 96.0
    lean = -.34 - .52 * open_
    ang = lean + a
    px = np.cumsum(np.sin(ang)) * ln / n
    py = -np.cumsum(np.cos(ang)) * ln / n
    ex, ey = float(px[-1]), float(py[-1])
    rx = -(3 + 46 * open_) - ex * (1 - .0) if open_ < .02 else None
    tip_x = -3 - 44 * open_                                                     # where the point is
    p = np.stack([x - side * 0 + (-side) * 0 + side * -(px - ex + tip_x), 6 + 34 * sink + py + 4 * open_], 1)
    w = 13.0 * (1 - k) ** .80 * (.80 + .20 * np.clip(k / .2, 0, 1)) + .3
    items = []
    for q, tl in ((.42, 15), (.58, 12), (.73, 8)):                              # the teeth
        i = int(q * n)
        t0 = math.atan2(*(p[i + 1] - p[i - 1])[::-1])
        c, s_ = math.cos(t0 + side * -1.0), math.sin(t0 + side * -1.0)
        u = np.linspace(0, 1, 14)
        bx, by = p[i][0] - c * 3, p[i][1] - s_ * 3
        items.append((np.stack([bx + c * tl * u + math.cos(t0) * 5 * u ** 2, by + s_ * tl * u + math.sin(t0) * 5 * u ** 2], 1), 4.4 * (1 - u) ** .8 + .25, .5))
    for pts, ww_, main in items + [(p, w, 1.0)]:
        m_ = len(pts)
        ok, u, d = L.path(pts, float(ww_.max()) * 1.3 + 4)
        ww = np.interp(u, np.linspace(0, 1, m_), ww_).astype(np.float32) + 1e-3
        rings = np.sin(u * 60) * np.clip(1 - u * 1.8, 0, 1) if main == 1 else 0 * u
        v = np.clip(d / ww * -side, -1.3, 1.3)                                  # > 0 on the outer side
        gm = np.clip((3 - np.abs(L.X - x) * .02 - L.Y) * .5 + .5, 0, 1)         # it comes out of the ground
        m = np.clip((ww * (1 + .05 * rings) - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok * e * gm
        z = np.sqrt(np.clip(1 - v * v, 0, 1))
        lam = np.clip(.36 * z + .62 * v * np.sign(.2 + 0 * v) + .10 * rings, 0, 1)
        nz = sample('fine', u * 1.4 * main, v * .12 + .3, 5)
        gloss = np.exp(-((v - .42) / .13) ** 2) * (.55 + .6 * nz) + np.exp(-((v + .55) / .10) ** 2) * .22
        L.cover(m, NIGHT * 1.5 + PLUM * (.12 + 1.05 * lam ** 1.5 * (.6 + .6 * nz))[..., None] + hexc('c9b6ff') * (gloss * (.34 + .3 * u))[..., None])
        if main == 1:
            ve = np.clip(sample('ridge', u * .7 + .2 * side, v * .16 + .4, 6) - .60, 0, 1) ** 1.2 * 3.0
            L.add(heat(m * ve * (.8 + 1.5 * light) * (1 - u) ** .3, VEIN))
        tip = sstep(.70, 1.0, u) if main == 1 else sstep(.5, 1, u) * .7
        L.add(heat(m * tip * (.40 + 1.5 * light) * (.5 + z) + np.where((np.abs(d) > ww) & ok, np.exp(-(np.abs(d) - ww) / 2.0), 0) * tip * (.30 + .9 * light) * e, ACID))
    L.cover(np.exp(-(((L.X - p[0][0]) / 17) ** 2 + ((L.Y - 4) / 6) ** 2)) * .7 * e, NIGHT)
    return p


# ------------------------------------------------------------------ the cast: .75 s
def venom(ts, px=1.5):
    """origin = his feet: he rears, the light climbs from his blisters over the head into the horn"""
    from kit import curve
    way = curve([(-26, -46), (-8, -54), (12, -47), (28, -46), (24, -60), (8, -69)], 80)
    r = random.Random(2)
    dr = [(r.uniform(.25, .6), r.uniform(.55, 1), r.uniform(1.2, 2.3)) for _ in range(9)]
    em = [(r.uniform(-60, 70), r.uniform(-30, 14), r.uniform(0, .5), r.uniform(.2, .3), r.uniform(.3, .9)) for _ in range(36)]
    for t in ts:
        L = HD(200, 170, 96, 132, px)
        k = smooth(clamp(t / .62))
        L.add(heat(np.exp(-(((L.X + 14) / 34) ** 2 + ((L.Y + 44) / 24) ** 2)) * (.10 + .16 * k), ACID))
        for i, (x, y, rr) in enumerate(((-24, -48, 7.0), (-8, -56, 5.4), (-34, -34, 5.0), (-14, -38, 4.2), (4, -52, 3.6))):
            g = out3(clamp((t - .05 * i) / .28))
            blister(L, x, y - 3 * g, rr * g * (1 + .16 * math.sin(t * 26 + i)), .9, .5 * k, i + 2)
        ok, u, d = L.path(way, 9)
        h = clamp(t / .60) * 1.12
        g = np.exp(-(d / 2.6) ** 2) * ok * sstep(h, h - .10, u)
        n = sample('ridge', u * 1.2 - t * 2.4, d / 50, 4)
        L.add(heat(g * (.45 + 1.3 * n + 2.0 * np.exp(-((u - h) / .06) ** 2)), ACID))
        it = []
        for x, y, b, lf, w in em:
            z = (t - b) / lf
            if 0 < z < 1:
                f = lambda q: (x + (9 - x) * q ** 1.5, y + (-68 - y) * q ** 1.2)
                it.append((*f(max(0, z - .12)), *f(z), w, math.sin(math.pi * z) ** .5))
        sparks(L, it, ACID, 1.5)
        q = smooth(prog(t, .42, .72))
        L.add(heat(np.exp(-(np.hypot(L.X - 8, L.Y + 70) / (5 + 7 * q)) ** 2) * 1.5 * q, ACID))
        if q > .02:
            flare(L, 8, -70, 80 * q, 1.0 * q, ACID, (0, math.pi / 2))
        for b, uu, w in dr:
            z = (t - b) / .3
            if 0 < z < 1:
                x, y = way[int(uu * 79)]
                drop(L, x, y + 5 + 60 * z * z, w, 6 + 8 * z, GOO, ACID, 1 - z ** 3)
        yield L


# ------------------------------------------------------------------ the bite; origin = the hero's feet
_r = random.Random(9)
SORES = [(1, -45, 9.5, .32), (-15, -55, 6.4, .39), (15, -54, 7.0, .44), (-12, -31, 6.0, .48), (13, -31, 6.4, .53), (-23, -42, 4.4, .57), (23, -40, 4.6, .61)]


def bite(ts, px=1.5):
    """the jaws are shut at .07 s, that is when it hurts"""
    sp = Spray(80, 3, (80, 330), (.16, .46), size=(.25, .95), born=(.06, .10), grav=190, flat=1)
    pops = [Spray(20, 20 + i, (40, 190), (.16, .42), size=(.25, .8), born=(0, .03), grav=160, flat=1) for i in range(len(SORES))]
    r = random.Random(5)
    dr = [(r.uniform(-30, 30), r.uniform(-66, -26), r.uniform(.3, .75), r.uniform(1.2, 2.6)) for _ in range(18)]
    for t in ts:
        B, L = HD(250, 210, 125, 160, px), HD(250, 210, 125, 160, px)
        shut = clamp(t / .07)
        op = (1 - shut ** 2) * 1.0 + .10 * math.exp(-((t - .13) / .04) ** 2)
        e = 1.0 if t < .48 else 0.0
        hit = math.exp(-((t - .075) / .035) ** 2) if t < .075 else math.exp(-(t - .075) / .07)
        out = 1 - smooth(prog(t, .82, 1.08))
        rays(B, 0, -44, 105, 1.4 * hit, t, ACID, 4, inner=.05)
        B.cover(np.exp(-(np.hypot(B.X / 46, (B.Y - 2) / 17) ** 3)) * .40 * out * clamp(t * 8), NIGHT)
        B.add(heat(np.exp(-((B.X / 46) ** 2 + ((B.Y - 2) / 17) ** 2)) * .22 * out * clamp(t * 8), ACID))
        if e > .02:
            slip = 78 * smooth(prog(t, .24, .48))
            horn(B, 0, -1, op, 1, .9 * hit + .1, slip / 26)
            horn(L, 0, 1, op, 1, .9 * hit + .1, slip / 26)
        z = clamp((t - .06) / .30)
        if 0 < z < 1:
            q = np.hypot(L.X, L.Y + 44)
            n = sample('ridge', np.arctan2(L.Y + 44, L.X) / TAU * 3, q / 200 - t, 3)
            L.add(heat(np.exp(-((q - 12 - 58 * out3(z)) / (6 * (1 - z) + 1.0)) ** 2) * (.2 + 1.4 * n ** 1.5) * 1.1 * (1 - z) ** 1.3, ACID))
        flare(L, 0, -44, 130, 1.6 * hit, ACID, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -44), ACID, 1.8)
        for i, (x, y, rr, pop) in enumerate(SORES):                             # blisters: up, bigger, gone
            u = clamp((t - .09 - .02 * i) / .16)
            sw = smooth(prog(t, pop - .12, pop))
            if t < pop:
                blister(L, x, y, rr * out3(u) * (1 + .30 * sw) * (1 + .05 * math.sin(t * 40 + i)), .95 * clamp(u * 3), .35 + 1.0 * sw, i + 1)
            else:
                q = t - pop
                f = math.exp(-q / .05)
                rho = np.hypot(L.X - x, L.Y - y)
                L.add(heat((np.exp(-(rho / (rr * (1 + 5 * q))) ** 2) * 1.1 * f + np.exp(-((rho - rr - 95 * q) / 1.7) ** 2) * .85 * math.exp(-q / .09)), ACID))
                sparks(L, pops[i].at(q, x, y), ACID, 1.7)
        for x, y, b, w in dr:
            q = (t - b) / .42
            if 0 < q < 1:
                drop(L, x, y + 100 * (q * .42) ** 2 * 4 + 6 * q, w, 7 + 12 * q, GOO, ACID, 1 - q ** 3)
        yield B, L


_r = random.Random(4)
UP = [(_r.uniform(-24, 24), _r.uniform(-14, 0), _r.uniform(2.4, 5.0), i / 9 + _r.uniform(0, .06), _r.uniform(40, 78), _r.uniform(2, 6), _r.uniform(0, 6), i) for i in range(9)]


def blight(ts, px=1.5):
    """stays while the wound will not heal: small blisters rise, swell and pop; venom lies round the feet"""
    for t in ts:
        ph = t / T0
        B, L = HD(120, 140, 60, 112, px), HD(120, 140, 60, 112, px)
        rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
        edge = 28 + 2.2 * np.sin(TAU * th * 3 + 1) + 1.7 * np.sin(TAU * th * 5 + 2.4) + 1.1 * np.sin(TAU * (th * 2 + ph))
        m = np.clip((edge - rho) * FL * B.k * .6 + .5, 0, 1)
        n = sample('cloud', B.X / 70 + .1 * math.sin(TAU * ph), B.Y / 34 + ph, 5)
        B.cover(m * .78, NIGHT * 1.4 + PLUM * (.25 + .55 * n)[..., None])
        B.add(heat(m * (.04 + .42 * n ** 2.5) + np.exp(-((rho - edge + 1.5) / 1.6) ** 2) * .46 + np.exp(-(((B.X + 9) / 7) ** 2 + ((B.Y - 5) / 1.6) ** 2)) * .5, ACID))
        for x, y, r, b, up, sw, s, i in UP:
            q = (b + ph) % 1
            X, Y = x + sw * math.sin(q * 5 + s), y - up * q
            A = B if i % 3 == 0 else L
            if q < .86:
                blister(A, X, Y, r * (.45 + .7 * q), min(1, q * 7) * .95, .15 + .8 * smooth(prog(q, .7, .86)), i + 1)
            else:
                z = (q - .86) / .14
                rr = np.hypot(A.X - X, A.Y - Y)
                A.add(heat((np.exp(-((rr - r * (1.1 + 1.6 * z)) / 1.1) ** 2) * .9 + np.exp(-(rr / (r * .8)) ** 2) * .8 * (1 - z)) * (1 - z), ACID))
        yield B, L


JOBS = {
    'beetle-venom': T.job(venom, .75, 24, split=False),
    'beetle-bite': T.job(bite, 1.1, 24),
    'beetle-blight': T.job(blight, T0, 15),
}
