"""Solar Oculus. The sundial of gold and enamel that unfolds on a marked cell, the hoops that ride on his ray, the furrow it cuts into the lane, and the
dark moon that comes over his sun."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_aegis import au, wire
from b_beasts import mix
from b_crown import _torus
from b_ground import ball, turned
from b_grove import tex
from b_jade import field
from b_moon import rock_ball
from b_roots import FL, attr, dark
from kit import TAU, clamp, hexc, smooth, sstep


def noon(k=1.0):
    S.sky(hexc('fff2d8') * .55 * k, hexc('c89a58') * .50 * k, hexc('1c0e06'), 1.0, ((-2.35, .5, .16, .7, (7, 6.2, 4.8)), (-.8, .3, .14, .6, (4.0, 2.8, 1.6)), (1.4, .7, .3, .3, (1.6, 1.8, 2.6))))
    B.light('SUN', (-70, -70, 95), hexc('fff2d8'), 3.8 * k)
    B.light('SUN', (80, 50, 40), hexc('ffa850'), 2.2 * k)


# ------------------------------------------------------------------ the dial
def enamel(name, deep, body, lit):
    """glass melted into cells of gold. object colour: alpha = noon stands in it"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 6.0, 'Roughness': .6, 'Distortion': 1.2}).outputs[0]
    v = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 1.3}).outputs[0]
    fleck = m.math('MULTIPLY', m.math('LESS_THAN', v, .16), .8)
    col = mix(m, fleck, m.ramp(n, [(.28, deep), (.58, body), (.86, lit)]), hexc('ffc860'))
    oi = m.n('ShaderNodeObjectInfo')
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .10, 'Metallic': fleck, 'Coat Weight': 1.0, 'Coat Roughness': .03, 'Emission Color': m.ramp(n, [(.25, hexc('ff7a14')), (.6, hexc('ffb838')), (.9, hexc('fff0b8'))]),
                                         'Emission Strength': m.math('MULTIPLY', m.math('ADD', .5, n), oi.outputs['Alpha'])})
    return m.surface(b.outputs[0])


def sector(name, r0, r1, a0, a1, z0, z1, mat, bevel=.5, n=8):
    bm = bmesh.new()
    A = np.linspace(a0, a1, n)
    p = [(math.cos(a) * r1, math.sin(a) * r1) for a in A] + [(math.cos(a) * r0, math.sin(a) * r0) for a in A[::-1]]
    lo, hi = [bm.verts.new((x, y, z0)) for x, y in p], [bm.verts.new((x, y, z1)) for x, y in p]
    m = len(p)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    for i in range(n - 1):
        for q, f in ((hi, 1), (lo, -1)):
            bm.faces.new((q[i], q[i + 1], q[m - 2 - i], q[m - 1 - i])[::f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=bevel, seg=2)


def dial(quick):
    """0..1 how far it has unfolded; 10 only the light in its hours; 11 noon falling on it from above"""
    import solaroculus as V
    px = S.scene(*V.DIALBOX, quick, tilt=math.asin(.34 * V.TIP), samples=40, bounces=4, px=2)
    S.sky(hexc('ffe8c8') * .34, hexc('d0a060') * .20, hexc('1c0e06'), 1.0, ((-2.35, .5, .16, .7, (6, 5.2, 4)), (-.8, .3, .14, .6, (3.4, 2.4, 1.4))))      # nothing bright where the flat glass would mirror it
    B.light('SUN', (-70, -70, 95), hexc('fff2d8'), 3.4)
    B.light('SUN', (80, 50, 40), hexc('ffa850'), 1.4)
    gold, red, blue, ruby = au(), enamel('red', hexc('3a0402'), hexc('a01408'), hexc('e8401a')), enamel('blue', hexc('050a30'), hexc('122a8a'), hexc('3a6ae0')), S.gem('ruby', hexc('ff2a10'), hexc('ff8a30'), 1.7, .03, .55, lines=1.2)
    pale = S.steel('pale', (1.0, .76, .38), .26, .4, scale=.09, bump=.3)
    R = V.DR
    P = []                                                                    # (object, its place, role, number)
    add = lambda o, role, i=0: P.append((o, o.matrix_world.copy(), role, i))
    # the rim and the plate of the middle
    add(turned('rim', [(0, R * .86), (0, R), (3.6, R + 1.2), (5.0, R + .4), (6.4, R - 1.0), (8.6, R - 3.6), (9.0, R - 5.6), (7.6, R - 7.6), (4.0, R - 8.6), (0, R - 8.6)], gold, 'Z', 96), 'rim')
    for i in range(48):
        a = TAU * i / 48
        add(ball(f'bd{i}', (math.cos(a) * (R - 4.4), math.sin(a) * (R - 4.4), 9.0), 1.35 if i % 4 else 2.1, pale, sub=2), 'rim')
    add(turned('hub', [(0, 0), (0, R * .40), (5.4, R * .40), (7.4, R * .37), (8.4, R * .33), (8.0, R * .30), (9.4, R * .22), (10.6, R * .06), (10.6, 0)], gold, 'Z', 72), 'hub')
    for i in range(24):                                                      # rays cut into it
        a = TAU * i / 24
        c = S.crystal(f'hr{i}', 15 if i % 2 == 0 else 10, 2.0, pale if i % 2 == 0 else gold, 5, .30, 4, .8, .2)
        c.matrix_world = Matrix.Translation((math.cos(a) * R * .10, math.sin(a) * R * .10, 9.4)) @ Vector((math.cos(a), math.sin(a), -.10)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .6, 1, 1))
        add(c, 'hub')
    # twelve hours
    for i in range(V.H12):
        a0, a1 = TAU * i / V.H12 + .022, TAU * (i + 1) / V.H12 - .022
        am = (a0 + a1) / 2
        add(sector(f'be{i}', R * .405, R * .875, a0 - .016, a1 + .016, .4, 4.6, gold, .5), 'hour', i)
        add(sector(f'en{i}', R * .575, R * .845, a0 + .030, a1 - .030, 4.0, 6.0, blue if i % 2 else red, .7), 'lit', i)
        add(sector(f'in{i}', R * .43, R * .545, a0 + .045, a1 - .045, 4.0, 5.8, red if i % 2 else blue, .6), 'lit', i)
        q = np.linspace(a0 + .016, a1 - .016, 9)
        ln = [(math.cos(a) * R * .858, math.sin(a) * R * .858, 5.6) for a in q] + [(math.cos(a) * R * .562, math.sin(a) * R * .562, 5.6) for a in q[::-1]]
        add(wire(f'cl{i}', ln, .75, pale, True), 'hour', i)
        c = S.crystal(f'dr{i}', 13, 2.5, pale, 3, .36, 4, .35, .2)             # a flame of gold in each
        c.matrix_world = Matrix.Translation((math.cos(am) * R * .625, math.sin(am) * R * .625, 6.2)) @ Vector((math.cos(am), math.sin(am), 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .5, 1, 1))
        add(c, 'hour', i)
        add(ball(f'pe{i}', (math.cos(am) * R * .49, math.sin(am) * R * .49, 6.0), 1.6, pale, sub=2), 'hour', i)
    for i in range(12):                                                      # points that stand out over the rim
        a = TAU * i / 12 + TAU / 24
        big = i % 3 == 1
        c = S.crystal(f'pt{i}', 23 if big else 12, 5.4 if big else 3.2, gold, 4, .22, 4, .8, .4)
        c.matrix_world = Matrix.Translation((math.cos(a) * (R - .5), math.sin(a) * (R - .5), 4)) @ Vector((math.cos(a), math.sin(a), .04)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .55, 1, 1))
        add(c, 'point', i)
        if big:
            g = S.crystal(f'pj{i}', 5, 3.2, ruby, 6, .3, 6, 1, .2)
            g.matrix_world = Matrix.Translation((math.cos(a) * (R + 3), math.sin(a) * (R + 3), 6.0))
            add(g, 'gem', i)
    # the hand that throws the shadow: a sail of gold, pierced, a ruby in it
    q = np.linspace(0, 1, 16)
    top = [(-.34 * R + (.66 * R) * u, 9 + 46 * (1 - u) ** 1.35) for u in q]
    out = [(-.36 * R, 9)] + top + [(.32 * R, 7.6)]
    bm = bmesh.new()
    F_ = [[bm.verts.new((x, y, z)) for x, z in out] for y in (-1.7, 1.7)]
    bm.faces.new(F_[0][::-1])
    bm.faces.new(F_[1])
    for i in range(len(out)):
        j = (i + 1) % len(out)
        bm.faces.new((F_[0][i], F_[0][j], F_[1][j], F_[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(S.obj('sail', bm, gold, bevel=.5), 'hand')
    add(wire('se', [(x, 0, z) for x, z in top], 1.7, pale), 'hand')
    for j, (x, z, r_) in enumerate(((-.235 * R, 30, 4.6), (-.20 * R, 18, 5.4), (-.02 * R, 14.5, 3.2))):
        for y in (-2.0,):
            o = S.obj(f'sr{j}', _torus(r_ + .5, .8, 30, 8), pale, smooth=True)
            o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            add(o, 'hand')
            g = S.crystal(f'sg{j}', r_ * .9, r_, ruby, 7 + j, .25, 8, 1, .2)
            g.matrix_world = Matrix.Translation((x, y + 1.2, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            add(g, 'gem')
    c = S.crystal('sp', 13, 2.4, pale, 3, .35, 4, .7, .3)
    c.matrix_world = Matrix.Translation((-.35 * R, 0, 53))
    add(c, 'hand')
    lamp = B.light('POINT', (0, 0, 90), hexc('ffd070'), 0, 14)
    fill = B.light('SUN', (0, -6, 90), hexc('ffc868'), 0)
    mode = [0]

    def update(q):
        if q >= 10 and mode[0] != int(q):
            mode[0] = int(q)
            dark()
            for o in (lamp, fill):
                o.hide_render = q < 11
        k = min(q, 1.0)
        for o, M, role, i in P:
            T = Matrix.Identity(4)
            if role in ('rim', 'point', 'gem') and i >= 0:
                u = smooth(clamp((k - .08) / .42))
                T = Matrix.Diagonal((.46 + .54 * u, .46 + .54 * u, 1, 1)) if role == 'rim' else T
            if role in ('hour', 'lit'):
                u = smooth(clamp((k - .18 - .016 * i) / .44))
                o.hide_render = u < .06
                a = TAU * (i + .5) / 12
                T = Matrix.Translation((-math.cos(a) * R * .44 * (1 - u), -math.sin(a) * R * .44 * (1 - u), -3.0 * (1 - u) + 7 * math.sin(math.pi * u))) @ Matrix.Rotation(-.9 * (1 - u), 4, 'Z')
            if role == 'point' or (role == 'gem' and i):
                u = smooth(clamp((k - .55 - .012 * i) / .28))
                a = TAU * i / 12 + TAU / 24
                T = Matrix.Translation((-math.cos(a) * 24 * (1 - u), -math.sin(a) * 24 * (1 - u), -4 * (1 - u)))
                o.hide_render = u < .03
            if role == 'hand' or (role == 'gem' and not i):
                u = smooth(clamp((k - .50) / .40))
                T = Matrix.Translation((0, 0, 7)) @ Matrix.Rotation(-1.45 * (1 - u), 4, 'Y') @ Matrix.Scale(max(u, .02), 4) @ Matrix.Translation((0, 0, -7))
                o.hide_render = u < .05
            if role == 'hub':
                u = smooth(clamp(k / .22))
                T = Matrix.Scale(max(u, .02), 4)
            o.matrix_world = T @ M
            o.color = (1, 1, 1, (1.9 if role == 'lit' else 1.2 if role == 'gem' else 0) if q == 10 else 0 if q == 11 else (.06 if role == 'lit' else .5 if role == 'gem' else 0))
        if q == 11:
            lamp.data.energy, fill.data.energy = 1.6e5, 5.0
    ts, im = S.run(list(V.UNFOLD) + [10, 11], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the hoops on the ray
def hoop(quick):
    """a ring of gold with eight flames, across the line of flight; step + 0 its far half, + 100 the near one"""
    import solaroculus as V
    px = S.scene(*V.HOOPBOX, quick, samples=34, bounces=4, px=1.5)
    noon(1.05)
    gold, pale, ruby = au(), S.steel('pale', (1.0, .76, .38), .26, .4, scale=.09, bump=.3), S.gem('ruby', hexc('ff2a10'), hexc('ff8a30'), 1.7, .03, .55, lines=1.2)
    P = [S.obj('t0', _torus(60, 3.4, 96, 14), gold, smooth=True), S.obj('t1', _torus(54.4, 1.2, 96, 8), pale, smooth=True), S.obj('t2', _torus(64.6, 1.0, 96, 8), pale, smooth=True)]
    for i in range(8):
        a = TAU * i / 8
        c = S.crystal(f'f{i}', 19, 4.6, gold, 4, .28, 4, .8, .4)
        c.matrix_world = Matrix.Translation((math.cos(a) * 62, math.sin(a) * 62, 0)) @ Vector((math.cos(a), math.sin(a), 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        g = S.crystal(f'g{i}', 6, 4.2, ruby, 6, .3, 6, 1, .2)
        g.matrix_world = Matrix.Translation((math.cos(a) * 60, math.sin(a) * 60, 1.8))
        g2 = S.crystal(f'h{i}', 6, 4.2, ruby, 6, .3, 6, 1, .2)
        g2.matrix_world = Matrix.Translation((math.cos(a) * 60, math.sin(a) * 60, -1.8)) @ Matrix.Rotation(math.pi, 4, 'X')
        P += [c, g, g2]
        for j in (1, 2, 3):
            b = a + TAU / 8 * j / 4
            P.append(ball(f'b{i}{j}', (math.cos(b) * 60, math.sin(b) * 60, 0), 4.3 if j == 2 else 3.9, pale if j == 2 else gold, (1, 1, 1), 2))
    base = [(o, o.matrix_world.copy()) for o in P]
    # its axis lies along the flight (x) and is turned a little towards the viewer
    A = Matrix.Rotation(-math.asin(V.SKEW), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    cam = bpy.context.scene.camera.data

    def update(q):
        k, i = divmod(int(q), 100)
        cam.clip_start, cam.clip_end = (.1, 2000) if k else (2000, 6000)
        for o, M in base:
            o.matrix_world = A @ Matrix.Rotation(TAU / 8 * i / V.SPINS, 4, 'Z') @ M
            o.color = (1, 1, 1, .6)
    ts, im = S.run([i + k * 100 for k in (0, 1) for i in range(V.SPINS)], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the furrow
def cut_floor():
    """the dark slate of the hall, burnt round the cut; k = (how burnt, melt, how much of it there is)"""
    m = B.Mat('cut')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .06, 'Detail': 10.0, 'Roughness': .70}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .5, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3)), edge), [(.26, hexc('10131f')), (.50, hexc('343a54')), (.70, hexc('6c7490')), (.94, hexc('b8bccc'))])
    col = mix(m, k.outputs[0], col, hexc('0a0605'))
    oi = m.n('ShaderNodeObjectInfo')
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .4)), 'Strength': .8, 'Distance': 2.0})
    c = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .045, 'Detail': 6.0, 'Roughness': .62, 'Distortion': 1.0}).outputs[0]
    e = m.math('MULTIPLY', m.math('MULTIPLY', k.outputs[1], m.math('ADD', .35, m.math('MULTIPLY', m.math('POWER', c, 2.0), 5.5))), oi.outputs['Alpha'])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .7, 'Specular IOR Level': .4, 'Normal': bp.outputs[0], 'Emission Color': m.ramp(c, [(.28, hexc('b81c04')), (.48, hexc('ff6a10')), (.66, hexc('ffc040')), (.85, hexc('fff4c8'))]), 'Emission Strength': e})
    x = m.n('ShaderNodeMixShader', {0: k.outputs[2]})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1])
    m.t.links.new(b.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


def furrow(quick):
    """0 the broken stone; 1 only what glows in it"""
    import solaroculus as V
    W, H, ox, oy = V.CUTBOX
    px = S.scene(*V.CUTBOX, quick, tilt=math.asin(FL), samples=34, bounces=3, px=1.25)
    noon(.85)
    st = .8
    X, Y = np.meshgrid(np.arange(-ox, W - ox, st, dtype=np.float32), np.arange(-oy, H - oy, st, dtype=np.float32))
    y0, hw = V.course(X)
    r1, r2, c = tex('ridge', X / 90, Y / 50, 3), tex('fine', X / 60, Y / 34, 4), tex('cloud', X / 60, Y / 34, 8)
    d = hw * (.92 + .34 * r2) + 2.4 * (c - .5) - np.abs(Y - y0)                                 # > 0 in the cut, picture px
    G = np.random.default_rng(5)
    n = 300
    P = np.stack([G.uniform(-ox, W - ox, n), G.uniform(-oy, H - oy, n)], 1)
    best, sec, who = np.full(X.shape, 1e9), np.full(X.shape, 1e9), np.zeros(X.shape, int)
    for i, (a, b) in enumerate(P):
        q = np.hypot(X - a, (Y - b) / FL)
        m = q < best
        sec = np.where(m, best, np.minimum(sec, q))
        best, who = np.where(m, q, best), np.where(m, i, who)
    crack = np.exp(-((sec - best) / 2.0) ** 2)
    off, tx, ty = G.uniform(-1, 1, n)[who], G.uniform(-.16, .16, n)[who], G.uniform(.04, .22, n)[who]
    near = np.exp(-np.maximum(-d, 0) / 9)
    ins = sstep(-1.0, 6.5, d)
    lift = off * 3.0 + tx * (X - P[who, 0]) + ty * np.abs(Y - P[who, 1]) / FL
    Z = -9 * ins + (4.5 * np.exp(-((d + 3.0) / 3.4) ** 2) + lift * near) * (1 - ins) - 3 * crack * near * (1 - ins) + 1.6 * (c - .5) + 1.0 * (r1 - .5)
    reach = sstep(0, 60, X)
    alpha = sstep(-15, -6, d + 9 * (c - .5) - 3 * crack) * sstep(4, 60, X)
    k = np.stack([np.clip(np.exp(-np.maximum(-d, 0) / 5) + .7 * crack * near, 0, 1), np.clip(ins * sstep(.5, 4, d) + .55 * crack * sstep(-11, -2, d) * (1 - ins), 0, 1) * reach, alpha], -1)
    o = field('cut', X, -Y / FL, Z * (.3 + .7 * reach), alpha > .01, cut_floor(), dict(k=k))

    def update(q):
        if q:
            dark()
        o.color = (1, 1, 1, 1.4 if q else 0)
    ts, im = S.run([0, 1], update, False)
    return ts, px, im


# ------------------------------------------------------------------ the moon that comes over the sun
def moon(quick):
    """its dark side: 0 in the light that comes back from the earth, 1 the thin bright limb with the sun behind it"""
    import solaroculus as V
    b = V.RM + 8
    px = S.scene(2 * b, 2 * b, b, b, quick, samples=48, bounces=2, px=1.25)
    S.sky(hexc('8a7ab0') * .030, hexc('5a4a80') * .020, hexc('30204a') * .03, 1.0)
    B.light('SUN', (-86, -44, 58), hexc('b0a0d8'), .50)
    lim = [B.light('SUN', (math.cos(a) * 60, 170, math.sin(a) * 60), hexc('ffd8a0'), 0) for a in np.linspace(0, TAU, 8, endpoint=False)]
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    o = rock_ball(quick)
    o.matrix_world = Matrix.Scale(V.RM, 4)
    m = bpy.data.materials['moon'].node_tree
    next(n for n in m.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0

    def update(q):
        if q:
            dark()
            for l in lim:
                l.hide_render = False
                l.data.energy = 2.2
    ts, im = S.run([0, 1], update, False)
    return ts, px, im


SCENES = {'solar-dial': dial, 'solar-hoop': hoop, 'solar-cut': furrow, 'solar-moon': moon}
