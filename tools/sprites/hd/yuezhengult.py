"""Yue Zheng Ultimate Mountain Seal Bastion — his seal is as big as a house. Its print burns itself into the ground, line by line; the
seal takes shape in the sky over it, red lacquer and old gold with two tigers on its back, and is pressed into the earth behind him."""
import math
import os
import random

import cv2
import numpy as np

import kit
from kit import TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, from_height, heat, metal, out3, prog, rays, relit, rocks, sample, shock, smoke, smooth, sparks, sstep
from yuezheng import COAL, CRIM, FIRE, FLAME, GOLD, RED

F = 1 / 30
FALL = (.965, 1.05)                                                          # it drops while he slams down; contact = the end of gather
BACK = -16                                                                   # the seal stands this far behind his feet
_P = _B = _T = None


class HD(kit.HD):
    burn = (.18, .09, .03)


def script(n=2, size=360, seed=5):
    """a square print in folded script: (ink 0..1, when each stroke is written 0..1)"""
    r = random.Random(seed)
    ink, when = np.zeros((size, size), np.uint8), np.ones((size, size), np.float32)
    c = size // n
    g = 9                                                                    # lines per character
    s = c / (g + 1.5)
    k = 0
    for q in range(n * n):
        ox, oy = (n - 1 - q // n) * c + s * 1.25, (q % n) * c + s * 1.25       # right column first
        paths = []
        for row in range(0, g, 2):                                            # nine-fold strokes: long rows, joined at alternating ends
            a, b = (0, g - 1) if r.random() < .6 else ((0, 3), (5, g - 1), (0, g - 1))[r.randrange(3)]
            paths.append([(a, row), (b, row)])
            if row + 2 < g:
                e = r.choice((a, b, b, a, 4))
                paths.append([(e, row), (e, row + 2)])
                if r.random() < .45:
                    e2 = r.choice([v for v in (0, 2, 4, 6, 8) if v != e])
                    paths.append([(e2, row), (e2, row + 1 + (r.random() < .5))])
        for p in paths:
            m = np.zeros_like(ink)
            a, b = ((int((ox + x * s) * 16), int((oy + y * s) * 16)) for x, y in p)
            cv2.line(m, a, b, 255, int(s * .92), cv2.LINE_AA, 4)
            new = (m > 0) & (ink == 0)
            when[new] = k
            k += 1
            ink = np.maximum(ink, m)
    y, x = np.mgrid[0:size, 0:size]
    d = np.minimum(np.minimum(x, size - 1 - x), np.minimum(y, size - 1 - y))
    return ink.astype(np.float32) / 255, when / k, d.astype(np.float32)


def prints():
    """the print as it lies on the ground, with its double frame"""
    global _P
    if _P is None:
        ink, when, _ = script()
        S, o = 480, 60
        a, w = np.zeros((S, S), np.float32), np.ones((S, S), np.float32)
        a[o:o + 360, o:o + 360], w[o:o + 360, o:o + 360] = ink, .15 + .85 * when
        y, x = np.mgrid[0:S, 0:S]
        d = np.minimum(np.minimum(x, S - 1 - x), np.minimum(y, S - 1 - y))
        fr = (((d > 8) & (d < 26)) | ((d > 34) & (d < 40))).astype(np.float32)
        th = (np.arctan2(y - S / 2, x - S / 2) / TAU) % 1
        a, w = np.maximum(a, fr), np.where(fr > 0, th * .22, w)
        _P = cv2.GaussianBlur(a, (0, 0), 1.0), w.astype(np.float32)
    return _P


def ground(L, r, u, e, dark=.55, y0=0, lit=1.0):
    """r = half its side on the ground; u = how much of it is written"""
    a, w = prints()
    S = a.shape[0]
    qx = ((L.X / (r * 2) + .5) * S).astype(np.float32)
    qy = (((L.Y - y0) / (r * 2 * .40) + .5) * S).astype(np.float32)
    m = cv2.remap(cv2.GaussianBlur(a, (0, 0), 1.6), qx, qy, cv2.INTER_LINEAR)
    q = cv2.remap(w, qx, qy, cv2.INTER_NEAREST, borderValue=9)
    on = sstep(0, .02, u - q)
    if dark:
        plate_ = np.clip(1.5 - np.maximum(np.abs(L.X) / r, np.abs(L.Y - y0) / (r * .40)), 0, 1)
        L.cover(np.exp(-(np.maximum(1 - plate_ * 2, 0) * 3) ** 2) * min(1, u * 3) * dark * (plate_ > .5), COAL)
    n = .55 + .8 * sample('ridge', L.X / 120, L.Y / 50 + u, 4)
    hot = np.exp(-((u - q) / .05) ** 2) * (u < 1.05) * on
    L.add(heat(m * on * (.62 * n * e * lit + 1.5 * hot), FLAME))


def body():
    """the front of the seal and its back, seen from a little above: normals, silhouette, (gold, script, shade)"""
    global _B
    if _B is None:
        W, H = 520, 400
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = W / 2
        ink, _, _ = script(2, 200, 11)
        h, A, gold, scr, occ = (np.zeros((H, W), np.float32) for _ in range(5))
        N = np.zeros((H, W, 3), np.float32)
        N[..., 1] = -1
        front = (np.abs(x - cx) < 232) & (y > 128) & (y < 392)
        e = np.minimum(232 - np.abs(x - cx), np.minimum(y - 128, 392 - y))
        h += np.where(front, 9 * np.sqrt(np.clip(e / 10, 0, 1)), 0)            # block
        band = front & (((y > 128) & (y < 176)) | ((y > 344) & (y < 392)))
        key = np.zeros_like(h)                                                # thunder pattern in the two gold bands
        for by in (152, 368):
            u = np.mod(x - cx + 24, 48)
            v = y - by
            for a, b, c, d in ((4, 40, -13, -8), (35, 40, -13, 13), (12, 40, 8, 13), (12, 17, -3, 13), (12, 28, -3, 2)):
                key = np.maximum(key, ((u > a) & (u < b) & (v > c) & (v < d)).astype(np.float32))
        h += np.where(band, key * 7, 0)
        fr = front & ~band & (np.abs(np.abs(x - cx) - 219) < 13)
        h += np.where(fr, 6, 0)
        for k in (-1, 0, 1):                                                  # the script, in three panels
            px = cx + k * 142
            ins = (np.abs(x - px) < 64) & (np.abs(y - 260) < 76)
            rim = (np.abs(x - px) < 69) & (np.abs(y - 260) < 81) & ~ins
            h += np.where(rim, 7, 0)
            gold += rim
            t = cv2.resize(ink, (124, 148), interpolation=cv2.INTER_AREA)
            y0, x0 = 186, int(px) - 62
            scr[y0:y0 + 148, x0:x0 + 124] = np.maximum(scr[y0:y0 + 148, x0:x0 + 124], t)
        h += scr * 6
        gold = np.clip(gold + band + fr, 0, 1)
        top = (y >= 62) & (y <= 128) & (np.abs(x - cx) < 232 - (128 - y) * .34)  # its back: looks up
        A = np.clip(front.astype(np.float32) + top, 0, 1)
        N2 = from_height(cv2.GaussianBlur(h, (0, 0), 1.2))
        N = np.where(front[..., None], N2, np.array([0, -.36, .93], np.float32))
        edge = top & ((np.abs(np.abs(x - cx) - (222 - (128 - y) * .34)) < 9) | (y < 72) | (y > 118))
        gold = np.where(edge, 1, gold)
        occ = np.where(top & ~edge, np.exp(-(((x - cx) / 170) ** 2 + ((y - 100) / 24) ** 2)) * .75, 0)
        A = cv2.GaussianBlur(A, (0, 0), .8)
        _B = N.astype(np.float32), A.astype(np.float32), np.dstack([gold, scr, occ]).astype(np.float32)
    return _B


def beast():
    global _T
    if _T is None:
        m = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tiger.npz'))['a'].astype(np.float32)[1]
        N = m[..., 3:6].copy()
        A = (np.linalg.norm(N, axis=-1) > .5).astype(np.float32)
        px, py, pz = m[..., 0], np.abs(m[..., 1]), m[..., 2]
        curls = sample('ridge', np.arctan2(pz - .1, py * .9 + 1e-3) / TAU * 2.4, px * .5, 3) * sstep(.5, -.5, px)   # the mane is carved
        bump = from_height(cv2.GaussianBlur(curls * 16, (0, 0), 1.6))
        N = N + bump * np.array([1, 0, 1], np.float32) * .55
        _T = N.astype(np.float32), A, np.dstack([np.clip(m[..., 7], 0, 1), (np.round(m[..., 6]) == 3).astype(np.float32), curls * 0]).astype(np.float32)
    return _T


def seal(L, x, foot, w, e, script_e, alpha=1.0, mask=None, dark=1.0):
    """w = its width; (x, foot) = the middle of its lower edge"""
    N, A, E = body()
    k = w / 464
    au = metal(GOLD * .62, FIRE * 1.4, (x, foot), 1.0, 1.2, rim=RED * .55, wear=.45, reach=80)
    la = metal(CRIM * 1.15 + RED * .10, FIRE * 1.3, (x, foot), .95, .8, rim=RED * .6, wear=.4, seed=6, reach=80)

    def shade(n, X, Y, q):
        g = q[..., :1]
        c = (au(n, X, Y) * g + la(n, X, Y) * (1 - g)) * (1 - q[..., 2:3]) * dark
        f = .6 + .8 * sample('ridge', X / 90, Y / 90 + script_e, 3)
        return c.astype(np.float32), heat(q[..., 1] * (.20 + 1.4 * script_e) * f, FLAME)
    relit(L, N, A, x, foot - (392 - 200) * k, k, 0, shade, alpha, mask=mask, extra=E)
    TN, TA, TE = beast()
    top = foot - (392 - 100) * k

    def gold(n, X, Y, q):
        c = au(n, X, Y) * (.25 + .75 * q[..., :1]) * dark
        return c.astype(np.float32), heat(q[..., 1] * (1.2 + e), FLAME)
    hk = w * .47 / 330
    for s in (-1, 1):                                                         # two tigers, back to back
        relit(L, TN, TA, x + s * w * .175, top - 262 * hk * .5, hk, 0, gold, alpha, flip=s < 0, mask=mask, extra=TE)
    y = top - w * .43                                                         # a burning pearl between them
    a = alpha * (1 if mask is None else float(np.mean(mask(L.X[::9, ::9], L.Y[::9, ::9]))))
    L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (w * .036) ** 2)) * (1.6 + 1.5 * e) * a, FLAME))
    L.add((np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (w * .13) ** 2)) * .34 * a)[..., None] * FIRE)


def ring_feed(r, a, b, amp, seed=2):
    def feed(f, t):
        if a < t < b:
            q = np.hypot(f.X / r, f.Y / (r * .36))
            n = sample('fine', np.arctan2(f.Y / .36, f.X) / TAU * 1.6 + t * .5, .3 + t, seed)
            m = np.exp(-((q - 1) / .16) ** 2) * sstep(.35, .75, n)
            k = smooth(prog(t, a, a + .10)) * (1 - smooth(prog(t, b - .2, b)))
            f.splat(m * amp * k, .14, 1.3, f.X * .9, np.float32(-60))
    return feed


def gather(ts, px=2.0):
    """origin = his feet, t = 0 when he lifts the shield; the seal touches the ground at the end"""
    w, h, ox, oy = 320, 358, 160, 310
    r = random.Random(4)
    mot = [(r.uniform(0, TAU), r.uniform(30, 104), r.uniform(50, 190), r.uniform(0, .8), r.uniform(.35, .7), r.uniform(.8, 1.7)) for _ in range(90)]
    sm = Sim(Fluid(w, h, ox, oy, res=2.4, rise=620, cool=3.4, fade=2.2, churn=900, swirl=10), ring_feed(84, .06, 1.2, .55))
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        u = clamp((t - .02) / .62) * 1.1
        B.add((np.exp(-((B.X / 110) ** 2 + (B.Y / 42) ** 2)) * .26 * clamp(t / .3))[..., None] * RED)
        ground(B, 88, u, .8 + .5 * smooth(prog(t, .6, 1.0)))
        fire(B, fl, FLAME, .62, t, 1.5, side=np.clip(.5 - B.Y / 6, 0, 1), body=COAL)
        fire(L, fl, FLAME, .62, t, 1.5, side=np.clip(.5 + L.Y / 6, 0, 1), body=COAL)
        # the seal: light first, then lacquer
        born = clamp((t - .52) / .26)
        if born > 0:
            f = clamp((t - FALL[0]) / (FALL[1] - FALL[0])) ** 1.7
            hang = -112 - 6 * math.sin(clamp((t - .52) / .4) * math.pi / 2) - 12 * math.exp(-((t - FALL[0]) / .04) ** 2)
            y = BACK + hang * (1 - f)
            g = 1 - born
            keep = None if g <= 0 else (lambda X, Y: sstep(g * 1.2 - .12, g * 1.2 + .05, sample('fine', X / 90, Y / 90, 5) * .7 + .3 * np.clip((Y - y + 130) / 130, 0, 1)))
            B.add((np.exp(-((B.X / 92) ** 2 + ((B.Y - y + 60) / 78) ** 2)) * (.42 * math.exp(-((t - .70) / .12) ** 2) + .15 * born))[..., None] * FIRE)
            rays(B, 0, y - 60, 150, .5 * math.exp(-((t - .72) / .09) ** 2), t, FLAME, 5, inner=.4)
            seal(B, 0, y, 130, 1.2 * (1 - born) + .4, .25 + .9 * math.exp(-((t - .82) / .08) ** 2) + f, 1, keep)
            if f > 0:                                                         # the air it drags along
                for x, s in ((-66, 1), (66, 1), (-34, .7), (34, .7), (0, .8)):
                    m = np.exp(-((B.X - x) / 1.7) ** 2) * sstep(y - 210, y - 130, B.Y) * (B.Y < y - 60)
                    B.add(heat(m * s * f, FLAME))
        for a, d, v, b, lf, s in mot:                                          # embers drawn up to it
            q = (t - b) / lf
            if 0 < q < 1:
                x, y = math.cos(a + q * 2.2) * d * (1 - .55 * q), math.sin(a + q * 2.2) * d * .36 * (1 - .5 * q) - v * q ** 1.4
                C = L if math.sin(a + q * 2.2) > 0 else B
                C.add(heat(np.exp(-(((C.X - x) ** 2 + (C.Y - y) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * q), FLAME))
        yield B, L


def bastion(ts, px=1.25):
    """origin = his feet, t = 0 when it lands"""
    w, h, ox, oy = 440, 300, 220, 226
    db = Debris(40, 5, (110, 380), (2.4, 8), spread=110, grav=520)
    sp = Spray(220, 6, (110, 520), (.2, .6), a=(-math.pi, .05), born=(0, .04), grav=360, flat=.9, spread=(76, 8))
    feed = ring_feed(140, -.01, .52, 1.5, 3)

    def both(f, t):
        feed(f, t)
        if t < .07:                                                           # the blow drives fire out sideways
            m = np.exp(-((f.Y - 2) / 9) ** 2) * np.exp(-((np.abs(f.X) - 78) / 26) ** 2) * (.4 + .9 * sample('fine', f.X / 90, .4, 5))
            f.splat(m, .5, 1.5, np.sign(f.X) * 620, np.float32(-170))
    sm = Sim(Fluid(w, h, ox, oy, res=2.2, rise=1050, cool=3.0, fade=1.8, churn=1500, swirl=14), both)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-(t / .055) ** 2)
        gone = smooth(prog(t, .50, .88))
        end = 1 - smooth(prog(t, .72, 1.0))
        B.add((np.exp(-((B.X / 190) ** 2 + (B.Y / 60) ** 2)) * (.9 * hit + .22 * end))[..., None] * RED)
        cracks(B, 0, BACK + 4, 190, out3(clamp(t / .10)), (.7 * math.exp(-t * 4) + .3) * end, FLAME, 6, 14, .36, dark=end)
        z = clamp(t / .30)
        ground(B, 88 + 66 * out3(z), 1.2, (1.5 * math.exp(-t * 3.2) + .45) * end, .35 * end, 2)
        z = clamp(t / .46)
        shock(B, 0, BACK + 8, 60 + 140 * out3(z), 24 * (1 - z) + 2, 2.0 * (1 - z) ** 1.2, t, FLAME, .36, 3)
        rays(B, 0, -20, 220, 1.0 * hit, t, FLAME, 6, inner=.3)
        smoke(B, fl, COAL * 1.4, CRIM * .7, .6, 1, np.clip(.5 - B.Y / 8, 0, 1))
        fire(B, fl, FLAME, .95, t, 1.5, side=np.clip(.5 - B.Y / 8, 0, 1), body=COAL)
        if gone < 1:
            jolt = 2.4 * math.exp(-t * 12) * math.sin(t * 80)
            keep = None if gone <= 0 else (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .05, sample('fine', X / 90, Y / 90, 5) * .62 + .38 * np.clip((Y - BACK + 134) / 134, 0, 1)))
            seal(B, 0, BACK + 5 + jolt, 130, .8 + 1.6 * hit, .35 + 1.7 * math.exp(-t * 5) + 1.2 * gone, 1, keep)
        fire(L, fl, FLAME, .8, t, 1.6, side=np.clip(.5 + (L.Y - 8) / 8, 0, 1), body=COAL)
        rocks(L, db.at(t, 0, BACK, 14, (.55, .85), .4 * hit), np.array([.42, .34, .30]), GOLD * (2.0 * hit + .5), (0, -10, 40), rim=FIRE * 1.3 * math.exp(-t * 3))
        flare(L, 0, -6, 220, 1.9 * hit, FLAME, (0,))
        sparks(L, sp.at(t, 0, BACK + 4, 40), FLAME, 2.1)
        r = random.Random(9)
        for _ in range(60):                                                   # what is left of it goes up
            x, y, b, lf, v = r.uniform(-66, 66), BACK - r.uniform(0, 120), r.uniform(.46, .76), r.uniform(.22, .42), r.uniform(40, 130)
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x - 8 * math.sin(q * 5 + x)) ** 2 + (L.Y - y + v * q) ** 2) / 1.6)) * 1.9 * math.sin(math.pi * q), FLAME))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'yuezheng-ult-gather': dict(fn=gather, ts=S(0, 1.05, 1.05 / 31), ms=1050 / 31, split=True),
    'yuezheng-ult-bastion': dict(fn=bastion, ts=S(0, 32 * F), ms=1000 / 30, split=True),
}
