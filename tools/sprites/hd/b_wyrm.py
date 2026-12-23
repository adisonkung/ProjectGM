"""Bai Long's white dragon for the Ultimate: the head and scales of his S1 on a body as long as a street, with a mane, four clawed legs
and a plume, laid along the way bailongult.py flies it. And the ground that stands up where it goes in."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import sculpt
import solid as B
import studio as S
from b_arms import tube
from b_beasts import Head, Serpent, kinds, mix, pearl_scale
from b_flora import Petal
from b_ground import ball
from kit import clamp, hexc, out3, smooth


def cut(near=None, floor=False, at=0.0):
    """keeps only what is on our side of him (near; at = how far away the line is) or beyond, and with floor only what is out of the ground: a last step over every material"""
    bpy.context.scene.cycles.transparent_max_bounces = 96
    for m in bpy.data.materials:
        t = m.node_tree if m.use_nodes else None
        out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None) if t else None
        if not out or not out.inputs[0].links:
            continue
        geo, sep = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeSeparateXYZ')
        t.links.new(geo.outputs['Position'], sep.inputs[0])
        for ax, op in ([] if near is None else [(1, 'LESS_THAN' if near else 'GREATER_THAN')]) + ([(2, 'GREATER_THAN')] if floor else []):
            src = out.inputs[0].links[0].from_socket
            c, mx, tr = (t.nodes.new(k) for k in ('ShaderNodeMath', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent'))
            c.operation = op
            t.links.new(sep.outputs[ax], c.inputs[0])
            c.inputs[1].default_value = at if ax == 1 else 0
            t.links.new(c.outputs[0], mx.inputs[0])
            t.links.new(tr.outputs[0], mx.inputs[1])
            t.links.new(src, mx.inputs[2])
            t.links.new(mx.outputs[0], out.inputs[0])


def splinter(name, h, w, mat, seed):
    """a slab of broken rock standing on end: flat split faces, a slanting top, chipped edges"""
    rnd = random.Random(seed)
    g = rnd.uniform
    bm = bmesh.new()
    a0, sq = g(0, 6), g(.45, .7)
    lean = Vector((g(-.25, .25) * w, g(-.2, .2) * w, 0))
    n = rnd.choice((5, 6))
    for z, k in ((-.12, 1.05), (.30, 1.0), (.62, g(.72, .95))):
        for i in range(n):
            a = a0 + (i + g(-.22, .22)) * math.tau / n
            bm.verts.new(Vector((math.cos(a) * w * k * g(.85, 1.1), math.sin(a) * w * sq * k * g(.85, 1.1), h * (z + g(-.05, .05)))) + lean * z)
    for i in range(3):
        a = a0 + g(-.5, .5) + (i % 2) * 2.4
        bm.verts.new(Vector((math.cos(a) * w * g(.1, .5), math.sin(a) * w * sq * g(.1, .5), h * g(.80, 1.0))) + lean)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=4, use_grid_fill=True)
    for v in bm.verts:
        c = v.co
        d = noise.noise(Vector((c.x * .16 + seed, c.y * .16, c.z * .09))) + .6 * noise.noise(Vector((c.x * .4, c.y * .4 + seed, c.z * .3)))
        v.co += Vector((c.x, c.y, 0)).normalized() * d * w * .16
    return S.obj(name, bm, mat)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Wyrm(Serpent):
    """the scaled body, but its back looks where the way says and not always at the sky"""
    STEP, AROUND = 5.3, 13

    def along(self, C, T, U, d, w, glow, fins=1.15):
        """centre, tangent, up (world) at the arc lengths d from the neck; w = radii"""
        s = np.minimum(self.V[:, 0], d[-1])
        at_ = lambda A: np.stack([np.interp(s, d, A[:, i]) for i in range(3)], 1)
        t, u = unit(at_(T)), at_(U)
        u = unit(u - t * (t * u).sum(1, keepdims=True))
        v = np.cross(t, u)
        r, th = np.interp(s, d, w), self.V[:, 1]
        n = u * np.sin(th)[:, None] + v * np.cos(th)[:, None]
        fin = np.clip(r / np.max(w), .0, 1) ** .4
        co = at_(C) + n * (r * (1 + self.V[:, 2] * np.where(self.V[:, 2] > .3, fin * fins, 1)))[:, None]
        self.me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        self.me.update()
        self.o.update_tag()
        self.o.color = (1, 1, 1, glow)


def canvas(P):
    """world points as tube() wants them: canvas x, y down, depth toward us"""
    return np.stack([P[:, 0], -P[:, 2], -P[:, 1]], 1)


PEARL = dict(hide=('123c74', '6fb2e4', 'e6f5ff', 'ffffff'), mask=('0a2a5c', '2f7fd6', 'bfe6ff'), eye=(.44, .185), line='071a3c', tooth='fffdf0', gum='7c0a2c', hole='030a16', light='49b4ff', scales=(.15, .75))


def face(p=PEARL):
    """smooth plates on the muzzle, scales on the cheek, a dark line round the eye and along the lips. p = colours"""
    m = B.Mat('face')
    ex, ez = p['eye']
    tooth, hole, horn, red = kinds(m)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    q = m.n('ShaderNodeSeparateXYZ', {0: co})
    x, y, z = q.outputs[0], m.math('ABSOLUTE', q.outputs[1]), q.outputs[2]
    span = lambda v, a, b: m.math('MINIMUM', m.math('MAXIMUM', m.math('DIVIDE', m.math('SUBTRACT', v, a), b - a), 0.0), 1.0)
    row = m.math('MULTIPLY', m.math('ADD', z, m.math('MULTIPLY', x, .25)), 9.0)            # scales lie in rows that run back
    r0 = m.math('FLOOR', row)
    fx = m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('MULTIPLY', x, 6.5), m.math('MULTIPLY', m.math('MODULO', m.math('ABSOLUTE', r0), 2.0), .5))), .5)
    fy = m.math('SUBTRACT', m.math('FRACT', row), .5)
    sc = m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('SQRT', m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', fx, fx), .9), m.math('MULTIPLY', fy, fy))), 1.9), 1.0))
    cheek = m.math('SUBTRACT', 1.0, span(x, *p['scales']))
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 2.2, 'Detail': 6.0, 'Roughness': .55}).outputs[0]
    pt = m.math('MULTIPLY', m.math('SUBTRACT', m.n('ShaderNodeNewGeometry').outputs['Pointiness'], .5), 5.0)
    k = m.math('ADD', m.math('ADD', m.math('ADD', .52, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .35)), pt), m.math('MULTIPLY', m.math('SUBTRACT', sc, .45), m.math('MULTIPLY', cheek, .42)))
    col = m.ramp(k, list(zip((.10, .36, .56, .85), map(hexc, p['hide']))))
    crown = m.math('MULTIPLY', span(m.math('ADD', z, m.math('MULTIPLY', x, .12)), .30, .52), .62)     # a blue mask over the brow and down the nose
    col = mix(m, crown, col, m.ramp(k, list(zip((.2, .55, .85), map(hexc, p['mask'])))))
    dx, dz = m.math('DIVIDE', m.math('SUBTRACT', x, ex), .50), m.math('DIVIDE', m.math('ADD', m.math('SUBTRACT', z, ez), m.math('MULTIPLY', m.math('SUBTRACT', x, ex), .34)), .20)
    ring = m.math('SUBTRACT', 1.0, span(m.math('SQRT', m.math('ADD', m.math('MULTIPLY', dx, dx), m.math('MULTIPLY', dz, dz))), .62, 1.05))
    col = mix(m, m.math('MULTIPLY', m.math('MULTIPLY', ring, span(y, .16, .24)), .92), col, hexc(p['line']))
    for q, c in ((tooth, 'tooth'), (red, 'gum'), (hole, 'hole')):
        col = mix(m, q, col, hexc(p[c]))
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', m.math('MULTIPLY', m.math('POWER', fr, 3.0), .45), oi)
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', n, .12), m.math('MULTIPLY', sc, m.math('MULTIPLY', cheek, .8))), 'Strength': .7, 'Distance': 1.4})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .24, 'Coat Weight': .7, 'Coat Roughness': .06, 'Specular IOR Level': .55, 'Normal': bp.outputs[0], 'Emission Color': hexc(p['light']), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def hair():
    """locks of the mane: white at the root, sky and river blue toward the tip, strands along them. object colour alpha = light in the tips"""
    m = B.Mat('locks')
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    U, V = uv.outputs[0], uv.outputs[1]
    st = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 1.2), 1: m.math('MULTIPLY', V, 5.0), 2: m.n('ShaderNodeObjectInfo').outputs['Random']}).outputs[0], 'Scale': 2.2, 'Detail': 3.0}).outputs[0]
    col = m.ramp(m.math('ADD', U, m.math('MULTIPLY', m.math('SUBTRACT', st, .5), .55)), [(.02, hexc('9cc8ec')), (.18, hexc('ffffff')), (.48, hexc('d4f0ff')), (.74, hexc('58b6ff')), (1.0, hexc('1a6fe0'))])
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', oi, m.math('ADD', .10, m.math('MULTIPLY', m.math('POWER', U, 2.0), 1.2)))
    bp = m.n('ShaderNodeBump', {'Height': st, 'Strength': .8, 'Distance': 1.2})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .36, 'Specular IOR Level': .5, 'Sheen Weight': .3, 'Normal': bp.outputs[0], 'Emission Color': hexc('3fa8ff'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


class Lock:
    """one lock of hair: a flat tapering blade along a line that moves"""

    def __init__(self, name, mat, n=22, m=8):
        self.n, self.m = n, m
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
        self.o = B.mesh(name, [(0, 0, i) for i in range(n * m)], F, mat, True)
        uv = self.o.data.uv_layers.new(name='u')
        ix = np.empty(len(self.o.data.loops), np.int32)
        self.o.data.loops.foreach_get('vertex_index', ix)
        self.a = np.arange(m) * math.tau / m
        uv.data.foreach_set('uv', np.stack([(ix // m) / (n - 1), np.cos(self.a[ix % m])], 1).astype(np.float32).ravel())

    def lay(self, P, broad, w, glow, thick=.34):
        """P (n, 3) world, broad (3,) or (n, 3) = the way its flat side is wide, w = half widths"""
        t = unit(np.gradient(P, axis=0))
        b = np.broadcast_to(broad, P.shape)
        b = unit(b - t * (t * b).sum(1, keepdims=True))
        c = np.cross(t, b)
        co = P[:, None] + (b[:, None] * np.cos(self.a)[None, :, None] + c[:, None] * (np.sin(self.a) * thick)[None, :, None]) * w[:, None, None]
        self.o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
        self.o.data.update()
        self.o.color = (1, 1, 1, glow)


def bend(pts, n):
    """a smooth line through a few points"""
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for s in np.linspace(0, d[-1], n):
        i = min(len(P) - 2, int(np.searchsorted(d, s, 'right') - 1))
        u = (s - d[i]) / (d[i + 1] - d[i])
        a, b, c, e = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3))
    return np.array(out)


# antlers, brow and jaw spikes in units of the head: line, thickness at the root and at the point
SPIKES = [([(-.20, .22, .46), (-.52, .33, .92), (-1.10, .47, 1.14), (-1.75, .54, 1.12), (-2.30, .50, 1.42)], .150, .012), ([(-.50, .33, .88), (-.46, .45, 1.28), (-.74, .50, 1.60)], .090, .010),
          ([(-1.20, .48, 1.14), (-1.22, .64, 1.46), (-1.58, .66, 1.74)], .066, .010), ([(-1.72, .54, 1.12), (-2.02, .66, .98), (-2.36, .64, 1.02)], .050, .008),
          ([(.12, .46, .62), (-.18, .58, .80), (-.66, .62, .84)], .080, .008), ([(-.16, .43, -.34), (-.50, .55, -.52), (-.98, .54, -.50)], .080, .008), ([(-.30, .47, -.12), (-.72, .64, -.18), (-1.22, .62, -.02)], .085, .008),
          ([(.10, .34, -.44), (-.14, .42, -.66), (-.48, .42, -.80)], .055, .008), ([(1.26, 0, .22), (1.20, 0, .40), (1.02, 0, .52)], .055, .008)]


class Face(Head):
    """the head with everything that grows on it; its frame is self.e"""

    def __init__(self, quick):
        super().__init__('wyrm', sculpt.WYRM, face(), .030 if quick else .013, (-1.15, -.75, -1.0), (1.85, .75, .95))
        gold = S.steel('antler', hexc('ffc45a'), .26, .55, .85, scale=2.2, bump=.35, glow=hexc('ff9a2a'))
        self.gold = []
        for i, (pts, r0, r1) in enumerate(SPIKES):
            for sd in (-1, 1) if pts[0][1] else (1,):
                n = 60 if i < 4 else 30
                P = bend([(x, y * sd, z) for x, y, z in pts], n)
                k = np.linspace(0, 1, n)
                o, put = tube(f'sp{i}{sd}', gold, n, 6)
                put(canvas(P), (r0 + (r1 - r0) * k ** .85) * (1 + .07 * np.sin(k * n * .9) * (1 - k)))
                o.parent = self.e if i != 7 else self.j                       # one pair hangs from the jaw
                o.color = (1, 1, 1, .05)
                self.gold.append(o)
        web = S.steel('ear', hexc('8fd0ff'), .4, .3, 0.0, scale=1.2, bump=.4, glow=hexc('3fa8ff'))
        for sd in (-1, 1):                                                    # ears laid back
            p = Petal(f'ear{sd}', web, 26, 11, .03)
            p.shape(1.05, .23, .35, curl=.06, cup=.9, seed=sd)
            p.o.parent = self.e
            d = Vector((-.92, sd * .42, .16)).normalized()
            y = Vector((0, -sd, .35))
            y = (y - d * y.dot(d)).normalized()
            p.o.matrix_local = Matrix.Translation((-.34, sd * .42, .26)) @ Matrix((d, y, d.cross(y))).transposed().to_4x4()
            p.o.color = (1, 1, 1, .35)
        lit = S.light_mat('look', hexc('38c4ff'))
        for sd in (-1, 1):
            o = ball(f'eye{sd}', (0, 0, 0), 1.0, lit, sub=3)
            o.parent = self.e
            o.matrix_local = Matrix.Translation((.46, sd * .300, .185)) @ Matrix.Rotation(.42, 4, 'Y') @ Matrix.Diagonal((.185, .070, .056, 1))
            o.color = (1, 1, 1, 5)
            p = ball(f'pupil{sd}', (0, 0, 0), 1.0, S.steel('pupil', (.004, .008, .02), .2, 0), sub=2)
            p.parent = self.e
            p.matrix_local = Matrix.Translation((.48, sd * .362, .180)) @ Matrix.Diagonal((.020, .030, .052, 1))


class Dragon:
    def __init__(self, quick):
        import bailongult as D
        self.D = D
        self.h = Face(quick)
        self.s = Wyrm(D.LEN, pearl_scale())
        lk = hair()
        thin = S.steel('hair', hexc('e6f6ff'), .34, .2, 0.0, bump=.1, glow=hexc('3fb0ff'))
        au = S.steel('whisker', hexc('ffd27a'), .25, .2, .8)
        hide = S.steel('hide', hexc('eaf6ff'), .30, .25, 0.0, scale=.35, bump=.5, glow=hexc('3fb0ff'))
        rnd = random.Random(8)
        g = rnd.uniform
        # round the back of the skull: angle from the crown (0) to the throat (pi), on either side
        self.mane = [(Lock(f'm{i}', lk), (1 if i % 2 else -1) * (.10 + 2.55 * (i // 2) / 15 + g(-.05, .05)), g(.80, 1.25), g(0, 6), g(.8, 1.25)) for i in range(32)]
        self.fly = [(tube(f'h{i}', thin, 26, 3), g(-2.6, 2.6), g(.9, 1.5), g(0, 6)) for i in range(26)]
        self.brow = [(Lock(f'w{i}', lk, 18), 1 if i % 2 else -1, i // 2, g(0, 6)) for i in range(6)]
        self.beard = [(Lock(f'b{i}', lk, 16), (i - 2.5) / 2.5, g(.7, 1.1), g(0, 6)) for i in range(6)]
        self.wh = [tube(f'q{i}', au, 34, 4) for i in range(2)]
        self.plume = [(Lock(f'p{i}', lk), (i - 5) / 5, g(-1, 1), g(.8, 1.1), g(0, 6)) for i in range(11)]
        self.legs = []
        for k in (.17, .20, .57, .60):
            sd = 1 if len(self.legs) % 2 else -1
            self.legs.append((k, sd, tube(f'l{k}', hide, 18, 5), [tube(f'c{k}{j}', au, 8, 4) for j in range(4)], [Lock(f'f{k}{j}', lk, 14) for j in range(4)]))

    def pose(self, t, jaw, glow):
        D = self.D
        size = D.HEAD
        s1 = D.gone(t)
        way = lambda s: D.way(s1 - np.atleast_1d(np.asarray(s, float)))      # s behind the neck -> centre, tangent (forward), up, side: all world
        d = np.arange(0, D.LEN + 1, 4.0)
        C, T, U, _ = way(d)
        w = D.width(d / D.LEN)
        self.s.along(C, -T, U, d, w, glow)
        (c0,), (f0,), (u0,), _ = way(0)
        self.head(c0 + f0 * 20, f0, u0, size, jaw, glow, t, way)
        g = .25 + .30 * glow
        for q, a, b, ln, ph in self.plume:                                    # the tail
            k = np.linspace(0, 1, 22)
            c, _, uu, ss = way(D.LEN - 14 + k * ln * 60)
            q.lay(c + uu * (np.sin(k * 2.2) * a * 25 * ln + np.sin(k * 5 - t * 18 + ph) * 5 * k)[:, None] + ss * (b * 14 * k)[:, None], uu, 4.6 * np.sin(np.pi * np.clip(k * .84 + .12, 0, 1)) ** .8 + .05, g)
        for k0, sd, (q, put), claws, fur in self.legs:                        # laid back against the stream, paddling a little
            (c,), (tt,), (uu,), (ss,) = way(k0 * D.LEN)
            r = float(D.width(np.float64(k0)))
            sw = math.sin(t * 16 + k0 * 9 + sd) * .16
            a = c + ss * sd * r * .62 - uu * r * .45
            b = a + (-uu * (1.05 + sw) - tt * .75 + ss * sd * .55) * r * 1.30
            e = b + (tt * (.95 + sw) * .9 - uu * .55 + ss * sd * .15) * r * 1.25
            v = np.linspace(0, 1, 18)[:, None]
            p = (1 - v) ** 2 * a + 2 * v * (1 - v) * (b + (b - (a + e) / 2) * .55) + v ** 2 * e
            put(canvas(p), r * np.interp(v[:, 0], [0, .35, .75, 1], [.62, .46, .28, .36]))
            q.color = (1, 1, 1, .12 * glow)
            fd = unit(e - b)
            for j, (z, zp) in enumerate(claws):                               # three toes before, one behind
                y = np.linspace(0, 1, 8)[:, None]
                an = (j - 1) * .62 if j < 3 else math.pi
                di = unit(fd * math.cos(an) + ss * math.sin(an) * sd - uu * .25)
                ln = r * (1.05 if j < 3 else .65)
                zp(canvas(e + di * y * ln - uu * (y ** 2) * ln * .55), r * .16 * (1 - y[:, 0]) ** .7 + .10)
            for j, z in enumerate(fur):
                y = np.linspace(0, 1, 14)
                z.lay(b + np.outer(-y * (24 + 5 * j), tt) + np.outer((j - 1.5) * 4.5 * y + np.sin(y * 5 - t * 20 + j) * 2.5 * y, uu) + np.outer(sd * 4 * y, ss), uu, 3.0 * (1 - y) ** .8 * np.minimum(1, y * 5 + .3) + .05, g)

    def head(self, o, f0, u0, size, jaw, glow, t, way, turn=.30):
        """o = centre, way(s) = the line it has come along"""
        h = self.h
        f = unit(f0 + np.array([0, -turn, 0]))                                # the face looks a little our way
        u = unit(u0 - f * (f @ u0))
        s = np.cross(u, f)
        h.e.matrix_world = Matrix.Translation(o) @ Matrix(np.stack([f, s, u], 1).tolist()).to_4x4() @ Matrix.Scale(size, 4)
        hx, hz = h.d['hinge']
        h.j.matrix_local = Matrix.Translation((hx, 0, hz)) @ Matrix.Rotation(math.radians(2 + 38 * jaw), 4, 'Y') @ Matrix.Translation((-hx, 0, -hz))
        for q in h.parts:
            q.color = (1, 1, 1, glow)
        g = .25 + .30 * glow
        k = np.linspace(0, 1, 22)
        for q, a, ln, ph, wd in self.mane:                                    # flames of hair, blown back along the way
            c, _, uu, ss = way(k * ln * 78 - 8)
            r = (.40 + .10 * math.cos(a)) * size + (4 + 32 * ln * (.5 + .5 * abs(math.cos(a * .8)))) * k ** .85 + np.sin(k * 5.5 - t * 24 + ph) * 5.5 * k
            sd = np.sin(k * 5 - t * 21 + ph) * 3.5 * k
            rad = uu * math.cos(a) + ss * math.sin(a)
            tan = ss * math.cos(a) - uu * math.sin(a)
            q.lay(c + rad * r[:, None] + tan * sd[:, None], tan * .8 + rad * .6, 6.6 * wd * np.sin(np.pi * np.clip(k * .80 + .16, 0, 1)) ** .9 * (1 - k ** 5) + .05, g)
        z = np.linspace(0, 1, 26)
        for (q, put), a, ln, ph in self.fly:
            c, _, uu, ss = way(z * ln * 78 - 6)
            r = .42 * size + 36 * ln * z ** .8 + np.sin(z * 7 - t * 26 + ph) * 6 * z
            put(canvas(c + (uu * math.cos(a) + ss * math.sin(a)) * r[:, None]), 1.1 * (1 - z) ** .7 + .08)
            q.color = (1, 1, 1, .2)
        y = np.linspace(0, 1, 18)
        for q, sd, j, ph in self.brow:                                        # fire over the eyes
            b = o + (f * (.46 - .22 * j) + u * (.44 + .10 * j) + s * sd * (.36 + .06 * j)) * size
            q.lay(b + np.outer(-y * (.85 + .2 * j) * size, f) + np.outer((.42 * y ** .7 + .05 * np.sin(y * 6 - t * 24 + ph)) * size, u) + np.outer(sd * .30 * y * size, s), u, (.105 * (1 - y) ** .75 * np.minimum(1, y * 5 + .4)) * size + .03, g * 1.2)
        y = np.linspace(0, 1, 16)
        for q, a, ln, ph in self.beard:
            b = o + f * (1.05 - .20 * jaw - .16 * abs(a)) * size - u * (.42 + .62 * jaw) * size + s * a * .13 * size
            q.lay(b + np.outer(-y * 34 * ln - 3 * abs(a), f) - np.outer(y * 15 * ln + np.sin(y * 5 - t * 22 + ph) * 3 * y, u), f * .3 + u, 2.7 * (1 - y) ** .8 * np.minimum(1, y * 5 + .4) + .05, g)
        for (q, put), sd in zip(self.wh, (-1, 1)):
            z = np.linspace(0, 1, 34)
            b = o + (f * 1.40 + u * .07 + s * sd * .19) * size
            put(canvas(b + np.outer(7 * np.sin(z * 3) - z * 84, f) + np.outer((3 + 26 * np.sin(z * 2.4)) * (.85 if sd > 0 else 1.45) + np.sin(z * 7 - t * 24) * 5 * z, u) + np.outer(sd * 22 * np.sin(z * 2.2), s)), 1.7 * (1 - z) ** .7 + .25)


def flight(job, near):
    def f(quick):
        import bailongult as D
        px = S.scene(*D.BOX, quick, samples=24, bounces=4, px=1.25)
        S.sky(hexc('cfeaff') * .55, hexc('1a56a0') * .32, hexc('020d20'), 1.0, ((-2.3, .5, .14, .6, (6.6, 7, 7.4)), (-.6, .3, .2, .5, (1.0, 2.4, 4.4)), (1.4, .7, .3, .3, (3, 2.6, 1.8))))
        B.light('SUN', (-50, -50, 110), hexc('fffdf6'), 2.7)
        B.light('SUN', (60, 30, -70), hexc('2b98ff'), 2.4)
        B.light('SUN', (90, -30, 40), hexc('ffd894'), .9)
        o = Dragon(quick)
        cut(near)
        ts, im = S.run([t for t in D.JOBS[f'bailong-ult-{job}9']['ts'] if t < D.UNDER], lambda t: o.pose(t, *D.mood(t)), quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ the ground
def ground(near):
    """splinters of rock that the blast lifts, standing round the hole; origin = where the spear went in"""
    def f(quick):
        import bailongult as D
        px = S.scene(*D.CRATER, quick, tilt=True, samples=28, bounces=4, px=1.25)
        S.sky(hexc('cfe6ff') * .42, hexc('3a5a86') * .26, hexc('020812'), 1.0, ((-2.3, .5, .16, .6, (3.4, 3.8, 4.4)),))
        B.light('SUN', (-60, -70, 100), hexc('fff8ee'), 2.4)
        B.light('SUN', (70, 60, 30), hexc('4fb0ff'), 1.5)
        lamp = B.light('POINT', (0, 0, 26), hexc('3fa6ff'), 0, 14)
        m = S.stone('slate', hexc('0a101a'), hexc('2c3648'), hexc('8f9db0'), .055, hexc('49b4ff'), 1.0)
        E = []
        for a, d, h, w, lean, i in D.SLABS:
            E.append((splinter(f's{i}', h, w * 1.15, m, i + 3), a, d, h, lean, i))
        P = []
        rnd = random.Random(5)
        for i in range(22):                                                   # plates of the ground, tipped up between them
            a = math.tau * i / 22 + rnd.uniform(-.1, .1)
            P.append((S.plate(f'p{i}', rnd.uniform(13, 22), rnd.uniform(5, 8), m, i + 40), a, rnd.uniform(66, 128), rnd.uniform(.35, .85), i))
        cut(near, True)

        def update(q):
            hot = math.exp(-q * 5) + 1.2 * math.exp(-((q - D.SECOND) / .08) ** 2)
            lamp.data.energy = 9e5 * (.15 + hot)
            down = 1 - .9 * smooth(clamp((q - .62) / .34))
            for o, a, d, h, lean, i in E:
                z = clamp((q - .015 - .0011 * d) / .085)
                g = out3(z) * (1 + .22 * out3(clamp((q - D.SECOND) / .1)))
                o.hide_render = z <= 0
                c, s = math.cos(a), math.sin(a)
                dr = Vector((c * lean, -s * lean, 1)).normalized()
                o.matrix_world = Matrix.Translation((c * d, -s * d, -h * 1.1 * (1 - g * down) - 2)) @ dr.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(i * 1.7, 4, 'Z')
                o.color = (1, 1, 1, 2.2 * hot + .5 * down)
            for o, a, d, tip, i in P:
                z = clamp((q - .01 - .0009 * d) / .10)
                g = out3(z)
                o.hide_render = z <= 0
                c, s = math.cos(a), math.sin(a)
                ax = Vector((s, c, 0))                                        # its inner edge comes up
                hop = 16 * math.sin(math.pi * clamp((q - .02) / .34)) * (1 + .5 * math.sin(i * 2.1))
                o.matrix_world = Matrix.Translation((c * (d + 8 * g), -s * (d + 8 * g), -9 + 11 * g * down + hop * (z > 0))) @ Matrix.Rotation(-tip * g * down, 4, ax) @ Matrix.Rotation(i * 2.3, 4, 'Z')
                o.color = (1, 1, 1, 1.4 * hot + .3)
        ts, im = S.run([t - D.HIT[-1] for t in D.JOBS['bailong-ult-slam9']['ts']], update, quick)
        return ts, px, im
    return f


SCENES = {f'bailong-wyrm-{j}-{k}': flight(j, n) for j in ('charge', 'breath', 'climb', 'slam') for k, n in (('far', False), ('near', True))} | {'bailong-ground-far': ground(False), 'bailong-ground-near': ground(True)}
