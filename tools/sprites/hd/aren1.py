"""Aren S1 Rising Slash — his blade goes up and the sun comes up with it: a disc of engraved gold rises out of the ground
behind the target, throws its rays and burns away. Draft: the disc is drawn in code."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from extra import cover

INK, RUST, AMBER, GOLD, PALE = hexc('150a02'), hexc('7a3e08'), hexc('ff9a1c'), hexc('ffd35c'), hexc('fff7dc')
SOUL = [(0, RUST * 0), (.12, RUST * .5), (.4, AMBER * .45 + GOLD * .15), (.8, AMBER * .5 + GOLD * 1.0), (1.4, GOLD * 2.7), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 40
RAD = 46


class HD(kit.HD):
    burn = (.14, .13, .06)


def disc(L, x, y, spin, e, floor, gone, t):
    """a sun of beaten gold: boss, engraved ring, sixteen flames, straight and waved by turns"""
    X, Y = L.X - x, L.Y - y
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) - spin
    n = 16
    a = np.mod(th / TAU * n + .5, 1) - .5                                    # across one flame
    odd = np.mod(np.floor(th / TAU * n + .5), 2)
    ln = np.where(odd > 0, 34, 46)
    k = np.clip((rho - RAD * .86) / ln, 0, 1.2)
    wav = np.where(odd > 0, .20 * np.sin(k * 7) * k, 0)
    wd = np.where(odd > 0, .40, .34) * np.clip(1 - k, 0, 1) ** .8
    q = (a - wav) / np.maximum(wd, 1e-3)
    fl = np.clip((1 - np.abs(q)) * wd * TAU / n * np.maximum(rho, 1) * L.k * .8 + .5, 0, 1) * (k > 0) * (k < 1)
    body = np.clip((RAD - rho) * L.k + .5, 0, 1)
    al = np.maximum(body, fl) * np.clip((floor - L.Y) * L.k * .5 + .5, 0, 1)
    if gone > 0:
        al = al * sstep(gone * 1.3 - .14, gone * 1.3 + .05, sample('fine', X / 100, Y / 100, 3) * .7 + .3 * np.clip(1 - rho / 90, 0, 1))
    rr = rho / RAD
    groove = sum(np.exp(-((rr - g) / .018) ** 2) for g in (.94, .72, .66, .30))
    teeth = np.exp(-((np.mod(th / TAU * 48, 1) - .5) / .16) ** 2) * (rr > .74) * (rr < .92)
    petals = np.abs(np.sin(th * 6 + .0)) ** .7 * sstep(.31, .36, rr) * sstep(.65, .58, rr)
    face = (.42 + .30 * petals + .22 * teeth + .35 * sstep(.30, .0, rr)) * (rr < 1) + np.where(q < 0, .82, .34) * (rr >= 1)
    brush = sample('fine', th * 1.2, rr * .8, 6)
    lean = np.clip(.75 - .55 * Y / RAD * .6 - .2 * X / RAD, .2, 1.5)
    lit = np.clip(face * 1.45 * lean * (.75 + .5 * brush) - .30 * groove * (rr < 1), .02, 1.5)
    col = RUST * .34 + (GOLD * .95 + AMBER * .22) * lit[..., None] + PALE * (np.clip(lit - .62, 0, 1) ** 1.5 * 1.3)[..., None]
    cover(L, np.s_[:, :], al, col.astype(np.float32))
    rim = np.exp(-((rho - RAD) / 1.1) ** 2) + np.exp(-((1 - np.abs(q)) * wd * TAU / n * rho / .8) ** 2) * fl * (q < 0) * .8 + .6 * np.exp(-((rr - .69) / .02) ** 2)
    L.add(heat((rim * .9 + sstep(.30, .05, rr) * 1.1 + petals * .12) * al * e, SOUL))


def sun(ts, px=2.0):
    """behind the target; origin = its feet, t = 0 on the hit"""
    sp = Spray(90, 4, (60, 330), (.25, .62), a=(-math.pi * .92, -math.pi * .08), born=(0, .14), spread=(40, 4), grav=60, flat=1)
    for t in ts:
        L = HD(260, 220, 130, 172, px)
        up = 1 - (1 - clamp(t / .20)) ** 3 * math.cos(clamp(t / .20) * 2.2)
        y = 52 - 88 * up
        gone = smooth(prog(t, .42, .74))
        out = 1 - gone
        e = .85 + 1.7 * math.exp(-((t - .12) / .06) ** 2)
        sky = sstep(16, -4, L.Y)
        for r, g, n, s in ((150, 1.0, 1.0, 5), (104, .8, 1.6, 8)):            # the day it brings
            A = HD(260, 220, 130, 172, px)
            rays(A, 0, y, r * (.4 + .6 * out3(clamp(t / .16))), g * e * out, t * .5, SOUL, s, inner=.20, n=n)
            L.add(A.light * sky[..., None])
        L.add((np.exp(-((L.X / 74) ** 2 + ((L.Y - y) / 66) ** 2)) * .24 * e * out * sky)[..., None] * GOLD)
        disc(L, 0, y, .10 + .55 * t, e, 3, gone, t)
        ln = np.exp(-(np.abs(L.X) / 60) ** 2) * np.exp(-((L.Y - 2) / 1.6) ** 2)
        L.add(heat(ln * 2.6 * e * out * clamp(t / .04), SOUL))                # the horizon, white hot
        z = clamp(t / .34)
        shock(L, 0, 2, 20 + 62 * out3(z), 14 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, SOUL, .30, 3)
        sparks(L, sp.at(t, 0, -6), SOUL, 2.0)
        yield L


def slash(ts, px=2.0):
    """in front: the cut through the body, going up; origin = the target's body"""
    sp = Spray(100, 6, (140, 560), (.14, .40), a=(-2.2, -.7), born=(0, .05), grav=260, flat=1)
    for t in ts:
        L = HD(220, 250, 104, 150, px)
        c = 1 - prog(t, .02, .30)
        k = out3(clamp(t / .07))
        if c > 0:
            arc(L, -46, -26, 82, 1.05 - 2.35 * k, .35 + 1.75 * k * (.4 + .6 * c), 26, 1.35 * c ** .6, t, SOUL, (INK, RUST * .8), 5, 1.12, -1, c ** .5)
        blade(L, (-22, 62), (-22 + 62 * k, 62 - 178 * k), 6 * c ** .8 + .3, 1.5 * c, t, SOUL, 4, INK, -12)
        rays(L, 0, 0, 66, 1.0 * c ** 3, t, SOUL, 4, inner=.18)
        flare(L, 2, -4, 124, 1.9 * (1 - prog(t, 0, .16)) ** 2, SOUL, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 10), SOUL, 2.3)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-s1-sun': dict(fn=sun, ts=S(0, 30 * F), ms=25),
    'aren-s1-cut': dict(fn=slash, ts=S(0, 17 * F), ms=25),
}
