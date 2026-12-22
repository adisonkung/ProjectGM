"""Lucien Ultimate Black Miracle — six black wings open behind him, pair by pair, under a halo of iron thorns; fire eats along the
edge of every feather. When he lets go they all turn to light at once and go out over his people as a wave."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from lucien1 import BLOOD, CREAM, CRIM, GOLD, GRACE, INK, PALE
from sketch import feather, gore, quill

DAWN = [(0, GOLD * 0), (.12, GOLD * .45), (.4, GOLD * .95), (.8, GOLD * 1.2 + CREAM * .5), (1.4, CREAM * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
SOOT, ASH = hexc('100a10'), hexc('3a2a34')
FREE = 1.902                                                                 # he lets go: everything turns to light


class HD(kit.HD):
    burn = (.13, .10, .10)


def plan(base, length, spread, n, scale):
    """one right wing: arm from the back along `base`, feathers fanned from base + spread[0] to base + spread[1] (degrees, y down)"""
    out = []
    a = math.radians(base)
    arm = lambda k: (k * length * math.cos(a) , k * length * math.sin(a) - 10 * scale * math.sin(k * math.pi))
    for row, m, l0, l1, wd in ((0, n, 92, 66, 1.0), (1, n - 1, 60, 46, 1.0), (2, n + 1, 32, 26, 1.0), (3, n + 2, 19, 17, 1.0)):
        for i in range(m):
            k = i / (m - 1)
            x, y = arm(1 - .92 * k)
            an = base + spread[0] + (spread[1] - spread[0]) * k ** .85 + (0, 6, 10, 12)[row]
            out.append((row, x, y, an, (l0 + (l1 - l0) * k) * scale * (1 + .10 * math.sin(k * math.pi)), i + row * 20))
    return out


WINGS = [(plan(-52, 62, (-18, 92), 10, 1.0), .00, (3, -66)), (plan(-14, 58, (-14, 84), 9, .86), .22, (4, -58)), (plan(28, 44, (-16, 62), 8, .74), .44, (4, -48))]


def wings(ts, px=1.25):
    """origin = his feet, t = 0 when he lifts the staff"""
    r = random.Random(4)
    mot = [(r.uniform(-120, 120), r.uniform(-170, 0), r.uniform(20, 80), r.uniform(.1, 2.2), r.uniform(.4, .9), r.uniform(.8, 1.7)) for _ in range(120)]
    fly = [(r.uniform(.5, 1.4), r.uniform(-60, 60), r.uniform(.42, .62), r.uniform(0, .06)) for _ in range(400)]
    for t in ts:
        L = HD(480, 310, 240, 244, px)
        q = t - FREE
        out = smooth(clamp(q / .06)) if q > 0 else 0
        flash = math.exp(-((q - .02) / .07) ** 2)
        swell = smooth(prog(t, 1.45, FREE))                                   # the held breath before it
        up = clamp(t / .5) * (1 - smooth(clamp(q / .3)) if q > 0 else 1)
        L.add((np.exp(-((L.X / 105) ** 2 + ((L.Y + 76) / 74) ** 2)) * ((.12 + .10 * swell) * up + .42 * flash))[..., None] * (CRIM * (1 - out) + GOLD * out))
        rays(L, 0, -84, 190, (.10 + .22 * swell) * up + .9 * flash, t, GRACE, 4, inner=.35)
        rho = np.hypot(L.X, L.Y / .36)                                        # his circle: thorns on the ground
        th = np.arctan2(L.Y / .36, L.X)
        R = 74 * out3(clamp(t / .4))
        n = sample('ridge', th / TAU * 3 + t * .1, rho / 130 - t * .3, 5)
        spine = np.abs(np.mod(th / TAU * 24 + t * .15, 1) - .5) * 2
        m = np.exp(-((rho - R) / 1.6) ** 2) + np.exp(-((rho - R * .86) / .9) ** 2) * .5 + (rho > R) * (rho < R + 11 * np.clip(1 - spine * 3.2, 0, 1)) * .8
        L.cover(sstep(R, R - 12, rho) * .55 * up, BLOOD * .5 + INK)
        L.add(heat((m * (.6 + .7 * n) + sstep(R, R - 30, rho) * n ** 3 * .5) * up, GRACE))
        for w, (feathers, lag, root) in enumerate(reversed(WINGS)):
            o = clamp((t - .10 - lag) / .55)
            if o <= 0:
                continue
            op = 1 - (1 - o) ** 3 + .06 * math.sin(o * math.pi * 2) * (1 - o)
            beat = 3.2 * math.sin(t * 2.6 - w * .8) * (1 - swell) + 7 * swell
            for row, x, y, an, ln, i in feathers:
                k = (.18 + .82 * op)
                fold = (1 - op) * (78 - an) * .85                             # folded: every feather hangs down
                ang = an + fold - beat * (.6 + .4 * x / 60)
                px_, py_ = x * k, y * k + (1 - op) * 24 - beat * x / 70
                al = min(1, o * 4)
                gx = gy = 0
                if q > 0:
                    v, dv, lf, b = fly[(i + w * 97) % 400]
                    z = clamp((q - b) / lf)
                    a0 = math.radians(ang)
                    gx, gy = 150 * v * out3(z) * math.cos(a0 * .8), 90 * v * out3(z) * math.sin(a0) - 30 * z + dv * .25 * z
                    ang += dv * z
                    al *= (1 - z) ** .8
                if al <= .02:
                    continue
                a0 = math.radians(ang)
                cx, cy = root[0] + px_ + gx + math.cos(a0) * ln * .46, root[1] + py_ + gy + math.sin(a0) * ln * .46
                ember = .40 + .60 * swell + .13 * math.sin(i * 1.9 + t * 5)
                base = (SOOT if row < 2 else ASH * .7) * (1 - out) + CREAM * .9 * out
                sh = singe(base, ember * (1 - out) + 1.5 * out + 1.3 * flash, out)
                feather(L, cx, cy, ln, a0, sh, al, .95)
                feather(L, -cx, cy, ln, math.pi - a0, sh, al, .95, flip=True)
        h = out3(clamp((t - .50) / .35)) * (1 - smooth(clamp(q / .22)) if q > 0 else 1)
        if h > .02:
            halo(L, 0, -118, 25 * (.6 + .4 * h), t, h, .5 + .9 * swell + 1.5 * flash)
        for x, y, v, b, lf, s in mot:                                          # ash and embers
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 7 * math.sin(z * 5 + x)) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.4 * math.sin(math.pi * z), GRACE))
        yield L


def singe(base, e, light):
    """a black feather with fire in its edge; light 0..1 turns it into a white one"""
    def f(n, X, Y, s):
        up = np.clip(n[..., 2] * .8 + .30, 0, 1)
        lam = np.clip(n[..., 0] * -.35 + n[..., 2] * .6 + .1, 0, 1)
        c = base * (.55 + 1.3 * up)[..., None] + CRIM * (lam ** 3 * .30 * (1 - light))[..., None] + PALE * (lam ** 5 * (.10 + .6 * light))[..., None]
        fire = np.clip(-n[..., 2] * .9 + np.abs(n[..., 0]) * .5 - .05, 0, 1) ** 1.6 * (.35 + 1.1 * sample('ridge', X / 60, Y / 60, 6))
        return c.astype(np.float32), heat((fire * 1.3 + s * .16 + lam ** 6 * .5 + light * .9) * e, GRACE)
    return f


def halo(L, x, y, r, t, a, e):
    """a crown of iron thorns, seen from the front and a little below"""
    k = np.linspace(0, TAU, 90)
    pal = (INK, hexc('5a4038') * .9, GOLD * .9)
    for ph in (0, math.pi):
        rr = r + 1.6 * np.sin(k * 9 + ph + t * .6)
        gore(L, np.stack([x + np.cos(k) * rr, y + np.sin(k) * rr], 1), np.full(90, 1.9 * a), 0, pal, GRACE, .8 + e, 3 + int(ph), 0)
    for i in range(18):
        an = TAU * i / 18 + t * .12
        ln = (17 if i % 3 == 0 else 8.5) * a
        d, q = np.array([math.cos(an), math.sin(an)]), np.array([-math.sin(an), math.cos(an)])
        b = np.array([x, y]) + d * r
        gore(L, np.stack([b + d * u * ln + q * u * u * 2.4 for u in np.linspace(0, 1, 7)]), np.linspace(2.3, .3, 7) * a, 0, pal, GRACE, .9 + e, i, 0)
    rr = np.hypot(L.X - x, L.Y - y)
    L.add(heat((np.exp(-((rr - r + 4.5) / .8) ** 2) * .8 + np.exp(-(rr / (r * .9)) ** 4) * .05) * e * a, GRACE))
    flare(L, x, y - r, 40, .5 * e * a, GRACE, (0, math.pi / 2))


def dawn(ts, px=2.0):
    """origin = his feet, in front of him, when he lets go"""
    sp = Spray(130, 5, (70, 360), (.2, .6), a=(-math.pi, .05), born=(0, .05), grav=150, flat=1, spread=(16, 40))
    for t in ts:
        L = HD(300, 280, 150, 226, px)
        e = math.exp(-(t / .06) ** 2)
        c = 1 - smooth(prog(t, .10, .52))
        w = 11 + 26 * out3(clamp(t / .3))
        n = sample('ridge', L.X / 90, L.Y / 200 + t * 1.6, 4)
        col = np.exp(-(L.X / w) ** 2) * sstep(8, -6, L.Y) * np.clip((L.Y + 224) / 130, 0, 1)
        L.add(heat(col * (.22 + 1.2 * n ** 1.8) * c, DAWN))
        rays(L, 0, -66, 150, 1.1 * e, t, DAWN, 7, inner=.2)
        flare(L, 0, -66, 170, 1.9 * e, DAWN, (0, math.pi / 2))
        z = clamp(t / .4)
        shock(L, 0, 0, 14 + 62 * out3(z), 12 * (1 - z) + 1.5, 1.3 * (1 - z) ** 1.3, t, DAWN, .36, 3)
        sparks(L, sp.at(t, 0, -60), DAWN, 1.9)
        yield L


_r = random.Random(21)
DRIFT = [(TAU * i / 42 + _r.uniform(-.06, .06), _r.uniform(-20, 4), _r.uniform(26, 44), _r.uniform(-8, 26), _r.uniform(0, TAU), _r.uniform(.8, 1.25)) for i in range(42)]


def wave(ts, px=1.25):
    """origin = his feet; the crest grows from .54 to 3 cells in .42 s, the heal goes with it"""
    for t in ts:
        L = HD(560, 330, 280, 188, px)
        u = clamp(t / .42)
        R = 80 * (.54 + 2.46 * u)
        c = (1 - smooth(prog(t, .40, .82))) * clamp(t / .04)
        fl = .44
        rho, th = np.hypot(L.X, L.Y / fl), np.arctan2(L.Y / fl, L.X)
        n = sample('ridge', th / TAU * 4, rho / 150 - t * 1.4, 4)
        inside = np.exp(-np.clip(R - rho, 0, 999) / 62) * (rho < R)
        L.add(heat((inside * (.16 + .9 * n ** 2)) * c, DAWN))
        L.add(heat(np.exp(-((rho - R) / 3.4) ** 2) * (.7 + 1.1 * n) * 1.2 * c, DAWN))
        side = np.where(np.abs(L.X) < R, np.sqrt(np.clip(1 - (L.X / R) ** 2, 0, 1)) * R * fl, 0)   # a curtain of light stands on the crest
        for s in (-1, 1):
            up = s * side - L.Y
            h = 34 * (.5 + .9 * sample('cloud', L.X / 90, np.float32(.3 * s + t), 6))
            v = up / h
            L.add(heat((v > 0) * np.clip(1 - v, 0, 1) ** 2 * (np.abs(L.X) < R) * (.10 + .9 * sample('ridge', L.X / 40, L.Y / 120 + t, 8) ** 2) * 1.2 * c, DAWN))
        for a, dr, ln, tilt, ph, sp in sorted(DRIFT, key=lambda q: math.sin(q[0])):   # white feathers ride on it
            rr = R + dr + max(0, t - .42) * 60 * sp
            x, y = math.cos(a) * rr, math.sin(a) * rr * fl - 9 - 7 * math.sin(ph + t * 5) - max(0, t - .42) * 34 * sp
            al = c * clamp(t / .08)
            if al > .03:
                an = math.atan2(math.sin(a) * fl, math.cos(a)) + .85 + math.radians(tilt) * math.sin(ph + t * 4)
                feather(L, x, y, ln, an, quill(CREAM * .85, PALE, DAWN, (0, 0), 260, 1.2, .8), al, .70 + .3 * abs(math.sin(ph + t * 5)))
        yield L


def blessing(ts, px=2.0):
    """origin = the feet of a healed ally: one feather comes down and goes out in the breast"""
    r = random.Random(2)
    mot = [(r.uniform(-24, 24), r.uniform(-60, 4), r.uniform(26, 80), r.uniform(.20, .56), r.uniform(.25, .42), r.uniform(.7, 1.5)) for _ in range(34)]
    for t in ts:
        L = HD(150, 200, 75, 166, px)
        u = clamp(t / .30)
        a = clamp(t / .05) * (1 - smooth(prog(t, .30, .42)))
        hit = math.exp(-((t - .33) / .06) ** 2)
        x, y = 15 * math.sin(u * 5.2 + .6) * (1 - u * .6), -138 + 92 * smooth(u)
        L.add((np.exp(-((L.X / 30) ** 2 + ((L.Y + 46) / 40) ** 2)) * (.10 * a + .5 * hit))[..., None] * GOLD)
        if a > .02:
            feather(L, x, y, 46, math.radians(100) + .8 * math.cos(u * 5.2 + .6) * (1 - u * .5), quill(CREAM, PALE, DAWN, (x, y - 20), 60, 1.5), a, .55 + .45 * abs(math.cos(u * 6)))
            L.add(heat(np.exp(-(((L.X - x) / 9) ** 2 + ((L.Y - y) / 22) ** 2)) * .30 * a, DAWN))
        rays(L, 0, -46, 74, .8 * hit, t, DAWN, 3, inner=.2)
        flare(L, 0, -46, 80, 1.3 * hit, DAWN, (0, math.pi / 2))
        z = clamp((t - .32) / .32)
        if z > 0:
            shock(L, 0, 0, 10 + 34 * out3(z), 8 * (1 - z) + 1.5, 1.1 * (1 - z) ** 1.3, t, DAWN, .36, 4)
        for q, b, v, s0, lf, s in mot:
            z = (t - s0 - .05) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - q) ** 2 + (L.Y - b + v * z) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z), DAWN))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lucien-ult-wings': dict(fn=wings, ts=S(0, 64 * .04, .04), ms=40),
    'lucien-ult-dawn': dict(fn=dawn, ts=S(0, 17 * F), ms=1000 / 30),
    'lucien-ult-tide': dict(fn=wave, ts=S(0, 25 * F), ms=1000 / 30),
    'lucien-ult-feather': dict(fn=blessing, ts=S(0, 25 * F), ms=1000 / 30),
}
