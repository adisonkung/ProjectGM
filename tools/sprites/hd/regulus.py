"""Regulus, emperor of the treasury (weekly boss). The seals he burns into the marble, his crown of fire and what flies out of his gates.

The seal of a sentence is a ring of swords cut into the floor, every point toward the condemned: molten metal runs into them one after
the other while he speaks, so the last sword counts the last moment. Gold for the one he names (Royal Lance), ruby for everybody
(Treasury Rain). What happens when the weapons land is in regulushit.py. His scene paints these strips on its own canvases
(regulus-scene.ts), the pictures of gates, weapons and throne stay. What is solid here is modelled in b_regalia.py and b_vault.py and laid
between the light with blend.lay().
"""
import math
import random

import cv2
import numpy as np

import blend
import kit
import titan as T
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, rays, sample, smooth, sparks, sstep

FL = .37                                                                      # how flat a circle lies on the marble
NIGHT = hexc('14060a') * .35
GOLD = ((0, (0, 0, 0)), (.18, hexc('5a1e02') * .8), (.45, hexc('d06a08') * 1.2), (.85, hexc('ffb636') * 1.8), (1.6, hexc('ffe49a') * 3.0), (3, hexc('fff7dc') * 7))
RUBY = ((0, (0, 0, 0)), (.18, hexc('4c0212') * .9), (.45, hexc('c00c2c') * 1.25), (.85, hexc('ff2f48') * 1.7), (1.6, hexc('ff9a6a') * 2.8), (3, hexc('fff0d8') * 7))
FIRE = ((0, (0, 0, 0)), (.16, hexc('48020c') * .9), (.42, hexc('c4121c') * 1.25), (.80, hexc('ff5a20') * 1.7), (1.4, hexc('ffb648') * 2.6), (2.8, hexc('fff2cc') * 6.5))


class HD(kit.HD):
    burn = (.12, .09, .03)


# ------------------------------------------------------------------ measures the models in b_regalia.py and b_vault.py share
SEAL = dict(verdict=dict(n=12, r=88, h=74), doom=dict(n=8, r=62, h=60))
SEAL_POSES = [(i + .5) / 30 for i in range(30)]
BASE_R, BASE_T, BASEBOX = 78, 2.4, (210, 120, 105, 74)
AUR_R, AURBOX = 104, (400, 400, 200, 200)
TILE = 160                                                                    # two cells of the lane
HALF = 37                                                                     # half as high as the lane
LANEBOX = (TILE + 60, 2 * HALF + 40, 30, HALF + 20)


def sealbox(kind):
    r, h = SEAL[kind]['r'], SEAL[kind]['h']
    return 2.5 * r, 1.0 * r + 1.5 * h, 1.25 * r, .5 * r + 1.45 * h


def night(low, high, cool=(1, 1, 1), warm=(1, 1, 1), cap=0.0):
    """grades a render for his dark hall: the shadows and the marble sink and turn blue, what shines stays; cap holds the brightest glints down"""
    def f(im):
        v = im[..., :3].max(-1, keepdims=True)
        k = sstep(.10, .85, v)
        im = im.copy()
        im[..., :3] *= (low * np.array(cool, np.float32) * (1 - k) + high * np.array(warm, np.float32) * k) / (1 + cap * v)
        return im
    return f


blend.TONE.update({**dict.fromkeys(('regulus-verdict', 'regulus-doom'), night(.42, .92, (1, 1, 1), (1, .90, .74))), 'regulus-base': night(.40, .74, (1, 1, 1), (1, .88, .72)), 'regulus-lane': night(.30, .62, (.95, .92, 1.15), (1, .80, .56), .80), 'regulus-aureole': night(.52, .86, (1, .92, .84), (1, .84, .58), .30),
                   **{f'regulus-breach-{k}': night(.36, 1.0, (.86, .92, 1.45)) for k in ('lance', 'doom', 'cut', 'stake')}, 'regulus-rubble': night(.45, .9, (.9, .95, 1.4))})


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


def sentence(ts, px, kind, stops):
    """origin = the ground under the one he means; ts 0..1 = how far the cast has come"""
    n, r, h = (SEAL[kind][k] for k in 'nrh')
    M = seal(n)
    rnd = random.Random(n)
    mote = [(rnd.uniform(0, TAU), rnd.random(), rnd.uniform(.7, 1.05), rnd.uniform(.5, 1.0), rnd.uniform(.5, 1.6)) for _ in range(46)]
    for p in ts:
        B, L = (HD(*sealbox(kind), px) for _ in range(2))
        t = p * 2.4
        come = smooth(clamp(p / .10))
        last = .62 * sstep(.86, 1.0, p)
        rho, th = np.hypot(B.X, B.Y / FL) / r, np.mod(np.arctan2(B.Y / FL, B.X) + math.pi / 2, TAU) / TAU
        ring, body, _ = (floor(B, m, r) for m in M)
        B.cover(np.exp(-(np.maximum(rho - .96, 0) / .13) ** 2) * .62 * come, NIGHT)   # it lies heavy on the marble
        curtain(B, r * .97, h * (.45 + .55 * p + .5 * last), come * (.26 + .50 * p + .8 * last), t, stops, False, 3)
        blend.lay(B, f'regulus-{kind}', p, sstep(0, .035, p), 1.0)
        run = sstep(0, .04, clamp(p / .16) * 1.06 - th)                       # light runs round the rim first
        done = (p - .12) / .76 * n
        u = np.clip(done - np.mod(np.round(th * n), n), 0, 1)                 # and stands for a moment where a sword wakes
        fresh = np.exp(-np.maximum(done - np.mod(np.round(th * n), n) - .5, 0) * 1.6) * (u > 0)
        glow = cv2.GaussianBlur((ring * run).astype(np.float32), (0, 0), 3.0 * B.k)
        B.add(heat(glow * (.22 + .22 * p + 1.0 * last) + 1.4 * glow * np.exp(-((th - clamp(p / .16) * 1.02) / .05) ** 2) * (p < .17), stops))
        pool = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 5.0 * B.k)
        B.add(heat(pool * (.55 * fresh * u + .12 * u + .32 * last), stops))
        B.add(heat(np.exp(-(rho / .24) ** 2) * (.05 + .30 * p ** 2 + .5 * last), stops))
        blend.lay(L, f'regulus-{kind}', 10 + p, sstep(.05, .10, p), 1.0)
        curtain(L, r * .97, h * (.30 + .45 * p + .4 * last), come * (.10 + .24 * p + .5 * last), t, stops, True, 5)
        for a, b, rr, s, w in mote:                                           # sparks rise out of it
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
        L = HD(*BASEBOX, px)
        ph = t / T0
        r = BASE_R
        rho = np.hypot(L.X, L.Y / FL) / r
        n = sample('cloud', L.X / 160 + ph, L.Y / 60, 3)
        L.cover(np.exp(-(np.maximum(rho - .95, 0) / .14) ** 2) * .60, NIGHT)
        curtain(L, r * .97, 26, .42, ph, stops, False, 4)
        blend.lay(L, 'regulus-base', t)
        ring = floor(L, M[0], r, TAU / 12 * ph)
        g = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 3.4 * L.k)
        L.add(heat(g * (.16 + .34 * n) * (.9 + .25 * math.sin(TAU * ph)), stops))
        L.add(heat(np.exp(-(rho / .40) ** 2) * (.36 + .08 * math.sin(TAU * ph)), stops))
        curtain(L, r * .58, 34, .55, ph, stops, False, 2)
        yield L


def aureole(ts, px):
    """the mane of gilded locks behind his throne and behind the great gate: one picture, his scene turns it"""
    for t in ts:
        L = HD(*AURBOX, px)
        blend.lay(L, 'regulus-aureole', 0)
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
def runway(ts, px, T0):
    """origin = left end of the tile, middle of the lane: framed plates of marble with a golden sword in every cell, molten ruby between them.
    Repeats to the side and in time"""
    for t in ts:
        L, G, W = (HD(*LANEBOX, px) for _ in range(3))
        ph = t / T0
        blend.lay(L, 'regulus-lane', 0)
        blend.shine(G, 'regulus-lane', 1)
        blend.shine(W, 'regulus-lane', 2)
        melt, sw = np.clip(G.light.max(-1) / .6, 0, 1), np.clip(W.light.max(-1) * 2.6, 0, 1.4)
        L.cover(melt * .85, NIGHT + hexc('30040c') * .5)
        x = L.X / TILE
        a = sample('cloud', x + ph, L.Y / 170 + .1, 6)
        b = sample('ridge', x * 2 + ph, L.Y / 120 + .2 * a, 7)
        wave = np.exp(-(((x * 2 + ph * 2) % 1 - .5) / .26) ** 2)               # light runs along the row, sword after sword
        L.add(heat(melt * (.12 + .30 * a + 1.15 * b ** 2), RUBY))
        L.add(heat(cv2.GaussianBlur(melt.astype(np.float32), (0, 0), 5 * L.k) * (.16 + .34 * a), RUBY))
        L.add(heat(sw * (.07 + .66 * wave), GOLD))
        L.add(heat(cv2.GaussianBlur(sw.astype(np.float32), (0, 0), 4 * L.k) * .40 * wave, GOLD))
        v = np.abs(L.Y) / HALF
        L.add(heat(np.where(v > 1, np.exp(-(v - 1) * HALF / 4), 0) * (.16 + .4 * b), RUBY))
        yield L


JOBS = {
    'regulus-verdict': T.job(lambda ts, px: sentence(ts, px, 'verdict', GOLD), 1.0, 30),
    'regulus-doom': T.job(lambda ts, px: sentence(ts, px, 'doom', RUBY), 1.0, 30),
    'regulus-base-ruby': T.job(lambda ts, px: base(ts, px, RUBY, 2.4), 2.4, 12, split=False),
    'regulus-base-gold': T.job(lambda ts, px: base(ts, px, GOLD, 2.4), 2.4, 12, split=False),
    'regulus-corona': T.job(lambda ts, px: corona(ts, px, 1.6), 1.6, 15, split=False),
    'regulus-aureole': T.job(aureole, .1, 10, split=False),
    'regulus-muzzle': T.job(muzzle, .42, 30, split=False),
    'regulus-trail-gold': T.job(lambda ts, px: trail(ts, px, GOLD, .5), .5, 20, split=False),
    'regulus-trail-ruby': T.job(lambda ts, px: trail(ts, px, FIRE, .5), .5, 20, split=False),
    'regulus-runway': T.job(lambda ts, px: runway(ts, px, 1.2), 1.2, 15, split=False, tile=TILE),
}
