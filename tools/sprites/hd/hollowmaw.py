"""Hollow Maw, F17. Blight Bellow — he breathes the plague in, and where the roar goes a forest of blood-red toadstools shoots out of the
ground, swells and bursts. Blood Rend — five talons of bone as long as a man come down with his paw and tear air and ground open;
the wounds stand there bleeding light before they close."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import hoop
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, curve, fire, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep, vortex)
from sketch import drop

F = 1 / 30
FL = .46
RED, WINE, NIGHT, ROSE, BONE, HOT = hexc('f0141e'), hexc('5c0420'), hexc('0a0308'), hexc('ff7a34'), hexc('e8d6b4'), hexc('ffe6b4')
PLAGUE = [(0, RED * 0), (.10, WINE * .55), (.34, RED * .40), (.74, RED * 1.05 + ROSE * .10), (1.2, RED * 1.3 + ROSE * 1.0), (1.9, ROSE * 2.6 + HOT * 1.0), (3.2, HOT * 7)]
CAP = (hexc('6a4a58') * .55, hexc('12020a') * .7, hexc('8c0818') * .85, hexc('ffd6c8'), hexc('ff7a34') * .8, 1)
GOUT = (hexc('2a0006') * .8, hexc('c40a18') * .9, hexc('ffd0c8'))


class HD(kit.HD):
    burn = (.12, .07, .02)


def mouth(t):
    """on four feet until 1.1 s, then upright with his jaws to the sky"""
    u = smooth(prog(t, 1.0, 1.15))
    return 66 + (30 - 66) * u, -68 + (-126 + 68) * u


# ------------------------------------------------------------------ Blight Bellow
def breath(ts, px=1.25):
    """origin = his feet, 2.2 s: spores stream out of the wood into his throat"""
    r = random.Random(5)
    sp = [(r.uniform(-215, 215), r.uniform(-190, 40), r.uniform(0, 1.75), r.uniform(.34, .60), r.uniform(-1.1, 1.1), r.uniform(.35, 1.0)) for _ in range(260)]
    sprouts = [(r.choice((-1, 1)) * r.uniform(74, 150), r.uniform(-26, 40), r.uniform(12, 26), r.uniform(8, 15), 20 + i, r.uniform(.4, 1.6), r.uniform(-.2, .2)) for i in range(15)]
    for t in ts:
        B, L = HD(460, 330, 230, 245, px), HD(460, 330, 230, 245, px)
        k = smooth(clamp(t / 1.9))
        mx, my = mouth(t)
        cracks(B, 0, 4, 170, out3(clamp(t / 1.6)), .8 * k, PLAGUE, 6, 12, FL, dark=k, width=3.4)
        B.add((np.exp(-((B.X / 130) ** 2 + ((B.Y - 4) / (130 * FL)) ** 2)) * .30 * k)[..., None] * RED)
        beat = max(0, math.sin(t * (5 + 5 * k))) ** 6
        B.add(heat(np.exp(-(((B.X + 12) / 50) ** 2 + ((B.Y + 112) / 40) ** 2)) * (.28 + .55 * beat) * k, PLAGUE))
        for x, y, h, w, sd, b, ln in sorted(sprouts, key=lambda q: q[1]):
            u = out3(clamp((t - b) / .5))
            A = B if y < 6 else L
            T.mushroom(A, x, y, h * u, w * u, sd, CAP, PLAGUE, lean=ln, glow=.6 + .5 * beat)
        it = []
        for x, y, b, lf, bend, w in sp:                                     # everything runs into the mouth, faster at the end
            z = (t - b) / (lf * (1.25 - .45 * k))
            if 0 < z < 1:
                ex, ey = mouth(b + lf)
                dx, dy = ex - x, ey - y
                p = lambda q: (x + dx * q ** 1.9 - dy * bend * .5 * q * (1 - q), y + dy * q ** 1.9 + dx * bend * .5 * q * (1 - q))
                it.append((*p(max(0, z - .045)), *p(z), w, math.sin(math.pi * min(1, z * .9 + .1)) ** .5 * (.4 + .6 * z)))
        sparks(L, it, PLAGUE, 1.35)
        g = smooth(clamp((t - .3) / 1.6))
        vortex(L, mx, my, 58 + 26 * g, .95 * g, t, PLAGUE, 4, 3, 2.6, 1.0, .10, 1.3)
        L.add(heat(np.exp(-(((L.X - mx) ** 2 + (L.Y - my) ** 2) / (7 + 9 * g) ** 2)) * 1.5 * g, PLAGUE))
        for z in (.5, .95, 1.35, 1.65, 1.9):                                # rings close in on him
            u = (t - z) / .30
            if 0 < u < 1:
                hoop(L, mx, my, 105 * (1 - out3(u)) + 8, 9, .8 * math.sin(math.pi * u), t, PLAGUE, 3, 1.0)
        yield B, L


_r = random.Random(14)
WOOD = []                                                                     # x, foot, height, half width, seed, lean, lag
for _x, _y, _h, _w in ((-96, -20, 74, 38), (-150, 14, 50, 26), (74, -36, 96, 48), (136, -16, 70, 35), (190, -44, 82, 40), (-40, -46, 88, 40), (226, 6, 46, 24), (-190, -30, 60, 30),
                       (104, 44, 46, 26), (-78, 48, 40, 23), (164, 62, 52, 29), (30, 60, 34, 20), (212, 44, 32, 18), (-134, 62, 30, 17), (60, 30, 24, 14)):
    WOOD.append((_x, _y, _h, _w, 30 + len(WOOD), _r.uniform(-.16, .16) + _x / 1400, abs(_x) / 900 + _r.uniform(0, .05)))


def bellow(ts, px=1.25):
    """origin = his feet, from the roar on"""
    r = random.Random(8)
    mx, my = 30, -126
    dst = T.Dust(50, 5, 60, 165, (15, 30), (.6, 1.15), FL, 34)
    pops = [Spray(26, 40 + i, (40, 190), (.30, .75), born=(0, .06), grav=-14, flat=1, drag=.8) for i in range(len(WOOD))]
    drift = [(r.uniform(-230, 250), r.uniform(-110, 60), r.uniform(.2, .8), r.uniform(.5, .95), r.uniform(14, 60), r.uniform(.8, 2.0), r.uniform(0, 6)) for _ in range(110)]
    for t in ts:
        B, L = HD(520, 340, 240, 240, px), HD(520, 340, 240, 240, px)
        hit = math.exp(-(t / .07) ** 2)
        roar = clamp(t / .04) * (1 - smooth(prog(t, .42, .62)))
        out = 1 - smooth(prog(t, 1.0, 1.4))
        run = out3(clamp(t / .28))
        cracks(B, 0, 4, 235, run, (1.0 * math.exp(-t * 1.4) + .25) * out, PLAGUE, 9, 15, FL, dark=.9 * out, width=3.8)
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        n = sample('cloud', th * 3, rho / 170 - t * .1, 5) * .6 + sample('ridge', B.X / 120, B.Y / 60, 4) * .4
        B.cover(sstep(.42, .70, n) * sstep(235 * run, 160 * run, rho) * .55 * out, hexc('2a0410') * .8)   # the ground rots
        T.puffs(B, dst.at(t, front=False, alpha=.62), hexc('3e1226') * .85, glow=.22, stops=PLAGUE)
        for x, y, h, w, sd, ln, lag in sorted(WOOD, key=lambda q: q[1]):
            u = (t - .05 - lag) / .22
            if u <= 0:
                continue
            i = sd - 30
            up = clamp(u) ** .55 * (1 + .16 * math.sin(math.pi * clamp(u / 1.8)))
            pop = .62 + lag * .9 + .05 * (i % 3)
            sw = smooth(prog(t, pop - .22, pop))
            gone = clamp((t - pop) / .16)
            A = B if y < 14 else L
            if gone < 1:
                T.mushroom(A, x, y, h * up, w * up * (1 + .16 * sw + .3 * gone), sd, CAP, PLAGUE, lean=ln * (1 + .5 * math.sin(t * 9 + i) * math.exp(-u)), glow=.60 + 1.1 * sw + .4 * roar, gone=gone, alpha=1)
            if t > pop - .01:                                               # it bursts: a ball of spores
                q = t - pop
                e = math.exp(-q * 7)
                L.add(heat(np.exp(-(((L.X - x - ln * h) / (w * (1 + 2 * q))) ** 2 + ((L.Y - y + h + w * .2) / (w * .8 * (1 + 2 * q))) ** 2)) * .85 * e, PLAGUE))
                sparks(L, pops[i].at(q, x + ln * h, y - h - w * .25), PLAGUE, 1.35)
                if q < .5:
                    T.puffs(A, [(x + ln * h + dx * (1 + 2.2 * q), y - h - w * .2 + dy * (1 + 1.6 * q) - 16 * q, w * (.62 + .9 * q), .40 * (1 - q / .5), i + j, j + q) for j, (dx, dy) in enumerate(((-w * .4, 2), (w * .42, 0), (0, -w * .3)))], hexc('4a1428') * .8, glow=.16, stops=PLAGUE)
        # the roar itself: rings of split air climb out of his throat and race over the ground
        rays(B, mx, my, 170, (.8 * hit + .45 * roar), t * 1.6, PLAGUE, 5, inner=.08, n=1.2)
        for j in range(6):
            u = (t - .075 * j) / .42
            if 0 < u < 1:
                hoop(L, mx + 10 * u, my - 8 * u, 16 + 168 * out3(u), 13 * (1 - .5 * u), 1.3 * (1 - u) ** 1.2, t + j, PLAGUE, 3 + j, 1.0)
        for b, s in ((0, 1.0), (.10, .8), (.22, .6), (.34, .45)):
            z = clamp((t - b) / .62)
            if 0 < z < 1:
                shock(L if b == 0 else B, 0, 4, 30 + 225 * out3(z), 22 * (1 - z) + 3, 1.8 * s * (1 - z) ** 1.3, t, PLAGUE, FL, 3)
        flare(L, mx, my, 110, 1.1 * hit, PLAGUE, (0, math.pi / 2))
        T.puffs(L, dst.at(t, front=True, alpha=.5), hexc('3e1226') * .85, glow=.22, stops=PLAGUE)
        for x, y, b, lf, v, s, ph in drift:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x - 9 * math.sin(z * 5 + ph)) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.1 * math.sin(math.pi * z), PLAGUE))
        yield B, L


def spore(ts, px=1.5):
    """on every hero the roar infects: toadstools come up round the feet, swell and burst. Origin = the feet"""
    set_ = ((-26, 2, 34, 17, 3, -.22, 0), (24, -4, 44, 21, 11, .16, .04), (4, 12, 26, 14, 8, .05, .08), (-10, -9, 52, 20, 16, -.06, .02))
    sp = [Spray(22, 60 + i, (40, 170), (.28, .6), born=(0, .05), grav=-20, flat=1, drag=.8) for i in range(4)]
    for t in ts:
        B, L = HD(200, 180, 100, 135, px), HD(200, 180, 100, 135, px)
        hit = math.exp(-(t / .06) ** 2)
        out = 1 - smooth(prog(t, .7, .95))
        cracks(B, 0, 2, 56, out3(clamp(t / .15)), .9 * out, PLAGUE, 4, 9, FL, dark=.9 * out, width=2.4)
        for i, (x, y, h, w, sd, ln, lag) in sorted(enumerate(set_), key=lambda q: q[1][1]):
            u = (t - lag) / .16
            if u <= 0:
                continue
            up = clamp(u) ** .55 * (1 + .18 * math.sin(math.pi * clamp(u / 1.8)))
            pop = .46 + lag
            sw = smooth(prog(t, pop - .2, pop))
            gone = clamp((t - pop) / .14)
            A = B if y < 0 else L
            if gone < 1:
                T.mushroom(A, x, y, h * up, w * up * (1 + .18 * sw + .3 * gone), sd, CAP, PLAGUE, lean=ln, glow=.65 + 1.2 * sw, gone=gone)
            if t > pop:
                q = t - pop
                L.add(heat(np.exp(-(((L.X - x - ln * h) / (w * (1 + 2 * q))) ** 2 + ((L.Y - y + h + 4) / (w * .8)) ** 2)) * 1.4 * math.exp(-q * 8), PLAGUE))
                sparks(L, sp[i].at(q, x + ln * h, y - h - 4), PLAGUE, 1.35)
                T.puffs(L, [(x + ln * h + dx * (1 + 2 * q), y - h - 4 - 14 * q, w * (.6 + .9 * q), .6 * (1 - q / .45), i + j, j + q) for j, dx in enumerate((-w * .4, w * .4))] if q < .45 else [], hexc('4a1428') * .8, glow=.16, stops=PLAGUE)
        shock(L, 0, 0, 16 + 50 * out3(clamp(t / .3)), 9, 1.2 * (1 - clamp(t / .3)) ** 1.3, t, PLAGUE, FL, 4)
        L.add(heat(np.exp(-((L.X / 26) ** 2 + ((L.Y + 30) / 34) ** 2)) * .25 * hit, PLAGUE))
        yield B, L


# ------------------------------------------------------------------ Blood Rend
def claw(ts, px=1.5):
    """origin = his feet, 1.25 s: the lifted paw heats up. It goes up at .54"""
    r = random.Random(3)
    em = [(r.uniform(-60, 130), r.uniform(-60, 20), r.uniform(.1, .95), r.uniform(.24, .4), r.uniform(.6, 1.5), r.uniform(-40, 40)) for _ in range(80)]
    for t in ts:
        B, L = HD(280, 260, 130, 215, px), HD(280, 260, 130, 215, px)
        u = smooth(prog(t, .42, .56))
        hx, hy = 62 + 2 * u, -22 - 124 * u
        k = smooth(clamp((t - .2) / .9))
        B.add(heat(np.exp(-(((B.X - hx) / 40) ** 2 + ((B.Y - hy) / 36) ** 2)) * .85 * k, PLAGUE))
        cracks(B, 20, 4, 110, out3(clamp(t / 1.1)), .6 * k, PLAGUE, 6, 9, FL, dark=k, width=2.8)
        for i in range(4):                                                  # light runs along every claw
            a = -1.05 + .34 * i
            x0, y0 = hx + 2 + 7 * i - 8, hy - 12 + 5 * i
            q = np.hypot(L.X - x0, L.Y - y0)
            ln = 20 * k
            v = (L.X - x0) * math.cos(a) + (L.Y - y0) * math.sin(a)
            w = -(L.X - x0) * math.sin(a) + (L.Y - y0) * math.cos(a)
            L.add(heat(np.exp(-(w / 1.5) ** 2) * sstep(-2, 4, v) * sstep(ln + 6, ln - 4, v) * 1.6 * k, PLAGUE))
        it = []
        for x, y, b, lf, w, bend in em:
            z = (t - b) / lf
            if 0 < z < 1:
                p = lambda q: (x + (hx - x) * q ** 1.6 + bend * math.sin(math.pi * q), y + (hy - y) * q ** 1.3)
                it.append((*p(max(0, z - .09)), *p(z), w, math.sin(math.pi * z) ** .5))
        sparks(L, it, PLAGUE, 1.3)
        if t > 1.0:
            flare(L, hx + 14, hy - 14, 80 * prog(t, 1.0, 1.2), 1.1, PLAGUE, (0.0, math.pi / 2))
        yield B, L


# five cuts, from over his shoulder down and forward into the ground; origin = the middle of the 3 x 3 cells
CUTS = tuple(((-92 + 30 * i, -178 + 11 * i), (-26 + 34 * i, -108 + 9 * i), (18 + 25 * i, -34 + 9 * i), (24 + 17 * i, 16 + 11 * i), .012 * i, 60 + i) for i in range(5))


def talon(L, tip, a, ln, w, alpha):
    """a claw: black horn at the root, bone toward the point, red-hot where it cuts; the root is lost in the speed of the blow"""
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v: (tip[0] - c * u - s * v, tip[1] - s * u + c * v)
    pts = curve([P(0, 0), P(ln * .30, ln * .10), P(ln * .64, ln * .06), P(ln, -ln * .16)], 40)
    ok, u, d = L.path(pts, w + 3)
    ww = w * np.clip(u / .62, 0, 1) ** .72 + .25
    v = d / ww
    m = np.clip((ww - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok * sstep(1.0, .45, u)
    lam = np.clip(.62 * np.sqrt(np.clip(1 - v * v, 0, 1)) + .62 * v, 0, 1.2)
    tone = sstep(.05, .75, u + .10 * (sample('fine', u * 1.4, v * .2, 5) - .5))[..., None]
    col = (BONE * 1.05 * (1 - tone) + hexc('24090e') * .9 * tone) * (.22 + 1.15 * lam)[..., None] + (np.exp(-((v - .42) / .13) ** 2) * .55)[..., None] * hexc('fff0e0')
    L.cover(m * alpha, col.astype(np.float32))
    L.add(heat(np.exp(-(np.maximum(u * ln, 0) / 15)) * np.exp(-(d / (ww + 2.2)) ** 2) * ok * 2.0 * alpha, PLAGUE))


def rend(ts, px=1.25):
    """the paw is through by .10 s; the wounds close from .75 on"""
    r = random.Random(4)
    db = Debris(70, 6, (120, 360), (1.8, 6), a=(-math.pi * .75, .1), spread=110, grav=440, born=(.05, .16))
    blood = Spray(150, 7, (120, 460), (.25, .7), a=(-1.5, .75), size=(.5, 2.0), born=(.03, .14), grav=420, flat=1, spread=(70, 60))
    drops = [(r.randrange(5), r.uniform(.25, .95), r.uniform(.25, .8), r.uniform(1.5, 3.4)) for _ in range(26)]
    dst = T.Dust(30, 5, 50, 95, (12, 23), (.55, 1.0), FL, a=(-.9, 1.6))
    paths = [curve(c[:4], 60) for c in CUTS]
    for t in ts:
        B, L = HD(400, 330, 180, 235, px), HD(400, 330, 180, 235, px)
        shut = smooth(prog(t, .72, 1.08))
        out = 1 - shut
        hot = math.exp(-t * 3.2)
        flash = math.exp(-((t - .105) / .045) ** 2)
        B.add((np.exp(-(((B.X - 20) / 130) ** 2 + ((B.Y + 60) / 110) ** 2)) * (.26 * flash + .05 * out))[..., None] * RED)
        for i, (c, p) in enumerate(zip(CUTS, paths)):                       # furrows go on through the ground, along the lanes
            lag = c[4] + .07
            u = out3(clamp((t - lag) / .16))
            if u > 0:
                x0, y0 = p[-1]
                n = 34
                k = np.linspace(0, 1, n)
                ln = 74 - 11 * abs(i - 2)                                    # five straight trenches side by side, like a harrow's
                g = np.stack([x0 - 16 + ln * k * u, y0 - 5 + 9 * k * u], 1)
                ok, uu, d = B.path(g, 11)
                w = 5.6 * np.clip(uu / .16, 0, 1) ** .7 * np.clip((1 - uu) / .84, 0, 1) ** .75 * (.8 + .4 * sample('fine', uu * 2.2 + i, d * 0 + .2, i + 2)) + 1e-3
                m = np.clip((w - np.abs(d)) * B.k * .7 + .5, 0, 1) * ok * (w > .4)
                B.cover(m * out, NIGHT)
                B.add(heat(m * np.exp(-(d / (w * .45 + .4)) ** 2) * (.45 + 2.2 * hot) * out, PLAGUE))
                lip = np.exp(-((np.abs(d) - w - 1.4) / 1.5) ** 2) * ok * np.clip(w / 3, 0, 1) * (uu > .02) * (uu < .98)
                B.cover(lip * .75 * out, hexc('6b4a34') * (.5 + .8 * sample('fine', B.X / 50, B.Y / 50, 3))[..., None])
        T.puffs(B, dst.at(t - .06, 30, 10, front=False, alpha=.7), hexc('7e4a40') * .8)
        for i, (c, p) in enumerate(zip(CUTS, paths)):                       # the wounds in the air
            lag = c[4]
            u = clamp((t - lag) / .085)
            if u <= 0:
                continue
            n = len(p)
            k = np.linspace(0, 1, n)
            m = max(5, int(n * u))
            open_ = (9.4 - 1.3 * abs(i - 2)) * (1 + .10 * math.sin(t * 9 + i) * math.exp(-t * 2)) * (1 - shut) ** .7
            q = p[:m]
            ok, uu, d = L.path(q, 30)
            uu = uu * k[m - 1]
            z = np.clip(uu, 0, 1)
            prof = open_ * np.clip(z / .62, 0, 1) ** .85 * np.clip((1 - z) / .38, 0, 1) ** .60
            w = prof * (1 + .34 * (sample('cloud', uu * 1.5 + i * .3, np.sign(d) * .2 + .4, i + 3) - .5)) + 1e-3
            v = d / w
            av = np.abs(v)
            a = np.clip((w - np.abs(d)) * L.k * .7 + .5, 0, 1) * ok * (w > .35)
            # inside: night, a slow red weather far behind it
            veins = sample('ridge', uu * 1.1 + i * .2 - t * .22, d / 70 + .3, 7)
            fog = sample('cloud', uu * .9 - t * .15, d / 60 + i * .2, 5)
            L.cover(a, NIGHT + (WINE * .9 + RED * .10) * (fog ** 2 * .75 * (1 - av * .4))[..., None], .98)
            lip = np.exp(-((1 - av) * w / 1.5) ** 2) * a
            e = np.clip(veins - .66, 0, 1) ** 1.2 * 2.6 * a * (1 - av) + lip * np.where(v > 0, .95 + 1.5 * hot, .30 + .6 * hot)
            e = e + np.where((av > 1) & ok, np.exp(-(np.abs(d) - w) / 2.6), 0) * (.20 + 1.0 * hot) * np.clip(prof / 3, 0, 1)
            L.add(heat(e * out ** .5, PLAGUE))
            skin = np.where((av > 1) & ok, np.exp(-(np.abs(d) - w) / 1.5), 0) * np.clip(prof / 3, 0, 1)
            L.cover(skin * .5 * out, hexc('24060e') * .9)
        for j, q0, b, ln in drops:                                          # it runs out of them
            q = (t - b) / .5
            if 0 < q < 1:
                x, y = paths[j][int(q0 * 59)]
                drop(L, x, y + 6 + 150 * (q * .5) ** 2 + 26 * q, 1.7, 9 + 16 * q, GOUT, PLAGUE, 1 - q ** 3)
        if t < .16:                                                         # five talons go through
            for i, (c, p) in enumerate(zip(CUTS, paths)):
                u = clamp((t - c[4] + .012) / .10)
                if 0 < u < 1:
                    m = int(u * 59)
                    a = math.atan2(*(p[min(59, m + 2)] - p[max(0, m - 2)])[::-1])
                    talon(L, p[m] + (p[m] - p[max(0, m - 1)]) * 2, a, 92, 9.0, clamp((1 - u) * 6))
        T.puffs(L, dst.at(t - .06, 30, 10, front=True, alpha=.6), hexc('7e4a40') * .8)
        z = clamp((t - .08) / .45)
        if 0 < z < 1:
            shock(L, 40, 24, 24 + 140 * out3(z), 18 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t, PLAGUE, FL, 3)
        flare(L, 62, 20, 170, 1.5 * flash, PLAGUE, (.25, math.pi / 2 + .25))
        kit.rocks(L, db.at(t, 40, 20, 14, fade=(.6, .9)), .5, RED, (40, 0, 30), albedo=(.13, .09, .08))
        sparks(L, blood.at(t, 10, -40, floor=52), PLAGUE, 1.7)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'hollow-maw-breath': dict(fn=breath, ts=S(0, 2.2, 2.2 / 53), ms=2200 / 53, split=True),
    'hollow-maw-bellow': dict(fn=bellow, ts=S(0, 42 * F), ms=1000 / 30, split=True),
    'hollow-maw-spore': dict(fn=spore, ts=S(0, 30 * F), ms=1000 / 30, split=True),
    'hollow-maw-claw': dict(fn=claw, ts=S(0, 1.25, 1.25 / 30), ms=1250 / 30, split=True),
    'hollow-maw-rend': dict(fn=rend, ts=S(0, 34 * F), ms=1000 / 30, split=True),
}
