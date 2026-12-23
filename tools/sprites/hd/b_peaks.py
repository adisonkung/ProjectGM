"""Han's mountain: pillars of granite split along their joints, moss on every ledge, mountain pines that lean out over the drop."""
import math
import random

import bmesh
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_beasts import mix
from kit import TAU, curve, hexc, sample, sstep

UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)


def granite():
    """warm stone, dark in its joints, green where rain stays. colour layer 'k': red = how deep in a joint. object colour alpha = gold in the joints"""
    m = B.Mat('granite')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    k = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeVertexColor', layer_name='k').outputs[0]}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .045, 'Detail': 10.0, 'Roughness': .70, 'Distortion': .4}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .30, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    st = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.10, .10, .012)}).outputs[0], 'Scale': 1.0, 'Detail': 5.0}).outputs[0]      # streaks of rain
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
    t = m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .55), m.math('MULTIPLY', f, .10)), m.math('MULTIPLY', st, .30))
    col = m.ramp(t, [(.30, hexc('7a4a2c')), (.46, hexc('b87a44')), (.62, hexc('e0a862')), (.80, hexc('fbdca4'))])
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', k, 1.25), 1.0), col, hexc('3a2016'))
    ao = m.n('ShaderNodeAmbientOcclusion', {'Distance': 9.0}, samples=6).outputs[1]
    col = mix(m, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, ao), .75), col, hexc('4a2a1c'))
    moss = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', f, .5), .9)), .46), 5.0), 0.0), 1.0)
    col = mix(m, moss, col, m.ramp(f, [(.32, hexc('3f7022')), (.55, hexc('72a838')), (.78, hexc('c0d860'))]))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .5)), 'Strength': .45, 'Distance': 2.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .85, 'Specular IOR Level': .25, 'Normal': bp.outputs[0], 'Emission Color': hexc('ffa62e'),
                                         'Emission Strength': m.math('MULTIPLY', m.math('POWER', k, 2.0), m.n('ShaderNodeObjectInfo').outputs['Alpha'])})
    return m.surface(b.outputs[0])


def pillar(name, w, h, seed, mat, nth=220, nz=260):
    """foot at the origin, h high, half width about w. returns (object, function(angle, height 0..1) -> point on its skin)"""
    r = random.Random(seed)
    rng = np.random.default_rng(seed)
    th, z = np.meshgrid(np.arange(nth) / nth, np.linspace(0, 1, nz) ** .96, indexing='ij')
    sm = lambda k, u, v, s=0: sample(k, (u + seed * .137).astype(np.float32), (v + seed * .211).astype(np.float32), s)
    ledges = sorted(.12 + .145 * i + r.uniform(-.035, .035) for i in range(6))
    lv = 0
    step = 0
    for i, c in enumerate(ledges):                                            # it narrows in steps; every step is a ledge
        edge = z + .07 * (sm('cloud', th * 1, z * 0 + i * .17, seed) - .5) + .035 * (sm('cloud', th * 4, z * 0 + i * .31, seed + 1) - .5)
        on = sstep(c + .006, c - .006, edge)
        step = step + r.uniform(.05, .13) * on
        lv = lv + (1 - on)
    n = 9                                                                     # joints cut it into columns, each standing a little in or out
    u = th * n + .55 * (sm('cloud', th * 2, z * h / 260, seed + 3) - .5) * 2
    cell = np.floor(u).astype(int) % n
    fr = np.abs(np.mod(u, 1) - .5) * 2
    lev = np.round(lv).astype(int)
    T = rng.uniform(-1, 1, (n, 9))
    off = T[cell, np.clip(lev, 0, 8)] * .20
    joint = sstep(.80, 1.0, fr) * (.35 + .9 * sm('cloud', th * 3, z * h / 120, seed + 5))
    ridge = sm('ridge', th * 2, z * h / 340, seed + 2) ** 3
    R = w * (.52 + step) * (1 + .26 * (sm('cloud', th, z * h / 170, seed + 6) - .5) + off - .20 * joint - .26 * ridge * sstep(1.0, .8, z))
    R = R + w * .05 * (sm('fine', th * 3, z * h / 60, seed + 7) - .5) + .35 * np.sign(np.sin(z * h / 9 + 5 * sm('cloud', th * 2, z, seed + 8)))
    top = 1 - .07 * sm('fine', th * 2, z * 0, seed + 9) - .10 * (T[cell, 8] * .5 + .5)
    zz = np.minimum(z, top)
    k = np.clip((z - .955) / .045, 0, 1)                                      # closed on top
    R = R * np.sqrt(np.clip(1 - k ** 3, 0, 1)) + 1e-3
    lean = (sm('cloud', z * 0, z * .35, 3) - .5) * w * .8 * z
    ang = th * TAU
    X, Y, Z = np.cos(ang) * R + lean, np.sin(ang) * R * .92, zz * h / UP - 3
    F = [(i * nz + j, ((i + 1) % nth) * nz + j, ((i + 1) % nth) * nz + j + 1, i * nz + j + 1) for i in range(nth) for j in range(nz - 1)]
    o = B.mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3), F, mat, False)
    m = o.modifiers.new('e', 'EDGE_SPLIT')
    m.split_angle = math.radians(38)
    for p in o.data.polygons:
        p.use_smooth = True
    c = o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    q = np.clip(joint * 1.1 + sstep(.42, .75, ridge) * .9, 0, 1)
    c.data.foreach_set('color', np.stack([q, q * 0, q * 0, q * 0 + 1], -1).astype(np.float32).ravel())

    def at(a, v):
        i, j = int(a / TAU * nth) % nth, min(nz - 1, int(np.abs(z[0] - v).argmin()))
        return Vector((X[i, j], Y[i, j], Z[i, j]))
    return o, at, ledges


def needles(name, mat, seed, n=1500):
    """one shelf of a mountain pine: a flat cloud of needles, 1 unit in half width"""
    r = random.Random(seed)
    bm = bmesh.new()
    tufts = []
    while len(tufts) < n // 11:
        x, y = r.uniform(-1, 1), r.uniform(-1, 1)
        q = math.hypot(x, y / .8)
        if q < 1 - .25 * r.random():
            tufts.append(Vector((x, y * .8, .20 * math.sqrt(max(0, 1 - q * q)) + r.uniform(-.07, .05))))
    for p in tufts:
        for _ in range(11):
            d = Vector((p.x * .5 + r.gauss(0, .55), p.y * .5 + r.gauss(0, .55), .55 + r.random() * .6)).normalized()
            ln = r.uniform(.10, .19)
            s = d.cross(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized() * .016
            a, b, c = bm.verts.new(p - s), bm.verts.new(p + s), bm.verts.new(p + d * ln)
            bm.faces.new((a, b, c))
    return S.obj(name, bm, mat)


def pine_mats():
    m = B.Mat('needles')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    z = m.n('ShaderNodeSeparateXYZ', {0: co}).outputs[2]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 3.0, 'Detail': 3.0}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', z, 1.6), m.math('MULTIPLY', n, .5)), [(.10, hexc('0f3a1a')), (.36, hexc('2a7a30')), (.62, hexc('62b044')), (.90, hexc('c4e070'))])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .6, 'Specular IOR Level': .3})
    t = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .30})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(t.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0]), S.stone('bark', hexc('1c100a'), hexc('5a3a26'), hexc('9a6a48'), .6, bump=.8)


class Grove:
    def __init__(self):
        self.leaf, self.bark = pine_mats()
        self.P = [needles(f'n{i}', self.leaf, i) for i in range(3)]
        for p in self.P:
            p.hide_render = True
        self.i = 0

    def pine(self, p, side, s, r, back=0.0):
        """at p, leaning out to `side`, s high"""
        import bpy
        self.i += 1
        c = curve([(0, 0), (side * s * .18, s * .30), (side * s * .10, s * .60), (side * s * .34, s * .95)], 16)
        o, put = tube(f'stem{self.i}', self.bark, 16, 4)
        put([(p.x + a, -(p.z + b), -(p.y + back * b)) for a, b in c], np.linspace(.060, .022, 16) * s)
        got = [o]
        for j, (z, w, dx) in enumerate(((.46, .40, .42), (.66, .44, -.12), (.84, .40, .34), (1.0, .36, .26))):
            q = bpy.data.objects.new(f'sh{self.i}{j}', self.P[(self.i + j) % 3].data)
            bpy.context.collection.objects.link(q)
            q.matrix_world = Matrix.Translation((p.x + side * s * dx, p.y + back * z * s + r.uniform(-.1, .1) * s, p.z + s * z)) @ Matrix.Rotation(r.uniform(0, TAU), 4, 'Z') @ Matrix.Rotation(r.uniform(-.12, .12), 4, 'X') @ Matrix.Diagonal((s * w, s * w, s * w * .85, 1))
            got.append(q)
            a = np.array([np.interp(z * .95, np.linspace(0, .95, 16), c[:, i]) for i in (0, 1)])       # the bough that carries it
            b, setb = tube(f'bough{self.i}{j}', self.bark, 5, 3)
            k = np.linspace(0, 1, 5)
            setb([(p.x + a[0] + (side * s * dx - a[0]) * v, -(p.z + a[1] + (s * z - a[1]) * v - .02 * s), -(p.y + back * z * s)) for v in k], (.028 - .016 * k) * s)
            got.append(b)
        return got


def dawn():
    S.sky(hexc('c4d4ff') * .38, hexc('ffc890') * .34, hexc('5a3a48') * .5, 1.0)
    B.light('SUN', (-80, -60, 78), hexc('fff0d4'), 6.6)
    B.light('SUN', (70, 90, 60), hexc('ff9038'), 6.0)                          # the sun that comes up behind them


def dark():
    S.sky((0, 0, 0), (0, 0, 0), (0, 0, 0), 0.0)
    import bpy
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.hide_render = True


def peaks(quick):
    """the five, one to a picture; then the same five with nothing but the gold in their joints"""
    import hanult as V
    px = S.scene(*V.BOX, quick, tilt=True, samples=40, bounces=3, px=1.25)
    dawn()
    mat, G = granite(), Grove()
    sets = []
    for i, (x, h, w, seed, trees, _, _) in enumerate(V.RANGE):
        r = random.Random(seed)
        o, at, ledges = pillar(f'p{i}', w, h, seed, mat)
        got = [o]
        base = Vector((x, -V.FOOT[i] / FL, 0))
        o.location = base
        spots = [(r.choice((-1, 1)), None)] + [(s, ledges[(3 + 2 * j + (s > 0)) % 6]) for j in range(2) for s in (-1, 1)]
        for j, (s, v) in enumerate(spots[:trees + 1]):
            if v is None:                                                     # one on the summit
                p = max((at(a * TAU / 12, .93) for a in range(12)), key=lambda q: q.z)
                got += G.pine(base + Vector((p.x * .3, p.y * .3, p.z - 2)), s, r.uniform(38, 46), r)
            else:
                a = math.radians((180 if s < 0 else 0) + (1 if s < 0 else -1) * r.uniform(18, 48))
                p = at(a, v + .010)
                got += G.pine(base + p * .93 + Vector((0, 0, p.z * .07 - 1)), s, r.uniform(27, 36), r, -.15)
        sets.append(got)

    def update(q):
        if q == 5:
            dark()
        for i, got in enumerate(sets):
            for o in got:
                o.hide_render = i != int(q) % 5
                o.color = (1, 1, 1, 3.0 if q >= 5 else 0)
    ts, im = S.run(range(10), update)
    return ts, px, im


def teeth(quick):
    """nine small ones in a ring round his feet: far half, near half, and the gold of both"""
    import hanult as V
    px = S.scene(*V.RING, quick, tilt=True, samples=48, bounces=3, px=1.5)
    dawn()
    mat, G = granite(), Grove()
    sets = [[], []]
    for i, (a, h, w, seed) in enumerate(V.TEETH):
        near = math.sin(a) > 0
        k = .66 if near else 1.0
        o, at, _ = pillar(f't{i}', w * 1.05, h * k, seed, mat, 90, 90)
        o.location = (math.cos(a) * 62, -math.sin(a) * 62, 0)
        got = [o]
        r = random.Random(seed)
        for j in range(3):                                                    # splinters at its foot
            q = S.spire(f's{i}{j}', h * k * r.uniform(.25, .45), w * r.uniform(.35, .5), mat, seed + j)
            q.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
            b = r.uniform(0, TAU)
            q.matrix_world = Matrix.Translation(o.location + Vector((math.cos(b) * w * 1.1, math.sin(b) * w * 1.1, -2))) @ Matrix.Rotation(r.uniform(-.3, .3), 4, 'Y')
            got.append(q)
        if not near and i % 2 == 0:
            p = max((at(b * TAU / 12, .93) for b in range(12)), key=lambda q: q.z)
            got += G.pine(o.location + Vector((p.x * .3, p.y * .3, p.z - 1)), 1 if math.cos(a) > 0 else -1, 15, r)
        sets[near] += got

    def update(q):
        if q == 2:
            dark()
        for i, got in enumerate(sets):
            for o in got:
                o.hide_render = i != int(q) % 2
                o.color = (1, 1, 1, 3.0 if q >= 2 else 0)
    ts, im = S.run(range(4), update)
    return ts, px, im


SCENES = {'han-peaks': peaks, 'han-teeth': teeth}
