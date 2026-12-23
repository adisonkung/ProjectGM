"""Lin Xue's Ultimate: the lotus as high as a house that opens in three rings, the pond it stands in, the small one the fallen get up in,
and two paper cranes."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_flora import Petal
from b_ground import ball
from b_koi import petal_mat, room_pond
from b_wyrm import cut
from kit import TAU, clamp, hexc, smooth


def stand(p, a, tilt, ln, w, k, row, i, root, z0, bow=.0, glow=.8, frill=.16):
    """a petal on its stem: a = which side, tilt from the upright, k = how far it has opened"""
    p.shape(ln, w * (.62 + .38 * k), .56, curl=.12 * (1 - k) * -1 + (.10 + bow) * k, cup=1.0 - .42 * k, seed=i * .7 + row, hook=-.06 + .05 * k, frill=frill)
    d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
    y = -Vector((-math.cos(a) * math.cos(tilt), -math.sin(a) * math.cos(tilt), math.sin(tilt)))              # its back looks out and down
    p.o.matrix_world = Matrix.Translation((math.cos(a) * root, math.sin(a) * root, z0)) @ Matrix((d, y, d.cross(y))).transposed().to_4x4()
    p.o.color = (1, 1, 1, glow)


def heart(s):
    """the seed head and its stamens for a flower with petals s long: returns a setter(open, light)"""
    au = S.steel('stamen', (1.0, .62, .12), .35, .2, .2, scale=.4 * 30 / s, glow=hexc('ffb43a'))
    pod = B.Mat('pod')
    co = pod.n('ShaderNodeTexCoord').outputs['Object']
    dots = pod.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 3.4}, feature='F1').outputs[0]
    dt = pod.math('MINIMUM', pod.math('MULTIPLY', dots, 3.4), 1.0)
    b = pod.n('ShaderNodeBsdfPrincipled', {'Base Color': pod.ramp(dt, [(.35, hexc('6b7a1c')), (.6, hexc('e8d85a')), (1.0, hexc('c8c04a'))]), 'Roughness': .45, 'Emission Color': hexc('ffd24a'), 'Emission Strength': pod.n('ShaderNodeObjectInfo').outputs['Alpha'],
                                           'Normal': pod.n('ShaderNodeBump', {'Height': dt, 'Strength': .8, 'Distance': 1.0}).outputs[0]})
    o = ball('pod', (0, 0, 0), 1.0, pod.surface(b.outputs[0]), (1, 1, .62), 4)
    st = []
    for i in range(90):
        a = i * 2.39996
        ln = s * (.24 + .05 * math.sin(i * 1.7))
        st.append((S.crystal(f's{i}', ln, s * .009, au, i, .8, 5, .8, .05), ball(f'an{i}', (0, 0, 0), s * .017, au, (1, 1, 1.9), 1), Vector((math.cos(a) * (.50 + .25 * (i % 3) / 2), math.sin(a) * (.50 + .25 * (i % 3) / 2), 1)).normalized(), a, ln))

    def put(k, e, z=0.0):
        k = max(.02, k)
        o.matrix_world = Matrix.Translation((0, 0, z + s * .20)) @ Matrix.Scale(s * .155 * k, 4)
        o.color = (1, 1, 1, .35 * e)
        for c, an, d, a, ln in st:
            M = Matrix.Translation((math.cos(a) * s * .12, math.sin(a) * s * .12, z + s * .12)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(k, 4)
            c.matrix_world, an.matrix_world = M, M @ Matrix.Translation((0, 0, ln))
            c.color = an.color = (1, 1, 1, .7 * e)
    return put


# petals, length, width, tilt shut and open (degrees), how far up the stem, which of the three rings it opens with
ROWS = ((10, 1.00, .30, 11, 88, .00, 0), (9, .98, .30, 9, 72, .02, 0), (9, .90, .28, 7, 54, .05, 1), (8, .82, .26, 6, 38, .08, 1), (7, .70, .23, 5, 24, .11, 2), (5, .56, .19, 3, 13, .13, 2))


def great(ts, box, quick):
    """foot at the origin; the rings follow linxueult.rings(t). At the end it goes petal by petal with the wind"""
    import linxueult as V
    s = V.TALL
    px = S.scene(*box, quick, tilt=True, samples=36, bounces=6, px=1.5)
    room_pond(1.05)
    B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.3)
    B.light('SUN', (60, 90, 50), hexc('ffb4d6'), 2.0)
    lamp = B.light('POINT', (0, 0, s * .42), hexc('ffd27a'), 0, s * .10)
    mat = petal_mat()
    P = []
    for r, (n, ln, w, a0, a1, z, ring) in enumerate(ROWS):
        for i in range(n):
            P.append((Petal(f'p{r}{i}', mat, 34, 17, .6), TAU * (i + .5 * (r % 2)) / n + .10 * math.sin(i * 7 + r) + .17, ln * (1 + .05 * math.sin(i * 1.7 + r)), w, a0, a1, z, ring, r, i))
    put = heart(s)
    cup = ball('cup', (0, 0, s * .035), 1.0, S.steel('cup', hexc('f2e6a0'), .5, .3, 0.0, scale=.08), (s * .135, s * .135, s * .085), 3)      # what they grow from

    def update(t):
        op = V.rings(t)
        off = clamp((t - V.LEAVE[0]) / (V.LEAVE[1] - V.LEAVE[0]))
        for p, a, ln, w, a0, a1, z, ring, r, i in P:
            k = op[ring]
            k = clamp(k * 1.12 - .12 * math.sin(i * 2.3 + r) ** 2) if k < 1 else 1.0
            inner = .10 * (op[min(2, ring + 1)] - op[ring]) if ring < 2 else 0
            tilt = math.radians(a0 + (a1 - a0) * (k + inner * k) + 4 * math.sin(i * 2.3) * k)
            stand(p, a, tilt, s * ln, s * w, k, r, i, s * (.06 + .02 * (5 - r) * .4), s * z, .05 * k * (r < 2), .45 + .75 * op[ring])
            q = clamp((off - .42 * (.5 - .5 * math.cos(a)) - .10 * (r % 3) / 2) / .48) if off > 0 else 0   # the wind takes the far side of it last
            p.o.hide_render = q >= 1
            if q > 0:
                c = p.o.matrix_world @ Vector((s * ln * .45, 0, 0))
                M = Matrix.Translation(c + Vector((185 * q ** 1.6, 60 * math.sin(i * 2.1 + r) * q, 95 * q ** 1.3 + 52 * math.sin(i * 1.3 + r * 2) * q))) @ Matrix.Rotation(3.2 * q * (1 + .4 * math.sin(i * 3.1)), 4, Vector((math.sin(i * 1.9), 1, math.cos(i * 2.7))).normalized())
                p.o.matrix_world = M @ Matrix.Scale(1 - .55 * q, 4) @ Matrix.Translation(-c) @ p.o.matrix_world
                p.o.color = (1 - smooth(clamp(q * 1.6 - .6)), 1, 1, .9)
        put(smooth(clamp(op[1] * 1.2 - .2)) * (1 - smooth(clamp(off * 2.2 - .9))), .5 + 1.4 * op[2])
        cup.scale = (max(.02, 1 - smooth(clamp(off * 2.2 - .9))),) * 3
        lamp.data.energy = 4.0e4 * (s / 138) ** 2 * (.25 + .5 * op[1] + 1.6 * op[2])
    ts, im = S.run(ts, update, quick)
    return ts, px, im


def bloom(quick):
    import linxueult as V
    return great(V.BLOOM, V.GREAT, quick)


def scatter(quick):
    import linxueult as V
    return great([t for t in V.JOBS['linxue-ult-spring']['ts'] if t > V.LEAVE[0]], V.WIND, quick)


def cradle(near):
    """the small lotus the fallen stand up in: petals behind them, low ones before them"""
    def f(quick):
        import linxueult as V
        px = S.scene(*V.CRADLE, quick, tilt=True, samples=36, bounces=5, px=1.5)
        room_pond(1.05)
        B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.3)
        B.light('SUN', (60, 90, 50), hexc('ffb4d6'), 2.0)
        B.light('POINT', (0, 0, 30), hexc('ffd27a'), 2.2e4, 10)
        mat = petal_mat()
        P = [(Petal(f'p{r}{i}', mat, 30, 15, .5), TAU * (i + .5 * r) / n + .17, ln, r, i) for r, (n, ln) in enumerate(((9, 62), (8, 52))) for i in range(n)]
        cut(near, True)

        def update(o):
            for p, a, ln, r, i in P:
                k = clamp(o * 1.1 - .1 * math.sin(i * 2.1 + r) ** 2) if o < 1 else 1.0
                front = max(0, -math.sin(a))                                  # those on our side lie lower, so the one who stands there is seen
                stand(p, a, math.radians(14 + (62 - 16 * r + 22 * front) * k), ln * (1 - .10 * front), ln * .31, k, r, i, 9 - 2 * r, .5 + r, .03 * k, .8)
        ts, im = S.run([float(q) for q in np.linspace(0, 1, 11)], update, quick)
        return ts, px, im
    return f


def basin(quick):
    """the face of the pond, 190 in radius; everything that runs over it is in linxueult.swell()"""
    import linxueult as V
    px = S.scene(*V.POOL, quick, tilt=True, samples=20, bounces=4, px=1.25)
    S.sky(hexc('8adfcc') * .16, hexc('1f7a72') * .20, hexc('021a1a'), 1.0, ((-2.0, .75, .30, .30, (5.4, 6.4, 6.0)), (-1.0, .9, .20, .24, (4.4, 5.0, 4.4)), (1.5, .66, .6, .045, (7, 9, 8.4)), (1.7, .10, .8, .03, (5, 7, 6.4))))
    B.light('SUN', (-60, 60, 90), hexc('fffaf0'), 1.6)
    m = B.Mat('water')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .018, 'Detail': 4.0}).outputs[0]
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.3, hexc('02262c')), (.7, hexc('0a5a5e'))]), 'Roughness': .06, 'IOR': 1.33, 'Specular IOR Level': .9, 'Emission Color': hexc('1fb89a'), 'Emission Strength': m.math('MULTIPLY', m.math('POWER', n, 2.0), .60)})
    mat = m.surface(b.outputs[0])
    nr, na = 130, 220
    R, A = np.meshgrid(np.linspace(.01, 1, nr) * 200, np.linspace(0, TAU, na, endpoint=False), indexing='ij')
    X, Y = R * np.cos(A), R * np.sin(A)
    F = [(p * na + q, p * na + (q + 1) % na, (p + 1) * na + (q + 1) % na, (p + 1) * na + q) for p in range(nr - 1) for q in range(na)]
    o = B.mesh('pool', np.stack([X, Y, 0 * X], -1).reshape(-1, 3), F, mat, True)

    def update(t):
        o.data.vertices.foreach_set('co', np.stack([X, Y, V.swell(X, -Y, t)], -1).astype(np.float32).ravel())
        o.data.update()
    ts, im = S.run(V.JOBS['linxue-ult-spring']['ts'], update, quick)
    return ts, px, im


def paper():
    """thin white paper with a wave pattern in jade and gold; light comes through"""
    m = B.Mat('paper')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    sp = m.n('ShaderNodeSeparateXYZ', {0: co})
    u, v = m.math('MULTIPLY', m.math('ADD', sp.outputs[0], m.math('MULTIPLY', sp.outputs[1], .7)), .095), m.math('MULTIPLY', m.math('ADD', sp.outputs[2], m.math('MULTIPLY', sp.outputs[1], .7)), .095)
    r0 = m.math('FLOOR', v)
    x = m.math('SUBTRACT', m.math('FRACT', m.math('ADD', u, m.math('MULTIPLY', m.math('MODULO', m.math('ABSOLUTE', r0), 2.0), .5))), .5)
    y = m.math('FRACT', v)
    d = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', x, x), m.math('MULTIPLY', y, y)))
    ring = m.math('MULTIPLY', m.math('GREATER_THAN', m.math('SINE', m.math('MULTIPLY', d, 34.0)), .55), .5)
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .10, 'Detail': 4.0}).outputs[0]
    col = mix(m, m.math('MULTIPLY', ring, m.math('GREATER_THAN', n, .48)), hexc('fffdf6'), hexc('3fb89a'))
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .55, 'Emission Color': hexc('8affd8'), 'Emission Strength': m.math('MULTIPLY', oi, .16)})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .35})
    m.t.links.new(b.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def crane(quick):
    """an origami crane, wing beats 0..11, first flying right, then left; 30 px to its unit"""
    px = S.scene(100, 110, 50, 58, quick, samples=40, bounces=4, px=3)
    room_pond(1.1)
    B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.6)
    B.light('SUN', (60, 60, -60), hexc('6affd0'), 1.6)
    me = bpy.data.meshes.new('crane')
    N = ['a', 'b', 'k', 't', 'n1', 'n2', 'hd', 'nb', 'tl', 'tm', 'tn'] + [f'{s}{i}' for s in 'lr' for i in range(1, 5)]
    T = [('a', 'k', 'n1'), ('n1', 'n2', 'nb'), ('a', 'n1', 't'), ('n2', 'hd', 'nb'), ('b', 'k', 'tm'), ('tm', 'tl', 'b'), ('b', 'tn', 'tl'), ('t', 'k', 'a'), ('t', 'k', 'b')]
    for s in 'lr':
        T += [('a', 't', s + '1'), ('t', s + '2', s + '1'), ('t', s + '3', s + '2'), ('t', s + '4', s + '3'), ('b', s + '4', 't')]
    me.from_pydata([(0, 0, i) for i in range(len(N))], [], [tuple(N.index(q) for q in f) for f in T])
    o = bpy.data.objects.new('crane', me)
    bpy.context.collection.objects.link(o)
    me.materials.append(paper())
    q = o.modifiers.new('s', 'SOLIDIFY')
    q.thickness = .5

    def update(i):
        flap = .45 + .85 * math.sin(TAU * (i % 12) / 12)
        wy, wz = -math.sin(flap), math.cos(flap)
        P = {'a': (.62, .02, 0), 'b': (-.52, .02, 0), 'k': (.04, .36, 0), 't': (.02, -.20, 0), 'n1': (.86, -.42, 0), 'n2': (1.12, -.92, 0), 'hd': (1.46, -.70, 0), 'nb': (.98, -.86, .05), 'tl': (-1.40, -.84, 0), 'tm': (-.74, -.20, .10), 'tn': (-.74, -.20, -.10)}
        for m, z in (('l', 1), ('r', -1)):
            P[m + '1'], P[m + '2'] = (.46, wy * .62 - .06, z * wz * .62), (.10, wy * 1.55 - .10, z * wz * 1.62)
            P[m + '3'], P[m + '4'] = (-.34, wy * 1.18 - .08, z * wz * 1.28), (-.46, wy * .5 - .02, z * wz * .52)
        co = np.array([(P[k][0], -P[k][2], -P[k][1]) for k in N]) * 26
        me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.update()
        o.matrix_world = Matrix.Rotation(.45, 4, 'X') @ Matrix.Rotation((math.pi if i >= 12 else 0) - .42, 4, 'Z')
        o.color = (1, 1, 1, 1.0)
    ts, im = S.run(range(24), update)
    return ts, px, im


SCENES = {'linxue-bloom': bloom, 'linxue-scatter': scatter, 'linxue-cradle-far': cradle(False), 'linxue-cradle-near': cradle(True), 'linxue-basin': basin, 'linxue-crane': crane}
