"""Tang Xun Ultimate Heaven-Snaring Blade Array — thirteen knives leave his sleeves and stand behind him like a halo. They ride a
tempest round the target, tied to one another by threads of light: the net of heaven. It draws in, and every knife goes home at
once."""
import math
import random

import numpy as np

import kit
from blend import lay as render
from kit import (TAU, Debris, Spray, blade, clamp, cracks, flare, heat, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)
from tangxun1 import DEEP, INK, JADE, MINT, WIND

F = 1 / 30
FLAT = .34
N = 13
GO = .882                                                                     # from CHARGE_START to the throw
HITS, SNAP = (1.302, 1.379, 1.455, 1.532), 1.724                              # after VFX_SPAWN: four cuts, then all of them


class HD(kit.HD):
    burn = (.08, .13, .11)


BOX = {'halo': (290, 270, 145, 214), 'tempest': (350, 310, 175, 252), 'snare': (410, 340, 205, 240)}
C = np.array([0., -66.])                                                       # the middle of the halo


def halo_at(t):
    k, go = smooth(clamp(t / .40)), clamp((t - GO + .10) / .16)
    spin = t * 1.1 + 2.6 * smooth(prog(t, .3, GO)) ** 2
    R = 26 + 46 * k + 6 * math.sin(t * 7)
    out = []
    for i in range(N):
        z = smooth(clamp((t - .02 - .022 * i) / .20))
        a = TAU * i / N + spin
        x, y = C + np.array([math.cos(a), math.sin(a)]) * R * z + np.array([0, 18]) * (1 - z)
        ang, al = a, z
        g = clamp((go - .35 * ((i * 5) % N) / N) / .65) if go > 0 else 0
        if g > 0:                                                             # one after the other they are gone, forward
            x, y = x + 150 * g ** 2, y - 46 * g ** 1.5
            d = math.atan2(math.sin(-.35 - a), math.cos(-.35 - a))
            ang, al = a + d * g, al * (1 - g ** 2)
        out.append((x, y, ang, al, g))
    return out, R


def storm_at(t):
    """where the thirteen ride: (x, y, depth toward us, aim, in front, how much of it is there)"""
    out = []
    for i in range(N):
        c = smooth(clamp((t - .012 * ((i * 5) % N)) / .26))
        a = TAU * i / N - 1.4 * t - 1.6 * smooth(prog(t, .3, 1.7))
        z = (.92 - .05 * (i % 3)) * (1 - .80 * smooth(prog(t, 1.0, 1.68)))
        R = 104 * (1 - .30 * smooth(prog(t, .9, 1.6)))
        x, y, d = math.cos(a) * R, math.sin(a) * R * FLAT - z * TOP, math.sin(a) * R
        snap = clamp((t - SNAP + .10) / .10) ** 2
        aim = np.array([-x, -34 - y, -d * .62])
        x, y, d = x * (1 - snap * .8), y + (-34 - y) * snap * .8, d * (1 - snap * .8)
        x, y = x * c - 170 * (1 - c), y * c + (-150 + 26 * math.sin(i * 2)) * (1 - c)
        aim = aim / np.linalg.norm(aim) * c + np.array([1, .2, 0]) * (1 - c)
        out.append((x, y, d * c, aim, math.sin(a) > 0, min(1, c * 5) * (1 - smooth(prog(t, SNAP, SNAP + .05)))))
    return out


_q = random.Random(9)
STUCK = [(TAU * i / N + _q.uniform(-.08, .08), _q.uniform(.8, 1.1)) for i in range(N)]


def knives(job, t):
    """for b_kunai.py: (x, y, depth, aim, roll, length, light, in front, seen) of every knife"""
    if job == 'halo':
        k = smooth(clamp(t / .40))
        return [(x, y, 0, (math.cos(a), math.sin(a), .25 * math.sin(t * 6 + i)), .45 * math.sin(t * 5 + i * 1.3), 50 * (.5 + .5 * al), .6 + 1.6 * k, True, al > .04) for i, (x, y, a, al, _) in enumerate(halo_at(t)[0])]
    if job == 'tempest':
        close = smooth(prog(t, 1.20, SNAP)) ** 1.4
        return [(x, y, d, aim, .9 * math.sin(t * 6 + i * 1.9), 54, 1.0 + 2.2 * close, fr, al > .04) for i, (x, y, d, aim, fr, al) in enumerate(storm_at(t))]
    out = []
    u = out3(clamp(t / .09))
    for a, k in STUCK:                                                        # they stand in the ground in a ring, still ringing
        s = math.sin(a)
        lean = -math.pi / 2 - math.cos(a) * .55 - .10 * math.sin(t * 70 + a) * math.exp(-t * 7)
        top = np.array([math.cos(lean), math.sin(lean)])
        x, y = np.array([math.cos(a) * 66 * k * u, s * 66 * k * FLAT * u]) + top * 16
        out.append((x, y, 0, (-top[0], -top[1], -.35 * s), math.cos(a * 3) * .7, 52, 1.6 * math.exp(-t * 3) + .5, s > 0, True))
    return out


def thread(L, items, e):
    """threads of light: [(x0, y0, x1, y1, energy)]"""
    if not items:
        return
    m = L.streaks([(a, b, c, d, .9, k) for a, b, c, d, k in items])
    L.cover(m * .35, INK)
    L.add(heat((m * .85 + L.blur(m, 1.6) * .35) * e, WIND))


def halo(ts, px=1.5):
    """origin = his feet, t = 0 at CHARGE_START; they are thrown at .88"""
    r = random.Random(3)
    mot = [(r.uniform(-60, 60), r.uniform(-20, 8), r.uniform(50, 150), r.uniform(0, .7), r.uniform(.25, .45), r.uniform(.8, 1.7)) for _ in range(70)]
    for t in ts:
        B, L = HD(*BOX['halo'], px), HD(*BOX['halo'], px)
        k = smooth(clamp(t / .40))
        go = clamp((t - GO + .10) / .16)
        out = 1 - smooth(prog(t, GO - .02, GO + .12))
        fl = math.exp(-((t - GO) / .045) ** 2)
        B.add((np.exp(-((B.X / 80) ** 2 + ((B.Y + 66) / 74) ** 2)) * (.12 * k + .16 * fl) * out)[..., None] * JADE)
        rays(B, *C, 150, (.22 * k + .8 * fl) * out, t * .5, WIND, 5, inner=.42)
        P, R = halo_at(t)
        q = np.hypot(B.X - C[0], B.Y - C[1])
        th = np.arctan2(B.Y - C[1], B.X - C[0]) / TAU
        n = sample('ridge', th * 3 - t * .6, q / 130, 5)
        B.add(heat((np.exp(-((q - R + 20) / 1.4) ** 2) * (.35 + .8 * n) + np.exp(-((q - R - 25) / 1.1) ** 2) * (.2 + .6 * n)) * k * out, WIND))
        for i, (x, y, _, al, g) in enumerate(P):
            if go > 0 and al < 1:
                blade(L, (x - 60, y + 18), (x + 6, y), 3.4, 1.2 * al * go, t, WIND, 3 + i)
        w = k * (1 - go)
        if w > .03:
            thread(B, [(P[i][0], P[i][1], P[(i + s) % N][0], P[(i + s) % N][1], (.75 if s == 5 else .5) * w) for i in range(N) for s in (5,)], 1)
        render(B, 'tangxun-halo', t, min(1, t / .10) * out, 1 + .8 * fl)
        for j in range(3):                                                    # wind climbs him
            v = np.linspace(0, 1, 34)
            a = v * TAU * 1.3 + j * TAU / 3 + t * 8
            pts = np.stack([np.cos(a) * (36 - 10 * v), 2 - v * 92 * clamp(t / .4) + np.sin(a) * 11], 1)
            for A, sd in ((B, -1), (L, 1)):
                on = np.clip(np.sin(a) * sd * 4, 0, 1)
                silk(A, pts, (5.0 if sd < 0 else 3.0) * np.sin(np.pi * v) * k * out * on, t, (INK, DEEP * .7, MINT * .6, WIND), 5 + j, .22, 1, .8)
        rho, tg = np.hypot(L.X, L.Y / FLAT), np.arctan2(L.Y / FLAT, L.X) / TAU
        n = sample('ridge', tg * 3 - t, rho / 120, 6)
        rg = np.exp(-((rho - 52 * out3(clamp(t / .3))) / 2.6) ** 2) * (.2 + 1.2 * n) * out
        B.add(heat(rg * (L.Y < 0), WIND))
        L.add(heat(rg * (L.Y >= 0), WIND))
        flare(L, *C, 130, 1.4 * fl + .25 * k * out, WIND, (0, math.pi / 2))
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.4 * math.sin(math.pi * z) * out, WIND))
        yield B, L


TOP = 176


def funnel(z, close):
    """radius of the tempest at height z 0..1; close = how far it is drawn in"""
    return (26 + 74 * z ** .8) * (1 - .62 * close)


def tempest(ts, px=1.25):
    """origin = the target's feet, t = 0 at the throw; everything closes at 1.724"""
    r = random.Random(6)
    rib = [(r.uniform(0, 1), r.uniform(.0, .78), r.uniform(.30, .55), r.uniform(6, 15), r.uniform(.85, 1.12), r.uniform(.8, 1.3), i) for i in range(17)]
    grit = [(r.uniform(0, TAU), r.uniform(0, 1), r.uniform(.8, 1.3), r.uniform(.7, 2.0), r.uniform(2.0, 3.4)) for _ in range(90)]
    db = [(r.uniform(0, TAU), r.uniform(.02, .6), r.uniform(1.4, 3.6), r.randrange(6), r.random(), r.uniform(.9, 1.2)) for _ in range(22)]
    for t in ts:
        B, L = HD(*BOX['tempest'], px), HD(*BOX['tempest'], px)
        k = smooth(clamp((t - .10) / .42))
        close = smooth(prog(t, 1.20, SNAP)) ** 1.4
        out = 1 - smooth(prog(t, SNAP - .03, SNAP + .10))
        sp = t * 9.0 + 7 * close
        B.add((np.exp(-((B.X / 100) ** 2 + ((B.Y + 80) / 94) ** 2)) * .14 * k * out)[..., None] * JADE)
        rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y / FLAT, B.X)       # the ground is swept round
        n = sample('ridge', th / TAU * 2 + 1.1 * np.log(rho / 60 + .3) / TAU - sp / TAU * .5, rho / 200, 5)
        B.cover(np.exp(-(rho / 96) ** 4) * .30 * k * out, INK)
        B.add(heat(np.clip(1 - rho / (112 * (1 - .4 * close)), 0, 1) ** .7 * n ** 1.8 * 1.3 * k * out, WIND))
        for A, front in ((B, False), (L, True)):
            for ph, z0, span, w, rk, sk, i in rib:                             # the wind itself: sheets that climb and turn
                v = np.linspace(0, 1, 40)
                a = ph * TAU + v * TAU * span * 1.5 - sp * sk
                z = z0 + (v - .2) * .24
                z = np.clip(z + .04 * math.sin(t * 5 + i), 0, 1)
                R = funnel(z, close) * rk
                y = -z * TOP * (.35 + .65 * k) * (1 - .25 * close) + np.sin(a) * R * FLAT
                pts = np.stack([np.cos(a) * R, y], 1)
                on = np.clip(np.sin(a) * (1 if front else -1) * 3 + .25, 0, 1)
                ww = w * np.sin(np.pi * v) ** .8 * k * out * on * (.45 + .75 * z)
                if ww.max() > .4:
                    silk(A, pts, ww, t * 1.6, (INK * .8, DEEP * .62, MINT * .42, WIND), 3 + i, .30, 1.0, 1.05)
        st = {False: [], True: []}
        for a0, z, rk, s, v in grit:
            a = a0 - sp * .28 * v
            zz = (z + t * .5) % 1
            R = funnel(zz, close) * rk
            f = lambda q: (math.cos(q) * R, math.sin(q) * R * FLAT - zz * TOP)
            st[math.sin(a) > 0].append((*f(a), *f(a + .13), s * .6, .85 * k * out))
        sparks(B, st[False], WIND, 1.2)
        sparks(L, st[True], WIND, 1.5)
        for A, front in ((B, False), (L, True)):
            kit.rocks(A, [(math.cos(a - sp * .3) * funnel(z, close) * rk, math.sin(a - sp * .3) * funnel(z, close) * rk * FLAT - z * TOP, s, kd, (po + t) % 1, k * out, 0)
                          for a, z, s, kd, po, rk in db if (math.sin(a - sp * .3) > 0) == front], .5, JADE * 1.5, (0, -60, 0), albedo=(.09, .11, .10))
        kn = [(x, y, math.atan2(aim[1], aim[0]), fr, al) for x, y, _, aim, fr, al in storm_at(t)]    # the thirteen
        net = smooth(prog(t, .36, .72)) * (1 - smooth(prog(t, SNAP - .02, SNAP + .03)))
        if net > .02:                                                         # the net: ring, spokes to a knot overhead, a second course below
            hub = np.array([0, -TOP * (1.05 - .55 * smooth(prog(t, 1.0, 1.68)))])
            pul = .55 + .45 * math.sin(t * 14)
            its = {False: [], True: []}
            for i in range(N):
                x, y, _, fr, _ = kn[i]
                for s, g in ((1, 1.0), (4, .55)):
                    x2, y2, _, f2, _ = kn[(i + s) % N]
                    its[fr and f2].append((x, y, x2, y2, .80 * g * net))
                mx, my = (x + hub[0]) / 2, (y + hub[1]) / 2 - 8
                x2, y2 = (kn[(i + 1) % N][0] + hub[0]) / 2, (kn[(i + 1) % N][1] + hub[1]) / 2 - 8
                its[fr] += [(x, y, mx, my, .6 * net), (mx, my, hub[0], hub[1], .5 * net), (mx, my, x2, y2, .5 * net)]
            thread(B, its[False], .8 + .3 * pul)
            thread(L, its[True], .9 + .4 * pul)
            flare(L, *hub, 60, .55 * net, WIND, (0, math.pi / 2))
        for x, y, a, fr, al in kn:
            A = L if fr else B
            if t < .3 or t > SNAP - .10:
                d = np.array([math.cos(a), math.sin(a)])
                blade(A, np.array([x, y]) - d * 70, np.array([x, y]), 3.6, 1.0 * al, t, WIND, 4)
        gone = 1 - smooth(prog(t, SNAP, SNAP + .05))
        render(B, 'tangxun-storm-far', t, gone * min(1, t / .06))
        render(L, 'tangxun-storm-near', t, gone * min(1, t / .06))
        yield B, L


def cuts(ts, px=2.0):
    """four quick cuts in one strip; origin = the middle of the body"""
    A = (-.5, .55, -1.2, 1.15)
    for T in ts:
        i = min(3, int(T / .2))
        t = T - i * .2
        L = HD(170, 150, 85, 75, px)
        a = A[i]
        d = np.array([math.cos(a), math.sin(a)])
        c = (1 - clamp(t / .18)) ** 1.4
        o = np.array([(-6, 8, -4, 6)[i], (-10, 4, 8, -4)[i]])
        blade(L, o - d * 66, o + d * 66 * out3(clamp((t + .02) / .05)), 8 * (.3 + .7 * c), 1.35 * c, t, WIND, 4 + i, body=INK, ragged=2)
        flare(L, *o, 66, 1.4 * math.exp(-(t / .04) ** 2), WIND, (a, a + math.pi / 2))
        rays(L, *o, 50, .8 * c * c, t, WIND, 3 + i, inner=.15)
        sparks(L, Spray(26, 8 + i, (70, 300), (.10, .2), a=(a - .5, a + .5), grav=80, flat=1).at(t, *o), WIND, 2.0)
        yield L


def snare(ts, px=1.25):
    """origin = the target's feet, t = 0 on the last hit: thirteen knives through one point, and the storm let go"""
    r = random.Random(9)
    sp = Spray(190, 9, (120, 560), (.2, .6), born=(0, .04), grav=230, flat=.95)
    db = Debris(40, 7, (80, 320), (1.6, 5.4), spread=50, grav=460, born=(0, .03))
    wis = [(r.uniform(0, 1), r.uniform(.25, .5), r.uniform(5, 13), r.uniform(.7, 1.15), r.uniform(-60, 0), i) for i in range(11)]
    for t in ts:
        B, L = HD(*BOX['snare'], px), HD(*BOX['snare'], px)
        hit = math.exp(-(t / .055) ** 2)
        z = clamp(t / .55)
        c = (1 - z) ** 1.4
        gone = smooth(prog(t, .50, .86))
        out = 1 - gone
        rays(B, 0, -36, 230, 1.35 * c, t, WIND, 5, inner=.10, n=1.2)
        B.add((np.exp(-((B.X / 110) ** 2 + ((B.Y + 50) / 100) ** 2)) * (.12 * out + .5 * hit))[..., None] * JADE)
        cracks(B, 0, 2, 122, out3(clamp(t / .10)), 1.15 * out, WIND, 9, 13, dark=out)
        shock(B, 0, 0, 24 + 150 * out3(z), 22 * (1 - z) + 2, 1.9 * (1 - z) ** 1.4, t, WIND, FLAT, 3)
        al = min(1, t / .04) * out
        for A, near in ((B, 'far'), (L, 'near')):
            render(A, f'tangxun-stuck-{near}', t, al, 1 + 1.2 * hit)
        for a, k in STUCK:
            s = math.sin(a)
            A = L if s > 0 else B
            u = out3(clamp(t / .09))
            x, y = math.cos(a) * 66 * k * u, s * 66 * k * FLAT * u
            A.add(heat(np.exp(-(((A.X - x) / 9) ** 2 + ((A.Y - y) / 3) ** 2)) * .9 * al, WIND))
            if t < .16:
                d = np.array([math.cos(a), s * .7])
                g = 1 - t / .16
                blade(L, np.array([0, -36]) + d * (10 + 60 * (1 - g)), np.array([0, -36]) + d * (130 + 60 * (1 - g)), 6 * g, 1.7 * g, t, WIND, int(k * 40))
        for ph, span, w, rk, y0, i in wis:                                     # the wind goes out in rings
            v = np.linspace(0, 1, 36)
            a = ph * TAU + v * TAU * span - t * 5
            R = (30 + 150 * out3(clamp(t / .6))) * rk
            pts = np.stack([np.cos(a) * R, y0 * (1 + .8 * t) + np.sin(a) * R * FLAT], 1)
            for A, sd in ((B, -1), (L, 1)):
                on = np.clip(np.sin(a) * sd * 3 + .2, 0, 1)
                silk(A, pts, w * np.sin(np.pi * v) * (1 - smooth(clamp(t / .6))) * on * 1.3, t * 1.5, (INK * .8, DEEP * .62, MINT * .5, WIND), 4 + i, .30, 1, 1.1)
        L.add(heat(np.exp(-((L.X / 34) ** 2 + ((L.Y + 36) / 34) ** 2)) * 3.0 * hit, WIND))
        flare(L, 0, -36, 210, 2.0 * hit, WIND, (0, math.pi / 2))
        flare(L, 0, -36, 130, 1.2 * hit, WIND, (.7, .7 + math.pi / 2))
        n = sample('ridge', L.X / 60, L.Y / 220 + t * 2, 4)
        L.add(heat(np.exp(-(np.abs(L.X) / (16 + 20 * z)) ** 2) * sstep(6, -14, L.Y) * np.clip((L.Y + 236) / 130, 0, 1) * (.1 + 1.3 * n ** 2) * c, WIND))
        kit.rocks(L, db.at(t, 0, 0, 8, fade=(.55, .82)), .5, JADE * 1.6, (0, -20, 30), albedo=(.09, .11, .10))
        sparks(L, sp.at(t, 0, -36, floor=16), WIND, 2.2)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'tangxun-ult-halo': dict(fn=halo, ts=S(0, 31 * F), ms=1000 / 30, split=True),
    'tangxun-ult-tempest': dict(fn=tempest, ts=S(0, 54 * F), ms=1000 / 30, split=True),
    'tangxun-ult-cuts': dict(fn=cuts, ts=S(0, .8, .2 / 7), ms=200 / 7),
    'tangxun-ult-snare': dict(fn=snare, ts=S(0, 27 * F), ms=1000 / 30, split=True),
}
