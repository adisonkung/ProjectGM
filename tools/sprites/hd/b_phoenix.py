"""Fei's phoenix: jade that turns to gold, feather by feather; five plumes with an eye in each, that become her five arrows."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_beasts import mix, room_wind
from b_ground import ball
from b_wings import feather_mesh, plume
from kit import TAU, hexc


def quill():
    """deep jade at the root, mint in the barbs, gold leaf at the tip. object colour: red = opacity, green = how much of it is gold, alpha = fire along the hem"""
    m = B.Mat('phoenix')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], m.math('ABSOLUTE', uv.outputs[1])
    oi = m.n('ShaderNodeObjectInfo')
    rgb = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']})
    au = rgb.outputs[1]
    barb = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('SUBTRACT', U, m.math('MULTIPLY', V, .11)), 1: 0.0, 2: 0.0}).outputs[0], 'Scale': 14.0, 'Distortion': .7, 'Detail': 2.0}).outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 6.0), 1: uv.outputs[1], 2: m.math('MULTIPLY', oi.outputs['Random'], 37.0)}).outputs[0], 'Scale': 1.6, 'Detail': 4.0}).outputs[0]
    shaft = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', V, 7.0), 1.0)), 2.0)
    k = m.math('ADD', m.math('MULTIPLY', U, .80), m.math('ADD', m.math('MULTIPLY', barb, .10), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .16)))
    jade = m.ramp(k, [(.04, hexc('01241c')), (.20, hexc('035a40')), (.40, hexc('0aa86c')), (.55, hexc('4cf0b0')), (.63, hexc('044a38')), (.72, hexc('d07c0c')), (.90, hexc('ffd766'))])
    gold = m.ramp(k, [(.04, hexc('6a2c02')), (.35, hexc('d87a08')), (.65, hexc('ffb42a')), (.92, hexc('ffe890'))])
    col = mix(m, au, jade, gold)
    col = mix(m, m.math('MULTIPLY', shaft, .85), col, hexc('ffd060'))
    rim = m.math('MAXIMUM', V, m.math('POWER', U, 8.0))
    burn = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', rim, m.math('MULTIPLY', n, .5)), 1.10), 5.0), 0.0), 1.0)
    e = m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', burn, 1.8), m.math('ADD', m.math('MULTIPLY', shaft, .30), m.math('MULTIPLY', m.math('POWER', U, 3.0), .30))))
    ec = mix(m, m.math('MAXIMUM', au, m.math('MINIMUM', m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', U, .55), 0.0), 4.0), 1.0)), hexc('3cffb4'), hexc('ffb83c'))
    bp = m.n('ShaderNodeBump', {'Height': barb, 'Strength': .5, 'Distance': .6})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': m.math('MULTIPLY', au, .45), 'Roughness': .30, 'Specular IOR Level': .6, 'Anisotropic': .4, 'Coat Weight': .35, 'Coat Roughness': .15, 'Coat Tint': hexc('b4ffe4'), 'Normal': bp.outputs[0], 'Emission Color': ec, 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .28})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    fin = m.n('ShaderNodeMixShader', {0: rgb.outputs[0]})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


EYE = .885                                                                     # where the eye sits on a plume


def eyed():
    """a tail plume. uv: u along it 0..1, v across -1..1. loose barbs of jade and gold, an eye of rings near the end. object colour as above"""
    m = B.Mat('eyed')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    A = m.math('ABSOLUTE', V)
    oi = m.n('ShaderNodeObjectInfo')
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 14.0), 1: V, 2: m.math('MULTIPLY', oi.outputs['Random'], 19.0)}).outputs[0], 'Scale': 1.4, 'Detail': 4.0}).outputs[0]
    q = m.math('ADD', m.math('SUBTRACT', U, m.math('MULTIPLY', m.math('POWER', A, .85), .085)), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .012))
    barb = m.math('ADD', .5, m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', q, 250.0)), .5))
    du, dv = m.math('MULTIPLY', m.math('SUBTRACT', U, EYE), 11.0), m.math('MULTIPLY', V, 1.12)
    rho = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', du, du), m.math('MULTIPLY', dv, dv)))
    inside = m.math('LESS_THAN', rho, .92)
    rib = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', A, 9.0), 1.0)), 2.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', A, .7), m.math('MULTIPLY', barb, .25)), [(.05, hexc('035a40')), (.35, hexc('08b070')), (.62, hexc('4cf0b0')), (.90, hexc('ffb42a'))])
    rings = m.ramp(rho, [(.0, hexc('fffbe6')), (.16, hexc('ffd24a')), (.30, hexc('ff8a1a')), (.40, hexc('053a3c')), (.60, hexc('0a7a6a')), (.70, hexc('ffd860')), (.84, hexc('2affb0'))])
    col = mix(m, inside, col, rings)
    col = mix(m, m.math('MULTIPLY', rib, .9), col, hexc('ffd060'))
    e = m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', barb, m.math('POWER', A, 1.5)), .55), m.math('ADD', m.math('MULTIPLY', rib, .35), m.math('MULTIPLY', inside, m.math('ADD', .15, m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', .30, rho), 0.0), 9.0)))))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', barb, m.math('MULTIPLY', rib, 1.5)), 'Strength': .5, 'Distance': .8})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': .25, 'Roughness': .30, 'Specular IOR Level': .6, 'Coat Weight': .4, 'Coat Roughness': .12, 'Normal': bp.outputs[0], 'Emission Color': col, 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .25})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    there = m.math('GREATER_THAN', m.math('ADD', barb, m.math('MULTIPLY', n, .25)), m.math('SUBTRACT', m.math('MULTIPLY', A, 1.05), .30))      # the barbs part toward the hem
    there = m.math('MAXIMUM', there, inside)
    fin = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', there, m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0])})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


class Tail:
    """one plume, laid along a new path every frame"""
    NU, NV = 90, 13

    def __init__(self, name, mat, rib):
        self.U, self.V = np.meshgrid(np.linspace(0, 1, self.NU), np.linspace(-1, 1, self.NV), indexing='ij')
        nv = self.NV
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(self.NU - 1) for j in range(nv - 1)]
        self.o = B.mesh(name, [(0, 0, i) for i in range(self.NU * nv)], F, mat, True)
        uv = self.o.data.uv_layers.new(name='u')
        ix = np.empty(len(self.o.data.loops), np.int32)
        self.o.data.loops.foreach_get('vertex_index', ix)
        uv.data.foreach_set('uv', np.stack([self.U.ravel()[ix], self.V.ravel()[ix]], 1).astype(np.float32).ravel())
        self.rib, self.put = tube(name + 'r', rib, 40, 4)

    def lay(self, p, dep, wide, twist, alpha, glow, thick=1.0):
        """p (n, 2) canvas points root to tip, dep = depth toward us per point; wide = half width at its broadest"""
        self.o.hide_render = self.rib.hide_render = alpha <= .02
        if alpha <= .02:
            return
        k = np.linspace(0, 1, len(p))
        u = np.linspace(0, 1, self.NU)
        c = np.stack([np.interp(u, k, p[:, 0]), np.interp(u, k, p[:, 1]), np.interp(u, k, dep)], 1)
        d = np.gradient(c[:, :2], axis=0)
        d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)
        m = np.stack([-d[:, 1], d[:, 0]], 1)
        w = wide * (.10 + .30 * np.clip(u / .25, 0, 1) ** .8 + .60 * np.exp(-((u - EYE) / .17) ** 2)) * np.sqrt(np.clip((1.0 - u) / .075, 0, 1)) * np.clip(u / .03, .2, 1)
        a = twist * np.sin(u * 4 + twist * 3)
        V = self.V
        q = V * w[:, None]
        X, Y = c[:, 0:1] + m[:, 0:1] * q * np.cos(a)[:, None], c[:, 1:2] + m[:, 1:2] * q * np.cos(a)[:, None]
        X, Y = X + d[:, 0:1] * np.abs(q) * .35, Y + d[:, 1:2] * np.abs(q) * .35 * 1          # barbs sweep forward
        Z = c[:, 2:3] + q * np.sin(a)[:, None] - .20 * np.abs(V) ** 2 * w[:, None]
        self.o.data.vertices.foreach_set('co', np.stack([X, -Z, -Y], -1).astype(np.float32).ravel())
        self.o.data.update()
        self.o.color = (alpha, 0, 1, glow)
        j = np.linspace(0, .97, 40)
        self.put(np.stack([np.interp(j, u, c[:, i]) + (.6 if i == 2 else 0) for i in range(3)], 1), (1.5 * (1 - j) ** .6 + .35) * thick)
        self.rib.color = (1, 1, 1, .1 + .2 * glow)


def bird(quick):
    import feiult as V
    px = S.scene(*V.BOX, quick, samples=20, bounces=4, px=1.25)
    room_wind()
    B.light('SUN', (-50, -90, 90), hexc('fffaf0'), 2.7)
    B.light('SUN', (80, 60, 40), hexc('ffc45a'), 2.8)
    B.light('SUN', (-90, 70, 20), hexc('4affc0'), 1.6)
    heart = B.light('POINT', (V.CORE[0], -50, -V.CORE[1]), hexc('ffe2a0'), 0, 16)
    bow = B.light('POINT', (V.BOW[0], -30, -V.BOW[1]), hexc('8affd8'), 0, 8)
    mat, au = quill(), S.steel('gold', (1.0, .62, .18), .17, .25, scale=.3, glow=hexc('ffb83c'))
    protos = [feather_mesh(f'f{i}', mat, i, 1.0) for i in range(6)]
    for p in protos:
        p.hide_render = True
    new = lambda n, i: (lambda o: (bpy.context.collection.objects.link(o), o)[1])(bpy.data.objects.new(n, protos[i % 6].data))
    W = {k: new(f'w{i}', i * 5) for i, k in enumerate(V.FEATHERS)}
    tails = [Tail(f't{i}', eyed(), au) for i in range(5)]
    skin = S.steel('skin', (.03, .32, .22), .4, .3, .2, scale=.3, glow=hexc('3cffb4'))
    trunk, set_trunk = tube('trunk', skin, 30, 8)
    cover = {(r, j): new(f'c{r}{j}', r * 3 + j) for r in range(17) for j in range(9)}
    skull = ball('skull', (0, 0, 0), 1, S.steel('crown', (.80, .42, .07), .42, .4, .55, scale=2.0, bump=.5, glow=hexc('ffb83c')), (1.35, .95, .92), 4)
    beak = [S.crystal(f'bk{i}', ln, r, S.steel(f'horn{i}', c, .2, .2, .7, scale=.8), 2, .30, 5, .95, .25) for i, (ln, r, c) in enumerate(((15.5, 3.4, (1.0, .72, .28)), (10.5, 2.3, (.75, .42, .10))))]
    eye = [ball(f'e{i}', (0, 0, 0), r, mt, (1, .5, 1), 3) for i, (r, mt) in enumerate(((3.0, S.steel('rim', (.01, .03, .025), .35, 0, 0)), (1.7, S.light_mat('iris', hexc('ffc23c')))))]
    crest = [(tube(f'cr{j}', au, 14, 4), ball(f'cp{j}', (0, 0, 0), 2.3, S.gem(f'pearl{j}', hexc('2fe0a0'), hexc('b4ffe0'), 1.6, .04, .3, lines=.4), sub=2)) for j in range(6)]

    def update(t):
        seen = set()
        for key, x, y, dep, an, ln, gold, al, glow, face in V.feathers(t):
            seen.add(key)
            d = (math.cos(an), .05, -math.sin(an))
            plume(W[key], Vector((x - d[0] * ln * .5, -dep, -y - d[2] * ln * .5)), d, face, ln, (1.40, 1.7, 2.1, 2.4)[key[1]], glow, al, gold)
        for k, o in W.items():
            if k not in seen:
                o.hide_render = True
        for i, o in enumerate(tails):
            p, dep, wide, tw, al, e = V.trail(i, t)
            o.lay(p, dep, wide, tw, al, e)
        sp, w, al, e, (hx, hy), hd, k = V.trunk(t)
        for o in (trunk, skull, *beak, *eye, *(q for c in crest for q in (c[0][0], c[1]))):
            o.hide_render = al <= .02 or k <= .05
        set_trunk(np.column_stack([sp, sp[:, 0] * 0]), w * .86)
        trunk.color = (1, 1, 1, .1)
        n = len(sp)
        tg = np.gradient(sp, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        for (r, j), o in cover.items():                                       # her mantle: rows of small feathers from the tail up to the throat
            u = .06 + .84 * r / 16 + .02 * (j % 2)
            i = int(u * (n - 1))
            a = math.radians(-86 + 172 * j / 8)
            c, q, m = sp[i], tg[i], np.array([-tg[i][1], tg[i][0]])
            base = c + m * math.sin(a) * w[i] * .84
            up = math.cos(a) * w[i] * .84
            ln = (25 - 12 * u) * k
            d = Vector((-q[0], -.10, q[1])) + Vector((m[0], 0, -m[1])) * math.sin(a) * .28
            plume(o, Vector((base[0] + q[0] * 4 * k, -up - .15 * r, -(base[1] + q[1] * 4 * k))), d, (m[0] * math.sin(a), -math.cos(a) - .15, -m[1] * math.sin(a)), ln, 2.5, .35 * e, al, min(1, max(0, u * 1.7 - .45)))
        H = Matrix.Translation((hx, -1, -hy)) @ Matrix.Rotation(hd, 4, 'Y') @ Matrix.Scale(k, 4)
        skull.matrix_world = H @ Matrix.Scale(7.6, 4)
        skull.color = (1, 1, 1, .15)
        beak[0].matrix_world = H @ Matrix.Translation((5.5, -.5, .6)) @ Vector((1, 0, -.24)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        beak[1].matrix_world = H @ Matrix.Translation((5.0, -.5, -2.4)) @ Vector((1, 0, -.34)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for o, q in zip(eye, (0, .8)):
            o.matrix_world = H @ Matrix.Translation((2.4, -6.6 - 1.2 * q, 1.4))
            o.color = (1, 1, 1, 2.6)
        for j, ((o, put), pearl) in enumerate(crest):
            a0 = math.radians(118 + 15 * j + 4 * math.sin(t * 4 + j)) - hd
            z = np.linspace(0, 1, 14)
            ln = (34 - 2.6 * j) * k
            an = a0 + .9 * z ** 1.4 * (.5 + .08 * j)
            x = hx + np.cumsum(np.cos(an)) * ln / 14 + 1.5 * k
            y = hy - np.cumsum(np.sin(an)) * ln / 14 - 5 * k
            put(np.column_stack([x, y, 2 - j * 1.2 + 0 * z]), (1.15 - .75 * z) * k)
            o.color = (1, 1, 1, .4)
            pearl.matrix_world = Matrix.Translation((x[-1], -2 + j * 1.2, -y[-1])) @ Matrix.Scale(k, 4)
            pearl.color = (1, 1, 1, 1.4)
        c = V.drawn(t)
        heart.data.energy = 3e4 * c[0]
        bow.data.energy = 6e4 * c[1]
    ts, im = S.run([t for t in V.JOBS['fei-ult-phoenix']['ts'] if t < V.FLOWN], update, quick)
    return ts, px, im


def dart(quick):
    """a plume in flight, its point at the origin: eight beats"""
    import feiult as V
    px = S.scene(*V.DART, quick, samples=32, bounces=5, px=2)
    room_wind()
    B.light('SUN', (-50, -90, 90), hexc('fffaf0'), 3.2)
    B.light('SUN', (80, 30, -40), hexc('ffd27a'), 1.6)
    au = S.steel('gold', (1.0, .62, .18), .17, .25, scale=.3, glow=hexc('ffb83c'))
    T = Tail('t', eyed(), au)
    head = [S.crystal('hd', 25, 5.6, au, 3, .28, 4, .35, .5), S.crystal('hj', 15, 3.0, S.gem('jade', hexc('1fd090'), hexc('8affd2'), 1.6, .04, .3), 4, .4, 4, .5, .2)]
    side = [S.crystal(f'hs{s}', 17, 2.5, au, 5, .3, 4, .6, .3) for s in (-1, 1)]

    def update(i):
        p = V.streamer(i / 8)
        T.lay(p, p[:, 0] * 0, 17, .5 * math.sin(TAU * i / 8), 1, 1.2, 1.3)
        r = .4 * math.sin(TAU * i / 8)
        S.put(head[0], -20, 0, 3, (1, 0, 0), r, 1, .25)
        S.put(head[1], -17, 0, 6.5, (1, 0, 0), r, 1, 1.6)
        for s, o in zip((-1, 1), side):
            S.put(o, -13, s * 2.5, 3, (-1, s * .55, 0), 0, 1, .25)
    ts, im = S.run(range(8), update, quick)
    return ts, px, im


def down(quick):
    """a loose feather, 44 long, its middle at the origin: twelve turns in jade, twelve in gold"""
    px = S.scene(60, 26, 30, 13, False, samples=40, bounces=4, px=3)
    room_wind()
    B.light('SUN', (-50, -90, 90), hexc('fffaf0'), 3.2)
    B.light('SUN', (80, 60, 40), hexc('ffc45a'), 2.0)
    o = feather_mesh('q', quill(), 2, 1.8)

    def update(i):
        a = -1.1 + 2.2 * (.5 - .5 * math.cos((i % 12) / 12 * TAU))
        o.matrix_world = Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((-22, 0, 0)) @ Matrix.Diagonal((44, 44, 44 * 1.35, 1))
        o.color = (1, float(i >= 12), 1, 1.0)
    ts, im = S.run(range(24), update)
    return ts, px, im


SCENES = {'fei-phoenix': bird, 'fei-dart': dart, 'fei-down': down}
