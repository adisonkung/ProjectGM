"""Garrick S1 Brace for Impact — a lion shield as tall as a door comes down behind him and bites into the ground; two more slide out of
it and lock: a wall. While he braces, only its outline stays, drawn in cold light, breathing."""
import math

import cv2
import numpy as np

import kit
from kit import TAU, Debris, Spray, clamp, cracks, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, rocks, sample, shape, shock, smooth, sparks, sstep

NIGHT, STEEL, AZURE, ICE, GOLD, PALE = hexc('0a1020'), hexc('8fa0b8'), hexc('2f7dff'), hexc('a9dcff'), hexc('d9a24a'), hexc('f6fbff')
COLD = [(0, AZURE * 0), (.12, AZURE * .35), (.4, AZURE * .95), (.8, AZURE * 1.5 + ICE * .3), (1.4, ICE * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
STONE = hexc('5a5248')
F = 1 / 30
DOWN = .167                                                                  # it hits the ground when the skill takes effect
_S = None


class HD(kit.HD):
    burn = (.09, .11, .14)


def crest():
    """the lion shield: normals, silhouette, (gold, enamel, engraved lines)"""
    global _S
    if _S is None:
        W, H = 320, 470
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        side = [(160, 14), (214, 34), (300, 26), (306, 250), (286, 330), (236, 404), (160, 458)]
        out = side + [(320 - a, b) for a, b in side[::-1][1:-1]]
        A = shape((W, H), [out])
        d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5)
        h = 26 * np.sqrt(np.clip(1 - ((x - 160) / 200) ** 2, 0, 1))
        rim = np.clip(1 - np.abs(d - 13) / 13, 0, 1) ** .6
        h += rim * 12
        h += np.exp(-((d - 40) / 4) ** 2) * 5                                  # a second line inside the rim
        for i in range(16):                                                   # rivets
            a = (i + .5) / 16
            p = out[int(a * len(out)) % len(out)]
            q = np.array(p) + (np.array([160, 225]) - p) / np.linalg.norm(np.array([160, 225]) - p) * 15
            h += 9 * np.clip(1 - ((x - q[0]) ** 2 + (y - q[1]) ** 2) / 60, 0, 1) ** .5
        cx, cy = 160, 196
        r, th = np.hypot(x - cx, (y - cy) * .92), np.arctan2(x - cx, -(y - cy))
        face = np.zeros_like(h)
        for k, (n, r0, r1, amp, ph) in enumerate(((13, 58, 112, 15, 0), (13, 48, 88, 14, .5), (11, 40, 66, 10, 0))):   # three rows of mane
            w = np.abs(np.mod(th / TAU * n + ph, 1) - .5) * 2
            tip = r1 - (r1 - r0) * w ** 1.6 * .75
            lock = np.clip((tip - r) / 16, 0, 1) ** .7 * (1 - .55 * w)
            face = np.maximum(face, lock * (amp + 5 * k) + 3 * np.cos(r / 5 + w * 4) * lock * .4)
        bump = lambda a, b, rx, ry, z, f=.5: z * np.clip(1 - ((x - a) / rx) ** 2 - ((y - b) / ry) ** 2, 0, 1) ** f
        head = np.maximum.reduce([bump(160, 196, 46, 54, 30), bump(160, 232, 27, 26, 44), bump(160, 176, 13, 40, 42), bump(134, 172, 19, 12, 40), bump(186, 172, 19, 12, 40), bump(146, 236, 14, 13, 48), bump(174, 236, 14, 13, 48),
                                  bump(118, 146, 15, 17, 28), bump(202, 146, 15, 17, 28), bump(160, 214, 15, 9, 53)])
        for sx in (-1, 1):
            head -= 26 * np.exp(-(((x - 160 - sx * 25) / 9) ** 2 + ((y - 189) / 5.5) ** 2))   # eyes
        mouth = np.exp(-(((x - 160) / 19) ** 2 + ((y - 258) / 7) ** 2))
        face = np.maximum(face, head) - 24 * mouth
        rr = np.hypot((x - 160) / 1.0, (y - 290) / 1.12)                      # the ring in its teeth
        face = np.maximum(face, 27 * np.clip(1 - ((rr - 34) / 7) ** 2, 0, 1) ** .5 * (y > 258))
        gold = np.clip(face / 6, 0, 1) + (d < 30) + np.exp(-((d - 40) / 4) ** 2)
        for sx in (-1, 1):                                                    # scrolls below
            t = np.linspace(0, 1, 60)
            px, py = 160 + sx * (10 + 74 * np.sin(t * 2.2)), 420 - 92 * t
            for a, b in zip(px[::3], py[::3]):
                g = np.exp(-((x - a) ** 2 + (y - b) ** 2) / 34)
                h += 2.4 * g
                gold = gold + g * .7
        h = h + face
        h = cv2.GaussianBlur(h, (0, 0), 1.5) * A
        N = from_height(h * 1.15)
        gm = cv2.magnitude(cv2.Sobel(h, cv2.CV_32F, 1, 0), cv2.Sobel(h, cv2.CV_32F, 0, 1))
        ln = np.clip(gm / 26, 0, 1) ** 1.3 * A
        eyes = sum(np.exp(-(((x - 160 - sx * 25) / 8) ** 2 + ((y - 190) / 4.5) ** 2)) for sx in (-1, 1))
        _S = N, A, np.dstack([np.clip(gold, 0, 1), eyes, ln]).astype(np.float32)
    return _S


def plate(L, x, foot, h, an, e, key, alpha=1.0, mask=None, sx=1.0, dark=1.0):
    """h = its height in atlas px, (x, foot) = its point on the ground"""
    N, A, E = crest()
    k = h / 470
    g = metal(GOLD * .62, ICE * .8, key, .95, 1.15, rim=AZURE * .35, wear=.35, reach=90)
    s = metal(hexc('2c4a86') * .55 + STEEL * .10, ICE * .9, key, 1.0, 1.2, rim=AZURE * .55, wear=.45, reach=90)

    def shade(n, X, Y, q):
        c = s(n, X, Y) * (1 - q[..., :1]) + g(n, X, Y) * q[..., :1]
        return (c * dark).astype(np.float32), heat(q[..., 1] * (.5 + 1.6 * e) + q[..., 2] ** 2 * .5 * e, COLD)
    c, d = math.cos(an), math.sin(an)
    relit(L, N, A, x + d * h / 2, foot - c * h / 2, k, an, shade, alpha, sx=sx, mask=mask, extra=E)


def outline(L, x, foot, h, an, e, t, sx=1.0):
    """the same shield as nothing but light in its engraving"""
    N, A, E = crest()
    k = h / 470

    def shade(n, X, Y, q):
        f = .55 + .8 * sample('ridge', X / 110 + .3, Y / 130 + t, 4)
        return np.repeat(q[..., 2:3] * 0, 3, -1), heat((q[..., 2] ** 1.5 * .95 * f + q[..., 1] * 1.4) * e, COLD)
    c, d = math.cos(an), math.sin(an)
    T = kit.HD(L.w, L.h, L.ox, L.oy, L.px)
    relit(T, N, A, x + d * h / 2, foot - c * h / 2, k, an, shade, 1.0, sx=sx, extra=E)
    L.add(T.light)


def flames(L, side, e, t, rx=56, ry=19, seed=3, ph=None):
    """low blue fire on a ring round his feet; ph 0..1 closes the loop"""
    X = np.clip(L.X / rx, -1, 1)
    yb = side * np.sqrt(np.clip(1 - X * X, 0, 1)) * ry
    up = (yb - L.Y)
    c, d = (math.cos(ph * TAU) * .12, math.sin(ph * TAU) * .12) if ph is not None else (t * .4, t * 1.6)
    n = sample('ridge', L.X / 62 + seed * .2 + c, L.Y / 90 + d, seed)
    m = sample('cloud', L.X / 80 + c * 2, .3 + d * .6, seed + 1)
    h = 8 + 26 * m
    q = up / h
    i = (q > -.12) * np.clip(1 - np.maximum(q, 0), 0, 1) ** 1.6 * np.exp(-np.maximum(-q, 0) * 9) * (.25 + 1.6 * n ** 1.8) * (np.abs(L.X) < rx * .995)
    L.add(heat(i * e, COLD))


def wall_(ts, px=2.0):
    """origin = his feet; it lands at t = DOWN"""
    db = Debris(22, 5, (60, 230), (1.8, 5), spread=60, grav=460)
    sp = Spray(120, 6, (70, 330), (.18, .5), a=(-math.pi, .05), born=(DOWN - .01, DOWN + .03), grav=420, flat=.9, spread=(54, 5))
    for t in ts:
        B, L = HD(300, 312, 150, 266, px), HD(300, 312, 150, 266, px)
        fall = clamp(t / DOWN) ** 2.2
        q = t - DOWN
        hit = math.exp(-(q / .05) ** 2) if q > -.03 else 0
        y = -92 * (1 - fall) + (3.0 * math.sin(clamp(q / .10) * math.pi) if q > 0 else 0)
        a = clamp((t + .01) / .05)
        gone = smooth(prog(t, .62, .96))
        keep = None if gone <= 0 else (lambda X, Y: sstep(gone * 1.2 - .12, gone * 1.2 + .05, sample('fine', X / 90, Y / 90, 5) * .7 + .3 * np.clip(-Y / 160, 0, 1)))
        slide = out3(clamp((q - .05) / .15)) if q > 0 else 0
        B.add((np.exp(-((B.X / 86) ** 2 + ((B.Y + 60) / 84) ** 2)) * (.10 + .55 * hit) * a * (1 - gone))[..., None] * AZURE)
        if q > 0:
            cracks(B, 0, 0, 96, out3(clamp(q / .10)), (.9 * math.exp(-q * 5) + .35) * (1 - gone), COLD, 6, 11, dark=1 - gone)
            z = clamp(q / .40)
            shock(B, 0, 0, 24 + 92 * out3(z), 15 * (1 - z) + 2, 1.6 * (1 - z) ** 1.3, t, COLD, .34, 3)
        rays(B, 0, -20, 140, .95 * hit, t, COLD, 4, inner=.25)
        for s in (-1, 1):                                                     # the two that lock on
            if slide > .02:
                plate(B, s * 66 * slide, y - 5, 116, s * .13 * slide, .35 + .9 * math.exp(-((q - .20) / .05) ** 2), (0, -20), a, keep, sx=.94, dark=.72)
        plate(B, 0, y, 158, 0, .30 + 1.6 * hit, (0, 0), a, keep)
        if q > .16:
            k = math.exp(-((q - .20) / .045) ** 2)
            for s in (-1, 1):
                flare(B, s * 40, -78, 54, 1.0 * k, COLD, (0, math.pi / 2))
        if gone > 0:
            outline(B, 0, 0, 158, 0, .75 * gone, t)
        if q > 0:
            f = clamp(q / .1)
            flames(B, -1, .9 * f, t, 74, 25)
            flames(L, 1, .9 * f * (1 - .4 * gone), t, 74, 25, 5)
            rocks(L, db.at(q, 0, 0, 14, (.5, .8), .3 * hit), .32, AZURE * .8, (0, -16, 30), ICE * .5, STONE * .5)
        flare(L, 0, -4, 150, 1.6 * hit, COLD, (0,))
        sparks(L, sp.at(t, 0, -2, 30), COLD, 2.0)
        yield B, L


LOOP = 36


def guard(ts, px=2.0):
    """for as long as he braces: the outline and the fire line, one breath per loop"""
    for t in ts:
        ph = t / LOOP
        B, L = HD(190, 200, 95, 170, px), HD(190, 200, 95, 170, px)
        br = .5 - .5 * math.cos(ph * TAU)
        outline(B, 0, 0, 150, 0, .42 + .22 * br, .16 * math.sin(ph * TAU))
        flames(B, -1, .62, 0, 60, 20, 3, ph)
        flames(L, 1, .62, 0, 60, 20, 5, ph)
        for i in range(9):                                                    # motes
            b = (ph + i / 9 * 3.7) % 1
            a = i * 2.4
            C = L if math.sin(a) > 0 else B
            C.add(heat(np.exp(-(((C.X - math.cos(a) * 58) ** 2 + (C.Y - math.sin(a) * 19 + 64 * b) ** 2) / 1.7)) * 1.6 * math.sin(math.pi * b), COLD))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'garrick-s1-wall': dict(fn=wall_, ts=S(0, 30 * F), ms=1000 / 30, split=True),
    'garrick-s1-guard': dict(fn=guard, ts=list(range(LOOP)), ms=40, split=True),
}
