"""Mirelle S2 Glassbind — frost draws a snow crystal under the enemies while she reads; then ribs of clear ice shoot up round
them, bow inward and lock like a cage, stand for a breath and burst. Draft: the ribs are drawn in code."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Spray, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from extra import cover, window
from sketch import crystal

INK, NAVY, ICE, FROST, PALE = hexc('06101f'), hexc('1c4a86'), hexc('63c3f4'), hexc('cdf2ff'), hexc('fdffff')
COLD = [(0, NAVY * 0), (.12, NAVY * .8), (.4, ICE * .65), (.8, ICE * 1.1 + FROST * .3), (1.4, FROST * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
CLEAR = (NAVY * .55, ICE * .62, PALE * .9)
F = 1 / 30
RX, RY = 82, 40                                                              # the 2 x 2 on the ground, seen from the side
LOCK, BURST = .17, .56


class HD(kit.HD):
    burn = (.10, .12, .14)


def seal(ts, px=2.0):
    """origin = the middle of the area on the ground; the cage comes at 1.0"""
    rng = random.Random(3)
    fl = [(rng.uniform(0, TAU), rng.uniform(.2, 1), rng.uniform(14, 40), rng.uniform(0, .75), rng.uniform(.4, .7), rng.uniform(.8, 1.9)) for _ in range(40)]
    for t in ts:
        L = HD(230, 150, 115, 96, px)
        u = clamp((t - .05) / .85)
        end = 1 - smooth(prog(t, .98, 1.18))
        e = (.55 + .45 * u + 1.2 * math.exp(-((t - .98) / .07) ** 2)) * end
        X, Y = L.X / RX, L.Y / RY
        rho, th = np.hypot(X, Y), np.arctan2(Y, X)
        n = sample('fine', X * .35 + .2, Y * .35, 5)
        front = u * 1.15 + .22 * (n - .5)
        rime = sstep(front, front - .16, rho) * sstep(1.12, .92, rho)          # rime creeping out over the grass
        L.cover(rime, FROST * (.34 + .5 * sample('ridge', X * .5, Y * .5, 7))[..., None] + ICE * .10, .46 * end)
        a = np.mod(th + math.pi / 6, math.pi / 3) - math.pi / 6                # six arms, folded onto one
        x, y = rho * np.cos(a), np.abs(rho * np.sin(a))
        m = np.exp(-(y / .016) ** 2) * (x < 1.0)
        for p, ln in ((.28, .20), (.46, .30), (.64, .24), (.80, .14)):
            s = (x - p) - y * .58
            m = np.maximum(m, np.exp(-(s / .014) ** 2) * (y < ln) * (x > p - .01))
        m = np.maximum(m, np.exp(-((rho - .30) / .010) ** 2) * .7)
        ring = np.exp(-((rho - 1.0) / .016) ** 2) + .5 * np.exp(-((rho - .90) / .010) ** 2)
        run = np.mod((th + math.pi / 2) / TAU, 1) < smooth(clamp(u * 1.25)) * 1.001
        g = (m * sstep(front, front - .05, rho) + ring * run) * e
        tip = np.exp(-((rho - front) / .05) ** 2) * rime * (1 - u) * .8
        L.add(heat(g * (.45 + 1.5 * sample('ridge', X * .9, Y * .6, 4) ** 1.3) + L.blur(g, 2.2) * .35 + tip, COLD))
        L.add((rime * .06 * e)[..., None] * ICE)
        it = []
        for a_, r, v, b, lf, s in fl:
            q = (t - b) / lf
            if 0 < q < 1:
                p = r * u
                L.add(heat(np.exp(-(((L.X - math.cos(a_ + q) * RX * p) ** 2 + (L.Y - math.sin(a_ + q) * RY * p + v * q) ** 2) / (.8 * s) ** 2)) * 1.6 * math.sin(math.pi * q) * end, COLD))
        yield L


def ribs():
    """(foot angle, height, width, lean along the ring, start)"""
    r = random.Random(12)
    out = []
    for i in range(14):
        a = TAU * (i + .5 + r.uniform(-.18, .18)) / 14
        out.append((a, r.uniform(108, 138) * (1.0 if math.sin(a) < 0 else .92), r.uniform(5.6, 8.2), r.uniform(-.25, .25), r.uniform(0, .045), i))
    return out


RIBS = ribs()


def rib(L, r, t, gone, light):
    """a curved blade of ice from the ground to the crown of the cage"""
    a, h, w, ln, b, i = r
    g = out3(clamp((t - b) / .11))
    if g <= 0:
        return
    bend = smooth(clamp((t - b - .05) / (LOCK - .06)))
    k = np.linspace(0, 1, 34)
    out = .22 * (1 - bend)                                                    # first out like a claw, then shut
    rad = 1 + out * k - (.96 * bend) * k ** 2.1 + .10 * np.sin(k * math.pi)
    p = np.stack([np.cos(a + ln * k * bend) * RX * rad, np.sin(a + ln * k * bend) * RY * rad - h * np.sin(k * 1.45) / math.sin(1.45)], 1)
    m = max(4, int(34 * g))
    p = p[:m]
    kk = np.linspace(0, 1, m)
    wd = w * np.clip(1 - kk, 0, 1) ** .62 * np.clip(.42 + kk * 4, 0, 1) * (1 + .22 * (np.mod(kk * 4.0 + i * .3, 1) - .5)) + .2
    ok, u, d = L.path(p, w + 2)
    if not ok.any():
        return
    ww = np.interp(u, kk, wd).astype(np.float32)
    al = np.clip((ww - np.abs(d)) * L.k * .9 + .5, 0, 1) * ok
    if gone > 0:
        al = al * (sample('fine', L.X / 60 + i * .3, L.Y / 60, 5) > gone)
    q = d / ww
    fac = sample('cloud', u * 1.6 + i * .37, np.floor(q * 1.5 + .5) * .3, 3)  # flat faces along the blade
    lit = np.where(q < -.25, .95, np.where(q < .35, .42, .16)) * (.55 + .75 * fac)
    col = CLEAR[0] * .8 + CLEAR[1] * lit[..., None] + CLEAR[2] * (np.clip(lit - .62, 0, 1) ** 1.6 * 1.7)[..., None]
    cover(L, np.s_[:, :], al * .90, (col * (.55 + .45 * np.clip(u * 3, 0, 1))[..., None]).astype(np.float32))
    ed = np.exp(-((1 - np.abs(q)) * ww / .8) ** 2) * (.35 + .75 * (q < 0)) + np.exp(-((q + .25) * ww / .6) ** 2) * .5
    vein = np.clip(sample('ridge', u * .9 + i * .2, q * .12, 8) - .6, 0, 1) * 1.6
    L.add(heat((ed + vein + np.exp(-((1 - u) / .05) ** 2) * .8) * al * light, COLD))


def cage(ts, px=2.0):
    """origin = the middle of the area on the ground. back / front of the cage either side of those inside"""
    rng = random.Random(8)
    bits = []
    for r in RIBS:
        for _ in range(5):
            k = rng.uniform(.05, .95)
            bits.append((r[0], k, r[1], rng.uniform(90, 260), rng.uniform(-150, 20), rng.uniform(9, 24), rng.uniform(2.2, 4.6), rng.uniform(0, TAU), rng.uniform(-9, 9), rng.uniform(.24, .40), rng.randrange(9)))
    small = [(TAU * i / 26 + rng.uniform(-.1, .1), rng.uniform(.86, 1.16), rng.uniform(13, 32), rng.uniform(2.6, 5), rng.uniform(-.5, .5), i) for i in range(26)]
    sp = Spray(120, 5, (70, 380), (.18, .50), a=(-math.pi, 0), born=(0, .05), spread=(70, 10), grav=360, flat=1)
    sb = Spray(150, 6, (90, 460), (.18, .46), born=(BURST, BURST + .04), spread=(56, 34), grav=330, flat=.9)
    for t in ts:
        B, L = HD(280, 250, 140, 184, px), HD(280, 250, 140, 184, px)
        burst = max(0, t - BURST)
        gone = smooth(prog(burst, 0, .10))
        out = 1 - smooth(prog(burst, .06, .40))
        flash = 1.9 * math.exp(-((t - LOCK) / .045) ** 2)
        light = .62 + flash * .8 + 1.4 * math.exp(-((t - BURST) / .04) ** 2) + .10 * math.sin(t * 26)
        z = clamp(t / .36)
        shock(B, 0, 0, 40 + 78 * out3(z), 18 * (1 - z) + 2, 1.7 * (1 - z) ** 1.3, t, COLD, RY / RX, 3)
        g = np.exp(-(((B.X / RX) ** 2 + (B.Y / RY) ** 2)) * 1.1)
        B.cover(g * sstep(.25, .6, sample('fine', B.X / 90, B.Y / 50, 6) + .25), FROST * .55, .50 * out)
        B.add((g * .20 * light * out)[..., None] * ICE)
        for C, sel in ((B, False), (L, True)):
            for a, r, h, w, ln, i in sorted(small, key=lambda q: math.sin(q[0])):
                if (math.sin(a) > 0) == sel:
                    k = out3(clamp((t - .01 * (i % 5)) / .10)) * (1 - .0 * burst)
                    x, y = math.cos(a) * RX * r, math.sin(a) * RY * r
                    crystal(C, (x, y + 2), (x + math.cos(a) * h * .45 + ln * 6, y - h * k), w, CLEAR, COLD, t, i, light * .8, clamp(out * 1.4), gone=smooth(prog(burst, .05, .30)))
            for r in sorted(RIBS, key=lambda q: math.sin(q[0])):
                if (math.sin(r[0]) > 0) == sel:
                    if gone < 1:
                        rib(C, r, t, gone, light)
            if burst > 0:
                for a, k, h, v, vy, s, w, ph, w_, lf, i in bits:
                    q = burst / lf
                    if q < 1 and (math.sin(a) > 0) == sel:
                        rr = 1 - .86 * k ** 2.1
                        x = math.cos(a) * (RX * rr + v * burst) + 0
                        y = math.sin(a) * (RY * rr + v * .4 * burst) - h * math.sin(k * 1.45) + vy * burst + 420 * burst * burst
                        an = ph + w_ * burst
                        d = np.array([math.cos(an), math.sin(an)]) * s * .5
                        crystal(C, (x - d[0], y - d[1]), (x + d[0], y + d[1]), w * (1 - .4 * q), CLEAR, COLD, t, i, 1.0, clamp((1 - q) * 3), .45)
        if t < BURST + .02:
            y = -122
            rays(L, 0, y, 60, .8 * flash, t, COLD, 5, inner=.2)
            flare(L, 0, y, 60 + 60 * min(1, flash), (.35 + 1.0 * flash) * smooth(clamp((t - LOCK + .05) / .06)), COLD, (0, math.pi / 2))
        if burst > 0:
            c = 1 - prog(burst, 0, .20)
            rays(L, 0, -48, 120, 1.0 * c ** 2.2, t, COLD, 8, inner=.25)
            z = clamp(burst / .34)
            shock(B, 0, 0, 60 + 66 * out3(z), 15 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, COLD, RY / RX, 5)
        sparks(L, sp.at(t, 0, -4), COLD, 1.8)
        sparks(L, sb.at(t, 0, -50), COLD, 2.0)
        yield B, L


def bind(ts, px=2.0):
    """origin = the feet of a rooted enemy: a cuff of ice grows round the ankles, holds and cracks"""
    r = random.Random(4)
    cr = [(TAU * i / 13 + r.uniform(-.15, .15), r.uniform(12, 25), r.uniform(3.4, 5.4), r.uniform(-.3, .3), i) for i in range(13)]
    sp = Spray(50, 3, (50, 230), (.14, .34), born=(.80, .84), grav=300, flat=.8, spread=(18, 4))
    for t in ts:
        L = HD(120, 90, 60, 62, px)
        gone = prog(t, .80, 1.0)
        e = .75 + 1.4 * math.exp(-(t / .06) ** 2) + 1.0 * math.exp(-((t - .82) / .05) ** 2)
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 15) ** 2)) * .24 * e * (1 - gone))[..., None] * ICE)
        for a, h, w, ln, i in sorted(cr, key=lambda q: math.sin(q[0])):
            x, y = math.cos(a) * 25, math.sin(a) * 10
            k = out3(clamp((t - .012 * (i % 4)) / .12))
            crystal(L, (x, y + 3), (x - math.cos(a) * h * .35 + ln * 8, y - h * k), w, CLEAR, COLD, t, i, e * .8, 1, gone=gone)
        z = clamp(t / .26)
        shock(L, 0, 0, 14 + 24 * out3(z), 8 * (1 - z) + 1, 1.3 * (1 - z) ** 1.3, t, COLD, .38, 2)
        sparks(L, sp.at(t, 0, -6), COLD, 2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mirelle-s2-seal': dict(fn=seal, ts=S(0, 36 * F), ms=1000 / 30),
    'mirelle-s2-cage': dict(fn=cage, ts=S(0, 28 * F), ms=1000 / 30, split=True),
    'mirelle-s2-cuff': dict(fn=bind, ts=S(0, 30 * F), ms=1000 / 30),
}
