"""Aren Ultimate Golden Omnislash — a greatsword of the sun, taller than a house, comes down behind him and its light goes into him.
Five cuts from five sides stay in the air as the edges of a star; with the last one the same sword falls on the target."""
import math
import random

import cv2
import numpy as np

import kit
from aren1 import GOLD, INK, PALE, SOUL
from kit import (TAU, Debris, Spray, bevel, blade, clamp, cracks, flare, heat, hexc, out3, prog, rays, relit, sample, shape, shock,
                 smooth, sparks, sstep)
from sketch import pane

F = 1 / 30
HILT, LONG = 128, 640                                                        # sprite px: guard line, whole length
BRASS, STEEL = hexc('d79a35') * .9, hexc('ffd98c') * 1.15


class HD(kit.HD):
    burn = (.14, .13, .06)


_S = None


def sword():
    """normals, silhouette, (brass, engraving, edge) of the greatsword, pommel at the top: 200 x 640"""
    global _S
    if _S is None:
        W, H, c = 200, LONG, 100
        bl = [(c - 34, HILT), (c - 29, 300), (c - 27, 500), (c - 17, 572), (c, 636), (c + 17, 572), (c + 27, 500), (c + 29, 300), (c + 34, HILT)]
        ric = [(c - 46, HILT + 4), (c - 34, HILT + 46), (c - 12, HILT + 70), (c, HILT + 104), (c + 12, HILT + 70), (c + 34, HILT + 46), (c + 46, HILT + 4)]
        wing = [(c, HILT - 14), (c + 34, HILT - 20), (c + 66, HILT - 30), (c + 96, HILT - 54), (c + 88, HILT - 22), (c + 96, HILT - 8), (c + 72, HILT + 2), (c + 74, HILT + 16), (c + 44, HILT + 10), (c, HILT + 22)]
        guard = wing + [(2 * c - x, y) for x, y in wing[::-1]]
        q = np.linspace(0, TAU, 48)
        disc = lambda y, r: np.stack([c + np.cos(q) * r, y + np.sin(q) * r], 1)
        star = [(c + math.cos(a) * r, HILT - 2 + math.sin(a) * r) for i in range(32) for a, r in [(TAU * i / 32, 34 if i % 2 else 25)]]
        grip = [(c - 9, 34), (c - 10, 70), (c - 9, HILT - 18), (c + 9, HILT - 18), (c + 10, 70), (c + 9, 34)]
        steel = shape((W, H), [bl])
        brass = shape((W, H), [ric, guard, star, grip, disc(22, 17)])
        A = np.maximum(steel, brass)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        v = np.abs(x - c)
        fuller = np.exp(-(v / 9) ** 4) * sstep(HILT + 96, HILT + 110, y) * sstep(540, 500, y)
        rune = np.zeros((H, W), np.uint8)                                     # a line of angular letters down the fuller
        r = random.Random(3)
        for i in range(11):
            y0 = HILT + 118 + i * 32
            p = [(c + r.choice((-6, 0, 6)), y0 + k * 6) for k in range(3)]
            for a, b in zip(p, p[1:]):
                cv2.line(rune, a, b, 255, 2, cv2.LINE_AA)
            if r.random() < .6:
                cv2.line(rune, (c - 6, y0 + 6), (c + 6, y0 + r.choice((2, 6, 10))), 255, 2, cv2.LINE_AA)
        rune = rune.astype(np.float32) / 255
        ring = lambda r0, w: np.exp(-((np.hypot(x - c, y - HILT + 2) - r0) / w) ** 2)
        wrap = .5 + .5 * np.sin((y + (x - c) * .8) * .75)
        g = bevel(steel, 27, .5, bump=-fuller * 5)
        b = bevel(brass, 9, .9, bump=ring(17, 2.2) * 3 + ring(9, 3) * 4 + wrap * 2.2 * (y < HILT - 20) * (y > 36))
        on = (brass > .5)[..., None]
        N = np.where(on, b, g)
        d = cv2.distanceTransform((steel > .5).astype(np.uint8), cv2.DIST_L2, 5)
        edge = np.exp(-((d - 2) / 2.6) ** 2) * (1 - brass) * steel
        eng = rune * (1 - brass) + ring(17, 2.0) * .9 + np.exp(-(np.hypot(x - c, y - HILT + 2) / 7) ** 2) * 1.6 + np.exp(-(np.hypot(x - c, y - 22) / 7) ** 2)
        _S = N.astype(np.float32), A, np.dstack([brass, np.clip(eng, 0, 2), edge]).astype(np.float32)
    return _S


def greatsword(L, x, tip, scale, e, runes, alpha=1.0, gone=0.0, angle=0.0, floor=None, key=(0, 0)):
    """point down with its tip at (x, tip); runes = how far up the letters are lit 0..1; it breaks into light from the tip up with `gone`"""
    N, A, M = sword()
    ln = LONG * scale

    def shade(n, X, Y, m):
        up = n[..., 2]
        side = n[..., 0]
        hor = sstep(-.10, .28, up + side * .35) * .8 + sstep(.45, .9, up) * 1.2 + .16
        dx, dy = key[0] - X, key[1] - Y
        d = np.sqrt(dx * dx + dy * dy + 500)
        lam = np.clip((side * dx - up * dy) / d + .15, 0, 1) / (1 + (d / 90) ** 2)
        w = .75 + .5 * sample('fine', X / 60, Y / 60, 4)
        base = STEEL * (1 - m[..., :1]) + BRASS * m[..., :1]
        c = base * (hor * w)[..., None] * 1.1 + GOLD * (lam ** 2 * 2.2)[..., None] + PALE * (np.clip(-side * .8 + up * .4, 0, 1) ** 14 * 1.4)[..., None]
        h = (tip - Y) / ln
        lit = sstep(runes + .03, runes - .10, h) if runes > 0 else 0 * h
        front = np.exp(-((h - runes) / .05) ** 2) * (0 < runes < 1.05)
        return c.astype(np.float32), heat((m[..., 1] * lit * 1.7 + m[..., 2] * (.25 + .9 * lit) + front * .7) * e, SOUL)

    def mask(X, Y):
        k = np.ones_like(X)
        if floor is not None:
            k = np.clip((floor - Y) * L.k * .5 + .5, 0, 1)
        if gone > 0:
            h = np.clip((tip - Y) / ln, 0, 1)
            k = k * sstep(gone * 1.35 - .13, gone * 1.35 + .02, sample('fine', X / 90, Y / 120, 5) * .55 + h * .45)
        return k
    relit(L, N, A, x + math.sin(angle) * ln / 2 * 0, tip - ln / 2, scale, angle, shade, alpha, mask=mask, extra=M)


def star5(L, x, y, r, u, e, t, flat=.34, turn=-math.pi / 2):
    """five straight strokes that make a star on the ground; u = how far they are drawn"""
    p = [(x + math.cos(turn + TAU * k * 2 / 5) * r, y + math.sin(turn + TAU * k * 2 / 5) * r * flat) for k in range(6)]
    it = []
    for i, (a, b) in enumerate(zip(p, p[1:])):
        k = clamp(u * 5 - i)
        if k > 0:
            it.append((*a, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, 1.7, 1.0))
    if it:
        m = L.streaks(it)
        fl = .55 + .9 * sample('ridge', L.X / 90, L.Y / 50 + t * .6, 5)
        L.add(heat((m * 1.5 + L.blur(m, 1.8) * 1.0) * fl * e, SOUL))
    rho = np.hypot(L.X - x, (L.Y - y) / flat)
    ring = np.exp(-((rho - r) / 1.5) ** 2) + np.exp(-((rho - r * 1.09) / .8) ** 2) * .5
    L.add(heat(ring * e * clamp(u * 2) * (.5 + .7 * sample('cloud', np.arctan2(L.Y - y, L.X - x) / TAU * 2, t * .4, 3)), SOUL))


LAND = .20


def oath(ts, px=1.5):
    """origin = his feet, t = 0 at CHARGE_START; the sword lands at .20 and the light reaches its hilt at .305"""
    db = Debris(26, 5, (50, 190), (1.6, 4.6), spread=30, grav=480, born=(LAND, LAND + .02))
    sp = Spray(90, 6, (60, 330), (.2, .5), a=(-math.pi, .05), born=(LAND, LAND + .04), grav=300, flat=.9, spread=(20, 3))
    r = random.Random(4)
    mot = [(r.uniform(-60, 60), r.uniform(-30, 6), r.uniform(70, 190), r.uniform(.24, .62), r.uniform(.2, .36), r.uniform(.8, 1.7)) for _ in range(80)]
    for t in ts:
        B, L = HD(280, 330, 140, 276, px), HD(280, 330, 140, 276, px)
        q = t - LAND
        hit = math.exp(-(q / .045) ** 2) if q > -.02 else 0
        glow = smooth(prog(t, .22, .38))
        gone = smooth(prog(t, .46, .74))
        out = 1 - gone
        fall = clamp(t / LAND) ** 2.2
        tip = 14 - 210 * (1 - fall)
        B.add((np.exp(-((B.X / 60) ** 2 + ((B.Y + 90) / 110) ** 2)) * (.10 * fall + .30 * glow * out + .3 * hit))[..., None] * GOLD)
        rays(B, 0, -168, 210, (.10 * fall + .62 * glow * out), t * .5, SOUL, 5, inner=.18, n=1.5)
        star5(B, 0, 0, 78, clamp(q / .16), (1.0 * out + .1) if q > 0 else 0, t)
        if q > 0:
            z = clamp(q / .34)
            cracks(B, 0, 2, 62, out3(clamp(q / .12)), .9 * out, SOUL, 4, 9, dark=out)
            shock(B, 0, 0, 14 + 100 * out3(z), 16 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t, SOUL, .34, 3)
        greatsword(B, 0, tip, .40, .6 + 1.3 * glow, 1.2 * prog(t, .20, .36), min(1, t / .06), gone, floor=2 if q > 0 else None, key=(0, -40))
        if fall < 1:                                                          # the air it falls through; the blade comes out of light, not out of the edge of the frame
            top = sstep(-272, -205, B.Y)[..., None]
            B.light, B.c, B.a = B.light * top, B.c * top, B.a * top[..., 0]
            n = sample('ridge', B.X / 40, B.Y / 260 - t * 3, 5)
            B.add(heat(np.exp(-(np.abs(B.X) / (16 + 10 * n)) ** 2) * sstep(tip, tip - 60, B.Y) * (.2 + 1.4 * n ** 2) * fall, SOUL))
        if glow * out > .02:                                                  # it goes out in five straight lines
            for k in range(5):
                a = -math.pi / 2 + TAU * k / 5
                g = smooth(prog(t, .40, .70))
                d = np.array([math.cos(a), math.sin(a)])
                p0 = np.array([0, -168]) + d * (10 + 110 * g)
                blade(B, p0, p0 + d * 74 * (.4 + g), 5, glow * out * g * 1.5, t, SOUL, 3 + k)
        col = np.exp(-(L.X / (12 + 5 * glow)) ** 2) * sstep(6, -10, L.Y) * np.clip((L.Y + 270) / 170, 0, 1)
        n = sample('ridge', L.X / 60, L.Y / 200 + t * 2, 4)
        L.add(heat(col * (.05 + .55 * n ** 2) * glow * (1 - prog(t, .60, .80)), SOUL))
        flare(L, 0, -183 if fall >= 1 else tip - 197, 120, 1.25 * hit + 1.0 * glow * out, SOUL, (0, math.pi / 2))
        L.add(heat(np.exp(-((L.X / 40) ** 2 + (L.Y / 9) ** 2)) * 2.2 * hit, SOUL))
        kit.rocks(L, db.at(t, 0, 0, 5, fade=(.55, .78)), .5, GOLD * 1.4, (0, -4, 30), albedo=(.13, .10, .07))
        sparks(L, sp.at(t, 0, 0), SOUL, 1.9)
        for x, y, v, b, lf, s in mot:                                         # its light goes up through him
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x * (1 - .55 * z)) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.8 * math.sin(math.pi * z), SOUL))
        yield B, L


def leaf(L, x, y, s, a, turn, e, alpha=1.0):
    """a flake of gold leaf, tumbling"""
    c, q = math.cos(a), math.sin(a)
    k = max(.14, abs(turn))
    pts = [(x + (u * c - v * k * q) * s, y + (u * q + v * k * c) * s) for u, v in ((-1, -.2), (-.2, -.8), (.9, -.4), (.5, .5), (-.5, .8))]
    sl, m = pane(L, pts)
    if sl is None:
        return
    lum = .35 + .9 * max(0, turn)
    L.light[sl] *= 1 - (m * alpha)[..., None]
    L.c[sl] = L.c[sl] * (1 - (m * alpha)[..., None]) + (BRASS * lum + PALE * max(0, turn) ** 8)[None, None] * (m * alpha)[..., None]
    L.a[sl] = L.a[sl] * (1 - m * alpha) + m * alpha
    L.light[sl] += heat(m * e * (.2 + max(0, turn) ** 4), SOUL)


def blink(ts, px=1.5):
    """origin = feet: he is gone, or there: a slit of daylight and flakes of gold leaf"""
    r = random.Random(8)
    fl = [(r.uniform(-16, 16), r.uniform(-86, -4), r.uniform(-60, 60), r.uniform(-90, 10), r.uniform(1.6, 4.4), r.uniform(0, TAU), r.uniform(-14, 14), r.uniform(.2, .34)) for _ in range(44)]
    for t in ts:
        L = HD(130, 190, 65, 160, px)
        u = clamp(t / .30)
        w = 7 * (1 - out3(u)) + .5
        c = (1 - u) ** 1.2
        n = sample('ridge', L.X / 40, L.Y / 160 + t * 3, 4)
        v = np.exp(-(np.abs(L.X) / w) ** 1.5) * np.clip(1 - ((L.Y + 46) / 92) ** 2, 0, 1)
        L.add(heat(v * (1.3 + 1.6 * n) * c, SOUL))
        flare(L, 0, -46, 70, 1.2 * c, SOUL, (math.pi / 2, 0))
        z = clamp(t / .26)
        shock(L, 0, 0, 8 + 30 * out3(z), 7 * (1 - z) + 1, 1.0 * (1 - z) ** 1.3, t, SOUL, .34, 5)
        for x, y, vx, vy, s, a, sp, lf in fl:
            z = t / lf
            if z < 1:
                leaf(L, x + vx * t * (1 - .5 * z), y + vy * t + 90 * t * t, s, a + sp * t * .6, math.cos(a + sp * t), .8 * (1 - z), min(1, (1 - z) * 2))
        yield L


CUT = .46
ANG = [math.radians(-90 + 72 * k + 54) for k in range(5)]                     # the edges of a star stand at these angles
CUTN = 14


def cuts(ts, px=1.5):
    """five cuts one after the other in one strip, origin = the middle of the body; the cut lands at t = 0 of each"""
    for T in ts:
        k = min(4, int(T / CUT))
        t = T - k * CUT
        L = HD(250, 250, 125, 125, px)
        a = ANG[k]
        d = np.array([math.cos(a), math.sin(a)])
        m = np.array([-d[1], d[0]]) * 7
        run = out3(clamp((t + .012) / .05))
        c = (1 - prog(t, .02, .22)) ** 1.6
        p0, p1 = m - d * 112, m - d * 112 + d * 224 * run
        blade(L, p0, p1, 17 * (.4 + .6 * c), 1.05 * c, t, SOUL, 4 + k, body=INK * .5, ragged=3)
        scar = clamp(t / .05) * (1 - smooth(prog(t, .24, CUT)))               # what stays: one edge of the star
        w = 1 - .8 * prog(t, .1, CUT)
        blade(L, m - d * 96, m + d * 96, 4.2 * w, 1.15 * scar, t * .4, SOUL, 9 + k, ragged=1.2)
        hit = math.exp(-(t / .045) ** 2)
        rays(L, 0, 0, 84, 1.0 * hit, t, SOUL, 5 + k, inner=.16)
        flare(L, *(m * .6), 92, 1.7 * hit, SOUL, (a, a + math.pi / 2))
        sp = Spray(44, 20 + k, (90, 420), (.12, .34), a=(a - .5, a + .5), born=(0, .02), grav=120, flat=1)
        sparks(L, sp.at(t), SOUL, 2.0)
        yield L


def judgement(ts, px=1.5):
    """origin = the target's feet, t = 0 on the last hit: the sword is through"""
    db = Debris(46, 7, (70, 300), (1.8, 6.4), spread=40, grav=480, born=(0, .02))
    sp = Spray(170, 9, (90, 520), (.2, .62), a=(-math.pi - .05, .1), born=(0, .05), grav=320, flat=.95, spread=(22, 4))
    r = random.Random(12)
    fl = [(r.uniform(-30, 30), r.uniform(-230, -20), r.uniform(-70, 70), r.uniform(-60, 20), r.uniform(1.8, 4.8), r.uniform(0, TAU), r.uniform(-12, 12), r.uniform(.40, .62), r.uniform(.3, .5)) for _ in range(90)]
    for t in ts:
        B, L = HD(340, 370, 170, 304, px), HD(340, 370, 170, 304, px)
        hit = math.exp(-(t / .06) ** 2)
        gone = smooth(prog(t, .40, .82))
        out = 1 - gone
        tip = 16 - 90 * (1 - clamp((t + .022) / .03))
        z = clamp(t / .5)
        rays(B, 0, -40, 250, 1.3 * hit + .34 * out, t * .5, SOUL, 6, inner=.12, n=1.3)
        B.add((np.exp(-((B.X / 90) ** 2 + ((B.Y + 80) / 120) ** 2)) * (.26 * out + .5 * hit))[..., None] * GOLD)
        cracks(B, 0, 2, 108, out3(clamp(t / .10)), 1.2 * out, SOUL, 9, 12, dark=out)
        star5(B, 0, 0, 104, clamp(t / .10), 1.3 * out, t)
        shock(B, 0, 0, 22 + 132 * out3(z), 22 * (1 - z) + 2, 1.9 * (1 - z) ** 1.4, t, SOUL, .34, 3)
        greatsword(L, 0, tip, .44, 1.5 + 1.2 * hit, 1.2, 1, gone, floor=5, key=(0, -20))
        n = sample('ridge', L.X / 50, L.Y / 240 - t * 3, 5)
        L.add(heat(np.exp(-(np.abs(L.X) / (22 + 12 * n)) ** 2) * sstep(10, -30, L.Y) * np.clip((L.Y + 300) / 120, 0, 1) * (.2 + 1.5 * n ** 2) * 1.2 * math.exp(-(t / .11) ** 2), SOUL))
        L.add(heat(np.exp(-((L.X / 60) ** 2 + (L.Y / 14) ** 2)) * 3.0 * hit, SOUL))
        flare(L, 0, -48, 190, 1.9 * hit, SOUL, (0, math.pi / 2))
        flare(L, 0, tip - LONG * .44 + HILT * .44, 90, .8 * out, SOUL, (0, math.pi / 2))
        kit.rocks(L, db.at(t, 0, 0, 8, fade=(.6, .9)), .5, GOLD * 1.5, (0, -6, 30), albedo=(.13, .10, .07))
        sparks(L, sp.at(t, 0, -2), SOUL, 2.2)
        for x, y, vx, vy, s, a, s2, b, lf in fl:                              # it ends as gold leaf in the wind
            q = (t - b) / lf
            if 0 < q < 1:
                leaf(L, x * .8 + vx * q * lf, y + vy * q * lf + 60 * (q * lf) ** 2, s, a + s2 * t * .5, math.cos(a + s2 * t), .9 * (1 - q), min(1, (1 - q) * 2.2, q * 8))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'aren-ult-oath': dict(fn=oath, ts=S(0, 25 * F), ms=1000 / 30, split=True),
    'aren-ult-blink': dict(fn=blink, ts=S(0, 10 * F), ms=1000 / 30),
    'aren-ult-cuts': dict(fn=cuts, ts=S(0, 5 * CUT, CUT / CUTN), ms=CUT / CUTN * 1000),
    'aren-ult-judgement': dict(fn=judgement, ts=S(0, 29 * F), ms=1000 / 30, split=True),
}
