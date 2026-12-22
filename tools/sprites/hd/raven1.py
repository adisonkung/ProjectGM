"""Raven S1 Crimson Double Cleave — cut one sheds black feathers, cut two crosses it and a raven of shadow bursts out of the wound."""
import math
import random

import numpy as np

import kit
from extra import feather, quill, wing
from kit import (TAU, Fluid, Sim, Spray, arc, blade, clamp, fire, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep)
from raven import BLOOD, FIRE, HOT, RED, SILK, WINE

BLACK = hexc('221a28')
F = 1 / 30


class HD(kit.HD):
    burn = (.20, .055, .035)


class Down:
    """feathers blown out of a wound: fast, then they tumble and drift"""

    def __init__(self, n, seed, speed, size, a=(0, TAU)):
        r = random.Random(seed)
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(0, TAU), r.uniform(-4, 4), r.uniform(2.5, 6), r.uniform(0, TAU), r.random() < .5, r.uniform(0, .04)) for _ in range(n)]

    def draw(self, L, t, x, y, shade, life):
        for a, v, s, ph, w, tw, tp, fl, bo in self.p:
            q = t - bo
            if q <= 0:
                continue
            d = v * (1 - math.exp(-q * 5.5)) / 5.5
            px, py = x + math.cos(a) * d + 7 * math.sin(q * 5 + ph) * q, y + math.sin(a) * d * .85 + 34 * q * q * 2
            al = 1 - smooth(prog(q, life * .55, life))
            if al > 0:
                m = math.exp(-q * 7)
                feather(L, px, py, s, a * m + (a + w * q * .6) * (1 - m), shade, al, math.cos(tp * (1 - m) + tw * q), fl)


def slash(t, L, cx, cy, R, a0, sweep, turn, W, life, seed, e=1.3):
    u = out3(clamp(t / .13))
    fade = 1 - smooth(prog(t, .10, life))
    if fade > 0:
        arc(L, cx, cy, R, a0 + turn * sweep * u, sweep * .95 * u * (1 - .45 * prog(t, .12, life)) + .08, W, e, t, FIRE, (WINE, BLOOD * .7), seed, .92, turn, fade, 3.0, .85, 1.8)


def one(ts, px=2.0):
    """origin = the target's body: the first chop"""
    w, h, ox, oy = 300, 270, 150, 140
    dn = Down(9, 4, (300, 760), (30, 46), a=(-.9, 1.6))
    sp = Spray(110, 5, (90, 420), (.18, .5), a=(-.9, 1.7), grav=220)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        hit = math.exp(-t * 7)
        L.add((np.exp(-((L.X / 70) ** 2 + (L.Y / 64) ** 2) * 1.6) * .42 * hit)[..., None] * RED)
        dn.draw(L, t, 4, 4, quill(BLACK, RED * 1.2 + HOT * .2, FIRE, (0, 0), 70, .25 + 1.2 * hit), .52)
        slash(t, L, -78, 14, 112, -2.05, 2.75, 1, 62, .42, 3)
        c = 1 - prog(t, 0, .20)
        rays(L, 14, 0, 84, 1.2 * c ** 1.5, t, FIRE, 5, .9)
        flare(L, 14, 0, 120, 2.2 * c ** 2.2, FIRE, (.9, .9 + math.pi / 2))
        sparks(L, sp.at(t, 14, 0), FIRE)
        yield L


def two(ts, px=2.0):
    """origin = the target's body: the second chop closes the cross, shadow wings open and fly apart"""
    w, h, ox, oy = 400, 340, 200, 190
    dn = Down(30, 9, (380, 1150), (28, 58))
    sp = Spray(210, 6, (120, 560), (.22, .66), born=(0, .05), grav=230)
    rng = random.Random(2)
    rib = [(a + rng.uniform(-.15, .15), rng.uniform(80, 130), rng.choice((-1, 1)) * rng.uniform(20, 48), rng.uniform(7, 12)) for a in (-2.7, -1.9, -.7, -.1, .5, 2.4, 3.1)]

    def feed(f, t):
        if t < .10:
            f.splat(np.exp(-((f.X / 34) ** 2 + (f.Y / 36) ** 2)) * .7, .28, .9, f.X * 10, f.Y * 8 - 90)
        if .20 < t < .40:
            f.splat(np.exp(-(((np.abs(f.X) - 62) / 40) ** 2 + ((f.Y + 48) / 38) ** 2)) * sstep(.4, .8, sample('fine', f.X / 120, f.Y / 120 - t, 4)) * .4, .12, .2, f.X * 1.5, -60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=180, cool=4.6, fade=1.7, churn=1800, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 6), 1 - smooth(prog(t, .42, .76))
        L.add((np.exp(-((L.X / 110) ** 2 + (L.Y / 95) ** 2) * 1.5) * (.70 * hit + .06 * end))[..., None] * RED)
        smoke(L, fl, hexc('0c0209') * 1.6, WINE * 2.0, .82 * end, .7 + 1.8 * hit)
        fire(L, fl, FIRE, .7, t, 1.7)
        sh = quill(BLACK, RED * 1.2 + HOT * .25, FIRE, (0, 6), 105, .22 + 1.1 * hit)
        o, br = out3(clamp((t - .02) / .16)), smooth(prog(t, .27, .44))
        if t > .02 and br < 1:
            for s in (-1, 1):
                wing(L, 0, -2 - 18 * br, s, min(1, o), lambda row: sh, 1 - br, 1.22 + .10 * br, .8 * (1 - o) - .5 * br)
        for i, (a, ln, bend, wd) in enumerate(rib):
            k = np.linspace(0, 1, 50)
            st = .8 * smooth(prog(t, .2, .62))
            q = st + (1 - st) * k
            g = out3(clamp(t / .2))
            r, s = 6 + ln * g * q, bend * q ** 1.6 * g + np.sin(q * 5 + i - t * 7) * 12 * q
            p = np.stack([np.cos(a) * r - np.sin(a) * s, (np.sin(a) * r + np.cos(a) * s) * .8 + 26 * q * t], 1)
            silk(L, p, wd * np.clip(k * 4 + .05, 0, 1) * (1 - k) ** .7 * (.4 + .6 * end), t, SILK, i + 3, 1.05 * prog(t, .28, .68), 1 + 1.6 * hit, .8 * math.exp(-t * 3))
        dn.draw(L, t, 0, -4, sh, .78)
        slash(t + .20, L, -78, 14, 112, -2.05, 2.75, 1, 62, .44, 3, .8)          # cut one still glows
        slash(t, L, -84, -12, 128, 2.0, 2.9, -1, 76, .46, 6, 1.5)
        c = 1 - prog(t, 0, .24)
        if c > 0:
            rays(L, 16, 0, 128, 1.45 * c ** 1.5, t, FIRE, 9, .9)
            flare(L, 16, 0, 180, 2.8 * c ** 2.2, FIRE, (.9, -.72))
        sparks(L, sp.at(t, 14, 0), FIRE)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'raven-s1-one': dict(fn=one, ts=S(0, 16 * F), ms=1000 / 30),
    'raven-s1-two': dict(fn=two, ts=S(0, 23 * F), ms=1000 / 30),
}
