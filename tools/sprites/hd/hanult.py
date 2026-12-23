"""Han Ultimate Unshakable Mountain — as he lifts the staff its outline is brushed into the air in gold; as he plants it the mountain is
there: five pillars of rock with pines on their ledges, a sea of cloud between them and the sun coming up behind. While he
stands firm a ring of its teeth and the gold outline stay round him."""
import math
import random

import cv2
import numpy as np

import kit
from extra import window
from han1 import AMBER, GOLD, SUN
from kit import TAU, Debris, Spray, clamp, cracks, curve, flare, from_height, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

F = 1 / 30
FLAT = .34
LOOP = 2.4
Q = 2.6                                                                       # sprite px per atlas px
ROCK, CLEFT, MOSS, PINE = hexc('cf9f63') * .82, hexc('4a2a1c') * .5, hexc('6f8a3c') * .75, hexc('2f6236') * .85
DAWN, SHADE = np.array([3.0, 2.05, 1.1], np.float32), np.array([.26, .25, .36], np.float32)
CLOUD, WARM = hexc('fff6e4') * 1.0, hexc('ffd08a')


class HD(kit.HD):
    burn = (.13, .11, .06)


def pine(C, A, x, y, s, side, r):
    """a mountain pine: a bent stem that leans out, three flat shelves of needles"""
    H, W = A.shape
    st = curve([(x, y), (x + side * s * .16, y - s * .30), (x + side * s * .10, y - s * .62), (x + side * s * .34, y - s * .95)], 14)
    m = np.zeros((H, W), np.uint8)
    for i, (p, q) in enumerate(zip(st, st[1:])):
        cv2.line(m, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in q), 255, max(1, int(s * .085 * (1 - i / 18))), cv2.LINE_AA, 4)
    a = m[..., None] / 255
    C[:] = C * (1 - a) + a * hexc('5a3c28') * .55
    A[:] = np.maximum(A, m / 255)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    for k, w, dx in ((.52, .44, .50), (.74, .40, -.10), (.97, .46, .45)):
        cx, cy = x + side * s * dx * .7, y - s * k
        rx, ry = s * w, s * .13
        n = sample('fine', X / 130 + k, Y / 130, int(k * 10)) - .5
        d = ((X - cx) / rx) ** 2 + (np.where(Y > cy, (Y - cy) * 1.9, Y - cy) / ry) ** 2 + n * .9
        q = np.clip((1 - d) * 3, 0, 1)
        lum = .35 + 1.0 * np.clip((cy - Y) / ry * .6 + .35 - (X - cx) / rx * .3 + n * .8, 0, 1.3)
        q3 = q[..., None]
        C[:] = C * (1 - q3) + q3 * (PINE * lum[..., None] * np.array([1.25, 1.1, .8], np.float32))
        A[:] = np.maximum(A, q)


def pillar(w, h, seed, trees=3, haze=0.0):
    """one lit pillar of rock, foot in the middle of the lower edge: colour, silhouette, gold seams"""
    r = random.Random(seed)
    W, H = int((w * 2 + 70) * Q), int((h + 46) * Q)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, z = (x - W / 2) / Q, (H - 1 - y) / Q / h                                # units; 0 at the foot, 1 at the top
    step = 0
    for i in range(6):                                                        # ledges
        c, d = .14 + .14 * i + r.uniform(-.03, .03), r.uniform(.04, .13)
        step = step + d * sstep(c + .012, c - .012, z + .05 * (sample('cloud', X / 90, np.float32(i * .17), seed) - .5))
    lean = (sample('cloud', np.float32(seed * .13), z * .35, 3) - .5) * w * .9 * z
    U = X - lean
    side = np.sign(U)
    hw = w * (.56 + step) * (1 + .34 * (sample('cloud', side * .3 + seed * .17, z * h / 150, seed) - .5)) * (.94 + .16 * (sample('fine', side * .2, z * h / 60, seed + 1) - .5))
    top = 1 - .10 * np.abs(U / w) ** 2.2 - .10 * sample('fine', U / 40, np.float32(seed * .1), seed + 2)
    hw = hw * np.sqrt(np.clip((top - z) / .10, 0, 1)) + 1e-3
    v = np.clip(U / hw, -1, 1)
    ridge = sample('ridge', U / 46 + seed * .2, z * h / 260, seed)             # the rain has cut it from top to bottom
    crag = sample('cloud', U / 34, z * h / 40, seed + 4)
    bands = np.abs(np.mod(z * h / 13 + 1.6 * sample('cloud', U / 60, z * 2, seed + 5), 1) - .5)
    dep = np.sqrt(np.clip(1 - v * v, 0, 1)) * hw * .9 - ridge ** 2 * w * .42 + (crag - .5) * w * .30 + bands * 2.6 - step * w * .8
    dep = cv2.GaussianBlur((dep * Q).astype(np.float32), (0, 0), 1.3)
    n = from_height(dep)
    A = np.clip((hw - np.abs(U)) * Q * .7 + .5, 0, 1) * (z < top)
    lam = np.clip(-.62 * n[..., 0] - .34 * n[..., 1] + .66 * n[..., 2], 0, 1)
    fill = np.clip(.7 * n[..., 0] + .3 * n[..., 2], 0, 1)
    ao = np.clip(1 - ridge ** 2 * 1.1 - (bands < .10) * .25, .12, 1)
    up = sstep(.30, .62, n[..., 2])
    alb = ROCK * (.75 + .5 * sample('fine', U / 90, z * h / 90, seed + 6))[..., None]
    alb = alb * (1 - .55 * ridge ** 1.5)[..., None] + CLEFT * (.55 * ridge ** 1.5)[..., None]
    alb = alb * (1 - .75 * up)[..., None] + MOSS * (.75 * up)[..., None]
    C = alb * ((lam ** 1.7 * ao ** 1.4)[..., None] * DAWN * 1.25 + (SHADE * (.55 + .5 * fill)[..., None]) * ao[..., None] + (fill ** 3 * .35)[..., None] * AMBER)
    seam = np.clip(ridge - .74, 0, 1) ** 1.2 * 4 * sstep(.95, .2, z) * A
    C = C.astype(np.float32)
    A = A.astype(np.float32)
    spots = [(1.0, r.choice((-1, 1)))] + [(r.uniform(.3, .86), s) for s in (-1, 1) * 3][:trees]
    for q, s in spots[:max(0, trees + 1)]:
        row = int(np.clip(H - 1 - q * h * Q, 0, H - 1))
        on = np.flatnonzero(A[row] > .5)
        if q >= 1:
            col = np.flatnonzero((A > .5).any(0))
            cx = int(np.median(col))
            py = int(np.argmax(A[:, cx] > .5)) + 2
        elif len(on):
            cx, py = (on[0] + 3, row) if s < 0 else (on[-1] - 3, row)
        else:
            continue
        pine(C, A, cx, py, r.uniform(20, 29) * Q * (1 if q >= 1 else .8), s, r)
    if haze:
        C = C * (1 - haze) + hexc('f2cf9c') * .85 * haze
    return C, A, seam.astype(np.float32)


# x, height, half width, seed, pines, haze, lag, far; back to front
RANGE = ((-112, 96, 20, 3, 2, .42, .13), (104, 112, 21, 8, 2, .42, .11), (-60, 150, 25, 5, 3, .20, .06), (56, 168, 27, 12, 3, .20, .05), (-4, 206, 33, 21, 4, .0, .0))
_P = {}


def spr(i):
    if i not in _P:
        _, h, w, seed, tr, hz, _ = RANGE[i]
        _P[i] = pillar(w, h, seed, tr, hz)
    return _P[i]


def lay(L, s, x, foot, k=1.0, mask=None, alpha=1.0, glow=0.0, t=0.0, lum=1.0, sink=0.0):
    """lays a pillar with its foot at (x, foot); sink = how much of it is still under the ground"""
    C, A, E = s
    H, W = A.shape
    q = k / Q * L.k
    cx, cy = L.to((x, foot + sink))
    sl = window(L, (x - W / 2 / Q * k, foot - H / Q * k + sink), (x + W / 2 / Q * k, min(foot + 3, foot + sink)))
    if sl is None or alpha <= .01:
        return
    M = np.array([[q, 0, cx - W / 2 * q - sl[1].start], [0, q, cy - (H - 1) * q - sl[0].start]], np.float32)
    size = (sl[1].stop - sl[1].start, sl[0].stop - sl[0].start)
    f = lambda a: cv2.warpAffine(cv2.resize(a, None, fx=q, fy=q, interpolation=cv2.INTER_AREA) if q < 1 else a, np.float32([[M[0, 0] / min(1, q), 0, M[0, 2]], [0, M[1, 1] / min(1, q), M[1, 2]]]), size, flags=cv2.INTER_LINEAR)
    X, Y = L.X[sl], L.Y[sl]
    a = f(A) * alpha * np.clip((foot + 2 - Y) * L.k * .4 + .5, 0, 1)
    if mask is not None:
        a = a * mask(X, Y)
    b = np.clip(a, 0, 1)[..., None]
    L.light[sl] *= 1 - b
    L.c[sl] = L.c[sl] * (1 - b) + b * f(C) * lum
    L.a[sl] = L.a[sl] * (1 - b[..., 0]) + b[..., 0]
    if glow > 0:
        L.light[sl] += heat(f(E) * a * glow * (.6 + .8 * sample('cloud', X / 60, Y / 60 + t, 3)), SUN)


def clouds(L, y, thick, wide, u, seed, alpha, n=1):
    """a bank of cloud lying at height y; u = place in a loop (it drifts by whole tiles)"""
    X, Y = L.X, L.Y - y
    q = sample('cloud', X / 230 + u * n + seed * .3, Y / 150 + seed * .2, seed) * .62 + sample('fine', X / 120 - u * n, Y / 90 + seed * .1, seed + 1) * .38
    env = np.exp(-(X / wide) ** 4) * np.exp(-(np.where(Y > 0, Y / (thick * .55), Y / thick)) ** 2)
    d = sstep(.38, .78, q * .55 + env * .62) * sstep(.05, .5, env)
    gy, gx = np.gradient(L.blur(d, 2.2))
    lit = np.clip(.55 + (gy * 1.0 + gx * .5) * L.k * 9, 0, 1.4)
    L.cover(d * alpha, (hexc('b7a894') * .62 + (CLOUD * .80 + WARM * .12) * (lit * .72)[..., None]), .94)


_O = None


def outline():
    """the edge of the whole range as one drawing: (400 x 260 atlas px at 2 px), foot at (200, 236)"""
    global _O
    if _O is None:
        L = HD(400, 260, 200, 236, 2.0)
        for i, (x, *_ ) in enumerate(RANGE):
            M = HD(400, 260, 200, 236, 2.0)
            _, h, w, seed, *_ = RANGE[i]
            lay(M, pillar(w, h, seed, -1), x, (-10, -8, -4, -3, 0)[i])
            a = sstep(.42, .58, cv2.GaussianBlur(np.clip(M.a, 0, 1), (0, 0), 5))
            L.a = np.where(a > .5, 0, L.a)
            e = np.abs(cv2.GaussianBlur(a, (0, 0), 1.3) - cv2.GaussianBlur(a, (0, 0), 3.6)) * 3.0
            L.a = np.maximum(L.a, np.clip(e, 0, 1) * sstep(-8, -26, L.Y))
        _O = L.a.copy()
    return _O


def brush(L, u, e, t, k=1.0, ink=0.0):
    """the outline in gold light, painted from the ground up; u = how much of it, ink = the dark stroke under it that keeps it readable on bright grass"""
    o = outline()
    mx, my = ((L.X / k + 200) * 2).astype(np.float32), ((L.Y / k + 236) * 2).astype(np.float32)
    a = cv2.remap(o, mx, my, cv2.INTER_LINEAR)
    h = -L.Y / k / 215
    n = sample('ridge', L.X / 90, L.Y / 90 + .3, 6)
    on = sstep(u + .02, u - .06, h + .10 * (n - .5))
    head = np.exp(-((h + .10 * (n - .5) - u) / .05) ** 2) * (u < 1.05)
    if ink:
        L.cover(np.clip(L.blur(a, 2.2) * 2.4, 0, 1) * on * ink, hexc('6b3a10') * .5)
    L.add(heat(a * (on * (.55 + .7 * n) + head * 2.2) * e, SUN))


def gather(ts, px=1.5):
    """origin = his feet, t = 0 at CHARGE_START; the staff comes down at .68"""
    r = random.Random(4)
    st = [(r.uniform(-120, 120), r.uniform(-10, 16), r.uniform(24, 90), r.uniform(.08, .40), r.uniform(1.4, 4.6), r.randrange(6), r.random(), r.uniform(-.6, .6)) for _ in range(34)]
    mot = [(r.uniform(-120, 120), r.uniform(-20, 10), r.uniform(60, 190), r.uniform(.0, .5), r.uniform(.25, .45), r.uniform(.7, 1.7)) for _ in range(90)]
    for t in ts:
        L = HD(360, 270, 180, 232, px)
        k = smooth(clamp(t / .62))
        out = 1 - smooth(prog(t, .68, .78))
        L.add((np.exp(-((L.X / 120) ** 2 + ((L.Y + 60) / 90) ** 2)) * .16 * k * out)[..., None] * AMBER)
        cracks(L, 0, 2, 120, k * .8, .8 * k * out, SUN, 9, 11, dark=k * out)
        brush(L, 1.12 * k, (.35 + .75 * k) * out, t)
        kit.rocks(L, [(x, y - v * max(0, t - b) ** 1.2 * (1 + .4 * k), s, kd, (po + sp * t) % 1, clamp((t - b) / .08) * out, .25 * k) for x, y, v, b, s, kd, po, sp in st if t > b], .55, GOLD * 1.3, (0, 0, 40), albedo=(.17, .13, .10))
        for x, y, v, b, lf, s in mot:
            z = (t - b) / lf
            if 0 < z < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * z) ** 2) / s ** 2)) * 1.5 * math.sin(math.pi * z) * out, SUN))
        yield L


FOOT = (-12, -9, -5, -3, 0)


def peaks(ts, px=1.25):
    """origin = his feet, t = 0 as the staff is planted (28 px ahead)"""
    db = Debris(74, 6, (90, 330), (2, 7.5), spread=230, grav=460, born=(0, .16))
    sp = Spray(130, 7, (90, 440), (.2, .55), a=(-math.pi - .05, .1), born=(0, .03), grav=320, flat=.9)
    for t in ts:
        B, L = HD(420, 300, 210, 246, px), HD(420, 300, 210, 246, px)
        hit = math.exp(-(t / .06) ** 2)
        gone = smooth(prog(t, 1.20, 1.58))
        out = 1 - gone
        rise = lambda lag: 1 - (1 - clamp((t - lag + .02) / .26)) ** 2.4 * math.cos(clamp((t - lag) / .26) * .9)
        fade = lambda X, Y: 1.0 if gone <= 0 else sstep(gone * 1.25 - .15, gone * 1.25 + .05, sample('cloud', X / 90, Y / 90, 5) * .62 + .38 * np.clip(1 + Y / 220, 0, 1))
        u = t / LOOP
        k = out3(clamp(t / .5)) * (1 - smooth(prog(t, 1.02, 1.26)))
        sx, sy = 34, -150 + 50 * (1 - out3(clamp((t - .05) / .6)))
        rho = np.hypot(B.X - sx, B.Y - sy)
        disc = np.clip((40 - rho) * B.k * .4 + .5, 0, 1) * min(1, k * 2.2)                    # the sun behind it
        rays(B, sx, sy, 215, (.42 + .5 * hit) * k, t * .4, SUN, 4, inner=.20, n=1.4)
        B.cover(disc * .95, hexc('ff9a3c') * .9 + (hexc('ffe2a0') * .9 - hexc('ff9a3c') * .5) * np.clip((sy + 34 - B.Y) / 70, 0, 1)[..., None])
        B.add(heat((np.exp(-((rho - 39) / 2.2) ** 2) * .8 + np.exp(-(rho / 40) ** 4) * .28) * k, SUN))
        for i, (x, h, w, seed, tr, hz, lag) in enumerate(RANGE):
            g = rise(lag)
            if t < lag:
                continue
            lay(B, spr(i), x, FOOT[i], 1, fade, 1, 1.3 * math.exp(-t * 3.2) + .22, t, 1 + .7 * hit, (1 - g) * h * 1.05 + 1.5 * math.sin(t * 100 + i) * (1 - g))
            if i == 1:
                clouds(B, -34, 24, 165, u, 3, .92 * k * clamp((t - .15) / .2))
            if i == 3:
                clouds(B, -18, 20, 150, u, 6, .90 * k * clamp((t - .15) / .2))
        clouds(B, 2, 15, 170, -u, 9, .88 * k * clamp((t - .12) / .2))
        cracks(L, 28, 0, 130, out3(clamp(t / .12)), 1.1 * math.exp(-t * 2.4) * out, SUN, 9, 11, dark=.0)
        for b, s in ((0, 1.0), (.09, .6)):
            z = clamp((t - b) / .55)
            if 0 < z < 1:
                shock(L, 28, 0, 20 + 176 * out3(z), 22 * (1 - z) + 2, 1.6 * s * (1 - z) ** 1.4, t, SUN, FLAT, 3)
        z = clamp(t / .7)                                                      # dust rolls off with it
        q, th = np.hypot(L.X - 10, L.Y / FLAT), np.arctan2(L.Y / FLAT, L.X - 10) / TAU
        n = sample('cloud', th * 3, q / 160 - t, 4)
        L.cover(np.exp(-((q - 60 - 130 * out3(z)) / 26) ** 2) * sstep(.42, .75, n) * .55 * (1 - z) * (L.Y > -8), hexc('cbb08a') * .7)
        rays(L, 28, 0, 130, 1.1 * hit, t, SUN, 5, inner=.1)
        flare(L, 28, -2, 150, 1.6 * hit, SUN, (0, math.pi / 2))
        kit.rocks(L, db.at(t, 6, 0, 6, fade=(.7, 1.1)), .55, GOLD * 1.3, (28, -6, 36), albedo=(.17, .13, .10))
        sparks(L, sp.at(t, 28, 0, floor=12), SUN, 2.0)
        yield B, L


_r = random.Random(6)
TEETH = [(TAU * (i + .5) / 9 + _r.uniform(-.1, .1), _r.uniform(22, 34), _r.uniform(6.5, 9), 40 + i) for i in range(9)]
_T = {}


def tooth(i):
    if i not in _T:
        a, h, w, seed = TEETH[i]
        _T[i] = pillar(w, h, seed, -1)
    return _T[i]


def ward(ts, px=1.5):
    """as long as nothing moves him: teeth of the mountain round his feet, cloud between them, its outline breathing behind. Loops"""
    for t in ts:
        B, L = HD(300, 230, 150, 192, px), HD(300, 230, 150, 192, px)
        u = t / LOOP
        br = .5 + .5 * math.cos(TAU * u)
        brush(B, 2, .80 + .30 * br, 0, .74, ink=.42)
        for A, front in ((B, False), (L, True)):
            for i in sorted(range(9), key=lambda i: math.sin(TEETH[i][0])):
                a, h, w, _ = TEETH[i]
                if (math.sin(a) > 0) == front:
                    lay(A, tooth(i), math.cos(a) * 62, math.sin(a) * 62 * FLAT + 2, .92 if not front else .62, glow=.5 + .8 * (.5 + .5 * math.cos(TAU * u - i * 1.7)))
            rho, th = np.hypot(A.X, A.Y / FLAT), np.arctan2(A.Y / FLAT, A.X) / TAU
            n = sample('cloud', th * 2 + u, rho / 150 + .2, 4) * .6 + sample('fine', th * 3 - u, rho / 90, 6) * .4
            m = np.exp(-((rho - 64) / 17) ** 2) * sstep(.40, .72, n) * ((A.Y > 0) == front)
            A.cover(m * .62, hexc('b7a894') * .55 + CLOUD * (.30 + .5 * n)[..., None])
            A.add(heat(np.exp(-((rho - 76) / 1.6) ** 2) * (.25 + .8 * sample('ridge', th * 3 - u, np.float32(.4), 5)) * ((A.Y > 0) == front), SUN))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'han-ult-gather': dict(fn=gather, ts=S(0, 24 * F), ms=1000 / 30),
    'han-ult-peaks': dict(fn=peaks, ts=S(0, 48 * F), ms=1000 / 30, split=True),
    'han-ult-ward': dict(fn=ward, ts=[LOOP * i / 32 for i in range(32)], ms=75, split=True),
}
