"""Forest Oblivion, F20, the two skills of the ground. Oblivion Root Crush — a crack runs round the six cells before him and the earth inside it goes
black; it is a mouth. Fangs of dead root as long as a man stand up along its rim and bite shut once, with the light of the core between
the teeth. Dark Mist Collapse — a mere of black water opens under the party: drowned birches stand in it, mist crawls over its banks,
corpse lights drift; whoever wades in it is slow, for as long as it lies there."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import lay, put
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, flare, heat, hexc, lightning, out3, prog, rays, sample, shock, smoke, smooth, sparks, sstep)
from titan import job, rubble

FL = .46
CYAN, ICE, VIOLET, PLUM, VOID, ROSE = hexc('35d6ff'), hexc('d8fbff'), hexc('8a3cff'), hexc('2c0a5a'), hexc('05020c'), hexc('ff5ad0')
CORE = [(0, VIOLET * 0), (.10, PLUM * .8), (.32, VIOLET * .62), (.68, VIOLET * .75 + CYAN * .9), (1.15, CYAN * 2.4), (1.9, CYAN * 2.6 + ICE * 2.2), (3.2, ICE * 8)]
ROT = [(0, VIOLET * 0), (.10, PLUM * .8), (.34, VIOLET * .7), (.75, VIOLET * 1.5 + ROSE * .35), (1.2, VIOLET * 1.4 + CYAN * 1.6), (1.9, CYAN * 2.4 + ICE * 2), (3.2, ICE * 8)]


class HD(kit.HD):
    burn = (.10, .10, .10)


# ------------------------------------------------------------------ Oblivion Root Crush
RX, RY = 96, 118                                                             # the mouth: two cells wide, three lanes deep
_r = random.Random(21)
FANGS = []
_n = 18
for _i in range(_n):
    _a = TAU * (_i + .5) / _n + _r.uniform(-.06, .06)
    _c, _s = math.cos(_a), math.sin(_a)
    _near = max(0, _s)
    FANGS.append(dict(x=_c * (RX + 4), y=_s * (RY - 2), a=_a, h=(_r.uniform(98, 128) * (1 - .52 * _near)) * (1.0 if abs(_c) > .4 else .86), w=_r.uniform(9, 12), i=_i))


def rim(L, t=0.0):
    """distance from the middle of the mouth, 1 at its torn edge"""
    th = np.arctan2(L.Y / RY, L.X / RX) / TAU
    n = sample('cloud', th * 3, np.float32(.4), 5) - .5
    return np.hypot(L.X / RX, L.Y / RY) + .10 * n + .035 * (sample('fine', L.X / 150, L.Y / 150, 6) - .5)


TEETH = []                                                                   # a second row, small, deeper in
for _i in range(24):
    _a = TAU * (_i + .5) / 24 + _r.uniform(-.05, .05)
    TEETH.append(dict(x=math.cos(_a) * RX * .86, y=math.sin(_a) * RY * .86, a=_a, h=_r.uniform(24, 40) * (1 - .3 * max(0, math.sin(_a))), w=_r.uniform(4.0, 5.6), i=30 + _i))
UP, NF = math.sqrt(1 - FL * FL), 60
MAWBOX = (480, 400, 240, 232)


def fang_state(f, t, warn):
    """how far it is out, how far shut, how much light is in it, how far it has gone back down"""
    small = f['h'] < 50
    if warn:
        u = smooth(clamp((t - .55 - .025 * (f['i'] % 7)) / .75))
        return (.20 if not small else .55 * u + .001) * (u if not small else 1) + (0 if small else .012 * math.sin(t * 40 + f['i']) * u), 0.0, .5 * smooth(clamp(t / 1.3)), 0.0
    q = smooth(prog(t, .50 + .012 * (f['i'] % 7), 1.05))
    hit = math.exp(-max(0, t - .16) * 7) * (t > .15)
    if small:
        return .55 + .45 * out3(clamp(t / .10)), .4 * smooth(clamp((t - .07) / .10)), (.7 + 1.3 * hit) * (1 - q), q
    shut = min(1.06, smooth(clamp((t - .07) / .10)) * (1 + .06 * math.exp(-((t - .20) / .03) ** 2)))
    return .20 + .80 * out3(clamp(t / .08)), shut * (1 - .35 * q), (.7 + 1.3 * hit) * (1 - q), q


def fang3(f, up, shut, sink=0.0):
    """a root sharpened like a tooth: up out of the rim, and over to the middle as the mouth shuts. World points and radii"""
    c, s = math.cos(f['a']), math.sin(f['a'])
    h = f['h'] * up
    big = f['h'] > 50
    ox, oy = c * (16 + 6 * math.sin(f['i'])) * (1 if big else -.6), s * 7 * (1 if big else -1)          # open it leans outwards, shut its point lies over the middle
    ix, iy = -c * RX * (.80 if big else .34), -s * RY * (.46 if big else .22)
    k = np.linspace(0, 1, NF)
    gx = c * 5 * np.sin(math.pi * k) + (ox * (1 - shut) + ix * shut) * up * k ** (1.5 + .5 * shut)
    gy = (oy * (1 - shut) + iy * shut) * up * k ** 1.6
    z = h * (1 - .30 * shut) * k ** (1 - .22 * shut) - 7 - f['h'] * 1.05 * sink
    w = f['w'] * (1.10 - .10 * k) * np.clip(1 - k, 0, 1) ** .70 * (1 + .07 * np.sin(k * 15 + f['i'])) * (.55 + .45 * min(1, up)) + .15
    return np.stack([f['x'] + gx, -(f['y'] + gy) / FL, z / UP], 1), w


def lip_state(t, warn):
    """how far the crust has broken inwards, how far the ground has shut again, the light in its cracks"""
    if warn:
        return smooth(clamp((t - .30) / 1.0)), 0.0, 1.4 * smooth(clamp(t / 1.3))
    return 1.0, smooth(prog(t, .72, 1.12)), 1.2 + 3 * math.exp(-max(0, t - .16) * 6) * (t > .15)


def pit(B, k, t, e, close=0.0):
    """the black inside: no floor, only the pull of something deep down"""
    r = rim(B) / max(k, .02)
    a = np.clip((1 - r) * RX * k * B.k * .35 + .5, 0, 1)
    wall = np.clip(r, 0, 1)
    th = np.arctan2(B.Y / RY, B.X / RX) / TAU
    n = sample('ridge', th * 4, wall * .5 - t * .25, 4)
    B.cover(a * (1 - close), VOID + PLUM * (.45 * wall ** 6 * n)[..., None], .98)
    B.void = a * (1 - close) * .8
    B.add(heat(a * (1 - close) * (np.exp(-(r / .42) ** 2) * .16 * e + wall ** 8 * (.15 + 1.1 * n) * .60 * e), ROT))
    lip = np.exp(-((r - 1.0) * RX / 2.4) ** 2)
    B.add(heat(lip * (.25 + 1.5 * sample('ridge', th * 6 + t * .1, np.float32(.3), 7)) * e * .55 * (1 - close), CORE))


def warn(ts, px=1.25):
    """origin = the middle of the 2 x 3 cells, 1.4 s: the crack runs round, the ground sinks, the points of the teeth show"""
    st = random.Random(3)
    ch = [(st.uniform(-RX, RX) * .8, st.uniform(-RY, RY) * .8, st.uniform(.3, 1.2), st.uniform(1.4, 3.6), st.randrange(6), st.random(), st.uniform(14, 44)) for _ in range(34)]
    for t in ts:
        B, L = HD(300, 340, 150, 180, px), HD(300, 340, 150, 180, px)
        k = smooth(clamp(t / 1.3))
        r = rim(B)
        th = np.mod(np.arctan2(B.Y / RY, -B.X / RX) / TAU + 1, 1)             # it starts on his side and meets on the far one
        d = np.minimum(th, 1 - th) * 2
        run = out3(clamp(t / .75)) * 1.06
        on = sstep(run, run - .05, d)
        n = sample('fine', B.X / 60, B.Y / 60, 5)
        B.cover(np.clip((1 - r) * 3, 0, 1) * k * (.55 + .35 * n), VOID + PLUM * .10, .86)
        w = 2.0 + 3.4 * k
        q = np.exp(-((r - 1) * RX / w) ** 2) * on
        B.cover(q, VOID, .92)
        z = sample('ridge', th * 6, r, 7)
        B.add(heat(np.exp(-((r - 1) * RX / (w * .55)) ** 2) * on * (.22 + 1.1 * z) * (.5 + .6 * k), CORE))
        head = np.exp(-(((d - run) * 300) / 14) ** 2) * np.exp(-((r - 1) * RX / 6) ** 2) * (run < 1.02)
        B.add(heat(head * 1.7, CORE))
        B.add(heat(np.exp(-(r / .7) ** 2) * (.05 + .12 * k) * sample('cloud', B.X / 160 + t * .2, B.Y / 160, 8), ROT))
        if t > .25:                                                          # the crust breaks along the crack and hangs into the dark
            al = smooth(clamp((t - .25) / .25))
            lay(B, 'oblivion-mouth-far', 100 + t, al, .60, mask=sstep(run + .02, run - .06, d))
            lay(L, 'oblivion-mouth-near', 100 + t, al, .60, mask=sstep(run + .02, run - .06, d))
        rubble(L, [(x * (1 - .1 * k), y - hh * clamp((t - b) / .8) ** 1.4, s, kd, (po + t * .5) % 1, clamp((t - b) * 5), .3) for x, y, b, s, kd, po, hh in ch if t > b], 'rot')
        yield B, L


def bite(ts, px=1.25):
    """origin = the middle of the 2 x 3 cells, 1.2 s: the teeth stand up (.07 s), shut (.17 s), hold, and sink back"""
    sp = Spray(230, 5, (90, 540), (.2, .7), size=(.3, 1.2), born=(.14, .22), grav=80, flat=.9)
    db = [(y, Debris(20, 7 + i, (110, 400), (2, 6.5), a=(-math.pi + .1, -.1), spread=210, grav=460, born=(.0, .16))) for i, y in enumerate((-92, -20, 52, 104))]
    ds = T.Dust(26, 6, 96, 90, (12, 26), (.5, .95), .9, 22)
    for t in ts:
        B, L = HD(480, 400, 240, 232, px), HD(480, 400, 240, 232, px)
        hit = math.exp(-max(0, t - .16) * 7) * (t > .15)
        gone = smooth(prog(t, .62, 1.12))
        e = .7 + 1.3 * hit
        pit(B, 1.0, t, e * (1 - gone), smooth(prog(t, .70, 1.12)))
        out = 1 - smooth(prog(t, .95, 1.18))
        lit = .60 + .40 * clamp(t / .06) * (1 - smooth(prog(t, .74, .98)))       # the stones are darker than the teeth
        lay(B, 'oblivion-mouth-far', t, out, lit)
        lay(L, 'oblivion-mouth-near', t, out, lit)
        if t > .12:
            m = (0, -46)
            L.add(heat(np.exp(-(((L.X - m[0]) / 62) ** 2 + ((L.Y - m[1]) / 54) ** 2)) * .55 * hit, CORE))
            rays(L, *m, 150, .60 * hit, t, CORE, 6, .9)
            flare(L, *m, 200, 1.1 * hit, CORE, (0, math.pi / 2))
            for i in range(2):
                z = clamp((t - .15 - .06 * i) / .5)
                if 0 < z < 1:
                    shock(B, 0, 0, 90 + 130 * out3(z), 24 * (1 - z) + 3, 1.7 * (1 - z), t, CORE, 1.0, 5 + i)
            rg = random.Random(int(t * 24))
            for _ in range(int(5 * hit + .4)):                               # the light of the core jumps from tooth to tooth
                a, b = rg.sample(FANGS, 2)
                lightning(L, (a['x'] * .5, a['y'] * .5 - 60), (b['x'] * .5, b['y'] * .5 - 50), rg, 14, .9 * hit, CORE, 1.1, 1)
        T.puffs(B, [(x, y * 1.0, r, a * .55, k, tu) for x, y, r, a, k, tu in ds.at(t - .14, 0, 0)], hexc('4a4058') * .55)
        rubble(L, [q for y, d in db for q in d.at(t, 0, y, y + 12, (.65, 1.0))], 'rot')
        sparks(L, sp.at(t, 0, -40, 110), CORE, 1.8)
        yield B, L


# ------------------------------------------------------------------ Dark Mist Collapse
MX, MY = 142, 88                                                             # 3 x 2 cells of black water
TREES = [(-112, -40, 118, 5.2, -.10, 1), (-62, -66, 150, 6.4, .06, 2), (4, -78, 96, 4.6, -.14, 3), (58, -68, 138, 6.0, .10, 4), (112, -38, 104, 5.0, .16, 5), (-134, 22, 58, 4.0, -.26, 6), (130, 30, 52, 3.8, .24, 7)]
TL = 3.0


BIRCHBOX = (190, 210, 95, 194)


def birch(A, i, up, alpha=1.0, t=0.0):
    """a drowned birch and what the black water gives back of it"""
    x, y, h = TREES[i][:3]
    if up <= .03 or alpha <= .02:
        return
    m = np.clip((y + 2 - A.Y) * A.k * .5 + .5, 0, 1)
    T = HD(A.w, A.h, A.ox, A.oy, A.px)
    put(T, 'oblivion-birches', i, x + 1.6 * math.sin(t * 2 + i), y - (1 - up) * h, 1, 0, .34 * alpha, .8, mirror=True)
    q = T.a * (1 - m) * A.void_on
    A.c = A.c * (1 - q[..., None]) + T.c * ((1 - m) * A.void_on)[..., None]
    T = HD(A.w, A.h, A.ox, A.oy, A.px)
    put(T, 'oblivion-birches', i, x, y + (1 - up) * h, 1, 0, alpha)
    q = T.a * m
    A.light *= 1 - q[..., None]
    A.c = A.c * (1 - q[..., None]) + T.c * m[..., None]
    A.a = A.a * (1 - q) + q
    w = np.exp(-(((A.X - x) / (TREES[i][3] * 2.2)) ** 2 + ((A.Y - y - 1) / 2.2) ** 2))          # a line of light where it stands in the water
    A.add(heat(w * .5 * up * alpha, CORE))


def mere(mode):
    def fn(ts, px=1.25):
        r = random.Random(4)
        wisp = [(r.uniform(-110, 110), r.uniform(-52, 58), r.uniform(26, 78), r.random(), r.choice((1, 1, 2)), r.uniform(1.0, 2.2)) for _ in range(13)]
        ash = [(r.uniform(-135, 135), r.uniform(-70, 80), r.random(), r.uniform(30, 90), r.uniform(.4, 1.2)) for _ in range(46)]
        ring = [(r.uniform(-100, 100), r.uniform(-48, 58), r.random()) for _ in range(9)]
        for t in ts:
            B, L = HD(400, 340, 200, 220, px), HD(400, 340, 200, 220, px)
            on, off = mode == 'on', mode == 'off'
            ph = t / TL
            k = out3(clamp(t / .62)) if on else 1 - smooth(clamp((t - .05) / .70)) if off else 1.0
            al = 1.0 if not off else (1 - smooth(prog(t, .25, .80)))
            X, Y = B.X, B.Y
            th = np.arctan2(Y / MY, X / MX) / TAU
            n = sample('cloud', th * 3, np.float32(.4), 5) - .5
            rho = np.hypot(X / MX, Y / MY) + .13 * n + .03 * (sample('fine', X / 170, Y / 120, 6) - .5)
            d = (max(k, .02) - rho)
            a = np.clip(d * MY * B.k * .30 + .5, 0, 1) * al
            # water: a slow whirl, light lying on it in thin lines; the noise closes after one round of the loop
            sw = th + .16 * np.log(np.maximum(rho, .08)) + ph
            r1 = sample('ridge', sw, rho * .55, 7)
            r2 = sample('cloud', sw * 2, rho * .8 + .3, 8)
            B.cover(a, VOID * 1.2 + PLUM * (.24 * r2 ** 2.4)[..., None], .94)
            B.void = a * .75
            B.add(heat(a * (np.clip(r1 - .64, 0, 1) * 1.7 * np.clip(rho * 1.3, .2, 1)), CORE))
            shore = (np.exp(-(d * MY / 1.8) ** 2) + .30 * np.exp(-((d * MY - 7) / 1.1) ** 2)) * al
            B.add(heat(shore * (.10 + 1.0 * sample('ridge', th * 5 - ph, np.float32(.3), 9)) * .95, CORE))
            for x, y, b in ring:                                              # rings where something moved
                q = (b + ph * 2) % 1
                rr = np.hypot(X - x, (Y - y) / .5)
                B.add(heat(np.exp(-((rr - 26 * q) / 1.3) ** 2) * .55 * (1 - q) * a, CORE))
            if on and t < .5:
                z = clamp(t / .5)
                shock(B, 0, 0, MX * out3(z), 26 * (1 - z) + 3, 1.7 * (1 - z), t, CORE, MY / MX, 4)
            B.void_on, L.void_on = a, np.zeros_like(a)
            for i, tr in enumerate(TREES):
                u = out3(clamp((t - .22 - .05 * tr[5]) / .40)) if on else 1.0
                birch(B if tr[1] < 10 else L, i, u * (1 - .55 * (1 - k) * off), al, ph * TAU / 2)
            # mist: rolls over the far bank and lies thin in front
            for A, y0, hgt, dens, sd in ((B, -40, 46, .62, 11), (L, 66, 26, .62, 14)):
                v = (A.Y - y0) / hgt
                m1 = sample('cloud', A.X / 256 + ph, A.Y / 150 + .1 * sd, sd)
                m2 = sample('cloud', A.X / 256 - ph + .4, A.Y / 110, sd + 1)
                m = np.exp(-v ** 2) * np.exp(-(A.X / (MX * 1.06)) ** 4) * sstep(.38, .78, .5 * m1 + .5 * m2 + .10) * min(1, k * 1.2) * al
                A.cover(m, PLUM * .50 + VIOLET * (.03 + .08 * m1)[..., None] + hexc('7a80a8') * (.10 + .22 * m2)[..., None], dens)
            it = []
            for x, y, h, b, m, w in wisp:                                     # corpse lights
                q = (b + ph * m) % 1
                xx, yy = x + 15 * math.sin(q * TAU), y - h * (.5 + .28 * math.sin(q * TAU + 1.3))
                e = (.55 + .45 * math.sin(q * TAU * 2 + x)) * k * al
                g = np.exp(-(((L.X - xx) / 8) ** 2 + ((L.Y - yy) / 9) ** 2))
                L.add(heat(g * .62 * e, CORE))
                it.append((xx, yy, xx + .1, yy - 1.8, w * 1.4, e))
            for x, y, b, h, w in ash:
                q = (b + ph) % 1
                it.append((x + 8 * math.sin(q * 6 + x), y - h * q, x + 8 * math.sin(q * 6.2 + x), y - h * q - 1.4, w, .6 * math.sin(math.pi * q) * k * al))
            sparks(L, it, CORE, 1.4)
            yield B, L
    return fn


def pour(ts, px=1.25):
    """origin = his feet, 1.5 s: night runs down from his crown and creeps away over the ground towards them"""
    r = random.Random(6)
    src = [(r.uniform(-62, 62), r.uniform(-190, -120), r.uniform(0, .7)) for _ in range(9)]

    def feed(f, t):
        for x, y, b in src:
            if t > b:
                m = np.exp(-(((f.X - x - 6 * math.sin(t * 5 + x)) / 13) ** 2 + ((f.Y - y) / 9) ** 2))
                f.splat(m * .5, .11, 0, 30, 170)
        m = np.exp(-(((f.X - 20) / 90) ** 2 + ((f.Y - 4) / 11) ** 2)) * min(1, t * 1.4)
        f.splat(m * .35, .05, 0, 210, 0)
        f.v *= 1 - .5 * sstep(-6, 14, f.Y)                                   # it spreads where it meets the ground
    sm = Sim(Fluid(440, 300, 170, 240, res=.9, rise=0, cool=1, fade=.75, churn=520, swirl=12, seed=4), feed)
    for t in ts:
        B, L = HD(440, 300, 170, 240, px), HD(440, 300, 170, 240, px)
        fl = sm.to(t)
        k = smooth(clamp(t / 1.2))
        smoke(B, fl, VOID * 1.4, PLUM * .55 + VIOLET * .07, .86)
        d = np.clip(fl.on(B, fl.d), 0, 1)
        n = sample('ridge', B.X / 170 - t * .5, B.Y / 90 - t * .5, 6)
        B.add(heat(d ** .8 * np.clip(n - .62, 0, 1) * 2.0 * k, ROT))
        x = 60 + 170 * smooth(clamp((t - .5) / 1.0))
        g = np.exp(-(((B.X - x * .6) / (x * .7)) ** 2 + ((B.Y - 6) / 20) ** 2))
        B.add(heat(g * .20 * k * sample('cloud', B.X / 120 - t, B.Y / 50, 7), CORE))
        it = []
        for i in range(34):
            a, b, c = (i * .618) % 1, (i * .377) % 1, (i * .271) % 1
            z = (t * (.7 + .5 * c) + b) % 1
            it.append((-80 + 190 * a + 60 * z, 14 - 110 * z * c, -80 + 190 * a + 60 * z + 2, 14 - 110 * z * c - 1, .5 + c, math.sin(math.pi * z) * k * .8))
        sparks(L, it, CORE, 1.3)
        yield B, L


JOBS = {
    'oblivion-maw-warn': job(warn, 1.4, 18),
    'oblivion-maw': job(bite, 1.2, 24),
    'oblivion-mere-pour': job(pour, 1.5, 20),
    'oblivion-mere-rise': job(mere('on'), .9, 20),
    'oblivion-mere': job(mere('hold'), TL, 10),
    'oblivion-mere-sink': job(mere('off'), .85, 20),
}
