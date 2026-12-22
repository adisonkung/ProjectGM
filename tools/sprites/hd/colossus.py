"""Three guardians as signed-distance sculptures, ray-marched to normal / material / occlusion maps: a general in Chinese plate behind
a tiger shield (six heights of the shield), a stone knight on his hammer, a soldier of the wall.
the maps are made on first use and kept in the cache outside Git; python colossus.py sheet.jpg shows the clay. x right, y away from the eye, z up; 1 unit = 1 atlas px"""
import math
import os

import numba as nb
import numpy as np

import tiger

ELL, BOX, CAP, CYL, TOR = range(5)
GOLD, PLATE, CLOTH, FACE, EYE, PLUME, BEAST, STEEL, LEATHER = range(1, 10)
LIFTS = (0, .2, .4, .6, .8, 1)


def rot(yaw=0, pitch=0, roll=0):
    """about z, x, y (degrees)"""
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return Z @ Y @ X


class Clay:
    def __init__(self):
        self.p = []

    def add(self, kind, c, s, mat, k=0.0, r=0.0, R=None, r2=0.0, mirror=False):
        """ELL s = radii; BOX s = half sizes, r = rounding; CAP c..s = the two ends, r, r2; CYL s = (radius, -, half height); TOR s = (ring radius, thickness, height factor)"""
        for m in ((1, -1) if mirror else (1,)):
            c2, s2, R2 = np.array(c, float), np.array(s, float), np.eye(3) if R is None else np.array(R)
            if m < 0:
                c2[0] *= -1
                if kind == CAP:
                    s2[0] *= -1
                M = np.diag([-1, 1, 1])
                R2 = M @ R2 @ M
            if kind == CAP:
                mid = (c2 + s2) / 2
                bound = np.linalg.norm(c2 - s2) / 2 + max(r, r2)
            else:
                mid, bound = c2, (s2[0] + s2[1] if kind == TOR else np.linalg.norm(s2)) + r
            self.p.append([kind, *c2, *s2, r, r2, k, mat, *R2.T.ravel(), *mid, bound])
        return self

    def limb(self, pts, rs, mat, k=0.0, mirror=False):
        for a, b, r, q in zip(pts, pts[1:], rs, rs[1:]):
            self.add(CAP, a, b, mat, k, r, r2=q, mirror=mirror)
        return self

    def arr(self):
        return np.array(self.p, np.float64)


@nb.njit(fastmath=True, cache=True)
def field(x, y, z, P, S, TP, TT):
    d, m = 1e9, 0.0
    for i in range(P.shape[0]):
        q = P[i]
        k = q[9]
        far = math.sqrt((x - q[20]) ** 2 + (y - q[21]) ** 2 + (z - q[22]) ** 2) - q[23]
        if far > d + k:
            continue
        kind = int(q[0])
        px, py, pz = x - q[1], y - q[2], z - q[3]
        if kind == 2:
            ux, uy, uz = q[4] - q[1], q[5] - q[2], q[6] - q[3]
            h = min(max((px * ux + py * uy + pz * uz) / (ux * ux + uy * uy + uz * uz + 1e-9), 0.0), 1.0)
            e = math.sqrt((px - ux * h) ** 2 + (py - uy * h) ** 2 + (pz - uz * h) ** 2) - (q[7] + (q[8] - q[7]) * h)
        else:
            a = q[11] * px + q[12] * py + q[13] * pz
            b = q[14] * px + q[15] * py + q[16] * pz
            c = q[17] * px + q[18] * py + q[19] * pz
            if kind == 0:
                n = math.sqrt((a / q[4]) ** 2 + (b / q[5]) ** 2 + (c / q[6]) ** 2)
                g = math.sqrt((a / q[4] ** 2) ** 2 + (b / q[5] ** 2) ** 2 + (c / q[6] ** 2) ** 2) + 1e-9
                e = n * (n - 1) / g if n > 1e-6 else -min(q[4], q[5], q[6])
            elif kind == 1:
                a, b, c = abs(a) - q[4] + q[7], abs(b) - q[5] + q[7], abs(c) - q[6] + q[7]
                e = math.sqrt(max(a, 0) ** 2 + max(b, 0) ** 2 + max(c, 0) ** 2) + min(max(a, max(b, c)), 0.0) - q[7]
            elif kind == 3:
                a, c = math.sqrt(a * a + b * b) - q[4] + q[7], abs(c) - q[6] + q[7]
                e = math.sqrt(max(a, 0) ** 2 + max(c, 0) ** 2) + min(max(a, c), 0.0) - q[7]
            else:
                a = math.sqrt(a * a + b * b) - q[4]
                c = c / q[6]
                e = (math.sqrt(a * a + c * c) - q[5]) * min(1.0, q[6])
        if k > 0 and d < 1e8:
            h = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = q[10]
            d = min(d, e) - h * h * k * .25
        elif e < d:
            d, m = e, q[10]
    if S[0] > 0:                                                              # a kite shield with a beast on it: (half width, foot, height, y, bow, thickness, beast size, beast z)
        w0, z0, h, y0, bow, th, bs, bz = S[0], S[1], S[2], S[3], S[4], S[5], S[6], S[7]
        v = (z - z0) / h
        if v < .42:
            w = w0 * math.sqrt(max(1 - ((.42 - v) / .42) ** 2, 0.0)) ** 1.25 if v > 0 else 0.0
        else:
            w = w0 * (1 - .10 * max(0.0, v - .8) / .2)
        top = z - z0 - h + 5 * (x / w0) ** 2 * 1.4 - 5
        e1 = max((abs(x) - w) * .72, top, -(z - z0))
        yy = y - y0 - x * x / bow
        t = th + (2.6 if e1 > -6.5 else 0.0) + (1.2 if -11.5 < e1 < -9 else 0.0)
        e = max(e1, abs(yy) - t) * .8
        if e < d:
            d, m = e, (1.0 if e1 > -7 or (-11.8 < e1 < -8.7) else 2.0)
        if bs > 0:
            far = math.sqrt(x * x + (y - y0) ** 2 + (z - bz) ** 2) - 1.9 * bs
            if far < d:
                e, mt = tiger.field(-(y - y0) / bs + .50, x / bs, (z - bz) / bs, TP, TT)
                e *= bs
                if e < d:
                    d, m = e, 5.0 if mt == 2 else (3.0 if mt == 5 else 7.0)
    return d, m


@nb.njit(parallel=True, fastmath=True, cache=True)
def march(W, H, sc, ox, oy, R, P, S, TP, TT, near, far, ao_):
    out = np.zeros((H, W, 8), np.float32)
    for j in nb.prange(H):
        for i in range(W):
            sx, sz = (i + .5 - ox) / sc, -(j + .5 - oy) / sc
            t = near
            for _ in range(140):
                x = R[0, 0] * sx + R[0, 1] * t + R[0, 2] * sz
                y = R[1, 0] * sx + R[1, 1] * t + R[1, 2] * sz
                z = R[2, 0] * sx + R[2, 1] * t + R[2, 2] * sz
                d, m = field(x, y, z, P, S, TP, TT)
                if d < .04:
                    e = .12
                    gx = field(x + e, y, z, P, S, TP, TT)[0] - field(x - e, y, z, P, S, TP, TT)[0]
                    gy = field(x, y + e, z, P, S, TP, TT)[0] - field(x, y - e, z, P, S, TP, TT)[0]
                    gz = field(x, y, z + e, P, S, TP, TT)[0] - field(x, y, z - e, P, S, TP, TT)[0]
                    n = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
                    gx, gy, gz = gx / n, gy / n, gz / n
                    ao = 0.0
                    for k in range(1, 6):
                        h = ao_ * k
                        ao += (h - field(x + gx * h, y + gy * h, z + gz * h, P, S, TP, TT)[0]) / 2 ** k / ao_
                    out[j, i, 0] = R[0, 0] * gx + R[1, 0] * gy + R[2, 0] * gz
                    out[j, i, 1] = R[0, 1] * gx + R[1, 1] * gy + R[2, 1] * gz
                    out[j, i, 2] = R[0, 2] * gx + R[1, 2] * gy + R[2, 2] * gz
                    out[j, i, 3], out[j, i, 4], out[j, i, 5] = x, y, z
                    out[j, i, 6] = m
                    out[j, i, 7] = max(0.0, 1 - .42 * ao)
                    break
                t += d * .85
                if t > far:
                    break
    return out


def general(L):
    """L = how high he holds the shield"""
    c = Clay()
    up = 58 * L
    c.add(ELL, (0, 10, 52), (58, 30, 74), CLOTH)                                # robe
    for i, (x, w) in enumerate(((0, 17), (27, 15), (50, 13))):                  # tassets over it
        for j in range(3):
            c.add(BOX, (x, -18 + 6 * i, 92 - 19 * j), (w, 4, 12), PLATE, r=3, R=rot(yaw=22 * i, pitch=-9), mirror=x > 0)
    c.add(ELL, (0, 2, 128), (43, 27, 30), PLATE, 4)
    c.add(TOR, (0, 0, 106), (38, 6, 1.2), GOLD).add(ELL, (0, -34, 106), (13, 9, 11), BEAST)
    c.add(ELL, (0, 2, 160), (52, 30, 33), PLATE, 6)
    c.add(ELL, (0, -24, 152), (21, 9, 21), GOLD).add(TOR, (0, -31, 152), (15, 1.8, 1), PLATE, R=rot(pitch=90)).add(ELL, (0, -31, 152), (7, 4, 7), GOLD)   # the heart mirror
    c.limb([(14, -26, 166), (30, -21, 178), (36, -12, 186)], (3, 3, 3), GOLD, 0, True)                                       # its straps
    c.limb([(18, -25, 142), (34, -17, 134), (44, -6, 130)], (3, 3, 3), GOLD, 0, True)
    c.add(TOR, (0, 1, 187), (25, 8, 1.1), GOLD).add(TOR, (0, 1, 179), (34, 6, 1), LEATHER)
    c.add(CAP, (0, 2, 186), (0, -2, 204), FACE, r=14, r2=13)
    # face: an iron mask with a beard
    c.add(ELL, (0, -6, 209), (15.5, 17, 19), FACE).add(BOX, (0, -22, 207), (2.4, 4, 7), FACE, 3, r=1.8)
    c.add(CAP, (2.5, -22.5, 214.5), (12.5, -17, 218.5), FACE, 1.5, 2.6, r2=2.0, mirror=True).add(ELL, (8.5, -18, 205), (5, 4, 4), FACE, 3, mirror=True)
    c.add(ELL, (6.6, -20.6, 211.6), (3.1, 2.2, 1.5), EYE, R=rot(roll=-14), mirror=True)
    c.limb([(2, -21, 200), (9, -18, 196), (13, -12, 186)], (2.6, 2.6, .8), FACE, 1, True)
    for x in (-7, -3.5, 0, 3.5, 7):
        c.limb([(x, -19, 197), (x * 1.1, -22, 187), (x * .7, -19, 176)], (3.4, 3.0, .7), FACE, 2)
    # helmet
    c.add(ELL, (0, -1, 221), (20.5, 21.5, 20), PLATE).add(TOR, (0, -1, 219), (20.5, 3.4, 1.1), GOLD)
    c.add(BOX, (0, -21, 225), (7, 3, 8), GOLD, 2, r=2.5).add(ELL, (0, -24.5, 226), (3.2, 2.4, 3.8), EYE)
    for a in (0, 38, -38, 76, -76):
        x, y = math.sin(math.radians(a)), -math.cos(math.radians(a))
        c.limb([(x * 20, y * 21 - 1, 221), (x * 15, y * 16, 233), (x * 3, y * 4, 241.5)], (1.9, 1.7, 1.2), GOLD, .8)
    for j in range(4):                                                        # neck guard
        c.add(ELL, (17 + 3.4 * j, 5, 211 - 7.5 * j), (8 + 2 * j, 18, 6.0), PLATE, R=rot(roll=26), mirror=True)
        c.add(CAP, (15 + 4.0 * j, -12, 207 - 7.5 * j), (24 + 4.6 * j, 4, 203.5 - 7.5 * j), GOLD, r=1.6, r2=1.6, mirror=True)
    for q in (0, 1, 2, 3):                                                    # wings on the helmet
        c.limb([(19, -5 + 2 * q, 219 - 2 * q), (32 + 3 * q, -5 + 2 * q, 226 - 3 * q), (43 + 1.0 * q, -3 + 2 * q, 247 - 9 * q)], (3.4, 3.0, .7), GOLD, 1.6, True)
    c.add(CAP, (0, 0, 239), (0, 0, 249), GOLD, r=4.2, r2=2.4).add(ELL, (0, 0, 250), (6, 6, 3), GOLD)
    for i in range(9):                                                        # plume
        a = (i - 4) * .26
        c.limb([(0, 2, 251), (12 * math.sin(a), 6, 266), (26 * math.sin(a), 13, 274 + 8 * math.cos(a)), (40 * math.sin(a), 20, 262 + 22 * math.cos(a))], (3.2, 4.8, 4.2, .8), PLUME, 2)
    # arms
    sh, el, ha = (62, 4, 178 + 4 * L), (88 - 6 * L, -16 - 4 * L, 134 + 40 * L), (43, -47, 122 + up)
    c.add(CAP, sh, el, CLOTH, r=17, r2=15, mirror=True).add(CAP, el, ha, GOLD, 2, 14, r2=10, mirror=True)
    d = np.array(ha, float) - np.array(el, float)
    for f in (.25, .5, .75):
        p = np.array(el) + d * f
        c.add(CAP, p - d * .02, p + d * .02, PLATE, r=15.6 - 4 * f, r2=15.6 - 4 * f, mirror=True)
    c.add(ELL, el, (15, 15, 14), GOLD, 2, mirror=True)
    c.add(ELL, ha, (10, 11, 9), LEATHER, 1, mirror=True)
    for i in range(4):
        c.add(CAP, (ha[0] - 8 + 5 * i, ha[1] - 9, ha[2] + 3), (ha[0] - 8 + 5 * i, ha[1] - 10, ha[2] - 6), LEATHER, .8, 3.0, r2=2.6, mirror=True)
    for j, (dx, dz, a, b) in enumerate(((0, 8, 31, 19), (9, -9, 28, 16), (16, -25, 25, 14))):   # shoulder plates
        R = rot(roll=24 + 12 * j - 26 * L)
        x, z = 66 + dx * (1 - .4 * L), 183 + dz * (1 - .5 * L) + 6 * L
        c.add(ELL, (x, 0, z), (a, 27, b), PLATE, R=R, mirror=True)
        c.add(TOR, (x, 0, z - 3), (a - .5, 2.8, 1), GOLD, R=R @ np.diag([1, 27 / a, 1.0]), mirror=True)
    c.add(ELL, (74, -21, 194 + 6 * L), (13, 7, 12), GOLD, 1, mirror=True).add(TOR, (74, -27, 194 + 6 * L), (8, 1.6, 1), PLATE, R=rot(pitch=90), mirror=True).add(ELL, (74, -27, 194 + 6 * L), (4, 4, 4), GOLD, mirror=True)
    for i in range(13):                                                       # the beast's mane, combed back over the shield; the jaw stays free
        a = math.radians(-138 + 276 * i / 12)
        s_, c_ = math.sin(a), math.cos(a)
        r1 = 33 if i % 2 else 38
        c.limb([(s_ * 18, -57, 84 + up + c_ * 18), (s_ * 28 + c_ * 3, -62, 84 + up + c_ * 28 - s_ * 3), (s_ * r1 + c_ * 9, -59, 84 + up + c_ * r1 - s_ * 9)], (4.6, 4.0, .9), PLUME, 1.5)
    c.limb([(66, 4, 198 + 6 * L), (82, 6, 210 + 7 * L), (100, 8, 208 + 8 * L), (112, 8, 222 + 8 * L)], (6, 6, 4.4, .8), GOLD, 3, True)
    return c.arr(), np.array([47, up, 134, -55, 175, 3.4, 31, 84 + up], np.float64), tiger.build(math.radians(24))


def knight():
    c = Clay()
    c.add(BOX, (0, 0, 7), (38, 26, 7), STEEL, r=1.5).add(BOX, (0, 0, 17), (33, 22, 5), STEEL, r=1.5)
    c.limb([(13, 0, 22), (13, -1, 56), (11, 0, 90)], (9, 10, 12), STEEL, 2, True)
    c.add(ELL, (14, -9, 25), (9, 14, 6), STEEL, 2, mirror=True).add(ELL, (13, -10, 58), (8, 6, 9), STEEL, 1.5, mirror=True)
    for i in range(7):                                                        # surcoat in folds
        x = (i - 3) * 6.6
        c.limb([(x * .8, -9 + abs(x) * .15, 98), (x * 1.0, -13 + abs(x) * .2, 70), (x * 1.18, -12 + abs(x) * .22, 42)], (4.6, 5.0, 4.4), CLOTH, 3)
    c.add(ELL, (0, 1, 110), (25, 18, 22), STEEL, 4).add(ELL, (0, 0, 131), (30, 20, 21), STEEL, 5)
    c.add(TOR, (0, 0, 98), (23, 4, 1), GOLD).add(ELL, (0, -19, 98), (7, 5, 7), GOLD)
    c.add(ELL, (0, -19, 132), (9, 4, 10), GOLD, 1)
    c.add(TOR, (0, 0, 149), (16, 5, 1), STEEL)
    c.add(CYL, (0, -1, 167), (15, 0, 17), STEEL, 0, 2.5).add(ELL, (0, -1, 183), (14.5, 14.5, 6), STEEL, 1)   # great helm
    c.add(BOX, (0, -16, 164), (1.8, 2, 18), GOLD, r=1).add(TOR, (0, -1, 171), (15, 1.8, 1), GOLD)
    c.add(ELL, (6.5, -14.5, 167.6), (4.8, 2.6, 1.3), EYE, mirror=True)
    for i in range(9):                                                        # crown
        a = TAU_ * i / 9 + TAU_ / 36
        x, y = math.sin(a) * 14.5, -math.cos(a) * 14.5 - 1
        c.limb([(x, y, 183), (x * 1.18, y * 1.18, 194)], (2.6, .7), GOLD, .8)
    c.limb([(27, 0, 142), (38, -6, 116), (9, -27, 104)], (12, 10, 8), STEEL, 2, True)
    c.add(ELL, (33, 0, 145), (17, 17, 13), STEEL, R=rot(roll=24), mirror=True).add(ELL, (38, 0, 136), (14, 15, 9), STEEL, R=rot(roll=34), mirror=True)
    c.add(TOR, (33, 0, 143), (16.4, 1.8, 1), GOLD, R=rot(roll=24), mirror=True)
    c.add(ELL, (7, -30, 104), (8, 8, 8), LEATHER, 1, mirror=True)
    c.add(CAP, (0, -31, 40), (0, -31, 112), LEATHER, r=3.6, r2=3.6).add(ELL, (0, -31, 115), (6, 6, 6), GOLD)     # the hammer stands on its head
    c.add(BOX, (0, -31, 32), (24, 12, 13), STEEL, r=2.5).add(BOX, (17, -31, 32), (5, 14, 15), GOLD, r=2, mirror=True).add(ELL, (0, -43, 32), (8, 3, 8), GOLD)
    for i in range(9):                                                        # cloak
        x = (i - 4) * 9.5
        c.limb([(x * .62, 15, 146), (x * .95, 20, 90), (x * 1.18, 20, 26)], (6, 7, 7), CLOTH, 4)
    return c.arr(), np.zeros(8), tiger.build(0)


def soldier():
    c = Clay()
    c.limb([(7, 0, 0), (6, 0, 40)], (6, 7), CLOTH, 2, True)
    c.add(ELL, (0, 0, 56), (17, 12, 22), CLOTH, 3).add(ELL, (0, -1, 86), (9.5, 10, 11), FACE)
    c.add(ELL, (0, -1, 92), (12, 12.5, 10), STEEL).add(TOR, (0, -1, 91), (14, 2.2, .8), STEEL, 1)
    c.add(ELL, (4, -9.5, 87), (2, 1.6, 1.2), EYE, mirror=True)
    c.add(ELL, (17, 0, 70), (8, 8, 7), STEEL, 1, mirror=True)
    c.limb([(18, 0, 70), (27, -4, 54), (26, -12, 50)], (6, 5, 5), CLOTH, 1)
    c.add(CAP, (27, -13, -4), (27, -13, 132), LEATHER, r=1.9, r2=1.9).limb([(27, -13, 130), (27, -13, 140), (27, -13, 156)], (2.0, 4.6, .5), STEEL)
    return c.arr(), np.array([17, 4, 62, -19, 60, 1.8, 0, 0], np.float64), tiger.build(0)


TAU_ = 2 * math.pi
# name: (width, height, px per unit, origin x, origin y, pitch, builders)
SHOTS = {
    'general': (560, 700, 2.0, 280, 600, 7, [lambda q=q: general(q) for q in LIFTS]),
    'knight': (260, 500, 2.4, 130, 480, 10, [knight]),
    'soldier': (110, 270, 1.6, 48, 258, 10, [soldier]),
}


def load():
    f = os.path.join(os.environ.get('HD_CACHE', '/tmp/eldervane-hd'), 'colossus.npz')
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(__file__):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        t = f'{f}.{os.getpid()}.npz'
        np.savez_compressed(t, **main())
        os.replace(t, f)
    return np.load(f)


def main():
    a = {}
    for n, (w, h, sc, ox, oy, pitch, make) in SHOTS.items():
        R = tiger.view(0, math.radians(pitch))
        o = []
        for f in make:
            P, S, (TP, TT) = f()
            o.append(march(w, h, sc, ox, oy, R, P, S, TP, TT, -170.0, 170.0, 2.2))
        a[n] = np.stack(o).astype(np.float16)
    return a


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    a = main()
    print({k: v.shape for k, v in a.items()}, round(time.time() - t, 1), 's')
    if len(sys.argv) > 1:
        from PIL import Image
        r = []
        for b in (a['general'][0], a['general'][5], a['knight'][0], a['soldier'][0]):
            b = b.astype(np.float32)
            l = np.array([-.5, -.6, .65]) / np.linalg.norm([.5, .6, .65])
            s = (np.clip((b[..., :3] * l).sum(-1), 0, 1) * .8 + .2) * (.3 + .7 * b[..., 7])
            tint = np.array([[.2, .3, .2], [1, .75, .3], [.75, .12, .08], [.25, .1, .12], [.35, .33, .36], [1, 1, .6], [.9, .1, .1], [1, .8, .35], [.6, .65, .75], [.4, .25, .2]])[np.round(b[..., 6]).astype(int)]
            q = (s[..., None] * tint * 255).clip(0, 255).astype(np.uint8)
            q[b[..., 6] == 0] = (60, 90, 60)
            r.append(np.pad(q, ((700 - q.shape[0], 0), (0, 6), (0, 0))))
        Image.fromarray(np.hstack(r)).save(sys.argv[1])
