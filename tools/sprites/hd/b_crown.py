"""Goblin King. The crown of rock his hammer calls out of the earth, molten gold in its clefts and gilt on its points; the throne of thorns with
its ruby and its standards; and the briars that open like a gate for his guard."""
import math
import random

import bmesh
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_ground import ball, hold_floor
from b_guard import old_gold
from b_roots import ELEV, UP, Root, dark, frames, horn, spline, tilt_out, winding, wood
from kit import TAU, clamp, hexc, out3, smooth


def firelight(k=1.0):
    S.sky(hexc('fff0dc') * .60 * k, hexc('a88058') * .34 * k, hexc('2a1408') * .9, 1.0, ((-2.3, .5, .16, .6, (5, 4.4, 3.4)), (1.4, .6, .3, .4, (3.4, 2.0, 1.0))))
    B.light('SUN', (-70, -70, 95), hexc('fff0d8'), 4.2 * k)
    B.light('SUN', (80, 50, 40), hexc('ff9a40'), 2.2 * k)


# ------------------------------------------------------------------ Crown Quake
def crag(name='crag'):
    """split rock; gold stands in its clefts and runs down them, and the points are gilt. object colour: alpha = how hot, red = gilt or not"""
    m = B.Mat(name)
    tc = m.n('ShaderNodeTexCoord')
    co = tc.outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .06, 'Detail': 10.0, 'Roughness': .70, 'Distortion': .4}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .42, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .75), m.math('MULTIPLY', f, .25)), edge), [(.28, hexc('1c1512')), (.50, hexc('5c4a3e')), (.68, hexc('a08a72')), (.92, hexc('e4d0b0'))])
    # clefts: tall bent cells, open only in places
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .11, 'Detail': 5.0, 'Roughness': .6}).outputs[1], 1: (15.0,) * 3}, operation='MULTIPLY').outputs[0]
    v = m.n('ShaderNodeMapping', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': (1, 1, .30)}).outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': v, 'Scale': .062}, feature='DISTANCE_TO_EDGE').outputs[0]
    z = m.n('ShaderNodeSeparateXYZ', {0: tc.outputs['Generated']}).outputs[2]
    wide = m.math('MULTIPLY', m.math('SUBTRACT', 1.05, z), .13)                 # widest at the foot
    crk = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('DIVIDE', cr, m.math('MAXIMUM', wide, .008))), 0.0)
    crk = m.math('MULTIPLY', crk, m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .46), 9.0), 0.0), 1.0))
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', crk, 3.0), 1.0), col, hexc('120805'))
    oi = m.n('ShaderNodeObjectInfo')
    col = mix(m, m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[1], hexc('1a1008'), col)
    gilt = m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .55))
    gilt = m.math('MULTIPLY', m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', gilt, .72), 16.0), 0.0), 1.0), m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0])
    col = mix(m, gilt, col, m.ramp(m.math('ADD', f, edge), [(.3, hexc('a8661a')), (.55, hexc('f4b440')), (.8, hexc('ffe6a0'))]))
    hot = m.math('MULTIPLY', m.math('POWER', crk, 1.3), oi.outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('ADD', n, m.math('MULTIPLY', f, .35)), m.math('MULTIPLY', crk, .8)), 'Strength': .9, 'Distance': 2.6})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('SUBTRACT', .82, m.math('MULTIPLY', gilt, .52)), 'Metallic': gilt, 'Specular IOR Level': .35, 'Normal': bp.outputs[0],
                                         'Emission Color': m.ramp(crk, [(.0, hexc('ff3a06')), (.35, hexc('ff8a1a')), (.8, hexc('ffd060'))]), 'Emission Strength': hot})
    return m.surface(b.outputs[0])


def crown(near):
    """time 0..1 = how far it has come out; + 10 = nothing but the gold in it"""
    def f(quick):
        import goblinking as V
        px = S.scene(*V.CROWNBOX, quick, tilt=ELEV, samples=24, bounces=3, px=1.25)
        firelight()
        hold_floor()
        rock = crag()
        r = random.Random(11)
        P = []
        for i, (a, h, w, sd, ln, lag, _) in enumerate(V.CROWN):
            if (math.sin(a) > .12) != near:
                continue
            foot = Vector((math.cos(a) * 104, -math.sin(a) * 104, 0))
            out = Vector((math.cos(a) * .34, -math.sin(a) * .20, 1)).normalized()
            hh = h / UP
            P.append((S.spire(f'c{i}', hh + 14, w * .92, rock, sd), foot, out, r.uniform(0, 6), hh, lag, i % 2 == 0, 1.0))
            for j in range(4):                                               # splinters lean on every one of them
                b = a + r.uniform(-.30, .30) + (j - 1.5) * .10
                k = r.uniform(.26, .52)
                q = Vector((math.cos(b) * r.uniform(92, 116), -math.sin(b) * r.uniform(92, 116), 0))
                P.append((S.spire(f'c{i}{j}', hh * k + 10, w * r.uniform(.36, .52), rock, sd + 40 * j + 7), q, Vector((math.cos(b) * r.uniform(.1, .8), -math.sin(b) * r.uniform(.1, .6), 1)).normalized(), r.uniform(0, 6), hh * k, lag + .02, False, .8))
        flo = []
        for i in range(0 if near else 26):                                   # the floor inside breaks up like ice over the melt
            a, q = r.uniform(0, TAU), 92 * math.sqrt(r.uniform(.03, 1))
            flo.append((S.plate(f'f{i}', r.uniform(13, 25), r.uniform(5, 8), rock, i), Vector((math.cos(a) * q, math.sin(a) * q, 0)), a, r.uniform(.05, .30) * (1.4 - q / 92), r.uniform(0, 6), q / 900))
        ts, mode = list(V.CROWN_POSES), [0]

        def update(q):
            if q >= 10 and not mode[0]:
                mode[0] = 1
                dark()
            t = (q % 10) * .25
            for o, foot, d, roll, hh, lag, gilt, k in P:
                u = clamp((t - .01 - lag) / .15)
                up = u ** .6 * (1 + .10 * math.sin(math.pi * clamp((t - .01 - lag) / .24)))
                o.hide_render = u <= .02
                o.matrix_world = Matrix.Translation(foot - d * (hh + 14) * (1 - up) - Vector((0, 0, 9))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
                o.color = (1.0 if gilt else 0, 1, 1, 4.5 if q >= 10 else .0)
            for o, p, a, lean, sp, lag in flo:
                g = out3(clamp((t - lag) / .12))
                tilt_out(o, p + Vector((0, 0, -1.5 + 4.5 * g)), a, -lean * g, sp, 1.0 if g > .05 else 0)
                o.color = (0, .42, 1, 3.0 if q >= 10 else 0)
        ts, im = S.run(ts + [10 + t for t in ts], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ thorns
STEM = dict(dark=hexc('0e0504'), mid=hexc('4a1c14'), light=hexc('a8583c'), sap=hexc('ff2438'))


class Briar:
    """a thorned stem laid along a way that may move"""

    def __init__(self, i, mat, spine, n=44, m=16, count=9, size=9.0, length=120, w=4, tip=None):
        self.n = n
        self.r = Root(f'b{i}', mat, n, m, i, 2, 1.6, .24, w, length, 1)
        r = random.Random(i)
        self.t = [(Root(f'b{i}t{j}', spine, 10, 8, 7 * i + j, 0, 0, 0, 1.5, size, 0, .2), (j + r.uniform(.2, .8)) / count, r.uniform(0, TAU), size * r.uniform(.7, 1.25)) for j in range(count)]
        self.tip = tip

    def lay(self, P, w, glow=0.0, phase=0.0, show=True, bare=0.0):
        P, w = np.asarray(P, np.float64), np.asarray(w, np.float64)
        self.r.lay(P, w, glow, phase)
        self.r.o.visible_camera = show
        T, N, M = frames(P)
        e = np.linspace(0, 1, 10)[:, None]
        for o, q, b, ln in self.t:
            i = int(q * (len(P) - 1))
            d = N[i] * math.cos(b) + M[i] * math.sin(b)
            g = clamp((w[i] - .5) / 1.6) * (q > bare)
            o.lay(P[i] + d * w[i] * .75 + (d * e - T[i] * (e ** 2) * .7) * ln * g, (1 - e[:, 0]) ** .85 * ln * .20 * g + .01)
            o.o.visible_camera = show


def grown(P, q, n):
    """the first part q of a way, in n points"""
    k = np.linspace(0, max(q, .02), n) * (len(P) - 1)
    return np.stack([np.interp(k, np.arange(len(P)), P[:, j]) for j in range(3)], 1)


def throne(quick):
    """time = how far it has grown, 0..1"""
    import goblinking as V
    px = S.scene(*V.THRONEBOX, quick, tilt=ELEV, samples=18, bounces=3, px=1.25)
    firelight(.95)
    hold_floor()
    stem, spine, au = wood('stem', **STEM, wet=.2), horn('spine', hexc('5a1a10'), hexc('f0b060')), old_gold()
    ruby = S.gem('ruby', hexc('e0102c'), hexc('ff3040'), 1.7, .04, .30, lines=.5)
    lamp = B.light('POINT', (0, 10, 96), hexc('ff3a40'), 0, 14)
    cz = 84 / UP                                                              # the knot, behind his shoulders
    Y = 20
    legs = []
    for sd in (-1, 1):
        way = spline([(sd * 66, Y - 14, -4), (sd * 54, Y - 4, 26), (sd * 27, Y, 60), (sd * 5, Y, cz + 2)], 80)
        for j in range(5):
            legs.append((Briar(200 + 10 * j + sd, stem, spine, 80, 18, 7 if j % 2 else 0, 9, 170, 6), way, j, sd))
    rays = []
    for a, ln, w, bow, sd, lag, gold in V.FAN:
        c, z = math.sin(a), math.cos(a)
        p = lambda q, b: (c * ln * q + z * bow * b, Y + 6 * math.sin(sd * 1.7) * q, cz - 6 + (z * ln * q - c * bow * b) / UP)
        way = spline([p(0, 0), p(.34, .5), p(.7, .6), p(1, 0)], 60)
        if gold:                                                              # three stems wound round each other under a gilt point
            st = [Briar(300 + 7 * sd + j, stem, spine, 60, 16, 5, 8, 150, 5) for j in range(3)]
            pt = S.crystal(f'pt{sd}', 30, 5.4, au, sd, .34, 4, .5, .4)
            coll = S.obj(f'co{sd}', _torus(4.6, 1.5), au, smooth=True)
        else:
            st, pt, coll = [Briar(300 + 7 * sd, stem, spine, 60, 18, 12, 11, 150, 5)], None, None
        rays.append((a, way, w, lag, st, pt, coll))
    hoops = [(Briar(500 + int(r0), stem, spine, 110, 14, 22, 8, 260, 3), r0, lag) for r0, lag in ((50, .30), (86, .42))]
    sun = [(S.crystal(f'su{i}', 19 if i % 2 == 0 else 12, 3.4, au, i, .4, 4, .8, .3), TAU * i / 16) for i in range(16)]
    ring = [S.obj('ri', _torus(14.5, 2.6), au, smooth=True), S.obj('ri2', _torus(19, 1.1), au, smooth=True)]
    heart = ball('heart', (0, 0, 0), 12.6, ruby, (1, .72, 1), 2)
    hold = [S.crystal(f'cl{i}', 9, 2.2, au, i, .3, 4, .8, .2) for i in range(6)]
    beams = [(Root(f'be{sd}', stem, 30, 20, 60 + sd, 3, .6, .22, 4, 90, 2), sd, ball(f'fi{sd}', (0, 0, 0), 4.6, au, sub=2), ball(f'fj{sd}', (0, 0, 0), 3.2, au, sub=2)) for sd in (-1, 1)]

    def update(up):
        e = up
        for b, way, j, sd in legs:
            q = clamp(up / .5)
            P = grown(way, q, 80)
            k = np.linspace(0, 1, 80)
            tp = np.clip((1 - k) / .12, 0, 1) ** .6 if q < 1 else np.ones(80)
            W = 13 * (1 - .34 * k * q)
            b.lay(winding(P, W, j * TAU / 5, sd * 1.5 * q, .66), 6.6 * (1 - .25 * k) * tp * (q > .02), .8 * e, .3 * j)
        for a, way, w, lag, st, pt, coll in rays:
            q = out3(clamp((up - .34 - lag) / .46))
            P = grown(way, q, 60)
            k = np.linspace(0, 1, 60)
            for j, b in enumerate(st):
                if len(st) > 1:
                    b.lay(winding(P, w * (1 - .62 * k), j * TAU / 3, 2.0 * q, .70), w * .80 * (1 - .55 * k) * (q > .02) + .01, .8 * e, .3 * j)
                else:
                    b.lay(P, (w * .95 * (1 - k) ** .8 + .3) * (q > .02), .8 * e)
            if pt:
                d = Vector(P[-1] - P[-5]).normalized()
                M = Matrix.Translation(P[-1]) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                g = clamp(q * 1.6 - .5)
                for o, z in ((pt, -4), (coll, -2)):
                    o.hide_render = g <= .02
                    o.matrix_world = M @ Matrix.Translation((0, 0, z)) @ Matrix.Scale(max(g, .01), 4)
                    o.color = (1, 1, 1, .05)
        for b, r0, lag in hoops:
            q = smooth(clamp((up - lag - .2) / .35))
            aa = np.linspace(-1.14, 1.14, 110) * max(q, .02)
            rr = r0 * (1 + .05 * np.sin(aa * 9 + r0))
            b.lay(np.stack([np.sin(aa) * rr, Y - 5 + 6 * np.sin(aa * 7 + r0), cz + np.cos(aa) * rr / UP], 1), 2.5 * np.minimum(1, np.minimum(np.arange(110), np.arange(110)[::-1]) / 9 + .15) * (q > .03), .7 * e)
        g = smooth(clamp((up - .5) / .4))
        base = Matrix.Translation((0, Y - 14, cz)) @ Matrix.Rotation(-.30, 4, 'X')
        for o, a in sun:
            o.hide_render = g <= .02
            o.matrix_world = base @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((0, 0, 15 * g)) @ Matrix.Scale(max(g, .01), 4)
            o.color = (1, 1, 1, .05)
        for i, o in enumerate(ring):
            o.hide_render = g <= .02
            o.matrix_world = base @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(max(g, .01), 4)
            o.color = (1, 1, 1, .05)
        for i, o in enumerate(hold):                                          # claws that hold the stone
            o.hide_render = g <= .02
            o.matrix_world = base @ Matrix.Rotation(TAU * (i + .5) / 6, 4, 'Y') @ Matrix.Translation((0, -7, 13)) @ Matrix.Rotation(math.pi * .86, 4, 'X') @ Matrix.Scale(max(g, .01), 4)
            o.color = (1, 1, 1, .05)
        heart.hide_render = g <= .02
        heart.matrix_world = base @ Matrix.Translation((0, -3, 0)) @ Matrix.Scale(max(g, .01), 4)
        heart.color = (1, 1, 1, .9 * g)
        lamp.data.energy = 1.5e5 * g
        for o, sd, a, b in beams:
            q = out3(clamp((up - .30) / .35))
            x = np.linspace(26, 26 + 88 * q, 30)
            P = np.stack([sd * x, np.full(30, Y + 9), cz + 22 - (x - 26) * .22 + 1.5 * np.sin(x * .11)], 1)
            o.lay(P, 3.7 * np.ones(30) * (q > .05), .5 * e)
            for z, i, s in ((a, -1, 1), (b, 2, .0 if q < .3 else 1)):
                z.hide_render = q < .06 or s == 0
                z.matrix_world = Matrix.Translation(P[i])
                z.color = (1, 1, 1, .05)
    ts, im = S.run(V.THRONE_POSES, update, quick)
    return ts, px, im


def _torus(R, r, n=64, m=14):
    bm = bmesh.new()
    V = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))) for b in (TAU * j / m for j in range(m))] for a in (TAU * i / n for i in range(n))]
    for i in range(n):
        for j in range(m):
            bm.faces.new((V[i][j], V[(i + 1) % n][j], V[(i + 1) % n][(j + 1) % m], V[i][(j + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def velvet(name='velvet'):
    """heavy red cloth, worn along its folds, with a gold border"""
    m = B.Mat(name)
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeAttribute', attribute_name='uv').outputs['Vector']})
    U = uv.outputs[0]
    co = m.n('ShaderNodeAttribute', attribute_name='uv').outputs['Vector']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (5, 9, 1)}).outputs[0], 'Scale': 1.0, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    weave = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (90, 12, 1)}).outputs[0], 'Scale': 1.0, 'Detail': 3.0}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', weave, .2)), [(.30, hexc('4a0410')), (.50, hexc('a40c20')), (.72, hexc('dc2c34'))])
    d = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('ABSOLUTE', U), .80))
    trim = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', .055, d), 60.0), 0.0), 1.0)
    trim = m.math('MULTIPLY', trim, m.math('GREATER_THAN', n, .38))
    col = mix(m, trim, col, hexc('f0b040'))
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('SUBTRACT', .85, m.math('MULTIPLY', trim, .5)), 'Metallic': m.math('MULTIPLY', trim, .8), 'Sheen Weight': .8, 'Sheen Roughness': .4, 'Sheen Tint': hexc('ff9080')})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    x = m.n('ShaderNodeMixShader', {0: .22})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(tr.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


MARK = [(-.52, .62), (-.52, .36), (-.62, .10), (-.30, .30), (0, .0), (.30, .30), (.62, .10), (.52, .36), (.52, .62)]       # his crown, sewn on in gold: across, down


def banners(quick):
    """time 0..1: they unroll; 10..11: they hang and sway, once round"""
    import goblinking as V
    px = S.scene(*V.THRONEBOX, quick, tilt=ELEV, samples=22, bounces=3, px=1.25)
    firelight(.95)
    hold_floor()
    vel, au = velvet(), old_gold()
    cz = 84 / UP
    nu, nv = 26, 60
    C = []
    for i, (sd, x0, dz, ln, w) in enumerate((q for sd in (-1, 1) for q in ((sd, 59, 14, 100, 18), (sd, 95, 6, 78, 13)))):
        r = np.random.default_rng(i)
        u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        torn = 1 - .16 * np.abs(np.interp(u, np.linspace(-1, 1, 14), r.uniform(-1, 1, 14))) - .10 * (np.abs(u) < .06) - .13 * np.abs(u) ** 2
        F = [(a * nv + b, (a + 1) * nv + b, (a + 1) * nv + b + 1, a * nv + b + 1) for a in range(nu - 1) for b in range(nv - 1)]
        o = B.mesh(f'ban{i}', np.zeros((nu * nv, 3)), F, vel, True)
        at = o.data.attributes.new('uv', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', np.stack([u, v * ln / 60 + i * 3, u * 0], -1).astype(np.float32).ravel())
        o.modifiers.new('s', 'SOLIDIFY').thickness = .8
        # the emblem
        bm = bmesh.new()
        f_ = bm.faces.new([bm.verts.new((a, b, 0)) for a, b in MARK])
        bmesh.ops.triangulate(bm, faces=[f_])
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=5, use_grid_fill=True)
        g = S.obj(f'mk{i}', bm, au, smooth=True)
        g.modifiers.new('s', 'SOLIDIFY').thickness = 1.2
        C.append((sd, x0, cz + dz / UP, ln, w, u, v * torn, o, g, np.array([p.co[:2] for p in g.data.vertices]), i))

    def update(q):
        t = q - 10 if q >= 10 else 0
        for sd, x0, z0, ln, w, u, v, o, g, E, i in C:
            drop = 1.0 if q >= 10 else smooth(clamp((q - .45 - .08 * (i % 2)) / .45))

            def at(a, b):
                b = b * drop
                sw = np.sin(TAU * t - b * 4.2 + i * 1.3) * b ** 1.3
                fold = np.sin(a * 4.4 + 1.2 * np.sin(b * 3 + i) + .7 * np.sin(TAU * t - b * 5 + i)) * (1.0 + 3.4 * b)
                x = sd * x0 + a * w * (1 - .10 * b + .05 * np.sin(b * 7 - TAU * t + i)) + 6 * sw + sd * .10 * ln * b
                return np.stack([x, 29 - 3 - fold - 5 * np.cos(TAU * t - b * 3.4 + i) * b, z0 - b * ln / UP], -1)
            o.hide_render = g.hide_render = drop <= .03
            P = at(u, v)
            o.data.vertices.foreach_set('co', P.astype(np.float32).ravel())
            o.data.update()
            G = at(E[:, 0] * 1.0, .26 + E[:, 1] * 1.9 * w / ln)
            G[:, 1] -= 1.6
            g.data.vertices.foreach_set('co', G.astype(np.float32).ravel())
            g.data.update()
            g.color = (1, 1, 1, .05)
    ts, im = S.run(V.BANNER_POSES, update, quick)
    return ts, px, im


def gate(near):
    def f(quick):
        import goblinking as V
        px = S.scene(*V.GATEBOX, quick, tilt=ELEV, samples=22, bounces=3, px=1.5)
        firelight()
        hold_floor()
        stem, spine, rock = wood('stem', **STEM, wet=.2), horn('spine', hexc('5a1a10'), hexc('f0b060')), S.stone('clod', hexc('140c08'), hexc('4a3626'), hexc('9a7c5c'), .12)
        r = random.Random(8)
        G = [(Briar(700 + 11 * i, stem, spine, 44, 16, 11, 9.5, 90, 4), a, h, w, sd, lag) for i, (a, h, w, sd, lag) in enumerate(V.GATE)]
        cl = [(S.rock(f'cl{i}', r.uniform(2.5, 6), rock, i, .7, 2), TAU * i / 22 + r.uniform(-.1, .1), r.uniform(26, 40), r.uniform(0, .05)) for i in range(22)]

        def update(t):
            opn, gone = V.gate_state(t)
            for b, a, h, w, sd, lag in G:
                P, W = V.briar3(a, h, w, sd, lag, t)
                b.lay(P, W, 1.6 * math.exp(-t * 3) + .3, t * 2, (math.sin(a) > 0) == near)
            for o, a, q, lag in cl:
                g = out3(clamp((t - lag) / .14)) * (1 - gone)
                o.hide_render = g <= .03
                o.visible_camera = (-math.sin(a) > 0) == near
                o.matrix_world = Matrix.Translation((math.cos(a) * q * (.6 + .4 * g), math.sin(a) * q * (.6 + .4 * g), 1.5 * g)) @ Matrix.Rotation(a * 5, 4, 'X') @ Matrix.Scale(max(g, .01), 4)
        ts, im = S.run(V.JOBS['goblin-king-gate']['ts'], update, quick)
        return ts, px, im
    return f


SCENES = {'king-crown-far': crown(False), 'king-crown-near': crown(True), 'king-throne': throne, 'king-banners': banners, 'king-gate-far': gate(False), 'king-gate-near': gate(True)}
