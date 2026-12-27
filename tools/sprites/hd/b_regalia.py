"""Regulus, what is made of gold: the seals of swords he lays under the condemned, the rings his two stones stand in, the inlaid lane, the mane of
gilded locks behind his throne, and the coins and jewels that leave the treasury."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

import solid as B
import studio as S
from b_aegis import au, wire
from b_beasts import mix
from b_ground import ball, box, hold_floor, turned
from kit import TAU, clamp, hexc, out3, smooth

FL = .37
TILT = math.asin(FL)


def treasury(k=1.0):
    """his hall: cold windows high on the left, a furnace on the right, gold everywhere else"""
    S.sky(hexc('fff0d8') * .58 * k, hexc('b07430') * .34 * k, hexc('1c0a08'), 1.0,
          ((-2.35, .5, .16, .7, (7.4, 6.4, 5.0)), (-.8, .3, .14, .6, (5.2, 2.6, 1.0)), (1.4, 1.05, .3, .16, (2.0, 1.2, .55)), (-1.5, .75, .5, .08, (5, 4.2, 3.2))))
    B.light('SUN', (-70, -70, 95), hexc('fff0d8'), 3.6 * k)
    B.light('SUN', (80, 40, 40), hexc('ff8a3c'), 2.4 * k)


# ------------------------------------------------------------------ matter
def regal(name, cold, warm, glow=hexc('ff8a1e'), rough=.21, worn=1.0):
    """metal that wakes. object colour: red = 0 tarnished .. 1 polished, alpha = how hot it still is"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 7.0, 'Roughness': .68}).outputs[0]
    edge = m.math('MULTIPLY', m.math('SUBTRACT', m.n('ShaderNodeNewGeometry').outputs['Pointiness'], .5), 7.0)
    k = m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MINIMUM', m.math('MULTIPLY', edge, worn), .26))
    ramp = lambda c: m.ramp(k, [(.22, np.asarray(c) * .45), (.52, np.asarray(c)), (.90, np.minimum(np.asarray(c) * 1.45 + .03, 1))])
    oi = m.n('ShaderNodeObjectInfo')
    on = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    col = mix(m, on, ramp(cold), ramp(warm))
    r = m.math('ADD', m.math('SUBTRACT', rough + .24, m.math('MULTIPLY', on, .24)), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .25))
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .3, 'Distance': .8})
    hot = m.ramp(m.math('MULTIPLY', oi.outputs['Alpha'], .25), [(.0, np.asarray(glow) * .55), (.35, glow), (.8, hexc('ffd890'))])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': 1.0, 'Roughness': r, 'Normal': bp.outputs[0], 'Emission Color': hot, 'Emission Strength': oi.outputs['Alpha']})
    return m.surface(b.outputs[0])


def nero(name='nero', gild=1.0, rough=.36, coat=.0, spec=.16):
    """the marble of his floor: blue black, pale veins, threads of gold. object colour alpha: light in the veins"""
    m = B.Mat(name)
    tc = m.n('ShaderNodeTexCoord')
    co = tc.outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .035, 'Detail': 9.0, 'Roughness': .62, 'Distortion': .8}).outputs[0]
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .05, 'Detail': 6.0, 'Roughness': .62}).outputs[1], 1: (26.0,) * 3}, operation='MULTIPLY').outputs[0]
    v = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': .032}, feature='DISTANCE_TO_EDGE').outputs[0]
    line = lambda w: m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('DIVIDE', v, w)), 0.0)
    where = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .48), 9.0), 0.0), 1.0)
    pale = m.math('MULTIPLY', line(.05), .55)
    gold = m.math('MULTIPLY', m.math('MINIMUM', m.math('MULTIPLY', line(.022), 3.0), 1.0), m.math('MULTIPLY', where, gild))
    body = m.ramp(n, [(.25, hexc('07070f')), (.52, hexc('14142a')), (.80, hexc('2c2a4c'))])
    body = mix(m, pale, body, hexc('6c668c'))
    # only what was the surface of the floor is polished; where it broke it is rough and light
    up = m.n('ShaderNodeSeparateXYZ', {0: tc.outputs['Normal']}).outputs[2]
    top = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', up, .80), 8.0), 0.0), 1.0)
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .30, 'Detail': 8.0, 'Roughness': .72}).outputs[0]
    torn = m.ramp(f, [(.25, hexc('0b0a13')), (.50, hexc('2b2840')), (.78, hexc('6e668c'))])
    col = mix(m, top, torn, mix(m, gold, body, hexc('ffb93c')))
    z = m.n('ShaderNodeSeparateXYZ', {0: tc.outputs['Generated']}).outputs[2]
    oi = m.n('ShaderNodeObjectInfo')
    low = m.math('MULTIPLY', m.math('POWER', m.math('SUBTRACT', 1.0, z), 2.2), m.math('MULTIPLY', m.math('POWER', f, 3.0), 5.0))
    lit = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, top), low), m.math('MULTIPLY', m.math('MULTIPLY', top, line(.03)), 1.4)), oi.outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': m.math('MULTIPLY', f, m.math('SUBTRACT', 1.0, m.math('MULTIPLY', top, .97))), 'Strength': .9, 'Distance': 2.4})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('SUBTRACT', .80, m.math('MULTIPLY', top, .80 - rough)), 'Metallic': m.math('MULTIPLY', gold, top), 'Normal': bp.outputs[0],
                                         'Coat Weight': m.math('MULTIPLY', top, coat), 'Specular IOR Level': spec, 'Coat Roughness': .08, 'Emission Color': oi.outputs['Color'], 'Emission Strength': lit})
    return m.surface(b.outputs[0])


def ruby(name='ruby', rough=.03, trans=.55, lines=.9):
    return S.gem(name, hexc('d80a20'), hexc('ff2a24'), 1.75, rough, trans, lines=lines)


# ------------------------------------------------------------------ pieces
def prism(name, rows, mat, bevel=.25):
    """a blade along +x: rows = [(x, half width, half thickness, sideways, up)], diamond in section"""
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in ((x, s + w, u), (x, s, u + h), (x, s - w, u), (x, s, u - h))] for x, w, h, s, u in rows]
    for a, b in zip(V, V[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(V[0][::-1])
    bm.faces.new(V[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=bevel, seg=1)


def sword(name, ln, k, blade, gold, gem):
    """point at the origin, pommel along +x: [(object, place, role)]. k = how stout"""
    P = []
    b, w = ln * .62, 3.5 * k
    add = lambda o, role: P.append((o, o.matrix_world.copy(), role))
    add(prism(name + 'b', [(0, .05, .05, 0, 0), (6 * k, w * .72, 1.7 * k, 0, 0), (12 * k, w, 2.5 * k, 0, 0), (b * .75, w * 1.05, 2.8 * k, 0, 0), (b, w * 1.25, 3.0 * k, 0, 0)], blade), 'blade')
    for s in (-1, 1):                                                        # the guard: two wings swept toward the point
        q = np.linspace(0, 1, 9)
        add(prism(f'{name}g{s}', [(b + 1.2 * k - 7.5 * k * u ** 2.2, 2.1 * k * (1 - .82 * u) + .1, 1.9 * k * (1 - .7 * u) + .1, s * (1.0 + 11.5 * u) * k, .5 * u * k) for u in q], gold), 'gold')
        add(prism(f'{name}h{s}', [(b + 3.2 * k - 3.4 * k * u ** 2, 1.3 * k * (1 - .85 * u) + .1, 1.3 * k * (1 - .7 * u) + .1, s * (1.0 + 7.5 * u) * k, 0) for u in q], gold), 'gold')
    g = S.crystal(name + 'j', 2.6 * k, 2.5 * k, gem, 5, .3, 8, 1, .2)
    g.matrix_world = Matrix.Translation((b + 1.4 * k, 0, 1.2 * k))
    add(g, 'gem')
    e = ln - 3.4 * k
    add(turned(name + 'r', [(b + 2 * k, 1.5 * k), (b + 4 * k, 1.25 * k), (e - 2 * k, 1.35 * k), (e - 1 * k, 2.2 * k)], gold, 'X', 14), 'grip')
    for i in range(3):
        x = b + 5 * k + (e - b - 8 * k) * i / 2
        add(turned(f'{name}q{i}', [(x - .8 * k, 1.3 * k), (x - .4 * k, 2.0 * k), (x + .4 * k, 2.0 * k), (x + .8 * k, 1.3 * k)], gold, 'X', 14), 'gold')
    add(ball(name + 'p', (e + .6 * k, 0, 0), 2.7 * k, gold, (1.1, 1, 1), 2), 'gold')
    add(prism(name + 's', [(e + 2.4 * k, 1.5 * k, 1.5 * k, 0, 0), (e + 5.4 * k, .1, .1, 0, 0)], gold), 'gold')
    return P


def glyph(r):
    """one letter nobody reads any more, in a box of 1 x 1"""
    out = []
    for _ in range(r.choice((2, 3))):
        a = (r.choice((0, .5, 1)), r.choice((0, .5, 1)))
        b = r.choice(((a[0], 1 - a[1]), (1 - a[0], a[1]), (1 - a[0], 1 - a[1])))
        if a != b:
            out.append((a, b))
    return out or [((.5, 0), (.5, 1))]


def strokes(name, L, th, mat):
    """many short raised lines in one object: L = [[(x, y, z), ...]]"""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', th, 1, True
    for q in L:
        sp = c.splines.new('POLY')
        sp.points.add(len(q) - 1)
        for p, v in zip(sp.points, q):
            p.co = (*[float(x) for x in v], 1)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def lettering(name, r0, r1, n, group, mat, z, th, seed=7):
    """a band of letters round the middle; every `group` of them repeat"""
    r = random.Random(seed)
    G = [glyph(r) for _ in range(group)]
    out = []
    for i in range(n):
        a = TAU * (i + .5) / n
        for p, q in G[i % group]:
            pt = lambda s: ((r0 + (r1 - r0) * s[1]) * math.cos(a + (s[0] - .5) * TAU / n * .58), (r0 + (r1 - r0) * s[1]) * math.sin(a + (s[0] - .5) * TAU / n * .58), z)
            out.append([pt(p), pt(q)])
    return strokes(name, out, th, mat)


def band(name, r0, r1, h, mat, lip=1.2, sides=96):
    """a ring with rounded shoulders, open in the middle"""
    q = [(0, r0), (h - lip, r0), (h - .25 * lip, r0 + .35 * lip), (h, r0 + lip), (h, r1 - lip), (h - .25 * lip, r1 - .35 * lip), (h - lip, r1), (0, r1)]
    bm = bmesh.new()
    V = [[bm.verts.new((math.cos(TAU * i / sides) * r, math.sin(TAU * i / sides) * r, z)) for i in range(sides)] for z, r in q]
    for a, b in zip(V, V[1:] + V[:1]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = S.obj(name, bm, mat, smooth=True)
    o.modifiers.new('e', 'EDGE_SPLIT').split_angle = math.radians(40)
    return o


def ringwork(R, points, gold, pale, stone, gem, seed=7, letters=36, field_=True):
    """the seal without its swords, radius R, lying in the ground plane: [(object, place, role, angle)]"""
    P = []
    k = R / 88
    add = lambda o, role, a=0.0: P.append((o, o.matrix_world.copy(), role, a))
    if field_:
        add(turned('field', [(0, 0), (0, R * .985), (1.0 * k, R * .985), (1.0 * k, 0)], stone, 'Z', 96), 'stone')
    add(band('rim', R * .935, R, 4.6 * k, gold, 1.6 * k), 'ring')
    add(band('rim2', R * .905, R * .925, 2.6 * k, pale, .5 * k), 'ring')
    add(band('in', R * .752, R * .785, 3.6 * k, gold, 1.0 * k), 'ring')
    add(lettering('let', R * .815, R * .885, letters, letters // 12, pale, 1.6 * k, .62 * k, seed), 'letters')
    n = 60
    add(strokes('bead', [[(math.cos(TAU * i / n) * R * .967, math.sin(TAU * i / n) * R * .967, 4.6 * k), (math.cos(TAU * (i + .3) / n) * R * .967, math.sin(TAU * (i + .3) / n) * R * .967, 4.6 * k)] for i in range(n)], .85 * k, pale), 'ring')
    for i in range(points):                                                  # flames of gold that stand out over the rim, a ruby at the root of each
        a = TAU * (i + .5) / points
        M = Matrix.Rotation(a, 4, 'Z')
        o = prism(f'pt{i}', [(R * .955, 6.2 * k, 1.6 * k, 0, 2.6 * k), (R * 1.03, 4.4 * k, 1.9 * k, 0, 2.8 * k), (R * 1.09, 2.2 * k, 1.3 * k, 0, 2.6 * k), (R * 1.17, .1, .1, 0, 2.2 * k)], gold)
        o.matrix_world = M
        add(o, 'point', a)
        g = S.crystal(f'pg{i}', 3.4 * k, 2.9 * k, gem, 3, .35, 6, 1, .2)
        g.matrix_world = M @ Matrix.Translation((R * .967, 0, 4.0 * k)) @ Matrix.Diagonal((1.35, .9, 1, 1))
        add(g, 'gem', a)
    return P


# ------------------------------------------------------------------ the seals of a sentence
def pitch(i, n):
    """how steep a woken sword stands: those behind him most, those in front lie low so that they do not hide him"""
    a = -math.pi / 2 + TAU * i / n                                             # screen angle, y down
    return math.radians(5 + 13 * (1 - math.sin(a))), a


def sentence(n, kind):
    """0..1 how far the cast has come, + 10 the swords that lie before him"""
    def f(quick):
        import regulus as V
        R = V.SEAL[kind]['r']
        px = S.scene(*V.sealbox(kind), quick, tilt=TILT, samples=30, bounces=4, px=1.75)
        treasury(.95)
        hold_floor(-.4)
        gold, pale = regal('gold', hexc('6a3410') * .8, (1.0, .58, .17)), regal('pale', hexc('7a4a20') * .8, (1.0, .74, .36), rough=.26)
        gem = ruby()
        stone = nero(gild=.0, rough=.22, coat=.6, spec=.5)
        blade = regal('blade', hexc('3a2616') * .7, (1.0, .59, .18), rough=.15) if kind == 'verdict' else S.gem('bladegem', hexc('c80620'), hexc('ff2228'), 1.7, .06, .30, lines=.7)
        ring = ringwork(R, n, gold, pale, stone, gem, 7 + n)
        k = R / 88 * (1.0 if n > 9 else 1.30)
        L = R * .60
        SW = [(sword(f's{i}', L, k, blade, gold, gem), i) for i in range(n)]
        mark = [(prism(f'm{i}', [(R * .40, .1, .1, 0, 1.0), (R * .46, 1.5 * k, .8, 0, 1.0), (R * .56, .5 * k, .5, 0, 1.0), (R * .74, .3 * k, .4, 0, 1.0)], pale), TAU * (i + .5) / n - math.pi / 2) for i in range(n)]
        boss = [band('b0', R * .105, R * .135, 2.4, gold, .8, 48)]

        def update(q):
            front, p = q >= 9, q % 10
            come = smooth(clamp(p / .12))
            last = clamp((p - .86) / .14)
            heat = 3.2 * math.exp(-p / .045) * (p > 0) + .05 + .10 * p + .5 * last
            done = (p - .12) / .76 * n
            for o, M, role, a in ring:
                T = Matrix.Rotation(.5 * (1 - come), 4, 'Z') @ Matrix.Translation((0, 0, -6 * (1 - come))) @ Matrix.Diagonal((.72 + .28 * come,) * 2 + (1, 1))
                if role == 'point' or role == 'gem':
                    u = smooth(clamp((p - .05) / .10))
                    T = T @ Matrix.Translation((-math.cos(a) * 14 * (1 - u), -math.sin(a) * 14 * (1 - u), -4 * (1 - u)))
                o.matrix_world = T @ M
                o.color = (1, 1, 1, .25 + 1.0 * last + .5 * p) if role == 'gem' else (1, 1, 1, 0 if role == 'stone' else heat * (1.5 if role == 'letters' else 1.0))
                o.visible_camera = not front
            for o in boss:
                o.matrix_world = Matrix.Scale(max(come, .01), 4)
                o.color, o.visible_camera = (1, 1, 1, heat), not front
            for o, a in mark:
                o.matrix_world = Matrix.Rotation(-a, 4, 'Z') @ Matrix.Scale(max(come, .01), 4)
                o.color, o.visible_camera = (1, 1, 1, heat * .6), not front
            for parts, i in SW:
                ph, a = pitch(i, n)
                u = clamp(done - i)
                s = max(0.0, done - i - .7) / n * .76 * 2.4                    # seconds since it woke, roughly
                up = out3(clamp(s / .30)) if s else 0.0
                up *= 1 + .10 * math.sin(math.pi * clamp(s / .5))
                hover = math.sin(p * 13 + i * 1.9) * .6 * up
                draw = 7.0 * R / 88 * smooth(last)                            # drawn back to strike
                near = math.sin(a) > .15
                M = Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((R * .155 + draw, 0, 1.6 + (7.0 + hover) * up)) @ Matrix.Rotation(-ph * up * (1 + .25 * last), 4, 'Y')
                hot = (3.4 * u if u < 1 else 3.4 * math.exp(-s / .16)) + .85 * last
                for o, l, role in parts:
                    o.hide_render = come < .3
                    o.matrix_world = M @ l
                    if role == 'gem':
                        o.color = (1, 1, 1, .10 + .4 * u + .5 * hot)
                    elif role == 'blade' and kind != 'verdict':
                        o.color = (1, 1, 1, .02 + .28 * u + .75 * hot)
                    else:
                        o.color = (u, 1, 1, hot + .04 * u)
                    o.visible_camera = near == front
        ts, im = S.run(list(V.SEAL_POSES) + [10 + t for t in V.SEAL_POSES], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ under his two stones
def base(quick):
    """a ring in a ring, the inner one turns the other way. A loop: a twelfth of a turn"""
    import regulus as V
    px = S.scene(*V.BASEBOX, quick, tilt=TILT, samples=30, bounces=4, px=1.75)
    treasury(.9)
    hold_floor(-.4)
    gold, pale, gem = regal('gold', (1.0, .58, .17), (1.0, .58, .17)), regal('pale', (1.0, .74, .36), (1.0, .74, .36), rough=.26), ruby()
    R = V.BASE_R
    outer = ringwork(R, 12, gold, pale, nero(gild=0, rough=.22, coat=.6, spec=.5), gem, 5)
    P = [(o, M, role, 1) for o, M, role, a in outer]
    inner = [(band('i0', R * .56, R * .60, 3.0, gold, .9), 'ring'), (band('i1', R * .42, R * .445, 2.6, pale, .6), 'ring'), (lettering('il', R * .465, R * .54, 24, 2, pale, 1.6, .55, 3), 'letters')]
    for i in range(12):
        o = prism(f'ip{i}', [(R * .59, 3.0, 1.0, 0, 1.6), (R * .64, 2.2, 1.2, 0, 1.6), (R * .72, .1, .1, 0, 1.4)], gold)
        o.matrix_world = Matrix.Rotation(TAU * i / 12, 4, 'Z')
        inner.append((o, 'point'))
    P += [(o, o.matrix_world.copy(), role, -1) for o, role in inner]

    def update(t):
        ph = t / V.BASE_T
        for o, M, role, way in P:
            o.matrix_world = Matrix.Rotation(way * TAU / 12 * ph, 4, 'Z') @ M
            o.color = (1, 1, 1, .35 if role == 'gem' else 0 if role == 'stone' else .10 if role == 'letters' else 0)
    ts, im = S.run(V.JOBS['regulus-base-ruby']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the mane of gold
def lock(name, a, r0, ln, w, bend, mat, h=3.2, z=0.0, n=22):
    """a lock of the mane: a ridge that swings out from the ring in an S and ends in a point. In the plane x, y"""
    k = np.linspace(0, 1, n)
    r = r0 + ln * k
    th = a + bend * (np.sin(k * math.pi * 1.15) * .55 + k ** 2 * .9) * ln / r0 * .62
    P = np.stack([np.cos(th) * r, np.sin(th) * r], 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    hw = w * (np.sin(np.clip(k * 1.25 + .28, 0, 1) * math.pi) ** .8 * .35 + .65) * (1 - k ** 2.4) ** .9 + .05
    bm = bmesh.new()
    rows = []
    for i in range(n):
        q = hw[i]
        e = h * (hw[i] / hw.max()) ** .7
        rows.append([bm.verts.new((*(P[i] + N[i] * s * q), z + v)) for s, v in ((1, 0), (.55, e * .52), (.18, e), (-.25, e * .62), (-1, 0), (0, -1.0))])
    for x, y in zip(rows, rows[1:]):
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((x[i], x[j], y[j], y[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=.3, seg=1)


def aureole(quick):
    """one picture, seen straight on; his scene turns it slowly"""
    import regulus as V
    px = S.scene(*V.AURBOX, quick, samples=72, bounces=5, px=2.5)
    S.sky(hexc('ffeed0') * .60, hexc('b07838') * .44, hexc('200c06'), 1.0, ((-2.35, .55, .22, .5, (6.4, 5.4, 4.0)), (-.8, .3, .2, .5, (4.6, 2.4, 1.0)), (-1.57, -.5, .5, .10, (2.6, 1.4, .7))))
    B.light('SUN', (-60, -80, 80), hexc('fff0d8'), 3.4)
    B.light('SUN', (80, -40, -40), hexc('ff7a34'), 2.2)
    gold, pale, gem, deep = au('gold'), regal('pale', (1.0, .72, .32), (1.0, .72, .32), rough=.24), ruby(), S.steel('deep', (.72, .30, .06), .30, .6, scale=.11, bump=.35)
    R = V.AUR_R
    P = []
    n = 24
    for i in range(n):
        a = TAU * i / n
        P.append(lock(f'l{i}', a, R * 1.05, 78 if i % 2 == 0 else 56, 10.5 if i % 2 == 0 else 8.2, .56, gold, 4.6, 3.2))
        P.append(lock(f'm{i}', a + TAU / n * .5, R * 1.03, 46, 7.6, .66, deep, 3.2, 1.2))
        P.append(lock(f'k{i}', a + TAU / n * .30, R * 1.05, 24, 4.2, -.55, pale, 2.4, 5.2))
    P += [band('o', R * 1.075, R * 1.125, 7.4, gold, 2.0, 160), band('p', R * .955, R * .985, 6.4, gold, 1.4, 160), band('q', R * .985, R * 1.075, 3.4, deep, .6, 160)]
    P.append(lettering('let', R * 1.005, R * 1.055, 72, 6, pale, 3.7, .62, 9))
    m = 96
    P.append(strokes('bead', [[(math.cos(TAU * (i + s) / m) * R * 1.10, math.sin(TAU * (i + s) / m) * R * 1.10, 7.4) for s in (0, .25)] for i in range(m)], 1.15, pale))
    for i in range(12):
        a = TAU * i / 12
        M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((R * 1.035, 0, 5.0))
        o = turned(f'set{i}', [(0, 8.2), (2.4, 8.4), (4.0, 7.4), (3.8, 6.0), (1.0, 5.6)], pale, 'Z', 24)
        o.matrix_world = M @ Matrix.Diagonal((1.0, .82, 1, 1))
        g = S.crystal(f'g{i}', 6.4, 6.3, gem, 5, .32, 8, 1, .3)
        g.matrix_world = M @ Matrix.Diagonal((1.0, .82, 1, 1))
        g.color = (1, 1, 1, .30)
        P += [o, g]
        for s in (-1, 1):                                                    # two small leaves hold it
            q = prism(f'lf{i}{s}', [(0, 2.0, 1.2, 0, 0), (5, 2.4, 1.5, 0, .4), (11, .1, .1, 0, 0)], gold)
            q.matrix_world = M @ Matrix.Rotation(s * 1.45, 4, 'Z') @ Matrix.Translation((6.0, 0, 1.6))
            P.append(q)
    stand = Matrix.Rotation(math.pi / 2, 4, 'X')                              # its face to the viewer
    for o in P:
        o.matrix_world = stand @ o.matrix_world
    for o in P:
        if not o.name.startswith('g'):
            o.color = (1, 1, 1, 0)
    ts, im = S.run([0], lambda t: None, quick)
    return ts, px, im


# ------------------------------------------------------------------ the lane
def lane(quick):
    """two cells of it, periodic to the side: 0 as it lies there, 1 only the light in the melt, 2 only the light in the swords"""
    import regulus as V
    W, H = V.TILE, V.HALF / FL                                                # its depth on the ground
    px = S.scene(*V.LANEBOX, quick, tilt=TILT, samples=64, bounces=4, px=2.5)
    treasury(.85)
    gold, pale, gem = regal('gold', (1.0, .58, .17), (1.0, .58, .17)), regal('pale', (1.0, .74, .36), (1.0, .74, .36), rough=.26), ruby()
    stone, melt = nero(gild=0, rough=.20, coat=.6, spec=.5), S.light_mat('melt', hexc('ff2a20'))
    B.mesh('bed', [(-W, -H * .90, -3), (2 * W, -H * .90, -3), (2 * W, H * .90, -3), (-W, H * .90, -3)], [(0, 1, 2, 3)], melt).name = 'melt'
    keep = []
    def twin(o, M):
        for q in (-1, 0, 1):
            c = o if q == 0 else bpy.data.objects.new(o.name + f'~{q}', o.data)
            if q:
                bpy.context.collection.objects.link(c)
                for md in o.modifiers:                                        # the same bevel on the copies
                    nm = c.modifiers.new(md.name, md.type)
                    for a in ('width', 'segments', 'limit_method', 'angle_limit', 'split_angle'):
                        if hasattr(md, a):
                            setattr(nm, a, getattr(md, a))
            c.matrix_world = Matrix.Translation((q * W, 0, 0)) @ M
            keep.append(c)
    d = H * .70
    for c in range(2):
        M0 = Matrix.Translation((c * 80 + 40, 0, 0))
        cut = 7.5                                                            # corners cut off
        out = lambda k: [(sx * (38.3 - k - (cut if j else 0)), sy * (d - 2.4 * k - (0 if j else cut * 2.4))) for sx, sy, order in ((1, 1, (0, 1)), (-1, 1, (1, 0)), (-1, -1, (0, 1)), (1, -1, (1, 0))) for j in order]
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y, 1.6)) for x, y in out(0)])
        ex = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in ex['geom']:
            if isinstance(v, bmesh.types.BMVert):
                v.co.z = -6
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        twin(S.obj(f'pn{c}', bm, stone, bevel=.8), M0)
        for k, th, m in ((2.4, .95, gold), (5.0, .45, pale)):
            o = wire(f'fr{c}{th}', [(x, y, 0) for x, y in out(k)], th, m, True)
            twin(o, M0 @ Matrix.Translation((0, 0, 1.7)) @ Matrix.Diagonal((1, 1, 1, 1)))
        # its sword, the point the way the weapons will come
        for o, l, role in sword(f'w{c}', 64, 1.05, gold, gold, gem):
            twin(o, M0 @ Matrix.Translation((-32, 0, 3.0)) @ Matrix.Diagonal((1, 2.3, 1, 1)) @ l)
        for sx in (-1, 1):                                                   # and four leaves in the corners
            for sy in (-1, 1):
                o = prism(f'lf{c}{sx}{sy}', [(0, .1, .1, 0, 0), (5, 2.2, 1.2, 0, 0), (13, .1, .1, 0, 0)], pale)
                twin(o, M0 @ Matrix.Translation((sx * 26, sy * d * .74, 1.8)) @ Matrix.Diagonal((1, 2.2, 1, 1)) @ Matrix.Rotation(math.atan2(-sy * .8, -sx), 4, 'Z'))
    def rod(y, r_, m, n, z=0.0, deep=2.2):
        c = wire(n, [(-W * .5, 0, 0), (W * 1.5, 0, 0)], r_, m)
        c.matrix_world = Matrix.Translation((0, y, z)) @ Matrix.Diagonal((1, deep, 1, 1))
        keep.append(c)
    for s in (-1, 1):
        # a rope of gold along the edge, between two threads
        n = 26
        twin(strokes(f'ro{s}', [[(W / n * (i + (q - .5) * 1.5), s * H * .95 + 7.6 * (q - .5) * 2, 1.2 + 2.6 * math.sin(math.pi * q)) for q in (0, .2, .4, .6, .8, 1)] for i in range(n)], 2.0, gold), Matrix.Identity(4))
        rod(s * H * .95, 1.6, stone, f'r1{s}', .2, 4.6)
        rod(s * H * 1.02, .8, pale, f'r0{s}', .8)
        rod(s * H * .885, .8, pale, f'r2{s}', .8)
        rod(s * H * .765, 1.5, gold, f'r3{s}', .8)
        twin(box(f'r4{s}', (0, 0, -2), (W + .02, H * .20, 4.4), stone, .2), Matrix.Translation((W / 2, s * H * .86, 0)))
        G = random.Random(5 + s)
        out_ = []
        n = 16
        for i in range(n):
            for p, q in glyph(G):
                pt = lambda v: ((i + .22 + .56 * v[0]) * W / n, s * H * (.79 + .075 * v[1]), 1.0)
                out_.append([pt(p), pt(q)])
        twin(strokes(f'le{s}', out_, .72, pale), Matrix.Identity(4))
    from b_roots import dark

    def update(q):
        if q:
            dark()
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE'):
                m = o.data.materials[0].name if o.data.materials else ''
                sw = o.name.startswith('w') and o.name[1:2].isdigit()
                o.color = (1, 1, 1, {0: 1.0 if m == 'melt' else .7 if m == 'ruby' else 0, 1: 6.0 if m == 'melt' else 0, 2: 2.2 if sw or o.name.startswith('le') else 0}[q])
    ts, im = S.run([0, 1, 2], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ what lies in the treasury
def coin(quick):
    """a gold piece of radius 8 over half a turn, 16 poses; the other half is the same"""
    px = S.scene(20, 20, 10, 10, quick, samples=40, bounces=3, px=3)
    treasury(1.1)
    gold, pale = regal('gold', (1.0, .56, .15), (1.0, .56, .15), rough=.24), regal('pale', (1.0, .70, .28), (1.0, .70, .28))
    P = [turned('c', [(-.75, 0), (-.75, 6.4), (-1.15, 6.7), (-1.15, 7.7), (-.8, 8), (.8, 8), (1.15, 7.7), (1.15, 6.7), (.75, 6.4), (.75, 0)], gold, 'Z', 48)]
    for s in (-1, 1):
        for i in range(8):                                                   # a sun with eight flames
            o = prism(f'r{s}{i}', [(1.6, .95, .35, 0, 0), (5.4 if i % 2 == 0 else 4.0, .05, .05, 0, 0)], pale, .05)
            o.matrix_world = Matrix.Translation((0, 0, .8 * s)) @ Matrix.Rotation(TAU * i / 8, 4, 'Z')
            P.append(o)
        P.append(ball(f'b{s}', (0, 0, .7 * s), 1.6, pale, (1, 1, .5), 2))
    base_ = [(o, o.matrix_world.copy()) for o in P]

    def update(i):
        M = Matrix.Rotation(.35, 4, 'Y') @ Matrix.Rotation(math.pi / 2 + math.pi * i / 16, 4, 'X')
        for o, l in base_:
            o.matrix_world = M @ l
    ts, im = S.run(range(16), update, quick)
    return ts, px, im


JEWELS = (('ff1428', 'ff4a3a'), ('10b04a', '5aff9a'), ('1c5cff', '6aa8ff'), ('9a2cff', 'd08aff'))
STONES = (('f01228', 'ff3a34'), ('ffa414', 'ffd45a'))


def brilliant(name, r, mat, n=8):
    """table up"""
    bm = bmesh.new()
    ring = lambda q, z, o: [bm.verts.new((math.cos(TAU * (i + o) / n) * q, math.sin(TAU * (i + o) / n) * q, z)) for i in range(n)]
    A, B_, C = ring(r * .58, r * .34, 0), ring(r * .97, r * .06, .5), ring(r * .95, -r * .06, .5)
    tip = bm.verts.new((0, 0, -r * .80))
    bm.faces.new(A)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], B_[i], A[j]))
        bm.faces.new((A[j], B_[i], B_[j]))
        bm.faces.new((B_[i], C[i], C[j], B_[j]))
        bm.faces.new((C[i], tip, C[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=.15, seg=1)


def jewels(quick):
    """four cut stones x 12 poses, then the two stones of the pact in three broken forms x 12 poses; radius 8"""
    px = S.scene(26, 26, 13, 13, quick, samples=56, bounces=6, px=2.5)
    treasury(1.15)
    P = [brilliant(f'j{i}', 7.6, S.gem(f'j{i}', hexc(a), hexc(b), 1.75, .02, .55, veins=.2, lines=1.0)) for i, (a, b) in enumerate(JEWELS)]
    for k, (a, b) in enumerate(STONES):
        m = S.gem(f'st{k}', hexc(a), hexc(b), 1.7, .04, .50, lines=1.1)
        P += [S.chip(f's{k}{j}', 9.5, m, 5 + j * 7 + k, (.55, .34, .75)[j], .2) for j in range(3)]

    def update(i):
        j, a = divmod(int(i), 12)
        for q, o in enumerate(P):
            o.hide_render = q != j
        w = a * TAU / 12
        P[j].matrix_world = (Matrix.Rotation(.5 + .5 * math.sin(w), 4, 'X') @ Matrix.Rotation(w, 4, 'Y') @ Matrix.Rotation(.4 * math.cos(w), 4, 'Z'))
        P[j].color = (1, 1, 1, .28 if j < 4 else .40)
    ts, im = S.run(range(12 * len(P)), update, quick)
    return ts, px, im


SCENES = {'regulus-verdict': sentence(12, 'verdict'), 'regulus-doom': sentence(8, 'doom'), 'regulus-base': base, 'regulus-aureole': aureole, 'regulus-lane': lane, 'regulus-coin': coin, 'regulus-jewel': jewels}
