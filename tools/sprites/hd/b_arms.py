"""Bows and bolts: Fei's great jade bow, his arrow and the golden leaves; Sylas' dusk bolts, whole, stuck and in pieces."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_ground import T, ball, gold, helix, join, room_steel, turned
from kit import curve, hexc, prog, smooth

F = 1 / 30


def jade():
    m = B.Mat('jade')
    tc = m.n('ShaderNodeTexCoord')
    n = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': .045, 'Detail': 8.0, 'Roughness': .6, 'Distortion': 2.2}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .4}).outputs['Facing']
    col = m.ramp(n, [(.30, hexc('06664a')), (.52, hexc('1fbf86')), (.74, hexc('9ff5cf'))])
    e = m.math('ADD', .10, m.math('MULTIPLY', m.math('POWER', fr, 2.0), .9))
    oi = m.n('ShaderNodeObjectInfo')
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .16, 'IOR': 1.6, 'Subsurface Weight': .45, 'Subsurface Radius': (.4, 1.0, .7), 'Subsurface Scale': 4.0, 'Coat Weight': 1.0, 'Coat Roughness': .03,
                                         'Emission Color': hexc('38f0ac'), 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    return m.surface(b.outputs[0])


def room_jade():
    S.sky(hexc('e2fff2') * .9, hexc('2b7f63') * .45, hexc('020b07'), 1.0, ((-2.3, .5, .12, .6, (6.4, 7, 6.6)), (-.6, .3, .2, .5, (3.2, 2.6, 1.2)), (1.4, .7, .3, .3, (1.8, 2.6, 2.2))))


def tube(name, mat, n, res=5):
    """a tapering tube whose points move every frame: returns (object, setter)"""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', 1.0, res, True
    sp = c.splines.new('POLY')
    sp.points.add(n - 1)
    sp.use_smooth = True
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)

    def put(pts, rad):
        for q, p, r in zip(sp.points, pts, rad):
            q.co, q.radius = (p[0], -p[2], -p[1], 1), float(r)
        o.update_tag()
        c.update_tag()
    return o, put


def limb(H, pull, s, n=70):
    fx = pull * .42
    return curve([(0, 0), (6, s * H * .11), (13 - fx * .2, s * H * .25), (4 - fx * .7, s * H * .38), (-5 - fx * 1.0, s * H * .47), (5 - fx * 1.25, s * H * .535), (15 - fx * 1.3, s * H * .555)], n)


def bow(quick):
    from fei2 import BOWBOX, bow_state
    px = S.scene(*BOWBOX, quick, samples=16)
    room_jade()
    B.light('SUN', (-60, -80, 90), hexc('fffaf0'), 3.0)
    B.light('SUN', (80, 10, -40), hexc('ffd27a'), 1.0)
    j, au = jade(), gold()
    N = 70
    limbs = [tube(f'limb{s}', j, N, 6) for s in (-1, 1)]
    spine = [tube(f'spine{s}', au, N, 3) for s in (-1, 1)]                    # a gold inlay along the back of each limb
    col = []
    for s in (-1, 1):
        for q, r in ((.10, 9.6), (.145, 9.0), (.40, 8.0), (.435, 7.6), (.62, 7.0), (.79, 5.8), (.82, 5.4), (.96, 4.4)):
            col.append((s, q, turned(f'c{s}{q}', [(-1.8, r - 1.4), (-1.4, r), (1.4, r), (1.8, r - 1.4)], au, 'Z', 32)))
    tips = [S.crystal(f't{s}', 22, 4.0, au, 3, .3, 5, .7, .3) for s in (-1, 1)]
    grip = [turned('grip', [(-13, 5.5), (-12, 8.4), (12, 8.4), (13, 5.5)], S.stone('hide', hexc('1c0f0a'), hexc('5a3421'), hexc('a06a42'), .3, bump=.5), 'Z', 32)]
    gemm = ball('eye', (0, 0, 0), 5.2, S.gem('sun', hexc('ffb43c'), hexc('ffcf66'), 1.6, .04, .3, lines=0), (1, .8, 1.3), 2)
    fr = [(q ** 1.0) for q in np.linspace(0, 1, N)]

    def update(t):
        H, pull, glow = bow_state(t)
        for k, s in enumerate((-1, 1)):
            p = limb(H, pull, s, N) + np.array([-8, 0], np.float32)
            z = np.zeros((N, 1), np.float32)
            rad = [(5.6 * (1 - q) ** .5 + 2.0) * (1 + .16 * math.exp(-((q - .27) / .10) ** 2)) * H / 208 for q in fr]
            limbs[k][1](np.hstack([p, z]), rad)
            tg = np.gradient(p, axis=0)
            tg /= np.hypot(tg[:, 0], tg[:, 1])[:, None]
            nn = np.stack([-tg[:, 1], tg[:, 0]], 1) * (-s)
            back = p + nn * (np.array(rad)[:, None] * .55)
            spine[k][1](np.hstack([back, z + np.array(rad)[:, None] * .72]), [r * .26 for r in rad])
            for cs, q, o in col:
                if cs == s:
                    i = int(q * (N - 1))
                    S.put(o, p[i][0], p[i][1], 0, (tg[i][0], tg[i][1], 0), 0, H / 208)
            S.put(tips[k], p[-1][0] - tg[-1][0] * 3, p[-1][1] - tg[-1][1] * 3, 0, (tg[-1][0], tg[-1][1], 0), 0, H / 208)
            for o in (limbs[k][0],):
                o.color = (1, 1, 1, .25 + .55 * glow)
        S.put(grip[0], -7, 0, 0, (0, 1, 0), 0, H / 208)
        S.put(gemm, -4, 0, 9, (0, -1, 0), 0, H / 208, 1.5 + 3 * glow)
    ts, im = S.run(T(22), update, quick)
    return ts, px, im


def vane(name, ln, h, mat, sweep=.45):
    """a fletching: flat plate standing off the shaft (+x tail to head)"""
    bm = bmesh.new()
    pts = [(0, 0), (ln, 0), (ln * .72, h * .8), (-ln * sweep, h), (-ln * .28, h * .35)]
    A = [bm.verts.new((x, -.35, z)) for x, z in pts]
    C = [bm.verts.new((x, .35, z)) for x, z in pts]
    bm.faces.new(A)
    bm.faces.new(C[::-1])
    for i in range(5):
        bm.faces.new((A[i], C[i], C[(i + 1) % 5], A[(i + 1) % 5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=.2, seg=1)


def arrow(quick):
    from fei2 import FLYBOX
    px = S.scene(*FLYBOX, quick)
    room_jade()
    B.light('SUN', (-60, -80, 90), hexc('fffaf0'), 3.2)
    au = gold()
    head = [S.crystal('head', 46, 7.6, S.gem('jhead', hexc('2fe0a0'), hexc('8affd2'), 1.6, .04, .35), 4, .30, 4, .55, .6)]
    P = [turned('shaft', [(-78, 1.6), (-76, 2.1), (20, 2.1), (22, 2.1)], S.stone('wood', hexc('3a1f0c'), hexc('8a5426'), hexc('d9a25a'), .3, bump=.3), sides=20), turned('sock', [(8, 2.2), (10, 4.6), (13, 5.2), (16, 3.8), (22, 5.4), (27, 5.8), (30, 4)], au, sides=28),
         helix('w', -46, 4, 2.2, 7, .7, au)]
    white = S.steel('white', hexc('fff6dd'), .5, .25, 0.0, bump=.2)
    for i in range(3):
        v = vane(f'v{i}', 26, 11, white if i else au)
        v.matrix_world = Matrix.Rotation(i * math.tau / 3, 4, 'X') @ Matrix.Translation((-74, 0, 1.6))
        P.append(v)
    head[0].matrix_world = Matrix.Translation((24, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    e = join(P + head, 'arrow')
    head[0].color = (1, 1, 1, 1.6)

    def update(i):
        e.matrix_world = Matrix.Rotation(i * .9, 4, 'X') @ Matrix.Diagonal((1.05, 1.55, 1.55, 1))
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


def leaf_mesh(name, ln, mat, bend, seed):
    bm = bmesh.new()
    n = 10
    rows = []
    for i in range(n + 1):
        u = i / n
        w = ln * .15 * math.sin(math.pi * min(1, u * .96 + .02)) ** .8 * (1.25 - .55 * u)
        x = ln * (u - .5)
        z = bend * ln * (u - .5) ** 2
        rows.append([bm.verts.new((x, y * w, z + abs(y) * w * .35)) for y in (-1, -.5, 0, .5, 1)])
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    return S.obj(name, bm, mat, smooth=True)


def leaves(quick):
    from fei2 import PIERCE
    px = S.scene(*PIERCE, quick, samples=16, bounces=3)
    room_steel(True)
    B.light('SUN', (-60, -80, 90), hexc('fff4dc'), 3.4)
    lamp = B.light('POINT', (0, -40, 0), hexc('ffdf9a'), 0, 12)
    m = B.Mat('leafgold')
    tc = m.n('ShaderNodeTexCoord')
    n = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': .4, 'Detail': 4.0}).outputs[0]
    col = m.ramp(n, [(.3, hexc('b06a12')), (.6, hexc('ffbe3c')), (.8, hexc('ffeeb0'))])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': .75, 'Roughness': .28, 'Emission Color': hexc('ffb030'), 'Emission Strength': .16})
    mat = m.surface(b.outputs[0])
    rnd = random.Random(5)
    P = []
    for i in range(34):
        a = rnd.uniform(-1.6, 1.6) if i % 5 else rnd.uniform(1.8, 4.4)
        P.append((leaf_mesh(f'l{i}', rnd.uniform(20, 34), mat, rnd.uniform(-.6, .6), i), a, rnd.uniform(320, 1150), rnd.uniform(-.8, .8), Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-9, 9))), [rnd.uniform(0, 6) for _ in range(3)], rnd.uniform(.44, .70)))

    def update(t):
        for o, a, v, dp, w, ph, lf in P:
            d = v * (1 - math.exp(-t * 5)) / 5
            b_ = a + 1.6 * t * (1 if ph[0] > 3 else -1)
            x, y = 6 + math.cos(b_) * d, math.sin(b_) * d * .8 + 34 * t * t
            k = min(1, t / .05) * (1 - smooth(prog(t, lf * .72, lf)))
            from mathutils import Euler
            o.hide_render = k <= .03
            o.matrix_world = Matrix.Translation((x, -dp * d * .5, -y)) @ Euler([p + q * t * .9 for p, q in zip(ph, w)]).to_matrix().to_4x4() @ Matrix.Scale(k, 4)
        lamp.data.energy = 2.5e5 * math.exp(-t * 6)
    ts, im = S.run(T(20), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Sylas
def dusk_bolt(k=1.0, heavy=False):
    """a crossbow bolt of blued steel, light running in its grooves; along +x, its point at x = 44 k"""
    st = S.steel('blued', hexc('41586e'), .24, .55, scale=.16, bump=.35)
    dk = S.steel('dusk', hexc('142230'), .30, .5, scale=.16, bump=.3)
    ed = S.steel('edge', hexc('b9d6e6'), .16, .3, scale=.2)
    lit = S.light_mat('vein', hexc('46e0ff'))
    q = lambda prof: [(x * k, r * k) for x, r in prof]
    P = [turned('shaft', q([(-36, 1.6), (-35, 2.4), (12, 2.4), (13, 2.4)]), dk, sides=24), turned('sock', q([(5, 2.6), (7, 4.4), (10, 4.8), (12, 3.6), (17, 3.8)]), st, sides=24), helix('v', -30 * k, 6 * k, 2.4 * k, 4, .55 * k, lit), helix('v2', -30 * k, 6 * k, 2.4 * k, 4, .55 * k, lit, math.pi)]
    n = 4 if heavy else 3
    head = S.crystal('head', 32 * k, 5.4 * k, ed, 9, .34, 4, .42, .35 * k)
    head.matrix_world = Matrix.Translation((13 * k, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    P.append(head)
    for i in range(n):
        R = Matrix.Rotation(i * math.tau / n, 4, 'X')
        v = vane(f'fin{i}', 17 * k, 9.5 * k, st, .6)
        v.matrix_world = R @ Matrix.Translation((-34 * k, 0, 2 * k))
        P.append(v)
        if heavy:                                                             # swept barbs behind the point
            b = vane(f'barb{i}', 13 * k, 7.5 * k, ed, .9)
            b.matrix_world = R @ Matrix.Translation((14 * k, 0, 3 * k))
            P.append(b)
    return join(P, 'bolt'), [o for o in P if o.name.startswith('v') and o.type == 'CURVE']


def fly(big):
    def f(quick):
        from sylas2 import FLYS
        px = S.scene(*FLYS[big], quick)
        room_steel()
        B.light('SUN', (-60, -80, 90), hexc('f2fbff'), 3.4)
        B.light('SUN', (60, 20, -60), hexc('2fc4e6'), 1.4)
        o, lit = dusk_bolt(1.75 if big else 1.12, big)
        for q in lit:
            q.color = (1, 1, 1, 7)

        def update(i):
            o.matrix_world = Matrix.Rotation(i * 1.05 + .3, 4, 'X')
        ts, im = S.run(range(7), update, quick)
        return ts, px, im
    return f


def pin(which):
    def f(quick):
        from sylas2 import PINBOX, PINS
        px = S.scene(*PINBOX, quick)
        room_steel()
        B.light('SUN', (-60, -80, 90), hexc('f2fbff'), 3.4)
        lamp = B.light('POINT', (10, -20, 0), hexc('6fe8ff'), 0, 8)
        o, lit = dusk_bolt(1.12)
        a, y = PINS[which]

        def update(t):
            v = .5 + .5 * math.sin(t * 22)
            sh = .16 * math.exp(-t * 9) * math.sin(t * 85)
            c, s = math.cos(a + sh), math.sin(a + sh)
            o.matrix_world = Matrix.Translation((6 - 32 * c, 0, -(y - 32 * s))) @ Matrix.Rotation(a + sh, 4, 'Y') @ Matrix.Rotation(.24, 4, 'Z') @ Matrix.Rotation(.5 + which, 4, 'X')
            for q in lit:
                q.color = (1, 1, 1, 5 + 9 * v + 10 * math.exp(-t * 8))
            lamp.data.energy = 3e4 * (.4 + v) + 1e5 * math.exp(-t * 8)
        ts, im = S.run(T((17, 11)[which]), update, quick)
        return ts, px, im
    return f


def shrapnel(quick):
    from sylas2 import BURST
    px = S.scene(*BURST, quick, samples=16, bounces=4)
    room_steel()
    B.light('SUN', (-60, -80, 90), hexc('f2fbff'), 3.2)
    lamp = B.light('POINT', (0, -40, 0), hexc('5fe4ff'), 0, 12)
    st = S.steel('blued', hexc('41586e'), .22, .5, scale=.16)
    gl = S.gem('duskglass', hexc('136a8c'), hexc('3fdcff'), 1.5, .05, .4, core=.8, lines=.25)
    rnd = random.Random(11)
    P = []
    for i in range(70):
        a = rnd.uniform(0, math.tau)
        a = a if i % 3 else rnd.uniform(-.7, .7)
        kind = i % 4
        o = S.chip(f'c{i}', rnd.uniform(5, 17), gl if kind else st, i, rnd.uniform(.22, .5)) if kind != 1 else S.crystal(f'c{i}', rnd.uniform(20, 40), rnd.uniform(2.4, 4.6), gl, i, .45, double=True)
        P.append((o, a, rnd.uniform(180, 760), rnd.uniform(-1, 1), [rnd.uniform(-11, 11) for _ in range(3)], rnd.uniform(0, 6), rnd.uniform(.34, .60)))

    def update(t):
        for o, a, v, dp, w, ph, lf in P:
            d = v * (1 - math.exp(-t * 5.2)) / 5.2
            k = 1 - smooth(prog(t, lf * .6, lf))
            sp = math.exp(-t * 5)
            S.put(o, math.cos(a) * d, math.sin(a) * d * .85 + 120 * t * t, dp * d * .6,
                  (math.cos(a) * sp + math.sin(ph + w[0] * t) * (1 - sp), math.sin(a) * sp + math.cos(ph + w[1] * t) * (1 - sp), .3 * math.sin(ph * 2 + w[2] * t)), ph + w[0] * t, k, .4 + 3.5 * math.exp(-t * 6), show=k > .03)
        lamp.data.energy = 3e5 * math.exp(-t * 6) + 8e3
    ts, im = S.run(T(19), update, quick)
    return ts, px, im


SCENES = {'fei-bow': bow, 'fei-arrow': arrow, 'fei-leaves': leaves, 'sylas-bolt': fly(False), 'sylas-final': fly(True), 'sylas-pin-a': pin(0), 'sylas-pin-b': pin(1), 'sylas-shrapnel': shrapnel}
