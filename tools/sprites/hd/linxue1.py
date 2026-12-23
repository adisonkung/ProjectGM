"""Lin Xue S1 Lotus Prayer — a pond opens under the ally's feet and two koi leap out of it, white-and-red and gold: they swim up
round them through the air and go into a lotus over their head. A small one jumps for everybody standing beside."""
import math
import random

import numpy as np

import kit
from extra import cover, window
from kit import TAU, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sstep
from linxue import AMBER, DEEP, GOLD, INK, JADE, LIGHT, MINT, PALE
from sketch import petal

F = 1 / 30
FLAT = .34
ROSE, BLUSH, SNOW = hexc('d8407c'), hexc('ff9cc4'), hexc('fff3f6')
PETAL = (hexc('7a1c4c') * .9, ROSE * .55 + BLUSH * .75, SNOW * 1.4)
PINK = [(0, ROSE * 0), (.2, ROSE * .25), (.6, BLUSH * .7), (1.2, BLUSH * 1.6 + GOLD * .4), (2.4, PALE * 4)]
KOI = {'red': (hexc('fff2e6') * .95, hexc('f0300c') * .9, hexc('ffd9b0')), 'gold': (hexc('ffc23c') * .95, hexc('ff8a10') * .85, hexc('fff0b8'))}
WATER = (INK * .7, DEEP * .55 + JADE * .12, MINT * .5, LIGHT)


class HD(kit.HD):
    burn = (.10, .13, .11)


def koi(L, pts, w, kind, t, seed=1, alpha=1.0, front=None, e=1.0):
    """a koi seen from above, pts = its spine from the nose to the root of the tail; front = which points are on this side (0..1 per point)"""
    base, patch, sheen = KOI[kind]
    pts = np.asarray(pts, np.float32)
    n = len(pts)
    ln = float(np.hypot(*np.diff(pts, axis=0).T).sum())
    if alpha <= .02 or ln < 4:
        return
    vis = (lambda u: 1.0) if front is None else (lambda u: np.interp(u, np.linspace(0, 1, n), front).astype(np.float32))
    d = pts[-1] - pts[-3]
    d = d / (np.hypot(*d) + 1e-6)
    m = np.array([-d[1], d[0]])
    fin = (patch * .22, patch * .5 + base * .3, sheen, [(0, patch * 0), (.5, patch * .6 + sheen * .3), (1.2, sheen * 1.5)])
    va = 1.0 if front is None else float(front[-1])
    if va > .4:                                                               # the tail: two veils
        for s in (-1, 1):
            q = [pts[-1] + d * ln * k + m * (s * ln * .30 * max(0, k) ** 1.3 + math.sin(t * 11 + k * 4 + seed) * ln * .10 * k) for k in np.linspace(-.02, .62, 9)]
            silk(L, np.array(q), w * np.interp(np.linspace(0, 1, 9), [0, .35, .8, 1], [.16, .52, .60, .12]), t * .6, fin, seed + s, .10 + .6 * (1 - alpha), 1.0, .9)
    i = n // 4
    if front is None or front[i] > .4:                                        # breast fins
        a = pts[i - 1] - pts[i + 1]
        a = a / (np.hypot(*a) + 1e-6)
        b = np.array([-a[1], a[0]])
        for s in (-1, 1):
            flap = .55 + .25 * math.sin(t * 13 + s + seed)
            q = [pts[i] + b * s * w * .7 + (b * s * flap - a * .75) * ln * .30 * k for k in np.linspace(0, 1, 7)]
            silk(L, np.array(q), w * np.array([.12, .30, .42, .46, .42, .28, .05]), t, fin, seed + 5 + s, .6 * (1 - alpha), 1.0, .8)
    ok, u, dd = L.path(pts, w * 1.3 + 2)
    if not ok.any():
        return
    ww = w * np.interp(u, [0, .03, .10, .28, .5, .8, 1], [.18, .48, .78, 1.0, .88, .42, .20]).astype(np.float32)
    v = dd / ww
    a = np.clip((ww - np.abs(dd)) * L.k * .7 + .5, 0, 1) * ok * vis(u) * alpha
    r = np.sqrt(np.clip(1 - v * v, 0, 1))
    pm = sstep(.62, .68, sample('cloud', u * .55 + seed * .37, v * .10 + seed * .21, 3)) * sstep(.10, .16, u + .02 * v) + sstep(.03, .08, u) * sstep(.17, .11, u) * (np.abs(v) < .5) * (seed % 2)
    row = u * ln / 3.0
    sc = np.abs(np.mod(v * 3.2 + .5 * (np.floor(row) % 2), 1) - .5) * 2
    scale = np.exp(-((np.mod(row, 1) - .25 - .5 * sc ** 2) / .16) ** 2) * sstep(.14, .22, u) * (np.abs(v) < .92)
    col = base * (1 - np.clip(pm, 0, 1))[..., None] + patch * np.clip(pm, 0, 1)[..., None]
    lum = .30 + .75 * r - .22 * v
    col = col * lum[..., None] * (1 - .30 * scale)[..., None]
    col = col + sheen * (np.exp(-((v + .34) / .20) ** 2) * .30 * (.4 + .6 * scale + .4 * (u < .15)))[..., None]
    eye = sum(np.exp(-(((u - .075) * ln / 1.25) ** 2 + ((dd - s * w * .44) / 1.05) ** 2) ** 1.5) for s in (-1, 1))
    col = col * (1 - np.clip(eye * 1.4, 0, 1))[..., None]
    L.cover(a, col)
    L.add(heat((np.exp(-((np.abs(v) - .97) / .10) ** 2) * .22 + np.exp(-((v + .34) / .12) ** 2) * .22 * r) * a * e, [(0, patch * 0), (.4, patch * .35 + sheen * .25), (1.2, sheen * 2)]))


def pad(L, x, y, r, a, e=1.0, alpha=1.0):
    """a lily pad on the water, notch at angle a"""
    sl = window(L, (x - r - 2, y - r * FLAT - 3), (x + r + 2, y + r * FLAT + 4))
    if sl is None or alpha <= .02 or r < 1:
        return
    X, Y = L.X[sl] - x, (L.Y[sl] - y) / FLAT
    rho, th = np.hypot(X, Y), np.mod(np.arctan2(Y, X) - a + math.pi, TAU) - math.pi
    m = np.clip((r - rho) * L.k * .35 + .5, 0, 1) * np.clip((np.abs(th) - .22) * rho * L.k * .5, 0, 1)
    vein = np.exp(-((np.abs(np.mod(th * 9 / TAU, 1) - .5) - .5) * rho * .7 / 1.0) ** 2)
    rim = np.exp(-((r - rho - 1.4) / 1.3) ** 2)
    col = (hexc('2f8f3a') * .75) * (.7 + .5 * sample('cloud', X / 50, Y / 50, 3))[..., None] + hexc('b9f08a') * (vein * .22 + rim * .40)[..., None]
    sh = np.clip((r - np.hypot(X, Y - 5)) * L.k * .3 + .5, 0, 1)
    cover(L, sl, sh * .4 * alpha, INK * .5)
    cover(L, sl, m * alpha, col)
    L.light[sl] += heat(rim * m * .30 * e * alpha, LIGHT)


def lotus(L, x, y, s, o, e, alpha=1.0, heart=1.0, seed=1, side=0):
    """a lotus seen from the side: s = length of a petal, o = how far it is open 0..1; side -1 far petals, 1 near ones, 0 all"""
    if s < 2 or alpha <= .02:
        return
    rows = ((-1, 7, 1.0, 1.0), (-1, 6, .92, .72), (1, 6, .96, .95), (1, 5, .80, .62))   # (far / near, petals, length, spread)
    for sd, n, ln, sp in rows:
        if side and sd != side:
            continue
        if sd == 1 and heart:
            L.add(heat(np.exp(-(((L.X - x) / (s * .5)) ** 2 + ((L.Y - y + s * .35) / (s * .42)) ** 2)) * .42 * e * alpha * heart, AMBER))
        order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
        for i in order:
            k = (i - (n - 1) / 2) / ((n - 1) / 2)
            lean = k * (math.radians(16) + math.radians(74) * o * sp)
            a = -math.pi / 2 + lean
            tip = 1 - .30 * abs(math.sin(lean)) * (1 if sd < 0 else .7)
            c, q = math.cos(a), math.sin(a) * (1 if sd < 0 else (1 - .55 * o))
            l2 = s * ln * tip
            petal(L, x + c * l2 * .5, y + q * l2 * .5 + (2 if sd > 0 else 0) * s / 30, l2, math.atan2(q, c), PETAL, PINK, .70 + .3 * (1 - abs(k)), 4, alpha, .5 * e)


def pond(L, r, t, e, alpha, side=None):
    """water in the grass; rings run out over it"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    n = sample('cloud', X / 120 + .1 * math.sin(t), Y / 120 - t * .15, 3)
    lim = r * (1 + .08 * (sample('cloud', th * 2, np.float32(t * .3), 5) - .5))
    m = np.clip((lim - rho) / 3, 0, 1) * alpha
    c = sample('ridge', X / 90 + t * .10, Y / 90 - t * .22 + n * .2, 4)
    L.cover(m * .92, INK * .6 + hexc('07505c') * (.22 + .5 * n)[..., None] + JADE * (.08 * c)[..., None])
    w = 0
    for b in (0, .16, .34, .56):
        z = t - b
        if z > 0:
            w = w + np.exp(-((rho - z * 120) / 2.6) ** 2) * math.exp(-z * 2.4)
    L.add(heat((c ** 3 * .8 + w * .9) * m * e + np.exp(-((rho - lim + 1.5) / 2.0) ** 2) * alpha * e * (.5 + .6 * c), LIGHT))


def splash(L, x, y, u, s, seed, e=1.0):
    """a crown of water where a fish left it"""
    if not 0 < u < 1:
        return
    r = random.Random(seed)
    it = []
    for i in range(26):
        a = r.uniform(-math.pi * .95, -math.pi * .05)
        v = r.uniform(.5, 1) * s
        z = u * r.uniform(.8, 1.1)
        f = lambda q: (x + math.cos(a) * v * q * .8, y + math.sin(a) * v * q * 1.5 + s * 1.5 * q * q)
        (x0, y0), (x1, y1) = f(max(0, z - .10)), f(z)
        if y1 < y + 1:
            it.append((x0, y0, x1, y1, r.uniform(.8, 2.2), (1 - u) ** .7))
    m = L.streaks(it)
    L.cover(m * .8, MINT * .55 + PALE * .2)
    L.add(heat(m * .9 * e, LIGHT))
    shock(L, x, y, 4 + s * .7 * out3(u), 4 * (1 - u) + 1, .9 * (1 - u) * e, u, LIGHT, FLAT, seed)


def orbit(t, ph, dirn, t0):
    """nose of a fish: up round the ally and into the flower"""
    u = clamp((t - t0) / .74)
    a = ph + dirn * TAU * 1.35 * u ** .92
    R = 50 * (1 - .82 * smooth(prog(u, .70, 1)))
    h = 8 + 112 * u ** 1.05
    return math.cos(a) * R, math.sin(a) * R * FLAT - h, math.sin(a)


FISH = (('red', .15, 1, .0), ('gold', .15 + math.pi, 1, .05))


def school(ts, px=1.5):
    """origin = the ally's feet, t = 0 when the light arrives; healed at .02, the others at .12"""
    r = random.Random(4)
    mot = [(r.uniform(-52, 52), r.uniform(-40, 6), r.uniform(50, 130), r.uniform(.05, .8), r.uniform(.3, .5), r.uniform(.8, 1.7)) for _ in range(80)]
    fall = [(r.uniform(-34, 34), r.uniform(-1, 1), r.uniform(26, 52), r.uniform(0, TAU), r.uniform(2, 5), r.uniform(8, 13)) for _ in range(16)]
    pads = [(-44, 5, 17, .6), (36, 12, 19, 2.6), (-14, 17, 13, 4.0), (55, -4, 12, 1.4), (-60, -7, 10, 5.2), (16, -17, 13, 3.3)]
    for t in ts:
        B, L = HD(230, 250, 115, 205, px), HD(230, 250, 115, 205, px)
        up = out3(clamp(t / .22))
        gone = smooth(prog(t, .92, 1.18))
        out = 1 - gone
        hit = math.exp(-((t - .02) / .06) ** 2)
        end = math.exp(-((t - .80) / .07) ** 2)
        B.add((np.exp(-((B.X / 52) ** 2 + ((B.Y + 40) / 62) ** 2)) * (.12 * up * out + .30 * hit + .30 * end))[..., None] * JADE)
        pond(B, 74 * up * (1 - .35 * gone), t, 1.1 + .8 * hit, out)
        for i, (x, y, s, a) in enumerate(pads):
            k = smooth(clamp((t - .05 - i * .03) / .2))
            pad(B, x, y + math.sin(t * 5 + i) * .5, s * k, a + t * .3, 1, out)
        for i, (x, y, s) in enumerate(((-46, 3, 20), (38, 9, 23), (17, -19, 15))):
            o = smooth(clamp((t - .12 - i * .06) / .35))
            lotus(B, x, y, s * (.3 + .7 * o), .25 + .75 * o, .9, out * min(1, o * 4), .8, i)
        col = np.exp(-(np.abs(B.X) / 30) ** 2.4) * sstep(8, -14, B.Y) * np.clip((B.Y + 150) / 120, 0, 1)
        n = sample('ridge', B.X / 70, B.Y / 200 + t * 1.2, 5)
        B.add(heat(col * (.05 + .55 * n ** 2) * up * out, LIGHT))
        for kind, ph, dr, t0 in FISH:
            u = (t - t0) / .74
            if t <= t0 or u > 1.12:
                continue
            q = [orbit(t - .010 * k, ph, dr, t0) for k in range(17)]
            pts = np.array([(x + 1.6 * math.sin(k * .55 - t * 20) * k / 16, y) for k, (x, y, _) in enumerate(q)])
            fr = np.array([sstep(-.10, .10, np.float32(d)) for *_, d in q], np.float32)
            out_w = np.array([1.0 if y < math.copysign(0, 1) + 3 else 0 for _, y in pts], np.float32)
            sz = 7.6 * (1 - .55 * smooth(prog(u, .82, 1.05)))
            al = 1 - smooth(prog(u, .96, 1.10))
            trail = np.array([orbit(t - .012 * k, ph, dr, t0)[:2] for k in range(10, 40)])   # the water they carry with them
            tf = np.array([orbit(t - .012 * k, ph, dr, t0)[2] for k in range(10, 40)])
            for A, s in ((B, -1), (L, 1)):
                on = (tf * s > 0)
                if on.sum() > 3:
                    w = 5.5 * np.linspace(1, .1, 30) * on
                    silk(A, trail, w, t, WATER, 3, .12, 1.0, 1.0)
                koi(A, pts, sz, kind, t, 1 if kind == 'red' else 2, al, (fr if s > 0 else 1 - fr) * out_w)
            x0, y0, d0 = orbit(t0, ph, dr, t0)
            splash(L if d0 > 0 else B, x0, y0 + 8, (t - t0) / .42, 34, 5 + int(ph))
        o = smooth(clamp((t - .30) / .42))                                     # the flower that waits over them
        fl = 1 - smooth(prog(t, .86, 1.10))
        y = -136 - 3 * math.sin(t * 4)
        if o > 0:
            lotus(B, 0, y + 12, 30 * (.3 + .7 * o), .2 + .8 * o, 1.0 + 1.2 * end, min(1, o * 3) * fl, 1 + end, 7)
        rays(L, 0, y, 92, 1.0 * end, t, LIGHT, 3, inner=.2)
        flare(L, 0, y, 110, 1.4 * end + .3 * o * fl, AMBER, (0, math.pi / 2))
        flare(L, 0, -44, 90, 1.0 * hit, LIGHT, (0, math.pi / 2))
        for x, w, v, ph, s, ln in fall:                                       # petals and light come down on the healed one
            z = t - .74
            if z > 0:
                k = z / .42
                petal(L, x * (.4 + .8 * out3(clamp(k))) + 5 * math.sin(ph + t * 7), y + v * 2.2 * z + 30 * z * z, ln, ph + s * z * 2, PETAL, PINK, math.cos(ph + t * 9), 0, clamp(k * 6) * (1 - smooth(prog(k, .6, 1))), .8)
        for x, y0, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 4 * math.sin(z * 6 + x)) ** 2 + (L.Y - y0 + v * z) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z), LIGHT if x > -10 else AMBER))
        yield B, L


def ripple(ts, px=1.5):
    """origin = the feet of somebody beside, t = 0 as they are healed: one small fish jumps over the shoulder"""
    r = random.Random(6)
    mot = [(r.uniform(-28, 28), r.uniform(-30, 4), r.uniform(40, 90), r.uniform(.02, .4), r.uniform(.25, .4), r.uniform(.7, 1.4)) for _ in range(34)]
    jump = lambda t: (-40 + 80 * t / .46, -84 * math.sin(math.pi * clamp(t / .46)) + 2)
    for t in ts:
        B, L = HD(140, 170, 70, 136, px), HD(140, 170, 70, 136, px)
        up, out = out3(clamp(t / .16)), 1 - smooth(prog(t, .50, .74))
        hit = math.exp(-(t / .06) ** 2)
        pond(B, 44 * up, t, 1.0 + .8 * hit, out)
        pad(B, -26, 5, 9 * up, .8 + t * .3, 1, out)
        pad(B, 24, -7, 7 * up, 3.4, 1, out)
        lotus(B, 27, 6, 13 * up, smooth(clamp(t / .3)), .9, out, .8, 2)
        B.add(heat(np.exp(-(np.abs(B.X) / 20) ** 2.4) * sstep(6, -12, B.Y) * np.clip((B.Y + 110) / 90, 0, 1) * (.04 + .5 * sample('ridge', B.X / 60, B.Y / 160 + t * 1.3, 5) ** 2) * out, LIGHT))
        if t < .56:
            pts = np.array([jump(t - .0095 * k) for k in range(13)])
            koi(L, pts, 5.6, 'gold', t, 3, 1, (pts[:, 1] < 1).astype(np.float32) * (np.array([t - .0095 * k for k in range(13)]) < .46))
        splash(L, -40, 2, t / .36, 22, 3)
        splash(L, 40, 2, (t - .44) / .30, 20, 4)
        for x, y0, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y0 + v * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z), LIGHT))
        yield B, L


def lamp(ts, px=1.5):
    """origin = her feet, t = 0 as she begins: the lotus on her staff opens in light and lets water go; it leaves at .37"""
    r = random.Random(7)
    mot = [(r.uniform(0, TAU), r.uniform(26, 52), r.uniform(0, .32), r.uniform(.16, .26), r.uniform(.8, 1.6)) for _ in range(40)]
    X0, Y0 = 13, -78
    for t in ts:
        L = HD(190, 200, 80, 160, px)
        u = smooth(clamp(t / .34))
        go = math.exp(-((t - .37) / .05) ** 2)
        out = 1 - smooth(prog(t, .40, .66))
        rays(L, X0, Y0, 60 + 30 * u, (.45 * u + .9 * go) * out, t, LIGHT, 4, inner=.2)
        for k in range(2):                                                    # water winds up the staff
            v = np.linspace(0, 1, 34)
            a = v * TAU * 1.5 + k * math.pi + t * 9
            top = clamp(t / .28)
            pts = np.stack([X0 - 1 + np.cos(a) * (13 - 5 * v), -2 - v * 72 * top + np.sin(a) * 4], 1)
            silk(L, pts, 3.4 * np.sin(np.pi * v) * u * out * (.45 + .55 * (np.sin(a) > 0)), t, WATER, 5 + k, .05, 1, 1.0)
        lotus(L, X0, Y0 + 9, 22 * (.3 + .7 * u), .1 + .9 * u, .9 + 1.0 * go, min(1, u * 3) * out, 1.0, 5)
        flare(L, X0, Y0, 84, .4 * u * out + 1.2 * go, AMBER, (0, math.pi / 2))
        z = clamp((t - .36) / .28)
        if z > 0:
            q = np.hypot(L.X - X0, L.Y - Y0)
            L.add(heat(np.exp(-((q - 10 - 44 * out3(z)) / (3 * (1 - z) + .8)) ** 2) * 1.1 * (1 - z) ** 1.3, LIGHT))
        for a, R, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                rr = R * (1 - z) ** 1.3
                L.add(heat(np.exp(-(((L.X - X0 - math.cos(a + z * 2) * rr) ** 2 + (L.Y - Y0 - math.sin(a + z * 2) * rr) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .6, LIGHT))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'linxue-s1-school': dict(fn=school, ts=S(0, 36 * F), ms=1000 / 30, split=True),
    'linxue-s1-ripple': dict(fn=ripple, ts=S(0, 23 * F), ms=1000 / 30, split=True),
    'linxue-s1-lamp': dict(fn=lamp, ts=S(0, 20 * F), ms=1000 / 30),
}
