"""Dark things: the eye Mordrienne opens in the ground, the geode that breaks out under Nyra's rune, Mo Ye's thousand petals."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

import solid as B
import studio as S
from b_beasts import mix
from b_flora import Petal, room_blood, velvet
from b_gems import amethyst
from b_ground import hold_floor
from b_relics import raw
from kit import clamp, hexc, out3, prog, smooth

UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)
# the picture plane of the tilted camera: canvas x right, y down, toward us
SIDE, HIGH, NEAR = Vector((1, 0, 0)), Vector((0, FL, UP)), Vector((0, -UP, FL))
FACE = Matrix((SIDE, -NEAR, HIGH)).transposed().to_4x4()                      # local x right, -y toward us, z up in the picture


# ------------------------------------------------------------------ Mordrienne
def room_curse():
    S.sky(hexc('d6ffe6') * .60, hexc('1f5a42') * .40, hexc('010604'), 1.0, ((-2.3, .5, .10, .7, (7, 8.4, 7.4)), (-.75, .3, .08, .6, (2.4, 6, 4)), (1.35, .6, .3, .4, (1.4, 4.4, 2.6))))
    B.light('SUN', (-60, -60, 100), hexc('f0fff6'), 3.4)
    B.light('SUN', (80, 40, 10), hexc('22e08a'), 1.6)


def snake_skin():
    """black slate that grew scales; the light of the curse stands in the joints. object colour alpha = that light"""
    m = B.Mat('lid')
    uv = m.n('ShaderNodeUVMap', uv_map='u').outputs[0]
    sc = m.n('ShaderNodeTexVoronoi', {'Vector': uv, 'Scale': 1.0, 'Randomness': .45}, feature='DISTANCE_TO_EDGE').outputs[0]
    cell = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeTexVoronoi', {'Vector': uv, 'Scale': 1.0, 'Randomness': .45}, feature='F1').outputs[1]}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .12, 'Detail': 9.0, 'Roughness': .7}).outputs[0]
    dome = m.math('MINIMUM', m.math('MULTIPLY', sc, 2.6), 1.0)
    k = m.math('ADD', m.math('MULTIPLY', n, .7), m.math('ADD', m.math('MULTIPLY', cell, .22), m.math('MULTIPLY', dome, .16)))
    col = m.ramp(k, [(.25, hexc('040807')), (.55, hexc('111c18')), (.90, hexc('4a5f56'))])
    seam = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', sc, 9.0), 1.0)), 2.0)
    patch = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .46), 7.0), 0.0), 1.0)
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', m.math('POWER', dome, .6), 1.0), m.math('MULTIPLY', n, .5)), 'Strength': .9, 'Distance': 2.6})
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .34, 'Specular IOR Level': .6, 'Coat Weight': .35, 'Coat Roughness': .2, 'Normal': bp.outputs[0], 'Emission Color': hexc('1fe58a'), 'Emission Strength': m.math('MULTIPLY', m.math('MULTIPLY', seam, patch), oi)})
    return m.surface(b.outputs[0])


def iris():
    """the ball: dark wet green, veins, and an iris painted where it looks. returns the material and its dials: look, slit, light"""
    m = B.Mat('iris')
    p = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Object']})
    look, slit, lit = (m.n('ShaderNodeValue') for _ in range(3))
    X, Z = m.math('SUBTRACT', p.outputs[0], look.outputs[0]), m.math('ADD', p.outputs[2], -1.5)
    r = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', X, X), m.math('MULTIPLY', Z, Z)))
    q = m.math('DIVIDE', r, 34.0)
    a = m.math('ARCTAN2', Z, X)
    pol = m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', m.math('COSINE', a), 6.0), 1: m.math('MULTIPLY', m.math('SINE', a), 6.0), 2: m.math('MULTIPLY', q, .9)}).outputs[0]
    f1 = m.n('ShaderNodeTexNoise', {'Vector': pol, 'Scale': 2.2, 'Detail': 7.0, 'Roughness': .62, 'Distortion': .5}).outputs[0]
    f2 = m.n('ShaderNodeTexNoise', {'Vector': pol, 'Scale': 6.0, 'Detail': 3.0}).outputs[0]
    fib = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', f1, .5)), 9.0), 1.0)), 1.6)
    inn = m.math('LESS_THAN', q, 1.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', f1, .75), m.math('MULTIPLY', f2, .25)), [(.30, hexc('022016')), (.48, hexc('06623c')), (.60, hexc('18c878')), (.74, hexc('b6ff9a'))])
    ringk = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', q, .93)), 13.0)), 0.0), 1.5)
    # the slit: narrow at both ends
    u = m.math('DIVIDE', Z, 30.0)
    half = m.math('MULTIPLY', slit.outputs[0], m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', u, u)), 0.0), .8))
    ds = m.math('SUBTRACT', m.math('ABSOLUTE', X), half)
    hole = m.math('MULTIPLY', m.math('LESS_THAN', ds, 0.0), m.math('LESS_THAN', m.math('ABSOLUTE', u), 1.0))
    halo = m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('DIVIDE', m.math('MAXIMUM', ds, 0.0), 9.0)), 0.0), 2.2), m.math('LESS_THAN', m.math('ABSOLUTE', u), 1.06))
    vn = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .07, 'Detail': 8.0, 'Distortion': 2.2}).outputs[0]
    vein = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', vn, .5)), 22.0), 1.0)), 2.0)
    white = mix(m, vein, m.ramp(vn, [(.3, hexc('030b08')), (.7, hexc('12382a'))]), hexc('0fae66'))
    col = mix(m, inn, white, mix(m, hole, mix(m, ringk, col, hexc('02140d')), hexc('000201')))
    e_in = m.math('MULTIPLY', m.math('ADD', m.math('ADD', m.math('MULTIPLY', fib, m.math('SUBTRACT', 1.15, q)), m.math('MULTIPLY', halo, 1.5)), .10), m.math('SUBTRACT', 1.0, hole))
    deep = m.math('MULTIPLY', hole, m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('DIVIDE', r, 26.0)), 0.0), 2.0), m.math('MAXIMUM', m.math('SUBTRACT', lit.outputs[0], 1.45), 0.0)))
    e = m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', e_in, inn), lit.outputs[0]), m.math('ADD', deep, m.math('MULTIPLY', m.math('MULTIPLY', vein, m.math('SUBTRACT', 1.0, inn)), .25)))
    glow = mix(m, m.math('MINIMUM', m.math('MULTIPLY', halo, .9), 1.0), hexc('2cff94'), hexc('e4ff9c'))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', f1, m.math('MULTIPLY', q, .5)), 'Strength': .5, 'Distance': 2.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .30, 'Coat Weight': 1.0, 'Coat Roughness': .02, 'Coat IOR': 1.5, 'Normal': bp.outputs[0], 'Emission Color': glow, 'Emission Strength': e})
    return m.surface(b.outputs[0]), look.outputs[0], slit.outputs[0], lit.outputs[0]


def lid(name, sg, mat, A=81.0, R=41.0, nu=120, nv=34):
    """a stone eyelid: a shell round the long axis of the ball, thick at its edge. sg +1 upper, -1 lower; turned about x to open"""
    V, F, UV = [], [], []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        r = math.sqrt(max(0, 1 - min(1, abs(u)) ** 2.3)) ** .85
        for side in (0, 1):
            for j in range(nv + 1):
                v = j / nv
                a = sg * v * 1.95                                            # from its edge at the front round to the back
                p = Vector((u * A, -math.cos(a), math.sin(a)))
                lip = math.exp(-(v / .085) ** 2)
                fold = .035 * math.cos(v * 30) * math.exp(-v * 3.4)
                rough = .05 * noise.noise(Vector((u * 5, v * 6, sg * 3.0))) + .02 * noise.noise(Vector((u * 16, v * 19, sg)))
                k = (R + 3.0) * r * (1.0 if side else 1.10 + .075 * lip + fold + rough) + (.6 if side else 2.6)
                V.append((p.x * (1.0 if side else 1.03), p.y * k, p.z * k))
                UV.append((u * 11, v * 7.5 + .25 * math.sin(u * 9)))
    n = nv + 1
    ix = lambda i, side, j: (i * 2 + side) * n + j
    for i in range(nu):
        for j in range(nv):
            F += [(ix(i, 0, j), ix(i + 1, 0, j), ix(i + 1, 0, j + 1), ix(i, 0, j + 1)), (ix(i, 1, j), ix(i, 1, j + 1), ix(i + 1, 1, j + 1), ix(i + 1, 1, j))]
        F.append((ix(i, 0, 0), ix(i, 1, 0), ix(i + 1, 1, 0), ix(i + 1, 0, 0)))
    if sg < 0:
        F = [f[::-1] for f in F]
    o = raw(name, V, F, mat, True, 50)
    uv = o.data.uv_layers.new(name='u')
    li = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', li)
    uv.data.foreach_set('uv', np.array(UV, np.float32)[li].ravel())
    return o


def eye(quick):
    import mordrienne2 as V
    px = S.scene(*V.EYE, quick, tilt=True, samples=24, bounces=4)
    room_curse()
    slate = S.stone('slate', hexc('060a09'), hexc('141f1b'), hexc('4c6158'), .05, hexc('2dff96'), .9)
    skin = snake_skin()
    mat, look, slit, lit = iris()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * 77, v.co.y * 39, v.co.z * 39))
    ball_ = S.obj('ball', bm, mat, smooth=True)
    up, lo = lid('up', 1, skin), lid('lo', -1, skin)
    rnd = random.Random(8)
    slabs = []
    n = 13
    for i in range(n):                                                       # the ground it broke through, standing up round it
        a = (i + rnd.uniform(-.2, .2)) * math.tau / n + .2
        s = rnd.uniform(20, 30) * (1.0 if abs(math.cos(a)) < .8 else .8)
        o = S.plate(f'pl{i}', s, rnd.uniform(9, 14), slate, i + 3)
        slabs.append((o, Vector((math.cos(a) * 92, -math.sin(a) * 112, 0)), a, rnd.uniform(.30, .62) * (.7 if math.sin(a) > .3 else 1.15), rnd.uniform(3, 9), rnd.uniform(0, .05), rnd.uniform(0, 6)))
    small = []
    for i in range(26):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(1.0, 1.22)
        o = S.rock(f'r{i}', rnd.uniform(3, 8.5), slate, i + 9, rnd.uniform(.6, .9))
        small.append((o, Vector((math.cos(a) * 94 * r, -math.sin(a) * 114 * r, 1)), rnd.uniform(0, 6), rnd.uniform(0, .10)))
    lamp = B.light('POINT', (0, 0, 0), hexc('3cff9a'), 0, 12)

    def update(t):
        lk, pu, op, e, born, crumble = V.state(t)
        look.default_value, slit.default_value, lit.default_value = lk * 27, 3.0 + 14 * pu, 1.25 * e
        rise = out3(clamp(t / .16))
        M = FACE @ Matrix.Translation((0, 0, -26 * (1 - rise)))
        ball_.matrix_world = M @ Matrix.Diagonal((1, 1, .98, 1))
        for o, sg in ((up, 1), (lo, -1)):
            ang = sg * (.010 + op * (1.06 if sg > 0 else .92))
            o.matrix_world = M @ Matrix.Rotation(-ang, 4, 'X')
            o.color = (1, 1, 1, 2.6 * e * (.5 + .5 * op))
        for o, p, a, tilt, z, late, sp in slabs:
            g = out3(clamp((t - late) / .14)) + .10 * math.sin(math.pi * clamp((t - late) / .3))
            o.matrix_world = Matrix.Translation((p.x, p.y, -16 * (1 - g) + z * g)) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Rotation(-tilt * min(g, 1.15), 4, 'Y') @ Matrix.Rotation(sp, 4, 'Z')
            o.color = (1, 1, 1, 5.0 * e)
        for o, p, w, late in small:
            g = out3(clamp((t - late) / .12))
            hop = 10 * math.sin(math.pi * clamp((t - late) / .28))
            o.matrix_world = Matrix.Translation((p.x, p.y, -9 * (1 - g) + hop)) @ Euler((w, w * 2, w)).to_matrix().to_4x4()
            o.color = (1, 1, 1, 3 * e)
        c = FACE @ Vector((lk * 27, -74, 0))
        lamp.location, lamp.data.energy = c, 6.5e4 * e * op
    ts, im = S.run(V.JOBS['mordrienne-s2-eye']['ts'], update, quick)
    return ts, px, im


def shards(near):
    """splinters of the lids thrown up when the gaze breaks through"""
    def f(quick):
        import mordrienne2 as V
        px = S.scene(*V.GAZE, quick, samples=16, bounces=3)
        room_curse()
        slate = S.stone('slate', hexc('060a09'), hexc('141f1b'), hexc('4c6158'), .09, hexc('2dff96'), .9)
        P = [(S.chip(f's{i}', q[3] * .95, slate, i + 5, .55, .3) if i % 3 else S.rock(f's{i}', q[3] * .60, slate, i + 5, .8, 2), q) for i, q in enumerate(V.SHARDS)]
        lamp = B.light('POINT', (0, -10, 20), hexc('46ff9e'), 0, 14)

        def update(t):
            for i, (o, (a, v0, vy, s, w, ph, om, lf)) in enumerate(P):
                d = t - .08
                q = d / lf
                o.hide_render = not 0 < q < 1 or (math.sin(a) > 0) != near
                if o.hide_render:
                    continue
                x, y = math.cos(a) * (V.RX * .85 + v0 * d), math.sin(a) * (V.RY * .85 + v0 * .3 * d) - vy * d + 640 * d * d
                k = smooth(clamp(q * 12)) * (1 - smooth(clamp((q - .72) / .28)))
                o.matrix_world = Matrix.Translation((x, -math.sin(a) * (40 + v0 * d), -y)) @ Euler((ph + om * d, ph * 2 + w * d, ph + om * .7 * d)).to_matrix().to_4x4() @ Matrix.Scale(max(k, .01), 4)
                o.color = (1, 1, 1, 7 * math.exp(-d * 4) + .8)
            lamp.data.energy = 4e5 * math.exp(-((t - .12) / .09) ** 2) + 5e4 * (1 - prog(t, .3, .5))
        ts, im = S.run(V.JOBS['mordrienne-s2-gaze']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Nyra
def agate():
    """the cut face: rings of banded stone round the hollow. local x, z = the face, vertex colour 'k': red = 0 at the hollow .. 1 at the rind"""
    m = B.Mat('agate')
    a = m.n('ShaderNodeVertexColor', layer_name='k')
    s = m.n('ShaderNodeSeparateColor', {0: a.outputs[0]})
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .10, 'Detail': 5.0, 'Distortion': .8}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .35, 'Detail': 7.0, 'Roughness': .7}).outputs[0]
    q = m.math('ADD', s.outputs[0], m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .20))
    bands = [(.00, hexc('f4e6ff')), (.07, hexc('caa2f0')), (.12, hexc('fbf4ff')), (.19, hexc('6a34a8')), (.25, hexc('b98ae6')), (.31, hexc('f6ecff')), (.37, hexc('43206e')), (.45, hexc('8e5cc8')), (.50, hexc('e9d6ff')), (.56, hexc('57307f')), (.64, hexc('2a1738')),
             (.72, hexc('8d6f9e')), (.77, hexc('3a2648')), (.88, hexc('1b131f')), (1.0, hexc('3f3442'))]
    col = mix(m, s.outputs[1], m.ramp(q, [(p, c * .62) for p, c in bands]), hexc('1d0838'))
    rind = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', q, .80), 14.0), 0.0), 1.0)
    fine = m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', q, 190.0)), .5)
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', f, m.math('ADD', .10, rind)), m.math('MULTIPLY', fine, .05)), 'Strength': .6, 'Distance': 2.0})
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': mix(m, m.math('MULTIPLY', m.math('SUBTRACT', f, .35), .5), col, hexc('1a0f24')), 'Roughness': m.math('ADD', .10, m.math('MULTIPLY', rind, .7)), 'Coat Weight': m.math('SUBTRACT', 1.0, rind), 'Coat Roughness': .03, 'Normal': bp.outputs[0],
                                         'Subsurface Weight': .15, 'Subsurface Radius': (.8, .4, 1.0), 'Subsurface Scale': 4.0, 'Emission Color': hexc('b066ff'), 'Emission Strength': m.math('MULTIPLY', oi, m.math('MULTIPLY', m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', q, 1.0)), 3.0), .8))})
    return m.surface(b.outputs[0])


def half_geode(name, R, seed, rind, face, gem):
    """half a stone: its round back toward +y, the cut face looks at -y; hollow in the middle, lined with points. returns parts"""
    rnd = random.Random(seed)
    lump = lambda a, z=0.0: 1 + .10 * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, z * 1.7))) + .05 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4 + seed, z * 4)))
    n, H = 96, .60
    # face: from the rind to the lip of the hollow, then down into it
    V, F, K = [], [], []
    rows = [(1.0, .0, 1.0), (.985, -.02, .97), (.90, -.012, .82), (.80, 0, .60), (.72, 0, .38), (.65, 0, .16), (.61, .005, .04), (.585, .05, 0), (.52, .22, 0), (.40, .36, 0), (.22, .44, 0), (.02, .47, 0)]
    for r, y, k in rows:
        for i in range(n):
            a = i * math.tau / n
            q = r * R * (lump(a) if r > .8 else 1 + (lump(a) - 1) * .8)
            V.append((math.cos(a) * q, y * R + .8 * noise.noise(Vector((math.cos(a) * r * 5, math.sin(a) * r * 5, seed))), math.sin(a) * q * 1.06))
            K.append(k)
    m = len(rows)
    F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m - 1) for i in range(n)]
    o1 = raw(name + 'face', V, F, face, True, 40)
    c = o1.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set('color', np.array([(k, float(i >= 7 * n), 0, 1) for i, k in enumerate(K)], np.float32).ravel())
    # back: a rough dome
    V, F = [], []
    m = 26
    for j in range(m + 1):
        b = j / m * math.pi / 2
        for i in range(n):
            a = i * math.tau / n
            q = math.cos(b) * R * lump(a, j / m) * (1 + .05 * noise.noise(Vector((math.cos(a) * 7, math.sin(a) * 7, b * 7 + seed))))
            V.append((math.cos(a) * q, math.sin(b) * R * .80 * (1 + .10 * noise.noise(Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, b * 3)))), math.sin(a) * q * 1.06))
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)]
    o2 = raw(name + 'back', V, F, rind, False)
    P = [o1, o2]
    pts = []
    for i in range(105):                                                     # points crowd the hollow, all leaning to its middle
        rr, a = math.sqrt(rnd.random()) * H, rnd.uniform(0, math.tau)
        ln = R * rnd.uniform(.20, .40) * (1.15 - .35 * rr / H)
        y = float(np.interp(rr, [0, .22, .40, .52, .585], [.47, .44, .36, .22, .05])) * R
        o = S.crystal(f'{name}c{i}', ln, ln * rnd.uniform(.17, .26), gem, i + seed * 7, rnd.uniform(.45, .65), 6, .9, .15)
        d = Vector((-math.cos(a) * rr * .9 + rnd.uniform(-.25, .25), -.80, -math.sin(a) * rr * .9 + rnd.uniform(-.25, .25)))
        o.matrix_world = Matrix.Translation((math.cos(a) * rr * R, y + ln * .12, math.sin(a) * rr * R * 1.06)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        pts.append(o)
    return P, pts


def geode(near):
    def f(quick):
        import nyra2 as V
        from b_hearth import carry
        px = S.scene(*V.BOX, quick, tilt=True, samples=20, bounces=5, px=V.PX)
        S.sky(hexc('e0c4ff') * .9, hexc('3b1580') * .45, hexc('05010c'), 1.0, ((-2.35, .45, .16, .8, (9, 8, 10)), (-.75, .35, .12, .7, (4, 2.6, 6)), (-1.5, .8, .5, .10, (6, 5, 7)), (1.3, .8, .3, .3, (2, 1.6, 2.6))))
        B.light('SUN', (-90, -50, 60), hexc('fff2ff'), 3.6)
        B.light('SUN', (80, 30, 10), hexc('a050ff'), 1.6)
        hold_floor(-2)
        gem = amethyst()
        rnd = random.Random(12)
        parts = []
        if not near:
            rind = S.stone('rind', hexc('0b0810'), hexc('2c2433'), hexc('8c7c94'), .07, hexc('b26aff'), 1.0)
            face = agate()
            for s in (-1, 1):
                P, pts = half_geode(f'h{s}', 49, 4 + s, rind, face, gem)
                parts.append((s, carry(P + pts), P, pts))
        big = [(S.crystal(f'b{i}', q[1] + 14, q[2] * 1.05, gem, i + 3, rnd.uniform(.60, .76), bevel=.6), q) for i, q in enumerate(V.BIG)] if not near else []
        side = []
        for i, q in enumerate(V.BIG if not near else []):                     # younger points at the foot of every big one
            for k in range(3):
                a = k * 2.1 + i
                side.append((S.crystal(f'y{i}{k}', q[1] * rnd.uniform(.24, .46) + 8, q[2] * rnd.uniform(.40, .62), gem, i * 5 + k, .6, bevel=.4), q, a, rnd.uniform(.25, .55)))
        small = [(S.crystal(f's{i}', q[2] + 8, q[3] * 1.05, gem, i + 40, rnd.uniform(.5, .7), bevel=.4), q) for i, q in enumerate(V.SMALL) if (math.sin(q[0]) > .25) == near]
        bits = [(S.chip(f'c{i}', q[4] * .62, gem, i + 7, rnd.uniform(.35, .7)), q) for i, q in enumerate(V.BITS)] if near else []
        lamp = B.light('POINT', (0, 0, 0), hexc('c78aff'), 0, 12)
        heart = [B.light('POINT', (0, 0, 0), hexc('b46aff'), 0, 4) for _ in parts]

        def update(t):
            rise, op, hit, br, gone, crumble, e = V.state(t)
            for (s, put_, P, pts), h in zip(parts, heart):
                x = s * (14 + 70 * op)
                k = .55 + .45 * rise
                # closed: the cut faces look at each other; open: they lie back and look at us
                yaw = s * (math.pi / 2) * (1 - op) + s * .34 * op
                M = Matrix.Translation((x, 26 - 10 * op, 49 * k * .82 - 52 * (1 - rise) - 38 * crumble)) @ Matrix.Rotation(-s * .20 * op, 4, 'Y') @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-.34 * op, 4, 'X') @ Matrix.Scale(k, 4)
                put_(M)
                for o in P:
                    o.color = (1, 1, 1, 1.4 * e if o is P[0] else 3.0 * e)
                for o in pts:
                    o.color = (1, 1, 1, .12 + .50 * e)
                h.location, h.data.energy = M @ Vector((0, -8, 0)), 2.4e4 * e * op
            for i, (o, (x, h, w, ln)) in enumerate(big):
                g = out3(clamp((t - .035 - .012 * (i % 4)) / .09)) + .04 * math.sin(math.pi * clamp((t - .10) / .16))
                j = .82 * (1 - gone)
                d = Vector((ln, -.10, 1)).normalized()
                o.hide_render = g <= .02 or gone >= .98
                o.matrix_world = Matrix.Translation(Vector((x * .8, 0, -10)) - d * (h + 12) * (1 - g)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(i * 1.3, 4, 'Z') @ Matrix.Diagonal((max(j / .82, .01), max(j / .82, .01), 1 / UP, 1))
                o.color = (1, 1, 1, .10 + .46 * e + 1.7 * br)
            for o, (x, h, w, ln), a, lean in side:
                g = out3(clamp((t - .07) / .10))
                d = Vector((ln + math.cos(a) * lean, -.10 - .4 * abs(math.sin(a)) * lean, 1)).normalized()
                o.hide_render = g <= .02 or gone >= .98
                o.matrix_world = Matrix.Translation(Vector((x * .8 + math.cos(a) * w * .7, -abs(math.sin(a)) * w * .9, -8)) - d * 60 * (1 - g)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((max(1 - gone, .01), max(1 - gone, .01), 1 / UP, 1))
                o.color = (1, 1, 1, .10 + .46 * e + 1.7 * br)
            for o, (a, rr, h, w, i) in small:
                g = out3(clamp((t - .045 - .01 * (i % 5)) / .09))
                hh = h * (.62 if math.sin(a) > 0 else 1) / UP
                d = Vector((math.cos(a) * .55, -math.sin(a) * .25, 1)).normalized()
                o.hide_render = g <= .02 or gone >= .98
                z = hh / (h + 0.0)
                o.matrix_world = Matrix.Translation(Vector((math.cos(a) * V.RX * rr, -math.sin(a) * V.RY / FL * rr, -5)) - d * (hh + 8) * (1 - g)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(i * 1.7, 4, 'Z') @ Matrix.Diagonal((max(1 - gone, .01), max(1 - gone, .01), z, 1))
                o.color = (1, 1, 1, .10 + .46 * e + 1.5 * br)
            for o, (x, y, vx, vy, s, w, ph, om, lf, i) in bits:
                d = t - .58
                q = d / lf
                o.hide_render = not 0 < q < 1
                if o.hide_render:
                    continue
                k = 1 - smooth(clamp((q - .55) / .45))
                Y = y + vy * d + 380 * d * d
                o.matrix_world = Matrix.Translation(SIDE * (x + vx * d) - HIGH * Y + NEAR * (30 + om * 8 * d)) @ Euler((ph + om * d, ph * 2 + om * .7 * d, ph + om * d)).to_matrix().to_4x4() @ Matrix.Scale(max(k, .01), 4)
                o.color = (1, 1, 1, .6 + 1.6 * math.exp(-d * 8))
            lamp.location, lamp.data.energy = (0, -40, 40), 3.4e5 * hit + 2.6e5 * br * (1 - gone) + 2.4e4 * (1 - gone)
        ts, im = S.run(V.JOBS['nyra-s2-geode']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Mo Ye
class Flock:
    """petals that share a few skins: (black, red) x four shapes, 1 unit long, middle at the origin, along +x, face to -y"""

    def __init__(self, items):
        dark = velvet('dark', hexc('020001'), hexc('0d0207'), hexc('4c0a1c'), hexc('ff1f4c'), hexc('5c0c20'))
        red = velvet('red', hexc('3c0312'), hexc('b00a34'), hexc('ff8aa6'), hexc('ff3f6c'), hexc('ff8aa4'), hexc('ffb48a'))
        self.skin = {}
        for r, mat in ((False, dark), (True, red)):
            for k, (w, tip, cup, curl, side, frill) in enumerate(((.30, .62, .9, .12, .03, .8), (.24, .66, .7, -.10, -.04, .6), (.27, .58, 1.1, .16, .05, 1.0), (.150, .42, 1.1, .05, .03, .25))):
                for v in range(2):
                    p = Petal(f'p{r}{k}{v}', mat, 24, 11, .012)
                    p.shape(1, w * (1 + .1 * v), tip, curl * (1 - 1.6 * v), cup, side * (1 - 2 * v), frill, k * 3 + v)
                    p.o.data.transform(Matrix.Translation((-.5, 0, 0)))
                    p.o.hide_render = True
                    self.skin[(r, k, v)] = p.o
        self.o = []
        for i, (kind, is_red) in enumerate(items):
            src = self.skin[(bool(is_red), kind, i % 2)]
            o = bpy.data.objects.new(f'q{i}', src.data)
            m = o.modifiers.new('s', 'SOLIDIFY')
            m.thickness, m.offset = .012, 0
            bpy.context.collection.objects.link(o)
            self.o.append(o)

    def put(self, i, x, y, ln, angle, turn, depth, left=1.0, light=.3, pitch=0.0, grow=1.0, wide=1.0):
        """canvas place of its middle, canvas angle, turn = rotation about its length (0 = its face to us), pitch = its tip toward us"""
        o = self.o[i]
        o.hide_render = left <= .02 or ln < 1 or grow <= .02
        if o.hide_render:
            return
        o.matrix_world = Matrix.Translation((x, -depth, -y)) @ Matrix.Rotation(angle, 4, 'Y') @ Matrix.Rotation(-pitch, 4, 'Z') @ Matrix.Rotation(turn, 4, 'X') @ Matrix.Diagonal((ln * grow, ln * grow * wide, ln * grow * wide, 1))
        o.color = (min(left, 1.0), 1, 1, light)


def petal_scene(which):
    """the lines of petals her cuts leave, the lance they make, the lance going through and coming apart"""
    def f(quick):
        import moyeult as V
        n = {'cut1': 0, 'cut2': 1, 'cut3': 2}.get(which)
        box, job = {'lance': (V.LANCE, 'moye-ult-lance'), 'pierce': (V.PIERCE, 'moye-ult-pierce')}.get(which, (V.CUTBOX, f'moye-ult-{which}'))
        px = S.scene(*box, quick, samples=18, bounces=4, px=1.5 if n is not None else 1.25)
        room_blood()
        B.light('SUN', (-60, -80, 80), hexc('fff0ee'), 2.6)
        B.light('SUN', (60, 70, 50), hexc('ff3a5a'), 2.2)                     # from behind: the hems light up
        lamp = B.light('POINT', (0, -40, 0), hexc('ff5a7a'), 0, 10)
        items = V.items(which)
        fl = Flock(items)

        def update(t):
            seen = set()
            for i, *q in V.petals(which, t):
                fl.put(i, *q)
                seen.add(i)
            for i, o in enumerate(fl.o):
                if i not in seen:
                    o.hide_render = True
            lamp.location, lamp.data.energy = V.lamp(which, t)
        ts, im = S.run(V.JOBS[job]['ts'], update, quick)
        return ts, px, im
    return f


SCENES = {'mordrienne-eye': eye, 'mordrienne-shards-far': shards(False), 'mordrienne-shards-near': shards(True), 'nyra-stone-far': geode(False), 'nyra-stone-near': geode(True),
          'moye-cut1': petal_scene('cut1'), 'moye-cut2': petal_scene('cut2'), 'moye-cut3': petal_scene('cut3'), 'moye-lance': petal_scene('lance'), 'moye-pierce': petal_scene('pierce')}
