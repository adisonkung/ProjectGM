"""Kael's ground: slabs that stand up round him as his sword burns, the furrow that opens under the crossing of his two cuts,
and the cuts themselves, black glass with fire running through it."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_ground import hold_floor
from kit import clamp, curve, hexc, out3, prog, smooth

FL = math.sin(B.ELEV)


def scorched():
    return S.stone('scorched', hexc('0b0707'), hexc('2c2220'), hexc('7a6458'), .055, hexc('ff4a0c'), .9)


def lava(name='lava', scale=.055):
    """a skin of black crust that tears over what is under it. object colour alpha = how hot"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    w = m.n('ShaderNodeVectorMath', {0: co, 1: m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 1.6, 'Detail': 4.0}).outputs[1], 1: (9.0,) * 3}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0]
    v = m.n('ShaderNodeTexVoronoi', {'Vector': w, 'Scale': scale * 2.2}, feature='DISTANCE_TO_EDGE').outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 2, 'Detail': 6.0}).outputs[0]
    k = m.math('SUBTRACT', m.math('ADD', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', v, 5.0), 1.0)), m.math('MULTIPLY', n, .8)), .22)
    k = m.math('MAXIMUM', m.math('MINIMUM', k, 1.2), 0.0)
    hot = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', m.math('POWER', k, 2.2), hot)
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('120806'), 'Roughness': .6, 'Emission Color': m.ramp(m.math('MULTIPLY', e, .25), [(.0, hexc('c01004')), (.25, hexc('ff3a06')), (.55, hexc('ff8a1a')), (1.0, hexc('ffe08a'))]), 'Emission Strength': m.math('MULTIPLY', e, 1.6)})
    return m.surface(b.outputs[0])


def slab(name, ln, wd, th, mat, seed):
    """a splinter of floor, standing on its short edge at the origin along +z"""
    import bmesh
    rnd = random.Random(seed)
    bm = bmesh.new()
    tip, k = rnd.uniform(-.42, .42), rnd.uniform(.55, .85)                    # broken anyhow: a point well off the middle, a shoulder on one side
    side = [(-.5, 0), (-.5 - rnd.uniform(-.05, .10), rnd.uniform(.25, .5)), (min(tip - .06, -.30 + rnd.uniform(-.1, .2)), k if tip > 0 else rnd.uniform(.75, .92)), (tip, 1.0), (max(tip + .08, .34 + rnd.uniform(-.2, .1)), k if tip < 0 else rnd.uniform(.70, .9)), (.5 + rnd.uniform(-.05, .10), rnd.uniform(.2, .45)), (.5, 0)]
    n = len(side)
    a = [bm.verts.new((x * wd, -th / 2 * (1 - .45 * z), z * ln)) for x, z in side]
    b = [bm.verts.new((x * wd * .86 + rnd.uniform(-.06, .06) * wd, th / 2 * (1 - .45 * z), z * ln * rnd.uniform(.88, .98))) for x, z in side]
    ridge = bm.verts.new((rnd.uniform(-.2, .2) * wd, -th * rnd.uniform(.7, 1.1), ln * rnd.uniform(.25, .55)))
    for i in range(n):                                                        # its face comes to a ridge
        bm.faces.new((a[i], a[(i + 1) % n], ridge))
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)
    from mathutils import noise
    for v in bm.verts:
        c = v.co
        v.co += Vector((noise.noise(c * .16 + Vector((seed, 0, 0))), noise.noise(c * .16 + Vector((0, seed, 0))), noise.noise(c * .16 + Vector((0, 0, seed))))) * min(wd, ln) * .05
    return S.obj(name, bm, mat, bevel=.5, seg=1)


def embers(k=1.0):
    S.sky(hexc('ffd8b0') * .55 * k, hexc('7a3a1c') * .40 * k, hexc('200804'), 1.0, ((-2.3, .5, .2, .6, (5, 3.8, 2.6)), (1.4, .7, .3, .3, (3, 1.6, .8))))
    B.light('SUN', (-70, -70, 90), hexc('ffeacc'), 3.0)
    B.light('SUN', (80, 60, 40), hexc('ff7a30'), 1.8)


def ring(near):
    """origin = his feet: the floor breaks up round him and stands on its edges"""
    def f(quick):
        import kaelult as V
        px = S.scene(*V.RING, quick, tilt=True, samples=24, bounces=3, px=1.5)
        embers()
        hold_floor()
        mat = scorched()
        lamp = B.light('POINT', (0, 0, 16), hexc('ff6a1a'), 0, 12)
        rnd = random.Random(6)
        P = []
        for i in range(24):
            a = i * math.tau / 24 + rnd.uniform(-.09, .09)
            if (math.sin(a) > 0) != near:
                continue
            r = rnd.uniform(46, 60)
            ln = rnd.choice((rnd.uniform(12, 20), rnd.uniform(24, 40))) * (.62 if near else 1.0) * (1 + .25 * abs(math.cos(a)))
            P.append((slab(f's{i}', ln + 6, rnd.uniform(11, 19), rnd.uniform(3.5, 6), mat, i + 3), a, r, ln, rnd.uniform(.25, .85), rnd.uniform(-.55, .55), rnd.uniform(.02, .16), rnd.uniform(0, 9)))
        fly = [(S.rock(f'r{i}', rnd.uniform(1.8, 4.4), mat, i + 60, rnd.uniform(.6, .9), 2), a, rnd.uniform(30, 58), rnd.uniform(40, 130), rnd.uniform(.03, .30), rnd.uniform(-7, 7)) for i, a in ((i, rnd.uniform(0, math.tau)) for i in range(26)) if (math.sin(a) > 0) == near]

        def update(t):
            k, out = smooth(clamp(t / .36)), smooth(prog(t, V.CUT - .02, V.CUT + .15))
            for o, a, r, ln, lean, turn, b, ph in P:
                g = 1 - (1 - clamp((t - b) / .16)) ** 3
                z = -(ln + 8) * (1 - g) + .5 * math.sin(t * 90 + ph) * k * (1 - out) - (ln + 10) * out ** 1.6
                d = Vector((math.cos(a), -math.sin(a), 0))
                o.hide_render = g <= .01 or out >= .99
                fw = (d * math.sin(lean) + Vector((0, 0, math.cos(lean)))).normalized()
                o.matrix_world = Matrix.Translation(d * r + Vector((0, 0, z - 4))) @ Matrix((Vector((-d.y, d.x, 0)), fw.cross(Vector((-d.y, d.x, 0))), fw)).transposed().to_4x4() @ Matrix.Rotation(turn, 4, 'Y')
                o.color = (1, 1, 1, (2.0 + 6 * k) * (1 - out))
            for o, a, r, v, b, w in fly:                                      # gravel hangs in the heat
                q = t - b
                o.hide_render = q <= 0 or out >= .99
                h = v * q * (1 - .55 * q) - 90 * max(0, t - V.CUT) ** 1.0 * out
                a = a + q * 1.4
                o.matrix_world = Matrix.Translation((math.cos(a) * r, -math.sin(a) * r, max(-6, h))) @ Matrix.Rotation(w * q, 4, Vector((math.sin(b * 40), .4, math.cos(b * 40)))) @ Matrix.Scale(max(.01, 1 - out), 4)
                o.color = (1, 1, 1, 3 + 6 * k)
            lamp.data.energy = 6e4 * k * (1 - out)
        ts, im = S.run([t for t in V.JOBS['kael-ult-oath']['ts'] if t < V.CUT + .15], update, quick)
        return ts, px, im
    return f


def furrow(quick):
    """origin = his feet: the floor opens as far as the crossing has come, its edges thrown up on both sides"""
    import kaelult as V
    px = S.scene(*V.RIFT, quick, tilt=True, samples=24, bounces=3, px=1.25)
    embers()
    hold_floor()
    mat, melt = scorched(), lava()
    rnd = random.Random(9)
    P = []
    for i in range(62):
        x = 26 + (V.REACH - 30) * (i + rnd.uniform(0, .9)) / 62
        s = 1 if i % 2 else -1                                                # -1 far, 1 near
        big = .55 + .45 * math.sin(math.pi * clamp((x - 10) / V.REACH) ** .8) + .25 * rnd.random()
        ln = rnd.choice((rnd.uniform(12, 20), rnd.uniform(20, 38))) * big * (1.0 if s < 0 else .55)
        P.append((slab(f's{i}', ln + 6, rnd.uniform(9, 22) * (.7 + .3 * big), rnd.uniform(3, 6), mat, i + 90), x, s, rnd.uniform(5.5, 11) * big + 2, ln, rnd.uniform(.35, 1.0), rnd.uniform(-.75, .75), rnd.uniform(0, .02)))
    bits = []
    for i in range(46):
        x = 26 + (V.REACH - 20) * rnd.random()
        bits.append((S.rock(f'b{i}', rnd.uniform(1.6, 4.2), mat, i + 200, rnd.uniform(.6, .9), 2), x, rnd.choice((-1, 1)) * rnd.uniform(16, 40), rnd.uniform(0, .05), rnd.uniform(0, 6)))
    nx, ny = 160, 9
    X, W = np.meshgrid(np.linspace(18, V.REACH + 6, nx), np.linspace(-1, 1, ny), indexing='ij')
    wob = np.array([math.sin(x * .13) * 2.2 + math.sin(x * .31 + 1) * 1.6 for x in X[:, 0]])
    width = np.array([7.5 * (.75 + .3 * math.sin(x * .21) + .2 * math.sin(x * .47 + 2)) for x in X[:, 0]])
    F = [(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1) for i in range(nx - 1) for j in range(ny - 1)]
    pool = B.mesh('melt', np.zeros((nx * ny, 3)), F, melt, True)
    lamps = [B.light('POINT', (x, -2, 12), hexc('ff5a14'), 0, 10) for x in range(50, int(V.REACH), 55)]

    def update(t):
        x1 = V.START + V.SPEED * t + 26
        cool = smooth(prog(t, .50, 1.0))
        heat_ = math.exp(-max(0, t - .1) * 1.6)
        g = np.clip((x1 - X[:, 0]) / 44, 0, 1) ** .7 * np.clip((X[:, 0] - 16) / 40, .1, 1) * np.clip((V.REACH + 8 - X[:, 0]) / 60, 0, 1) * (1 - cool)
        Y = -(wob[:, None] + W * (width * g)[:, None])
        pool.data.vertices.foreach_set('co', np.stack([X, Y, .35 + .8 * (1 - W ** 2) * g[:, None]], -1).astype(np.float32).ravel())
        pool.data.update()
        pool.color = (1, 1, 1, 2.6 * heat_ + .5)
        for o, x, s, y, ln, lean, turn, b in P:
            q = t - max(0, (x - V.START) / V.SPEED) - b
            u = clamp(q / .07)
            up = (1 - (1 - u) ** 2) * (1 + .22 * math.sin(min(1, q / .16) * math.pi) * (q > 0))
            sink = smooth(clamp((t - .50 - .0004 * x) / .40)) ** 1.3
            z = -(ln + 8) * (1 - up) - (ln + 12) * sink
            o.hide_render = q <= 0 or sink >= .99
            n = Vector((0, -s, 0))                                            # away from the trench
            fw = (n * math.sin(lean) + Vector((.18, 0, math.cos(lean)))).normalized()
            sd = Vector((1, 0, 0)).cross(fw).normalized()
            o.matrix_world = Matrix.Translation(Vector((x, -(math.sin(x * .13) * 2.2) - s * y, z - 3))) @ Matrix((sd.cross(fw).normalized() * -1, sd, fw)).transposed().to_4x4() @ Matrix.Rotation(turn, 4, 'Y')
            o.color = (1, 1, 1, 9 * math.exp(-max(q, 0) * 3.2) + 1.0)
        for o, x, y, b, ph in bits:
            q = t - max(0, (x - V.START) / V.SPEED) - b
            u = clamp(q / .30)
            sink = smooth(clamp((t - .60) / .35))
            o.hide_render = q <= 0 or sink >= .99
            o.matrix_world = Matrix.Translation((x + 10 * u, -y * (.3 + .7 * out3(u)), 1 + 60 * u * (1 - u))) @ Matrix.Rotation(ph + 9 * u, 4, Vector((1, .3, .2))) @ Matrix.Scale(max(.01, 1 - sink), 4)
            o.color = (1, 1, 1, 4 * math.exp(-q * 3))
        for q in lamps:
            q.data.energy = 3e4 * heat_ * clamp((x1 - q.location.x) / 30) * (1 - cool)
    ts, im = S.run(V.JOBS['kael-ult-cross']['ts'], update, quick)
    return ts, px, im


def burning(torn=True):
    """black glass with fire in its veins. vertex colour k: along the cut, away from its edge; object colour red = time"""
    m = B.Mat('cut')
    a = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeVertexColor', layer_name='k').outputs[0]})
    U, V_ = a.outputs[0], a.outputs[1]
    ph = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0]
    p = m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 5.0), 1: m.math('SUBTRACT', m.math('MULTIPLY', V_, 1.1), ph), 2: 0.0}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 2.2, 'Detail': 6.0, 'Roughness': .62, 'Distortion': 1.2}).outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: p, 1: m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 3.0, 'Detail': 4.0}).outputs[1], 1: (.5,) * 3}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': 3.2}, feature='DISTANCE_TO_EDGE').outputs[0]
    vein = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', cr, 7.0), 1.0)), 2.0)
    edge = m.math('POWER', m.math('SUBTRACT', 1.0, V_), 5.0)                  # white hot where it cuts
    e = m.math('ADD', m.math('MULTIPLY', edge, 9.0), m.math('MULTIPLY', m.math('ADD', vein, m.math('MULTIPLY', m.math('POWER', n, 3.0), 1.6)), m.math('SUBTRACT', 2.6, m.math('MULTIPLY', V_, 1.4))))
    ec = m.ramp(m.math('MULTIPLY', e, .12), [(.0, hexc('a00c02')), (.18, hexc('ff3406')), (.45, hexc('ff8a1c')), (1.0, hexc('fff0b0'))])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('0c0605'), 'Roughness': .45, 'Specular IOR Level': .3, 'Emission Color': ec, 'Emission Strength': e, 'Normal': m.n('ShaderNodeBump', {'Height': n, 'Strength': .8, 'Distance': 3.0}).outputs[0]})
    if not torn:
        return m.surface(b.outputs[0])
    left = m.math('GREATER_THAN', m.math('ADD', m.math('SUBTRACT', 1.0, V_), m.math('MULTIPLY', m.math('SUBTRACT', n, .5), 1.7)), .10)       # its back is torn
    fin = m.n('ShaderNodeMixShader', {0: left})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(b.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def brand(quick):
    """his sword as fire makes it: a straight blade, its foot at the origin, upright. loops like the cuts"""
    px = S.scene(80, 200, 40, 186, quick, samples=28, bounces=3, px=1.5)
    embers(1.1)
    mat = burning(False)
    nu, nv = 90, 13
    u = np.linspace(0, 1, nu)
    half = 11.5 * np.clip((1 - u) / .30, 0, 1) ** .8 * (1.08 - .30 * u) * np.clip(u / .03, .5, 1) + .05
    verts, K = [], []
    for side in (1, -1):
        for v in np.linspace(-1, 1, nv):
            jag = 1 + .05 * np.sin(u * 57 + side) * np.sin(u * 23 + 2 * np.sign(v)) * (abs(v) > .9)
            verts.append(np.stack([v * half * jag, -side * 5.5 * (1 - abs(v)) * np.clip((1 - u) / .2, 0, 1), 172 * u], 1))
            K.append(np.stack([u * 1.3 + .16 * v, u * 0 + .72 * (1 - abs(v)), u * 0 + 1, u * 0 + 1], 1))
    F = [(a0 * 2 * nv + q, a0 * 2 * nv + q + 1, (a0 + 1) * 2 * nv + q + 1, (a0 + 1) * 2 * nv + q) for a0 in range(nu - 1) for q in list(range(nv - 1)) + list(range(nv, 2 * nv - 1))]
    o = B.mesh('brand', np.stack(verts, 1).reshape(-1, 3), F, mat, True)
    c = o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set('color', np.stack(K, 1).reshape(-1, 4).astype(np.float32).ravel())

    def update(t):
        o.color = (t, 1, 1, 1)
    ts, im = S.run(np.arange(12) / 12 * 2.4, update, quick)
    return ts, px, im


def crescents(quick):
    """the two cuts, their crossing at the origin, flying to +x. eight moments of the fire that runs through them; loops"""
    import kaelult as V
    px = S.scene(*V.BLADES, quick, samples=28, bounces=3, px=1.25)
    embers(1.1)
    mat = burning()
    O = []
    nu, nv = 120, 15
    for i, p in enumerate(V.arms(0, 1, 0)):
        p = curve(p[::6] + np.array([0, 92]), nu)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1)
        nrm = nrm * np.where((nrm @ np.array([1, 0]))[:, None] > 0, 1, -1)    # toward where it flies
        u = np.linspace(0, 1, nu)
        env = np.clip(4 * u * (1 - u), 0, 1) ** .9
        verts, K = [], []
        for side in (1, -1):
            for v in np.linspace(0, 1, nv):
                w = p + nrm * (5 * env - v * 34 * env)[:, None]
                z = side * 7.0 * env * math.sin(math.pi * min(1, v * 1.15 + .02)) ** .7 * (1 - .4 * v)
                verts.append(np.stack([w[:, 0], -(z + (5 if i else -5) * np.cos(u * math.pi)), -w[:, 1]], 1))
                K.append(np.stack([u, u * 0 + v, env, u * 0 + 1], 1))
        V3 = np.stack(verts, 1).reshape(-1, 3)
        F = [(a0 * 2 * nv + q, a0 * 2 * nv + q + 1, (a0 + 1) * 2 * nv + q + 1, (a0 + 1) * 2 * nv + q) for a0 in range(nu - 1) for q in list(range(nv - 1)) + list(range(nv, 2 * nv - 1))]
        o = B.mesh(f'cut{i}', V3, F, mat, True)
        c = o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.stack(K, 1).reshape(-1, 4).astype(np.float32).ravel())
        O.append(o)

    def update(t):
        for o in O:
            o.color = (t, 1, 1, 1)
    ts, im = S.run(np.arange(12) / 12 * 2.4, update, quick)
    return ts, px, im


SCENES = {'kael-ring-far': ring(False), 'kael-ring-near': ring(True), 'kael-furrow': furrow, 'kael-cuts': crescents, 'kael-brand': brand}
