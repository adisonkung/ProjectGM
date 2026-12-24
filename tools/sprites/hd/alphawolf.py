"""Alpha Wolf, F3, the pack leader. Alpha Howl — night gathers behind him while he draws breath and a full moon climbs out of the ground; at the
howl a wolf of moonlight as high as a house throws its head back over him and the sound runs over the field in rings. Every wolf that
heard it carries a mane of moonlight for as long as the order lasts. Charge-Claw — a streak of the same silver leaps at the hero and
three hooked cuts open one after another."""
import math
import random

import cv2
import numpy as np

import kit
from extra import hoop
from kit import (TAU, Spray, clamp, curve, flare, from_height, heat, hexc, out3, prog, rays, relit, sample, shape, shock, smooth, sparks, sstep)
from titan import job

FL = .46
NIGHT, INDIGO, BLUE, SILVER, IVORY, WARM = hexc('060a1c'), hexc('1a2a66'), hexc('5b86ff'), hexc('bcd2ff'), hexc('fbf7e6'), hexc('ffd9a0')
MOON = [(0, BLUE * 0), (.10, INDIGO * .5), (.34, BLUE * .42), (.72, BLUE * .75 + SILVER * .55), (1.2, SILVER * 2.0), (1.9, SILVER * 2.6 + IVORY * 1.8), (3.2, IVORY * 8)]


class HD(kit.HD):
    burn = (.12, .12, .10)


def moon(L, x, y, r, e, t, rise=1.0):
    """a full moon with its seas; e = how bright it burns"""
    dx, dy = (L.X - x) / r, (L.Y - y) / r
    rho = np.hypot(dx, dy)
    a = np.clip((1 - rho) * r * L.k * .7 + .5, 0, 1)
    z = np.sqrt(np.clip(1 - rho ** 2, 0, 1))
    u, v = dx / (1.25 + .75 * z), dy / (1.25 + .75 * z)                       # the disc is a ball: its seas crowd towards the rim
    sea = sstep(.46, .72, sample('cloud', u * .34 + .33, v * .34 + .14, 21))
    pits = np.clip(sample('ridge', u * .30 + .1, v * .30, 7) - .60, 0, 1) * 1.2
    g = .80 + .28 * sample('fine', u * .4, v * .4, 9)
    face = (IVORY * 1.05) * ((1 - .52 * sea + .30 * pits) * g * (.55 + .5 * z ** .5))[..., None] + SILVER * (.10 * sea)[..., None]
    L.add(heat(np.exp(-np.maximum(rho - 1, 0) * r / 13) * .95 * e + np.exp(-np.maximum(rho - 1, 0) * r / 46) * .40 * e, MOON))
    L.cover(a, face * (.72 + .55 * e))
    L.add(heat(np.exp(-((rho - .985) * r / 1.8) ** 2) * .85 * e, MOON))


def night(L, x, y, r, k, t, seed=4):
    """a piece of night sky behind him: the moon needs the dark"""
    rho, th = np.hypot(L.X - x, (L.Y - y) * 1.04), np.arctan2(L.Y - y, L.X - x) / TAU
    n = sample('cloud', th * 2 + t * .05, rho / 260 - t * .05, seed)
    m = sstep(1.0, .30, rho / r + (n - .5) * .62)
    L.cover(m * k, NIGHT + INDIGO * (.34 * n + .20 * np.exp(-(rho / (r * .62)) ** 2))[..., None], .93)
    st = random.Random(9)
    it = []
    for _ in range(46):
        a, q = st.uniform(0, TAU), r * math.sqrt(st.random()) * .92
        sx, sy = x + math.cos(a) * q, y + math.sin(a) * q
        if q > 66:
            it.append((sx, sy, sx + .1, sy, st.uniform(.5, 1.1), k * (.35 + .5 * abs(math.sin(t * st.uniform(2, 5) + a * 7)))))
    sparks(L, it, MOON, 1.2)


# ------------------------------------------------------------------ the wolf of moonlight
_W = None


def wolf_sprite():
    """a wolf that howls, head and mane, seen from the side: normals, silhouette, (fur strands, eye and gums, rim)"""
    global _W
    if _W is not None:
        return _W
    s = 2.6                                                                   # sprite px per atlas px; the frame is 230 x 250
    r = random.Random(3)
    W, H = int(230 * s), int(250 * s)
    L = kit.HD(230, 250, 0, 0, s)
    # one line from the nose over the ears and the nape down the back, and from the chin down the throat to the chest
    top = curve([(181, 13), (174, 9), (166, 15), (154, 34), (142, 53), (133, 64), (120, 73), (106, 83), (92, 98), (76, 116), (58, 140), (40, 170), (26, 206), (20, 250)], 130)
    low = curve([(150, 250), (152, 216), (150, 186), (144, 160), (143, 138), (150, 117), (160, 98), (171, 79), (180, 60), (185, 46), (181, 42), (175, 52), (166, 66), (158, 74), (160, 66), (168, 50), (175, 36), (182, 24), (184, 17)], 170)
    ax, ay = math.cos(math.radians(-55)), math.sin(math.radians(-55))

    def snub(p):                                                              # a shorter muzzle
        p = np.asarray(p, np.float32).copy()
        u = (p[:, 0] - 140) * ax + (p[:, 1] - 74) * ay
        p += np.array([[ax, ay]]) * (-.20 * np.maximum(u - 8, 0))[:, None]
        return p
    top, low = snub(top), snub(low)
    body = np.concatenate([top, low])
    ear = curve([(124, 71), (110, 64), (92, 63), (72, 70), (82, 77), (94, 87), (106, 90)], 50)
    far = curve([(130, 66), (118, 56), (102, 51), (84, 54), (96, 62), (108, 72)], 40)
    # locks of fur: down the nape, the cheek, the throat and the chest
    locks = []
    for x, y, d, n, ln, sp in ((98, 90, 150, 7, 40, 10), (70, 120, 142, 9, 54, 14), (44, 160, 126, 9, 62, 14), (30, 200, 112, 7, 58, 12), (146, 146, 104, 6, 38, 8), (150, 176, 98, 8, 48, 9),
                              (150, 206, 96, 7, 46, 10), (128, 104, 132, 7, 40, 12), (112, 130, 122, 9, 56, 20), (96, 168, 116, 12, 64, 28), (100, 206, 104, 12, 52, 34)):
        for i in range(n):
            q = i / max(1, n - 1) - .5
            a0 = np.array([x + q * sp * 1.6 + r.uniform(-3, 3), y + q * sp + r.uniform(-4, 4)])
            g = math.radians(d + r.uniform(-9, 9))
            l = ln * r.uniform(.7, 1.12)
            p1 = a0 + np.array([math.cos(g), math.sin(g)]) * l * .5
            g2 = g + math.radians(r.uniform(-16, 10))
            locks.append((a0, p1, p1 + np.array([math.cos(g2), math.sin(g2)]) * l * .5, r.uniform(4.5, 8.0)))
    m = np.maximum(shape((W, H), [body * s]), np.maximum(shape((W, H), [ear * s]), shape((W, H), [far * s])))
    A, ht = m.copy(), np.zeros((H, W), np.float32)
    for a, b, c, w in locks:
        ok, u, dd = L.path(curve([a, b, c], 24), w + 2)
        prof = w * np.clip(1 - u, 0, 1) ** .8 * np.clip(u * 7 + .35, 0, 1) + 1e-3
        k = np.clip((prof - np.abs(dd)) * s * .6 + .5, 0, 1) * ok
        A = np.maximum(A, k)
        ht = np.maximum(ht, k * np.sqrt(np.clip(1 - (dd / prof) ** 2, 0, 1)) * w * .62)
    dt = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5) / s
    ds = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / s
    hh = np.sqrt(np.clip(1 - (1 - np.clip(ds / 26, 0, 1)) ** 2, 0, 1)) * 26
    X, Y = L.X, L.Y
    # planes of the head: the bridge, the brow, the cheek, the socket of the eye, the root of the ear
    U, V = (X - 140) * ax + (Y - 74) * ay, -(X - 140) * ay + (Y - 74) * ax                     # along the muzzle, and below it
    bump = lambda u, v, a, b, g: g * np.exp(-((U - u) / a) ** 2 - ((V - v) / b) ** 2)
    hh = hh + bump(4, -6, 9, 5, 6) + bump(44, -1, 26, 4, 4) - bump(12, 1, 6, 3.2, 6) + bump(-8, 16, 14, 11, 6) - bump(26, 9, 14, 4, 3)
    # hair: short along the head, long on the neck
    head = sstep(-34, -6, U + .2 * V)
    f1, f2 = sample('ridge', U / 190, V / 30 + .0016 * U, 5), sample('ridge', X / 70 + Y / 200, Y / 240 - X / 500, 8)
    fur = f1 * head + f2 * (1 - head)
    hh = hh + ht * (1 - head * .9) + (fur - .5) * (2.0 * head + 5.0 * (1 - head))
    N = from_height(cv2.GaussianBlur((hh * s).astype(np.float32), (0, 0), 1.3))
    mk = np.zeros((H, W), np.float32)
    for q in ([(178, 37), (174, 44), (178.5, 47)], [(171, 49), (168, 55), (171, 56)], [(182, 45), (178, 49), (177.5, 40)]):
        mk = np.maximum(mk, shape((W, H), [snub(q) * s]))
    A = np.maximum(A, mk)
    eye = np.exp(-((V + .5 - .02 * (U - 13) ** 2) / 1.0) ** 2) * (np.abs(U - 13) < 6)
    nose = np.exp(-(((X - 172) / 5) ** 2 + ((Y - 25) / 5) ** 2) ** 2)
    rim = np.clip(1 - dt / 2.0, 0, 1) * (.35 + 1.1 * sample('fine', X / 80, Y / 80, 4))
    strands = np.clip(fur - .52, 0, 1) * (1.0 * head + 1.7 * (1 - head)) * (1 - nose)
    _W = N, A.astype(np.float32), np.dstack([strands, np.maximum(mk * .5, eye), rim]).astype(np.float32), s
    return _W


def spirit(L, x, y, k, t, form, gone, gain=1.0):
    """(x, y) = the foot of its mane; k = size; form 0..1 it gathers, gone 0..1 the wind takes it"""
    N, A, E, s = wolf_sprite()
    h, w = A.shape
    H, W = h / s * k, w / s * k

    def f(n, X, Y, e):
        lam = np.clip(n[..., 0] * -.42 + n[..., 1] * -.30 + n[..., 2] * .72, 0, 1)
        back = np.clip(1 + n[..., 1], 0, 1) ** 1.6
        flow = sample('ridge', X / 150 + t * .35, Y / 110 + t * .25, 6)
        c = NIGHT * 1.2 + INDIGO * (.25 + .8 * lam)[..., None] + BLUE * (.42 * lam ** 2)[..., None]
        up = np.clip(n[..., 2] * .8 + n[..., 0] * .35, 0, 1)
        g = (.20 * lam + .85 * back * (.25 + up) + e[..., 0] * (.30 + 1.1 * up) + .40 * flow ** 2 + 2.4 * e[..., 1] + .95 * e[..., 2] * (.35 + up)) * gain
        return c.astype(np.float32), heat(g, MOON)

    def mask(X, Y):
        low = np.clip((y - Y) / (H * .55), 0, 1)
        n = sample('fine', X / 120 + t * .5, Y / 120 + t * .3, 3)
        q = sstep(.0, .75, low + (n - .5) * .5)                              # the mane runs out into mist
        q = q * sstep((1 - form) * 1.3 - .15, (1 - form) * 1.3 + .1, n * .6 + .5 * (1 - low))
        return q * sstep(gone * 1.35 - .16, gone * 1.35 + .05, n * .75 + .3 * np.clip((X - x) / W + .5, 0, 1))
    relit(L, N, A, x + 6 * k * gone, y - H / 2 - 14 * gone, k / s, 0, f, .94, mask=mask, extra=E)


# ------------------------------------------------------------------ Alpha Howl
MX, MY, MR = 6, -112, 66


def gather(ts, px=1.25):
    """origin = his feet, 2 s: the moon climbs; wind, breath and light run to him"""
    r = random.Random(5)
    lf = [(r.uniform(150, 215) * r.choice((-1, 1)), r.uniform(-36, 34), r.uniform(0, 1.6), r.uniform(.45, .75), r.uniform(-26, 6), r.uniform(.4, 1.2)) for _ in range(120)]
    up = [(r.uniform(-120, 120), r.uniform(-22, 26), r.uniform(0, 1.5), r.uniform(.7, 1.3), r.uniform(60, 150), r.uniform(.5, 1.5)) for _ in range(70)]
    for t in ts:
        B, L = HD(440, 330, 220, 262, px), HD(440, 330, 220, 262, px)
        k = smooth(clamp(t / .75))
        ris = out3(clamp((t - .15) / 1.45))
        night(B, MX, MY + 20, 172, k, t)
        moon(B, MX, MY + 150 * (1 - ris), MR, .45 + .55 * smooth(prog(t, .8, 1.95)), t)
        lid = sstep(-6, 16, B.Y - 26 * (sample('cloud', B.X / 210 + t * .08, np.float32(.2), 5) - .5))                      # below the horizon there is only mist
        g = sample('cloud', B.X / 180 - t * .12, B.Y / 60, 6)
        B.c = B.c * (1 - lid)[..., None]
        B.a = B.a * (1 - lid)
        B.light = B.light * (1 - lid)[..., None]
        for i, (yy, w, sp) in enumerate(((-6, 14, .10), (-150, 8, -.05), (-88, 7, .07))):                               # clouds draw across it
            n = sample('cloud', B.X / 230 + t * sp + i * .3, (B.Y - yy) / 90, 8 + i)
            m = np.exp(-((B.Y - yy - 14 * (n - .5)) / w) ** 2) * sstep(.40, .80, n) * np.exp(-(B.X / 150) ** 2) * k
            B.cover(m, INDIGO * .55 + SILVER * (.16 + .3 * n)[..., None], .80)
        B.add(heat(np.exp(-((B.X / 130) ** 2 + (B.Y / (130 * FL)) ** 2)) * (.30 + .5 * g) * k, MOON))
        it = []
        for x0, y0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                q = lambda u: (x0 * (1 - u) ** .85, y0 * (1 - u) + bend * math.sin(math.pi * u) - 30 * u)
                it.append((*q(max(0, z - .10)), *q(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it[::2], MOON, 1.0)
        sparks(B, it[1::2], MOON, 1.1)
        it = []
        for x0, y0, b, l, v, w in up:
            z = (t - b) / l
            if 0 < z < 1:
                yy = y0 - v * z * l
                it.append((x0 + 5 * math.sin(z * 7 + x0), yy, x0 + 5 * math.sin(z * 7.2 + x0), yy - 2.4, w, math.sin(math.pi * z)))
        sparks(L, it, MOON, 1.2)
        yield B, L


def howl(ts, px=1.25):
    """the wolf of moonlight, and the sound. Origin = his feet, 1.5 s"""
    sp = Spray(150, 4, (60, 420), (.35, .95), size=(.3, 1.3), born=(0, .25), grav=-30, flat=.9)
    r = random.Random(7)
    tuft = [(r.uniform(-60, 70), r.uniform(-210, -30), r.uniform(0, .35), r.uniform(.4, .8), r.uniform(60, 210), r.uniform(-60, 10), r.uniform(.6, 1.8)) for _ in range(90)]
    for t in ts:
        B, L = HD(620, 380, 270, 300, px), HD(620, 380, 270, 300, px)
        end = 1 - smooth(prog(t, .85, 1.5))
        hit = math.exp(-t * 4.5)
        night(B, MX, MY + 20, 172 + 26 * out3(clamp(t / .3)), end, t + 2)
        moon(B, MX + 4, MY - 6, MR * (1 + .07 * hit), (1.0 + .45 * hit) * end, t + 2)
        if end < 1:
            m = 1 - sstep(1 - end - .18, 1 - end + .12, sample('fine', B.X / 150, B.Y / 150, 12))
            B.c, B.a, B.light = B.c * (1 - m * (1 - end))[..., None], B.a * (1 - m * (1 - end)), B.light * (1 - m)[..., None]
        lid = sstep(-6, 16, B.Y)
        B.c, B.a, B.light = B.c * (1 - lid)[..., None], B.a * (1 - lid), B.light * (1 - lid)[..., None]
        spirit(B, 0, -4, 1.02 + .05 * out3(clamp(t / .4)), t, smooth(clamp(t / .14 + .25)), smooth(prog(t, .62, 1.30)), 1.0 + .8 * hit)
        B.add(heat(np.exp(-((B.X / 170) ** 2 + (B.Y / (170 * FL)) ** 2)) * (.34 + .30 * hit) * end, MOON))
        # the call itself: rings that stand in the air and leave the muzzle, and one that runs over the grass
        mx, my = 66, -226
        for i in range(4):
            z = clamp((t - .02 - .15 * i) / .62)
            if 0 < z < 1:
                R = 12 + 92 * out3(z)
                hoop(L if i % 2 == 0 else B, mx + 118 * out3(z), my + 22 * out3(z), R, 10 * (1 - z) + 3, 1.25 * (1 - z) ** 1.2, t, MOON, 3 + i, .42, math.radians(-14), INDIGO * .5)
        for i in range(3):
            z = clamp((t - .02 - .16 * i) / .60)
            if 0 < z < 1:
                shock(B, 0, 0, 26 + 230 * out3(z), 26 * (1 - z) + 4, 1.5 * (1 - z) ** 1.1, t, MOON, FL, 5 + i)
        it = []
        for x0, y0, b, l, vx, vy, w in tuft:
            z = (t - .5 - b) / l
            if 0 < z < 1:
                xx, yy = x0 + vx * z * l, y0 + vy * z * l + 10 * math.sin(z * 6 + x0)
                it.append((xx - 9, yy + 3, xx, yy, w, math.sin(math.pi * z)))
        sparks(L, it, MOON, 1.1)
        sparks(L, sp.at(t, 0, -40), MOON, 1.6)
        flare(L, mx - 6, my + 10, 120, 1.4 * hit, MOON, (0, math.pi / 2))
        yield B, L


T0 = 1.2                                                                       # the mantle repeats after this


def mantle(on, off):
    """moonlight that streams off a wolf's back while the order holds. Origin = its feet"""
    def fn(ts, px=1.5):
        r = random.Random(2)
        mo = [(r.uniform(-34, 34), r.random(), r.uniform(28, 62), r.uniform(.5, 1.4), r.randrange(1, 3)) for _ in range(26)]
        for t in ts:
            B, L = HD(170, 150, 85, 122, px), HD(170, 150, 85, 122, px)
            e = smooth(clamp(t / .30)) if on else 1 - smooth(clamp(t / .45)) if off else 1.0
            ph = t / T0
            # tongues of light along the back, drawn back by the wind: a loop, because the noise repeats every tile
            hgt = 66 * (.55 + .45 * e) * (1 + (.5 * math.exp(-t * 6) if on else 0))
            v = (-B.Y - 6) / hgt
            u = B.X + 15 * np.maximum(v, 0) ** 1.4
            n = sample('ridge', u / 128 + .1, v * .34 + ph, 5)
            c = sample('cloud', u / 140, v * .30 + ph, 7)
            prof = np.exp(-(u / (36 + 8 * v)) ** 2)
            q = sstep(-.05, .20, v) * np.clip(1.10 - v - .75 * (1 - c), 0, 1) * prof
            B.cover(sstep(.02, .30, q), NIGHT * 2 + INDIGO * .6, .70 * e)
            B.add(heat(q * (.40 + 2.6 * n ** 1.4) * 2.0 * e, MOON))
            rho = np.hypot(B.X, B.Y / FL)
            th = np.arctan2(B.Y / FL, B.X) / TAU
            z = sample('ridge', th * 3 + ph, rho / 190, 4)
            B.add(heat((np.exp(-((rho - 31) / 3.0) ** 2) * (.35 + 1.2 * z) + np.exp(-(rho / 40) ** 2) * .22) * e * .9, MOON))
            it = []
            for x, b, h, w, m in mo:
                q = (b + ph * m) % 1
                yy = -4 - h * q
                it.append((x + 5 * math.sin(q * 7 + x), yy, x + 5 * math.sin(q * 7.3 + x), yy - 2.2, w, math.sin(math.pi * q) * e))
            sparks(L, it, MOON, 1.3)
            if on:
                z = clamp(t / .4)
                shock(B, 0, 0, 10 + 42 * out3(z), 9 * (1 - z) + 2, 1.4 * (1 - z), t, MOON, FL, 6)
            yield B, L
    return fn


# ------------------------------------------------------------------ Charge-Claw
CUTS = ((-17, 0, 0.0), (0, 0, .035), (17, 0, .07))


def claw(ts, px=2.0):
    """origin = the hero's feet, 0.75 s: the leap arrives, three hooks come down through him"""
    sp = Spray(80, 3, (90, 420), (.16, .5), a=(-.9, 1.4), size=(.3, 1.1), born=(0, .08), grav=240, flat=.9)
    r = random.Random(4)
    fur = [(r.uniform(-34, 30), r.uniform(-74, -8), r.uniform(.03, .12), r.uniform(.3, .55), r.uniform(20, 120), r.uniform(-50, 40), r.uniform(.6, 1.6)) for _ in range(34)]
    for t in ts:
        L = HD(320, 190, 215, 125, px)
        hit = math.exp(-t * 9)
        e = 1 - smooth(prog(t, .05, .30))
        if e > .01:                                                         # the way he came
            for i, (y, w, sd) in enumerate(((-34, 15, 3), (-52, 7, 5), (-18, 8, 7))):
                x0 = -196 + 150 * smooth(prog(t, .04, .30))
                u = np.clip((L.X - x0) / (24 - x0), 0, 1)
                n = sample('ridge', L.X / 330 - t * 2.2, (L.Y - y) / 34, sd)
                v = (L.Y - y + 9 * np.sin(u * 3 + i)) / (w * (.25 + .75 * u) + .1)
                L.cover(np.exp(-v ** 2) * u * sstep(30, 0, L.X) * e, NIGHT * 2 + INDIGO * .6, .45)
                L.add(heat(np.exp(-v ** 2) * u ** 1.3 * (.25 + 2.0 * n ** 1.6) * e * sstep(30, 8, L.X), MOON))
        for i, (dx, dy, b) in enumerate(CUTS):
            q = t - b
            if q <= 0:
                continue
            u = clamp(q / .055)
            wide = (1 - prog(q, .12, .62)) ** .8
            k = np.linspace(0, 1, 60)
            # a hook: it falls in from above and pulls back at the end
            pts = np.stack([dx + 34 - 58 * k + 30 * k ** 2.6, -94 + 96 * k ** .92 + dy + 3 * i], 1)
            m = max(3, int(60 * out3(u)))
            ww = (6.6 - .6 * abs(i - 1)) * np.sin(math.pi * np.clip(k * .96 + .04, 0, 1)) ** .8 * wide
            ok, s, d = L.path(pts[:m], 17)
            if not ok.any():
                continue
            pw = np.interp(s * (m - 1) / 59, k, ww).astype(np.float32) + 1e-3
            fr = 1.6 * (sample('fine', s * .5 + i * .3, d / 60, 5 + i) - .5)
            v = (d + fr) / pw
            L.cover(np.clip((pw * 1.05 - np.abs(d + fr)) * L.k * .7 + .5, 0, 1) * ok * min(1, wide * 2), NIGHT * .6, .93)         # the cut is dark inside
            side = np.exp(-((d + fr + pw * .82) / (pw * .30 + .35)) ** 2) * 1.6 + np.exp(-((d + fr - pw * .9) / .8) ** 2) * .7
            L.add(heat(side * ok * wide * (1.0 + 1.1 * math.exp(-q * 10)), MOON))
            L.add(heat(np.exp(-np.maximum(np.abs(d) - pw, 0) / 3.6) * ok * .34 * wide * (1 + math.exp(-q * 9)), MOON))
            if u < 1:
                flare(L, *pts[m - 1], 46, 1.3, MOON, (0, math.pi / 2))
        rays(L, 4, -40, 70, .55 * hit, t, MOON, 5, .9)
        flare(L, 4, -42, 96, 1.0 * hit, MOON, (-.95, -.95 + math.pi / 2))
        it = []
        for x0, y0, b, l, vx, vy, w in fur:
            z = (t - b) / l
            if 0 < z < 1:
                xx, yy = x0 + vx * z * l, y0 + vy * z * l + 60 * (z * l) ** 2
                it.append((xx - 6, yy + 1.5, xx, yy, w, (1 - z) * .9))
        sparks(L, it, MOON, 1.0)
        sparks(L, sp.at(t, 6, -44), MOON)
        yield L


JOBS = {
    'alpha-howl-gather': job(gather, 2.0, 20),
    'alpha-howl-call': job(howl, 1.5, 24),
    'alpha-mantle-on': job(mantle(True, False), .4, 24),
    'alpha-mantle': job(mantle(False, False), T0, 20),
    'alpha-mantle-off': job(mantle(False, True), .45, 24),
    'alpha-claw': job(claw, .75, 30, split=False),
}
