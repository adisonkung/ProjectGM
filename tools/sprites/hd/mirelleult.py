"""Mirelle Ultimate Winterglass Field — one snowflake of glass, twice as tall as a man, grows out of the ice and turns behind the
field like a rose window; the ground is a frozen mirror with the same flower cut into it, and a crown of ice stands round it. When the
field ends the flake cracks and comes down in pieces."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Spray, clamp, flare, from_height, heat, hexc, out3, prog, rays, relit, sample, shock, smooth, sparks, sstep)
from mirelle2 import COLD, FROST, ICE, NAVY
from sketch import crystal

F = 1 / 30
FLAT = .34
LOOP = 2.4                                                                    # s; the flake turns by one arm in it
RISE = .8
TURN = TAU / 6 * ((6 - RISE) / LOOP % 1)                                       # how the flake stands when the six seconds are over
BOX = (350, 320, 175, 250)
MID, RAD = -112, 88                                                          # the flake: height of its middle, reach of an arm
RIM = 126                                                                    # the crown on the ground
GLASS = (hexc('0d3f86') * .8, hexc('63c3f4') * .85, hexc('f2fcff'))


class HD(kit.HD):
    burn = (.09, .12, .14)


_FLAKE = None


def flake():
    """a stellar crystal of plate glass, exactly six-fold: normals, silhouette, (edges, ribs, distance from the middle). 720 x 720"""
    global _FLAKE
    if _FLAKE is None:
        S = 720
        c, R = S / 2, S / 2 - 8
        m = np.zeros((S, S), np.uint8)
        rib = np.zeros((S, S), np.uint8)
        hollow = np.zeros((S, S), np.uint8)
        P = lambda pts: np.round((np.asarray(pts) + c) * 16).astype(np.int32)
        for i in range(6):
            a = TAU * i / 6 - math.pi / 2
            u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            bar = lambda p, q, w0, w1, point: np.array([p + n0 * w0, q + n0 * w1, q + d0 * point, q - n0 * w1, p - n0 * w0])
            d0, n0 = u, v
            cv2.fillPoly(m, [P(bar(u * 0, u * R * .90, 13, 8, R * .10))], 255, cv2.LINE_AA, 4)
            for f, ln, w in ((.40, .30, 9), (.58, .36, 8), (.75, .22, 6.5)):
                for s in (1, -1):
                    b = u * math.cos(math.pi / 3) + v * s * math.sin(math.pi / 3)
                    d0, n0 = b, np.array([-b[1], b[0]])
                    p = u * R * f
                    cv2.fillPoly(m, [P(bar(p, p + b * R * ln * .82, w, w * .72, R * ln * .18))], 255, cv2.LINE_AA, 4)
                    cv2.line(rib, tuple(P(p)), tuple(P(p + b * R * ln * .9)), 255, 3, cv2.LINE_AA, 4)
                    if f == .58:                                              # a small fork at the end
                        for z in (.55,):
                            for s2 in (1, -1):
                                b2 = b * math.cos(math.pi / 3) + n0 * s2 * math.sin(math.pi / 3)
                                q = p + b * R * ln * z
                                n1 = np.array([-b2[1], b2[0]])
                                cv2.fillPoly(m, [P(np.array([q + n1 * 5, q + b2 * R * .07 + n1 * 3.4, q + b2 * R * .10, q + b2 * R * .07 - n1 * 3.4, q - n1 * 5]))], 255, cv2.LINE_AA, 4)
            cv2.line(rib, tuple(P(u * 0)), tuple(P(u * R * .96)), 255, 4, cv2.LINE_AA, 4)
            w = u * R * .93                                                    # a lozenge on each tip
            cv2.fillPoly(m, [P([w - u * 34, w + v * 17, w + u * 26, w - v * 17])], 255, cv2.LINE_AA, 4)
        hexa = lambda r, o=0: P([(math.cos(TAU * k / 6 + o) * r, math.sin(TAU * k / 6 + o) * r) for k in range(6)])
        cv2.fillPoly(m, [hexa(R * .31)], 255, cv2.LINE_AA, 4)                  # the plate in the middle
        for i in range(6):
            a = TAU * (i + .5) / 6 - math.pi / 2
            q = np.array([math.cos(a), math.sin(a)]) * R * .195
            u2, v2 = q / np.hypot(*q), np.array([-q[1], q[0]]) / np.hypot(*q)
            cv2.fillPoly(hollow, [P([q + u2 * 17, q + v2 * 15, q - u2 * 21, q - v2 * 15])], 255, cv2.LINE_AA, 4)
        for r in (.31, .12):
            cv2.polylines(rib, [hexa(R * r - 6)], True, 230, 3, cv2.LINE_AA, 4)
        A = np.clip(m.astype(np.float32) - hollow, 0, 255) / 255
        d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5)
        h = np.minimum(d, 9) * 1.0 + cv2.GaussianBlur(rib.astype(np.float32) / 255, (0, 0), 2.2) * 4
        y, x = np.mgrid[0:S, 0:S].astype(np.float32) - c
        _FLAKE = from_height(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.2)), A, np.dstack([np.exp(-((d - 2.0) / 2.2) ** 2) * A, rib / 255 * A, np.hypot(x, y) / R]).astype(np.float32)
    return _FLAKE


def snowflake(L, x, y, r, rot, t, e, grown=1.0, sq=1.0, alpha=1.0, mask=None, sweep=None):
    """grown = how far it has crystallised from the middle; sweep = where a band of light stands (-1..1)"""
    if r < 3 or alpha <= .02:
        return
    N, A, M = flake()
    k = r / (A.shape[0] / 2 - 8)

    def shade(n, X, Y, m):
        lam = np.clip(-.50 * n[..., 0] + .66 * n[..., 2] + .32, 0, 1)
        low = np.clip(.5 * n[..., 0] - .7 * n[..., 2], 0, 1)
        dx, dy = (X - x) / (r * sq), (Y - y) / r
        v = sample('cloud', dx * .23 + .4, dy * .23 + .2, 5)
        g = sstep(grown + .02, grown - .10, m[..., 2])
        band = np.exp(-(((dx * .8 + dy * .6) - (sweep if sweep is not None else 9)) / .16) ** 2)
        c = GLASS[0] * (.55 + .7 * v)[..., None] + GLASS[1] * (lam ** 1.3 * .95)[..., None] + GLASS[2] * (lam ** 7 * 1.0)[..., None] + GLASS[1] * (low ** 3 * .5)[..., None]
        front = np.exp(-((m[..., 2] - grown) / .05) ** 2) * (grown < 1.03)
        return c.astype(np.float32), heat((m[..., 0] * (.42 + .5 * lam) + m[..., 1] * .26 + np.exp(-(m[..., 2] / .13) ** 2) * 1.1 + band * (.35 + 1.2 * lam ** 3) + front * 1.2) * e * g, COLD)

    def msk(X, Y):
        q = np.hypot((X - x) / (r * sq), (Y - y) / r)
        a = sstep(grown + .04, grown - .02, q)
        return a if mask is None else a * mask(X, Y)
    relit(L, N, A, x, y, k, rot, shade, alpha, sx=sq, mask=msk, extra=M) if sq > .97 else relit(L, N, A, x, y, k, rot, shade, alpha, mask=msk, extra=M)


def mirror(L, r, t, e, alpha=1.0, rot=0.0, u=0.0, broken=0.0):
    """the frozen floor, a flower cut into it; u = place in the loop 0..1"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    lim = r * (1 + .07 * (sample('cloud', th * 3, np.float32(.3), 5) - .5) + .05 * np.abs(np.mod(th * 12, 1) - .5))
    m = np.clip((lim - rho) / 4, 0, 1) * alpha
    n = sample('cloud', X / 220, Y / 220, 3)
    v = sample('ridge', X / 260 + .2, Y / 260, 6)
    refl = np.exp(-((X * .5 + Y - 60 * math.sin(TAU * u)) / 46) ** 2) * .5 + np.exp(-((X * .5 + Y + 78) / 22) ** 2) * .3
    L.cover(m * .90, NAVY * (.30 + .30 * n)[..., None] + ICE * (.14 + .34 * refl + .16 * (rho / max(r, 1)) ** 3)[..., None])
    k = math.pi / 3
    a = np.mod(th * TAU - rot + k / 2, k) - k / 2                             # one arm of the flower, six times
    px, py = rho * np.cos(a), np.abs(rho * np.sin(a))
    ln = lambda d, w: np.exp(-(d / w) ** 2)
    g = ln(py, 1.3) * (px < r * .84)
    for f, q in ((.34, .22), (.52, .28), (.70, .16)):
        s = py / math.sin(math.pi / 3)
        g = np.maximum(g, ln((px - r * f - s * math.cos(math.pi / 3)) * .87, 1.2) * (s < r * q))
    g = np.maximum(g, ln(px - r * .26, 1.2) * (py < r * .15))
    ring = ln(rho - r * .90, 1.4) + ln(rho - r * .95, .8) * .6
    br = 0
    if broken > 0:
        br = np.clip(sample('ridge', X / 150, Y / 150, 9) - .60, 0, 1) * 2.4 * broken
    L.add(heat(((g * .95 + ring * .8) * (.55 + .5 * np.cos(TAU * (u - rho / r)) ** 2) + np.clip(v - .72, 0, 1) * .9 + np.exp(-((rho - lim + 2) / 2.2) ** 2) * .6 + br) * m * e, COLD))


_r = random.Random(11)
CROWN = []
for _i in range(34):
    _a = TAU * _i / 34 + _r.uniform(-.06, .06)
    _s = math.sin(_a)
    CROWN.append((_a, _r.uniform(.94, 1.05), (_r.uniform(26, 58) if _s < -.15 else _r.uniform(9, 22)) * (1.25 if _i % 5 == 0 else 1), _r.uniform(3.6, 7.0), _r.uniform(-.22, .22), _i))


def crown(L, r, grow, t, front, e, gone=0.0, alpha=1.0):
    """teeth of ice along the rim; grow(i) 0..1"""
    for a, k, h, w, lean, i in sorted(CROWN, key=lambda q: math.sin(q[0])):
        s = math.sin(a)
        if (s > 0) != front:
            continue
        g = grow(i, a)
        if g <= .02:
            continue
        x, y = math.cos(a) * r * k, s * r * k * FLAT
        out = math.cos(a) * .42 + lean
        for q, (dh, dw, dl) in enumerate(((.62, .8, -.34), (.55, .75, .36), (1, 1, 0))):
            crystal(L, (x + (q - .5) * w * .5 * (q < 2), y + 1), (x + math.sin(out + dl) * h * dh * g, y - math.cos(out + dl) * h * dh * g), w * dw * (.4 + .6 * g), GLASS, COLD, t * .0, i * 3 + q, .55 * e, alpha, gone=gone)


_r = random.Random(5)
SNOW = [(_r.uniform(-150, 150), _r.uniform(0, 1), _r.randint(1, 2), _r.uniform(-14, 14), _r.uniform(.7, 1.9), _r.uniform(0, TAU), _r.random() < .45) for _ in range(120)]


def snowfall(B, L, u, e):
    """u = place in the loop: every flake falls a whole number of times"""
    for x, ph, n, sw, s, q, near in SNOW:
        z = (u * n + ph) % 1
        y = -232 + 250 * z
        X = x + sw * math.sin(TAU * u + q) + 10 * math.sin(TAU * z + q)
        A = L if near else B
        A.add(heat(np.exp(-(((A.X - X) ** 2 + (A.Y - y) ** 2) / s ** 2)) * 1.1 * math.sin(math.pi * z) ** .6 * e, COLD))


def mist(L, r, u, e, front):
    """cold air creeping over the rim, periodic in u"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    n = sample('cloud', th * 2 + u, rho / 180 - .2, 3) * .6 + sample('fine', th * 3 - u, rho / 120, 5) * .4
    m = np.exp(-((rho - r) / 26) ** 2) * sstep(.45, .8, n) * ((Y > 0) == front)
    L.cover(m * .34 * e, FROST * .75)


def field(t, u, B, L, grow=None, flake_g=1.0, e=1.0, floor=1.0, gone=0.0, alpha=1.0, rot=0.0):
    rays(B, 0, MID, 170, .26 * e * alpha * min(1, flake_g), 0, COLD, 4, inner=.34)
    B.add((np.exp(-((B.X / 120) ** 2 + ((B.Y + 70) / 84) ** 2)) * .16 * e * alpha)[..., None] * ICE)
    mirror(B, RIM * floor, t, e, alpha, rot=0, u=u, broken=gone)
    crown(B, RIM, grow or (lambda i, a: 1), t, False, e, gone, alpha)
    if flake_g > 0:
        y = MID + 3 * math.sin(TAU * u)
        q = np.abs(B.X) / (RAD * .55)                                           # it stands in the mirror as well
        B.add(heat(np.exp(-q ** 2) * np.exp(-((B.Y + 4) / 13) ** 2) * .22 * e * alpha, COLD))
        snowflake(B, 0, y, RAD, rot, t, .8 * e, flake_g, alpha=alpha, sweep=-1.5 + 3 * ((u * 2) % 1))
        flare(B, 0, y, 96, .55 * e * alpha * flake_g, COLD, (0, math.pi / 2))
    mist(B, RIM, u, alpha, False)
    crown(L, RIM, grow or (lambda i, a: 1), t, True, e, gone, alpha)
    mist(L, RIM, u, alpha, True)


def rise(ts, px=1.5):
    """origin = the middle of the field on the ground, t = 0 as it opens"""
    sp = Spray(150, 5, (80, 380), (.22, .6), a=(-math.pi, .05), born=(0, .12), grav=260, flat=.9, spread=(60, 14))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        hit = math.exp(-(t / .07) ** 2)
        full = math.exp(-((t - .52) / .07) ** 2)
        g = lambda i, a: 1 - (1 - clamp((t - .05 - .10 * ((i * 7) % 11) / 11) / .20)) ** 3
        k = smooth(clamp((t - .12) / .40))
        u = (t - RISE) / LOOP
        field(t, u % 1, B, L, g, 1.12 * k, 1 + .9 * hit + 1.1 * full, out3(clamp(t / .22)), rot=TAU / 6 * u)
        rays(B, 0, MID, 220, .9 * full, t, COLD, 6, inner=.25)
        flare(L, 0, MID, 170, 1.3 * full, COLD, (0, math.pi / 2))
        L.add(heat(np.exp(-((L.X / 70) ** 2 + (L.Y / 16) ** 2)) * 2.2 * hit, COLD))
        z = clamp(t / .5)
        shock(L, 0, 0, 24 + 124 * out3(z), 18 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, COLD, FLAT, 3)
        sparks(L, sp.at(t, 0, 0), COLD, 1.9)
        snowfall(B, L, u % 1, clamp((t - .2) / .5))
        yield B, L


def hold(ts, px=1.5):
    """as long as the field lies there. Loops"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        u = t / LOOP
        field(t, u, B, L, rot=TAU / 6 * u)
        snowfall(B, L, u, 1)
        yield B, L


def shards(seed=3):
    """the flake in pieces: a hexagonal lattice pulled about -> (centre, polygon) in units of its reach"""
    r = random.Random(seed)
    pts = [(x + (y % 2) * .5 + r.uniform(-.28, .28), y * .87 + r.uniform(-.28, .28)) for x in range(-5, 6) for y in range(-6, 7)]
    pts = np.array(pts) * .235
    sub = cv2.Subdiv2D((-400, -400, 1200, 1200))
    for p in pts:
        sub.insert((float(p[0] * 200 + 200), float(p[1] * 200 + 200)))
    f, c = sub.getVoronoiFacetList([])
    out = []
    for poly, m in zip(f, c):
        m = (np.array(m) - 200) / 200
        if np.hypot(*m) < 1.04:
            out.append((m, (poly - 200) / 200))
    return out


def shatter(ts, px=1.5):
    """origin = the middle of the field, t = 0 as it ends"""
    r = random.Random(8)
    bits = [(m, p, (m[0] * 70 + r.uniform(-34, 34), m[1] * 50 - r.uniform(20, 110)), r.uniform(-5, 5), r.uniform(0, .06)) for m, p in shards()]
    sp = Spray(190, 6, (60, 420), (.25, .7), born=(.08, .14), grav=330, flat=1, spread=(50, 50))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        gone = smooth(prog(t, .18, .78))
        crack = clamp(t / .09)
        burst = math.exp(-((t - .10) / .05) ** 2)
        B.add((np.exp(-((B.X / 120) ** 2 + ((B.Y + 80) / 90) ** 2)) * (.14 * (1 - gone) + .5 * burst))[..., None] * ICE)
        mirror(B, RIM, t, 1 + burst - .5 * gone, 1 - smooth(prog(t, .45, .82)), broken=crack)
        crown(B, RIM, lambda i, a: 1, t, False, 1 + burst, gone)
        rays(B, 0, MID, 230, 1.2 * burst, t, COLD, 5, inner=.15)
        for m, p, v, w, b in bits:
            q = max(0, t - .10 - b)
            al = 1 - smooth(prog(q, .34, .62))
            if al <= .02:
                continue
            mx, my = m[0] * math.cos(TURN) - m[1] * math.sin(TURN), m[0] * math.sin(TURN) + m[1] * math.cos(TURN)
            x, y = mx * RAD + v[0] * q * 1.5, MID + my * RAD + v[1] * q + 420 * q * q
            if y > 16 * (1 + m[1]):
                y = 16 * (1 + m[1])
            c, s = math.cos(w * q + TURN), math.sin(w * q + TURN)
            piece(L if m[0] * 7 % 1 > .5 else B, m, p, x, y, c, s, t, al, crack * math.exp(-q * 6) + .5)
        crown(L, RIM, lambda i, a: 1, t, True, 1 + burst, gone)
        flare(L, 0, MID, 190, 1.7 * burst, COLD, (0, math.pi / 2))
        z = clamp((t - .08) / .5)
        if z > 0:
            shock(L, 0, 0, 30 + 130 * out3(z), 16 * (1 - z) + 2, 1.4 * (1 - z) ** 1.4, t, COLD, FLAT, 4)
        sparks(L, sp.at(t, 0, MID), COLD, 2.0)
        yield B, L


def piece(L, m, poly, x, y, c, s, t, al, e):
    """one shard of the flake, turned and moved"""
    N, A, M = flake()
    S = A.shape[0]
    q = (poly - m) * RAD
    p = np.stack([x + q[:, 0] * c - q[:, 1] * s, y + q[:, 0] * s + q[:, 1] * c], 1).astype(np.float32)
    from sketch import pane
    sl, k = pane(L, p, 2)
    if sl is None:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = X * c + Y * s, -X * s + Y * c
    f = (S / 2 - 8)
    mx, my = ((u / RAD + m[0]) * f + S / 2).astype(np.float32), ((v / RAD + m[1]) * f + S / 2).astype(np.float32)
    a = cv2.remap(A, mx, my, cv2.INTER_LINEAR) * k * al
    n = cv2.remap(N, mx, my, cv2.INTER_LINEAR)
    g = cv2.remap(M, mx, my, cv2.INTER_LINEAR)
    lam = np.clip(-.50 * (n[..., 0] * c + n[..., 2] * s) + .66 * (n[..., 2] * c - n[..., 0] * s) + .32, 0, 1)
    b = a[..., None]
    L.light[sl] *= 1 - b
    L.c[sl] = L.c[sl] * (1 - b) + b * (GLASS[0] + GLASS[1] * (lam * .95)[..., None] + GLASS[2] * (lam ** 7)[..., None])
    L.a[sl] = L.a[sl] * (1 - a) + a
    edge = np.clip(1 - np.abs(k * 2 - 1), 0, 1)
    L.light[sl] += heat((g[..., 0] * .5 + g[..., 1] * .25 + lam ** 6 * .8 + edge * .8) * a * e, COLD)


def gather(ts, px=1.5):
    """origin = her feet, t = 0 at CHARGE_START: snow winds up her arm and becomes a small flake over her hand; it goes at 1.04"""
    GO = 1.04
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(40, 86), r.uniform(0, .85), r.uniform(.25, .45), r.uniform(.8, 1.9), r.uniform(-20, 60)) for _ in range(110)]
    for t in ts:
        L = HD(210, 260, 96, 204, px)
        k = smooth(clamp((t - .10) / .70))
        go = math.exp(-((t - GO) / .05) ** 2)
        out = 1 - smooth(prog(t, GO, GO + .22))
        x, y = 12, -112 - 6 * k - 60 * smooth(prog(t, GO - .02, GO + .2))
        rho = np.hypot(L.X, L.Y / FLAT)
        th = np.arctan2(L.Y / FLAT, L.X) / TAU
        R = 52 * out3(clamp(t / .5))
        n = sample('ridge', th * 3 + t * .2, rho / 120, 5)
        L.add(heat((np.exp(-((rho - R) / 1.8) ** 2) * (.4 + n) + (rho < R) * n ** 3 * .9) * out * .9, COLD))
        for i in range(2):                                                    # a stair of snow
            v = np.linspace(0, 1, 40)
            top = clamp(t / .55)
            a = v * TAU * 1.6 + i * math.pi - t * 7
            pts = [(math.cos(q) * (40 - 24 * w), -4 - 104 * w * top + math.sin(q) * 9, w, math.sin(q)) for q, w in zip(a, v)]
            it = [(p[0], p[1], q[0], q[1], 1.7 * (1 - p[2] * .5), (.25 + .55 * (p[3] > 0)) * out * math.sin(math.pi * min(1, p[2] + .05))) for p, q in zip(pts, pts[1:])]
            m = L.streaks(it)
            L.add(heat(m * 1.3 + L.blur(m, 2) * .9, COLD))
        rays(L, x, y, 70 + 40 * k, (.40 * k + 1.0 * go) * out, t * .6, COLD, 4, inner=.24)
        snowflake(L, x, y, 38 * (.35 + .65 * k), -t * 1.3, t, 1.0 + 1.6 * go, 1.1 * k, alpha=out, sweep=-1.4 + 2.8 * ((t * 1.4) % 1))
        flare(L, x, y, 90, (.35 * k + 1.5 * go) * out, COLD, (0, math.pi / 2))
        for a, R2, b, lf, s, dy in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                rr = R2 * (1 - z) ** 1.2
                L.add(heat(np.exp(-(((L.X - x - math.cos(a - z * 2.4) * rr) ** 2 + (L.Y - y - dy * (1 - z) - math.sin(a - z * 2.4) * rr * .8) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z) ** .6, COLD))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mirelle-ult-gather': dict(fn=gather, ts=S(0, 38 * F), ms=1000 / 30),
    'mirelle-ult-rise': dict(fn=rise, ts=S(0, RISE), ms=1000 / 30, split=True),
    'mirelle-ult-hold': dict(fn=hold, ts=[LOOP * i / 40 for i in range(40)], ms=60, split=True),
    'mirelle-ult-shatter': dict(fn=shatter, ts=S(0, 26 * F), ms=1000 / 30, split=True),
}
