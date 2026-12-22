"""Crystals that break: Nyra's mountain of amethyst with its crown, Mirelle's cage of ice and the cuff on a rooted enemy.
What bursts is cut beforehand into the very cells it falls apart in, so cracks and shards are the same thing."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import solid as B
import studio as S
from b_gems import ICE, LILAC
from b_ground import hold_floor
from kit import clamp, hexc, out3, prog, smooth

def amethyst():
    """deep plum in its shadows, nearly white where a face meets the light"""
    return S.gem('amethyst', hexc('9a4cf6'), hexc('a94dff'), 1.54, .035, .62, veins=.7, core=.45, edge=1.0, lines=1.1)


def room_violet():
    S.sky(hexc('d8b8ff') * 1.3, hexc('2a0c5c') * .5, hexc('030008'), 1.0, ((-2.3, .45, .16, .8, (9, 8.4, 11)), (-.75, .3, .10, .7, (4, 2.6, 7)), (1.3, .7, .35, .35, (4, 3, 5.4)), (-1.5, -.35, .5, .10, (1.6, .6, 2.8))))


def clear_ice():
    return S.gem('ice', hexc('8cd6ff'), hexc('5cbcff'), 1.31, .04, .66, veins=.7, core=.55, edge=.9, lines=1.2)


def room_ice():
    S.sky(hexc('d8f2ff') * 1.35, hexc('16458c') * .55, hexc('010814'), 1.0, ((-2.3, .45, .16, .8, (9.5, 10, 11)), (-.75, .3, .10, .7, (2.6, 4.4, 7)), (1.3, .7, .35, .35, (3.4, 4.6, 5.4)), (-1.5, -.35, .5, .10, (.8, 1.6, 2.8))))


def key(col, e=3.4):
    B.light('SUN', (-70, -60, 80), col, e)
    B.light('SUN', (90, 20, 10), col, e * .45)


UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)                                  # what one unit of height / of depth measures on the canvas


def solid(name, pts, mat, bevel=.4):
    """convex hull of a cloud of points; origin in its middle"""
    pts = np.asarray(pts, float)
    c = pts.mean(0)
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(Vector(p - c))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges)
    return S.obj(name, bm, mat, bevel=bevel, seg=1), c


def cells(pts, n, rnd, at=None):
    """a convex solid (its corners) broken in n convex pieces; at = where it is struck, pieces are smaller there"""
    from scipy.spatial import ConvexHull, HalfspaceIntersection
    pts = np.asarray(pts, float)
    eq = np.unique(ConvexHull(pts).equations.round(6), axis=0)
    lo, hi = pts.min(0), pts.max(0)
    seeds = []
    while len(seeds) < n:
        p = np.array([rnd.uniform(a, b) for a, b in zip(lo, hi)])
        if at is not None and rnd.random() < .45:
            p = np.asarray(at) + (p - np.asarray(at)) * .45
        if (eq[:, :3] @ p + eq[:, 3] < -.6).all() and all(np.linalg.norm(p - q) > .8 for q in seeds):
            seeds.append(p)
    out = []
    for i, p in enumerate(seeds):
        hs = [eq]
        for j, q in enumerate(seeds):
            if i != j:
                d = q - p
                hs.append(np.append(d, -d @ (p + q) / 2)[None])
        try:
            v = HalfspaceIntersection(np.vstack(hs), p).intersections
        except Exception:
            continue
        v = np.unique(v[np.isfinite(v).all(1)].round(3), axis=0)
        if len(v) > 3:
            out.append(v)
    return out


def corners(o):
    return [np.array(o.matrix_world @ v.co) for v in o.data.vertices]


def frame(d, roll=0.0):
    return Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


def pose(o, loc, m, s=1.0, glow=1.0, show=True):
    s = s if hasattr(s, '__len__') else (s, s, s)
    o.hide_render = not show or min(s) <= .01
    if not o.hide_render:
        o.matrix_world = Matrix.Translation(loc) @ m @ Matrix.Diagonal((*s, 1))
        o.color = (1, 1, 1, glow)


class Shard:
    """one cell: where it sat, how it flies"""

    def __init__(self, name, pts, mat, rnd, away, speed, lift, life, near=None, spin=9):
        self.o, c = solid(name, pts, mat)
        self.c = Vector(c)
        d = Vector((c[0] - away[0], c[1] - away[1], 0))
        d = d.normalized() if d.length > .5 else Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized()
        self.v = d * rnd.uniform(*speed) + Vector((0, 0, rnd.uniform(*lift)))
        self.ax, self.w = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(-spin, spin)
        self.lf, self.near = rnd.uniform(*life), c[1] < away[1] if near is None else near

    def at(self, q, gap, glow, show, g=620):
        """q = seconds since the break (<= 0: in place, gap = how far the cracks have opened)"""
        q = max(0, q)
        k = q / self.lf
        p = self.c + self.v * q * (1 - .30 * min(1, k)) - Vector((0, 0, g * q * q / 2))
        s = (1 - gap) * (1 - smooth(clamp((k - .35) / .65)))
        pose(self.o, p, Quaternion(self.ax, self.w * q).to_matrix().to_4x4(), s, glow, show and k < 1)


# ------------------------------------------------------------------ Nyra
def mountain(mat):
    """tip at the origin, growing up +z: the great crystal and what has grown on it"""
    big = S.crystal('big', 200, 39, mat, 4, .50, 6, .84, 1.0)                # its long point is the foot
    big.matrix_world = Matrix.Translation((0, 0, 168)) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Diagonal((1, 1, .84, 1))
    cap = S.crystal('cap', 62, 39, mat, 4, .30, 6, .86, 1.0)
    cap.matrix_world = Matrix.Translation((0, 0, 164)) @ Matrix.Scale(-1, 4, (0, 1, 0))
    P = [big, cap]
    rnd = random.Random(8)
    for i in range(13):                                                      # daughters: rooted in its sides, most of them looking down
        a = i * 2.39996 + .4
        z = 78 + 92 * (i + .5) / 13
        ln, r = min(z * .82, rnd.uniform(54, 96)), rnd.uniform(9, 16)
        dn = -1 if i % 4 else 1
        d = Vector((math.cos(a) * (.16 if dn < 0 else .40), math.sin(a) * (.16 if dn < 0 else .40), dn))
        o = S.crystal(f'd{i}', ln, r, mat, i + 11, rnd.uniform(.5, .66), 6, .7, .7)
        w = 39 * clamp(z / 95) * .74
        o.matrix_world = Matrix.Translation((math.cos(a) * w, math.sin(a) * w, z)) @ frame(d, i)
        P.append(o)
    return P


def nyra_fall(quick):
    """the mountain on its way down: its point on the origin"""
    import nyrault as V
    px = S.scene(*V.MOUNT, quick, samples=20)
    room_violet()
    key(hexc('fff2ff'), 3.4)
    P = mountain(amethyst())
    base = [o.matrix_world.copy() for o in P]
    heart = B.light('POINT', (0, -70, 40), LILAC, 2.4e5, 14)

    def update(t):
        R = Matrix.Rotation(.30 + t * .9, 4, 'Z')
        for o, m in zip(P, base):
            o.matrix_world = R @ m
            o.color = (1, 1, 1, .55 + 1.1 * clamp((t - .2) / .25))
        heart.data.energy = 1.4e5 + 3.4e5 * clamp((t - .2) / .25) ** 2
    ts, im = S.run(V.JOBS['nyra-ult-fall']['ts'], update, quick)
    return ts, px, im


def nyra_lone(quick):
    """a small crystal, both ends pointed, in eight turns"""
    px = S.scene(24, 60, 12, 30, quick, samples=24)
    room_violet()
    key(hexc('fff2ff'), 3.4)
    o = S.crystal('l', 30, 6.4, amethyst(), 9, .42, 6, .9, .5, double=True)

    def update(i):
        pose(o, (0, 0, 6), Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Rotation(i * math.tau / 48, 4, 'Z'), 1, 1.0)
    ts, im = S.run(range(8), update, quick)
    return ts, px, im


def nyra_crash(near):
    def f(quick):
        import nyrault as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=18, bounces=5)
        room_violet()
        hold_floor()
        key(hexc('fff2ff'), 3.4)
        mat = amethyst()
        flash = B.light('POINT', (0, -60, 40), LILAC, 0, 16)
        rnd = random.Random(5)
        L = []                                                               # (object, foot, direction, start, near)
        for i in range(24):
            a = math.tau * (i + rnd.uniform(-.25, .25)) / 24
            r = rnd.uniform(.62, 1.06)
            low = clamp(math.sin(a) * 1.4)                                   # those before the enemies stay low
            h = rnd.uniform(48, 104) * (1 - .52 * low)
            ln = rnd.uniform(.22, .55)
            foot = Vector((math.cos(a) * 112 * r, -math.sin(a) * 118 * r, -6))
            o = S.crystal(f'k{i}', h, rnd.uniform(8, 14) * (1 - .15 * low), mat, i + 40, rnd.uniform(.5, .7), 6, .8, .7)
            L.append((o, foot, Vector((math.cos(a) * ln, -math.sin(a) * ln, 1)).normalized(), .012 * rnd.random() + .035 * r, math.sin(a) > .25))
        for i in range(12):                                                  # a skirt of points round the mountain's foot
            a = math.tau * (i + rnd.uniform(-.3, .3)) / 12
            foot = Vector((math.cos(a) * 40, -math.sin(a) * 40, -4))
            o = S.crystal(f'f{i}', rnd.uniform(30, 58), rnd.uniform(6, 10), mat, i + 80, .6, 6, .8, .6)
            L.append((o, foot, Vector((math.cos(a) * .55, -math.sin(a) * .55, 1)).normalized(), .02, False))
        for o, foot, d, *_ in L:
            o.matrix_world = Matrix.Translation(foot) @ frame(d, foot.x)
        shards = []
        for i, (o, foot, d, b, nr) in enumerate(L):
            if nr == near:
                for j, c in enumerate(cells(corners(o), 5, rnd)):
                    shards.append(Shard(f's{i}_{j}', c, mat, rnd, (0, 0), (30, 170), (60, 260), (.26, .46), nr))
        lean = Matrix.Translation((0, 0, -46)) @ Matrix.Rotation(.05, 4, 'Y') @ Matrix.Rotation(.75, 4, 'Z')
        M = mountain(mat)
        for o in M:
            o.matrix_world = lean @ o.matrix_world
        bpy.context.view_layer.update()
        split = []
        for i, o in enumerate(M):
            for j, c in enumerate(cells(corners(o), 34 if i == 0 else 9 if i == 1 else 4, rnd, (0, 0, 20) if i == 0 else None)):
                split.append(Shard(f'm{i}_{j}', c, mat, rnd, (0, 0), (40, 230), (-40, 300), (.28, .50)))
        for s in split:
            s.o.hide_render = True
        split = [s for s in split if s.near == near or not near]
        rest = [o.matrix_world.copy() for o in M]

        def update(t):
            q = t - V.STAND
            hit, pop = math.exp(-t * 11), math.exp(-abs(q) * 18) * (q > -.05)
            swell = clamp(t / V.STAND) ** 2.4 if q <= 0 else 0
            glow = .42 + 2.4 * hit + 1.0 * swell + 2.2 * pop
            for o, foot, d, b, nr in L:
                g = out3(clamp((t - b) / .10)) + .06 * math.sin(math.pi * clamp((t - b) / .2))
                pose(o, foot, frame(d, foot.x), (min(1, .35 + .75 * g),) * 2 + (g,), glow * .9, nr == near and q < .02 and t > b)
            drop = 40 * (1 - out3(clamp(t / .035)))
            crk = smooth(prog(t, .10, V.STAND - .04))
            whole = crk <= 0
            for o, m in zip(M, rest):
                o.matrix_world = Matrix.Translation((0, 0, drop)) @ m
                o.color = (1, 1, 1, glow)
                o.hide_render = not (whole and not near)
            for s in split:
                s.at(q, .004 + .034 * crk, glow * (1 + .7 * crk), (not whole) and (not near if q <= 0 else s.near == near))
            for s in shards:
                s.at(q - .02, 0, glow, q >= .02)
            flash.data.energy = 9e5 * hit + 5e5 * pop + 2.2e5 * swell + 5e4
        ts, im = S.run(V.JOBS['nyra-ult-crash']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Mirelle
ROWS = (0.0, .13, .30, .50, .70, .87, 1.0)


def section(r, t, lock, V):
    """corners of one rib, row by row: a hewn blade with its edge outward"""
    a, h, w, ln, b, i = r
    bend = smooth(clamp((t - b - .05) / (lock - .06)))
    rnd = random.Random(i * 7 + 1)
    step = [rnd.uniform(.86, 1.16) for _ in ROWS]
    off = [rnd.uniform(-1, 1) for _ in ROWS]

    def P(k):
        rad = 1 + .22 * (1 - bend) * k - (.93 * bend) * k ** 2.1 + .12 * math.sin(k * math.pi)
        an = a + ln * k * bend
        return Vector((math.cos(an) * V.RX * rad, -math.sin(an) * V.RY / FL * rad, (h * math.sin(k * 1.45) / math.sin(1.45)) / UP))
    out = []
    for j, k in enumerate(ROWS):
        p = P(k)
        d = (P(min(1, k + .02)) - P(max(0, k - .02))).normalized()
        side = d.cross(Vector((p.x, p.y, 0)).normalized() if k < .9 else Vector((math.cos(a), -math.sin(a), 0))).normalized()
        o = side.cross(d).normalized()                                       # away from the middle of the cage
        if o.dot(Vector((math.cos(a), -math.sin(a), .3))) < 0:
            o, side = -o, -side
        s = w * (1.55 - .50 * k) * max(.02, 1 - k ** 2.2) * step[j]
        out.append([p + side * s * 1.05 + o * s * .1, p + side * s * .28 * (1 + .3 * off[j]) + o * s * 1.05, p - side * s * .95, p - side * s * .30 - o * s * .75, p + side * s * .5 - o * s * .65])
    return out


class Rib:
    def __init__(self, r, mat):
        self.r = r
        n, m = len(ROWS), 5
        F = [tuple(range(m))[::-1], tuple((n - 1) * m + i for i in range(m))]
        F += [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(n - 1) for i in range(m)]
        self.o = B.mesh(f'rib{r[5]}', [(0, 0, j) for j in range(n * m)], F, mat)
        bv = self.o.modifiers.new('b', 'BEVEL')
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = .35, 1, 'ANGLE', math.radians(28)
        rnd = random.Random(r[5] + 50)
        self.th = [(S.crystal(f'th{r[5]}{j}', rnd.uniform(15, 27), rnd.uniform(2.6, 4.2), mat, r[5] * 5 + j, .5, 5, .9, .3), 1 + j, rnd.uniform(-.7, .7), rnd.uniform(.3, .9)) for j in range(4)]

    def set(self, t, lock, V, glow, show):
        g = out3(clamp((t - self.r[4]) / .11))
        rows = section(self.r, t, lock, V)
        co = np.empty((len(ROWS) * 5, 3), np.float32)
        for j, row in enumerate(rows):                                       # it comes out of the ground point first
            f = j / (len(rows) - 1) * g
            a, u = min(len(rows) - 2, int(f * (len(rows) - 1))), 0
            u = f * (len(rows) - 1) - a
            for i in range(5):
                p = rows[a][i].lerp(rows[a + 1][i], u)
                mid = sum((rows[a][q].lerp(rows[a + 1][q], u) for q in range(5)), Vector()) / 5
                k = j / (len(rows) - 1)
                co[j * 5 + i] = mid + (p - mid) * (1 if g > .98 else max(.02, 1 - k ** 2.2) / max(.02, 1 - (k * g) ** 2.2))
        self.o.data.vertices.foreach_set('co', co.ravel())
        self.o.data.update()
        self.o.hide_render = not show or g <= .03
        self.o.color = (1, 1, 1, glow)
        for o, j, s, up in self.th:                                          # thorns off its edge
            k = out3(clamp((t - self.r[4] - .06 - .015 * j) / .09))
            p = rows[j][1]
            d = (rows[j][1] - sum(rows[j], Vector()) / 5).normalized() + Vector((0, 0, up)) + (rows[j][0] - rows[j][2]).normalized() * s
            pose(o, p - d.normalized() * 3, frame(d, s * 5), (k, k, k), glow, show and k > .02)


def mirelle_cage(near):
    def f(quick):
        import mirelle2 as V
        px = S.scene(*V.CAGE, quick, tilt=True, samples=18, bounces=5)
        room_ice()
        hold_floor()
        key(hexc('f6fcff'), 3.4)
        mat = clear_ice()
        lamp = B.light('POINT', (0, 0, 60), ICE, 0, 14)
        rnd = random.Random(8)
        side = lambda a: (math.sin(a) > 0) == near
        R = [Rib(r, mat) for r in V.RIBS if side(r[0])]
        small = []
        for i in range(30):
            a = math.tau * i / 30 + rnd.uniform(-.1, .1)
            q = rnd.uniform(.88, 1.20)
            if side(a):
                d = Vector((math.cos(a) * rnd.uniform(.3, .9), -math.sin(a) * rnd.uniform(.3, .9), 1)).normalized()
                small.append((S.crystal(f'sm{i}', rnd.uniform(16, 38), rnd.uniform(3, 6), mat, i + 60, .55, 6, .8, .4), Vector((math.cos(a) * V.RX * q, -math.sin(a) * V.RY / FL * q, -2)), d, .01 * (i % 5)))
        bits = []
        for r in R:                                                          # every length between two rows breaks in two
            rows = section(r.r, V.BURST, V.LOCK, V)
            for j in range(len(rows) - 1):
                pts = [np.array(p) for p in rows[j] + rows[j + 1]]
                try:
                    cc = cells(pts, 2 if j < 4 else 1, rnd)
                except Exception:
                    cc = [np.array(pts)]
                for m, c in enumerate(cc):
                    bits.append(Shard(f'b{r.r[5]}_{j}_{m}', c, mat, rnd, (0, 0), (60, 260), (-30, 190), (.24, .42), near))

        def update(t):
            q = t - V.BURST
            lock, pop = math.exp(-((t - V.LOCK) / .045) ** 2), math.exp(-abs(q) * 20) * (q > -.05)
            glow = .55 + 1.5 * lock + 1.8 * pop + .25 * math.exp(-t * 12)
            for r in R:
                r.set(t, V.LOCK, V, glow, q < .012)
            gone = smooth(prog(q, .10, .32))
            for o, p, d, b in small:
                g = out3(clamp((t - b) / .10))
                pose(o, p, frame(d, p.x), (1 - .7 * gone, 1 - .7 * gone, g * (1 - gone)), glow * .9, g * (1 - gone) > .03)
            for s in bits:
                s.at(q, 0, glow, q >= .012, 700)
            lamp.data.energy = 5e5 * lock + 6e5 * pop + 6e4
        ts, im = S.run(V.JOBS['mirelle-s2-cage']['ts'], update, quick)
        return ts, px, im
    return f


def mirelle_cuff(quick):
    import mirelle2 as V
    px = S.scene(*V.CUFF, quick, tilt=True, samples=18, bounces=5)
    room_ice()
    hold_floor()
    key(hexc('f6fcff'), 3.4)
    mat = clear_ice()
    lamp = B.light('POINT', (0, -50, 30), ICE, 0, 8)
    rnd = random.Random(4)
    C = []
    for i in range(16):
        a = math.tau * (i + rnd.uniform(-.2, .2)) / 16
        nr = math.sin(a) > -.1
        d = Vector((-math.cos(a) * .10 + rnd.uniform(-.2, .2), math.sin(a) * .10, 1)) if i % 2 else Vector((math.cos(a) * .8, -math.sin(a) * .8, 1))
        C.append((S.crystal(f'c{i}', (rnd.uniform(18, 30) if i % 2 else rnd.uniform(12, 19)) * (1 if nr else .7), rnd.uniform(5, 7.5), mat, i + 3, rnd.uniform(.5, .7), 6, .85, .4), Vector((math.cos(a) * 25, -math.sin(a) * 26, -2)), d.normalized(), .012 * (i % 4)))
    for o, p, d, _ in C:
        o.matrix_world = Matrix.Translation(p) @ frame(d, p.x)
    bits = [Shard(f's{i}_{j}', c, mat, rnd, (0, 0), (30, 130), (30, 170), (.12, .20), True) for i, (o, *_r) in enumerate(C) for j, c in enumerate(cells(corners(o), 4, rnd))]

    def update(t):
        q = t - .80
        hit, pop = math.exp(-t * 14), math.exp(-abs(q) * 22) * (q > -.05)
        glow = .50 + 1.6 * hit + 1.7 * pop
        for o, p, d, b in C:
            g = out3(clamp((t - b) / .12)) + .06 * math.sin(math.pi * clamp((t - b) / .24))
            pose(o, p, frame(d, p.x), (min(1, .4 + .7 * g),) * 2 + (g,), glow, q < 0 and g > .03)
        for s in bits:
            s.at(q, 0, glow, q >= 0, 700)
        lamp.data.energy = 1.5e5 * hit + 1.6e5 * pop + 1.4e4
    ts, im = S.run(V.JOBS['mirelle-s2-cuff']['ts'], update, quick)
    return ts, px, im


SCENES = {'nyra-mount': nyra_fall, 'nyra-lone': nyra_lone, 'nyra-crash-far': nyra_crash(False), 'nyra-crash-near': nyra_crash(True),
          'mirelle-cage-far': mirelle_cage(False), 'mirelle-cage-near': mirelle_cage(True), 'mirelle-cuff': mirelle_cuff}
