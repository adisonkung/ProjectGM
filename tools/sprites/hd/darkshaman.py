"""Dark Shaman, F8-10. Weakening Hex — three nails of bone hang over his crooked staff, one more for every third of the cast; they fly at the
hero and nail his own shadow to the ground, and the cords between them pull at him for as long as he is weak. Dark Chant — five fires of violet
light up one after another round the shaman while he sings; at the last word they lean together into one flame and jump over to every monster,
which carries a pair of burning horns until the song is over."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Debris, Spray, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from vapor import flames, plume

FL = .38
VIOLET, PLUM, NIGHT, ROSE, PALE, BONE = hexc('9a4dff'), hexc('3a1470'), hexc('08040f'), hexc('ff7ad8'), hexc('f6eaff'), hexc('e6d8b8')
HEX = [(0, VIOLET * 0), (.10, PLUM * .55), (.32, PLUM * .55 + VIOLET * .22), (.70, VIOLET * 1.15), (1.15, VIOLET * 1.5 + ROSE * .5), (1.9, ROSE * 1.1 + PALE * 2.0), (3.2, PALE * 7)]
SOOT = (hexc('150a22') * .9, hexc('6a4a94') * .8)


class HD(kit.HD):
    burn = (.13, .07, .16)


def nail(L, x, y, ln, a, e=1.0, light=0.0, below=None, seed=1, glow=1.0):
    """a carved nail of bone; the point is at (x, y), a = where it points. Grooves run round it, a cord is wound under the knob"""
    c, s = math.cos(a), math.sin(a)
    sl = window(L, (min(x, x - c * ln) - 9, min(y, y - s * ln) - 9), (max(x, x - c * ln) + 9, max(y, y - s * ln) + 9))
    if sl is None or e <= .02:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = -(X * c + Y * s) / ln, -X * s + Y * c                                # u: 0 at the point, 1 at the knob
    w0 = 3.0 * ln / 60
    w = w0 * np.clip(u / .75, 0, 1) ** .72 * (1 + .10 * np.sin(u * 38 + seed)) * (u < .88) + w0 * 1.95 * np.sqrt(np.clip(1 - ((u - .945) / .055) ** 2, 0, 1)) * (u >= .86) + 1e-3
    w = np.maximum(w, w0 * 1.40 * (np.abs(u - .80) < .045))                     # the cord
    m = np.clip((w - np.abs(v)) * L.k * .8 + .5, 0, 1) * (u > 0) * (u < 1.01) * e
    if below is not None:
        m = m * np.clip((below - L.Y[sl]) * L.k * .6 + .5, 0, 1)
    q = v / w
    side = -1 if c * .0 + (-s) * 0 + (1 if a > 0 else -1) > 0 else 1
    lam = np.clip(.55 - .55 * q * side, .08, 1.15)
    nz = sample('fine', u * ln / 60 + seed * .2, v / 30 + seed * .3, seed)
    crack = np.clip(sample('ridge', u * ln / 150 + seed * .3, v / 60, seed + 1) - .70, 0, 1) * 3
    groove = np.exp(-(((u * 9 + seed * .3) % 1 - .5) / .10) ** 2) * (u < .66) * (u > .16)
    col = BONE * (.10 + .74 * lam ** 1.2)[..., None] * (.72 + .5 * nz)[..., None] * (1 - .55 * np.clip(crack + groove * .8, 0, 1))[..., None]
    cord = np.abs(u - .80) < .045
    col = np.where(cord[..., None], PLUM * (.5 + 1.1 * lam * (.6 + .4 * np.sin(u * 520)))[..., None], col)
    cover(L, sl, m, col.astype(np.float32))
    L.light[sl] += heat(m * ((groove + crack * .5) * (.45 + 1.5 * light) + cord * .35 + np.exp(-((1 - np.abs(q)) * w / .8) ** 2) * (.22 + .9 * light)) * glow
                        + np.where(np.abs(v) > w, np.exp(-(np.abs(v) - w) / 2.6), 0) * (u > 0) * (u < 1) * (.10 + .55 * light) * e * glow, HEX)


# ------------------------------------------------------------------ Weakening Hex
def staff(t):
    """the skull on his staff: lifted, then held out"""
    u = smooth(prog(t, .35, .75))
    return 20 + 14 * u, -72 + 10 * u


def nails(ts, px=1.5):
    """origin = his feet, 1.8 s"""
    r = random.Random(5)
    inn = [(r.uniform(0, TAU), r.uniform(50, 120), r.uniform(.1, 1.45), r.uniform(.24, .4), r.uniform(.25, .8), r.uniform(-.8, .8)) for _ in range(90)]
    for t in ts:
        B, L = HD(230, 230, 100, 190, px), HD(230, 230, 100, 190, px)
        k = smooth(clamp(t / 1.6))
        x, y = staff(t)
        cy = y - 42
        B.add(heat(np.exp(-((B.X / 60) ** 2 + ((B.Y - 2) / 22) ** 2)) * .20 * k, HEX))
        plume(B, x, cy + 26, 84, 14, 30, 0, t * .9, .65 * k, *SOOT, HEX, .45, 3, 1, .7, .04, 60)
        # a wheel of thorns turns behind them
        q = np.hypot(B.X - x, B.Y - cy)
        th = np.arctan2(B.Y - cy, B.X - x)
        run = sstep(-.02, .02, k * 1.04 - ((th / TAU + .25) % 1))
        teeth = np.abs(((th / TAU * 12 + t * .5) % 1) - .5) * 2
        B.add(heat((np.exp(-((q - 40) / .9) ** 2) * 1.0 + np.exp(-((q - 33) / .6) ** 2) * .6 + np.exp(-((q - 40 - 9 * (1 - teeth) ** 2.2) / 1.0) ** 2) * (q > 40.5) * .7 + np.exp(-((q - 40) / 7) ** 2) * .14) * run, HEX))
        it = []
        for a, d, b, lf, w, bend in inn:
            z = (t - b) / lf
            if 0 < z < 1:
                f = lambda s: (x + math.cos(a + bend * s) * d * (1 - s ** 1.6), cy + math.sin(a + bend * s) * d * (1 - s ** 1.6))
                it.append((*f(max(0, z - .13)), *f(z), w, math.sin(math.pi * z) ** .5))
        sparks(L, it, HEX, 1.4)
        aim = smooth(prog(t, 1.30, 1.70))
        for i in range(3):                                                     # one nail for every third of the cast
            u = out3(clamp((t - .12 - .46 * i) / .26))
            if u <= 0:
                continue
            new = math.exp(-(t - .12 - .46 * i) / .10)
            a0 = math.pi / 2 + (i - 1) * .52
            a = a0 + (.42 - a0) * aim
            ox, oy = (i - 1) * 21 * (1 - aim) - 8 * aim * (1 - i * 0), -9 * math.cos((i - 1) * 1.2) + (i - 1) * 17 * aim
            px_, py_ = x + ox + math.cos(a) * 28, cy + oy + math.sin(a) * 28 + 2 * math.sin(t * 5 + i * 2)
            nail(L, px_, py_ - 16 * (1 - u), 56 * (.5 + .5 * u), a, u, new + .35 * aim, None, i + 1)
            if new > .02:
                flare(L, x + ox, cy + oy, 60, 1.2 * new, HEX, (0, math.pi / 2))
        L.add(heat(np.exp(-(((L.X - x) / 5) ** 2 + ((L.Y - y) / 5) ** 2)) * (.6 + .6 * k) * clamp(t * 5), HEX))
        yield B, L


T1 = 1.6
# his shadow lies on the ground beside him, along DIR; the nails stand in its heart and in both hands
DIR = -.42                                                                     # in the plane of the ground: away and to the side


def on_floor(a, b):
    c, s = math.cos(DIR), math.sin(DIR)
    return -(a * c - b * s) * 1.22, (a * s + b * c) * FL * 1.22 + 3               # it falls behind him, away from the fight


SPOT = [(*on_floor(50, 0), 64, -.06), (*on_floor(48, 33), 54, -.52), (*on_floor(56, -33), 50, .44)]
BODY = (0, -40)


def shade(B, e, ph, pull=0.0):
    """the shape of a man, torn long; it strains against the nails"""
    X, Y = -B.X / 1.22, (B.Y - 3) / FL / 1.22
    c, s = math.cos(DIR), math.sin(DIR)
    a, b = X * c + Y * s, -X * s + Y * c
    wv = 2.2 * np.sin(a / 13 - TAU * ph) * np.clip(a / 60, 0, 1.3)
    b = b + wv
    d = np.full_like(X, 1e3)

    def limb(a0, b0, a1, b1, r0, r1):
        nonlocal d
        da, db = a1 - a0, b1 - b0
        k = np.clip(((a - a0) * da + (b - b0) * db) / (da * da + db * db), 0, 1)
        d = np.minimum(d, np.hypot(a - a0 - da * k, b - b0 - db * k) - (r0 + (r1 - r0) * k))
    j = 1.6 * math.sin(TAU * ph)
    limb(-2, 4, 32, 6, 4.4, 6.2), limb(-2, -4, 32, -6, 4.4, 6.2)                 # legs
    limb(30, 0, 58, 0, 9.5, 12.0)
    limb(60, 9, 48, 33, 5.2, 3.6), limb(60, -9, 56, -33, 5.2, 3.6)              # arms, stretched to the nails
    limb(64, 0, 76, j, 5.0, 8.6), limb(77, j, 79, j, 9.4, 9.0)
    n = sample('cloud', a / 90, b / 90 + ph, 4)
    d = d + 2.4 * (n - .5)
    grow = np.clip((e * 100 - a) / 14, 0, 1)
    m = np.clip(-d * B.k * FL * .8 + .5, 0, 1) * grow * min(1, e * 2)
    B.cover(m * .88, NIGHT + PLUM * (.42 * n ** 1.5)[..., None])
    B.cover(np.exp(-np.maximum(d, 0) / 4.0) * (d > 0) * grow * .34 * e, NIGHT)
    B.add(heat((np.exp(-(d / 1.5) ** 2) * (.42 + .30 * math.sin(TAU * ph)) + m * n ** 3 * .45 + np.exp(-np.maximum(d, 0) / 5) * (d > 0) * .10) * grow * e, HEX))


def cord(L, a, b, sag, ph, e, seed):
    """a cord of dark light pulled taut between a nail and the body"""
    k = np.linspace(0, 1, 40)
    p = np.stack([a[0] + (b[0] - a[0]) * k + .7 * np.sin(k * 9 - TAU * ph * 2 + seed) * np.sin(math.pi * k), a[1] + (b[1] - a[1]) * k + sag * np.sin(math.pi * k)], 1)
    ok, u, d = L.path(p, 6)
    run = np.exp(-(((u + ph * 2 + seed * .33) % 1 - .5) / .10) ** 2)              # strength runs out of him into the ground
    L.cover(np.exp(-(d / 1.0) ** 2) * ok * .40 * e, NIGHT)
    L.add(heat((np.exp(-(d / .55) ** 2) * (.34 + 1.1 * run) + np.exp(-np.abs(d) / 2.0) * (.05 + .32 * run)) * ok * e, HEX))


def pinned(kind):
    ON_, OFF_ = .55, .5

    def fn(ts, px=1.5):
        db = Debris(26, 6, (60, 190), (1.0, 3.0), spread=40, grav=420, born=(.02, .22))
        sp = Spray(60, 5, (60, 250), (.15, .42), size=(.25, .85), a=(-math.pi, 0), born=(0, .2), grav=120, flat=1, spread=(36, 6))
        r = random.Random(3)
        mo = [(r.uniform(-24, 24), r.uniform(-66, -14), r.random(), r.uniform(.4, 1.0), r.uniform(0, 6)) for _ in range(16)]
        for t in ts:
            B, L = HD(240, 180, 160, 138, px), HD(240, 180, 160, 138, px)
            ph = (t - ON_ if kind == 'on' else t) / T1
            gone = smooth(prog(t, .10, .44)) if kind == 'off' else 0
            e = 1 - gone
            sh = smooth(clamp((t - .0) / .20)) if kind == 'on' else 1
            shade(B, e * sh, ph)
            for i, (x, y, ln, lean) in enumerate(SPOT):
                a = math.pi / 2 + lean                                          # the point is in the ground
                hit = .03 + .09 * i
                u = 1.0
                if kind == 'on':
                    u = clamp((t - hit + .07) / .07)
                    if u <= 0:
                        continue
                q = t - hit if kind == 'on' else 9
                li = math.exp(-max(0, q) / .09) if kind == 'on' else 0
                jig = 1.6 * math.exp(-q * 7) * math.sin(q * 70) if 0 < q < .5 else 0
                far = (1 - u) * 120
                A = B if y < -4 else L
                px_, py_ = x - math.cos(a) * far, y + 8 - math.sin(a) * far
                nail(A, px_ + jig * .3, py_ - (26 * smooth(prog(t, .0, .3)) if kind == 'off' else 0), ln, a + jig * .02, (1 - gone), li * (u >= 1) + .10 + .10 * math.sin(TAU * ph + i), y if u >= 1 and kind != 'off' else None, i + 1)
                if kind == 'on' and u < 1:
                    s = [(px_ - math.cos(a) * (ln + 30 * j), py_ - math.sin(a) * (ln + 30 * j)) for j in range(2)]
                    sparks(A, [(*s[0], *s[1], 1.4, .7)], HEX, 1.5)
                if li > .01 and u >= 1:
                    z = clamp(q / .3)
                    shock(B, x, y, 5 + 30 * out3(z), 7 * (1 - z) + 1.5, 1.5 * (1 - z) ** 1.3, t, HEX, FL, 4 + i)
                    flare(L, x, y - 4, 60, 1.3 * li, HEX, (0, math.pi / 2))
                    B.add(heat(np.exp(-(((B.X - x) / 14) ** 2 + ((B.Y - y) / 6) ** 2)) * 1.0 * li, HEX))
                knob = (x - math.cos(a) * (ln * .80 - 11), y - math.sin(a) * (ln * .80 - 11))
                c = smooth(clamp((q - .05) / .16)) if kind == 'on' else e
                if c > .02:
                    cord(L if y > 0 else B, knob, (BODY[0] + (x > 0) * 5 - (x < 0) * 5, BODY[1] - 6 * i), 1.2 * math.sin(TAU * ph + i) + (26 * gone if kind == 'off' else 0), ph, c * e, i)
            it = []
            for x, y, b, w, s in mo:                                           # it seeps out of him, downward
                q = (b + ph) % 1
                Y = y + 44 * q
                it.append((x + 3 * math.sin(q * 6 + s), Y - 3.2, x + 3 * math.sin(q * 6.2 + s), Y, w, math.sin(math.pi * q) * e * (sh if kind == 'on' else 1)))
            sparks(L, it, HEX, 1.2)
            if kind == 'on':
                kit.rocks(L, db.at(t, 0, 4, 8, fade=(.35, .55)), .5, VIOLET, (0, 0, 26), albedo=(.12, .10, .12))
                sparks(L, sp.at(t, 0, 6), HEX, 1.6)
            if kind == 'off':
                sparks(L, sp.at(t, 0, 0), HEX, 1.4)
            yield B, L
    return fn


# ------------------------------------------------------------------ Dark Chant
_fires = [(-math.pi / 2 + TAU * i / 5 + math.pi / 5) for i in range(5)]
FIRES = [(math.cos(a) * 62, math.sin(a) * 62 * FL + 2) for a in (_fires[0], _fires[1], _fires[2], _fires[3], _fires[4])]


def pyre(A, x, y, h, t, e, light=0.0, lean=0.0, seed=1):
    """a violet fire on a little heap of bones"""
    if e <= .02:
        return
    A.add(heat(np.exp(-(((A.X - x) / 24) ** 2 + ((A.Y - y) / 9) ** 2)) * .42 * e, HEX))
    for i, (dx, dy, ln, a) in enumerate(((-7, 1.5, 17, .35), (6, 1.8, 18, math.pi - .30), (-2, 2.6, 15, math.pi / 2 - 1.25))):
        c, s = math.cos(a), math.sin(a)
        p = np.stack([x + dx + c * ln * np.linspace(-.5, .5, 14), y + dy + s * ln * np.linspace(-.35, .35, 14)], 1)
        ok, u, d = A.path(p, 4)
        w = 1.35 + 1.0 * np.exp(-((np.minimum(u, 1 - u)) / .09) ** 2)
        m = np.clip((w - np.abs(d)) * A.k * .8 + .5, 0, 1) * ok * min(1, e * 2)
        A.cover(m, BONE * (.22 + .45 * np.clip(.5 - d / w * .5, 0, 1))[..., None])
    items = [(x - 5, y, h * .62, 5.4, -math.pi / 2 - .16 + lean, 2, seed), (x + 5, y, h * .58, 5.0, -math.pi / 2 + .16 + lean, 2, seed + 1.7), (x, y + 1, h, 7.2, -math.pi / 2 + lean, 1, seed + 3.1)]
    flames(A, items, t, e, HEX, NIGHT * 1.5 + PLUM * .15, light)


def chant(ts, px=1.5):
    """origin = his feet, 2 s: a fire every .3 s"""
    r = random.Random(7)
    em = [(r.randrange(5), r.uniform(-8, 8), r.random() * 2, r.uniform(.5, .9), r.uniform(40, 90), r.uniform(.3, .9)) for _ in range(80)]
    for t in ts:
        B, L = HD(260, 220, 130, 172, px), HD(260, 220, 130, 172, px)
        k = smooth(clamp(t / 1.7))
        rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
        B.cover(np.exp(-(rho / 74) ** 6) * .42 * k, NIGHT)
        far = ((th - _fires[0] / TAU + .5 / 5) % 1)                             # the ring on the ground is drawn from fire to fire
        run = sstep(-.02, .01, clamp((t - .10) / 1.5) * 1.06 - far)
        n = sample('ridge', th * 4 + t * .15, rho / 200, 4)
        B.add(heat((np.exp(-((rho - 62) / 1.8) ** 2) * (.35 + 1.0 * n) + np.exp(-((rho - 54) / 1.0) ** 2) * .40 + np.exp(-(((th * 40) % 1 - .5) / .16) ** 2) * np.exp(-((rho - 58) / 2.4) ** 2) * .55) * run, HEX))
        B.add(heat(np.exp(-(rho / 50) ** 2) * (.10 + .30 * k * n), HEX))
        call = smooth(prog(t, 1.66, 1.98))
        plume(B, 0, 4, 128, 30, 40, 0, t * .7, .85 * k, *SOOT, HEX, .30 + .5 * call, 6, 1, .78, .05, 75)
        for i, (x, y) in sorted(enumerate(FIRES), key=lambda q: q[1][1]):
            b = .10 + .30 * i
            u = out3(clamp((t - b) / .22))
            new = math.exp(-(t - b) / .10) if t > b else 0
            pyre(B if y < 3 else L, x, y, 44 + 16 * call, t * 1.7 + i * .3, u, .8 * new + .5 * call, -x / 62 * .55 * call, i * 5 + 2)
            if new > .03:
                flare(B if y < 3 else L, x, y - 14, 54, 1.0 * new, HEX, (0, math.pi / 2))
        for z0 in (.4, .8, 1.2, 1.55):                                          # his voice goes over the ground
            z = clamp((t - z0) / .42)
            if 0 < z < 1:
                shock(B, 0, 2, 14 + 66 * out3(z), 8 * (1 - z) + 1.6, .8 * (1 - z) ** 1.2, t, HEX, FL, 5)
        it = []
        for i, dx, b, lf, h, w in em:
            q = (t - b * .9 - .1) / lf
            if 0 < q < 1 and t > .2 + .30 * i:
                x, y = FIRES[i]
                f = lambda s: (x * (1 - .55 * s) + dx + 4 * math.sin(s * 7 + dx), y - 12 - h * s)
                it.append((*f(max(0, q - .06)), *f(q), w, math.sin(math.pi * q)))
        sparks(L, it, HEX, 1.4)
        yield B, L


def chorus(ts, px=1.5):
    """origin = his feet, from the last word on: the five lean together, one tall flame, and it is thrown out over the ground"""
    sp = Spray(110, 4, (90, 380), (.25, .7), size=(.3, 1.0), born=(0, .12), grav=-30, flat=.8, spread=(10, 10))
    for t in ts:
        B, L = HD(330, 290, 165, 230, px), HD(330, 290, 165, 230, px)
        hit = math.exp(-t / .08)
        out = 1 - smooth(prog(t, .30, .85))
        rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
        n = sample('ridge', th * 4 + t * .4, rho / 200, 4)
        B.cover(np.exp(-(rho / 74) ** 6) * .42 * out, NIGHT)
        B.add(heat((np.exp(-((rho - 62) / 1.8) ** 2) * (.5 + 1.2 * n) + np.exp(-(rho / 50) ** 2) * (.3 + 1.0 * hit)) * out, HEX))
        rays(B, 0, -84, 175, 1.2 * hit, t * .5, HEX, 5, inner=.07, n=1.2)
        up = out3(clamp(t / .16))
        plume(B, 0, 4, 128 + 40 * up, 30, 48, 0, 1.4 + t * .9, .85 * out, *SOOT, HEX, .7, 6, 1, .78, .05, 75)
        flames(B, [(-24, 0, 66 * up, 9, -math.pi / 2 - .06, 2, 4), (24, 0, 62 * up, 9, -math.pi / 2 + .06, 3, 8), (-13, 1, 98 * up, 11, -math.pi / 2 - .02, 2, 15), (12, 1, 92 * up, 11, -math.pi / 2 + .04, 1, 19), (0, 2, 128 * up, 14, -math.pi / 2, 2, 12)], t * 1.7, out, HEX, NIGHT * 1.5 + PLUM * .15, .30 + .9 * hit)
        for i, (x, y) in enumerate(FIRES):
            pyre(B if y < 3 else L, x, y, 58, 3.4 + t * 1.7 + i * .3, out * (1 - .4 * up), .9 * hit, -x / 62 * .7, i * 5 + 2)
        for b, s in ((0, 1.0), (.10, .7), (.22, .45)):
            z = clamp((t - b) / .62)
            if 0 < z < 1:
                shock(L if b == 0 else B, 0, 2, 26 + 132 * out3(z), 17 * (1 - z) + 2, 1.7 * s * (1 - z) ** 1.2, t, HEX, FL, 4)
        flare(L, 0, -92, 190, 1.4 * hit, HEX, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -80), HEX, 1.6)
        yield B, L


T2 = 1.4
HORN = curve([(9, -54), (18, -57), (24, -65), (23, -76), (15, -83)], 34)


def mantle(kind):
    """on a monster: two horns of violet fire over the shoulders and a ring at the feet. Origin = its feet"""
    def fn(ts, px=1.5):
        r = random.Random(4)
        mo = [(r.uniform(-34, 34), r.random(), r.uniform(40, 84), r.uniform(.35, .95), r.uniform(0, 6)) for _ in range(18)]
        for t in ts:
            B, L = HD(150, 160, 75, 126, px), HD(150, 160, 75, 126, px)
            ph = t / T2
            e = smooth(clamp(t / .30)) if kind == 'on' else 1 - smooth(clamp(t / .36)) if kind == 'off' else 1.0
            burst = math.exp(-t / .10) if kind == 'on' else 0
            rho, th = np.hypot(B.X, (B.Y - 1) / FL), np.arctan2((B.Y - 1) / FL, B.X) / TAU
            n = sample('ridge', th * 3 + ph, rho / 170, 4)
            B.cover(np.exp(-(rho / 36) ** 4) * .30 * e, NIGHT)
            B.add(heat((np.exp(-((rho - 36) / 1.5) ** 2) * (.30 + .9 * n) + np.exp(-((rho - 30) / .9) ** 2) * .35 + np.exp(-(rho / 34) ** 2) * (.10 + .3 * n)) * e, HEX))
            plume(B, 0, -20, 74, 22, 24, 0, ph, .55 * e, *SOOT, HEX, .30, 5, 1, .55, .04, 55)
            for sd in (-1, 1):
                k = np.linspace(0, 1, 34)
                p = HORN * np.array([sd, 1], np.float32) + np.stack([1.5 * np.sin(k * 4 - TAU * ph + sd) * k, 1.0 * np.sin(k * 3 - TAU * ph) * k], 1)
                m = max(5, int(34 * (.2 + .8 * e)))
                w = 5.4 * (1 - k) ** .72 * np.clip(k / .10, .35, 1) + .15
                ok, u, d = B.path(p[:m], 14)
                ww = np.interp(u, np.linspace(0, 1, m), w[:m]).astype(np.float32) + 1e-3
                lk = sample('ridge', u * .7 - ph, d / 36 + sd * .2, 5)
                v = np.abs(d + 2.2 * (lk - .4)) / ww
                a = np.clip((1.05 - v) * ww * B.k * .5 + .3, 0, 1) * ok * min(1, e * 1.5)
                B.cover(a * .85, NIGHT + PLUM * .35)
                B.add(heat(a * (.42 + .75 * np.exp(-(v / .45) ** 2) * (1 - .5 * u) + .9 * np.exp(-((v - .85) / .16) ** 2)) * (.6 + .7 * lk + burst), HEX))
                B.add(heat(np.exp(-np.maximum(np.abs(d) - ww, 0) / 3.6) * ok * (.18 + .6 * burst) * e, HEX))
            it = []
            for x, b, h, w, s in mo:
                q = (b + ph) % 1
                it.append((x + 4 * math.sin(q * 6 + s), 2 - h * q, x + 4 * math.sin(q * 6.3 + s), -0.6 - h * q, w, math.sin(math.pi * q) * e))
            sparks(L, it, HEX, 1.4)
            if kind == 'on':
                z = clamp(t / .36)
                shock(L, 0, 1, 12 + 42 * out3(z), 9 * (1 - z) + 1.6, 1.4 * (1 - z) ** 1.2, t, HEX, FL, 5)
                flare(L, 0, -62, 80, 1.1 * burst, HEX, (0, math.pi / 2))
            yield B, L
    return fn


JOBS = {
    'shaman-nails': T.job(nails, 1.8, 20),
    'shaman-pin': T.job(pinned('on'), .55, 30),
    'shaman-pinned': T.job(pinned('hold'), T1, 15),
    'shaman-free': T.job(pinned('off'), .5, 24),
    'shaman-chant': T.job(chant, 2.0, 18),
    'shaman-chorus': T.job(chorus, .9, 24),
    'shaman-mantle-on': T.job(mantle('on'), .35, 24),
    'shaman-mantle': T.job(mantle('hold'), T2, 15),
    'shaman-mantle-off': T.job(mantle('off'), .4, 24),
}
