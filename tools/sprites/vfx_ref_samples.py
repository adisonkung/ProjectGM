"""Reference-inspired VFX for five skills (user 2026-12-22): the drawing functions + the before / after preview.
tools/sprites/vfx_ref_bake.py bakes the same functions into the strips the game uses.

The reference clip gave the structure (gather -> short hold -> burst -> fading residue, one dominant hue + a bright core);
shapes, palette and drawing are our own and follow each hero's existing kit, clip timing and board scale.

  raven     S2 Crimson Sweep          a tilted crimson ring sweeps once around him, then a cut and silk ribbons burst out
  sylvara   S2 Verdant Snare          a thorn whip lashes the target, vines knot around it, blossoms open, then petals
  guardian  Forge Core Detonation     a basalt core hovers over the target, cracks glow, cool, then it drops and detonates
  linxue    S2 Spirit Mend            paper cranes circle the ally on a jade ribbon, spiral in, a jade pillar heals
  sylas     Ult Nightfall Execution   three rune rings line up along the shot, the bolt threads and shatters them

usage: python3 tools/sprites/vfx_ref_samples.py <sprite data json> <out dir> [name] [--sheet t0 t1 count]
       (data: tools/dev/vfx-ref-data.cjs · VFX_FONT = a bold Thai font file for the labels)
"""
import json
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vfx_kit import S, Layer, bolt, clamp, curve, out3, prog, rgb, smooth

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
PUB = os.path.join(ROOT, 'public')
CELL, FPS = 80, 30
TAU = 2 * math.pi
WHITE = rgb('ffffff')


# ================================================================== 1 · Raven S2
R_DARK, R_BLOOD, R_RED, R_HOT, R_PALE = rgb('1c060c'), rgb('6d0716'), rgb('d3152b'), rgb('ff5a4e'), rgb('ffe3d6')
R_FLAT, R_Z, R_R = 0.32, -30, 88
R_START, R_HIT = 0.40, 0.495


def ring_pt(th, r):
    return (6 + math.cos(th) * r, R_Z + math.sin(th) * r * R_FLAT)


def raven_ring(t, front):
    """origin = Raven's feet. The band turns once and a bit; the far half is drawn behind him, the near half in front."""
    L = Layer(250, 130, 118, 92)
    # gather: thin threads wind in toward the axe
    g = prog(t, 0.08, 0.40)
    if 0 < g < 1:
        rng = random.Random(3)
        for i in range(9):
            a0, sp, r0 = rng.uniform(0, TAU), rng.uniform(1.6, 3.0), rng.uniform(55, 100)
            u = clamp(g * 1.5 - i * 0.05)
            if u <= 0:
                continue
            th = [a0 + sp * (u - k * 0.022) for k in range(16)]
            rr = [r0 * (1 - 0.75 * out3(clamp(u - k * 0.022))) for k in range(16)]
            if (math.sin(th[0]) > 0) != front:
                continue
            p = [ring_pt(a, r) for a, r in zip(th, rr)]
            w = np.linspace(1, 0, 16) * 3.0 * math.sin(math.pi * u)
            m = L.ribbon(p, w)
            L.over(L.blur(m, 1.5), R_DARK, 0.7)
            L.over(m, R_RED)
            L.over(L.ribbon(p, w * 0.4), R_PALE, 0.9)
    u = prog(t, R_START, 0.84)
    if u <= 0:
        return L
    turn = 1 - (1 - u) ** 1.5
    head = math.pi + turn * TAU * 1.5           # behind -> far side -> the target at the hit -> around again
    span = TAU * 0.80 * smooth(clamp(u * 3.6)) * (1 - 0.7 * smooth(prog(t, 0.74, 1.06)))
    fade = 1 - smooth(prog(t, 0.80, 1.08))
    if fade <= 0 or span < 0.05:
        return L
    n = 110
    ks = np.linspace(0, 1, n)                    # 0 = head
    th = head - ks * span
    keep = (np.sin(th) > -0.02) if front else (np.sin(th) <= 0.02)
    width = 34 * np.clip(ks * 14, 0.0, 1) ** 0.6 * (1 - ks) ** 0.75
    outer = R_R + 7 * out3(u) + 4 * ks

    def band(a, b, wob=0.0, seed=0):
        """the strip between two fractions of the band width"""
        wv = wob * np.sin(ks * 21 + seed * 2.1 - t * 26)
        polys, run = [], []
        for i in range(n):
            if keep[i]:
                run.append(i)
            elif run:
                polys.append(run)
                run = []
        if run:
            polys.append(run)
        out = []
        for r in polys:
            if len(r) < 2:
                continue
            o = [ring_pt(th[i], outer[i] - width[i] * (a + wv[i])) for i in r]
            q = [ring_pt(th[i], outer[i] - width[i] * (b + wv[i])) for i in r]
            out.append(np.array(o + q[::-1], np.float32))
        return L.poly(*out) if out else np.zeros((L.H, L.W), np.float32)

    diss = 1.0
    if fade < 1:
        diss = np.clip((L.noise(9, 5) - (1 - fade) * 1.15) * 5 + 0.5, 0, 1)
    body = band(-0.06, 1.0)
    L.over(L.blur(body, 5), R_RED, 0.42 * fade)
    L.over(L.blur(body, 1.6) * diss, R_DARK, 0.85)
    L.over(body * diss, R_BLOOD, 0.95)
    L.over(band(0.0, 0.62, 0.03, 1) * diss, R_RED * 0.72, 0.95)
    L.over(band(0.0, 0.36, 0.03, 2) * diss, R_RED, 0.95)
    for k, (a, w, c) in enumerate(((0.52, 0.045, R_HOT), (0.70, 0.05, R_RED), (0.88, 0.04, R_HOT), (0.30, 0.04, R_HOT), (0.79, 0.03, R_DARK), (0.44, 0.03, R_DARK))):
        L.over(band(a, a + w, 0.055, k + 3) * diss, c, 0.85)
    L.over(band(-0.03, 0.17) * diss, R_HOT, 1)
    edge = band(-0.02, 0.09)
    L.over(L.blur(edge, 1.2) * diss, R_HOT, 0.8)
    L.over(edge * diss, R_PALE, 1)
    # sparks thrown off the leading edge
    rng = random.Random(8 + front)
    dots = []
    for i in range(34):
        born = rng.uniform(0.02, 0.8)
        age = (u - born) / 0.5
        if not 0 < age < 1:
            continue
        a = math.pi + (1 - (1 - born) ** 1.5) * TAU * 1.5
        if (math.sin(a) > 0) != front:
            continue
        x, y = ring_pt(a + 0.25 * age, R_R + rng.uniform(-6, 6) + 22 * age)
        dots.append((x, y - 10 * age + 16 * age * age, 1.3 * (1 - age), 1))
    d = L.dots(dots)
    L.over(L.blur(d, 1.2), R_RED, 0.9)
    L.over(d, R_PALE)
    return L


def raven_burst(t):
    """origin = the target's body centre, starts on the hit"""
    L = Layer(230, 170, 112, 92)
    u = prog(t, R_HIT, 1.32)
    if u <= 0:
        return L
    dt = t - R_HIT
    GY = 40                                       # the ground under the target
    # scorched stain on the floor
    st = L.blob(0, GY, 66 * out3(clamp(u * 3)), 15 * out3(clamp(u * 3)) + 0.1, 1.2)
    L.over(st * (0.55 + 0.45 * L.noise(10, 4)), R_DARK, 0.6 * (1 - smooth(prog(u, 0.45, 1))))
    # silk ribbons: thrown out as wide twisting bands (the width folds over itself), then they thin and tear away
    rng = random.Random(21)
    life = 1 - smooth(prog(u, 0.30, 0.80))
    grow = out3(clamp(u * 3.4))
    tear = np.clip((L.noise(5, 14) - prog(u, 0.22, 0.78) * 1.15) * 5 + 0.5, 0, 1)
    for i, a in enumerate((-2.85, -2.3, -1.75, -1.15, -0.62, -0.12, 0.42, 2.75, 3.3)):
        a += rng.uniform(-0.12, 0.12)
        ln = rng.uniform(62, 104)
        ph, bend = rng.uniform(0, TAU), rng.choice((-1, 1)) * rng.uniform(10, 30)
        k = np.linspace(0, 1, 46)
        reach = 8 + ln * grow * k
        side = bend * k ** 1.6 * grow + np.sin(k * 4.4 + ph - dt * 5) * 9 * k
        x = np.cos(a) * reach - np.sin(a) * side
        y = (np.sin(a) * reach + np.cos(a) * side) * 0.66 + 30 * k * u * u
        twist = np.cos(k * 7.5 + ph + dt * 6)            # sign = which face of the silk shows
        env = np.clip(k * 7, 0, 1) * (1 - k) ** 0.55
        w = (2.0 + 9.5 * np.abs(twist)) * env * (0.35 + 0.65 * life)
        st0 = int(46 * 0.7 * prog(u, 0.16, 0.7))
        p = np.stack([x, y], 1)
        L.over(L.blur(L.ribbon(p[st0:], w[st0:] + 1.0), 0.9) * tear, R_DARK, 0.6)
        flips = [st0] + [q for q in range(st0 + 1, 46) if twist[q] * twist[q - 1] < 0] + [46]
        for b, e in zip(flips, flips[1:]):
            e = min(46, e + 1)
            if e - b < 3:
                continue
            lit = twist[(b + e - 1) // 2] > 0
            L.over(L.ribbon(p[b:e], w[b:e]) * tear, R_RED if lit else R_BLOOD, 1)
            if lit:
                L.over(L.ribbon(p[b:e] - np.array([[0, 1]]) * (w[b:e] * 0.24)[:, None], w[b:e] * 0.30) * tear, R_HOT, 0.8)
        L.over(L.ribbon(p[st0:], np.full(46 - st0, 0.5)) * tear, R_PALE, 0.55)
    # stone / blood-glass splinters
    for i in range(20):
        a, sp = rng.uniform(-math.pi, 0.25), rng.uniform(60, 185)
        x = math.cos(a) * sp * out3(clamp(dt * 1.7)) * 0.75
        y = math.sin(a) * sp * 0.6 * dt * 1.7 + 235 * dt * dt - 4
        if y > GY + 4 or dt > 0.62:
            continue
        s, r = rng.uniform(1.8, 4.2), rng.uniform(0, 6) + dt * rng.uniform(-14, 14)
        q = [(x + math.cos(r + b) * s * f, y + math.sin(r + b) * s * f) for b, f in ((0, 1.5), (1.7, 0.7), (3.1, 1.2), (4.6, 0.8))]
        L.over(L.poly(q), R_DARK if i % 3 else R_RED, 1)
    # the cut: one long blade of light across the target
    c = prog(dt, 0, 0.30)
    if c < 1:
        ln = 104 * out3(clamp(c * 5 + 0.35))
        th = 11 * (1 - c) ** 1.6
        d = np.array([math.cos(-0.30), math.sin(-0.30)])
        p = np.stack([d * k for k in np.linspace(-ln, ln, 40)])
        w = th * np.clip(1 - np.abs(np.linspace(-1, 1, 40)), 0, 1) ** 0.55
        m = L.ribbon(p, w * 2.0)
        L.over(L.blur(m, 5), R_RED, 0.95 * (1 - c))
        L.over(L.ribbon(p, w * 1.5), R_RED, 1 - c * 0.5)
        L.over(L.ribbon(p, w), R_HOT)
        L.over(L.ribbon(p, w * 0.55), R_PALE)
        fl = L.blob(0, 0, 40 * (1 - 0.5 * c), 34 * (1 - 0.5 * c), 2.2)
        L.ramp(fl * (1 - c) * 1.3, [(0, R_BLOOD), (0.3, R_RED), (0.6, R_HOT), (0.95, R_PALE)], 0.95, 0.7)
    rng = random.Random(77)
    d = L.dots([(math.cos(a) * v * out3(clamp(dt * 1.6)), math.sin(a) * v * 0.7 * out3(clamp(dt * 1.6)) + 60 * dt * dt, r * (1 - u), 1)
                for a, v, r in [(rng.uniform(0, TAU), rng.uniform(30, 105), rng.uniform(0.8, 1.8)) for _ in range(46)]])
    L.over(L.blur(d, 1.3), R_RED, 0.8)
    L.over(d, rgb('ffb08a'))
    return L


# ================================================================== 2 · Sylvara S2
V_INK, V_DEEP, V_LEAF, V_LIT, V_GLOW = rgb('0a2412'), rgb('14592b'), rgb('2f9a3c'), rgb('9be35a'), rgb('eaffb0')
F_DEEP, F_ROSE, F_PINK, F_GOLD = rgb('8f1736'), rgb('e8385c'), rgb('ffa9a6'), rgb('ffd968')
V_END = 2.0
V_LOOP = TAU / 5                                 # every held motion repeats after this, so the root loop is seamless


def vine(L, pts, wmax, u, seed, wither=0.0, thorns=True, sway=0.0):
    """a growing thorn vine: u = grown fraction, drawn dark rim -> body -> lit side -> thorns"""
    n = len(pts)
    m = max(3, int(n * u))
    p = np.array(pts[:m], np.float32)
    k = np.linspace(0, 1, n)[:m]
    if sway:
        p = p + np.stack([np.sin(k * 6 + sway) * 1.3 * k, np.zeros(m)], 1)
    tip = np.clip((k[-1] - k) * 5, 0, 1) ** 0.7
    w = wmax * np.clip(k * 9 + 0.35, 0, 1) * (1 - 0.62 * k) * np.maximum(tip, 0.03) * (1 - 0.8 * wither)
    d = np.gradient(p, axis=0)
    nn = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6)
    if thorns:
        rng = random.Random(seed)
        th = []
        for i in range(3, m - 2, 4):
            s = 1 if (i // 4) % 2 else -1
            ln = (w[i] * 0.75 + 2.4) * rng.uniform(0.8, 1.25)
            dr = d[i] / (np.hypot(*d[i]) + 1e-6)
            b = p[i] + nn[i] * s * w[i] * 0.35
            th.append(np.array([b - dr * 1.7, b + nn[i] * s * ln + dr * ln * 0.55, b + dr * 1.7]))
        if th:
            tm = L.poly(*th)
            L.over(L.blur(tm, 0.7), V_INK, 0.9)
            L.over(tm, V_LIT * (1 - wither) + rgb('6b5a30') * wither)
    L.over(L.blur(L.ribbon(p, w + 2.2), 0.6), V_INK, 0.95)
    dead = rgb('4d4426')
    L.over(L.ribbon(p, w), V_DEEP * (1 - wither) + dead * wither)
    up = np.where(nn[:, 1:] < 0, 1, -1) * nn
    L.over(L.ribbon(p + up * (w * 0.17)[:, None], w * 0.55), V_LEAF * (1 - wither) + dead * 1.25 * wither)
    L.over(L.ribbon(p + up * (w * 0.30)[:, None], w * 0.20), V_LIT * (1 - wither) + dead * 1.6 * wither, 0.95)
    # small leaves
    rng = random.Random(seed + 50)
    for i in range(6, m - 3, 9):
        s = 1 if rng.random() < 0.5 else -1
        dr = d[i] / (np.hypot(*d[i]) + 1e-6)
        a = math.atan2(*(nn[i] * s + dr * 0.8)[::-1])
        q = [(p[i][0] + (px * math.cos(a) - py * math.sin(a)) * 8.5, p[i][1] + (px * math.sin(a) + py * math.cos(a)) * 8.5) for px, py in ((0, 0), (.35, .3), (.75, .22), (1.1, 0), (.75, -.22), (.35, -.3))]
        lm = L.poly(q)
        L.over(L.blur(lm, 0.6), V_INK, 0.9)
        L.over(lm, (V_LEAF if i % 2 else V_LIT * 0.85) * (1 - wither) + dead * 1.3 * wither)
    # a second strand twisted around it
    tw = np.sin(k * 34 + seed) * w * 0.34
    L.over(L.ribbon(p + nn * tw[:, None], np.maximum(w * 0.17, 0.01)), V_INK, 0.55)


def flower(L, x, y, r, u, rot, t):
    if u <= 0:
        return
    s = r * (out3(u) * 1.08 if u < 1 else 1)
    for ring, (n, f, col) in enumerate(((6, 1.0, F_ROSE), (5, 0.64, F_PINK))):
        pet, hi = [], []
        for i in range(n):
            a = rot + TAU * i / n + ring * 0.5
            ca, sa = math.cos(a), math.sin(a)
            q = [(0, 0), (0.42, 0.33), (0.78, 0.33), (1.0, 0.0), (0.78, -0.33), (0.42, -0.33)]
            pet.append(curve([(x + (px * ca - py * sa) * s * f, y + (px * sa + py * ca) * s * f * 0.86) for px, py in q] + [(x, y)], 26))
            hi.append([(x + ca * s * f * 0.2, y + sa * s * f * 0.17), (x + ca * s * f * 0.82, y + sa * s * f * 0.7)])
        m = L.poly(*pet)
        L.over(L.blur(m, 0.8), F_DEEP, 0.9)
        for i, q in enumerate(pet):
            L.over(L.poly(q), col * (0.86 + 0.14 * (i % 2)))
        for h in hi:
            L.over(L.ribbon(curve(h, 6), [0.3, 1.0, 1.3, 1.2, 0.8, 0.2]), F_DEEP if ring else F_PINK, 0.55)
    c = L.dots([(x, y, s * 0.2, 1)])
    L.over(L.blur(c, 1.2), F_GOLD, 0.8)
    L.over(c, rgb('fff2b8'))


VINES = [  # control points around the target's feet (0, 0), y up is negative; (points, width, back layer?)
    ([(-40, 8), (-46, -22), (-20, -44), (10, -34), (24, -14), (6, -2)], 8.5, False),
    ([(36, 10), (44, -26), (20, -56), (-12, -48), (-24, -26), (-6, -14)], 8.0, False),
    ([(14, 14), (32, -6), (14, -22), (-14, -20), (-26, -38), (-8, -62)], 6.5, False),
    ([(-20, -8), (-38, -36), (-20, -70), (8, -74), (22, -60)], 7.5, True),
    ([(26, -10), (30, -44), (12, -78), (-10, -86), (-22, -74)], 7.0, True),
    ([(0, -12), (-10, -50), (4, -82), (22, -88)], 6.0, True),
]
BLOOMS = [(-26, -40, 11, 0), (24, -52, 13, .08), (-4, -70, 10, .16), (12, -22, 9.5, .22), (-16, -14, 8, .28), (30, -20, 7.5, .33)]


def sylvara_vines(t, front, end=V_END, whip=True):
    """origin = the target's feet, t = seconds after the arrow lands, end = when the root ends"""
    L = Layer(280, 170, 150, 132)
    if t <= 0:
        return L
    wither = smooth(prog(t, end - 0.05, end + 0.35))
    gone = prog(t, end + 0.08, end + 0.5)
    if not front:
        # broken earth + a green light under the knot
        e = smooth(clamp(t / 0.16))
        L.over(L.blob(0, 2, 62 * e + 1, 19 * e + 1, 0.8) * (0.5 + 0.5 * L.noise(7, 6)), rgb('1f3315'), 0.75 * (1 - gone))
        g = L.blob(0, 0, 58, 17, 1.6) * (0.75 + 0.25 * math.sin(t * 5))
        L.over(g, V_GLOW, 0.45 * e * (1 - wither) + 0.8 * (1 - prog(t, 0, 0.25)) * (1 - wither))
        rng = random.Random(4)
        clods = []
        for i in range(18):
            a, v = rng.uniform(-2.9, -0.2), rng.uniform(50, 130)
            x, y = math.cos(a) * v * t * 1.3 + rng.uniform(-24, 24), math.sin(a) * v * t + 240 * t * t
            if y < 6 and t < 0.8:
                s = rng.uniform(1.4, 3.2)
                clods.append([(x - s, y), (x, y - s), (x + s * 1.1, y + s * 0.2), (x, y + s)])
        if clods:
            L.over(L.poly(*clods), rgb('3a2b18'))
    if front and whip:
        # the whip: whips over from the caster's side and strikes the ground (first beat)
        gw = out3(prog(t, 0.0, 0.16))
        back = smooth(prog(t, 0.24, 0.46))
        if back < 1:
            arc = curve([(-118, 8), (-104, -44), (-66, -78 + 10 * back), (-22, -60), (6, -26), (14, 0)], 70)
            keep = max(4, int(70 * (1 - back) - 8 * back))
            tr = prog(t, 0.0, 0.34)
            for j in range(4):   # air trail of the lash
                q = arc + np.array([[-3 * j - 4, -9 * j - 7]]) * (0.4 + tr)
                q = q[: max(4, int(70 * gw))]
                w = 4.5 * np.sin(np.linspace(0.1, math.pi, len(q))) * (1 - tr)
                L.over(L.blur(L.ribbon(q, w), 0.7), V_LIT, 0.55 - 0.1 * j)
            if keep > 10:
                vine(L, arc[:keep] if back > 0 else arc, 15, gw if back <= 0 else 1, 11, 0)
            f = 1 - prog(t, 0.12, 0.40)
            if t > 0.10 and f > 0:
                L.ramp(L.blob(8, -6, 34, 26, 2) * f * 1.5, [(0, V_LEAF), (0.4, V_LIT), (0.9, WHITE)], 0.9, 0.7)
                for a in (-2.6, -2.1, -1.57, -1.05, -0.5):
                    ln = 52 * out3(prog(t, 0.10, 0.24)) * (1.35 if abs(a + 1.57) < 0.1 else 1)
                    q = [(8 + math.cos(a) * k, -4 + math.sin(a) * k) for k in np.linspace(3, ln + 3.1, 12)]
                    w = 4.6 * f * np.linspace(1, 0, 12)
                    L.over(L.blur(L.ribbon(q, w * 1.8), 1.0), V_LEAF, 0.8)
                    L.over(L.ribbon(q, w), V_GLOW)
    if gone < 1:
        A = Layer(280, 170, 150, 132)
        for i, (c, w, bk) in enumerate(VINES):
            if bk == front:
                continue
            g = out3(prog(t, 0.14 + i * 0.035, 0.52 + i * 0.035))
            if g > 0.02:
                sq = 1 - 0.07 * smooth(prog(t, 0.45, 0.62)) + 0.025 * math.sin(t * 5 + i)   # the knot tightens and breathes
                p = curve(c, 64) * np.array([[sq, 1]])
                vine(A, p, w, g, i * 7 + 1, wither, True, t * 5)
        if front:
            for bx, by in ((-40, 9), (36, 11), (14, 15)):   # soil heaped over the roots
                for j in range(7):
                    x, y, q = bx + (j - 3) * 2.6, by + 2 - 2.2 * math.sin(math.pi * j / 6), 2.4 + (j * 5 % 3) * 0.6
                    q *= out3(prog(t, 0.1, 0.25))
                    pl = [(x + math.cos(b + j) * q, y + math.sin(b + j) * q * 0.8) for b in (0, 1.2, 2.5, 3.8, 5)]
                    A.over(A.blur(A.poly(pl), 0.5), rgb('1a1209'), 0.9)
                    A.over(A.poly(pl), rgb('5b4326') * (0.8 + 0.1 * (j % 4)))
            for i, (x, y, r, d) in enumerate(BLOOMS):
                flower(A, x, y, r, clamp((t - 0.62 - d) / 0.26) * (1 if t < end else 0), i * 0.8 + 0.06 * math.sin(t * 5 + i), t)
        k = 1.0
        if gone > 0:
            k = np.clip((A.noise(6, 9) - gone * 1.15) * 6 + 0.5, 0, 1)
        L.c = L.c * (1 - (A.a * k)[..., None]) + A.c * (k[..., None] if gone > 0 else 1)
        L.a = L.a * (1 - A.a * k) + A.a * k
    if front:
        # petals: a few drift while the blossoms are open, all of them scatter at the end
        rng = random.Random(15)
        burst = t - end
        for i in range(74):
            loose = i < 16
            bx, by, _, bd = BLOOMS[i % 6]
            if loose:
                life = V_LOOP * 0.5
                n_ = math.floor((t - i * V_LOOP / 16) / V_LOOP)      # which lap this petal is on
                born = i * V_LOOP / 16 + n_ * V_LOOP
                age = (t - born) / life
                if not 0 < age < 1 or born < 0.62 or born > end:
                    continue
                x, y = bx + 24 * age + 7 * math.sin(age * 7 + i), by + 46 * age
                al = min(1, 4 * (1 - age))
            else:
                if burst <= 0 or burst > 0.85:
                    continue
                a, v = rng.uniform(-math.pi, 0.4), rng.uniform(25, 95)
                q = out3(clamp(burst / 0.7))
                x = bx + math.cos(a) * v * q + 14 * burst + 4 * math.sin(burst * 9 + i)
                y = by + math.sin(a) * v * 0.75 * q + 62 * burst * burst
                al = clamp((0.85 - burst) * 3.2)
            r, s = i + t * 5, 2.9 if i % 3 else 3.8
            fold = 0.35 + 0.6 * abs(math.sin(t * 5 + i))
            cr, sr = math.cos(r), math.sin(r)
            pts = [(x + (px * cr - py * fold * sr) * s, y + (px * sr + py * fold * cr) * s) for px, py in ((-1, 0), (-.3, .75), (.6, .6), (1.1, 0), (.6, -.6), (-.3, -.75))]
            m = L.poly(curve(pts + [pts[0]], 14))
            L.over(L.blur(m, 0.5), F_DEEP, 0.7 * al)
            L.over(m, (F_ROSE, F_PINK, F_PINK * 0.4 + F_ROSE * 0.6)[i % 3], al)
        if 0 < burst < 0.3:
            L.ramp(L.blob(0, -42, 58, 46, 2) * (1 - burst / 0.3), [(0, F_ROSE), (0.5, F_PINK), (0.95, WHITE)], 0.6, 0.8)
    return L


# ================================================================== 3 · Ancient Forge Guardian — Forge Core Detonation
M_ROCK, M_EDGE, M_DEEP, M_RED, M_ORANGE, M_YEL = rgb('2b211f'), rgb('0f0a0a'), rgb('7a1405'), rgb('e8430c'), rgb('ff9a1f'), rgb('fff0b0')
HEAT = [(0, M_DEEP), (0.3, M_RED), (0.6, M_ORANGE), (0.95, M_YEL)]


PLATES = np.random.default_rng(11).normal(size=(30, 3)).astype(np.float32)
PLATES /= np.linalg.norm(PLATES, axis=1)[:, None]
for _ in range(6):                                 # spread the plate centres
    for _i in range(30):
        _d = PLATES[_i] - PLATES
        _q = (_d ** 2).sum(1)[:, None] + 0.02
        PLATES[_i] += (_d / _q ** 1.5).sum(0) * 0.004
        PLATES[_i] /= np.linalg.norm(PLATES[_i])
PLATE_TONE = np.random.default_rng(3).uniform(0.7, 1.35, 30).astype(np.float32)
PLATE_TILT = np.random.default_rng(8).normal(0, 0.42, (30, 3)).astype(np.float32)


CORE_R, HOVER = 27, -122
DET = 1.0


def rot(v, yaw, pitch=0.35):
    c, s = math.cos(yaw), math.sin(yaw)
    x, y, z = v[..., 0] * c + v[..., 2] * s, v[..., 1], -v[..., 0] * s + v[..., 2] * c
    cp, sp = math.cos(pitch), math.sin(pitch)
    return np.stack([x, y * cp - z * sp, y * sp + z * cp], -1)


def core_heat(t):
    """cracks light up, cool down almost to black, then go white just before the drop"""
    if t < 0.42:
        return smooth(t / 0.42)
    if t < 0.74:
        return 1 - 0.86 * smooth((t - 0.42) / 0.32)
    return 0.14 + 1.25 * smooth(prog(t, 0.76, 0.98))


def guardian_core(t):
    """over the target; origin = its feet"""
    L = Layer(200, 200, 100, 170)
    if t <= 0:
        return L
    dt = t - DET
    rng = random.Random(31)
    if dt < 0:
        form = out3(prog(t, 0.02, 0.32))
        drop = prog(t, 0.88, DET) ** 2.4
        heat = core_heat(t)
        cx = (rng.uniform(-1, 1) if t > 0.74 else 0) + 1.2 * math.sin(t * 70) * smooth(prog(t, 0.72, 0.9))
        cy = HOVER + 4 * math.sin(t * 5) + (0 - HOVER - 26) * drop
        # stones pulled up from the floor
        for i in range(15):
            u = prog(t, 0.01 * i, 0.20 + 0.012 * i)
            if u >= 1 or u <= 0:
                continue
            a = TAU * i / 15
            x = math.cos(a) * 56 * (1 - u) + cx
            y = math.sin(a) * 14 * (1 - u) + (cy) * smooth(u)
            s = 2.6 + (i % 4)
            q = [(x + math.cos(u * 6 + b) * s, y + math.sin(u * 6 + b) * s) for b in (0, 1.4, 2.7, 4.1, 5.2)]
            L.over(L.blur(L.poly(q), 0.8), M_ORANGE, 0.9)
            L.over(L.poly(q), M_ROCK)
        r = CORE_R * (0.35 + 0.65 * form) * (1 + 0.10 * smooth(prog(t, 0.80, 0.98)))
        L.over(L.blob(cx, cy, r * 2.4, r * 2.2, 1.8), M_RED, 0.75 * heat * form)
        if drop > 0:
            q = np.array([(cx, cy - k) for k in np.linspace(0, 78 * drop, 14)])
            L.over(L.blur(L.ribbon(q, np.linspace(r * 1.7, 0, 14)), 2), M_ORANGE, 0.75)
            L.over(L.blur(L.ribbon(q, np.linspace(r * 0.8, 0, 14)), 1), M_YEL, 0.8)
        # a rolling boulder of basalt plates: per-pixel sphere, plates = nearest centre, cracks = the borders between them
        px0, py0 = (int(q) for q in L.px([cx - r * 1.3, cy - r * 1.3]))
        px0, py0 = max(0, px0), max(0, py0)
        X, Y = np.meshgrid(np.arange(px0, min(L.W, px0 + int(r * 2.6 * 3))), np.arange(py0, min(L.H, py0 + int(r * 2.6 * 3))))
        nx, ny = (X / 3 - L.ox - cx) / r, (Y / 3 - L.oy - cy) / r
        an = np.arctan2(ny, nx) - t * 0.7
        rim = 1 + 0.055 * np.sin(an * 3 + 1) + 0.05 * np.sin(an * 5 + 2) + 0.035 * np.sin(an * 9)
        rr = np.hypot(nx, ny) / rim
        nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
        N = np.stack([nx / rim, ny / rim, nz], -1).astype(np.float32)
        C = rot(PLATES, t * 1.6 + 0.4)
        dots_ = N @ C.T
        o = np.argpartition(-dots_, 1, axis=-1)[..., :2]
        two = np.take_along_axis(dots_, o, -1)
        ix = np.where(two[..., 0] >= two[..., 1], o[..., 0], o[..., 1])
        gapf = np.abs(two[..., 0] - two[..., 1]) + 0.03 * (L.noise(2.5, 8)[py0:py0 + X.shape[0], px0:px0 + X.shape[1]] - 0.5)
        plate = np.clip((gapf - (0.012 + 0.030 * clamp(heat))) * 34, 0, 1)
        sil = np.clip((1 - rr) * r * 3, 0, 1).astype(np.float32)
        nn_ = N + PLATE_TILT[ix]
        nn_ /= np.linalg.norm(nn_, axis=-1, keepdims=True)
        sh = 0.42 + 1.25 * np.clip(nn_ @ np.array([-0.45, -0.72, 0.52], np.float32), 0, 1)
        sh *= PLATE_TONE[ix] * (0.8 + 0.4 * L.noise(2, 3)[py0:py0 + X.shape[0], px0:px0 + X.shape[1]])
        bevel = np.clip(1 - (gapf - 0.05) * 8, 0, 1) * plate * clamp(heat)
        e = clamp(heat) * (0.55 + 0.45 * nz) * (0.75 + 0.35 * L.noise(6, 4, (0, t * 30))[py0:py0 + X.shape[0], px0:px0 + X.shape[1]]) + 0.10
        hx = np.array([h[0] for h in HEAT])
        lava = np.stack([np.interp(e, hx, [h[1][c] for h in HEAT]) for c in range(3)], -1)
        stone = np.clip(rgb('3d302d') * sh[..., None] + M_RED * 0.45 * bevel[..., None], 0, 1)
        white = clamp((heat - 1.05) * 2.2)
        col = lava * (1 - plate[..., None]) + (stone * (1 - white) + M_YEL * white) * plate[..., None]
        full = np.zeros((L.H, L.W), np.float32)
        full[py0:py0 + X.shape[0], px0:px0 + X.shape[1]] = sil
        L.over(L.blur(full, 1.1), M_EDGE, form)
        big = np.zeros((L.H, L.W, 3), np.float32)
        big[py0:py0 + X.shape[0], px0:px0 + X.shape[1]] = col
        L.over(full, big, min(1, form * 1.4))
        glow = np.zeros((L.H, L.W), np.float32)
        glow[py0:py0 + X.shape[0], px0:px0 + X.shape[1]] = sil * (1 - plate) * clamp(heat)
        L.over(L.blur(glow, 2.2), M_ORANGE, 0.75)
        rs = random.Random(5)
        d = L.dots([(cx + rs.uniform(-34, 34), cy + 30 - ((t * 60 + rs.uniform(0, 70)) % 70), rs.uniform(0.6, 1.3), 1) for _ in range(16)])
        L.over(d, M_ORANGE, clamp(heat) * form)
        return L
    # ---- detonation
    u = prog(dt, 0, 1.05)
    f = 1 - prog(dt, 0, 0.30)
    # fire body: churning, rises and dissolves into smoke
    q = prog(dt, 0, 1.0)
    g = out3(clamp(dt / 0.17))
    n = L.noise(15, 12, (0, -60 * dt)) * 0.6 + L.noise(6, 13, (6 * dt, -95 * dt)) * 0.4
    b = np.maximum(L.blob(0, -22 - 16 * q, 72 * g + 1, 50 * g + 1, 0.7), L.blob(5, -22 - 40 * g - 62 * q, (38 + 14 * q) * g + 1, 62 * g + 1, 0.7))
    smoke = np.clip((b * 1.5 - n * (0.7 + 0.5 * q) - 0.75 * q ** 1.6) * 2.6, 0, 1)
    L.over(L.blur(smoke, 0.8), rgb('1d1414'), 0.82 * (1 - smooth(prog(q, 0.55, 1))))
    L.over(np.clip(smoke * 1.4 - 0.7, 0, 1) * n, rgb('5a3a30'), 0.6 * (1 - q))
    e = np.clip(b * 1.75 - n * (0.55 + 0.9 * q) - 1.9 * q ** 1.15, 0, 1.2)
    L.ramp(e * 1.15, HEAT, 1, 0.20)
    if f > 0:
        L.ramp(L.blob(0, -20, 60, 52, 1.8) * f * 1.3, [(0, M_ORANGE), (0.5, M_YEL), (0.9, WHITE)], f, 0.6)
    # molten jets
    for i, a in enumerate((-2.5, -2.05, -1.72, -1.4, -1.05, -0.62)):
        ln = (62 + 26 * ((i * 7) % 3)) * out3(prog(dt, 0, 0.20))
        w = 9 * (1 - prog(dt, 0.04, 0.42)) * np.linspace(1, 0, 18) ** 0.8
        if w[0] <= 0.05:
            continue
        k = np.linspace(0.1, 1, 18)
        p = np.stack([np.cos(a) * ln * k, np.sin(a) * ln * k + 24 * k * k * dt * 4], 1)
        L.over(L.blur(L.ribbon(p, w * 1.5), 1.2), M_RED, 0.9)
        L.over(L.ribbon(p, w), M_ORANGE)
        L.over(L.ribbon(p, w * 0.45), M_YEL)
    # the rock's own plates fly out with a cooling rim
    rng = random.Random(9)
    for i in range(20):
        a, v0 = rng.uniform(-3.0, -0.14), rng.uniform(80, 240)
        x = math.cos(a) * v0 * dt * 0.85
        y = -18 + math.sin(a) * v0 * dt * 1.15 + 330 * dt * dt
        gy = rng.uniform(-8, 14)
        al = 1.0
        if y > gy and dt > 0.1:
            y, al = gy, clamp((0.62 + 0.02 * i - dt) * 4)
        s = rng.uniform(3.2, 8.5)
        r = rng.uniform(0, 6) + (dt if y != gy else 0.4) * rng.uniform(-9, 9)
        sides = [(b + rng.uniform(-0.2, 0.2), rng.uniform(0.75, 1.15)) for b in np.linspace(0, TAU, 6)[:-1]]
        poly = [(x + math.cos(r + b) * s * k, y + math.sin(r + b) * s * k * 0.86) for b, k in sides]
        hot = clamp(1 - dt * 1.7)
        m = L.poly(poly)
        L.over(L.blur(m, 1.1), M_ORANGE * hot + M_EDGE * (1 - hot), 0.95 * al)
        L.over(m, M_ROCK, al)
        c = np.array([x, y])
        L.over(L.poly([c + (np.array(p) - c) * 0.72 + np.array([-s * .10, -s * .16]) for p in poly]), np.clip(M_ROCK * 1.75 + M_RED * 0.35 * hot, 0, 1), al)
    d = L.dots([(math.cos(a) * v * out3(clamp(dt * 1.5)), -20 + math.sin(a) * v * 0.9 * out3(clamp(dt * 1.5)) + 45 * dt * dt - 12 * dt, r * (1 - u), 1)
                for a, v, r in [(rng.uniform(-math.pi, 0.1), rng.uniform(30, 125), rng.uniform(0.7, 1.9)) for _ in range(64)]])
    L.over(L.blur(d, 1.2), M_RED, 0.8)
    L.over(d, rgb('ffd27a'))
    return L


def guardian_ground(t):
    """under the units; origin = the target's feet"""
    L = Layer(240, 76, 120, 36)
    if t <= 0:
        return L
    fl = 0.27
    dt = t - DET
    rng = random.Random(12)
    cracks = []
    for i in range(12):
        a = TAU * i / 12 + rng.uniform(-0.18, 0.18)
        p, r = [(0.0, 0.0)], 0.0
        for _ in range(6):
            r += rng.uniform(9, 17)
            a += rng.uniform(-0.28, 0.28)
            p.append((math.cos(a) * r, math.sin(a) * r * fl))
        pts = np.concatenate([bolt(a_, b_, np.random.default_rng(i * 9 + n_), 1.6, 3)[:-1] for n_, (a_, b_) in enumerate(zip(p, p[1:]))])
        cracks.append(pts[np.linspace(0, len(pts) - 1, 30).astype(int)])
    if dt < 0:
        g = out3(prog(t, 0, 0.3))
        heat = clamp(core_heat(t))
        L.over(L.blob(0, 0, 46 * g + 1, 13 * g + 1, 0.7), M_EDGE, 0.55)     # the core's shadow = where it lands
        th = np.linspace(0, TAU, 90)
        for r, w in ((46, 1.8), (38 - 12 * prog(t, 0.72, 1), 1.0)):
            c = np.stack([np.cos(th) * r * g, np.sin(th) * r * g * fl], 1)
            m = L.ribbon(c, np.full(90, w))
            L.over(L.blur(m, 1.4), M_RED, 0.9 * (0.4 + 0.6 * heat))
            L.over(m, M_ORANGE, 0.5 + 0.5 * heat)
        for c in cracks[::2]:
            m = L.ribbon(c[: max(3, int(15 * g))], np.linspace(1.7, 0, max(3, int(15 * g))))
            L.over(m, M_ORANGE, heat)
        return L
    u = prog(dt, 0, 1.15)
    al = 1 - smooth(prog(u, 0.62, 1))
    g = out3(clamp(dt / 0.16))
    L.over(np.clip(L.blob(0, 0, 100 * g + 1, 100 * fl * g + 1, 0.7) * (0.45 + 0.75 * L.noise(9, 2)), 0, 1), M_EDGE, 0.85 * al)
    hot = clamp(1.15 - dt * 1.05)
    for i, c in enumerate(cracks):
        k = max(3, int(30 * g))
        m = L.ribbon(c[:k], (4.4 * (1 - np.linspace(0, 1, 30)) ** 0.7 + 0.15)[:k])
        L.over(L.blur(m, 0.9), M_EDGE, 0.9 * al)
        L.over(L.blur(m, 1.8), M_RED, 0.8 * hot * al)
        L.over(m, M_RED * hot + M_DEEP * (1 - hot), al)
        L.over(L.ribbon(c[:k], ((4.4 * (1 - np.linspace(0, 1, 30)) ** 0.7 + 0.15) * 0.42)[:k]), M_YEL * hot + M_RED * (1 - hot), hot * al)
    r = 30 + 84 * out3(clamp(dt / 0.46))
    w = 1 - prog(dt, 0.0, 0.46)
    if w > 0:
        th = np.linspace(0, TAU, 120)
        c = np.stack([np.cos(th) * r, np.sin(th) * r * fl], 1)
        m = L.ribbon(c, 9 * w * (0.8 + 0.25 * np.sin(th * 9)))
        L.over(L.blur(m, 2), M_RED, w)
        L.over(m, M_ORANGE, clamp(w * 1.4))
        L.over(L.ribbon(c, np.full(120, 3 * w)), M_YEL, clamp(w * 1.5))
    return L


# ================================================================== 4 · Lin Xue S2
J_INK, J_DEEP, J_JADE, J_LIT, J_WHITE = rgb('0d4a47'), rgb('168f80'), rgb('4fd9b8'), rgb('b8ffe4'), rgb('f6fffb')
J_GOLD, J_PINK = rgb('ffe09a'), rgb('ffa9c8')
C_IN, C_COLL, C_HEAL = 0.06, 0.46, 0.634


def crane(L, x, y, s, yaw, flap, bank=0.0, alpha=1.0, tint=J_WHITE):
    """a folded paper crane: 3D facets lit from the upper left (+x of the model = its heading)"""
    if alpha <= 0 or s < 0.8:
        return
    wz, wy = math.cos(flap), -math.sin(flap)
    P = dict(n=(0.55, -0.02, 0), b=(-0.45, -0.02, 0), k=(0.05, 0.30, 0), t=(0.05, -0.18, 0),
             nk=(1.05, -0.72, 0), hd=(1.38, -0.50, 0), tl=(-1.25, -0.72, 0),
             lw=(0.02, wy * 1.45 - 0.1, wz * 1.45), rw=(0.02, wy * 1.45 - 0.1, -wz * 1.45), lt=(-0.38, wy * 1.05 - 0.1, wz * 1.2), rt=(-0.38, wy * 1.05 - 0.1, -wz * 1.2))
    P = {k: rot(np.array(v, np.float32), yaw, 0.42) for k, v in P.items()}
    F = [('n', 'k', 'nk'), ('nk', 'hd', 'n'), ('b', 'k', 'tl'), ('t', 'k', 'n'), ('t', 'k', 'b'),
         ('n', 't', 'rw'), ('t', 'b', 'rw'), ('b', 'rt', 'rw'), ('n', 't', 'lw'), ('t', 'b', 'lw'), ('b', 'lt', 'lw')]
    F.sort(key=lambda f: sum(P[k][2] for k in f))
    c, sn = math.cos(bank), math.sin(bank)

    def pj(k):
        p = P[k]
        return (x + (p[0] * c - p[1] * sn) * s, y + (p[0] * sn + p[1] * c) * s)
    al = L.poly(*[[pj(k) for k in f] for f in F])
    L.over(L.blur(al, 0.7), J_INK, 0.8 * alpha)
    for f in F:
        a, b, d = (P[k] for k in f)
        n = np.cross(b - a, d - a)
        n /= np.linalg.norm(n) + 1e-6
        l = abs(float(n @ np.array([-0.35, -0.8, 0.48])))
        L.over(L.poly([pj(k) for k in f]), np.clip(tint * (0.50 + 0.55 * l) + J_JADE * 0.14 * (1 - l), 0, 1), alpha)


def linxue_cranes(t, front):
    """origin = the ally's feet"""
    L = Layer(190, 210, 95, 182)
    if t < C_IN:
        return L
    N = 6
    ang = 4.4 * (t - C_IN) + 9.5 * smooth(prog(t, C_COLL - 0.06, C_HEAL)) * 0.6
    col = smooth(prog(t, C_COLL, C_HEAL))
    arrive = out3(prog(t, C_IN, 0.32))
    R = (58 + 34 * (1 - arrive)) * (1 - 0.93 * col)

    def orbit(a, k=0.0):
        r = R * (1 - 0.10 * k)
        return math.cos(a) * r, -38 - 5 * math.sin(a * 2 + 1) * (1 - col) - 14 * col + math.sin(a) * r * 0.34

    if t < C_HEAL + 0.03:
        vis = min(1, arrive * 1.4)
        # twin ribbons behind the cranes: jade (wide) and gold (thin)
        n = 130
        a = ang - np.linspace(0, TAU * 0.93, n)
        for (wide, c0, c1, off) in ((6.5, J_DEEP, J_JADE, 0.0), (2.6, J_GOLD, WHITE, 4.6)):
            P = np.array([orbit(q, k) for q, k in zip(a, np.linspace(0, 1, n))])
            P[:, 1] += off + 1.8 * np.sin(np.linspace(0, 20, n) + t * 9) * (1 if off else -1)
            w = wide * (1 - 0.86 * np.linspace(0, 1, n)) * vis * (1 - 0.5 * col)
            sel = np.sin(a) > 0
            sel = sel if front else ~sel
            run = np.flatnonzero(np.diff(np.concatenate([[0], sel.astype(int), [0]])))
            for i, j in zip(run[::2], run[1::2]):
                j = min(n, j + 1)
                if j - i < 3:
                    continue
                m = L.ribbon(P[i:j], w[i:j] + 1.4)
                L.over(L.blur(m, 1.4), J_INK, 0.55 * vis)
                L.over(L.ribbon(P[i:j], w[i:j]), c0, 0.95 * vis)
                L.over(L.ribbon(P[i:j], w[i:j] * 0.45), c1, vis)
        for i in range(N):
            q = ang - TAU * i / N * 0.93
            if (math.sin(q) > 0) != front:
                continue
            x, y = orbit(q)
            crane(L, x, y, (13.5 + 2.4 * math.sin(q)) * (1 - 0.62 * col), -(q + math.pi / 2), 0.35 + 0.55 * math.sin(t * 19 + i * 1.7), 0, vis)
    if front and C_COLL < t < C_HEAL + 0.02:
        L.ramp(L.blob(0, -48, 10 + 24 * col, 10 + 24 * col, 1.8) * col * 1.2, [(0, J_JADE), (0.5, J_LIT), (0.9, WHITE)], 1, 0.6)
    # ---- the heal
    dt = t - C_HEAL
    if dt < 0:
        return L
    rise = out3(prog(dt, 0, 0.14))
    life = 1 - smooth(prog(dt, 0.20, 0.72))
    if not front:
        for k, (r1, w0) in enumerate(((84, 7), (56, 4))):      # flat light rings
            u = prog(dt, 0.05 * k, 0.55 + 0.05 * k)
            if 0 < u < 1:
                th = np.linspace(0, TAU, 110)
                r = 14 + (r1 - 14) * out3(u)
                c = np.stack([np.cos(th) * r, np.sin(th) * r * 0.27], 1)
                m = L.ribbon(c, np.full(110, w0 * (1 - u)))
                L.over(L.blur(m, 1.6), J_DEEP, 0.8 * (1 - u))
                L.over(m, J_LIT)
        L.over(L.blob(0, 0, 62, 17, 1.3), J_LIT, 0.75 * life)
        if life > 0:                                            # pillar: soft body with rising streaks, behind the ally
            H = 176 * rise
            W = 27 * (0.35 + 0.65 * life)
            m = L.poly([(-W, 2), (-W * 0.72, -H), (W * 0.72, -H), (W, 2)])
            top = np.clip((np.linspace(-182, 28, L.H)[:, None] + 178) / 90, 0, 1).astype(np.float32)
            s = cv2.resize(L.noise(4, 21, (0, -260 * dt))[::8], (L.W, L.H))  # stretched = vertical streaks
            L.over(L.blur(m, 5) * top, J_DEEP, 0.55 * life)
            L.over(L.blur(m, 2) * top * (0.45 + 0.55 * s), J_JADE, 0.95 * life)
            m2 = L.poly([(-W * .5, 2), (-W * .3, -H), (W * .3, -H), (W * .5, 2)])
            L.over(L.blur(m2, 2.4) * top, J_WHITE, 0.95 * life)
    else:
        f = 1 - prog(dt, 0, 0.20)
        if f > 0:
            L.ramp(L.blob(0, -36, 40, 44, 1.9) * f * 1.15, [(0, J_JADE), (0.5, J_LIT), (0.95, WHITE)], 0.9 * f, 0.7)
        # three cranes leave upward in a widening spiral
        for i in range(3):
            u = prog(dt, 0.02 + 0.05 * i, 0.82 + 0.05 * i)
            if not 0 < u < 1:
                continue
            tr = []
            for k in range(20):
                v = max(0, u - k * 0.018)
                a = TAU * i / 3 + 5.2 * v
                tr.append((math.cos(a) * (12 + 48 * v), -44 - 118 * out3(v) + math.sin(a) * 9))
            al = clamp((1 - u) * 3)
            w = np.linspace(3.4, 0, 20)
            L.over(L.blur(L.ribbon(tr, w + 1), 1), J_DEEP, 0.7 * al)
            L.over(L.ribbon(tr, w), J_LIT, al)
            dx = tr[0][0] - tr[3][0]
            crane(L, *tr[0], 13, 0.25 if dx >= 0 else math.pi - 0.25, 0.3 + 0.6 * math.sin(t * 18 + i * 2), -0.35 if dx >= 0 else 0.35, al)
        # paper scraps + petals float down
        rng = random.Random(6)
        for i in range(34):
            a, v = rng.uniform(-math.pi, 0), rng.uniform(26, 88)
            q = out3(clamp(dt / 0.6))
            x, y = math.cos(a) * v * q + 5 * math.sin(dt * 6 + i), -40 + math.sin(a) * v * 0.8 * q + 44 * dt * dt
            al = clamp((1.05 - dt) * 2.4)
            r, s, fo = i + dt * 6, rng.uniform(1.9, 3.3), 0.3 + 0.7 * abs(math.sin(dt * 7 + i))
            pts = [(x + (px * math.cos(r) - py * fo * math.sin(r)) * s, y + (px * math.sin(r) + py * fo * math.cos(r)) * s) for px, py in ((-1, -.6), (.9, -.7), (1, .6), (-.8, .8))]
            m = L.poly(pts)
            L.over(L.blur(m, 0.6), J_INK, 0.6 * al)
            L.over(m, J_PINK if i % 3 == 0 else J_WHITE * (0.86 + 0.14 * (i % 2)), al)
        d = L.dots([(rng.uniform(-40, 40), 4 - ((dt * rng.uniform(70, 130) + rng.uniform(0, 60)) % 130), rng.uniform(0.7, 1.6), 1) for _ in range(26)])
        L.over(L.blur(d, 1.1), J_DEEP, 0.7 * life)
        L.over(d, J_LIT, life)
    return L


# ================================================================== 5 · Sylas Ult
D_INK, D_DEEP, D_TEAL, D_CYAN, D_ICE = rgb('04161c'), rgb('0b4a55'), rgb('1fa5a8'), rgb('7deee0'), rgb('eafffb')
Y_FIRE = 1.76
RINGS = ((30, 24, 0.60), (64, 31, 0.84), (102, 38, 1.08))     # distance ahead of the tip, radius, when it opens


def ring3(cx, r, th, sq=0.36):
    """a ring standing across the shot, seen from the side"""
    return np.stack([cx + np.cos(th) * r * sq, np.sin(th) * r], -1)


def sylas_rings(t, front):
    """origin = the crossbow tip"""
    L = Layer(200, 120, 34, 60)
    if t < 0.56:
        return L
    dt = t - Y_FIRE
    for i, (cx, r, on) in enumerate(RINGS):
        u = prog(t, on, on + 0.26)
        if u <= 0:
            continue
        hit = dt - 0.02 * i
        spin = (1, -1.3, 1.6)[i] * (1.1 * (t - on) + 3.2 * max(0, t - 1.2) ** 2)
        if hit < 0:
            rr = r * (0.3 + 0.7 * out3(u)) * (1 - 0.05 * math.sin(t * 9 + i) * u) * (1 - 0.10 * prog(t, 1.52, Y_FIRE))
            glow = 0.6 + 0.4 * prog(t, 1.2, Y_FIRE)
            half = (math.pi / 2, 3 * math.pi / 2) if not front else (-math.pi / 2, math.pi / 2)
            th = np.linspace(*half, 60)
            for scale, w, c0, c1 in ((1.0, 7.0, D_DEEP, D_CYAN), (0.76, 2.2, D_TEAL, D_ICE)):
                p = ring3(cx, rr * scale, th)
                m = L.ribbon(p, np.full(60, w * u + 1.6))
                L.over(L.blur(m, 2.2), D_TEAL, 0.55 * u * glow)
                L.over(L.blur(m, 0.7), D_INK, 0.95 * u)
                L.over(L.ribbon(p, np.full(60, w * u)), c0, u)
                edge = ring3(cx, rr * scale + w * 0.34, th)
                L.over(L.ribbon(edge, np.full(60, w * 0.26)), c1, u * glow)
            # rune plates turning on the ring
            for k in range(12):
                a = (TAU * k / 12 + spin + math.pi / 2) % TAU - math.pi / 2
                if (math.cos(a) > 0) != front:
                    continue
                d = 0.055 if k % 3 else 0.12
                q = [ring3(cx, rr * f, np.array(a + s))for f, s in ((1.13, -d), (1.17, d), (0.93, d), (0.90, -d))]
                L.over(L.blur(L.poly(q), 0.6), D_INK, u)
                L.over(L.poly(q), D_CYAN if k % 3 else D_ICE, u * glow)
        elif hit < 0.62:
            # the bolt breaks the ring: flash, then pieces drift outward
            q = hit / 0.62
            if hit < 0.16:
                th = np.linspace(0, TAU, 90)
                p = ring3(cx, r * (1 + 0.42 * out3(hit / 0.16)), th)
                k = 1 - hit / 0.16
                if front:
                    L.over(L.blur(L.ribbon(p, np.full(90, 8 * k)), 1.6), D_TEAL, k)
                    L.over(L.ribbon(p, np.full(90, 4 * k)), D_ICE, k)
            rng = random.Random(40 + i)
            for k in range(16):
                a = TAU * k / 16 + rng.uniform(-0.1, 0.1)
                if (math.cos(a) > 0) != front:
                    continue
                v = 1 + rng.uniform(0.35, 1.0) * out3(q)
                c = ring3(cx, r * v, np.array(a)) + np.array([rng.uniform(8, 34) * out3(q), 26 * q * q])
                s, ro = rng.uniform(2.4, 5.4) * (1 - 0.55 * q), rng.uniform(0, 6) + 8 * q
                pts = [c + np.array([math.cos(ro + b) * s * f, math.sin(ro + b) * s * f]) for b, f in ((0, 1.3), (1.9, .7), (3.2, 1.0), (4.8, .55))]
                al = clamp((1 - q) * 2.2)
                L.over(L.blur(L.poly(pts), 0.7), D_INK, al)
                L.over(L.poly(pts), (D_TEAL, D_CYAN, D_DEEP)[k % 3], al)
    if not front:
        return L
    if dt < 0:
        g = prog(t, 0.56, Y_FIRE)
        # lightning linking tip -> rings, re-drawn every other frame
        step = int(t * 15)
        on = [c for c, _, o in RINGS if t > o + 0.12]
        rr = {c: r for c, r, _ in RINGS}
        for j, c in enumerate(on):
            prev = on[j - 1] if j else None
            for m_ in range(2):
                rng = random.Random(step * 13 + j * 5 + m_)
                s = 1 if m_ else -1
                a = (0, 0) if prev is None else (prev, s * rr[prev] * 0.95)
                b = (c, s * rr[c] * 0.95)
                p = bolt(a, b, rng, 7)
                w = np.full(len(p), 1.5)
                L.over(L.blur(L.ribbon(p, w * 2.6), 1.1), D_TEAL, 0.85)
                L.over(L.ribbon(p, w), D_ICE)
        # aiming line through the rings + the charge at the tip
        if len(on) == 3:
            k = prog(t, 1.22, Y_FIRE)
            L.over(L.ribbon([(0, 0), (60, 0), (150, 0)], [2.2 * k, 1.4 * k, 0.1]), D_ICE, 0.8 * k)
        e = L.blob(0, 0, 12 + 15 * g, 12 + 15 * g, 1.7)
        L.ramp(e * (0.75 + 0.5 * g), [(0, D_DEEP), (0.3, D_TEAL), (0.6, D_CYAN), (0.95, WHITE)], 0.95, 0.5)
        rng = random.Random(2)
        pts = []
        for i in range(24):
            a, ph, d0 = rng.uniform(0, TAU), rng.random(), rng.uniform(26, 54)
            v = (t * 1.7 + ph) % 1
            pts.append((math.cos(a + v) * d0 * (1 - v), math.sin(a + v) * d0 * (1 - v), 1.4 * math.sin(math.pi * v), 1))
        d = L.dots(pts)
        L.over(L.blur(d, 0.9), D_TEAL, 0.9)
        L.over(d, D_ICE)
    elif dt < 0.2:
        k = 1 - dt / 0.2
        L.ramp(L.blob(8, 0, 44, 30, 2) * k * 1.3, [(0, D_TEAL), (0.5, D_CYAN), (0.9, WHITE)], k, 0.6)
    return L


def sylas_lance(t, dist, flight):
    """origin = the crossbow tip: the execution bolt as one lance of light, and the wake it leaves"""
    L = Layer(dist + 40, 70, 10, 35)
    dt = t - Y_FIRE
    if not 0 <= dt < flight + 0.42:
        return L
    head = dist * clamp(dt / flight)
    fade = 1 - prog(dt, flight * 0.8, flight + 0.40)
    n = 60
    k = np.linspace(0, 1, n)                     # tail -> head
    x = head * k
    w = 15 * fade ** 1.3 * np.clip(k * 1.1, 0.12, 1) ** 0.8 * np.clip((1 - k) * 16, 0, 1) ** 0.7
    p = np.stack([x, np.zeros(n)], 1)
    if head > 4:
        m = L.ribbon(p, w * 1.7)
        L.over(L.blur(m, 3), D_TEAL, 0.9 * fade)
        L.over(L.ribbon(p, w * 1.2), D_INK, 0.85 * fade)
        L.over(L.ribbon(p, w * 0.95), D_TEAL, fade)
        L.over(L.ribbon(p, w * 0.6), D_CYAN, fade)
        L.over(L.ribbon(p, w * 0.32), WHITE, fade)
        # torn shadow wisps peel off the shot
        rw = random.Random(12)
        for q_ in range(13):
            x0 = rw.uniform(0, dist * 0.9)
            age = dt - flight * x0 / dist
            if age <= 0:
                continue
            sd = 1 if q_ % 2 else -1
            kk = np.linspace(0, 1, 18)
            ln = rw.uniform(34, 70) * out3(clamp(age / 0.12))
            q = np.stack([x0 - ln * 0.4 + ln * kk, sd * (4 + (2 + 30 * age) * (1 - kk) * rw.uniform(0.4, 1.1))], 1)
            ww = 7.5 * np.sin(np.pi * kk) ** 1.4 * clamp(1 - age / 0.34)
            L.over(L.blur(L.ribbon(q, ww + 0.8), 0.6), D_INK, 0.9)
            L.over(L.ribbon(q, ww * 0.5), D_TEAL if q_ % 3 else D_CYAN)
    rng = random.Random(3)
    d = L.dots([(rng.uniform(0, dist) * 1.0, rng.uniform(-10, 10) * (1 + 1.6 * dt), rng.uniform(0.7, 1.6) * fade, 1) for _ in range(44)])
    d *= (np.arange(L.W)[None, :] < (head + 10) * 3)
    L.over(L.blur(d, 0.8), D_TEAL, fade)
    L.over(d, D_ICE, fade)
    return L


# ================================================================== compositor (real sheets, clips, maps, FxDef boxes)
class Stage:
    def __init__(self, data, w, h, zoom, bg, bg_x, cy_img):
        self.d, self.w, self.h, self.z = data, w, h, zoom
        self.imgs = {}
        im = cv2.cvtColor(cv2.imread(f'{PUB}/backgrounds/{bg}.webp'), cv2.COLOR_BGR2RGB)
        k = im.shape[1] / (16 * CELL)             # the map spans 16 cells
        x0, y0 = int(bg_x * k), int(cy_img - h * 0.72 * k)
        self.bg = cv2.resize(im[y0:y0 + int(h * k), x0:x0 + int(w * k)], (int(w * zoom), int(h * zoom)), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        self.cy = h * 0.72                        # centre line of the lane

    def img(self, f):
        if f not in self.imgs:
            self.imgs[f] = np.array(Image.open(f'{PUB}/sprites/{f}').convert('RGBA'))
        return self.imgs[f]

    def paste(self, cv, im, x, y, w, h, flip=False, add=False, alpha=1.0, near=False):
        """im with its box's top-left at (x, y), size (w, h), in atlas px"""
        z = self.z
        W, H = max(1, round(w * z)), max(1, round(h * z))
        p = im.astype(np.float32)
        p[..., :3] *= p[..., 3:] / 255
        p = cv2.resize(p, (W, H), interpolation=cv2.INTER_NEAREST if near else cv2.INTER_AREA if W < im.shape[1] else cv2.INTER_LINEAR)
        if flip:
            p = p[:, ::-1]
        X, Y = round(x * z), round(y * z)
        a, b, c, d = max(0, Y), min(cv.shape[0], Y + H), max(0, X), min(cv.shape[1], X + W)
        if a >= b or c >= d:
            return
        q = p[a - Y:b - Y, c - X:d - X] * alpha
        s = cv[a:b, c:d]
        cv[a:b, c:d] = np.minimum(255, s + q[..., :3]) if add else s * (1 - q[..., 3:] / 255) + q[..., :3]

    def unit(self, cv, sheet, anim, i, x, flip=False, dx=0):
        s = self.d['sheets'][sheet]
        im = self.img(sheet)
        fw, fh = im.shape[1] // s['cols'], im.shape[0] // s['rows']
        a = s['anims'][anim]
        fr = im[a['row'] * fh:(a['row'] + 1) * fh, i * fw:(i + 1) * fw]
        k = s.get('displayScale') or 1
        cw, ch = s['cellW'] * k, s['cellH'] * k
        # soft contact shadow, feet = 77.25 % of the cell like the board
        foot = self.cy + 0.2725 * CELL
        sh = np.zeros((60, 240, 4), np.uint8)
        cv2.ellipse(sh, (120, 30), (96, 20), 0, 0, 360, (0, 0, 0, 120), -1)
        sw = 62 if cw < 270 else 190
        self.paste(cv, cv2.GaussianBlur(sh, (0, 0), 6), x - sw / 2 + dx, foot - sw * 0.125, sw, sw * 0.25)
        self.paste(cv, fr, x - cw / 2 + (-dx if flip else dx), self.cy + 0.46 * CELL - ch, cw, ch, flip, near=bool(s.get('pixelated')))

    def loop(self, sheet, t):
        s = self.d['sheets'][sheet]['anims']['idle']
        i = int(t * 1000 / s.get('ms', 150)) % s['frames']
        return (s.get('seq') or list(range(s['frames'])))[i % len(s.get('seq') or range(s['frames']))]

    def fx(self, cv, name, x, t0, t, flip=False, until=None):
        """a shipped effect: same box as fxPlacement / fxPoseAt"""
        d = self.d['fx'][name]
        ms = (t - t0) * 1000 - d.get('delayMs', 0)
        play = d['frameMs'] * d['frames'] * d.get('repeat', 1)
        if ms < 0 or ms >= play + d.get('fadeOutMs', 0) or (until and t > until):
            return
        i = min(d['frames'] - 1, int(ms / d['frameMs']) % d['frames']) if ms < play else d['frames'] - 1
        al = d.get('opacity', 1) * (1 if ms < play else 1 - (ms - play) / d['fadeOutMs'])
        im = self.img(d['file'])
        fw = im.shape[1] // d.get('stripFrames', d['frames'])
        i += d.get('from', 0)
        w = d['fitCells'] * CELL if 'fitCells' in d else d['w'] * 1.25 * d.get('scale', 1) * 1.5 / 100 * CELL
        h = d['fitRows'] * CELL if 'fitRows' in d else w * d['h'] / d['w']
        px, py = d.get('pivot', [0.5, 0.5])
        ox, oy = d['off']
        cx, cy = x + (-ox if flip else ox) / 100 * CELL, self.cy + oy / 100 * CELL
        self.paste(cv, im[:, i * fw:(i + 1) * fw], cx - w * ((1 - px) if flip else px), cy - h * py, w, h, flip, d.get('blend') == 'add', al, bool(d.get('pixelated')))

    def shot(self, cv, name, x0, x1, t0, flight, t):
        d = self.d['fx'][name]
        u = (t - t0) / flight
        if not 0 <= u < 1 + 0.14 / flight:
            return
        n = d['frames']
        i = n - 1 if u >= 1 else min(max(n - 2, 0), int(u * (n - 1)))
        im = self.img(d['file'])
        fw = im.shape[1] // d.get('stripFrames', n)
        w = d['w'] * 1.25 * d.get('scale', 1) * 1.3 / 100 * CELL
        h = w * d['h'] / d['w']
        mx, my = d.get('muzzle', [0, 0])
        a = np.array([x0 + mx / 100 * CELL, self.cy - 0.08 * CELL + my / 100 * CELL])
        p = a + (np.array([x1, self.cy - 0.08 * CELL]) - a) * min(1, u)
        self.paste(cv, im[:, i * fw:(i + 1) * fw], p[0] - w / 2, p[1] - h / 2, w, h)

    def layer(self, cv, L, x, y, flip=False):
        """a sample layer whose origin sits at (x, y) atlas px"""
        if L.a.max() < 0.004:
            return
        im = L.image()
        w, h = im.shape[1] / S, im.shape[0] / S
        self.paste(cv, im, x - ((w - L.ox) if flip else L.ox), y - L.oy, w, h, flip)


def clip_frame(clip, t):
    """art column of a stepped clip at t, None once it is over"""
    acc = 0
    steps = clip.get('steps') or [clip['ms']] * clip['frames']
    for i, s in enumerate(steps):
        acc += s / 1000
        if t < acc:
            return (clip.get('seq') or list(range(len(steps))))[i]
    return None


def shake(t, t0, px, ms):
    u = (t - t0) * 1000 / ms
    return (0, 0) if not 0 <= u < 1 else (px * (1 - u) * math.sin(u * 40), px * (1 - u) * math.cos(u * 33) * 0.6)


def scene(name, data):
    """-> (seconds, title, draw(t, after) -> image)"""
    P = dict(raven=(400, 250, 'forest-1', 420), sylvara=(400, 250, 'forest-1', 420), guardian=(520, 300, 'equipment-hunt', 330),
             linxue=(400, 250, 'misty-1', 420), sylas=(500, 250, 'twilight-1', 360))[name]
    st = Stage(data, P[0], P[1], 2.0, P[2], P[3], 700)
    foot, mid = st.cy + 0.2725 * CELL, st.cy - 14
    WOLF, KAEL = 'enemy-fa-alpha-wolf.png', 'hero-kael.png'
    LEAD = 0.35                                    # a moment of idle before the cast

    def hero(cv, sheet, anim, x, t, dx=0):
        c = data['sheets'][sheet]['anims'][anim]
        i = clip_frame(c, t) if t >= 0 else None
        st.unit(cv, sheet, anim if i is not None else 'idle', i if i is not None else st.loop(sheet, t + 9), x, dx=dx)

    def foe(cv, x, t, hit, sheet=WOLF, flip=True):
        h = data['sheets'][sheet]['anims']['hurt']
        i = clip_frame(h, t - hit) if t >= hit else None
        st.unit(cv, sheet, 'hurt' if i is not None else 'idle', i if i is not None else st.loop(sheet, t + 9.3), x, flip)

    def draw(t, after):
        t -= LEAD
        cv = st.bg.copy()
        sk = (0, 0)
        if name == 'raven':
            a, b = 150, 230
            if after:
                st.layer(cv, raven_ring(t, False), a, foot)
            foe(cv, b, t, 0.495)
            hero(cv, 'hero-raven.png', 'skill2', a, t)
            if after:
                st.layer(cv, raven_ring(t, True), a, foot)
                st.layer(cv, raven_burst(t), b, mid)
            else:
                st.fx(cv, 'rv-s2-slash', a, 0.46, t)
                st.fx(cv, 'rv-s2-hit', b, 0.495, t)
            sk = shake(t, 0.495, 8, 220)
        elif name == 'sylvara':
            a, b = 60, 300
            fl = 0.1 + 0.06 * 3
            hit = 0.333 + fl
            st.fx(cv, 'sy2-s2-aura', a, 0.06, t)
            if after:
                st.layer(cv, sylvara_vines(t - hit, False), b, foot)
            foe(cv, b, t, hit)
            hero(cv, 'hero-sylvara.png', 'skill2', a, t)
            st.fx(cv, 'sy2-s2-release', a, 0.333, t)
            st.shot(cv, 'sw-s2-projectile', a, b, 0.333, fl, t)
            if after:
                st.layer(cv, sylvara_vines(t - hit, True), b, foot)
            else:
                st.fx(cv, 'sw-s2-impact', b, hit, t)
                st.fx(cv, 'sw-s2-root-start', b, hit, t)
                loop = data['fx']['sw-s2-root-loop']
                if hit + 0.5 <= t < hit + 2:
                    k = (t - hit - 0.5) % (loop['frames'] * 0.1)
                    st.fx(cv, 'sw-s2-root-loop', b, t - k - 0.5, t)
            sk = shake(t, hit + 0.12, 6, 200) if after else (0, 0)
        elif name == 'guardian':
            g, targets = 420, ((84, KAEL), (206, 'hero-linxue.png'))
            for x, _ in targets:
                if after:
                    st.layer(cv, guardian_ground(t), x, foot)
                else:
                    st.fx(cv, 'forge-core-warning', x, 0, t)
                    st.fx(cv, 'forge-core-explosion', x, 0.8, t)
            st.fx(cv, 'forge-core-body-charge', g, 0, t, True)
            c = data['sheets']['enemy-ancient-forge-guardian.png']['anims']['core']
            i = clip_frame(c, t) if t >= 0 else None
            st.unit(cv, 'enemy-ancient-forge-guardian.png', 'core' if i is not None else 'idle', i if i is not None else st.loop('enemy-ancient-forge-guardian.png', t + 9), g, True)
            for v in ('rear', 'mid', 'front'):
                st.fx(cv, f'forge-core-vent-{v}', g, 0, t, True)
            for x, s in targets:
                foe(cv, x, t, 1.0, s, False)
            if after:
                for x, _ in targets:
                    st.layer(cv, guardian_core(t), x, foot)
            sk = shake(t, 1.0, 11, 340)
        elif name == 'linxue':
            a, b = 110, 265
            if after:
                st.layer(cv, linxue_cranes(t, False), b, foot)
            else:
                st.fx(cv, 'lx-s2-main', b, 0.334, t)
            st.unit(cv, KAEL, 'idle', st.loop(KAEL, t + 9), b)
            hero(cv, 'hero-linxue.png', 'skill2', a, t)
            if after:
                st.layer(cv, linxue_cranes(t, True), b, foot)
            st.fx(cv, 'lx-s2-guard', b, 0.801, t, until=2.4)
        else:
            a, b = 104, 424
            flight = (0.1 + 0.06 * 4) / data['sylasSpeed']
            hit = Y_FIRE + flight
            rt = data['sheets']['hero-sylas.png']['anims']['ult']
            acc, pos = 0, 0.0
            for i, s in enumerate(rt['steps']):
                if t * 1000 < acc + s:
                    pos = i + max(0, t * 1000 - acc) / s
                    break
                acc += s
                pos = i + 1
            root = float(np.interp(pos, [r[0] for r in rt['root']], [r[1] for r in rt['root']])) if t > 0 else 0
            tip = (a + 43.4 / 100 * CELL, st.cy - 31.5 / 100 * CELL)
            st.fx(cv, 'sy-ult-aura', a, 0.56, t)
            if after:
                st.layer(cv, sylas_rings(t, False), *tip)
            foe(cv, b, t, hit)
            hero(cv, 'hero-sylas.png', 'ult', a, t, dx=root)
            st.fx(cv, 'sy-ult-lock', b, 0, t, until=hit)
            if after:
                st.layer(cv, sylas_lance(t, round(b - tip[0]), flight), *tip)
                st.layer(cv, sylas_rings(t, True), *tip)
            else:
                st.fx(cv, 'sy-ult-charge', a, 0.56, t)
                st.shot(cv, 'sy-ult-bolt', a, b, Y_FIRE, flight, t)
            st.fx(cv, 'sy-ult-impact', b, hit, t)
            st.fx(cv, 'sy-ult-flash', b, hit, t)
            sk = shake(t, hit, 12, 420)
        if sk != (0, 0):
            cv = cv2.warpAffine(cv, np.float32([[1, 0, sk[0]], [0, 1, sk[1]]]), (cv.shape[1], cv.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        return np.clip(cv, 0, 255).astype(np.uint8)
    info = dict(raven=(2.1, 'เรเวน · S2 กวาดโลหิต'), sylvara=(3.8, 'ซิลวารา · S2 พันธนาการพฤกษา'), guardian=(2.8, 'Ancient Forge Guardian · Forge Core Detonation'),
                linxue=(2.6, 'หลินเสวี่ย · S2 ประสานวิญญาณ'), sylas=(3.4, 'ไซลาส · อัลติ ประหารรัตติกาล'))[name]
    return info[0], info[1], draw, LEAD


def font(sz):
    return ImageFont.truetype(FONT, sz)


FONT = os.environ.get('VFX_FONT', '/usr/share/fonts/opentype/tlwg/Loma-Bold.otf')


def frame_pair(draw, title, t):
    a, b = draw(t, False), draw(t, True)
    h, w = a.shape[:2]
    im = Image.new('RGB', (w * 2 + 6, h + 52), (15, 12, 14))
    im.paste(Image.fromarray(a), (0, 52))
    im.paste(Image.fromarray(b), (w + 6, 52))
    d = ImageDraw.Draw(im)
    d.text((16, 9), f'{title}   |   เดิม', font=font(25), fill=(190, 182, 176))
    d.text((w + 22, 9), 'ตัวอย่างใหม่', font=font(25), fill=(255, 214, 140))
    return im


def main():
    data = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    names = [sys.argv[3]] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else ['raven', 'sylvara', 'guardian', 'linxue', 'sylas']
    os.makedirs(out, exist_ok=True)
    for name in names:
        dur, title, draw, lead = scene(name, data)
        if '--sheet' in sys.argv:                  # only the new side, evenly spaced: for checking the drawing
            t0, t1, n = (float(v) for v in sys.argv[sys.argv.index('--sheet') + 1:][:3])
            ims = [Image.fromarray(draw(lead + t0 + (t1 - t0) * i / (n - 1), True)) for i in range(int(n))]
            w, h = (int(v * 0.8) for v in ims[0].size)
            sh = Image.new('RGB', (w * 3, h * math.ceil(n / 3)))
            for i, im in enumerate(ims):
                sh.paste(im.resize((w, h), Image.LANCZOS), (i % 3 * w, i // 3 * h))
            sh.save(f'{out}/{name}-sheet.jpg', quality=88)
            continue
        n = int(dur * FPS)
        with Pool(4) as pool:
            frames = pool.starmap(render, [(name, data, i / FPS) for i in range(n)], chunksize=4)
        H, W = (v // 2 * 2 for v in frames[0].shape[:2])
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f'{out}/{name}.mp4'], stdin=subprocess.PIPE)
        for f in frames:
            ff.stdin.write(f[:H, :W].tobytes())
        ff.stdin.close()
        ff.wait()
        print(name, n, (W, H), flush=True)


_SCENE = {}


def render(name, data, t):
    if name not in _SCENE:
        cv2.setNumThreads(1)
        _SCENE[name] = scene(name, data)
    _, title, draw, _ = _SCENE[name]
    return np.array(frame_pair(draw, title, t))


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main()
