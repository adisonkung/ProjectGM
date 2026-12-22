"""Living things: Mo Ye's black orchid, Lysa's laurel of beaten gold, and what grows for Sylvara: a crown of leaves in the air,
a ring of vines and wild roses on the ground, the small emerald arrows, loose leaves, petals and flowers."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_arms import leaf_mesh, tube
from b_beasts import mix
from b_ground import ball, gold, hold_floor, join
from b_thorn import leafy, living_arrow, room_green
from kit import clamp, hexc, out3, prog, smooth

UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)


# ------------------------------------------------------------------ petals: a skin of nu x nv points that can be reshaped every frame
class Petal:
    """u 0 root .. 1 tip, v -1 .. 1 across. Lies along +x, its face toward -y"""

    def __init__(self, name, mat, nu=34, nv=17, thick=.5):
        self.nu, self.nv = nu, nv
        self.U, self.V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]
        self.o = B.mesh(name, [(0, 0, i) for i in range(nu * nv)], F, mat, True)
        uv = self.o.data.uv_layers.new(name='u')
        ix = np.empty(len(self.o.data.loops), np.int32)
        self.o.data.loops.foreach_get('vertex_index', ix)
        uv.data.foreach_set('uv', np.stack([self.U.ravel()[ix], self.V.ravel()[ix]], 1).astype(np.float32).ravel())
        if thick:
            m = self.o.modifiers.new('s', 'SOLIDIFY')
            m.thickness, m.offset = thick, 0

    def shape(self, ln, w, tip=.6, curl=0.0, cup=0.0, side=0.0, frill=0.0, seed=0.0, hook=0.0):
        """curl: bends back over its length · cup: edges toward the viewer · side: sickle in its own plane · frill: waves of the hem"""
        U, V = self.U, self.V
        prof = w * np.clip(U / tip, 0, 1) ** .62 * np.clip((1 - U) / (1 - tip), 0, 1) ** .52
        wave = np.sin(U * 17 + seed * 5 + V * 1.3) + .6 * np.sin(U * 31 + seed * 9)
        z = V * prof * (1 + .10 * frill * wave)
        x = U * ln
        y = -cup * w * (V ** 2 - .3) * np.sin(np.pi * np.clip(U, 0, 1)) + curl * ln * U ** 2 + hook * ln * np.clip(U - .72, 0, 1) ** 2 * 6
        y = y - frill * w * .34 * np.abs(V) ** 3 * wave * np.clip(U * 3, 0, 1) - .05 * w * np.exp(-(V / .10) ** 2) * (1 - U)
        z = z + side * ln * U ** 2
        self.o.data.vertices.foreach_set('co', np.stack([x, y, z], -1).astype(np.float32).ravel())
        self.o.data.update()


def velvet(name, deep, flesh, vein, glow, sheen, throat=None):
    """petal flesh: nearly black in the folds, veins that carry light, a hem the light comes through.
    object colour: red = how much of it is left (it burns away), alpha = light"""
    m = B.Mat(name)
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    A = m.math('ABSOLUTE', V)
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 2.2), 1: m.math('MULTIPLY', V, .9), 2: 0.0}).outputs[0], 'Scale': 3.0, 'Detail': 5.0, 'Distortion': .6}).outputs[0]
    # veins fan out from the root
    f = m.math('ADD', m.math('MULTIPLY', V, 9.0), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), 2.6))
    vn = m.math('POWER', m.math('ABSOLUTE', m.math('COSINE', m.math('MULTIPLY', f, 1.9))), 26.0)
    vn = m.math('MULTIPLY', vn, m.math('SUBTRACT', 1.0, m.math('POWER', U, 2.0)))
    mid = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', A, 7.0), 1.0)), 2.0)
    hem = m.math('POWER', A, 7.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .75), m.math('MULTIPLY', n, .35)), [(.10, deep), (.62, flesh), (1.0, np.minimum(np.asarray(flesh) * 1.7, 1))])
    if throat is not None:
        col = mix(m, m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', U, 2.4)), 0.0), col, throat)
    col = mix(m, m.math('MULTIPLY', vn, .8), col, vein)
    oi = m.n('ShaderNodeObjectInfo')
    left = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    burn = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: U, 1: m.math('MULTIPLY', V, .5), 2: m.math('MULTIPLY', oi.outputs['Random'], 40.0)}).outputs[0], 'Scale': 5.0, 'Detail': 7.0, 'Roughness': .62}).outputs[0]
    k = m.math('SUBTRACT', m.math('MULTIPLY', left, 1.24), m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', burn, .5), 1.5), .62))   # > 0 still there
    here = m.math('GREATER_THAN', k, 0.0)
    ember = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('MAXIMUM', k, 0.0), 11.0), 1.0)), m.math('LESS_THAN', left, .995))
    e = m.math('ADD', m.math('MULTIPLY', m.math('ADD', m.math('ADD', m.math('MULTIPLY', vn, .38), m.math('MULTIPLY', hem, .55)), m.math('MULTIPLY', mid, .30)), oi.outputs['Alpha']), m.math('MULTIPLY', ember, 5.0))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', vn, -.5), n), 'Strength': .5, 'Distance': 1.2})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .42, 'Specular IOR Level': .5, 'Sheen Weight': .30, 'Sheen Roughness': .35, 'Sheen Tint': sheen, 'Coat Weight': .35, 'Coat Roughness': .18, 'Normal': bp.outputs[0],
                                         'Emission Color': glow, 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': mix(m, m.math('MINIMUM', m.math('ADD', hem, .2), 1.0), col, sheen), 'Normal': bp.outputs[0]})
    mx = m.n('ShaderNodeMixShader', {0: .34})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    fin = m.n('ShaderNodeMixShader')
    m.t.links.new(here, fin.inputs[0])
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def orient(root, a, tilt, roll=0.0):
    """petal frame for a flower that looks at us: a = canvas angle, tilt 0 = flat in the picture .. pi/2 = pointing at us"""
    d = Vector((math.cos(a) * math.cos(tilt), -math.sin(tilt), -math.sin(a) * math.cos(tilt)))
    y = Vector((math.cos(a) * math.sin(tilt), math.cos(tilt), -math.sin(a) * math.sin(tilt)))     # its back
    z = d.cross(y)
    return Matrix.Translation(root) @ Matrix((d, y, z)).transposed().to_4x4() @ Matrix.Rotation(roll, 4, 'X')


def room_blood():
    S.sky(hexc('ffd9de') * .9, hexc('5a1020') * .5, hexc('050103'), 1.0, ((-2.3, .5, .14, .6, (7, 6, 6.2)), (-.7, .3, .12, .6, (5, 1.6, 2.2)), (1.35, .6, .3, .4, (4.4, 1.2, 1.8))))


def orchid(quick):
    import moye1 as V
    px = S.scene(*V.BOX, quick, samples=24, bounces=5)
    room_blood()
    B.light('SUN', (-60, -80, 80), hexc('fff0ee'), 3.4)
    B.light('SUN', (60, 70, 50), hexc('ff3a5a'), 5.0)                         # from behind: the hems light up
    heart = B.light('POINT', (0, -22, 0), hexc('ff5a7a'), 0, 6)
    dark = velvet('dark', hexc('060103'), hexc('3c0414'), hexc('a80f34'), hexc('ff1f4c'), hexc('ff3a60'))
    lipm = velvet('lip', hexc('3c0312'), hexc('c00c38'), hexc('ff9ab4'), hexc('ff3f6c'), hexc('ff8aa4'), hexc('ffcf90'))
    G = []
    # sepals behind, two broad petals, the lip in three lobes: angle, length, width, tip, start, tilt when open, curl, cup, side, frill, depth, material
    for i, (a, side) in enumerate(((-math.pi / 2, .05), (.62, -.10), (math.pi - .62, .10))):
        G.append((Petal(f's{i}', dark), a, 66, 15, .52, .08 * i, .10, .16, .5, side, .10, 4, 1.0))
    for i, (a, side) in enumerate(((-.36, .10), (math.pi + .36, -.10))):
        G.append((Petal(f'p{i}', dark, 44, 25), a, 63, 29, .56, .24, .24, .20, .45, side, .85, 0, 1.15))
    for i, (a, ln, w, t0, fr) in enumerate(((math.pi / 2 + .75, 27, 11, .50, .5), (math.pi / 2 - .75, 27, 11, .50, .5), (math.pi / 2, 40, 19, .42, 1.5))):
        G.append((Petal(f'l{i}', lipm, 40, 23), a, ln, w, .64, t0, .62, .42 if i == 2 else .25, .9, 0, fr, -7, 1.25))
    column = ball('col', (0, -9, 1), 4.6, lipm, (1, 1.4, 1.1), 3)
    column.data.uv_layers.new(name='u')
    lit = ball('lit', (0, -13, 2.4), 2.4, S.light_mat('polli', hexc('ffe0a0')), sub=2)
    rnd = random.Random(6)
    fall = []
    for i in range(24):
        p = Petal(f'fl{i}', lipm if i % 3 == 0 else dark, 18, 9, .35)
        s = rnd.uniform(11, 21)
        p.shape(s, s * .34, .58, rnd.uniform(-.35, .35), rnd.uniform(.3, 1.0), 0, .5, i)
        p.o.data.transform(Matrix.Translation((-s / 2, 0, 0)))
        fall.append((p.o, rnd.choice((-1, 1)), rnd.uniform(-48, 48), rnd.uniform(30, 130), rnd.uniform(-60, 50), [rnd.uniform(0, 6) for _ in range(3)], [rnd.uniform(-7, 7) for _ in range(3)], rnd.uniform(.32, .52), rnd.uniform(0, .12)))
    dx, dy = V.SLASH
    n = Vector((-dy, 0, -dx)).normalized()                                    # across the cut, in the picture (canvas (-dy, dx) -> z up)
    along = Vector((dx, 0, -dy)).normalized()
    halves = []

    def flower(u, t):
        for p, a, ln, w, tip, t0, tilt, curl, cup, side, fr, dep, li in G:
            k = clamp((u - t0) / .52)
            g = out3(k) + .05 * math.sin(math.pi * clamp(k * 1.05))
            sway = .035 * math.sin(t * 8 + a)
            sz = .22 + .78 * out3(clamp((u - t0) / .45))
            p.shape(ln * sz, w * sz * (.45 + .55 * g), tip, curl * g - .30 * (1 - g), cup * (1 + 1.6 * (1 - g)), side, fr * g, a)
            p.o.matrix_world = orient((math.cos(a) * 2, dep, -math.sin(a) * 2), a + sway, tilt + (1.42 - tilt) * (1 - g))
            p.o.hide_render = k <= 0
            p.o.color = (1, 1, 1, li * (.45 + 1.1 * V.glow(t)))

    def cut_open():
        """the open flower, halved where the blade went through"""
        flower(1.0, V.CUT)
        bpy.context.view_layer.update()
        for sg in (-1, 1):
            e = bpy.data.objects.new(f'half{sg}', None)
            bpy.context.collection.objects.link(e)
            for p, *_ in G:
                bm = bmesh.new()
                bm.from_mesh(p.o.data)
                bm.transform(p.o.matrix_world)
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=n * -sg, clear_outer=True)
                if len(bm.faces):
                    o = S.obj('h', bm, p.o.data.materials[0], smooth=True)
                    m = o.modifiers.new('s', 'SOLIDIFY')
                    m.thickness, m.offset = .5, 0
                    o.parent = e
                else:
                    bm.free()
            halves.append((e, sg))

    def update(t):
        u, cut = V.opened(t), t - V.CUT
        if cut >= 0 and not halves:
            cut_open()
        for p, *_ in G:
            p.o.hide_render = True
        if cut < 0:
            flower(u, t)
        k = smooth(clamp((u - .45) / .3)) * (cut < .02)
        for o, e in ((column, .8), (lit, 2.0 + 3 * V.glow(t))):
            o.matrix_world = Matrix.Scale(max(k, .01), 4)
            o.hide_render = k <= .02
            o.color = (1, 1, 1, e)
        for e, sg in halves:
            z = out3(clamp(cut / .22))
            e.matrix_world = Matrix.Translation(n * sg * (2.5 + 13 * z + 30 * cut) + along * sg * (6 * z) + Vector((0, 0, -(70 * cut * cut if sg < 0 else 18 * cut * cut)))) \
                @ Euler((sg * (.30 * z + .8 * cut), sg * (.10 * z + .45 * cut), sg * (.25 * z + .5 * cut))).to_matrix().to_4x4()
            for o in e.children:
                o.hide_render = V.left(t) <= .02
                o.color = (V.left(t), 1, 1, .7 + 2.6 * math.exp(-cut * 11))
        for o, sg, off, v, vy, ph, w, lf, b in fall:
            q = (cut - b) / lf
            o.hide_render = not 0 < q < 1
            if 0 < q < 1:
                T = q * lf
                p = along * off + n * sg * (8 + v * T) + Vector((10 * math.sin(ph[0] + T * 7), -20 - 40 * T, -vy * T - 170 * T * T))
                o.matrix_world = Matrix.Translation(p) @ Euler([ph[i] + w[i] * T for i in range(3)]).to_matrix().to_4x4() @ Matrix.Scale(min(1, .4 + q * 6), 4)
                o.color = (1 - smooth(clamp((q - .55) / .42)), 1, 1, 1.0)
        heart.data.energy = 2.6e4 * V.glow(t) * (cut < .1) + 5e3 * u
    ts, im = S.run(V.JOBS['moye-s1-orchid']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Lysa
def gold_leaf():
    """beaten gold: polished ribs, darker hollows, a breath of green light along the midrib. object colour alpha = light"""
    m = B.Mat('goldleaf')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    A = m.math('ABSOLUTE', V)
    side = m.math('SINE', m.math('MULTIPLY', m.math('SUBTRACT', U, m.math('MULTIPLY', A, .20)), 52.0))
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .7, 'Detail': 5.0}).outputs[0]
    mid = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', A, 8.0), 1.0)), 1.5)
    k = m.math('ADD', m.math('ADD', .45, m.math('MULTIPLY', side, .18)), m.math('ADD', m.math('MULTIPLY', mid, .4), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .7)))
    col = m.ramp(k, [(.10, hexc('6a3506')), (.45, hexc('f0a42a')), (.90, hexc('fff0b4'))])
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', side, .35), m.math('ADD', mid, m.math('MULTIPLY', n, .4))), 'Strength': .55, 'Distance': .8})
    oi = m.n('ShaderNodeObjectInfo')
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': 1.0, 'Roughness': .24, 'Normal': bp.outputs[0], 'Emission Color': hexc('ffd98a'), 'Emission Strength': m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', mid, .8), m.math('POWER', A, 5.0)), oi.outputs['Alpha'])})
    return m.surface(b.outputs[0])


def room_chapel():
    S.sky(hexc('fff2cc') * 1.0, hexc('2f6a46') * .42, hexc('0a0602'), 1.0, ((-2.3, .5, .16, .7, (9, 8, 5.4)), (-.65, .3, .12, .6, (6, 5, 2.4)), (1.35, .6, .3, .4, (2.2, 5.4, 3.4))))


def bay(name, mat, ln, w, seed):
    p = Petal(name, mat, 20, 9, .5)
    p.shape(ln, w, .46, .16 + .06 * math.sin(seed), .55, .05 * math.cos(seed * 2), .16, seed)
    return p.o


def laurel(near):
    def f(quick):
        import lysa1 as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=22, bounces=4)
        room_chapel()
        B.light('SUN', (-60, -80, 80), hexc('fff6dc'), 3.4)
        B.light('SUN', (60, 60, 20), hexc('7dffb4'), 2.0)
        gl, au = gold_leaf(), gold()
        rnd = random.Random(9)
        L = []
        for i in range(34):
            a = i * math.tau / 34 + rnd.uniform(-.05, .05)
            L.append((bay(f'b{i}', gl, rnd.uniform(20, 26), rnd.uniform(4.6, 5.8), i), a, i % 2, rnd.uniform(-.16, .16), i % 6, V.FLY[i % len(V.FLY)]))
        berry = [(join([ball(f'bb{i}{j}', (math.cos(j * 2.1) * 2.0, math.sin(j * 2.1) * 2.0, 1.2 * j), 1.9, au, sub=2) for j in range(3)], f'by{i}'), i * math.tau / 11 + .1) for i in range(11)]
        band = [tube(f'band{k}', au, 60, 4) for k in range(3)]

        def update(t):
            h, r, spin, free, e = V.wreath(t)
            z = -h / UP
            for k, (o, put) in enumerate(band):                              # three wires plaited
                q = np.linspace(0, math.pi, 60) + (0 if near else math.pi)
                w = q * 9 - spin * 9 + k * math.tau / 3
                put([(math.cos(a) * (r + 1.5 * math.cos(b)), h - 1.5 * math.sin(b), math.sin(a) * (r + 1.5 * math.cos(b))) for a, b in zip(q, w)], [1.05] * 60)
                o.hide_render = free > .05 or r < 5
                # tube() takes canvas x, y, depth: height must not be foreshortened twice
                o.matrix_world = Matrix.Diagonal((1, 1, 1 / UP, 1))
            for o, a0, side, tl, st, fl in L:
                q = max(0, free - fl[6])
                a = a0 + spin
                s = out3(clamp((t - .012 * st) / .12)) * (1 - smooth(clamp(q / (.32 * fl[5]))))
                o.hide_render = (math.sin(a) > 0) != near or s < .03
                if o.hide_render:
                    continue
                d = Vector((-math.sin(a), -math.cos(a), 0))                    # along the ring
                out = Vector((math.cos(a), -math.sin(a), 0))
                d = (d + out * (.42 if side else -.10) + Vector((0, 0, .62 if side else -.26 + tl))).normalized()
                y = (-out + d * out.dot(d)).normalized()                      # back of the leaf looks into the ring
                p = out * r + Vector((0, 0, z))
                M = Matrix((d, y, d.cross(y))).transposed().to_4x4()
                if q > 0:
                    p += Vector((math.cos(fl[0]) * fl[1] * 1.6 * q, -math.sin(fl[0]) * 20 * q, -(fl[2] * q + 60 * q * q) / UP))
                    M = Euler((fl[3] * q * 1.3, fl[4] * q, 7 * q)).to_matrix().to_4x4() @ M
                o.matrix_world = Matrix.Translation(p) @ M @ Matrix.Scale(s, 4)
                o.color = (1, 1, 1, .10 + .55 * (e - 1))
            for o, a0 in berry:
                a = a0 + spin
                s = out3(clamp((t - .05) / .12)) * (1 - smooth(clamp(free / .10)))
                o.matrix_world = Matrix.Translation((math.cos(a) * (r + 3.4), -math.sin(a) * (r + 3.4), z - 1)) @ Matrix.Scale(max(s, .01), 4)
                for c in o.children:
                    c.hide_render = (math.sin(a) > 0) != near or s < .05
        ts, im = S.run(V.JOBS['lysa-s1-laurel']['ts'], update, quick)
        return ts, px, im
    return f


def staff_wreath(quick):
    import lysa1 as V
    px = S.scene(*V.STAFF, quick, samples=22, bounces=4)
    room_chapel()
    B.light('SUN', (-60, -80, 80), hexc('fff6dc'), 3.4)
    B.light('SUN', (60, 60, 20), hexc('7dffb4'), 2.0)
    gl = gold_leaf()
    L = [bay(f'b{i}', gl, 19, 5.4, i) for i in range(12)]
    core = S.crystal('core', 13, 5.2, S.gem('mint', hexc('2fe08c'), hexc('a8ffd0'), 1.6, .04, .4), 3, .3, 6, .6, .3, double=True)

    def update(t):
        u, after = clamp(t / .16), max(0, t - .16)
        out = 1 - smooth(prog(after, .06, .26))
        for i, o in enumerate(L):
            ring = i % 2
            a = i * math.tau / 12 + t * (2.6 if ring else -1.8)
            tilt = (1.25 - 1.05 * smooth(u)) * (1 if ring else .8) + (.5 if not ring else 0) * (1 - out)
            o.matrix_world = orient((math.cos(a) * (5 + 6 * u), -2 * ring, -math.sin(a) * (5 + 6 * u)), a + .55, tilt) @ Matrix.Scale(max(.01, (.35 + .65 * smooth(u)) * (1 + .35 * out3(clamp(after / .2))) * out), 4)
            o.color = (1, 1, 1, .15 + .9 * u)
        S.put(core, 0, 2, 6, (0, -1, .25), t * 6, max(.01, (.4 + .6 * u) * out), 1.0 + 2.6 * u)
    ts, im = S.run(V.JOBS['lysa-s1-staff']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Sylvara
def rose_petal():
    m = B.Mat('wildrose')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, A = uv.outputs[0], m.math('ABSOLUTE', uv.outputs[1])
    col = m.ramp(U, [(.0, hexc('e8b850')), (.26, hexc('ffeef0')), (.66, hexc('ffd3e2')), (1.0, hexc('ff86b4'))])
    vn = m.math('POWER', m.math('ABSOLUTE', m.math('COSINE', m.math('MULTIPLY', uv.outputs[1], 14.0))), 12.0)
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .45, 'Subsurface Weight': .35, 'Subsurface Radius': (1, .7, .7), 'Subsurface Scale': 1.5, 'Sheen Weight': .4,
                                         'Normal': m.n('ShaderNodeBump', {'Height': vn, 'Strength': .2, 'Distance': .4}).outputs[0], 'Emission Color': hexc('fff0dc'), 'Emission Strength': m.math('MULTIPLY', m.math('ADD', .25, m.math('POWER', A, 4.0)), oi)})
    return m.surface(b.outputs[0])


class WildRose:
    """five broad petals and a brush of gold; radius about 10"""

    def __init__(self, name, mat, eye, sub=None):
        self.p = [Petal(f'{name}p{i}', mat, 14, 9, .3) for i in range(5)]
        self.eye = [ball(f'{name}e', (0, -1.6, 0), 2.1, eye, (1, .6, 1), 2)] + [ball(f'{name}e{i}', (math.cos(i * 1.05) * 3.2, -2.6 - .5 * (i % 2), math.sin(i * 1.05) * 3.2), .55, eye, sub=1) for i in range(6)]
        self.k = None

    def open(self, k):
        if self.k != k:
            for i, p in enumerate(self.p):
                p.shape(10.6 * (.35 + .65 * k), 4.7 * (.35 + .65 * k), .74, .10 * k - .25 * (1 - k), .95, .05 * (-1) ** i, .5, i)
            self.k = k

    def place(self, M, s, k, glow, show=True):
        self.open(round(k, 2))
        for i, p in enumerate(self.p):
            p.o.hide_render = not show or s <= .02
            if show and s > .02:
                p.o.matrix_world = M @ Matrix.Scale(s, 4) @ orient((0, .5 * (i % 2), 0), i * math.tau / 5 + .3, .30 + 1.0 * (1 - k))
                p.o.color = (1, 1, 1, glow)
        for e in self.eye:
            e.hide_render = not show or s <= .02
            e.matrix_world = M @ Matrix.Scale(max(s * k, .01), 4)
            e.color = (1, 1, 1, .5 + glow)


FACE_UP = lambda up=.95: Matrix.Rotation(-up, 4, 'X')                         # turns a flower that looks at us toward the sky


def lights_green(k=1.0):
    B.light('SUN', (-60, -80, 90), hexc('fffbe6'), 3.6 * k)
    B.light('SUN', (70, 40, 10), hexc('9dff62'), 1.8 * k)


def crown(quick):
    """the opening in the air: runners plaited to a ring, leaves turning round it, a few roses. six equal parts, so a sixth of a turn is a loop"""
    import sylvarault as V
    px = S.scene(*V.CROWNBOX, quick, tilt=True, samples=18, bounces=4)
    room_green()
    lights_green()
    B.light('POINT', (0, 0, -30), hexc('b6ff8a'), 2.2e5, 40)
    lf, wood = leafy(), S.stone('runner', hexc('0a1c0a'), hexc('2f6a2c'), hexc('a8d46a'), .22, hexc('d6ff7a'), .8)
    pet, eye = rose_petal(), S.light_mat('stamen', hexc('ffd24a'))
    rnd = random.Random(17)
    proto = [leaf_mesh(f'lp{i}', 1, lf, .3 + .25 * i, i) for i in range(4)]
    for p in proto:
        p.hide_render = True
    RX_, RY_ = V.CRX, V.CRY / FL
    seg = []
    for _ in range(24):
        seg.append((rnd.uniform(0, math.tau / 6), rnd.uniform(.80, 1.18), rnd.uniform(-10, 9), rnd.uniform(28, 50), rnd.uniform(-.9, .9), rnd.uniform(-.7, .7), rnd.uniform(0, math.tau), rnd.choice((1, 1, 2)), rnd.random(), [rnd.uniform(-5, 5) for _ in range(3)], rnd.uniform(0, .12)))
    leaves = []
    for s in range(6):
        for i, q in enumerate(seg):
            o = bpy.data.objects.new(f'l{s}_{i}', proto[i % 4].data)
            bpy.context.collection.objects.link(o)
            leaves.append((o, s * math.tau / 6, q))
    vines = [tube(f'v{k}', wood, 180, 4) for k in range(4)]
    roses = [(WildRose(f'r{i}', pet, eye), i * math.tau / 12 + .13, (.92, .62)[i % 2], (-.10, .06)[i % 2]) for i in range(12)]

    def update(i):
        t, mode = V.CROWN_TS[int(i)]
        k = 1.0
        off = 0.0
        if mode == 'in':
            k = V.crown_in(t)
        elif mode == 'out':
            off = t
        t = .6 + t if mode == 'out' else t                                    # where the loop has got to when the field ends
        ph = t / V.LOOP * math.tau / 6
        shut = smooth(prog(off, .06, .42))
        r = k * (1 - .25 * shut)
        w = t / V.LOOP * math.tau
        for j, (o, put) in enumerate(vines):
            a = np.linspace(0, math.tau, 180)
            b = a * 12 + j * math.tau / 4 + w * 0
            rr = r * (1 + .045 * np.cos(b))
            put([(math.cos(p + ph) * RX_ * q, -5.5 * math.sin(c), math.sin(p + ph) * RY_ * q) for p, q, c in zip(a, rr, b)], [(2.6 if j < 2 else 1.7) * min(1, k * 1.2) * (1 - shut)] * 180)
            o.color = (1, 1, 1, .5)
            o.hide_render = shut > .95 or k < .06
        for o, base, (a0, rd, z, ln, e1, e2, p0, m, warm, tum, late) in leaves:
            g = out3(clamp((k * 1.35 - .3 * warm) / 1.0)) if mode == 'in' else 1
            q = max(0, off - late)
            s = ln * g * (1 - smooth(clamp((q - .12) / .30)))
            o.hide_render = s < 1
            if s < 1:
                continue
            a = a0 + base + ph
            sway = math.sin(w * m + p0)
            p = Vector((math.cos(a) * RX_ * rd * r, -math.sin(a) * RY_ * rd * r, z + 2.5 * sway))
            if q > 0:
                p += Vector((tum[0] * 14 * q, tum[1] * 10 * q, 20 * q - 260 * q * q))
            o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(-a - math.pi / 2 + e1, 4, 'Z') @ Euler((.5 + e2 + .30 * sway + tum[2] * q, -.35 + .22 * math.cos(w * m + p0) + tum[0] * q, 0)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
            o.color = (1, .10 + .75 * warm ** 3, 1, .55)
        for R, a0, s, dr in roses:
            a = a0 + ph
            M = Matrix.Translation((math.cos(a) * RX_ * (1 + dr) * r, -math.sin(a) * RY_ * (1 + dr) * r, 5)) @ FACE_UP(.55) @ Matrix.Rotation(a0 * 3, 4, 'Y')
            R.place(M, s * 1.25 * (1 - shut), clamp(k * 1.6 - .6), .35, k > .4)
    ts, im = S.run(range(len(V.CROWN_TS)), update, quick)
    return ts, px, im


def meadow(quick):
    """the ring on the ground: plaited runners, grass and ferns that sway, wild roses. first it grows, then it loops"""
    import sylvarault as V
    px = S.scene(*V.GROUND, quick, tilt=True, samples=18, bounces=4)
    room_green()
    hold_floor()
    lights_green()
    lf, wood = leafy(), S.stone('runner', hexc('0a1c0a'), hexc('2f6a2c'), hexc('a8d46a'), .22, hexc('d6ff7a'), .8)
    pet, eye = rose_petal(), S.light_mat('stamen', hexc('ffd24a'))
    rnd = random.Random(4)
    RX_, RY_ = V.RX, V.RY / FL
    grass = []
    for i in range(170):
        a = rnd.uniform(0, math.tau)
        p = Petal(f'g{i}', lf, 9, 3, 0)
        ln = rnd.uniform(15, 31) * (1 - .30 * clamp(math.sin(a)))
        p.shape(ln, rnd.uniform(1.5, 2.6), .35, rnd.uniform(.2, .7), .8, 0, 0, i)
        grass.append((p.o, a, rnd.uniform(.93, 1.10), rnd.uniform(-.35, .35), rnd.uniform(0, math.tau), rnd.uniform(0, .55), rnd.uniform(0, math.tau)))
    proto = [leaf_mesh(f'lp{i}', 1, lf, .3 + .25 * i, i) for i in range(4)]
    for p in proto:
        p.hide_render = True
    low = []
    for i in range(60):
        o = bpy.data.objects.new(f'w{i}', proto[i % 4].data)
        bpy.context.collection.objects.link(o)
        low.append((o, math.tau * (i + rnd.uniform(-.4, .4)) / 60, rnd.uniform(.92, 1.10), rnd.uniform(15, 24), rnd.uniform(-1.2, 1.2), rnd.uniform(.1, .6), rnd.uniform(0, math.tau), rnd.random()))
    vines = [tube(f'v{k}', wood, 240, 4) for k in range(3)]
    roses = [(WildRose(f'r{i}', pet, eye), math.tau * (i + rnd.uniform(-.28, .28)) / 14, rnd.uniform(.93, 1.08), rnd.uniform(.85, 1.25), rnd.uniform(.1, .7), rnd.uniform(0, 6)) for i in range(14)]

    def update(i):
        t, grow = V.GROUND_TS[int(i)]
        w = t / V.LOOP * math.tau
        for j, (o, put) in enumerate(vines):
            a = np.linspace(0, math.tau, 240)
            b = a * 11 + j * math.tau / 3
            put([(math.cos(p) * RX_ * (1 + .035 * math.cos(c)), -(3.2 + 3.0 * math.sin(c)), math.sin(p) * RY_ * (1 + .035 * math.cos(c))) for p, c in zip(a, b)],
                [2.5 * clamp((grow * 1.7 - abs(((p / math.tau * 2 + .5) % 1) - .5) * 1.2) * 4) + .01 for p in a])
            o.color = (1, 1, 1, .35)
        for o, a, r, tw, ph, late, yaw in grass:
            s = out3(clamp(grow * 1.6 - late))
            o.hide_render = s < .04
            if s >= .04:
                lean = .18 + .10 * math.sin(w + ph)
                o.matrix_world = Matrix.Translation((math.cos(a) * RX_ * r, -math.sin(a) * RY_ * r, -1)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-math.pi / 2 + lean + tw, 4, 'Y') @ Matrix.Scale(s, 4)
                o.color = (1, .12 + .3 * (late > .4), 1, .30)
        for o, a, r, ln, y, up, ph, warm in low:
            s = ln * out3(clamp(grow * 1.6 - .4 * warm))
            o.hide_render = s < 1
            o.matrix_world = Matrix.Translation((math.cos(a) * RX_ * r, -math.sin(a) * RY_ * r, 5)) @ Matrix.Rotation(-a + y, 4, 'Z') @ Matrix.Rotation(-up - .07 * math.sin(w + ph), 4, 'Y') @ Matrix.Translation((s * .4, 0, 0)) @ Matrix.Scale(max(s, .01), 4)
            o.color = (1, .10 + .6 * warm ** 3, 1, .40)
        for R, a, r, s, late, ph in roses:
            k = out3(clamp(grow * 1.9 - late - .2))
            M = Matrix.Translation((math.cos(a) * RX_ * r, -math.sin(a) * RY_ * r, 11 + 2 * math.sin(ph))) @ Matrix.Rotation(.10 * math.sin(w + ph), 4, 'Y') @ FACE_UP(.62) @ Matrix.Rotation(ph, 4, 'Y')
            R.place(M, s * min(1, k * 1.2), k, .30, k > .03)
    ts, im = S.run(range(len(V.GROUND_TS)), update, quick)
    return ts, px, im


def darts(which):
    """'fall' = the arrow point down, turning · 'stuck' = standing in the ground · 'loose' = the great one she shoots"""
    def f(quick):
        import sylvarault as V
        px = S.scene(*{'fall': V.DART, 'stuck': V.DART, 'loose': V.LOOSE}[which], quick, tilt=which == 'stuck', samples=26, bounces=5)
        room_green()
        lights_green(1.1)
        if which == 'stuck':
            hold_floor()
        e, head = living_arrow()
        if which == 'loose':
            base = Matrix.Rotation(V.AIM, 4, 'Y') @ Matrix.Diagonal((.74, .92, .92, 1))    # the way it flies, canvas angle AIM
        else:
            base = Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((.50, .72, .72, 1))
        head.color = (1, 1, 1, 2.6)
        for c in e.children:
            if c is not head:
                c.color = (c.color[0], c.color[1], c.color[2], .8)

        def update(i):
            up = 51 * .50 - 14 if which == 'stuck' else 51 * .50
            q = Matrix.Translation((0, 0, 0 if which == 'loose' else up))
            lean = Matrix.Rotation((.16, -.12, .05, -.05)[int(i) % 4], 4, 'Y') if which == 'stuck' else Matrix.Identity(4)
            e.matrix_world = lean @ q @ base @ Matrix.Rotation(i * .7, 4, 'X')
        ts, im = S.run(range(4 if which == 'stuck' else 6), update, quick and which != 'stuck')
        return ts, px, im
    return f


def loose(which):
    """sixteen poses of one leaf / petal tumbling, and a rose opening in ten: laid many times by sylvarault.py"""
    def f(quick):
        import sylvarault as V
        px = S.scene(*V.BIT, quick, samples=26, bounces=4)
        room_green()
        lights_green()
        if which == 'rose':
            R = WildRose('r', rose_petal(), S.light_mat('stamen', hexc('ffd24a')))

            def update(i):
                k = out3(clamp((i + 1) / 10))
                R.place(FACE_UP(.70) @ Matrix.Rotation(.4 * (1 - k), 4, 'Y'), 1.5 * (.3 + .7 * k), k, .45)
            n = 10
        else:
            lf = leafy() if which == 'leaf' else rose_petal()
            if which == 'leaf':
                o = leaf_mesh('l', 30, lf, .45, 2)
                o.color = (1, .16, 1, .7)
            else:
                P = Petal('p', lf, 16, 11, .3)
                P.shape(20, 11, .70, .18, .75, 0, .25, 1)
                P.o.data.transform(Matrix.Translation((-10, 0, 0)))
                o = P.o
                o.color = (1, 1, 1, .5)

            def update(i):
                a = i * math.tau / 16
                o.matrix_world = Euler((a + .4, .5 * math.sin(a), a * 2 + .6)).to_matrix().to_4x4()
            n = 16
        ts, im = S.run(range(n), update, quick)
        return ts, px, im
    return f


SCENES = {'moye-orchid': orchid, 'lysa-laurel-far': laurel(False), 'lysa-laurel-near': laurel(True), 'lysa-staff-wreath': staff_wreath,
          'sylvara-crown': crown, 'sylvara-meadow': meadow, 'sylvara-dart': darts('fall'), 'sylvara-dart-stuck': darts('stuck'), 'sylvara-dart-loose': darts('loose'),
          'sylvara-leaf': loose('leaf'), 'sylvara-petal': loose('petal'), 'sylvara-rose': loose('rose')}
