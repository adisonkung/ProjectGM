"""Lin Xue S2 Spirit Mend — paper cranes of light circle the ally on ribbons of jade, then rise as one pillar that heals."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smooth, sparks, sstep)

INK, DEEP, JADE, MINT, PALE, GOLD = hexc('03201a'), hexc('0b7a5e'), hexc('26dfa6'), hexc('a8ffdc'), hexc('f6fff6'), hexc('ffd98a')
LIGHT = [(0, DEEP * 0), (.12, DEEP * .5), (.4, JADE * .55), (.8, JADE * 1.1 + MINT * .3), (1.4, MINT * 2.2 + GOLD * .5), (2.6, PALE * 5), (4, PALE * 8)]
AMBER = [(0, GOLD * 0), (.3, GOLD * .4), (.9, GOLD * 1.6), (2, PALE * 5)]
IN, COLL, HEAL = .06, .46, .634
F = 1 / 30
N = 6


class HD(kit.HD):
    burn = (.10, .14, .12)


def _rot(v, yaw, pitch):
    x, y, z = v
    c, s = math.cos(yaw), math.sin(yaw)
    x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(pitch), math.sin(pitch)
    return np.array([x, y * c - z * s, y * s + z * c])


def crane(L, x, y, s, yaw, flap, bank, alpha=1.0, glow=.4):
    """origami: crisp facets of thin paper with light behind them. Model: +x heading, y down, z toward the viewer"""
    if alpha <= .01 or s < 1:
        return
    wy, wz = -math.sin(flap), math.cos(flap)
    P = {'a': (.62, .02, 0), 'b': (-.52, .02, 0), 'k': (.04, .36, 0), 't': (.02, -.20, 0),
         'n1': (.86, -.42, 0), 'n2': (1.12, -.92, 0), 'hd': (1.46, -.70, 0), 'nb': (.98, -.86, .05), 'tl': (-1.40, -.84, 0), 'tm': (-.74, -.20, .10), 'tn': (-.74, -.20, -.10)}
    for m, z in (('l', 1), ('r', -1)):
        P[m + '1'] = (.46, wy * .62 - .06, z * wz * .62)
        P[m + '2'] = (.10, wy * 1.55 - .10, z * wz * 1.62)
        P[m + '3'] = (-.34, wy * 1.18 - .08, z * wz * 1.28)
        P[m + '4'] = (-.46, wy * .5 - .02, z * wz * .52)
    P = {k: _rot(v, yaw, .42) for k, v in P.items()}
    T = [('a', 'k', 'n1'), ('n1', 'n2', 'nb'), ('a', 'n1', 't'), ('n2', 'hd', 'nb'), ('b', 'k', 'tm'), ('tm', 'tl', 'b'), ('b', 'tn', 'tl'), ('t', 'k', 'a'), ('t', 'k', 'b')]
    for m in 'lr':
        T += [('a', 't', m + '1'), ('t', m + '2', m + '1'), ('t', m + '3', m + '2'), ('t', m + '4', m + '3'), ('b', m + '4', 't')]
    T.sort(key=lambda f: sum(P[k][2] for k in f))
    c, sn = math.cos(bank), math.sin(bank)
    pj = lambda k: (x + (P[k][0] * c - P[k][1] * sn) * s, y + (P[k][0] * sn + P[k][1] * c) * s)
    full = L.poly(*[[pj(k) for k in f] for f in T])
    h = L.blur(full, 3.4)
    L.add(heat(h * glow * 1.3 * alpha, LIGHT))
    edge = np.zeros((L.H, L.W), np.uint8)
    for f in T:
        p, q, r = (P[k] for k in f)
        n = np.cross(q - p, r - p)
        n = n / (np.linalg.norm(n) + 1e-6)
        n = n if n[2] > 0 else -n
        l = clamp(float(n @ np.array([-.40, -.72, .56])), 0, 1)
        back = clamp(float(-n @ np.array([-.40, -.72, .3])), 0, 1)
        tone = PALE * (.30 + 1.15 * l ** 1.2) + JADE * (.14 + .5 * back) * (1 - l)
        L.cover(L.poly([pj(k) for k in f]), tone, alpha)
        pts = np.round(L.to([pj(k) for k in f]) * 16).astype(np.int32)
        cv2.polylines(edge, [pts], True, 255, 1, cv2.LINE_AA, 4)
    L.add(heat(edge.astype(np.float32) / 255 * (.22 + .55 * glow) * alpha, LIGHT))


def orbit(a, k, R, col):
    r = R * (1 - .10 * k)
    return math.cos(a) * r, -40 - 6 * math.sin(a * 2 + 1) * (1 - col) - 22 * col + math.sin(a) * r * .34


def draw(L, t, front, motes, petals):
    ang = 4.4 * (t - IN) + 9.5 * smooth(prog(t, COLL - .06, HEAL)) * .6
    col, arrive = smooth(prog(t, COLL, HEAL)), out3(prog(t, IN, .32))
    R = (76 + 50 * (1 - arrive)) * (1 - .93 * col)
    q = t - HEAL
    rho = np.hypot(L.X, L.Y / .34)
    th = np.arctan2(L.Y / .34, L.X) / TAU
    if not front:
        grain = .4 + .9 * sample('fine', L.X / 160, L.Y / 52, 3)
        g = (arrive * .28 + (1.0 * math.exp(-q * 3.4) + .15) * (q > 0)) * (1 - smooth(prog(q, .30, .70)))
        L.add((np.exp(-(rho / 105) ** 2) * g * grain)[..., None] * JADE)
        z = sample('ridge', th * 3 + t * .25, rho / 300, 5)                       # a seal of light on the ground
        for r, w in ((74, 1.5), (58, .9), (30, .8)):
            L.add(heat(np.exp(-((rho - r * arrive) / w) ** 2) * (.25 + 1.1 * z) * (1 + 1.4 * math.exp(-max(q, 0) * 5) * (q > 0)) * (1 - smooth(prog(q, .3, .65))), LIGHT))
        pet = np.abs(np.cos((th * TAU + t * .5) * 4))
        L.add(heat(np.exp(-((rho - (34 + 20 * pet) * arrive) / 1.3) ** 2) * .55 * (1 - smooth(prog(q, .3, .65))), LIGHT))
    if t < HEAL + .03:
        vis = min(1, arrive * 1.4)
        n = 150
        a = ang - np.linspace(0, TAU * .93, n)
        for wide, off, cols, gn in ((11, 0, (INK * 1.2, DEEP * 1.5, MINT * .9, LIGHT), 1.0), (3.4, 9, (hexc('4a3208'), hexc('d79a30'), PALE, AMBER), 1.1)):
            P = np.array([orbit(z, k, R, col) for z, k in zip(a, np.linspace(0, 1, n))])
            P[:, 1] += off + 3.2 * np.sin(np.linspace(0, 16, n) + t * 9) * (1 if off else -1) * (1 - col)
            w = wide * np.clip(np.linspace(0, 1, n) * 9, .02, 1) * (1 - .80 * np.linspace(0, 1, n)) * vis * (1 - .5 * col) * (.6 + .4 * np.abs(np.cos(np.linspace(0, 11, n) - t * 5)))
            sel = (np.sin(a) > 0) == front
            run = np.flatnonzero(np.diff(np.concatenate([[0], sel.astype(int), [0]])))
            for i, j in zip(run[::2], run[1::2]):
                j = min(n, j + 1)
                if j - i > 4:
                    silk(L, P[i:j], w[i:j], t, cols, seed=3 + (off > 0), light=1.1 + col, gain=gn * (1 + 1.5 * col))
        it = []
        for i in range(N):
            z = ang - TAU * i / N * .93
            if (math.sin(z) > 0) != front:
                continue
            x, y = orbit(z, 0, R, col)
            it.append((math.sin(z), x, y, z, i))
        for _, x, y, z, i in sorted(it):
            flap = .55 + .75 * math.sin(t * 17 + i * 1.7)
            crane(L, x, y - 6, 22 * vis * (1 - .55 * col) * (1 + .12 * math.sin(z)), math.atan2(math.cos(z), -math.sin(z)) * 1.0, flap, .10 * math.sin(t * 6 + i) - .25 * col, vis * (1 - smooth(prog(t, HEAL - .05, HEAL + .03))), .45 + 1.6 * col)
    if q > -.05:                                                                  # the pillar
        rise = out3(clamp((q + .05) / .13))
        life = 1 - smooth(prog(q, .16, .62))
        if life > 0:
            H, W = 235 * rise, 33 * (.35 + .65 * life)
            yy = np.clip(-L.Y / H, 0, 1.2)
            prof = W * (1 + .55 * np.exp(-yy * 9)) * (1 - .35 * yy)
            v = L.X / prof
            ins = (np.abs(v) < 1) * sstep(1.05, .55, yy) * sstep(8, 0, L.Y - 10 * np.sqrt(np.clip(1 - v * v, 0, 1)))
            for back, g in (((True, .8),) if not front else ((False, 1.0),)):
                phi = np.arcsin(np.clip(v, -1, 1)) / TAU
                phi = .5 - phi if back else phi
                n1 = sample('ridge', phi * 1.6 + L.Y * .0022 - t * .7, L.Y / 520 + t * 1.3, 2)
                n2 = sample('ridge', phi * 2.4 - L.Y * .0030 + t * .9, L.Y / 460 + t * 1.6, 5)
                if back:
                    L.cover(ins * .8 * life, INK * 1.6 + DEEP * .4, .40)
                e = (n1 ** 1.6 * 1.7 + n2 ** 1.8 * 1.0 + np.abs(np.clip(v, -1, 1)) ** 7 * .9 + .16) * ins * life * g
                L.add(heat(e, LIGHT))
            if not front:
                L.add(heat(np.exp(-(L.X / (8 * life + 1)) ** 2) * sstep(1.1, .2, yy) * sstep(6, -6, L.Y) * 2.6 * life ** 1.5, LIGHT))
        if q > 0:
            for i in range(2):
                z = clamp((q - .07 * i) / .5)
                if 0 < z < 1:
                    side = (L.Y > 0) == front
                    A = HD(L.w, L.h, L.ox, L.oy, L.px)
                    shock(A, 0, 0, 22 + (118 - 22 * i) * out3(z), 24 * (1 - z) + 3, (1.7 - .5 * i) * (1 - z) ** 1.5, t, LIGHT, seed=5 + i)
                    L.add(A.light * side[..., None])
            if front:
                c = 1 - prog(q, 0, .22)
                rays(L, 0, -52, 112, .8 * c ** 1.6, t, LIGHT, 7, 1.0)
                flare(L, 0, -52, 150, 1.8 * c ** 2, LIGHT, (0, math.pi / 2))
                for a0, r0, sp, sz, ph, bo in petals:                               # paper petals float up the spiral
                    u = (q - bo) / .85
                    if not 0 < u < 1:
                        continue
                    a = a0 + sp * u
                    r = r0 * (.35 + .9 * out3(u))
                    x, y = math.cos(a) * r, -18 - 150 * u + math.sin(a) * r * .3
                    k = math.cos(ph + t * 9)
                    b = a + ph
                    p = [(x + math.cos(b) * sz, y + math.sin(b) * sz), (x + math.cos(b + 1.4) * sz * .5 * k, y + math.sin(b + 1.4) * sz * .5), (x - math.cos(b) * sz, y - math.sin(b) * sz),
                         (x + math.cos(b - 1.4) * sz * .5 * k, y + math.sin(b - 1.4) * sz * .5)]
                    m = L.poly(p)
                    al = math.sin(math.pi * u) ** .6
                    L.cover(m, PALE * (.35 + .55 * abs(k)) + MINT * .2, al)
                    L.add(heat(m * .35 * al, LIGHT))
    if front:
        it = []
        for a0, r0, sp, sz, bo, lf, up in motes:
            u = (t - bo) / lf
            if 0 < u < 1:
                f = lambda w: (math.cos(a0 + sp * w) * r0 * (1 - .4 * w), -6 - up * w + math.sin(a0 + sp * w) * r0 * .3)
                it.append((*f(max(0, u - .03)), *f(u), sz, math.sin(math.pi * u)))
        sparks(L, it, LIGHT, 2.3)


def fn(ts, px=2.0):
    """origin = the ally's feet; yields (behind, in front)"""
    r = random.Random(4)
    motes = [(r.uniform(0, TAU), r.uniform(18, 88), r.uniform(.8, 3), r.uniform(.3, 1.0), r.uniform(.1, .55) if i < 45 else r.uniform(HEAL - .02, HEAL + .45), r.uniform(.35, .75), r.uniform(50, 170)) for i in range(150)]
    petals = [(r.uniform(0, TAU), r.uniform(34, 82), r.uniform(1.5, 4), r.uniform(3.2, 6.0), r.uniform(0, 6), r.uniform(0, .22)) for _ in range(26)]
    for t in ts:
        out = []
        for front in (False, True):
            L = HD(290, 330, 145, 270, px)
            draw(L, t, front, motes, petals)
            out.append(L)
        yield out


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'linxue-s2-cranes': dict(fn=fn, ts=S(IN, HEAL), ms=1000 / 30, split=True),
    'linxue-s2-heal': dict(fn=fn, ts=S(HEAL, HEAL + 1.05), ms=1000 / 30, split=True, back=22),
}
