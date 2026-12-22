"""Draeven's blood: the streams that climb to his blade, the clawed hand it makes, single drops, and the crown of black iron it stands in; the five spears that
wait round him and the spikes the ground answers with."""
import math
import random

import bmesh
import bpy
import numba as nb
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_beasts import mix
from b_ground import ball, hold_floor
from b_hearth import carry, cut_to
from b_relics import raw
from kit import clamp, hexc, smooth

UP, FL = math.cos(B.ELEV), math.sin(B.ELEV)


def blood(name='blood', scale=.09, streak=.35):
    """thick and wet: nearly black where it is deep, scarlet where light gets through, a hard gloss. object colour alpha = light in it"""
    m = B.Mat(name)
    co = m.n('ShaderNodeMapping', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': (1.0, 1.0, streak)}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale, 'Detail': 7.0, 'Roughness': .58, 'Distortion': 1.6}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 4.5, 'Detail': 4.0, 'Distortion': .8}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    k = m.math('ADD', n, m.math('MULTIPLY', fr, -.22))
    col = m.ramp(k, [(.24, hexc('0e0002')), (.42, hexc('4a010a')), (.60, hexc('900412')), (.82, hexc('d41022'))])
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .35)), 'Strength': .34, 'Distance': 1.6})
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    vein = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', f, .5)), 16.0), 1.0)), 2.0)
    e = m.math('MULTIPLY', oi, m.math('ADD', m.math('MULTIPLY', vein, .9), m.math('ADD', .05, m.math('MULTIPLY', m.math('POWER', fr, 3.0), .28))))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .16, 'Specular IOR Level': .5, 'Coat Weight': 1.0, 'Coat Roughness': .03, 'Coat IOR': 1.5, 'Normal': bp.outputs[0],
                                         'Subsurface Weight': .18, 'Subsurface Radius': (1.0, .12, .08), 'Subsurface Scale': 5.0, 'Emission Color': hexc('ff1a26'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def room_gore():
    S.sky(hexc('ffb0a8') * .42, hexc('4a0a12') * .36, hexc('040001'), 1.0, ((-2.3, .5, .08, .6, (11, 8.6, 8.2)), (-.75, .3, .06, .6, (7, 2.0, 2.0)), (1.35, .6, .25, .4, (6, 1.2, 1.4)), (-1.6, -.35, .6, .06, (5, 1.6, 1.6))))
    B.light('SUN', (-60, -80, 90), hexc('ffece6'), 2.3)
    B.light('SUN', (90, 30, -10), hexc('ff2a34'), 1.6)


# ------------------------------------------------------------------ the hand: tapering limbs grown together, meshed new every frame
@nb.njit(fastmath=True, cache=True, parallel=False)
def grow(G, x0, y0, z0, h, C, soft):
    """G gets the distance to smoothly joined cones. C = [x0 y0 z0 x1 y1 z1 r0 r1]"""
    nx, ny, nz = G.shape
    S_ = np.zeros(G.shape, np.float32)
    for c in range(C.shape[0]):
        ax, ay, az, bx, by, bz, r0, r1 = C[c]
        R = max(r0, r1) + 9 / soft
        i0, i1 = max(0, int((min(ax, bx) - R - x0) / h)), min(nx, int((max(ax, bx) + R - x0) / h) + 2)
        j0, j1 = max(0, int((min(ay, by) - R - y0) / h)), min(ny, int((max(ay, by) + R - y0) / h) + 2)
        k0, k1 = max(0, int((min(az, bz) - R - z0) / h)), min(nz, int((max(az, bz) + R - z0) / h) + 2)
        dx, dy, dz = bx - ax, by - ay, bz - az
        dd = dx * dx + dy * dy + dz * dz + 1e-9
        for i in range(i0, i1):
            px = x0 + i * h - ax
            for j in range(j0, j1):
                py = y0 + j * h - ay
                for k in range(k0, k1):
                    pz = z0 + k * h - az
                    u = min(max((px * dx + py * dy + pz * dz) / dd, 0.0), 1.0)
                    d = math.sqrt((px - u * dx) ** 2 + (py - u * dy) ** 2 + (pz - u * dz) ** 2) - (r0 + (r1 - r0) * u)
                    S_[i, j, k] += math.exp(-soft * d) if d * soft < 9 else 0.0
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                G[i, j, k] = -math.log(S_[i, j, k] + 1e-9) / soft


def waves(P, t, seed=0.0):
    """relief that creeps down over the skin: it is a liquid holding a shape"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = np.sin(x * .19 + 1.7 * np.sin(z * .06 + seed) + y * .11) * np.sin(z * .10 + t * 9 + 1.3 * np.sin(x * .13 + y * .1))
    b = np.sin(x * .43 + y * .37 + 2 * np.sin(z * .13)) * np.sin(z * .21 + t * 13 + x * .2)
    return .85 * a + .40 * b


class Hand:
    """a clawed hand seen from its back, the fingers down; canvas space: x right, y down, z toward us; the palm's middle at 0"""

    def __init__(self, skin, nail, h=1.5):
        self.h, self.skin = h, skin
        self.o = raw('hand', [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 2)], skin)
        self.claw = [S.crystal(f'claw{i}', 1, .15, nail, i + 3, .30, 6, .92, .004) for i in range(5)]

    def bones(self, spread, curl):
        C, tips = [], []
        add = lambda a, b, r0, r1: C.append((*a, *b, r0, r1))
        add((-2, -88, -2), (-1, -52, 0), 9, 14)                                # the forearm, thinning out where it is torn from nothing
        add((-1, -56, 0), (0, -30, 2), 14.5, 18)
        for s in (-1, 1):
            add((s * 6, -86, 4), (s * 9, -34, 5), 3.5, 8)                      # two bones show through it
        roots = ((-26, 42, 38), (-9.2, 50, 45), (9.2, 49, 44), (26, 41, 37))
        for k, (bx, l1, l2) in enumerate(roots):
            a = (k - 1.5) * .19 * spread
            mc0, mc1 = (-9 + 6.2 * k, -30, 6), (bx, 17, 10 - 3 * abs(k - 1.5))   # back of the hand, tendon over it, knuckle
            add(mc0, mc1, 11, 10.5)
            add((mc0[0], -40, 14), (bx, 14, 18 - 3 * abs(k - 1.5)), 2.6, 3.4)
            C.append((bx, 17, mc1[2] + 5, bx, 18, mc1[2] + 5, 8.8, 8.8))
            up = .56 - .30 * curl                                               # the first joint stands up toward us, the rest claws down and in
            d1 = np.array([math.sin(a) * math.cos(up), math.cos(a) * math.cos(up), math.sin(up)])
            p0 = np.array([bx, 18.0, mc1[2] + 2])
            p1 = p0 + l1 * d1
            a2, dn = a * .55 - .04, -.35 - .50 * curl
            p2 = p1 + l2 * np.array([math.sin(a2) * math.cos(dn), math.cos(a2) * math.cos(dn), math.sin(dn)])
            add(p0, p1, 8.2, 6.0)
            C.append((*p1, *(p1 + (0, .5, 1)), 7.4, 7.4))
            add(p1, p2, 6.0, 3.7)
            d3 = np.array([math.sin(a2 - .10), math.cos(a2 - .10) * math.cos(dn - .30), math.sin(dn - .30)])
            tips.append((p2 - d3 * 3, d3, 38 - 3 * abs(k - 1.5)))
        for a, b, r0, r1 in (((-20, -22, 2), (-42, -2, 10), 12.5, 9.4), ((-42, -2, 10), (-57, 24, 14), 9.2, 6.8), ((-57, 24, 14), (-55, 42, 6), 6.6, 4.6)):
            add(a, b, r0, r1)
        add((-43, -2, 12), (-43, -1, 13), 9.8, 9.8)
        tips.insert(0, (np.array([-55.0, 39, 7]), np.array([.22, .90, -.36]), 32))
        add((-14, -12, -2), (15, -10, -2), 19, 19)
        return np.array(C, np.float64), tips

    def pose(self, M, spread, curl, t, glow, show=True, nails=1.0):
        from skimage.measure import marching_cubes
        self.o.hide_render = not show
        for c in self.claw:
            c.hide_render = not show
        if not show:
            return
        C, tips = self.bones(spread, curl)
        P = C[:, :6].reshape(-1, 3)
        lo, hi = P.min(0) - 24, P.max(0) + 24
        G = np.empty(tuple(np.ceil((hi - lo) / self.h).astype(int) + 1), np.float32)
        grow(G, *lo, self.h, C, .36)
        V, F, _, _ = marching_cubes(G, 0.0, spacing=(self.h,) * 3)
        V = V + lo
        n = np.zeros_like(V)
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        for i in range(3):
            np.add.at(n, F[:, i], fn)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        out = np.sign((n * (V - V.mean(0))).sum(1).mean()) or 1
        V = V + n * out * waves(V[:, [0, 2, 1]], t)[:, None] * 1.2
        W = np.stack([V[:, 0], -V[:, 2], -V[:, 1]], 1)
        old, me = self.o.data, bpy.data.meshes.new('hand')
        me.from_pydata(W.tolist(), [], F.tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        me.materials.append(self.skin)
        me.update()
        self.o.data = me
        bpy.data.meshes.remove(old)
        self.o.matrix_world = M
        self.o.color = (1, 1, 1, glow)
        for c, (p, d, ln) in zip(self.claw, tips):
            D = Vector((d[0], -d[2], -d[1]))
            c.matrix_world = M @ Matrix.Translation((p[0], -p[2], -p[1])) @ D.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((ln * nails, ln * nails, ln * nails, 1))
            c.color = (1, 1, 1, .02 + .5 * glow)


def hand(quick):
    import draeven2 as V
    px = S.scene(*V.CLAW, quick, samples=22, bounces=4)
    bpy.context.scene.render.use_persistent_data = False                      # its mesh is new every frame
    room_gore()
    red = blood()
    h = Hand(red, S.steel('nail', (.040, .008, .012), .13, .7, .5, scale=.6, bump=.35, glow=hexc('ff2430')))
    ropes = [tube(f'rope{k}', red, 34, 7) for k in range(7)]
    shed = [(ball(f'sh{i}', (0, 0, 0), 1, red, (1, 1, 1), 3), *q) for i, q in enumerate(V.SHED)]
    lamp = B.light('POINT', (0, 0, 0), hexc('ff3a3a'), 0, 8)

    def update(t):
        x, y, an, spread, curl, al, gone, glow = V.pose(t)
        k = V.SIZE
        M = Matrix.Translation((x, 0, -y)) @ Matrix.Rotation(an, 4, 'Y') @ Matrix.Rotation(.22 - .34 * clamp(t / .1), 4, 'X') @ Matrix.Rotation(-.20, 4, 'Z') @ Matrix.Scale(k, 4)
        h.pose(M, spread, curl, t, glow, al > .02 and gone < .985, 1 - .3 * gone)
        q = np.linspace(0, 1, 34)
        for i, (o, put_) in enumerate(ropes):                                 # the arm comes out of nothing: ribbons of blood wind into the wrist
            o.hide_render = al <= .02 or gone > .8
            if o.hide_render:
                continue
            a = i * math.tau / 7 + t * 7
            r = np.interp(q, [0, .3, .75, 1], [27, 21, 9, 6]) * k * 1.15
            p = np.stack([np.interp(q, [0, .5, 1], [-14 * math.sin(i * 2.1), -4, 0]) * k + r * np.cos(a + q * 4.4), -(178 - 14 * (i % 3) - 108 * q) * k, r * np.sin(a + q * 4.4)], 1)
            p[:, 0], p[:, 1] = x + p[:, 0] * math.cos(an) - p[:, 1] * math.sin(an), y + p[:, 0] * math.sin(an) + p[:, 1] * math.cos(an)
            w = np.interp(q, [0, .15, .7, 1], [.15, 1.5, 4.6, 6.0]) * k * 1.25 * (.84 + .30 * np.sin(q * 15 - t * 30 + i * 2)) * (1 - gone) ** .7
            put_(p, np.maximum(w, .05))
            o.color = (1, 1, 1, .7 * glow)
        for o, dx, dy, dep, b, r, vx, vy in shed:                              # it lets go in drops
            s = t - b
            yy = V.LAND + dy + vy * s + 640 * s * s
            o.hide_render = not 0 < s < .40 or yy > V.FLOOR
            g = min(1, s * 14 + .3)
            v = vy + 1280 * max(s, 0)
            o.matrix_world = Matrix.Translation((V.X + dx + vx * s, -dep, -yy)) @ Matrix.Rotation(-math.atan2(vx, max(v, 60)), 4, 'Y') @ Matrix.Diagonal((r * g, r * g, r * g * (1 + min(abs(v), 520) / 300), 1))
            o.color = (1, 1, 1, .5)
        hit = math.exp(-((t - .09) / .05) ** 2)
        lamp.location, lamp.data.energy = (V.X, -46, -26), 1.4e5 * hit + 1.2e4 * (1 - gone)
    ts, im = S.run(V.JOBS['draeven-s2-claw']['ts'], update, quick)
    return ts, px, im


def well(near):
    """six streams winding up round him to the blade held behind"""
    def f(quick):
        import draeven2 as V
        px = S.scene(*V.WELL, quick, samples=20, bounces=4)
        room_gore()
        red = blood(scale=.16)
        N = 60
        T = [tube(f's{i}', red, N, 7) for i in range(len(V.STREAMS))]
        beads = [(ball(f'b{i}', (0, 0, 0), 1, red, (1, 1, 1), 3), *q) for i, q in enumerate(V.BEADS)]
        B.light('POINT', (0, -30, 12), hexc('ff4040'), 1.6e4, 10)

        def update(t):
            for (o, put_), st in zip(T, V.STREAMS):
                p, lo, hi, front = V.stream(st, t, N)
                o.hide_render = hi - lo < .04 or front != near
                if o.hide_render:
                    continue
                q = np.linspace(0, 1, N)
                w = 3.3 * np.sin(np.clip((q - lo) / (hi - lo), 0, 1) * math.pi * .92 + .16) ** .7 * (.82 + .34 * np.sin(q * 24 - t * 26 + st[0]))
                put_(*cut_to(p, w, lo, hi))
                o.color = (1, 1, 1, .55)
            for o, x, b, lf, r in beads:                                      # drops drawn up out of the pool
                s = (t - b) / lf
                front = r > 1.7
                o.hide_render = not 0 < s < 1 or front != near
                yy = -86 * max(s, 0) ** 1.4
                g = math.sin(math.pi * clamp(s)) ** .5
                o.matrix_world = Matrix.Translation((x * (1 - s * .55) - 26 * s, -20 if front else 20, -yy)) @ Matrix.Rotation(-.28 * s, 4, 'Y') @ Matrix.Diagonal((r * g, r * g, r * g * (1.2 + 1.6 * max(s, 0)), 1))
                o.color = (1, 1, 1, .6)
        ts, im = S.run(V.JOBS['draeven-s2-well']['ts'], update, quick)
        return ts, px, im
    return f


def drop(quick):
    """one drop, seven lengths: laid down many times by the modules. origin = its lowest point"""
    px = S.scene(14, 44, 7, 40, quick, samples=40, bounces=4, px=4)
    room_gore()
    red = blood(scale=.30)
    o = {}

    def shape(i):
        bm = bmesh.new()
        ln = 6 + 5 * i
        rows = []
        for a in np.linspace(0, 1, 30):
            z = a * ln
            r = 3.0 * (math.sqrt(max(0, 1 - ((z - 3) / 3) ** 2)) if z < 3 else (1 - (z - 3) / (ln - 3)) ** (.5 if i == 0 else 1.4) if ln > 3 else 0) + .02
            rows.append([bm.verts.new((math.cos(b) * r, math.sin(b) * r, z)) for b in np.linspace(0, math.tau, 24, False)])
        for a, b in zip(rows, rows[1:]):
            for j in range(24):
                bm.faces.new((a[j], a[(j + 1) % 24], b[(j + 1) % 24], b[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return S.obj(f'd{i}', bm, red, smooth=True)
    for i in range(7):
        o[i] = shape(i)
        o[i].color = (1, 1, 1, .5)

    def update(i):
        for k, q in o.items():
            q.hide_render = k != i
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the crown
def blooded_iron():
    """black iron, and blood on it: thick at the foot, in runs further up. object colour: red = how high it has climbed, alpha = light"""
    m = B.Mat('blooded')
    gen = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .7, 'Detail': 5.0}).outputs[0]
    oi = m.n('ShaderNodeObjectInfo')
    rnd = m.math('MULTIPLY', oi.outputs['Random'], 50.0)
    run = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (1.0, 1.0, .10)}).outputs[0], 1: m.n('ShaderNodeCombineXYZ', {0: rnd, 1: 0.0, 2: rnd}).outputs[0]}, operation='ADD').outputs[0], 'Scale': .30, 'Detail': 3.0, 'Distortion': .5}).outputs[0]
    lvl = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    k = m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', run, 1.7), m.math('MULTIPLY', lvl, 1.0)), m.math('ADD', gen, .86))
    wet = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', k, 11.0), 0.0), 1.0)
    geo = m.n('ShaderNodeNewGeometry')
    worn = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    iron = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .85), worn), [(.25, hexc('0b080a')), (.55, hexc('2c2529')), (.92, hexc('b9aeb0'))])
    red = m.ramp(run, [(.30, hexc('2a0004')), (.52, hexc('8c0411')), (.75, hexc('d81022'))])
    h = m.math('ADD', m.math('MULTIPLY', m.math('ADD', n, m.math('MULTIPLY', f, .4)), m.math('SUBTRACT', 1.0, m.math('MULTIPLY', wet, .8))), m.math('MULTIPLY', wet, .9))
    bp = m.n('ShaderNodeBump', {'Height': h, 'Strength': .6, 'Distance': 1.5})
    bn = m.n('ShaderNodeBevel', {'Radius': .9}, samples=6).outputs[0]
    dt = m.n('ShaderNodeVectorMath', {0: bn, 1: geo.outputs['True Normal']}, operation='DOT_PRODUCT').outputs['Value']
    ed = m.math('MINIMUM', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, dt), 8.0), 1.0)
    e = m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', ed, 0.0), 1.5), .8), m.math('MULTIPLY', wet, .06)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': mix(m, wet, iron, red), 'Metallic': m.math('SUBTRACT', 1.0, wet), 'Roughness': m.math('SUBTRACT', m.math('ADD', .30, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .4)), m.math('MULTIPLY', wet, .20)),
                                         'Coat Weight': wet, 'Coat Roughness': .03, 'Normal': bp.outputs[0], 'Emission Color': hexc('ff1c2a'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def spike(name, H, W, mat, big=True):
    """a gothic point along +z, its face to -y: waisted, winged, ridged down the middle, drawn out to a needle"""
    P = [(0, .74, .15), (.06, .66, .16), (.14, .50, .15), (.24, .62, .15), (.33, 1.0, .13), (.36, .90, .13), (.44, .58, .125), (.60, .36, .10), (.80, .16, .06), (1.0, .004, .004)] if big else \
        [(0, .80, .15), (.08, .62, .16), (.20, .58, .15), (.34, .98, .13), (.48, .62, .12), (.72, .28, .08), (1.0, .004, .004)]
    V, F = [], []
    for z, w, t in P:
        w, t = w * W, t * W * 1.5
        V += [(-w, 0, z * H), (-w * .42, -t * .55, z * H), (0, -t, z * H), (w * .42, -t * .55, z * H), (w, 0, z * H), (w * .42, t * .55, z * H), (0, t, z * H), (-w * .42, t * .55, z * H)]
    n = 8
    for a in range(len(P) - 1):
        F += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
    F.append(tuple(range(n))[::-1])
    return raw(name, V, F, mat)


class Crown:
    """radius R, points H tall; n points, every other one tall. stands on z = 0"""

    def __init__(self, R, H, n, sy=1.0):
        self.R, self.H, self.n, self.sy = R, H, n, sy
        k = H / 100
        self.k = k
        ir = blooded_iron()
        rubym = S.gem('ruby', hexc('c40820'), hexc('ff3040'), 1.7, .04, .28, lines=.4)
        step = math.tau / n
        self.spikes = []
        for i in range(n):
            big = i % 2 == 0
            h = H * (1.0 if big else .62)
            w = R * step * (.44 if big else .30)
            o = spike(f'sp{i}', h, w, ir, big)
            parts = [o]
            if big:                                                          # barbs under the wings, a ruby in a claw at the foot
                for s in (-1, 1):
                    c = S.crystal(f'ba{i}{s}', 23 * k, 3.4 * k, ir, i + s, .12, 5, .9, .1)
                    c.matrix_world = Matrix.Translation((s * w * .72, 0, h * .32)) @ Vector((s * .82, 0, .60)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                    parts.append(c)
                g = ball(f'ru{i}', (0, 0, 0), 5.4 * k, rubym, (1, .7, 1.3), 2)
                g.matrix_world = Matrix.Translation((0, -4.6 * k, 5 * k))
                parts.append(g)
                for j in range(6):
                    a = j * math.tau / 6
                    c = S.crystal(f'cl{i}{j}', 5.2 * k, 1.5 * k, ir, j, .3, 4, .8, .05)
                    c.matrix_world = Matrix.Translation((math.sin(a) * 6.0 * k, -3.0 * k, 5 * k + math.cos(a) * 7.6 * k)) @ Vector((-math.sin(a) * .55, -.9, -math.cos(a) * .55)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                    parts.append(c)
            self.spikes.append((carry(parts), parts, i * step, big))
        self.bands = []
        prof = [(0, -3), (0, 3.2), (3, 4.4), (5, 3.0), (7, 2.2), (17, 2.0), (19, 3.0), (21.5, 4.6), (24, 3.4), (24.5, 0), (24.5, -3)]
        for s in (-1, 1):                                                    # the band in two halves, near and far
            V, Fc, m = [], [], 72
            for i in range(m + 1):
                a = s * math.pi * i / m
                for z, r in prof:
                    q = R + r * k * 1.2
                    V.append((math.cos(a) * q, -math.sin(a) * q, z * k))
            np_ = len(prof)
            for i in range(m):
                Fc += [(i * np_ + j, i * np_ + (j + 1) % np_, (i + 1) * np_ + (j + 1) % np_, (i + 1) * np_ + j) for j in range(np_)]
            o = raw(f'band{s}', V, Fc if s < 0 else [q[::-1] for q in Fc], ir, True, 30)
            self.bands.append((s, o))
        self.studs = []
        for i in range(n * 2):
            a = (i + .5) * step / 2
            o = S.crystal(f'st{i}', 5.4 * k, 3.4 * k, ir, 3, .1, 4, .95, .2)
            self.studs.append((o, a))

    def pose(self, M, turn, lean, near, glow, wet, hide=False):
        """lean(big) = angle of the points, + = outward; M carries the ring's plane"""
        for s, o in self.bands:
            o.matrix_world = M @ Matrix.Diagonal((1, self.sy, 1, 1))
            o.visible_camera = (s > 0) == near and not hide
            o.color = (wet, 1, 1, glow)
        for put_, parts, a0, big in self.spikes:
            a = a0 + turn
            n = Vector((math.cos(a), -math.sin(a) * self.sy, 0))
            face = Vector((math.cos(a) / self.sy, -math.sin(a), 0)).normalized()        # across the ring, outward
            put_(M @ Matrix.Translation(n * self.R + Vector((0, 0, 20 * self.k))) @ Matrix.Rotation(math.atan2(face.y, face.x) + math.pi / 2, 4, 'Z') @ Matrix.Rotation(lean(big), 4, 'X'))
            for o in parts:
                o.visible_camera = (math.sin(a) > 0) == near and not hide
                o.color = (wet, 1, 1, glow if not o.name.startswith('ru') else .9 + 2.4 * glow)
        for o, a in self.studs:
            a += turn
            n = Vector((math.cos(a), -math.sin(a) * self.sy, 0))
            face = Vector((math.cos(a) / self.sy, -math.sin(a), 0)).normalized()
            o.matrix_world = M @ Matrix.Translation(n * (self.R + 1.5 * self.k) + Vector((0, 0, 12 * self.k))) @ face.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            o.visible_camera = (math.sin(a) > 0) == near and not hide
            o.color = (wet, 1, 1, glow)


def crown(which, near):
    def f(quick):
        import draevenult as V
        px = S.scene(*(V.DOMAIN if which == 'domain' else V.OATH), quick, tilt=True, samples=20, bounces=4)
        room_gore()
        lamp = B.light('POINT', (0, 0, 0), hexc('ff3434'), 0, 14)
        if which == 'domain':
            hold_floor()
            c = Crown(V.RX, 112, 14, V.RY / FL / V.RX)
        else:
            c = Crown(20, 24, 10, 7.4 / FL / 20)

        def update(t):
            if which == 'domain':
                lift, shut, melt, _, _, e = V.state(t)
                M = Matrix.Translation((0, 0, -(1 - lift) * 150)) @ Matrix.Diagonal((1, 1, 1 - .45 * melt, 1))
                c.pose(M, .13, lambda big: math.radians((9 - 29 * shut) if big else (7 - 19 * shut)), near, .06 + .60 * e, .34 + .7 * melt)
                lamp.location, lamp.data.energy = (0, 0, 24), (3.5e5 * e + 5e4) * lift
            else:
                y, make, a, e, turn = V.hover(t)
                g = smooth(clamp(make * 1.1))
                M = Matrix.Translation((0, 0, -y / UP)) @ Matrix.Diagonal((.7 + .3 * g, .7 + .3 * g, max(g, .02), 1))
                c.pose(M, turn, lambda big: math.radians(4 if big else 7), near, .06 + .6 * e, 1.5 - 1.1 * make, make <= .02 or a <= .01)
                lamp.location, lamp.data.energy = (0, 0, -y / UP + 6), 2.2e4 * e * g
        ts, im = S.run(V.JOBS['draeven-ult-crown' if which == 'domain' else 'draeven-ult-oath']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Blood Debt: five spears, and the ground's answer
def lance(name, mat, seed=0, ribs=4, barbs=True):
    """a spear of blood 1 unit long along +z, its middle at the origin: four edges wound about it, drawn out to a needle, dripping at the foot"""
    n, m = 60, 48
    U, A = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, math.tau, m, False), indexing='ij')
    P = [(0, .03), (.05, .24), (.10, .36), (.16, .30), (.24, .20), (.31, .26), (.355, .62), (.40, .96), (.45, 1.0), (.58, .78), (.74, .46), (.88, .20), (1, .01)]
    r = np.interp(U, *zip(*P)) * .084
    tw = A - 1.9 * U + .25 * np.sin(U * 9 + seed)
    edge = np.abs(np.cos(tw * ribs / 2)) ** 5
    flat_ = np.clip((U - .31) / .08, 0, 1)
    r = r * (1 + (.55 * edge - .22) * flat_ + .07 * np.sin(U * 22 + 3 * np.sin(A + seed)) * (1 - U) + .03 * np.sin(A * 3 + U * 40 + seed))
    V = np.stack([np.cos(A) * r, np.sin(A) * r, U - .5], -1).reshape(-1, 3)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-1]]
    o = raw(name, V, F, mat, True)
    parts = [o]
    if barbs:
        for i in range(3):                                                    # hooks that ran out of it and froze
            a = i * math.tau / 3 + seed
            c = S.crystal(f'{name}b{i}', .16, .017, mat, i + seed, .2, 5, .8, .003)
            c.matrix_world = Matrix.Translation((math.cos(a) * .030, math.sin(a) * .030, -.13 + .015 * i)) @ Vector((math.cos(a) * .72, math.sin(a) * .72, .66)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            parts.append(c)
    return parts


def lances(name, near):
    def f(quick):
        import draeven1 as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=24, bounces=4, px=2)
        room_gore()
        red = blood(scale=1.7, streak=.3)
        L_ = [lance(f'l{i}', red, i) for i in range(5)]
        put = [carry(p) for p in L_]
        dr = [ball(f'd{i}', (0, 0, 0), 1.9, red, (1, 1, 1), 3) for i in range(5)]

        def update(t):
            Q = V.ring(t - V.LEAD, lambda i: V.raise_(i, t)) if name == 'lead' else V.ring(t)
            for p, m, (x, y, z, ln, lean, turn, front, k) in zip(L_, put, Q):
                m(Matrix.Translation((x, y, z / UP)) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Diagonal((ln * (.4 + .6 * k), ln * (.4 + .6 * k), ln, 1)))
                for o in p:
                    o.hide_render = k <= .02
                    o.visible_camera = front == near
                    o.color = (1, 1, 1, .42)
            for o, (x, y, z, st, front, a) in zip(dr, V.drips(t - (V.LEAD if name == 'lead' else 0))):
                o.hide_render = a <= .02 or (name == 'lead' and t < .62)
                o.visible_camera = front == near
                o.matrix_world = Matrix.Translation((x, y, z / UP)) @ Matrix.Diagonal((a / st ** .5, a / st ** .5, a * st, 1))
                o.color = (1, 1, 1, .5)
        ts, im = S.run(V.JOBS[f'draeven-s1-{name}']['ts'], update, quick)
        return ts, px, im
    return f


def thorn(name, mat, seed):
    """a spike of blood torn up out of the ground, 1 tall along +z: it bends, it is ribbed, the ground hangs from its foot"""
    rnd = random.Random(seed)
    n, m = 44, 30
    U, A = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, math.tau, m, False), indexing='ij')
    r = (1 - U) ** .82 * .105 + .002 + .06 * np.exp(-U / .035)
    k = rnd.choice((3, 4, 5))
    r = r * (1 + .30 * np.abs(np.cos(A * k / 2 + U * 2.6 + seed)) ** 4 + .12 * np.sin(U * 24 + 2 * np.sin(A * 2 + seed)) * (1 - U))
    b, c = rnd.uniform(-.10, .10), rnd.uniform(.04, .12)
    X, Y = c * np.sin(U * 2.6) + b * U ** 2, .05 * np.sin(U * 5 + seed)
    V = np.stack([np.cos(A) * r + X, np.sin(A) * r + Y, U], -1).reshape(-1, 3)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    parts = [raw(name, V, F, mat, True)]
    for i in range(rnd.choice((1, 2, 3))):
        a, z = rnd.uniform(0, math.tau), rnd.uniform(.18, .55)
        q = S.crystal(f'{name}s{i}', rnd.uniform(.20, .36), .030, mat, i + seed, .15, 5, .9, .004)
        q.matrix_world = Matrix.Translation((c * math.sin(z * 2.6), 0, z)) @ Vector((math.cos(a) * .7, math.sin(a) * .7, .8)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        parts.append(q)
    return parts


def spikes(near):
    def f(quick):
        import draeven1 as V
        px = S.scene(*V.BURST, quick, tilt=True, samples=20, bounces=4, px=2)
        room_gore()
        hold_floor()
        red = blood(scale=1.6, streak=.5)
        T_ = [thorn(f't{i}', red, i) for i in range(len(V.SPIKES))]
        put = [carry(p) for p in T_]
        W = [lance(f'l{i}', red, i) for i in range(5)]
        putw = [carry(p) for p in W]
        rnd = random.Random(3)
        fly = [(ball(f'b{i}', (0, 0, 0), 1, red, (1, 1, 1), 3), rnd.uniform(0, math.tau), rnd.uniform(20, 80), rnd.uniform(60, 190), rnd.uniform(110, 300), rnd.uniform(1.0, 2.8), rnd.uniform(0, .04)) for i in range(46)]
        lamp = B.light('POINT', (0, 0, 12), hexc('ff3838'), 0, 12)

        def update(t):
            for p, m, (a, r, h, w, b) in zip(T_, put, V.SPIKES):
                g = V.growth(b, t)
                z = math.sin(a)
                lean = .50 if r > 36 else .22
                M = Matrix.Translation((math.cos(a) * r, -z * r, -2)) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y')
                m(M @ Matrix.Diagonal((w * 9.5 * (.4 + .6 * g), w * 9.5 * (.4 + .6 * g), max(h * 1.14 * g, .01), 1)))
                for o in p:
                    o.hide_render = g <= .03
                    o.visible_camera = (z > .12) == near
                    o.color = (1, 1, 1, .36 + 1.2 * math.exp(-((t - .17) / .05) ** 2))
            Q = list(V.falling(t))
            for i, (p, m) in enumerate(zip(W, putw)):
                for o in p:
                    o.hide_render = not Q
                    if Q:
                        o.visible_camera = Q[i][5] == near
                        o.color = (1, 1, 1, .6)
                if Q:
                    x, y, z, tip, turn, _ = Q[i]
                    m(Matrix.Translation((x, y, z / UP)) @ Matrix.Rotation(tip, 4, 'Y') @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(60, 4))
            for o, a, r, out, up, s, b in fly:                                # what it throws up
                q = t - .125 - b
                z = up * q - 430 * q * q
                o.hide_render = q <= 0 or z < 0
                o.visible_camera = (math.sin(a) > .12) == near
                vz = up - 860 * q
                D = Vector((math.cos(a) * out, -math.sin(a) * out, vz))
                k = 1 + min(D.length, 300) / 190
                o.matrix_world = Matrix.Translation((math.cos(a) * (r + out * q), -math.sin(a) * (r + out * q), z)) @ D.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((s / k ** .5, s / k ** .5, s * k, 1))
                o.color = (1, 1, 1, .6)
            lamp.data.energy = 6e4 * math.exp(-((t - .16) / .07) ** 2) + 5e3
        ts, im = S.run(V.JOBS['draeven-s1-reprisal']['ts'], update, quick)
        return ts, px, im
    return f


SCENES = {'draeven-hand': hand, 'draeven-well-far': well(False), 'draeven-well-near': well(True), 'draeven-drop': drop,
          'draeven-crown-far': crown('domain', False), 'draeven-crown-near': crown('domain', True), 'draeven-oath-far': crown('oath', False), 'draeven-oath-near': crown('oath', True),
          'draeven-lead-far': lances('lead', False), 'draeven-lead-near': lances('lead', True), 'draeven-debt-far': lances('debt', False), 'draeven-debt-near': lances('debt', True),
          'draeven-spikes-far': spikes(False), 'draeven-spikes-near': spikes(True)}
