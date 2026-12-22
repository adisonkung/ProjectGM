"""Crystals: Nyra's comet, ring and geode; Mirelle's snow crest, ice spear and ice flower."""
import math
import random


import solid as B
import studio as S
from kit import clamp, hexc, out3, prog, smooth
from mathutils import Vector

PLUM, VIOLET, LILAC, PALE = hexc('3a0f78'), hexc('9a35ff'), hexc('d9a4ff'), hexc('fbf1ff')
DEEP, BLUE, ICE, WHITE = hexc('0a2f78'), hexc('2f9dff'), hexc('a9e6ff'), hexc('f4fdff')
F = 1 / 30
T = lambda n, d=F: [(i + .5) * d for i in range(n)]


def amethyst():
    return S.gem('amethyst', hexc('8a3cf0'), hexc('b45aff'), 1.54, .05, .40)


def glassice():
    return S.gem('ice', hexc('62c4ff'), hexc('6cc4ff'), 1.33, .05, .45, veins=1.2, core=.6)


def room_violet():
    S.sky(hexc('c79aff') * .9, hexc('3b1580') * .5, hexc('05010c'), 1.0, ((-2.3, .5, .10, .6, (5, 4.4, 6)), (-.7, .35, .16, .5, (2.2, 1.4, 3.4)), (1.3, .8, .3, .3, (2, 1.6, 2.6))))


def room_ice():
    S.sky(hexc('bfe6ff') * 1.0, hexc('1f5fae') * .5, hexc('010612'), 1.0, ((-2.3, .5, .10, .6, (6, 6.4, 7)), (-.7, .35, .16, .5, (1.6, 2.6, 4.2)), (1.3, .8, .3, .3, (2, 2.6, 3.2))))


def key(col, e=3.2):
    B.light('SUN', (-60, -70, 90), col, e)
    B.light('SUN', (90, -30, -30), col, e * .12)


def shatter(rnd, n, mat, size, name):
    return [S.chip(f'{name}{i}', rnd.uniform(*size), mat, i + 7, rnd.uniform(.3, .7)) for i in range(n)]


def geode(quick):
    from nyra1 import BOOM, GEO
    px = S.scene(*GEO, quick)
    room_violet()
    mat = amethyst()
    key(hexc('fff2ff'))
    lamp = B.light('POINT', (0, -30, 0), LILAC, 0, 10)
    rnd = random.Random(12)
    ring = [(i * math.tau / 11 + rnd.uniform(-.1, .1), S.crystal(f'r{i}', rnd.uniform(44, 60), rnd.uniform(5.5, 8), mat, i + 2, .55, double=True)) for i in range(11)]
    big = []
    for i in range(34):
        a = i * 2.39996
        z = 1 - 2 * (i + .5) / 34
        d = Vector((math.cos(a) * math.sqrt(1 - z * z), z * .95, math.sin(a) * math.sqrt(1 - z * z)))  # canvas x, depth, y
        flat = math.hypot(d.x, d.z)
        ln = (46 + 66 * flat ** 2) * rnd.uniform(.82, 1.12) * (1 + .20 * d.x)
        big.append((d, ln, S.crystal(f'c{i}', ln, rnd.uniform(9, 13.5) * (.7 + .4 * flat), mat, i + 20, rnd.uniform(.5, .7))))
    chips = shatter(rnd, 90, mat, (4, 13), 's')
    fly = [(rnd.choice(big), rnd.uniform(.2, 1), rnd.uniform(60, 230), rnd.uniform(-60, 30), [rnd.uniform(-9, 9) for _ in range(3)], rnd.uniform(0, 6)) for _ in chips]

    def update(t):
        q = t - BOOM
        u = clamp(t / BOOM)
        for a0, o in ring:
            a = a0 + 2.6 * u ** 2
            r = 104 * (1 - u ** 2.2) + 22
            x, y, d = math.cos(a) * r, math.sin(a) * r * .70, math.sin(a) * r * .70
            S.put(o, x, y, d, (-x, -y, -d), a * 2 + t * 9, min(1, .2 + u * 3), .6 + 1.6 * u ** 2, show=q < 0)
        br = .20                                                              # the cluster holds, then flies apart
        hit = math.exp(-max(q, 0) * 6)
        for d, ln, o in big:
            v = q - .02 * abs(d.y) - .002 * (ln % 5)
            g = out3(clamp(v / .09)) + .07 * math.sin(math.pi * clamp(v / .2))
            k = smooth(prog(q, br, br + .10))
            S.put(o, d.x * 5, d.z * 5, d.y * 5, (d.x, d.z, d.y), 0, (g * (1 - k), g * (1 - k), g * (1 - .3 * k)), .30 + 3.4 * hit + 1.2 * k, show=v > 0 and k < 1)
        for o, ((d, ln, _), at, vr, vy, w, ph) in zip(chips, fly):
            s = q - br - .02
            r = ln * at + vr * s * (1 - .5 * s)
            sz = smooth(clamp(s / .03)) * (1 - smooth(prog(s, .14, .42)))
            S.put(o, d.x * r, d.z * r + vy * s + 210 * s * s, d.y * r, (math.sin(ph + w[0] * s), math.cos(ph + w[1] * s), math.sin(ph * 2 + w[2] * s)), ph, sz, .5 + 1.2 * math.exp(-max(s, 0) * 8), show=s > 0 and sz > .02)
        lamp.data.energy = 2.0e5 * hit * (q > 0) + 3e4 * u * (q < 0) + 1.2e4
    ts, im = S.run(T(25), update, quick)
    return ts, px, im


def comet(quick):
    from nyra1 import FLY
    px = S.scene(*FLY, quick)
    room_violet()
    mat = amethyst()
    key(hexc('fff2ff'))
    B.light('POINT', (-40, -60, 0), LILAC, 9e4, 10)
    main = S.crystal('m', 64, 14.5, mat, 5, .34, bevel=.8)
    back = S.crystal('b', 46, 14.5, mat, 5, .30, bevel=.8)
    sat = [S.crystal(f's{i}', 26, 4.2, mat, i + 9, .45, double=True) for i in range(5)]

    def update(i):
        S.put(main, 2, 0, 0, (1, 0, 0), i * .55, 1, 1.5)
        S.put(back, 5, 0, 0, (-1, 0, 0), i * .55 + .2, 1, 1.9)
        for k, o in enumerate(sat):
            a = i * .8 + k * math.tau / 5
            S.put(o, -46 - 9 * (k % 3), math.cos(a) * 22, math.sin(a) * 22, (1, -.25 * math.cos(a), 0), a * 2, 1, 1.4)
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


def snowflake(mat, R=60):
    """six branched arms of clear ice, 3D, in the xz plane"""
    import bmesh
    bm = bmesh.new()

    def bar(p, q, w0, w1, th):
        p, q = Vector((p[0], 0, p[1])), Vector((q[0], 0, q[1]))
        d = (q - p).normalized()
        s = Vector((d.z, 0, -d.x))
        up = Vector((0, 1, 0))
        A = [bm.verts.new(p + s * w0), bm.verts.new(p + up * th), bm.verts.new(p - s * w0), bm.verts.new(p - up * th)]
        C = [bm.verts.new(q + s * w1), bm.verts.new(q + up * th * .5), bm.verts.new(q - s * w1), bm.verts.new(q - up * th * .5)]
        e = bm.verts.new(q + d * w1 * 2.2)
        for i in range(4):
            bm.faces.new((A[i], A[(i + 1) % 4], C[(i + 1) % 4], C[i]))
            bm.faces.new((C[i], C[(i + 1) % 4], e))
        bm.faces.new(A[::-1])
    for i in range(6):
        a = i * math.tau / 6
        f = lambda d, s: (math.cos(a) * d - math.sin(a) * s, math.sin(a) * d + math.cos(a) * s)
        bar(f(0, 0), f(R, 0), 3.0, 1.6, 2.6)
        for k, ln in ((.30, .17), (.52, .30), (.74, .20), (.90, .10)):
            for s in (-1, 1):
                bar(f(R * k, 0), f(R * k + R * ln * .62, s * R * ln * .86), 2.0, 1.0, 1.8)
        b = a + math.tau / 6
        g = lambda d: (math.cos(b) * d, math.sin(b) * d)
        bar(f(R * .34, 0), g(R * .34), 1.6, 1.6, 1.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj('flake', bm, mat, bevel=.35)


def flake_at(o, x, y, scale, spin, yaw, glow, show=True):
    from mathutils import Matrix
    o.hide_render = not show or scale <= .01
    if o.hide_render:
        return
    o.matrix_world = Matrix.Translation((x, 0, -y)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(spin, 4, 'Y') @ Matrix.Scale(scale, 4)
    o.color = (1, 1, 1, glow)


def crest(quick):
    from mirelle1 import GATHER
    px = S.scene(*GATHER, quick)
    room_ice()
    mat = glassice()
    key(hexc('f6fcff'))
    B.light('POINT', (30, -60, 20), ICE, 6e4, 10)
    fl = snowflake(mat, 60)
    sp = [S.crystal(f'p{i}', ln, r, mat, 6 + i, .42, foot=.12) for i, (ln, r) in enumerate(((112, 6.2), (56, 3.4), (50, 3.0)))]

    def update(t):
        u = clamp(t / .5)
        g = smooth(clamp(u * 1.5))
        flake_at(fl, -8, 0, g, .5 + t * 1.0, .85, .5 + .9 * u)
        k = smooth(clamp(u * 1.35 - .25))
        for o, (x, y) in zip(sp, ((-54, 0), (-34, -11), (-30, 12))):
            S.put(o, x * k, y * k, 14, (1, -y * .008, 0), t * 5, (k, k, k), .5 + 1.3 * u, show=k > .02)
    ts, im = S.run(T(15), update, quick)
    return ts, px, im


def spear(quick):
    from mirelle1 import FLY
    px = S.scene(*FLY, quick)
    room_ice()
    mat = glassice()
    key(hexc('f6fcff'))
    B.light('POINT', (30, -70, 20), ICE, 7e4, 10)
    main = S.crystal('m', 72, 9.0, mat, 6, .34, bevel=.6)
    back = S.crystal('b', 52, 9.0, mat, 6, .16, bevel=.6)
    barbs = [S.crystal(f's{i}', 34, 3.0, mat, i + 9, .4) for i in range(6)]

    def update(i):
        S.put(main, -18, 0, 0, (1, 0, 0), i * .6, 1, .9)
        S.put(back, -14, 0, 0, (-1, 0, 0), i * .6, 1, 1.2)
        for k, o in enumerate(barbs):
            a = i * .6 + k * math.tau / 6
            S.put(o, -44 + 10 * (k % 2), math.cos(a) * 6, math.sin(a) * 6, (-1, math.cos(a) * .62, math.sin(a) * .62), a, 1, .9)
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


def bloom(quick):
    from mirelle1 import BLOOM, BR
    px = S.scene(*BLOOM, quick)
    room_ice()
    mat = glassice()
    key(hexc('f6fcff'))
    lamp = B.light('POINT', (0, -34, 0), ICE, 0, 10)
    fl = snowflake(mat, 108)
    rnd = random.Random(8)
    pet = []
    for i in range(38):
        ring = 0 if i < 12 else 1 if i < 24 else 2
        n = (12, 12, 14)[ring]
        a = (i % n + (.5 if ring == 1 else 0)) * math.tau / n + rnd.uniform(-.08, .08)
        up = (.10, .55, 1.25)[ring] + rnd.uniform(-.08, .08)                  # toward the viewer: a flower with three whorls
        ln = (92, 66, 40)[ring] * rnd.uniform(.86, 1.12) * (1 + .26 * math.cos(a) * (ring < 2))
        d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up) * .94, math.sin(up)))
        pet.append((d, ln, S.crystal(f'c{i}', ln, (11, 9.5, 7.5)[ring] * rnd.uniform(.85, 1.15), mat, i + 2, rnd.uniform(.42, .56), foot=.42), ring))
    chips = shatter(rnd, 110, mat, (3.5, 12), 's')
    fly = [(rnd.choice(pet), rnd.uniform(.2, 1), rnd.uniform(40, 190), rnd.uniform(-50, 30), [rnd.uniform(-9, 9) for _ in range(3)], rnd.uniform(0, 6)) for _ in chips]

    def update(t):
        hit, br = math.exp(-t * 7), math.exp(-abs(t - BR) * 16) * (t > BR - .04)
        flake_at(fl, 0, 0, out3(clamp(t / .15)), .52, .25, .35 + 2.2 * hit + 1.2 * br, t < BR + .02)
        for i, (d, ln, o, ring) in enumerate(pet):
            v = t - .010 - .016 * ring - .003 * (i % 4)
            g = out3(clamp(v / .10)) + .06 * math.sin(math.pi * clamp(v / .22))
            S.put(o, d.x * 7, d.y * 7, d.z * 7, (d.x, d.y, d.z), 0, (min(1, .3 + .8 * g),) * 2 + (g,), .28 + 2.2 * hit + 1.8 * br, show=v > 0 and t < BR + .012)
        for o, ((d, ln, _, _r), at, vr, vy, w, ph) in zip(chips, fly):
            s = t - BR
            r = 7 + ln * at + vr * s * (1 - .6 * s)
            sz = smooth(clamp(s / .02)) * (1 - smooth(prog(s, .14, .40)))
            S.put(o, d.x * r, d.y * r + vy * s + 210 * s * s, d.z * r, (math.sin(ph + w[0] * s), math.cos(ph + w[1] * s), math.sin(ph * 2 + w[2] * s)), ph, sz, .35 + 1.2 * math.exp(-max(s, 0) * 9), show=s > 0 and sz > .02)
        lamp.data.energy = 1.6e5 * hit + 9e4 * br + 1.5e4
    ts, im = S.run(T(25), update, quick)
    return ts, px, im


SCENES = {'nyra-geode': geode, 'nyra-comet': comet, 'mirelle-crest': crest, 'mirelle-spear': spear, 'mirelle-bloom': bloom}
