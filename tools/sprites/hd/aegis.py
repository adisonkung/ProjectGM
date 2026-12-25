"""Aegis Sentinel, keeper of the first gate: blued steel, gold tracery, a cyan light behind the slit of his tower shield. The solids are Blender models (b_aegis.py).
Aegis Guard — nine shields of his own make fall out of the sky, one after another, and stand round him as a rampart; a curtain of light
goes up from their rims for as long as the guard holds. Gate Judgement — the marked floor is a pair of doors; light leaks out of their
seam while he raises the spear, then they fly open and a gate of light stands up out of them. Light Lance — a lance as long as a street
is put together round his spear, piece by piece (what is still missing is the time left to break it); then it is fired as one dead straight beam
as high as he is, through all three lanes."""
import math
import random

import numpy as np

import blend
import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from extra import hoop, mach
from titan import job

FL = .46
SHIELDBOX = (112, 190, 56, 172)                                              # frames of the Blender scenes (b_aegis.py): width, height, origin
DOORBOX = (360, 350, 180, 285)
GATEBOX = (300, 400, 150, 385)
LANCEBOX = (520, 200, 262, 100)
ANGLES = (0, .02, .04, .06, .08, .105, .13, .16, .20, .3, .45, .65, .85, 1.05, 1.25, 1.42, 1.56, 1.66, 1.74, 1.80, 1.86, 1.92, 2.0)       # how far the doors stand open
SPRING, PEAK, ROSE = 158, 352, 214                                            # the gate: where its arch springs, the point of its gable, the middle of its rose
ROLLS = 16                                                                    # pictures of a quarter turn of the lance
CYAN, SKY, DEEP, ICE, WHITE = hexc('3fd6ff'), hexc('1a7fe0'), hexc('06163f'), hexc('d4f6ff'), hexc('fdfeff')
GOLD, AMBER, UMBER, STRAW = hexc('ffc04a'), hexc('d9791a'), hexc('3a1804'), hexc('ffeab0')
AZURE = [(0, CYAN * 0), (.10, DEEP * .9), (.34, SKY * .55), (.72, SKY * .7 + CYAN * .6), (1.2, CYAN * 2.2), (1.9, CYAN * 2.4 + ICE * 2.2), (3.2, WHITE * 8)]
SUN = [(0, GOLD * 0), (.10, UMBER * .8), (.34, AMBER * .55), (.72, AMBER * .9 + GOLD * .5), (1.2, GOLD * 2.2), (1.9, GOLD * 2.5 + STRAW * 2.0), (3.2, WHITE * 8)]
IRON = hexc('1c2238') * .6
DUST = hexc('8d93a8') * .50
SHADE = .52                                                                   # how bright the renders lie in the picture: his own armour is dark


def warmer(im):
    """gold that mirrors blue steel goes green; here it stays gold, and the enamel stays blue"""
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    w = np.clip((np.minimum(r, g) - b) / (np.maximum(r, g) + 1e-4) * 2.2, 0, 1)
    out = im.copy()
    out[..., 0] = r * (1 + .20 * w)
    out[..., 1] = g * (1 - .14 * w)
    v = np.clip((b - g) / (b + 1e-4) * 2.5, 0, 1)
    out[..., 0] *= 1 - .30 * v
    return out


blend.TONE.update(dict.fromkeys(('aegis-shield', 'aegis-leaves', 'aegis-before', 'aegis-lance'), warmer))


class HD(kit.HD):
    burn = (.10, .12, .14)


# ------------------------------------------------------------------ the tower shield
def shield(L, i, x, y, h, e=.5, up=0.0, roll=0.0, alpha=1.0, gone=0.0, hot=0.0, foot=0.0):
    """the i-th shield of the rampart standing on its point at (x, y) of the ground; e = light in its slit, hot = the gold still glows from the fall"""
    k = h / 142
    if foot > .03:
        blend.put(L, 'aegis-foot', 0, x, y, .95 * k * foot, 0, alpha * (1 - gone), .55)
    if gone > 0:
        if gone >= .99:
            return
        n = sample('fine', L.X / 80, L.Y / 80, 5 + i) * .7 + .3 * clamp01((y - L.Y) / h)
        blend.burnt(L, 'aegis-shield', i, n, gone, SUN, alpha, SHADE, dx=x, dy=y - up, rim=1.2)
        return
    blend.put(L, 'aegis-shield', i, x, y - up, k, roll, alpha, SHADE)
    if e > .03:                                                              # the slit lights the steel round it
        blend.put(L, 'aegis-shield', 10 + i, x, y - up, k, roll, alpha, .26 * e, only_light=True)
    if hot > .02:
        blend.put(L, 'aegis-shield', 20 + i, x, y - up, k, roll, alpha, .30 * hot, only_light=True)


def clamp01(v):
    return np.clip(v, 0, 1)


# nine places on the rampart: angle (0 = ahead, 90 = towards the viewer), height; the order in which they come
RX, RY = 146, 62
_A = [90, 52, 128, 14, 166, -20, 200, -56, 236]
WALL = [dict(a=math.radians(a), x=RX * math.cos(math.radians(a)), y=RY * math.sin(math.radians(a)), h=116 + (26 if math.sin(math.radians(a)) < -.1 else 0), b=.10 + .25 * i, i=i) for i, a in enumerate(_A)]
for _q in WALL:
    _q['face'] = .62 * (math.pi / 2 - _q['a']) if _q['y'] > 0 else .5 * (1 if _q['x'] > 0 else -1)      # how far it is turned from the viewer


def stand(B, L, t, e, wob=0.0, gone=lambda i: 0.0, only=None, hot=lambda i: 0.0):
    for q in sorted(WALL, key=lambda q: q['y']):
        if only is not None and not only(q):
            continue
        g = gone(q['i'])
        if g < 1:
            shield(B if q['y'] < 0 else L, q['i'], q['x'], q['y'], q['h'], e(q['i']), 0, wob * math.sin(q['i'] * 2.1), 1, g, hot(q['i']), 1)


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
            shield(A, q['i'], q['x'], q['y'], q['h'], .30 + 1.2 * hit, up, .05 * math.exp(-max(z, 0) * 7) * math.sin(z * 42) * (z > 0), clamp(fall * 3), 0, .9 * math.exp(-max(z, 0) * 3.2), out3(clamp(z / .10)))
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


def leaves(L, a, e, light, alpha=1.0, gone=0.0, name='aegis-leaves'):
    """both doors in their kerb. a = 0 flat .. 90 degrees upright; e = light that runs in the tracery, light = what comes from below"""
    if gone > 0:
        n = sample('fine', L.X / 80, L.Y / 80, 7)
        blend.burnt(L, name, a, n, gone, SUN, alpha, .80, rim=1.2)
    else:
        blend.lay(L, name, a, alpha, .80)
    g = max(e * .32, light)
    if g > .02 and gone < .9:
        blend.shine(L, name, 10 + a, g * alpha * (1 - gone))


def well(B, e, open_, t):
    """what lies under the doors: a depth full of light"""
    x = np.abs(B.X) / DW
    y = np.abs(B.Y - MID) / DD
    m = sstep(1.0, .985, x) * sstep(1.0, .97, y)
    B.cover(m, UMBER * .4, min(1, e * 1.2))
    blend.lay(B, 'aegis-shaft', 0, min(1, e * 1.2), .35 + .55 * min(e, 1.6), mask=m)
    n = sample('cloud', B.X / 160, B.Y / 90 - t * .7, 4)
    r = sample('ridge', B.X / 170, B.Y / 420 + t * .5, 6)
    g = np.exp(-(x / (.12 + 1.1 * open_)) ** 2)
    deep = .30 + .70 * np.exp(-((B.Y - MID + DD * .15) / (DD * .62)) ** 2) * np.exp(-(x / .75) ** 2)
    B.add(heat(m * g * (.05 + .24 * n + .8 * r ** 2) * deep * e, SUN))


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
            leaves(B, ajar, .25 + .9 * k, .10 + .55 * k, solid)
        else:
            B.cover((fr < 1) * run * .6, IRON * .5, .6)
        B.add(heat(out * (1.3 * (1 - solid) + .45), SUN))
        if solid > 0:                                                         # light through the seam
            sh = np.exp(-(L.X / (1.6 + 13 * k * clamp01((MID + DD * .9 - L.Y) / 150) ** .8)) ** 2) * sstep(MID + DD, MID + DD - 10, L.Y) * np.exp(-np.maximum(MID - DD * .6 - L.Y, 0) / (24 + 90 * k))
            n = sample('ridge', L.X / 60, L.Y / 420 + t * .8, 8)
            L.add(heat(sh * (.35 + 1.1 * n) * (.25 + 1.1 * k ** 1.5) * solid, SUN))
        it = []
        for a, b, ph, hh, w, sp in mo:
            u = (t * sp * .55 + ph) % 1
            it.append((a * (1 + u), MID + b - hh * u, a * (1 + u), MID + b - hh * u - 4, w, math.sin(math.pi * u) * solid * k))
        sparks(L, it, SUN, 1.4)
        yield B, L


def portal(L, up, e, t, hit=0.0, gone=0.0):
    """the gate of gold climbs out of the shaft with light behind it. up 0..1 = how much of it stands over the floor"""
    foot = MID + 8
    X, Y = L.X, foot - L.Y                                                    # Y up
    low = (1 - up) * 385
    n = sample('ridge', X / 150, Y / 520 - t * .8, 5)
    c = sample('cloud', X / 170, Y / 260 - t * .6, 6)
    over = sstep(-1, 3, Y + 4)
    ax, Z = np.abs(X), (Y + low) / .94                                                # the opening: a pointed arch
    R = 70 * 1.55
    door = np.where(Z > SPRING, np.hypot(ax + (R - 70), Z - SPRING) < R, ax < 70) * over
    diss = 1.0 if gone <= 0 else sstep(gone * 1.3 - .15, gone * 1.3 + .1, c * .7 + .3 * (1 - np.clip(Y / 330, 0, 1)))
    L.cover(door * diss, UMBER * .8 + AMBER * .10, .80 * min(1, e))
    L.add(heat(door * diss * e * (.20 + .95 * n ** 1.8 + .22 * c + .5 * np.exp(-(X / 34) ** 2) * (.4 + n)) * (1 + .8 * hit), SUN))
    k = c * .7 + .3 * np.clip(Y / 380, 0, 1)
    if gone > 0:
        blend.burnt(L, 'aegis-gate', 0, 1 - k, gone, SUN, 1, .80, dy=foot + low, mask=over, rim=1.4)
    else:
        blend.lay(L, 'aegis-gate', 0, 1, .80, dy=foot + low, mask=over)
    if gone < .9:
        blend.shine_at(L, 'aegis-gate', 1, (.26 * e + .42 * hit), 0, foot + low, over * diss)
    hot = np.exp(-np.maximum(Y, 0) / 26) * over * (ax < 128)                   # where it leaves the shaft it is still white hot
    L.add(heat(hot * L.a * .9 * (1 - up) ** .5 * e, SUN))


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
        leaves(B, a, .9 * e + .35 + 1.0 * clang, .95 * e + .5 * hit, 1, gone)
        if e > .01:
            halo = np.exp(-((B.X / 170) ** 2 + ((B.Y - MID + 130) / 190) ** 2)) * sstep(MID + 20, MID - 60, B.Y)
            B.add(heat(halo * (.08 + .34 * hit) * e * (.4 + sample('cloud', B.X / 210, B.Y / 260 + t * .3, 8)), SUN))
            portal(B, out3(clamp((t - .01) / .24)), e, t, hit, 1 - e)
            q = np.exp(-(B.X / (DW * .92)) ** 6) * sstep(MID + DD * .5, MID - 10, B.Y) * np.exp(-np.maximum(MID - B.Y, 0) / (120 + 260 * clamp(t / .3)))
            n = sample('ridge', B.X / 120, B.Y / 560 + t * 1.5, 9)
            B.add(heat(q * (.18 + 1.3 * n ** 2.2) * e * (1 + 1.5 * hit), SUN))
        if e > .01 and a > .8:                                                # the near half of the doors stands before the gate
            leaves(B, a, .9 * e + .35, .95 * e + .5 * hit, 1, 0, 'aegis-before')
        if clang > .02:
            L.add(heat(np.exp(-(L.X / 5) ** 2) * (np.abs(L.Y - MID) < DD) * 1.8 * clang, SUN))
        rays(L, 0, MID, 170, 1.0 * hit, t, SUN, 6, .7)
        T.puffs(L, [p for p in ds.at(t - .02, 0, MID + 10, True, .55)] + [p for p in ds.at(t - .82, 0, MID + 10, True, .5)], DUST)
        T.puffs(B, [p for p in ds.at(t - .02, 0, MID, False, .5)], DUST)
        T.rubble(L, db.at(t, 0, MID + 10, MID + DD + 10, (.7, 1.0)), 'stone', .8)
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
LX = 224                                                                     # middle of the whole lance over the ground
STAGE = ((.25, .85), (1.05, 1.65), (1.85, 2.45))                              # when a piece begins to come and when it is home


def lance(L, t, e, dx=0.0, hot=0.0, only=(0, 1, 2), push=(0, 0, 0), alpha=(1, 1, 1)):
    """it turns about its own length: a quarter turn is all there is, the four sides are alike"""
    q = int(t * .9 / (TAU / 4) * ROLLS) % ROLLS
    for i in only:
        at = LX + dx + push[i], TY
        blend.put(L, 'aegis-lance', i * 100 + q, *at, alpha=alpha[i], gain=.58)
        if i and e > .02:
            blend.put(L, 'aegis-lance', 1000 + i * 100 + q, *at, alpha=alpha[i], gain=.36 * e, only_light=True)
        if hot > .02:
            blend.put(L, 'aegis-lance', 2000 + i * 100 + q, *at, alpha=alpha[i], gain=.55 * hot, only_light=True)


SHAPE = (((-246, .5), (-226, 9), (-212, 13), (-200, 8), (-128, 8.5), (-115, 14), (-104, 8)), ((-101, 8), (-86, 20), (-72, 11), (-46, 11), (-39, 16), (-30, 11), (-10, 13), (6, 33), (14, 20)),
         ((17, 13), (34, 40), (46, 42), (84, 34), (102, 28), (118, 21), (170, 13), (240, .4)))                                                              # their outlines
PIECE = ((-246, -103, 11), (-101, 14, 30), (17, 240, 40))                     # a piece of it: from where to where, how thick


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
        push, al, jolt = [0, 0, 0], [0, 0, 0], 0
        for i, (b, h) in enumerate(STAGE):
            z = clamp((t - b) / (h - b))
            push[i] = (-150, -90, 190)[i] * (1 - z) ** 2.4
            al[i] = clamp(z * 2.5)
            w = t - h
            j = math.exp(-w * 7) * (w > 0)
            jolt = max(jolt, j)
            if w > 0:                                                         # the joint closes
                hoop(L, LX + (-150, -103, 15)[i], TY, 24 + 62 * out3(clamp(w / .4)), 12 * (1 - clamp(w / .4)) + 1.5, 1.4 * (1 - clamp(w / .4)), t, SUN, 3 + i, .34)
                sparks(L, sp[i].at(w, LX + (-150, -103, 15)[i], TY), SUN, 1.7)
            elif z > 0:
                p = PIECE[i]
                L.add(heat(np.exp(-((L.Y - TY) / 7) ** 2) * sstep(0, 1, (L.X - (LX + p[0])) / 30) * sstep(0, 1, ((LX + p[1]) - L.X) / 30) * .55 * (1 - z), AZURE))
        for i in range(3):                                                    # what is still missing stands there as a drawing in light
            miss = 1 - smooth(clamp((t - STAGE[i][0]) / (STAGE[i][1] - STAGE[i][0])))
            if miss > .02 and t > .1 * i:
                pts = [(LX + a, b) for a, b in SHAPE[i]]
                it = [(pts[j][0], TY + s * pts[j][1], pts[j + 1][0], TY + s * pts[j + 1][1], 1.0, .8) for j in range(len(pts) - 1) for s in (-1, 1)]
                m = B.streaks(it)
                B.add(heat((m * .75 + B.blur(m, 2) * .3) * miss * smooth(clamp((t - .1 * i) / .3)) * (.8 + .2 * math.sin(t * 9 + i)), AZURE))
        lance(L, t, .25 + .5 * k + 1.0 * last, -26 * last ** 2, .9 * jolt, [i for i in range(3) if al[i] > 0], push, al)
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
    'aegis-wall-call': job(wall_call, 2.5, 16), 'aegis-wall-on': job(wall_on, .5, 24), 'aegis-wall-hold': job(wall_hold, 2.4, 10), 'aegis-wall-off': job(wall_off, .8, 20),
    'aegis-wall-hit': job(wall_hit, .4, 28, split=False),
    'aegis-doors-seal': job(doors_seal, 1.8, 18), 'aegis-doors-open': job(doors_open, 1.3, 24), 'aegis-doors-tip': job(tip, 1.8, 20, split=False),
    'aegis-lance-forge': job(forge, 3.0, 15), 'aegis-lance-river': job(river, 2.4, 20, open=True), 'aegis-lance-recoil': job(recoil, 2.4, 15), 'aegis-struck': job(struck, .45, 28, split=False),
}
