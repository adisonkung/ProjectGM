"""Mordrienne S2 Cinderbind Hex — the ground under the enemies opens an eye. Its lids are black stone; the emerald iris looks from one
to the other while she works, then widens, and when she strikes again the eye burns up through them and shuts in ash.
Draft: lids and iris drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import candle, crystal

INK, MOSS, JADE, VENOM, PALE = hexc('050a08'), hexc('0c3324'), hexc('12b56e'), hexc('8dffb4'), hexc('f3fff4')
HEX = [(0, MOSS * 0), (.12, MOSS * 1.1), (.4, JADE * .8), (.8, JADE * 1.4 + VENOM * .15), (1.4, VENOM * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
SLATE = (INK * 1.0, hexc('26332e') * .9, VENOM * .35)
F = 1 / 30
RX, RY = 90, 43                                                              # the 2 x 2 on the ground
SNAP = .87                                                                   # her second strike, after the first


class HD(kit.HD):
    burn = (.10, .10, .10)


def eye(L, t, look, pupil, open_, e, crumble):
    """one eye as wide as the area. look = where it looks -1..1, pupil = 0 slit .. 1 wide, open_ 0..1"""
    X, Y = L.X / RX, L.Y / RY
    n = sample('fine', L.X / 190 + .3, L.Y / 110, 5)
    # the stone round it: a broken hexagon of plates
    th = np.arctan2(Y, X)
    hexr = np.cos(math.pi / 6) / np.cos(np.mod(th + math.pi / 6, math.pi / 3) - math.pi / 6)
    rho = np.hypot(X, Y)
    out = sstep(0, -.05, rho - hexr * 1.13 + .10 * (n - .5))
    lid = open_ * .80 * np.clip(1 - np.abs(X / .93) ** 2.1, 0, 1) ** .72          # half opening
    up, dn = lid * 1.02, lid * .92
    inside = sstep(-.012, .03, up + Y) * sstep(-.012, .03, dn - Y) * (np.abs(X) < .93)
    keep = 1.0 if crumble <= 0 else sstep(crumble * 1.2 - .12, crumble * 1.2 + .05, n)
    body = out * (1 - inside) * keep
    d = np.minimum(np.abs(up + Y), np.abs(dn - Y))                          # distance from the lid's edge: it is thick and catches light
    plate = np.cos(th * 6) * .5 + .5
    seam = np.exp(-((np.mod(th / TAU * 6 + .5, 1) - .5) / .012) ** 2) * (rho > .30)
    fold = .5 + .5 * np.cos((np.abs(Y) - lid) * 34) * np.exp(-(np.abs(Y) - lid) * 5)
    tone = .30 + .55 * n + .45 * fold * (np.abs(Y) > lid) - .25 * plate + .30 * (Y < 0)
    L.cover(body, INK * .8 + hexc('2c3a34') * np.clip(tone, 0, 1.4)[..., None] ** 1.5 * .85, .96)
    crack = np.clip(sample('ridge', L.X / 170, L.Y / 80, 9) - .70, 0, 1) * 3.0
    L.add(heat((body * (crack * .55 + seam * .55) + np.exp(-((rho - hexr * 1.06) / .012) ** 2) * keep * .55 * out) * e * (.35 + .65 * open_ + .5 * crumble), HEX))
    if open_ <= .02:
        L.add(heat(np.exp(-(Y / .035) ** 2) * (np.abs(X) < .86) * e * .9 * keep, HEX))
        return
    # the ball of the eye
    ball = np.clip(1 - (X / .95) ** 2 - (Y / 1.0) ** 2, 0, 1) ** .5
    shade = np.clip(.25 + .8 * ball, 0, 1) * sstep(0, .30, d / (lid + .05) * lid + .02)
    vein = np.clip(sample('ridge', L.X / 120, L.Y / 70, 12) - .58, 0, 1) * 2.4 * sstep(.25, .9, np.abs(X - look * .30))
    L.cover(inside, INK * 1.2 + MOSS * (.40 * shade + .5 * vein * shade)[..., None])
    cx, cy = look * 27, -1.5
    R = 34.5
    x, y = L.X - cx, L.Y - cy
    r, a = np.hypot(x, y), np.arctan2(y, x)
    ir = sstep(R + .8, R - .8, r) * inside
    q = r / R
    fib = sample('ridge', a / TAU * 3, q * .16 + 0 * a, 14)
    fib2 = sample('fine', a / TAU * 5, q * .10, 15)
    slit = 3.0 + 14 * pupil
    hh = 30.0
    pp = np.clip(1 - (y / hh) ** 2, 0, 1) ** .8 * slit                          # vertical slit
    pu = sstep(.8, -.8, np.abs(x) - pp) * ir
    col = MOSS * (.7 + 1.6 * fib2)[..., None] + JADE * (.75 * fib ** 1.5 * (1.15 - .7 * q))[..., None]
    L.cover(ir, col * (.45 + .75 * shade)[..., None])
    g = ir * (1 - pu)
    en = fib ** 2 * 1.5 * (1.2 - q) + np.exp(-((np.abs(x) - pp) / 2.0) ** 2) * (np.abs(y) < hh) * 1.0 + np.exp(-((q - .93) / .05) ** 2) * .55 + .16
    L.add(heat(g * en * e, HEX))
    L.cover(pu, INK * .5, .98)
    L.add(heat(pu * np.exp(-((x / (slit * .5)) ** 2 + (y / 22) ** 2)) * max(0, e - 1.0) * 1.2, HEX))
    glint = np.exp(-(((x + 11) / 6.0) ** 2 + ((y + 13) / 3.4) ** 2)) * 1.6 + np.exp(-(((x - 12) / 3.0) ** 2 + ((y - 14) / 1.8) ** 2)) * .6
    L.add(heat(glint * ir * min(1, e), HEX))
    L.add(heat(np.exp(-(d / .022) ** 2) * (np.abs(X) < .92) * e * .75 * keep * (np.abs(Y) < lid * 1.1 + .03), HEX))


def watch(ts, px=2.0):
    """origin = the middle of the area on the ground; t = 0 on her first strike, SNAP on the second, the hit .10 later"""
    r = random.Random(6)
    mot = [(r.uniform(-84, 84), r.uniform(-34, 34), r.uniform(20, 70), r.uniform(.1, 1.0), r.uniform(.3, .55), r.uniform(.6, 1.6)) for _ in range(40)]
    for t in ts:
        L = HD(250, 150, 125, 92, px)
        op = smooth(clamp((t - .06) / .16)) * (1 - .10 * math.sin(clamp((t - .30) / .08) * math.pi)) * (1 + .22 * smooth(prog(t, SNAP - .05, SNAP + .05)))
        shut = smooth(prog(t, SNAP + .26, SNAP + .36))
        op *= 1 - shut
        look = -.85 * smooth(prog(t, .22, .30)) + 1.75 * smooth(prog(t, .42, .50)) - .90 * smooth(prog(t, .64, .72))
        pu = .10 + .10 * math.sin(t * 13) * (t < .6) + .85 * smooth(prog(t, .66, .84)) - .95 * smooth(prog(t, SNAP + .02, SNAP + .10))
        hit = math.exp(-((t - SNAP - .08) / .05) ** 2)
        e = (.55 + .45 * clamp(t / .2) + .5 * smooth(prog(t, .66, .86)) + 1.3 * hit) * (1 - .75 * shut)
        crumble = smooth(prog(t, SNAP + .34, SNAP + .66))
        born = smooth(clamp(t / .09))
        g = np.exp(-(((L.X / RX) ** 2 + (L.Y / RY) ** 2)) * .9)
        L.add((g * .22 * e * born * (1 - crumble))[..., None] * JADE)
        z = clamp(t / .30)
        shock(L, 0, 0, 40 + 66 * out3(z), 14 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, HEX, RY / RX, 3)
        eye(L, t, look, clamp(pu), op, e * born, max(crumble, 1 - born))
        if t > SNAP:
            zz = clamp((t - SNAP - .06) / .34)
            shock(L, 0, 0, 40 + 84 * out3(zz), 18 * (1 - zz) + 1.5, 1.7 * (1 - zz) ** 1.3 * (zz > 0), t, HEX, RY / RX, 4)
        for x, y, v, b, lf, s in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * q) ** 2) / (.95 * s) ** 2)) * 1.4 * math.sin(math.pi * q), HEX))
        yield L


def burn(ts, px=2.0):
    """origin = the middle of the area; t = 0 on her second strike, the hit at .10. the gaze stands up out of the pupil, the rim takes fire"""
    r = random.Random(4)
    sh = [(TAU * i / 18 + r.uniform(-.2, .2), r.uniform(60, 230), r.uniform(150, 420), r.uniform(8, 20), r.uniform(3, 6.5), r.uniform(0, TAU), r.uniform(-9, 9), r.uniform(.34, .58), i) for i in range(18)]
    rim = [(TAU * i / 30 + r.uniform(-.07, .07), r.uniform(26, 62), r.uniform(0, .05), r.uniform(0, 9)) for i in range(30)]
    sp = Spray(140, 6, (80, 420), (.2, .5), a=(-math.pi, 0), born=(.07, .13), grav=330, flat=1, spread=(60, 14))
    up = Spray(90, 8, (120, 520), (.18, .42), a=(-math.pi * .62, -math.pi * .38), born=(.06, .34), grav=-40, flat=1, spread=(16, 6))
    for t in ts:
        B, L = HD(270, 270, 135, 216, px), HD(270, 270, 135, 216, px)
        hit = math.exp(-((t - .10) / .045) ** 2)
        k = clamp((t - .05) / .05) * (1 - smooth(prog(t, .30, .50)))
        w = 6 + 25 * k ** .8
        h = out3(clamp((t - .05) / .08))
        v = -B.Y / 206
        sway = (sample('cloud', v * .25 - t * .9, np.float32(.3), 6) - .5) * 20 * np.clip(v, 0, 1)
        n = sample('ridge', (B.X + sway) / 80, B.Y / 260 + t * 2.6, 5)
        c = sample('cloud', (B.X + sway) / 110 + .4, B.Y / 200 + t * 2.0, 7)
        q = np.abs(B.X + sway) / (w * (1.05 - .45 * np.clip(v, 0, 1)) * (.62 + .75 * c))
        m = np.exp(-(q ** 2.4)) * sstep(-.05, .02, v) * sstep(h * 1.02, h * .70, v + .22 * (c - .5)) * np.clip(1.08 - v, 0, 1) ** .5
        B.cover(np.exp(-(q / 1.35) ** 2.4) * sstep(-.05, .02, v) * sstep(h * 1.02, h * .72, v + .22 * (c - .5)) * min(1, k * 1.5), INK * .9 + MOSS * .35 * c[..., None], .78)
        B.add(heat(m * (.20 + 1.9 * n ** 1.9 + np.exp(-(q / .32) ** 2) * 1.2) * k * (1 + .6 * hit), HEX))
        rays(B, 0, -8, 150, .9 * hit, t, HEX, 4, inner=.14)
        for a, fh, b, sd in sorted(rim, key=lambda z: math.sin(z[0])):          # fire along the lids
            f = out3(clamp((t - .07 - b) / .08)) * (1 - smooth(prog(t, .30 + b * 2, .62 + b * 2)))
            if f > .02:
                x = math.cos(a) * RX * .92
                y = math.copysign(abs(math.sin(a)) ** 1.2, math.sin(a)) * RY * .86
                C = L if math.sin(a) > .12 else B
                candle(C, x, y + 3, fh * (.30 + .70 * f) * (.62 if math.sin(a) > .12 else 1), .85 * f, t * 1.7, HEX, sd, INK)
        for a, v0, vy, s, wd, ph, om, lf, i in sorted(sh, key=lambda q: math.sin(q[0])):
            q = (t - .08) / lf
            if 0 < q < 1:
                d = t - .08
                x, y = math.cos(a) * (RX * .85 + v0 * d), math.sin(a) * (RY * .85 + v0 * .3 * d) - vy * d + 640 * d * d
                an = ph + om * d
                c = np.array([math.cos(an), math.sin(an)]) * s * .5
                crystal(L if math.sin(a) > 0 else B, (x - c[0], y - c[1]), (x + c[0], y + c[1]), wd, SLATE, HEX, t, i, .55, clamp((1 - q) * 3), .5, rough=.5)
        flare(L, 0, -10, 150, 1.1 * hit, HEX, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), HEX, 1.9)
        sparks(B, up.at(t, 0, -10), HEX, 1.9)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mordrienne-s2-eye': dict(fn=watch, ts=S(0, 47 * F), ms=1000 / 30),
    'mordrienne-s2-gaze': dict(fn=burn, ts=S(0, 23 * F), ms=1000 / 30, split=True),
}
