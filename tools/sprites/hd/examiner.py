"""Spirit Examiner, Training Grounds. Training Chant — a scroll of light unrolls round him and writes itself while he sings; when the last line is
written the seal over his rod blazes up, the scroll flies apart and every monster gets a strip of it round the waist, with wind at its heels."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

FL = .34
AZURE, DEEP, GOLD, PALE, INK, PAPER = hexc('38b6ff'), hexc('0b2f78'), hexc('ffce62'), hexc('f6fcff'), hexc('061330'), hexc('f6dfae')
SKY = [(0, AZURE * 0), (.10, DEEP * .7), (.32, DEEP * .5 + AZURE * .25), (.70, AZURE * 1.15), (1.2, AZURE * 1.5 + PALE * .8), (1.9, PALE * 3), (3.2, PALE * 7)]
GILT = [(0, GOLD * 0), (.12, hexc('6a3c08') * .7), (.36, GOLD * .5), (.75, GOLD * 1.3), (1.3, GOLD * 2.1 + PALE * .6), (2.1, PALE * 4), (3.2, PALE * 7)]


class HD(kit.HD):
    burn = (.10, .12, .14)


_G = None


def script():
    """36 letters of no language, one row: 0..1"""
    global _G
    if _G is None:
        import cv2
        r = random.Random(11)
        n, c = 36, 48
        m = np.zeros((c, n * c), np.uint8)
        for i in range(n):
            x0 = i * c + 9
            pts = [(x0 + r.choice((0, 14, 28)), 8 + r.choice((0, 10, 20, 31))) for _ in range(5)]
            for a, b in zip(pts, pts[1:]):
                if r.random() < .3:
                    cv2.ellipse(m, ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2), (9, 8), 0, r.choice((0, 90, 180)), r.choice((230, 300, 360)), 255, 3, cv2.LINE_AA)
                else:
                    cv2.line(m, a, b, 255, 4, cv2.LINE_AA)
            cv2.circle(m, (x0 + r.choice((0, 14, 28)), r.choice((6, 42))), 3, 255, -1, cv2.LINE_AA)
        _G = m.astype(np.float32) / 255
    return _G


def scroll(A, near, cy, R, h, turn, written, e, light=0.0, letters=36, wave=2.0, ph=0.0, open_=1.0, torn=0.0, flat=FL, body=.92):
    """the near or the far half of a band of parchment standing round him. written: how much of it has letters, open_: how much is unrolled"""
    import cv2
    if e <= .02 or open_ <= .01:
        return
    sl = window(A, (-R - 6, cy - R * flat - h - 6), (R + 6, cy + R * flat + h + 6))
    if sl is None:
        return
    X, Y = A.X[sl], A.Y[sl]
    q = np.clip(X / R, -1, 1)
    si = np.sqrt(np.clip(1 - q * q, 0, 1)) * (1 if near else -1)
    th = np.arctan2(si, q) / TAU % 1
    up = wave * np.sin(TAU * (th * 2 + ph)) + wave * .5 * np.sin(TAU * (th * 3 - ph))
    v = (Y - cy - R * si * flat - up) / h                                       # -.5 .. .5 across the band
    u = (th - turn) % 1                                                        # along the scroll
    px = 1 / (h * A.k)
    m = np.clip((.5 - np.abs(v)) / px * .8 + .5, 0, 1) * np.clip((R - np.abs(X)) * A.k * .8 + .5, 0, 1)
    m = m * sstep(open_ + .004, open_ - .004, u)
    if torn:
        m = m * sstep(torn * 1.2 - .1, torn * 1.2 + .05, sample('fine', u * 3, v * .3 + .4, 5))
    face = np.abs(si) ** .6                                                    # the band turns away at the sides
    G = script()
    gx, gy = (u * letters % 36) * 48, np.clip((v / .60 + .5), 0, .999) * 47
    g = cv2.remap(G, gx.astype(np.float32), gy.astype(np.float32), cv2.INTER_LINEAR) * (np.abs(v) < .30) * sstep(written + .002, written - .002, u) * (open_ > u)
    if not near:                                                               # from behind the letters shine through, reversed
        g = g * .55
    lam = (.40 + .60 * face) * (1.0 if near else .52) * (.86 + .28 * sample('cloud', u * 3, v * .4, 6))
    cover(A, sl, m * body * e, (PAPER * .74 * lam[..., None] + hexc('7a5a2a') * (.16 * (1 - face))[..., None]) * (1 - .55 * g)[..., None])
    rim = np.exp(-((np.abs(v) - .455) / .030) ** 2) + .6 * np.exp(-((np.abs(v) - .375) / .016) ** 2)
    fresh = np.exp(-np.maximum(written - u, 0) / .05) * (u < written)
    A.light[sl] += heat(m * rim * (.55 + .8 * light) * e * lam, GILT)
    A.light[sl] += heat(m * g * (.72 + 1.5 * fresh + 1.3 * light) * e, SKY)
    A.light[sl] += heat(m * (.02 + .20 * light) * e, SKY)
    if open_ < .995:                                                           # the rolled end
        a = TAU * ((open_ + turn) % 1)
        if (math.sin(a) > 0) == near:
            x, y = math.cos(a) * R, cy + math.sin(a) * R * flat + wave * math.sin(TAU * (a / TAU * 2 + ph))
            w = 4.2
            r = np.abs(A.X - x) / w
            k = np.clip((h * .60 - np.abs(A.Y - y)) * A.k * .8 + .5, 0, 1) * np.clip((1 - r) * w * A.k * .8 + .5, 0, 1) * e
            z = np.sqrt(np.clip(1 - r * r, 0, 1))
            A.cover(k, PAPER * (.18 + .62 * z)[..., None] * (.8 + .2 * np.sin(r * 9))[..., None])
            A.add(heat(k * np.exp(-((np.abs(A.Y - y) - h * .56) / 1.2) ** 2) * .9 + np.exp(-(np.hypot((A.X - x) / 9, (A.Y - y) / h) / .8) ** 2) * .28 * e, GILT))


def seal(L, x, y, s, turn, e, light=0.0):
    """the head of his rod, large: a blue diamond in a frame of gold with four points"""
    if e <= .02 or s < 2:
        return
    sl = window(L, (x - s * 2.2, y - s * 2.4), (x + s * 2.2, y + s * 2.4))
    if sl is None:
        return
    sq = .30 + .70 * abs(math.cos(turn))
    X, Y = (L.X[sl] - x) / (s * sq), (L.Y[sl] - y) / s
    d = np.abs(X) * 1.30 + np.abs(Y) * .86                                       # a tall diamond
    k = s * L.k
    gem = np.clip((.62 - d) * k * .6 + .5, 0, 1) * e
    f = np.where(X < 0, np.where(Y < 0, 1.0, .55), np.where(Y < 0, .72, .34))
    n = sample('ridge', X * .22 + .3, Y * .22, 5)
    cover(L, sl, gem * .94, DEEP * .5 + AZURE * (.62 * f + .20 * n)[..., None])
    L.light[sl] += heat(gem * (.18 + .55 * n ** 2 + .8 * f * np.exp(-((d - .30) / .10) ** 2) + np.exp(-((np.minimum(np.abs(X), np.abs(Y))) * s / .8) ** 2) * .7) * (1 + 1.5 * light), SKY)
    fr = np.exp(-((d - .80) / .085) ** 4) * e
    tips = np.maximum(np.exp(-(X / .07) ** 2) * np.clip(1.75 - np.abs(Y), 0, 1) * (np.abs(Y) > .95), np.exp(-(Y / .06) ** 2) * np.clip(1.35 - np.abs(X), 0, 1) * (np.abs(X) > .62)) * e
    m = np.clip(fr + tips * 1.6, 0, 1)
    lit = np.clip(.62 - .45 * X - .40 * Y, .12, 1.3)
    cover(L, sl, m, hexc('5a340a') * .5 + GOLD * (.62 * lit ** 1.5)[..., None])
    L.light[sl] += heat(m * (.10 + .55 * np.clip(lit - .8, 0, 1) + .8 * light), GILT)
    L.light[sl] += heat(np.exp(-(np.hypot(X * sq, Y) / 1.05) ** 2) * (.22 + .8 * light) * e, SKY)


def floor(B, R, e, t, light=0.0):
    rho, th = np.hypot(B.X, (B.Y - 2) / FL), np.arctan2((B.Y - 2) / FL, B.X) / TAU
    tick = np.exp(-(((th * 48 + t) % 1 - .5) / .16) ** 2)
    big = np.exp(-(((th * 8 - t * .25) % 1 - .5) / .05) ** 2)
    B.add(heat((np.exp(-((rho - R) / 1.4) ** 2) * .9 + np.exp(-((rho - R * .84) / 2.6) ** 2) * tick * .8 + np.exp(-((rho - R * .66) / .9) ** 2) * .45) * e * (1 + light), GILT))
    B.add(heat((np.exp(-(rho / (R * .8)) ** 2) * (.16 + .3 * light) + np.exp(-((rho - R * .75) / (R * .10)) ** 2) * big * .7) * e, SKY))


# ------------------------------------------------------------------ the chant: 2 s
def tip(t):
    u = smooth(prog(t, .30, .62))
    return 27 + 3 * u, -72 - 20 * u


def chant(ts, px=1.5):
    """origin = his feet: the scroll is unrolled by .7 s, the last letter is written at 1.8"""
    r = random.Random(3)
    ch = [(r.uniform(0, TAU), r.uniform(.3, 1.7), r.uniform(.4, .7), r.uniform(.4, 1.0), r.uniform(-8, 8)) for _ in range(70)]
    for t in ts:
        B, L = HD(260, 260, 130, 208, px), HD(260, 260, 130, 208, px)
        k = smooth(clamp(t / 1.7))
        op = smooth(clamp((t - .06) / .68))
        wr = clamp((t - .28) / 1.52)
        floor(B, 70 * out3(clamp(t / .4)), clamp(t * 5), t * 2, .5 * k)
        turn = .10 - t * .11
        x, y = tip(t)
        last = smooth(prog(t, 1.76, 1.98))
        cy = -42 + 1.5 * math.sin(t * 3)
        for A, near in ((B, False), (L, True)):
            scroll(A, near, cy, 64, 21, turn, wr, 1, .12 * k + .8 * last, 36, 2.0, t * .5, op)
        a = TAU * ((wr + turn) % 1)                                             # the pen: a point of light that runs ahead
        if .28 < t < 1.82:
            px_, py_ = math.cos(a) * 64, cy + math.sin(a) * 64 * FL
            A = L if math.sin(a) > 0 else B
            A.add(heat(np.exp(-(np.hypot(A.X - px_, A.Y - py_) / 3.0) ** 2) * 1.8, SKY))
            flare(A, px_, py_, 40, 1.0, SKY, (0, math.pi / 2))
            m = L.streaks([(x, y, px_, py_, .7, .55)])
            L.add(heat(m * .7 + L.blur(m, 1.6) * .4, SKY))
        g = smooth(clamp((t - .35) / 1.2))
        seal(L, x - 16 * 0, y - 34, 4 + 17 * g, t * 1.9, min(1, g * 4), .20 * k + .9 * last)
        L.add(heat(np.exp(-(np.hypot(L.X - x, L.Y - y) / 5) ** 2) * (.5 + .6 * k) * clamp(t * 4), SKY))
        it = []
        for a0, b, lf, w, dy in ch:                                             # letters leave as sparks and rise into the seal
            z = (t - b) / lf
            if 0 < z < 1 and t > .3:
                x0, y0 = math.cos(a0) * 64, cy + math.sin(a0) * 64 * FL + dy
                f = lambda s: (x0 + (x - x0) * s ** 1.6, y0 + (y - 34 - y0) * s ** 1.3 - 14 * math.sin(math.pi * s))
                it.append((*f(max(0, z - .07)), *f(z), w, math.sin(math.pi * z)))
        sparks(L, it[::2], SKY, 1.5)
        sparks(L, it[1::2], GILT, 1.4)
        if last > .02:
            flare(L, x, y - 34, 120 * last, 1.0 * last, SKY, (0, math.pi / 2))
        yield B, L


def decree(ts, px=1.5):
    """origin = his feet, from the last letter on"""
    sp = Spray(90, 6, (90, 360), (.25, .65), size=(.25, .95), born=(0, .06), grav=10, flat=.7)
    x, y = 30, -92
    for t in ts:
        B, L = HD(360, 280, 180, 215, px), HD(360, 280, 180, 215, px)
        hit = math.exp(-t / .08)
        out = 1 - smooth(prog(t, .30, .80))
        go = out3(clamp(t / .50))
        floor(B, 70 + 70 * go, out, 4 + t * 2, 1.2 * hit)
        rays(B, x, y - 30, 160, 1.3 * hit + .25 * out, t * .4, SKY, 5, inner=.07, n=1.2)
        for A, near in ((B, False), (L, True)):                                # the scroll flies outward and comes apart into its letters
            scroll(A, near, -42 + 26 * go, 64 + 78 * go, 21 * (1 - .25 * go), -.12 - t * .25, 1, 1 - smooth(prog(t, .34, .62)), .9 * hit + .35, 36, 3, t, 1, smooth(prog(t, .10, .55)))
        for b, s, st in ((0, 1.0, GILT), (.08, .8, SKY), (.20, .5, SKY)):
            z = clamp((t - b) / .62)
            if 0 < z < 1:
                shock(L if b == 0 else B, 0, 2, 30 + 130 * out3(z), 14 * (1 - z) + 2, 1.6 * s * (1 - z) ** 1.2, t, st, FL, 4)
        seal(L, x, y - 34 - 6 * go, 21 + 9 * go, 3.8 + t * 1.2, out, 1.4 * hit + .3)
        flare(L, x, y - 34, 210, 1.5 * hit, SKY, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -44), GILT, 1.6)
        yield B, L


T0 = 1.5


def band(kind):
    """on a monster: a strip of the scroll turns round its waist, wind runs up from its heels. Origin = its feet"""
    def fn(ts, px=1.5):
        r = random.Random(6)
        wind = [(r.uniform(0, TAU), r.random(), r.uniform(20, 34), r.uniform(36, 80), r.uniform(.5, 1.1)) for _ in range(16)]
        sp = Spray(26, 4, (50, 180), (.2, .4), size=(.25, .8), grav=20, flat=.8)
        for t in ts:
            B, L = HD(130, 150, 65, 118, px), HD(130, 150, 65, 118, px)
            ph = t / T0
            e = smooth(clamp(t / .22)) if kind == 'on' else 1 - smooth(clamp(t / .34)) if kind == 'off' else 1.0
            op = out3(clamp((t - .04) / .28)) if kind == 'on' else 1
            hit = math.exp(-t / .10) if kind == 'on' else 0
            floor(B, 36, .75 * e, ph * 2, hit)
            for A, near in ((B, False), (L, True)):
                scroll(A, near, -27, 32 + (10 * (1 - e) if kind == 'off' else 0), 11, -ph / 2 if kind != 'on' else -ph / 2, 1, e, .10 + .9 * hit, 18, 1.2, ph, op, smooth(clamp(t / .3)) if kind == 'off' else 0, .36, .76)
            for a0, b, rr, h, w in wind:                                        # wind, winding up round the legs
                q = (b + ph) % 1
                it = [[], []]
                for j in range(4):
                    s0, s1 = max(0, q - .035 * j), max(0, q - .035 * (j + 1))
                    f = lambda s: (math.cos(a0 + 3.4 * s) * rr * (1 - .25 * s), math.sin(a0 + 3.4 * s) * rr * FL * (1 - .25 * s) - h * s)
                    it[int(math.sin(a0 + 3.4 * s0) > 0)].append((*f(s1), *f(s0), w, math.sin(math.pi * q) * e * (1 - j / 4)))
                sparks(B, it[0], SKY, 1.2)
                sparks(L, it[1], SKY, 1.5)
            if kind == 'on':
                z = clamp(t / .32)
                shock(L, 0, 1, 12 + 40 * out3(z), 8 * (1 - z) + 1.6, 1.3 * (1 - z) ** 1.2, t, GILT, FL, 5)
                flare(L, 0, -30, 80, 1.1 * hit, SKY, (0, math.pi / 2))
                sparks(L, sp.at(t, 0, -30), GILT, 1.5)
            yield B, L
    return fn


JOBS = {
    'examiner-scroll': T.job(chant, 2.0, 18),
    'examiner-decree': T.job(decree, .82, 24),
    'examiner-band-on': T.job(band('on'), .36, 24),
    'examiner-band': T.job(band('hold'), T0 * 2, 14),
    'examiner-band-off': T.job(band('off'), .36, 24),
}
