"""The small treasures behind the artifact effects (user 2026-12-27: the last effects with old art): an hourglass whose sand runs back, a hand bell, a rose,
the pearl of a dragon, a fang of amethyst, a winged shield, a lantern with a blue flame and the eye of the thunder. All stand at the origin and face us."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import b_hearth
import solid as B
import studio as S
from b_ground import ball, gold, join, turned
from b_koi import Petal, mix
from b_relics import flat
from b_wings import feather_mesh, plume
from kit import clamp, hexc, smooth

TAU = math.tau


def day(tint='ffe9c4', deep='2c4f8c', low='05040a', sun=3.2, back='8fb8ff'):
    S.sky(hexc('fff6e6') * .95, hexc(deep) * .45, hexc(low), 1.0, ((-2.3, .5, .12, .6, (7.4, 6.8, 6.0)), (-.6, .3, .2, .5, (3.0, 2.8, 3.2)), (1.4, .7, .3, .3, (2.6, 2.4, 2.4))))
    B.light('SUN', (-60, -80, 90), hexc(tint), sun)
    B.light('SUN', (90, -10, 20), hexc(back), 1.3)


def lit(name, stops, strength=1.0, scale=.12, warp=2.0, detail=6.0):
    """something that shines by itself, marbled; object colour alpha = how much"""
    m = B.Mat(name)
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': scale, 'Detail': detail, 'Distortion': warp}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .42}).outputs['Facing']
    col = m.ramp(m.math('ADD', n, m.math('MULTIPLY', fr, -.22)), stops)
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .18, 'Coat Weight': 1.0, 'Coat Roughness': .04, 'Emission Color': col,
                                         'Emission Strength': m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], strength)})
    return m.surface(b.outputs[0])


def blown(name, tint, rim, clear=.80):
    """thin blown glass: what is inside shows, the rim catches the light"""
    m = B.Mat(name)
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .30}).outputs['Facing']
    edge = m.math('POWER', fr, 2.2)
    tr = m.n('ShaderNodeBsdfTransparent', {'Color': 1 - (1 - np.asarray(tint)) * .55})
    gl = m.n('ShaderNodeBsdfPrincipled', {'Base Color': np.asarray(tint) * .5, 'Roughness': .04, 'Specular IOR Level': 1.0, 'Coat Weight': 1.0, 'Coat Roughness': .02,
                                          'Emission Color': rim, 'Emission Strength': m.math('MULTIPLY', edge, 1.3)})
    mx = m.n('ShaderNodeMixShader', {0: m.math('ADD', 1 - clear, m.math('MULTIPLY', edge, clear))})
    m.t.links.new(tr.outputs[0], mx.inputs[1])
    m.t.links.new(gl.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def star(mat, long, short, th, y=0.0, n=4):
    """n long and n short blades of a compass star, facing us"""
    P = []
    for i in range(2 * n):
        a = i * math.pi / n
        ln = short if i % 2 else long
        o = S.crystal(f'st{i}', ln, th * (.72 if i % 2 else 1), mat, 3, .30, 4, .9, .15)
        o.matrix_world = Matrix.Translation((0, y - (0 if i % 2 else .4), 0)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Diagonal((1, .55, 1, 1)) @ Matrix.Rotation(math.pi / 4, 4, 'Z')
        P.append(o)
    return P


# ------------------------------------------------------------------ time
BULB = [(1.2, 1.5), (3, 2.1), (6, 4.2), (10, 7.6), (15, 10.8), (20, 12.4), (25, 12.6), (28.6, 11.6)]


def hourglass(quick):
    """time 0..1 = how much sand is back in the upper glass"""
    px = S.scene(54, 90, 27, 45, quick, tilt=.12, samples=40, bounces=8, px=3)
    day('ffe6d0', '4a2f8c', back='c79bff')
    au, glass = gold(), blown('glass', hexc('c9a4ff'), hexc('b678ff'))
    sand = lit('sand', [(.30, hexc('c8508c')), (.50, hexc('ff9ac0')), (.70, hexc('fff0c8'))], 1.0, .5, .3)
    ame = S.gem('ame', hexc('7a35d8'), hexc('c88cff'), edge=.5)
    for s in (-1, 1):
        turned(f'cap{s}', [(s * z, r) for z, r in ((28.6, 12.6), (29.4, 14.4), (30.6, 15.0), (31.4, 17.2), (33.0, 18.0), (34.2, 17.2), (35.0, 13.0), (36.2, 11.4), (37.2, 7.0), (39.4, 3.2), (41.6, .3))], au, 'Z', 40)
        turned(f'glass{s}', [(s * z, r) for z, r in BULB], glass, 'Z', 40)
        for i in range(8):
            a = i * TAU / 8 + .2
            ball(f'bead{s}{i}', (math.cos(a) * 17.6, math.sin(a) * 17.6, s * 32.8), 1.15, ame if i % 2 else au, sub=2)
    turned('waist', [(-1.9, 1.7), (-1.2, 3.0), (0, 3.4), (1.2, 3.0), (1.9, 1.7)], au, 'Z', 24)
    for i in range(3):
        a = math.radians(-90 + 60 + i * 120)
        o = turned(f'post{i}', [(-30, 1.6), (-27, 1.0), (-12, .9), (-6, 1.5), (0, 2.0), (6, 1.5), (12, .9), (27, 1.0), (30, 1.6)], au, 'Z', 14)
        o.matrix_world = Matrix.Translation((math.cos(a) * 15.2, math.sin(a) * 15.2, 0))
    r_at = lambda z: float(np.interp(z, [q[0] for q in BULB], [q[1] for q in BULB])) * .90
    inside = []

    def update(f):
        for o in inside:
            bpy.data.objects.remove(o)
        inside.clear()
        up, dn = 25 * clamp(f) ** .55, 23 * clamp(1 - f) ** .55
        if up > 2:
            inside.append(turned('up', [(z, r_at(z)) for z in np.linspace(1.4, up, 9)] + [(up + .3, r_at(up) * .7), (up - 1.5 * (f < .97), .2)], sand, 'Z', 32))
        if dn > 2:
            top = -28.2 + dn
            inside.append(turned('dn', [(z, r_at(-z) * min(1, (top - z) / 6 + .06)) for z in np.linspace(-28.2, top, 10)], sand, 'Z', 32))
        if .02 < f < .98:
            inside.append(turned('run', [(-24, .55), (3, .45)], sand, 'Z', 8))
        for o in inside:
            o.color = (1, 1, 1, 1.1)
    ts, im = S.run(np.linspace(0, 1, 7), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the bell
def bell(quick):
    """hangs from the origin; time -1..1 = where the clapper is. We look up into it a little"""
    px = S.scene(66, 96, 33, 12, quick, tilt=-.17, samples=32, bounces=5, px=3)
    day('fff0cc', '6a4a1c', back='ffd08a')
    au = gold()
    dk = S.steel('dk', (.34, .16, .04), .4, .4, scale=.12)
    blue = S.gem('lapis', hexc('1a44c8'), hexc('5aa0ff'), trans=.2, edge=.4, lines=.4)
    turned('body', [(-22, .4), (-22.4, 4.5), (-24, 8.4), (-27, 10.8), (-32, 12.2), (-40, 13.4), (-48, 15.2), (-55, 18.2), (-60, 22.2), (-63, 25.4), (-65.2, 26.4), (-66.8, 25.8), (-66.8, 23.6), (-63, 20.8), (-56, 15.6), (-44, 11.6), (-30, 9.0)], au, 'Z', 64)
    turned('band', [(-41.4, 13.5), (-41.4, 14.3), (-47, 15.6), (-47, 14.8)], blue, 'Z', 64)
    for z, r in ((-41.0, 14.0), (-47.4, 15.7), (-61.4, 24.0), (-27.6, 11.4)):
        b_hearth.ring(f'r{z}', r, .75, z, au, 64)
    for i in range(16):
        a = i * TAU / 16
        ball(f'b{i}', (math.cos(a) * 15.0, math.sin(a) * 15.0, -44.2), 1.25, au, sub=2)
        o = S.crystal(f'leaf{i}', 8.4, 2.5, au, 2, .5, 4, .6, .2)                # a crown of leaves above the rim
        o.matrix_world = Matrix.Translation((math.cos(a) * 21.4, math.sin(a) * 21.4, -59.4)) @ Vector((-math.cos(a) * .42, -math.sin(a) * .42, 1)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .45, 1, 1))
    turned('haft', [(-22.4, 3.0), (-20.6, 4.6), (-19, 3.0), (-17, 2.0), (-10, 2.7), (-3, 2.0), (-1.4, 3.4), (0, 3.9), (1.4, 3.4), (3, 1.6), (4.4, .3)], au, 'Z', 28)
    for i in range(4):
        o = S.crystal(f'x{i}', 9.5 if i % 2 == 0 else 8, 1.8, au, 2, .4, 4, .8, .2)
        o.matrix_world = Matrix.Translation((0, 0, 2)) @ Matrix.Rotation(i * math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 4, 4, 'Z')
        o.hide_render = i == 2
    clap = join([turned('rod', [(-30, 1.0), (-62, 1.1)], dk, 'Z', 12), ball('knob', (0, 0, -66), 5.0, au, sub=3), ball('nib', (0, 0, -71.4), 2.0, au, sub=2)], 'clap')

    def update(s):
        clap.matrix_world = Matrix.Translation((0, 0, -30)) @ Matrix.Rotation(-s * .40, 4, 'Y') @ Matrix.Translation((0, 0, 30))
    ts, im = S.run(np.linspace(-1, 1, 7), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the rose
def velvet():
    """a rose petal: black in the folds, blood on the back, a hem the light comes through. object colour alpha = light"""
    m = B.Mat('velvet')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 2.0), 1: V, 2: 0.0}).outputs[0], 'Scale': 3.0, 'Detail': 5.0}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .86), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .35)), [(.05, hexc('0c0104')), (.34, hexc('38020c')), (.66, hexc('86061a')), (.90, hexc('c8142c')), (1.0, hexc('f05058'))])
    hem = m.math('ADD', m.math('POWER', m.math('ABSOLUTE', V), 7.0), m.math('POWER', U, 9.0))
    e = m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('ADD', .015, m.math('MULTIPLY', hem, .42)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .62, 'Specular IOR Level': .25, 'Sheen Weight': .12, 'Sheen Tint': hexc('ff6a7a'), 'Emission Color': mix(m, U, hexc('a00820'), hexc('ff4a5c')), 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .16})
    m.t.links.new(b.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def rose(quick):
    """a rose that looks at us, a little up; time 0..1 = how far it is open. Radius about 32"""
    px = S.scene(84, 84, 42, 42, quick, samples=36, bounces=6, px=3)
    day('fff0e0', '4a0c1a', back='ff7a90', sun=3.0)
    mat = velvet()
    P, r = [], random.Random(4)
    for row, (n, ln, w, a0, a1) in enumerate(((8, 31, 15, .34, 1.50), (7, 28, 14, .28, 1.16), (6, 25, 12.5, .22, .84), (5, 21, 10.5, .15, .54), (4, 17, 8.4, .08, .28), (3, 13, 6.4, .03, .12))):
        for i in range(n):
            P.append((Petal(f'p{row}{i}', mat, 18, 13, .30), TAU * (i + .5 * (row % 2)) / n + row * .37 + r.uniform(-.1, .1), ln, w, a0, a1, row, i))
    look = Matrix.Rotation(math.radians(66), 4, 'X')                          # its axis comes toward us

    def update(o):
        for p, a, ln, w, a0, a1, row, i in P:
            k = smooth(clamp(o * 1.4 - .08 * row))
            tilt = a0 + (a1 - a0) * k + .05 * math.sin(i * 5 + row)
            p.shape(ln * (.80 + .20 * k), w * (.62 + .38 * k), .80, curl=.30 * k - .34 * (1 - k), cup=1.25 - .55 * k, seed=i * 1.3 + row * 2, hook=.24 * k, frill=.30)
            d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
            y = -Vector((-math.cos(a) * math.cos(tilt), -math.sin(a) * math.cos(tilt), math.sin(tilt)))
            z = d.cross(y)
            q = 1.1 + .55 * (5 - row)
            p.o.matrix_world = look @ Matrix.Translation((math.cos(a) * q, math.sin(a) * q, .9 * row)) @ Matrix((d, y, z)).transposed().to_4x4()
            p.o.color = (1, 1, 1, .7 + .5 * o)
    ts, im = S.run(np.linspace(0, 1, 9), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the pearl
def pearl(quick):
    """molten inside, two golden clouds chased round it; time = quarter turns"""
    px = S.scene(46, 46, 23, 23, quick, samples=40, bounces=5, px=3)
    day('ffe6c0', '7a2a0c', back='ffb060')
    au = gold()
    o = [ball('core', (0, 0, 0), 14.5, lit('melt', [(.28, hexc('5a0a02')), (.42, hexc('d83404')), (.55, hexc('ff8a14')), (.68, hexc('ffdc6a')), (.80, hexc('fffbe0'))], 2.2, .075, 3.2), sub=5)]
    rr = random.Random(3)
    for j in range(2):                                                        # a scrolling cloud band
        for s in (-1, 1):
            T = [(c, put) for c, put in [b_hearth.tube(f'c{j}{s}', au, 60, 4)]]
            a = np.linspace(0, 2.7, 60) + j * math.pi + (.3 if s > 0 else 0)
            lat = s * (.34 + .22 * np.sin(a * 2.1 + j)) + .9 * s * np.clip((a - a[0] - 2.1) / .6, 0, 1) ** 2
            R = 15.1
            T[0][1](np.stack([np.cos(a) * np.cos(lat) * R, -np.sin(lat) * R, np.sin(a) * np.cos(lat) * R], 1), np.sin(np.linspace(.12, math.pi - .12, 60)) ** .6 * 1.25)
            o.append(T[0][0])
    e = join(o, 'pearl')

    def update(k):
        e.matrix_world = Matrix.Rotation(.35, 4, 'Y') @ Matrix.Rotation(k * math.pi / 2, 4, 'Z')
        o[0].color = (1, 1, 1, 1)
    ts, im = S.run(range(4), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the fang
def fang(quick):
    """a curved tooth of amethyst in a gold socket: root at the origin, it comes down and bends toward -x, point at about (-20, 78)"""
    import bmesh
    px = S.scene(52, 100, 34, 14, quick, samples=40, bounces=7, px=3)
    day('f4e6ff', '3a1470', back='d89cff')
    au = gold()
    bm, n, rows = bmesh.new(), 34, []
    for i in range(n):
        u = i / (n - 1)
        c = Vector((-22 * u ** 2.1, 0, -78 * u))
        d = Vector((-46 * max(u, .01) ** 1.1, 0, -78)).normalized()
        x = Vector((0, 1, 0)).cross(d)
        rr = 10.2 * (1 - u) ** .62 * (.86 + .34 * math.sin(min(1, u * 2.4) * math.pi * .5))
        row = []
        for j in range(9):
            a = j * TAU / 9 + .25
            q = rr * (1 + .10 * math.cos(a * 3 + 1))
            row.append(bm.verts.new(c + x * math.cos(a) * q + Vector((0, 1, 0)) * math.sin(a) * q * .82))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(9):
            bm.faces.new((a[j], a[(j + 1) % 9], b[(j + 1) % 9], b[j]))
    bm.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = S.obj('fang', bm, S.gem('amethyst', hexc('6a22d0'), hexc('d49aff'), trans=.70, edge=.9, veins=.55, core=.7))
    turned('sock', [(4.5, 2.0), (4.2, 8.8), (2.5, 11.4), (0, 11.9), (-2.4, 11.6), (-4.0, 12.4), (-6.0, 12.2), (-7.0, 10.8)], au, 'Z', 40)
    for i in range(7):                                                        # claws of the socket
        a = i * TAU / 7 + .2
        c = S.crystal(f'c{i}', 11, 2.1, au, 2, .5, 4, .6, .2)
        c.matrix_world = Matrix.Translation((math.cos(a) * 11.2, math.sin(a) * 9.8, -5.4)) @ Vector((-math.cos(a) * .26 - .10, -math.sin(a) * .26, -1)).to_track_quat('Z', 'Y').to_matrix().to_4x4()

    def update(k):
        o.color = (1, 1, 1, .55 + 1.9 * k)
    ts, im = S.run((0, 1), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the shield
def heater(k, w=30.0, h=78.0):
    """outline of a pointed shield, k = scale toward its heart; canvas up = +y"""
    q = [(0, .47), (.30, .415), (.66, .43), (1.0, .50), (.965, .28), (.955, .05), (.90, -.14), (.74, -.32), (.45, -.455), (0, -.60)]
    q = [(x * w, y * h) for x, y in q]
    pts = []
    for a, b in zip(q, q[1:]):
        pts += [(a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s) for s in np.linspace(0, 1, 6, False)]
    pts = np.array(pts + [q[-1]])
    s = np.convolve(np.pad(pts[:, 0], 2, 'edge'), np.ones(5) / 5, 'valid')
    y = np.convolve(np.pad(pts[:, 1], 2, 'edge'), np.ones(5) / 5, 'valid')
    keep = [0, 18, len(pts) - 1]
    s[keep], y[keep] = pts[keep, 0], pts[keep, 1]
    s = np.where(np.arange(len(s)) == 0, 0, s)
    right = np.stack([s, y], 1) * k + np.array([0, -4 * (1 - k)])
    left = right[::-1][1:-1] * (-1, 1)
    return [tuple(p) for p in np.concatenate([right, left])]


def ward(quick):
    """silver and gold, a heart of blue glass, a compass star, three feathers of steel at every shoulder; time 0 = by day, 1 = alight"""
    px = S.scene(136, 122, 68, 68, quick, samples=36, bounces=6, px=2.5)
    day('fff4e0', '24509a', back='9cc8ff', sun=3.4)
    au, ag = gold(), S.steel('silver', (.74, .80, .92), .20, .30, scale=.08)
    glass = S.gem('sapphire', hexc('1450c8'), hexc('7cc8ff'), trans=.35, edge=.6, veins=1.6, core=.4)
    flat('back', [heater(1.0)], 1.6, 1.6, ag, 4).location.y = 2.0
    flat('rim', [heater(1.0), heater(.86)], 1.8, 1.0, au, 3).location.y = -1.4
    pane = flat('pane', [heater(.85)], .8, .4, glass, 2)
    pane.location.y = -.6
    flat('inner', [heater(.66), heater(.61)], .9, .5, au, 2).location.y = -2.4
    P = star(S.steel('star', (1.0, .70, .26), .16, .15, scale=.1, glow=hexc('ffe6a0')), 27, 15, 5.0, -4.0)
    for o in P:
        o.matrix_world = Matrix.Translation((0, 0, 1.5)) @ o.matrix_world
    boss = ball('boss', (0, -7.0, 1.5), 4.2, glass, (1, .6, 1), 3)
    for x, z in ((-29.2, 36.0), (29.2, 36.0), (0, 36.0), (0, -45.0)):
        ball(f'j{x}{z}', (x, -4.2, z), 2.8, glass, (1, .6, 1), 3).color = (1, 1, 1, 1.2)
        ball(f'k{x}{z}', (x, -2.6, z), 3.9, au, (1, .5, 1), 3)
    for s in (-1, 1):
        for i in range(6):
            q = i / 5
            f = feather_mesh(f'f{s}{i}', ag, i, 1.35)
            plume(f, Vector((s * (25 - 3 * q), 4 + .7 * i, 26 - 34 * q)), (s * math.cos(1.02 - 1.15 * q), 0, math.sin(1.02 - 1.15 * q)), (s * -.25, -1, .3), 40 - 15 * q, 1.25)

    def update(k):
        pane.color = boss.color = (1, 1, 1, .45 + 1.9 * k)
        for o in P:
            o.color = (1, 1, 1, .15 + 2.2 * k)
    ts, im = S.run((0, 1), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the lantern
def lantern(quick):
    """the healer's lantern with a blue soul in it; time = 0..3 of its flicker"""
    px = S.scene(56, 90, 28, 6, quick, tilt=.10, samples=28, bounces=5, px=3)
    day('ffe2b0', '1c4a7a', back='6ac8ff', sun=2.2)

    def pane(name, tint=None):
        m = B.Mat(name)
        n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .22, 'Detail': 6.0, 'Distortion': 1.4}).outputs[0]
        b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('0c4a8a') * .5, 'Roughness': .3, 'Coat Weight': .5, 'Coat Roughness': .1, 'Emission Color': m.ramp(n, [(.3, hexc('0a5ad8')), (.55, hexc('3cc0ff')), (.8, hexc('d8fbff'))]),
                                             'Emission Strength': m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('ADD', .35, n))})
        return m.surface(b.outputs[0])

    def soul():
        m = B.Mat('soul')
        z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
        return m.surface(m.n('ShaderNodeEmission', {'Color': m.ramp(z, [(.05, hexc('ffffff')), (.5, hexc('8ae4ff')), (1.0, hexc('1a6cff'))]), 'Strength': m.n('ShaderNodeObjectInfo').outputs['Alpha']}).outputs[0])
    keep = b_hearth.horn, b_hearth.fire_mat
    b_hearth.horn, b_hearth.fire_mat = pane, soul
    try:
        P, doors, flame, panes, W = b_hearth.lantern_model()
    finally:
        b_hearth.horn, b_hearth.fire_mat = keep
    for s, d in doors:
        d(Matrix.Translation((s * (W - .8), -W, -44)) @ (Matrix.Identity(4) if s < 0 else Matrix.Scale(-1, 4, (1, 0, 0))))
    turn = b_hearth.carry(P + [flame])
    lamp = B.light('POINT', (0, -W - 14, -46), hexc('5ac8ff'), 9e3, 6)

    def update(i):
        turn(Matrix.Rotation(.42, 4, 'Z'))
        for p in panes:
            p.color = (1, 1, 1, .95 + .2 * math.sin(i * 2.1))
        flame.color = (1, 1, 1, 3.6)
        lamp.data.energy = 1.8e3 * (1 + .2 * math.sin(i * 2.1))
    ts, im = S.run(range(4), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the eye
def almond(w, h, y=0.0, n=26):
    x = np.linspace(-1, 1, n)
    e = np.cos(x * math.pi / 2) ** .85
    up = [(a * w, y + b * h) for a, b in zip(x, e)]
    return up + [(a, 2 * y - b) for a, b in up[::-1][1:-1]]


def eye(quick):
    """the eye of the thunder in its gold setting, time 0..1 = how far it is open"""
    px = S.scene(134, 84, 67, 42, quick, samples=36, bounces=5, px=2.5)
    day('fff0d4', '14307a', back='6aa8ff')
    au = gold()
    lid = S.steel('lid', hexc('14286a'), .30, .5, scale=.10, bump=.5)
    m = B.Mat('iris')
    co = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Object']})
    x, z = co.outputs[0], co.outputs[2]
    rad = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', x, x), m.math('MULTIPLY', z, z)))
    ang = m.math('ARCTAN2', z, x)
    fib = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', ang, 5.0), 1: m.math('MULTIPLY', rad, .10), 2: 0.0}).outputs[0], 'Scale': 1.6, 'Detail': 5.0, 'Distortion': .6}).outputs[0]
    k = m.math('ADD', m.math('DIVIDE', rad, 19.0), m.math('MULTIPLY', m.math('SUBTRACT', fib, .5), .55))
    slit = m.math('ADD', m.math('MULTIPLY', m.math('ABSOLUTE', x), .34), m.math('MULTIPLY', m.math('ABSOLUTE', z), .082))
    col = m.ramp(k, [(.12, hexc('ffffff')), (.30, hexc('9ae6ff')), (.52, hexc('2a8cff')), (.78, hexc('0c30b8')), (1.0, hexc('040a34'))])
    dark = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', slit, .82), 5.0), 0.0), 1.0)
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('020612'), 'Roughness': .08, 'Coat Weight': 1.0, 'Coat Roughness': .02, 'Emission Color': col,
                                         'Emission Strength': m.math('MULTIPLY', m.math('MULTIPLY', dark, m.n('ShaderNodeObjectInfo').outputs['Alpha']), 1.6)})
    globe = ball('globe', (0, 0, 0), 30, m.surface(b.outputs[0]), (1, .5, 1), 5)
    globe.location.y = 12.5
    flat('setting', [almond(52, 30), almond(48, 26.4)], 1.6, 1.2, au, 3).location.y = -1.5
    white = S.stone('white', hexc('0a1440'), hexc('24449a'), hexc('7ab0f0'), .06, bump=.2)
    flat('back', [almond(48.5, 27)], .5, 0, white, 2).location.y = 16
    rim = almond(50, 28.2, n=41)
    for i in range(0, len(rim), 5):                                           # points round the setting, long ones at its corners
        p, q, v = (Vector((rim[(i + j) % len(rim)][0], 0, rim[(i + j) % len(rim)][1])) for j in (0, 1, -1))
        corner = i % 40 == 0
        d = Vector((p.x, 0, 0)).normalized() if corner else Vector((-(q - v).z, 0, (q - v).x)).normalized()
        d = d if d.dot(p) > 0 else -d
        o = S.crystal(f'p{i}', 17 if corner else 9.5, 3.2 if corner else 2.4, au, 2, .25, 4, .9, .2)
        o.matrix_world = Matrix.Translation(p - d * 1.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .7, 1, 1))
    made = []

    def update(o):
        for q in made:
            bpy.data.objects.remove(q)
        h = .6 + 21.4 * o
        made[:] = [flat('lids', [almond(50, 28), almond(45, h)], .8, .5, lid, 2), flat('hem', [almond(46.5, h + 1.6), almond(44.4, h)], 1.2, .5, au, 2)]
        made[1].location.y = -1.2
        globe.color = (1, 1, 1, .8 + .9 * o)
    ts, im = S.run((0, .25, .5, .75, 1), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the cup
def cup(quick):
    """the chalice of black iron, upright, its mouth at the origin; time 0 = empty, 1 = full and alight"""
    px = S.scene(48, 74, 24, 14, quick, tilt=.26, samples=28, bounces=5, px=3)
    day('fff0e2', '6a1a24', back='ff5a5a')
    P, gems = b_hearth.chalice_model()
    for o in P:
        o.color = (1, 1, 1, .015)
    top = flat('wine', [[(math.cos(a) * 16.2, math.sin(a) * 16.2) for a in np.linspace(0, TAU, 48, False)]], .1, 0, lit('blood', [(.3, hexc('5a0010')), (.5, hexc('d8142c')), (.7, hexc('ff7a6a'))], 1.6, .16, 2.6))

    def update(k):
        top.matrix_world = Matrix.Translation((0, 0, -9.0 + 7.6 * k))
        top.color = (1, 1, 1, .25 + 1.3 * k)
        for g in gems:
            g.color = (1, 1, 1, .5 + 1.6 * k)
    ts, im = S.run((0, .33, .66, 1), update, quick)
    return ts, px, im


SCENES = {'charm-cup': cup, 'charm-glass': hourglass, 'charm-bell': bell, 'charm-rose': rose, 'charm-pearl': pearl, 'charm-fang': fang, 'charm-ward': ward, 'charm-lantern': lantern, 'charm-eye': eye}
