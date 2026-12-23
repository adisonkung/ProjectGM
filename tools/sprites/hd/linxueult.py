"""Lin Xue Ultimate Returning Spring Rite — the pond of her S1 as wide as the team. A lotus bud as high as a house comes up out of it and
opens in three rings, one for each thing it does: the outer petals heal, the second ring washes, and when the heart lies open the light of
spring goes up and the fallen stands up in a small lotus. Then the flower goes with the wind. (draft)"""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, relit, sample, shock, silk, smooth, sparks, sstep
from linxue import DEEP, GOLD, INK, JADE, LIGHT, MINT, PALE, crane
from sketch import part, petal, petal_sprite
from extra import cover, window

F = 1 / 30
FLAT = .34
HEAL, WASH, WAKE = .46, .66, .83                                             # after VFX_SPAWN
ROSE, BLUSH, SNOW, SAP = hexc('d8407c'), hexc('ff9cc4'), hexc('fff3f6'), hexc('dfe9a4')
PETAL = (hexc('7a1c4c') * .9, ROSE * .55 + BLUSH * .75, SNOW * 1.4)
PINK = [(0, ROSE * 0), (.2, ROSE * .25), (.6, BLUSH * .7), (1.2, BLUSH * 1.6 + GOLD * .4), (2.4, PALE * 4)]
DAWN = [(0, GOLD * 0), (.12, GOLD * .10 + BLUSH * .06), (.4, GOLD * .7), (.9, GOLD * 1.5 + BLUSH * .2), (1.6, PALE * 3), (3, PALE * 7)]
SUNNY = [(0, GOLD * 0), (.12, hexc('ff7a3c') * .22), (.4, hexc('ffa04a') * .9), (.9, GOLD * 1.7), (1.6, PALE * 3), (3, PALE * 7)]
WATER = (DEEP * .55, JADE * .42 + MINT * .16, PALE * .9, LIGHT)
LOOSE = (hexc('b8325a') * .55, hexc('ff86ac') * 1.0, SNOW * 1.2)


class HD(kit.HD):
    burn = (.10, .12, .11)


def leaf(L, x, y, ln, tilt, az, e, alpha=1.0, wide=1.0, curl=0.0, seed=0):
    """one petal of the great flower, root at (x, y): tilt from upright, az round the stem (0 right, pi/2 away from us)"""
    d = np.array([math.sin(tilt) * math.cos(az), -(math.cos(tilt) * .94 + math.sin(tilt) * math.sin(az) * .34)])
    k = float(np.hypot(*d))
    if alpha <= .02 or ln < 2:
        return
    a = math.atan2(d[1], d[0])
    N, A, E = petal_sprite(4)
    see = math.cos(tilt) * math.sin(az) * -.94 + math.sin(tilt) * .34          # > 0: we look into it
    kk = max(.16, k)
    c, s = math.cos(a), math.sin(a)
    ox, oy = x + c * ln * kk / 2, y + s * ln * kk / 2
    turn = max(.42, 1 - .55 * abs(math.cos(az)) * (1 - .6 * math.sin(tilt)))

    def f(n, X, Y, q):
        u = np.clip(((X - x) * c + (Y - y) * s) / (ln * kk), 0, 1)
        v = (-(X - x) * s + (Y - y) * c) / (ln * .33 * wide)
        up = np.clip(n[..., 2] * .75 - n[..., 0] * .35 + .34, 0, 1)
        vein, rim = np.clip(np.floor(q / 2 * 15) / 15, 0, 1), np.clip(np.mod(q, 2), 0, 1)
        root, tip = 1 - sstep(.0, .30, u), sstep(.22, .92, u)
        base = (GOLD * .80 + hexc('ff8a5c') * .30) * root[..., None] + (hexc('ff9fb4') * .95) * ((1 - root) * (1 - tip))[..., None] + hexc('ee2f74') * 1.0 * tip[..., None]
        shade = .30 + .92 * up ** 1.15
        if see < 0:                                                           # its back: darker, and the light comes through
            shade = shade * .78 + .06
        col = base * shade[..., None] - (ROSE * .09) * (vein * (.2 + u))[..., None]
        col = np.maximum(col, 0) + SNOW * (np.clip(up, 0, 1) ** 8 * .42)[..., None]
        glow = np.exp(-(u / .34) ** 2) * .55 + .13 * (1 - np.abs(np.clip(v, -1, 1))) * (1 - u) + rim * .12 * u
        return col.astype(np.float32), heat(glow * e, SUNNY) + heat((rim * u * .34 + tip * .05) * e, PINK)
    h = max(8, int(84 * turn * wide))
    import cv2
    n2, a2, e2 = (cv2.resize(q, (128, h), interpolation=cv2.INTER_AREA) for q in (N, A, E))
    relit(L, n2, a2, ox, oy, ln / 128, a, f, alpha, sx=kk, extra=e2)


RINGS = ((9, 1.00, 12, 86, .0), (8, .93, 8, 58, .35), (6, .76, 5, 30, .1))    # petals, length, degrees shut and open, offset


def lotus(B, L, x, y, s, op, e, alpha=1.0, near=None):
    """the flower, root at (x, y), s = length of its longest petals; op = how far each ring is open; near = canvas of the petals this side"""
    todo = []
    for ri, ((n, ln, shut, wide, off), o) in enumerate(zip(RINGS, op)):
        for i in range(n):
            az = TAU * (i + off) / n + .17
            t = math.radians(shut + (wide - shut) * o + 5 * math.sin(i * 2.3) * o)
            ahead = math.sin(az)                                              # > 0 away from us
            todo.append((ahead * math.sin(t) + (.02 * ri if ahead < 0 else -.02 * ri) + (0 if o > .3 else (ri * .3 if ahead < 0 else -ri * .3)) * -1, az, t, ln * (1 + .05 * math.sin(i * 1.7)), ri, i))
    heart = min(op)
    done = False
    for d, az, t, ln, ri, i in sorted(todo, key=lambda q: -q[0]):
        if d < 0 and not done:
            done = True
            pod(B, x, y - s * .16, s * .20, e, alpha * heart)
        C = near if near is not None and d < -.35 else B
        leaf(C, x, y, s * ln, t, az, e * (.7 + .5 * op[ri]), alpha, 1.12 if ri < 2 else 1.0, seed=i)
    B.add(heat(np.exp(-(((B.X - x) / (s * .34)) ** 2 + ((B.Y - y + s * .40) / (s * .30)) ** 2)) * .24 * e * alpha * (.3 + .7 * max(op)), DAWN))


def pod(L, x, y, r, e, alpha):
    """the seed head and its stamens"""
    if alpha <= .02:
        return
    it = [(x + math.cos(TAU * i / 44) * r * .5, y + math.sin(TAU * i / 44) * r * .16, x + math.cos(TAU * i / 44) * r * (1.1 + .2 * (i % 3)), y - r * .5 + math.sin(TAU * i / 44) * r * .40, .9, .8) for i in range(44)]
    m = L.streaks(it)
    L.cover(m * alpha * .9, GOLD * .9)
    L.add(heat(m * .8 * e * alpha, DAWN))
    q = np.hypot((L.X - x) / r, (L.Y - y + r * .5) / (r * .42))
    top = np.clip((1 - q) * r * L.k * .5, 0, 1)
    side = np.clip((1 - np.abs(L.X - x) / (r * (.62 + .38 * np.clip((y - L.Y) / (r * .5), 0, 1)))) * r * L.k * .5, 0, 1) * (L.Y > y - r * .5) * (L.Y < y + r * .2)
    L.cover(side * alpha, hexc('a9b84a') * .75)
    L.cover(top * alpha, hexc('e6d56a') * .95)
    for i in range(9):
        a, k = TAU * i / 8, .62 if i < 8 else 0
        L.cover(np.exp(-(((L.X - x - math.cos(a) * r * k) / (r * .11)) ** 2 + ((L.Y - y + r * .5 - math.sin(a) * r * k * .42) / (r * .06)) ** 2)) * alpha * .8, hexc('6b6a1c') * .7)
    L.add(heat(top * .35 * e * alpha, DAWN))


def pads(L, items, alpha):
    """lily pads: (x, y, radius, angle of the notch)"""
    for x, y, r, a in items:
        sl = window(L, (x - r - 2, y - r * FLAT - 3), (x + r + 2, y + r * FLAT + 4))
        if sl is None or alpha <= .02 or r < 2:
            continue
        X, Y = L.X[sl] - x, (L.Y[sl] - y) / FLAT
        rho, th = np.hypot(X, Y), np.mod(np.arctan2(Y, X) - a + math.pi, TAU) - math.pi
        m = np.clip((r - rho) * L.k * .35 + .5, 0, 1) * np.clip((np.abs(th) - .22) * rho * L.k * .5, 0, 1)
        vein = np.exp(-((np.abs(np.mod(th * 9 / TAU, 1) - .5) - .5) * rho * .7) ** 2)
        rim = np.exp(-((r - rho - 1.4) / 1.3) ** 2)
        cover(L, sl, np.clip((r - np.hypot(X, Y - 5)) * L.k * .3 + .5, 0, 1) * .4 * alpha, INK * .5)
        cover(L, sl, m * alpha, (hexc('2f8f3a') * .75) * (.7 + .5 * sample('cloud', X / 50, Y / 50, 3))[..., None] + hexc('b9f08a') * (vein * .22 + rim * .40)[..., None])
        L.light[sl] += heat(rim * m * .30 * alpha, LIGHT)


def pond(L, r, t, e, alpha, rings=(), flat=FLAT):
    """still water in the grass; rings = [(when, strength)] run out over it"""
    X, Y = L.X, L.Y / flat
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    n = sample('cloud', X / 160 + .06 * math.sin(t * 2), Y / 160 - t * .08, 3)
    lim = r * (1 + .08 * (sample('cloud', th * 3, np.float32(t * .08), 5) - .5))
    m = np.clip((lim - rho) / 4, 0, 1) * alpha
    c = sample('ridge', X / 130 + t * .06, Y / 130 - t * .12 + n * .15, 4)
    sky = np.exp(-((X * .3 + Y + 40) / (r * .34)) ** 2)                       # what it mirrors
    L.cover(m * .92, INK * .35 + hexc('0a7480') * (.40 + .6 * n)[..., None] + JADE * (.14 * c)[..., None] + (MINT * .5 + BLUSH * .25) * (sky * .22)[..., None])
    w = 0
    for b, g in rings:
        z = t - b
        if z > 0:
            w = w + g * (np.exp(-((rho - z * 330) / 6) ** 2) + .5 * np.exp(-((rho - z * 330 + 22) / 4) ** 2)) * math.exp(-z * 2.6)
    L.add(heat((c ** 3 * .65 + w * 1.1) * m * e + np.exp(-((rho - lim + 2) / 2.6) ** 2) * alpha * e * (.4 + .6 * c), LIGHT))


def surf(L, R, t, h, alpha, front):
    """waves that curl over along the edge of the pond, one after another"""
    if alpha <= .02 or R < 20:
        return
    k = np.linspace(0, 1, 34)
    for i in range(18):
        az = TAU * i / 18 + .12 * math.sin(i * 2.7) + t * .22
        if (math.sin(az) > 0) != front:
            continue
        r0 = h * (.62 + .38 * math.sin(i * 1.9 + t * 6.5)) * (.75 + .25 * abs(math.cos(az)))
        d = math.copysign(max(.45, abs(math.cos(az))), math.cos(az))
        x, y = math.cos(az) * (R - 5), math.sin(az) * (R - 5) * FLAT + 3
        f = np.radians(70 + 330 * k)
        r = r0 * (1 - .62 * k ** 1.2)
        p = np.stack([x + d * np.cos(f) * r * 1.35 + d * r0 * .3 * k, y - r0 + np.sin(f) * r], 1)
        w = r0 * (.50 * np.sin(np.pi * np.clip(k * .93 + .05, 0, 1)) ** .7) + .3
        with part(L, p, r0) as C:
            if C:
                silk(C, p, w * alpha, t, WATER, i % 5 + 2, .04 + .5 * (1 - alpha), 1.25, .9)
        m = sample('cloud', L.X / 40 + i, L.Y / 30 - t, 5)
        L.cover(np.exp(-(((L.X - x) / (r0 * 1.7)) ** 2 + ((L.Y - y + 2) / (r0 * .34)) ** 2)) * sstep(.25, .7, m) * .8 * alpha, MINT * .4 + PALE * .6)


def drops(L, items, t):
    """petals on the wind"""
    for x, y, vx, vy, s, ph, w, b, lf in items:
        z = (t - b) / lf
        if 0 < z < 1:
            X, Y = x + vx * z + 9 * math.sin(ph + z * 6), y + vy * z + 6 * math.cos(ph * 2 + z * 5)
            petal(L, X, Y, s, ph + w * z, LOOSE, PINK, .30 + .70 * abs(math.cos(ph + z * 5)), 4, min(1, z * 6) * min(1, (1 - z) * 3), .35)


PADS = [(-128, 10, 23, .6), (-92, 34, 17, 2.2), (118, 20, 25, 3.6), (142, -8, 16, 5.0), (74, 44, 19, 1.4), (-150, -14, 15, 4.0), (-34, 52, 14, 2.9)]


def spring(ts, px=1.25):
    """origin = the middle of the team, t = 0 at VFX_SPAWN; the rings of the flower open with the heal, the cleanse and the revival"""
    r = random.Random(5)
    fly = [(r.uniform(-120, 120), r.uniform(-150, -20), r.uniform(-60, 130), r.uniform(-120, -20), r.uniform(12, 24), r.uniform(0, TAU), r.uniform(-4, 4), r.choice((HEAL, HEAL, WASH, WAKE, 1.30, 1.35, 1.40)) + r.uniform(0, .12), r.uniform(.55, .85)) for _ in range(64)]
    mot = [(r.uniform(-170, 170), r.uniform(-50, 40), r.uniform(50, 190), r.uniform(.2, 1.5), r.uniform(.4, .7), r.uniform(.9, 2.0), r.random() < .5) for _ in range(120)]
    sp = [Spray(70, 8 + i, (80, 380), (.25, .55), a=(-math.pi, 0), born=(b, b + .05), grav=300, flat=1, spread=(60, 8)) for i, b in enumerate((HEAL, WASH, WAKE))]
    wind = [(-.4, 1, .30), (.6, -1, .26)]
    for t in ts:
        B, L = HD(450, 390, 225, 300, px), HD(450, 390, 225, 300, px)
        out = 1 - smooth(prog(t, 1.62, 2.02))
        gone = smooth(prog(t, 1.36, 1.86))
        beat = [math.exp(-((t - b) / .07) ** 2) for b in (HEAL, WASH, WAKE)]
        op = [out3(clamp((t - b + .03) / .22)) for b in (HEAL, WASH, WAKE)]
        e = 1 + .9 * max(beat)
        R = 186 * out3(clamp(t / .34)) * (1 - .25 * smooth(prog(t, 1.6, 2.02)))
        pond(B, R, t, e, out, ((0, .8), (HEAL, 1.6), (WASH, 1.6), (WAKE, 1.8)))
        wave = (13 + 7 * math.exp(-((t - .20) / .12) ** 2) + 5 * max(beat)) * (.4 + .6 * out)
        surf(B, R, t, wave * 1.1, out * clamp((t - .06) / .1), False)
        pads(B, [(x, y, q * out3(clamp((t - .10 - .03 * i) / .22)), a) for i, (x, y, q, a) in enumerate(PADS)], out)
        up = 1 - (1 - clamp((t - .05) / .36)) ** 2.6
        x0, y0 = 0, -16
        if t > .05 and gone < 1:
            rays(B, x0, y0 - 78, 250, (.30 * up + .9 * beat[2] + .5 * beat[0] + .25 * op[2]) * (1 - gone), t * .4, DAWN, 5, inner=.24)
            sink = (1 - up) * 150
            y = y0 + sink
            C = HD(450, 390, 225, 300, px)
            lotus(C, C, x0, y, 138, op, e, 1 - gone)
            cut = np.clip((y0 + 9 - C.Y + 3 * np.sin(C.X / 9 + t * 12)) * .6, 0, 1) if up < 1 else 1.0
            a = C.a * cut
            B.light = B.light * (1 - a[..., None]) + C.light * (cut[..., None] if up < 1 else 1)
            B.c = B.c * (1 - a[..., None]) + C.c * (cut[..., None] if up < 1 else 1)
            B.a = B.a * (1 - a) + a
            shock(B, x0, y0 + 3, 60 + 22 * math.sin(t * 9), 6, .5 * (1 - gone), t, LIGHT, FLAT, 3)
        if op[2] > 0:                                                         # the light of spring goes up from the heart
            q = op[2] * (1 - smooth(prog(t, 1.30, 1.75)))
            w = 15 + 13 * np.clip((y0 - 60 - B.Y) / 200, 0, 1)
            n = sample('ridge', B.X / 60, B.Y / 200 + t * 1.6, 4)
            B.add(heat(np.exp(-((B.X - x0) / w) ** 2) * (B.Y < y0 - 40) * np.clip((y0 - 40 - B.Y) / 22, 0, 1) * (.35 + 1.0 * n) * q, DAWN))
            flare(L, x0, y0 - 60, 210, 1.6 * beat[2] + .3 * q, DAWN, (0, math.pi / 2))
        for k, (ph, dirn, s0) in enumerate(wind):                             # two paper cranes leave the flower
            u = clamp((t - WAKE + .02 - .07 * k) / .95)
            if 0 < u < 1:
                a = ph + dirn * u * 3.6
                X, Y = math.sin(a) * (30 + 150 * u), y0 - 84 - 130 * u + 18 * math.cos(a)
                al = min(1, u * 7) * min(1, (1 - u) * 4)
                crane(L, X, Y, 26 + 6 * u, (0 if math.cos(a) * dirn > 0 else math.pi) + .5 * math.sin(a), .5 + .75 * math.sin(t * 13 + k), .15, al, .9)
        for i, (b, g) in enumerate(zip((HEAL, WASH, WAKE), (DAWN, LIGHT, DAWN))):   # each ring gives a wave over the water
            z = clamp((t - b) / .42)
            if z > 0:
                shock(L if i else B, 0, 0, 40 + 160 * out3(z), 26 * (1 - z) + 3, 1.5 * (1 - z) ** 1.5, t, g, FLAT, 3 + i)
            sparks(L, sp[i].at(t, x0, y0 - 60), g, 1.8)
        surf(L, R, t, wave * .8, out * clamp((t - .06) / .1), True)
        n = sample('cloud', L.X / 170 - t * .15, L.Y / 60, 4)
        L.cover(np.exp(-((L.Y - R * FLAT + 6) / 9) ** 2) * np.clip(1 - (L.X / max(R * .9, 1)) ** 4, 0, 1) * sstep(.4, .85, n) * .34 * out, MINT * .5 + PALE * .3)
        for x, y, v, b, lf, s, near in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                C = L if near else B
                C.add(heat(np.exp(-(((C.X - x) ** 2 + (C.Y - y + v * z) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z) ** .7, DAWN if near else LIGHT))
        drops(L, fly, t)
        yield B, L


GO = .77


def gather(ts, px=1.5):
    """origin = her feet, t = 0 at CHARGE_START: water wells up round her and lifts a bud over the staff; at .77 it goes down into the pond"""
    r = random.Random(3)
    come = [(r.uniform(0, TAU), r.uniform(60, 104), r.uniform(0, .45), r.uniform(.3, .5), r.uniform(9, 17), r.uniform(0, TAU)) for _ in range(26)]
    sp = Spray(70, 5, (60, 280), (.2, .5), a=(-math.pi, 0), born=(GO + .10, GO + .14), grav=420, flat=1, spread=(14, 3))
    for t in ts:
        B, L = HD(240, 300, 120, 246, px), HD(240, 300, 120, 246, px)
        k = smooth(clamp(t / .5))
        out = 1 - smooth(prog(t, GO + .16, GO + .42))
        pond(B, 74 * out3(clamp(t / .4)) * (1 + .35 * smooth(prog(t, GO + .08, GO + .4))), t, 1, out, ((.0, .8), (.35, .7), (GO + .10, 2.0)))
        pads(B, [(x * .52, y * .62, q * .62 * out3(clamp((t - .1 - .03 * i) / .2)), a) for i, (x, y, q, a) in enumerate(PADS[:5])], out)
        for i in range(3):                                                    # ropes of water climb round her
            v = np.linspace(0, 1, 40)
            a = v * TAU * 1.1 + TAU * i / 3 - t * 5
            top = clamp(t / .45)
            rr = 50 * (1 - .62 * v ** 1.3)
            p = np.stack([np.cos(a) * rr, -4 - 116 * v * top + np.sin(a) * rr * FLAT], 1)
            w = 4.6 * np.sin(np.pi * np.clip(v * .94 + .04, 0, 1)) ** .8 * (1 - smooth(prog(t, GO - .02, GO + .12)))
            for C, sel in ((B, np.sin(a) <= .05), (L, np.sin(a) > -.05)):
                j = 0
                while j < 40:
                    if not sel[j]:
                        j += 1
                        continue
                    q = j
                    while q + 1 < 40 and sel[q + 1]:
                        q += 1
                    if q - j > 3 and w[j:q + 1].max() > .4:
                        with part(C, p[j:q + 1], 10) as D:
                            if D:
                                silk(D, p[j:q + 1], w[j:q + 1], t, WATER, i + 2, .05, 1.1, .9)
                    j = q + 1
        d = clamp((t - GO) / .13)
        y = -112 - 10 * k + 118 * d ** 1.7
        s = 46 * (.25 + .75 * k) * (1 - .3 * d)
        a = smooth(clamp(t / .15)) * (1 - smooth(prog(t, GO + .10, GO + .14)))
        e = .8 + .6 * k + .8 * math.exp(-((t - GO) / .06) ** 2)
        rays(L, 0, y - s * .45, 84, .50 * k * a, t * .5, DAWN, 4, inner=.3)
        lotus(L, L, 0, y, s, (.34 * k, .10 * k, 0), e, a)
        flare(L, 0, y - s * .5, 90, .55 * e * a * k, DAWN, (0, math.pi / 2))
        for a0, R2, b, lf, sz, ph in come:
            z = (t - b) / lf
            if 0 < z < 1 and t < GO:
                q = R2 * (1 - z) ** 1.1
                petal(L if math.sin(a0) > 0 else B, math.cos(a0 + z * 2.2) * q, -10 - 104 * z + math.sin(a0 + z * 2.2) * q * .4, sz, ph + z * 5, LOOSE, PINK, .3 + .7 * abs(math.cos(ph + z * 5)), 4, min(1, z * 5) * min(1, (1 - z) * 4), .4)
        z = clamp((t - GO - .10) / .3)
        if z > 0:
            shock(L, 0, 0, 10 + 78 * out3(z), 12 * (1 - z) + 2, 1.7 * (1 - z) ** 1.3, t, LIGHT, FLAT, 3)
            sparks(L, sp.at(t, 0, -2), LIGHT, 1.9)
        yield B, L


def wake(ts, px=1.5):
    """origin = the feet of the fallen, t = 0 as the heart opens; they stand up at .067"""
    r = random.Random(9)
    mot = [(r.uniform(-34, 34), r.uniform(-10, 8), r.uniform(60, 190), r.uniform(0, .5), r.uniform(.3, .55), r.uniform(.8, 1.8)) for _ in range(60)]
    fly = [(r.uniform(-30, 30), r.uniform(-60, 0), r.uniform(-50, 50), r.uniform(-110, -30), r.uniform(9, 16), r.uniform(0, TAU), r.uniform(-4, 4), r.uniform(.05, .45), r.uniform(.4, .6)) for _ in range(18)]
    for t in ts:
        B, L = HD(210, 280, 105, 228, px), HD(210, 280, 105, 228, px)
        out = 1 - smooth(prog(t, .62, .95))
        pond(B, 66 * out3(clamp(t / .16)), t, 1.1, out, ((0, 1.6), (.12, 1.2), (.3, .8)))
        o = out3(clamp((t + .02) / .26))
        for front in (False, True):                                          # a lotus they stand in: far petals behind, near ones low before them
            D = L if front else B
            for i in range(9):
                az = TAU * i / 9 + .17
                if (math.sin(az) < -.05) == front:
                    leaf(D, math.cos(az) * 9, 3 - math.sin(az) * 4, 60 * (1 if not front else .92), math.radians(20 + 66 * o), az, 1.1, out, 1.1)
        w = 25
        n = sample('ridge', B.X / 50, B.Y / 180 + t * 1.8, 4)
        q = clamp((t + .02) / .08) * (1 - smooth(prog(t, .40, .85)))
        B.add(heat(np.exp(-(np.abs(B.X) / w) ** 2.4) * (B.Y < 4) * (.30 + 1.0 * n) * q * np.clip(1.15 + B.Y / 230, 0, 1), DAWN))
        flare(B, 0, -46, 150, 1.5 * math.exp(-((t - .067) / .06) ** 2), DAWN, (math.pi / 2, 0))
        z = clamp(t / .4)
        shock(L, 0, 0, 12 + 70 * out3(z), 12 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t, DAWN, FLAT, 5)
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .7, DAWN))
        drops(L, fly, t)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'linxue-ult-gather': dict(fn=gather, ts=S(0, 36 * F), ms=1000 / 30, split=True),
    'linxue-ult-spring': dict(fn=spring, ts=S(0, 62 * F), ms=1000 / 30, split=True),
    'linxue-ult-wake': dict(fn=wake, ts=S(0, 29 * F), ms=1000 / 30, split=True),
}
