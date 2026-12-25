"""Elder Treant, F10, the two skills that call on the wood. Call of the Forest — a ring of standing stones older than he is rises round him and its
signs take fire one after another: the last one lit is the end of the three seconds in which he can be stopped. Then a bud as high as a
man pushes up on every cell he chose, opens, and the beast steps out. Bark Guard — branches rise on both sides of
him and bow to each other over his head like a wreath, roots plait themselves in front, and a shield cut from the heart of an old tree
hangs on the side of the enemy, amber running in its rings. It stands as long as the guard does; then it splits and the leaves fall."""
import math
import random

import numpy as np

import titan as T
import kit
from blend import burnt, put
from kit import (TAU, Debris, Spray, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from titan import job

FL = .46
LIME, LEAF, SUN, PALE = hexc('a6de2c'), hexc('4c8c14'), hexc('ffd85a'), hexc('fdffdc')
SAP = [(0, LIME * 0), (.12, LEAF * .22), (.34, LEAF * .50 + LIME * .10), (.72, LIME * .95 + SUN * .25), (1.2, LIME * 1.8 + SUN * 1.6), (1.9, SUN * 3.2 + PALE * 1.6), (3.2, PALE * 8)]
HONEY, AMBER, RESIN = hexc('ffc04a'), hexc('ff8a1e'), hexc('7a3204')
GUM = [(0, AMBER * 0), (.12, RESIN * .4), (.36, AMBER * .32), (.75, AMBER * .95 + HONEY * .2), (1.2, HONEY * 1.9 + AMBER * .6), (1.9, HONEY * 3.2 + PALE * 1.3), (3.2, PALE * 8)]
LEAVES = (hexc('e2cf3c') * .95, hexc('a9c22e') * .85, hexc('6f9a26') * .8)


class HD(kit.HD):
    burn = (.10, .14, .04)


class HB(kit.HD):
    burn = (.12, .12, .05)


# ------------------------------------------------------------------ Call of the Forest: the ring
N = 9
R = random.Random(12)
STONES = []
for _i in range(N):
    _a = math.radians(-90) + TAU * (_i + .5) / N
    _x, _y = 138 * math.cos(_a), 138 * FL * math.sin(_a)
    _far = _y < 14
    STONES.append(dict(x=_x + R.uniform(-5, 5), y=_y, h=(R.uniform(100, 122) if _far else R.uniform(40, 50)) * (1.62 if abs(_x) < 60 and _far else 1.18 if abs(_x) < 110 and _far else 1), w=R.uniform(14, 17) * (1.2 if abs(_x) < 60 and _far else 1 if _far else .92),
                       lean=R.uniform(-.06, .06) + _x * .0006, seed=20 + _i, sign=_i % 5, far=_y < 0))
ORDER = sorted(range(N), key=lambda i: (abs(math.atan2(STONES[i]['x'], -STONES[i]['y'])), i))           # the far ones first, the two in front last


def sign(kind):
    """an old sign cut into a stone, as strokes inside -1..1"""
    if kind == 0:
        q = np.linspace(0, 1, 34)
        a = q * TAU * 2.1
        return [np.stack([np.cos(a) * (.12 + .78 * q), np.sin(a) * (.12 + .78 * q)], 1)]
    if kind == 1:
        return [np.array([(0, 1), (0, -.9)]), np.array([(-.65, .1), (0, -.35), (.65, .1)]), np.array([(-.5, -.4), (0, -.85), (.5, -.4)])]
    if kind == 2:
        a = np.linspace(-2.3, 2.3, 26)                                       # a horned moon over a seed
        return [np.stack([np.sin(a) * .78, .78 * np.cos(a) - .12], 1), np.array([(0, -.12), (.16, .06), (0, .24), (-.16, .06), (0, -.12)])]
    if kind == 3:
        out = []
        for j in range(3):
            q = np.linspace(0, 1, 20)
            a = q * TAU * .95 + j * TAU / 3
            out.append(np.stack([np.cos(a) * .42 * q + math.cos(j * TAU / 3) * .42, np.sin(a) * .42 * q + math.sin(j * TAU / 3) * .42], 1))
        return out
    return [np.array([(-.8, -.55 + .55 * j + .0), (-.4, -.85 + .55 * j), (0, -.55 + .55 * j), (.4, -.85 + .55 * j), (.8, -.55 + .55 * j)]) for j in range(3)]


STONEBOX = (120, 290, 60, 262)
BUDBOX = (250, 220, 125, 160)
GUARDBOX = (370, 320, 185, 262)
WREATH_POSES = [i / 13 for i in range(14)] + [10 + i / 20 for i in range(20)] + [20 + i / 8 for i in range(9)]


def bud_state(t):
    """out of the ground, open, the light in it before it opens, withered"""
    op = clamp((t - .56) / .34)
    return out3(clamp(t / .34)), op, smooth(prog(t, .30, .60)) * (1 - smooth(prog(t, .60, .80))), smooth(prog(t, .95, 1.46))


def standing(L, i, up, lit, t, gone=0.0, burst=0.0):
    """one stone; lit 0..1 = how far the light has run through its sign"""
    s = STONES[i]
    if up <= .02 or gone >= 1:
        return
    y = s['y'] + (1 - up) * s['h'] * 1.05
    q = clamp(lit) * 4
    j = min(3, int(q))
    put(L, 'treant-stones', i * 10 + j, s['x'], y, alpha=1 - gone, floor=s['y'] + 5)
    if q > j:
        put(L, 'treant-stones', i * 10 + j + 1, s['x'], y, alpha=(1 - gone) * (q - j), floor=s['y'] + 5)
    if lit > .9:
        put(L, 'treant-stones', i * 10 + 5, s['x'], y, alpha=(1 - gone) * (.25 + .18 * math.sin(t * 7 + s['seed']) + 1.3 * burst), floor=s['y'] + 5, only_light=True)


def when(i):
    """at what time stone i lights up"""
    return .55 + 2.15 * ORDER.index(i) / (N - 1)


def beams(L, s, e, t, top):
    """light that stands over a stone"""
    y0 = s['y'] - s['h'] * .55
    v = np.clip((y0 - L.Y) / top, 0, 1)
    w = s['w'] * (.75 + .5 * v)
    n = sample('ridge', (L.X - s['x']) / 60 + s['seed'] * .1, L.Y / 300 + t * .9, 6)
    L.add(heat(np.exp(-((L.X - s['x']) / w) ** 2) * (L.Y < y0) * sstep(0, .1, v) * (1 - v) ** 1.6 * (.25 + 1.0 * n) * e, SAP))


def ring(ts, px=1.25):
    """origin = his feet, 3 s"""
    r = random.Random(4)
    lv = T.Leaves(60, 3, (18, 60), (5, 10), (1.0, 1.7), spread=(150, 40), born=(.2, 2.6), grav=-34, cols=LEAVES)
    fly = [(r.uniform(0, TAU), r.uniform(60, 165), r.uniform(10, 150), r.uniform(.5, 1.5), r.uniform(.4, 1.1), r.uniform(0, 6), r.uniform(.7, 1.8)) for _ in range(54)]
    for t in ts:
        B, L = HD(440, 390, 220, 290, px), HD(440, 390, 220, 290, px)
        k = smooth(clamp(t / 1.1))
        done = sum(clamp((t - when(i)) / .30) for i in range(N)) / N
        rho, th = np.hypot(B.X, B.Y / FL), np.arctan2(B.Y / FL, B.X) / TAU
        z = sample('ridge', th * 3 + t * .06, rho / 300, 6)
        # ground: a worn path between the stones, and the light that runs along it
        g = sample('fine', B.X / 80, B.Y / 40, 3)
        B.cover(np.exp(-((rho - 138) / 17) ** 2) * k * (.35 + .5 * g), hexc('2c2414') * .8, .75)
        B.add(heat((np.exp(-((rho - 138) / 3.4) ** 2) * (.25 + 1.1 * z) + np.exp(-((rho - 112) / 1.5) ** 2) * .35 + np.exp(-(rho / 120) ** 2) * .16) * (.25 + 1.1 * done) * k, SAP))
        for i in sorted(range(N), key=lambda i: STONES[i]['y']):
            s = STONES[i]
            A = B if s['far'] else L
            up = out3(clamp((t - .05 - .045 * ORDER.index(i)) / .42))
            q = clamp((t - when(i)) / .30)
            jolt = math.exp(-((t - when(i) - .30) / .12) ** 2)
            if q > .4:
                beams(A, s, (.30 + .85 * jolt) * q, t, 150)
            standing(A, i, up, q, t, 0, .6 * jolt)
            if 0 < up < 1:
                T.puffs(A, [(s['x'] + d * 15, s['y'] - 4 * up, 10 + 7 * up, .6 * (1 - up), i + d, d) for d in (-1, 1)], hexc('8a7a58') * .6)
        it = []
        for a, q0, hh, w, sp, p, wd in fly:                                   # fireflies
            aa = a + t * sp * .5
            x, y = math.cos(aa) * q0, math.sin(aa) * q0 * FL - hh * (.8 + .2 * math.sin(t * w + p))
            e = k * clamp(.35 + .65 * math.sin(t * 3 * w + p * 3)) * (.4 + .6 * done)
            it.append((x, y, x + 1.2, y + .6, wd, e, math.sin(aa) > 0))
        sparks(L, [q[:6] for q in it if q[6]], SAP, 1.5)
        sparks(B, [q[:6] for q in it if not q[6]], SAP, 1.5)
        lv.draw(L, t, 0, -6, .10, SAP)
        yield B, L


def ring_open(ts, px=1.25):
    """origin = his feet, 1.1 s: every sign flares, the light goes up in one crown and the stones go back"""
    lv = T.Leaves(120, 9, (120, 420), (5, 11), (.5, 1.1), a=(-math.pi, 0), spread=(120, 30), born=(0, .12), grav=90, cols=LEAVES)
    sp = Spray(120, 5, (60, 330), (.3, .8), a=(-math.pi, 0), born=(0, .1), grav=60, spread=(140, 40))
    for t in ts:
        B, L = HD(480, 390, 240, 290, px), HD(480, 390, 240, 290, px)
        hit = math.exp(-t * 5)
        gone = smooth(prog(t, .30, 1.0))
        rho = np.hypot(B.X, B.Y / FL)
        B.add(heat(np.exp(-(rho / 170) ** 2) * (.18 + .5 * hit) * (1 - gone), SAP))
        for i in range(2):
            z = clamp((t - .10 * i) / .55)
            if 0 < z < 1:
                shock(B, 0, 0, 120 + 100 * out3(z), 22 * (1 - z) + 3, 1.7 * (1 - z), t, SAP, FL, 4 + i)
        for i in sorted(range(N), key=lambda i: STONES[i]['y']):
            s = STONES[i]
            A = B if s['far'] else L
            beams(A, s, 1.5 * (1 - prog(t, .05, .75)) ** 1.2 * (1 if s['far'] else .6), t + 3, 190)
            standing(A, i, 1 - .80 * gone, 1.0, t + 3, smooth(prog(gone, .6, 1)), 1.3 * hit)
        lv.draw(L, t, 0, -16, .12, SAP)
        sparks(L, sp.at(t, 0, -20), SAP, 1.8)
        yield B, L


# ------------------------------------------------------------------ the buds
def bud(ts, px=1.5):
    """origin = the feet of the beast that will step out. It shuts at .30 s, opens at .64 s, 1.5 s in all"""
    lv = T.Leaves(26, 6, (60, 200), (4, 8), (.5, .9), a=(-math.pi, 0), spread=(18, 6), born=(.60, .72), grav=80, cols=LEAVES)
    sp = Spray(80, 3, (60, 300), (.25, .65), a=(-math.pi, 0), born=(.62, .72), grav=60, spread=(12, 8))
    for t in ts:
        B, L = HD(*BUDBOX, px), HD(*BUDBOX, px)
        up, op, pulse, wilt = bud_state(t)
        op = out3(op)
        gone = smooth(prog(t, 1.08, 1.48))
        n = sample('fine', B.X / 60, B.Y / 30, 4)
        rho = np.hypot(B.X, B.Y / FL)
        B.cover(sstep(1.05, .4, rho / 52 + (n - .5) * .5) * up, hexc('1c140a'), .75 * (1 - gone))
        B.add(heat(np.exp(-(rho / 60) ** 2) * (.25 + .5 * pulse + .9 * math.exp(-((t - .64) / .12) ** 2)) * up * (1 - gone), SAP))
        z = clamp((t - .60) / .5)
        if 0 < z < 1:
            shock(B, 0, 0, 14 + 72 * out3(z), 13 * (1 - z) + 2, 1.5 * (1 - z), t, SAP, FL, 5)
        B.add(heat(np.exp(-((B.X / (30 + 40 * op)) ** 2 + ((B.Y + 46) / (56 + 30 * op)) ** 2)) * (.40 * pulse + 1.1 * math.exp(-((t - .66) / .10) ** 2)), SAP))
        for A, nm in ((B, 'treant-bud-far'), (L, 'treant-bud-near')):
            m = .6 * sample('fine', A.X / 80, A.Y / 80, 4) + .4 * np.clip((A.Y + 60) / 80, 0, 1)
            burnt(A, nm, t, m, gone, SAP, rim=.7)
        if 0 < t < .35:
            T.puffs(L, [(d * 24, -4, 9 + 14 * up, .55 * (1 - up), 2 + d, d) for d in (-1, 0, 1)], hexc('8a7a58') * .6)
        lv.draw(L, t, 0, -34, .15, SAP)
        sparks(L, sp.at(t, 0, -40), SAP, 1.7)
        yield B, L


# ------------------------------------------------------------------ Bark Guard
GOLDEN = (hexc('ffd04a') * .95, hexc('f0a024') * .9, hexc('d87818') * .85, hexc('b8b030') * .8)
# the wreath: branches that rise on both sides behind him and bow to each other over his head
WREATH = []
for _s in (-1, 1):
    for _j, (_x, _y, _out, _top, _in, _w) in enumerate(((104, 0, 150, -118, 96, 7.5), (90, -14, 150, -164, 74, 9), (72, -26, 134, -206, 46, 10), (50, -36, 112, -232, 16, 9), (86, -8, 124, -140, 60, 6))):
        WREATH.append((curve([(_s * _x * .94, _y), (_s * (_x + 14) * .92, _y - 32), (_s * _out * .88, _y * .4 + _top * .49), (_s * (_out + _in) * .47, _top * .85), (_s * _in * .94, _top * .92)], 60), _w, _j + (5 if _s > 0 else 0), _s))


SX, SY, SR = 66, -50, 47                                                     # the shield, on the side of the enemy


def guard_gather(ts, px=1.5):
    """origin = his feet, 1 s: resin wells up, bark and chips fly to him"""
    r = random.Random(8)
    ch = [(r.uniform(0, TAU), r.uniform(120, 200), r.uniform(0, .6), r.uniform(.28, .42), r.uniform(5, 13), r.uniform(1.6, 3.4), r.uniform(-60, -10), r.uniform(-8, 8), r.randrange(50)) for _ in range(56)]
    for t in ts:
        B, L = HB(400, 270, 200, 200, px), HB(400, 270, 200, 200, px)
        k = smooth(t)
        cracks(B, 0, 4, 128, out3(k), .85 * k, GUM, 11, 10, FL, dark=k, width=3.4)
        B.add(heat(np.exp(-((B.X / 120) ** 2 + (B.Y / (120 * FL)) ** 2)) * .34 * k, GUM))
        for a, q0, b, l, ln, w, hh, sp, sd in sorted(ch, key=lambda q: math.sin(q[0])):
            z = (t - b) / l
            if not 0 < z < 1:
                continue
            q = 1 - z ** 1.7
            aa = a + 1.2 * z
            x, y = math.cos(aa) * (q0 * q + 66 * (1 - q)), math.sin(aa) * (q0 * q + 66 * (1 - q)) * FL + hh * math.sin(math.pi * min(1, z * .9 + .1)) - 24 * z
            d = sp * z + a
            A = L if math.sin(aa) > 0 else B
            put(A, 'treant-chips', (sd % 4) * 12 + int((sp * z / TAU + sd * .07) * 12) % 12, x, y, ln / 14, d, clamp(z * 8) * clamp((1 - z) * 6))
        yield B, L


def guard(mode):
    def fn(ts, px=1.5):
        r = random.Random(5)
        mo = [(r.uniform(-110, 110), r.uniform(-20, 34), r.random(), r.uniform(60, 130), r.uniform(.6, 1.6)) for _ in range(30)]
        db = Debris(34, 6, (60, 260), (2, 6), spread=110, grav=360)
        lv = T.Leaves(90, 6, (50, 230), (7, 13), (.5, .8), a=(-math.pi, .4), spread=(120, 80), born=(0, .25), grav=150, cols=GOLDEN)
        for t in ts:
            B, L = HB(370, 320, 185, 262, px), HB(370, 320, 185, 262, px)
            ph = t / 1.6
            on, off = mode == 'on', mode == 'off'
            fade = smooth(prog(t, .25, .75)) if off else 0.0
            light = (.55 + .20 * math.cos(ph * TAU)) if mode == 'hold' else (.75 + 1.1 * math.exp(-((t - .28) / .12) ** 2)) if on else (.75 + 1.4 * math.exp(-t * 7)) * (1 - fade)
            rho = np.hypot(B.X, B.Y / FL)
            B.add(heat((np.exp(-(rho / 112) ** 2) * .22 + np.exp(-((rho - 104) / 4) ** 2) * .30) * light * (1 - fade), GUM))
            q = min(1, t / .5) if on else 10 + ph % 1 - .015 if not off else 20 + clamp(t / .75)
            for A, nm in ((B, 'treant-wreath'), (L, 'treant-hedge')):
                n = .75 * sample('fine', A.X / 80, A.Y / 80, 4) + .25 * np.clip((A.Y + 240) / 280, 0, 1)
                burnt(A, nm, q, n, smooth(prog(t, .34, .78)) if off else 0.0, GUM, rim=.6)
            L.add(heat(np.exp(-(((L.X - SX) / 60) ** 2 + ((L.Y - SY) / 58) ** 2)) * .16 * light * (1 - fade) * (clamp((t - .16) / .18) if on else 1), GUM))
            if on:
                z = clamp((t - .22) / .35)
                if z > 0:
                    shock(B, 0, 4, 60 + 80 * out3(z), 18 * (1 - z) + 3, 1.6 * (1 - z), t, GUM, FL, 5)
                    flare(L, SX, SY, 110, 1.4 * (1 - z) ** 2, GUM, (0, math.pi / 2))
                T.puffs(L, [(x, 26, 14 + 10 * clamp(t / .4), .5 * (1 - clamp(t / .5)), j, j) for j, x in enumerate((-90, -50, -8, 34, 80))], hexc('8a7a58') * .6)
            if off:
                rays(L, SX, SY, 90, 1.0 * math.exp(-t * 7), t, GUM, 4)
                for x, y, rr, kd, po, al, _ in db.at(t, 0, -40, 22, (.45, .75)):
                    put(L, 'treant-chips', (kd % 4) * 12 + int(po * 12) % 12, x, y, rr / 8, kd * 1.3 + 3 * po, al)
                lv.draw(L, t, 0, -90, .08, GUM)
            it = []
            for x, y, b, h, w in mo:
                q = (b + ph) % 1
                yy = y - h * q
                it.append((x + 6 * math.sin(q * 6 + x), yy, x + 6 * math.sin(q * 6.2 + x), yy - 2, w, math.sin(math.pi * q) * (.8 if mode == 'hold' else clamp(t * 4) if on else 1 - fade)))
            sparks(L, it, GUM, 1.4)
            yield B, L
    return fn


JOBS = {
    'elder-treant-ring': job(ring, 3.0, 15),
    'elder-treant-ring-open': job(ring_open, 1.1, 20),
    'elder-treant-bud': job(bud, 1.5, 24),
    'elder-treant-guard-gather': job(guard_gather, 1.0, 20),
    'elder-treant-guard-on': job(guard('on'), .5, 24),
    'elder-treant-guard': job(guard('hold'), 1.6, 12.5),
    'elder-treant-guard-off': job(guard('off'), .8, 20),
}
