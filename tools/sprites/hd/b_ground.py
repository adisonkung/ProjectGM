"""Iron and stone: Garrick's gate hammer and the broken floor, Han's pillar staff and the mountain."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import solid as B
import studio as S
from kit import clamp, hexc, out3, prog, smooth

F = 1 / 30
T = lambda n, d=F: [(i + .5) * d for i in range(n)]
SINE = .34


def join(parts, name):
    """parts -> one empty that carries them"""
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    for p in parts:
        p.parent = e
    return e


def box(name, c, s, mat, bevel=1.0, taper=1.0, seg=2):
    """taper: size of the -z end against the +z end"""
    bm = bmesh.new()
    v = [bm.verts.new((c[0] + x * s[0] / 2 * (1 if z > 0 else taper), c[1] + y * s[1] / 2 * (1 if z > 0 else taper), c[2] + z * s[2] / 2)) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=bevel, seg=seg)


def turned(name, prof, mat, axis='X', sides=40, smooth_=True):
    """a turned (lathe) piece: prof = [(position along the axis, radius)]"""
    bm = bmesh.new()
    rows = []
    for p, r in prof:
        row = []
        for i in range(sides):
            a = i * math.tau / sides
            c, s = math.cos(a) * r, math.sin(a) * r
            row.append(bm.verts.new((p, c, s) if axis == 'X' else (c, s, p)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = S.obj(name, bm, mat, smooth=smooth_)
    if smooth_:
        m = o.modifiers.new('e', 'EDGE_SPLIT')
        m.split_angle = math.radians(35)
    return o


def helix(name, x0, x1, r, turns, thick, mat, phase=0.0, n=260):
    """a strand wound around the x axis"""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.bevel_depth, c.bevel_resolution = thick, 3
    sp = c.splines.new('POLY')
    sp.points.add(n - 1)
    for i, p in enumerate(sp.points):
        q = i / (n - 1)
        a = phase + q * turns * math.tau
        p.co = (x0 + (x1 - x0) * q, math.cos(a) * r, math.sin(a) * r, 1)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def ball(name, c, r, mat, squash=(1, 1, 1), sub=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * squash[0] + c[0], v.co.y * squash[1] + c[1], v.co.z * squash[2] + c[2]))
    return S.obj(name, bm, mat, smooth=True)


def gold():
    return S.steel('gold', (.95, .56, .16), .22, .35, scale=.10)


def hammer():
    """haft along +x from the grip, striking face toward -z, crest toward the viewer (-y)"""
    iron = S.steel('iron', hexc('2f3a52'), .30, .65, scale=.07, bump=.5)
    dark = S.steel('dark', hexc('141a2a'), .34, .5, scale=.09, bump=.5)
    au = gold()
    hide = S.stone('hide', hexc('1c0f0a'), hexc('4a2a1b'), hexc('8a5a3a'), .25, bump=.5)
    rune = S.light_mat('rune', hexc('3f97ff'))
    X = 158
    P = [box('core', (X, 0, 0), (46, 38, 62), dark, 2.0)]
    for s in (1, -1):                                                        # two flared heads, stepped
        P += [box(f'n{s}', (X, 0, s * 25), (50, 42, 9), au, 1.2), box(f'f{s}', (X, 0, s * 41), (62, 52, 24), iron, 3.0, 1.0 if s > 0 else 1.0), box(f'l{s}', (X, 0, s * 54), (68, 58, 7), dark, 1.6),
              box(f'k{s}', (X, 0, s * 33.5), (64, 54, 2.6), au, .6)]
        for i in range(5):                                                   # runes let into the flanks
            for y in (-26.6,):
                P.append(box(f'r{s}{i}', (X - 22 + i * 11, y, s * 41), (2.8, 1.4, 14 if i % 2 else 9), rune, 0))
        for x in (-27, 27):
            P.append(ball(f'v{s}{x}', (X + x, -27, s * 54), 2.6, au))
    # the crest: a sun-maned boss around a blue stone
    P.append(turned('boss', [(-19, 3), (-22, 16), (-24, 16.5), (-25, 13), (-24, 11.5), (-23, 11)], au, 'Z', 48))
    P[-1].rotation_euler = (math.pi / 2, 0, 0)
    P[-1].scale = (1, 1, -1)
    P[-1].location = (X, 0, 0)
    for i in range(14):
        a = i * math.tau / 14
        ln = 9 if i % 2 else 6.5
        c = S.crystal(f'm{i}', ln, 2.6, au, i, .3, 4, .9, .2)
        c.matrix_world = Matrix.Translation((X + math.cos(a) * 14, -23, math.sin(a) * 14)) @ Vector((math.cos(a), -.25, math.sin(a))).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        P.append(c)
    P.append(ball('stone', (X, -23, 0), 9, S.gem('sapphire', hexc('2f7dff'), hexc('5fb0ff'), 1.6, .04, .35, lines=0), (1, .7, 1), 2))
    P += [turned('haft', [(-2, 5.2), (0, 5.2), (128, 4.8), (132, 4.8)], hide), helix('wrap', 6, 84, 5.3, 15, 1.5, S.steel('w', hexc('2b6bd0'), .4, .4)), turned('pommel', [(-13, 1), (-12, 5), (-9, 8.4), (-5, 8.8), (-2, 6), (2, 6.4), (5, 6.4)], au),
          turned('collar', [(86, 5), (87, 7), (91, 7), (93, 5.6), (97, 7.6), (100, 7.6), (101, 5)], au), turned('neck', [(118, 5), (121, 9), (134, 11), (136, 11)], au), turned('cap', [(181, 10), (184, 10), (188, 6), (201, .5)], au)]
    for i in range(5):
        P.append(box(f'h{i}', (104 + i * 3.4, -5.2, 0), (1.0, 1.2, 5), rune, 0))
    return join(P, 'hammer'), rune


def room_steel(warm=False):
    if warm:
        S.sky(hexc('ffe9c4') * .9, hexc('8a5a24') * .45, hexc('0c0502'), 1.0, ((-2.3, .5, .12, .6, (7, 5.6, 3.6)), (-.6, .3, .2, .5, (3, 1.9, .9)), (1.4, .7, .3, .3, (2.6, 2, 1.4))))
    else:
        S.sky(hexc('cfe2ff') * .9, hexc('2c4f8c') * .45, hexc('02040a'), 1.0, ((-2.3, .5, .12, .6, (6.4, 6.8, 7.4)), (-.6, .3, .2, .5, (1.3, 2.2, 4.2)), (1.4, .7, .3, .3, (2, 2.2, 2.8))))


def setglow(objs, v):
    for o in objs:
        o.color = (1, 1, 1, v)


def garrick_hammer(quick):
    from garrick2 import DROP, FALL, HIT, PIV, pose
    px = S.scene(*FALL, quick)
    room_steel()
    h, rune = hammer()
    lit = [o for o in bpy.data.objects if o.type == 'MESH' and (rune in list(o.data.materials) or o.name == 'stone')]
    B.light('SUN', (-60, -80, 90), hexc('fff4e2'), 3.4)
    B.light('SUN', (80, 20, -60), hexc('4f94ff'), 1.6)

    def update(t):
        a = pose(t)
        k = .92 + .08 * smooth(clamp(t / .17))
        h.matrix_world = Matrix.Translation((PIV[0], 0, -PIV[1])) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(math.radians(-20), 4, 'X') @ Matrix.Rotation(math.radians(9), 4, 'Z') @ Matrix.Scale(k, 4)
        setglow(lit, 3.4 + 6 * math.exp(-abs(t - .17) * 16) + 5 * prog(t, DROP, HIT))
    ts, im = S.run(T(11, HIT / 11), update, quick)
    return ts, px, im


def hold_floor(z=0.0):
    """cuts away what is still under the floor"""
    o = B.mesh('floor', [(-3000, -3000, z), (3000, -3000, z), (3000, 3000, z), (-3000, 3000, z)], [(0, 1, 2, 3)])
    o.is_holdout = True
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    return o


def garrick_quake(quick):
    from garrick2 import QUAKE
    px = S.scene(*QUAKE, quick, tilt=True, bounces=3, samples=16)
    room_steel()
    hold_floor()
    rockm = S.stone('slab', hexc('131317'), hexc('3d3c42'), hexc('8f8a80'), .035, hexc('3f8fff'), .8)
    B.light('SUN', (-70, -70, 90), hexc('fff2dc'), 3.6)
    lamp = B.light('POINT', (0, -20, 26), hexc('6fb0ff'), 0, 14)
    rnd = random.Random(14)
    items = []
    for lane, k in ((-1, .82), (0, 1.12), (1, .82)):
        cy = -lane * 80 / SINE
        for ring, (n, r0) in enumerate(((5, 26), (7, 62))):
            for i in range(n):
                a = math.tau * (i + rnd.uniform(-.22, .22)) / n + ring
                r = r0 * k * rnd.uniform(.85, 1.15)
                rad = (33 if ring else 25) * k * rnd.uniform(.85, 1.2)
                o = S.plate(f'p{lane}{ring}{i}', rad, rnd.uniform(8, 13) * k, rockm, rnd.randrange(999))
                items.append((o, Vector((math.cos(a) * r * 1.05, cy + math.sin(a) * r * 1.25, 0)), a, rnd.uniform(.45, .85) * (1.25 if ring == 0 else .75), rnd.uniform(12, 26) * k * (1.25 if ring == 0 else .6), rnd.uniform(-.5, .5), abs(lane) * .035 + ring * .012))
        for i in range(9):
            a = rnd.uniform(0, math.tau)
            r = rnd.uniform(30, 92) * k
            o = S.rock(f'r{lane}{i}', rnd.uniform(3.5, 9), rockm, rnd.randrange(999), rnd.uniform(.6, .9))
            items.append((o, Vector((math.cos(a) * r, cy + math.sin(a) * r * 1.3, 0)), a, rnd.uniform(0, 3), rnd.uniform(1, 6), rnd.uniform(0, 3), abs(lane) * .035 + .03))

    def update(t):
        hit, sink = math.exp(-t * 6), smooth(prog(t, .52, .82))
        for o, p, a, tilt, rise, sp, lag in items:
            v = t - .010 - lag
            g = out3(clamp(v / .10)) + .55 * math.sin(math.pi * clamp(v / .24))
            z = -34 + (34 + rise) * g - 46 * sink
            # tilted away from the blow: the inner edge stands up
            m = Matrix.Translation((p.x, p.y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-tilt * min(1.25, g) * (1 - .3 * sink), 4, 'Y') @ Matrix.Rotation(sp - a, 4, 'Z')
            o.hide_render = v <= 0
            o.matrix_world = m
            o.color = (1, 1, 1, 7.0 * hit + 2.2 * (1 - sink))
        lamp.data.energy = 6e5 * hit + 9e4 * (1 - sink)
    ts, im = S.run(T(25), update, quick)
    return ts, px, im


def pillar_staff():
    """the staff along +x, its middle at x = 90"""
    red = B.Mat('lacquer')
    tc = red.n('ShaderNodeTexCoord')
    n = red.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': .05, 'Detail': 7.0}).outputs[0]
    p = red.n('ShaderNodeBsdfPrincipled', {'Base Color': red.ramp(n, [(.3, hexc('3d0604')), (.55, hexc('8e1409')), (.8, hexc('c43318'))]), 'Roughness': .22, 'Coat Weight': 1.0, 'Coat Roughness': .04, 'Specular IOR Level': .6})
    red = red.surface(p.outputs[0])
    au = gold()
    lit = S.light_mat('seam', hexc('ffb43c'))
    P = [turned('shaft', [(-2, 6.6), (0, 6.6), (180, 6.6), (182, 6.6)], red)]
    for ph in (0, math.pi):
        P.append(helix(f'coil{ph:.0f}', 10, 170, 7.0, 6, 1.35, au, ph))
    P.append(helix('vein', 10, 170, 6.75, 6, .7, lit, math.pi / 2))
    P.append(helix('vein2', 10, 170, 6.75, 6, .7, lit, -math.pi / 2))
    for s, x in ((-1, 0), (1, 180)):                                         # heavy caps, banded, with a crown of studs
        f = lambda d: x + s * d
        P.append(turned(f'cap{s}', [(f(-3), 7.2), (f(-2), 10.6), (f(2), 11.6), (f(3), 9.8), (f(6), 9.8), (f(7), 12.4), (f(12), 12.8), (f(13), 10.4), (f(16), 10.4), (f(17), 12.4), (f(22), 11.6), (f(25), 8), (f(26), 4)], au))
        for i in range(10):
            a = i * math.tau / 10
            P.append(ball(f's{s}{i}', (f(9.5), math.cos(a) * 12.4, math.sin(a) * 12.4), 1.9, au, sub=2))
    for x in (46, 90, 134):
        P.append(turned(f'b{x}', [(x - 7, 6.8), (x - 6, 9.0), (x - 4, 9.4), (x - 3, 8.2), (x + 3, 8.2), (x + 4, 9.4), (x + 6, 9.0), (x + 7, 6.8)], au))
    return join(P, 'staff'), [o for o in P if o.name.startswith('vein')]


def han_staff(quick):
    from han1 import HAND, HIT, SWING, SWINGBOX, pose
    px = S.scene(*SWINGBOX, quick)
    room_steel(True)
    st, lit = pillar_staff()
    B.light('SUN', (-60, -80, 90), hexc('fff0d4'), 3.6)
    B.light('SUN', (80, 20, -60), hexc('ff9a30'), 1.8)

    def update(t):
        g = smooth(clamp(t / .11))
        k = .42 + .58 * g
        st.matrix_world = Matrix.Translation((HAND[0], 0, -HAND[1])) @ Matrix.Rotation(pose(t), 4, 'Y') @ Matrix.Rotation(math.radians(7), 4, 'Z') @ Matrix.Rotation(t * 14, 4, 'X') @ Matrix.Diagonal((k, k * 1.35 * (.8 + .2 * g), k * 1.35 * (.8 + .2 * g), 1))
        setglow(lit, 3 + 9 * math.exp(-abs(t - .10) * 18) + 5 * prog(t, SWING, HIT))
    ts, im = S.run(T(11, HIT / 11), update, quick)
    return ts, px, im


def han_mountain(quick):
    from han1 import MOUNT
    px = S.scene(*MOUNT, quick, tilt=True, bounces=3, samples=16)
    room_steel(True)
    hold_floor()
    rockm = S.stone('crag', hexc('1c100a'), hexc('5b3f2b'), hexc('c49a6c'), .030, hexc('ff8a18'), 1.0)
    B.light('SUN', (-70, -80, 100), hexc('fff0d6'), 4.0)
    B.light('SUN', (90, -10, 30), hexc('ffb060'), .8)
    lamp = B.light('POINT', (0, -60, 18), hexc('ffa838'), 0, 16)
    rnd = random.Random(23)
    items = []
    spots = [(6, 40, 186, 42), (-30, 34, 132, 36), (42, 36, 148, 38), (-62, 14, 96, 32), (76, 12, 108, 33), (-94, 0, 60, 26), (106, -4, 68, 27), (-14, -8, 118, 34), (26, -14, 104, 32), (-46, -24, 72, 28), (56, -28, 78, 28), (4, -44, 58, 28),
             (-122, 14, 34, 20), (134, 12, 38, 20), (88, -40, 40, 20), (-80, -36, 36, 20), (-20, -58, 30, 18), (36, -60, 32, 18)]
    for i, (x, y, h, r) in enumerate(spots):
        h *= rnd.uniform(.92, 1.06)
        o = S.spire(f's{i}', h + 26, r, rockm, i + 3)
        items.append((o, Vector((x, y, -26)), h, math.atan2(x, 210) * .80 + rnd.uniform(-.04, .04), rnd.uniform(-.12, .04), .010 + math.hypot(x, y * .6) * .0006, rnd.uniform(0, 6)))
    for i in range(26):
        a = rnd.uniform(0, math.tau)
        r = rnd.uniform(70, 150)
        o = S.rock(f'r{i}', rnd.uniform(4, 11), rockm, i + 40, rnd.uniform(.6, .9))
        items.append((o, Vector((math.cos(a) * r, math.sin(a) * r * .8, rnd.uniform(-2, 3))), 14, rnd.uniform(0, 3), rnd.uniform(0, 3), .03 + rnd.uniform(0, .03), 0))

    def update(t):
        hit, sink = math.exp(-t * 6), prog(t, .44, .66) ** 1.8
        for o, p, h, lean, back, lag, sp in items:
            v = t - lag
            g = out3(clamp(v / .11)) + .07 * math.sin(math.pi * clamp(v / .22))
            z = p.z - (h + 8) * (1 - g) - (h + 16) * sink
            o.hide_render = v <= 0 or sink >= 1
            o.matrix_world = Matrix.Translation((p.x, p.y, z)) @ Matrix.Rotation(lean * (1 + .25 * sink), 4, 'Y') @ Matrix.Rotation(back, 4, 'X') @ Matrix.Rotation(sp, 4, 'Z')
            o.color = (1, 1, 1, 8 * hit + 2.0)
        lamp.data.energy = 9e5 * hit + 3e4
    ts, im = S.run(T(21), update, quick)
    return ts, px, im


SCENES = {'garrick-hammer': garrick_hammer, 'garrick-quake': garrick_quake, 'han-staff': han_staff, 'han-mountain': han_mountain}
