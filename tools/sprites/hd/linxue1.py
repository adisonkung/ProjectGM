"""Lin Xue S1 Lotus Prayer — a pond opens under the ally's feet and two koi leap out of it, white-and-red and gold: they swim up
round them through the air and go into a lotus over their head. A small one jumps for everybody standing beside."""
import math
import random

import numpy as np

import kit
from blend import lay as render
from blend import put
from kit import TAU, clamp, flare, heat, out3, prog, rays, sample, shock, silk, smooth, sstep
from linxue import AMBER, DEEP, INK, JADE, LIGHT, MINT, PALE

F = 1 / 30
FLAT = .34
WATER = (INK * .7, DEEP * .55 + JADE * .12, MINT * .5, LIGHT)


BOX = {'school': (230, 250, 115, 205), 'ripple': (140, 170, 70, 136)}
BUD, POOL = (84, 60, 42, 46), (164, 70, 82, 35)                              # frames of the flower and of the water in b_koi.py
POND = 74.                                                                   # radius of the water as it is rendered


class HD(kit.HD):
    burn = (.10, .13, .11)


def pad(L, x, y, r, i, alpha=1.0):
    """a lily pad on the water, one of four"""
    if r > 1:
        L.cover(np.clip((1 - np.hypot((L.X - x) / (r + 1), (L.Y - y - 2.2) / FLAT / (r + 1))) * r * L.k * .3 + .5, 0, 1) * .45 * alpha, INK * .4)
        put(L, 'linxue-pads', i % 4, x, y, r / 30, 0, alpha, .75)


def lotus(L, x, y, s, o, e, alpha=1.0, heart=1.0):
    """a lotus, foot at (x, y): s = length of a petal, o = how far it is open 0..1"""
    if s < 2 or alpha <= .02:
        return
    put(L, 'linxue-lotus', clamp(o), x, y, s / 30, 0, alpha, .70 + .14 * e)
    L.add(heat(np.exp(-(((L.X - x) / (s * .42)) ** 2 + ((L.Y - y + s * .30) / (s * .34)) ** 2)) * .34 * e * alpha * heart * o, AMBER))


def swell(X, Y, t):
    """height of the water at (X, Y), for b_koi.py: rings from the middle, and from where the fish leave it"""
    rho = np.hypot(X, Y)
    z = .36 * np.sin(X * .11 + Y * .07 + t * 5) + .30 * np.sin(X * -.06 + Y * .13 - t * 6) + .14 * np.sin(X * .23 - Y * .19 + t * 9)
    for b in (0, .16, .34, .56, .80):
        q = t - b
        if q > 0:
            z = z + 3.0 * np.exp(-((rho - q * 120) / 6) ** 2) * math.exp(-q * 1.7)
    for _, ph, _, t0 in FISH:
        q = t - t0
        if q > 0:
            z = z + 3.2 * np.exp(-((np.hypot(X - math.cos(ph) * 50, Y - math.sin(ph) * 50) - q * 90) / 4.5) ** 2) * math.exp(-q * 3)
    return z


def pond(L, r, t, e, alpha):
    """water in the grass; rings run out over it"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    lim = r * (1 + .08 * (sample('cloud', th * 2, np.float32(t * .3), 5) - .5))
    m = np.clip((lim - rho) / 3, 0, 1) * alpha
    c = sample('ridge', X / 90 + t * .10, Y / 90 - t * .22, 4)
    render(L, 'linxue-water', t, .97, .8 + .25 * e, mask=m, scale=max(.05, min(1, r / POND)) if r < 60 else 1)
    w = 0
    for b in (0, .16, .34, .56):
        z = t - b
        if z > 0:
            w = w + np.exp(-((rho - z * 120) / 2.6) ** 2) * math.exp(-z * 2.4)
    L.add(heat((c ** 3 * .30 + w * .45) * m * e + np.exp(-((rho - lim + 1.5) / 2.0) ** 2) * alpha * e * (.5 + .6 * c), LIGHT))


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
HOME = .92                                                                    # both are in the flower


def swim(t, ph, dirn, t0):
    """for b_koi.py: the fish at time t -> (spine from the nose, depth toward us as third column; half its width; which way its back looks) or None"""
    u = (t - t0) / .74
    if t <= t0 or u > 1.10:
        return None
    k = np.arange(19)
    q = np.array([(x, y, z * 50 * (1 - .82 * smooth(prog(clamp((t - .0078 * i - t0) / .74), .70, 1)))) for i in k for x, y, z in [orbit(t - .0078 * i, ph, dirn, t0)]])
    ln = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
    if ln < 5:
        return None
    q[:, 1] += 2.2 * np.sin(k * .5 - t * 20) * k / 18
    q = q + np.linspace(0, .5, 19)[:, None] * np.array([1, 0, 0]) * 1e-2      # never two points in one place
    d = np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > .05]
    return q[d], 9.4 * min(1, ln / 62) ** .8 * (1 - .45 * smooth(prog(u, .84, 1.08))), (0, -.70, .85)


def jumping(t):
    k = np.linspace(0, .125, 17)
    q = np.array([(*leap(t - z), 10) for z in k])
    return q, 7.0, (0, -.75, .80)


def leap(t):
    return -40 + 80 * t / .46, -84 * math.sin(math.pi * clamp(t / .46)) + 2 + 60 * (max(0, -t) + max(0, t - .46))


def school(ts, px=1.5):
    """origin = the ally's feet, t = 0 when the light arrives; healed at .02, the others at .12"""
    r = random.Random(4)
    mot = [(r.uniform(-52, 52), r.uniform(-40, 6), r.uniform(50, 130), r.uniform(.05, .8), r.uniform(.3, .5), r.uniform(.8, 1.7)) for _ in range(80)]
    fall = [(r.uniform(-34, 34), r.uniform(-1, 1), r.uniform(26, 52), r.uniform(0, TAU), r.uniform(2, 5), r.uniform(8, 13)) for _ in range(16)]
    pads = [(-44, 5, 17), (36, 12, 19), (-14, 17, 13), (55, -4, 12), (-60, -7, 10), (16, -17, 13)]
    for t in ts:
        B, L = HD(*BOX['school'], px), HD(*BOX['school'], px)
        up = out3(clamp(t / .22))
        gone = smooth(prog(t, .92, 1.18))
        out = 1 - gone
        hit = math.exp(-((t - .02) / .06) ** 2)
        end = math.exp(-((t - .80) / .07) ** 2)
        B.add((np.exp(-((B.X / 52) ** 2 + ((B.Y + 40) / 62) ** 2)) * (.12 * up * out + .30 * hit + .30 * end))[..., None] * JADE)
        pond(B, 74 * up * (1 - .35 * gone), t, 1.1 + .8 * hit, out)
        for i, (x, y, s) in enumerate(pads):
            k = smooth(clamp((t - .05 - i * .03) / .2))
            pad(B, x, y + math.sin(t * 5 + i) * .5, s * k, i, out)
        for i, (x, y, s) in enumerate(((-46, 3, 20), (38, 9, 23), (17, -19, 15))):
            o = smooth(clamp((t - .12 - i * .06) / .35))
            lotus(B, x, y, s * (.4 + .6 * o), .15 + .85 * o, .9, out * min(1, o * 4), .8)
        col = np.exp(-(np.abs(B.X) / 30) ** 2.4) * sstep(8, -14, B.Y) * np.clip((B.Y + 150) / 120, 0, 1)
        n = sample('ridge', B.X / 70, B.Y / 200 + t * 1.2, 5)
        B.add(heat(col * (.05 + .55 * n ** 2) * up * out, LIGHT))
        for _, ph, dr, t0 in FISH:
            u = (t - t0) / .74
            if t <= t0 or u > 1.12:
                continue
            trail = np.array([orbit(t - .012 * k, ph, dr, t0)[:2] for k in range(10, 40)])   # the water they carry with them
            tf = np.array([orbit(t - .012 * k, ph, dr, t0)[2] for k in range(10, 40)])
            for A, s in ((B, -1), (L, 1)):
                on = (tf * s > 0)
                if on.sum() > 3:
                    w = 5.5 * np.linspace(1, .1, 30) * on
                    silk(A, trail, w, t, WATER, 3, .12, 1.0, 1.0)
            x0, y0, d0 = orbit(t0, ph, dr, t0)
            splash(L if d0 > 0 else B, x0, y0 + 8, (t - t0) / .42, 34, 5 + int(ph))
        if t < HOME:
            wet = np.clip((np.sqrt(np.clip(1 - (L.X / 78) ** 2, 0, 1)) * 78 * FLAT + 1 - L.Y) * L.k * .5 + .5, 0, 1)      # nothing of them shows outside the pond
            render(B, 'linxue-koi-far', t, gain=.84)
            render(L, 'linxue-koi-near', t, gain=.84, mask=wet)
        o = smooth(clamp((t - .30) / .42))                                     # the flower that waits over them
        fl = 1 - smooth(prog(t, .86, 1.10))
        y = -136 - 3 * math.sin(t * 4)
        if o > 0:
            lotus(B, 0, y + 14, 33 * (.4 + .6 * o), .1 + .9 * o, 1.0 + 1.6 * end, min(1, o * 3) * fl, 1 + end)
        rays(L, 0, y, 92, 1.0 * end, t, LIGHT, 3, inner=.2)
        flare(L, 0, y, 110, 1.4 * end + .3 * o * fl, AMBER, (0, math.pi / 2))
        flare(L, 0, -44, 90, 1.0 * hit, LIGHT, (0, math.pi / 2))
        for x, w, v, ph, s, ln in fall:                                       # petals and light come down on the healed one
            z = t - .74
            if z > 0:
                k = z / .42
                put(L, 'linxue-petal', (ph / TAU + t * 1.6) % 1, x * (.4 + .8 * out3(clamp(k))) + 5 * math.sin(ph + t * 7), y + v * 2.2 * z + 30 * z * z, ln / 20, ph + s * z * 2, clamp(k * 6) * (1 - smooth(prog(k, .6, 1))))
        for x, y0, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 4 * math.sin(z * 6 + x)) ** 2 + (L.Y - y0 + v * z) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z), LIGHT if x > -10 else AMBER))
        yield B, L


def ripple(ts, px=1.5):
    """origin = the feet of somebody beside, t = 0 as they are healed: one small fish jumps over the shoulder"""
    r = random.Random(6)
    mot = [(r.uniform(-28, 28), r.uniform(-30, 4), r.uniform(40, 90), r.uniform(.02, .4), r.uniform(.25, .4), r.uniform(.7, 1.4)) for _ in range(34)]
    for t in ts:
        B, L = HD(*BOX['ripple'], px), HD(*BOX['ripple'], px)
        up, out = out3(clamp(t / .16)), 1 - smooth(prog(t, .50, .74))
        hit = math.exp(-(t / .06) ** 2)
        pond(B, 44 * up, t, 1.0 + .8 * hit, out)
        pad(B, -26, 5, 9 * up, 0, out)
        pad(B, 24, -7, 7 * up, 1, out)
        lotus(B, 27, 6, 14 * up, smooth(clamp(t / .3)), .9, out, .8)
        B.add(heat(np.exp(-(np.abs(B.X) / 20) ** 2.4) * sstep(6, -12, B.Y) * np.clip((B.Y + 110) / 90, 0, 1) * (.04 + .5 * sample('ridge', B.X / 60, B.Y / 160 + t * 1.3, 5) ** 2) * out, LIGHT))
        if t < .56:
            render(L, 'linxue-leap', t, gain=.84, mask=np.clip((2 - L.Y) * L.k * .5 + .5, 0, 1))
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
        lotus(L, X0, Y0 + 9, 24 * (.4 + .6 * u), .05 + .95 * u, .9 + 1.6 * go, min(1, u * 3) * out, 1.0)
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
