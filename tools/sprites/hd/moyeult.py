"""Mo Ye Ultimate Thousand Petal Execution — every cut leaves its line of black petals hanging in the air; when she draws back, a
thousand petals come in from all sides and lie down on each other as one lance; it goes through the target and comes apart.
Draft: the petals are drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, shock, smooth, sparks
from sketch import petal

INK, WINE, CRIM, ROSE, PALE = hexc('0c0207'), hexc('4a0620'), hexc('c4113f'), hexc('ff5f8c'), hexc('fff0f4')
BLOOD = [(0, WINE * 0), (.12, WINE * .8), (.4, CRIM * .75), (.8, CRIM * 1.5 + ROSE * .3), (1.4, ROSE * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
BLACK = (INK * 1.0, WINE * .62, ROSE * .55)
RED = (WINE * .5, CRIM * .75, PALE * .6)
F = 1 / 40
TOP = -44                                                                    # the height of her blade over the feet


class HD(kit.HD):
    burn = (.14, .10, .12)


# (radius, squash, tilt, leading angle at the end, span, turn, width) of the three cuts, round the target's body
CUTS = [(64, .50, -.42, -.35, 2.7, 1, 15), (72, .46, .50, 3.35, 2.8, -1, 17), (80, .72, -.06, .95, 3.3, 1, 20)]


def cut(ts, px=2.0, n=0):
    """origin = the target's body, t = 0 on the strike; the hit comes at .09. the petals stay until she calls them"""
    R, sq, tilt, head, span, turn, W = CUTS[n]
    r = random.Random(20 + n)
    life = (.80, .58, .32)[n]                                                  # until CHARGE_START
    pet = [(r.random(), r.uniform(-.75, .35), r.uniform(20, 38), r.uniform(-.7, .7), r.uniform(-1, 1), r.choice((3, 3, 3, 0, 1)), r.uniform(-9, 9), r.uniform(2, 12), r.random() < .22) for _ in range((34, 40, 50)[n])]
    sp = Spray(60, 4 + n, (90, 380), (.12, .32), born=(.05, .11), grav=180, flat=.9)
    c, s = math.cos(tilt), math.sin(tilt)

    class Tilt:                                                              # the same canvas seen turned, so a flat arc stands at an angle
        pass
    for t in ts:
        L = HD(260, 230, 130, 118, px)
        X, Y = L.X, L.Y
        L.X, L.Y = X * c + Y * s, -X * s + Y * c
        u = out3(clamp(t / .10))
        fade = 1 - smooth(prog(t, .10, .30))
        h = head - turn * span * .9 * (1 - u)
        if fade > .02:
            arc(L, 0, 0, R, h, span * (.35 + .65 * u), W, 1.5, t, BLOOD, (INK, WINE * .5), 5 + n, sq, turn, fade, 2.5, .85)
        L.X, L.Y = X, Y
        go = smooth(prog(t, life - .06, life + .12))
        for k, off, ln, an, tn, kind, vx, vy, red in pet:
            q = clamp((u * 1.05 - (1 - k)) * 5)                                # laid down behind the edge
            if q <= 0 or go >= 1:
                continue
            a = head - turn * span * .92 * k
            rr = R + off * W * 1.3 - 5
            x, y = math.cos(a) * rr, math.sin(a) * rr * sq
            d = max(0, t - .10)
            x, y = x * c - y * s + vx * d + 1.5 * math.sin(t * 5 + k * 20), x * s + y * c + vy * d
            x, y = x * (1 + .35 * go), y * (1 + .35 * go) - 10 * go
            along = math.atan2(math.cos(a) * sq * turn, -math.sin(a) * turn) + tilt
            petal(L, x, y, ln * (.4 + .6 * q), along + an * (.4 + d) + math.pi, RED if red else BLACK, BLOOD, .35 + .6 * abs(math.sin(tn * 3 + t * (3 + 2 * tn))), kind, q * (1 - go), .26 + .6 * math.exp(-((t - .08) / .05) ** 2))
        e = math.exp(-((t - .09) / .035) ** 2)
        flare(L, 0, 0, 84, 1.7 * e, BLOOD, (tilt, tilt + math.pi / 2))
        rays(L, 0, 0, 66, .9 * e, t, BLOOD, 4, inner=.18)
        sparks(L, sp.at(t), BLOOD, 2)
        yield L


def bones(seed=7, n=230):
    """the lance as laid petals: [(place along it 0 tail .. 1 point, angle round it, length, lift, kind, red, where it comes from, when)]"""
    r = random.Random(seed)
    out = []
    for i in range(n):
        s = ((i + r.random()) / n) ** .82                                     # denser toward the head
        a0, rad = r.uniform(0, TAU), r.uniform(120, 215)
        out.append((s, r.uniform(-1, 1), r.uniform(38, 58) * (1 - .25 * max(0, s - .80) / .20), r.uniform(-.16, .16), 3 if r.random() < .85 else 1, r.random() < .13, a0, rad, r.uniform(0, .10), r.uniform(-1, 1)))
    return out


BONES = bones()
LEN = 236


def girth(s):
    """half the thickness: a tail of loose petals, a thin shaft, a broad head that runs out to a point"""
    return float(np.interp(s, [0, .10, .22, .54, .64, .72, .86, 1], [14, 9, 5, 6, 18, 17, 8.5, .4]))


def lance_petal(b):
    """its place in the finished lance: (x of its middle from the point backwards, y, length, angle)"""
    s, v, ln, li = b[:4]
    w = girth(s)
    if s > .60:                                                             # the head: blades laid forward, meeting in the point
        x, y = -(1 - s) * LEN, v * w
        an = math.atan2(-y * .92, max(18, -x + 6)) + li * .15
    else:                                                                   # shaft and tail: laid back and standing off like barbs
        x, y = -(1 - s) * LEN, v * w * .8
        an = math.pi - v * (.18 + .30 * (s < .12) + .22 * (s > .5)) + li * .3
    return x, y, ln * (1 if s > .60 else .84), an


def draw(ts, px=2.0):
    """origin = her feet, t = 0 when she draws back: the petals come in and make the lance beside her blade; it leaves at .30"""
    for t in ts:
        L = HD(450, 280, 280, 180, px)
        go = prog(t, .29, .36)
        cx, cy = 104 + 190 * go ** 1.6 - 18 * smooth(prog(t, .14, .27)) * (1 - go), TOP
        al = 1 - smooth(prog(t, .30, .36))
        u = clamp(t / .24)
        g = smooth(u)
        L.add(heat(np.exp(-(((L.X - cx + 110) / 130) ** 2 + ((L.Y - cy) / 30) ** 2)) * .30 * g * al, BLOOD))
        blade(L, (cx - 236, cy), (cx + 10, cy), 8 * g, .7 * g * al, t, BLOOD, 3, WINE * .5)
        for b in sorted(BONES, key=lambda q: (q[0] > .60, -abs(q[1]) if q[0] > .60 else q[0])):                             # tail first: the point lies on top
            px_, py_, ln, an = lance_petal(b)
            a0, rad, bo, tw, red, kind = b[6], b[7], b[8], b[9], b[5], b[4]
            q = smooth(clamp((t - bo) / .15))
            sw = (1 - q) * 2.1
            fx, fy = math.cos(a0 + sw) * rad, math.sin(a0 + sw) * rad * .62
            x = cx + px_ * q + (1 - q) * (fx - 60)
            y = cy + py_ * q + (1 - q) * fy
            vis = min(1, clamp(t / .05 + .0) * 1.2) * al
            petal(L, x, y, ln * (.62 + .38 * q), an * q + (1 - q) * (a0 + sw + math.pi / 2), RED if red else BLACK, BLOOD, .92 * q + (1 - q) * (.25 + .6 * abs(math.sin(tw * 4 + t * 16))), kind, vis, .20 + .30 * g * abs(b[1]) + .25 * (1 - q) + .30 * math.exp(-((t - .25) / .04) ** 2))
        e = math.exp(-((t - .25) / .035) ** 2)
        flare(L, cx + 4, cy, 90 + 50 * e, (.35 * g + 1.7 * e) * al, BLOOD, (0, math.pi / 2))
        yield L


def pierce(ts, px=2.0):
    """origin = the target's body, t = 0 on the last hit: the lance is through, and lets go of its petals"""
    r = random.Random(11)
    fly = [(r.uniform(-1, 1), r.uniform(20, 210), r.uniform(-150, 90), r.uniform(-9, 9), r.uniform(.55, 1.0), r.uniform(-.6, .6)) for _ in BONES]
    ring = [(TAU * i / 40 + r.uniform(-.1, .1), r.uniform(80, 330), r.uniform(18, 34), r.uniform(-9, 9), r.uniform(.45, .85), r.randrange(3), r.random() < .3) for i in range(56)]
    sp = Spray(170, 5, (120, 620), (.15, .45), a=(-.8, .8), born=(0, .05), grav=220, flat=.9)
    s2 = Spray(90, 6, (60, 320), (.15, .4), born=(0, .05), grav=240, flat=.9)
    for t in ts:
        L = HD(450, 280, 170, 144, px)
        tip = 40 + 190 * out3(clamp((t + .02) / .10))
        lt = smooth(prog(t, .07, .30))
        e = math.exp(-(t / .06) ** 2)
        c = 1 - prog(t, .02, .34)
        L.add(heat(np.exp(-(((L.X - 40) / 130) ** 2 + (L.Y / 24) ** 2)) * .8 * c ** 1.5, BLOOD))
        z = clamp(t / .30)
        for x, w in ((0, 1.0), (tip * .62, .7)):                                # the air it went through
            rr = np.hypot((L.X - x) / .30, L.Y)
            R = 12 + 74 * w * out3(z)
            L.add(heat(np.exp(-((rr - R) / (5 * (1 - z) + 1)) ** 2) * 1.2 * (1 - z) ** 1.2 * w, BLOOD))
        shock(L, 0, 62, 20 + 70 * out3(z), 13 * (1 - z) + 1.5, 1.1 * (1 - z) ** 1.3, t, BLOOD, .32, 4)
        for a, v, ln, om, lf, kind, red in ring:                               # torn out of the wound
            q = t / lf
            if q < 1:
                d = t * (1 - .45 * q)
                petal(L, math.cos(a) * v * d, math.sin(a) * v * .8 * d + 70 * t * t, ln, a + om * t, RED if red else BLACK, BLOOD, .3 + .65 * abs(math.sin(om + t * 7)), kind, min(1, (1 - q) * 2.2), .5 + 1.0 * e)
        blade(L, (tip - 330, 0), (tip + 24, 0), 11 * c + .4, 2.0 * c ** 1.2, t, BLOOD, 6, INK)
        for b, f in sorted(zip(BONES, fly), key=lambda q: (q[0][0] > .60, -abs(q[0][1]) if q[0][0] > .60 else q[0][0])):
            px_, py_, ln, an = lance_petal(b)
            s = b[0]
            k = smooth(clamp((t - .05 - .10 * (1 - s)) / .30))
            d = max(0, t - .05 - .10 * (1 - s))
            q = d / f[4]
            if q >= 1:
                continue
            drag = d * (1 - .5 * min(1, q))
            x = tip + px_ + (f[1] * .75) * drag * (1.0 - .6 * (1 - s))
            y = py_ + (f[2] * .9 + b[1] * 150) * drag + 95 * d * d
            petal(L, x, y, ln, an + f[3] * d * .8 * k + f[5] * k, RED if b[5] else BLACK, BLOOD, (1 - k) * .92 + k * (.25 + .7 * abs(math.sin(f[0] * 3 + t * 6))), b[4], min(1, (1 - q) * 2.4), .22 + .45 * abs(b[1]) * (1 - lt) + .4 * e)
        rays(L, 0, 0, 130, 1.5 * e, t, BLOOD, 5, inner=.12)
        flare(L, 0, 0, 190, 2.2 * math.exp(-(t / .07) ** 2), BLOOD, (0, math.pi / 2))
        flare(L, tip, 0, 80, 1.2 * c ** 2, BLOOD, (0, math.pi / 2))
        sparks(L, sp.at(t), BLOOD, 2.2)
        sparks(L, s2.at(t), BLOOD, 2.0)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'moye-ult-cut1': dict(fn=lambda ts, px=2.0: cut(ts, px, 0), ts=S(0, 28 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-cut2': dict(fn=lambda ts, px=2.0: cut(ts, px, 1), ts=S(0, 21 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-cut3': dict(fn=lambda ts, px=2.0: cut(ts, px, 2), ts=S(0, 14 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-lance': dict(fn=draw, ts=S(0, 15 * F), ms=25),
    'moye-ult-pierce': dict(fn=pierce, ts=S(0, 40 * F), ms=25),
}
