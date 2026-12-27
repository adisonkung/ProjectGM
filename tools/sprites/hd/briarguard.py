"""Briar Guard, F7. Briar Stance — the leaf star of his own shield, half again as tall as he is: three briars weave a ring before him and eight
leaves of light open inside it. It stands for as long as he takes less damage, sparks when he is hit and goes as falling leaves."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from standin import bark, thorn

FL = .36
T0 = 1.5
ON, OFF = .45, .45
CX, CY, R, SQ = 24, -39, 43, .74                                              # it stands before him, seen half from the side
FERN, GOLD, PALE, DEEP = hexc('63d23a'), hexc('ffd76a'), hexc('fbffd8'), hexc('0c1f08')
STEM, TIP = hexc('5a3a1e'), hexc('f0dca0') * .9
LEAF = [(0, FERN * 0), (.10, hexc('123a08') * .8), (.32, FERN * .55), (.70, FERN * 1.15 + GOLD * .25), (1.2, FERN * 1.2 + GOLD * 1.3), (1.9, GOLD * 1.6 + PALE * 2.2), (3.2, PALE * 7)]
FALLEN = (hexc('4f8f22') * .8, hexc('86b83a') * .75, hexc('c9a83c') * .8)


class HD(kit.HD):
    burn = (.12, .14, .04)


def ring(L, ph, grow, light, gone=0.0):
    """three briars woven round, starting at the foot on both sides"""
    if grow < .06:
        return
    seg = []
    n = 150
    for i in range(3):
        for side in (-1, 1):
            u = np.linspace(0, 1, n) * max(grow, .02)
            a = math.pi / 2 + side * math.pi * u                                # from below, up both sides
            br = 7 * a + TAU * i / 3
            r = R + 4.6 * np.cos(br) + 1.0 * np.sin(3 * a + TAU * ph + i)
            p = np.stack([CX + np.cos(a) * r * SQ, CY + np.sin(a) * r], 1)
            dep = np.sin(br)
            for c in np.split(np.arange(n), np.flatnonzero(np.diff((dep > 0).astype(int)) != 0) + 1):
                if len(c) > 1:
                    c = np.arange(max(0, c[0] - 2), min(n, c[-1] + 3))
                    seg.append((dep[c].mean(), i, side, c, p))
    r = random.Random(3)
    for k in range(22):                                                        # thorns look outward
        a = TAU * (k + r.uniform(-.25, .25)) / 22
        q = abs(((a - math.pi / 2 + math.pi) % TAU) - math.pi) / math.pi
        if q < grow - .03 and gone < 1:
            x, y = CX + math.cos(a) * (R + 3) * SQ, CY + math.sin(a) * (R + 3)
            thorn(L, x, y, r.uniform(8, 13), math.atan2(math.sin(a), math.cos(a) * SQ) + r.uniform(-.35, .35), 2.2, STEM * 1.2, TIP, 1 - gone)
    for dep, i, side, c, p in sorted(seg, key=lambda s: s[0]):
        w = 3.3 * np.minimum(1, (n - 1 - c) / 10) if grow < 1 else np.full(len(c), 3.3)
        bark(L, p[c], np.maximum(w, .3), STEM, seed=20 + i, rough=.9, kcol=(1.5, 1.4, 1.0), amb=(.42, .46, .36), stops=LEAF, sap=1.0 + 1.6 * light, run=ph + i / 3 + (side > 0) * .5,
             twist=3.0, moss=hexc('2f5a18') * .9, gone=gone)


def star(L, ph, e, light, gone=0.0, front=1.0):
    """eight leaves of light round an amber boss"""
    sl = window(L, (CX - 48, CY - 56), (CX + 48, CY + 56))
    X, Y = (L.X[sl] - CX) / SQ, L.Y[sl] - CY
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    noise = sample('fine', L.X[sl] / 60, L.Y[sl] / 60, 4)
    left = sstep(gone * 1.2 - .1, gone * 1.2 + .06, noise) if gone else 1.0
    pane = np.clip((R - 3 - rho) * L.k * .4 + .5, 0, 1) * e * left
    cover(L, sl, pane * .34, DEEP + FERN * .10)
    cl = sample('ridge', X / 130 + ph, Y / 130, 6)
    L.light[sl] += heat(pane * (.07 + .22 * cl ** 2 + .22 * sstep(R - 12, R - 3, rho)) * (1 + light), LEAF)
    for layer, (off, ln, wd, dim) in enumerate(((TAU / 16, .80, 8.2, .62), (0, .96, 10.6, 1.0))):     # four behind, four before
        for j in range(4 if layer else 4):
            a = TAU * j / 4 + off * 2 + (0 if layer else 0)
            op = out3(clamp(e * 1.5 - .07 * j)) * (1 + .035 * math.sin(TAU * ph + j * 1.7 + layer))
            if op <= .03:
                continue
            c, s = math.cos(a), math.sin(a)
            u, v = (X * c + Y * s) / ((R - 5) * ln * op), -X * s + Y * c
            w = wd * op * np.clip(u / .42, 0, 1) ** .75 * np.clip((1 - u) / .58, 0, 1) ** .85 + 1e-3
            m = np.clip((w - np.abs(v)) * L.k * .7 + .5, 0, 1) * (u > 0) * (u < 1) * left
            half = np.where(v > 0, 1.0, .62)
            rib = np.exp(-(((np.abs(v) - (u * 34) % 5.2 * 0 - 0) / 40)) ** 2) * (.5 + .5 * np.cos((u * 38 - np.abs(v) * .9)))
            cover(L, sl, m * .86 * dim, DEEP * .9 + (hexc('5fae2c') * .55 + GOLD * .06) * (half * (.45 + .65 * rib))[..., None])
            edge = np.exp(-((w - np.abs(v)) / 1.1) ** 2) * (w > 1)
            sweep = np.exp(-(((th / TAU - ph + .5) % 1 - .5) / .10) ** 2)
            g = m * (edge * .62 + np.exp(-(v / .7) ** 2) * .55 + .05 * half + .06 * rib + .9 * sweep * (.25 + .75 * edge)) * dim
            L.light[sl] += heat(g * (.85 + 1.2 * light) * min(1, e * 1.4), LEAF)
    b = np.hypot(X, Y) / 7.5
    m = np.clip((1 - b) * 7.5 * L.k * .7 + .5, 0, 1) * min(1, e * 2) * left
    lam = np.clip(.45 - X / 16 - Y / 13, .1, 1.3)
    cover(L, sl, m, (hexc('7a4a10') * lam[..., None] + GOLD * (np.exp(-(((X + 2.4) / 2.0) ** 2 + ((Y + 2.8) / 1.7) ** 2)) * 1.6)[..., None]))
    L.light[sl] += heat(m * (.25 + .7 * light) + np.exp(-(b / 2.0) ** 2) * (.30 + .8 * light) * e * (1 - gone) ** 2, LEAF)


_r = random.Random(7)
MO = [(_r.uniform(-34, 34), _r.random(), _r.uniform(46, 92), _r.uniform(.4, 1.0), _r.uniform(0, 6)) for _ in range(14)]


def ward(kind):
    def fn(ts, px=1.5):
        lv = T.Leaves(26, 5, (50, 170), (6, 11), (.30, .44), a=(-math.pi, .3), spread=(30, 34), born=(0, .06), grav=120, cols=FALLEN)
        sp = Spray(40, 6, (60, 230), (.16, .38), size=(.25, .8), grav=60, flat=1, spread=(24, 34))
        for t in ts:
            L = HD(150, 160, 58, 118, px)
            if kind == 'on':
                g, e, li, gone, ph = smooth(clamp(t / .26)), clamp((t - .10) / .30), 1.4 * math.exp(-((t - .28) / .09) ** 2), 0.0, (t - ON) / T0
            elif kind == 'off':
                g, e, li, gone, ph = 1.0, 1 - .3 * clamp(t / .2), 1.0 * math.exp(-t / .06), smooth(clamp(t / .34)), t / T0
            else:
                g, e, li, gone, ph = 1.0, 1.0, 0.0, 0.0, t / T0
            f = (1 - gone) * e
            L.add(heat(np.exp(-(((L.X - CX) / 34) ** 2 + ((L.Y - 2) / 9) ** 2)) * .32 * f, LEAF))
            star(L, ph, e, li + .12 * (1 + math.sin(TAU * ph)), gone)
            if gone < 1:
                ring(L, ph, g, li, gone)
            it = []
            for x, b, h, w, s in MO:
                q = (b + ph) % 1
                it.append((CX + x + 4 * math.sin(q * 7 + s), 2 - h * q, CX + x + 4 * math.sin(q * 7.4 + s), 2 - h * q - 2.6, w, math.sin(math.pi * q) * f))
            sparks(L, it, LEAF, 1.5)
            if kind == 'on':
                flare(L, CX, CY, 78, 1.0 * li, LEAF, (0, math.pi / 2))
                z = clamp((t - .24) / .2)
                if 0 < z < 1:
                    q = np.hypot((L.X - CX) / SQ, L.Y - CY)
                    L.add(heat(np.exp(-((q - R - 14 * out3(z)) / (4 * (1 - z) + .8)) ** 2) * .55 * (1 - z), LEAF))
            if kind == 'off':
                lv.draw(L, t, CX, CY, .25, LEAF)
                sparks(L, sp.at(t, CX, CY), LEAF, 1.5)
            yield L
    return fn


def struck(ts, px=1.5):
    """a blow on the ward: the leaf star flashes where it lands"""
    sp = Spray(34, 9, (90, 300), (.12, .30), a=(-1.5, 1.5), size=(.25, .9), grav=90, flat=1)
    lv = T.Leaves(7, 12, (60, 170), (6, 9), (.24, .34), a=(-1.6, 1.2), spread=(5, 14), cols=FALLEN, grav=130)
    for t in ts:
        L = HD(120, 130, 40, 100, px)
        e = math.exp(-t / .08)
        q = np.hypot((L.X - CX - 6) / SQ, L.Y - CY)
        z = clamp(t / .28)
        L.add(heat(np.exp(-((q - 10 - 34 * out3(z)) / (6 * (1 - z) + 1)) ** 2) * 1.3 * (1 - z) ** 1.2, LEAF))
        rays(L, CX + 8, CY, 40, 1.2 * e, t, LEAF, 4, inner=.05)
        flare(L, CX + 8, CY, 64, 1.5 * e, LEAF, (0, math.pi / 2))
        lv.draw(L, t, CX + 8, CY, .3, LEAF)
        sparks(L, sp.at(t, CX + 8, CY), LEAF, 1.8)
        yield L


JOBS = {
    'briar-ward-on': T.job(ward('on'), ON, 30, split=False),
    'briar-ward': T.job(ward('hold'), T0, 20, split=False),
    'briar-ward-off': T.job(ward('off'), OFF, 30, split=False),
    'briar-ward-hit': T.job(struck, .34, 30, split=False),
}
