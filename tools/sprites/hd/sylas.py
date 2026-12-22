"""Sylas' Ultimate, Nightfall Execution — three engraved rune rings charge along the shot, the bolt threads and shatters them."""
import math
import random

import numpy as np

import kit
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, flare, heat, hexc, lightning, out3, prog, rays, rocks, sample, smoke, smooth, sparks, sstep, vortex)

INK, NAVY, TEAL, CYAN, ICE = hexc('020b14'), hexc('0b3a55'), hexc('0fa0b8'), hexc('5ee6ff'), hexc('eafcff')
DUSK = [(0, NAVY * 0), (.12, NAVY * .8), (.4, TEAL * .7), (.8, TEAL * 1.3 + CYAN * .4), (1.4, CYAN * 2.6), (2.6, ICE * 5), (4, ICE * 9)]
FIRE_T = 1.76
RINGS = ((34, 34, .60), (76, 46, .84), (124, 58, 1.08))                    # ahead of the tip, radius, when it opens
SQ = .36
SPAN = 320
F = 1 / 30


class HD(kit.HD):
    burn = (.09, .13, .14)


def glyphs(th, q, n, seed):
    """engraved runes around a band: th in turns, q -1..1 across it"""
    c = th * n
    i, f = np.floor(c).astype(int) % n, c - np.floor(c)
    r = np.random.default_rng(seed).integers(0, 2, (n, 9))
    x, y = np.clip((f - .18) / .64, 0, .999), np.clip((q + .62) / 1.24, 0, .999)
    gx, gy = (x * 3).astype(int), (y * 3).astype(int)
    on = r[i, gy * 3 + gx]
    fx, fy = x * 3 - gx, y * 3 - gy
    bar = np.where((gx + gy + i) % 2 == 0, np.abs(fx - .5) < .22, np.abs(fy - .5) < .24)
    return (on * bar * (f > .18) * (f < .82) * (np.abs(q) < .62)).astype(np.float32)


def ring(L, cx, r, w, spin, glow, t, seed, front, open_=1.0, wob=0.0, mask=None):
    """a heavy band of dark metal standing across the shot, runes burning inside it"""
    X, Y = L.X - cx, L.Y
    if wob:
        c, s = math.cos(wob), math.sin(wob)
        X, Y = X * c + Y * s, -X * s + Y * c
    X = X / SQ
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    side = sstep(-1.5, 1.5, L.X - cx) if front else 1 - sstep(-1.5, 1.5, L.X - cx)
    q = (rho - r) / w
    a = np.clip((1 - np.abs(q)) * w * L.k * .5 + .5, 0, 1) * side
    # the band has depth: its inner wall shows on the far half, the outer one on the near half
    turn = th / TAU + spin
    open_m = sstep(0, .04, open_ - np.abs(np.mod(turn - spin + .25, 1) - .5) * 2) if open_ < 1 else 1.0
    m = 1.0 if mask is None else mask
    a = a * open_m * m
    tooth = .5 + .5 * np.cos(turn * TAU * 24)
    groove = np.exp(-((np.abs(q) - .74) / .09) ** 2)
    nz = np.clip(.55 - Y / r * .55, 0, 1)
    refl = sstep(.35, .75, nz + .35 * sample('cloud', turn * 2, q * .1, seed)) * .7 + .12
    metal_c = hexc('2b4256') * (refl * (1 - .55 * groove) * (1 - .3 * tooth * (np.abs(q) > .8)))[..., None] * 1.5
    metal_c = metal_c + CYAN * (np.clip(-q * (1 if front else -1), 0, 1) ** 3 * .30 * glow)[..., None]
    L.cover(a, metal_c, .97)
    g = glyphs(np.mod(turn, 1), q, 22, seed)
    v = sample('ridge', turn * 2 + t * .5, q * .2 + seed * .2, seed)
    e = (g * (1.4 + 1.6 * v) + groove * (.35 + .9 * v)) * a * glow
    rimlight = (np.exp(-np.abs(q - 1) / .07) + np.exp(-np.abs(q + 1) / .07)) * side * open_m * m
    e = e + rimlight * (.55 + .9 * v) * glow
    L.add(heat(e, DUSK))
    # light held inside the ring like a soap film
    film = np.clip(1 - rho / r, 0, 1)
    n = sample('ridge', turn * 2 - film * .6, rho / 150 - t * .5, seed + 3)
    if not front:
        L.add(heat(sstep(0, .06, film) * (n ** 2 * .75 * (1 - film) + .05) * glow * open_m * m * .8, DUSK))


def rings_fn(ts, px=2.0):
    """origin = the crossbow tip; yields (far halves, near halves)"""
    rng0 = random.Random(5)
    sp = [(rng0.uniform(.6, FIRE_T), rng0.uniform(0, TAU), rng0.uniform(50, 120), rng0.uniform(.25, .5), rng0.uniform(.25, .7)) for _ in range(150)]
    for t in ts:
        ch = prog(t, .56, FIRE_T)
        out = []
        for front in (False, True):
            L = HD(290, 190, 60, 95, px)
            if not front:
                L.add((np.exp(-(((L.X - 70) / 120) ** 2 + (L.Y / 62) ** 2) * 1.6) * (.10 + .26 * ch))[..., None] * TEAL)
            for i, (cx, r, on) in enumerate(RINGS):
                u = prog(t, on, on + .24)
                if u <= 0:
                    continue
                spin = (1, -1.2, 1.4)[i] * (.16 * (t - on) + .55 * max(0, t - 1.1) ** 2)
                rr = r * (.55 + .45 * out3(u)) * (1 - .07 * prog(t, 1.52, FIRE_T)) * (1 + .012 * math.sin(t * 9 + i * 2))
                gl = (.55 + .75 * prog(t, 1.1, FIRE_T)) + 1.4 * math.exp(-max(0, t - on - .12) * 9) * (u > .5)
                ring(L, cx, rr, 6.2, spin, gl, t, i + 2, front, out3(u) if u < 1 else 1)
                ring(L, cx + 3, rr * .74, 2.0, -spin * 1.7, gl * .8, t, i + 7, front, out3(u) if u < 1 else 1)
            if front:
                # power crawling from ring to ring
                f = int(t * 30)
                live = [(0.0, 0.0, 6.0)] + [(cx, r, on) for cx, r, on in RINGS if t > on + .16]
                rg = random.Random(f // 2 * 13 + 1)
                for (x0, r0, _), (x1, r1, _) in zip(live, live[1:]):
                    for k in range(1 + (ch > .45) + (ch > .8)):
                        a0, a1 = rg.uniform(0, TAU), rg.uniform(0, TAU)
                        if rg.random() < .85:
                            lightning(L, (x0 + math.cos(a0) * r0 * SQ, math.sin(a0) * r0), (x1 + math.cos(a1) * r1 * SQ, math.sin(a1) * r1), rg, 9, .55 + .6 * ch, DUSK, .55, 2)
                it = []
                for bo, a, r, lf, sz in sp:                                       # motes sucked into the muzzle
                    q = (t - bo) / lf
                    if 0 < q < 1:
                        z = lambda w: (30 + math.cos(a) * r * (1 - w) ** 1.5 - 30 * w, math.sin(a) * r * .8 * (1 - w) ** 1.5)
                        it.append((*z(max(0, q - .09)), *z(q), sz, .3 + .7 * q))
                sparks(L, it, DUSK, 2.0)
                c = (.35 + .65 * ch) * (1 + .12 * math.sin(t * 47))
                vortex(L, 0, 0, 34 * c + 6, 1.0 * c, t, DUSK, 3, 3, 2.6, 1, .06, 3.2)
                flare(L, 0, 0, 40 + 90 * ch, .8 + 1.5 * ch ** 2, DUSK, (0, math.pi / 2))
                if ch > .55:                                                      # the line of the shot lights up
                    z = smooth(prog(ch, .55, 1))
                    e = np.exp(-(np.abs(L.Y) / (.6 + 1.0 * z)) ** 1.3) * sstep(-4, 8, L.X) * sstep(150 * z + 20, 60 * z, L.X)
                    L.add(heat(e * 1.8 * z, DUSK))
            out.append(L)
        yield out


def break_fn(ts, px=2.0):
    """the bolt goes through: the rings flash, widen and burst into shards; t from the release"""
    rng = random.Random(3)
    sh = [(i, rng.uniform(0, TAU), rng.uniform(50, 210), rng.uniform(20, 190), rng.uniform(2.0, 5.5), rng.randrange(6), rng.random(), rng.uniform(-2.5, 2.5)) for i in range(3) for _ in range(20)]
    sp = [Spray(80, 20 + i, (80, 400), (.16, .5), born=(.02 * i, .02 * i + .03), grav=90, flat=1) for i in range(3)]
    for T in ts:
        t = T - FIRE_T
        out = []
        for front in (False, True):
            L = HD(360, 250, 80, 125, px)
            if not front:
                L.add((np.exp(-(((L.X - 70) / 130) ** 2 + (L.Y / 78) ** 2) * 1.6) * .8 * math.exp(-t * 7))[..., None] * TEAL)
            for i, (cx, r, _) in enumerate(RINGS):
                v = max(0.0, t - .02 * i)
                rr = r * (.93 + .75 * out3(clamp(v / .45)))
                x = cx + 34 * out3(clamp(v / .45))
                gone = smooth(prog(v, .02, .34))
                if gone < 1:
                    th = np.arctan2(L.Y, (L.X - x) / SQ) / TAU
                    m = sstep(gone * 1.15 - .08, gone * 1.15 + .05, sample('fine', th * 2, .3 + i * .2, 5) * .8 + .2 * sample('cloud', th * 6, .1, 2))
                    ring(L, x, rr, 6.2 * (1 - .4 * gone), i * .3 + t * 2, 1.0 + 2.2 * math.exp(-v * 12), t, i + 2, front, mask=m)
                z = clamp(v / .34)
                if 0 < z < 1:                                                     # a pressure ring off each one
                    X = (L.X - x) / SQ
                    rho, th = np.hypot(X, L.Y), np.arctan2(L.Y, X) / TAU
                    q = (r * (1 + 1.1 * out3(z)) - rho) / (12 * (1 - z) + 2)
                    side = (L.X > x) if front else (L.X <= x)
                    L.add(heat(np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.5), np.exp(np.minimum(q, 0) * 10)) * (.3 + 1.6 * sample('ridge', th * 3, rho / 200, 4) ** 1.4) * side * 1.6 * (1 - z) ** 1.5, DUSK))
            it = []
            for i, a, vr, vx, s, kd, po, w in sh:
                if (math.cos(a) > 0) != front:
                    continue
                v = max(0.0, t - .02 * i)
                cx, r, _ = RINGS[i]
                d = 1 - .5 * min(v, .6)
                it.append((cx + math.cos(a) * r * SQ + (vx + math.cos(a) * vr * .5) * v * d, math.sin(a) * (r + vr * v * d) + 150 * v * v, s, kd, (po + w * v) % 1, (1 - smooth(prog(v, .28, .56))) * (v > 0), math.exp(-v * 4)))
            rocks(L, it, np.array([.5, .7, .9]), CYAN * (1.8 * math.exp(-t * 5) + .3), (60, 0, 0), rim=CYAN * .9, albedo=(.10, .17, .24))
            if front:
                c = 1 - prog(t, 0, .20)
                rays(L, 0, 0, 120, 1.3 * c ** 1.5, t, DUSK, 6, .9)
                flare(L, 0, 0, 200, 2.8 * c ** 2, DUSK, (0, math.pi / 2))
                for i, (cx, _, _) in enumerate(RINGS):
                    sparks(L, sp[i].at(t, cx, 0), DUSK)
            out.append(L)
        yield out


def lance(idx, n=9, px=2.0):
    """projectile, origin = the bolt's head"""
    for i in idx:
        i = int(i)
        L = HD(330, 110, 265, 55, px)
        t = i * .05
        if i == n - 1:
            rays(L, 0, 0, 52, .9, t, DUSK, 3, .9)
            yield L
            continue
        tail = 60 + 175 * i / (n - 2)
        x = np.clip((L.X + tail) / (tail + 14), 0, 1)
        L.add((np.exp(-(np.clip(-L.X, 0, 999) / (tail * .8)) ** 2 - (np.clip(L.X, 0, 999) / 22) ** 2 - (L.Y / 24) ** 2) * .4)[..., None] * TEAL)
        w = 15 * x ** .8 * sstep(26, 4, L.X) + 1e-3
        v = np.abs(L.Y) / w
        n1 = sample('ridge', L.X / 380 - t * 1.4, L.Y / 80, 2)
        c = sample('cloud', L.X / 260 - t * 1.4, L.Y / 60, 3)
        ins = (L.X > -tail) & (L.X < 26)
        L.cover(np.exp(-(v * .9) ** 2) * ins * x, INK * 2 + NAVY * .4 * c[..., None], .75)
        e = np.exp(-(np.abs(L.Y) / (2.4 * x + .3)) ** 1.3) * 4.5 * x ** .6 + np.exp(-(v * 1.2) ** 2) * (.25 + 1.8 * n1 ** 1.7) * x
        L.add(heat(e * ins, DUSK))
        for s in (-1, 1):                                                        # swept-back fins of light round the head
            k = np.linspace(0, 1, 30)
            kit.glass(L, np.stack([24 - 62 * k, s * (1 + 17 * k ** 1.25)], 1), 5.2 * np.sin(np.pi * np.clip(k * .96 + .02, 0, 1)) ** .8, (INK * 2, DUSK), t, 3 + s, 1.4)
        flare(L, 18, 0, 92, 2.3, DUSK, (0, math.pi / 2))
        r = random.Random(i)
        sparks(L, [(a, b, a - r.uniform(10, 34), b * 1.08, r.uniform(.25, .7), r.uniform(.4, 1)) for a, b in ((r.uniform(-tail, 10), r.uniform(-20, 20)) for _ in range(26))], DUSK, 2.0)
        yield L


def wake(ts, px=2.0):
    """tip -> target: the scar the bolt leaves in the air; t from just after the arrival"""
    for T in ts:
        t = T - FIRE_T - .19
        L = HD(SPAN + 40, 130, 10, 65, px)
        u = clamp(t / .41)
        x = L.X / SPAN
        ends = sstep(0, .06, x) * sstep(1.0, .95, x)
        jag = 5.0 * (sample('cloud', L.X / 620, .3 + t * .5, 4) - .5) * 2 + 1.0 * (sample('fine', L.X / 700, .3 + t * .6, 4) - .5) * 2
        core = np.exp(-(np.abs(L.Y - jag) / (4.2 * (1 - u) ** 1.6 + .25)) ** 1.3)
        n = sample('ridge', L.X / 420 - t * 1.4, L.Y / 110, 2)
        w = 11 + 30 * out3(u)
        s = sample('cloud', L.X / 300 - t * .4, L.Y / 130 + t * .3, 5)
        sheet = np.exp(-(L.Y / w) ** 2) * sstep(u * .95 - .1, u * .95 + .2, s)
        L.cover(sheet * ends, INK * 2 + NAVY * .3 * s[..., None], .55 * (1 - u))
        L.add(heat((core * 4.2 * (1 - u) ** 1.2 + sheet * (.12 + 1.7 * n ** 1.7) * (1 - u)) * ends, DUSK))
        for i in range(5):                                                       # collars of air, thrown off along the line
            cx, z = (i + .7) * SPAN / 5.2, clamp((t + .10 - .03 * (4 - i)) / .40)
            if 0 < z < 1:
                X = (L.X - cx) / .30
                rho = np.hypot(X, L.Y)
                q = (10 + 34 * out3(z) - rho) / (8 * (1 - z) + 1.5)
                L.add(heat(np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.6), np.exp(np.minimum(q, 0) * 10)) * (.4 + 1.3 * sample('ridge', np.arctan2(L.Y, X) / TAU * 3, i * .2, 3)) * 1.0 * (1 - z) ** 1.6, DUSK))
        rg = random.Random(int(t * 30) // 2)
        if u < .6:
            for _ in range(2):
                a = rg.uniform(.05, .6) * SPAN
                lightning(L, (a, rg.uniform(-10, 10)), (a + rg.uniform(60, 120), rg.uniform(-12, 12)), rg, 14, .9 * (1 - u), DUSK, .5, 2)
        r = random.Random(2)
        sparks(L, [(a, b * (1 + 1.4 * u), a + 12 * (1 - u) + 2, b * (1 + 1.4 * u), r.uniform(.25, .7), (1 - u) * r.uniform(.3, 1)) for a, b in ((r.uniform(12, SPAN - 12), r.uniform(-20, 20)) for _ in range(80))], DUSK, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'sylas-ult-rings': dict(fn=rings_fn, ts=S(.56, FIRE_T), ms=1000 / 30, split=True),
    'sylas-ult-break': dict(fn=break_fn, ts=S(FIRE_T, FIRE_T + .64), ms=1000 / 30, split=True),
    'sylas-ult-lance': dict(fn=lance, ts=list(range(9)), ms=50, sym=True),
    'sylas-ult-wake': dict(fn=wake, ts=S(FIRE_T + .19, FIRE_T + .60), ms=1000 / 30, span=True),
}
