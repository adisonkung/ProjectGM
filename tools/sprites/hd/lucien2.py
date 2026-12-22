"""Lucien S2 Martyr's Veil — a veil of blood-red silk with a gold hem comes down over the ally; one thread is drawn out of it, bead by
bead, across the field, and tied to a burning heart in a cage of thorns: from now on it is he who bleeds. Cloth, beads and heart are
modelled in b_silk.py."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, clamp, flare, heat, out3, prog, rays, sample, shock, smooth, sstep
from lucien1 import BLOOD, CRIM, GRACE

F = 1 / 30
SPAN = 320
VEIL, HEARTBOX = (180, 220, 90, 186), (170, 220, 85, 182)
HALF = .56                                                                   # how much of the cloth lies behind the ally
CLASP = (62, 21)                                                             # height and depth of the clasp it is held by


class HD(kit.HD):
    burn = (.13, .10, .10)


def fall(t):
    """how far down the hem has come 0..1, with a small bounce"""
    u = clamp(t / .36)
    return out3(u) + .05 * math.sin(clamp((t - .26) / .30) * TAU) * (1 - clamp((t - .26) / .30))


def drape(U, V, t):
    """the cloth as a surface: U round him from one free edge to the other, V from the crown to the hem -> (across, toward us, up). shared with the Blender scene"""
    f = fall(t)
    top, hem = 101 + 58 * (1 - f), 1 + 108 * (1 - f)
    q = np.clip((V - .07) / .11, 0, 1)
    slit = (.10 + .54 * q * q * (3 - 2 * q)) * (1 - .84 * np.exp(-((V - .385) / .075) ** 2)) * (1 - .30 * np.clip((V - .4) / .3, 0, 1)) + .30 * (1 - f)   # open for the face, held at the breast
    th = slit + (TAU - 2 * slit) * U
    dome = np.sqrt(np.clip(1 - (1 - np.clip(V / .20, 0, 1)) ** 2, 0, 1))
    r = (21.5 * dome + 24 * np.clip(V - .17, 0, 1) ** 1.12) * (1 + .20 * (1 - f))
    a = np.clip(V - .12, 0, 1) ** .9
    ph = th * 10 + 1.5 * np.sin(V * 3.4 - t * 3.2) + .8 * np.sin(th * 3 + 1)
    pleat = np.cos(ph) + .34 * np.cos(ph * 2 + .6) + .30 * np.sin(th * 23 + V * 4 - t * 2)
    r = r + a * (5.6 + 2.4 * (1 - f)) * pleat * (.72 + .28 * np.sin(th * 4 + 2)) - 2.6 * np.exp(-((V - .385) / .05) ** 2)
    x = np.sin(th) * r + 3.0 * np.sin(V * 5 - t * 7) * V * (.4 + .6 * math.exp(-max(0, t - .3) * 3))
    d = np.cos(th) * r * .80 + 2.0 * np.exp(-((V - .13) / .08) ** 2) * np.cos(th)
    z = top - (top - hem) * V ** .97 + a ** 4 * 2.6 * np.cos(ph + .5) * f
    return x, d, np.maximum(z, .4)


def clasped(t):
    return out3(clamp((t - .30) / .10)) * (1 - smooth(prog(t, 1.10, 1.30)))


def veil(ts, px=2.0):
    """origin = the feet of the ally, t = 0 when he lifts the staff; the bond is tied at .384"""
    r = random.Random(6)
    mot = [(r.uniform(-34, 34), r.uniform(-90, 4), r.uniform(20, 64), r.uniform(.30, 1.25), r.uniform(.3, .5), r.uniform(.7, 1.5)) for _ in range(44)]
    for t in ts:
        B, L = HD(*VEIL, px), HD(*VEIL, px)
        a = clamp((t + .02) / .07)
        gone = smooth(prog(t, 1.02, 1.40))
        tie = math.exp(-((t - .40) / .07) ** 2)
        z = clamp((t - .30) / .36)
        if z > 0:
            shock(B, 0, 0, 20 + 38 * out3(z), 9 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        B.add((np.exp(-((B.X / 44) ** 2 + (B.Y / 15) ** 2)) * (.30 * clamp(t / .3) + .4 * tie) * (1 - gone))[..., None] * CRIM)
        rays(B, 0, -56, 104, .7 * math.exp(-(t / .07) ** 2) + .5 * tie, t, GRACE, 3, inner=.3)
        if a > 0:
            keep = edge = None
            if gone > 0:                                                      # it burns away from the hem up
                n = sample('fine', L.X / 80, L.Y / 80, 5) * .66 + .34 * np.clip((L.Y + 96) / 100, 0, 1)
                keep, edge = sstep(gone * 1.25 - .14, gone * 1.25 + .05, n), np.exp(-((n - gone * 1.25) / .05) ** 2)
            for C, side in ((B, 'far'), (L, 'near')):
                blend.lay(C, f'lucien-veil-{side}', max(t, 0), a, .92, mask=keep, deep=.06)
                if gone > 0:
                    C.add(heat(edge * 1.3 * (1 - gone) * np.clip(C.a, 0, 1), GRACE))
        k = clasped(t)                                                        # the clasp the thread is drawn from
        if k > 0:
            flare(L, 0, -51, 30 + 70 * tie, (.16 + 1.0 * tie) * k, GRACE, (0, math.pi / 2))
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
                L.add(heat(np.exp(-(((L.X - b * SPAN) ** 2 + (L.Y - by) ** 2) / (30 if i % 4 else 64))) * .30 * e, GRACE))
                blend.put(L, 'lucien-bead', 0 if i % 4 else 1, b * SPAN, by, .86 if i % 4 else 1.0, .4 * i, e, 1.1)
            hx = SPAN * (1 - u)
            c = 1 - smooth(prog(t, .36, .50))
            flare(L, hx, float(np.interp(0, k, sag)) if u >= 1 else float(sag[0]), 46, 1.3 * c * clamp((t - .10) / .05), GRACE, (0, math.pi / 2))
        yield L


HX, HY = 0, -112


def loops():
    """thorns wound round the heart: (x, down, toward us) on an egg"""
    out = []
    for tilt, yaw, off, sd in ((.55, .2, .10, 0), (-.50, -.5, -.22, 2), (1.15, .9, .05, 4), (-1.2, .3, .28, 5), (.10, -.2, .52, 7)):
        u = np.linspace(0, TAU * 1.06, 60) + sd
        R = math.sqrt(1 - off * off) * (1 + .07 * np.sin(u * 3 + sd) + .04 * np.linspace(0, 1, 60))
        x, y, d = np.cos(u) * R, np.full(60, off) + .06 * np.sin(u * 2 + sd), np.sin(u) * R
        y, d = y * math.cos(tilt) - d * math.sin(tilt), y * math.sin(tilt) + d * math.cos(tilt)
        x, y = x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)
        out.append(np.stack([x * 26, y * 32 - 4, d * 19 + 2], 1))
    return out


LOOPS = loops()


def pulse(t):
    """(size, the beat 0..1, is it there)"""
    a = out3(clamp((t + .02) / .10))
    beat = max(math.exp(-((t - b) / .045) ** 2) + .55 * math.exp(-((t - b - .11) / .05) ** 2) for b in (.03, .34, .62))
    return (.55 + .45 * a) * .92, beat, a > .02 and t < .95


def heart(ts, px=2.0):
    """origin = his feet, t = 0 when the bond is tied: it hangs beside his staff and beats"""
    r = random.Random(12)
    cx, cy = HX, HY
    drips = [(r.uniform(-8, 9), r.uniform(.1, .7), r.uniform(.28, .40)) for _ in range(7)]
    for t in ts:
        L = HD(*HEARTBOX, px)
        a = out3(clamp((t + .02) / .10))
        gone = smooth(prog(t, .66, .94))
        _, beat, _ = pulse(t)
        L.add((np.exp(-(((L.X - cx) / 34) ** 2 + ((L.Y - cy) / 34) ** 2)) * (.12 + .34 * beat) * a * (1 - gone))[..., None] * CRIM)
        rays(L, cx, cy, 74, (.16 + .55 * beat) * a * (1 - gone), t, GRACE, 5, inner=.34)
        z = clamp((t - .02) / .34)
        if z > 0:
            shock(L, 0, 0, 14 + 34 * out3(z), 8 * (1 - z) + 1.5, 1.1 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        L.add((np.exp(-((L.X / 40) ** 2 + (L.Y / 14) ** 2)) * .26 * a * (1 - gone))[..., None] * CRIM)
        if a * (1 - gone) > .02:
            keep = None
            if gone > 0:
                n = sample('fine', L.X / 60, L.Y / 60, 2)
                keep = sstep(gone * 1.2 - .1, gone * 1.2 + .06, n)
            blend.lay(L, 'lucien-heart', max(t, 0), min(1, a * 1.3), np.float32((1.0, .52, .60)) * (.95 + .25 * beat), mask=keep, deep=.14)
            if gone > 0:
                L.add(heat(np.exp(-((keep - .45) / .25) ** 2) * 1.0 * (1 - gone) * (L.a > .05), GRACE))
            L.add(heat(np.exp(-(((L.X - cx) / 9) ** 2 + ((L.Y - cy - 1) / 11) ** 2)) * (.04 + .22 * beat) * (1 - gone), GRACE))
        for x, b, lf in drips:                                                # what it costs
            q = (t - b) / lf
            if 0 < q < 1:
                y = cy + 16 + (-cy - 16) * q ** 2
                L.add(heat(np.exp(-(((L.X - x * .5) / 1.2) ** 2 + ((L.Y - y) / (3 + 6 * q)) ** 2)) * .8, GRACE))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lucien-s2-veil': dict(fn=veil, ts=S(0, 43 * F), ms=1000 / 30, split=True),
    'lucien-s2-thread': dict(fn=thread, ts=S(0, 39 * F), ms=1000 / 30, span=True),
    'lucien-s2-heart': dict(fn=heart, ts=S(0, 29 * F), ms=1000 / 30),
}
