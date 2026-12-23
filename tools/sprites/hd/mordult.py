"""Mordrienne Ultimate House of Ashes — she blows a little house out of ash over her wand and throws it down. Out of the ground comes the
same house as a black manor that never stops burning: the round window over its door is the serpent's eye (her S2), and the serpent itself
slides round the walls. When the time is over the house is ash again. (draft)"""
import math
import random

import numpy as np

import kit
from busts import bust, serpent
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import box, candle, drum, part, solids, wall

F = 1 / 30
FLAT = .34
R = 122                                                                       # the ground it stands on
BASE = -30                                                                   # its foot, behind whoever stands in the middle
LOOP = 2.7                                                                    # twice in what the opening leaves of six seconds
BOX = (330, 350, 165, 278)
INK, PIT, DEEP, EMER, VENOM, PALE = hexc('050807'), hexc('0a1a13'), hexc('0b5a38'), hexc('1fd47a'), hexc('a6ff6a'), hexc('f4ffe0')
HEX = [(0, DEEP * 0), (.12, DEEP * .7), (.4, EMER * .7), (.8, EMER * 1.3 + VENOM * .2), (1.4, EMER * 1.6 + VENOM * 1.6), (2.6, PALE * 5), (4, PALE * 9)]
ASH = (hexc('2c302e') * .9, hexc('6f7772') * .8)
STONE, SLATE, BONE = hexc('3f4a48') * .50, hexc('1b2526') * .62, hexc('59635e') * .62
SKIN = (hexc('04140d'), hexc('123f2b') * 1.1, VENOM * .8, hexc('c9c08a') * .9, hexc('3b0f2a'))
BODY = (hexc('020a07'), hexc('2f6a46') * .95, hexc('5a6a34') * .5, hexc('9a9a52') * .5)


class HD(kit.HD):
    burn = (.10, .13, .09)


def gable(x, y0, y1, w, h, roof, col=STONE):
    """a house with its narrow side to us: walls, and a steep roof"""
    a = w / 2
    out = wall([(x - a, 0), (x + a, 0), (x + a, h), (x, h + roof), (x - a, h)], y0, y1, col)
    for s in (-1, 1):
        q = [(x, y0 - 3, h + roof + 3), (x + s * (a + 5), y0 - 3, h - 5), (x + s * (a + 5), y1, h - 5), (x, y1, h + roof + 3)]
        out.append((q if s > 0 else q[::-1], SLATE, None))
    return out


def lancet(x, y, z, w, h, e, n=7):
    """a pointed window full of green fire"""
    a = w / 2
    p = [(x - a, y, z), (x + a, y, z), (x + a, y, z + h * .55)]
    p += [(x + a * math.cos(math.pi / 2 * i / n) ** .8, y, z + h * (.55 + .45 * math.sin(math.pi / 2 * i / n))) for i in range(1, n + 1)]
    p += [(x - a * math.cos(math.pi / 2 * i / n) ** .8, y, z + h * (.55 + .45 * math.sin(math.pi / 2 * i / n))) for i in range(n - 1, 0, -1)] + [(x - a, y, z + h * .55)]
    return [(p, INK, EMER * .9 * e + VENOM * .55 * e)]


def spire(x, y, r, h, roof, e, lean=0.0):
    out = drum(x, y, 0, h, r, r * .92, 8, STONE) + drum(x, y, h, h + 5, r * 1.22, r * 1.22, 8, BONE)
    top = (x + lean, y, h + 5 + roof)
    c = [(x + math.cos(TAU * (i + .5) / 8) * r * 1.16, y + math.sin(TAU * (i + .5) / 8) * r * 1.16, h + 5) for i in range(8)]
    out += [([c[i], c[(i + 1) % 8], top], SLATE, None) for i in range(8)]
    for z in (.30, .66):
        out += lancet(x, y - r * .93, h * z, r * .52, h * .20, e)
    return out


def house(e):
    """front to back in model space, foot at z = 0"""
    f = []
    f += gable(-62, 8, 40, 44, 44, 34) + gable(62, 8, 40, 44, 44, 34)
    f += spire(-92, 16, 13, 70, 48, e, -4) + spire(92, 16, 13, 62, 42, e, 5)
    f += spire(-40, 14, 15, 104, 66, e, 3) + spire(40, 14, 15, 116, 74, e, -3)
    f += gable(0, 0, 44, 66, 82, 62)
    f += spire(0, 40, 11, 150, 60, e)
    for s in (-1, 1):
        f += box(s * 35, -5, 0, 7, 12, 62, BONE, .7) + box(s * 14, -5, 0, 5, 9, 30, BONE, .8)
        f += lancet(s * 62, 7.4, 13, 10, 27, e)
        f += lancet(s * 23, -.6, 24, 7, 30, e)
    f += box(0, -10, 0, 30, 16, 4, BONE) + lancet(0, -.7, 3, 19, 34, e * .8)
    f.append(([(math.cos(TAU * i / 20) * 17, -.8, 78 + math.sin(TAU * i / 20) * 17) for i in range(20)], INK, None))
    return f


HOUSE = house(1.0)
LAMPS = [(0, -30, 78, EMER * 1.6, 46), (0, -40, 6, EMER * 1.3, 52), (-62, -26, 26, EMER * .9, 34), (62, -26, 26, EMER * .9, 34)]
TIPS = [(-92, 16, 123), (92, 16, 109), (-40, 14, 175), (40, 14, 195), (0, 40, 215), (0, -2, 147), (-62, 6, 80), (62, 6, 80)]
S2 = lambda x, y, z: (x, -(z * .94 + y * .34) + BASE)


def eye(L, x, y, r, t, e, op, look=0.0):
    """the round window: a slit pupil in a burning iris"""
    if op <= .02:
        return
    with part(L, [(x - r, y - r), (x + r, y + r)], 30) as q:
        X, Y = q.X - x, (q.Y - y) / 1.0
        rho, th = np.hypot(X, Y) / r, np.arctan2(Y, X) / TAU
        lid = np.clip((op * np.sqrt(np.clip(1 - (X / r) ** 2, 0, 1)) * r - np.abs(Y)) * q.k * .8 + .5, 0, 1) * (rho < 1)
        n = sample('ridge', th * 3, rho * .3, 5)
        pup = np.exp(-(np.abs(X - look * 4) / (r * .16 * np.sqrt(np.clip(1 - (Y / (r * .86)) ** 2, 1e-3, 1)))) ** 4) * (np.abs(Y) < r * .86)
        q.add(heat(lid * (1 - pup) * (.35 + 1.5 * n + .8 * np.exp(-((rho - .42) / .16) ** 2)) * e, HEX))
        q.cover(lid * pup, INK * .3)
        q.add(heat((np.exp(-((rho - 1.02) / .07) ** 2) * .9 + np.exp(-np.maximum(rho - 1, 0) / .5) * (rho > 1) * .24 * op) * e, HEX))
        for i in range(8):                                                    # the bars of the window
            a = TAU * i / 8
            q.cover(np.exp(-((-X * math.sin(a) + Y * math.cos(a)) / .9) ** 2) * (X * math.cos(a) + Y * math.sin(a) > r * .62) * (rho < 1.04), INK * .6)


def ring(u):
    """where the serpent slides: once round the house, u 0..1 -> (x, y on the board, depth: > 0 in front of the walls)"""
    a = TAU * np.asarray(u) + .5
    x = np.cos(a) * 128 + 5 * np.sin(3 * a)
    z = 72 - 46 * np.cos(a) - 17 * np.sin(a) + 7 * np.sin(3 * a + 1)
    return np.stack([x, BASE + np.sin(a) * 27 - z * .94], -1), np.sin(a)


BODYLEN = .66


def wind(L, ph, front, t, glow, shown=1.0, gone=0.0):
    """the part of the body that is before (or behind) the walls; ph = where the head is"""
    n = 150
    k = np.linspace(0, 1, n)
    p, d = ring(ph - k * BODYLEN)
    w = 12.0 * np.interp(k, [0, .06, .3, .75, 1], [.72, .9, 1.08, .72, .06])
    sel = (d > -.06) if front else (d < .06)
    i = 0
    vis = lambda u: sstep(shown + .001, shown - .03, u) if shown < 1 else 1.0 + 0 * u
    while i < n:
        if not sel[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and sel[j + 1]:
            j += 1
        if j - i > 3:
            with part(L, p[i:j + 1], 28) as q:
                if q:
                    serpent(q, p[i:j + 1], w[i:j + 1], 0, BODY, HEX, .52 * glow, gone, 3, k[i], k[j], 5.8, .5, 1 if front else -1, vis)
        i = j + 1
    if (d[0] > 0) == front and shown > .02:
        v = p[0] - p[4]
        fl = v[0] < 0
        a = math.atan2(v[1], abs(v[0])) * (1 if not fl else -1)
        jaw = .34 + .30 * math.sin(TAU * ph * 2) ** 2
        h = p[0] + v / (np.hypot(*v) + 1e-6) * 7
        bust(L, 'snake', jaw, h[0], h[1] - 1, .190, a, SKIN, HEX, (h[0], h[1] + 40), .9 * glow, 1 - gone, fl, rim=.40)


def flake(L, X, Y, s, roll, hot, a):
    """a scrap of burnt paper, one edge of it still glowing"""
    if a <= .02:
        return
    with part(L, [(X, Y)], s * 2.4 + 3) as w:
        if w:
            c, q = math.cos(roll), math.sin(roll)
            u, v = (w.X - X) * c + (w.Y - Y) * q, -(w.X - X) * q + (w.Y - Y) * c
            v = v / (.28 + .55 * abs(math.sin(roll * 1.7)))
            m = np.clip((s - np.maximum(np.abs(u) * .9 + np.abs(v) * .45, np.abs(v))) * w.k * .8 + .5, 0, 1)
            w.cover(m * a, INK * .6 + ASH[0] * .18)
            w.add(heat((m * np.clip((u + s * .1) / s, 0, 1) ** 1.5 * 2.2 + np.exp(-((u - s * .6) ** 2 + v ** 2) / (s * 1.1) ** 2) * .35) * hot * a, HEX))


_r = random.Random(6)
FLAKE = [(_r.uniform(-1, 1), _r.random(), _r.randint(1, 2), _r.uniform(.9, 2.6), _r.uniform(0, TAU), _r.uniform(6, 20), _r.uniform(40, 130), _r.random() < .3) for _ in range(120)]


def ashfall(B, L, u, e):
    """black flakes with a burning edge go up from the roofs; a whole number of times in the loop"""
    for x, ph, n, s, q, sw, h, near in FLAKE:
        z = (ph + n * u) % 1
        C = L if near else B
        X, Y = x * 118 * (1 - .15 * z) + sw * math.sin(TAU * z + q), BASE - h - 130 * z
        a = math.sin(math.pi * z) ** .6 * e
        flake(C, X, Y, s, q + TAU * z * (1 if q > 3 else -1), 1.0 - .6 * z, a)


def ground(L, r, t, e, alpha):
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
    lim = r * (1 + .10 * (sample('cloud', th * 3, np.float32(.2), 5) - .5))
    m = np.clip((lim - rho) / 15, 0, 1) * alpha
    n = sample('fine', X / 130, Y / 130, 3)
    L.cover(m * .86, INK + ASH[0] * (.16 + .34 * n)[..., None])
    v = np.clip(sample('ridge', X / 170, Y / 170, 8) - .56, 0, 1) * 2.4
    L.add(heat(m * v ** 1.4 * 1.1 * e + np.exp(-((rho - lim + 7) / 4.0) ** 2) * alpha * .42 * e * n * 1.6, HEX))


def fence(L, t, e, grow=1.0, alpha=1.0):
    """iron railings before the house: nobody leaves"""
    if grow <= .02 or alpha <= .02:
        return
    f = []
    for i in range(25):
        a = math.pi * (.05 + .90 * i / 24)
        if abs(i - 12) < 2:                                                    # the gate stands open
            continue
        x, y = math.cos(a) * R * .97, -math.sin(a) * R * .97
        h = (23 if i % 4 else 31) * grow
        w = 1.7 if i % 4 else 4.2
        f += box(x, y, 0, w, w, h, SLATE * 1.15) + [([(x - w, y - .5, h), (x + w, y - .5, h), (x, y - .5, h + 7)], BONE, None)]
    solids(L, f, amb=(.36, .46, .42), kcol=(.9, 1.1, 1.0), rim=(.5, 1.1, .8), alpha=alpha, lit=[(0, 0, 20, EMER * 1.5, 60)])
    for s in ((.05, .43), (.57, .95)):
        a = math.pi * np.linspace(*s, 40)
        for h in (7, 18):
            p = np.stack([np.cos(a) * R * .97, np.sin(a) * R * .97 * FLAT - h * grow], 1)
            m = L.streaks([(*p[j], *p[j + 1], 1.4, 1) for j in range(39)])
            L.cover(m * alpha, SLATE * .9)
            L.add(heat(m * .16 * e * alpha, HEX))


def manor(B, t, u, e, up=1.0, op=1.0, eat=0.0):
    """up = how far it has come out of the ground, eat = how far it has gone back to ash from the top"""
    dy = (1 - up) * 232
    lim = BASE + 16

    def mask(X, Y):
        a = np.clip((lim - Y) * .7, 0, 1) if up < 1 else np.float32(1)
        if eat > 0:
            h = np.clip((BASE - Y) / 236, 0, 1)
            v = 1 - h + .45 * (sample('fine', X / 110, Y / 110, 7) - .5) - eat * 1.5 + .28
            a = a * sstep(-.02, .03, v)
        return a
    solids(B, HOUSE, key=(-.5, -.6, .62), kcol=(1.15, 1.28, 1.34), amb=(.26, .36, .36), rim=(.55, 1.3, .95), mask=mask, grain=.75, seed=3, lit=LAMPS, shift=(0, BASE + dy))
    if eat > 0:
        h = np.clip((BASE - B.Y) / 236, 0, 1)
        v = 1 - h + .45 * (sample('fine', B.X / 110, B.Y / 110, 7) - .5) - eat * 1.5 + .28
        B.add(heat(np.exp(-(v / .035) ** 2) * B.a * 1.8 * e, HEX))
        op = op * clamp(1 - eat * 2.2)
    if up > .98:
        eye(B, *S2(0, -1, 78), 16, t, e * 1.15, op, math.sin(TAU * u))
        for i, (x, y, z) in enumerate(TIPS):                                  # every roof burns
            X, Y = S2(x, y, z)
            if eat < .1:
                candle(B, X, Y + 4, (17 + 5 * (i % 3)) * e, .50 * e, t, HEX, i, INK, LOOP)
        for i in range(12):
            s = -1 if i < 6 else 1
            k = (i % 6 + .5) / 6
            X, Y = S2(s * 36 * k, -2, 147 - 68 * k)
            if eat < .1:
                candle(B, X, Y + 3, (7 + 4 * ((i * 5) % 3)) * e, .34 * e, t, HEX, i + 9, INK, LOOP)


def scene(B, L, t, u, e=1.0, up=1.0, op=1.0, eat=0.0, shown=1.0, g=1.0, fen=1.0, gone=0.0, alpha=1.0):
    ground(B, R * g, t, e, alpha)
    B.add((np.exp(-((B.X / 130) ** 2 + ((B.Y - BASE + 60) / 100) ** 2)) * .15 * e * alpha * up ** 3)[..., None] * EMER)
    wind(B, u, False, t, e, shown, gone)
    manor(B, t, u, e, up, op, eat)
    wind(B, u, True, t, e, shown, gone)
    n = sample('cloud', B.X / 160 + u, B.Y / 60, 3)                          # low smoke at its feet
    B.cover(np.exp(-((B.Y - BASE - 8) / 13) ** 2) * np.clip(1 - (np.abs(B.X) / 135) ** 4, 0, 1) * sstep(.35, .8, n) * .5 * alpha, ASH[0] * .6 + DEEP * .5)
    ashfall(B, L, u, alpha * min(1, up ** 6))
    fence(L, t, e, fen, alpha)
    n = sample('cloud', L.X / 150 - u, L.Y / 50 + .3, 5)
    L.cover(np.exp(-((L.Y - R * FLAT + 2) / 9) ** 2) * np.clip(1 - (np.abs(L.X) / 118) ** 4, 0, 1) * sstep(.42, .85, n) * .42 * alpha, ASH[0] * .6 + DEEP * .5)


HIT = .25


def rise(ts, px=1.25):
    """origin = the middle of the field, t = 0 as the wand meets the ground; the house stands (and hits) at .25"""
    sp = Spray(150, 5, (90, 460), (.25, .65), a=(-math.pi, 0), born=(.10, .26), grav=420, flat=1.1, spread=(100, 6))
    db = Debris(26, 4, (120, 420), (2, 6), a=(-math.pi * .95, -math.pi * .05), born=(.12, .24), spread=190)
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        k = clamp((t - .09) / (HIT - .09))
        up = 1 - (1 - k) ** 2.4 if t < HIT else 1
        hit = math.exp(-((t - HIT) / .05) ** 2)
        op = smooth(clamp((t - .36) / .12))
        shown = clamp((t - .34) / .50) * 1.05
        cracks(B, 0, 4, R * 1.1, clamp(t / .14), 1.2 * (1 - smooth(prog(t, .2, .4))), HEX, 5, 11)
        scene(B, L, t - .85, (t - .85) / LOOP, 1 + 1.0 * hit + .5 * math.exp(-((t - .46) / .07) ** 2), up, op, 0, shown, out3(clamp((t - .06) / .2)), out3(clamp((t - .28) / .2)), 0, 1)
        z = clamp((t - .06) / .40)                                           # ash thrown out all round
        for C, s in ((B, -1), (L, 1)):
            rho = np.hypot(C.X, C.Y / FLAT)
            n = sample('cloud', np.arctan2(C.Y, C.X) / TAU * 3, rho / 160 - t, 6)
            m = np.exp(-((rho - 40 - 100 * out3(z)) / (12 + 34 * z)) ** 2) * sstep(.3, .75, n) * ((C.Y > 0) == (s > 0))
            C.cover(m * (1 - z) * .8 * (z > 0), ASH[1] * .5)
        shock(L, 0, 0, 20 + 125 * out3(clamp((t - HIT) / .35)), 18 * (1 - clamp((t - HIT) / .35)) + 2, 1.6 * (1 - clamp((t - HIT) / .35)) ** 1.4 * (t > HIT), t, HEX, FLAT, 3)
        flare(L, *S2(0, 0, 78), 200, 1.3 * math.exp(-((t - .46) / .05) ** 2), HEX, (0,))
        kit.rocks(L, db.at(t, 0, 0, 10, (.55, .8), .3), .5, EMER * 1.2, albedo=(.10, .12, .11))
        sparks(L, sp.at(t, 0, 0), HEX, 1.9)
        yield B, L


def hold(ts, px=1.25):
    """as long as the field lies there. Loops"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        scene(B, L, t, t / LOOP, 1 + .07 * math.sin(TAU * t / LOOP * 2))
        yield B, L


def fall(ts, px=1.25):
    """the house is ash again, from the spires down; the serpent goes up in green fire"""
    r = random.Random(12)
    fl = [(r.uniform(-112, 112), r.uniform(0, 210), r.uniform(.8, 2.8), r.uniform(-26, 26), r.uniform(10, 70), r.uniform(.35, .6), r.uniform(0, TAU), r.random() < .3) for _ in range(230)]
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        a = 1 - smooth(prog(t, .45, .82))
        scene(B, L, t, t / LOOP, 1 + .8 * math.exp(-t / .08), 1, 1, clamp(t / .50) + 1e-3, 1, 1, 1 - smooth(prog(t, .2, .45)), smooth(clamp(t / .42)) + 1e-3, a)
        for x, h, s, vx, vy, lf, q, near in fl:
            b = .42 * (1 - h / 215)
            z = (t - b) / lf
            if 0 < z < 1:
                C = L if near else B
                X, Y = x * (1 - .1 * h / 210) + vx * z + 5 * math.sin(q + z * 7), BASE - h * .94 + vy * z + 60 * z * z
                flake(C, X, Y, s * 1.2, q + z * 7, 1.5 * (1 - z) ** 1.5, (1 - z) ** .5)
        yield B, L


def wand(t):
    """tip of her wand from her feet; t = 0 at CAST_START"""
    a = np.array([41 + 9 * math.cos(t * 7.5), -50 + 12 * math.sin(t * 7.5)])
    b = np.array([6, -112])
    c = np.array([46, -4])
    p = a + (b - a) * smooth(prog(t, .98, 1.22))
    return p + (c - p) * clamp((t - 2.10) / .17) ** 1.8


DOWN = 2.27


def conjure(ts, px=1.5):
    """origin = her feet, t = 0 at CAST_START: ash winds up out of the ground into a small house over the wand; at 2.27 it is thrown down"""
    r = random.Random(3)
    fl = [(r.uniform(0, TAU), r.uniform(44, 96), r.uniform(0, 1.8), r.uniform(.35, .6), r.uniform(.9, 2.3), r.uniform(0, TAU)) for _ in range(150)]
    small = [(np.asarray(p, np.float32) * .235, c, em) for p, c, em in HOUSE]
    sp = Spray(90, 5, (60, 330), (.2, .5), a=(-2.6, .5), born=(DOWN, DOWN + .04), grav=300, flat=.9)
    for t in ts:
        B, L = HD(250, 260, 110, 212, px), HD(250, 260, 110, 212, px)
        x, y = (float(v) for v in wand(t))
        k = smooth(clamp((t - .25) / 1.2))
        out = 1 - smooth(prog(t, DOWN, DOWN + .25))
        rho, th = np.hypot(L.X, L.Y / FLAT), np.arctan2(L.Y, L.X) / TAU
        n = sample('ridge', th * 3 + t * .25, rho / 140 - t * .1, 5)
        rr = 58 * out3(clamp(t / .5))
        lim = rr * (1 + .10 * (sample('cloud', th * 3, np.float32(.2), 5) - .5))
        B.cover(np.clip((lim - rho) / 14, 0, 1) * .66 * out, INK + ASH[0] * .22)
        B.add(heat((np.exp(-((rho - lim + 5) / 3.0) ** 2) * (.1 + n * .7) + (rho < lim) * n ** 3 * 1.1) * out * .9, HEX))
        for a, R2, b, lf, s, q in fl:                                         # ash drawn to the wand
            z = (t - b) / lf
            if 0 < z < 1 and t < DOWN:
                X0, Y0 = math.cos(a) * R2, math.sin(a) * R2 * FLAT
                g = z ** 1.6
                sw = (1 - z) * 26 * math.sin(math.pi * z)
                X, Y = X0 + (x - X0) * g + sw * math.cos(a + z * 6), Y0 + (y - Y0) * g + sw * .6 * math.sin(a + z * 6)
                flake(L if math.sin(a) > 0 else B, X, Y, s * 1.2, q + z * 8, .4 + z, math.sin(math.pi * z) ** .5)
        e = (.5 + .8 * k + 1.0 * math.exp(-((t - 1.91) / .07) ** 2)) * out
        hy = y - 4 - 10 * k
        kk = out3(clamp((t - .55) / .75)) * (t < DOWN)
        rays(L, x, hy - 22, 60 + 26 * k, .34 * e, t * .5, HEX, 4, inner=.3)
        L.add(heat(np.exp(-(((L.X - x) / 24) ** 2 + ((L.Y - hy + 14) / 24) ** 2)) * .42 * e, HEX))
        if kk > .02:
            lim = lambda X, Y: sstep(-.03, .03, kk * 1.25 - .12 - (hy - Y) / 54 + .3 * (sample('fine', X / 60, Y / 60 + t * .1, 7) - .5))
            solids(L, small, key=(-.5, -.6, .62), kcol=(1.0, 1.1, 1.1), amb=(.34, .46, .42), rim=(.6, 1.4, 1.0), mask=lim, grain=.4, shift=(x, hy), lit=[(0, -12, 18, EMER * 2, 14)])
            for i, (a, b, c) in enumerate(TIPS):
                if kk > .9:
                    candle(L, x + a * .235, hy - (c * .94 + b * .34) * .235 + 1, 8, .7 * e, t, HEX, i, INK)
        flare(L, x, hy - 18, 70, .5 * e * (t < DOWN) + 0, HEX, (0, math.pi / 2))
        z = clamp((t - DOWN) / .3)
        if z > 0:
            hx, hy2 = 46, -2
            shock(L, hx, hy2, 6 + 60 * out3(z), 9 * (1 - z) + 1.5, 1.8 * (1 - z) ** 1.3, t, HEX, FLAT, 3)
            flare(L, hx, hy2 - 6, 110, 1.6 * (1 - z) ** 3, HEX, (0, math.pi / 2))
            sparks(L, sp.at(t, hx, hy2 - 4), HEX, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mordrienne-ult-conjure': dict(fn=conjure, ts=S(0, 76 * F), ms=1000 / 30, split=True),
    'mordrienne-ult-rise': dict(fn=rise, ts=S(0, .85, .85 / 26), ms=850 / 26, split=True),
    'mordrienne-ult-hold': dict(fn=hold, ts=[LOOP * i / 45 for i in range(45)], ms=60, split=True),
    'mordrienne-ult-fall': dict(fn=fall, ts=S(0, 26 * F), ms=1000 / 30, split=True),
}
