"""Regulus, emperor of the treasury (weekly boss). The seals he burns into the marble, his crown of fire and what flies out of his gates.

The seal of a sentence is a ring of swords cut into the floor, every point toward the condemned: molten metal runs into them one after
the other while he speaks, so the last sword counts the last moment. Gold for the one he names (Royal Lance), ruby for everybody
(Treasury Rain). What happens when the weapons land is in regulushit.py. His scene paints these strips on its own canvases
(regulus-scene.ts), the pictures of gates, weapons and throne stay.
"""
import math
import random

import cv2
import numpy as np

import kit
import titan as T
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

FL = .37                                                                      # how flat a circle lies on the marble
NIGHT = hexc('14060a') * .35
GOLD = ((0, (0, 0, 0)), (.18, hexc('5a1e02') * .8), (.45, hexc('d06a08') * 1.2), (.85, hexc('ffb636') * 1.8), (1.6, hexc('ffe49a') * 3.0), (3, hexc('fff7dc') * 7))
RUBY = ((0, (0, 0, 0)), (.18, hexc('4c0212') * .9), (.45, hexc('c00c2c') * 1.25), (.85, hexc('ff2f48') * 1.7), (1.6, hexc('ff9a6a') * 2.8), (3, hexc('fff0d8') * 7))
FIRE = ((0, (0, 0, 0)), (.16, hexc('48020c') * .9), (.42, hexc('c4121c') * 1.25), (.80, hexc('ff5a20') * 1.7), (1.4, hexc('ffb648') * 2.6), (2.8, hexc('fff2cc') * 6.5))


class HD(kit.HD):
    burn = (.12, .09, .03)


# ------------------------------------------------------------------ the seal, cut once
N = 1500
U = 660                                                                       # sprite px of the outer ring


def _pt(r, a):
    return N / 2 + U * r * math.cos(a), N / 2 + U * r * math.sin(a)


def _line(m, pts, w, v=255):
    cv2.polylines(m, [np.round(np.asarray(pts) * 16).astype(np.int32)], False, v, max(1, int(w * U)), cv2.LINE_AA, 4)


def _ring(m, r, w):
    cv2.circle(m, (N // 2, N // 2), int(U * r), 255, max(1, int(w * U)), cv2.LINE_AA)


def _seal(n, swords=True):
    """(rings and letters, the swords filled, the edges of the swords): masks 0..1"""
    r = random.Random(7 + n)
    ring, body, edge = (np.zeros((N, N), np.uint8) for _ in range(3))
    for rr, w in ((1.0, .030), (.945, .012), (.790, .012), (.755, .022)):
        _ring(ring, rr, w)
    k = 40
    for i in range(k):                                                        # letters nobody reads any more
        a = TAU * (i + .5) / k
        node = lambda x, y: _pt(.812 + .115 * y, a + (x - .5) * TAU / k * .62)
        for _ in range(r.choice((2, 3, 3))):
            x, y = r.choice((0, .5, 1)), r.choice((0, .5, 1))
            q = r.choice(((x, 1 - y), (1 - x, y), (1 - x, 1 - y)))
            if q != (x, y):
                _line(ring, [node(x, y), node(*q)], .013)
    for i in range(n):                                                        # thorns outside
        a = TAU * (i + .5) / n
        cv2.fillPoly(ring, [np.round(np.array([_pt(1.0, a - .07), _pt(1.13, a), _pt(1.0, a + .07)]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    if swords:
        for i in range(n):
            a = TAU * i / n
            c, s = math.cos(a), math.sin(a)
            P = lambda u, v: (N / 2 + U * (u * c - v * s), N / 2 + U * (u * s + v * c))
            w = .036 if n > 9 else .046
            blade = [P(.16, 0), P(.27, w), P(.56, w), P(.56, .105), P(.60, .115), P(.61, w * .55), P(.70, w * .55), P(.735, 0),
                     P(.70, -w * .55), P(.61, -w * .55), P(.60, -.115), P(.56, -.105), P(.56, -w), P(.27, -w)]
            q = np.round(np.asarray(blade) * 16).astype(np.int32)
            cv2.fillPoly(body, [q], 255, cv2.LINE_AA, 4)
            cv2.polylines(edge, [q], True, 255, int(.014 * U), cv2.LINE_AA, 4)
            _line(edge, [P(.24, 0), P(.54, 0)], .008)
        for i in range(n):
            a = TAU * (i + .5) / n
            _line(ring, [_pt(.40, a), _pt(.73, a)], .008)
            _line(ring, [_pt(.40, a), _pt(.40, a + .001)], .035)
    _ring(ring, .12, .020)
    return tuple(cv2.GaussianBlur(m, (0, 0), 1.6).astype(np.float32) / 255 for m in (ring, body, edge))


_S = {}


def seal(n, swords=True):
    if (n, swords) not in _S:
        _S[n, swords] = _seal(n, swords)
    return _S[n, swords]


def floor(L, m, r, turn=0.0):
    """a flat drawing laid on the marble: r = atlas px of its outer ring"""
    x, y = L.X / r, L.Y / (r * FL)
    c, s = math.cos(turn), math.sin(turn)
    k = U / r / L.k
    q = m if k < 1.4 else cv2.GaussianBlur(m, (0, 0), k * .34)                 # finer than a pixel: smear it before sampling
    return cv2.remap(q, ((x * c + y * s) * U + N / 2).astype(np.float32), ((-x * s + y * c) * U + N / 2).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def curtain(L, r, h, e, t, stops, near, seed=1):
    """light standing on the ring like the wall of a glass: its near or its far half"""
    q = 1 - (L.X / r) ** 2
    y0 = np.sqrt(np.maximum(q, 0)) * r * FL * (1 if near else -1)
    up = y0 - L.Y
    th = np.arcsin(np.clip(L.X / r, -1, 1)) / math.pi
    n = sample('ridge', th * 1.0 + (0 if near else .4), up / 420 + t * .55, seed)
    f = sample('fine', th * 2.0 + .3, up / 700 + t * .30, seed + 2)
    H = h * (.35 + 1.1 * f)
    i = np.where(up > 0, np.clip(1 - up / H, 0, 1) ** 1.5, np.exp(np.minimum(up, 0) / 1.2)) * (q > 0) * (.16 + 1.5 * n ** 1.7)
    L.add(heat(i * e * sstep(0, .08, q), stops))


def sentence(ts, px, n, r, stops, h):
    """origin = the ground under the one he means; ts 0..1 = how far the cast has come"""
    M = seal(n)
    rnd = random.Random(n)
    mote = [(rnd.uniform(0, TAU), rnd.random(), rnd.uniform(.7, 1.05), rnd.uniform(.5, 1.0), rnd.uniform(.5, 1.6)) for _ in range(46)]
    for p in ts:
        B, L = (HD(2.5 * r, 1.0 * r + 1.5 * h, 1.25 * r, .5 * r + 1.45 * h, px) for _ in range(2))
        t = p * 2.4
        come = smooth(clamp(p / .10))
        last = .62 * sstep(.86, 1.0, p)
        rho, th = np.hypot(B.X, B.Y / FL) / r, np.mod(np.arctan2(B.Y / FL, B.X) + math.pi / 2, TAU) / TAU
        ring, body, edge = (floor(B, m, r) for m in M)
        # the marble darkens, the grooves are cut
        B.cover(sstep(1.16, .72, rho) * .66 * come, NIGHT)
        B.cover(np.maximum(ring, edge) * .8 * come, NIGHT * .4)
        flow = .55 + .9 * sample('cloud', B.X / 150 + t * .10, B.Y / 60, 4)
        run = sstep(0, .04, clamp(p / .16) * 1.06 - th)                       # the ring closes first
        done = (p - .12) / .76 * n                                            # swords filled so far
        idx = np.mod(np.round(th * n - n / 4 + n / 4), n)
        u = np.clip(done - idx, 0, 1)                                         # each from the pommel to its point
        fill = sstep(-.06, .04, rho - (.78 - .66 * u)) * (u > 0)
        hot = np.exp(-((rho - (.78 - .66 * u)) / .07) ** 2) * (u > 0) * (u < 1)
        fresh = np.exp(-np.maximum(done - idx - 1, 0) * 1.3) * (u >= 1)
        B.add(heat((ring * (.62 + .35 * p + 1.3 * last) * run + edge * .30 * come) * flow * 1.25, stops))
        B.add(heat(body * (fill * (.50 + .55 * fresh + 1.5 * last) + 2.2 * hot) * flow * 1.15 + edge * fill * (.8 + 1.4 * last), stops))
        glow = cv2.GaussianBlur((ring * run * .5 + body * fill).astype(np.float32), (0, 0), 4.0 * B.k)
        B.add(heat(glow * (.55 + .5 * p + .9 * last), stops))
        B.add(heat(np.exp(-(rho / .26) ** 2) * (.10 + .55 * p ** 2 + 1.3 * last), stops))
        e = come * (.30 + .55 * p + .9 * last)
        curtain(B, r * .99, h * (.45 + .55 * p + .5 * last), e * .9, t, stops, False, 3)
        curtain(L, r * .99, h * (.30 + .45 * p + .4 * last), e * .55, t, stops, True, 5)
        for a, b, rr, s, w in mote:                                           # sparks rise out of the grooves
            q = (b + t * s * .55) % 1
            X, Y = math.cos(a) * r * rr, math.sin(a) * r * rr * FL
            y = Y - (12 + h * .95 * s) * q
            C = L if Y > 0 else B
            sl = window(C, X, y, 9)
            if sl is not None:
                d2 = (C.X[sl] - X) ** 2 + ((C.Y[sl] - y) / 1.9) ** 2
                C.light[sl] += heat((np.exp(-d2 / (w * .8) ** 2) * 1.7 + np.exp(-d2 / (w * 3) ** 2) * .12) * math.sin(math.pi * q) ** .7 * come * (.45 + .7 * p), stops)
        yield B, L


def window(L, x, y, r):
    x0, y0 = np.maximum(0, np.floor(L.to((x - r, y - r)))).astype(int)
    x1, y1 = np.minimum((L.W, L.H), np.ceil(L.to((x + r, y + r)))).astype(int)
    return None if x1 <= x0 or y1 <= y0 else np.s_[y0:y1, x0:x1]


# ------------------------------------------------------------------ under his two stones
def base(ts, px, stops, T0):
    """the ring a stone of the pact stands in: turns slowly, a loop"""
    M = seal(12, False)
    for t in ts:
        L = HD(210, 120, 105, 74, px)
        ph = t / T0
        r = 78
        rho = np.hypot(L.X, L.Y / FL) / r
        ring = floor(L, M[0], r, TAU / 12 * ph)                               # letters may differ at the seam: too small to tell
        inner = floor(L, M[0], r * .62, -TAU / 12 * ph)
        n = sample('cloud', L.X / 160 + ph, L.Y / 60, 3)
        L.cover(sstep(1.16, .6, rho) * .62, NIGHT)
        L.add(heat((ring * .92 + inner * .62) * (.35 + 1.0 * n), stops))
        g = cv2.GaussianBlur((ring + inner).astype(np.float32), (0, 0), 3.2 * L.k)
        L.add(heat(g * .62 * (.8 + .25 * math.sin(TAU * ph)), stops))
        L.add(heat(np.exp(-(rho / .42) ** 2) * (.30 + .08 * math.sin(TAU * ph)), stops))
        curtain(L, r * .60, 34, .55, ph, stops, False, 2)
        yield L


# ------------------------------------------------------------------ crown of fire
def licks(L, items, t, stops, root=1.0, gain=1.0, dark=None, frame=1.0):
    """tongues of fire, each a tapering lock of filaments with fraying ends: [(points, widths, seed 0..1, tear 0..1, heat)]. t in loops"""
    body, lit = np.zeros((L.H, L.W), np.float32), np.zeros((L.H, L.W), np.float32)
    for pts, ww, p, tear, hot in items:
        w = float(np.max(ww))
        ln = float(np.hypot(*np.diff(pts, axis=0).T).sum())
        if w < .4 or ln < 3 or hot <= .02:
            continue
        ok, u, d = L.path(pts, w + 3)
        wd = np.interp(u, np.linspace(0, 1, len(pts)), ww).astype(np.float32) + 1e-3
        v = d / wd
        fil = sample('ridge', u * ln / 210 - t + p, v * .22 + p * 3, 5 + int(p * 97) % 3)
        soft = sample('cloud', u * ln / 260 - t + p, v * .20 + p * 5, 8)
        m = np.clip(1.15 - np.abs(v), 0, 1) ** .55 * ok * (np.abs(v) < 1.15) * root
        cut = .62 * u - .03 + 1.1 * tear
        m = m * sstep(cut - .13, cut + .13, soft * .75 + fil * .35)            # the ends fray
        e = m * ((.22 + 1.30 * fil ** 1.4 + .35 * soft) * (1.30 - .85 * u) + np.exp(-((v - .72) / .16) ** 2) * (1 - u) ** .7 * .45) * hot
        body, lit = np.maximum(body, m * min(1, hot)), np.maximum(lit, e)
    L.cover(body * .80, NIGHT if dark is None else dark)
    L.add(heat(lit * gain, stops))


LOCKS = None


def _locks():
    """the mane, lock by lock: [(angle, length, width, bend, wave, phase, layer)], the long ones first"""
    r = random.Random(12)
    out = []
    for layer, (n, ln, w) in enumerate(((17, (92, 128), (15, 21)), (23, (60, 92), (11, 16)), (31, (30, 56), (7, 11)))):
        for i in range(n):
            a = TAU * (i + r.uniform(-.32, .32)) / n
            out.append((a, r.uniform(*ln), r.uniform(*w), r.uniform(.45, .95), r.uniform(5, 11), r.random(), layer))
    return out


def corona(ts, px, T0):
    """a lion's mane of fire: locks that stand out from a circle, all combed over to one side, and wave. Behind the throne when he is awake,
    round the great gate when it opens. A loop"""
    global LOCKS
    R0 = 100
    LOCKS = LOCKS or _locks()
    r = random.Random(4)
    ember = [(r.uniform(0, TAU), r.random(), r.uniform(70, 120), r.uniform(.3, 1.0), r.uniform(.6, 1.7), r.choice((1, 1, 2))) for _ in range(90)]
    for t in ts:
        L = HD(480, 480, 240, 240, px)
        ph = t / T0
        rho = np.hypot(L.X, L.Y)
        L.add(heat(np.exp(-(np.abs(rho - R0) / 40) ** 1.5) * .24, FIRE))
        root = sstep(R0 - 16, R0 + 3, rho + 7 * (sample('cloud', np.arctan2(L.Y, L.X) / TAU * 5, .3 + ph, 2) - .5))
        for layer in range(3):
            items = []
            for a, ln, w, bend, wave, p, lay in LOCKS:
                if lay != layer:
                    continue
                ln = ln * (1 + .13 * math.sin(TAU * (ph + p)))
                k = np.linspace(0, 1, 26)
                ang = a + bend * k ** 1.5 * ln / 128 + wave / 100 * np.sin(TAU * (k * .9 - ph + p)) * k
                rr = R0 - 34 + (ln + 34) * k ** .92
                items.append((np.stack([np.cos(ang) * rr, np.sin(ang) * rr], 1), w * 1.15 * (1 - k) ** .70, p, 0, 1))
            licks(L, items, ph, FIRE, root, (.62, .82, 1.0)[layer], NIGHT if layer else hexc('2a0208') * .5)
        for a, b, far, w, s, turns in ember:
            q = (b + ph * turns) % 1
            aa, rr = a + .9 * q, R0 + 10 + far * q
            X, Y = math.cos(aa) * rr, math.sin(aa) * rr - 14 * q
            sl = window(L, X, Y, 7)
            if sl is not None:
                d2 = (L.X[sl] - X) ** 2 + (L.Y[sl] - Y) ** 2
                L.light[sl] += heat((np.exp(-d2 / w ** 2) * 2.0 + np.exp(-d2 / (w * 3.2) ** 2) * .14) * math.sin(math.pi * q) ** .7 * s * .7, FIRE)
        yield L


# ------------------------------------------------------------------ what leaves a gate
def muzzle(ts, px):
    """a weapon breaks out of its gate; origin = the middle of the gate"""
    sp = Spray(64, 3, (90, 420), (.14, .40), size=(.25, .8), born=(0, .05), grav=60, flat=.95)
    for t in ts:
        L = HD(230, 230, 115, 115, px)
        z = clamp(t / .42)
        hit = math.exp(-t / .07)
        rays(L, 0, 0, 100, 1.5 * hit, t * .8, GOLD, 5, inner=.10)
        rho = np.hypot(L.X, L.Y)
        r, w = 24 + 62 * out3(z), 15 * (1 - z) + 1.6
        n = sample('ridge', np.arctan2(L.Y, L.X) / TAU * 4, rho / 180 - t, 4)
        q = (r - rho) / w
        L.add(heat(np.where(q > 0, np.exp(-np.maximum(q, 0) * 1.7), np.exp(np.minimum(q, 0) * 10)) * (.3 + 1.6 * n ** 1.4) * 1.7 * (1 - z) ** 1.2, GOLD))
        flare(L, 0, 0, 105, 1.5 * hit, GOLD, (0, math.pi / 2))
        sparks(L, sp.at(t), GOLD, 1.8)
        yield L


def trail(ts, px, stops, T0):
    """fire streaming off a flying weapon: origin = its point, the tail runs to the left. Laid along the flight path in slices. A loop"""
    W, H, LN = 340, 96, 262
    for t in ts:
        L = HD(W, H, W - 46, H / 2, px)
        ph = t / T0
        u = -L.X / LN                                                         # 0 = point, 1 = the end of the tail
        uu = np.clip(u, 0, 1)
        v = L.Y / (H / 2)
        w = (.09 + .74 * uu ** .66) * (1.02 - uu) ** .30
        warp = sample('cloud', uu * 1.1 - ph, v * .30, 3) - .5
        vv = v + warp * .75 * uu
        f = sample('ridge', uu * 1.0 - ph, vv * .34, 5)
        f2 = sample('ridge', uu * 1.0 - ph, vv * .70 + .4, 9)
        soft = sample('cloud', uu * 1.0 - ph, vv * .35, 11)
        env = np.exp(-(vv / np.maximum(w, .02)) ** 2 * 1.5) * sstep(-.045, .02, u) * (1 - uu) ** .9
        body = sstep(.10, .55, env * (.55 + .9 * soft))
        core = np.exp(-(v / (.070 * (1 - .6 * uu) + .015)) ** 2) * np.clip(1 - np.maximum(u, 0) / .75, 0, 1) ** 1.2 * sstep(-.05, .02, u)
        L.cover(body * .55, NIGHT)
        L.add(heat(body * (.26 + 1.5 * f ** 1.4 + .8 * f2 ** 2) * (1.15 - .75 * uu) + core * 1.9, stops))
        L.add(heat(np.exp(-((L.X / 15) ** 2 + (L.Y / 10) ** 2)) * 1.9 + np.exp(-((L.X / 34) ** 2 + (L.Y / 22) ** 2)) * .30, stops))
        yield L


# ------------------------------------------------------------------ the lane he condemns
TILE = 160                                                                    # two cells
HALF = 37                                                                     # half as high as the lane


def _runway():
    """swords inlaid in the marble, one in every cell, their points the way the weapons will come"""
    k = 8
    w, h = TILE * k, 2 * HALF * k
    body, edge, rail = (np.zeros((h, 3 * w), np.uint8) for _ in range(3))
    for c in range(-1, 7):
        x0, y0 = c * 80 * k, h // 2
        P = lambda u, v: (x0 + u * k, y0 + v * k)
        q = np.round(np.array([P(5, 0), P(17, 4.4), P(52, 4.4), P(51, 11), P(55, 12.5), P(58, 2.4), P(70, 2.4), P(75, 0),
                               P(70, -2.4), P(58, -2.4), P(55, -12.5), P(51, -11), P(52, -4.4), P(17, -4.4)]) * 16).astype(np.int32)
        cv2.fillPoly(body, [q], 255, cv2.LINE_AA, 4)
        cv2.polylines(edge, [q], True, 255, int(1.5 * k), cv2.LINE_AA, 4)
        cv2.line(edge, tuple(int(v) for v in P(14, 0)), tuple(int(v) for v in P(50, 0)), 255, int(.9 * k), cv2.LINE_AA)
    for s in (-1, 1):
        for y, t in ((HALF - 2, 1.5), (HALF - 5, .7), (HALF - 13, .7)):
            cv2.line(rail, (0, int(h / 2 + s * y * k)), (3 * w, int(h / 2 + s * y * k)), 255, max(1, int(t * k)), cv2.LINE_AA)
        rnd = random.Random(5 if s > 0 else 9)                                # the letters of the sentence between two lines
        glyphs = [[(rnd.choice((0, .5, 1)), rnd.choice((0, .5, 1)), rnd.choice((0, .5, 1)), rnd.choice((0, .5, 1))) for _ in range(3)] for _ in range(TILE // 8)]
        for c in range(3):
            for i, g in enumerate(glyphs):
                X, Y = c * TILE + i * 8 + 1.6, s * (HALF - 9)
                for x1, y1, x2, y2 in g:
                    cv2.line(rail, tuple(int(q) for q in ((X + 4.6 * x1) * k, h / 2 + (Y + 5.2 * (y1 - .5)) * k)),
                             tuple(int(q) for q in ((X + 4.6 * x2) * k, h / 2 + (Y + 5.2 * (y2 - .5)) * k)), 210, int(.75 * k), cv2.LINE_AA)
    return k, [cv2.GaussianBlur(m, (0, 0), k * .35).astype(np.float32) / 255 for m in (body, edge, rail)]


def runway(ts, px, T0):
    """origin = left end of the tile, middle of the lane: molten ruby under a grille of gold. Repeats to the side and in time"""
    k, M = _runway()
    for t in ts:
        L = HD(TILE + 60, 2 * HALF + 40, 30, HALF + 20, px)
        ph = t / T0
        body, edge, rail = (cv2.remap(m, ((L.X + TILE) * k).astype(np.float32), ((L.Y + HALF) * k).astype(np.float32), cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_CONSTANT) for m in M)
        v = np.abs(L.Y) / HALF
        ins = sstep(1.0, .93, v)
        x = L.X / TILE
        a = sample('cloud', x + ph, L.Y / 170 + .1, 6)
        b = sample('ridge', x * 2 + ph, L.Y / 120 + .2 * a, 7)
        slabs = np.minimum(np.abs((x * 4) % 1 - .5) * 2, 1)                    # joints of the marble plates stay visible
        heatmap = (.05 + .34 * a * b + .62 * b ** 2.6) * (.45 + .75 * v ** 2)  # hottest along both borders, the middle keeps the stone
        wave = np.exp(-(((x * 2 + ph * 2) % 1 - .5) / .26) ** 2)               # light runs along the row, sword after sword
        L.cover(ins * .80, NIGHT + hexc('3a0614') * (.25 + .5 * a)[..., None])
        L.cover(ins * np.exp(-((1 - slabs) / .02) ** 2) * .6, NIGHT * .3)
        L.add(heat(ins * heatmap * (1 - body * .8), RUBY))
        worn = .45 + .85 * sample('fine', x * 2, L.Y / 200, 12)
        pool = cv2.GaussianBlur(body, (0, 0), 6 * L.k)
        L.add(heat(pool * (.16 + .55 * wave) * ins, RUBY))
        L.cover(np.maximum(cv2.GaussianBlur(edge, (0, 0), .7 * L.k) * 1.4, body * .5) * ins * .8, NIGHT * .3)
        L.add(heat(body * (.10 + 1.0 * wave) * worn + edge * (.30 + .75 * wave) * worn, GOLD))
        L.add(heat(rail * worn * (.42 + .35 * a), GOLD))
        L.add(heat(cv2.GaussianBlur(rail, (0, 0), 2.2 * L.k) * .55 * (.5 + a), RUBY))
        L.add(heat(np.where(v > 1, np.exp(-(v - 1) * HALF / 4), 0) * (.22 + .5 * b), RUBY))
        yield L


JOBS = {
    'regulus-verdict': T.job(lambda ts, px: sentence(ts, px, 12, 88, GOLD, 74), 1.0, 30),
    'regulus-doom': T.job(lambda ts, px: sentence(ts, px, 8, 62, RUBY, 60), 1.0, 30),
    'regulus-base-ruby': T.job(lambda ts, px: base(ts, px, RUBY, 2.4), 2.4, 12, split=False),
    'regulus-base-gold': T.job(lambda ts, px: base(ts, px, GOLD, 2.4), 2.4, 12, split=False),
    'regulus-corona': T.job(lambda ts, px: corona(ts, px, 1.6), 1.6, 15, split=False),
    'regulus-muzzle': T.job(muzzle, .42, 30, split=False),
    'regulus-trail-gold': T.job(lambda ts, px: trail(ts, px, GOLD, .5), .5, 20, split=False),
    'regulus-trail-ruby': T.job(lambda ts, px: trail(ts, px, FIRE, .5), .5, 20, split=False),
    'regulus-runway': T.job(lambda ts, px: runway(ts, px, 1.2), 1.2, 15, split=False, tile=TILE),
}
