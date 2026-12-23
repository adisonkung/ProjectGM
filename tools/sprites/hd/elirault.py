"""Elira Ultimate Hearthlight Sanctuary — a chapel of light: ribs of gold grow out of the grass round everybody and close over them, a star
takes fire where they meet, and its light runs down through panes of stained glass, blue as morning at the top and clear where people stand.
When it is over the star lifts off and the gold and the glass go up after it. (draft)"""
import math
import random

import numpy as np

import kit
from elira1 import AMBER, CREAM, DAWN, GOLD, PALE, RUST, SKYB
from kit import TAU, Spray, arc, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, tube
from sketch import candle, part

F = 1 / 30
FLAT = .40
R, H = 206, 196                                                              # half the width on the ground, height of the crown
LOOP = 2.6                                                                   # twice in what the opening leaves of six seconds
BOX = (520, 400, 260, 292)
AZURE, ROSEG = hexc('2f86e8'), hexc('ff9ab0')
MORN = [(0, AZURE * 0), (.12, AZURE * .45), (.4, AZURE * .8 + SKYB * .2), (.8, SKYB * 1.5), (1.4, SKYB * 1.4 + PALE * 1.4), (2.6, PALE * 5), (4, PALE * 9)]
BRASS = hexc('c98a2c')
N = 10


class HD(kit.HD):
    burn = (.10, .10, .10)


def prof(h):
    """half the width at height h 0..1: a dome that stands a little upright before it closes"""
    return np.interp(h, [0, .12, .26, .40, .54, .67, .79, .89, .96, 1.0], [1, 1.005, .985, .935, .845, .72, .56, .385, .22, .06])


def rib(a, top=1.0, n=60):
    h = np.linspace(0, 1, n) * top
    r = R * prof(h)
    return np.stack([math.cos(a) * r, math.sin(a) * r * FLAT - h * H], 1), h


def band(h, lo, hi, n=150):
    a = np.linspace(lo, hi, n)
    r = R * float(prof(h))
    return np.stack([np.cos(a) * r, np.sin(a) * r * FLAT - h * H], 1), a


def gold(L, pts, w, e, seed, alpha=1.0, fire=(0, -H + 26), hot=None):
    """a bar of brass with the light of the flame on it"""
    with part(L, pts, 6) as C:
        q = C and tube(C, pts, w, BRASS * 1.05, GOLD * 1.15, fire, AMBER * .9 + CREAM * .5, seed, .0, .9, None, alpha)
        if q:
            u, v, a = q
            C.add(heat(a * (np.exp(-((v + .30) / .24) ** 2) * .55 + .10 + (0 if hot is None else hot(u))) * e, DAWN))


def filigree(L, h0, h1, front, e, t, alpha):
    """tracery between two bands: pointed arches from rib to rib"""
    for i in range(N):
        a0, a1 = TAU * i / N, TAU * (i + 1) / N
        am = (a0 + a1) / 2
        if (math.sin(am) > 0) != front:
            continue
        for s, e0 in ((a0, a1), (a1, a0)):
            k = np.linspace(0, 1, 18)
            a = s + (am - s) * np.sin(k * math.pi / 2)
            h = h0 + (h1 - h0) * (1 - np.cos(k * math.pi / 2))
            r = R * prof(h)
            p = np.stack([np.cos(a) * r, np.sin(a) * r * FLAT - h * H], 1)
            gold(L, p, np.full(18, 1.15), e * .8, i, alpha)


def panes(L, e, t, front, top=1.0, gone=0.0):
    """stained glass: small panes in lead up where the ribs meet, bigger and clearer on the way down, none where people stand"""
    h = np.clip(-L.Y / H, 0, 1)
    w = R * prof(h).astype(np.float32)
    x = np.clip(L.X / w, -1, 1)
    q = np.abs(L.X) / w
    inside = np.clip((w - np.abs(L.X)) / 2, 0, 1) * (L.Y < R * FLAT * np.sqrt(np.clip(1 - (L.X / R) ** 2, 0, 1)) * (1 if front else -1)) * (h < top)
    if gone > 0:
        inside = inside * sstep(gone * 1.4 - .3, gone * 1.4, 1 - h + .5 * (sample('fine', L.X / 160, L.Y / 160, 5) - .5))
    a = np.arccos(x) * N / TAU + (N / 2 if front else 0)                      # which bay between two ribs, and where in it
    v = 4.2 * (h - .30) + 1.6 * h ** 2
    c1, c2 = a * 2 + v, a * 2 - v
    f1, f2 = np.mod(c1, 1), np.mod(c2, 1)
    d = np.minimum(np.minimum(f1, 1 - f1), np.minimum(f2, 1 - f2)) * w * TAU / N / 2.4 * np.sqrt(np.clip(1 - x * x, .05, 1))
    who = np.mod(np.sin(np.floor(c1) * 12.9898 + np.floor(c2) * 78.233) * 43758.5453, 1)
    deep = sstep(.34, .78, h)                                                 # how much glass there is
    lead = np.exp(-(d / .75) ** 2)
    blink = .5 + .5 * np.sin(TAU * (t / LOOP + who * 7))
    col = np.where((who > .80)[..., None], CREAM * .60 + GOLD * .35, np.where((who < .10)[..., None], ROSEG * .55 + CREAM * .30, AZURE * (.30 + .55 * who)[..., None] + SKYB * (.16 + .40 * who)[..., None]))
    m = inside * deep * min(1, e)
    k = .42 if front else .66
    L.cover(m * k * (1 - lead), col)
    L.cover(m * lead * (.55 if front else .85), BRASS * .55)
    glow = m * ((.10 + .30 * who * h + .34 * blink * (who > .72)) * (1 - lead) + lead * .30) * (.7 if front else 1)
    L.add(heat(glow * e, MORN))
    L.add(heat(m * lead * .30 * e, DAWN))
    L.add(heat(inside * q ** 10 * .55 * e, MORN))
    if not front:                                                             # the light it lets fall
        n = sample('cloud', L.X / 150, L.Y / 400, 3)
        L.add(heat(inside * (1 - deep) * (.10 + .16 * n) * np.clip(1.2 - q, 0, 1) * e, DAWN))


def halo(B, L, t, e, alpha=1.0, r=1.11):
    """two ribbons of light that keep walking round the place, one of gold and one of morning"""
    for C, front in ((B, False), (L, True)):
        side = np.clip(C.Y * (1 if front else -1) + .5, 0, 1)
        for i, (st, body) in enumerate(((DAWN, (AMBER * .30, GOLD * .9)), (MORN, (AZURE * .55, SKYB * .8)))):
            arc(C, 0, 0, R * r, TAU * t / LOOP + math.pi * i, 2.9, 34, 2.6 * e * alpha, 0, st, body, 3 + i, FLAT, 1, 1.0, 3.2, .85 * alpha, side=side)


def floor(L, r, t, e, alpha):
    """the light on the ground: a sun with the bars of the lantern in it"""
    X, Y = L.X, L.Y / FLAT
    rho, th = np.hypot(X, Y), np.arctan2(Y, X)
    m = np.clip((r - rho) / 6, 0, 1) * alpha
    bars = np.exp(-(np.abs(np.mod(th * N / TAU, 1) - .5) - .0) ** 2 / .0016) * sstep(.12, .5, rho / R)
    ring = sum(np.exp(-((rho - R * k) / w) ** 2) * g for k, w, g in ((.34, 1.6, .9), (.62, 1.3, .6), (.655, .9, .5)))
    petal = np.abs(np.sin(th * N / 2)) * 36 + 70
    rose = np.exp(-((rho - petal) / 1.8) ** 2) * .8
    n = sample('cloud', X / 200, Y / 200, 4)
    L.cover(m * (.10 + .20 * np.exp(-(rho / (R * .55)) ** 2) + .10 * n), CREAM * .74 + GOLD * .30)
    L.add(heat((np.exp(-(rho / (R * .75)) ** 2) * .24 + (ring + rose) * .55 + bars * .13) * m * e, DAWN))


_r = random.Random(4)
MOTE = [(_r.uniform(-1, 1), _r.uniform(-.85, .85), _r.random(), _r.randint(1, 2), _r.uniform(.8, 1.9), _r.uniform(0, TAU), _r.uniform(4, 13)) for _ in range(90)]


def motes(B, L, t, e, up=0.0):
    """warm snow going up; every one rises a whole number of times in the loop"""
    for x, y, ph, n, s, q, sw in MOTE:
        z = (ph + n * t / LOOP) % 1
        C = L if y > 0 else B
        X, Y = x * R * .86 * (1 - .5 * z) + sw * math.sin(TAU * z * 1.0 + q), y * R * FLAT * .9 - 178 * z - up
        C.add(heat(np.exp(-(((C.X - X) ** 2 + (C.Y - Y) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .7 * e, DAWN))


def star(L, x, y, r, e, t):
    """a star of cut gold with eight points"""
    for ln, w, a0 in ((.52, .15, math.pi / 4), (1.0, .17, 0)):
        for i in range(4):
            a = a0 + i * math.pi / 2
            l2 = ln * r * (1.25 if a0 == 0 and i % 2 else 1)
            tip = (x + math.cos(a) * l2, y + math.sin(a) * l2)
            for s in (-1, 1):
                b = a + s * math.pi / 4
                f = (math.cos(b) * -.42 + math.sin(b) * -.80) * .5 + .5
                L.cover(L.poly([(x, y), tip, (x + math.cos(b) * w * r, y + math.sin(b) * w * r)]), GOLD * (.25 + .75 * f) + CREAM * (.75 * f ** 2) + BRASS * .16)
    L.add(heat(np.exp(-(((L.X - x) / (r * .30)) ** 2 + ((L.Y - y) / (r * .34)) ** 2)) * (1.1 + .15 * math.sin(TAU * t / LOOP * 2)) * e, DAWN))


def crown(L, y, t, e, alpha=1.0, fire=1.0):
    """where the ribs meet: a ring, and the star that burns over it"""
    if fire > 0:
        Y = y - 20
        L.add((np.exp(-((L.X / 104) ** 2 + ((L.Y - Y) / 84) ** 2)) * .26 * fire)[..., None] * GOLD)
        rays(L, 0, Y, 104, .55 * fire, 0, DAWN, 4, inner=.30)
        star(L, 0, Y, 31 * min(1, fire), min(1.4, fire), t)
        flare(L, 0, Y, 118, .75 * fire, DAWN, (0, math.pi / 2))
    if alpha > .02:
        for h, w in ((.985, 2.4), (.94, 1.5)):
            p, _ = band(h, 0, TAU)
            gold(L, p + (0, y + H), np.full(len(p), w), e, 3, alpha)


def lamps(L, front, t, e, grow=1.0):
    """a small flame at the foot of every rib"""
    for i in range(N):
        a = TAU * i / N + 1e-4
        if (math.sin(a) > 0) == front:
            x, y = math.cos(a) * R, math.sin(a) * R * FLAT
            candle(L, x, y - 7, 18 * grow, .62 * e, t, DAWN, i, RUST, LOOP)
            L.add((np.exp(-(((L.X - x) / 22) ** 2 + ((L.Y - y) / 9) ** 2)) * .22 * e)[..., None] * GOLD)


def lantern(B, L, t, e=1.0, top=1.0, fl=1.0, alpha=1.0, fire=1.0, glass=1.0, gone=0.0):
    floor(B, R * fl, t, e, alpha)
    panes(B, e * glass, t, False, 1 if gone else top, gone)
    for C, front in ((B, False), (L, True)):
        k = .8 if front else 1
        lo, hi = (0, math.pi) if front else (math.pi, TAU)
        for h, w in ((0, 2.9),) + (((.80, 1.4), (.835, .9)) if front else ((.045, 1.3), (.62, 1.5), (.66, 1.0))):   # nothing across the faces of those inside
            if h < top:
                p, a = band(h, lo, hi)
                gold(C, p, np.full(len(p), w * (.85 if front else 1)), e * k, int(h * 50), alpha)
        if front and glass > 0:
            panes(C, e * glass, t, True, 1 if gone else top, gone)
        if top > .7:
            filigree(C, *((.80, .66) if front else (.62, .46)), front, e * k, t, alpha * (.9 if front else 1))
        if top > .2 and not front:
            filigree(C, .045, .115, front, e * k, t, alpha)
        for i in range(N):
            a = TAU * i / N + 1e-4
            if (math.sin(a) > 0) == front:
                p, h = rib(a, top)
                if front:                                                     # thin and hardly there where people stand behind them
                    for lo_, hi_, g in ((0, 22, .42), (21, 32, .70), (31, 60, 1.0)):
                        if hi_ - lo_ > 2:
                            gold(C, p[lo_:hi_], (2.1 - .9 * h[lo_:hi_]), e * k * g, i, alpha * g)
                else:
                    gold(C, p, 2.7 - 1.3 * h, e * k, i, alpha)
        lamps(C, front, t, e * alpha * sstep(0, .1, top))
    if top >= .99:
        crown(L, -H, t, e, alpha, fire)


def rise(ts, px=1.25):
    """origin = the middle of the sanctuary on the ground, t = 0 as it opens; shut at .52, whole at .8"""
    sp = Spray(120, 5, (60, 330), (.25, .6), a=(0, TAU), born=(.52, .56), grav=120, flat=.8, spread=(10, 8))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        top = out3(clamp((t - .04) / .48)) if t < .52 else 1
        snap = math.exp(-((t - .54) / .06) ** 2)
        lantern(B, L, t - .8, 1 + 1.2 * snap + .5 * (t < .52), top, out3(clamp(t / .30)), 1, smooth(clamp((t - .50) / .10)) * (1 + 1.4 * snap), clamp((t - .3) / .3))
        halo(B, L, t - .8, 1 + snap, smooth(prog(t, .30, .62)))
        z = clamp(t / .45)
        shock(B, 0, 0, 20 + (R + 14) * out3(z), 20 * (1 - z) + 2, 1.5 * (1 - z) ** 1.3, t, DAWN, FLAT, 3)
        if t < .52:                                                           # the light runs up inside the ribs
            for i in range(N):
                a = TAU * i / N + 1e-4
                C = L if math.sin(a) > 0 else B
                p, _ = rib(a, top)
                C.add(heat(np.exp(-(((C.X - p[-1, 0]) ** 2 + (C.Y - p[-1, 1]) ** 2) / 26)) * 2.4, DAWN))
        rays(L, 0, -H + 22, 260, 1.3 * snap, t, DAWN, 6, inner=.1)
        flare(L, 0, -H + 22, 240, 1.7 * snap, DAWN, (0, math.pi / 2))
        if t > .54:                                                           # and falls over everybody
            z = clamp((t - .54) / .26)
            y = -H + (H + 30) * z
            B.add(heat(np.exp(-((B.Y - y) / 14) ** 2) * np.clip(1 - np.abs(B.X) / (R * prof(np.clip(-B.Y / H, 0, 1))), 0, 1) ** .4 * .9 * (1 - z), DAWN))
        sparks(L, sp.at(t, 0, -H + 22), DAWN, 1.9)
        motes(B, L, t - .8, clamp((t - .3) / .5))
        yield B, L


def hold(ts, px=1.25):
    """as long as the field lies there. Loops"""
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        lantern(B, L, t, 1 + .06 * math.sin(TAU * t / LOOP * 2))
        halo(B, L, t, 1)
        motes(B, L, t, 1)
        yield B, L


def leave(ts, px=1.25):
    """the flame lifts off; the gold turns to sparks from the crown down"""
    r = random.Random(9)
    dust = []
    for i in range(N):
        a = TAU * i / N + 1e-4
        p, h = rib(a)
        for _ in range(26):
            k = r.randrange(len(p))
            dust.append((p[k, 0], p[k, 1], .02 + .34 * (1 - h[k]) * r.uniform(.8, 1.1), r.uniform(24, 90), r.uniform(-18, 18), r.uniform(.3, .55), r.uniform(.8, 2.0), math.sin(a) > 0))
    for t in ts:
        B, L = HD(*BOX, px), HD(*BOX, px)
        a = 1 - smooth(prog(t, .18, .55))
        gone = clamp(t / .42)
        lantern(B, L, t, 1 + .8 * math.exp(-t / .1), 1 if t < .03 else max(.01, 1 - gone * 1.02), 1, a, 0, 1, gone + 1e-3)
        up = 150 * (t / .8) ** 1.7
        e = 1 - smooth(prog(t, .5, .8))
        halo(B, L, t, 1, 1 - smooth(prog(t, .05, .45)), 1.11 + .1 * smooth(t / .5))
        crown(L, -H - up * .55, t, e, 1 - smooth(prog(t, .10, .34)), (1 + .6 * math.exp(-t / .1)) * e)
        for x, y, b, v, w, lf, s, front in dust:
            z = (t - b) / lf
            if 0 < z < 1:
                C = L if front else B
                C.add(heat(np.exp(-(((C.X - x - w * z) ** 2 + (C.Y - y + v * z) ** 2) / s ** 2)) * 2.0 * (1 - z) ** .7 * min(1, z * 8), DAWN))
        motes(B, L, t, 1 - t / .8, 50 * t)
        yield B, L


def gather(ts, px=1.5):
    """origin = her feet, t = 0 at CHARGE_START: a ring of small flames wakes round her, what they give goes up as one light at .42"""
    r = random.Random(3)
    mot = [(r.uniform(0, TAU), r.uniform(26, 64), r.uniform(0, .30), r.uniform(.2, .34), r.uniform(.8, 1.8), r.uniform(-10, 60)) for _ in range(60)]
    for t in ts:
        L = HD(200, 300, 100, 240, px)
        out = 1 - smooth(prog(t, .46, .70))
        k = smooth(clamp(t / .30))
        rho = np.hypot(L.X, L.Y / .36)
        L.add(heat((np.exp(-(rho / 46) ** 2) * .34 * k + np.exp(-((rho - 52) / 1.6) ** 2) * .8 * k * (.5 + .7 * sample('ridge', np.arctan2(L.Y, L.X) / TAU * 2, rho / 200, 4))) * out, DAWN))
        go = clamp((t - .40) / .24)
        y = -96 - 20 * k - 150 * go ** 1.6
        for i in sorted(range(9), key=lambda i: math.sin(TAU * i / 9 + .3)):
            a = TAU * i / 9 + .3
            q = out3(clamp((t - .025 * i) / .12)) * out
            candle(L, math.cos(a) * 52, math.sin(a) * 52 * .36, 20 * q + 3, .7 * q, t, DAWN, i, RUST)
        e = k * (1 - smooth(prog(t, .55, .68)))
        for i in range(2):                                                    # their light winds up to it
            v = np.linspace(0, 1, 44)
            a = v * TAU * 1.3 + i * math.pi + t * 6
            top = clamp(t / .34)
            p = np.stack([np.cos(a) * 46 * (1 - v) ** .8, -v * 112 * top + np.sin(a) * 15 * (1 - v)], 1)
            m = L.streaks([(*p[j], *p[j + 1], 1.6 * (1 - .5 * v[j]), (.35 + .5 * (math.sin(a[j]) > 0)) * out * math.sin(math.pi * min(1, v[j] + .06))) for j in range(43)])
            L.add(heat(m * 1.1 + L.blur(m, 2.2) * .8, DAWN))
        candle(L, 0, y + 16, 40 * (.3 + .7 * k), 1.5 * e, t, DAWN, 2, RUST)
        L.add(heat(np.exp(-(((L.X) / 15) ** 2 + ((L.Y - y) / 17) ** 2)) * .8 * e, DAWN))
        flare(L, 0, y, 100, (.6 * k + 1.3 * math.exp(-((t - .42) / .05) ** 2)) * e, DAWN, (0, math.pi / 2))
        if go > 0:
            L.add(heat(np.exp(-(L.X / 2.4) ** 2) * (L.Y > y) * np.exp(-np.maximum(L.Y - y, 0) / 60) * 1.0 * e, DAWN))
        for a, R2, b, lf, s, dy in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                q = R2 * (1 - z) ** 1.2
                L.add(heat(np.exp(-(((L.X - math.cos(a + z * 2) * q) ** 2 + (L.Y + 104 - dy * (1 - z) - math.sin(a + z * 2) * q * .7) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .6, DAWN))
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'elira-ult-gather': dict(fn=gather, ts=S(0, 21 * F), ms=1000 / 30),
    'elira-ult-rise': dict(fn=rise, ts=S(0, .8), ms=1000 / 30, split=True),
    'elira-ult-hold': dict(fn=hold, ts=[LOOP * i / 36 for i in range(36)], ms=LOOP / 36 * 1000, split=True),
    'elira-ult-leave': dict(fn=leave, ts=S(0, 24 * F), ms=1000 / 30, split=True),
}
