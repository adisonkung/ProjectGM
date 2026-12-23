"""Vaelric Ultimate Funeral of a Thousand Cuts — six mirrors of black glass stand up round him, a red shadow in each; they close and he
is gone. A coffin of the same glass shuts round the target, candles burn at its foot. Every phantom (kept as they are) leaves its cut
across the lid; when the last breath is over the whole coffin breaks. (draft)"""
import math
import random

import cv2
import numpy as np

import kit
from kit import TAU, Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks
from sketch import candle, lines, pane, part
from vaelric1 import clip_poly

INK, GORE, CRIM, ROSE, SILVER, PALE = hexc('08050a'), hexc('3c0410'), hexc('c30f28'), hexc('ff6a72'), hexc('b9b4c6'), hexc('fff2f2')
REQ = [(0, GORE * 0), (.12, GORE * 1.1), (.4, CRIM * .8), (.8, CRIM * 1.6), (1.4, CRIM * 2 + ROSE * 1.2), (2.6, PALE * 4.5), (4, PALE * 9)]
GLASS = [(0, SILVER * 0), (.2, SILVER * .12 + CRIM * .05), (.6, SILVER * .5 + ROSE * .2), (1.2, PALE * 1.6), (2.4, PALE * 5)]
F = 1 / 30
FLAT = .34
BEATS = (0, .18, .36, .58, .82, 1.05)                                        # the phantoms strike, after 1.92 s of the clip
BREAK = 2.01                                                                 # and he shuts his blade
H, W = 156, 47                                                               # the coffin: height, half its width at the shoulders
LID = np.array([(-.56, 0), (.56, 0), (1, .72), (.60, 1), (-.60, 1), (-1, .72)]) * (W, -H)


class HD(kit.HD):
    burn = (.13, .08, .09)


def figure():
    """his silhouette, for the mirrors"""
    from sheet import hero
    if not hasattr(figure, 'a'):
        figure.a = cv2.GaussianBlur(hero('hero-vaelric.png', 0, 0, 260, 170, 2)[..., 3].astype(np.float32) / 255, (0, 0), 1.2)
    return figure.a


def sheen(X, Y, seed, slide):
    q = X * .62 + Y * .5
    return np.exp(-((np.mod(q + slide, 74) - 20) / 5.5) ** 2) + .55 * np.exp(-((np.mod(q + slide, 74) - 33) / 1.8) ** 2)


def slab(L, p, e, seed, slide=0.0, body=.9, alpha=1.0, image=None, frame=0.0):
    """a pane of black glass, polygon p: dark, a cold band of reflection, a silver edge. image(X, Y) = red light inside; frame = width of its iron"""
    with part(L, p, 6) as C:
        if C is None:
            return
        sl, m = pane(C, p)
        if sl is None or min(m.shape) < 3:
            return
        X, Y = C.X[sl], C.Y[sl]
        n = sample('cloud', X / 110 + seed * .37, Y / 110, 3)
        a = m * body * alpha
        C.c[sl] = C.c[sl] * (1 - a[..., None]) + (INK * .9 + SILVER * (.03 * n)[..., None] + CRIM * (.03 * (1 - n))[..., None]) * a[..., None]
        C.a[sl] = C.a[sl] * (1 - a) + a
        C.light[sl] *= 1 - a[..., None]
        if image is not None:
            C.light[sl] += heat(m * image(X, Y) * alpha, REQ)
        C.light[sl] += heat(m * sheen(X, Y, seed, slide) * (.05 + .30 * n ** 2) * alpha * e, GLASS)
        q = np.asarray(p)
        it = []
        for i in range(len(q)):
            d = q[(i + 1) % len(q)] - q[i]
            g = (d[1] * .5 + -d[0] * -.85) / (np.hypot(*d) + 1e-6)
            it.append((*q[i], *q[(i + 1) % len(q)], .8 if frame else .7, alpha * (.16 + .75 * clamp(g))))
        if frame:
            mid = q.mean(0)
            f = C.streaks([(a, b, c, d, frame, 1) for a, b, c, d, _, _ in it])
            C.cover(f * alpha, INK * 1.6 + SILVER * (.05 + .10 * sample('fine', C.X / 50, C.Y / 50, seed))[..., None])
            for k, g in ((1 - .5 * frame / 40, .55), (1 + .45 * frame / 40, 1.0)):   # the light runs along both its rims
                lines(C, np.s_[0:C.H, 0:C.W], [(*(mid + (np.array([a, b]) - mid) * k), *(mid + (np.array([c, d]) - mid) * k), .7, w * g) for a, b, c, d, _, w in it], GLASS, 1.2 * e)
        else:
            lines(C, np.s_[0:C.H, 0:C.W], it, GLASS, 1.15 * e)


def lancet(cx, cy, w, h, face, grow=1.0):
    """a mirror with a pointed top standing at (cx, cy), turned by `face` about its own middle"""
    v = [(-1, 0), (1, 0), (1, .74), (.80, .87), (.44, .955), (0, 1), (-.44, .955), (-.80, .87), (-1, .74)]
    c, s = math.cos(face), math.sin(face)
    return np.array([(cx + x * w * c, cy + x * w * s * FLAT - y * h) for x, y in v]) + np.array([0, (1 - grow) * h])


SHUT = .72                                                                    # the mirrors meet (and he fades), from .8 s of the clip


def mirrors(ts, px=1.5):
    """origin = his feet, t = 0 at .8 s of the clip"""
    r = random.Random(7)
    bits = [(r.uniform(-16, 16), r.uniform(-88, -6), r.uniform(0, TAU), r.uniform(50, 230), r.uniform(-9, 9), r.uniform(3, 9), r.uniform(0, TAU), r.uniform(.22, .40), r.random() < .6) for _ in range(54)]
    sp = Spray(80, 5, (60, 320), (.2, .42), born=(SHUT, SHUT + .04), grav=60, flat=1, spread=(10, 40))
    fig = figure()
    for t in ts:
        B, L = HD(250, 240, 125, 192, px), HD(250, 240, 125, 192, px)
        k = smooth(clamp((t - .55) / (SHUT - .55)))
        out = 1 - smooth(prog(t, SHUT, SHUT + .06))
        R = 66 - 62 * k ** 1.5
        rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
        n = sample('ridge', th * 3 + t * .2, rho / 130 - t * .4, 5)
        g = clamp(t / .25) * (1 - smooth(prog(t, SHUT, SHUT + .3)))
        lim = 78 * (1 + .12 * (sample('cloud', th * 3, np.float32(.2), 5) - .5))
        B.cover(np.clip((lim - rho) / 16, 0, 1) * .72 * g, INK + GORE * .25)
        B.add(heat((rho < lim) * n ** 2.6 * np.clip(rho / 40, .2, 1) * 1.1 * g + np.exp(-((rho - lim + 6) / 4) ** 2) * n * g, REQ))
        if out > .01:
            for i in sorted(range(6), key=lambda i: math.sin(TAU * i / 6 + .35 + t * 1.6)):
                a = TAU * i / 6 + .35 + t * 1.6 + k * 1.4
                x, y = math.cos(a) * R, math.sin(a) * R * FLAT
                gr = out3(clamp((t - .035 * i) / .22))
                if gr <= .02:
                    continue
                C = L if y > 0 else B
                p = lancet(x, y, 19, 104, a + math.pi / 2, gr)
                lim_y = y + .5
                p = np.array(clip_poly(list(p), np.array([0, lim_y]), np.array([0, 1.])))
                if len(p) < 3:
                    continue
                fx = max(.18, abs(math.cos(a + math.pi / 2)))

                def image(X, Y, x=x, y=y, fx=fx, i=i):
                    u, v = ((X - x) / fx + 130) * 2, (Y - y - 4 + 155) * 2
                    m = cv2.remap(fig, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
                    w = sample('ridge', X / 90, Y / 80 + t * .9, i)
                    return (m * (.55 + .9 * w) + .10) * clamp((t - .15) / .2) * (1 + 1.2 * k)
                slab(C, p, (.8 + .5 * (y > 0)) * (1 + k), i, t * 60 + i * 30, .93 if y <= 0 else .80, out, image, 3.0)
        q = t - SHUT
        c = math.exp(-(q / .05) ** 2)
        flare(L, 0, -52, 170, 1.7 * c, REQ, (math.pi / 2, 0))
        rays(L, 0, -52, 100, 1.2 * c, t, REQ, 4, inner=.12)
        if q > 0:
            for x, y, a, v, w, s, ph, lf, front in bits:
                z = q / lf
                if z < 1:
                    C = L if front else B
                    X, Y = x + math.cos(a) * v * z * .34, y + math.sin(a) * v * z * .30 - 26 * z
                    th_ = ph + w * q
                    p = np.array([(math.cos(th_ + b) * s * f, math.sin(th_ + b) * s * f * (.35 + .65 * abs(math.cos(ph + 6 * q)))) for b, f in ((0, 1.1), (2.0, .8), (3.9, 1.0))]) + (X, Y)
                    slab(C, p, 1.2, ph, q * 200, .75, min(1, (1 - z) * 2))
            z = clamp(q / .3)
            shock(L, 0, 0, 8 + 80 * out3(z), 10 * (1 - z) + 1.5, 1.4 * (1 - z) ** 1.4, t, REQ, FLAT, 3)
        sparks(L, sp.at(t, 0, -50), REQ, 1.8)
        yield B, L


_r = random.Random(3)
CUT = []                                                                     # (middle of the cut, its angle)
for _i, _a in enumerate((-.62, .55, -.18, .95, -1.12, .16)):
    CUT.append((np.array([_r.uniform(-7, 7), -H * (.50 + .22 * math.sin(_i * 2.4))]), _a))


def cells(seed=5):
    """the lid as it will break: splinters along the cuts, plates between -> (corners round their middle, middle)"""
    r = random.Random(seed)
    pts = []
    for m, a in CUT:
        d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        for i in range(6):
            pts.append(m + d * (i + r.uniform(-.9, .3) - 2.2) * 19 + n * r.choice((-1, 1)) * r.uniform(4, 11))
    for _ in range(30):
        pts.append(np.array([r.uniform(-W, W), -r.uniform(0, H)]))
    out = []
    for i, c in enumerate(pts):
        p = [np.array(q, float) for q in LID]
        for j, o in enumerate(pts):
            if i != j and len(p) > 2:
                p = clip_poly(p, (c + o) / 2, o - c)
        if len(p) > 2:
            p = np.array(p)
            m = p.mean(0)
            if len(p) > 2 and cv2.contourArea(p.astype(np.float32)) > 12:
                out.append((p - m, m))
    return out


CELLS = cells()


def fissures(L, t, dx=0.0, more=0.0):
    """the joints of the plates light up near every cut that has been made"""
    it = []
    for p, m in CELLS:
        q = p + m
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            c = (a + b) / 2
            e = 0
            for (mid, an), bt in zip(CUT, BEATS):
                z = t - bt - .05
                if z > 0:
                    d = abs((c - mid) @ np.array([-math.sin(an), math.cos(an)]))
                    e = max(e, clamp((34 * out3(clamp(z / .12)) + 26 * more - d) / 16) * (.28 + .7 * math.exp(-z / .10) + .6 * more))
            if e > .03:
                it.append((a[0] + dx, a[1], b[0] + dx, b[1], .8 + .8 * more, e * (.5 + .5 * math.sin(c[0] * 3 + c[1]) ** 2)))
    if it:
        with part(L, LID + (dx, 0), 4) as C:
            lines(C, np.s_[0:C.H, 0:C.W], it, REQ, 1.35 + .8 * more)


CANDLES = [(TAU * i / 11 + .28, 13 + 5 * ((i * 7) % 3)) for i in range(11)]


def wake(B, L, t, e, g):
    """the ground of the wake: black, a thin red ring, candles"""
    rho, th = np.hypot(B.X, B.Y / FLAT), np.arctan2(B.Y, B.X) / TAU
    lim = 92 * g * (1 + .12 * (sample('cloud', th * 3, np.float32(.6), 5) - .5))
    n = sample('ridge', th * 3, rho / 130 - t * .25, 6)
    B.cover(np.clip((lim - rho) / 18, 0, 1) * .74 * min(1, e), INK + GORE * .22)
    B.add(heat(((rho < lim) * n ** 3 * .8 + np.exp(-((rho - lim + 9) / 3) ** 2) * (.25 + .7 * n)) * e, REQ))
    for i, (a, h) in enumerate(CANDLES):
        x, y = math.cos(a) * 78, math.sin(a) * 78 * FLAT
        q = out3(clamp((t - .04 - .02 * i) / .12)) * min(1, e)
        if q <= .02:
            continue
        C = L if y > 0 else B
        p = np.array([(x - 2.4, y), (x + 2.4, y), (x + 2.4, y - h * q), (x - 2.4, y - h * q)])
        C.cover(C.poly(p), INK * .9 + GORE * .5 + SILVER * .05)
        C.add(heat(np.exp(-((C.X - x + 1.5) / .8) ** 2) * (C.Y < y) * (C.Y > y - h * q) * .22, GLASS))
        candle(C, x, y - h * q - 1, 15 * q, .8 * q, t, REQ, i)


def coffin(ts, px=1.5):
    """origin = the target's feet, t = 0 when the first phantom strikes"""
    sp = [Spray(34, 9 + i, (60, 340), (.14, .34), born=(b + .03, b + .07), grav=180, flat=.9, spread=(24, 20)) for i, b in enumerate(BEATS)]
    for t in ts:
        B, L = HD(330, 270, 165, 214, px), HD(330, 270, 165, 214, px)
        more = smooth(clamp((t - 1.30) / (BREAK - 1.30)))
        shake = sum(math.sin((t - b) * 90) * 2.6 * math.exp(-(t - b - .05) / .06) for b in BEATS if t > b + .05) + math.sin(t * 70) * 1.4 * more ** 2
        up = out3(clamp((t + .02) / .11))
        wake(B, L, t, 1, out3(clamp(t / .15)))
        back = LID * (1.04, 1) + (shake, -5 + (1 - up) * H)
        back = np.array(clip_poly(list(back), np.array([0, 1.]), np.array([0, 1.])))
        B.add((np.exp(-((B.X / 84) ** 2 + ((B.Y + 78) / 96) ** 2)) * (.22 + .5 * more))[..., None] * CRIM)
        slab(B, back, 1.0, 1, t * 26, .97, 1, lambda X, Y: np.exp(-((X / 34) ** 2 + ((Y + 66) / 62) ** 2)) * (.22 + .5 * more) * (.4 + sample('ridge', X / 90, Y / 80 + t * .5, 3)), 5.5)
        # the lid comes down over it from the right
        s = out3(clamp((t - .02) / .13))
        lid = LID * (s, 1) + (shake + (1 - s) * W * 1.3, 0)
        if s > .05:
            slab(L, lid, 1.2 + 1.2 * math.exp(-((t - .14) / .04) ** 2), 2, t * 34 + 20, .34, 1, lambda X, Y: .02 + .22 * more * sample('ridge', X / 70, Y / 70 + t, 4), 4.2)
            q = LID * (.80 * s, .90) + (shake + (1 - s) * W * 1.3, -H * .05)     # a second line inside the edge
            with part(L, q, 4) as C:
                lines(C, np.s_[0:C.H, 0:C.W], [(*q[i], *q[(i + 1) % 6], .7, .30) for i in range(6)], GLASS, .8)
        fissures(L, t, shake, more)
        for i, (b, (m, a)) in enumerate(zip(BEATS, CUT)):
            u, c = clamp((t - b - .02) / .05), 1 - smooth(prog(t, b + .08, b + .28))
            d = np.array([math.cos(a), math.sin(a)]) * (142 if abs(math.cos(a)) > .6 else 104) * (-1) ** i
            if u > 0 and c > 0:
                blade(L, m - d, m - d + d * 2 * u, 7.5 * c + .3, 1.35 * c, t + i, REQ, 4 + i, GORE * .5, 6 * (-1) ** i)
            if t > b + .05:                                                   # what stays: a bright line through the lid
                k = .55 + .5 * more + .8 * math.exp(-(t - b - .05) / .12)
                e0, e1 = m - d * .40, m + d * .40
                L.add(heat(L.streaks([(e0[0] + shake, e0[1], e1[0] + shake, e1[1], 1.5 + more, 1)]) * k * 1.3 * np.clip((W * 1.0 - np.abs(L.X - shake)) / 6, 0, 1), REQ))
            flare(L, float(m[0]), float(m[1]), 110, 1.3 * math.exp(-((t - b - .055) / .03) ** 2), REQ, (a, a + math.pi / 2))
            sparks(L, sp[i].at(t, float(m[0]), float(m[1])), REQ, 1.9)
        if more > 0:
            rays(L, 0, -80, 120, .55 * more ** 2, t * .4, REQ, 5, inner=.3)
        yield B, L


_r = random.Random(8)
FLY = [(_r.uniform(.6, 1.4), _r.uniform(-9, 9), _r.uniform(3, 13) * _r.choice((-1, 1)), _r.uniform(0, TAU), _r.random() < .55, _r.uniform(.42, .72)) for _ in CELLS]


def burst(ts, px=1.5):
    """the whole coffin breaks; t = 0 with the damage"""
    sp = Spray(170, 5, (120, 620), (.18, .55), born=(0, .04), grav=260, flat=.9, spread=(26, 56))
    dust = Spray(200, 9, (40, 320), (.3, .7), size=(.3, 1.2), born=(0, .06), grav=170, flat=.9, spread=(40, 70), streak=.010)
    r = random.Random(5)
    rose = [(r.uniform(-40, 40), r.uniform(-150, -30), r.uniform(-120, 120), r.uniform(-90, 10), r.uniform(8, 15), r.uniform(-5, 5), r.uniform(0, TAU), r.uniform(.6, .85), r.random() < .5) for _ in range(38)]
    from sketch import petal
    PET = (INK * 1.4 + GORE * .25, GORE * 1.2 + CRIM * .10, CRIM * .7 + ROSE * .2)
    mid = np.array([0, -78.])
    for t in ts:
        B, L = HD(440, 350, 220, 250, px), HD(440, 350, 220, 250, px)
        hit = math.exp(-(t / .06) ** 2)
        out = 1 - smooth(prog(t, .45, .85))
        wake(B, L, BREAK + t, out * (1 + hit), 1 + .25 * out3(clamp(t / .2)))
        B.add((np.exp(-((B.X / 150) ** 2 + ((B.Y + 70) / 120) ** 2)) * (.7 * hit + .20 * out))[..., None] * CRIM)
        rays(B, *mid, 230, 1.5 * (1 - prog(t, 0, .30)) ** 2, t, REQ, 5, inner=.10)
        for i, (m, a) in enumerate(CUT):                                      # the six cuts once more, all together
            c = 1 - smooth(prog(t, .02, .24))
            if c > 0:
                d = np.array([math.cos(a), math.sin(a)]) * (190 if abs(math.cos(a)) > .6 else 130)
                blade(L if i % 2 else B, mid + (m - mid) * .4 - d, mid + (m - mid) * .4 + d, 9 * c + .3, 1.35 * c, t + i, REQ, 4 + i, GORE * .5, 8 * (-1) ** i)
        for i, ((p, c), (v, spin, roll, ax, front, lf)) in enumerate(zip(CELLS, FLY)):
            z = t / lf
            if z >= 1:
                continue
            go = 1 - (1 - z) ** 2.4
            d = (c - mid) / (np.hypot(*(c - mid)) + 1e-3)
            q = c + d * 150 * v * go * np.array([1.15, .8]) + np.array([0, -20 * go + 190 * z * z])
            fl = 7 + 22 * math.sin(i * 1.7) * FLAT
            if q[1] > fl:
                q[1] = fl
            u = np.array([math.cos(ax), math.sin(ax)])
            n = np.array([-u[1], u[0]])
            k = math.cos(roll * go * .8 + .1)
            pp = np.outer(p @ u, u) + np.outer((p @ n) * (abs(k) + .06), n)
            s, o = math.sin(spin * go * .4), math.cos(spin * go * .4)
            pp = pp @ np.array([[o, s], [-s, o]]) + q
            slab(L if front else B, pp, 1.0 + 1.2 * math.exp(-((k - .8) / .1) ** 2), i, t * 240 + i * 17, .82, min(1, (1 - z) * 2.4), lambda X, Y: .06 + .5 * hit)
        for x, y, vx, vy, s, w, ph, lf, front in rose:                        # black petals come down last
            z = (t - .05) / lf
            if 0 < z < 1:
                go = 1 - (1 - z) ** 2
                X, Y = x + vx * go + 8 * math.sin(ph + z * 7), y + vy * go * .5 + 130 * z * z
                petal(L if front else B, X, min(Y, 14), s, ph + w * z, PET, REQ, .35 + .65 * abs(math.cos(ph + z * 6)), 4, min(1, (1 - z) * 3), .30)
        flare(L, *mid, 260, 2.2 * hit, REQ, (0, math.pi / 2))
        z = clamp(t / .42)
        shock(L, 0, 0, 20 + 150 * out3(z), 17 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4, t, REQ, FLAT, 4)
        sparks(L, dust.at(t, *mid), GLASS, 2.2)
        sparks(L, sp.at(t, *mid), REQ, 2.0)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'vaelric-ult-mirrors': dict(fn=mirrors, ts=S(0, 1.12, 1.12 / 34), ms=1120 / 34, split=True),
    'vaelric-ult-coffin': dict(fn=coffin, ts=S(0, 2.01, 2.01 / 60), ms=2010 / 60, split=True),
    'vaelric-ult-burst': dict(fn=burst, ts=S(0, 26 * F), ms=1000 / 30, split=True),
}
