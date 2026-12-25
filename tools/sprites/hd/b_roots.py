"""Living wood for the two tree bosses. Elder Treant: roots as thick as trunks that swim through the ground, and the hand of wood that closes round
a hero. Forest Oblivion: the black lance of twisted roots with splinters of the core in its coils, and the tips that push at the mirror first."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import leaf_mesh
from b_beasts import mix
from b_ground import hold_floor
from kit import TAU, clamp, curve, hexc, out3, sample, smooth

FL = .46                                                                      # three lanes deep: the ground is seen steeper than for the heroes' skills
ELEV = math.asin(FL)
UP = math.cos(ELEV)


def ground(x, y, h=0.0):
    """canvas point on the floor, h canvas px over it -> world"""
    return np.array([x, -y / FL, h / UP])


# ------------------------------------------------------------------ the wood
def attr(m, name):
    return m.n('ShaderNodeAttribute', attribute_name=name)


def wood(name, dark, mid, light, sap, moss=None, rough=.78, glow=1.0, wet=0.0):
    """bark along the root, wherever it moves. attribute rest = the place on the unbent root, k = (cleft, along 0..1, fibre). object colour: alpha = the sap in its clefts, red = where the beat of it is"""
    m = B.Mat(name)
    co = attr(m, 'rest').outputs['Vector']
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    cleft, along, fib = k.outputs[0], k.outputs[1], k.outputs[2]
    gr = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.30, .30, .035)}).outputs[0], 'Scale': 1.0, 'Detail': 8.0, 'Roughness': .66}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .035, 'Detail': 5.0}).outputs[0]
    fine = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .45, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    t = m.math('ADD', m.math('ADD', m.math('MULTIPLY', gr, .72), m.math('MULTIPLY', n, .34)), m.math('MULTIPLY', fib, -.12))
    col = m.ramp(t, [(.34, dark), (.52, mid), (.72, light)])
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', cleft, 1.15), 1.0), col, np.asarray(dark) * .35)
    ao = m.n('ShaderNodeAmbientOcclusion', {'Distance': 10.0}, samples=5).outputs[1]
    col = mix(m, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, ao), .8), col, np.asarray(dark) * .4)
    if moss is not None:
        z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
        q = m.math('ADD', m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), 2.2)), m.math('MULTIPLY', m.math('SUBTRACT', fine, .5), 1.0))
        q = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', q, .66), 4.0), 0.0), 1.0)
        col = mix(m, m.math('MULTIPLY', q, m.math('SUBTRACT', 1.0, m.math('MULTIPLY', cleft, .7))), col, m.ramp(fine, [(.30, np.asarray(moss) * .45), (.52, moss), (.75, np.minimum(np.asarray(moss) * 1.9 + .03, 1))]))
    oi = m.n('ShaderNodeObjectInfo')
    ph = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    beat = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('SUBTRACT', along, ph), 8.0)), .5))
    beat = m.math('EXPONENT', m.math('MULTIPLY', m.math('POWER', m.math('DIVIDE', beat, .17), 2.0), -1.0))
    e = m.math('MULTIPLY', m.math('POWER', cleft, 2.0), m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', .45, m.math('MULTIPLY', beat, 1.5))))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', gr, m.math('MULTIPLY', fine, .35)), 'Strength': .85, 'Distance': 1.6})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': .3, 'Coat Weight': wet, 'Coat Roughness': .25, 'Normal': bp.outputs[0], 'Emission Color': sap, 'Emission Strength': m.math('MULTIPLY', e, glow)})
    return m.surface(b.outputs[0])


def horn(name, root, tip, sheen=.35):
    """a claw or a thorn: dark at its foot, pale at the point"""
    m = B.Mat(name)
    u = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']}).outputs[1]
    gr = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': attr(m, 'rest').outputs['Vector'], 'Scale': (.8, .8, .06)}).outputs[0], 'Scale': 1.0, 'Detail': 6.0}).outputs[0]
    col = m.ramp(m.math('ADD', u, m.math('MULTIPLY', m.math('SUBTRACT', gr, .5), .5)), [(.0, root), (.35, np.asarray(root) * .5 + np.asarray(tip) * .4), (.95, tip)])
    bp = m.n('ShaderNodeBump', {'Height': gr, 'Strength': .4, 'Distance': 1.0})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .42, 'Coat Weight': sheen, 'Coat Roughness': .2, 'Normal': bp.outputs[0]}).outputs[0])


def frames(P):
    """tangents and a pair of normals carried along without turning"""
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
    u = np.cross(T[0], (0, 1, 0))
    if np.linalg.norm(u) < .1:
        u = np.cross(T[0], (1, 0, 0))
    N = np.zeros_like(P)
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i])
        u /= max(np.linalg.norm(u), 1e-9)
        N[i] = u
    return T, N, np.cross(T, N)


class Root:
    """a gnarled root. lobes: strands it is grown together from; twist: how often they wind round it; size, length: of the detail, in units"""

    def __init__(self, name, mat, n=150, m=44, seed=1, lobes=3, twist=1.2, deep=.34, size=20, length=220, knots=3, rough=1.0):
        r = random.Random(seed)
        self.n, self.m = n, m
        U, A = np.meshgrid(np.linspace(0, 1, n), np.arange(m) * TAU / m, indexing='ij')
        self.A = A
        s = U * length
        w = A / TAU + twist * U
        f = lambda kind, a, b, sd: sample(kind, np.asarray(a, np.float32), np.asarray(b, np.float32), sd)
        w = w + .10 * (f('cloud', A * 0 + .3, s / 260, seed + 9) - .5) * 2
        lobe = np.abs(np.cos(math.pi * lobes * w)) ** .75 if lobes else np.ones_like(U)
        fib = f('ridge', w * 2, s / 380 + seed * .17, seed)
        fine = f('fine', w * 3, s / 120 + seed * .1, seed + 1)
        big = f('cloud', w * 1, s / 200 + seed * .3, seed + 2)
        kn = np.zeros_like(U)
        for _ in range(knots):
            u0, a0 = r.uniform(.08, .9), r.uniform(0, TAU)
            d = np.abs(np.angle(np.exp(1j * (A - a0))))
            kn += r.uniform(.16, .34) * np.exp(-((s - u0 * length) / (size * .55)) ** 2 - (d / .55) ** 2)
        self.R = 1 + deep * (lobe - .72) + rough * (.30 * (big - .5) - .20 * np.clip(fib - .5, 0, 1) + .12 * (fine - .5)) + kn
        cleft = np.clip((.42 - lobe) / .42, 0, 1) * (1 if lobes else 0) + np.clip((fib - .66) / .34, 0, 1) ** 1.2 * .9
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
        self.o = B.mesh(name, np.zeros((n * m, 3)), F, mat, True)
        me = self.o.data
        for nm, v in (('rest', np.stack([np.cos(A) * size, np.sin(A) * size, s + seed * 71], -1)), ('k', np.stack([np.clip(cleft, 0, 1), U, fib], -1))):
            a = me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', v.astype(np.float32).ravel())

    def lay(self, P, w, glow=0.0, phase=0.0, flat=1.0):
        """P (n, 3) world, w (n) radii"""
        w = np.asarray(w, np.float64)
        self.o.hide_render = bool(w.max() < .15)
        if self.o.hide_render:
            return
        T, N, M = frames(np.asarray(P, np.float64))
        R = self.R * w[:, None]
        co = P[:, None] + N[:, None] * (np.cos(self.A) * R)[..., None] + M[:, None] * (np.sin(self.A) * R * flat)[..., None]
        self.o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
        self.o.data.update()
        self.o.update_tag()
        self.o.color = (float(phase % 1), 1, 1, float(glow))


def spline(pts, n):
    """a smooth way through points of the world"""
    p = np.asarray(pts, np.float64)
    a, b = curve(p[:, :2], n), curve(np.stack([p[:, 0], p[:, 2]], 1), n)
    return np.stack([a[:, 0], a[:, 1], b[:, 1]], 1).astype(np.float64)


def winding(P, w, a0, turns, out=.92):
    """a way that winds round another one, on its skin"""
    T, N, M = frames(P)
    a = a0 + TAU * turns * np.linspace(0, 1, len(P)) if np.isscalar(turns) else a0 + turns
    return P + (N * np.cos(a)[:, None] + M * np.sin(a)[:, None]) * (np.asarray(w) * out)[:, None]


def foliage(name, cols):
    """leaves the light comes through. object colour red = which of the colours"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Generated']
    sep = m.n('ShaderNodeSeparateXYZ', {0: co})
    rib = m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', sep.outputs[1], .5)), 9.0), 1.0)
    pick = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0]
    col = m.ramp(pick, [(i / (len(cols) - 1), c) for i, c in enumerate(cols)])
    col = mix(m, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, rib), .55), col, np.minimum(np.asarray(cols[0]) * 1.5 + .08, 1))
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .45, 'Specular IOR Level': .4})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    x = m.n('ShaderNodeMixShader', {0: .42})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(tr.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


class Leaf:
    def __init__(self, i, forms, r):
        self.o = bpy.data.objects.new(f'lf{i}', forms[i % len(forms)].data)
        bpy.context.collection.objects.link(self.o)
        self.o.color = (r.random(), 1, 1, 1)
        self.roll = r.uniform(-1.2, 1.2)

    def at(self, p, d, up, size):
        """grown at p, pointing along d, its face toward up"""
        self.o.hide_render = bool(size < .5)
        if self.o.hide_render:
            return
        d = Vector(d).normalized()
        s = Vector(up).cross(d)
        s = s.normalized() if s.length > .05 else Vector((1, 0, 0))
        M = Matrix((d, s, d.cross(s))).transposed().to_4x4()
        self.o.matrix_world = Matrix.Translation(Vector(p) + d * size * .48) @ M @ Matrix.Rotation(self.roll, 4, 'X') @ Matrix.Scale(size, 4)


def leaf_forms(mat):
    f = [leaf_mesh(f'lm{i}', 1, mat, .5 + .3 * i, i) for i in range(3)]
    for o in f:
        o.hide_render = True
        for v in o.data.vertices:
            v.co.y *= 1.5
    return f


def turf(name='turf', top=('2c4a14', '5a8424', '9cb83e'), soil=('140c06', '4a2e18', '8a623a')):
    """a sod: grass on top, earth where it is broken"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.1, 'Detail': 4.0, 'Roughness': .75}).outputs[0]
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Normal']}).outputs[2]
    q = m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3))
    g = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', f, .5), .8)), .62), 7.0), 0.0), 1.0)
    col = mix(m, g, m.ramp(q, [(.32, hexc(soil[0])), (.52, hexc(soil[1])), (.74, hexc(soil[2]))]), m.ramp(q, [(.36, hexc(top[0])), (.52, hexc(top[1])), (.68, hexc(top[2]))]))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, f), 'Strength': .9, 'Distance': 1.4})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .92, 'Specular IOR Level': .15, 'Normal': bp.outputs[0]}).outputs[0])


def sod(name, r, th, mat, seed):
    """a plate of ground broken loose, tufted along its rim"""
    o = S.plate(name, r, th, mat, seed, 8)
    return o


def tilt_out(o, p, a, lean, spin, scale=1.0):
    """a plate lying at p, its inner edge lifted, facing away in the direction a (world angle)"""
    o.hide_render = bool(scale <= .02)
    if not o.hide_render:
        o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(spin, 4, 'Z') @ Matrix.Scale(scale, 4)


BOSS_BARK = dict(dark=hexc('3a1e10'), mid=hexc('9a5c34'), light=hexc('e0a066'), sap=hexc('b4f03a'), moss=hexc('6f8f22'))
FOLIAGE = (hexc('f0dc4a'), hexc('b8cc30'), hexc('6f9a26'))


def forest_day(k=1.0):
    S.sky(hexc('dcecff') * .62 * k, hexc('9ab070') * .34 * k, hexc('1c1808') * .8, 1.0)
    B.light('SUN', (-70, -70, 95), hexc('fff0cc'), 4.6 * k)
    B.light('SUN', (80, 60, 50), hexc('c8f060'), 2.0 * k)


# ------------------------------------------------------------------ Heavy Root Slam
def serpents(lanes):
    def f(quick):
        import eldertreant as V
        px = S.scene(*V.SLAM, quick, tilt=ELEV, samples=22, bounces=3, px=1.25)
        forest_day()
        hold_floor()
        bark, thin = wood('bark', **BOSS_BARK), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('b4f03a'))
        forms, tf = leaf_forms(foliage('leaf', FOLIAGE)), turf()
        r = random.Random(3 + lanes[0])
        sets = []
        for i in lanes:
            y, x0, ar, w, sd, lag = V.SERPENT[i]
            ln = sum(q[0] for q in ar) * 1.9
            main = Root(f'r{i}', bark, V.NP, 52, sd, 4, 1.7, .34, w, ln, 5)
            wind = [Root(f'w{i}{j}', thin if j % 2 else bark, V.NP, 16, sd + 20 + j, 2, 1.5, .24, w * .3, ln, 2) for j in range(5)]
            lv = []
            for j in range(96):                                              # leaves in tufts along its back
                q0 = r.uniform(.05, .97)
                lv.append((Leaf(i * 100 + j, forms, r), q0, r.uniform(-1.15, 1.15), r.uniform(12, 21), r.uniform(-1.3, 1.3)))
            holes = [x0 + sum(q[0] * .93 for q in ar[:a]) + (2 if a == 0 else 6) for a in range(len(ar) + 1)]
            sods = []
            for a, hx in enumerate(holes):
                for j in range(9):
                    b = TAU * (j + r.uniform(-.3, .3)) / 9
                    sods.append((sod(f's{i}{a}{j}', r.uniform(8, 14) * w / 23, r.uniform(4, 7), tf, r.randrange(999)), a, Vector((hx, -y / FL, 0)), b, r.uniform(.45, 1.05), r.uniform(20, 32) * w / 23, r.uniform(0, 6)))
            sets.append((i, main, wind, lv, sods))

        def update(t):
            for i, main, wind, lv, sods in sets:
                y, x0, ar, w, sd, lag = V.SERPENT[i]
                P, W, head, tail, sap = V.serpent(i, t)
                main.lay(P, W, sap, t * 1.6)
                for j, o in enumerate(wind):
                    k = np.linspace(0, 1, V.NP)
                    o.lay(winding(P, W * (1 + .10 * np.sin(k * 21 + j * 2)), j * TAU / 5 + sd, 1.9 + .35 * j, .97), W * (.24 + .07 * math.sin(j * 2.1)), sap * .8, t * 1.6 + j * .2)
                T, N, M = frames(P)
                up = np.array([0, -.25, 1.0])
                for o, q0, side, sz, tw in lv:
                    a = int(q0 * (V.NP - 1))
                    g = clamp((head - .10 - q0) / .12) * clamp((q0 - tail) / .05 if tail > 0 else 1)
                    n = up - T[a] * (up @ T[a])
                    n /= np.linalg.norm(n) + 1e-6
                    s = np.cross(T[a], n)
                    d = n * math.cos(side) + s * math.sin(side)
                    o.at(P[a] + d * W[a] * .9, d * .7 + T[a] * tw + s * .5 * tw + np.array([0, 0, .2]), d + np.array([0, -.9, .5]), sz * g * (P[a, 2] > 10) * (1 + .06 * math.sin(t * 9 + a)))
                sink = smooth(clamp((t - 1.12) / .40))
                for o, a, c, b, lean, rad, sp in sods:
                    u = (t - lag - .02 - .14 * a) / .20
                    if u <= 0:
                        o.hide_render = True
                        continue
                    g = out3(clamp(u)) + .5 * math.sin(math.pi * clamp(u / 1.5)) * (u < 1.5)
                    d = Vector((math.cos(b), math.sin(b), 0))
                    tilt_out(o, c + d * rad * (.75 + .25 * g) + Vector((0, 0, -3 + 6 * g - 14 * sink)), b, -lean * g * (1 - .4 * sink), sp)
        ts, im = S.run(V.JOBS['elder-treant-slam']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Entangling Roots
def hands(near):
    """time = pose: 0..1 how far it is out and closed, 1..2 how hard it squeezes, 2..3 letting go"""
    def f(quick):
        import eldertreant as V
        px = S.scene(*V.FIST, quick, tilt=ELEV, samples=26, bounces=3, px=1.5)
        forest_day()
        hold_floor()
        bark, thin = wood('bark', **BOSS_BARK), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('b4f03a'))
        nail = horn('nail', hexc('4a2c18'), hexc('f4dcae'))
        forms, tf = leaf_forms(foliage('leaf', FOLIAGE)), turf()
        r = random.Random(5)
        F_ = []
        for a, ro, h, w, sd in V.HAND:
            main = Root(f'f{sd}', bark, 110, 48, sd, 3, .8, .30, w, h * 1.4, 3)
            wind = [Root(f'w{sd}{j}', thin if j % 2 else bark, 110, 14, sd * 10 + j, 2, 1.0, .22, w * .3, h * 1.4, 1) for j in range(4)]
            claw = Root(f'c{sd}', nail, 40, 24, sd + 50, 0, 0, 0, w * .6, 30, 0, .45)
            lv = [(Leaf(sd * 100 + j, forms, r), r.choice((.30, .42, .44, .70, .72, .16)) + r.uniform(-.04, .04), r.uniform(0, TAU), r.uniform(10, 17)) for j in range(16)]
            F_.append((a, sd, main, wind, claw, lv))
        base = [(Root(f'b{i}', bark if i % 2 else thin, 40, 24, 60 + i, 3, 1.0, .3, 6, 60, 2), TAU * (i + r.uniform(-.3, .3)) / 10, r.uniform(58, 84), r.uniform(4, 6.5), r.uniform(-.5, .5)) for i in range(10)]
        sods = [(sod(f's{i}', r.uniform(9, 15), r.uniform(4, 7), tf, r.randrange(999)), TAU * (i + r.uniform(-.25, .25)) / 14, r.uniform(48, 62), r.uniform(.3, .75), r.uniform(0, 6)) for i in range(14)]

        def update(q):
            up, shut, sq, sap, ph = V.pose_of(q)
            for a, sd, main, wind, claw, lv in F_:
                P, W, C, CW = V.finger3(a, sd, up, shut, sq)
                show = (math.sin(a) > .3) == near
                main.lay(P, W, sap, ph)
                claw.lay(C, CW, 0, 0)
                k = np.linspace(0, 1, len(P))
                for j, o in enumerate(wind):
                    o.lay(winding(P, W, j * TAU / 4 + sd, 1.0 + .3 * j, .95), W * .29 * np.clip((1 - k) / .12, 0, 1) ** .5, sap * .8, ph + .2 * j)
                T, N, M = frames(P)
                for o, q0, b, sz in lv:
                    i = int(clamp(q0) * (len(P) - 1))
                    d = N[i] * math.cos(b) + M[i] * math.sin(b)
                    d = d + np.array([0, 0, .5])
                    d /= np.linalg.norm(d)
                    o.at(P[i] + d * W[i] * .85, d + T[i] * .5 * math.sin(b * 5), d + np.array([0, -1.0, .6]), sz * clamp((P[i, 2] - 10) / 20) * clamp(shut * 4))
                    o.o.visible_camera = show
                for o in [main, claw] + wind:
                    o.o.visible_camera = show
            for o, a, ln, w, bend in base:                                    # roots of the hand run out over the grass
                k = np.linspace(0, 1, 40)
                g = clamp(up * 1.3)
                b = a + bend * k ** 1.5
                R = 26 + (ln - 26) * k * g
                o.lay(np.stack([np.cos(b) * R, np.sin(b) * R * 1.35, 5 * np.sin(k * math.pi * .8 + .5) * (1 - k) + 1.5 - 4 * k ** 3], 1), w * (1 - k ** 1.6) * g, sap, ph)
                o.o.visible_camera = (-math.sin(a) > .2) == near
            for o, a, rad, lean, sp in sods:
                g = clamp(up * 1.6)
                tilt_out(o, Vector((math.cos(a) * rad * (.7 + .3 * g), math.sin(a) * rad * 1.3 * (.7 + .3 * g), -4 + 6 * g)), a, -lean * g, sp, max(.01, g))
                o.visible_camera = (-math.sin(a) > .2) == near
        ts, im = S.run(V.POSES, update, quick)
        return ts, px, im
    return f


def splinters(quick):
    """what stabs up under every hero he hits"""
    import eldertreant as V
    px = S.scene(170, 130, 85, 100, quick, tilt=ELEV, samples=22, bounces=3, px=1.5)
    forest_day()
    hold_floor()
    bark, tf = wood('bark', **BOSS_BARK), turf()
    r = random.Random(6)
    R_ = [(Root(f's{i}', bark, 60, 26, i, 3, 1.4, .3, 5, 70, 1), a, ln, w, i) for i, (a, ln, w) in enumerate(V.STABS)]
    sods = [(sod(f'g{i}', r.uniform(6, 11), r.uniform(3, 5), tf, i), TAU * i / 9 + r.uniform(-.2, .2), r.uniform(16, 28), r.uniform(.4, 1.0), r.uniform(0, 6)) for i in range(9)]

    def update(t):
        back = smooth(clamp((t - .34) / .22))
        for o, a, ln, w, i in R_:
            u = out3(clamp((t - .008 * i) / .10)) * (1 - 1.05 * back)
            k = np.linspace(0, 1, 60)
            b = a * 1.5
            o.lay(np.stack([math.sin(b) * (10 + 26 * k ** 1.3), -12 * math.cos(i * 2.2) - 10 * k * math.cos(i * 2.2), (ln * 1.15 * (k - 1 + u) + 4 * np.sin(k * 5 + i)) / UP], 1), w * (1 - k) ** .7 + .1, 2.0 * math.exp(-t * 3), t * 2)
        for o, a, rad, lean, sp in sods:
            u = out3(clamp(t / .12))
            tilt_out(o, Vector((math.cos(a) * rad * (.5 + .5 * u), math.sin(a) * rad * 1.2 * (.5 + .5 * u), -3 + 5 * u - 9 * back)), a, -lean * u, sp, max(.01, u))
    ts, im = S.run(V.JOBS['elder-treant-splinter']['ts'], update, quick)
    return ts, px, im


def veins(quick):
    """roots that carry his call out through the grass: 0 the wood, 1 nothing but the light in it"""
    px = S.scene(400, 200, 200, 110, quick, tilt=ELEV, samples=26, bounces=3, px=1.25)
    forest_day()
    hold_floor()
    bark, thin = wood('bark', **BOSS_BARK), wood('thin', hexc('24120a'), hexc('6a3c22'), hexc('b07848'), hexc('b4f03a'))
    r = random.Random(7)
    R_ = []
    for i in range(13):
        a, q = TAU * (i + r.uniform(-.25, .25)) / 13, r.uniform(95, 180)
        for j in range(3):                                                   # each splits in two on its way
            k = np.linspace(0, 1, 90)
            k0 = 0 if j == 0 else r.uniform(.3, .5)
            kk = k0 + (1 - k0) * k * (1 if j == 0 else r.uniform(.7, .95))
            b = a + .34 * np.sin(kk * 6 + i) + (0 if j == 0 else (1 if j == 1 else -1) * .42 * (kk - k0))
            P = np.stack([np.cos(b) * q * kk, -np.sin(b) * q * kk, 2.2 * np.sin(kk * 19 + i) + 1.8 - 3.6 * kk ** 3], 1)
            R_.append((Root(f'v{i}{j}', bark if j == 0 else thin, 90, 20, 13 * i + j, 3, 2.0, .32, 5, q, 3), P, (6.4 if j == 0 else 3.6) * (1 - k) ** .7 + .2))

    def update(q):
        for o, P, W in R_:
            o.lay(P, W, 3.0 if q else 0, .5)
        if q:
            dark()
    ts, im = S.run((0, 1), update, False)
    return ts, px, im


def sods(quick):
    """six plates of turf, each lifted at one side"""
    px = S.scene(48, 36, 24, 20, quick, tilt=ELEV, samples=32, bounces=3, px=2)
    forest_day()
    tf = turf()
    r = random.Random(2)
    P = [sod(f'so{i}', r.uniform(13, 17), r.uniform(6, 8), tf, i + 40) for i in range(6)]

    def update(i):
        for j, o in enumerate(P):
            o.hide_render = j != i
            tilt_out(o, Vector((0, 0, 3)), (0 if i % 2 else math.pi) + .5 * math.sin(i * 3), -.35 - .07 * i, i) if j == i else None
    ts, im = S.run(range(6), update, False)
    return ts, px, im


def dark():
    S.sky((0, 0, 0), (0, 0, 0), (0, 0, 0), 0.0)
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.hide_render = True


# ------------------------------------------------------------------ Corrupted Root Eruption
ROT_BARK = dict(dark=hexc('08060c'), mid=hexc('2c2436'), light=hexc('8a7c98'), sap=hexc('8a48ff'))


def night(k=1.0):
    S.sky(hexc('b8c4ff') * .50 * k, hexc('5a3a9a') * .42 * k, hexc('0a0418'), 1.0, ((-2.35, .45, .16, .8, (7, 8, 11)), (-.75, .35, .12, .7, (2.4, 4.6, 7)), (-1.5, .8, .5, .10, (4, 5.5, 7)), (1.3, .8, .3, .3, (1.6, 1.8, 3))))
    B.light('SUN', (-70, -70, 90), hexc('e4e0ff'), 4.0 * k)
    B.light('SUN', (80, 50, 40), hexc('4ad8ff'), 4.6 * k)


def core_gem():
    return S.gem('core', hexc('38b4f4'), hexc('5ce0ff'), 1.45, .035, .66, veins=.7, core=.55, edge=.9, lines=1.2)


def lance(near):
    def f(quick):
        import oblivion as V
        px = S.scene(*V.LANCE, quick, tilt=ELEV, samples=24, bounces=5, px=1.5)
        night()
        hold_floor()
        bark, thin = wood('rot', **ROT_BARK, wet=.25), wood('rotthin', hexc('060409'), hexc('1c1624'), hexc('5c5068'), hexc('6ae8ff'), wet=.25)
        horn_ = horn('spur', hexc('100c16'), hexc('8c7aa8'))
        gem, glass = core_gem(), S.steel('mirror', hexc('14101f'), .07, .15, .6, scale=.2, glow=hexc('8a3cff'), bump=.10)
        ends = (.955, .80, .93, .68, .87)                                    # where each of them lets go of the others and hooks away
        strands = [Root(f's{i}', bark, 170, 34, 30 + i, 3, 2.4, .40, 12, 330, 6) for i in range(5)]
        fine = [Root(f'f{i}', thin, 170, 12, 50 + i, 2, 2.0, .2, 4, 330, 0) for i in range(3)]
        rt = random.Random(12)
        spur = [(Root(f'h{i}', horn_ if i % 3 else bark, 14, 10, 90 + i, 0, 0, 0, 2, 12, 0, .3), i % 5, rt.uniform(.06, .80), rt.uniform(-1.3, 1.3), rt.uniform(10, 21), rt.uniform(1.7, 2.8)) for i in range(46)]
        point = S.crystal('point', 74, 9.5, gem, 5, .40, 6, .5, .5)
        cr = [(S.crystal(f'c{i}', ln, w, gem, i, .55, 6, .55, .5), q0, a, b) for i, (q0, a, ln, w, b) in enumerate(V.SHARDS)]
        th = [(Root(f't{i}', thin if i % 2 else bark, 60, 22, sd, 3, 1.6, .32, w, h * 1.4, 2), a, h, w, lag) for i, (a, h, w, sd, lag) in enumerate(V.LANCES)]
        r = random.Random(4)
        pane = [(S.plate(f'p{i}', r.uniform(11, 19), r.uniform(1.6, 2.6), glass, i + 7, 6), TAU * (i + r.uniform(-.3, .3)) / 15, r.uniform(34, 58), r.uniform(.4, 1.15), r.uniform(0, 6), r.uniform(0, .04)) for i in range(15)]
        show = lambda s: (s > .1) == near

        def update(t):
            P, W, hot, turn = V.lance3(t)
            k = np.linspace(0, 1, 170)
            T, N, M = frames(P)
            ways = []
            for j, o in enumerate(strands):
                e = ends[j]
                w = np.clip((e - k) / .30, 0, 1) ** .62
                off = np.clip((k - e + .16) / .16, 0, 1.6) ** 1.7 * 21       # the hook
                Q = winding(P, W * (1 + .16 * np.sin(k * 17 + j * 2.4)) + off, j * TAU / 5 + turn, 1.15 + .12 * math.sin(j * 1.7), .70)
                Q[:, 2] -= np.clip((k - e + .05) / .05, 0, 1.5) * 5
                ww = (W * (.62 + .07 * math.sin(j * 2.6)) + 1.0) * w
                o.lay(Q, ww, (.8 + 3.0 * hot), t * 1.8 + j * .13)
                o.o.visible_camera = not near
                ways.append((Q, ww))
            for j, o in enumerate(fine):
                o.lay(winding(P, W, j * TAU / 3 - turn, -1.6, 1.16), (W * .10 + .5) * np.clip((.8 - k) / .2, 0, 1) ** .6, 1.4 + 3 * hot, t * 1.8 + j * .2)
                o.o.visible_camera = not near
            for o, j, q0, b, ln, w in spur:                                  # thorns on every strand
                Q, ww = ways[j]
                i = int(q0 * 169)
                t0 = Q[min(i + 3, 169)] - Q[i]
                t0 = t0 / (np.linalg.norm(t0) + 1e-6)
                d = Q[i] - P[i]
                d = d / (np.linalg.norm(d) + 1e-6)
                sd = np.cross(t0, d)
                d = d * math.cos(b) + sd * math.sin(b)
                e = np.linspace(0, 1, 14)[:, None]
                g = clamp(ww[i] / 4) * clamp((t - .05) / .1)
                o.lay(Q[i] + d * ww[i] * .7 + (d * e + t0 * (e ** 2) * .75) * ln * g, w * (1 - e[:, 0]) ** .8 * g + .05)
                o.o.visible_camera = not near
            i = 146
            point.matrix_world = Matrix.Translation(P[i] - T[i] * 20) @ Vector(T[i]).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, 'Z')
            point.color = (1, 1, 1, .16 + 1.9 * hot)
            point.visible_camera = not near
            for o, q0, a, b in cr:
                g = out3(clamp((t - b) / .10))
                i = int(q0 * 169)
                d = (N[i] * math.cos(a + turn) + M[i] * math.sin(a + turn)) * .95 + np.array([0, -.25, .62])
                S.euler(o, (0, 0, 0), (0, 0, 0), max(g, .01), show=g > .02)
                o.matrix_world = Matrix.Translation(P[i] + d * W[i] * .35) @ Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale(max(g, .01), 4)
                o.color = (1, 1, 1, .16 + 1.8 * hot)
                o.visible_camera = not near
            for o, a, h, w, lag in th:
                u = out3(clamp((t - .03 - lag) / .13))
                q = np.linspace(0, 1, 60)
                c, s = math.cos(a), math.sin(a)
                rad = 25 + 34 * q ** 1.5
                o.lay(np.stack([c * rad + 3 * np.sin(q * 7 + h), -s * rad * 1.1 + 3 * np.cos(q * 6 + h), (h * 1.15 * (np.sin(q * 1.45) - 1 + u) - 4) / UP], 1), w * (1 - q) ** .8 + .1, .8 + 2.4 * hot, t * 2)
                o.o.visible_camera = show(s)
            for o, a, rad, lean, sp, lag in pane:                            # the mirror breaks: its panes stand up round the hole
                u = out3(clamp((t - lag) / .12)) + .25 * math.sin(math.pi * clamp((t - lag) / .3))
                tilt_out(o, Vector((math.cos(a) * rad * (.6 + .4 * u), math.sin(a) * rad * (.6 + .4 * u), -4 + 7 * u)), a, -lean * u, sp, max(.01, min(1, u)))
                o.color = (1, 1, 1, .02 + .25 * hot)
                o.visible_camera = show(-math.sin(a))
        ts, im = S.run(V.JOBS['oblivion-root-spire']['ts'], update, quick)
        return ts, px, im
    return f


def tips(quick):
    """the first points push up through the mirror"""
    import oblivion as V
    px = S.scene(120, 90, 60, 62, quick, tilt=ELEV, samples=22, bounces=3, px=1.5)
    night()
    hold_floor()
    bark = wood('rot', **ROT_BARK, wet=.25)
    R_ = [(Root(f't{i}', bark, 50, 26, 70 + i, 3, 1.8, .34, 5, 60, 1), TAU * i / 7 + .4, random.Random(i).uniform(16, 32), random.Random(i + 9).uniform(3.6, 5.6)) for i in range(7)]

    def update(t):
        g = smooth(clamp((t / 1.5 - .52) / .48))
        for i, (o, a, h, w) in enumerate(R_):
            k = np.linspace(0, 1, 50)
            q = clamp(g * 1.25 - .035 * i)
            rad = (9 + 13 * (i % 3 == 0)) * (1 - .35 * k) + 7 * k * math.sin(i)
            o.lay(np.stack([math.cos(a) * rad + 2 * np.sin(k * 6 + i), math.sin(a) * rad * 1.2, (h * (k - 1 + q)) / UP - 1], 1), w * (1 - k) ** .7 + .1, 1.0 + 1.6 * g, t * 1.6)
    ts, im = S.run([t for t in V.JOBS['oblivion-root-mark']['ts'] if t > .74], update, quick)
    return ts, px, im


SCENES = {'treant-serpents-far': serpents((0,)), 'treant-serpents-near': serpents((1, 2)), 'treant-hand-far': hands(False), 'treant-hand-near': hands(True), 'treant-splinters': splinters, 'treant-veins': veins, 'treant-sods': sods,
          'oblivion-lance-far': lance(False), 'oblivion-lance-near': lance(True), 'oblivion-tips': tips}
