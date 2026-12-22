"""Draeven S1 Blood Debt — five spears of his own blood rise out of the pool at his feet and walk slowly round him, one for every blow
he is owed. When the fifth has fallen they drop, and the ground answers with a ring of spikes; the blood comes home to him."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import cover, drop, gore, window

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
WET = (INK + GORE * .45, BLOOD * .85, PALE * .8)
F = .038
N, TURN = 36, 36 * .038                                                      # one fifth of a turn: then it looks the same again
LEAD = 18 * F
RX, RY, MID = 47, 16, -33


class HD(kit.HD):
    burn = (.13, .08, .08)


def spear(L, x, y, ln, an, w, e, alpha=1.0, wob=0.0, t=0.0):
    """(x, y) = its middle, an = where the point looks (0 = up): a long drop frozen into an edge"""
    d = np.array([math.sin(an), -math.cos(an)], np.float32)
    sl = window(L, (x - ln * .6 - 4, y - ln * .6 - 4), (x + ln * .6 + 4, y + ln * .6 + 4))
    if sl is None or alpha <= .02:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u = (X * d[0] + Y * d[1]) / ln + .5
    v = -X * d[1] + Y * d[0]
    prof = w * np.where(u < .26, np.clip(u / .26, 0, 1) ** .55, np.clip((1 - u) / .74, 0, 1) ** .85) * (1 + .16 * np.sin(u * 17 + wob)) + 1e-3
    q = v / prof
    a = np.clip((prof - np.abs(v)) * L.k * .8 + .5, 0, 1) * (u > 0) * (u < 1) * alpha
    r = np.sqrt(np.clip(1 - q * q, 0, 1))
    n = sample('ridge', u * ln / 90 + wob, v / 40, 4)
    col = WET[0] + WET[1] * (np.clip(.30 + .55 * r - .5 * q, 0, 1) ** 1.2 * (.6 + .7 * n))[..., None]
    cover(L, sl, a, col)
    L.light[sl] += heat((np.exp(-((q + .40) / .15) ** 2) * (.35 + .9 * n) + np.exp(-((np.abs(q) - .96) / .10) ** 2) * .30 + np.exp(-((u - .97) / .05) ** 2) * .8) * a * e, RED)


def pool(L, r, e, ph, open_=1.0):
    """black blood on the ground; ph 0..1 runs round once per loop"""
    c, s = math.cos(ph * TAU) * .16, math.sin(ph * TAU) * .16
    X, Y = L.X / r, L.Y / (r * .34)
    q = np.hypot(X, Y)
    n = sample('fine', L.X / 150 + c, L.Y / 80 + s, 4)
    m = sstep(1.03, .90, q + .30 * (n - .5)) * open_
    rip = .5 + .5 * np.cos(q * 20 - ph * TAU * 3)
    L.cover(m, GORE * .5 + BLOOD * (.26 * rip ** 3 * np.clip(1.1 - q, 0, 1))[..., None], .9)
    L.add(heat((np.exp(-((q - .95 + .30 * (n - .5)) / .035) ** 2) * .8 + m * rip ** 9 * .45 * np.clip(1.1 - q, 0, 1)) * e * open_, RED))


def ring(B, L, t, up=lambda i: 1.0, e=1.0):
    """the five of them at time t of the loop"""
    for i in range(5):
        a = TAU * i / 5 + TAU / 5 * t / TURN - .5
        k = up(i)
        if k <= 0:
            continue
        z = math.sin(a)
        C = L if z > 0 else B
        x, y = math.cos(a) * RX, math.sin(a) * RY + MID + 3 * math.sin(TAU * (t / TURN + i * .2)) + 40 * (1 - k)
        s = 1 + .10 * z
        spear(C, x, y, 50 * s * (.3 + .7 * k), .20 * math.cos(a), 4.9 * s, e * (.8 + .25 * z), min(1, k * 1.5), i * 1.3 + 0 * t)
        C.add((np.exp(-(((C.X - x) / 11) ** 2 + ((C.Y - y) / 26) ** 2)) * .16 * k)[..., None] * BLOOD)
        # what drips from it
        b = (t / TURN + i * .37) % 1
        if k > .95:
            ln = 24 + 0 * z
            yy = y + ln + (math.sin(a) * RY - (y + ln)) * b ** 2
            drop(C, x, yy, 1.7, 7 + 6 * b, (INK + GORE * .5, BLOOD * .9, PALE), RED, math.sin(math.pi * min(1, b * 1.6 + .1)) if b < .95 else 0)


def lead(ts, px=2.0):
    """origin = his feet, from the cast to the taunt; ends where the loop begins"""
    for t in ts:
        B, L = HD(150, 150, 75, 112, px), HD(150, 150, 75, 112, px)
        pool(B, 50, 1 + 1.0 * math.exp(-((t - LEAD) / .08) ** 2), ((t - LEAD) / TURN) % 1, out3(clamp(t / .30)))
        ring(B, L, t - LEAD, lambda i: out3(clamp((t - .12 - .075 * i) / .20)), 1 + 1.1 * math.exp(-((t - LEAD + .06) / .08) ** 2))
        for i in range(5):                                                     # the pool lets each of them go
            q = clamp((t - .10 - .075 * i) / .24)
            a = TAU * i / 5 + TAU / 5 * (t - LEAD) / TURN - .5
            if 0 < q < 1:
                C = L if math.sin(a) > 0 else B
                x, y = math.cos(a) * RX, math.sin(a) * RY
                gore(C, curve([(x, y + 1), (x + 2 * math.sin(i), y - 14 * math.sin(math.pi * q)), (x, y - 30 * math.sin(math.pi * q))], 12), np.linspace(5.5, .6, 12) * (1 - q) ** .6, t, (INK + GORE, BLOOD, PALE * .6), RED, .8, i)
        yield B, L


def debt(ts, px=2.0):
    """the same, for as long as the debt stands"""
    for t in ts:
        B, L = HD(150, 150, 75, 112, px), HD(150, 150, 75, 112, px)
        pool(B, 50, 1, t / TURN)
        ring(B, L, t)
        yield B, L


_r = random.Random(11)
SPIKES = [(TAU * i / 17 + _r.uniform(-.13, .13), _r.uniform(38, 82), _r.uniform(52, 104), _r.uniform(6.0, 10.5), _r.uniform(0, .035)) for i in range(17)] + [(TAU * i / 9 + .3, _r.uniform(20, 34), _r.uniform(30, 48), _r.uniform(4, 6), _r.uniform(.01, .05)) for i in range(9)]
HOMEWARD = [(_r.uniform(0, TAU), _r.uniform(50, 100), _r.uniform(.34, .56), _r.uniform(.20, .30), _r.uniform(1.4, 2.8)) for _ in range(26)]


def reprisal(ts, px=2.0):
    """origin = his feet; the spears fall at once, the damage lands at .16 with the spikes"""
    sp = Spray(150, 5, (90, 430), (.2, .5), a=(-math.pi, .1), born=(.10, .18), grav=560, flat=.9, spread=(70, 14))
    for t in ts:
        B, L = HD(270, 250, 135, 182, px), HD(270, 250, 135, 182, px)
        hit = math.exp(-((t - .15) / .04) ** 2)
        end = 1 - smooth(prog(t, .50, .74))
        pool(B, 50 + 48 * out3(clamp((t - .10) / .16)), 1 + 1.6 * hit, t * .4, end)
        fall = clamp(t / .11)
        if fall < 1:
            for i in range(5):
                a = TAU * i / 5 + 5 * t
                C = L if math.sin(a) > 0 else B
                spear(C, math.cos(a) * (RX + 10 * fall), math.sin(a) * RY + MID * (1 - fall ** 2) - 34 * math.sin(math.pi * fall), 50, math.pi * smooth(clamp(fall * 1.6)), 4.9, 1.4, 1, i * 1.3)
        z = clamp((t - .12) / .34)
        if z > 0:
            shock(B, 0, 0, 24 + 84 * out3(z), 15 * (1 - z) + 2, 1.9 * (1 - z) ** 1.3, t, RED, .36, 3)
        B.add((np.exp(-((B.X / 84) ** 2 + (B.Y / 30) ** 2)) * (1.0 * hit + .16 * end))[..., None] * SCAR)
        rays(B, 0, -10, 132, 1.0 * hit, t, RED, 5, inner=.2, flat=.9)
        for a, r, h, w, b in sorted(SPIKES, key=lambda q: math.sin(q[0]) * q[1]):
            g = out3(clamp((t - .105 - b) / .07)) * (1 - smooth(prog(t, .42 + b * 2, .62 + b * 2)))
            if g <= .03:
                continue
            x, y = math.cos(a) * r, math.sin(a) * r * .36
            lean = math.cos(a) * .52
            hh = h * g * (1 - .28 * max(0, math.sin(a)))
            C = L if math.sin(a) > .12 else B
            spear(C, x + math.sin(lean) * hh * .46, y - math.cos(lean) * hh * .46 + 4, hh * 1.12, lean, w * (.5 + .5 * g), .9 + 1.3 * hit, 1, a * 3)
        for a, r, b, lf, s in HOMEWARD:                                        # what he takes back
            q = (t - b) / lf
            if 0 < q < 1:
                k = smooth(q)
                x, y = math.cos(a + k) * r * (1 - k), math.sin(a + k) * r * .36 * (1 - k) - 44 * k - 22 * math.sin(math.pi * k)
                (L if math.sin(a) > 0 else B).add(heat(np.exp(-(((B.X - x) ** 2 + (B.Y - y) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * q) ** .5, RED))
        flare(L, 0, -8, 150, 1.6 * hit, RED, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0, 40), RED, 2.0)
        yield B, L


S = lambda a, b, d=1 / 30: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'draeven-s1-lead': dict(fn=lead, ts=[i * F for i in range(18)], ms=38, split=True),
    'draeven-s1-debt': dict(fn=debt, ts=[i * F for i in range(N)], ms=38, split=True),
    'draeven-s1-reprisal': dict(fn=reprisal, ts=S(0, 24 / 30), ms=1000 / 30, split=True),
}
