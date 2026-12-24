"""Elder Treant, F10, the two skills that call on the wood. Call of the Forest — a ring of standing stones older than he is rises round him and its
signs take fire one after another: the last one lit is the end of the three seconds in which he can be stopped. Then a bud as high as a
man pushes up on every cell he chose, opens, and the beast steps out. Bark Guard — branches rise on both sides of
him and bow to each other over his head like a wreath, roots plait themselves in front, and a shield cut from the heart of an old tree
hangs on the side of the enemy, amber running in its rings. It stands as long as the guard does; then it splits and the leaves fall."""
import math
import random

import numpy as np

import kit
import standin as S
import titan as T
from extra import cover, window
from kit import (TAU, Debris, Spray, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from titan import job

FL = .46
LIME, LEAF, SUN, PALE = hexc('a6de2c'), hexc('4c8c14'), hexc('ffd85a'), hexc('fdffdc')
SAP = [(0, LIME * 0), (.12, LEAF * .22), (.34, LEAF * .50 + LIME * .10), (.72, LIME * .95 + SUN * .25), (1.2, LIME * 1.8 + SUN * 1.6), (1.9, SUN * 3.2 + PALE * 1.6), (3.2, PALE * 8)]
HONEY, AMBER, RESIN = hexc('ffc04a'), hexc('ff8a1e'), hexc('7a3204')
GUM = [(0, AMBER * 0), (.12, RESIN * .4), (.36, AMBER * .32), (.75, AMBER * .95 + HONEY * .2), (1.2, HONEY * 1.9 + AMBER * .6), (1.9, HONEY * 3.2 + PALE * 1.3), (3.2, PALE * 8)]
ROCK, MOSS = hexc('8d8f86') * .72, hexc('5d7f2a') * .75
BARK, HEART = hexc('7a5a3c') * .85, hexc('d9a866') * .85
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


def standing(L, s, up, lit, t, gone=0.0, burst=0.0):
    """one stone, moss on its shoulders; lit 0..1 = how far the light has run through its sign"""
    if up <= .02:
        return
    sp = S.spire(s['w'], s['h'], s['seed'], 0, .74)
    base = S.stone(ROCK, under=LIME * (.25 + 1.1 * lit + burst), foot=(s['x'], s['y']), reach=30 + 30 * lit, stops=SAP, glow=.14 + .30 * lit + .6 * burst, h=s['h'], seed=s['seed'], amb=(.36, .40, .40))

    def shade(n, X, Y, e):
        c, g = base(n, X, Y, e)
        z = np.clip((s['y'] - Y) / s['h'], 0, 1)
        m = sstep(.52, .86, n[..., 2] * .55 + .62 * sample('cloud', X / 90, Y / 90, s['seed']) + .22 * (z > .8) + .30 * (z < .16))
        gr = .5 + .9 * sample('fine', X / 34, Y / 34, 3)
        return (c * (1 - m)[..., None] + MOSS * (m * gr * (.35 + .8 * np.clip(n[..., 2] * .6 - n[..., 0] * .3 + .4, 0, 1)))[..., None]).astype(np.float32), g * (1 - m * .7)[..., None]
    S.stand(L, sp, s['x'], s['y'], shade, 1.0, s['lean'], up, 1.0, gone, s['seed'])
    if lit > .01 and gone < .6:
        k = s['w'] * .70
        cy = s['y'] - s['h'] * up * (.62 if s['h'] < 140 else .86)
        cx = s['x'] + math.sin(s['lean']) * s['h'] * (.62 if s['h'] < 140 else .86)
        st = sign(s['sign'])
        tot = sum(len(q) - 1 for q in st)
        done, it = 0, []
        for q in st:
            for a, b in zip(q, q[1:]):
                if done / tot < lit:
                    it.append((cx + a[0] * k, cy + a[1] * k * 1.12, cx + b[0] * k, cy + b[1] * k * 1.12, 1.25, 1.0))
                done += 1
        m = L.streaks(it)
        fr = math.exp(-((lit - 1) * 5) ** 2)
        L.cover(L.blur(m, .7) * 1.6, ROCK * .10, .8 * (1 - gone))
        L.add(heat((m * 1.15 + L.blur(m, 2.0) * .42) * (.80 + .20 * math.sin(t * 7 + s['seed']) + .55 * burst + .2 * fr) * (1 - gone), SAP))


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
            standing(A, s, up, q, t, 0, .5 * jolt)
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
            standing(A, s, 1 - .55 * gone, 1.0, t + 3, gone, 1.3 * hit)
        lv.draw(L, t, 0, -16, .12, SAP)
        sparks(L, sp.at(t, 0, -20), SAP, 1.8)
        yield B, L


# ------------------------------------------------------------------ the buds
def frond(L, base, a, ln, w, bend, col, back, alpha=1.0, t=0.0, glow=0.0, gone=0.0, seed=1):
    """one broad leaf of the bud: starts at base in direction a and curls by `bend`; its ribs let the light through"""
    k = np.linspace(0, 1, 34)
    ang = a + bend * k ** 1.5
    pts = np.asarray(base, np.float32) + np.concatenate([[[0, 0]], np.cumsum(np.stack([np.cos(ang), np.sin(ang)], 1) * ln / 33, 0)[:-1]])
    lo, hi = pts.min(0) - w - 2, pts.max(0) + w + 2
    sl = window(L, lo, hi)
    if sl is None or alpha <= .02:
        return
    ok, u, d = L.path(pts, w + 1.5)
    ok, u, d = ok[sl], u[sl], d[sl]
    X, Y = L.X[sl], L.Y[sl]
    prof = w * np.sin(math.pi * np.clip(u * .93 + .06, 0, 1) ** .72) ** .85 * (1 + .05 * np.sin(u * 40 + seed)) + 1e-3
    v = d / prof
    m = np.clip((prof - np.abs(d)) * L.k * .7 + .5, 0, 1) * ok * alpha
    if gone > 0:
        m = m * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, seed))
    rib = np.exp(-(v / .07) ** 2) + .55 * np.exp(-((np.mod(u * 7 - np.abs(v) * 1.3, 1) - .5) / .10) ** 2) * (np.abs(v) < .92)
    fold = np.clip(.55 - .45 * v * (1 if back else -1), .15, 1.1)
    g = .75 + .5 * sample('fine', X / 60, Y / 60, seed)
    c = np.asarray(col) * (fold * g * (.62 + .5 * u))[..., None] * (1 - .28 * rib)[..., None] + LEAVES[0] * (.16 * rib + .22 * np.exp(-((np.abs(v) - .93) / .07) ** 2))[..., None]
    cover(L, sl, m, c.astype(np.float32))
    if glow:
        L.light[sl] += heat((rib * .55 + .20 + .3 * (1 - np.abs(v))) * m * glow * (1 - .5 * u), SAP)


LEAVES_BACK = ((-2.45, 1.0), (-2.02, 1.12), (-1.57, 1.18), (-1.12, 1.12), (-.70, 1.0))
LEAVES_FRONT = ((-2.62, .84), (-2.10, .92), (-1.04, .92), (-.52, .84))


def bud(ts, px=1.5):
    """origin = the feet of the beast that will step out. It shuts at .30 s, opens at .64 s, 1.5 s in all"""
    lv = T.Leaves(26, 6, (60, 200), (4, 8), (.5, .9), a=(-math.pi, 0), spread=(18, 6), born=(.60, .72), grav=80, cols=LEAVES)
    sp = Spray(80, 3, (60, 300), (.25, .65), a=(-math.pi, 0), born=(.62, .72), grav=60, spread=(12, 8))
    for t in ts:
        B, L = HD(240, 210, 120, 160, px), HD(240, 210, 120, 160, px)
        up = out3(clamp(t / .34))
        op = out3(clamp((t - .58) / .26))
        pulse = smooth(prog(t, .30, .62)) * (1 - op)
        gone = smooth(prog(t, 1.0, 1.48))
        wilt = smooth(prog(t, .86, 1.45))
        n = sample('fine', B.X / 60, B.Y / 30, 4)
        rho = np.hypot(B.X, B.Y / FL)
        B.cover(sstep(1.05, .4, rho / 52 + (n - .5) * .5) * up, hexc('1c140a'), .75 * (1 - gone))
        B.add(heat(np.exp(-(rho / 60) ** 2) * (.25 + .5 * pulse + .9 * math.exp(-((t - .64) / .12) ** 2)) * up * (1 - gone), SAP))
        z = clamp((t - .60) / .5)
        if 0 < z < 1:
            shock(B, 0, 0, 14 + 72 * out3(z), 13 * (1 - z) + 2, 1.5 * (1 - z), t, SAP, FL, 5)
        L.add(heat(np.exp(-((L.X / (20 + 40 * op)) ** 2 + ((L.Y + 42) / (44 + 30 * op)) ** 2)) * (.55 * pulse + 1.2 * math.exp(-((t - .64) / .10) ** 2)), SAP))
        for A, fan, back in ((B, LEAVES_BACK, True), (L, LEAVES_FRONT, False)):
            for i, (a, k) in enumerate(fan):
                side = 1 if a > -math.pi / 2 + .01 else -1 if a < -math.pi / 2 - .01 else 0
                off = a + math.pi / 2
                # shut: all stand up and lean in; open: they fall outwards and hang
                a0 = -math.pi / 2 + off * .72
                bend0 = -off * 1.55
                a1 = -math.pi / 2 + off * (1.25 if back else 1.42) + .02 * math.sin(t * 9 + i)
                bend1 = off * (.55 + .8 * wilt) + side * .5 * wilt
                an, be = a0 + (a1 - a0) * op, bend0 + (bend1 - bend0) * op
                ln = (108 if back else 90) * k * up * (1 - .18 * op) * (1 + .03 * math.sin(t * 22) * pulse)
                bx = off * (8 + 9 * op)
                frond(A, (bx, (-5 if back else 3)), an, ln, (17.5 if back else 16) * (.55 + .45 * up) * (1 + .12 * op), be, LEAVES[2 if (i + back) % 2 else 1] * (1 - .35 * wilt), back, 1.0, t,
                      (.25 + .9 * pulse + 1.0 * math.exp(-((t - .62) / .10) ** 2)) * (1 - wilt), gone, 3 + i + 5 * back)
        if 0 < t < .35:
            T.puffs(L, [(d * 24, -4, 9 + 14 * up, .55 * (1 - up), 2 + d, d) for d in (-1, 0, 1)], hexc('8a7a58') * .6)
        lv.draw(L, t, 0, -34, .15, SAP)
        sparks(L, sp.at(t, 0, -40), SAP, 1.7)
        yield B, L


# ------------------------------------------------------------------ Bark Guard
def heartwood(L, x, y, r, turn, t, alpha=1.0, gone=0.0, light=.5, crack=0.0, seed=3):
    """a slice of an old tree: rings, rays, a rim of bark, resin alight in the clefts. turn = how much of its face shows"""
    sl = window(L, (x - r * 1.2, y - r * 1.2), (x + r * 1.2, y + r * 1.2))
    if sl is None or alpha <= .02:
        return
    X, Y = (L.X[sl] - x) / max(turn, .1), L.Y[sl] - y
    th = np.arctan2(Y, X) / TAU
    wob = 1 + .04 * (sample('cloud', th * 1.0 + .5, np.float32(.31), seed) - .5) * 2
    rho = np.hypot(X, Y) / (r * wob)
    rr = rho + .035 * (sample('cloud', X / 90, Y / 90, seed + 1) - .5)
    gr = sample('fine', np.full_like(rr, .3), rr * .55, seed + 2) * .7 + .3 * sample('fine', th * 3, rr * 1.2, 5)
    late = np.clip(np.sin(rr * 74) * .5 + .5, 0, 1) ** 3
    A = np.clip((1.0 - rho) * r * L.k * .8 + .5, 0, 1) * alpha
    if gone > 0:
        A = A * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, seed))
    rim = sstep(.86, .90, rho)
    f = sample('ridge', th * 6, rho * .6, seed)
    face = HEART * (.62 + .55 * gr - .34 * late)[..., None] * (1.10 - .45 * rho ** 2)[..., None]
    lit = np.clip(.80 - .35 * X / r - .50 * Y / r, .25, 1.4)
    edge = BARK * (.35 + 1.0 * f)[..., None] * 1.25
    moss = MOSS * (.5 + .9 * gr)[..., None]
    m = sstep(.55, .8, sample('cloud', th * 2, np.float32(.7), 9) - .35 * Y / r) * rim
    c = (face * (1 - rim)[..., None] + (edge * (1 - m)[..., None] + moss * m[..., None]) * rim[..., None]) * lit[..., None]
    c = c * (1 - .55 * np.exp(-((rho - .87) / .025) ** 2))[..., None]
    cover(L, sl, A, c.astype(np.float32))
    # checks: clefts that run from the heart outwards, with resin in them
    e = np.zeros_like(rho)
    rg = random.Random(seed)
    for i in range(5):
        a0, ln = i / 5 + rg.uniform(-.07, .07), rg.uniform(.34, .80) + .3 * crack
        dth = np.mod(th - a0 - .02 * np.sin(rho * 9 + i) + .5, 1) - .5
        w = (.85 + 3.0 * crack) * np.clip(1 - rho / ln, 0, 1) ** .6 + 1e-3
        e = np.maximum(e, np.exp(-(dth * TAU * rho * r / w) ** 2) * (rho < ln))
    e = np.maximum(e, np.exp(-(rho * r / 4.0) ** 2) * .9)
    ringl = np.exp(-((np.mod(rr * 5 - t * .8, 1) - .5) / .09) ** 2) * late * (rho < .86)
    L.light[sl] += heat((e * .95 + ringl * .85 + .07 * (rho < .86)) * light * A, GUM)


GOLDEN = (hexc('f2b62e') * .95, hexc('d98a1c') * .9, hexc('c9a52c') * .8, hexc('7f8f26') * .75)
# the wreath: branches that rise on both sides behind him and bow to each other over his head
WREATH = []
for _s in (-1, 1):
    for _j, (_x, _y, _out, _top, _in, _w) in enumerate(((104, 0, 150, -118, 96, 7.5), (90, -14, 150, -164, 74, 9), (72, -26, 134, -206, 46, 10), (50, -36, 112, -232, 16, 9), (86, -8, 124, -140, 60, 6))):
        WREATH.append((curve([(_s * _x * .94, _y), (_s * (_x + 14) * .92, _y - 32), (_s * _out * .88, _y * .4 + _top * .49), (_s * (_out + _in) * .47, _top * .85), (_s * _in * .94, _top * .92)], 60), _w, _j + (5 if _s > 0 else 0), _s))


def branch(A, b, up, t, light, gone=0.0, sag=0.0, bare=0.0):
    pts, w, i, sd = b
    n = max(4, int(60 * clamp(up)))
    if up <= .06:
        return
    p = pts[:n].copy()
    k = np.linspace(0, 1, 60)[:n]
    p[:, 0] += sd * 26 * sag * k ** 1.5 + 1.2 * np.sin(t * 2.4 + i + k * 3) * k
    p[:, 1] += 40 * sag * k ** 1.6
    ww = w * (1 - .80 * k) * np.clip((k[-1] - k) * 14 + .12, 0, 1) ** .7
    tw = w * .42 * np.sin(k * 26 + i * 2)                                     # a thinner shoot winds round it
    q = p + np.stack([tw, np.zeros(n)], 1)
    S.bark(A, p, ww, BARK, seed=30 + i, foot=pts[0][1], reach=90, under=AMBER * (.4 + .9 * light), stops=GUM, sap=1.1 * light, run=t / 1.6, moss=MOSS, knots=.20, rough=1.1, twist=7, gone=gone, kcol=(1.65, 1.5, 1.2), amb=(.38, .42, .40))
    S.bark(A, q, ww * .40 + .3, BARK * .8, seed=60 + i, foot=0, gone=gone, kcol=(1.5, 1.4, 1.1), amb=(.34, .38, .36))
    rg = random.Random(70 + i)
    for j in range(15):                                                      # oak leaves, golden, on the outer side and at the tip
        u = .22 + .78 * j / 14
        m = int(u * 59)
        if m >= n - 1 or gone > .1 + .5 * rg.random():
            continue
        g = clamp((up - u) * 7)
        d = math.atan2(p[min(m + 1, n - 1), 1] - p[m, 1], p[min(m + 1, n - 1), 0] - p[m, 0])
        for sg in (-1, 1):
            an = d + sg * (.75 + .3 * rg.random())
            ln = (13 + 6 * rg.random()) * g * (1 - bare)
            T.leaf(A, p[m, 0] + math.cos(an) * ln * .55, p[m, 1] + math.sin(an) * ln * .55, ln, an, .75 + .25 * math.sin(t * 2 + j), GOLDEN[rg.randrange(4)] * (1.05 if sg < 0 else .80), 1.0, .16 * light, GUM)


def hedge(L, up, t, light, gone=0.0):
    """roots plaited knee-high in front of him"""
    a = np.linspace(math.radians(172), math.radians(34), 90)
    n = max(4, int(90 * clamp(up)))
    for j in range(3):
        ph = np.linspace(0, 1, 90) * TAU * 3.2 + j * TAU / 3
        p = np.stack([100 * np.cos(a), 3 + 38 * np.sin(a) - 11 - 10 * np.sin(ph)], 1)[:n]
        k = np.linspace(0, 1, n)
        dep = np.cos(ph)[:n]
        S.bark(L, p, 6.6 * np.sin(math.pi * np.clip(k * .96 + .02, 0, 1)) ** .4 * (.86 + .14 * dep), BARK * (.80 + .1 * j), seed=80 + j, foot=44, reach=40, under=AMBER * (.4 + .8 * light), stops=GUM, sap=.9 * light, run=t / 1.6 + j * .3, moss=MOSS, knots=.2, gone=gone,
               kcol=(1.65, 1.5, 1.2), amb=(.38, .42, .40))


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
            S.bark(A, np.array([(x - math.cos(d) * ln, y - math.sin(d) * ln * .7), (x, y - 1.5), (x + math.cos(d) * ln, y + math.sin(d) * ln * .7)]), [w * .5, w, w * .4], BARK * 1.1, seed=sd, alpha=clamp(z * 8) * clamp((1 - z) * 6))
        yield B, L


def guard(mode):
    def fn(ts, px=1.5):
        r = random.Random(5)
        mo = [(r.uniform(-110, 110), r.uniform(-20, 34), r.random(), r.uniform(60, 130), r.uniform(.6, 1.6)) for _ in range(30)]
        db = Debris(34, 6, (60, 260), (2, 6), spread=110, grav=360)
        lv = T.Leaves(34, 6, (60, 220), (5, 9), (.5, .9), a=(-math.pi, 0), spread=(90, 20), born=(0, .15), grav=120, cols=LEAVES)
        for t in ts:
            B, L = HB(370, 320, 185, 262, px), HB(370, 320, 185, 262, px)
            ph = t / 1.6
            on, off = mode == 'on', mode == 'off'
            fade = smooth(prog(t, .25, .75)) if off else 0.0
            light = (.55 + .20 * math.cos(ph * TAU)) if mode == 'hold' else (.75 + 1.1 * math.exp(-((t - .28) / .12) ** 2)) if on else (.75 + 1.4 * math.exp(-t * 7)) * (1 - fade)
            rho = np.hypot(B.X, B.Y / FL)
            B.add(heat((np.exp(-(rho / 112) ** 2) * .22 + np.exp(-((rho - 104) / 4) ** 2) * .30) * light * (1 - fade), GUM))
            for b in WREATH:
                branch(B, b, out3(clamp((t - .012 * (b[2] % 5)) / .30)) if on else 1.0, ph * TAU / 2.4, light, fade, fade, 0)
            hedge(L, out3(clamp((t - .06) / .26)) if on else 1.0, ph * 1.6, light, fade)
            su = out3(clamp((t - .16) / .18)) if on else 1.0
            if su > .05:
                bob = 1.5 * math.sin(ph * TAU) if mode == 'hold' else 0
                heartwood(L, SX + 26 * (1 - su) + 14 * fade, SY + bob + 30 * fade ** 2, SR * (.6 + .4 * su) * (1 + .10 * math.exp(-((t - .32) / .06) ** 2) * on), .80, ph, su, fade, light * 1.15, fade)
            if on:
                z = clamp((t - .22) / .35)
                if z > 0:
                    shock(B, 0, 4, 60 + 80 * out3(z), 18 * (1 - z) + 3, 1.6 * (1 - z), t, GUM, FL, 5)
                    flare(L, SX, SY, 110, 1.4 * (1 - z) ** 2, GUM, (0, math.pi / 2))
                T.puffs(L, [(x, 26, 14 + 10 * clamp(t / .4), .5 * (1 - clamp(t / .5)), j, j) for j, x in enumerate((-90, -50, -8, 34, 80))], hexc('8a7a58') * .6)
            if off:
                rays(L, SX, SY, 90, 1.0 * math.exp(-t * 7), t, GUM, 4)
                kit.rocks(L, db.at(t, 0, -40, 22, (.45, .75)), (.5, .46, .40), HONEY, (0, -30, 30), albedo=(.22, .14, .08))
                lv.draw(L, t, 0, -60, .1, GUM)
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
    'elder-treant-guard': job(guard('hold'), 1.6, 12),
    'elder-treant-guard-off': job(guard('off'), .8, 20),
}
