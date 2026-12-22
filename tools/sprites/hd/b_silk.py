"""Lucien's things: the veil of blood-red silk, the heart in its cage of thorns, the beads told along the thread, six black wings with fire in their hems."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import colossus
import solid as B
import studio as S
from b_arms import tube
from b_beasts import mix
from b_ground import ball
from b_guard import cast
from b_hearth import black_iron, ring
from b_wings import feather_mesh, plume
from kit import TAU, hexc
from tiger import build as no_tiger

UP = math.cos(B.ELEV)


def room_grace(k=1.0):
    S.sky(hexc('ffe6d2') * .55 * k, hexc('6a2028') * .34 * k, hexc('0a0204'), 1.0, ((-2.3, .5, .12, .7, (9 * k, 8 * k, 7 * k)), (-.7, .3, .10, .6, (6 * k, 2.8 * k, 1.8 * k)), (1.35, .6, .3, .4, (5 * k, 1.8 * k, 1.8 * k))))


# ------------------------------------------------------------------ the veil
def silk():
    """uv: across 0..1 (its two free edges are 0 and 1), down 0..1. red silk that lets light through, gold embroidery on the hem and along the opening. object colour alpha = light in the gold"""
    m = B.Mat('silk')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    AB = lambda x: m.math('ABSOLUTE', x)
    band = lambda x, a, b: m.math('MULTIPLY', m.math('GREATER_THAN', x, a), m.math('LESS_THAN', x, b))
    side = m.math('SUBTRACT', .5, AB(m.math('SUBTRACT', U, .5)))               # distance to the nearer free edge
    up = m.math('SUBTRACT', 1.0, V)                                           # height over the hem
    au = m.math('MAXIMUM', band(up, 0.0, .014), band(up, .098, .106))
    au = m.math('MAXIMUM', au, m.math('MAXIMUM', m.math('LESS_THAN', side, .007), band(side, .026, .0285)))
    # a running scroll between the two lines of the hem
    w = m.math('ADD', .055, m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', U, 150.0)), .026))
    au = m.math('MAXIMUM', au, m.math('LESS_THAN', AB(m.math('SUBTRACT', up, w)), .0052))
    fu = m.math('SUBTRACT', m.math('FRACT', m.math('MULTIPLY', U, 150.0 / math.pi)), .5)
    leaf = m.math('ADD', m.math('POWER', m.math('MULTIPLY', fu, 3.6), 2.0), m.math('POWER', m.math('MULTIPLY', m.math('SUBTRACT', up, .055), 62.0), 2.0))
    au = m.math('MAXIMUM', au, m.math('LESS_THAN', leaf, .55))
    dots = m.math('ADD', m.math('POWER', m.math('SUBTRACT', m.math('FRACT', m.math('MULTIPLY', V, 34.0)), .5), 2.0), m.math('POWER', m.math('MULTIPLY', m.math('SUBTRACT', side, .0165), 60.0), 2.0))
    au = m.math('MAXIMUM', au, m.math('LESS_THAN', dots, .075))
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 9.0), 1: m.math('MULTIPLY', V, 2.0), 2: 0.0}).outputs[0], 'Scale': 3.0, 'Detail': 5.0}).outputs[0]
    red = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .5), m.math('MULTIPLY', V, .5)), [(.18, hexc('6c0412')), (.52, hexc('9c0818')), (.90, hexc('4c020e'))])
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    e = m.math('MULTIPLY', oi, m.math('ADD', m.math('MULTIPLY', au, .8), m.math('MULTIPLY', m.math('POWER', fr, 3.0), .16)))
    thr = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 6.0), 1: V, 2: 0.0}).outputs[0], 'Scale': 26.0}, bands_direction='DIAGONAL').outputs[1]
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', au, 1.0), m.math('MULTIPLY', thr, m.math('MULTIPLY', au, .5))), 'Strength': .6, 'Distance': .7})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': mix(m, au, red, hexc('f2b04a')), 'Metallic': m.math('MULTIPLY', au, .95), 'Roughness': m.math('SUBTRACT', .34, m.math('MULTIPLY', au, .10)), 'Anisotropic': .6, 'Specular IOR Level': .6, 'Sheen Weight': .5, 'Sheen Tint': hexc('ff8a7a'), 'Normal': bp.outputs[0],
                                         'Emission Color': mix(m, au, hexc('ff2a3a'), hexc('ffb85a')), 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': hexc('b80a1c')})
    mx = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', m.math('SUBTRACT', 1.0, au), .30)})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def veil(near):
    """a hood over the head, falling to the ground round him, open in front; the half behind him and the half before him"""
    def f(quick):
        import lucien2 as V
        px = S.scene(*V.VEIL, quick, tilt=True, samples=22, bounces=4, px=2)
        room_grace(.9)
        B.light('SUN', (-60, -80, 80), hexc('fff0e6'), 2.6)
        B.light('SUN', (60, 80, 60), hexc('ff5a4a'), 1.3)                     # through the cloth from behind
        lamp = B.light('POINT', (0, 4, 50), hexc('ff9a5a'), 0, 12)            # whoever it covers shines through it
        nu, nv = 420, 90
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]
        O = []
        U, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        mid = lambda q: np.array([sum(U.ravel()[k] for k in t) / 4 for t in q])
        c = mid(F)
        front = np.abs(c - .5) > .5 * V.HALF                                  # which faces lie before him
        F = [t for t, k in zip(F, front) if k == near]
        o = B.mesh('veil', np.zeros((nu * nv, 3)), F, silk(), True)
        ix = np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get('vertex_index', ix)
        uv = o.data.uv_layers.new(name='u')
        uv.data.foreach_set('uv', np.stack([U.ravel()[ix], W.ravel()[ix]], 1).astype(np.float32).ravel())
        O.append(o)
        clasp = [ring('cl', 4.6, 1.0, 0, black_iron(), 40, 'Y'), ball('ru', (0, 0, 0), 3.0, S.gem('ruby', hexc('c40820'), hexc('ff3040'), 1.7, .04, .28, lines=.4), (1, .6, 1), 3)]

        def update(t):
            X, Y, Z = V.drape(U, W, t)
            o.data.vertices.foreach_set('co', np.stack([X, -Y, Z], -1).astype(np.float32).ravel())
            o.data.update()
            glow = math.exp(-((t - .40) / .10) ** 2)
            o.color = (1, 1, 1, .12 + 1.2 * glow)
            lamp.data.energy = 1.5e4 + 7e4 * glow
            k = V.clasped(t)
            for q in clasp:
                q.hide_render = k <= .02 or not near
                q.matrix_world = Matrix.Translation((0, -V.CLASP[1], V.CLASP[0])) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(k, 4) if q.name.startswith('cl') else Matrix.Translation((0, -V.CLASP[1] - 1, V.CLASP[0])) @ Matrix.Diagonal((k, .6 * k, k, 1))
                q.color = (1, 1, 1, .4 + 3 * glow)
        ts, im = S.run([t for t in V.JOBS['lucien-s2-veil']['ts'] if t < 1.42], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ the heart
def flesh():
    """living muscle: fibres wound round it, wet, light in its depth. object colour alpha = the beat"""
    m = B.Mat('flesh')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .10, 'Detail': 6.0, 'Roughness': .6}).outputs[0]
    fib = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Rotation': (0.0, .7, .3)}).outputs[0], 'Scale': .22, 'Distortion': 5.0, 'Detail': 3.0, 'Detail Scale': 1.6}).outputs[1]
    vn = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .12, 'Detail': 3.0}).outputs[1], 1: (16.0, 16.0, 16.0)}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': .085}, feature='DISTANCE_TO_EDGE').outputs[0]
    vein = m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', vn, 13.0), 1.0))
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .4}).outputs['Facing']
    k = m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', fib, .2))
    col = mix(m, m.math('MULTIPLY', vein, .6), m.ramp(k, [(.22, hexc('220105')), (.52, hexc('7c0512')), (.85, hexc('c01224'))]), hexc('ff6a3c'))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', fib, .22), m.math('ADD', m.math('MULTIPLY', vein, 1.0), n)), 'Strength': .5, 'Distance': 1.6})
    e = m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', m.math('POWER', m.math('SUBTRACT', 1.0, fr), 2.0), .16), m.math('MULTIPLY', vein, .9)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .22, 'Coat Weight': 1.0, 'Coat Roughness': .04, 'Subsurface Weight': .12, 'Subsurface Radius': (1.0, .15, .1), 'Subsurface Scale': 5.0, 'Normal': bp.outputs[0], 'Emission Color': hexc('ff5a3a'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def heart_clay(sq=0.0):
    c = colossus.Clay()
    P = lambda x, y, d: (x, -d, -y)
    add = lambda a, b, r0, r1, k: c.add(colossus.CAP, P(*a), P(*b), 1, k, r0, r2=r1)
    add((-8, -6, 0), (-4, 9, 3), 11.5, 9.0, 0)                                # left chamber down to the tip
    add((7, -7, 2), (-1, 11, 4), 11.0, 7.4, 7)
    add((-4, 7, 3), (3, 24, 2), 8.6, 1.6, 6)
    add((-12, -13, 2), (-7, -11, 4), 6.6, 7.0, 5)
    add((11, -13, 0), (7, -11, 3), 6.4, 6.6, 5)
    add((1, -12, 4), (-5, -27, 1), 5.2, 4.4, 4)                                # the great vessel, arched over
    add((-5, -27, 1), (-13, -31, -2), 4.4, 3.8, 3)
    add((-13, -31, -2), (-20, -25, -4), 3.8, 3.4, 2)
    add((7, -14, 1), (12, -29, -1), 4.4, 3.4, 4)
    add((-6, -27, 1), (-5, -38, 0), 2.6, 2.2, 1.5)
    add((-12, -31, -2), (-13, -40, -2), 2.4, 2.0, 1.5)
    add((12, -29, -1), (18, -33, -2), 2.6, 2.2, 1.5)
    add((-14, -14, 0), (-22, -18, -4), 3.6, 2.8, 3)
    add((14, -12, 0), (22, -13, -5), 3.4, 2.6, 3)
    return c.arr(), np.zeros(8), no_tiger(0)


def heart(quick):
    import lucien2 as V
    px = S.scene(*V.HEARTBOX, quick, samples=24, bounces=4, px=2)
    room_grace()
    B.light('SUN', (-60, -80, 80), hexc('fff0e6'), 2.6)
    B.light('SUN', (70, 40, 10), hexc('ff3a30'), 1.8)
    lamp = B.light('POINT', (0, -34, 0), hexc('ff6a3a'), 0, 8)
    core = cast('heart', heart_clay(), .7, (-32, -20, -32), (32, 20, 48), {0: flesh()})
    bark = S.stone('briar', hexc('060304'), hexc('221014'), hexc('7a5654'), .34, hexc('ff3a2a'), .9)
    thornm = S.steel('thorn', (.10, .045, .040), .22, .8, .35, scale=.5, bump=.3, glow=hexc('ff4a24'))
    vines = []
    for i, pts in enumerate(V.LOOPS):
        o, put = tube(f'v{i}', bark, 60, 6)
        P = np.array(pts)
        q = np.linspace(0, 1, 60)
        put(P, (1.7 + .35 * np.sin(q * 31 + i)) * np.interp(q, [0, .08, .92, 1], [.25, 1, 1, .2]))
        vines.append((o, Matrix.Identity(4)))
        for j in range(4, 58, 6):
            d = P[j + 1] - P[j]
            out = P[j] / (np.linalg.norm(P[j] * (1, 1, 1)) + 1e-6)
            tw = np.cross(d / (np.linalg.norm(d) + 1e-6), out)
            n = out * (.8 if j % 12 else .15) + tw * ((-1) ** (j // 6)) * .8
            c = S.crystal(f't{i}{j}', 7.4, 1.5, thornm, j, .12, 5, .95, .004)
            home = Matrix.Translation((P[j][0], -P[j][2], -P[j][1])) @ Vector((n[0], -n[2], -n[1])).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            vines.append((c, home))

    def update(t):
        s, beat, show = V.pulse(t)
        M = Matrix.Translation((V.HX, 0, -V.HY)) @ Matrix.Rotation(.16 * math.sin(t * 2.2), 4, 'Z')
        sq = 1 + .10 * beat
        core.matrix_world = M @ Matrix.Diagonal((s * sq, s * sq, s * (1 + .05 * beat), 1))
        core.color = (1, 1, 1, .22 + 1.5 * beat)
        core.hide_render = not show
        for o, h in vines:
            o.matrix_world = M @ Matrix.Rotation(.10 * t, 4, 'Z') @ Matrix.Scale(s * (1 + .03 * beat), 4) @ h
            o.color = (1, 1, 1, .05 + .8 * beat)
            o.hide_render = not show
        lamp.location, lamp.data.energy = (V.HX, -34, -V.HY), 2.4e4 * beat + 2e3
    ts, im = S.run(V.JOBS['lucien-s2-heart']['ts'], update, quick)
    return ts, px, im


def bead(quick):
    """a rosary bead of ruby in gold claws, and a bigger one of gold; origin = its middle. 0 ruby, 1 gold"""
    px = S.scene(16, 16, 8, 8, False, samples=60, bounces=5, px=4)
    room_grace()
    B.light('SUN', (-60, -80, 80), hexc('fff0e6'), 3.0)
    au = S.steel('gold', (1.0, .58, .16), .18, .3, scale=.8, bump=.3, glow=hexc('ffb040'))
    ru = ball('r', (0, 0, 0), 3.4, S.gem('ruby', hexc('d00a22'), hexc('ff3040'), 1.7, .04, .3, lines=.3), (1, 1, 1), 2)
    A = [ru] + [ring(f'c{i}', 3.7, .42, 0, au, 40) for i in range(2)]
    A[1].matrix_world = Matrix.Rotation(math.pi / 2, 4, 'Y')
    A[2].matrix_world = Matrix.Rotation(.5, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    G = [S.rock('g', 4.6, au, 4, 1, 3), ring('g2', 5.4, .8, 0, au, 40)]
    G[1].matrix_world = Matrix.Rotation(math.pi / 2 + .4, 4, 'X')
    ru.color = (1, 1, 1, .8)

    def update(i):
        for k, P in enumerate((A, G)):
            for o in P:
                o.hide_render = k != i
                if o is not ru:
                    o.color = (1, 1, 1, .03)
    ts, im = S.run([0, 1], update)
    return ts, px, im


# ------------------------------------------------------------------ the wings
def raven_feather():
    """black with a cold gloss, fire eating along its edge; object colour red = opacity, green = turned to light 0..1, alpha = the fire"""
    m = B.Mat('night')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], m.math('ABSOLUTE', uv.outputs[1])
    oi = m.n('ShaderNodeObjectInfo')
    rgb = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']})
    lt = rgb.outputs[1]
    rnd = m.math('MULTIPLY', oi.outputs['Random'], 37.0)
    barb = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('SUBTRACT', U, m.math('MULTIPLY', V, .10)), 1: 0.0, 2: 0.0}).outputs[0], 'Scale': 15.0, 'Distortion': .6, 'Detail': 2.0}).outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 7.0), 1: uv.outputs[1], 2: rnd}).outputs[0], 'Scale': 1.6, 'Detail': 5.0, 'Roughness': .65}).outputs[0]
    shaft = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', V, 5.0), 1.0)), 2.0)
    rim = m.math('MAXIMUM', V, m.math('MULTIPLY', m.math('POWER', U, 7.0), 1.0))
    burn = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', rim, m.math('MULTIPLY', n, .55)), 1.06), 5.0), 0.0), 1.0)
    dark = m.ramp(m.math('ADD', m.math('MULTIPLY', barb, .5), m.math('MULTIPLY', n, .5)), [(.2, hexc('020103')), (.6, hexc('0b080f')), (.95, hexc('241c2e'))])
    dark = mix(m, m.math('MULTIPLY', burn, .8), dark, hexc('5a0a08'))
    pale = m.ramp(U, [(.0, hexc('e8b04a')), (.35, hexc('ffeac0')), (.8, hexc('fffaf0')), (1.0, hexc('ffffff'))])
    col = mix(m, lt, dark, pale)
    e = m.math('ADD', m.math('MULTIPLY', burn, 2.6), m.math('ADD', m.math('MULTIPLY', shaft, .10), m.math('MULTIPLY', lt, .55)))
    ecol = mix(m, lt, m.ramp(burn, [(.0, hexc('ff1a10')), (.6, hexc('ff5a1a')), (1.0, hexc('ffc870'))]), hexc('ffe2a0'))
    bp = m.n('ShaderNodeBump', {'Height': barb, 'Strength': .5, 'Distance': .6})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .30, m.math('MULTIPLY', lt, .2)), 'Specular IOR Level': .7, 'Anisotropic': .5, 'Coat Weight': .4, 'Coat Roughness': .22, 'Coat Tint': hexc('c8b4ff'), 'Normal': bp.outputs[0], 'Emission Color': ecol, 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    fin = m.n('ShaderNodeMixShader', {0: rgb.outputs[0]})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(p.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def six(quick):
    import lucienult as V
    px = S.scene(*V.BOX, quick, samples=16, bounces=3, px=1.25)
    room_grace(.8)
    B.light('SUN', (-70, -80, 90), hexc('ffeee0'), 2.6)
    B.light('SUN', (70, 60, 40), hexc('ff4030'), 1.8)
    back = B.light('POINT', (0, 40, 80), hexc('ff6a4a'), 0, 20)
    front = B.light('POINT', (0, -70, 80), hexc('ffd9a0'), 0, 20)
    mat = raven_feather()
    protos = [feather_mesh(f'f{i}', mat, i, 1.0) for i in range(6)]
    for p in protos:
        p.hide_render = True
    O = {}
    for w, (feathers, _, _) in enumerate(V.WINGS):
        for j, _ in enumerate(feathers):
            for s in (-1, 1):
                o = bpy.data.objects.new(f'w{w}{j}{s}', protos[(j * 5 + w + (s > 0)) % 6].data)
                bpy.context.collection.objects.link(o)
                O[(w, j, s)] = o
    iron = S.steel('iron', (.075, .055, .060), .22, .8, scale=.35, bump=.4, glow=hexc('ff6a30'))
    N = 90
    hoops = [tube(f'h{i}', iron, N, 6) for i in range(2)]
    pins = [S.crystal(f'p{i}', 1, .17, iron, i, .10, 5, .95, .004) for i in range(18)]
    inner = ring('in', 1, .035, 0, S.steel('gold', (1.0, .58, .16), .18, .3, glow=hexc('ffb040')), 80, 'Y')

    def update(t):
        seen = set()
        for key, x, y, an, ln, row, w, al, light, fire in V.feathers(t):
            seen.add(key)
            o = O[key]
            s = key[2]
            a = math.radians(an)
            D = (s * math.cos(a), .06, -math.sin(a))
            dep = -20 + 5 * row - 9 * w + .4 * (key[1] % 11)
            plume(o, Vector((s * x, -dep, -y)), D, (s * -.22, -1, .24), ln * 1.10, (1.35, 1.55, 1.9, 2.1)[row], fire, al, light)
        for k, o in O.items():
            if k not in seen:
                o.hide_render = True
        h, e = V.crowned(t)
        k = np.linspace(0, TAU, N)
        r = V.HALO[2] * (.6 + .4 * h)
        M = Matrix.Translation((V.HALO[0], 26, -V.HALO[1])) @ Matrix.Rotation(-.22, 4, 'X')
        for (o, put), ph in zip(hoops, (0, math.pi)):
            o.hide_render = h <= .02
            rr = r + 1.5 * np.sin(k * 9 + ph + t * .6)
            put(np.stack([np.cos(k) * rr, np.sin(k) * rr, 1.6 * np.cos(k * 9 + ph + t * .6)], 1), np.full(N, 1.9 * max(h, .05)))
            o.matrix_world = M
            o.color = (1, 1, 1, .02 + .20 * e)
        for i, o in enumerate(pins):
            a = TAU * i / 18 + t * .12
            ln = (19 if i % 3 == 0 else 9.5) * h
            o.hide_render = h <= .02
            d = Vector((math.cos(a), 0, math.sin(a)))
            q = (d + Vector((-math.sin(a), 0, math.cos(a))) * .22).normalized()
            o.matrix_world = M @ Matrix.Translation(d * r) @ q.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(max(ln, .01), 4)
            o.color = (1, 1, 1, .02 + .22 * e)
        inner.hide_render = h <= .02
        inner.matrix_world = M @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(r - 5, 4)
        inner.color = (1, 1, 1, .1 + .9 * e)
        sw, fl = V.breath(t)
        back.data.energy = 4e4 + 1.6e5 * sw + 5e5 * fl
        front.data.energy = 6e5 * fl
    ts, im = S.run([t for t in V.JOBS['lucien-ult-wings']['ts'] if t < V.FREE + .72], update, quick)
    return ts, px, im


def quill(quick):
    """a white feather with gold in its shaft, 44 long, root at -x; 12 turns about its own length"""
    px = S.scene(60, 24, 30, 12, False, samples=40, bounces=4, px=3)
    from b_wings import holy_feather
    S.sky(hexc('fff7e6') * .8, hexc('8a7048') * .4, hexc('140c04'), 1.0)
    B.light('SUN', (-60, -80, 90), hexc('fffaf0'), 2.4)
    B.light('SUN', (60, 80, 30), hexc('ffd080'), 2.0)
    o = feather_mesh('q', holy_feather(hexc('ffe0a0'), ((.0, hexc('c98a2a')), (.30, hexc('ffe2a8')), (.70, hexc('fff8ec')), (1.0, hexc('ffffff')))), 2, 1.5)

    def update(i):
        a = -.9 + 1.8 * (.5 - .5 * math.cos(i / 12 * TAU))
        o.matrix_world = Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((-22, 0, 0)) @ Matrix.Diagonal((44, 44, 44 * 1.5, 1))
        o.color = (1, 0, 1, .9)
    ts, im = S.run(range(12), update)
    return ts, px, im


SCENES = {'lucien-veil-far': veil(False), 'lucien-veil-near': veil(True), 'lucien-heart': heart, 'lucien-bead': bead, 'lucien-six': six, 'lucien-quill': quill}
