"""Lucien S2 Martyr's Veil — a veil of blood-red silk with a gold hem comes down over the ally; one thread is drawn out of it, bead by
bead, across the field, and tied to a burning heart in a cage of thorns: from now on it is he who bleeds."""
import math
import random

import numpy as np

import kit
from kit import TAU, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sstep
from lucien1 import BLOOD, CREAM, CRIM, GOLD, GRACE, INK, PALE
from sketch import flesh, gore

F = 1 / 30
SPAN = 320
THORN = (INK, hexc('4a2a24') * .9, GOLD * .5)


class HD(kit.HD):
    burn = (.13, .10, .10)


def fall(t):
    """how far down the hem has come 0..1, with a small bounce"""
    u = clamp(t / .36)
    return out3(u) + .05 * math.sin(clamp((t - .26) / .30) * TAU) * (1 - clamp((t - .26) / .30))


def cloth(L, t, front, gone):
    """the veil: a hood over the head that falls to the ground on both sides, open in front"""
    f = fall(t)
    top = -96 - 58 * (1 - f)
    hem = 3 - 104 * (1 - f)
    y = L.Y
    v = np.clip((y - top) / (hem - top), 0, 1.2)                               # 0 on the crown, 1 at the hem
    open_ = 1 - f * .25
    wide = (21 * np.sqrt(np.clip(1 - (1 - np.clip(v / .20, 0, 1)) ** 2, 0, 1)) + 23 * np.clip(v - .16, 0, 1) ** 1.15) * (1 + .16 * (1 - f)) + 3.4 * np.sin(v * 5 - t * 7) * v
    s = L.X / np.maximum(wide, .5)
    fold = s * 6.4 + 1.1 * np.sin(v * 3.2 + s * 2 - t * 3.0) + 1.6 * (sample('cloud', s * .3, v * .25 - t * .15, 3) - .5)
    lap = np.cos(fold * 1.75)
    fine = np.cos(fold * 4.4 + v * 3)
    a = np.clip((1 - np.abs(s)) * wide * L.k * .8 + .5, 0, 1) * np.clip((hem + 2.6 * np.sin(fold * 1.75) * f - y) * L.k * .8 + .5, 0, 1) * (y > top)
    slit = (7.5 + 9 * np.clip(v - .1, 0, 1) ** .7) * open_ + 1.4 * np.sin(v * 9 - t * 5)   # it is drawn apart in front of the face and the breast
    face = np.clip((np.abs(L.X - 1) - slit) * L.k * .5 + .5, 0, 1)
    low = np.clip((v - .15) * 14, 0, 1)
    if front:
        a = a * np.maximum(face, 1 - low)
    keep = 1.0
    if gone > 0:
        n = sample('fine', L.X / 80, y / 80, 5) * .66 + .34 * np.clip(v, 0, 1)
        keep = sstep(gone * 1.25 - .14, gone * 1.25 + .05, n)
        L.add(heat(np.exp(-((n - gone * 1.25) / .05) ** 2) * a * 1.5, GRACE))
    a = a * keep
    glow = 1.0 * math.exp(-((t - .40) / .10) ** 2)
    lam = np.clip(.5 + .5 * lap - .28 * s, 0, 1)
    rim = np.clip(np.abs(s), 0, 1) ** 7
    if front:
        col = INK + BLOOD * (.42 + .5 * lam)[..., None] + CRIM * (lam ** 2.4 * .40 + rim * .35)[..., None] + CREAM * (np.clip(lap, 0, 1) ** 9 * .20 + np.clip(fine, 0, 1) ** 9 * .06)[..., None]
        L.cover(a, col, .80 + .14 * np.clip(lap, 0, 1))
        band = np.exp(-((hem + 2.6 * np.sin(fold * 1.75) * f - y - 4.2) / 1.5) ** 2) + .8 * np.exp(-((hem + 2.6 * np.sin(fold * 1.75) * f - y - 8.4) / .7) ** 2)
        knot = (np.cos(fold * 7) > .45) * np.exp(-((hem - y - 6.3) / 2.2) ** 2) * .5
        edge = np.exp(-((np.abs(L.X - 1) - slit - 1.6) / 1.1) ** 2) * low + np.exp(-((np.abs(s) - .97) * wide / .9) ** 2) * .5
        gold = np.clip(band + knot + edge, 0, 1) * a
        L.cover(gold * .85, GOLD * (.22 + .8 * lam)[..., None])
        L.add(heat(gold * (.42 + .4 * lam + 1.3 * glow) + a * np.clip(lap, 0, 1) ** 6 * (.10 + .5 * glow), GRACE))
    else:
        L.cover(a, INK * .8 + BLOOD * (.30 + .3 * lam)[..., None], .72)
        L.add((np.exp(-((L.X / 26) ** 2 + ((y + 46) / 48) ** 2)) * (.10 * f + .30 * glow) * (1 - gone))[..., None] * CRIM)


def veil(ts, px=2.0):
    """origin = the feet of the ally, t = 0 when he lifts the staff; the bond is tied at .384"""
    r = random.Random(6)
    mot = [(r.uniform(-34, 34), r.uniform(-90, 4), r.uniform(20, 64), r.uniform(.30, 1.25), r.uniform(.3, .5), r.uniform(.7, 1.5)) for _ in range(44)]
    for t in ts:
        B, L = HD(180, 220, 90, 186, px), HD(180, 220, 90, 186, px)
        a = clamp((t + .02) / .07)
        gone = smooth(prog(t, 1.02, 1.40))
        tie = math.exp(-((t - .40) / .07) ** 2)
        z = clamp((t - .30) / .36)
        if z > 0:
            shock(B, 0, 0, 20 + 38 * out3(z), 9 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        B.add((np.exp(-((B.X / 44) ** 2 + (B.Y / 15) ** 2)) * (.30 * clamp(t / .3) + .4 * tie) * (1 - gone))[..., None] * CRIM)
        rays(B, 0, -56, 104, .7 * math.exp(-(t / .07) ** 2) + .5 * tie, t, GRACE, 3, inner=.3)
        if a > 0:
            cloth(B, t, False, gone)
            cloth(L, t, True, gone)
        k = out3(clamp((t - .30) / .10)) * (1 - smooth(prog(t, .98, 1.14)))      # the clasp the thread is drawn from
        if k > 0:
            rr = np.hypot(L.X, L.Y + 62)
            L.add(heat((np.exp(-((rr - 4.6) / .9) ** 2) + np.exp(-(rr / 2.6) ** 2) * 1.6) * k * (1.1 + tie), GRACE))
            flare(L, 0, -62, 30 + 70 * tie, (.30 + 1.0 * tie) * k, GRACE, (0, math.pi / 2))
        for x, y, v, b, lf, s in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x - 3 * math.sin(q * 6 + x)) ** 2 + (L.Y - y + v * q) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * q), GRACE))
        yield B, L


def thread(ts, px=2.0):
    """x = 0 is Lucien, x = SPAN the ally: spun from the ally to him by .384, then every pulse runs toward him"""
    for t in ts:
        L = HD(SPAN + 40, 110, 10, 55, px)
        u = smooth(clamp((t - .10) / .27))                                      # how far it has come
        gone = smooth(prog(t, 1.02, 1.28))
        x = np.linspace(SPAN * (1 - u), SPAN, 120)
        k = x / SPAN
        sag = 10 * np.sin(k * math.pi) * (1 - .4 * smooth(prog(t, .37, .60)))
        amp = 6 * math.exp(-max(0, t - .34) * 7) + 1.0
        for i, ph in enumerate((0, 2.1, 4.2)):                                 # three strands twisted
            y = sag + amp * np.sin(k * 13 - t * 16 + ph) * np.sin(k * math.pi) + 1.9 * np.sin(k * 46 + ph - t * 9)
            ok, q, d = L.path(np.stack([x, y], 1), 7)
            n = .5 + .8 * sample('ridge', q * SPAN / 180 + t * 2.2, np.float32(i * .3), 3)
            keep = sstep(gone * 1.2 - .1, gone * 1.2 + .05, sample('fine', q * 2.2, np.float32(.4), 6)) if gone > 0 else 1
            L.cover(np.exp(-(d / 1.3) ** 2) * ok * keep, BLOOD * .9, .85)
            L.add(heat((np.exp(-(d / .8) ** 2) * (.5 + .7 * n) + np.exp(-(d / 4.2) ** 2) * .13) * ok * keep, GRACE))
        if u > 0:
            for i in range(13):                                               # beads: the hurt, told one by one
                b = ((i + .5) / 13 - .42 * max(0, t - .36)) % 1
                if b < 1 - u + .02 or b < .03 or b > .97:
                    continue
                e = min(1, (b - .03) * 12, (.97 - b) * 12) * (1 - gone)
                by = float(np.interp(b, k, sag))
                r = 2.5 if i % 4 else 4.0
                rr = np.hypot(L.X - b * SPAN, L.Y - by)
                L.cover(np.clip((r - rr) * L.k * .8 + .5, 0, 1) * e, CRIM * .5 if i % 4 else GOLD * .6)
                L.add(heat((np.exp(-((rr - r) / .8) ** 2) * .8 + np.exp(-(np.hypot(L.X - b * SPAN + r * .35, L.Y - by + r * .35) / (r * .4)) ** 2) * 1.6) * e, GRACE))
            hx = SPAN * (1 - u)
            c = 1 - smooth(prog(t, .36, .50))
            flare(L, hx, float(np.interp(0, k, sag)) if u >= 1 else float(sag[0]), 46, 1.3 * c * clamp((t - .10) / .05), GRACE, (0, math.pi / 2))
        yield L


HEART = [(-9, -8, -5, 8, 10.5, 8.5, 5), (8, -9, 4, 8, 11.5, 8.0, 6), (-3, 4, 1.5, 21, 9.5, 2.0, 4), (3, -14, 9, -25, 4.6, 3.6, 3), (-4, -14, -8, -22, 3.6, 2.8, 2), (9, -24, 16, -27, 3.0, 2.2, 2)]


def heart(ts, px=2.0):
    """origin = his feet, t = 0 when the bond is tied: it hangs beside his staff and beats"""
    r = random.Random(12)
    loops = [([(-26, -10), (-14, 7), (6, 4), (24, -8)], 1), ([(-24, 8), (-8, -7), (10, 2), (23, 12)], 1), ([(-20, -22), (-4, -14), (12, -20), (25, -16)], 1),
             ([(24, -4), (10, 13), (-6, 12), (-20, 20)], 0), ([(20, -26), (2, -4), (-12, -6), (-26, -2)], 0)]
    cx, cy = 0, -112
    drips = [(r.uniform(-8, 9), r.uniform(.1, .7), r.uniform(.28, .40)) for _ in range(7)]
    for t in ts:
        L = HD(170, 220, 85, 182, px)
        a = out3(clamp((t + .02) / .10))
        gone = smooth(prog(t, .66, .94))
        beat = max(math.exp(-((t - b) / .045) ** 2) + .55 * math.exp(-((t - b - .11) / .05) ** 2) for b in (.03, .34, .62))
        s = (.55 + .45 * a) * (1 + .10 * beat) * .92
        L.add((np.exp(-(((L.X - cx) / 34) ** 2 + ((L.Y - cy) / 34) ** 2)) * (.12 + .34 * beat) * a * (1 - gone))[..., None] * CRIM)
        rays(L, cx, cy, 74, (.16 + .55 * beat) * a * (1 - gone), t, GRACE, 5, inner=.34)
        z = clamp((t - .02) / .34)
        if z > 0:
            shock(L, 0, 0, 14 + 34 * out3(z), 8 * (1 - z) + 1.5, 1.1 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        L.add((np.exp(-((L.X / 40) ** 2 + (L.Y / 14) ** 2)) * .26 * a * (1 - gone))[..., None] * CRIM)
        if a * (1 - gone) > .02:
            for pts, over in loops:                                           # thorns behind it
                if not over:
                    briar(L, pts, cx, cy, s, t, beat, a * (1 - gone), 3)
            caps = [(cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s, r0 * s, r1 * s, h) for x0, y0, x1, y1, r0, r1, h in HEART]
            flesh(L, caps, (INK + BLOOD * .5, CRIM * .75, PALE * .8), GRACE, gone=gone, seed=2, glow=.8 + 1.6 * beat, alpha=min(1, a * 1.3), soft=.42)
            for pts, over in loops:
                if over:
                    briar(L, pts, cx, cy, s, t, beat, a * (1 - gone), 1)
            L.add(heat(np.exp(-(((L.X - cx) / 9) ** 2 + ((L.Y - cy - 1) / 11) ** 2)) * (.04 + .22 * beat) * (1 - gone), GRACE))
        for x, b, lf in drips:                                                # what it costs
            q = (t - b) / lf
            if 0 < q < 1:
                y = cy + 16 + (-cy - 16) * q ** 2
                L.add(heat(np.exp(-(((L.X - x * .5) / 1.2) ** 2 + ((L.Y - y) / (3 + 6 * q)) ** 2)) * .8, GRACE))
        yield L


def briar(L, pts, cx, cy, s, t, beat, a, seed):
    p = curve([(cx + x * s, cy + y * s) for x, y in pts], 40)
    n = len(p)
    gore(L, p, np.linspace(1, .5, n) * 2.0 * a, 0, THORN, GRACE, .8 + beat, seed, 0)
    for i in range(3, n - 2, 5):
        d = p[i + 1] - p[i]
        d = d / (np.hypot(*d) + 1e-6)
        q = np.array([d[1], -d[0]]) * (1 if i % 2 else -1)
        gore(L, np.stack([p[i] + q * k * 6.4 * s + d * k * k * 3 for k in np.linspace(0, 1, 6)]), np.linspace(1.6, .25, 6) * a, 0, THORN, GRACE, .9, i, 0)


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lucien-s2-veil': dict(fn=veil, ts=S(0, 43 * F), ms=1000 / 30, split=True),
    'lucien-s2-thread': dict(fn=thread, ts=S(0, 39 * F), ms=1000 / 30, span=True),
    'lucien-s2-heart': dict(fn=heart, ts=S(0, 29 * F), ms=1000 / 30),
}
