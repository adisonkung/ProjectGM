"""Vaelric S1 Phantom Crossing — a pane of black glass stands where the target is; he goes through it. It holds together for
one breath, then hangs in the air in shards that still show a red sky. Draft: the shards are drawn in code."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Fluid, Sim, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, smoke, smooth, sparks, sstep)
from extra import cover, window

INK, NIGHT, CRIM, SCAR, PALE = hexc('040205'), hexc('17070f'), hexc('8d0a1e'), hexc('ff2d3f'), hexc('fff1ee')
BLOOD = [(0, CRIM * 0), (.12, CRIM * .7), (.4, CRIM * 1.3), (.8, SCAR * 1.3), (1.4, SCAR * 2.6 + PALE * .4), (2.6, PALE * 5), (4, PALE * 9)]
SILVER = [(0, NIGHT * 0), (.3, CRIM * .4 + PALE * .05), (.8, SCAR * .5 + PALE * .6), (1.5, PALE * 2.4), (3, PALE * 7)]
F = 1 / 40
WD, HT, TOP = 41, 62, -20                                                    # half width, half height and middle of the pane
BREAK = .10                                                                  # the last of the three hits


class HD(kit.HD):
    burn = (.14, .10, .11)


def clip_poly(p, a, n):
    """the part of a convex polygon where (x - a) . n <= 0"""
    out = []
    for i in range(len(p)):
        q, r = p[i], p[(i + 1) % len(p)]
        dq, dr = float((q - a) @ n), float((r - a) @ n)
        if dq <= 0:
            out.append(q)
        if dq * dr < 0:
            out.append(q + (r - q) * dq / (dq - dr))
    return out


def shards(n=52, seed=5):
    """the pane broken from the wound outward: (corners round their middle, middle)"""
    r = random.Random(seed)
    pts = []
    for i in range(n):
        d, a = r.random() ** .95, r.uniform(0, TAU)
        pts.append(np.array([math.cos(a) * d * WD * 1.12, TOP + 14 + math.sin(a) * d * HT * 1.15]))
    pane = [np.array(q, float) for q in ((-WD * .80, TOP - HT * .86), (0, TOP - HT * 1.08), (WD * .80, TOP - HT * .86), (WD, TOP - HT * .3), (WD * .92, TOP + HT), (-WD * .92, TOP + HT), (-WD, TOP - HT * .3))]
    out = []
    for i, c in enumerate(pts):
        p = pane
        for j, o in enumerate(pts):
            if i != j and len(p) > 2:
                p = clip_poly(p, (c + o) / 2, o - c)
        if len(p) > 2:
            p = np.array(p)
            m = p.mean(0)
            out.append((p - m, m))
    return out


PANE = shards()


def shard(L, p, x, y, a, turn, seed, t, light, alpha, home):
    """one piece of the mirror. turn = how far it has tumbled; what it shows slides as it turns"""
    c, s = math.cos(a), math.sin(a)
    q = p * np.array([math.cos(turn), 1.0])
    q = np.stack([q[:, 0] * c - q[:, 1] * s + x, q[:, 0] * s + q[:, 1] * c + y], 1)
    sl = window(L, q.min(0) - 2, q.max(0) + 2)
    if sl is None or alpha <= .01:
        return
    m = np.zeros((L.H, L.W), np.uint8)
    cv2.fillPoly(m, [np.round(L.to(q) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    e = np.zeros((L.H, L.W), np.uint8)
    z = np.round(L.to(q) * 16).astype(int)
    for i in range(len(q)):                                                  # only the bevels that face the light flash
        d = q[(i + 1) % len(q)] - q[i]
        n = np.array([d[1], -d[0]]) / (np.hypot(*d) + 1e-3)
        f = .16 + .84 * clamp(float(n @ np.array([-.5, -.86])) * .9 + .25) ** 1.5
        cv2.line(e, tuple(int(v) for v in z[i]), tuple(int(v) for v in z[(i + 1) % len(q)]), int(255 * f), max(1, int(round(.55 * L.k))), cv2.LINE_AA, 4)
    m, e = m[sl].astype(np.float32) / 255, e[sl].astype(np.float32) / 255
    X, Y = L.X[sl] - x + home[0] + 60 * math.sin(turn) + 14 * a, L.Y[sl] - y + home[1]
    sky = np.clip((Y - TOP + HT) / (2 * HT), 0, 1)                           # a red dusk, a low sun and a black skyline
    sun = np.exp(-(((X - 8) ** 2 + (Y - TOP - 6) ** 2) / 15 ** 2) ** 2)
    hill = sstep(0, 2.5, Y - TOP - 22 - 14 * sample('fine', X / 170, 0 * X + .3, 4))
    cl = sample('ridge', X / 150 + .1, Y / 40 + .2, 8)
    col = NIGHT * 1.2 + CRIM * .62 * ((.10 + sky ** 1.8) * (.35 + 2.4 * cl ** 1.6))[..., None] + SCAR * (sun * 1.5)[..., None]
    col = col * (1 - .96 * hill)[..., None]
    gl = np.exp(-(((X * .8 + Y * .6) - 30 * math.sin(turn * 1.7 + seed) + 8) / 5.5) ** 2) * abs(math.sin(turn + seed)) # the glint that runs over it
    cover(L, sl, m * alpha, (col * light + PALE * (gl * .55)[..., None]).astype(np.float32))
    L.light[sl] += heat((e * 1.0 + m * gl * .30) * alpha * light, SILVER)


def cross(ts, px=2.0):
    """origin = the target's body, t = 0 on the first of the three hits"""
    rng = random.Random(4)
    mv = []
    for p, m in PANE:
        d = m - np.array([0, TOP + 14.])
        k = np.hypot(*d) + 1e-3
        mv.append((d / k * rng.uniform(70, 190) * (1.2 - .5 * min(1, k / 60)) + np.array([rng.uniform(40, 120), rng.uniform(-40, 10)]), rng.uniform(-4, 4), rng.uniform(-7, 7), rng.uniform(0, 1), rng.uniform(.40, .62)))
    sp = Spray(110, 3, (140, 560), (.12, .40), a=(-.75, .75), born=(0, BREAK + .03), grav=170, flat=1, spread=(12, 30))
    dust = Spray(130, 9, (40, 230), (.25, .60), size=(.3, 1.1), grav=120, flat=1, spread=(30, 44), streak=.010)
    w, h, ox, oy = 280, 230, 118, 128

    def feed(f, t):
        if t < .13:
            f.splat(np.exp(-(((f.X + 30 - 420 * t) / 34) ** 2 + ((f.Y + 6) / 10) ** 2)) * .55, .30, .55, 330, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.3, rise=20, cool=5, fade=3.2, churn=1500, swirl=13), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = max(0, t - BREAK)
        slow = .16 * (1 - math.exp(-q / .055)) + .52 * max(0, q - .10)        # flies apart, hangs, then goes on
        e = 1 + 2.2 * math.exp(-(t / .035) ** 2) + 1.8 * math.exp(-(q / .05) ** 2) * (q > 0)
        smoke(L, fl, INK, CRIM * .30, .80 * (1 - prog(t, .16, .34)), 1.2)
        L.add((np.exp(-(((L.X / 52) ** 2 + ((L.Y - TOP) / 74) ** 2) * 1.3)) * .16 * e * (1 - prog(t, .25, .6)))[..., None] * CRIM)
        order = sorted(range(len(PANE)), key=lambda i: mv[i][3])
        for i in order:
            (p, m), (v, sp_, tn, z, lf) = PANE[i], mv[i]
            al = (1 if q <= 0 else clamp((lf - q) / .16)) * smooth(clamp((t + .02) / .04))
            off = v * slow * (1.1 + .7 * z)
            jit = 0 if q > 0 else 1.6 * clamp(t / BREAK) * math.sin(i * 7)
            shard(L, p * (1.0 if q <= 0 else (1 + .10 * z) * al ** .8), m[0] + off[0] + jit, m[1] + off[1] + 150 * max(0, q - .10) ** 2, sp_ * slow * 1.4, tn * slow * 1.6, i, t, .75 + .35 * e * .6, min(1, al * 4), m)
        c = 1 - prog(t, 0, .34)
        u = out3(clamp(t / .05))
        blade(L, (-128, -4), (-128 + 262 * u, -10), 8.5 * c ** .7 + .3, 2.0 * c, t, BLOOD, 5, INK, 6)       # his line, straight through
        flare(L, 2, -7, 150, 2.4 * (1 - prog(t, 0, .12)) ** 2, BLOOD, (0, math.pi / 2))
        if q > 0:
            z = 1 - prog(q, 0, .16)
            rays(L, 0, -8, 92, 1.3 * z ** 2, t, BLOOD, 4, 1, .9, inner=.18)
            sparks(L, dust.at(q, 4, TOP + 10), SILVER, 2.4)
        sparks(L, sp.at(t, 6, -6), BLOOD, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'vaelric-s1-mirror': dict(fn=cross, ts=S(0, 28 * F), ms=25)}
