"""Stone, metal, glass: Bai Long's moon, Aren's rising sun, the black mirror Vaelric goes through."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import kit
import solid as B
import studio as S
from b_beasts import mix
from b_ground import ball, box, join, turned
from b_relics import flat
from kit import clamp, hexc, out3, smooth


# ------------------------------------------------------------------ Bai Long
def moon_rock():
    """pale dust over dark basalt; vertex colour 'k': red = how dark the ground is, green = fresh bright rays"""
    m = B.Mat('moon')
    a = m.n('ShaderNodeVertexColor', layer_name='k')
    s = m.n('ShaderNodeSeparateColor', {0: a.outputs[0]})
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 9.0, 'Roughness': .68}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .9, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    k = m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3))
    pale = m.ramp(k, [(.22, hexc('b4bccb')), (.50, hexc('f2f4f8')), (.80, hexc('ffffff'))])
    dark = m.ramp(k, [(.25, hexc('55617a')), (.60, hexc('93a1ba')), (.90, hexc('c8d2e4'))])
    col = mix(m, s.outputs[0], pale, dark)
    col = mix(m, s.outputs[1], col, hexc('ffffff'))
    bp = m.n('ShaderNodeBump', {'Height': k, 'Strength': .6, 'Distance': 1.6})
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .85, 'Specular IOR Level': .2, 'Normal': bp.outputs[0], 'Emission Color': hexc('bfe0ff'), 'Emission Strength': m.math('MULTIPLY', oi, m.math('ADD', .04, m.math('MULTIPLY', s.outputs[1], .5)))})
    return m.surface(b.outputs[0])


def moon(quick):
    """the crescent, thick in its middle and sharp at both horns, dragged round his hands; then it comes apart in rocks"""
    import bailong2 as V
    px = S.scene(*V.SWEEP, quick, samples=20, bounces=3)
    S.sky(hexc('a8ccff') * .5, hexc('24406e') * .35, hexc('02060e'), 1.0)
    B.light('SUN', (110, -74, 44), hexc('fffaf0'), 6.6)                       # it is lit from the outer rim
    B.light('SUN', (-60, -80, 40), hexc('8fbcff'), .7)
    mat = moon_rock()
    nu, nv = (180, 48) if quick else (420, 110)
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    o = B.mesh('moon', [(0, 0, i) for i in range(nu * nv)], F, mat, True)
    back = B.mesh('back', [(0, 0, i) for i in range(nu * nv)], [f[::-1] for f in F], mat, True)
    U, W = np.meshgrid(np.linspace(.0005, .9995, nu), np.linspace(0, 1, nv), indexing='ij')
    o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    back.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    rnd = random.Random(4)
    rocks = []
    for i in range(46):
        u = rnd.uniform(.05, .95)
        r = S.rock(f'r{i}', rnd.uniform(2.4, 7.5) * (.5 + .7 * math.sin(math.pi * u)), mat, i, rnd.uniform(.7, 1.0), 3)
        c = r.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.tile(np.float32([.5 * (i % 3 == 0), 0, 0, 1]), len(r.data.vertices)))
        rocks.append((r, u, rnd.uniform(.2, .8), Vector((rnd.uniform(20, 130), rnd.uniform(-60, 20), rnd.uniform(-50, 70))), [rnd.uniform(-7, 7) for _ in range(3)], rnd.uniform(.26, .44), rnd.uniform(0, .10)))

    def update(t):
        head, tail = V.span(t)
        ang = tail + (head - tail) * U
        prof = V.W * np.sin(np.pi * U) ** .72 * clamp((head - tail) / .7) + 1e-3
        q = 1 - W                                                             # 0 outer rim .. 1 inner hollow
        rho = V.R - q * prof
        s = ang * V.R
        dome = np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1)) * prof * .55
        h, mare, ray = V.relief(s, q, prof, ang)
        dep = dome + h * np.clip(dome / 4, 0, 1)
        x, y = V.CX + np.cos(ang) * rho, V.CY + np.sin(ang) * rho
        o.data.vertices.foreach_set('co', np.stack([x, -dep, -y], -1).astype(np.float32).ravel())
        back.data.vertices.foreach_set('co', np.stack([x, dome * .7, -y], -1).astype(np.float32).ravel())
        o.data.attributes['k'].data.foreach_set('color', np.stack([mare, ray, 0 * ray, 0 * ray + 1], -1).astype(np.float32).ravel())
        for m in (o, back):
            m.data.update()
            m.color = (1, 1, 1, 1.0)
            m.hide_render = head - tail < .06
        for r, u, v, vel, w, lf, late in rocks:
            q_ = (t - V.CRUMBLE - .04 - late - .10 * (1 - u)) / lf
            r.hide_render = not 0 < q_ < 1
            if 0 < q_ < 1:
                T = q_ * lf
                a = V.A0 + (V.A1 - V.A0) * u
                rr = V.R - v * V.W * math.sin(math.pi * u) ** .72
                p = Vector((V.CX + math.cos(a) * rr, -8, -(V.CY + math.sin(a) * rr))) + vel * T - Vector((0, 0, 330 * T * T))
                r.matrix_world = Matrix.Translation(p) @ Euler([c * T for c in w]).to_matrix().to_4x4() @ Matrix.Scale(min(1, .3 + 5 * q_) * (1 - smooth(clamp((q_ - .55) / .45))), 4)
                r.color = (1, 1, 1, .5)
    ts, im = S.run(V.JOBS['bailong-s2-moon']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Aren
def sun_gold(name='sungold', dark=False):
    return S.steel(name, (.34, .15, .03) if dark else (1.0, .58, .13), .34 if dark else .17, .55 if dark else .30, scale=.09, bump=.35, glow=hexc('ffb43c'))


def sun_disc():
    """a sun of wrought gold, 46 to the rim, flames to 92; faces us. returns (all, flames, inner ring, gems)"""
    au, dk = sun_gold(), sun_gold('dark', True)
    R = 46.0
    flames, inner, still, gems = [], [], [], []
    for i in range(16):
        straight = i % 2 == 0
        ln, w = (47, 6.6) if straight else (36, 7.4)
        k = np.linspace(0, 1, 22)
        wv = 0 * k if straight else 3.4 * np.sin(k * 7.2) * k ** .8
        wd = w * (1 - k) ** .85 * (1 if straight else 1.0) + .05
        L_, R_ = np.stack([wv - wd, R * .90 + ln * k], 1), np.stack([wv + wd, R * .90 + ln * k], 1)
        o = flat(f'fl{i}', [[tuple(p) for p in L_] + [tuple(p) for p in R_[::-1]][1:]], 1.1, 1.5, au, 3)
        rot = Matrix.Rotation(i * math.tau / 16, 4, 'Y')
        o.matrix_world = rot @ Matrix.Translation((0, 2.2 if straight else 3.6, 0)) @ o.matrix_world
        flames.append(o)
        if straight:                                                          # a keel down the middle of the long ones
            c = S.crystal(f'kl{i}', ln * .96, 1.9, au, i, .04, 4, .9, .2)
            c.matrix_world = rot @ Matrix.Translation((0, -.2, R * .90))
            flames.append(c)
    Z = lambda o: setattr(o, 'matrix_world', Matrix.Rotation(math.pi / 2, 4, 'X') @ o.matrix_world) or o
    # turned plate: heights along the axis (toward us) over the radius
    still.append(Z(turned('plate', [(-4, 45.5), (1.0, 46.5), (3.4, 45.6), (4.0, 44.0), (3.2, 42.4), (1.2, 41.6), (1.0, 33.6), (3.4, 32.8), (4.6, 31.4), (3.6, 30.2), (1.4, 29.4), (1.2, 15.0), (4.0, 14.2), (5.2, 12.8), (4.4, 11.6), (2.0, 11.0), (1.8, .5)], au, 'Z', 96)))
    still.append(Z(turned('recess', [(1.0, 41.7), (1.5, 41.0), (1.5, 34.0), (1.0, 33.4)], dk, 'Z', 96)))
    for i in range(36):                                                      # script round the rim: bars, dots and hooks
        a = i * math.tau / 36
        h = (5.2, 3.0, 5.2, 4.0)[i % 4]
        b = box(f'gl{i}', (0, -2.4, 37.6), (1.5 if i % 4 != 1 else 2.6, 2.4, h), au, .4)
        b.matrix_world = Matrix.Rotation(a, 4, 'Y')
        still.append(b)
    for i in range(24):
        a = (i + .5) * math.tau / 24
        still.append(ball(f'pl{i}', (math.sin(a) * 44, -4.2, math.cos(a) * 44), 1.25, au, sub=2))
    for i in range(12):                                                      # two rows of petals about the boss
        for ring, (r0, ln, w, y) in enumerate(((14.5, 14.5, 3.9, -2.2), (14.0, 9.5, 3.0, -3.6))):
            k = np.linspace(0, 1, 16)
            wd = w * np.sin(np.pi * np.clip(k, .02, 1) ** .7) ** .8 + .03
            o = flat(f'pt{ring}{i}', [[(-a_, r0 + ln * b_) for a_, b_ in zip(wd, k)] + [(a_, r0 + ln * b_) for a_, b_ in zip(wd[::-1], k[::-1])][1:-1]], .5, .9, au if ring else dk, 3)
            o.matrix_world = Matrix.Rotation((i + .5 * ring) * math.tau / 12, 4, 'Y') @ Matrix.Translation((0, y, 0)) @ o.matrix_world
            inner.append(o)
    amber = S.gem('amber', hexc('ff8a14'), hexc('ffc45a'), 1.6, .04, .35, lines=.4)
    gems.append(ball('heart', (0, -5.5, 0), 10.2, amber, (1, .55, 1), 3))
    for i in range(8):
        a = i * math.tau / 8
        gems.append(ball(f'g{i}', (math.sin(a) * 31.4, -5.4, math.cos(a) * 31.4), 1.9, amber, (1, .7, 1), 2))
    return join(flames, 'flames'), join(inner, 'inner'), join(still, 'still'), join(gems, 'gems')


def sun(quick):
    import aren1 as V
    px = S.scene(*V.DISC, quick, samples=22, bounces=5)
    S.sky(hexc('fff0c8') * 1.1, hexc('8a4a12') * .45, hexc('0a0401'), 1.0, ((-2.3, .5, .16, .8, (10, 8.6, 5)), (-.6, .25, .10, .7, (7, 4.4, 1.6)), (1.35, .6, .3, .4, (5, 3, 1.4)), (-1.5, -.45, .7, .10, (4.4, 2.0, .6))))
    B.light('SUN', (-70, -70, 80), hexc('fff4dc'), 3.2)
    B.light('SUN', (60, -20, -60), hexc('ff9a3a'), 1.4)
    fl, inn, st, gm = sun_disc()
    lamp = B.light('POINT', (0, -34, 0), hexc('ffc45a'), 0, 8)

    def update(t):
        e, spin = V.shine(t), .10 + .55 * t
        T = Matrix.Rotation(.20 * math.cos(t * 5), 4, 'Z') @ Matrix.Rotation(-.10, 4, 'X')   # it turns its face a little, so the light runs over it
        for o, s, k in ((fl, spin, 1.0), (inn, -spin * 1.6, 1.0), (st, 0.0, 1.0), (gm, 0.0, 1.0)):
            grow = out3(clamp(t / .14)) if o is fl else 1
            o.matrix_world = T @ Matrix.Rotation(s, 4, 'Y') @ Matrix.Diagonal((.80 + .20 * grow, 1, .80 + .20 * grow, 1))
            for c in o.children:
                c.color = (1, 1, 1, .8 + 2.2 * (e - .85) if o is gm else .02 + .16 * max(0, e - .85))
        lamp.data.energy = 2.2e4 * e
    ts, im = S.run(V.JOBS['aren-s1-sun']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Vaelric
def dusk(w=620, h=900):
    """what the mirror remembers: a low red sun behind the spires of his house. painted here, in the pane's own coordinates"""
    import vaelric1 as V
    X, Y = np.meshgrid(np.linspace(-62, 62, w), np.linspace(V.TOP - 90, V.TOP + 90, h))
    sky = np.clip((Y - V.TOP + V.HT) / (2 * V.HT), 0, 1)[..., None]
    cl = kit.sample('ridge', X / 150 + .1, Y / 40 + .2, 8) * .6 + .5 * kit.sample('cloud', X / 90, Y / 26, 3)
    col = hexc('12030a') + hexc('a80c22') * (.08 + sky ** 1.7) * (.25 + 1.9 * cl ** 1.7)[..., None]
    r = np.hypot(X - 9, Y - V.TOP - 8)
    col = col + hexc('ff3a30') * (np.exp(-(r / 30) ** 2) * .9)[..., None]
    col = np.where((r < 13.5)[..., None], hexc('ff8a62') * (1.9 - .5 * (r / 13.5) ** 2)[..., None] * (1 - .35 * (cl > .62))[..., None], col)
    base = V.TOP + 27 - 7 * kit.sample('fine', X / 150, 0 * X + .3, 4)
    dark = Y > base
    rnd = random.Random(3)
    for x, ht, wd in ((-44, 30, 7), (-33, 46, 5.5), (-25, 26, 9), (-12, 38, 4.4), (22, 34, 4.6), (31, 58, 6.4), (39, 30, 8), (50, 44, 5)):
        top = V.TOP + 27 - ht
        dark |= (np.abs(X - x) < wd * .5) & (Y > top + 10)                    # tower, then its steep roof
        dark |= (np.abs(X - x) < (Y - top) * wd * .085) & (Y > top) & (Y < top + 12)
        win = (np.abs(X - x) < .8) & (np.abs(Y - top - 17 - rnd.uniform(0, 5)) < 2.0)
        col = np.where((win & dark)[..., None], hexc('ffb45a') * 2.6, np.where(dark[..., None], hexc('060104'), col))
        dark = dark & ~win
    im = bpy.data.images.new('dusk', w, h, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = col[::-1]
    im.pixels.foreach_set(px.ravel())
    return im


def black_glass():
    """polished, nearly black, with the red dusk deep inside it. object colour alpha = how strongly that shows"""
    import vaelric1 as V
    m = B.Mat('blackglass')
    at = m.n('ShaderNodeAttribute', attribute_name='home').outputs['Vector']
    geo = m.n('ShaderNodeNewGeometry')
    nrm = m.n('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']})
    sp = m.n('ShaderNodeSeparateXYZ', {0: at})
    # the picture slides as the piece turns
    u = m.math('ADD', m.math('DIVIDE', m.math('ADD', sp.outputs[0], m.math('MULTIPLY', nrm.outputs[0], 34.0)), 124.0), .5)
    v = m.math('ADD', m.math('DIVIDE', m.math('SUBTRACT', m.math('ADD', sp.outputs[2], m.math('MULTIPLY', nrm.outputs[2], 34.0)), -V.TOP), 180.0), .5)
    tx = m.n('ShaderNodeTexImage', {'Vector': m.n('ShaderNodeCombineXYZ', {0: u, 1: v, 2: 0.0}).outputs[0]}, extension='EXTEND')
    tx.image = dusk()
    face = m.math('POWER', m.math('ABSOLUTE', nrm.outputs[1]), 1.5)
    wob = m.n('ShaderNodeTexNoise', {'Vector': at, 'Scale': .045, 'Detail': 2.0}).outputs[0]
    bp = m.n('ShaderNodeBump', {'Height': wob, 'Strength': .35, 'Distance': 5.0})
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('0a0306'), 'Roughness': .035, 'IOR': 1.75, 'Specular IOR Level': .9, 'Coat Weight': 1.0, 'Coat Roughness': .01, 'Coat IOR': 1.8, 'Normal': bp.outputs[0],
                                         'Emission Color': tx.outputs[0], 'Emission Strength': m.math('MULTIPLY', face, oi)})
    return m.surface(b.outputs[0])


def mirror(quick):
    import bmesh
    import vaelric1 as V
    px = S.scene(*V.BOX, quick, samples=24, bounces=4)
    S.sky(hexc('c8505a') * .35, hexc('4a0c18') * .4, hexc('060103'), 1.0, ((-2.3, .5, .08, .8, (14, 12, 12)), (-.8, .2, .07, .8, (9, 3.4, 4)), (1.35, .5, .3, .4, (5, 1.4, 1.8)), (-1.9, -.4, .5, .07, (6, 2.0, 2.4)), (-1.2, .9, .4, .10, (7, 6, 6))))
    B.light('SUN', (-60, -80, 80), hexc('fff0ee'), 1.6)
    mat = black_glass()
    rnd = random.Random(4)
    P = []
    for i, (p, m) in enumerate(V.PANE):
        bm = bmesh.new()
        A = [bm.verts.new((q[0], -1.1, -q[1])) for q in p * .985]
        C = [bm.verts.new((q[0], 1.1, -q[1])) for q in p * .985]
        n = len(A)
        bm.faces.new(A)
        bm.faces.new(C[::-1])
        for j in range(n):
            bm.faces.new((A[j], C[j], C[(j + 1) % n], A[(j + 1) % n]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges], offset=.55, segments=1, affect='EDGES', profile=.5)
        o = S.obj(f's{i}', bm, mat)
        at = o.data.attributes.new('home', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', np.array([(v.co.x + m[0], 0, v.co.z - m[1]) for v in o.data.vertices], np.float32).ravel())
        d = m - np.array([0, V.TOP + 14.])
        k = np.hypot(*d) + 1e-3
        v = d / k * rnd.uniform(60, 165) * (1.25 - .5 * min(1, k / 60)) + np.array([rnd.uniform(30, 105), rnd.uniform(-40, 10)])
        P.append((o, Vector((m[0], 0, -m[1])), Vector((v[0], rnd.uniform(-150, 40), -v[1])), Vector((rnd.gauss(0, 1), rnd.gauss(0, .6), rnd.gauss(0, 1))).normalized(), rnd.uniform(2.2, 6.0) * rnd.choice((-1, 1)), rnd.uniform(.44, .62), i))
    red = B.light('POINT', (0, 40, 10), hexc('ff2d3f'), 0, 10)

    def update(t):
        q = max(0, t - V.BREAK)
        slow = V.drift(q)
        e = math.exp(-(t / .035) ** 2) + math.exp(-(q / .05) ** 2) * (q > 0)
        for o, c, v, ax, w, lf, i in P:
            k = q / lf
            s = 1 - smooth(clamp((k - .62) / .38))
            o.hide_render = s < .03 or t < 0
            if o.hide_render:
                continue
            rise = out3(clamp((t + .02) / .05))
            p = Vector((c.x * rise, 0, c.z)) + v * slow - Vector((0, 0, 230 * max(0, q - .10) ** 2))
            tilt = .05 * math.sin(i * 7.3) * clamp(t / V.BREAK) * (1 if q <= 0 else 1)
            o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(tilt + w * slow, 4, ax) @ Matrix.Diagonal((s * max(rise, .02), s, s, 1))
            o.color = (1, 1, 1, 1.25 + 1.0 * e)
        red.data.energy = 1.2e5 * e
    ts, im = S.run(V.JOBS['vaelric-s1-mirror']['ts'], update, quick)
    return ts, px, im


def cut_glass():
    """broken air: clear, faintly smoked, a red night in its reflections; the edges burn. what is behind it shows through. object colour red = how much is left"""
    m = B.Mat('cutglass')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    oi = m.n('ShaderNodeObjectInfo')
    rnd = oi.outputs['Random']
    fr = m.n('ShaderNodeFresnel', {'IOR': 1.75}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', rnd, 90.0), 1: 0.0, 2: m.math('MULTIPLY', rnd, 50.0)}).outputs[0]}, operation='ADD').outputs[0], 'Scale': .045, 'Detail': 3.0, 'Distortion': 1.2}).outputs[0]
    ridge = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', n, .5)), 9.0), 1.0)), 2.0)
    side = m.math('SUBTRACT', 1.0, m.math('ABSOLUTE', m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Normal']}).outputs[1]))   # 1 on the broken sides
    side = m.math('MINIMUM', m.math('MULTIPLY', side, 1.6), 1.0)
    geo = m.n('ShaderNodeNewGeometry')
    bn = m.n('ShaderNodeBevel', {'Radius': .9}, samples=6).outputs[0]
    dt = m.n('ShaderNodeVectorMath', {0: bn, 1: geo.outputs['Normal']}, operation='DOT_PRODUCT').outputs['Value']
    ed = m.math('POWER', m.math('MINIMUM', m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, dt), 0.0), 9.0), 1.0), 1.4)
    e = m.math('ADD', m.math('MULTIPLY', ed, 1.5), m.math('ADD', m.math('MULTIPLY', ridge, .34), m.math('MULTIPLY', side, .5)))
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .25, 'Distance': 4.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': mix(m, side, hexc('1c1420'), hexc('c21a34')), 'Metallic': .35, 'Roughness': .03, 'IOR': 1.75, 'Specular IOR Level': 1.0, 'Coat Weight': 1.0, 'Coat Roughness': .01, 'Coat IOR': 1.7, 'Normal': bp.outputs[0],
                                         'Emission Color': mix(m, m.math('ADD', m.math('MULTIPLY', side, .8), m.math('MULTIPLY', ridge, .5)), hexc('ffe4e8'), hexc('ff2c4a')), 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    see = m.math('MINIMUM', m.math('ADD', m.math('ADD', .40, m.math('MULTIPLY', fr, 1.2)), m.math('ADD', m.math('MULTIPLY', side, .5), ed)), 1.0)
    see = m.math('MULTIPLY', see, m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0])
    mx = m.n('ShaderNodeMixShader', {0: see})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1])
    m.t.links.new(b.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def panes(near):
    """the plates of the broken pane, two millimetres thick, on this side of the hole and on the other"""
    def f(quick):
        import bmesh
        import vaelric2 as V
        px = S.scene(*V.BOX, quick, samples=28, bounces=4, px=1.25)
        S.sky(hexc('d8c4d8') * .50, hexc('5a1424') * .45, hexc('12020a'), 1.0, ((-2.3, .5, .10, .8, (11, 10, 11)), (-.8, .2, .08, .8, (8, 2.2, 3)), (1.35, .5, .3, .4, (6, 4.6, 5)), (-1.9, -.4, .5, .07, (6, 1.4, 2)), (-1.2, .9, .4, .10, (9, 8, 9)), (-1.57, .1, .05, .5, (9, 8.4, 9))))
        B.light('SUN', (-60, -80, 80), hexc('fff4f4'), 2.0)
        B.light('SUN', (70, -40, -30), hexc('ff3450'), 1.6)
        mat = cut_glass()
        O = []
        for i, (p, _, _) in enumerate(V.CELLS):
            bm = bmesh.new()
            q = p * .985
            A = [bm.verts.new((x, -1.5, -y)) for x, y in q]
            C = [bm.verts.new((x * 1.02, 1.5, -y * 1.02)) for x, y in q]
            n = len(A)
            bm.faces.new(A)
            bm.faces.new(C[::-1])
            for j in range(n):
                bm.faces.new((A[j], C[j], C[(j + 1) % n], A[(j + 1) % n]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            O.append(S.obj(f'p{i}', bm, mat, bevel=.35, seg=1))

        def update(t):
            seen = set()
            for i, c, size, turn, roll, ax, dep, front, left in V.plates(t):
                if bool(front) != near or left <= .02:
                    continue
                seen.add(i)
                O[i].matrix_world = Matrix.Translation((c[0], -dep, -c[1])) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Rotation(roll, 4, Vector((math.cos(ax), 0, -math.sin(ax)))) @ Matrix.Scale(size, 4)
                O[i].color = (left, 1, 1, 1.0)
            for i, o in enumerate(O):
                o.hide_render = i not in seen
        ts, im = S.run([t for t in V.JOBS['vaelric-s2-requiem']['ts'] if V.CUTS[2] <= t < V.SHUT[1] + .03], update, quick)
        return ts, px, im
    return f


SCENES = {'bailong-moon': moon, 'aren-sun': sun, 'vaelric-mirror': mirror,
          'vaelric-panes-far': panes(False), 'vaelric-panes-near': panes(True)}
