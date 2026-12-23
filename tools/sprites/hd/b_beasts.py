"""Creatures: Fei's jade swallow and its feathers, Mordrienne's burning skull, Bai Long's river dragon."""
import math
import random

import bpy
import numba as nb
import numpy as np
from mathutils import Euler, Matrix, Vector

import sculpt
import solid as B
import studio as S
from b_arms import tube
from b_ground import T, ball, join
from b_wings import feather_mesh, plume
from kit import clamp, hexc, smooth

F = 1 / 40


# ------------------------------------------------------------------ feathers of jade
def jade_feather():
    """jade at the root, mint along the vane, ivory at the tip; a thread of gold down the shaft. object colour: red = opacity, alpha = glow"""
    m = B.Mat('jadefeather')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], m.math('ABSOLUTE', uv.outputs[1])
    barb = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('SUBTRACT', U, m.math('MULTIPLY', V, .10)), 1: 0.0, 2: 0.0}).outputs[0], 'Scale': 13.0, 'Distortion': .7, 'Detail': 2.0}).outputs[1]
    oi = m.n('ShaderNodeObjectInfo')
    shaft = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', V, 9.0), 1.0)), 2.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .84), m.math('MULTIPLY', barb, .14)), [(.03, hexc('eafff2')), (.12, hexc('0a5a44')), (.34, hexc('06a070')), (.56, hexc('2ff0a8')), (.70, hexc('055040')), (.79, hexc('d8ffec')), (.97, hexc('fffbe8'))])
    bar = m.math('MULTIPLY', m.math('MAXIMUM', m.math('SINE', m.math('MULTIPLY', m.math('SUBTRACT', U, m.math('MULTIPLY', V, .16)), 38.0)), 0.0), m.math('MULTIPLY', m.math('SUBTRACT', 1.0, U), .85))
    col = mix(m, m.math('MINIMUM', bar, 1.0), col, hexc('02382c'))
    sep = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']})
    gmix = m.n('ShaderNodeMix', data_type='RGBA')
    m.t.links.new(shaft, gmix.inputs[0])
    gmix.inputs[6].default_value = (*[float(c) for c in hexc('54ffc0')], 1)
    gmix.inputs[7].default_value = (*[float(c) for c in hexc('fff0c0')], 1)
    e = m.math('ADD', m.math('MULTIPLY', shaft, .30), m.math('ADD', m.math('MULTIPLY', m.math('POWER', V, 6.0), .40), m.math('MULTIPLY', m.math('POWER', U, 4.0), .22)))
    bp = m.n('ShaderNodeBump', {'Height': barb, 'Strength': .55, 'Distance': .6})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .30, 'Specular IOR Level': .7, 'Coat Weight': .35, 'Coat Roughness': .15, 'Normal': bp.outputs[0], 'Emission Color': gmix.outputs[2], 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col, 'Normal': bp.outputs[0]})
    mx = m.n('ShaderNodeMixShader', {0: .28})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    fin = m.n('ShaderNodeMixShader')
    m.t.links.new(sep.outputs[0], fin.inputs[0])
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def room_wind():
    S.sky(hexc('f0fff6') * .9, hexc('4aa583') * .42, hexc('03130c'), 1.0, ((-2.3, .5, .14, .6, (6.4, 7, 6.6)), (-.6, .3, .2, .5, (3.4, 2.8, 1.4)), (1.4, .7, .3, .3, (1.8, 2.6, 2.2))))


# ------------------------------------------------------------------ Fei
def swallow(quick):
    """flying to +x, rolled so that its back faces us; seven beats"""
    from fei1 import FLY, FLAP
    px = S.scene(*FLY, quick, samples=24, bounces=5)
    room_wind()
    B.light('SUN', (-40, -90, 90), hexc('fffaf0'), 3.6)
    B.light('SUN', (80, 30, -40), hexc('ffd27a'), 1.4)
    mat = jade_feather()
    from b_arms import jade
    from b_ground import gold
    au, body = gold(), jade()
    P = [feather_mesh(f'f{i}', mat, i, 1.0) for i in range(4)]
    for p in P:
        p.hide_render = True
    def new(n, i):
        o = bpy.data.objects.new(f'{n}{i}', P[i % 4].data)
        bpy.context.collection.objects.link(o)
        return o
    wings = {q: [new(f'w{q}', i) for i in range(40)] for q in (-1, 1)}
    tail, crest = [new('t', i) for i in range(8)], [new('c', i) for i in range(9)]
    trunk, set_trunk = tube('trunk', body, 24, 8)
    edge = {q: tube(f'edge{q}', au, 24, 4) for q in (-1, 1)}
    beak = S.crystal('beak', 15, 2.8, au, 2, .25, 5, .95, .4)
    eyes = [ball(f'e{q}', (0, 0, 0), 1.5, S.light_mat(f'eye{q}', hexc('ffe9a8')), sub=2) for q in (-1, 1)]
    roll, size = math.radians(52), .80

    def update(i):
        flap = FLAP(i)                                                       # -1 wings down .. 1 up
        R = (Matrix.Rotation(-roll, 3, 'X') @ Matrix.Rotation(math.radians(-5), 3, 'Y')) * size
        W = lambda v: R @ Vector(v)                                           # bird space: x forward, y left, z back (up)
        for q_, o in edge.items():
            o[0].hide_render = False
        for s in (-1, 1):
            dih = math.radians(10 + 30 * flap)
            bend = .12 * flap                                                 # the hand lags behind the arm
            ax = lambda x, y, z=0.0: (x, s * (4 + y * math.cos(dih) - z * math.sin(dih)), y * math.sin(dih) + z * math.cos(dih) - bend * max(0, y - 26) ** 1.25)
            arm = [Vector((*q, 0)) for q in ((9, 0), (17, 13), (16, 29), (5, 43))]
            at_ = lambda q: arm[min(2, int(q * 3))].lerp(arm[min(2, int(q * 3)) + 1], q * 3 - min(2, int(q * 3)))
            face = W((0, -s * math.sin(dih), math.cos(dih)))
            line = [W(ax(at_(q).x + 1.0, at_(q).y, .8)) for q in np.linspace(0, .999, 24)]
            edge[s][1]([(v.x, -v.z, -v.y) for v in line], [size * (2.5 - 1.7 * q) for q in np.linspace(0, 1, 24)])
            vec = lambda a: Vector(ax(math.cos(a), 30 + math.sin(a))) - Vector(ax(0, 30))
            k = 0
            for j in range(11):                                              # primaries: each longer than the last, the wing ends in a point
                q = j / 10
                p = at_(.64 + .36 * q)
                plume(wings[s][k], W(ax(p.x - 1, p.y, -.12 * (10 - j))), W(vec(math.radians(160 - 40 * q ** 1.1))), face, size * (30 + 48 * q ** 1.05), 1.35 - .55 * q, .55, 1)
                k += 1
            for j in range(10):                                              # secondaries
                q = j / 9
                p = at_(.62 * q)
                plume(wings[s][k], W(ax(p.x - 1, p.y, -1.3 + .05 * j)), W(vec(math.radians(178 - 16 * q))), face, size * (31 + 2 * q), 1.7, .45, 1)
                k += 1
            for n, ln, z in ((11, 19, 1.0), (8, 11, 2.0)):                    # coverts
                for j in range(n):
                    q = j / (n - 1)
                    p = at_(.95 * q)
                    plume(wings[s][k], W(ax(p.x, p.y, z)), W(vec(math.radians(174 - 46 * q ** 1.6))), face, size * ln * (1 - .15 * q), 1.9, .30, 1)
                    k += 1
        up = W((0, 0, 1))
        for j, o in enumerate(tail):                                         # a deep fork, its outer feathers drawn out to streamers
            q = (j - 3.5) / 3.5
            a = math.pi - .26 * q - .05 * math.sin(i * 1.8 + j) * abs(q)
            plume(o, W((-15, 1.6 * q, -.3 * abs(j - 3.5))), W((math.cos(a), math.sin(a), .05 * flap)), up, size * (24 + 62 * abs(q) ** 2.6), 1.6 - 1.0 * abs(q) ** 1.5, .7, 1)
        n = 24
        pts = [W((26 - 50 * v, 0, 1.2 * math.sin(v * 3.0))) for v in np.linspace(0, 1, n)]
        set_trunk([(p.x, -p.z, -p.y) for p in pts], [size * 7.6 * (math.sin(math.pi * clamp(v * .78 + .13)) ** .75) for v in np.linspace(0, 1, n)])
        trunk.color = (1, 1, 1, .30)
        d = W((1, 0, -.12))
        beak.matrix_world = Matrix.Translation(W((24, 0, .6))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(size, 4)
        for q, o in zip((-1, 1), eyes):
            o.matrix_world = Matrix.Translation(W((21, q * 4.4, 3.0))) @ Matrix.Scale(size, 4)
            o.color = (1, 1, 1, 2.2)
        for j, o in enumerate(crest):                                        # a mantle over the back
            plume(o, W((15 - 3.2 * j, 2.2 * ((j * 2) % 3 - 1), 6.2)), W((-1, .10 * ((j * 2) % 3 - 1), .06)), up, size * (17 + 1.2 * j), 2.1, .30, 1)
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


def feathers(quick):
    """what the bird leaves at the target"""
    from fei1 import HITBOX
    px = S.scene(*HITBOX, quick, samples=16, bounces=3)
    room_wind()
    B.light('SUN', (-60, -80, 90), hexc('fffaf0'), 3.4)
    mat = jade_feather()
    rnd = random.Random(5)
    def bent(i):
        o = feather_mesh(f'h{i}', mat, i, 1.45)
        c, w = rnd.uniform(-.34, .34), rnd.uniform(.05, .22)
        for v in o.data.vertices:                                            # curved in its plane and curled out of it
            u = v.co.x
            v.co.z += c * u * u
            v.co.y -= w * u * u
        return o
    P = [(bent(i), rnd.uniform(-1.4, 1.4) + (math.pi if i % 4 == 0 else 0), rnd.uniform(130, 470), rnd.uniform(36, 62), [rnd.uniform(0, 6) for _ in range(3)], [rnd.uniform(-6, 6) for _ in range(3)], rnd.uniform(.36, .575)) for i in range(15)]

    def update(t):
        for o, a, v, s, ph, w, lf in P:
            d = v * (1 - math.exp(-t * 6)) / 6
            al = 1 - smooth(clamp(t / lf * 2 - 1))
            o.hide_render = al <= .02
            d += 8 + 3 * ph[0]
            x, y = 4 + math.cos(a) * d, math.sin(a) * d * .85 + 70 * t * t
            e = Euler([p + q * t for p, q in zip(ph, w)]).to_matrix().to_4x4()
            o.matrix_world = Matrix.Translation((x, -10, -y)) @ e @ Matrix.Translation((-.5 * s, 0, 0)) @ Matrix.Scale(s, 4)
            o.color = (al, 1, 1, .5 + 1.6 * math.exp(-t * 8))
    ts, im = S.run(T(23, F), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ sculpted heads (sculpt.py) as real meshes
def hewn(name, d, grp, lo, hi, step, mat):
    """marching cubes over the signed distance field; a colour layer carries what each point is made of: red tooth, green hollow / eye, blue horn, alpha tongue"""
    from skimage.measure import marching_cubes
    part = dict(d, head=d['head'] if grp == 'head' else [], jaw=d['jaw'] if grp == 'jaw' else [], up=d['up'] if grp == 'head' else [], down=d['down'] if grp == 'jaw' else [], horns=d['horns'] if grp == 'head' else [], rims=d.get('rims', []) if grp == 'jaw' else [])
    E, C = sculpt.build(part, 0.0)
    C = C if len(C) else np.zeros((0, 11))
    ax = [np.arange(a, b, step) for a, b in zip(lo, hi)]
    vol, _ = grid(*ax, E, C)
    v, f, _, _ = marching_cubes(vol, 0.0, spacing=(step,) * 3)
    v = v + np.array(lo)
    kind = at(v, E, C)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f[:, ::-1].tolist())
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    a = me.color_attributes.new('kind', 'FLOAT_COLOR', 'POINT')
    c = np.stack([kind == 3, kind == 2, kind == 5, kind == 4], 1).astype(np.float32)
    a.data.foreach_set('color', c.ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def grid(X, Y, Z, E, C):
    out = np.zeros((len(X), len(Y), len(Z)), np.float32)
    kind = np.zeros((len(X), len(Y), len(Z)), np.int8)
    for i in nb.prange(len(X)):
        for j in range(len(Y)):
            for k in range(len(Z)):
                out[i, j, k], kind[i, j, k] = sculpt.field(X[i], Y[j], Z[k], E, C)
    return out, kind


@nb.njit(parallel=True, cache=True)
def at(P, E, C):
    out = np.zeros(len(P), np.int8)
    for i in nb.prange(len(P)):
        out[i] = sculpt.field(P[i, 0], P[i, 1], P[i, 2], E, C)[1]
    return out


def kinds(m):
    a = m.n('ShaderNodeVertexColor', layer_name='kind')
    s = m.n('ShaderNodeSeparateColor', {0: a.outputs[0]})
    return s.outputs[0], s.outputs[1], s.outputs[2], a.outputs[1]


def mix(m, f, a, b):
    x = m.n('ShaderNodeMix', data_type='RGBA')
    m.t.links.new(f, x.inputs[0])
    for i, c in ((6, a), (7, b)):
        if hasattr(c, 'is_output'):
            m.t.links.new(c, x.inputs[i])
        else:
            x.inputs[i].default_value = (*[float(q) for q in c], 1)
    return x.outputs[2]


def bone():
    """old bone, scorched black in patches, cracks alight. object colour alpha = the fire"""
    m = B.Mat('bone')
    tooth, hole, _, _ = kinds(m)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 3.2, 'Detail': 10.0, 'Roughness': .66, 'Distortion': .5}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 17.0, 'Detail': 6.0, 'Roughness': .7}).outputs[0]
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 4.0, 'Detail': 5.0}).outputs[1], 1: (.34,) * 3}, operation='MULTIPLY').outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': 2.3}, feature='DISTANCE_TO_EDGE').outputs[0]
    where = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .44), 9.0), 0.0), 1.0)
    crk = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', cr, 30.0), 1.0)), where)
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 3.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .85), m.math('MULTIPLY', f, .15)), edge), [(.22, hexc('0e0f0a')), (.42, hexc('5a5338')), (.56, hexc('cfc49a')), (.85, hexc('fff9e2'))])
    col = mix(m, tooth, col, hexc('fff6d8'))
    col = mix(m, hole, col, hexc('020503'))
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', crk, 1.6), 1.0), col, hexc('030805'))
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    flick = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 6.0, 'Detail': 4.0}).outputs[0]
    e = m.math('ADD', m.math('MULTIPLY', m.math('POWER', crk, 3.0), 2.4), m.math('MULTIPLY', hole, m.math('MULTIPLY', m.math('POWER', flick, 2.0), 1.6)))
    hgt = m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', n, .5), m.math('MULTIPLY', f, .22)), m.math('MULTIPLY', crk, .5))
    bp = m.n('ShaderNodeBump', {'Height': hgt, 'Strength': .75, 'Distance': 2.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .48, 'Specular IOR Level': .5, 'Subsurface Weight': .12, 'Subsurface Radius': (1.0, .8, .4), 'Subsurface Scale': 2.0, 'Normal': bp.outputs[0],
                                         'Emission Color': hexc('4dffa0'), 'Emission Strength': m.math('MULTIPLY', e, oi)})
    return m.surface(b.outputs[0])


class Head:
    """a head and its jaw on one hinge"""

    def __init__(self, name, d, mat, step, lo, hi):
        self.d = d
        self.e = join([hewn(f'{name}-head', d, 'head', lo, hi, step, mat)], name)
        self.j = hewn(f'{name}-jaw', d, 'jaw', lo, hi, step, mat)
        self.j.parent = self.e
        self.parts = [self.e.children[0], self.j]

    def pose(self, x, y, size, jaw, roll=0.0, yaw=0.0, pitch=0.0, depth=0.0, glow=1.0):
        """canvas place, size = px per model unit, jaw in degrees; yaw turns the face toward us"""
        self.e.matrix_world = Matrix.Translation((x, -depth, -y)) @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(-math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Scale(size, 4)
        hx, hz = self.d['hinge']
        self.j.matrix_local = Matrix.Translation((hx, 0, hz)) @ Matrix.Rotation(math.radians(jaw), 4, 'Y') @ Matrix.Translation((-hx, 0, -hz))
        for o in self.parts:
            o.color = (1, 1, 1, glow)


def room_grave():
    S.sky(hexc('dff5d8') * .55, hexc('1f5a3a') * .40, hexc('0c4a2a') * .5, 1.0, ((-2.3, .5, .14, .6, (5.4, 5.8, 5.0)), (-.6, .3, .2, .5, (1.4, 3.0, 1.9)), (1.4, .7, .3, .3, (1.2, 2.4, 1.6))))


def skull_scene(which):
    def f(quick):
        import mordrienne1 as M
        box, ts, pose = M.SOLID[which]
        px = S.scene(*box, quick, samples=24, bounces=4)
        room_grave()
        B.light('SUN', (-40, -80, 100), hexc('fffbe6'), 4.2)
        B.light('SUN', (90, -20, -10), hexc('3bff9a'), 1.8)
        B.light('SUN', (-90, 20, -60), hexc('1fd07a'), 2.2)
        inner = B.light('POINT', (0, 0, 0), hexc('5dffa8'), 0, 5)
        under = B.light('POINT', (0, 0, 0), hexc('35ff8e'), 0, 10)
        h = Head('skull', sculpt.SKULL, bone(), .026 if quick else .014, (-1.05, -.95, -1.15), (1.35, .95, 1.10))

        def update(t):
            x, y, size, jaw, roll, glow = pose(t)
            h.pose(x, y, size, jaw, roll, 30, 0, 0, glow)
            inner.location = (x + .15 * size, .0, -y - .30 * size)            # fire behind the teeth
            inner.data.energy = 26 * size ** 2 * glow
            under.location = (x - .2 * size, -.8 * size, -y - 1.5 * size)
            under.data.energy = 14 * size ** 2 * glow
        ts, im = S.run(ts, update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Bai Long
PEARL, SKY, BLUE, NAVY = hexc('f6fdff'), hexc('9fe4ff'), hexc('1f9dff'), hexc('0b3f86')


def pearl_head():
    """white hide worked in small scales, golden antlers"""
    m = B.Mat('pearlhead')
    tooth, hole, horn, red = kinds(m)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    sq = m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (17.0, 17.0, 21.0)}).outputs[0]
    v = m.n('ShaderNodeTexVoronoi', {'Vector': sq, 'Scale': 1.0, 'Randomness': .35, 'Smoothness': .25}, feature='SMOOTH_F1')
    cell = v.outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 2.4, 'Detail': 7.0, 'Roughness': .6}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    x = m.n('ShaderNodeSeparateXYZ', {0: co}).outputs[0]
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 3.6)
    where = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', 1.25, x), 1.6), 0.0), 1.0)   # the muzzle is smooth
    sc = m.math('MULTIPLY', m.math('SUBTRACT', cell, .30), where)
    k = m.math('ADD', m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', n, .35), .42), m.math('MULTIPLY', sc, .75)), edge)
    col = m.ramp(k, [(.18, hexc('1c4f8a')), (.40, hexc('8cc4ea')), (.60, hexc('e8f7ff')), (.90, hexc('ffffff'))])
    col = mix(m, tooth, col, hexc('fffbe8'))
    col = mix(m, red, col, hexc('9c1030'))
    col = mix(m, horn, col, hexc('f2b13c'))
    col = mix(m, hole, col, hexc('05101c'))
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('POWER', fr, 3.0), .55), .02), oi)
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('MULTIPLY', n, .15), sc), 'Strength': .8, 'Distance': 1.6})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': m.math('MULTIPLY', horn, .85), 'Roughness': .24, 'Coat Weight': .8, 'Coat Roughness': .06, 'Specular IOR Level': .6, 'Normal': bp.outputs[0], 'Emission Color': hexc('49b4ff'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def pearl_scale(name='pearlscale'):
    """colour layer 'k': red 0 root .. 1 free edge, green = belly plate, blue = fin"""
    m = B.Mat(name)
    a = m.n('ShaderNodeVertexColor', layer_name='k')
    s = m.n('ShaderNodeSeparateColor', {0: a.outputs[0]})
    r, belly, fin = s.outputs[0], s.outputs[1], s.outputs[2]
    col = m.ramp(r, [(.05, hexc('0b3568')), (.40, hexc('6db4e8')), (.72, hexc('eaf8ff')), (1.0, hexc('ffffff'))])
    col = mix(m, belly, col, m.ramp(r, [(.0, hexc('8a5a1c')), (.5, hexc('f0c878')), (1.0, hexc('fff4d0'))]))
    col = mix(m, fin, col, m.ramp(r, [(.0, hexc('0d4a9a')), (.5, hexc('2fa8ff')), (1.0, hexc('dff6ff'))]))
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('POWER', fr, 3.0), .5), m.math('MULTIPLY', fin, m.math('ADD', .25, m.math('MULTIPLY', r, .8)))), oi)
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .20, 'Coat Weight': .9, 'Coat Roughness': .05, 'Specular IOR Level': .6, 'Emission Color': hexc('49b4ff'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


class Serpent:
    """a tube clad in real overlapping scales, wide plates under the belly, a row of flame fins along the back. Rebuilt along a new path every frame"""
    STEP, AROUND = 4.9, 15

    def __init__(self, length, mat):
        n = int(length / self.STEP)
        V, Fc, K = [], [], []                                                # (arc length, angle, height over the skin, lift along the normal kind)

        def patch(s0, th, ds, dth, h, belly):
            """a shield: 5 across, 4 along, its free edge raised and pointed"""
            b = len(V)
            for i in range(5):
                u = i / 4
                for j in range(5):
                    v = j / 2 - 1
                    wide = (1 - .10 * u) * (math.sqrt(max(0, 1 - max(0, u - .45) ** 2 / .36)) if not belly else 1)
                    V.append((s0 + ds * (u - .06 * v * v * (1 if belly else 0)), th + dth * v * wide, h * u ** .8 * (1 - .35 * v * v) + .15, 0))
                    K.append((u, belly, 0, 1))
            for i in range(4):
                for j in range(4):
                    q = b + i * 5 + j
                    Fc.append((q, q + 1, q + 6, q + 5))
        for i in range(n):
            s0 = i * self.STEP
            patch(s0, -math.pi / 2, self.STEP * 1.6, .74, .13, 1)
            for j in range(self.AROUND):
                th = -math.pi / 2 + .74 + (j + .5 + .5 * (i % 2)) / (self.AROUND + .5) * (math.tau - 1.48)
                patch(s0, th, self.STEP * 1.75, (math.tau - 1.48) / self.AROUND * .56, .16, 0)
        rnd = random.Random(3)
        for i in range(int(length / 8.5)):                                   # fins: thin blades swept back
            s0, h = i * 8.5 + 3, rnd.uniform(.9, 1.3)
            b = len(V)
            for q, (ds, z) in enumerate(((0, 0), (9.5, 0), (15, h * .55), (20, h), (10, h * .72), (3, h * .40))):
                for sd in (-1, 1):
                    V.append((s0 + ds, math.pi / 2 + sd * (.09 if z == 0 else .02), z * 1.05, 0))
                    K.append((z / 1.3, 0, 1, 1))
            for sd in (0, 1):
                f = [b + 2 * q + sd for q in range(6)]
                Fc.append(tuple(f if sd else f[::-1]))
            for q in range(6):
                a, c = b + 2 * q, b + 2 * ((q + 1) % 6)
                Fc.append((a, c, c + 1, a + 1))
        rows = n + 1                                                         # the skin under them
        b = len(V)
        for i in range(rows):
            for j in range(16):
                V.append((i * self.STEP, j * math.tau / 16, 0, 0))
                K.append((0, 0, 0, 1))
        for i in range(rows - 1):
            for j in range(16):
                Fc.append((b + i * 16 + j, b + i * 16 + (j + 1) % 16, b + (i + 1) * 16 + (j + 1) % 16, b + (i + 1) * 16 + j))
        self.V = np.array(V, np.float64)
        me = bpy.data.meshes.new('serpent')
        me.from_pydata([(0, 0, 0)] * len(V), [], Fc)
        c = me.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.array(K, np.float32).ravel())
        for p in me.polygons:
            p.use_smooth = True
        self.me, self.o = me, bpy.data.objects.new('serpent', me)
        bpy.context.collection.objects.link(self.o)
        me.materials.append(mat)

    def lay(self, p, w, glow=1.0):
        """p (n, 3) canvas points x, y down, depth toward us, from the neck to the tail; w = radii"""
        P = np.stack([p[:, 0], -p[:, 2], -p[:, 1]], 1).astype(np.float64)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = d[-1]
        s = np.minimum(self.V[:, 0], L)
        at_ = lambda A: np.stack([np.interp(s, d, A[:, i]) for i in range(A.shape[1])], 1)
        tg = np.gradient(P, d, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        up = np.array([0, 0, 1.0]) - tg * tg[:, 2:3]
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        side = np.cross(tg, up)
        c, u, v, r = at_(P), at_(up), at_(side), np.interp(s, d, w)
        th = self.V[:, 1]
        n = u * np.sin(th)[:, None] + v * np.cos(th)[:, None]
        fin = np.clip(r / np.max(w), .0, 1) ** .4
        co = c + n * (r * (1 + self.V[:, 2] * np.where(self.V[:, 2] > .3, fin, 1)))[:, None]
        self.me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        self.me.update()
        self.o.update_tag()
        self.o.hide_render = bool(L < 6)
        self.o.color = (1, 1, 1, glow)


def dragon(quick):
    import bailong1 as D
    px = S.scene(*D.BOX, quick, samples=24, bounces=5)
    S.sky(hexc('cfeaff') * .55, hexc('1a56a0') * .32, hexc('020d20'), 1.0, ((-2.3, .5, .14, .6, (6.6, 7, 7.4)), (-.6, .3, .2, .5, (1.0, 2.4, 4.4)), (1.4, .7, .3, .3, (3, 2.6, 1.8))))
    B.light('SUN', (-50, -50, 110), hexc('fffdf6'), 2.7)
    B.light('SUN', (60, 30, -70), hexc('2b98ff'), 2.4)
    B.light('SUN', (90, -30, 40), hexc('ffd894'), .9)
    h = Head('dragon', sculpt.DRAGON, pearl_head(), .034 if quick else .017, (-1.75, -1.05, -1.0), (2.0, 1.05, 1.75))
    sm = pearl_scale()
    s = Serpent(225, sm)
    hair = S.steel('hair', hexc('dff4ff'), .34, .2, 0.0, bump=.1, glow=hexc('3fb0ff'))
    au = S.steel('whisker', hexc('ffd27a'), .25, .2, .8)
    rnd = random.Random(8)
    MANE = [(tube(f'm{i}', hair, 26, 3), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.72, 1.15), rnd.uniform(0, 6)) for i in range(44)]
    BEARD = [(tube(f'b{i}', hair, 16, 3), rnd.uniform(-1, 1), rnd.uniform(.7, 1.1), rnd.uniform(0, 6)) for i in range(7)]
    WH = [tube(f'w{i}', au, 30, 4) for i in range(2)]
    eye = [ball(f'e{q}', (0, 0, 0), .075, S.light_mat(f'eye{q}', hexc('ffcf5a')), sub=2) for q in (-1, 1)]
    for q, o in zip((-1, 1), eye):
        o.parent = h.e
        o.matrix_local = Matrix.Translation((.47, q * .40, .20))
        o.color = (1, 1, 1, 6)
    size = 130 * D.SC

    def update(t):
        q = D.pose(t)
        k = size * q['grow'] * 1.06
        x0, y0 = q['head']
        h.pose(x0, y0, k, 3 + 34 * q['jaw'], q['roll'], 24, 0, 6, q['glow'])
        p, w = q['body']
        if p is None:
            s.o.hide_render = True
        else:
            n = np.linspace(0, 1, len(p))
            dep = np.cos(n * 8.2 - t * 17) * 13 * np.sin(np.pi * np.clip(n, 0, 1)) * q['amp'] / 15
            s.lay(np.column_stack([p, dep]), w, q['glow'])
        for (o, put), a, b, ln, ph in MANE:                                  # from the back of the skull, streaming
            u = np.linspace(0, 1, 26)
            an = a * .95
            ln = ln * 1.95 * k * (.6 + .4 * q['grow'])
            x = x0 - (.30 + .10 * abs(a)) * k - np.cos(an) * u * ln - 5 * u * u
            y = y0 - .20 * k + a * .52 * k + np.sin(an) * u * ln * .62 + np.sin(u * 6 - t * 24 + ph) * 5.5 * u + 5 * u * u
            put(np.column_stack([x, y, b * .42 * k * (1 - .5 * u) + 2]), 2.9 * (1 - u) ** .8 * (.5 + .9 * np.minimum(1, u * 4)) + .12)
            o.color = (1, 1, 1, .10 + .10 * q['glow'])
            o.hide_render = t < .02
        for (o, put), a, ln, ph in BEARD:
            u = np.linspace(0, 1, 16)
            jx, jy = x0 + (.95 - .5 * q['jaw'] * .3) * k * .9, y0 + (.52 + .55 * q['jaw']) * k
            put(np.column_stack([jx - 10 * a - u * 26 * ln, jy + u * 15 * ln + np.sin(u * 5 - t * 22 + ph) * 3 * u, 4 + 6 * a * 0 + 0 * u]), 1.5 * (1 - u) ** .8 + .1)
            o.color = (1, 1, 1, .15)
        for (o, put), sd in zip(WH, (-1, 1)):
            u = np.linspace(0, 1, 30)
            x, y = x0 + 1.52 * k * .92, y0 - .10 * k
            put(np.column_stack([x + 6 * np.sin(u * 3) - u * 62, y + sd * (3 + 22 * np.sin(u * 2.4)) + np.sin(u * 7 - t * 24) * 4.5 * u, 12 + 0 * u]), 1.5 * (1 - u) ** .7 + .25)
    ts, im = S.run(D.JOBS['bailong-s1-dragon']['ts'], update, quick)
    return ts, px, im


SCENES = {'fei-swallow': swallow, 'fei-feathers': feathers, 'mordrienne-gather': skull_scene('gather'), 'mordrienne-fly': skull_scene('fly'), 'mordrienne-bite': skull_scene('bite'), 'bailong-dragon': dragon}
