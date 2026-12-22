"""Mo Ye S1 Orchid Sever — the first thrust opens a black orchid in the wound, the second cut takes it in two and the
halves come apart in petals. Draft: petals drawn in code."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, smooth, sparks, sstep)
from extra import cover, window

INK, WINE, CRIM, ROSE, PALE = hexc('0c0207'), hexc('4a0620'), hexc('c4113f'), hexc('ff5f8c'), hexc('fff0f4')
BLOOD = [(0, WINE * 0), (.12, WINE * .8), (.4, CRIM * .75), (.8, CRIM * 1.5 + ROSE * .3), (1.4, ROSE * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 40
CUT = .25                                                                    # the second hit, after the first
SLASH = (.80, -.60)                                                          # its direction


class HD(kit.HD):
    burn = (.14, .10, .12)


def petal(L, x, y, a, ln, w, cols, seed=1, curl=.0, light=1.0, alpha=1.0, frill=0.0, tip=.62, gone=0.0):
    """one petal, root at (x, y), growing along angle a. cols = (deep, flesh, vein, hem)"""
    if ln < 2 or alpha <= .01:
        return
    r = ln * 1.15 + w
    sl = window(L, (x - r, y - r), (x + r, y + r))
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    c, s = math.cos(a), math.sin(a)
    u, v = (X * c + Y * s) / ln, -X * s + Y * c
    v = v - curl * ln * u * u
    prof = w * np.clip(u / tip, 0, 1) ** .62 * np.clip((1 - u) / (1 - tip), 0, 1) ** .56
    if frill:
        prof = prof * (1 + frill * (sample('fine', u * .55 + seed * .3, np.sign(v) * .2 + seed * .17, seed) - .5) * np.clip(u * 2, 0, 1))
    prof = prof + 1e-3
    al = np.clip((prof - np.abs(v)) * L.k * .8 + .5, 0, 1) * (u > 0) * (u < 1) * alpha
    q = v / prof
    if gone > 0:
        al = al * sstep(gone * 1.2 - .1, gone * 1.2 + .05, sample('fine', X / 90, Y / 90, seed))
    (deep, flesh, vein), hem = cols[:3], cols[3]
    fan = np.abs(np.sin((q * 2.2 + .15 * np.sin(u * 5)) * 4.2)) ** 9 * np.clip(1.15 - u, 0, 1) * np.clip(u * 4, 0, 1)
    fold = np.exp(-(q / .16) ** 2)
    sh = np.clip(.55 + .5 * np.where(q < 0, .55 - q * .5, -.10 + q * .55) - .45 * fold + .25 * (sample('cloud', u * .6 + seed * .2, q * .25, seed) - .5), .06, 1.3)
    col = (deep + (flesh - deep) * (np.clip(u * 1.1, 0, 1) ** 1.2 * sh)[..., None]) * (.55 + .7 * sh)[..., None] + vein * (fan * .55)[..., None]
    cover(L, sl, al * .97, col * light)
    edge = np.exp(-((1 - np.abs(q)) * prof / 1.1) ** 2) * al
    L.light[sl] += heat(edge * (.35 + .55 * (q < 0)) * light + fan * al * .22 * light, hem)


DARK = (INK * .6, WINE * 1.7 + CRIM * .06, CRIM * .9, [(0, WINE * 0), (.4, CRIM * .8), (.8, CRIM * 1.8), (1.4, ROSE * 1.8), (3, PALE * 6)])
LIP = (WINE * .8, CRIM * 1.3 + ROSE * .12, ROSE * 1.6, BLOOD)


def orchid(L, u, t, gone=0.0, light=1.0):
    """three sepals behind, two broad petals, a frilled lip. u = how far it has opened"""
    sway = .05 * math.sin(t * 9)
    for i, a in enumerate((-math.pi / 2, .62, math.pi - .62)):
        k = smooth(clamp(u * 1.5 - .08 * i))
        petal(L, 0, 0, a + sway * (1 if i else .4), 62 * k, 13.5 * k, DARK, 3 + i, (.10, -.12, .12)[i], light, 1, 0, .55, gone)
    for i, (a, c) in enumerate(((-.40, .16), (math.pi + .40, -.16))):
        k = smooth(clamp(u * 1.5 - .28))
        petal(L, 0, 0, a + sway, 60 * k, 25 * k, DARK, 7 + i, c, light * 1.15, 1, .35, .58, gone)
    k = smooth(clamp(u * 1.7 - .62))
    petal(L, 0, 2, math.pi / 2 + .30 + sway, 25 * k, 10 * k, LIP, 11, .2, light, 1, .3, .6, gone)
    petal(L, 0, 2, math.pi / 2 - .30 + sway, 25 * k, 10 * k, LIP, 12, -.2, light, 1, .3, .6, gone)
    petal(L, 0, 3, math.pi / 2 + sway, 37 * k, 17 * k, LIP, 13, 0, light * 1.2, 1, .6, .66, gone)
    if k > .1:                                                               # the throat glows like a coal
        L.add(heat(np.exp(-(((L.X / 7) ** 2 + ((L.Y - 4) / 9) ** 2))) * 2.4 * k * (1 - gone), BLOOD))


def shift(L, S, dx, dy, mask):
    """lays the part of S under `mask` onto L, moved"""
    M = np.float32([[1, 0, dx * L.k], [0, 1, dy * L.k]])
    mv = lambda im: cv2.warpAffine(im, M, (L.W, L.H), flags=cv2.INTER_LINEAR)
    m = mask[..., None]
    c, a, l = mv(S.c * m), mv(S.a * mask), mv(S.light * m)
    L.light *= (1 - a)[..., None]
    L.c = L.c * (1 - a)[..., None] + c
    L.a = L.a * (1 - a) + a
    L.light += l


def bloom(ts, px=2.0):
    """origin = the target's body, t = 0 on the first hit"""
    rng = random.Random(6)
    fall = [(rng.uniform(-1, 1), rng.uniform(-44, 44), rng.uniform(40, 150), rng.uniform(10, 17), rng.uniform(0, TAU), rng.uniform(-7, 7), rng.uniform(.30, .52), rng.uniform(0, .10)) for _ in range(26)]
    sp1 = Spray(50, 3, (120, 420), (.10, .28), a=(-.7, .7), grav=160, flat=1)
    sp2 = Spray(110, 5, (110, 460), (.16, .44), a=(-1.3, .1), born=(CUT, CUT + .04), grav=260, flat=1, spread=(20, 14))
    dx, dy = SLASH
    for t in ts:
        L = HD(230, 220, 115, 112, px)
        cut = max(0, t - CUT)
        gone = smooth(prog(cut, .16, .52))
        u = clamp((t - .02) / .19)
        glow = .85 + 1.0 * math.exp(-((t - .05) / .05) ** 2) + 1.4 * math.exp(-(cut / .05) ** 2) * (cut > 0)
        L.add((np.exp(-(np.hypot(L.X, L.Y) / 58) ** 2 * 1.5) * (.06 + .16 * u) * (1 - gone))[..., None] * CRIM)
        S_ = HD(230, 220, 115, 112, px)
        orchid(S_, u, t, gone, .9 + .25 * glow)
        d = (L.X * dy - L.Y * dx) * -1                                       # signed distance from the cut
        if cut <= 0:
            shift(L, S_, 0, 0, np.ones_like(L.X))
        else:
            z = 3 + 15 * out3(clamp(cut / .20)) + 26 * cut
            for sg in (-1, 1):
                nx, ny = dy * -sg, dx * sg
                shift(L, S_, nx * z + dx * 7 * sg * out3(clamp(cut / .25)), ny * z + (60 * cut * cut if sg > 0 else 0), np.clip(d * sg * L.k + .5, 0, 1))
        c = 1 - prog(t, 0, .13)
        if c > 0:                                                            # the thrust
            blade(L, (-92, 5), (-92 + 178 * out3(clamp(t / .04)), -3), 5 * c + .3, 1.7 * c, t, BLOOD, 3, INK)
            flare(L, 0, 0, 104, 1.9 * c ** 2, BLOOD, (0, math.pi / 2))
        if cut > 0:                                                          # the cut
            c = 1 - prog(cut, 0, .22)
            k = out3(clamp(cut / .045))
            blade(L, (-dx * 100, -dy * 100), (-dx * 100 + dx * 205 * k, -dy * 100 + dy * 205 * k), 9 * c ** .8 + .3, 2.0 * c, t, BLOOD, 5, INK, 0)
            rays(L, 0, 0, 74, 1.1 * c ** 2.4, t, BLOOD, 4, inner=.16)
            flare(L, 0, 0, 128, 2.0 * c ** 2.4, BLOOD, (math.atan2(dy, dx), math.atan2(dy, dx) + math.pi / 2))
            for side, off, v, s, ph, w, lf, b in fall:                       # what falls from it
                q = (cut - b) / lf
                if 0 < q < 1:
                    T = q * lf
                    sg = 1 if side > 0 else -1
                    x = dx * off + dy * -sg * (10 + v * T) + 16 * math.sin(ph + T * 7)
                    y = dy * off + dx * sg * (10 + v * T) + 130 * T * T
                    petal(L, x, y, ph + w * T, s, s * .30 * (.35 + .65 * abs(math.cos(ph * 2 + w * T))), LIP if v > 95 else DARK, int(off) % 9, .25, 1.3, clamp((1 - q) * 3))
        sparks(L, sp1.at(t), BLOOD, 2.2)
        sparks(L, sp2.at(t), BLOOD, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'moye-s1-orchid': dict(fn=bloom, ts=S(0, 32 * F), ms=25)}
