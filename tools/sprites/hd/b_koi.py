"""Lin Xue's pond: two koi that swim through the air, lotus flowers, lily pads, the water they come out of."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_beasts import mix
from b_flora import Petal
from b_ground import ball
from kit import TAU, clamp, hexc, smooth


def room_pond(k=1.0):
    S.sky(hexc('f2fffa') * .85 * k, hexc('5aa894') * .40 * k, hexc('04140f'), 1.0, ((-2.3, .5, .14, .7, (7.4 * k, 8 * k, 7.8 * k)), (-.7, .3, .16, .5, (4.4 * k, 3.4 * k, 3.6 * k)), (1.4, .7, .3, .3, (2.2, 2.8, 2.4))))


def half(near):
    """keeps only what lies on our side of the origin (near) or beyond it: a last step over every material of the scene"""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        if not out.inputs[0].links:
            continue
        src = out.inputs[0].links[0].from_socket
        geo, sep, cmp_, mx, tr = (t.nodes.new(k) for k in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMath', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent'))
        cmp_.operation = 'LESS_THAN' if near else 'GREATER_THAN'
        t.links.new(geo.outputs['Position'], sep.inputs[0])
        t.links.new(sep.outputs[1], cmp_.inputs[0])
        cmp_.inputs[1].default_value = 0
        t.links.new(cmp_.outputs[0], mx.inputs[0])
        t.links.new(tr.outputs[0], mx.inputs[1])
        t.links.new(src, mx.inputs[2])
        t.links.new(mx.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ the fish
KOI = {'red': (hexc('fff4ea'), hexc('d01200'), hexc('fff8f0')), 'gold': (hexc('ffb42a'), hexc('ff7a0c'), hexc('ffe9a0'))}


def scaled(name, kind, seed):
    """colour layer 'k' = (along the body 0..1, round it 0..1, fin, -). metal under the scales; patches of the second colour"""
    base, patch, sheen = KOI[kind]
    m = B.Mat(name)
    a = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeVertexColor', layer_name='k').outputs[0]})
    U, V, fin = a.outputs[0], a.outputs[1], a.outputs[2]
    p = m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 2.6), 1: m.math('SINE', m.math('MULTIPLY', V, TAU)), 2: float(seed)}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 1.25, 'Detail': 1.5, 'Roughness': .4}).outputs[0]
    pt = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .505), 26.0), 0.0), 1.0)
    back = m.math('MINIMUM', m.math('MAXIMUM', m.math('ADD', .55, m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', V, TAU)), 1.6)), 0.0), 1.0)      # not on the belly
    pt = m.math('MULTIPLY', pt, back)
    # scales: rows round the body, each second row shifted
    row = m.math('MULTIPLY', U, 26.0)
    r0 = m.math('FLOOR', row)
    fx = m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('MULTIPLY', V, 16.0), m.math('MULTIPLY', m.math('MODULO', r0, 2.0), .5))), .5)
    fy = m.math('FRACT', row)
    arc = m.math('SUBTRACT', fy, m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('MULTIPLY', fx, fx), 2.2)))
    edge = m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', arc), 6.0), 1.0))
    body = m.math('MULTIPLY', m.math('GREATER_THAN', U, .17), m.math('LESS_THAN', fin, .5))
    edge = m.math('MULTIPLY', edge, body)
    col = mix(m, pt, base, patch)
    col = mix(m, m.math('MULTIPLY', edge, .42), col, patch * .22 if kind == 'gold' else hexc('8a3a28'))
    col = mix(m, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, fy), m.math('MULTIPLY', body, m.math('SUBTRACT', .22, m.math('MULTIPLY', pt, .18)))), col, sheen)
    ray = m.math('POWER', m.math('ABSOLUTE', m.math('SINE', m.math('MULTIPLY', V, 58.0))), 6.0)     # fins: rays in a clear skin
    fc = mix(m, m.math('MINIMUM', m.math('MULTIPLY', U, 1.25), 1.0), patch, base * .6 + sheen * .5)
    fc = mix(m, m.math('MULTIPLY', ray, .55), fc, sheen)
    col = mix(m, fin, col, fc)
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    e = m.math('MULTIPLY', oi, m.math('ADD', m.math('MULTIPLY', m.math('POWER', fr, 3.0), .5), m.math('MULTIPLY', fin, m.math('ADD', .25, m.math('MULTIPLY', ray, .5)))))
    bp = m.n('ShaderNodeBump', {'Height': m.math('MULTIPLY', edge, -1.0), 'Strength': .5, 'Distance': .6})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': m.math('MULTIPLY', body, .45 if kind == 'gold' else .12), 'Roughness': .22, 'Coat Weight': .45, 'Coat Roughness': .05, 'Specular IOR Level': .45, 'Normal': bp.outputs[0],
                                         'Emission Color': patch * .5 + sheen * .5, 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTransparent')
    tl = m.n('ShaderNodeBsdfTranslucent', {'Color': fc})
    mx = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', fin, .45)})
    m.t.links.new(b.outputs[0], mx.inputs[1])
    m.t.links.new(tl.outputs[0], mx.inputs[2])
    m2 = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', fin, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, ray), m.math('ADD', .10, m.math('MULTIPLY', U, .42))))})
    m.t.links.new(mx.outputs[0], m2.inputs[1])
    m.t.links.new(tr.outputs[0], m2.inputs[2])
    return m.surface(m2.outputs[0])


class Koi:
    """rebuilt along its spine every frame. Lengths in units of the half width of its body"""
    NU, NV = 46, 24

    def __init__(self, name, kind, seed=1):
        nu, nv = self.NU, self.NV
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.arange(nv) / nv, indexing='ij')
        F = [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv)]
        self.bu, self.bv = u.ravel(), v.ravel() * TAU
        K = [np.stack([self.bu, v.ravel(), 0 * self.bu, 1 + 0 * self.bu], 1)]
        base = nu * nv
        self.fins = []
        for kind_, n, m in (('tail1', 16, 12), ('tail2', 16, 12), ('back', 16, 7), ('l', 11, 9), ('r', 11, 9), ('l2', 8, 6), ('r2', 8, 6), ('anal', 8, 6)):
            a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij')
            F += [(base + i * m + j, base + i * m + j + 1, base + (i + 1) * m + j + 1, base + (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
            K.append(np.stack([a.ravel(), b.ravel() * .35 + .1, 0 * a.ravel() + 1, 1 + 0 * a.ravel()], 1))
            self.fins.append((kind_, a.ravel(), b.ravel()))
            base += n * m
        self.o = B.mesh(name, np.zeros((base, 3)), F, scaled(name, kind, seed), True)
        c = self.o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.vstack(K).astype(np.float32).ravel())
        self.eyes = [ball(f'{name}e{s}', (0, 0, 0), .17, S.steel('eye', (.012, .012, .015), .08, 0), sub=2) for s in (-1, 1)]
        self.barb = [tube(f'{name}b{s}', self.o.data.materials[0], 8, 3) for s in (-1, 1)]

    def lay(self, P, w, t, up, glow=.3, show=True):
        """P (n, 3) canvas points x, y down, depth toward us, nose to root of the tail; up = the way its back looks (same space)"""
        for q in (self.o, *self.eyes, self.barb[0][0], self.barb[1][0]):
            q.hide_render = not show
        if not show:
            return
        P = np.stack([P[:, 0], -P[:, 2], -P[:, 1]], 1).astype(float)
        up = np.array([up[0], -up[2], -up[1]], float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = d[-1]
        tg = np.gradient(P, d, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        z = up - tg * (tg @ up)[:, None]
        z /= np.linalg.norm(z, axis=1, keepdims=True)
        y = np.cross(tg, z)
        at = lambda A, u: np.stack([np.interp(u * L, d, A[:, i]) for i in range(3)], 1)
        u, a = self.bu, self.bv
        wy = w * np.interp(u, [0, .02, .06, .14, .28, .45, .70, .90, 1], [.12, .34, .58, .88, 1.0, .94, .56, .26, .20])
        wz = w * np.interp(u, [0, .02, .06, .14, .28, .45, .70, .90, 1], [.10, .28, .52, .86, 1.12, 1.06, .66, .36, .34])
        lift = w * .10 * np.sin(np.pi * np.clip(u * 2, 0, 1))
        co = [at(P, u) + at(y, u) * (np.cos(a) * wy)[:, None] + at(z, u) * (np.sin(a) * wz + lift)[:, None]]
        T, Y, Z, E = tg[-1], y[-1], z[-1], P[-1]
        for kind, i, j in self.fins:
            if kind[0] == 't':                                                # two veils, one above the other, that trail and swing
                s = 1 if kind == 'tail1' else -1
                ln = w * 3.6 * (1 - .30 * (j - .5) ** 2 * 4 * (j < .5)) * i
                spread = s * (.10 + 1.55 * i ** 1.1 * j + .30 * i * j)
                sw = np.sin(t * 13 - i * 3.0) * i ** 1.3 * .8 + .25 * np.sin(t * 9 + j * 5) * i ** 2
                co.append(E - T * w * .15 + T * ln[:, None] * .95 + Z * (w * spread)[:, None] + Y * (w * (sw + s * .22 * i * j))[:, None])
            elif kind == 'back':
                k = .27 + .40 * i
                h = w * 1.15 * j * np.clip(i * 5 + .1, 0, 1) * (1 - .55 * i) * (1 + .1 * np.sin(i * 30))
                co.append(at(P, k + .07 * j) + at(z, k) * (w * np.interp(k, [.27, .45, .70], [1.18, 1.10, .74]) * .94 + h)[:, None] + at(y, k) * (w * .22 * np.sin(t * 10 - i * 4) * j)[:, None])
            elif kind == 'anal':
                k = .74 + .10 * i
                co.append(at(P, k + .08 * j) - at(z, k) * (w * (.5 + .75 * j * (1 - .4 * i)))[:, None])
            else:
                s = 1 if kind[0] == 'l' else -1
                far = len(kind) == 2
                k0, size = (.52, .85) if far else (.215, 1.55)
                o, q, yy, zz = (at(X, np.array([k0]))[0] for X in (P, tg, y, z))
                flap = math.sin(t * 12 + s * .6 + 2 * far)
                an = (j - .30) * 1.25 + .55
                out = yy * s * math.cos(.5 + .35 * flap) - zz * math.sin(.5 + .35 * flap)
                r = w * size * i * (1 - .25 * j ** 2)
                co.append(o + out * w * .62 - zz * w * .42 + (out * np.cos(an)[:, None] + q * np.sin(an)[:, None]) * r[:, None] + zz * (w * .30 * np.sin(i * 2.6 - t * 12) * i)[:, None])
        self.o.data.vertices.foreach_set('co', np.vstack(co).astype(np.float32).ravel())
        self.o.data.update()
        self.o.color = (1, 1, 1, glow)
        h, q, yy, zz = (at(X, np.array([.085]))[0] for X in (P, tg, y, z))
        for s, o in zip((-1, 1), self.eyes):
            o.matrix_world = Matrix.Translation(h + yy * s * w * .60 + zz * w * .22) @ Matrix.Scale(w, 4)
        n0, q0 = P[0], tg[0]
        for s, (o, put) in zip((-1, 1), self.barb):
            k = np.linspace(0, 1, 8)[:, None]
            c = n0 + y[0] * s * w * .3 - z[0] * w * .15 + (y[0] * s * .55 + q0 * .35 - z[0] * .4) * k * w * .9 + z[0] * w * .2 * np.sin(k * 3 + t * 9)
            put(np.stack([c[:, 0], -c[:, 2], -c[:, 1]], 1), np.linspace(.09, .02, 8) * w)


def school(near):
    def f(quick):
        import linxue1 as V
        px = S.scene(*V.BOX['school'], quick, samples=24, bounces=5, px=1.5)
        room_pond()
        B.light('SUN', (-60, -80, 90), hexc('fffdf4'), 3.0)
        B.light('SUN', (80, 30, -40), hexc('8affe0'), 1.4)
        fish = [Koi(k, k, 3 + 4 * i) for i, (k, *_) in enumerate(V.FISH)]
        half(near)

        def update(t):
            for (kind, ph, dr, t0), o in zip(V.FISH, fish):
                got = V.swim(t, ph, dr, t0)
                o.lay(*(got[:2] if got else (None, 0)), t, got[2] if got else None, .35, got is not None)
        ts, im = S.run([t for t in V.JOBS['linxue-s1-school']['ts'] if t < V.HOME], update, quick)
        return ts, px, im
    return f


def leap(quick):
    import linxue1 as V
    px = S.scene(*V.BOX['ripple'], quick, samples=28, bounces=5, px=1.5)
    room_pond()
    B.light('SUN', (-60, -80, 90), hexc('fffdf4'), 3.0)
    B.light('SUN', (80, 30, -40), hexc('8affe0'), 1.4)
    o = Koi('gold', 'gold', 5)

    def update(t):
        P, w, up = V.jumping(t)
        o.lay(P, w, t, up, .35)
    ts, im = S.run([t for t in V.JOBS['linxue-s1-ripple']['ts'] if t < .56], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the flower
def petal_mat():
    """white at the root, rose toward the tip, veins a shade deeper; light comes through. object colour red = opacity, alpha = light"""
    m = B.Mat('lotus')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 1.5), 1: V, 2: 0.0}).outputs[0], 'Scale': 2.4, 'Detail': 4.0}).outputs[0]
    vein = m.math('POWER', m.math('ABSOLUTE', m.math('COSINE', m.math('MULTIPLY', m.math('ADD', V, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .12)), 21.0))), 9.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .92), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .22)), [(.05, hexc('fff8d8')), (.28, hexc('fff0f4')), (.58, hexc('ffb4d2')), (.84, hexc('f0569a')), (1.0, hexc('c81e6c'))])
    col = mix(m, m.math('MULTIPLY', vein, .30), col, hexc('e0508c'))
    oi = m.n('ShaderNodeObjectInfo')
    hem = m.math('POWER', m.math('ABSOLUTE', V), 6.0)
    e = m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, U), .30), m.math('MULTIPLY', hem, .35)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .38, 'Specular IOR Level': .45, 'Sheen Weight': .3, 'Sheen Tint': hexc('ffe0ee'), 'Normal': m.n('ShaderNodeBump', {'Height': vein, 'Strength': .25, 'Distance': .5}).outputs[0],
                                         'Emission Color': mix(m, U, hexc('ffe28a'), hexc('ff8abc')), 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .40})
    m.t.links.new(b.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    fin = m.n('ShaderNodeMixShader', {0: m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def flower(quick):
    """a lotus from bud to open, foot at the origin, petals 30 long; time = how far it is open"""
    import linxue1 as V
    px = S.scene(*V.BUD, quick, tilt=True, samples=36, bounces=6, px=3)
    room_pond(1.05)
    B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.2)
    B.light('SUN', (60, 90, 50), hexc('ffc0dc'), 1.8)
    lamp = B.light('POINT', (0, 0, 12), hexc('ffd27a'), 0, 5)
    mat = petal_mat()
    P = []
    for row, (n, ln, w, a0, a1) in enumerate(((9, 30, 8.6, .10, 1.42), (8, 28, 8.4, .07, 1.08), (7, 25, 7.8, .05, .74), (5, 21, 6.6, .02, .46))):
        for i in range(n):
            P.append((Petal(f'p{row}{i}', mat, 22, 11, .25), TAU * (i + .5 * (row % 2)) / n + .13 * math.sin(i * 7 + row), ln, w, a0, a1, row, i))
    au = S.steel('stamen', (1.0, .62, .12), .35, .2, .2, scale=.4, glow=hexc('ffb43a'))
    pod = [ball('pod', (0, 0, 0), 4.6, S.steel('pod', (.75, .70, .18), .5, .2, 0.0, glow=hexc('ffd24a')), (1, 1, .7), 3)]
    st = []
    for i in range(34):
        a = i * 2.39996
        c = S.crystal(f's{i}', 7.5, .42, au, i, .8, 5, .8, .05)
        d = Vector((math.cos(a) * .55, math.sin(a) * .55, 1)).normalized()
        st.append((c, d, a))

    def update(o):
        for p, a, ln, w, a0, a1, row, i in P:
            k = smooth(clamp(o * 1.35 - .12 * (3 - row) * .8))
            tilt = a0 + (a1 - a0) * k                                         # away from the upright
            p.shape(ln, w * (.55 + .45 * k), .55, curl=(.10 - .32 * (1 - k)) * (1 if row < 2 else .5), cup=.95 - .35 * k, seed=i * .7 + row, hook=-.05, frill=.15)
            d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
            y = -Vector((-math.cos(a) * math.cos(tilt), -math.sin(a) * math.cos(tilt), math.sin(tilt)))         # its back looks out and down
            z = d.cross(y)
            p.o.matrix_world = Matrix.Translation((math.cos(a) * 2.6, math.sin(a) * 2.6, 1.0 + .7 * row)) @ Matrix((d, y, z)).transposed().to_4x4()
            p.o.color = (1, 1, 1, .5 + .7 * o)
        pod[0].matrix_world = Matrix.Translation((0, 0, 7)) @ Matrix.Scale(max(.01, smooth(clamp(o * 1.6 - .2))), 4)
        pod[0].color = (1, 1, 1, .5)
        for c, d, a in st:
            c.matrix_world = Matrix.Translation((math.cos(a) * 3.4, math.sin(a) * 3.4, 5)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(max(.01, smooth(clamp(o * 1.6 - .3))), 4)
            c.color = (1, 1, 1, .8)
        lamp.data.energy = 2.5e3 * o
    ts, im = S.run(np.linspace(0, 1, 14), update, quick)
    return ts, px, im


def fallen(quick):
    """one petal turning over as it falls; time = 0..1 of a turn"""
    px = S.scene(28, 28, 14, 14, quick, samples=36, bounces=4, px=4)
    room_pond(1.05)
    B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.2)
    p = Petal('f', petal_mat(), 22, 11, .2)
    p.shape(22, 6.4, .55, curl=.16, cup=1.1, seed=2, frill=.3)

    def update(k):
        p.o.matrix_world = Matrix.Rotation(TAU * k, 4, 'X') @ Matrix.Rotation(.35 * math.sin(TAU * k), 4, 'Z') @ Matrix.Translation((-11, 0, 0))
        p.o.color = (1, 1, 1, .8)
    ts, im = S.run(np.arange(12) / 12, update, quick)
    return ts, px, im


# ------------------------------------------------------------------ leaves on the water, and the water
def pads(quick):
    """four lily pads, 30 across, seen as the board sees the ground"""
    px = S.scene(70, 34, 35, 18, quick, tilt=True, samples=48, bounces=4, px=3)
    room_pond()
    B.light('SUN', (-60, -80, 100), hexc('fffaf0'), 3.0)
    m = B.Mat('pad')
    a = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeVertexColor', layer_name='k').outputs[0]})
    r, th = a.outputs[0], a.outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .14, 'Detail': 6.0}).outputs[0]
    vein = m.math('POWER', m.math('ABSOLUTE', m.math('COSINE', m.math('MULTIPLY', th, math.pi * 11))), 40.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', r, .15)), [(.25, hexc('0a3a18')), (.55, hexc('1f7a2a')), (.85, hexc('5fb03a'))])
    col = mix(m, m.math('MULTIPLY', vein, .55), col, hexc('c4f08a'))
    col = mix(m, m.math('POWER', r, 16.0), col, hexc('a03c50'))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .28, 'Coat Weight': .25, 'Coat Roughness': .12, 'Normal': m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', n, vein), 'Strength': .4, 'Distance': .8}).outputs[0]})
    mat = m.surface(b.outputs[0])
    O = []
    for i in range(4):
        nr, na = 14, 60
        R, A = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 1, na), indexing='ij')
        ang = .24 + A * (TAU - .48)
        rr = 30 * R * (1 + .03 * np.sin(ang * 5 + i) + .02 * np.sin(ang * 11 + i * 3))
        rr = rr * (1 - .10 * np.exp(-(np.minimum(A, 1 - A) / .02) ** 2) * R)
        z = 2.6 * R ** 5 + .8 * np.sin(ang * 4 + i * 2) * R ** 3 - .6 * np.cos(ang * 11) ** 8 * R
        F = [(p * na + q, p * na + q + 1, (p + 1) * na + q + 1, (p + 1) * na + q) for p in range(nr - 1) for q in range(na - 1)]
        o = B.mesh(f'pad{i}', np.stack([rr * np.cos(ang), rr * np.sin(ang), z + 1], -1).reshape(-1, 3), F, mat, True)
        c = o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.stack([R, A, 0 * A, 0 * A + 1], -1).astype(np.float32).ravel())
        s = o.modifiers.new('s', 'SOLIDIFY')
        s.thickness = .7
        O.append(o)

    def update(i):
        for k, o in enumerate(O):
            o.hide_render = k != int(i)
            o.matrix_world = Matrix.Rotation((-1.1, .4, 2.2, -2.4)[k], 4, 'Z')
    ts, im = S.run(range(4), update)
    return ts, px, im


def water(quick):
    """the face of the pond, 76 in radius, with the rings that run over it"""
    import linxue1 as V
    px = S.scene(*V.POOL, quick, tilt=True, samples=24, bounces=4, px=1.5)
    S.sky(hexc('8adfcc') * .16, hexc('1f7a72') * .20, hexc('021a1a'), 1.0, ((-2.0, .75, .30, .30, (5.4, 6.4, 6.0)), (-1.0, .9, .20, .24, (4.4, 5.0, 4.4)), (1.5, .66, .6, .045, (7, 9, 8.4)), (1.7, .10, .8, .03, (5, 7, 6.4))))
    B.light('SUN', (-60, 60, 90), hexc('fffaf0'), 1.6)
    m = B.Mat('water')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .035, 'Detail': 4.0}).outputs[0]
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.3, hexc('02262c')), (.7, hexc('0a5a5e'))]), 'Roughness': .06, 'IOR': 1.33, 'Specular IOR Level': .9, 'Emission Color': hexc('1fb89a'), 'Emission Strength': m.math('MULTIPLY', m.math('POWER', n, 2.0), .22)})
    mat = m.surface(b.outputs[0])
    nr, na = 90, 150
    R, A = np.meshgrid(np.linspace(.01, 1, nr) * 78, np.linspace(0, TAU, na, endpoint=False), indexing='ij')
    X, Y = R * np.cos(A), R * np.sin(A)
    F = [(p * na + q, p * na + (q + 1) % na, (p + 1) * na + (q + 1) % na, (p + 1) * na + q) for p in range(nr - 1) for q in range(na)]
    o = B.mesh('pool', np.stack([X, Y, 0 * X], -1).reshape(-1, 3), F, mat, True)

    def update(t):
        Z = V.swell(X, -Y, t)
        o.data.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel())
        o.data.update()
    ts, im = S.run(V.JOBS['linxue-s1-school']['ts'], update, quick)
    return ts, px, im


SCENES = {'linxue-koi-far': school(False), 'linxue-koi-near': school(True), 'linxue-leap': leap, 'linxue-lotus': flower, 'linxue-petal': fallen, 'linxue-pads': pads, 'linxue-water': water}
