"""Draeven S1 Blood Debt — five spears of his own blood rise out of the pool at his feet and walk slowly round him, one for every blow
he is owed. When the fifth has fallen they drop, and the ground answers with a ring of spikes; the blood comes home to him. Spears and
spikes are modelled in b_gore.py."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import gore

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
WET = (INK + GORE * .45, BLOOD * .85, PALE * .8)
F = .038
N, TURN = 36, 36 * .038                                                      # one fifth of a turn: then it looks the same again
LEAD = 18 * F
RX, RY, MID = 47, 16, -33


class HD(kit.HD):
    burn = (.13, .08, .08)


def pool(L, r, e, ph, open_=1.0):
    """black blood on the ground; ph 0..1 runs round once per loop"""
    c, s = math.cos(ph * TAU) * .16, math.sin(ph * TAU) * .16
    X, Y = L.X / r, L.Y / (r * .34)
    q = np.hypot(X, Y)
    n = .74 * sample('cloud', L.X / 88 + c, L.Y / 40 + s, 4) + .26 * sample('cloud', L.X / 30 + s, L.Y / 15 - c, 6)
    m = sstep(.99, .95, q + .42 * (n - .5)) * open_
    rip = .5 + .5 * np.cos(q * 20 - ph * TAU * 3)
    L.cover(m, GORE * .5 + BLOOD * (.26 * rip ** 3 * np.clip(1.1 - q, 0, 1))[..., None], .9)
    L.add(heat((np.exp(-((q - .955 + .42 * (n - .5)) / .022) ** 2) * .75 + m * np.clip(np.cos(q * 20 - ph * TAU * 3 + 1.1), 0, 1) ** 14 * np.exp(-((X + .30) ** 2 + (Y + .42) ** 2) / .22) * 1.1 + m * rip ** 9 * .45 * np.clip(1.1 - q, 0, 1)) * e * open_, RED))


BOX, BURST = (150, 150, 75, 112), (270, 250, 135, 182)


def ring(t, up=lambda i: 1.0):
    """the five of them at time t of the loop: (x, away from us, up, length, lean, turn, in front of him, how much of it is there)"""
    for i in range(5):
        a = TAU * i / 5 + TAU / 5 * t / TURN - .5
        k = up(i)
        z = math.sin(a)
        yield math.cos(a) * RX, -z * RX * .9, -MID - 3 * math.sin(TAU * (t / TURN + i * .2)) - 40 * (1 - k), 60 * (.3 + .7 * k), .20 * math.cos(a), i * 1.3 + TAU * t / TURN, z > 0, k


def raise_(i, t):
    return out3(clamp((t - .12 - .075 * i) / .20))


def drips(t):
    """what falls from them: (x, away, height, length, in front)"""
    for i in range(5):
        a = TAU * i / 5 + TAU / 5 * t / TURN - .5
        b = (t / TURN + i * .37) % 1
        top = -MID - 3 * math.sin(TAU * (t / TURN + i * .2)) - 30
        yield math.cos(a) * RX, -math.sin(a) * RX * .9, top * (1 - b ** 2), 1 + 1.6 * b, math.sin(a) > 0, min(1, b * 9) * (b < .97)


def halo(B, L, t, e):
    """light round them, and the renders"""
    for i, (x, y, z, ln, _, _, near, k) in enumerate(ring(t - LEAD, lambda i: raise_(i, t)) if t < LEAD else ring(t - LEAD)):
        C = L if near else B
        C.add((np.exp(-(((C.X - x) / 11) ** 2 + ((C.Y + y * .34 + z * .94) / 26) ** 2)) * .16 * k * e)[..., None] * BLOOD)


def lead(ts, px=2.0):
    """origin = his feet, from the cast to the taunt; ends where the loop begins"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        pool(B, 50, 1 + 1.0 * math.exp(-((t - LEAD) / .08) ** 2), ((t - LEAD) / TURN) % 1, out3(clamp(t / .30)))
        e = 1 + 1.1 * math.exp(-((t - LEAD + .06) / .08) ** 2)
        halo(B, L, t, e)
        blend.lay(B, 'draeven-lead-far', t, 1, .82 * e, deep=.14)
        blend.lay(L, 'draeven-lead-near', t, 1, .82 * e, deep=.14)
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
        B, L = HD(*BOX, px), HD(*BOX, px)
        pool(B, 50, 1, t / TURN)
        halo(B, L, t + LEAD, 1)
        blend.lay(B, 'draeven-debt-far', t, 1, .82, deep=.14)
        blend.lay(L, 'draeven-debt-near', t, 1, .82, deep=.14)
        yield B, L


_r = random.Random(11)
SPIKES = [(TAU * i / 17 + _r.uniform(-.13, .13), _r.uniform(38, 82), _r.uniform(52, 104), _r.uniform(6.0, 10.5), _r.uniform(0, .035)) for i in range(17)] + [(TAU * i / 9 + .3, _r.uniform(20, 34), _r.uniform(30, 48), _r.uniform(4, 6), _r.uniform(.01, .05)) for i in range(9)]


def falling(t):
    """the spears on their way down: (x, away, up, tipped over, turn, in front)"""
    f = clamp(t / .11)
    if f < 1:
        for i in range(5):
            a = TAU * i / 5 + 5 * t
            yield math.cos(a) * (RX + 10 * f), -math.sin(a) * RX * .9, -MID * (1 - f ** 2) + 36 * math.sin(math.pi * f), math.pi * smooth(clamp(f * 1.6)), i * 1.3, math.sin(a) > 0


def growth(b, t):
    return out3(clamp((t - .105 - b) / .07)) * (1 - smooth(prog(t, .42 + b * 2, .62 + b * 2)))


HOMEWARD = [(_r.uniform(0, TAU), _r.uniform(50, 100), _r.uniform(.34, .56), _r.uniform(.20, .30), _r.uniform(1.4, 2.8)) for _ in range(26)]


def reprisal(ts, px=2.0):
    """origin = his feet; the spears fall at once, the damage lands at .16 with the spikes"""
    sp = Spray(150, 5, (90, 430), (.2, .5), a=(-math.pi, .1), born=(.10, .18), grav=560, flat=.9, spread=(70, 14))
    for t in ts:
        B, L = HD(*BURST, px), HD(*BURST, px)
        hit = math.exp(-((t - .15) / .04) ** 2)
        end = 1 - smooth(prog(t, .50, .74))
        pool(B, 50 + 48 * out3(clamp((t - .10) / .16)), 1 + 1.6 * hit, t * .4, end)
        z = clamp((t - .12) / .34)
        if z > 0:
            shock(B, 0, 0, 24 + 84 * out3(z), 15 * (1 - z) + 2, 1.9 * (1 - z) ** 1.3, t, RED, .36, 3)
        B.add((np.exp(-((B.X / 84) ** 2 + (B.Y / 30) ** 2)) * (1.0 * hit + .16 * end))[..., None] * SCAR)
        rays(B, 0, -10, 132, 1.0 * hit, t, RED, 5, inner=.2, flat=.9)
        for C, side in ((B, 'far'), (L, 'near')):
            blend.lay(C, f'draeven-spikes-{side}', t, 1, .82 + .5 * hit, deep=.14)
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
