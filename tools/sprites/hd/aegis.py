"""Aegis Sentinel, keeper of the first gate: blued steel, gold tracery, a cyan light behind the slit of his tower shield.
Aegis Guard — nine shields of his own make fall out of the sky, one after another, and stand round him as a rampart; a curtain of light
goes up from their rims for as long as the guard holds. Gate Judgement — the marked floor is a pair of doors; light leaks out of their
seam while he raises the spear, then they fly open and a gate of light stands up out of them. Light Lance — a lance as long as a street
is put together round his spear, piece by piece (what is still missing is the time left to break it); then it is fired as one dead straight beam
as high as he is, through all three lanes."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from extra import hoop, mach
from sketch import screen, solids
from titan import job

FL = .46
CYAN, SKY, DEEP, ICE, WHITE = hexc('3fd6ff'), hexc('1a7fe0'), hexc('06163f'), hexc('d4f6ff'), hexc('fdfeff')
GOLD, AMBER, UMBER, STRAW = hexc('ffc04a'), hexc('d9791a'), hexc('3a1804'), hexc('ffeab0')
AZURE = [(0, CYAN * 0), (.10, DEEP * .9), (.34, SKY * .55), (.72, SKY * .7 + CYAN * .6), (1.2, CYAN * 2.2), (1.9, CYAN * 2.4 + ICE * 2.2), (3.2, WHITE * 8)]
SUN = [(0, GOLD * 0), (.10, UMBER * .8), (.34, AMBER * .55), (.72, AMBER * .9 + GOLD * .5), (1.2, GOLD * 2.2), (1.9, GOLD * 2.5 + STRAW * 2.0), (3.2, WHITE * 8)]
STEEL, BRASS, IRON = hexc('2f3a63') * .52, hexc('c98420') * .72, hexc('1c2238') * .6
DUST = hexc('8d93a8') * .50


class HD(kit.HD):
    burn = (.10, .12, .14)


def rot(p, yaw=0.0, tilt=0.0, roll=0.0):
    """roll in its own plane, tilt towards the viewer, then yaw about the plumb line"""
    p = np.asarray(p, np.float32)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    x, z = x * math.cos(roll) - z * math.sin(roll), x * math.sin(roll) + z * math.cos(roll)
    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
    x, y = x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)
    return np.stack([x, y, z], -1)


# ------------------------------------------------------------------ the tower shield
_HALF = [(0, 0), (.17, .10), (.255, .235), (.27, .55), (.27, .83), (.205, .845), (.175, .905), (.09, .925), (0, 1.0)]
_OUT = [(-x, z) for x, z in _HALF[::-1][:-1]] + _HALF[:-1]                     # counter-clockwise from the top
_IN = [(x * .84, .5 + (z - .5) * .905) for x, z in _OUT]
_LINE = [(x * .72, .5 + (z - .5) * .83) for x, z in _OUT]


def shield(L, x, y, h, yaw=0.0, tilt=0.0, roll=0.0, e=.5, z=0.0, alpha=1.0, gone=0.0, seed=1, hot=0.0):
    """his own shield standing on its point at (x, y) of the ground; e = light in its slit, hot = the gold still glows from the fall"""
    q = lambda pts, d: rot(np.array([(a * h, d * h, b * h) for a, b in pts], np.float32), yaw, tilt, roll) + np.array([0, 0, z], np.float32)
    o, i, b = q(_OUT, 0), q(_IN, -.035), q(_OUT, .05)
    n = len(_OUT)
    f = [([b[k], b[(k + 1) % n], o[(k + 1) % n], o[k]], BRASS * .7, None) for k in range(n)]
    f += [([o[k], o[(k + 1) % n], i[(k + 1) % n], i[k]], BRASS * 1.25, GOLD * .9 * hot) for k in range(n)]
    top, bot = q([(0, .5 + .5 * .905)], -.085)[0], q([(0, .5 - .5 * .905)], -.085)[0]
    m = _OUT.index((0, 0))
    f += [([top] + [i[k] for k in range(1, m)] + [bot], STEEL * 1.25, None), ([bot] + [i[k] for k in range(m + 1, n)] + [top], STEEL * .8, None)]
    star = lambda cx, cz, r, s: q([(cx, cz + r), (cx - r * s, cz), (cx, cz - r), (cx + r * s, cz)], -.092)
    ln, ll = q(_LINE, -.052), q([(x * .90, .5 + (z - .5) * .955) for x, z in _LINE], -.052)     # a thin inlaid line
    f += [([ln[k], ln[(k + 1) % n], ll[(k + 1) % n], ll[k]], BRASS * 1.2, None) for k in range(n)]
    g = [(list(star(0, .45, .35, .15)), BRASS * 1.5, GOLD * .4 * hot), (list(star(0, .60, .10, 1.35)), BRASS * 1.6, None), (list(star(0, .74, .085, .8)), BRASS * 1.7, None)]
    g += [(list(q([(0, .74), (-.018, .46), (0, .18), (.018, .46)], -.10)), CYAN * .4, CYAN * 1.5 * e + ICE * .8 * max(0, e - .8))]
    mask = (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, 4 + seed) * .7 + .3 * clamp01((y * -.34 - Y + y * .34) / h))) if gone > 0 else None
    for part in (f, g):                                                       # what is laid on the plate comes after the plate
        solids(L, part, key=(-.5, -.66, .56), kcol=(2.5, 2.35, 2.1), amb=(.42, .50, .80), rim=(2.4, 2.0, 1.3), alpha=alpha, mask=mask, seed=3 + seed, shift=(x, y), grain=.26,
               lit=[(0, -26, h * .5, CYAN * .5 * e, 40)])
    if e > .05 and gone < .8:                                                  # the slit lights the steel round it
        c = screen(q([(0, .46)], -.10))[0] + np.array([x, y])
        g = np.exp(-(((L.X - c[0]) / (h * .045 + 2)) ** 2 + ((L.Y - c[1]) / (h * .24)) ** 2))
        L.add(heat(g * .42 * e * alpha * (1 - gone), AZURE))


def clamp01(v):
    return np.clip(v, 0, 1)


# nine places on the rampart: angle (0 = ahead, 90 = towards the viewer), height; the order in which they come
RX, RY = 146, 62
_A = [90, 52, 128, 14, 166, -20, 200, -56, 236]
WALL = [dict(a=math.radians(a), x=RX * math.cos(math.radians(a)), y=RY * math.sin(math.radians(a)), h=116 + (26 if math.sin(math.radians(a)) < -.1 else 0), b=.10 + .25 * i, i=i) for i, a in enumerate(_A)]
for _q in WALL:
    _q['yaw'] = math.radians(90 - math.degrees(_q['a'])) * -.62 if _q['y'] > 0 else math.radians(90 + math.degrees(_q['a'])) * .5 * (1 if _q['x'] > 0 else 1)
    if _q['y'] <= 0:
        _q['yaw'] = .5 * (1 if _q['x'] > 0 else -1)


def stand(B, L, t, e, wob=0.0, gone=lambda i: 0.0, only=None, hot=lambda i: 0.0):
    for q in sorted(WALL, key=lambda q: q['y']):
        if only is not None and not only(q):
            continue
        g = gone(q['i'])
        if g < 1:
            shield(B if q['y'] < 0 else L, q['x'], q['y'], q['h'], q['yaw'], .06, wob * math.sin(q['i'] * 2.1), e(q['i']), 0, 1, g, q['i'], hot(q['i']))


def curtain(A, front, e, t, per=2.4):
    """light that goes up from the rims, thinner and thinner"""
    u = np.clip(A.X / (RX + 34), -1, 1)
    s = np.sqrt(np.maximum(1 - u ** 2, 0))
    foot = (1 if front else -1) * RY * s
    h0, H = (100 if front else 126), (120 if front else 210)
    v = (foot - h0 - A.Y) / H
    k = t / per
    n = sample('ridge', A.X / 230 + (.1 if front else .6), A.Y / 900 + k, 5) * (.5 - .5 * math.cos(TAU * k)) + sample('ridge', A.X / 230 + (.43 if front else .2), A.Y / 900 + (k + .5) % 1, 5) * (.5 + .5 * math.cos(TAU * k))
    f = np.where(v > 0, np.exp(-np.maximum(v, 0) * 2.6), np.exp(np.minimum(v, 0) * 22)) * np.clip(1.08 - np.abs(u) ** 6, 0, 1) * (np.abs(A.X) < RX + 34)
    c = sample('cloud', A.X / 210 + (.1 if front else .5), A.Y / 700, 8) * (.8 + .2 * math.sin(TAU * k))
    A.add(heat(f * (.16 + .34 * c + 1.25 * n ** 1.6) * e, AZURE))
    A.add(heat(np.exp(-(v * H / 2.0) ** 2) * (np.abs(A.X) < RX + 26) * .55 * e * (.5 + n), SUN))


def ring(B, e, t, u=1.0):
    """gold tracery in the floor, which the points of the shields stand in"""
    rho = np.hypot(B.X / RX, B.Y / RY)
    th = np.arctan2(B.Y / RY, B.X / RX)
    n = sample('ridge', th / TAU * 3, rho * .4 + t * .1, 6)
    g = np.exp(-((rho - 1.0) * 60 / 1.6) ** 2) + .8 * np.exp(-((rho - .84) * 60 / 1.0) ** 2)
    teeth = np.exp(-((rho - .92) * 60 / 4.5) ** 2) * (.5 + .5 * np.cos(th * 36)) ** 8
    m = (np.mod(th + math.pi / 2, TAU) / TAU < u)
    B.cover(np.exp(-((rho - .92) * 60 / 9) ** 2) * m, DEEP * .3, .55 * min(1, e * 1.4))
    B.add(heat((g * (.5 + .8 * n) + teeth * .7) * m * e, SUN))
    B.add(heat(np.exp(-(rho / .8) ** 4) * .10 * e, AZURE))


def wall_call(ts, px=1.25):
    """origin = his feet, 2.5 s: the shields come down one by one"""
    ds = [T.Dust(9, 20 + i, 8, 34, (8, 17), (.4, .75), .5, 16) for i in range(9)]
    sp = [Spray(26, 40 + i, (60, 250), (.15, .45), a=(-math.pi, 0), size=(.25, .8), grav=260) for i in range(9)]
    for t in ts:
        B, L = HD(500, 560, 250, 440, px), HD(500, 560, 250, 440, px)
        ring(B, .35 + .5 * smooth(prog(t, 0, 2.3)), t, clamp(.15 + t / 2.2))
        for q in sorted(WALL, key=lambda q: q['y']):
            z = t - q['b']
            A = B if q['y'] < 0 else L
            if z < -.14:
                continue
            fall = clamp((z + .14) / .14)
            up = 380 * (1 - fall ** 1.6)
            if fall < 1:                                                      # still in the air: a bolt of gold with the shield at its point
                sl = np.exp(-((A.X - q['x']) / 5.0) ** 2) * sstep(q['y'] - up - q['h'] - 190, q['y'] - up - q['h'] * .5, A.Y) * (A.Y < q['y'] - up)
                A.add(heat(sl * 1.1, SUN))
            hit = math.exp(-max(z, 0) * 8) * (z > 0)
            if z > 0:
                g = np.exp(-(((B.X - q['x']) / 34) ** 2 + ((B.Y - q['y']) / 15) ** 2))
                B.add(heat(g * 1.5 * hit, SUN))
                if z < .4:
                    shock(B, q['x'], q['y'], 10 + 62 * out3(z / .4), 12 * (1 - z / .4) + 2, 1.1 * (1 - z / .4), t, SUN, FL, 4 + q['i'])
            shield(A, q['x'], q['y'], q['h'], q['yaw'], .06, .05 * math.exp(-max(z, 0) * 7) * math.sin(z * 42) * (z > 0), .30 + 1.2 * hit, up, clamp(fall * 3), 0, q['i'], .9 * math.exp(-max(z, 0) * 3.2))
            if z > 0:
                T.puffs(A, ds[q['i']].at(z, q['x'], q['y'] + 2, None, .55), DUST)
                sparks(A, sp[q['i']].at(z, q['x'], q['y'] - 4, q['y'] + 8), SUN, 1.6)
        yield B, L


def wall_on(ts, px=1.25):
    """.5 s: the ring is closed"""
    sp = Spray(110, 5, (90, 380), (.2, .5), a=(-math.pi, 0), size=(.25, .9), born=(0, .05), grav=200, spread=(130, 30))
    for t in ts:
        B, L = HD(620, 560, 310, 440, px), HD(620, 560, 310, 440, px)
        k, hit = smooth(clamp(t / .4)), math.exp(-t * 6)
        ring(B, .85 + 1.0 * hit, t)
        z = clamp(t / .5)
        shock(B, 0, 0, 120 + 170 * out3(z), 26 * (1 - z) + 3, 1.6 * (1 - z), t, SUN, FL, 3)
        curtain(B, False, k * .85 + 1.0 * hit, t)
        stand(B, L, t, lambda i: .55 + 1.5 * hit, .03 * math.exp(-t * 9) * math.sin(t * 60), hot=lambda i: .55 * hit)
        curtain(L, True, k * .75 + 1.1 * hit, t)
        run = np.exp(-(((L.X - (RX + 20) * math.cos(math.pi * (1 - z))) / 26) ** 2 + ((L.Y - (RY * math.sin(math.pi * z) - 104)) / 9) ** 2))
        L.add(heat(run * 1.6 * (1 - z), SUN))
        sparks(L, sp.at(t, 0, 20, 90), SUN, 1.6)
        yield B, L


def wall_hold(ts, px=1.25):
    """2.4 s, repeats"""
    P = 2.4
    r = random.Random(3)
    mo = [(r.uniform(0, TAU), r.uniform(.72, 1.02), r.randrange(1, 3), r.random(), r.uniform(120, 230), r.uniform(.5, 1.3)) for _ in range(44)]
    for t in ts:
        B, L = HD(500, 560, 250, 440, px), HD(500, 560, 250, 440, px)
        ring(B, .72 + .12 * math.sin(TAU * t / P), 0)
        curtain(B, False, .85, t, P)
        stand(B, L, t, lambda i: .55 + .75 * max(0, math.cos(TAU * (t / P - i / 9))) ** 6)
        curtain(L, True, .75, t, P)
        for A, fr in ((B, False), (L, True)):
            it = []
            for a, rr, n, ph, hh, w in mo:
                if (math.sin(a) > 0) != fr:
                    continue
                u = (t / P * n + ph) % 1
                x, y = RX * rr * math.cos(a + .3 * u), RY * rr * math.sin(a + .3 * u) - 40 - hh * u
                it.append((x, y, x, y - 3.5, w, math.sin(math.pi * u)))
            sparks(A, it, AZURE, 1.0)
        yield B, L


def wall_off(ts, px=1.25):
    """.8 s: the guard ends and the shields go out like embers"""
    sp = Spray(150, 9, (30, 190), (.35, .8), a=(-math.pi, 0), size=(.25, .9), born=(0, .22), grav=-60, spread=(150, 60))
    for t in ts:
        B, L = HD(500, 560, 250, 440, px), HD(500, 560, 250, 440, px)
        k = 1 - smooth(clamp(t / .6))
        ring(B, .72 * k, 0)
        curtain(B, False, .85 * k + .7 * math.exp(-t * 8), t)
        stand(B, L, t, lambda i: .55 + 1.0 * math.exp(-t * 5), gone=lambda i: smooth(prog(t, .04 + .02 * i, .50 + .03 * i)), hot=lambda i: .5 * smooth(prog(t, .1, .4)))
        curtain(L, True, .75 * k + .7 * math.exp(-t * 8), t)
        sparks(L, sp.at(t, 0, -30), SUN, 1.5)
        yield B, L


def wall_hit(ts, px=1.5):
    """origin = where the blow lands, .4 s: steel rings"""
    sp = Spray(34, 5, (70, 260), (.14, .36), a=(-1.3, 1.3), size=(.25, .9), grav=220)
    for t in ts:
        L = HD(190, 170, 80, 85, px)
        z = clamp(t / .4)
        hoop(L, 0, 0, 10 + 46 * out3(z), 9 * (1 - z) + 1.5, 1.3 * (1 - z), t, AZURE, 3, .46)
        hoop(L, 0, 0, 4 + 28 * out3(z), 6 * (1 - z) + 1.2, 1.0 * (1 - z), t, SUN, 5, .46)
        flare(L, 0, 0, 62, 1.7 * math.exp(-t * 10), SUN, (0, math.pi / 2, .8))
        sparks(L, sp.at(t), SUN, 1.8)
        yield (L,)


# ------------------------------------------------------------------ Gate Judgement
DW, DD = 118, 72                                                             # half width of the pair, half depth on the board
MID = -40                                                                    # the marked cells are his lane and the lane above


def tracery():
    """gold lines of one leaf in its own plane, u 0 hinge .. 1 seam, v -1 .. 1"""
    o = []
    seg = lambda *p: o.extend((*a, *b) for a, b in zip(p, p[1:]))
    seg((.08, -.88), (.92, -.88), (.92, .88), (.08, .88), (.08, -.88))
    seg((.5, -.88), (.5, .88))
    for s in (-1, 1):
        for u0, u1 in ((.08, .5), (.5, .92)):
            m = (u0 + u1) / 2
            seg((u0, s * .30), (u0 + .02, s * .52), (m, s * .74), (u1 - .02, s * .52), (u1, s * .30))
            seg((m, s * .10), (m - .08, s * .30), (m, s * .50), (m + .08, s * .30), (m, s * .10))
    return o


TRACE = tracery()


def leaf(L, s, a, e, light, alpha=1.0, gone=0.0, z=0.0):
    """one leaf of the doors, hinged at x = s * DW; a = 0 flat .. 90 upright; e = light in the tracery, light = what comes from below"""
    th = 9.0
    c, n = math.cos(a), math.sin(a)
    P = lambda u, v, d=0.0: (s * DW - s * (u * DW * c - d * n), v * DD / .34 * .94, z + u * DW * n + d * c)
    P2 = lambda u, v, d=0.0: np.array(P(u, v, d), np.float32)
    f = []
    q = [(0, -1), (1, -1), (1, 1), (0, 1)]
    if s > 0:
        q = q[::-1]
    lo, hi = [P2(u, v, -th) for u, v in q], [P2(u, v, 0) for u, v in q]
    inn = [P2(.5 + (u - .5) * .86, v * .92, 0) for u, v in q]
    for k in range(4):
        w = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]
        f += [(w, BRASS * .8, None), (w[::-1], BRASS * .8, None)]
        f.append(([hi[k], hi[(k + 1) % 4], inn[(k + 1) % 4], inn[k]], BRASS * 1.15, None))
    f += [(inn, STEEL * .95, None), (lo[::-1], IRON * 1.1, GOLD * .16 * light)]
    mask = (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, 7))) if gone > 0 else None
    solids(L, f, key=(-.45, -.60, .66), kcol=(2.2, 2.1, 1.95), amb=(.42, .50, .78), rim=(2.2, 1.9, 1.3), alpha=alpha, mask=mask, seed=5 + s, shift=(0, MID), grain=.26,
           lit=[(0, 0, -30, GOLD * 1.6 * light, 90)])
    nrm = np.cross(np.subtract(inn[1], inn[0]), np.subtract(inn[2], inn[0]))
    if (nrm * np.array([0, -.94, .34])).sum() > 0 and gone < .9:
        it = []
        for u0, v0, u1, v1 in TRACE:
            p, r = screen(np.array([P(u0, v0, .5), P(u1, v1, .5)], np.float32)) + np.array([0, MID], np.float32)
            it.append((*p, *r))
        m = L.streaks([(*i, 2.3, 1.0) for i in it])
        L.cover(m, BRASS * 2.0, .9 * alpha * (1 - gone))
        m = L.streaks([(*i, 1.0, 1.0) for i in it])
        L.add(heat((m * 1.1 + L.blur(m, 2.0) * .5) * e * alpha * (1 - gone), SUN))


def well(B, e, open_, t):
    """what lies under the doors: a depth full of light"""
    x = np.abs(B.X) / DW
    y = np.abs(B.Y - MID) / DD
    m = sstep(1.0, .985, x) * sstep(1.0, .97, y)
    B.cover(m, UMBER * .4, min(1, e * 1.2))
    n = sample('cloud', B.X / 160, B.Y / 90 - t * .7, 4)
    r = sample('ridge', B.X / 170, B.Y / 420 + t * .5, 6)
    g = np.exp(-(x / (.12 + 1.1 * open_)) ** 2)
    deep = .30 + .70 * np.exp(-((B.Y - MID + DD * .15) / (DD * .62)) ** 2) * np.exp(-(x / .75) ** 2)
    B.add(heat(m * g * (.16 + .50 * n + .9 * r ** 2) * deep * e, SUN))


def doors_seal(ts, px=1.25):
    """origin = the marked cells (his lane, middle column), 1.8 s: the doors show in the floor"""
    r = random.Random(3)
    mo = [(r.uniform(-1, 1) ** 3 * 34, r.uniform(-DD, DD), r.random(), r.uniform(70, 170), r.uniform(.5, 1.5), r.uniform(.8, 1.7)) for _ in range(90)]
    for t in ts:
        B, L = HD(340, 420, 170, 300, px), HD(340, 420, 170, 300, px)
        k = smooth(clamp(t / 1.7))
        x, y = np.abs(B.X) / DW, np.abs(B.Y - MID) / DD
        fr = np.maximum(x, y)
        run = clamp(t / .5)                                                   # the frame is cut into the floor from the hinges to the seam
        out = (np.exp(-(((x - 1) * DW) / 1.7) ** 2) * (y < 1.02) + np.exp(-(((y - 1) * DD) / 1.5) ** 2) * (x < 1.02) * (x > 1 - run))
        solid = smooth(prog(t, .25, .75))
        rattle = .5 + .5 * math.sin(t * 46)
        ajar = .055 * prog(t, .9, 1.7) ** 1.4 * (1 + .5 * rattle) + .08 * smooth(prog(t, 1.55, 1.8))
        if solid > 0:
            well(B, solid * (.55 + .8 * k), .03 + ajar * .8, t)
            for s in (-1, 1):
                leaf(B, s, ajar, .25 + .9 * k, k, solid)
        else:
            B.cover((fr < 1) * run * .6, IRON * .5, .6)
        B.add(heat(out * (1.3 * (1 - solid) + .45), SUN))
        if solid > 0:                                                         # light through the seam
            h = 26 + 210 * k ** 2
            v = (DD + MID - B.Y) / h
            sh = np.exp(-(L.X / (1.6 + 13 * k * clamp01((MID + DD * .9 - L.Y) / 150) ** .8)) ** 2) * sstep(MID + DD, MID + DD - 10, L.Y) * np.exp(-np.maximum(MID - DD * .6 - L.Y, 0) / (24 + 90 * k))
            n = sample('ridge', L.X / 60, L.Y / 420 + t * .8, 8)
            L.add(heat(sh * (.35 + 1.1 * n) * (.25 + 1.1 * k ** 1.5) * solid, SUN))
        it = []
        for a, b, ph, hh, w, sp in mo:
            u = (t * sp * .55 + ph) % 1
            it.append((a * (1 + u), MID + b - hh * u, a * (1 + u), MID + b - hh * u - 4, w, math.sin(math.pi * u) * solid * k))
        sparks(L, it, SUN, 1.4)
        yield B, L


def portal(L, h, e, t, gone=0.0):
    """a pointed gate made of light: two clustered piers, three arches one in the other, a rose above, all of it streaming upwards"""
    foot = MID + 6
    X, Y = L.X, foot - L.Y                                                    # Y up
    ax = np.abs(X)

    def arch(w, spring, th):
        """distance to a pointed arch of half width w that springs at that height"""
        R = w * 1.55
        up = Y > spring
        d1 = np.abs(ax - w)
        d2 = np.abs(np.hypot(ax + (R - w), Y - spring) - R)
        d = np.where(up, d2, d1)
        top = spring + math.sqrt(max(R * R - (R - w) ** 2, 0))
        return np.exp(-(d / th) ** 2) * (Y > 0) * (Y < top + 3), (ax < w) * (Y > 0) * np.where(up, np.hypot(ax + (R - w), Y - spring) < R, 1), top
    g, fill = 0, 0
    for i, (w, sp_, th) in enumerate(((100, .50, 3.4), (84, .46, 2.0), (70, .43, 1.6))):
        a, f, top = arch(w, sp_ * h, th)
        g = g + a * (1.5 if i == 0 else .85)
        fill = np.maximum(fill, f) if i else f
    for w0 in (22,):                                                          # two lights and a rose
        for c in (-35, 35):
            Xc = np.abs(X - c)
            R = 34 * 1.55
            up = Y > .30 * h
            d = np.where(up, np.abs(np.hypot(Xc + (R - 34), Y - .30 * h) - R), np.abs(Xc - 34))
            tp = .30 * h + math.sqrt(R * R - (R - 34) ** 2)
            g = g + .7 * np.exp(-(d / 1.4) ** 2) * (Y > 0) * (Y < tp + 2)
    cy = .30 * h + 74
    rr, th = np.hypot(X, Y - cy), np.arctan2(Y - cy, X)
    g = g + .8 * np.exp(-((rr - 30) / 1.6) ** 2) + .7 * np.exp(-((rr - 9) / 1.4) ** 2) + .6 * np.exp(-((np.abs(np.mod(th / TAU * 8, 1) - .5) * rr * .8 - 0) / 1.5) ** 2) * (rr < 29) * (rr > 9)
    n = sample('ridge', X / 150, Y / 520 - t * .8, 5)
    c = sample('cloud', X / 170, Y / 260 - t * .6, 6)
    diss = 1.0 if gone <= 0 else sstep(gone * 1.3 - .15, gone * 1.3 + .1, c * .7 + .3 * (1 - np.clip(Y / 330, 0, 1)))
    rise = sstep(0, 26, Y + 2)
    L.add(heat((g * (.55 + .9 * n) + fill * (.10 + .55 * n ** 2 + .16 * c)) * e * diss * rise, SUN))


def doors_open(ts, px=1.25):
    """1.3 s: they fly open; the gate of light stands; they fall shut"""
    sp = Spray(240, 6, (120, 560), (.25, .8), a=(-math.pi * .85, -math.pi * .15), size=(.3, 1.2), born=(0, .2), grav=150, spread=(90, 40))
    db = Debris(34, 7, (110, 380), (1.8, 6), a=(-math.pi * .95, -math.pi * .05), spread=110, grav=460, born=(0, .06))
    ds = T.Dust(26, 9, 96, 80, (12, 26), (.5, 1.0), .56, 26)
    for t in ts:
        B, L = HD(520, 600, 260, 470, px), HD(520, 600, 260, 470, px)
        hit = math.exp(-t * 7)
        shut = smooth(prog(t, .66, .84)) ** 2
        a = (1.86 * out3(clamp(t / .13)) - .16 * math.exp(-max(t - .13, 0) * 9) * math.cos((t - .13) * 34) * (t > .13)) * (1 - shut) + .10
        a = max(.02, a - .10 * shut)
        gone = smooth(prog(t, .92, 1.25))
        e = 1 - smooth(prog(t, .60, .84))
        clang = math.exp(-max(t - .84, 0) * 11) * (t > .84)
        well(B, (1.0 * e + .7 * hit + .25) * (1 - gone), .9 * (1 - shut) + .02, t)
        halo = np.exp(-((B.X / 210) ** 4 + ((B.Y - MID) / 110) ** 4))
        B.add(heat(halo * (.75 * hit + .14 * e) * (.5 + sample('cloud', B.X / 150, B.Y / 90, 3)), SUN))
        cracks(B, 0, MID, 170, clamp(t / .08), (1.2 * hit + .16) * (1 - gone), SUN, 8, 11, .60, dark=1 - gone, width=3.0)
        z = clamp(t / .5)
        if z < 1:
            shock(B, 0, MID, 90 + 170 * out3(z), 28 * (1 - z) + 3, 1.6 * (1 - z), t, SUN, .56, 3)
        h = 330 * out3(clamp(t / .22)) + 40 * t
        if e > .01:
            portal(B, h, 1.15 * e + 1.2 * hit, t, 1 - e)
            q = np.exp(-(B.X / (DW * .92)) ** 6) * sstep(MID + DD * .5, MID - 10, B.Y) * np.exp(-np.maximum(MID - B.Y, 0) / (120 + 260 * clamp(t / .3)))
            n = sample('ridge', B.X / 120, B.Y / 560 + t * 1.5, 9)
            B.add(heat(q * (.18 + 1.3 * n ** 2.2) * e * (1 + 1.5 * hit), SUN))
        for s in (-1, 1):
            leaf(L if a > 1.0 and s < 0 else B, s, a, .9 * e + .35 + 1.0 * clang, e, 1, gone)
        if clang > .02:
            g = np.exp(-(B.X / 5) ** 2) * (np.abs(B.Y - MID) < DD)
            L.add(heat(np.exp(-(L.X / 5) ** 2) * (np.abs(L.Y - MID) < DD) * 1.8 * clang, SUN))
        rays(L, 0, MID, 170, 1.0 * hit, t, SUN, 6, .7)
        T.puffs(L, [p for p in ds.at(t - .02, 0, MID + 10, True, .55)] + [p for p in ds.at(t - .82, 0, MID + 10, True, .5)], DUST)
        T.puffs(B, [p for p in ds.at(t - .02, 0, MID, False, .5)], DUST)
        kit.rocks(L, db.at(t, 0, MID + 10, MID + DD + 10, (.7, 1.0), glow=.3 * hit), .7, GOLD, (0, MID, 30), albedo=(.20, .22, .30))
        sparks(L, sp.at(t, 0, MID), SUN, 1.8)
        yield B, L


def tip(ts, px=1.5):
    """origin = the point of the raised spear, 1.8 s"""
    r = random.Random(4)
    lf = [(r.uniform(0, TAU), r.uniform(38, 78), r.uniform(0, 1.4), r.uniform(.25, .42), r.uniform(.5, 1.2), r.uniform(.5, 1.5)) for _ in range(90)]
    for t in ts:
        L = HD(200, 200, 100, 100, px)
        k = smooth(clamp(t / 1.5))
        vortex(L, 0, 0, 30 + 44 * k, .95 * k, t * 1.0, SUN, 5, 3, 2.4, 1.0, .08, 1.0)
        L.add(heat(np.exp(-(L.X ** 2 + L.Y ** 2) / (5 + 8 * k) ** 2) * (.6 + 1.3 * k), SUN))
        flare(L, 0, 0, 60 + 60 * k, .5 + .9 * k, SUN, (0, math.pi / 2))
        it = []
        for a, q0, b, l, w, bend in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (math.cos(a + bend * u) * q0 * (1 - u), math.sin(a + bend * u) * q0 * (1 - u))
                it.append((*f(max(0, z - .1)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it, SUN, 1.2)
        yield (L,)


# ------------------------------------------------------------------ Light Lance
TX, TY = 226, -166                                                           # the point of his spear when he levels it
N = 8


def lathe(x0, prof, roll, n=N):
    """turned about the line of the spear: prof = [(x, radius, colour, light)] rings; the stretch before a ring takes its colour"""
    f = []
    ph = [(math.cos(roll + TAU * i / n), math.sin(roll + TAU * i / n)) for i in range(n)]
    for (xa, ra, *_), (xb, rb, col, em) in zip(prof, prof[1:]):
        for i in range(n):
            (c0, s0), (c1, s1) = ph[i], ph[(i + 1) % n]
            q = [(x0 + xa, c0 * ra, s0 * ra), (x0 + xb, c0 * rb, s0 * rb), (x0 + xb, c1 * rb, s1 * rb), (x0 + xa, c1 * ra, s1 * ra)]
            q = [p for j, p in enumerate(q) if j == 0 or max(abs(p[m] - q[j - 1][m]) for m in range(3)) > 1e-3]
            if len(q) > 2:
                f.append((q[::-1], col, em))
    return f


def pieces(e, hot=0.0):
    g, s, c = BRASS * 1.2, STEEL * 1.3, CYAN * .62
    G = GOLD * hot
    glow = CYAN * (.16 + .50 * e) + ICE * .9 * max(0, e - .8)
    butt = [(-246, .5, g, G), (-226, 9, g, G), (-214, 13, g, G), (-206, 13, g, G), (-200, 8, g, G), (-128, 8.5, s, None), (-122, 14, g, G), (-112, 14, g, G), (-106, 9, g, G)]
    mid = [(-100, 9, s, None), (-94, 17, g, G), (-86, 21, g, G), (-78, 17, g, G), (-72, 11, g, G), (-46, 12, c, glow), (-42, 17, g, G), (-36, 17, g, G), (-32, 12, g, G), (-12, 13, c, glow), (-6, 24, g, G), (4, 33, g, G), (13, 24, g, G)]
    head = [(18, 15, s, None), (28, 30, g, G), (36, 41, g, G), (44, 44, g, G), (70, 40, s, None), (76, 42, g, G), (84, 36, g, G), (98, 29, s, None), (104, 30, g, G), (110, 25, g, G), (186, 11, c, glow * .7), (240, .4, WHITE * .5, glow + ICE * .5)]
    return butt, mid, head


def fins(x0, roll, r0, r1, xa, xb, hot):
    """four swept blades that stand off the head of the lance"""
    f = []
    for i in range(4):
        a = roll + TAU * i / 4
        c, s = math.cos(a), math.sin(a)
        P = lambda x, r, d: (x0 + x, c * r - s * d, s * r + c * d)
        for d, k in ((1.6, 1), (-1.6, -1)):
            q = [P(xa, r0, d), P(xa - 58, r1, d * .2), P(xa - 4, r1 * .66, d * .4), P(xb, r0 * .72, d), P((xa + xb) / 2, r0 * .86, d)]                     # five corners: the blade is hollow at the back
            f.append((q[::k], BRASS * 1.3, GOLD * hot))
    return f


LX = 224                                                                     # middle of the whole lance over the ground
STAGE = ((.25, .85), (1.05, 1.65), (1.85, 2.45))                              # when a piece begins to come and when it is home


def lance(L, t, e, gone=0.0, dx=0.0, hot=0.0, only=(0, 1, 2), push=(0, 0, 0), alpha=1.0, roll=None):
    ro = t * .9 if roll is None else roll
    P = pieces(e, hot)
    for i in only:
        f = lathe(LX + dx + push[i], P[i], ro)
        if i == 2:
            f += fins(LX + dx + push[i], ro, 34, 82, 62, 150, hot)
        mask = (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, 7))) if gone > 0 else None
        solids(L, f, key=(-.30, -.55, .78), kcol=(2.6, 2.4, 2.1), amb=(.42, .52, .85), rim=(2.4, 2.1, 1.4), alpha=alpha if np.isscalar(alpha) else alpha[i], mask=mask, seed=3 + i, shift=(0, TY), grain=.16)


def forge(ts, px=1.25):
    """origin = his feet, 3 s: butt, shaft and head of a giant lance fly together round his spear"""
    r = random.Random(6)
    lf = [(r.uniform(0, 3), r.uniform(60, 190), r.uniform(0, TAU), r.uniform(0, 2.6), r.uniform(.3, .55), r.uniform(.6, 1.6)) for _ in range(150)]
    sp = [Spray(60, 30 + i, (70, 330), (.18, .5), size=(.25, .9), grav=120) for i in range(3)]
    for t in ts:
        B, L = HD(650, 420, 90, 330, px), HD(650, 420, 90, 330, px)
        k = smooth(clamp(t / 2.6))
        last = smooth(prog(t, 2.45, 2.95))
        sh = np.exp(-(((B.X - LX) / 210) ** 2 + (B.Y / 26) ** 2))              # its shadow on the floor
        B.cover(sh * k, DEEP * .1, .45)
        env = np.exp(-((L.Y - TY) / (34 + 26 * k)) ** 2) * sstep(-40, 40, B.X) * sstep(500, 380, B.X)
        n = sample('ridge', B.X / 260 - t * .8, (B.Y - TY) / 90, 5)
        c = sample('cloud', B.X / 230 - t * .5, (B.Y - TY) / 120, 6)
        B.cover(env * k * (.3 + .5 * c), DEEP * .5, .62)
        B.add(heat(env * (.10 + 1.1 * n ** 2) * k * .9, AZURE))
        push, al, jolt, need = [0, 0, 0], [0, 0, 0], 0, 0
        for i, (b, h) in enumerate(STAGE):
            z = clamp((t - b) / (h - b))
            push[i] = (-150, -90, 190)[i] * (1 - z) ** 2.4
            al[i] = clamp(z * 2.5)
            w = t - h
            j = math.exp(-w * 7) * (w > 0)
            jolt = max(jolt, j)
            x = LX + (-103, 15, 230)[i]
            if w > 0:                                                         # the joint closes
                hoop(L, LX + (-150, -103, 15)[i], TY, 24 + 62 * out3(clamp(w / .4)), 12 * (1 - clamp(w / .4)) + 1.5, 1.4 * (1 - clamp(w / .4)), t, SUN, 3 + i, .34)
                sparks(L, sp[i].at(w, LX + (-150, -103, 15)[i], TY), SUN, 1.7)
            elif z > 0:
                p = pieces(.5)[i]
                L.add(heat(np.exp(-((L.Y - TY) / 7) ** 2) * sstep(0, 1, (L.X - (LX + p[0][0])) * (1 if i < 2 else 1) / 30) * sstep(0, 1, ((LX + p[-1][0]) - L.X) / 30) * .55 * (1 - z), AZURE))
        for i in range(3):                                                    # what is still missing stands there as a drawing in light
            miss = 1 - smooth(clamp((t - STAGE[i][0]) / (STAGE[i][1] - STAGE[i][0])))
            if miss > .02 and t > .1 * i:
                p = pieces(.5)[i]
                pts = [(LX + a, b) for a, b, *_ in p]
                it = [(pts[j][0], TY + s * pts[j][1], pts[j + 1][0], TY + s * pts[j + 1][1], 1.0, .8) for j in range(len(pts) - 1) for s in (-1, 1)]
                m = B.streaks(it)
                B.add(heat((m * .75 + B.blur(m, 2) * .3) * miss * smooth(clamp((t - .1 * i) / .3)) * (.8 + .2 * math.sin(t * 9 + i)), AZURE))
        lance(L, t, .25 + .5 * k + 1.0 * last, 0, -26 * last ** 2, .5 * jolt, [i for i in range(3) if al[i] > 0], push, al)
        it = []
        for q0, rr, a, b, l, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (LX + 232 + (q0 * 60 - 40) * (1 - u), TY + math.sin(a + 2.4 * u) * rr * (1 - u) ** 1.3)
                it.append((*f(max(0, z - .08)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8 * (.4 + .6 * k)))
        sparks(L, it, AZURE, 1.3)
        tx = LX + 232 - 26 * last ** 2
        if al[2] > .9:                                                        # the whole shot is held in one point
            q = smooth(prog(t, 2.30, 2.92))
            vortex(L, tx, TY, 34 + 40 * q, .9 * q, t * 1.6, AZURE, 6, 4, 2.6, 1.0, .10, 1.0)
            for i in range(3):
                z = (t * 2.6 + i / 3) % 1
                hoop(L, tx, TY, 14 + 96 * (1 - z), 7, 1.0 * math.sin(math.pi * z) * q, t, SUN if i == 1 else AZURE, 5 + i, .34)
            L.add(heat(np.exp(-(((L.X - tx) ** 2 + (L.Y - TY) ** 2) / (12 + 16 * q) ** 2)) * 2.2 * q, AZURE))
            flare(L, tx, TY, 120 + 170 * last, .8 * q + 1.0 * last, AZURE, (0, math.pi / 2))
        yield B, L


LEN, BIG, CORE = 720, 204, 68                                               # the beam: from the point of his spear to the edge of the board; half height of all of it and of the white in it


def bell(x):
    """half height of the beam x px in front of the spear: it is dead straight, only the first hand's breadth of it opens"""
    x = np.maximum(np.asarray(x, np.float32), 0)
    return BIG * ((1 - np.exp(-(x + 5) / 34)) + .10 * np.exp(-((x - 120) / 62) ** 2))


def river(ts, px=1.0):
    """origin = the point of the spear; 2.4 s: a level beam as high as his whole body, wide enough for the three lanes"""
    r = random.Random(8)
    st = [(r.uniform(0, 1), r.choice((-1, 1)) * r.uniform(.40, 1.0), r.uniform(1.7, 3.2), r.uniform(60, 240), r.uniform(.4, 1.5)) for _ in range(120)]
    gl = [(r.uniform(0, 1), r.choice((-1, 1)) * r.uniform(.34, .92), r.uniform(.8, 1.5), r.uniform(18, 44), r.uniform(0, TAU)) for _ in range(20)]
    dust = [(r.uniform(40, LEN), r.uniform(0, 1), r.uniform(.3, .6), r.uniform(16, 38), r.random(), r.uniform(-10, 44)) for _ in range(46)]
    for t in ts:
        B, L = HD(LEN, 500, 0, 250, px), HD(LEN, 500, 0, 250, px)
        B.open_x = L.open_x = True
        head = LEN * 1.15 * clamp(t / .15)
        fade = 1 - smooth(prog(t, 2.12, 2.38))
        thin = (1 - .93 * smooth(prog(t, 1.95, 2.36))) * (1 + .13 * math.exp(-t * 7))
        beat = .5 + .5 * math.sin(t * 26)
        pulse = 1 + .08 * beat + .8 * math.exp(-t * 6)
        on = sstep(head + 6, head - 50, B.X) * sstep(-1, 7, B.X)
        rush = B.X / 1300 - t * 1.6                                           # everything in it runs along it
        lick = sample('cloud', rush * 2.0, B.Y / 300 + .3, 7) - .5            # its edge is torn by its own speed
        h0 = bell(B.X) * thin
        hh = h0 * (1 + .13 * lick * sstep(20, 160, B.X) + .02 * beat)
        q = B.Y / hh
        aq = np.abs(q)
        n1, n2, n3 = sample('ridge', rush, q * .26 + .1, 5), sample('ridge', rush * 1.8, q * .50 + .5, 6), sample('ridge', rush * .55, q * .9 + .3, 9)
        c = sample('cloud', rush * 1.3, q * .26, 7)
        # the air round it, the sheath, the blue body, the white
        B.add(heat(on * fade * np.exp(-np.maximum(aq - .92, 0) * hh / 20) * (aq > .92) * .34, AZURE))
        soft = sstep(1.02, .84, aq)
        B.cover(soft * on * fade, DEEP * (.45 + .55 * c)[..., None], .86)
        B.add(heat(on * fade * soft * (.10 + .26 * c + .85 * n1 ** 2.0 + .55 * n3 ** 2.4), AZURE))
        body = sstep(.74, .52, aq + .10 * (c - .5))
        B.add(heat(on * fade * pulse * body * (.26 + .30 * c + .55 * n1 ** 2.0 + .50 * n2 ** 2.6), AZURE))
        lip = np.exp(-((aq + .10 * (c - .5) - .66) * hh / 3.2) ** 2)          # where one gives way to the other the light is sharp
        B.add(heat(on * fade * lip * (.35 + 1.3 * n2) * sstep(10, 90, B.X), AZURE))
        cw = CORE * thin * np.minimum(h0 / (BIG * thin + 1e-3), 1.1) * (1 + .20 * (sample('cloud', rush * 2.6, np.float32(.4) + np.sign(B.Y) * .3, 4) - .5) + .05 * beat)
        k = np.abs(B.Y) / cw
        B.add(heat(on * fade * pulse * (sstep(1.04, .74, k) * (1.75 + 2.6 * n1) + .85 * np.exp(-np.maximum(k - 1, 0) * cw / 13)), AZURE))
        L.add(heat(on * fade * pulse * 2.4 * np.clip(n2 - .66, 0, 1) * soft * sstep(.9, 1.5, k), AZURE))
        # two long bands of gold lie along its flanks, a thin thread beside each of them
        for sd in (-1, 1):
            for i, (mid, amp, wl, sp, w0) in enumerate(((.78, .13, 760, 3.4, 3.0), (.68, .15, 560, 4.6, 1.2))):
                a = B.X / wl * TAU - t * sp + (1.3 if sd > 0 else 0) + 2.1 * i
                yy = sd * (mid + amp * np.sin(a)) * h0
                w = w0 * (.55 + .55 * np.sin(a * 1.7 + 1) ** 2) * thin
                d = B.Y - yy
                m = 1.5 * np.exp(-(d / w) ** 2) + .20 * np.exp(-np.abs(d) / (4 * w))
                L.add(heat(m * sstep(16, 150, B.X) * on * fade * (.55 + .7 * c) * (1.25 if i == 0 else .9), SUN))
        for i in range(4):                                                    # rings of split air run down it
            z = (t * 1.6 + i / 4) % 1
            x = LEN * z ** 1.15
            if 30 < x < head - 30 and fade > .05:
                kk = math.sin(math.pi * min(1, z * 1.05)) ** .6 * fade
                hoop(L, x, 0, float(bell(x)) * thin * (1.04 + .10 * z), 8 + 10 * z, 1.0 * kk, t, AZURE if i % 2 else SUN, 11 + i, .22)
        it = []
        for ph, v, sp, ln, w in st:
            x = ((ph + t * sp) % 1) * (LEN + 220) - 220
            if x < head:
                a = max(x, 0)
                it.append((a, v * float(bell(a)) * thin, x + ln, v * float(bell(x + ln)) * thin, w, .62 * fade))
        sparks(B, it[::2], AZURE, 1.5)
        sparks(L, it[1::2], AZURE, 1.2)
        for ph, v, sp, sz, b in gl:                                           # glints of gold and ice drift with it
            x = ((ph + t * sp) % 1) * LEN
            if x < head - 20:
                e = abs(math.sin(t * 9 + b)) * fade * min(1, x / 60)
                flare(L, x, v * float(bell(x)) * thin, sz, .8 * e, SUN if v > 0 else AZURE, (0, math.pi / 2))
        F = 166                                                               # the floor lies a spear's height below
        fl = np.exp(-((B.Y - F + 34) / 58) ** 4) * sstep(20, 180, B.X)
        B.add(heat(on * fade * fl * .10 * (.6 + .6 * c), AZURE))
        for x, b, l, sz, sd, dy in dust:                                      # what it sweeps off the floor
            z = ((t + b) % l) / l
            if x < head and t > .08 and fade > .05:
                g = np.exp(-(((L.X - x - 110 * z) / (sz * (1 + 1.6 * z))) ** 2 + ((L.Y - F - dy + 16 * z) / (sz * .40 * (1 + z))) ** 2))
                n = sample('cloud', L.X / 120 - t * 1.6 + sd, L.Y / 60, 5)
                L.add(heat(g * np.clip(n * 1.8 - .5, 0, 1) * (1 - z) * min(1, z * 6) * .24 * fade, AZURE))
        if t < .20:                                                           # the lance itself goes ahead of its light
            mach(L, min(head, LEN) + 20, 0, 5.2, 300, 1.2, t, AZURE, 4, 9)
            L.add(heat(np.exp(-(((L.X - head) / 70) ** 2 + (L.Y / 40) ** 2)) * 2.6, AZURE))
        yield B, L


def recoil(ts, px=1.25):
    """origin = his feet, 2.4 s: the kick of the shot, a crown of light at the mouth of the beam, the last splinters"""
    r = random.Random(4)
    sp = Spray(170, 5, (120, 560), (.2, .6), a=(-2.8, 2.8), size=(.3, 1.2), born=(0, .06), grav=60)
    ds = T.Dust(22, 5, 60, 100, (12, 26), (.5, 1.1), FL, 24)
    crown = [(math.pi + (i - 8) / 8 * 2.15 + r.uniform(-.03, .03), r.uniform(.82, 1.0) * (1.0 if i % 2 else .62), r.uniform(15, 20) * (1 if i % 2 else .7), r.uniform(0, TAU)) for i in range(17)]
    for t in ts:
        B, L = HD(720, 600, 200, 440, px), HD(720, 600, 200, 440, px)
        hit = math.exp(-t * 6)
        fade = 1 - smooth(prog(t, 1.95, 2.35))
        grow = out3(clamp(t / .12)) * (1 - .55 * smooth(prog(t, 1.95, 2.35)))
        for i in range(3):                                                    # rings of split air stand round the line of fire
            z = clamp((t - .05 * i) / .55)
            if 0 < z < 1:
                hoop(L, TX - 60 + 52 * i, TY, 30 + (190 - 24 * i) * out3(z), 22 * (1 - z) + 2, 1.7 * (1 - z), t, AZURE if i else SUN, 3 + i, .26)
        for i in range(3):                                                    # and three go on turning there while it lasts
            b = .5 + .5 * math.sin(t * 13 + i * 2)
            hoop(B if i % 2 else L, TX - 8 - 30 * i, TY, (112 - 26 * i + 5 * b) * grow, 9 - 2 * i, (.75 + .25 * b) * fade, t * (1 if i % 2 else -1), SUN if i != 1 else AZURE, 7 + i, .24)
        dx, dy = L.X - TX - 12, L.Y - TY
        petals = np.zeros_like(dx)
        for a, q, w, ph in crown:                                             # petals of light are thrown back from the mouth, straight and pointed
            ln = 172 * q * grow * (.93 + .07 * math.sin(t * 21 + ph)) * (1 + .30 * hit)
            u, v = (dx * math.cos(a) + dy * math.sin(a)) / ln, -dx * math.sin(a) + dy * math.cos(a)
            pw = w * grow * np.clip(u / .34, 0, 1) ** .8 * np.clip((1 - u) / .66, 0, 1) ** 1.15 + 1e-3
            petals = np.maximum(petals, np.clip((pw - np.abs(v)) * L.k * .5 + .5, 0, 1) * (u > 0) * (u < 1) * (.50 + 1.5 * np.exp(-(v / (pw * .45)) ** 2) + .8 * np.exp(-((np.abs(v) - pw) / 1.2) ** 2)) * (1.15 - .75 * u))
        L.cover(np.clip(petals * 1.4, 0, 1) * fade, DEEP * .8 + SKY * .3, .55)
        L.add(heat(petals * (1.05 + 1.0 * hit) * fade, AZURE))
        g = np.exp(-(((L.X - TX - 10) / (34 + 16 * hit)) ** 2 + ((L.Y - TY) / (44 * grow + 14 * hit + 1)) ** 2))
        L.add(heat(g * (2.4 * fade + 2.2 * hit) * (.90 + .10 * math.sin(t * 37)), AZURE))
        flare(L, TX + 8, TY, 330 * (.45 + .55 * hit), (1.7 * hit + .7) * fade, AZURE, (math.pi / 2, 0))
        rays(L, TX + 8, TY, 230, 1.2 * hit + .22 * fade, t, AZURE, 6)
        if t < .5:
            shock(B, 0, 4, 60 + 200 * out3(t / .5), 24 * (1 - t / .5) + 3, 1.3 * (1 - t / .5), t, AZURE, FL, 3)
        T.puffs(B, ds.at(t, -10, 0, False, .55), DUST)
        T.puffs(L, ds.at(t, -10, 4, True, .5), DUST)
        sparks(L, sp.at(t, TX, TY), AZURE, 1.8)
        yield B, L


def struck(ts, px=1.5):
    """origin = a hero's middle, .45 s"""
    sp = Spray(44, 3, (60, 280), (.15, .42), size=(.25, .9), grav=80)
    for t in ts:
        L = HD(200, 190, 100, 95, px)
        z = clamp(t / .4)
        rays(L, 0, 0, 74, 1.5 * math.exp(-t * 9), t, SUN, 4)
        hoop(L, 0, 0, 8 + 52 * out3(z), 10 * (1 - z) + 1.5, 1.2 * (1 - z), t, AZURE, 3, .8)
        flare(L, 0, 0, 84, 1.5 * math.exp(-t * 9), SUN, (math.pi / 4, -math.pi / 4))
        sparks(L, sp.at(t), SUN, 1.8)
        yield (L,)


JOBS = {
    'aegis-wall-call': job(wall_call, 2.5, 20), 'aegis-wall-on': job(wall_on, .5, 24), 'aegis-wall-hold': job(wall_hold, 2.4, 10), 'aegis-wall-off': job(wall_off, .8, 20),
    'aegis-wall-hit': job(wall_hit, .4, 28, split=False),
    'aegis-doors-seal': job(doors_seal, 1.8, 18), 'aegis-doors-open': job(doors_open, 1.3, 24), 'aegis-doors-tip': job(tip, 1.8, 20, split=False),
    'aegis-lance-forge': job(forge, 3.0, 18), 'aegis-lance-river': job(river, 2.4, 20, open=True), 'aegis-lance-recoil': job(recoil, 2.4, 18), 'aegis-struck': job(struck, .45, 28, split=False),
}
