"""Yue Zheng S1 Iron Wall Taunt — a war drum as tall as a man stands up behind him between two banners. Two mallets of fire fall
on it as he throws the shield forward: everybody in reach hears it. The banners stay as long as he stands guard."""
import math
import random

import cv2
import numpy as np

import kit
from blend import burnt
from blend import lay as render
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, out3, prog, rays, sample, shock, smoke, smooth, sparks,
                 sstep)
from yuezheng import COAL, CRIM, FIRE, FLAME, RED

F = 1 / 30
BEAT, BEAT2 = .272, .46                                                      # the taunt goes out; an echo of it
LOOP = 1.6
DX, DY, R = -4, -70, 45                                                      # middle and radius of the skin
BOX, GUARD = (470, 260, 235, 200), (300, 190, 150, 164)
POLE = DX - 5                                                                # the banners stand 80 to both sides of here
GONE = 1.10                                                                  # the drum has burnt away


class HD(kit.HD):
    burn = (.14, .10, .06)


_FACE = None


def face():
    """what is painted on the skin: a tiger, looking at you. 256 x 256: (ink, red)"""
    global _FACE
    if _FACE is None:
        S = 512
        ink, red = np.zeros((S, S), np.uint8), np.zeros((S, S), np.uint8)
        P = lambda pts, s: np.round((np.array([[256 + s * x * 2.0, 256 + y * 2.0] for x, y in pts])) * 16).astype(np.int32)
        fill = lambda m, pts, v=255: [cv2.fillPoly(m, [P(pts, s)], v, cv2.LINE_AA, 4) for s in (1, -1)]
        for pts in ([(4, -88), (15, -84), (10, -62), (3, -58)], [(20, -84), (44, -74), (30, -56), (12, -52), (22, -66)], [(52, -70), (74, -50), (52, -42), (30, -44), (50, -54)],
                    [(82, -40), (94, -14), (72, -20), (56, -30), (76, -30)], [(98, -2), (98, 26), (80, 10), (66, 4), (86, 4)], [(94, 38), (84, 60), (70, 40), (58, 30), (76, 34)],
                    [(76, 70), (58, 86), (52, 66), (46, 54), (60, 60)]):       # stripes run in from the rim
            fill(ink, pts)
        fill(ink, [(8, -34), (22, -42), (48, -40), (66, -28), (50, -30), (28, -28), (14, -18)])                                                # brow
        fill(red, [(16, -14), (30, -24), (52, -20), (58, -10), (44, -2), (26, -2)])                                                            # eye
        fill(ink, [(33, -18), (40, -18), (41, -5), (34, -5)])
        fill(red, [(0, 6), (16, 4), (20, 14), (8, 24), (0, 27)])                                                                               # nose
        fill(ink, [(0, 28), (5, 30), (22, 36), (42, 28), (52, 34), (44, 58), (24, 74), (0, 78)])                                               # mouth
        fill(red, [(0, 52), (14, 50), (22, 58), (12, 70), (0, 72)])
        for pts in ([(20, 37), (30, 34), (27, 56)], [(7, 32), (13, 34), (11, 42)], [(24, 73), (33, 66), (27, 56)]):
            fill(ink, pts, 0)
            fill(red, pts, 0)
        _FACE = np.dstack([cv2.resize(m, (256, 256), interpolation=cv2.INTER_AREA) for m in (ink, red)]).astype(np.float32) / 255
    return _FACE


def swing(t, b):
    """0 = drawn back, 1 = on the skin"""
    return clamp((t - b + .11) / .11) ** 3 * (t <= b) + (1 - smooth(prog(t, b, b + .16))) * (t > b)


def ringing(t):
    """how hard the skin is ringing"""
    return max(math.exp(-(t - BEAT) * 7) if t > BEAT else 0, .6 * math.exp(-(t - BEAT2) * 8) if t > BEAT2 else 0)


def mallets(t):
    """for b_drum.py: (x, y, depth of the head, direction of the haft, seen, glow)"""
    out = []
    for b, s in ((BEAT, -1), (BEAT, 1), (BEAT2, 1)):
        k = swing(t, b)
        x, y = DX + s * (78 - 58 * k), DY - 46 + 40 * k
        out.append((x, y, 34 - 14 * k, (s * (1.0 - .5 * k), .55 + .5 * k, .55), clamp((t - b + .15) / .05) > .02 and t < b + .20, .5 + 3 * (t > b) * math.exp(-max(t - b, 0) * 20)))
    return out


def hem(V):
    """how far the free edge of a banner stands from the pole, 0..1, at height v: four tongues"""
    return .72 + .28 * (1 - np.abs(np.mod(V * 4, 1) - .5) * 2) ** .85 - .10 * np.abs(V - .5)


def flying(U, V, t, side):
    """the cloth of a banner: u 0 at the pole .. 1 at the free edge, v 0 top .. 1 bottom -> (away from the pole, toward us, height). Loops in LOOP"""
    ph = TAU * t / LOOP + side
    q = U * hem(V)
    s = q * 58
    wave = q ** .8 * (9.5 * np.sin(q * 5.6 - ph * 2 + V * 1.1) + 3.6 * np.sin(q * 10 - ph * 3 + 1 - V * 2.0))
    run = s * (.95 - .03 * np.sin(q * 5.6 - ph * 2))
    drop = q ** 1.6 * 11 + q * (4.5 * np.sin(q * 5.0 - ph * 2 + .6) + 2.0 * np.sin(q * 9 - ph * 3 + 1.4))
    return run + 2.2, wave + 1.0, 118 - V * 82 * (1 - .05 * q) - drop


def call(ts, px=1.5):
    """origin = his feet, t = 0 when he begins to move"""
    w, h, ox, oy = BOX
    db = Debris(30, 5, (50, 190), (1.4, 4.2), spread=120, grav=460, born=(BEAT, BEAT + .03))
    sp = Spray(120, 6, (120, 460), (.16, .46), born=(BEAT, BEAT + .03), grav=240)
    r = random.Random(5)
    mot = [(r.uniform(-110, 110), r.uniform(-120, 0), r.uniform(30, 90), r.uniform(.1, .9), r.uniform(.25, .5), r.uniform(.7, 1.6)) for _ in range(90)]

    def feed(f, t):
        if t < .16:                                                           # it comes up out of fire
            m = np.exp(-(((f.X - DX) / 62) ** 2 + ((f.Y + 6) / 9) ** 2)) * sstep(.4, .8, sample('fine', f.X / 90 + t * 2, f.Y / 60, 7))
            f.splat(m, .03, 1.2, None, -150)
        if .74 < t < 1.0:
            m = np.exp(-((np.hypot(f.X - DX, (f.Y - DY)) - 40 * (1 - prog(t, .74, 1.0) * .5)) / 9) ** 2) * sstep(.45, .8, sample('fine', f.X / 60, f.Y / 60 + t, 7))
            f.splat(m * .6, .03, 1.1, None, -60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=560, cool=4.6, fade=2.6, churn=900, swirl=12), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        b1, b2 = (math.exp(-((t - b) / .05) ** 2) if t > b - .02 else 0 for b in (BEAT, BEAT2))
        ring = ringing(t)
        up = 1 - (1 - clamp(t / .17)) ** 3
        rise = 150 * (1 - up) + 2.2 * ring * math.sin(t * 90)
        gone = smooth(prog(t, .76, GONE))
        out = 1 - gone
        B.add((np.exp(-(((B.X - DX) / 100) ** 2 + ((B.Y - DY) / 74) ** 2)) * (.09 * up * out + .30 * b1))[..., None] * RED)
        rays(B, DX, DY, 190, 1.15 * b1 + .5 * b2 + .14 * up * out, t, FLAME, 4, inner=.24)
        cracks(B, 0, 2, 96, out3(clamp((t - BEAT) / .12)) if t > BEAT else 0, .9 * out, FLAME, 7, 11, dark=out)
        if t < BEAT + .034:                                                    # later the banners belong to the guard
            render(B, 'yuezheng-flags', (t - BEAT) % LOOP, gain=.8, dy=150 * (1 - up), mask=np.clip((3 - B.Y) * B.k * .4 + .5, 0, 1))
        smoke(B, fl, COAL, CRIM * .5, .7)
        burnt(B, 'yuezheng-drum', t, sample('fine', B.X / 90, B.Y / 90, 5) * .7 + .3 * np.clip(-B.Y / 140, 0, 1), gone, FLAME, gain=.58, dy=rise, mask=np.clip((5 - B.Y) * B.k * .4 + .5, 0, 1))
        fire(B, fl, FLAME, 1.0, t, 1.6, body=COAL)
        for x, y, *_, on, e in mallets(t):                                    # they burn
            if on:
                d = np.hypot(B.X - x, (B.Y - y + 5) * .8)
                n = sample('ridge', (B.X - x) / 40, (B.Y - y) / 50 + t * 2.4, 4)
                B.add(heat(np.exp(-(d / 13) ** 2) * (.15 + 1.5 * n ** 2) * (.6 + .3 * e), FLAME))
        flare(B, DX, DY, 150, 1.5 * b1 + .7 * b2, FLAME, (0, math.pi / 2))
        for b, g in ((BEAT, 1.0), (BEAT + .07, .6), (BEAT2, .55)):             # what everybody hears
            z = clamp((t - b) / .42)
            if 0 < z < 1:
                shock(B, 0, 2, 26 + 176 * out3(z), 20 * (1 - z) + 2, 1.6 * g * (1 - z) ** 1.3, t, FLAME, .34, 3)
                q = np.hypot(L.X - DX, L.Y - DY)
                rr = 30 + 118 * out3(z)
                n = sample('ridge', np.arctan2(L.Y - DY, L.X - DX) / TAU * 3, q / 200 - t, 5)
                L.add(heat((np.exp(-((q - rr) / (4.5 * (1 - z) + 1)) ** 2) * (.3 + 1.2 * n) * .9 * g * (1 - z) ** 1.4) * sstep(12, -10, L.Y), FLAME))
        kit.rocks(L, db.at(t, 0, 0, 6, fade=(.8, 1.05)), .5, FIRE * 1.4, (0, -6, 30), albedo=(.12, .08, .07))
        sparks(L, sp.at(t, DX, DY, floor=10), FLAME, 2.2)
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 6 * math.sin(z * 5 + x)) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z), FLAME))
        yield B, L


def guard(ts, px=1.5):
    """while he stands guard: the two banners, and embers walking round him. Loops"""
    r = random.Random(9)
    emb = [(r.uniform(0, TAU), r.uniform(.84, 1.08), r.randint(1, 2), r.uniform(0, 1), r.uniform(18, 60), r.uniform(.8, 1.7)) for _ in range(46)]
    for t in ts:
        B, L = HD(*GUARD, px), HD(*GUARD, px)
        u = t / LOOP
        rho, th = np.hypot(B.X, B.Y / .34), np.arctan2(B.Y / .34, B.X) / TAU
        n = sample('ridge', th * 3 - u, rho / 170 + .2, 5)
        ring = np.exp(-((rho - 64) / 2.2) ** 2) * (.25 + 1.3 * n) + np.exp(-np.clip(64 - rho, 0, 99) / 15) * (rho < 64) * n ** 2 * .55
        front = B.Y > 0
        for A, side in ((B, ~front), (L, front)):
            A.add(heat(ring * side * .9, FLAME))
        render(B, 'yuezheng-flags', t, gain=.8)
        for s in (-1, 1):
            B.add(heat(np.exp(-(((B.X - POLE - s * 80) / 12) ** 2 + (B.Y / 3) ** 2)) * .7, FLAME))
        for a, k, w, ph, hgt, s in emb:
            z = (u + ph) % 1
            b = a + TAU * u * 0 + z * 1.4
            x, y = math.cos(b) * 64 * k, math.sin(b) * 64 * k * .34
            A = L if math.sin(b) > 0 else B
            A.add(heat(np.exp(-(((A.X - x) ** 2 + (A.Y - y + hgt * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z), FLAME))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'yuezheng-s1-call': dict(fn=call, ts=S(0, 35 * F), ms=1000 / 30, split=True),
    'yuezheng-s1-guard': dict(fn=guard, ts=[LOOP * i / 32 for i in range(32)], ms=50, split=True),
}
