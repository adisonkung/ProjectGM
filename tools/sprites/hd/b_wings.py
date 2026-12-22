"""Lysa's wings of light and falling down; the blood crystal struck out of Raven's two cuts."""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_ground import T
from kit import clamp, hexc, out3, prog, smooth

F = 1 / 30


def feather_mesh(name, mat, seed=0, broad=1.0, n=26):
    """a flight feather 1 unit long along +x, its face toward -y: vane halves dished on a raised shaft, torn at a few places"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('u')
    slits = [(rnd.uniform(.35, .92), rnd.choice((-1, 1)), rnd.uniform(.02, .045)) for _ in range(4)]
    m = 7
    for side, wide in ((1, .060), (-1, .092)):
        rows = []
        for i in range(n + 1):
            u = i / n
            env = clamp((u - .08) / .16) ** .6 * clamp((1.0 - u) / (.24 if side > 0 else .34)) ** .55
            w = wide * broad * env
            row = []
            for j in range(m + 1):
                v = j / m
                x = u + .07 * v * v * (1 if u < .97 else 0) * env                    # barbs run forward
                cut = 1.0
                for sx, sd, sw in slits:
                    if sd == side:
                        cut = min(cut, .62 + .38 * clamp(abs(x - sx - .02 * v) / sw))
                z = side * w * v * cut
                y = -.010 * math.cos(v * 1.5) - .030 * broad * (v * v) * (-1 if side < 0 else 1) * .5 + .05 * (u - .4) ** 2
                row.append((bm.verts.new((x, y, z)), (u, v * side)))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for j in range(m):
                q = (a[j], a[j + 1], b[j + 1], b[j])
                try:
                    f = bm.faces.new([p[0] for p in q])
                except ValueError:
                    continue
                for lp, p in zip(f.loops, q):
                    lp[uv].uv = p[1]
    k = 8                                                                    # shaft
    prev = None
    for i in range(n + 1):
        u = i / n * .97
        r = .0085 * (1 - u) ** .7 + .0015
        ring = [bm.verts.new((u, -.012 + math.cos(a) * r + .05 * (u - .4) ** 2, math.sin(a) * r)) for a in (j * math.tau / k for j in range(k))]
        if prev:
            for j in range(k):
                f = bm.faces.new((prev[j], prev[(j + 1) % k], ring[(j + 1) % k], ring[j]))
                for lp in f.loops:
                    lp[uv].uv = (u, 0)
        prev = ring
    return S.obj(name, bm, mat, smooth=True)


def holy_feather(hem=hexc('5effca'), warm=((.0, hexc('b8721c')), (.40, hexc('ffd68a')), (.80, hexc('fff6e2')), (1.0, hexc('ffffff')))):
    """ivory shot through with mint light (or whatever light is at its edge), gold on the shaft. warm = the vane without the mint"""
    m = B.Mat('holy')
    u = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = u.outputs[0], m.math('ABSOLUTE', u.outputs[1])
    barb = m.n('ShaderNodeTexWave', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('SUBTRACT', U, m.math('MULTIPLY', V, .10)), 1: 0.0, 2: 0.0}).outputs[0], 'Scale': 15.0, 'Distortion': .6, 'Detail': 2.0}).outputs[1]
    oi = m.n('ShaderNodeObjectInfo')
    shaft = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', V, 5.0), 1.0)), 2.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .75), m.math('MULTIPLY', barb, .22)), [(.02, hexc('ffe9b8')), (.30, hexc('fff6e0')), (.62, hexc('c9f7e2')), (.86, hexc('4fd8ac')), (1.0, hexc('0f9f7a'))])
    mw = m.n('ShaderNodeMix', data_type='RGBA')                               # object colour green: 1 = mint tipped, 0 = gold and ivory
    m.t.links.new(m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[1], mw.inputs[0])
    m.t.links.new(m.ramp(U, warm), mw.inputs[6])
    m.t.links.new(col, mw.inputs[7])
    col = mw.outputs[2]
    edge = m.math('POWER', V, 5.0)
    e = m.math('ADD', m.math('ADD', m.math('MULTIPLY', shaft, 1.5), m.math('MULTIPLY', edge, .30)), m.math('MULTIPLY', m.math('POWER', U, 3.0), .35))
    ecol = m.n('ShaderNodeMix', {0: shaft}, data_type='RGBA')
    ecol.inputs[6].default_value = (*[float(c) for c in hem], 1)
    ecol.inputs[7].default_value = (*[float(c) for c in hexc('ffe08a')], 1)
    m.t.links.new(shaft, ecol.inputs[0])
    bp = m.n('ShaderNodeBump', {'Height': barb, 'Strength': .5, 'Distance': .6})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .42, 'Sheen Weight': .5, 'Specular IOR Level': .5, 'Normal': bp.outputs[0], 'Emission Color': ecol.outputs[2], 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col, 'Normal': bp.outputs[0]})
    mx = m.n('ShaderNodeMixShader', {0: .35})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    clear = m.n('ShaderNodeBsdfTransparent')
    fin = m.n('ShaderNodeMixShader')
    m.t.links.new(m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0], fin.inputs[0])     # object colour red = opacity
    m.t.links.new(clear.outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


def plume(o, base, d, face, ln, broad=1.0, glow=.5, alpha=1.0, mint=1.0):
    """base point, direction, which way the vane looks (canvas-free world space)"""
    d = Vector(d).normalized()
    y = -(Vector(face) - d * Vector(face).dot(d)).normalized()
    z = d.cross(y)
    m = Matrix((d, y, z)).transposed().to_4x4()
    o.hide_render = alpha <= .01
    o.matrix_world = Matrix.Translation(base) @ m @ Matrix.Diagonal((ln, ln, ln * broad, 1))
    o.color = (alpha, mint, 1, glow)


def layout(side, o, beat):
    """(base, direction, facing, length, breadth) of every feather; world x right, y away, z up, origin at the shoulders' middle"""
    k = .28 + .72 * o
    out = []
    sh = Vector((side * 7, 0, 0))
    el = Vector((side * (7 + 27 * k), 4 * k, 24 * k - 4 + 6 * beat))
    wr = Vector((side * (7 + 47 * k), -4 * k, 52 * k - 8 + 14 * beat))
    pol = lambda a, y=0.0: Vector((side * math.cos(a), y, math.sin(a)))
    fold = math.radians(-82)
    mix = lambda a, y: pol(a * o + fold * (1 - o), y)
    for i in range(11):                                                     # primaries, fanned from the wrist
        q = i / 10
        out.append((wr + Vector((side * -2 * q, .9 * i, -3 * q)), mix(math.radians(82 - 104 * q + 10 * beat), -.10 + .20 * q), (side * -.10, -1, .22), (126 - 40 * q) * (.62 + .38 * o), 1.0 + .10 * q, 0))
    for i in range(11):                                                     # secondaries along the forearm
        q = i / 10
        b = wr.lerp(el, min(1, q * 1.35)) if q < .74 else el.lerp(sh, (q - .74) / .26 * .8)
        out.append((b + Vector((0, 9 + .7 * i, -3)), mix(math.radians(-26 - 50 * q + 6 * beat), .08), (side * -.05, -1, .15), (82 - 30 * q) * (.70 + .30 * o), 1.25, 0))
    for row, (n, ln, y, a0, a1) in enumerate(((13, 50, -2.5, 66, -62), (12, 34, -5.0, 60, -54), (10, 21, -7.0, 58, -46))):   # three rows of coverts
        for i in range(n):
            q = i / (n - 1)
            b = wr.lerp(el, q / .62) if q < .62 else el.lerp(sh, (q - .62) / .38)
            out.append((b + Vector((0, y - .12 * i, 2.0 * row)), mix(math.radians(a0 + (a1 - a0) * q ** .8), 0), (0, -1, .30), ln * (1 - .22 * q) * (.75 + .25 * o), 1.55, row + 1))
    return out


def wings(quick):
    from lysa3 import BOX, RISE
    px = S.scene(*BOX, quick, samples=16, bounces=4)
    S.sky(hexc('eafff6') * .8, hexc('3f8f78') * .35, hexc('04140f'), 1.0, ((-2.2, .5, .14, .6, (4, 4.6, 4.2)), (1.2, .4, .3, .5, (3, 2.6, 1.6))))
    B.light('SUN', (-80, -50, 90), hexc('fffaf0'), 3.0)
    lamp = B.light('POINT', (0, 26, 60), hexc('bfffe6'), 0, 16)                # behind: light through the vanes
    front = B.light('POINT', (0, -60, 50), hexc('ffe9b0'), 0, 20)
    mat = holy_feather()
    protos = [feather_mesh(f'f{i}', mat, i, 1.0) for i in range(5)]
    for p in protos:
        p.hide_render = True
    N = len(layout(1, 1, 0))
    F_ = {s: [bpy.data.objects.new(f'w{s}{i}', protos[(i * 3 + (s > 0)) % 5].data) for i in range(N)] for s in (-1, 1)}
    for s in F_:
        for o in F_[s]:
            bpy.context.collection.objects.link(o)

    def update(t):
        q = t - RISE
        o = out3(clamp((q + .03) / .22))
        beat = -.55 * math.sin(math.pi * clamp((q - .12) / .22)) * (q > .12) + .35 * math.sin(math.pi * clamp((q - .34) / .4)) + .05 * math.sin(t * 9)
        pop = math.exp(-max(q, 0) * 6) if q > 0 else .4
        al = smooth(prog(q, -.06, .03))
        for s in (-1, 1):
            for i, (ob, (b, d, face, ln, br, row)) in enumerate(zip(F_[s], layout(s, o, beat))):
                lag = .10 * (i % 11) / 10 if row == 0 else .02
                out = smooth(prog(q, .44 + lag, .66 + lag))                     # the tips dissolve upward first
                plume(ob, Vector((b.x, b.y, b.z + 54 + 9 * out)), d, face, ln * 1.02, br, (.32 + .10 * row) + 2.6 * pop + 1.5 * out * (1 - out) * 4, al * (1 - out), (1, .45, .15, 0)[row])
        lamp.data.energy = 9e4 + 5e5 * pop
        front.data.energy = 2.0e5 * pop
    ts, im = S.run(T(41), lambda t: update(t), quick)
    return ts, px, im


def down(quick):
    """feathers let go, in front of the ally"""
    from lysa3 import BOX, RISE
    px = S.scene(*BOX, quick, samples=12, bounces=3)
    S.sky(hexc('eafff6') * 1.0, hexc('5fae93') * .55, hexc('0a2a20'), 1.0)
    B.light('SUN', (-70, -90, 110), hexc('fffaf0'), 2.4)
    mat = holy_feather()
    rnd = random.Random(7)
    P = [(feather_mesh(f'd{i}', mat, i, 1.5), rnd.uniform(-120, 120), rnd.uniform(60, 190), rnd.uniform(18, 32), [rnd.uniform(0, 6) for _ in range(3)], [rnd.uniform(-3, 3) for _ in range(3)], rnd.uniform(0, .16), rnd.uniform(20, 46)) for i in range(20)]

    def update(t):
        q = t - RISE
        for o, x, z, s, ph, w, bo, vy in P:
            k = q - bo - .04
            al = smooth(clamp(k / .10)) * (1 - smooth(prog(k, .40, .66))) if k > 0 else 0
            o.hide_render = al <= .01
            o.matrix_world = Matrix.Translation((x + 14 * math.sin(k * 3.4 + ph[0]), -20, z - vy * k - 26 * k * k)) @ Euler([p + v * k + .5 * math.sin(k * 4 + p) for p, v in zip(ph, w)]).to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s * 1.4, 1))
            o.color = (al, 1, 1, .9)
    ts, im = S.run(T(41), update, quick)
    return ts, px, im


def rubies(which):
    """blood crystal: splinters struck off along the cut; where the two cuts cross, a four-armed star of it bursts out and breaks"""
    def f(quick):
        from raven1 import ONE, SLASH, TWO
        px = S.scene(*(ONE, TWO)[which], quick, bounces=5)
        S.sky(hexc('ff9a8a') * .7, hexc('5a0c1a') * .5, hexc('060002'), 1.0, ((-2.3, .5, .12, .6, (7, 5.4, 5.2)), (-.6, .3, .2, .5, (4, 1.0, 1.0)), (1.4, .7, .3, .3, (3, 1.2, 1.2))))
        B.light('SUN', (-60, -80, 90), hexc('fff0ea'), 3.0)
        lamp = B.light('POINT', (0, -46, 0), hexc('ff4a4a'), 0, 12)
        mat = S.gem('ruby', hexc('a80418'), hexc('ff1c34'), 1.7, .04, .30, lines=.8)
        rnd = random.Random(5 + which)
        P, star = [], []

        def add(i, x, y, vx, vy, vd, bo, size, lf):
            P.append((S.chip(f's{i}', size, mat, i + 3, rnd.uniform(.40, .85)), bo, x, y, vx, vy, vd, [rnd.uniform(-10, 10) for _ in range(3)], rnd.uniform(0, 6), lf))
        for cx, cy, R, a0, sweep, turn, n, sp in SLASH[which]:
            for i in range(n):                                               # shed all along the arc, faster toward its end
                q = rnd.random() ** .8
                a = a0 + turn * sweep * q
                nx, ny = math.cos(a), math.sin(a) * .92
                k, o, j = rnd.uniform(.15, 1) * sp * (.35 + .7 * q), rnd.uniform(-.5, .9), rnd.uniform(-9, 9)
                add(len(P), cx + nx * R + nx * j, cy + ny * R + ny * j, -math.sin(a) * turn * k + nx * k * o, math.cos(a) * turn * k * .92 + ny * k * o, rnd.uniform(-160, 160), q * .085, rnd.uniform(4, 13) * (1.2 - .4 * q), rnd.uniform(.26, .52))
        if which:
            for i in range(26):
                a = (.86, -.86, math.pi - .86, math.pi + .86)[i % 4] + rnd.gauss(0, .20)
                up = rnd.uniform(-.2, .9)
                ln = rnd.uniform(58, 138) * (1 - .35 * abs(up))
                star.append((Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up) * .92, math.sin(up))), S.crystal(f'c{i}', ln, rnd.uniform(8, 13), mat, i + 30, rnd.uniform(.42, .62), foot=.5), rnd.uniform(0, .03), ln))
            for i in range(90):                                              # what the star leaves
                d, _, _, ln = rnd.choice(star)
                r, v = rnd.uniform(.15, 1) * ln, rnd.uniform(80, 420)
                add(len(P), d.x * r, d.y * r, d.x * v + rnd.uniform(-60, 60), d.y * v + rnd.uniform(-90, 40), d.z * v, .25 + rnd.uniform(0, .03), rnd.uniform(5, 16), rnd.uniform(.26, .44))

        def update(t):
            hit = math.exp(-t * 7)
            for d, o, bo, _ in star:
                g = out3(clamp((t - bo) / .07)) + .06 * math.sin(math.pi * clamp((t - bo) / .16))
                k = smooth(prog(t, .25, .32))
                S.put(o, d.x * 6, d.y * 6, d.z * 6, (d.x, d.y, d.z), 0, (g * (1 - k), g * (1 - k), g), .35 + 3.2 * hit + 1.4 * k, show=t > bo and k < 1)
            for o, bo, x, y, vx, vy, vd, w, ph, lf in P:
                s = t - bo
                g = (1 - math.exp(-max(s, 0) * 4.6)) / 4.6
                k = smooth(clamp(s / .02)) * (1 - smooth(prog(s, lf * .55, lf)))
                S.put(o, x + vx * g, y + vy * g + 200 * s * s, vd * g, (math.sin(ph + w[0] * s), math.cos(ph + w[1] * s), math.sin(ph * 2 + w[2] * s)), ph + w[0] * s, k, .45 + 2.6 * math.exp(-max(s, 0) * 8), show=s > 0 and k > .03)
            lamp.data.energy = 2.2e5 * hit + 1e4
        ts, im = S.run(T((16, 23)[which]), update, quick)
        return ts, px, im
    return f


SCENES = {'lysa-wings': wings, 'lysa-down': down, 'raven-ruby-a': rubies(0), 'raven-ruby-b': rubies(1)}
