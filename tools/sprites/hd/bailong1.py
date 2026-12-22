"""Bai Long S1 Dragon Thrust — a white dragon of river water leaves the spear, runs down three cells and snaps its jaws. (draft)"""
import math

import numpy as np

import kit
from kit import (Fluid, Sim, Spray, blade, clamp, fire, flare, from_height, heat, hexc, out3, prog, rays, relit, sample, shock, silk, smoke, smooth, sparks, sstep)
from extra import hoop
from sculpt import head

INK, NAVY, BLUE, SKY, PEARL = hexc('04101f'), hexc('0b3f86'), hexc('1f9dff'), hexc('9fe4ff'), hexc('f6fdff')
GOLD, SUN = hexc('ffdc8c'), hexc('d9962e')
RIVER = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.2 + SKY * .4), (1.4, SKY * 2.4), (2.6, PEARL * 5), (4, PEARL * 9)]
WATER = (NAVY * .7, BLUE * .75, PEARL * .8, [(0, BLUE * 0), (.5, SKY * .7), (1, PEARL * 1.6)])
MANE = (NAVY * .55, BLUE * .55, SKY * .9, [(0, BLUE * 0), (.5, BLUE * 1.0), (1, SKY * 1.6)])
F = 1 / 40
REACH, BITE = 205, .28                                                      # px from the spear tip to where the jaws close, and when
SC = .245


class HD(kit.HD):
    burn = (.10, .12, .14)


_D = {}


def dragon(jaw):
    """the sculpted head with small scales worked into its cheeks and neck"""
    j = int(round(clamp(jaw) * 3))
    if j not in _D:
        N, A, E = head('dragon', j / 3)
        h, w = A.shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        row = np.floor(y / 9)
        cx, cy = np.mod(x + (row % 2) * 7, 14) - 7, np.mod(y, 9)
        s = np.sqrt((cx / 7) ** 2 + ((cy - 1) / 9) ** 2)
        b = from_height(np.clip(1 - s, 0, 1) * 5.0)
        k = (E[..., 0] == 1) * sstep(1.05, .15, E[..., 2])
        N2 = N + b * np.array([1, 0, 1], np.float32) * k[..., None] * .8
        N2 = N2 / np.maximum(np.linalg.norm(N2, axis=-1, keepdims=True), 1e-3)
        m = E[..., 0]
        _D[j] = N2.astype(np.float32), A, np.dstack([m == 4, (m == 5) + 2.0 * (m == 3), m == 6, E[..., 1]]).astype(np.float32)
    return _D[j]


def pearl(key_from, t, glow=1.0):
    def f(n, X, Y, x):
        tooth, red, horn, ao = x[..., 0:1], np.clip(x[..., 1:2], 0, 1), x[..., 2:3], np.clip(x[..., 3:4], 0, 1)
        eye = np.clip(x[..., 1:2] - 1, 0, 1)
        up = np.clip(n[..., 2:3] * .5 + .5, 0, 1)
        base = PEARL * .62 * (1 - horn - red) + GOLD * 1.25 * horn + hexc('b01030') * red + tooth * PEARL * .25
        shade = NAVY * .55 + (PEARL * .95 - NAVY * .55) * up ** 1.3
        dx, dy = key_from[0] - X, key_from[1] - Y
        dist = np.sqrt(dx * dx + dy * dy + 500)
        lam = np.clip((n[..., 0] * dx - n[..., 2] * dy + 20 * -n[..., 1]) / dist, 0, 1)[..., None]
        col = base * shade * (.30 + .70 * ao) * 1.25 + lam * SKY * .55 * (.3 + .7 * ao)
        rim = np.clip(1 + n[..., 1:2], 0, 1) ** 2.2
        sp = np.clip(n[..., 2] * .72 - n[..., 1] * .55 + n[..., 0] * .35, 0, 1) ** 26
        e = heat((rim[..., 0] * .55 + sp * 1.0 + eye[..., 0] * 2.6) * glow, RIVER)
        return (col * (1 - eye)).astype(np.float32), e
    return f


def serpent(L, p, w, t, glow, gone=0.0, seed=1):
    """the body: rows of overlapping scales, a plated belly, a fin of water along the spine"""
    ok, u, d = L.path(p, float(np.max(w)) * 2.4 + 2)
    if not ok.any():
        return
    n = len(p)
    ww = np.interp(u, np.linspace(0, 1, n), w).astype(np.float32) + 1e-3
    ln = float(np.hypot(*np.diff(p, axis=0).T).sum())
    v = d / ww
    a = np.clip((ww - np.abs(d)) * L.k + .5, 0, 1) * ok
    if gone > 0:
        a = a * sstep(gone * 1.25 - .12, gone * 1.25 + .05, sample('fine', L.X / 90, L.Y / 90 + t, seed) * .7 + .3 * (1 - u))
    vv = np.clip(v, -1, 1)
    th = np.arcsin(vv)
    s = u * ln / 6.0
    r = np.floor(th * 3.0)
    cx = np.mod(s + (np.mod(r, 2)) * .5, 1) - .15
    cy = np.mod(th * 3.0, 1) - .5
    sc = np.clip(1 - np.sqrt(cx ** 2 * 1.4 + cy ** 2 * 2.6), 0, 1)
    belly = sstep(.38, .52, v)
    plate = np.abs(np.mod(s * .8, 1) - .5) * 2
    lit = np.clip(.62 - .75 * vv - .1, 0, 1) ** 1.2
    col = (NAVY * .45 + (PEARL * .85 - NAVY * .45) * (lit * (.45 + .75 * sc))[..., None]) * (1 - belly[..., None]) + (SKY * .28 + GOLD * .20 * plate[..., None]) * belly[..., None]
    L.cover(a, col, .98)
    e = (np.exp(-((np.abs(v) - .94) / .10) ** 2) * .9 + np.exp(-((v + .52) / .14) ** 2) * (.4 + 1.2 * sc) + .06) * a
    L.add(heat(e * glow, RIVER))
    f = sample('ridge', u * ln / 120 - t * 1.4, .3 + v * .10, seed + 4)                                   # the fin
    q = -v - .9
    hgt = 1.0 * (.5 + 1.0 * f)
    fin = ok * (q > 0) * np.clip(1 - q / hgt, 0, 1) * sstep(0, .1, u) * sstep(1, .85, u) * (1 - gone)
    L.cover(fin ** .7, NAVY * .8 + BLUE * .4, .65)
    L.add(heat(fin * (.25 + 1.6 * f ** 1.6) * glow, RIVER))


def where(t):
    """the nose along the lane"""
    if t < BITE:
        return REACH * (t / BITE) ** .92
    return REACH + 26 * out3(clamp((t - BITE) / .2))


def thrust(ts, px=2.0):
    """origin = the spear tip"""
    w, h, ox, oy = 380, 210, 74, 112
    sp = Spray(110, 4, (120, 520), (.16, .42), a=(-1.2, 1.2), born=(BITE, BITE + .05), grav=260, flat=.9)
    dr = Spray(70, 9, (30, 170), (.20, .46), born=(.02, .34), spread=(10, 12), grav=230)

    def feed(f, t):
        if t < BITE + .05:
            x = where(t) - 70
            f.splat(np.exp(-(((f.X - x) / 26) ** 2 + ((f.Y - 4) / 12) ** 2)) * .55, .22, .55, -120, None)
        if BITE < t < BITE + .05:
            f.splat(np.exp(-(((f.X - REACH) / 24) ** 2 + (f.Y / 18) ** 2)) * .8, .4, .9, 260, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.3, rise=0, cool=4.2, fade=2.6, churn=1300, swirl=12), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        x = where(t)
        gone = smooth(prog(t, BITE + .09, .58))
        glow = .8 + 1.6 * math.exp(-abs(t - BITE) * 22)
        jaw = smooth(prog(t, .02, .16)) if t < BITE - .035 else 1 - smooth(prog(t, BITE - .035, BITE + .01))
        smoke(L, fl, NAVY * .6, BLUE * .55, .55 * (1 - gone * .6), 1 + glow * .4)
        fire(L, fl, RIVER, .75, t, 1.9)
        amp = 15 * smooth(prog(t, 0, .16))
        hy = -4 + math.sin(t * 13) * 4
        back = x - 74
        tail = max(-46, back - 235)
        if back > tail + 12:                                                  # the body winds behind it, the tail leaves the spear last
            k = np.linspace(0, 1, 70)
            xs = back + (tail - back) * k
            env = np.sin(np.pi * np.clip(k * .95 + .05, 0, 1)) ** .7
            p = np.stack([xs, hy + 3 + np.sin(k * 8.2 - t * 17) * amp * env + 4 * k], 1)
            wd = 13.5 * np.clip(1 - k, 0, 1) ** .62 * np.clip(.80 + k * 2.2, 0, 1) + .7
            for i, (o, ph) in enumerate(((26, 0), (30, 2.2))):                                          # ropes of water round the body
                q = p + np.stack([0 * k, np.sin(k * 11 - t * 20 + ph) * (o * .8) * env], 1)
                silk(L, q, 4.6 * np.sin(np.pi * np.clip(k * .94 + .04, 0, 1)) ** .8, t, WATER, i + 2, .20 + .6 * gone, 1.2, .8)
            serpent(L, p, wd, t, glow, gone)
        hx = x - 40
        for i in range(7):                                                    # mane
            a0 = math.pi + (i - 3) * .30
            k = np.linspace(0, 1, 30)
            q = np.stack([hx - 22 + np.cos(a0) * k * (44 + 6 * (i % 3)) - 12 * k * k, hy - 4 + np.sin(a0) * k * 34 + np.sin(k * 6 - t * 22 + i) * 6 * k + (i - 3) * 2.4], 1)
            silk(L, q, 6.2 * np.sin(np.pi * np.clip(k * .86 + .12, 0, 1)) ** .8, t, MANE, i + 5, .10 + .9 * gone, 1.1 + .4 * glow, .8)
        N, A, E = dragon(jaw)
        grow = .55 + .45 * out3(clamp(t / .10))
        al = 1 - .4 * smooth(prog(t, BITE + .10, .52))
        relit(L, N, A, hx, hy, SC * grow, .04 * math.sin(t * 20), pearl((x + 20, hy + 6), t, glow), al, extra=E,
              mask=None if gone <= 0 else lambda X, Y: sstep(gone * 1.25 - .12, gone * 1.25 + .05, sample('fine', X / 90, Y / 90 + t, 3)))
        for s in (-1, 1):                                                     # whiskers
            k = np.linspace(0, 1, 26)
            q = np.stack([x - 6 - k * 58, hy - 2 + s * (4 + 20 * np.sin(k * 2.4)) + np.sin(k * 7 - t * 24) * 4 * k], 1)
            silk(L, q, 1.9 * (1 - k) ** .6, t, (GOLD * .3, GOLD * .7, PEARL * .5, WATER[3]), 9, 1.0 * gone, 1.2, .6)
        c = 1 - prog(t, 0, .13)
        if c > 0:                                                             # it bursts out of the point
            hoop(L, 8 + 30 * (1 - c), 0, 14 + 42 * out3(1 - c), 9 * c + 2, 2.0 * c ** 1.3, t, RIVER, 3, .32, dark=INK)
            flare(L, 0, 0, 90, 2.0 * c ** 2, RIVER, (0, math.pi / 2))
        z = prog(t, BITE, BITE + .20)
        if 0 < z < 1:                                                         # the jaws meet
            hoop(L, REACH - 8, 0, 18 + 60 * out3(z), 11 * (1 - z) + 2, 2.2 * (1 - z) ** 1.5, t, RIVER, 5, .42, dark=INK)
            rays(L, REACH + 6, 4, 78, 1.0 * (1 - z) ** 2, t, RIVER, 7, .9, inner=.30)
            flare(L, REACH + 8, 8, 140, 1.9 * (1 - z) ** 3, RIVER, (0, math.pi / 2))
        sparks(L, dr.at(t, x - 60, 0), RIVER, 1.9)
        sparks(L, sp.at(t, REACH - 10, 0), RIVER)
        yield L


def splash(ts, px=2.0):
    """origin = a struck body: the river breaks over it (small, so the dragon stays in view)"""
    sp = Spray(80, 6, (110, 420), (.16, .40), a=(-2.6, .4), grav=420, flat=1)
    for t in ts:
        L = HD(190, 180, 90, 100, px)
        c = 1 - prog(t, 0, .22)
        u = out3(clamp(t / .09))
        for s, a in ((3, -.55), (6, .35)):
            d = np.array([math.cos(a), math.sin(a)])
            blade(L, -d * 46, -d * 46 + d * 96 * u, 7 * c ** .8 + .3, 1.4 * c, t, RIVER, s, INK, 5 if a < 0 else -5)
        z = clamp(t / .32)
        shock(L, 0, 38, 10 + 48 * out3(z), 11 * (1 - z) + 1.5, 1.5 * (1 - z) ** 1.4, t, RIVER, .36, 2)
        rays(L, 0, 0, 58, 1.0 * c ** 2.2, t, RIVER, 4, inner=.2)
        flare(L, 0, 0, 84, 1.5 * c ** 2.6, RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t), RIVER)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-s1-dragon': dict(fn=thrust, ts=S(0, 24 * F), ms=25),
    'bailong-s1-splash': dict(fn=splash, ts=S(0, 14 * F), ms=25),
}
