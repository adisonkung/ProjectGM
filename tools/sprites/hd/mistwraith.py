"""Mist Wraith, F14-16. Mist Shift — grave lanterns circle him, his body comes undone in ribbons of mist and is drawn into a slit in the air; the
slit opens again behind the hero he hunts. Spectral Slash — his claws draw a scythe of ghost light as tall as a man; two crescents cross on the
hero and tear pale wisps out of him."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import TAU, Spray, arc, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from vapor import plume

FL = .36
ICE, BLUE, NIGHT, PALE, DEEP = hexc('9fdcff'), hexc('3f78e0'), hexc('0a1024'), hexc('f2fbff'), hexc('16264e')
GHOST = [(0, BLUE * 0), (.10, hexc('10204a') * .8), (.32, BLUE * .42), (.70, BLUE * .55 + ICE * .55), (1.2, ICE * 1.7), (1.9, ICE * 1.9 + PALE * 1.8), (3.2, PALE * 7)]
SOUL = [(0, BLUE * 0), (.12, DEEP * 1.2), (.36, hexc('2f6fd8') * .7), (.75, hexc('56c8ff') * 1.2), (1.3, ICE * 1.8 + PALE * .7), (3.0, PALE * 7)]
MIST = (hexc('27324c') * .9, hexc('aebfe0') * .85)


class HD(kit.HD):
    burn = (.10, .13, .16)


def lantern(L, x, y, s, t, e, seed=0):
    """a will-o'-the-wisp: a drop of cold flame with a hollow heart"""
    if e <= .02:
        return
    X, Y = (L.X - x) / s, (L.Y - y) / s
    ok = (np.abs(X) < 5) & (np.abs(Y) < 6)
    sway = .5 * np.sin(Y * 1.2 + t * 9 + seed) * np.clip(-Y, 0, 3) / 3
    w = np.where(Y > 0, np.sqrt(np.clip(1 - Y * Y, 0, 1)), np.clip(1 + Y / 2.9, 0, 1) ** .9) + 1e-3
    q = np.abs(X - sway) / w
    m = np.exp(-(q * 1.05) ** 3) * (Y > -2.9) * (Y < 1) * ok
    core = np.exp(-((X / .42) ** 2 + ((Y - .12) / .55) ** 2))
    L.cover(m * .55 * e, DEEP)
    L.add(heat((m * (.35 + .55 * np.exp(-((q - .8) / .22) ** 2)) + core * 1.5 + np.exp(-((X / 2.3) ** 2 + ((Y + .4) / 2.7) ** 2)) * .20) * ok * e, SOUL))


def ribbon(L, pts, w, t, e, seed, light=1.0):
    """a torn band of mist"""
    p = np.asarray(pts, np.float32)
    n = len(p)
    k = np.linspace(0, 1, n)
    ww = w * np.sin(math.pi * np.clip(k * .96 + .02, 0, 1)) ** .7 + .1
    ok, u, d = L.path(p, float(ww.max()) + 5)
    pw = np.interp(u, k, ww).astype(np.float32) + 1e-3
    v = d / pw
    n1 = sample('cloud', u * .7 - t * .9 + seed * .3, v * .16 + seed * .21, seed)
    n2 = sample('ridge', u * .9 - t * 1.4 + seed * .1, v * .22, seed + 2)
    a = np.clip(1 - v * v, 0, 1) ** .8 * sstep(.22, .62, n1 + .30 * (1 - np.abs(v))) * ok
    sh = np.clip(.5 - .45 * v + .4 * (n1 - .5), .05, 1.2)[..., None]
    L.cover(a * .82 * e, MIST[0] + MIST[1] * sh * .75)
    L.add(heat((a * n2 ** 2 * .75 + np.exp(-((v + .82) / .16) ** 2) * a * .8) * e * light, GHOST))


def coil(q, ph, r, h, turns, y0, squeeze):
    """a helix round his axis: q = 0..1 along it"""
    a = TAU * (turns * q + ph)
    rr = r * (1 - squeeze) * (.55 + .45 * np.sin(math.pi * (q * .9 + .05)))
    return np.stack([np.cos(a) * rr, y0 - h * q + np.sin(a) * rr * FL * (1 - .4 * squeeze)], 1), np.sin(a)


LAMPS = [(TAU * i / 5, .9 + .25 * ((i * 2) % 3), 5.0 + (i % 2)) for i in range(5)]


def slit(L, x, y, h, open_, e, t):
    """a wound in the air: night inside, light on its lips"""
    if e <= .02 or h < 2:
        return
    v = (L.Y - y) / h
    w = (open_ * 15 + .35) * np.clip(1 - v * v, 0, 1) ** .85 * (1 + .18 * (sample('cloud', v * .4 + t, np.float32(.2), 3) - .5)) + 1e-3
    q = np.abs(L.X - x) / w
    ins = (np.abs(v) < 1)
    m = np.clip((1 - q) * w * L.k * .7 + .5, 0, 1) * ins * (w > .5)
    n = sample('ridge', (L.X - x) / 60, L.Y / 110 - t * .8, 4)
    L.cover(m * e, NIGHT * .6 + DEEP * (.6 * n ** 2)[..., None])
    L.add(heat((np.exp(-((q - 1) * w / 1.3) ** 2) * 1.5 + np.where(q > 1, np.exp(-(q - 1) * w / 5.0), 0) * .55) * ins * np.clip(1 - v * v, 0, 1) ** .4 * e, GHOST))
    L.add(heat(np.exp(-((L.X - x) / 1.1) ** 2) * np.exp(-(np.maximum(np.abs(v) - .8, 0) / .25) ** 1.2) * (np.abs(v) >= .8) * .9 * e, GHOST))


def fade(ts, px=1.5):
    """origin = his feet, .8 s of casting: gone at .74"""
    r = random.Random(2)
    dust = [(r.uniform(-80, 80), r.uniform(-110, 6), r.uniform(.1, .5), r.uniform(.2, .32), r.uniform(.2, .6)) for _ in range(90)]
    for t in ts:
        B, L = HD(240, 220, 120, 165, px), HD(240, 220, 120, 165, px)
        u = clamp(t / .72)
        e = smooth(clamp(t / .16)) * (1 - smooth(prog(t, .72, .80)))
        sq = smooth(prog(t, .38, .74))
        B.add(heat(np.exp(-((B.X / 48) ** 2 + ((B.Y + 40) / 50) ** 2)) * .24 * e, GHOST))
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        B.add(heat((np.exp(-((rho - 54 * (1 - .8 * sq)) / 3.2) ** 2) * (.15 + 1.1 * sample('ridge', th * 3 - t * .7, rho / 160, 4) ** 1.5) + np.exp(-((rho - 47 * (1 - .8 * sq)) / 1.4) ** 2) * .30) * e, GHOST))
        plume(B, 0, 12, 60, 46, 26, 0, t * 1.1, .85 * e, MIST[0] * .8, MIST[1] * .8, GHOST, .25, 4, 1, .75, .06, 60)
        slit(B, 0, -42, 58 * smooth(prog(t, .30, .56)), .55 * smooth(prog(t, .34, .60)) * (1 - smooth(prog(t, .66, .79))), 1 - smooth(prog(t, .74, .80)), t)
        for i in range(6):                                                     # what he is made of comes loose and winds up
            k = np.linspace(0, 1, 60) * smooth(clamp((t - .04 * i) / .34)) * 1.0
            p, dep = coil(k, i / 6 + t * 1.5, 44, 86 - 10 * (i % 3), .95, 2 - 3 * (i % 2), sq)
            for A, on in ((B, dep < 0), (L, dep >= 0)):
                for c in np.split(np.arange(60), np.flatnonzero(np.diff(on.astype(int)) != 0) + 1):
                    if len(c) > 6 and on[c[0]]:
                        ribbon(A, p[c], 7.5 * (1 - .5 * sq), t, e * (1 if A is B else .85), i + 1, .9 + .8 * sq)
        it = []
        for x, y, b, lf, w in dust:
            z = (t - b - .12) / lf
            if 0 < z < 1:
                f = lambda s: (x * (1 - s ** 1.8), y + (-42 - y) * s ** 1.8)
                it.append((*f(max(0, z - .14)), *f(z), w, z ** .6))
        sparks(L, it, GHOST, 1.5)
        for a, sp, s in LAMPS:                                                  # five lanterns, closing in
            an = a + TAU * (.55 * t * sp + .9 * sq)
            rr = 62 * (1 - .92 * sq)
            x, y = math.cos(an) * rr, -40 + math.sin(an) * rr * FL - 8 * math.sin(an * 2)
            lantern(L if math.sin(an) > 0 else B, x, y, s, t, smooth(clamp((t - .02 * a) / .18)) * (1 - smooth(prog(t, .70, .77))), a)
        if t > .62:
            flare(L, 0, -42, 110, 1.3 * math.exp(-((t - .74) / .045) ** 2), GHOST, (math.pi / 2, 0))
        yield B, L


def arrive(ts, px=1.5):
    """origin = where he stands again: the slit opens, the mist falls out of it and becomes him"""
    sp = Spray(60, 4, (50, 260), (.2, .5), size=(.25, .85), grav=-10, flat=1, born=(0, .05))
    for t in ts:
        B, L = HD(240, 220, 120, 165, px), HD(240, 220, 120, 165, px)
        hit = math.exp(-t / .07)
        out = 1 - smooth(prog(t, .34, .62))
        slit(B, 0, -42, 60 * (1 - .3 * smooth(prog(t, .1, .4))), .95 * out3(clamp(t / .08)) * (1 - smooth(prog(t, .12, .36))), 1 - smooth(prog(t, .30, .42)), t)
        rays(B, 0, -42, 100, 1.1 * hit, t, GHOST, 4, inner=.06)
        sq = 1 - out3(clamp(t / .28))
        for i in range(6):
            k = np.linspace(0, 1, 60)
            p, dep = coil(k, i / 6 + t * 1.1, 50 + 26 * t, 84 - 10 * (i % 3) - 50 * smooth(clamp(t / .6)), .8, 4 - 3 * (i % 2), sq)
            for A, on in ((B, dep < 0), (L, dep >= 0)):
                for c in np.split(np.arange(60), np.flatnonzero(np.diff(on.astype(int)) != 0) + 1):
                    if len(c) > 6 and on[c[0]]:
                        ribbon(A, p[c], 8 * (1 - .4 * sq), t, .95 * out, i + 1, .8 + 1.0 * hit)
        z = clamp(t / .45)
        if z < 1:
            shock(B, 0, 0, 14 + 74 * out3(z), 15 * (1 - z) + 2, 1.4 * (1 - z) ** 1.2, t, GHOST, FL, 5)
        for a, sp_, s in LAMPS:
            an = a + TAU * .55 * t * sp_
            rr = 10 + 70 * out3(clamp(t / .4))
            lantern(L if math.sin(an) > 0 else B, math.cos(an) * rr, -40 - 34 * t + math.sin(an) * rr * FL, s * (1 - .4 * clamp(t / .6)), t, out, a)
        flare(L, 0, -42, 120, 1.3 * hit, GHOST, (math.pi / 2, 0))
        sparks(L, sp.at(t, 0, -42), GHOST, 1.6)
        yield B, L


# ------------------------------------------------------------------ Spectral Slash
def scythe(ts, px=1.5):
    """origin = his feet, .6 s: a blade of ghost light grows out of his claws and is drawn back over his shoulder"""
    for t in ts:
        L = HD(220, 200, 118, 150, px)
        g = out3(clamp(t / .34))
        back = smooth(prog(t, .12, .52))
        e = clamp(t / .08)
        a = -.35 - 1.35 * back                                                  # where the haft points
        hx, hy = 10, -34
        c, s = math.cos(a), math.sin(a)
        tx, ty = hx + c * 62 * g, hy + s * 62 * g
        h = np.stack([np.linspace(hx - c * 26, tx, 40), np.linspace(hy - s * 26, ty, 40)], 1) + np.stack([-s * 5 * np.sin(np.linspace(0, math.pi, 40)), c * 5 * np.sin(np.linspace(0, math.pi, 40))], 1)
        ok, u, d = L.path(h, 9)                                                 # the haft: a stem of mist
        n = sample('ridge', u * 1.2 - t * 1.4, d / 40, 5)
        L.cover(np.exp(-(d / 2.1) ** 2) * ok * .75 * e, DEEP)
        L.add(heat((np.exp(-(d / 1.0) ** 2) * (.55 + .9 * n) + np.exp(-np.abs(d) / 2.6) * .30) * ok * sstep(0, .1, u) * e, GHOST))
        # the blade: a crescent that hangs from the end of the haft
        k = np.linspace(0, 1, 60)
        bl = 104 * smooth(prog(t, .10, .38))
        if bl > 3:
            b0 = a + math.pi / 2 - .52                                          # sweeps forward and down, the edge inside
            an = b0 + 1.55 * k ** .9
            p = np.stack([tx + np.cumsum(np.cos(an)) * bl / 60, ty + np.cumsum(np.sin(an)) * bl / 60], 1)
            w = 8.6 * (1 - k) ** .62 * np.clip(k / .07 + .25, 0, 1) + .2
            ok, u, d = L.path(p, 15)
            ww = np.interp(u, k, w).astype(np.float32) + 1e-3
            v = d / ww
            m = np.clip((ww - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok
            nz = sample('cloud', u * .8 - t * .8, v * .2, 6)
            L.cover(m * .88 * e, NIGHT + DEEP * (.5 + nz)[..., None] + ICE * (.16 * sstep(.1, .9, v) * nz)[..., None])
            L.add(heat(m * (np.exp(-((v - .88) / .20) ** 2) * 1.6 + .10 + .55 * nz ** 2 + np.exp(-((v + .9) / .12) ** 2) * .45 + np.exp(-((v + .25) / .07) ** 2) * .35) * e + np.where((v > 1) & ok, np.exp(-(np.abs(d) - ww) / 3.4), 0) * .40 * e, GHOST))
            if t > .42:
                q = prog(t, .42, .58)
                flare(L, *p[int(q * 59)], 46, 1.0 * math.sin(math.pi * clamp(q)) + .02, GHOST, (0, math.pi / 2))
        plume(L, -6, -6, 60, 20, 26, -26, t * 1.2, .55 * e, MIST[0] * .8, MIST[1] * .7, GHOST, .3, 5, 1, .6, .04, 55)
        yield L


def reap(ts, px=1.5):
    """origin = the hero's feet: two crescents cross at 0 and .10 s, then the soul is pulled at"""
    sp = Spray(80, 3, (80, 360), (.16, .5), a=(-1.2, 1.2), size=(.25, .95), born=(0, .12), grav=80, flat=1)
    r = random.Random(6)
    wisps = [(r.uniform(-20, 20), r.uniform(-60, -20), r.uniform(.10, .28), r.uniform(.5, .85), r.uniform(30, 86), r.uniform(-1, 1), r.uniform(3.2, 5.6)) for _ in range(9)]
    for t in ts:
        B, L = HD(260, 230, 130, 172, px), HD(260, 230, 130, 172, px)
        for i, (t0, cx, cy, R, a0, a1, turn, flat) in enumerate(((.0, -34, -52, 74, -1.75, 1.05, 1, .92), (.10, 34, -46, 78, 4.75, 2.05, -1, .90))):
            q = (t - t0) / .09
            if q <= 0:
                continue
            u = out3(clamp(q))
            head = a0 + (a1 - a0) * u + .10 * turn * (t - t0)
            fd = 1 - smooth(prog(t - t0, .12, .40))
            if fd > .01:
                arc(L if i == 0 else L, cx, cy, R, head, 2.35 * u + .05, 33, 1.35 * fd + .5 * math.exp(-(t - t0) / .05), t - t0, GHOST, (NIGHT, DEEP * 1.3), 3 + i, flat, turn, fd, 2.9, .85, .9)
        for t0, s in ((.05, .8), (.15, 1.0)):
            h = math.exp(-((t - t0) / .04) ** 2) if t < t0 else math.exp(-(t - t0) / .06)
            rays(B, 0, -46, 95 * s, 1.1 * h * s, t, GHOST, 4, inner=.05)
            flare(L, 0, -46, 120 * s, 1.35 * h * s, GHOST, (.7 if t0 < .1 else 2.4, .7 + math.pi / 2))
        z = clamp((t - .12) / .4)
        if 0 < z < 1:
            shock(B, 0, 0, 16 + 62 * out3(z), 12 * (1 - z) + 2, 1.1 * (1 - z) ** 1.2, t, GHOST, FL, 5)
        plume(B, 0, 8, 80, 36, 30, 6, t * 1.0, .65 * smooth(clamp((t - .08) / .1)) * (1 - smooth(prog(t, .45, .85))), MIST[0] * .7, MIST[1] * .8, GHOST, .4, 6, 1, .7, .05, 60)
        for x, y, b, lf, h, sw, s in wisps:                                     # pale wisps are torn loose and go up
            q = (t - b) / lf
            if 0 < q < 1:
                X, Y = x + sw * 14 * math.sin(q * 5), y - h * q ** .8
                k = np.linspace(0, 1, 14)
                p = np.stack([X + sw * 5 * np.sin(k * 4 - t * 10), Y + 15 * k], 1)
                ok, uu, d = L.path(p, 5)
                L.add(heat(np.exp(-(d / (1.8 * (1 - uu) + .3)) ** 2) * ok * (1 - uu) * .8 * math.sin(math.pi * q), GHOST))
                lantern(L, X, Y, s * (1 - .3 * q), t, math.sin(math.pi * q) ** .7, x)
        sparks(L, sp.at(t, 0, -46), GHOST, 1.7)
        yield B, L


JOBS = {
    'wraith-fade': T.job(fade, .82, 24),
    'wraith-arrive': T.job(arrive, .64, 24),
    'wraith-scythe': T.job(scythe, .60, 24, split=False),
    'wraith-reap': T.job(reap, .92, 28),
}
