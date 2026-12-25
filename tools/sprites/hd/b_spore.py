"""Hollow Maw. The toadstools of the plague: ragged hoods the colour of old blood over glowing gills, sores in them that fill with fire until they burst; the torn pieces of them;
and his talons of bone, with the lips of the wounds they leave in the air and the furrows in the ground."""
import math
import random

import numpy as np
from mathutils import Euler, Matrix

import solid as B
import studio as S
from b_beasts import mix
from b_ground import hold_floor
from b_roots import ELEV, FL, Root, attr
from kit import TAU, hexc, sample


def swamp(k=1.0):
    S.sky(hexc('ffd8d0') * .55 * k, hexc('8a3040') * .42 * k, hexc('1c0408'), 1.0, ((-2.3, .5, .14, .6, (6, 5.2, 5)), (-.7, .35, .16, .5, (2.6, 1.4, 1.4)), (1.4, .7, .3, .3, (3, 1.4, 1.0))))
    B.light('SUN', (-70, -70, 95), hexc('fff0e4'), 3.8 * k)
    B.light('SUN', (80, 60, 30), hexc('ff4a30'), 2.6 * k)


def skin(name='cap'):
    """k = (streak, how near the rim, blister). object colour alpha = how full it is"""
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    st, rim, bl = k.outputs[0], k.outputs[1], k.outputs[2]
    co = attr(m, 'rest').outputs['Vector']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 3.2, 'Detail': 8.0, 'Roughness': .66, 'Distortion': .6}).outputs[0]
    full = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .55), m.math('MULTIPLY', st, .25)), m.math('MULTIPLY', rim, .22)), [(.26, hexc('0a0106')), (.46, hexc('26020e')), (.64, hexc('5a0816')), (.86, hexc('a82028'))])
    sac = m.math('MINIMUM', m.math('MULTIPLY', bl, 2.2), 1.0)
    col = mix(m, sac, col, m.ramp(bl, [(.15, hexc('12020a')), (.55, hexc('4a0610')), (.95, hexc('a81818'))]))
    vein = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', n, .5)), 34.0)), 0.0), 1.6)
    e = m.math('ADD', m.math('MULTIPLY', m.math('POWER', bl, 1.6), m.math('ADD', .10, m.math('MULTIPLY', full, 2.8))), m.math('MULTIPLY', vein, m.math('ADD', 1.0, m.math('MULTIPLY', full, 3.2))))
    e = m.math('ADD', m.math('ADD', e, m.math('MULTIPLY', full, .05)), m.math('MULTIPLY', m.math('POWER', rim, 9.0), m.math('ADD', .22, m.math('MULTIPLY', full, .75))))
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .60, 'Distance': .09})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .48, 'Coat Weight': .30, 'Coat Roughness': .22, 'Subsurface Weight': .12, 'Subsurface Radius': (1.0, .25, .12), 'Subsurface Scale': .18, 'Normal': bp.outputs[0],
                                         'Emission Color': m.ramp(bl, [(.0, hexc('ff2414')), (.7, hexc('ff3a1c')), (1.0, hexc('ff8a48'))]), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def gills(name='gills'):
    m = B.Mat(name)
    full = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    st = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']}).outputs[0]
    col = m.ramp(st, [(.2, hexc('5a1418')), (.8, hexc('ffb49a'))])
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .6, 'Emission Color': hexc('ff4a24'), 'Emission Strength': m.math('MULTIPLY', m.math('POWER', st, 2.0), m.math('ADD', .5, m.math('MULTIPLY', full, 1.6)))}).outputs[0])


def stalk(name='stalk'):
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    gr = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': attr(m, 'rest').outputs['Vector'], 'Scale': (9, 9, .9)}).outputs[0], 'Scale': 1.0, 'Detail': 7.0, 'Roughness': .65}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', gr, .8), m.math('MULTIPLY', k.outputs[1], .25)), [(.30, hexc('12060e')), (.52, hexc('4a2a38')), (.80, hexc('a07a80'))])
    full = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', m.math('POWER', k.outputs[1], 5.0), m.math('ADD', .25, full))
    bp = m.n('ShaderNodeBump', {'Height': gr, 'Strength': .5, 'Distance': .05})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .55, 'Subsurface Weight': .2, 'Subsurface Scale': .1, 'Normal': bp.outputs[0], 'Emission Color': hexc('ff4a24'), 'Emission Strength': e}).outputs[0])


class Toad:
    """a toadstool: rim radius 1, its foot at the origin; full 0..1 = how swollen"""
    NU, NV = 200, 60

    def __init__(self, i, mats, high, tall, seed):
        cap, gl, st = mats
        self.high, self.tall, self.seed = high, tall, seed
        r = random.Random(seed)
        A, V = np.meshgrid(np.arange(self.NU) * TAU / self.NU, np.linspace(0, 1, self.NV), indexing='ij')           # V 0 crown .. 1 rim
        self.A, self.V = A, V
        self.bl = []
        while len(self.bl) < 15:                                             # sores, none on top of another
            a, v, q = r.uniform(0, TAU), math.sqrt(r.uniform(.10, .74)), r.uniform(.035, .095)
            if all(math.hypot(math.cos(a) * v - math.cos(b) * w, math.sin(a) * v - math.sin(b) * w) > (q + p) * 1.15 for b, w, p in self.bl):
                self.bl.append((a, v, q))
        self.wob = sample('cloud', (A / TAU).astype(np.float32), (A * 0 + seed * .37).astype(np.float32), seed)
        self.lump = sample('cloud', (A / TAU).astype(np.float32), (V * .5 + seed * .2).astype(np.float32), seed + 1)
        streak = sample('ridge', (A / TAU * 3).astype(np.float32), (V * .25 + seed * .1).astype(np.float32), seed + 2)
        F = [(a * self.NV + b, a * self.NV + b + 1, ((a + 1) % self.NU) * self.NV + b + 1, ((a + 1) % self.NU) * self.NV + b) for a in range(self.NU) for b in range(self.NV - 1)]
        self.cap = B.mesh(f'cap{i}', np.zeros((self.NU * self.NV, 3)), F, cap, True)
        bl = np.zeros_like(A)
        for a, v, q in self.bl:
            d = np.hypot((np.cos(A) * V - math.cos(a) * v), (np.sin(A) * V - math.sin(a) * v)) / q
            bl = np.maximum(bl, np.sqrt(np.clip(1 - d * d, 0, 1)))
        self.blm = bl
        # gills: a fan of folds under the rim
        self.gl = B.mesh(f'gl{i}', np.zeros((self.NU * 2 * 6, 3)), [(a * 6 + b, ((a + 1) % (self.NU * 2)) * 6 + b, ((a + 1) % (self.NU * 2)) * 6 + b + 1, a * 6 + b + 1) for a in range(self.NU * 2) for b in range(5)], gl, True)
        self.st = Root(f'st{i}', st, 60, 30, seed, 0, .6, 0, .3, tall * 4, 2, .5)
        self.sk = B.mesh(f'sk{i}', np.zeros((60 * 6, 3)), [(a * 6 + b, ((a + 1) % 60) * 6 + b, ((a + 1) % 60) * 6 + b + 1, a * 6 + b + 1) for a in range(60) for b in range(5)], st, True)
        for o, k in ((self.cap, np.stack([streak, V, bl], -1)), (self.gl, np.stack([(np.arange(self.NU * 2)[:, None] % 2) * np.ones((1, 6)), np.ones((self.NU * 2, 6)), np.zeros((self.NU * 2, 6))], -1)), (self.sk, np.ones((60, 6, 3)) * (.7, .6, 0))):
            at = o.data.attributes.new('k', 'FLOAT_VECTOR', 'POINT')
            at.data.foreach_set('vector', k.astype(np.float32).ravel())
        at = self.cap.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', np.stack([np.cos(A) * V + seed, np.sin(A) * V, V], -1).astype(np.float32).ravel())
        at = self.sk.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', np.zeros((360, 3), np.float32).ravel())
        self.parts = [self.cap, self.gl, self.sk, self.st.o]

    def pose(self, full, lean=0.0, scale=1.0):
        A, V, h = self.A, self.V, self.high * (1 + .12 * full)
        rim = (1 + .16 * (self.wob - .5) + .03 * np.sin(A * 5 + self.seed)) * (1 + .06 * full)
        tat = np.clip(np.sin(A * 9 + self.seed) + .7 * np.sin(A * 14 + self.seed * 2.3), 0, 2) ** 1.5                 # the hem hangs down in rags
        R = np.sin(np.minimum(V * 1.82, 3)) ** (.95 - .22 * full) * rim * (1 + .025 * np.sin(A * 22 + self.seed) * V ** 2)
        Z = h * (.62 * (1 - V) ** 1.7 + .38 * np.cos(V * math.pi * .5) ** (.9 - .2 * full)) * (1 + .20 * (self.lump - .5) * (1 - V)) - .12 * V ** 9 - .17 * tat * V ** 10 + .05 * np.sin(A * 3 + self.seed) * V ** 2
        n = np.stack([np.cos(A) * V, np.sin(A) * V, np.sqrt(np.clip(1.15 - V * V, .1, 2)) * .7], -1)
        P = np.stack([np.cos(A) * R, np.sin(A) * R, Z + self.tall], -1) + n * (self.blm * (.035 + .085 * full))[..., None]
        P[..., 0] += .26 * h * np.maximum(1 - V / .75, 0) ** 1.6 * (1 if self.seed % 2 else -1)                      # the tip of the hood droops
        ga = np.arange(self.NU * 2) * TAU / (self.NU * 2)
        gv = np.linspace(0, 1, 6)
        rr = np.interp(ga, np.arange(self.NU + 1) * TAU / self.NU, np.r_[rim[:, 0], rim[0, 0]])
        g = np.stack([(np.cos(ga)[:, None] * (.20 + .76 * gv) * rr[:, None]), (np.sin(ga)[:, None] * (.20 + .76 * gv) * rr[:, None]), self.tall + .10 - .16 * gv[None] ** 2 + (np.arange(self.NU * 2) % 2)[:, None] * -.07 * np.sin(np.pi * np.clip(gv * .9 + .08, 0, 1))[None] + .05 * np.sin(ga * 3 + self.seed)[:, None] * gv ** 2], -1)
        sa = np.arange(60) * TAU / 60
        sv = np.linspace(0, 1, 6)
        zs = self.tall * .70
        s = np.stack([np.cos(sa)[:, None] * (.24 + .20 * sv ** 1.4 + .04 * np.sin(sa * 7)[:, None] * sv), np.sin(sa)[:, None] * (.24 + .20 * sv ** 1.4 + .04 * np.sin(sa * 7)[:, None] * sv), zs - .20 * sv + .05 * np.sin(sa * 11 + 1)[:, None] * sv ** 2], -1)
        bend = lambda q: q + np.stack([lean * (np.maximum(q[..., 2], 0) / self.tall) ** 1.6 * self.tall, q[..., 2] * 0, -abs(lean) * .12 * q[..., 2]], -1)
        for o, q in ((self.cap, P), (self.gl, g), (self.sk, s)):
            o.data.vertices.foreach_set('co', (bend(q) * scale).astype(np.float32).ravel())
            o.data.update()
        k = np.linspace(0, 1, 60)
        self.st.lay(bend(np.stack([k * 0, k * 0, k * (self.tall + .12) - .06], 1)) * scale, (.21 + .16 * (1 - k) ** 3 + .03 * np.sin(k * 8 + self.seed)) * (1 + .16 * full) * scale, full)
        for o in self.parts:
            o.color = (1, 1, 1, full)

    def show(self, on):
        for o in self.parts:
            o.hide_render = not on


def toads(quick):
    """time = kind * 10 + how swollen, 0..4"""
    import hollowmaw as V
    px = S.scene(*V.TOADBOX, quick, tilt=ELEV, samples=36, bounces=5, px=2)
    swamp()
    hold_floor()
    mats = skin(), gills(), stalk()
    T_ = [Toad(i, mats, h, tall, seed) for i, (h, tall, lean, seed) in enumerate(V.KINDS)]
    turf_ = S.stone('mould', hexc('060204'), hexc('1c0c0f'), hexc('4a2a28'), .16)
    r = random.Random(4)
    clods = [(S.rock(f'cl{i}', r.uniform(2, 5), turf_, i, .6, 2), TAU * i / 12 + r.uniform(-.2, .2), r.uniform(11, 18)) for i in range(12)]
    for o, a, q in clods:
        o.matrix_world = Matrix.Translation((math.cos(a) * q, math.sin(a) * q * 1.1, .5)) @ Matrix.Rotation(a * 7, 4, 'X')

    def update(q):
        i, f = int(q // 10), (q % 10) / 4
        for j, t in enumerate(T_):
            t.show(j == i)
        T_[i].pose(f, V.KINDS[i][2], V.TOAD)
    ts, im = S.run([10 * i + f for i in range(len(V.KINDS)) for f in range(5)], update, quick)
    return ts, px, im


def shreds(quick):
    """a torn piece of cap, turning over: three of them, eight pictures each"""
    px = S.scene(48, 48, 24, 24, quick, samples=24, bounces=4, px=2)
    swamp()
    cap = skin()
    P = []
    for i in range(3):
        nu, nv = 26, 14
        r = np.random.default_rng(i)
        u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
        ed = 1 - .30 * np.interp(np.arctan2(v, u), np.linspace(-math.pi, math.pi, 17), np.r_[(q := r.uniform(0, 1, 16)), q[0]])
        X, Y = u * ed * 13, v * ed * (7 + 2 * i)
        Z = -(X ** 2 + Y ** 2) * .035 + 1.3 * r.uniform(-1, 1, X.shape) * 0
        F = [(a * nv + b, (a + 1) * nv + b, (a + 1) * nv + b + 1, a * nv + b + 1) for a in range(nu - 1) for b in range(nv - 1)]
        o = B.mesh(f'sh{i}', np.stack([X, Y, Z], -1).reshape(-1, 3), F, cap, True)
        for nm, q in (('k', np.stack([r.random(X.shape) * .4, np.abs(u), np.clip(1 - np.hypot(u - .2, v) * 3, 0, 1)], -1)), ('rest', np.stack([u + i * 3, v, u * 0], -1))):
            o.data.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.astype(np.float32).ravel())
        o.modifiers.new('s', 'SOLIDIFY').thickness = 1.6
        P.append(o)

    def update(q):
        i, k = divmod(int(q), 8)
        for j, o in enumerate(P):
            o.hide_render = j != i
            o.matrix_world = Euler((k * TAU / 8 + .4, .5 + i, k * .5)).to_matrix().to_4x4()
            o.color = (1, 1, 1, .35)
    ts, im = S.run(range(24), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Blood Rend
def talon(quick):
    """a claw as long as a man; its point at the origin, coming from the left. three of them, turned a little each"""
    import hollowmaw as V
    px = S.scene(*V.TALONBOX, quick, samples=44, bounces=4, px=2)
    swamp()
    B.light('SUN', (20, -60, -60), hexc('ff5a30'), 2.4)
    mat = B.Mat('claw')
    u = mat.n('ShaderNodeSeparateXYZ', {0: attr(mat, 'k').outputs['Vector']}).outputs[1]
    gr = mat.n('ShaderNodeTexNoise', {'Vector': mat.n('ShaderNodeMapping', {'Vector': attr(mat, 'rest').outputs['Vector'], 'Scale': (.55, .55, .035)}).outputs[0], 'Scale': 1.0, 'Detail': 9.0, 'Roughness': .7}).outputs[0]
    t = mat.math('ADD', u, mat.math('MULTIPLY', mat.math('SUBTRACT', gr, .5), .55))
    col = mat.ramp(t, [(.10, hexc('14060a')), (.36, hexc('5a3226')), (.58, hexc('d8b88c')), (.95, hexc('fff2d8'))])
    groove = mat.math('POWER', mat.math('MAXIMUM', mat.math('SUBTRACT', 1.0, mat.math('MULTIPLY', mat.math('ABSOLUTE', mat.math('SUBTRACT', gr, .47)), 16.0)), 0.0), 2.0)
    col = mix(mat, mat.math('MULTIPLY', groove, .8), col, hexc('200608'))
    hot = mat.math('ADD', mat.math('MULTIPLY', mat.math('POWER', u, 14.0), 3.0), mat.math('MULTIPLY', groove, mat.math('MULTIPLY', mat.math('POWER', u, 2.0), 1.4)))
    bp = mat.n('ShaderNodeBump', {'Height': gr, 'Strength': .55, 'Distance': 1.2})
    body = mat.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .30, 'Coat Weight': .7, 'Coat Roughness': .1, 'Normal': bp.outputs[0], 'Emission Color': hexc('ff5a1c'), 'Emission Strength': hot})
    x = mat.n('ShaderNodeMixShader', {0: mat.math('MINIMUM', mat.math('MAXIMUM', mat.math('MULTIPLY', mat.math('SUBTRACT', u, .04), 3.2), 0.0), 1.0)})      # its root is lost in the speed of the blow
    mat.t.links.new(mat.n('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1])
    mat.t.links.new(body.outputs[0], x.inputs[2])
    mat.surface(x.outputs[0])
    o = Root('talon', mat.m, 120, 48, 3, 0, .15, 0, 10, 100, 0, .42)
    k = np.linspace(0, 1, 120)

    def update(i):
        P = np.stack([-94 * (1 - k), 6 * np.sin(k * 3), 30 * (1 - k) ** 1.7 * (1.0 + .12 * i) - 7 * np.sin(k * math.pi)], 1)
        w = 9.4 * np.clip(1 - k, 0, 1) ** .72 * (1 + .05 * np.sin(k * 40) * (1 - k)) + .12
        ridge = 1.0
        o.lay(P, w, 0, 0, flat=.74 * ridge)
    ts, im = S.run(range(3), update, quick)
    return ts, px, im


def lips(quick):
    """the torn edges of the five wounds in the air; time = how far they have closed, 0..1"""
    import hollowmaw as V
    px = S.scene(*V.RENDBOX, quick, samples=26, bounces=3, px=1.25)
    swamp()
    m = B.Mat('lip')
    k_ = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': attr(m, 'rest').outputs['Vector'], 'Scale': (.5, .5, .12)}).outputs[0], 'Scale': 1.0, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', k_.outputs[0], -.2)), [(.24, hexc('080104')), (.46, hexc('2a040c')), (.68, hexc('700c16')), (.90, hexc('d8402c'))])
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .8, 'Distance': 1.2})
    m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .16, 'Coat Weight': 1.0, 'Coat Roughness': .04, 'Normal': bp.outputs[0], 'Emission Color': hexc('ff2a14'), 'Emission Strength': m.math('MULTIPLY', m.math('POWER', k_.outputs[0], 1.5), 1.2)}).outputs[0])
    L_ = [(Root(f'l{i}{s}', m.m, 140, 16, 9 * i + s + 1, 2, 1.2, .26, 3, 260, 5), i, s) for i in range(5) for s in (-1, 1)]
    sin_ = [(Root(f's{i}{j}', m.m, 24, 8, 90 + 9 * i + j, 0, 0, 0, 1, 20, 0, .4), i, .16 + .13 * j + .03 * math.sin(i * 3 + j)) for i in range(5) for j in range(1, 6, 2)]

    def update(shut):
        for o, i, s in L_:
            P, N, w = V.wound(i, shut)
            q = np.linspace(0, 1, len(P))
            rag = 1 + .5 * (sample('fine', (q * 1.7 + i * .2).astype(np.float32), np.full(len(P), s * .3 + .5, np.float32), i).ravel() - .5)
            E = P + N * (s * (w + 1.1) * (1 + .22 * (rag - 1)))[:, None]
            o.lay(np.stack([E[:, 0], -6 - 2 * np.sin(q * 9 + i), -E[:, 1]], 1), (.55 + (1.5 if s > 0 else .8) * np.clip(w / 9, 0, 1) * rag) * np.clip(np.minimum(q, 1 - q) / .06, 0, 1) ** .6 * (1 - shut) ** .3 + .02, 0)
        for o, i, z in sin_:                                                  # strings still hold the edges together
            P, N, w = V.wound(i, shut)
            a = int(z * (len(P) - 1))
            b = min(len(P) - 1, a + 7 + i)
            k = np.linspace(0, 1, 24)[:, None]
            E = (P[a] + N[a] * (w[a] + 1)) * (1 - k) + (P[b] - N[b] * (w[b] + 1)) * k
            r = (.22 + .55 * np.abs(k[:, 0] - .5) ** 1.5 * 4) * (w[a] > 3) * (1 - shut)
            o.lay(np.stack([E[:, 0], -5 + 3 * np.sin(k[:, 0] * math.pi), -E[:, 1] - 2 * np.sin(k[:, 0] * math.pi)], 1), r + .01, 0)
    ts, im = S.run(V.SHUTS, update, quick)
    return ts, px, im


def furrows(quick):
    """five trenches side by side, the ground thrown up along them"""
    import hollowmaw as V
    px = S.scene(*V.RENDBOX, quick, tilt=ELEV, samples=30, bounces=3, px=1.25)
    swamp()
    hold_floor()
    rock = S.stone('clod', hexc('060304'), hexc('1c1012'), hexc('56383a'), .10, hexc('ff3a18'), 1.0)
    r = random.Random(5)
    for i, (x0, y0, ln) in enumerate(V.TRENCH):
        for j in range(26):
            u = r.random() ** .8
            s = r.choice((-1, 1))
            big = math.sin(math.pi * min(1, u * .8 + .15)) ** .6
            o = S.rock(f'c{i}{j}', r.uniform(2.0, 5.4) * (.5 + .7 * big), rock, r.randrange(999), r.uniform(.55, .95), 2)
            o.matrix_world = Matrix.Translation((x0 + ln * u, -(y0 + 9 * u + s * r.uniform(4.2, 6.4) * big) / FL, r.uniform(-.5, 1.5))) @ Euler((r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6))).to_matrix().to_4x4()
            o.color = (1, 1, 1, 1.2)
        for j in range(7):                                                    # splinters of the crust stand up at the far end
            u = 1 - r.uniform(0, .25)
            o = S.plate(f'p{i}{j}', r.uniform(5, 9), 3, rock, r.randrange(999), 7)
            tilt = r.uniform(.4, 1.0)
            b = r.uniform(-.9, .9)
            o.matrix_world = Matrix.Translation((x0 + ln * (u + .06), -(y0 + 9 + r.uniform(-7, 7)) / FL, 2)) @ Matrix.Rotation(b, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'Y')
            o.color = (1, 1, 1, 1.2)
    ts, im = S.run((0,), lambda t: None, False)
    return ts, px, im


SCENES = {'maw-toads': toads, 'maw-shreds': shreds, 'maw-talon': talon, 'maw-lips': lips, 'maw-furrows': furrows}
