"""The healers' things: Elira's gold lantern and the white wings that shut like a shield, Lucien's chalice of black iron and his crown of thorns."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_ground import ball, box, gold, turned
from b_relics import flat, spline
from b_wings import feather_mesh, plume
from kit import clamp, curve, hexc

UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)


def ring(name, r, th, z, mat, n=80, axis='Z'):
    """a round bar bent to a circle about the z axis (or facing us: axis Y)"""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', th, 4
    spline(c, [(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, math.tau, n, False)])
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    o.matrix_world = Matrix.Translation((0, 0, z)) @ (Matrix.Rotation(math.pi / 2, 4, 'X') if axis == 'Y' else Matrix.Identity(4))
    return o


def cut_to(pts, rad, lo, hi):
    """a tube that is only there between lo and hi of its length: the rest folds up in its ends"""
    q = np.linspace(0, 1, len(pts))
    k = np.clip(q, lo, max(hi, lo + .01))
    return np.stack([np.interp(k, q, pts[:, i]) for i in range(3)], 1), np.where((q < lo) | (q > hi), .001, rad)


def carry(parts):
    """remembers where every part sits on its model, returns a setter"""
    bpy.context.view_layer.update()
    home = [(o, o.matrix_world.copy()) for o in parts]

    def put(m):
        for o, h in home:
            o.matrix_world = m @ h
    return put


# ------------------------------------------------------------------ Elira
def room_hearth():
    S.sky(hexc('fff3d2') * 1.0, hexc('8a6a3a') * .40, hexc('170b03'), 1.0, ((-2.3, .5, .14, .7, (9, 7.8, 5)), (-.7, .3, .10, .6, (5, 5.4, 6.4)), (1.35, .6, .3, .4, (4, 3, 1.8))))


def horn(name, tint=hexc('ff9a2a')):
    """thin amber pane, alight from the flame behind it"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .22, 'Detail': 6.0, 'Distortion': 1.4}).outputs[0]
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': np.asarray(tint) * .4, 'Roughness': .34, 'Coat Weight': .4, 'Coat Roughness': .12, 'Emission Color': m.ramp(n, [(.3, hexc('d8590a')), (.55, tint), (.8, hexc('ffe3a0'))]),
                                         'Emission Strength': m.math('MULTIPLY', oi, m.math('ADD', .35, n))})
    return m.surface(b.outputs[0])


def fire_mat():
    m = B.Mat('fire')
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', z, .8), m.math('MULTIPLY', fr, .5)), [(.05, hexc('fff6d6')), (.45, hexc('ffd062')), (.80, hexc('ff8a1c')), (1.0, hexc('c83a04'))])
    return m.surface(m.n('ShaderNodeEmission', {'Color': col, 'Strength': m.n('ShaderNodeObjectInfo').outputs['Alpha']}).outputs[0])


def shutter(au, glass, w, h):
    """one leaf: a frame, a sun pierced in its middle, lattice above and below. hinge along x = 0"""
    holes, c, R = [], (w / 2, 0), w * .40
    for i in range(8):                                                       # light between the rays
        a, b = (i + .14) * math.tau / 8, (i + .86) * math.tau / 8
        holes.append([(c[0] + math.cos(q) * R * .92, math.sin(q) * R * .92) for q in np.linspace(a, b, 6)] + [(c[0] + math.cos((a + b) / 2) * R * .46, math.sin((a + b) / 2) * R * .46)])
    for s in (-1, 1):
        z0, z1 = R + 1.4, h / 2 - 1.5
        for k in range(2):
            x0, x1 = 1.5 + k * (w / 2 - .9), 1.5 + k * (w / 2 - .9) + w / 2 - 2.2
            holes.append([(x0, s * z0), (x1, s * z0), (x1, s * z1), ((x0 + x1) / 2, s * (z1 + .1)), (x0, s * z1)])
    P = [flat('leaf', [[(0, -h / 2), (w, -h / 2), (w, h / 2), (0, h / 2)]] + holes, .35, .32, au, 3), flat('pane', [[(.8, -h / 2 + .8), (w - .8, -h / 2 + .8), (w - .8, h / 2 - .8), (.8, h / 2 - .8)]], .10, 0, glass)]
    P[1].location.y = .5
    P.append(ball('sun', (w / 2, -.7, 0), R * .36, au, (1, .5, 1), 2))
    P.append(ring('sunring', R * .98, .42, 0, au, 40, 'Y'))
    P[-1].matrix_world = Matrix.Translation((w / 2, -.5, 0)) @ P[-1].matrix_world
    P += [turned(f'pin{s}', [(s * h * .36 - 1.6, .2), (s * h * .36 - 1.4, 1.0), (s * h * .36 + 1.4, 1.0), (s * h * .36 + 1.6, .2)], au, 'Z', 12) for s in (-1, 1)]
    bpy.context.view_layer.update()
    return P, P[1]


def lantern_model():
    """hangs from the origin, 75 px to the drop below it; square, so its corners catch light one after the other"""
    au, dk = gold(), S.steel('hollow', (.30, .13, .03), .38, .5, scale=.12, bump=.4)
    glass = horn('horn')
    q4 = Matrix.Rotation(math.pi / 4, 4, 'Z')
    sq = lambda name, prof, mat: (lambda o: (setattr(o, 'matrix_world', q4), o)[1])(turned(name, prof, mat, 'Z', 4, False))
    k = math.sqrt(2)
    P = [ring('hang', 4.6, .95, -4.6, au, 40, 'Y'), turned('knob', [(-13.2, 1.2), (-12.4, 2.8), (-11, 3.3), (-9.6, 2.6), (-9.0, 1.0)], au, 'Z', 24)]
    prof = [(-12.6, 1.0), (-13.6, 1.8), (-15.0, 3.0), (-16.6, 5.6), (-18.4, 8.8), (-20.4, 11.4), (-22.6, 13.2), (-24.4, 14.6), (-25.8, 17.0), (-26.4, 18.6)]
    roof = sq('roof', [(z, r * k) for z, r in prof] + [(-27.4, 18.8 * k), (-28.0, 17.6 * k), (-28.0, 12 * k)], au)
    bev = roof.modifiers.new('b', 'BEVEL')
    bev.width, bev.segments = .5, 3
    P.append(roof)
    for i in range(4):                                                       # a rib down every corner of the dome, and a leaf in the middle of every side
        a = math.pi / 4 + i * math.pi / 2
        c, put_ = tube(f'rib{i}', au, 10, 4)
        put_([(math.cos(a) * r * k, -z, -math.sin(a) * r * k) for z, r in prof], [.7, .8, .9, 1.0, 1.1, 1.1, 1.1, 1.1, 1.0, .9])
        P += [c, ball(f'tip{i}', (math.cos(a) * 19.2 * k, math.sin(a) * 19.2 * k, -26.6), 1.7, au, sub=2), ball(f'top{i}', (math.cos(a) * 19.2 * k, math.sin(a) * 19.2 * k, -24.2), .9, au, sub=2)]
        n = Vector((math.cos(i * math.pi / 2), math.sin(i * math.pi / 2), 0))
        t = Vector((-n.y, n.x, 0))
        for j, (s, ln, w, z) in enumerate(((0, 9.5, 2.6, -25.6), (-1, 6.5, 2.0, -25.6), (1, 6.5, 2.0, -25.6), (-2, 4.0, 1.5, -25.8), (2, 4.0, 1.5, -25.8))):
            o = S.crystal(f'lf{i}{j}', ln, w, au, 5, .45, 4, .5, .2)
            o.matrix_world = Matrix.Translation(n * 15.2 + t * s * 4.6 + Vector((0, 0, z))) @ (Vector((0, 0, 1)) - n * .26 + t * s * .12).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .55, 1, 1))
            P.append(o)
    W, Z0, Z1 = 14.0, -29.6, -58.4                                           # half width of the cage, its top and its floor
    P += [sq('eave', [(-27.6, 15.0 * k), (-28.6, 15.8 * k), (-29.6, 15.2 * k), (-29.6, 11 * k)], au), sq('floor', [(-58.4, 11 * k), (-58.4, 15.6 * k), (-59.6, 16.4 * k), (-61.4, 16.4 * k), (-62.4, 14.0 * k), (-63.6, 9.6 * k), (-65.4, 5.4 * k), (-67, 2 * k)], au),
          turned('drop', [(-75.5, .1), (-74, 1.3), (-72, 2.5), (-70, 2.4), (-68.4, 1.2), (-67, 1.6)], au, 'Z', 24)]
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, y = math.cos(a) * W * k, math.sin(a) * W * k
        P.append(turned(f'post{i}', [(Z1, 1.5), (Z1 + 2, 1.9), (Z1 + 3, 1.2), (Z1 + 11, .95), (-44, 1.5), (Z0 - 11, .95), (Z0 - 3, 1.2), (Z0 - 2, 1.9), (Z0, 1.5)], au, 'Z', 16))
        P[-1].matrix_world = Matrix.Translation((x, y, 0))
    panes = []
    for a in (math.pi / 2, math.pi, math.pi * 1.5):                          # sides and back: leaves that stay shut
        for s in (0, 1):
            q, p = shutter(au, glass, W - 1, 28)
            m = Matrix.Translation((0, 0, -44)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((-W + .8, -W, 0)) @ (Matrix.Translation((2 * W - 1.6, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)) if s else Matrix.Identity(4))
            for o in q:
                o.matrix_world = m @ o.matrix_world
            P += q
            panes.append(p)
    P.append(box('hearth', (0, 0, -57.4), (24, 24, 2), dk, .4))
    P.append(turned('lampbowl', [(-56.6, 3), (-55.6, 5.2), (-53.4, 6.2), (-52.6, 5.6), (-53.4, 4.6)], au, 'Z', 28))
    doors = []
    for s in (-1, 1):
        q, p = shutter(au, glass, W - 1, 28)
        doors.append((s, carry(q)))
        panes.append(p)
        P += q
    flame = turned('flame', [(-53.4, .4), (-52.6, 2.6), (-50.6, 4.3), (-48.2, 4.6), (-45, 3.7), (-41.4, 2.2), (-38, .9), (-35.4, .05)], fire_mat(), 'Z', 28)
    return P, doors, flame, panes, W


def lantern(quick):
    import elira1 as V
    px = S.scene(*V.BOX, quick, samples=24, bounces=5)
    room_hearth()
    B.light('SUN', (-60, -80, 90), hexc('fff4da'), 3.2)
    B.light('SUN', (90, -10, -10), hexc('9cd0ff'), .9)
    P, doors, flame, panes, W = lantern_model()
    body = carry(P)
    lamp = B.light('POINT', (0, 0, 0), hexc('ffb347'), 0, 5)
    spill = B.light('POINT', (0, 0, 0), hexc('ffc46a'), 0, 6)

    def update(t):
        sw, op, e, a = V.pose(max(t, 0))
        M = Matrix.Translation((0, 0, -V.TOP)) @ Matrix.Rotation(sw, 4, 'Y') @ Matrix.Rotation(.10 + .30 * math.cos(t * 4.4) * math.exp(-t * 1.8), 4, 'Z') @ Matrix.Scale(V.SIZE, 4)
        body(M)                                                               # the two front leaves are moved on their own afterwards
        for s, d in doors:
            hinge = Matrix.Translation((s * (W - .8), -W, -44)) @ Matrix.Rotation(s * op * 2.42, 4, 'Z')
            d(M @ hinge @ (Matrix.Identity(4) if s < 0 else Matrix.Scale(-1, 4, (1, 0, 0))))
        fl = 1 + .07 * math.sin(t * 41) + .05 * math.sin(t * 67)
        flame.matrix_world = M @ Matrix.Translation((0, 0, -53.4)) @ Matrix.Rotation(-sw * 1.6 + .05 * math.sin(t * 29), 4, 'Y') @ Matrix.Diagonal((1, 1, fl * (.75 + .25 * min(e, 1.4)), 1)) @ Matrix.Translation((0, 0, 53.4))
        flame.color = (1, 1, 1, 3.4 * e)
        flame.hide_render = e < .12
        for p in panes:
            p.color = (1, 1, 1, .95 * e)
        c = M @ Vector((0, 0, -46))
        lamp.location, lamp.data.energy = c, 4.2e4 * e
        c = M @ Vector((0, -W - 16, -46))
        spill.location, spill.data.energy = c, 1.2e4 * e * op
    ts, im = S.run(V.JOBS['elira-s1-lantern']['ts'], update, quick)
    return ts, px, im


def seal_model():
    """a small sun: ring, eight rays, an amber heart. radius 1 at the ring, faces us"""
    au = S.steel('sealgold', (1.0, .62, .19), .16, .30, scale=8.0, bump=.15, glow=hexc('ffcf6a'))
    P = [ring('r0', 1.0, .10, 0, au, 64, 'Y'), ring('r1', .64, .05, 0, au, 48, 'Y')]
    for i in range(16):
        ln, w = (.86, .15) if i % 4 == 0 else (.56, .12) if i % 2 == 0 else (.26, .06)
        o = S.crystal(f'ry{i}', ln, w, au, 3, .16, 4, .9, .01)
        a = i * math.tau / 16
        o.matrix_world = Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((0, 0, 1.06)) @ Matrix.Diagonal((1, .55, 1, 1))
        P.append(o)
    for i in range(8):
        o = S.crystal(f'in{i}', .30, .09, au, 5, .4, 4, .5, .008)
        o.matrix_world = Matrix.Rotation(i * math.tau / 8, 4, 'Y') @ Matrix.Translation((0, 0, .30)) @ Matrix.Diagonal((1, .55, 1, 1))
        P.append(o)
    P.append(flat('back', [[(math.cos(a), math.sin(a)) for a in np.linspace(0, math.tau, 48, False)]], .03, .02, S.steel('sealdark', (.45, .22, .05), .34, .4, scale=8.0, bump=.4)))
    P[-1].location.y = .10
    g = ball('heart', (0, -.10, 0), .27, S.gem('hearth', hexc('ffab3c'), hexc('ffe09a'), 1.6, .04, .3, lines=0), (1, .7, 1), 3)
    return P + [g], g


def wings(near):
    """the same feathers in two passes: what is still behind the ally, and what has come round in front"""
    def f(quick):
        import elira2 as V
        px = S.scene(*V.BOX, quick, samples=18, bounces=4)
        S.sky(hexc('fff7e6') * .85, hexc('6f93c8') * .42, hexc('0c1222'), 1.0, ((-2.2, .5, .14, .6, (4.2, 4.0, 3.6)), (1.2, .4, .3, .5, (1.8, 2.4, 3.4))))
        B.light('SUN', (-70, -80, 90), hexc('fffaf0'), 2.5)
        B.light('SUN', (60, -90, 10), hexc('cfe2ff'), .45)
        lamp = B.light('POINT', (0, 34, 60), hexc('ffd98a'), 0, 16)            # behind: light through the vanes
        glow = B.light('POINT', (0, -84, 44), hexc('ffe2a0'), 0, 10)
        from b_wings import holy_feather
        mat = holy_feather(hexc('ffe9b0'), ((.0, hexc('c07c22')), (.14, hexc('ffdc98')), (.36, hexc('efe6d8')), (.76, hexc('e8e9f2')), (.90, hexc('ffdf9e')), (1.0, hexc('cf8c2a'))))
        protos = [feather_mesh(f'f{i}', mat, i, 1.0) for i in range(5)]
        for p in protos:
            p.hide_render = True
        O = {s: [bpy.data.objects.new(f'w{s}{i}', protos[(i * 3 + (s > 0)) % 5].data) for i in range(len(V.PLAN))] for s in (-1, 1)}
        for s in O:
            for o in O[s]:
                bpy.context.collection.objects.link(o)
        P, heart = seal_model()
        seal = carry(P)

        def update(t):
            pulse = math.exp(-((t - V.SHUT) / .05) ** 2)
            for s in (-1, 1):
                for i, (o, (row, x, y, an, ln, k, al, q)) in enumerate(zip(O[s], V.feathers(t))):
                    d = 5 * (row if row else 0) + .35 * (i % 11)
                    bulge = 30 * math.sqrt(max(0, 1 - (min(x, 46) / 48) ** 2))
                    dep = (-14 + d) * (1 - k) + (14 + bulge + d) * k            # toward the viewer
                    a = math.radians(an)
                    D = (s * math.cos(a), .10 * (1 - k) + k * (.16 if row else .05), -math.sin(a))
                    face = (s * (-.12 * (1 - k) + k * min(x, 46) / 52), -1, .22)
                    plume(o, Vector((s * x, -dep, -y)), D, face, ln * 1.04, (1.25, 1.45, 1.8, 2.0)[row], .22 + .06 * row + .9 * pulse + .9 * q * (1 - q) * 4, al, 0)
                    if not o.hide_render:
                        o.hide_render = False
                        o.visible_camera = (k > .5) == near
            z = V.seal(t)
            for o in P:
                o.hide_render = z <= .02 or not near
                o.color = (1, 1, 1, .12 + 1.6 * pulse)
            heart.color = (1, 1, 1, 1.4 + 4 * pulse)
            r = 10.5 * (1.5 - .5 * z)
            seal(Matrix.Translation((0, -78, 44)) @ Matrix.Rotation(.22 * math.sin(t * 5), 4, 'Z') @ Matrix.Rotation(.5 * (1 - z) + t * .35, 4, 'Y') @ Matrix.Scale(max(r * min(1, z * 1.4), .01), 4))
            lamp.data.energy = 1.1e5 + 4e5 * math.exp(-(max(t, 0) / .08) ** 2)
            glow.data.energy = (1.6e4 * z + 1.1e5 * pulse) * (1 if near else 0)
        ts, im = S.run(V.JOBS['elira-s2-wings']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Lucien
def black_iron(name='blackiron', scale=.13):
    return S.steel(name, (.050, .040, .048), .27, .62, scale=scale, bump=.55, glow=hexc('ff2a3c'))


def grace():
    """what he pours: blood shot through with gold, thick and bright. returns the material and its clock"""
    m = B.Mat('grace')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    st = m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (1.0, 1.0, .24)})
    n = m.n('ShaderNodeTexNoise', {'Vector': st.outputs[0], 'Scale': .30, 'Detail': 5.0, 'Distortion': 1.8}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    k = m.math('ADD', n, m.math('MULTIPLY', fr, -.16))
    col = m.ramp(k, [(.34, hexc('7a0416')), (.46, hexc('e01c2c')), (.56, hexc('ff8a30')), (.68, hexc('ffd884')), (.80, hexc('fff4d8'))])
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .45, 'Distance': 1.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .06, 'Coat Weight': 1.0, 'Coat Roughness': .02, 'Specular IOR Level': .7, 'Normal': bp.outputs[0], 'Emission Color': col,
                                         'Emission Strength': m.math('MULTIPLY', oi, m.math('ADD', .25, m.math('MULTIPLY', m.math('POWER', k, 2.0), 3.4)))})
    return m.surface(b.outputs[0]), st.inputs['Location']


CUP = [(0, 17.0), (-.8, 18.2), (-1.8, 17.6), (-3.2, 17.3), (-9, 17.4), (-16, 15.8), (-21, 12.6), (-24.6, 7.8), (-27, 4.0), (-29.2, 2.7), (-31.6, 2.5), (-33.2, 3.4), (-34.4, 6.0), (-35.8, 6.6), (-37.2, 6.0), (-38.4, 3.4), (-41, 2.6), (-44.5, 3.2), (-47.4, 5.4), (-49.8, 9.6), (-51.4, 13.0), (-53, 14.2), (-54, 14.2), (-54, .5)]


def chalice_model():
    """its mouth at the origin, the foot 54 below"""
    ir, au = black_iron(), gold()
    inner = [(-22, .3), (-20.6, 7), (-17, 11.8), (-10, 15.4), (-3, 16.2), (0, 16.4)]
    P = [turned('cup', CUP[::-1] + inner[::-1], ir, 'Z', 72)]
    ruby = S.gem('ruby', hexc('c80a24'), hexc('ff3a4a'), 1.7, .04, .3, lines=0)
    for z, r, w in ((-1.0, 17.9, .75), (-12.8, 17.0, .55), (-35.8, 6.5, .55), (-52.8, 14.1, .7), (-29.6, 2.8, .5), (-39.6, 3.1, .5)):
        P.append(ring(f'band{z}', r, w, z, au))
    prof = sorted(CUP[1:-1])
    R = lambda z: float(np.interp(z, [p[0] for p in prof], [p[1] for p in prof]))
    for i in range(12):                                                      # gadroons rising from the stem to the band
        a = i * math.tau / 12
        c, put_ = tube(f'gad{i}', ir, 9, 5)
        zz = np.linspace(-26.4, -14.0, 9)
        put_([(math.cos(a) * (R(z) + .2), -z, -math.sin(a) * (R(z) + .2)) for z in zz], 2.9 * np.sin(np.linspace(.35, 2.75, 9)) ** .6 * np.linspace(.45, 1.15, 9))
        P.append(c)
    gems = []
    for i in range(8):                                                       # rubies in claws of gold between the bands
        a = (i + .5) * math.tau / 8
        n = Vector((math.cos(a), math.sin(a), 0))
        p = n * (R(-7) + .5) + Vector((0, 0, -7))
        g = ball(f'rb{i}', (0, 0, 0), 2.5, ruby, (1, 1, 1), 2)
        g.matrix_world = Matrix.Translation(p) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1.25, .6, 1))
        gems.append(g)
        b = ring(f'bz{i}', 2.9, .45, 0, au, 24)
        b.matrix_world = Matrix.Translation(p) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1.22, 1, 1))
        P.append(b)
    for k in range(2):                                                       # briars of gold climbing the stem
        c, put_ = tube(f'br{k}', au, 60, 4)
        q = np.linspace(0, 1, 60)
        a = k * math.pi + q * 9.0
        z = -51 + q * 27
        r = np.array([R(v) for v in z]) + .5
        put_(np.stack([np.cos(a) * r, -z, -np.sin(a) * r], 1), .62 * np.sin(np.pi * np.clip(q + .06, 0, 1)) + .16)
        P.append(c)
        for j in range(4, 58, 6):
            n = Vector((math.cos(a[j]), math.sin(a[j]), .5)).normalized()
            o = S.crystal(f'bt{k}{j}', 2.4, .5, au, j, .2, 4, .9, .05)
            o.matrix_world = Matrix.Translation((math.cos(a[j]) * r[j], math.sin(a[j]) * r[j], z[j])) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            P.append(o)
    return P + gems, gems


def chalice(quick):
    import lucien1 as V
    px = S.scene(*V.BOX, quick, samples=24, bounces=5)
    S.sky(hexc('ffe9d8') * .85, hexc('6a2a30') * .40, hexc('080204'), 1.0, ((-2.3, .5, .12, .7, (10, 8.6, 7.4)), (-.75, .3, .09, .6, (8, 4.4, 2.2)), (1.35, .6, .3, .4, (5, 1.6, 1.8))))
    B.light('SUN', (-60, -80, 90), hexc('fff0e2'), 3.2)
    B.light('SUN', (90, 10, -20), hexc('ff4a4a'), 1.6)
    P, gems = chalice_model()
    cup = carry(P)
    wine, clock = grace()
    top = flat('wine', [[(math.cos(a) * 16.2, math.sin(a) * 16.2) for a in np.linspace(0, math.tau, 48, False)]], .1, 0, wine)
    for o in P:
        o.color = (1, 1, 1, .015)
    dome = ball('dome', (0, 0, 0), 1, wine, (1, 1, 1), 4)
    rnd = random.Random(4)
    drops = [(ball(f'dr{i}', (0, 0, 0), 1, wine, (1, 1, 1), 2), rnd.uniform(-34, 34), rnd.uniform(-76, -34), rnd.uniform(.20, .74), rnd.uniform(1.0, 2.1), rnd.uniform(4, 26)) for i in range(26)]
    RUN = [(-1.0, -40, 1.15), (-.62, -26, .9), (-.30, -50, 1.25), (.12, -20, .95), (.45, -44, 1.3), (.78, -30, .85), (1.02, -54, 1.1)]
    N = 46
    stream = tube('stream', wine, N, 8)
    runs = [tube(f'run{k}', wine, 30, 6) for k in range(7)]
    lamp = B.light('POINT', (0, 0, 0), hexc('ff9a50'), 0, 6)
    head = B.light('POINT', (0, -20, 86), hexc('ffb060'), 0, 8)

    def update(t):
        x, y, an, a, flow, off, e = V.pose(t)
        lean = .26 + .10 * math.sin(t * 3)
        M = Matrix.Translation((x, 0, -y)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Rotation(an, 4, 'Y')
        cup(M @ Matrix.Rotation(.3 + t * .5, 4, 'Z'))
        clock.default_value = (0, 0, t * 26)
        lv = clamp(1 - .55 * flow)                                            # the wine stays level while the cup turns
        c = M @ Vector((0, 0, -3.0 - 5 * (1 - lv)))
        top.matrix_world = M @ Matrix.Translation((0, 0, -2.2 - 5 * (1 - lv)))
        top.color = (1, 1, 1, .30 * e)
        for g in gems:
            g.color = (1, 1, 1, .5 + .7 * e)
        lamp.location, lamp.data.energy = M @ Vector((0, 0, 5)), 1.6e4 * e
        o, put_ = stream
        o.hide_render = flow <= 0 or off >= 1
        if not o.hide_render:
            lip = M @ Vector((17.6, 0, .4))
            lx, ly, ld = lip.x, -lip.z, -lip.y
            p = curve([(lx - 5, ly - 1.2), (lx + .5, ly - .4), (lx + 7, ly + 6), (3, ly + 24), (0, -88), (0, -80)], N)
            q = np.linspace(0, 1, N)
            w = np.interp(q, [0, .10, .30, .75, 1], [2.6, 3.6, 2.9, 3.1, 5.6])
            w = w * (.86 + .22 * np.sin(q * 17 - t * 34) + .10 * np.sin(q * 41 - t * 57)) * (1 - .5 * off)
            put_(*cut_to(np.concatenate([p, np.interp(q, [0, .3, 1], [ld, ld * .6, 10])[:, None]], 1), w, off * .92, clamp(flow * 1.02) + .02))
            o.color = (1, 1, 1, 1.15 * e)
        c = flow * (1 - off)
        g0 = clamp((t - .16) / .06) * c
        dome.hide_render = g0 <= .03
        dome.matrix_world = Matrix.Translation((0, -13, 79)) @ Matrix.Rotation(.2 * math.sin(t * 23), 4, 'Y') @ Matrix.Diagonal((13.5 * g0 + .1, 11 * g0 + .1, (5.4 + .8 * math.sin(t * 31)) * g0 + .1, 1))
        dome.color = (1, 1, 1, 1.1 * e)
        for k, ((o, put_), (s, lo, wd)) in enumerate(zip(runs, RUN)):
            g = clamp((t - .17 - .02 * (k % 3)) / .15)
            o.hide_render = g <= .05 or c <= .02
            if o.hide_render:
                continue
            q = np.linspace(0, 1, 30)
            p = curve([(s * 4, -82), (s * 14, -80 + abs(s) * 3), (s * 21 + math.sin(k * 3.1) * 2, -66), (s * 25 + 3 * math.sin(k * 1.9), (lo - 60) / 2), (s * 24 + 4 * math.sin(k * 1.9 + .8), lo)], 30)
            w = np.interp(q, [0, .2, .55, .86, .95, 1], [3.6, 2.2, 1.1, .9, 1.7, .2]) * wd * (.82 + .30 * np.sin(q * 13 - t * 21 + k * 2)) * c
            put_(*cut_to(np.concatenate([p, (9 + 10 * np.sqrt(np.clip(1 - (p[:, 0] / 32) ** 2, 0, 1)))[:, None]], 1), w * np.clip((g + .02 - q) * 14, .15, 1), 0, g))
            o.color = (1, 1, 1, 1.0 * e)
        for o, dx, y0, b, r, dep in drops:                                    # and falls from him in drops
            s = t - b
            yy = y0 + 20 * s + 330 * s * s
            o.hide_render = not 0 < s < .42 or yy > -1
            o.matrix_world = Matrix.Translation((dx, -dep, -yy)) @ Matrix.Diagonal((r, r, r * (1.15 + 3.6 * max(s, 0)), 1))
            o.color = (1, 1, 1, 1.2 * e)
        head.data.energy = 2.4e4 * c * e
    ts, im = S.run(V.JOBS['lucien-s1-chalice']['ts'], update, quick)
    return ts, px, im


def thorns(near):
    def f(quick):
        import lucien1 as V
        px = S.scene(*V.CROWN, quick, tilt=True, samples=22, bounces=4, px=2)
        S.sky(hexc('ffe9dc') * .8, hexc('6a2028') * .42, hexc('080204'), 1.0, ((-2.3, .5, .12, .7, (9, 8, 7)), (-.7, .3, .10, .6, (6, 2.6, 2.2)), (1.35, .6, .3, .4, (5, 1.4, 1.6))))
        B.light('SUN', (-60, -70, 90), hexc('fff0e6'), 3.6)
        B.light('SUN', (70, 60, 20), hexc('ff3a48'), 1.6)
        bark = S.stone('briar', hexc('040203'), hexc('17090c'), hexc('6b4a4c'), .34, hexc('ff2a38'), .9)
        horn_ = S.steel('thorn', (.045, .018, .020), .20, .8, .35, scale=.5, bump=.3, glow=hexc('ff2230'))
        N = 60
        V_ = []
        for i, vine in enumerate(V.VINES):                                    # every vine in two halves, so each pass draws its own side
            for s in (-1, 1):
                V_.append((tube(f'v{i}{s}', bark, N, 6), vine, s))
        T_ = [(S.crystal(f't{i}', 1, .15, horn_, i, .12, 5, .95, .004), q) for i, q in enumerate(V.SPIKES)]
        lamp = B.light('POINT', (0, 0, 0), hexc('ff5a4a'), 0, 6)

        def update(t):
            y, R, a, gone, e = V.crown(t)
            zc = -y / UP
            for (o, put_), (ph, fr, wb, w), s in V_:
                o.visible_camera = (s > 0) == near
                th = (np.linspace(-.03, math.pi + .03, N)) * s
                r = R + 1.5 * wb * np.cos(fr * th + ph + t * 2)
                h = zc + 1.7 * wb * np.sin(fr * th + ph + t * 2)
                put_(np.stack([np.cos(th) * r, -h, np.sin(th) * r], 1), w * (1 + .16 * np.sin(th * 23 + ph)) * np.ones(N))
                o.color = (1, 1, 1, 2.6 * e)
            for o, (an, ln, up, k) in T_:
                an += t * .5
                n = Vector((math.cos(an), -math.sin(an), 0))
                d = (n + Vector((0, 0, up)) + Vector((-n.y, n.x, 0)) * k).normalized()
                o.visible_camera = (math.sin(an) > 0) == near
                o.matrix_world = Matrix.Translation(Vector((n.x * R, n.y * R, zc))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(ln, 4)
                o.color = (1, 1, 1, .03 + .28 * e)
            lamp.location, lamp.data.energy = (0, 0, zc), 9e3 * e
        ts, im = S.run(V.JOBS['lucien-s1-thorns']['ts'], update, quick)
        return ts, px, im
    return f


SCENES = {'elira-lantern': lantern, 'elira-wings-far': wings(False), 'elira-wings-near': wings(True), 'lucien-chalice': chalice, 'lucien-thorns-far': thorns(False), 'lucien-thorns-near': thorns(True)}
