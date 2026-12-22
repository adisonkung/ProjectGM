"""Mordrienne S1 Ashen Mark — a skull of green fire gathers on the wand, flies screaming and burns its hex into the target. (draft)"""
import math
import random

import numpy as np

import kit
from extra import hoop
from kit import (TAU, Fluid, Sim, Spray, clamp, fire, flare, heat, hexc, out3, prog, rays, relit, sample, shock, silk, smoke, smooth, sparks, sstep)
from sculpt import head

INK, SOOT, DEEP, ACID, GLOW, PALE = hexc('050a07'), hexc('141a15'), hexc('0a5a34'), hexc('27e07a'), hexc('b6ffc4'), hexc('fbfff0')
HEX = [(0, DEEP * 0), (.12, DEEP * .6), (.4, ACID * .5), (.8, ACID * 1.2), (1.4, ACID * 1.4 + GLOW * 1.6), (2.6, PALE * 5), (4, PALE * 9)]
RAG = (INK, SOOT * 1.1, ACID * .20, [(0, DEEP * 0), (.5, ACID * .5), (1, GLOW * 1.0)])
F = 1 / 30
SC = .20


class HD(kit.HD):
    burn = (.14, .14, .10)


_K = {}


def skull(jaw):
    j = int(round(clamp(jaw) * 3))
    if j not in _K:
        N, A, E = head('skull', j / 3)
        m = E[..., 0]
        _K[j] = N, A, np.dstack([m == 4, m == 3, E[..., 1]]).astype(np.float32)
    return _K[j]


def bone(t, glow, below=(0, 30)):
    """charred bone, lit by the fire inside it"""
    def f(n, X, Y, x):
        tooth, hole, ao = x[..., 0:1], np.clip(x[..., 1:2], 0, 1), np.clip(x[..., 2:3], 0, 1)
        up = np.clip(n[..., 2:3] * .5 + .5, 0, 1)
        gr = sample('fine', X / 70, Y / 70, 5)[..., None]
        crack = np.clip(sample('ridge', X / 95, Y / 95, 8) - .55, 0, 1)[..., None]
        col = (hexc('d9e2c2') * .80 + tooth * PALE * .45) * (.18 + .95 * up ** 1.4) * (.25 + .75 * ao) * (.65 + .6 * gr)
        col = col * (1 - hole) * (1 - np.clip(crack * 3, 0, .8))
        rim = np.clip(1 + n[..., 1:2], 0, 1) ** 2
        under = np.clip(-n[..., 2:3] * .8 - n[..., 0:1] * .5, 0, 1)
        e = (rim[..., 0] * .16 + under[..., 0] * .20 + hole[..., 0] * (.10 + 1.1 * sample('ridge', X / 40, Y / 40 + t * 2, 3) ** 1.6) + crack[..., 0] ** 1.3 * 3.0) * glow
        return col.astype(np.float32), heat(e, HEX)
    return f


def sigil(L, x, y, r, u, e, t, spin=0.0, sq=1.0, dark=.6, rag=1.0):
    """her hex: a six-pointed star inside two rings, drawn as it opens (u 0..1)"""
    dx, dy = (L.X - x) / sq, L.Y - y
    rho, th = np.hypot(dx, dy) / r, np.arctan2(dy, dx)
    px = 1 / (r * .9)
    n = (.12 * rag + 1 - rag) + 1.5 * rag * sample('ridge', dx / 90 + t * .5, dy / 90 - t * .9, 6) ** 1.4
    line = lambda d, w: np.exp(-(d / (w * px)) ** 2)
    run = lambda off: (np.mod(th / TAU + off + spin, 1) < u) * 1.0
    m = line(rho - 1.0, 1.15) * run(0) + line(rho - .86, .65) * run(.5)
    tick = np.abs(np.mod((th + spin * TAU) / TAU * 36, 1) - .5) < .16
    m += tick * (np.abs(rho - .93) < .045) * run(.25) * .7
    star = np.zeros_like(rho)
    for k in range(6):                                                       # two triangles
        a = k * TAU / 6 + spin * TAU * .5
        d = (dx * math.cos(a) + dy * math.sin(a)) / r - .43
        s = np.abs(-dx * math.sin(a) + dy * math.cos(a)) / r
        star = np.maximum(star, line(d, .9) * (s < .75 * u))
    m += star * (rho < .87)
    m += line(rho - .24, 1.0) * u
    if dark:
        L.cover(np.clip(L.blur(np.clip(m, 0, 1), 1.6) * 1.5, 0, 1) * min(1, e), INK, dark)
    L.add(heat((m * 1.35 + L.blur(np.clip(m, 0, 1), 2.6) * .5) * n * e, HEX))


def flames(L, x, y, r, n, h, t, e, seed=1, w=3.4):
    """tongues of fire standing on a circle"""
    rng = random.Random(seed)
    m = np.zeros_like(L.X)
    for i in range(n):
        th, ph, hh = TAU * (i + rng.uniform(-.3, .3)) / n, rng.random(), rng.uniform(.6, 1.25) * h
        q = (ph + t * 2.2) % 1
        k = hh * (.35 + .8 * math.sin(math.pi * q))
        X, Y = x + math.cos(th) * r, y + math.sin(th) * r
        up = (Y - L.Y) / k
        dx = L.X - X - (3.5 * np.sin(up * 3 + t * 16 + i) * np.clip(up, 0, 1))
        m = np.maximum(m, np.exp(-(dx / (w * np.clip(1 - up, .02, 1) ** .8 + .2)) ** 2) * (up > -.10) * np.clip(1 - up, 0, 1) ** .6 * (.6 + .4 * math.sin(math.pi * q)))
    L.cover(np.clip(L.blur(m, 1.0) * 1.4, 0, 1) * min(1, e), INK + DEEP * .25, .75)
    L.add(heat(m ** 1.3 * 1.55 * e * (.55 + .8 * sample('ridge', L.X / 60, L.Y / 60 + t * 2.4, seed)), HEX))


def gather(ts, px=2.0):
    """origin = the wand's point when it is levelled; released at .25"""
    w, h, ox, oy = 230, 220, 118, 116
    rng = random.Random(3)
    ash = [(rng.uniform(0, TAU), rng.uniform(50, 100), rng.uniform(0, .5), rng.uniform(.35, .5), rng.uniform(1, 2.4)) for _ in range(34)]

    def feed(f, t):
        if t < .24:
            f.splat(np.exp(-((f.X / 20) ** 2 + ((f.Y - 8) / 18) ** 2)) * .5, .30, .9 * min(1, t * 6), None, -50)
    sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=210, cool=4, fade=2.2, churn=1300, swirl=12), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        u, after = clamp(t / .25), max(0, t - .25)
        e = 1 - smooth(prog(after, 0, .22))
        fl = sm.to(t)
        sigil(L, 4, 0, 50 + 26 * out3(clamp(after / .2)), smooth(clamp(u * 1.3)), 1.1 * u * e + .8 * math.exp(-after * 14) * (after > 0), t, .3 * t, .42)
        smoke(L, fl, INK, DEEP * .7, .62 * e, 1 + u)
        for a, r, b, lf, sw in ash:                                          # burnt paper drawn into it
            v = (u - b) / lf
            if 0 < v < 1 and after == 0:
                q = np.linspace(0, 1, 14) * .20
                rr = r * (1 - np.clip(v - q, 0, 1)) ** 1.4
                p = np.stack([np.cos(a + sw * (v - q)) * rr, np.sin(a + sw * (v - q)) * rr * .9], 1)
                L.add(heat(L.streaks([(*p[i], *p[i + 1], 1.5 * (1 - i / 14), math.sin(math.pi * v) * (1 - i / 14)) for i in range(13)]) * 2, HEX))
        fire(L, fl, HEX, 1.0 * e, t, 1.7, INK)
        if after == 0:
            N, A, E = skull(.75 * smooth(prog(u, .5, 1)))
            relit(L, N, A, 2, 0, SC * (.40 + .60 * out3(u)), -.12 * (1 - u), bone(t, .5 + .5 * u), smooth(prog(u, .10, .55)), extra=E)
        c = 1 - clamp(after / .16)
        if after > 0 and c > 0:
            rays(L, 0, 0, 66, 1.2 * c ** 2, t, HEX, 4)
            hoop(L, 20 * (1 - c), 0, 20 + 46 * out3(1 - c), 9 * c + 1.5, 1.7 * c ** 1.4, t, HEX, 3, .34, dark=INK)
        flare(L, 4, 0, 60 + 40 * u, .4 + 1.3 * u ** 3 * e, HEX, (0, math.pi / 2))
        yield L


def fly(idx, n=8, px=2.0):
    """origin = the middle of the skull"""
    for i in idx:
        L = HD(300, 150, 218, 78, px)
        t, last = i * .05, i == n - 1
        e = .35 if last else 1.0
        tail = 90 + 95 * min(1, i / 4)
        s = 6 - L.X
        u = np.clip(s / tail, 0, 1.2)
        wob = 10 * np.sin(s / 24 - i * 1.5) * u
        v = (L.Y - 2 - wob) / (33 * np.clip(1 - u, 0, 1) ** .55 * np.clip((s + 18) / 30, .02, 1) ** .5 + 1)
        n1 = sample('ridge', s / 170 - t * 3.4, (L.Y - wob) / 60 + .2, 5)
        n2 = sample('cloud', s / 120 - t * 3, L.Y / 60 + .6, 9)
        b = sstep(-16, 10, s) * np.exp(-np.abs(v) ** 2.2) * sstep(u * .95 - .25, u * .95 + .15, n2 * .75 + n1 * .4) * (u < 1.05)
        L.cover(b, INK + DEEP * .35, .85 * e)
        L.add(heat(b * (n1 ** 1.5 * 2.3 + .20) * (1.25 - u) * e, HEX))
        for j in range(3):
            k = np.linspace(0, 1, 40)
            p = np.stack([-12 - k * tail * (.9 + .12 * j), (j - 1) * 11 + np.sin(k * 6.5 - i * 1.4 + j * 2) * (4 + 16 * k)], 1)
            silk(L, p, 4.6 * np.sin(np.pi * np.clip(k * .88 + .10, 0, 1)) ** .8, t, RAG, j + 2, .34 + .4 * last, 1.3, 1.1)
        if not last:
            N, A, E = skull((.7, 1, 1, .8, 1, 1, .7)[int(i) % 7])
            flames(L, -10, 2, 27, 9, 26, t * 1.4, .8, 6, 4.2)
            relit(L, N, A, 2, 0, SC * 1.34, .10 * math.sin(i * 1.9), bone(t, .9), 1, extra=E)
            hoop(L, 22 - 26 * ((i * .37) % 1), 0, 30 + 16 * ((i * .37) % 1), 6, .8 * (1 - (i * .37) % 1), t, HEX, i + 1, .30, dark=INK)
        r = random.Random(int(i) + 5)
        sparks(L, [(x, y, x - r.uniform(5, 16), y - r.uniform(-2, 5), r.uniform(.3, .9), r.uniform(.4, 1) * e) for x, y in ((r.uniform(-tail, 10), r.uniform(-24, 24)) for _ in range(20))], HEX, 2)
        yield L


def brand(ts, px=2.0):
    """origin = the target's body"""
    w, h, ox, oy = 300, 290, 145, 165
    sp = Spray(90, 8, (150, 520), (.22, .62), a=(-math.pi, .6), born=(0, .06), grav=-40, flat=.95)
    em = Spray(46, 3, (20, 90), (.4, .8), a=(-2.4, -.7), born=(.12, .45), spread=(46, 34), grav=-60, size=(.4, 1.1))

    def feed(f, t):
        if t < .10:
            f.splat(np.exp(-((f.X / 26) ** 2 + (f.Y / 24) ** 2)) * .8, .5, 1.3, 120, None)
        elif t < .45:
            r = np.hypot(f.X, f.Y)
            f.splat(np.exp(-((r - 58) / 6) ** 2) * .30, .10, .85 * (1 - t / .5))
    sm = Sim(Fluid(w, h, ox, oy, res=1.35, rise=240, cool=3.6, fade=2.0, churn=1700, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit, end = math.exp(-t * 7), 1 - smooth(prog(t, .46, .80))
        smoke(L, fl, INK, DEEP * .8, .70 * end, .9 + 1.8 * hit)
        fire(L, fl, HEX, .95 * end, t, 1.8, INK)
        k = out3(clamp(t / .16))
        r = 66 * k * (1 - .42 * smooth(prog(t, .52, .80)))                    # it shrinks into the mark that stays
        sigil(L, 0, 0, r + 1, smooth(clamp(t / .20)), (1.2 + .6 * hit) * end, t, .10 * t + .02, 1, .75)
        flames(L, 0, 0, r, 20, 27 * k * end, t, 1.0 * end, 4)
        z = prog(t, .27, .52)                                                 # the face lunges out of the hex, bites, blows away as ash
        if z < 1:
            jaw = 1 if t < .085 else 1 - smooth(prog(t, .085, .13))
            N, A, E = skull(jaw)
            g = .55 + .45 * out3(clamp(t / .09)) + .05 * math.exp(-((t - .14) / .03) ** 2) + .12 * z
            relit(L, N, A, 4 + 4 * z, -4 - 16 * z, SC * 2.05 * g, -.08 + .10 * smooth(prog(t, .08, .14)), bone(t, .75 + .7 * hit), 1 - .5 * z, extra=E,
                  mask=None if z <= 0 else lambda X, Y: sstep(z * 1.25 - .12, z * 1.25 + .06, sample('fine', X / 120, Y / 120, 4) * .7 + .3 * np.clip((X + 60) / 120, 0, 1)))
        c = 1 - prog(t, 0, .20)
        if c > 0:
            rays(L, 0, 0, 112, .9 * c ** 2, t, HEX, 5, inner=.35)
            flare(L, 26, 26, 120, 2.0 * math.exp(-((t - .125) / .03) ** 2), HEX, (0, math.pi / 2))
        for i in range(2):
            q = clamp((t - .05 * i) / .42)
            if 0 < q < 1:
                shock(L, 0, 44, 20 + 92 * out3(q), 13 * (1 - q) + 2, 1.3 * (1 - q) ** 1.4, t, HEX, .34, i + 3)
        sparks(L, sp.at(t), HEX)
        sparks(L, em.at(t), HEX, 1.8 * end)
        yield L


LOOP = 2.0


def mark(ts, px=2.0):
    """the small burning hex that stays; loops"""
    for t in ts:
        L = HD(76, 84, 38, 46, px)
        a = t / LOOP * TAU
        for i in range(10):                                                  # little flames on the ring
            th = i * TAU / 10
            q = (i * .37 + t / LOOP * (2 + i % 2)) % 1
            k = 13 * math.sin(math.pi * q) + 2
            up = (math.sin(th) * 19 - L.Y) / k
            dx = L.X - math.cos(th) * 19 - 2 * np.sin(up * 3 + a * 3 + i) * np.clip(up, 0, 1)
            f = np.exp(-(dx / (2.7 * np.clip(1 - up, .02, 1) ** .8 + .2)) ** 2) * (up > -.1) * np.clip(1 - up, 0, 1) ** .6 * math.sin(math.pi * q)
            L.cover(f, INK, .6)
            L.add(heat(f * 1.3, HEX))
        ph = .5 + .5 * math.sin(a * 2)
        sigil(L, 0, 0, 20, 1.01, .62 + .30 * ph, 0, t / LOOP / 6, 1, .8, 0)
        L.add(heat(np.exp(-((L.X / 4) ** 2 + (L.Y / 4) ** 2)) * (.8 + .7 * ph), HEX))
        yield L


def mark_in(ts, px=2.0):
    """the brand closes to the size of the mark"""
    for t in ts:
        L = HD(150, 150, 75, 75, px)
        u = smooth(clamp(t / .30))
        sigil(L, 0, 0, 54 - 34 * u, 1.01, (1.1 - .4 * u) * smooth(clamp(t / .06)), 0, .25 * (1 - u) ** 2, 1, .8, .5 * (1 - u))
        c = math.exp(-((t - .30) / .05) ** 2)
        flare(L, 0, 0, 60, 1.5 * c, HEX, (0, math.pi / 2))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mordrienne-s1-gather': dict(fn=gather, ts=S(0, 14 * F), ms=1000 / 30),
    'mordrienne-s1-skull': dict(fn=fly, ts=list(range(8)), ms=60, sym=True),
    'mordrienne-s1-brand': dict(fn=brand, ts=S(0, 25 * F), ms=1000 / 30),
    'mordrienne-s1-mark-in-hd': dict(fn=mark_in, ts=S(0, 12 * F), ms=1000 / 30),
    'mordrienne-s1-mark-hd': dict(fn=mark, ts=[i * LOOP / 30 for i in range(30)], ms=LOOP * 1000 / 30),
}
