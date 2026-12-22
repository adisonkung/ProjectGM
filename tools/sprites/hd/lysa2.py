"""Lysa S2 Guard Blessing — a rose window of emerald glass and gold opens behind the ally, lights pane by pane, then stays as a halo. (draft)"""
import math

import cv2
import numpy as np

import kit
from kit import (TAU, Spray, clamp, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, sample, shock, smooth, sparks, sstep)
from lysa3 import DEEP, GOLD, HOLY, JADE, LIFE, MINT, PALE, SUN

F = 1 / 30
SEA, ROSE = hexc('1e6fb8'), hexc('d8476a')
R = 256                                                                     # sprite radius


class HD(kit.HD):
    burn = (.10, .13, .10)


_W = {}


def window():
    """tracery normals + silhouette, and the glass: (pane phase 0..1, ring 0..3, mask, bevel)"""
    if _W:
        return _W['w']
    y, x = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32)
    x, y = (x - R + .5) / R, (y - R + .5) / R
    rho, th = np.hypot(x, y), np.arctan2(x, -y)
    N = 12

    def sector(n, off=0.0):
        a = np.mod(th / TAU * n + off, 1) - .5
        i = np.floor(th / TAU * n + off)
        return a * TAU / n, np.mod(i, n) / n
    d = np.full_like(x, -1.0)                                                # > 0 inside a pane, distance to its edge
    ph, ring = np.zeros_like(x), np.zeros_like(x)

    def pane(q, p, r):
        nonlocal d, ph, ring
        m = q > d
        d, ph, ring = np.where(m, q, d), np.where(m, p, ph), np.where(m, r, ring)
    a, i = sector(N)                                                         # long petals with a pointed head
    v = np.abs(rho * np.sin(a))
    u = (rho * np.cos(a) - .22) / .37
    wide = .088 * np.clip(u, 0, 1) ** .55 * np.clip((1 - u) / .26, 0, 1) ** .55 + .012
    pane(np.where((u > 0) & (u < 1), wide - v, -1), i, 1)
    a, i = sector(N, .5)                                                     # roundels between their heads
    pane(.060 - np.hypot(rho * np.cos(a) - .625, rho * np.sin(a)), i, 2)
    a, i = sector(2 * N, .5)                                                 # outer arcade
    pane(np.minimum(.095 - np.abs(rho - .815), rho * (TAU / 4 / N * .80) - np.abs(rho * a)) , i, 3)
    a, i = sector(6)                                                         # heart
    pane(.050 - np.hypot(rho * np.cos(a) - .105, rho * np.sin(a)), i, 0)
    edge = .013
    glass = np.clip(d / .006 + .5, 0, 1) * (rho < .93)
    A = np.clip((.985 - rho) * R + .5, 0, 1)
    cusp = .03 * np.abs(np.cos(th * N))                                      # a scalloped rim
    A = np.clip((.955 + cusp - rho) * R + .5, 0, 1)
    tracery = A * (1 - glass)
    h = np.clip(-d, 0, .030) / .030
    h = np.sqrt(np.clip(1 - (1 - np.minimum(h * 1.6, 1)) ** 2, 0, 1)) * 9 + np.exp(-((rho - .945) / .018) ** 2) * 7 + np.exp(-((rho - .70) / .010) ** 2) * 4
    n = from_height(cv2.GaussianBlur((h * tracery).astype(np.float32), (0, 0), 1.6))
    _W['w'] = n, A.astype(np.float32), np.dstack([glass, ph, ring / 3, np.clip(d / .05, 0, 1)]).astype(np.float32)
    return _W['w']


def rose(L, x, y, r, spin, lit, t, glow=1.0, alpha=1.0, sq=1.0, body=1.0):
    """lit(phase, ring) -> how far each pane is alight, 0..1+"""
    N, A, G = window()
    gold = metal(GOLD * .26 + SUN * .20, GOLD * .5, (x, y - r * .6), np.array([1.0, .93, .80]) * .60, 1.0, GOLD * .18, .35, 3, 60)

    def shade(n, X, Y, g):
        dx, dy = (X - x) / sq, Y - y
        c, s = math.cos(-spin), math.sin(-spin)
        ux, uy = dx * c - dy * s, dx * s + dy * c
        th, rho = np.arctan2(ux, -uy), np.hypot(ux, uy) / r
        n12 = np.floor(th / TAU * 12)
        k = np.where(rho > .71, np.mod(np.floor(th / TAU * 24 + .5), 24) / 24, np.where(rho > .56, np.mod(np.floor(th / TAU * 12 + .5), 12) / 12, np.where(rho > .19, np.mod(n12, 12) / 12, np.mod(np.floor(th / TAU * 6), 6) / 6)))
        ring = np.where(rho > .71, 3, np.where(rho > .565, 2, np.where(rho > .19, 1, 0)))
        e = lit(k, ring)
        alt = np.mod(np.floor(k * 24 + .5), 2)[..., None]
        ring = ring[..., None]
        col = np.where(ring == 1, JADE * .75 + DEEP * .3, np.where(ring == 2, GOLD * .9, np.where(ring == 3, DEEP * .8 * (1 - alt) + SEA * .8 * alt + JADE * .15, PALE * .6 + ROSE * .5)))
        vein = sample('cloud', X / 60 + k, Y / 60 + ring[..., 0] * .3, 4)
        gl = np.clip(g[..., 0:1], 0, 1)
        bev = np.clip(g[..., 3], 0, 1)
        m = gold(n, X, Y)
        dark = col * .30 * (.6 + .7 * vein[..., None])
        c3 = m * (1 - gl) + dark * gl
        shine = (.28 + .72 * bev ** .7) * (.55 + .8 * vein) * e
        em = (col * 1.7 + PALE * .35 * (e[..., None] ** 2)) * (shine[..., None] * gl) * glow
        return (c3 * body).astype(np.float32), em.astype(np.float32)
    relit(L, N, A, x, y, r / R, spin, shade, alpha, sx=sq, extra=G)


def cast(ts, px=2.0):
    """origin = the crystal of her staff"""
    sp = Spray(40, 4, (30, 150), (.25, .5), grav=-60, size=(.3, .9))
    for t in ts:
        L = HD(150, 150, 75, 75, px)
        u = clamp(t / .5)
        e = math.sin(math.pi * clamp(u * 1.05)) ** .7
        rose(L, 0, 0, 30 * out3(clamp(t / .22)) + 1, -.6 + t * 1.6, lambda k, g: np.full_like(k, .5 + .8 * e), t, 1.1, .92 * smooth(clamp((1 - u) * 4)))
        flare(L, 0, 0, 74, 1.2 * e, LIFE, (0, math.pi / 2))
        sparks(L, sp.at(t), HOLY, 1.8)
        yield L


C = -34                                                                     # height of the window's middle over the feet


def bless(ts, px=2.0):
    """origin = the ally's feet; back = the window, front = falling light and the seal closing"""
    sp = Spray(70, 9, (40, 210), (.35, .8), a=(-math.pi, 0), born=(.30, .55), spread=(40, 10), grav=-50, size=(.4, 1.1))
    for t in ts:
        B, L = HD(250, 270, 125, 190, px), HD(250, 270, 125, 190, px)
        op = out3(clamp(t / .20))
        sh = smooth(prog(t, .86, 1.14))
        r = (16 + 76 * op + 5 * math.exp(-((t - .20) / .06) ** 2)) * (1 - .52 * sh)
        spin = -1.1 * (1 - out3(clamp(t / .55)))
        front = clamp((t - .10) / .42) * 1.25
        peak = math.exp(-((t - .60) / .10) ** 2)
        B.add((np.exp(-((B.X / 92) ** 2 + ((B.Y - C) / 92) ** 2) * 1.3) * (.10 + .30 * peak + .14 * op) * (1 - sh * .7))[..., None] * JADE)
        rays(B, 0, C, 120, (.35 * op + 1.1 * peak) * (1 - sh), t, HOLY, 4, inner=.62)
        lit = lambda k, g: np.clip((front - k * .85 - g * .05) * 7, 0, 1) * (.72 + .8 * peak) + .9 * np.exp(-((front - k * .85 - g * .05 - .06) / .05) ** 2)
        rose(B, 0, C, r, spin, lit, t, 1.0, smooth(clamp(t / .08)) * (1 - .20 * sh))
        # colour thrown on the floor by the glass
        q = np.hypot(L.X / 70, (L.Y - 6) / 24)
        n = sample('cloud', L.X / 60, L.Y / 30, 6)
        B.add((np.clip(1 - q, 0, 1) ** 1.2 * (.3 + n) * .75 * clamp(front) * (1 - sh))[..., None] * (JADE * .8 + GOLD * .3))
        for x0, w, h in ((-34, 9, 0), (-8, 12, 1), (22, 8, 2), (42, 6, 3)):   # shafts through it, onto the ally
            v = (L.X - x0 - (L.Y - C) * .16) / w
            m = np.exp(-v ** 2) * sstep(-96, -40, L.Y) * sstep(18, -10, L.Y) * clamp(front - .1 * h) * (1 - prog(t, .70, .95))
            L.add((m * (.16 + .30 * peak) * (.6 + .8 * sample('cloud', v * .2 + h, L.Y / 200 + t * .3, 3)))[..., None] * (MINT if h % 2 else GOLD))
        z = clamp((t - .58) / .34)                                            # all panes alight: it closes on the ally
        if 0 < z < 1:
            i = np.exp(-((np.hypot(L.X, L.Y - C) - (78 - 40 * smooth(z))) / (1 + 2.2 * (1 - z))) ** 2) * (1 - z) ** .8
            L.add(heat(i * .8 * (.4 + sample('ridge', np.arctan2(L.Y - C, L.X) / TAU * 3, z * .3, 3)), HOLY))
            shock(L, 0, 2, 16 + 74 * out3(z), 10 * (1 - z) + 1.5, 1.4 * (1 - z) ** 1.3, t, LIFE, .34, 3)
        flare(L, 0, C, 150, 1.4 * peak, HOLY, (0, math.pi / 2))
        sparks(L, sp.at(t), HOLY, 1.8)
        yield B, L


LOOP = 4.0


def halo(ts, px=2.0):
    """the window left behind the ally, a light walking round its panes; loops"""
    for t in ts:
        L = HD(130, 130, 65, 96, px)
        a = t / LOOP
        w = lambda k, g: .42 + .85 * np.exp(-((np.mod(k - a + .5, 1) - .5) / .10) ** 2) + .16 * math.sin(a * TAU * 2)
        L.add((np.exp(-((L.X / 56) ** 2 + ((L.Y - C) / 56) ** 2) * 1.4) * .16)[..., None] * JADE)
        rose(L, 0, C, 44 + 1.0 * math.sin(a * TAU * 2), a * TAU / 12, w, 0, 1.0, .80)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lysa-s2-spark': dict(fn=cast, ts=S(0, 16 * F), ms=1000 / 30),
    'lysa-s2-rose': dict(fn=bless, ts=S(0, 36 * F), ms=1000 / 30, split=True),
    'lysa-s2-halo': dict(fn=halo, ts=[i * LOOP / 40 for i in range(40)], ms=100),
}
