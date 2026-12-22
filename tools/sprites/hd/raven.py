"""Raven S2 Crimson Sweep — HDR version: a blade of blood-red silk light sweeps a tilted ring, then the cut tears open."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Fluid, blade, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, silk, smooth,
                 sstep)

WINE, BLOOD, RED, HOT, PALE = hexc('2a0310'), hexc('8a0418'), hexc('ff1230'), hexc('ff5a48'), hexc('ffd9c4')
FIRE = [(0, RED * 0), (.12, BLOOD * .5), (.35, RED * .7), (.7, RED * 1.6 + HOT * .3), (1.2, HOT * 2.6), (2.2, PALE * 4), (4, PALE * 8)]
FLAT, RZ, RR = .34, -30, 96
START, HIT = .40, .495
BOX = (300, 210, 146, 124)


class HD(kit.HD):
    burn = (.20, .055, .035)


def head_at(t):
    u = prog(t, START, .84)
    return math.pi + (1 - (1 - u) ** 1.5) * TAU * 1.5


def ring_frames(ts, px=2.0):
    """yields (back, front) canvases; the far half goes behind Raven"""
    w, h, ox, oy = BOX
    fl = Fluid(w, h, ox, oy, rise=26, cool=3.4, fade=1.9, swirl=11, churn=420)
    sim = START - .02
    rng = random.Random(5)
    sparks = []
    for i in range(190):
        b = rng.uniform(START + .02, .80)
        a = head_at(b) - rng.uniform(0, .25)
        v = rng.uniform(40, 190)
        sparks.append((b, a, RR + rng.uniform(-10, 8), v, rng.uniform(-60, 10), rng.uniform(.16, .5), rng.uniform(.25, .8)))
    for t in ts:
        while sim < t:
            dt = 1 / 90
            sim += dt
            if sim < .86:
                a = head_at(sim) - .5
                x, y = math.cos(a) * RR, RZ + math.sin(a) * RR * FLAT
                m = np.exp(-(((fl.X - x) / 13) ** 2 + ((fl.Y - y) / 9) ** 2))
                fl.splat(m * .5, .30, .55, -math.sin(a) * 90, math.cos(a) * 90 * FLAT - 20)
            fl.step(dt)
        out = []
        for front in (False, True):
            L = HD(w, h, ox, oy, px)
            draw_ring(L, t, front, fl, sparks)
            out.append(L)
        yield out


def draw_ring(L, t, front, fl, sparks):
    u = prog(t, START, .84)
    fade = 1 - smooth(prog(t, .80, 1.10))
    side = sstep(-3, 3, L.Y - RZ) if front else 1 - sstep(-3, 3, L.Y - RZ)
    # gather: threads of blood light wind in toward the axe
    g = prog(t, .06, .42)
    if 0 < g < 1:
        rng = random.Random(3)
        for i in range(16):
            a0, sp, r0 = rng.uniform(0, TAU), rng.uniform(1.8, 3.6), rng.uniform(60, 128)
            q = clamp(g * 1.5 - i * .032)
            if q <= 0 or q >= 1:
                continue
            k = np.linspace(0, min(1, q / .43), 26)
            uu = q - k * .42
            th, rr = a0 + sp * uu * 1.3, r0 * (1 - .82 * (1 - (1 - uu) ** 3))
            p = np.stack([np.cos(th) * rr, RZ + 8 * np.sin(a0 * 3) * (1 - q) + np.sin(th) * rr * FLAT], 1)
            if np.ptp(p[:, 0]) + np.ptp(p[:, 1]) < 1:
                continue
            ok, ku, d = L.path(p, 9)
            wd = 1.5 * np.clip(1 - ku, 0, 1) ** 1.3 + .15
            e = np.where(ok, np.exp(-(d / wd) ** 2) * (1 - ku) ** 1.5 * sstep(0, .06, ku), 0) * math.sin(math.pi * q)
            L.add(heat(e * 1.9, FIRE) * side[..., None])
    if u <= 0:
        return
    H, span = head_at(t), TAU * .92 * smooth(clamp(u * 3.2)) * (1 - .75 * smooth(prog(t, .76, 1.08)))
    # light on the ground under the band
    gx, gy = L.X, L.Y
    rho = np.hypot(gx, gy / FLAT) / RR
    ang = np.arctan2(gy / FLAT, gx)
    k = np.mod(H - ang, TAU) / max(span, .05)
    lit = np.exp(-((rho - .96) / .26) ** 2) * np.clip(1.15 - k * .8, 0, 1) * sstep(0, .10, k)
    grain = .45 + .85 * sample('fine', gx / 160, gy / 60, 3)
    if not front:
        L.add((lit * grain * .30 * fade * min(1, u * 5))[..., None] * RED)
    # smoke the blade drags along
    D, T = fl.on(L, fl.d), fl.on(L, fl.t)
    L.cover((1 - np.exp(-1.5 * D)) * side, WINE * .55, .62)
    L.add(heat(np.clip(T * 1.0, 0, 3) ** 1.6 * .55, FIRE) * side[..., None])
    # the blade: three shells, each a sheet of filaments that tears toward its tail and inner edge
    for z, gain, seed, wm in ((7, .45, 2, .82), (-6, .5, 5, .9), (0, 1.0, 1, 1.0)):
        dy = L.Y - (RZ + z)
        rho = np.hypot(L.X, dy / FLAT)
        ang = np.arctan2(dy / FLAT, L.X)
        k = np.mod(H - ang, TAU) / max(span, .05)
        # everything ahead of the head is empty; soften the wrap
        W = 52 * wm * np.clip(k * span / .85, 0, 1) ** .85 * np.clip(1 - k, 0, 1) ** .62 + 1e-3
        out = RR + 9 * out3(u) + 5 * k - z * .5
        v = (out - rho) / W
        inside = (k < 1) & (v > -.35) & (v < 1.25)
        if not inside.any():
            continue
        s = k * span                                                      # arc length in radians: the texture sticks to the blade
        warp = sample('cloud', s * .16 + t * .5, v * .22 + seed * .13, seed) - .5
        f1 = sample('ridge', s * .10 + t * 1.1 + seed * .31, v * .42 + warp * .35, seed)
        f2 = sample('ridge', s * .22 + t * 1.7, v * .9 + warp * .5 + .4, seed + 3)
        soft = sample('cloud', s * .13 + t * .8, v * .35 + .2, seed + 1)
        tear = np.clip(v, 0, 1) ** 1.3 * .78 + np.clip(k, 0, 1) ** 2.2 * .55 + (1 - fade) * 1.1
        dens = sstep(tear - .10, tear + .16, soft * .8 + f1 * .35 + .14) * sstep(-.05, .0, v) * (v < 1.25)
        tail = np.clip(1 - k, 0, 1)
        edge = np.where(v >= 0, np.exp(-np.clip(v, 0, 9) / .045), np.exp(np.minimum(v, 0) / .02)) * tail ** 1.2 * np.clip(k * 40, 0, 1)
        lip = np.exp(-np.abs(v - .10) / .09) * tail
        tip = np.exp(-(k * span / .10) ** 1.0) * np.clip(1 - np.abs(v - .3) * 1.1, 0, 1)
        e = (.10 + .20 * soft + 1.5 * f1 ** 2.0 * tail ** .6 + 1.0 * f2 ** 2.6 * tail) * dens * (.35 + .85 * tail)
        e = e + (edge * 2.7 + lip * .4 + tip * .8) * fade
        m = inside * side
        L.cover(dens * m, WINE + BLOOD * (.25 + .5 * soft)[..., None], .80 * gain)
        L.add(heat(e, FIRE) * (gain * fade * m)[..., None])
    items = []
    for b, a, r, vt, vz, life, sz in sparks:
        q = (t - b) / life
        if not 0 < q < 1:
            continue
        def at(tt):
            rr = r + vt * tt * (1 - .5 * tt / life)
            aa = a + .55 * tt / life * .6
            return math.cos(aa) * rr, RZ + math.sin(aa) * rr * FLAT + vz * tt + 170 * tt * tt
        x1, y1 = at(t - b)
        x0, y0 = at(max(0, t - b - .022))
        if (math.sin(a) > 0) == front:
            items.append((x0, y0, x1, y1, sz * (1 - .6 * q), (1 - q) ** .7))
    if items:
        L.add(heat(L.streaks(items) * 2.6, FIRE))


# ------------------------------------------------------------------ the cut on the target
BURST = (330, 250, 160, 150)
SILK = (hexc('1a0208'), hexc('b0061f'), hexc('ff5a55') * .9, [(0, RED * 0), (.5, RED * .7), (1, HOT * 1.4)])
GY = 40


def burst_frames(ts, px=2.0):
    """origin = the target's body centre, t from the hit"""
    w, h, ox, oy = BURST
    fl = Fluid(w, h, ox, oy, rise=420, cool=5.5, fade=1.5, swirl=14, churn=1500)
    rng = random.Random(9)
    puffs = [(rng.uniform(-95, 95), rng.uniform(-9, 9), rng.uniform(10, 19)) for _ in range(18)]
    sim = 0
    debris = [(rng.uniform(-math.pi - .2, .2), rng.uniform(70, 260), rng.uniform(3.0, 8.5) * rng.choice((.6, .8, 1)), rng.randrange(6), rng.random(), rng.uniform(-2.4, 2.4),
               rng.uniform(-50, 50)) for _ in range(34)]
    sparks = [(rng.uniform(0, TAU), rng.uniform(70, 420), rng.uniform(.25, .8), rng.uniform(.3, .95), rng.uniform(0, .05)) for _ in range(170)]
    ribbons = []
    for a in (-2.9, -2.45, -2.0, -1.5, -1.05, -.66, -.25, .22, 2.85, 3.35):
        ribbons.append((a + rng.uniform(-.13, .13), rng.uniform(100, 165), rng.choice((-1, 1)) * rng.uniform(25, 58), rng.uniform(0, TAU), rng.uniform(10, 16)))
    D = np.array([math.cos(-.30), math.sin(-.30)])
    for t in ts:
        while sim < t:
            dt = 1 / 90
            sim += dt
            if sim < .10:
                for x, y, r in puffs:                                       # dust and blood mist along the cut
                    p = D * x + np.array([-D[1], D[0]]) * y
                    m = np.exp(-(((fl.X - p[0]) ** 2 + (fl.Y - p[1]) ** 2) / r ** 2))
                    k = 210 * y / 9
                    fl.splat(m * .35, .11, .6, D[0] * x * 2.2 - D[1] * k, D[1] * x * 2.2 + D[0] * k)
                m = np.exp(-(((fl.X) / 95) ** 2 + ((fl.Y - GY) / 13) ** 2))
                fl.splat(m * .6, .12, .25, fl.X * 4.6, -30)
            fl.step(dt)
        L = HD(w, h, ox, oy, px)
        u = prog(t, 0, .85)
        life = 1 - smooth(prog(t, .34, .84))
        # the floor: fissures and the red light they give off
        glow = np.exp(-((L.X / 118) ** 2 + ((L.Y - GY) / 34) ** 2) * 1.6) * (.4 + .9 * sample('fine', L.X / 150, L.Y / 55, 3))
        L.add((glow * (1.1 * math.exp(-t * 6) + .30 * life))[..., None] * RED)
        cracks(L, 0, GY, 112, clamp(t / .13), (1.3 * math.exp(-t * 4) + .30) * life, FIRE, seed=12, n=8, dark=life)
        dd, tt = fl.on(L, fl.d), fl.on(L, fl.t)
        gx = np.gradient(cv_blur(L, dd, 1.2), axis=0) * 26
        L.cover(1 - np.exp(-1.9 * dd), WINE * 1.2 + BLOOD * np.clip(.35 + gx, 0, 1.4)[..., None] * (.35 + math.exp(-t * 5)), .72 * (1 - smooth(prog(t, .5, .85))))
        L.add(heat(np.clip(tt, 0, 3) ** 2 * (.3 + 1.6 * sample('ridge', L.X / 90, L.Y / 90 + t * .6, 6)), FIRE))
        # silk thrown out of the wound
        grow = out3(clamp(t / .24))
        for i, (a, ln, bend, ph, wd) in enumerate(ribbons):
            k = np.linspace(0, 1, 60)
            st = .82 * smooth(prog(t, .26, .82))
            k = st + (1 - st) * k
            reach = 6 + ln * grow * k * (1 + .18 * u)
            side = bend * k ** 1.7 * grow + np.sin(k * 4.6 + ph - t * 6) * 17 * k * grow
            p = np.stack([np.cos(a) * reach - np.sin(a) * side, (np.sin(a) * reach + np.cos(a) * side) * .74 + 34 * k * u * u], 1)
            q = np.linspace(0, 1, 60)
            wv = wd * np.clip(q * 3 + .06, 0, 1) * (1 - q) ** .7 * (.30 + .70 * np.abs(np.cos(k * 4.2 + ph + t * 4))) * (.35 + .65 * life)
            silk(L, p, wv, t, SILK, seed=i + 1, tear=1.05 * prog(t, .34, .86), light=1.0 + 1.8 * math.exp(-t * 6), gain=.75 * math.exp(-t * 3))
        items = []
        for a, v, r, kd, po, sp, z in debris:
            x = math.cos(a) * v * t * (1 - .35 * t) + z * .3
            y = math.sin(a) * v * .8 * t + 300 * t * t
            if y > GY + 6 + z * .1:
                continue
            items.append((x, y, r, kd, (po + sp * t) % 1, 1 - prog(t, .6, .8), 0))
        rocks(L, items, np.array([.9, .7, .8]), RED * (2.6 * math.exp(-t * 5) + .5), (0, 0, 20), rim=HOT * 1.3 * math.exp(-t * 3))
        # the cut itself
        c = prog(t, 0, .36)
        if c < 1:
            ln = 165 * out3(clamp(t / .07 + .3))
            blade(L, -D * ln, D * ln, 15 * (1 - c) ** 1.4 + .6, 1.35 * (1 - c) ** 1.1, t, FIRE, seed=2, body=WINE)
            rays(L, 0, 0, 92 * (.6 + .4 * out3(clamp(t / .08))), 1.15 * (1 - prog(t, 0, .20)) ** 1.5, t, FIRE, seed=3, flat=.85)
            flare(L, 0, 0, 120, 2.2 * (1 - prog(t, 0, .16)), FIRE, (-.30, 1.2))
        st = []
        for a, v, sz, lf, bo in sparks:
            q = (t - bo) / lf
            if not 0 < q < 1:
                continue
            f = lambda s: (math.cos(a) * v * s * (1 - .55 * s), math.sin(a) * v * .75 * s * (1 - .5 * s) + 190 * s * s)
            x1, y1 = f(t - bo)
            x0, y0 = f(max(0, t - bo - .024))
            st.append((x0, y0, x1, y1, sz * (1 - .5 * q), (1 - q) ** .6))
        if st:
            L.add(heat(L.streaks(st) * 2.6, FIRE))
        yield L


def cv_blur(L, m, s):
    return L.blur(m, s)


F = 1 / 30
S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'raven-s2-gather': dict(fn=ring_frames, ts=S(.08, .40), ms=1000 / 30, split=True),
    'raven-s2-ring': dict(fn=ring_frames, ts=S(.40, 1.10), ms=1000 / 30, split=True),
    'raven-s2-burst': dict(fn=burst_frames, ts=S(0, .8), ms=1000 / 30),
}
