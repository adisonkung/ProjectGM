"""Lucien S1 Black Benediction — a chalice of black iron tips over the ally and pours out a light that is half blood, half gold;
the price comes back to him as a crown of thorns. Draft: chalice and thorns drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, clamp, curve, flare, heat, hexc, metal, out3, prog, relit, sample, shock, smooth, sparks, sstep, tube
from sketch import lathe, pour

INK, BLOOD, CRIM, GOLD, CREAM, PALE = hexc('0c0406'), hexc('4c0610'), hexc('d21a30'), hexc('ffb850'), hexc('ffe6b4'), hexc('fff8ee')
GRACE = [(0, BLOOD * 0), (.12, BLOOD * 1.2), (.4, CRIM * .9), (.8, CRIM * .9 + GOLD * .7), (1.4, GOLD * 2.4), (2.6, CREAM * 5), (4, PALE * 9)]
F = 1 / 30
IRON = hexc('3a3236') * 1.3

CUP = [(0, .92), (.03, 1.0), (.06, .95), (.16, .96), (.30, .88), (.40, .70), (.47, .42), (.51, .20), (.55, .15), (.60, .16), (.63, .34), (.67, .36), (.70, .17), (.80, .13), (.86, .22), (.91, .50), (.96, .70), (1.0, .72)]
CN, CA = lathe(CUP, (150, 220), 1.0)
CS = .245                                                                   # 37 x 54 atlas px


class HD(kit.HD):
    burn = (.13, .10, .10)


def chalice(L, x, y, an, e, key, alpha, t):
    """(x, y) = the middle of the cup's mouth; an = its tilt"""
    c, s = math.cos(an), math.sin(an)
    at = lambda u, v: (x + (u * c - v * s) * CS, y + (u * s + v * c) * CS)      # sprite px from the mouth
    mx, my = at(0, 110)
    # the far wall inside the mouth, brim full of light
    k = .16 + .20 * abs(s)
    m = L.poly([at(math.cos(a) * 70, math.sin(a) * 70 * k) for a in np.linspace(0, TAU, 40, endpoint=False)])
    L.cover(m, BLOOD * .7, alpha)
    L.add(heat(m * (.55 + .9 * sample('ridge', L.X / 60, L.Y / 40 - t, 3)) * e * alpha, GRACE))
    relit(L, CN, CA, mx, my, CS, an, metal(IRON, CREAM * .55, key, .85, 1.0, rim=CRIM * .30, wear=.35, reach=52), alpha)
    ring = lambda v, w, r: L.path([at(math.cos(a) * r, v + math.sin(a) * r * k) for a in np.linspace(.0, math.pi, 24)], w * 3)
    for v, w, r, g in ((4, 1.0, 70, 1.3), (62, .6, 63, .7), (207, .8, 52, .7)):  # gold bands round the bowl and the foot
        ok, u, d = ring(v, w, r)
        L.cover(np.exp(-(d / w) ** 2) * ok, GOLD * .55, alpha)
        L.add(heat(np.exp(-(d / (w * .7)) ** 2) * ok * (.25 + .55 * np.exp(-((u - .32) / .12) ** 2)) * g * alpha, GRACE))
    for u in (-44, 0, 44):                                                  # rubies on the bowl
        gx, gy = at(u * .92, 40 + 5 * math.cos(u / 40))
        r2 = ((L.X - gx) ** 2 + (L.Y - gy) ** 2)
        L.cover(np.clip(2.6 - np.sqrt(r2), 0, 1), CRIM * .55, alpha)
        L.add(heat(np.exp(-r2 / 3.2) * (.5 + .5 * e) * alpha, GRACE))
    return at


def bless(ts, px=2.0):
    """origin = the feet of the ally; healed at t = 0"""
    sp = Spray(90, 5, (30, 170), (.18, .45), a=(-math.pi, 0), born=(.12, .62), grav=260, flat=1, spread=(12, 4))
    r = random.Random(6)
    mot = [(r.uniform(0, TAU), r.uniform(14, 46), r.uniform(50, 110), r.uniform(.14, .82), r.uniform(.3, .5), r.uniform(.7, 1.6)) for _ in range(46)]
    for t in ts:
        B, L = HD(170, 210, 85, 178, px), HD(170, 210, 85, 178, px)
        a = smooth(clamp((t + .03) / .08)) * (1 - smooth(prog(t, .88, 1.08)))
        tip = smooth(clamp((t - .02) / .14)) * (1 - .82 * smooth(prog(t, .66, .86)))
        an = .10 + 1.62 * tip
        x, y = -21 + 4 * tip, -140 + 5 * tip - 3 * math.sin(t * 4)
        flow = clamp((t - .10) / .09)
        off = smooth(prog(t, .64, .80))
        e = 1 + 1.2 * math.exp(-((t - .16) / .05) ** 2)
        # light that rises round the ally from the pool at the feet
        g = np.exp(-((B.X / 44) ** 2 + (B.Y / 16) ** 2))
        up = clamp((t - .16) / .14) * (1 - smooth(prog(t, .78, 1.06)))
        B.add((g * .42 * up)[..., None] * (CRIM * .6 + GOLD * .6))
        for C, k in ((B, 1.0), (L, .45)):
            rr = C.X / 36
            h = clamp(1) * (-C.Y) / 92
            n = sample('ridge', C.X / 110 + .2, C.Y / 150 + t * .9, 3)
            m = np.exp(-(np.abs(rr) * 1.1) ** 4) * sstep(-.02, .06, h) * np.clip(1 - h, 0, 1) ** 1.2
            C.add(heat(m * (.06 + 1.1 * n ** 2.2) * up * k, GRACE))
        rho, th = np.hypot(B.X, B.Y / .36), np.arctan2(B.Y / .36, B.X)
        n = sample('ridge', th / TAU * 2 + t * .2, rho / 160 - t * .5, 5)
        disc = sstep(44, 40, rho) * up
        B.cover(disc, BLOOD * .8 + CRIM * .25 * n[..., None], .72)             # the pool
        B.add(heat((np.exp(-((rho - 42) / 1.5) ** 2) * 1.1 + disc * n ** 2 * .9 + np.exp(-((rho - 33) / .8) ** 2) * .45) * up, GRACE))
        z = clamp((t - .18) / .36)
        if z > 0:
            shock(B, 0, 0, 10 + 48 * out3(z), 9 * (1 - z) + 1.5, 1.3 * (1 - z) ** 1.3, t, GRACE, .36, 4)
        at = chalice(L, x, y, an, e * (1 - .4 * off), (x + 14, y + 4), a, t)
        if flow > 0 and off < 1:                                              # the pouring
            lip = at(66, 8)
            p = curve([lip, (lip[0] + 9, lip[1] + 6), (2, lip[1] + 26), (0, -86), (0, -60)], 14)
            m = int(len(p) * clamp(flow * 1.02))
            u0 = int(len(p) * off * .9)
            p = p[u0:max(m, u0 + 3)]
            w = np.interp(np.linspace(0, 1, len(p)), [0, .15, .6, 1], [2.2, 3.4, 4.0, 6.4]) * (1 - .6 * off)
            pour(L, p, w, t, GRACE, BLOOD * 1.1, 1.0 * e, 2)
            c = flow * (1 - off)                                              # it breaks over the head and shoulders
            for k in range(7):
                s_ = -1 + 2 * k / 6
                q = curve([(0, -80), (s_ * 13, -80 + abs(s_) * 5), (s_ * 23, -58), (s_ * (27 + 5 * math.sin(k * 2.3)), -30 + 9 * math.sin(k * 1.7))], 10)
                mm = int(len(q) * clamp((t - .17 - .01 * k) / .10))
                if mm > 4:
                    pour(L, q[:mm], np.linspace(2.3, .5, mm) * c, t + k, GRACE, BLOOD, .85 * c, k, 1.8)
            L.add(heat(np.exp(-((L.X / 12) ** 2 + ((L.Y + 80) / 6) ** 2)) * 1.1 * c, GRACE))
        flare(L, x + 8, y + 2, 46, .55 * a * (1 - off) * e, GRACE, (0, math.pi / 2))
        for a_, r_, v, b, lf, s_ in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                C = L if math.sin(a_) > 0 else B
                C.add(heat(np.exp(-(((C.X - math.cos(a_ + q * 1.5) * r_ * .9) ** 2 + (C.Y - math.sin(a_) * r_ * .3 + v * q) ** 2) / (.95 * s_) ** 2)) * 1.6 * math.sin(math.pi * q), GRACE))
        sparks(L, sp.at(t, 0, -76), GRACE, 1.8)
        yield B, L


def briars(seed, n=2, wob=1.0):
    r = random.Random(seed)
    return [(r.uniform(0, TAU), r.choice((-1, 1)) * r.uniform(5, 7), r.uniform(.8, 1.3) * wob, r.uniform(1.5, 2.1)) for _ in range(n)]


def thorns(ts, px=2.0):
    """origin = his feet: the crown of thorns comes down on him and burns in"""
    vines = briars(2, 3)
    r = random.Random(9)
    pr = [(TAU * i / 17 + r.uniform(-.12, .12), r.uniform(7, 13), r.uniform(-.5, 1.0)) for i in range(17)]
    sp = Spray(44, 5, (20, 120), (.2, .45), born=(.18, .24), grav=60, flat=.7, spread=(16, 3))
    for t in ts:
        B, L = HD(110, 130, 55, 118, px), HD(110, 130, 55, 118, px)
        dn = out3(clamp(t / .20))
        y = -104 + 27 * dn
        R = 30 - 10.5 * dn
        a = smooth(clamp(t / .07))
        gone = smooth(prog(t, .42, .68))
        e = .35 + 1.7 * math.exp(-((t - .20) / .06) ** 2) + .9 * gone
        th = np.linspace(0, TAU, 90)
        for C, sel in ((B, -1), (L, 1)):
            C.add((np.exp(-((C.X / 24) ** 2 + ((C.Y - y) / 12) ** 2)) * .20 * e * (1 - gone))[..., None] * CRIM)
            for ph, f, wb, w in vines:
                p = np.stack([np.cos(th) * (R + wb * np.cos(f * th + ph + t * 2)), y + np.sin(th) * R * .36 + 2.6 * wb * np.sin(f * th + ph + t * 2)], 1)
                keep = (np.sin(th) * sel) >= -.02
                idx = np.flatnonzero(keep)
                runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
                for q in runs:
                    if len(q) > 3:
                        al = lambda u, v: a * sstep(gone * 1.2 - .1, gone * 1.2 + .06, sample('fine', C.X / 60, C.Y / 60, 4))
                        tube(C, p[q], np.full(len(q), w), IRON * .55, CREAM * .5, (0, y - 20), .8, 3, 1.0, .6, CRIM * .7, al)
            for an, h, ln in pr:
                an += t * .5
                if math.sin(an) * sel < 0 or gone > .9:
                    continue
                bx, by = math.cos(an) * R, y + math.sin(an) * R * .36
                tx, ty = bx + math.cos(an) * h * .7 + ln * 3, by - h * .75
                w = 1.9
                d = np.array([-(ty - by), tx - bx]) / math.hypot(tx - bx, ty - by) * w
                m = C.poly([(bx - d[0], by - d[1]), (tx, ty), (bx + d[0], by + d[1])]) * a * (1 - gone)
                C.cover(m, IRON * .30)
                C.add(heat(m * np.exp(-(((C.X - tx) ** 2 + (C.Y - ty) ** 2) / 14)) * (.9 + e), GRACE))
            C.add(heat(np.exp(-((np.hypot(C.X, (C.Y - y) / .36) - R) / 1.6) ** 2) * (np.sign(C.Y - y) == sel) * a * (1 - gone) * e * .5, GRACE))
        z = clamp((t - .19) / .26)
        if z > 0:
            q = np.hypot(L.X, (L.Y - y) / .36)
            L.add(heat(np.exp(-((q - R - 26 * out3(z)) / 2.2) ** 2) * 1.0 * (1 - z), GRACE))
        flare(L, 0, y + 4, 40, 1.0 * math.exp(-((t - .20) / .05) ** 2), GRACE, (0,))
        sparks(L, sp.at(t, 0, y), GRACE, 1.8)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'lucien-s1-chalice': dict(fn=bless, ts=S(0, 33 * F), ms=1000 / 30, split=True),
    'lucien-s1-thorns': dict(fn=thorns, ts=S(0, 21 * F), ms=1000 / 30, split=True),
}
