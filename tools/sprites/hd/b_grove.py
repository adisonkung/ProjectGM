"""Elder Treant, the two skills that call on the wood. The standing stones with the signs cut into them; the buds that open round the beasts; the
wreath of golden oak that bows together over him, the plaited roots before his feet and the shield split from the heart of an old tree."""
import math
import random

import bpy
import cv2
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_crown import grown
from b_drum import picture
from b_ground import hold_floor
from b_roots import BOSS_BARK, ELEV, FL, UP, Leaf, Root, attr, foliage, forest_day, frames, sod, tilt_out, turf, winding, wood
from kit import TAU, clamp, hexc, out3, sample, smooth


def tex(kind, x, y, seed):
    """the kit's noise for lists of any length"""
    x, y = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32))
    n = x.size
    pad = -n % 1024
    return sample(kind, np.pad(x.ravel(), (0, pad)).reshape(-1, 1024), np.pad(y.ravel(), (0, pad)).reshape(-1, 1024), seed).ravel()[:n].reshape(x.shape)


# ------------------------------------------------------------------ the standing stones
def carving(strokes, n=320):
    """a sign as a picture: red = the groove, green = when the light gets there"""
    im = np.zeros((n, n, 4), np.float32)
    im[..., 3] = 1
    g, o = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    tot = sum(len(q) - 1 for q in strokes)
    d = 0
    for q in strokes:
        for a, b in zip(q, q[1:]):
            m = np.zeros((n, n), np.uint8)
            p = [tuple(int(round((v * .45 + .5) * n * 16)) for v in c) for c in (a, b)]
            cv2.line(m, p[0], p[1], 255, max(1, int(n * .056)), cv2.LINE_AA, 4)
            m = m.astype(np.float32) / 255
            o = np.where(m > g, d / tot, o)
            g = np.maximum(g, m)
            d += 1
    im[..., 0] = cv2.GaussianBlur(g, (0, 0), n * .006)
    im[..., 1] = cv2.dilate(o, np.ones((9, 9)))
    return im[..., :3]


def menhir_mat(name, strokes, w, zc, seed):
    """weathered grey stone, lichen, moss where rain stays; its sign is cut in and takes light. object colour: red = how far the light has run, alpha = its strength"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    sep = m.n('ShaderNodeSeparateXYZ', {0: co})
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .055, 'Detail': 10.0, 'Roughness': .70}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .50, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .72), m.math('MULTIPLY', f, .28)), edge), [(.28, hexc('2c302c')), (.48, hexc('6e726a')), (.66, hexc('a8a898')), (.90, hexc('dedac6'))])
    lich = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': .115, 'Randomness': 1.0}).outputs[0]
    lich = m.math('MULTIPLY', m.math('LESS_THAN', m.math('ADD', lich, m.math('MULTIPLY', f, .5)), .50), m.math('GREATER_THAN', n, .50))
    col = mix(m, m.math('MULTIPLY', lich, .55), col, hexc('c2b25c'))
    nz = m.n('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']})
    q = m.math('ADD', m.math('ADD', nz.outputs[2], m.math('MULTIPLY', m.math('SUBTRACT', n, .5), 2.6)), m.math('MULTIPLY', m.math('SUBTRACT', f, .5), 1.2))
    low = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', sep.outputs[2], .030)), 0.0)
    q = m.math('ADD', q, m.math('MULTIPLY', low, .95))
    q = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', q, .52), 3.6), 0.0), 1.0)
    col = mix(m, q, col, m.ramp(f, [(.30, hexc('22380c')), (.52, hexc('56801e')), (.74, hexc('a8c040'))]))
    im = m.n('ShaderNodeTexImage', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('ADD', m.math('DIVIDE', sep.outputs[0], w * 2), .5), 1: m.math('ADD', m.math('DIVIDE', m.math('SUBTRACT', sep.outputs[2], zc), w * 2), .5), 2: 0.0}).outputs[0]}, extension='CLIP')
    im.image = picture(f'{name}-sign', carving(strokes))
    g = m.n('ShaderNodeSeparateColor', {0: im.outputs[0]})
    front = m.math('GREATER_THAN', m.math('MULTIPLY', nz.outputs[1], -1.0), .25)
    cut = m.math('MULTIPLY', g.outputs[0], front)
    col = mix(m, m.math('MULTIPLY', cut, .88), col, hexc('10140a'))
    oi = m.n('ShaderNodeObjectInfo')
    run = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0], g.outputs[1]), 14.0), 0.0), 1.0)
    e = m.math('MULTIPLY', m.math('MULTIPLY', m.math('POWER', cut, 1.5), run), oi.outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('ADD', n, m.math('MULTIPLY', f, .4)), m.math('MULTIPLY', cut, 1.2)), 'Strength': .9, 'Distance': 2.4})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .88, 'Specular IOR Level': .25, 'Normal': bp.outputs[0], 'Emission Color': m.ramp(cut, [(.0, hexc('5aa012')), (.6, hexc('a6e02c')), (1.0, hexc('e8f870'))]), 'Emission Strength': e}).outputs[0])


def menhir(name, w, h, mat, seed):
    """a slab of rock set on end: shoulders, a slanted broken head, faces hewn flat"""
    r = np.random.default_rng(seed)
    na, nz = 160, 220
    A, Z = np.meshgrid(np.arange(na) * TAU / na, np.linspace(0, 1, nz), indexing='ij')
    c, s = np.cos(A), np.sin(A)
    p = 5.0
    R = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p)                        # a rounded square
    wid = 1.0 - .20 * Z ** 1.6 + .10 * np.exp(-Z / .10) + .05 * np.sin(Z * 5 + seed)
    X, Y = c * R * w * wid, s * R * w * .58 * wid
    zz = Z * h
    top = h * (.90 + .10 * np.clip(.5 + .5 * np.sin(A * 1 + r.uniform(0, 6)), 0, 1)) + X * r.uniform(-.35, .35)
    P = np.stack([X, Y, np.minimum(zz, top)], -1)
    k = np.clip((zz - top + h * .05) / (h * .05), 0, 1)                      # the head closes
    P[..., 0] *= 1 - .92 * k ** 2.4
    P[..., 1] *= 1 - .92 * k ** 2.4
    for _ in range(16):                                                       # corners struck off, each only over a part of its height
        n = np.array([r.choice((-1, 1)) * r.uniform(.5, 1), r.choice((-1, 1)) * r.uniform(.35, 1), 0])
        n /= np.linalg.norm(n)
        z0, dz = r.uniform(.05, 1.0) * h, r.uniform(.08, .30) * h
        lim = np.max((np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p) * (c * w * n[0] + s * w * .58 * n[1])) * r.uniform(.80, .93)
        d = P @ n - lim * np.interp(P[..., 2], [0, h], [1.04, .86])
        P -= (np.maximum(d, 0) * np.clip(1.6 - np.abs(P[..., 2] - z0) / dz, 0, 1))[..., None] * n
    nn = np.stack([c, s, 0 * c], -1)
    P += nn * ((tex('cloud', A / TAU * 2, zz / 130, seed) - .5) * w * .28 + (tex('fine', A / TAU * 1.5, zz / 110, seed + 1) - .5) * w * .10 - np.clip(tex('ridge', A / TAU * 1.0 + zz / 260, zz / 120, seed + 2) - .74, 0, 1) * w * .45)[..., None]
    F = [(i * nz + j, ((i + 1) % na) * nz + j, ((i + 1) % na) * nz + j + 1, i * nz + j + 1) for i in range(na) for j in range(nz - 1)]
    o = B.mesh(name, P.reshape(-1, 3), F, mat, True)
    return o


def blades(name, n, rx, ry, h, seed, mat):
    """grass round a foot"""
    r = random.Random(seed)
    V, F = [], []
    for i in range(n):
        a = r.uniform(0, TAU)
        q = r.uniform(.92, 1.30)
        p = Vector((math.cos(a) * rx * q, math.sin(a) * ry * q, -.5))
        d = Vector((math.cos(a) * .5 + r.uniform(-.6, .6), math.sin(a) * .5 + r.uniform(-.4, .4), 1.0)) * h * r.uniform(.5, 1.2)
        s = Vector((1, 0, 0)) * r.uniform(.5, .9)
        m = p + d * .55 + Vector((0, 0, h * .12))
        k = len(V)
        V += [p - s, p + s, m + s * .6, m - s * .6, p + d]
        F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    return B.mesh(name, V, F, mat)


def grass():
    m = B.Mat('grass')
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    col = m.ramp(z, [(.0, hexc('1c300a')), (.5, hexc('4a7a1c')), (1.0, hexc('b4cc4a'))])
    p, t = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .6}), m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    x = m.n('ShaderNodeMixShader', {0: .4})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(t.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


def grove_light(k=1.0):
    S.sky(hexc('dcecff') * .56 * k, hexc('8aa078') * .34 * k, hexc('141808') * .8, 1.0)
    B.light('SUN', (-70, -70, 80), hexc('fff2d8'), 4.0 * k)
    B.light('SUN', (80, 60, 50), hexc('c8f060'), 1.8 * k)


def stones(quick):
    """time = stone * 10 + j: j 0..4 its sign lit further and further, 5 nothing but the light of it"""
    import treantwild as V
    px = S.scene(*V.STONEBOX, quick, tilt=ELEV, samples=34, bounces=3, px=1.25)
    grove_light()
    hold_floor()
    gr, tf = grass(), S.stone('peb', hexc('1c1c16'), hexc('5a5a4a'), hexc('a8a890'), .2)
    lamp = B.light('POINT', (0, 0, 0), hexc('c8f04a'), 0, 5)
    sets = []
    for i, s in enumerate(V.STONES):
        h, w = s['h'] / UP, s['w']
        zc = h * (.60 if s['h'] < 140 else .84)
        o = menhir(f's{i}', w, h, menhir_mat(f'm{i}', V.sign(s['sign']), w * .86, zc, i), s['seed'])
        o.matrix_world = Matrix.Rotation(s['lean'], 4, 'Y')
        g = blades(f'g{i}', 150, w * 1.05, w * .75, 9, i, gr)
        r = random.Random(i)
        pb = []
        for j in range(9):
            a = r.uniform(0, TAU)
            q = S.rock(f'p{i}{j}', r.uniform(1.6, 4.4), tf, i * 10 + j, .7, 2)
            q.matrix_world = Matrix.Translation((math.cos(a) * w * 1.25, math.sin(a) * w * .95, .6))
            pb.append(q)
        sets.append((o, [g] + pb, zc, w, s))

    def update(q):
        i, j = divmod(int(q), 10)
        S_ = sets[i]
        for k, (o, rest, *_) in enumerate(sets):
            for z in [o] + rest:
                z.hide_render = k != i
        o, rest, zc, w, s = S_
        o.color = (1.02 * j / 4 if j < 5 else 1.02, 1, 1, 2.4 if j else 0)
        lamp.location = o.matrix_world @ Vector((0, -w * 1.25, zc))
        lamp.data.energy = 5e3 * (w / 15) ** 2 * (j / 4 if j < 5 else 0)
        glow = j == 5
        for z in rest:
            z.hide_render = z.hide_render or glow
        W = bpy.context.scene.world.node_tree.nodes
        for n in W:
            if n.type == 'BACKGROUND':
                n.inputs[1].default_value = 0 if glow else 1
        for l in bpy.data.objects:
            if l.type == 'LIGHT' and l is not lamp:
                l.hide_render = glow
    ts, im = S.run([i * 10 + j for i in range(len(V.STONES)) for j in range(6)], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the buds
def sepal():
    """a leaf as thick as a hide: dark outside with a pale rib and veins, gold where the light comes through. k = (along, across, side). object colour alpha = the light in it, red = how withered"""
    m = B.Mat('sepal')
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    u, v = k.outputs[0], k.outputs[1]
    a = m.math('ABSOLUTE', v)
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', u, 5.0), 1: m.math('MULTIPLY', v, 2.0), 2: m.math('MULTIPLY', k.outputs[2], 3.0)}).outputs[0], 'Scale': 1.6, 'Detail': 8.0, 'Roughness': .66}).outputs[0]
    rib = m.math('EXPONENT', m.math('MULTIPLY', m.math('POWER', m.math('DIVIDE', a, .075), 2.0), -1.0))
    vs = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('SUBTRACT', m.math('MULTIPLY', u, 11.0), m.math('MULTIPLY', a, 2.6)), m.math('MULTIPLY', n, .5))), .5))
    ve = m.math('MULTIPLY', m.math('EXPONENT', m.math('MULTIPLY', m.math('POWER', m.math('DIVIDE', vs, .085), 2.0), -1.0)), m.math('LESS_THAN', a, .95))
    vein = m.math('MAXIMUM', rib, m.math('MULTIPLY', ve, .55))
    oi = m.n('ShaderNodeObjectInfo')
    dead = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    t = m.math('ADD', m.math('MULTIPLY', n, .75), m.math('MULTIPLY', u, .25))
    green = m.ramp(t, [(.26, hexc('10240a')), (.48, hexc('2c5a14')), (.66, hexc('5e8e22')), (.88, hexc('b4c848'))])
    brown = m.ramp(t, [(.26, hexc('1e1006')), (.50, hexc('6a4216')), (.80, hexc('c89a48'))])
    col = mix(m, dead, green, brown)
    col = mix(m, m.math('MULTIPLY', vein, .72), col, hexc('d8dc7a'))
    col = mix(m, m.math('MULTIPLY', m.math('POWER', a, 9.0), .8), col, hexc('a04a1c'))                                                  # a rusty hem
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', vein, .9), m.math('MULTIPLY', n, .6)), 'Strength': .8, 'Distance': 1.6})
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', vein, .85), .035), m.math('MULTIPLY', oi.outputs['Alpha'], m.math('SUBTRACT', 1.1, m.math('MULTIPLY', u, .6))))
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .42, 'Specular IOR Level': .5, 'Coat Weight': .25, 'Coat Roughness': .3, 'Normal': bp.outputs[0], 'Emission Color': hexc('d8f04a'), 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': m.ramp(vein, [(.0, hexc('b8d030')), (1.0, hexc('4a7a14'))]), 'Normal': bp.outputs[0]})
    x = m.n('ShaderNodeMixShader', {0: .38})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(tr.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


class Frond:
    NU, NV = 46, 15

    def __init__(self, name, mat, seed):
        U, V = np.meshgrid(np.linspace(0, 1, self.NU), np.linspace(-1, 1, self.NV), indexing='ij')
        self.U, self.V, self.seed = U, V, seed
        F = [(i * self.NV + j, i * self.NV + j + 1, (i + 1) * self.NV + j + 1, (i + 1) * self.NV + j) for i in range(self.NU - 1) for j in range(self.NV - 1)]
        self.o = B.mesh(name, np.zeros((self.NU * self.NV, 3)), F, mat, True)
        a = self.o.data.attributes.new('k', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', np.stack([U, V, U * 0 + seed], -1).astype(np.float32).ravel())
        self.o.modifiers.new('s', 'SOLIDIFY').thickness = 1.1

    def lay(self, phi, r0, ang, ln, w, cup, light, dead, wave=0.0):
        """phi = where it stands round the middle, ang = its angle from upright along its length (outwards +)"""
        u = np.linspace(0, 1, self.NU)
        st = ln / (self.NU - 1)
        rr = r0 + np.cumsum(np.sin(ang)) * st
        zz = np.cumsum(np.cos(ang)) * st
        c, s = math.cos(phi), math.sin(phi)
        prof = w * np.sin(math.pi * np.clip(u * .95 + .045, 0, 1) ** .78) ** .72 * (1 - .25 * u)
        U, V = self.U, self.V
        P = np.stack([c * rr, -s * rr, zz], 1)[:, None] + np.array([s, c, 0.0]) * (V * prof[:, None])[..., None]
        out = np.stack([c * np.cos(ang), -s * np.cos(ang), -np.sin(ang)], 1)[:, None]                                                     # the outer face
        hem = np.sin(U * 23 + self.seed * 3 + V * 2) * np.abs(V) ** 3
        P = P + out * ((-cup * prof[:, None] * (V ** 2) + (1.0 + 2.6 * wave) * hem - .9 * np.exp(-(V / .12) ** 2) * -1)[..., None])
        self.o.data.vertices.foreach_set('co', P.astype(np.float32).ravel())
        self.o.data.update()
        self.o.color = (float(dead), 1, 1, float(light))


def bud(near):
    def f(quick):
        import treantwild as V
        px = S.scene(*V.BUDBOX, quick, tilt=ELEV, samples=24, bounces=4, px=1.5)
        grove_light()
        hold_floor()
        mat, bark, tf = sepal(), wood('bark', **BOSS_BARK), turf()
        lamp = B.light('POINT', (0, 0, 46), hexc('f0f060'), 0, 9)
        r = random.Random(5)
        L_ = []
        for ring, (n, ln, w, off) in enumerate(((5, 100, 27, .35), (6, 92, 25, .0), (6, 46, 15, .5))):
            for i in range(n):
                L_.append((Frond(f'fr{ring}{i}', mat, ring * 10 + i), ring, TAU * (i + off) / n + r.uniform(-.06, .06), ln * r.uniform(.94, 1.06), w))
        rt = [(Root(f'rt{i}', bark, 40, 22, i + 5, 3, 1.2, .3, 5, 60, 2), TAU * (i + r.uniform(-.3, .3)) / 11, r.uniform(38, 60), r.uniform(3.2, 5.4), r.uniform(-.6, .6)) for i in range(11)]
        sd = [(sod(f'sd{i}', r.uniform(7, 12), r.uniform(4, 6), tf, i), TAU * (i + r.uniform(-.3, .3)) / 12, r.uniform(30, 42), r.uniform(.4, .9), r.uniform(0, 6)) for i in range(12)]

        def update(t):
            up, op, pulse, wilt = V.bud_state(t)
            u = np.linspace(0, 1, Frond.NU)
            for o, ring, phi, ln, w in L_:
                q = clamp(op * 1.25 - (.0, .12, .22)[2 - ring] * 1.0)
                q = q * q * (3 - 2 * q)
                shut = np.interp(u, [0, .22, .55, 1], ([.62, .34, -.30, -.62], [.80, .42, -.26, -.50], [1.0, .7, .1, -.15])[ring])
                wide = np.interp(u, [0, .25, .6, 1], ([.72, .85, 1.35, 2.30], [.95, 1.15, 1.70, 2.45], [1.2, 1.5, 1.9, 2.4])[ring])
                ang = shut * (1 - q) + wide * q + .75 * wilt * u ** 1.4 + .03 * math.sin(t * 24 + phi) * pulse
                g = out3(clamp(up * 1.15 - .05 * ring))
                o.lay(phi, (4, 8, 14)[ring] * (.5 + .5 * g) + 3 * q, ang, ln * g + .1, w * (.45 + .55 * g) * (1 + .08 * pulse), .42 - .30 * q, .12 + 1.2 * pulse + 1.6 * math.exp(-((t - .62) / .10) ** 2), wilt * .9, q + wilt)
                o.o.hide_render = g < .05
                o.o.visible_camera = (math.sin(phi) > .05) == near
            for o, a, ln, w, bend in rt:
                k = np.linspace(0, 1, 40)
                g = out3(up) * (1 - .8 * smooth(clamp((t - 1.0) / .45)))
                b = a + bend * k ** 1.4
                R = 10 + (ln - 10) * k * g
                o.lay(np.stack([np.cos(b) * R, -np.sin(b) * R / 1.0, 6 * np.sin(k * 2.6 + .4) * (1 - k) + 1 - 4 * k ** 3], 1), w * (1 - k ** 1.5) * g, .8 * pulse + .2, t)
                o.o.visible_camera = (math.sin(a) > .05) == near
            for o, a, rad, lean, sp in sd:
                g = out3(clamp(up * 1.4))
                tilt_out(o, Vector((math.cos(a) * rad * (.6 + .4 * g), -math.sin(a) * rad * (.6 + .4 * g), -4 + 6 * g)), -a, -lean * g, sp, max(.01, g * (1 - .9 * smooth(clamp((t - 1.0) / .45)))))
                o.visible_camera = (math.sin(a) > .05) == near
            lamp.data.energy = 5e4 * pulse + 1.6e5 * math.exp(-((t - .62) / .10) ** 2) + 1.2e4 * op * (1 - wilt)
        ts, im = S.run(V.JOBS['elder-treant-bud']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Bark Guard
OAK = (hexc('ffd84a'), hexc('f0a024'), hexc('d87818'), hexc('b8b030'))


def oak_leaf(i, mat):
    """lobed like an oak's; 1 long, lying along +x"""
    n = 26
    V = []
    for a in range(n + 1):
        u = a / n
        w = (.27 * math.sin(math.pi * min(1, u * .92 + .05) ** .82) ** .75 * (1 + .34 * math.cos(u * TAU * 3.6 + .6)) + .012) * (u < .995)
        for s in (-1, -.5, 0, .5, 1):
            V.append((u - .5, s * w, (.22 + .1 * i) * (u - .5) ** 2 + abs(s) * w * .40 - .02))
    F = [(a * 5 + b, a * 5 + b + 1, (a + 1) * 5 + b + 1, (a + 1) * 5 + b) for a in range(n) for b in range(4)]
    o = B.mesh(f'oak{i}', V, F, mat, True)
    o.hide_render = True
    return o


def wreath(quick):
    """time: 0..1 it grows and bows together; 10..11 once round while it stands; 20..21 it sags"""
    import treantwild as V
    px = S.scene(*V.GUARDBOX, quick, tilt=ELEV, samples=22, bounces=3, px=1.5)
    forest_day()
    hold_floor()
    bark, thin = wood('bark', **{**BOSS_BARK, 'sap': hexc('ffb030')}), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('ffb030'))
    forms = [oak_leaf(i, foliage(f'oak{i}', OAK)) for i in range(3)]
    r = random.Random(3)
    W = []
    n = 90
    for pts, w, i, sd in V.WREATH:
        main = Root(f'm{i}', bark, n, 34, 30 + i, 3, 1.6, .32, w, 230, 4)
        wind = [Root(f'w{i}{j}', thin, n, 12, 60 + 5 * i + j, 2, 1.4, .2, w * .3, 230, 1) for j in range(2)]
        c = np.asarray(pts, np.float64)
        dep = 10 + 5 * (i % 5)
        P0 = np.stack([c[:, 0], dep + 0 * c[:, 0] + 5 * np.sin(np.linspace(0, 5, len(c)) + i), -c[:, 1] / UP], 1)
        lv = []
        for j in range(46):
            q0 = .10 + .89 * (j + r.random()) / 46
            lv.append((Leaf(i * 100 + j, forms, r), q0, r.uniform(-1.9, 1.9), r.uniform(13, 22) * (.8 + .35 * q0), r.uniform(.2, 1.1)))
        W.append((main, wind, P0, w, i, sd, lv))

    def update(q):
        gq, ph, sag = (out3(clamp(q)), 0, 0) if q < 5 else (1.0, q - 10, 0) if q < 15 else (1.0, 0, q - 20)
        for main, wind, P0, w, i, sd, lv in W:
            g = clamp(gq * 1.15 - .03 * (i % 5))
            P = grown(P0, g, n)
            k = np.linspace(0, 1, n)
            P[:, 0] += 1.8 * np.sin(TAU * ph + i * 1.3 + k * 2) * (k * g) ** 1.4 + sd * 34 * sag * (k * g) ** 1.5
            P[:, 2] += 1.1 * np.sin(TAU * ph + i + 1) * (k * g) ** 1.4 - 46 * sag * (k * g) ** 1.6
            tp = (1 - .80 * k * g) * np.clip((1 - k) / .10, 0, 1) ** .7
            ww = w * tp * (g > .03) + .02
            sap = .5 + .3 * math.sin(TAU * ph) + 1.6 * math.exp(-((q - .7) / .2) ** 2) * (q < 5)
            main.lay(P, ww, sap * (1 - sag), ph + .1 * i)
            for j, o in enumerate(wind):
                o.lay(winding(P, ww, i + j * math.pi, 2.6 + .5 * j, 1.05), ww * .34, sap * .7 * (1 - sag), ph)
            T, N, M = frames(P)
            for o, q0, side, sz, tw in lv:
                a = q0 / max(g, .01)
                if a > .99 or q0 < .02:
                    o.o.hide_render = True
                    continue
                m = int(a * (n - 1))
                s = clamp((g - q0) * 7) * (1 - clamp(sag * 1.7 - .7 * ((q0 * 37) % 1)))
                out = N[m] * math.cos(side + i) + M[m] * math.sin(side + i)
                out = out + np.array([0, -.55, .10])
                out /= np.linalg.norm(out)
                fl = .16 * math.sin(TAU * (ph * 2) + q0 * 40)
                o.at(P[m] + out * ww[m] * .8, out + T[m] * tw + np.array([0, 0, fl]), np.array([.15 * sd, -1.0, .55]) + out * .2, sz * s)
    ts, im = S.run(V.WREATH_POSES, update, quick)
    return ts, px, im


def heartwood():
    """a slice of an old tree. rest = (x, z on the whole disc / its radius, distance to the nearest cleft); object colour alpha = the resin in it"""
    m = B.Mat('heart')
    c = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'rest').outputs['Vector']})
    x, z, d = c.outputs[0], c.outputs[1], c.outputs[2]
    p = m.n('ShaderNodeCombineXYZ', {0: x, 1: z, 2: 0.0}).outputs[0]
    w = m.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 1.5, 'Detail': 3.0}).outputs[0]
    rho = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeCombineXYZ', {0: m.math('ADD', x, .10), 1: m.math('MULTIPLY', m.math('SUBTRACT', z, .06), 1.12), 2: 0.0}).outputs[0]}, operation='LENGTH').outputs['Value']
    rho = m.math('ADD', rho, m.math('MULTIPLY', m.math('SUBTRACT', w, .5), .22))
    ring = m.math('POWER', m.math('FRACT', m.math('MULTIPLY', m.math('POWER', rho, .85), 13.0)), 3.0)                                      # early wood pale, late wood dark
    ang = m.math('ARCTAN2', z, x)
    ray = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', ang, 14.0), 1: m.math('MULTIPLY', rho, 1.6), 2: 0.0}).outputs[0], 'Scale': 1.0, 'Detail': 5.0}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 22.0, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    t = m.math('ADD', m.math('ADD', m.math('MULTIPLY', ray, .5), m.math('MULTIPLY', f, .3)), m.math('MULTIPLY', rho, .22))
    col = m.ramp(t, [(.28, hexc('7a4218')), (.48, hexc('c8843c')), (.68, hexc('ecbc74')), (.90, hexc('ffe6b4'))])
    col = mix(m, m.math('MULTIPLY', ring, .62), col, hexc('6a3410'))
    col = mix(m, m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', .34, rho), 0.0), 1.6), col, hexc('8a3c12'))                       # the red heart
    near = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('DIVIDE', d, m.math('ADD', .008, m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', w, .36), 0.0), .10)))), 0.0)
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', near, 1.4), 1.0), col, hexc('2a0e04'))
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('POWER', near, 1.2), 2.6), m.math('MULTIPLY', m.math('EXPONENT', m.math('MULTIPLY', rho, -9.0)), 1.1)), m.n('ShaderNodeObjectInfo').outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', ring, -.7), m.math('MULTIPLY', ray, .6)), m.math('MULTIPLY', near, 1.5)), 'Strength': .75, 'Distance': 1.3})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .46, 'Coat Weight': .35, 'Coat Roughness': .25, 'Normal': bp.outputs[0], 'Emission Color': m.ramp(near, [(.0, hexc('ff6a0c')), (.7, hexc('ff9a24')), (1.0, hexc('ffc85a'))]), 'Emission Strength': e}).outputs[0])


CLEFTS = (.20, 1.05, 2.60, 3.45, 5.10)


def wedges(R, th, mat):
    """the disc in the pieces it will split into; each lies in the plane x-z, its face toward -y"""
    out = []
    for i, a0 in enumerate(CLEFTS):
        a1 = CLEFTS[(i + 1) % len(CLEFTS)] + (TAU if i == len(CLEFTS) - 1 else 0)
        na, nr = 40, 26
        V, K = [], []
        A, Q = np.meshgrid(np.linspace(0, 1, na), np.linspace(.0, 1, nr), indexing='ij')
        aa = a0 + (a1 - a0) * A
        rad = Q * R * (1 + .035 * np.sin(aa * 3 + 1) + .02 * np.sin(aa * 7))
        aa = aa + .06 * np.sin(Q * 9 + i) * (1 - np.abs(A * 2 - 1)) * 0 + .05 * np.sin(Q * 8 + np.where(A < .5, i, (i + 1) % 5) * 2) * np.abs(A * 2 - 1) ** 2
        x, z = np.cos(aa) * rad, np.sin(aa) * rad
        edge = np.minimum(A, 1 - A) * (a1 - a0) * Q                            # distance to a cleft, in radii
        dome = 3.2 * (1 - Q ** 2)
        for y, k in ((-th / 2, -1), (th / 2, 1)):
            V.append(np.stack([x, y + k * dome + (.9 * np.exp(-(edge / .05) ** 2) * (Q > .08)) * -k, z], -1).reshape(-1, 3))
            K.append(np.stack([x / R, z / R, np.where(Q < .02, 0, edge / np.maximum(1, 1)) + np.clip(Q - .82, 0, 1) * .2], -1).reshape(-1, 3))
        m = na * nr
        F = []
        for s in (0, 1):
            for u in range(na - 1):
                for v in range(nr - 1):
                    q = [u * nr + v, (u + 1) * nr + v, (u + 1) * nr + v + 1, u * nr + v + 1]
                    F.append([m * s + c for c in (q if s == 0 else q[::-1])])
        for v in range(nr - 1):
            F.append([v, v + 1, m + v + 1, m + v])
            F.append([(na - 1) * nr + v + 1, (na - 1) * nr + v, m + (na - 1) * nr + v, m + (na - 1) * nr + v + 1])
        for u in range(na - 1):
            F.append([(u + 1) * nr + nr - 1, u * nr + nr - 1, m + u * nr + nr - 1, m + (u + 1) * nr + nr - 1][::-1])
        o = B.mesh(f'wd{i}', np.concatenate(V), F, mat, True)
        a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', np.concatenate(K).astype(np.float32).ravel())
        e = o.modifiers.new('e', 'EDGE_SPLIT')
        e.split_angle = math.radians(40)
        out.append((o, (a0 + a1) / 2))
    return out


def hedge(quick):
    """the plaited roots before his feet and the shield they hold. time as in wreath"""
    import treantwild as V
    px = S.scene(*V.GUARDBOX, quick, tilt=ELEV, samples=26, bounces=3, px=1.5)
    forest_day()
    hold_floor()
    pal = {**BOSS_BARK, 'sap': hexc('ffb030')}
    bark, thin, rind = wood('bark', **pal), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('ffb030')), wood('rind', hexc('1a0e08'), hexc('5a3a24'), hexc('a88058'), hexc('ffb030'), moss=hexc('7a9a26'))
    forms = [oak_leaf(i, foliage(f'oak{i}', OAK)) for i in range(3)]
    lamp = B.light('POINT', (V.SX, -40, 40), hexc('ffb040'), 0, 10)
    r = random.Random(9)
    n = 130
    plait = [Root(f'pl{j}', bark if j != 1 else thin, n, 34, 80 + j, 3, 1.4, .30, 8, 260, 4) for j in range(3)]
    fine = [Root(f'pf{j}', thin, n, 12, 90 + j, 2, 1.4, .2, 3, 260, 1) for j in range(3)]
    ps = wedges(V.SR, 10, heartwood())
    rim = [Root(f'ri{i}', rind, 60, 22, 40 + i, 2, 1.0, .34, 6, 90, 3) for i in range(len(ps))]
    arms = [Root(f'ar{i}', bark if i % 2 else thin, 70, 18, 70 + i, 3, 1.6, .3, 4, 130, 2) for i in range(3)]
    lv = [(Leaf(j, forms, r), r.uniform(0, 1), r.randrange(3), r.uniform(12, 19), r.uniform(-1, 1)) for j in range(44)]
    rl = [(Leaf(100 + j, forms, r), i, r.uniform(0, 1), r.uniform(12, 18), r.uniform(-1.0, 1.0)) for j, i in enumerate([0, 1, 1, 2, 2, 2, 3, 3, 4, 4, 0, 1, 2, 3])]
    base = Matrix.Rotation(.62, 4, 'Z') @ Matrix.Rotation(-.12, 4, 'X')          # its face looks past the viewer toward the enemy

    def update(q):
        gq, ph, off = (clamp(q), 0, 0) if q < 5 else (1.0, q - 10, 0) if q < 15 else (1.0, 0, q - 20)
        g = out3(clamp(gq / .72))
        k = np.linspace(0, 1, n)
        a = np.radians(176 - 146 * k * max(g, .02))
        ways = []
        for j, o in enumerate(plait):
            p = TAU * 3.1 * k * max(g, .02) + j * TAU / 3
            R = 100 + 5.0 * np.cos(p)
            P = np.stack([np.cos(a) * R, -(4 / FL + np.sin(a) * R * .86) * 1.0, 11 + 9 * np.sin(p) + 1.0 * np.sin(TAU * ph + k * 6) - 34 * off ** 1.5], 1)
            w = 7.4 * np.sin(math.pi * np.clip(k * .94 + .03, 0, 1)) ** .35 * (g > .03) + .02
            sap = .5 + .3 * math.sin(TAU * ph)
            o.lay(P, w, sap * (1 - off), ph + j * .3)
            fine[j].lay(winding(P, w, j * 2, 5.5, 1.04), w * .26, sap * (1 - off), ph)
            ways.append((P, w))
        for o, q0, j, sz, tw in lv:
            P, w = ways[j]
            i = int(q0 * (n - 1))
            o.at(P[i] + np.array([0, -.5, .8]) * w[i], np.array([tw, -.35, .75]), np.array([tw * .3, -1, .5]), sz * clamp((g - q0) * 6 + .0) * (1 - clamp(off * 2 - q0)))
        su = out3(clamp((gq - .32) / .40))
        M = Matrix.Translation((V.SX + 30 * (1 - su), -58, (-V.SY + 1.4 * math.sin(TAU * ph)) / UP - 6)) @ base @ Matrix.Scale(.55 + .45 * su, 4)
        light = .55 + .30 * math.sin(TAU * ph) + 2.2 * math.exp(-((gq - .75) / .14) ** 2) * (q < 5) + 2.6 * math.exp(-off * 9) * (off > 0)
        for i, (o, am) in enumerate(ps):
            d = off ** .8 * (34 + 10 * (i % 2)) + 1.4 * (off > 0)
            F = Matrix.Translation((math.cos(am) * d, -10 * off * (1 + i % 3), math.sin(am) * d * .6 - 92 * off ** 2)) @ Matrix.Rotation(off * (1.6 if i % 2 else -1.8), 4, 'Y') @ Matrix.Rotation(off * (1.2 - i * .5), 4, 'X')
            o.hide_render = su < .04
            o.matrix_world = M @ F
            o.color = (1, 1, 1, light)
            a0, a1 = CLEFTS[i], CLEFTS[(i + 1) % 5] + (TAU if i == 4 else 0)
            b = np.linspace(a0 + .03, a1 - .03, 60)
            C = np.stack([np.cos(b) * V.SR * 1.03, 0 * b - 1, np.sin(b) * V.SR * 1.03, 0 * b + 1], 1) @ np.array((M @ F)).T
            rim[i].lay(C[:, :3], (6.4 + .9 * np.sin(b * 9)) * np.clip(np.minimum(b - a0, a1 - b) / .08, .3, 1) ** .4 * su + .01, light * .5, ph)
            for lf, ii, q0, sz, tw in rl:
                if ii == i:
                    m = int(q0 * 59)
                    od = np.array(((M @ F).to_3x3() @ Vector((math.cos(b[m]), -.6, math.sin(b[m])))))
                    lf.at(C[m, :3] + od * 5, od + np.array([0, 0, tw * .7]), np.array([0, -1, .4]), sz * su * (1 - clamp(off * 2)))
        for i, o in enumerate(arms):                                          # they climb out of the plait and hold it
            e = np.linspace(0, 1, 70)
            b = np.radians((-118, -84, -52, -150, -20)[i]) + e * (1.5, .9, 1.7, -.7, 1.0)[i]
            foot = np.array([V.SX - 44 + 26 * i, -86 - 8 * (i % 2), 6.0])
            ring_ = np.stack([np.cos(b) * V.SR * 1.08, 0 * b - 9, np.sin(b) * V.SR * 1.08, 0 * b + 1], 1) @ np.array(M).T
            s = np.clip(e / .45, 0, 1)[:, None]
            s = s * s * (3 - 2 * s)
            P = foot * (1 - s) + ring_[:, :3] * s + np.array([0, -7, 0]) * np.sin(math.pi * s)
            P[:, 2] -= 60 * off ** 1.4
            o.lay(P, 4.4 * (1 - e) ** .6 * clamp(su * 1.4) * (1 - off) ** .5 + .01, light * .4, ph)
        lamp.data.energy = 3e4 * light * su * (1 - off)
    ts, im = S.run(V.WREATH_POSES, update, quick)
    return ts, px, im


def chips(quick):
    """four pieces of bark, twelve pictures of each turning over"""
    px = S.scene(40, 40, 20, 20, quick, samples=24, bounces=2, px=2)
    forest_day()
    mats = [wood('bark', **BOSS_BARK), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('ffb030'))]
    P = [Root(f'c{i}', mats[i % 2], 30, 24, i, 3, .6, .45, 5, 30, 1) for i in range(4)]

    def update(q):
        i, k = divmod(int(q), 12)
        e = np.linspace(-1, 1, 30)
        for j, o in enumerate(P):
            o.lay(np.stack([e * 14, 2.4 * e ** 2, 0 * e], 1), (4.4 + .6 * j) * (1 - np.abs(e) ** 3.5) ** .5 + .05, flat=.38)
            o.o.hide_render = j != i
            o.o.matrix_world = Euler((k * TAU / 12, .35 * math.sin(k * TAU / 12 + i), .7 * math.sin(k * TAU / 12))).to_matrix().to_4x4()
    ts, im = S.run(range(48), update, quick)
    return ts, px, im


SCENES = {'treant-stones': stones, 'treant-bud-far': bud(False), 'treant-bud-near': bud(True), 'treant-wreath': wreath, 'treant-hedge': hedge, 'treant-chips': chips}
