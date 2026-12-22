"""Wrought things: Han's temple bell, Lysa's rose window, Aren's swords, the dark moon and the sight of Sylas."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import dusk_bolt
from b_beasts import mix
from b_ground import T, ball, box, gold, helix, room_steel, turned
from kit import clamp, hexc, prog, smooth

F = 1 / 30


def raw(name, V, Fc, mat, smooth_=False, split=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], Fc)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth_
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    if split:
        m = o.modifiers.new('e', 'EDGE_SPLIT')
        m.split_angle = math.radians(split)
    return o


# ------------------------------------------------------------------ Han
PROF = [(0, 1.0), (.012, 1.035), (.05, 1.03), (.062, .985), (.09, .955), (.10, .97), (.112, .97), (.122, .935), (.30, .872), (.31, .892), (.322, .892), (.332, .866), (.345, .884), (.357, .884), (.367, .856),
        (.60, .800), (.80, .738), (.81, .760), (.825, .760), (.835, .728), (.87, .655), (.905, .575), (.915, .592), (.93, .575), (.94, .520), (.975, .32), (1.0, .10), (1.004, .0)]


def bronze():
    """dark temple bronze, gold where hands and weather have worn it"""
    return S.steel('bronze', (.60, .31, .085), .26, .62, scale=.085, bump=.45, glow=hexc('ff9a28'))


class Bell:
    """built on the unrolled skin (angle, height, relief) and wrapped onto the profile; its near and far halves are separate, so the hero stands between them"""

    def __init__(self, r, h):
        self.r, self.h = r, h
        z, q = zip(*PROF)
        self.R = lambda zz: np.interp(zz, z, q) * r
        self.e = bpy.data.objects.new('bell', None)
        bpy.context.collection.objects.link(self.e)
        br, au = bronze(), gold()
        self.lit = S.light_mat('script', hexc('ffb63e'))
        self.near, self.far, self.glow, self.cap = [], [], [], []
        for side, store in ((-1, self.near), (1, self.far)):                  # viewer at -y: near half has sin(angle) < 0
            a0 = math.pi if side < 0 else 0.0
            store.append(self.shell(f'skin{side}', a0, br))
            store += self.relief(side, a0, br, au)
        # the loop it hangs from: a scaled double arch with a pearl
        for dy in (-5, 5):
            c = bpy.data.curves.new('loop', 'CURVE')
            c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', 1.0, 4
            sp = c.splines.new('POLY')
            sp.points.add(60)
            for i, p in enumerate(sp.points):
                u = i / 60
                a = math.pi * (-.08 + 1.16 * u)
                p.co = (math.cos(a) * 11.5, dy * (1 - .5 * math.sin(a)), h + 3 + math.sin(a) * 15, 1)
                p.radius = 3.0 + .7 * (i % 3 == 0) - .8 * abs(u - .5)
            o = bpy.data.objects.new('loop', c)
            bpy.context.collection.objects.link(o)
            c.materials.append(au)
            self.cap.append(o)
        self.cap += [ball('pearl', (0, 0, h + 21), 5.2, au), turned('seat', [(h - 1, 13), (h + 1, 13.4), (h + 3, 11), (h + 4, 7)], au, 'Z', 40)]
        for i in range(8):                                                   # a flame round the pearl
            a = i * math.tau / 8
            c = S.crystal(f'fl{i}', 7.5, 1.7, au, i, .3, 4, .9, .2)
            c.matrix_world = Matrix.Translation((math.cos(a) * 4, 0, h + 21 + math.sin(a) * 4)) @ Vector((math.cos(a), 0, math.sin(a) + .5)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            self.cap.append(c)
        for o in self.near + self.far + self.cap:
            o.parent = self.e

    def wrap(self, th, z, k):
        """angle, height 0..1, relief px -> world"""
        r = self.R(z) + k
        lobe = np.clip(1 - np.asarray(z) / .10, 0, 1) ** 2 * (np.abs(np.sin(np.asarray(th) * 4)) * 9 - 3)      # eight lobes at the mouth
        return np.stack([np.cos(th) * r, np.sin(th) * r, np.asarray(z) * self.h + lobe], -1)

    def shell(self, name, a0, mat):
        zs = np.unique(np.concatenate([[q[0] for q in PROF], np.linspace(0, .12, 8), np.linspace(.12, 1, 30)]))
        th = a0 + np.linspace(0, math.pi, 73)
        G = lambda k: np.stack([self.wrap(th, np.full_like(th, z), k) for z in zs])
        out, inn = G(0.0), G(-4.5)
        n, m = len(zs), len(th)
        V = np.concatenate([out.reshape(-1, 3), inn.reshape(-1, 3)])
        i = lambda a, b, c: c * n * m + a * m + b
        Fc = [(i(a, b, 0), i(a, b + 1, 0), i(a + 1, b + 1, 0), i(a + 1, b, 0)) for a in range(n - 1) for b in range(m - 1)]
        Fc += [(i(a, b, 1), i(a + 1, b, 1), i(a + 1, b + 1, 1), i(a, b + 1, 1)) for a in range(n - 1) for b in range(m - 1)]
        Fc += [(i(0, b, 0), i(0, b, 1), i(0, b + 1, 1), i(0, b + 1, 0)) for b in range(m - 1)]
        return raw(name, V, Fc, mat, True, 40)

    def slab(self, V, Fc, pts, k0, k1, inset=.12):
        """a raised patch: outline in (angle, height), its top a little smaller"""
        p = np.asarray(pts, np.float64)
        c = p.mean(0)
        b, n = len(V), len(p)
        for q, k in ((p, k0), (c + (p - c) * (1 - inset), k1)):
            V.extend(self.wrap(q[:, 0], q[:, 1], k).tolist())
        Fc.append(tuple(range(b + n, b + 2 * n)))
        Fc.extend((b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i) for i in range(n))

    def relief(self, side, a0, br, au):
        rnd = random.Random(5 + side)
        out, V, Fc, W, Wf, G, Gf = [], [], [], [], [], [], []
        for p in range(4):                                                   # four fields on each half
            c = a0 + (p + .5) * math.pi / 4
            for s in (-1, 1):                                                # ribs beside each field
                x = c + s * .352
                self.slab(V, Fc, [(x - .022, .37), (x + .022, .37), (x + .022, .80), (x - .022, .80)], -1, 2.6, .25)
            self.slab(V, Fc, [(c - .30, .395), (c + .30, .395), (c + .29, .565), (c - .29, .565)], -1, 1.0, .05)
            for i in range(3):                                               # nine studs
                for j in range(3):
                    x, z = c + (i - 1) * .20, .62 + j * .064
                    r = float(self.R(z))
                    o = turned(f'st{side}{p}{i}{j}', [(-1, 4.6), (.8, 4.6), (1.4, 3.4), (4.6, 2.7), (5.6, 1.5), (6.0, .1)], au, 'Z', 14)
                    n = Vector((math.cos(x), math.sin(x), .22)).normalized()
                    o.matrix_world = Matrix.Translation((math.cos(x) * r, math.sin(x) * r, z * self.h)) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                    out.append(o)
            for g in range(3):                                               # a line of script, cut and gilded
                for row in range(2):
                    x0, z0 = c + (g - 1) * .19, .265 - row * .073
                    for _ in range(6):
                        v = rnd.random() < .45
                        a, b = rnd.choice((-1, 0, 1)) * .046, rnd.choice((-1, -.5, 0, .5, 1)) * .024
                        w, hh = ((.009, rnd.uniform(.016, .030)) if v else (rnd.uniform(.030, .062), .0052))
                        self.slab(G, Gf, [(x0 + a * (v) - w, z0 + b * (not v) - hh), (x0 + a * v + w, z0 + b * (not v) - hh), (x0 + a * v + w, z0 + b * (not v) + hh), (x0 + a * v - w, z0 + b * (not v) + hh)], -1, .9, .1)
            for i in range(4):                                               # lotus petals over the shoulder and round the foot
                x = c + (i - 1.5) * math.pi / 16
                t = np.linspace(-1, 1, 9)
                self.slab(W, Wf, [(x + .092 * q, .845 + .052 * (1 - abs(q) ** 2.2)) for q in t] + [(x + .070, .842), (x - .070, .842)], -1, 2.0, .28)
                self.slab(W, Wf, [(x + .088 * q, .125 + .030 * (1 - abs(q) ** 2.2)) for q in t] + [(x + .066, .122), (x - .066, .122)], -1, 1.7, .28)
        out += [raw(f'ribs{side}', V, Fc, br), raw(f'petals{side}', W, Wf, au)]
        g = raw(f'script{side}', G, Gf, self.lit)
        self.glow.append(g)
        return out + [g]


def bell(which):
    def f(quick):
        import han2 as H
        px = S.scene(*H.BOX, quick, tilt=True, samples=20, bounces=4)
        S.sky(hexc('ffe9c4') * .55, hexc('7a4a1c') * .34, hexc('140803') * .6, 1.0, ((-2.25, .45, .10, .7, (8, 6.4, 4.2)), (-1.0, .3, .10, .6, (4.5, 3.2, 1.7)), (1.4, .7, .3, .3, (3, 2.2, 1.4))))
        B.light('SUN', (-70, -70, 90), hexc('fff0d2'), 3.4)
        B.light('SUN', (90, -10, 10), hexc('ff9a34'), 1.5)
        inner = B.light('POINT', (0, 0, 40), hexc('ffb54a'), 0, 18)
        b = Bell(H.R, H.H)
        for o in (b.far if which == 'near' else b.near + b.cap):
            o.visible_camera = False
        ce = math.cos(S.FLAT)

        def update(t):
            y, rock, toll, _, _ = H.pose(t)
            top = Matrix.Translation((0, 0, H.H))
            b.e.matrix_world = Matrix.Translation((0, 0, -(y - 6) / ce)) @ top @ Matrix.Rotation(rock, 4, 'Y') @ top.inverted() @ Matrix.Rotation(.32 + .10 * t, 4, 'Z')
            for o in b.glow:
                o.color = (1, 1, 1, 1.1 + 7 * toll)
            for o in b.near + b.far:
                if o not in b.glow:
                    o.color = (1, 1, 1, .02 + .16 * toll)
            inner.location = (0, 0, 40 - (y - 6) / ce)
            inner.data.energy = 5e4 + 4.5e5 * toll
        ts, im = S.run(T(31), update, quick)
        return ts, px, im
    return f


def flakes(quick):
    """the gilding lifts off in leaves and goes up"""
    import han2 as H
    px = S.scene(*H.BOX, quick, tilt=True, samples=14, bounces=3)
    room_steel(True)
    B.light('SUN', (-70, -70, 90), hexc('fff0d2'), 3.6)
    m = B.Mat('goldleaf')
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .5, 'Detail': 5.0}).outputs[0]
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.3, hexc('a85c10')), (.6, hexc('ffb93a')), (.8, hexc('ffedb0'))]), 'Metallic': .9, 'Roughness': .22, 'Emission Color': hexc('ffae38'), 'Emission Strength': m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], .8)})
    mat = m.surface(b.outputs[0])
    rnd = random.Random(9)
    z, q = zip(*PROF)
    P = []
    for i in range(110):
        s = rnd.uniform(2.6, 8.5)
        bm = bmesh.new()
        k = rnd.randint(5, 7)
        vs = [bm.verts.new((math.cos(j * math.tau / k) * s * rnd.uniform(.6, 1.2), math.sin(j * math.tau / k) * s * rnd.uniform(.6, 1.2), rnd.uniform(-.2, .2) * s)) for j in range(k)]
        c = bm.verts.new((0, 0, .22 * s))
        for j in range(k):
            bm.faces.new((vs[j], vs[(j + 1) % k], c))
        zz, th = rnd.random() ** .8, rnd.uniform(math.pi, math.tau) if i % 4 else rnd.uniform(0, math.pi)
        P.append((S.obj(f'g{i}', bm, mat), zz, th, float(np.interp(zz, z, q)) * H.R, H.FLAKE + .02 + .34 * zz * rnd.uniform(.6, 1.1) + rnd.uniform(0, .05), rnd.uniform(20, 110), rnd.uniform(60, 190), [rnd.uniform(-9, 9) for _ in range(3)], rnd.uniform(.26, .46)))

    def update(t):
        for o, zz, th, r, bo, vr, vz, w, lf in P:
            s = t - bo
            k = smooth(clamp(s / .03)) * (1 - smooth(prog(s, lf * .55, lf)))
            o.hide_render = k <= .03
            rr = r + 2 + vr * s
            a = th + 1.1 * s
            up = Matrix.Translation((math.cos(a) * rr, math.sin(a) * rr, zz * H.H + vz * s + 60 * s * s))
            from mathutils import Euler
            o.matrix_world = up @ Euler((w[0] * s, w[1] * s, w[2] * s)).to_matrix().to_4x4() @ Matrix.Rotation(th, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Scale(k, 4)
            o.color = (1, 1, 1, .4 + 3 * math.exp(-max(s, 0) * 9))
    ts, im = S.run([H.FLAKE + (i + .5) * F for i in range(15)], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Lysa
def spline(c, pts, cyclic=True):
    sp = c.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], 0, 1)
    sp.use_cyclic_u = cyclic


def flat(name, outlines, depth, bev, mat, res=3):
    """a plate cut from outlines (later ones inside earlier ones are holes), facing the viewer (-y)"""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.fill_mode = '2D', 'BOTH'
    c.extrude, c.bevel_depth, c.bevel_resolution = depth, bev, res
    for q in outlines:
        spline(c, q)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X')
    return o


def stained():
    """glass in leads: every piece its own depth of colour, alight from behind. object colour rgb = the glass, alpha = the light"""
    m = B.Mat('stained')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    oi = m.n('ShaderNodeObjectInfo')
    v = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 7.5, 'Randomness': .9}, feature='DISTANCE_TO_EDGE').outputs[0]
    c = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 7.5, 'Randomness': .9}, feature='F1').outputs[1]
    lead = m.math('MINIMUM', m.math('MULTIPLY', v, 16.0), 1.0)
    tone = m.n('ShaderNodeSeparateColor', {0: c}).outputs[0]
    sw = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 5.0, 'Detail': 6.0, 'Distortion': 2.4}).outputs[0]
    k = m.math('MULTIPLY', m.math('ADD', .50, m.math('MULTIPLY', tone, .75)), m.math('ADD', .55, m.math('MULTIPLY', sw, .9)))
    hot = mix(m, m.math('MINIMUM', m.math('MULTIPLY', m.math('POWER', m.math('MULTIPLY', oi.outputs['Alpha'], .46), 3.0), tone), .45), oi.outputs['Color'], hexc('fffbe0'))
    e = m.math('MULTIPLY', m.math('MULTIPLY', k, m.math('POWER', lead, 2.0)), m.math('MULTIPLY', oi.outputs['Alpha'], 2.1))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', sw, m.math('MULTIPLY', lead, .6)), 'Strength': .35, 'Distance': .02})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.n('ShaderNodeMix', {0: .70, 6: oi.outputs['Color'], 7: hexc('020d09')}, data_type='RGBA').outputs[2],
                                         'Roughness': .10, 'Specular IOR Level': .7, 'Coat Weight': 1.0, 'Coat Roughness': .03, 'Normal': bp.outputs[0], 'Emission Color': hot, 'Emission Strength': e})
    return m.surface(b.outputs[0])


JADE, DEEP, SEA, SUN, ROSE = hexc('06d07e'), hexc('028a4c'), hexc('0b5cf0'), hexc('ffa012'), hexc('ff2458')


class Rose:
    """radius 1, middle at the origin, facing -y"""

    def __init__(self):
        au = S.steel('gilt', (.95, .55, .15), .20, .45, scale=6.0, bump=.35, glow=hexc('ffb43c'))
        gl = stained()
        self.e = bpy.data.objects.new('rose', None)
        bpy.context.collection.objects.link(self.e)
        self.panes, holes, parts = [], [], []
        pol = lambda r, a: (r * math.sin(a), r * math.cos(a))
        N = 12

        def pane(pts, k, ring, col):
            c = np.mean(pts, 0)
            holes.append(pts)
            big = [tuple(c + (np.array(p) - c) * 1.10) for p in pts]
            o = flat(f'p{ring}{k:.3f}', [big], .008, 0, gl)
            o.location.y = .012
            self.panes.append((o, k, ring, col))
        for i in range(N):                                                   # long petals with a pointed head
            a = (i + .5) * math.tau / N
            ca, sa = math.sin(a), math.cos(a)
            r = np.linspace(.172, .600, 30)
            w = math.pi / N * r * .86 * np.clip((.602 - r) / .15, 0, 1) ** .55
            f = lambda q, v: (q * ca + v * sa, q * sa - v * ca)
            pts = [f(q, -v) for q, v in zip(r, w)] + [f(q, v) for q, v in zip(r[::-1], w[::-1])]
            pane(pts[:29] + pts[31:], i / N, 1, (JADE, DEEP * .8 + SEA * .35)[i % 2])
            c = pol(.624, i * math.tau / N)                                  # roundels between their heads
            pane([(c[0] + .056 * math.cos(q), c[1] + .056 * math.sin(q)) for q in np.linspace(0, math.tau, 20, False)], i / N, 2, SUN)
        for i in range(2 * N):                                               # outer arcade: arched lights
            a = i * math.tau / (2 * N)
            hw = math.tau / (4 * N) * .86
            pts = [pol(.716, a + hw * s) for s in (-1, 0, 1)] + [pol(.716 + .115 + .078 * math.cos(q * math.pi / 2), a + hw * math.sin(-q * math.pi / 2) * -1 * -1) for q in np.linspace(-1, 1, 9)]
            pane(pts, i / (2 * N), 3, (SEA, DEEP + JADE * .3)[i % 2])
        for i in range(6):
            c = pol(.098, (i + .5) * math.tau / 6)
            pane([(c[0] + .040 * math.cos(q), c[1] + .040 * math.sin(q)) for q in np.linspace(0, math.tau, 16, False)], i / 6, 0, ROSE)
        rim = [pol(.945 + .035 * abs(math.cos(a * N)) ** .7, a) for a in np.linspace(0, math.tau, 360, False)]
        parts.append(flat('tracery', [rim] + holes, .030, .010, au))
        for r, th in ((.950, .017), (.695, .009), (.158, .009)):              # mouldings
            c = bpy.data.curves.new('ring', 'CURVE')
            c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', th, 4
            spline(c, [pol(r, a) for a in np.linspace(0, math.tau, 160, False)])
            o = bpy.data.objects.new('ring', c)
            bpy.context.collection.objects.link(o)
            c.materials.append(au)
            o.matrix_world = Matrix.Translation((0, -.040, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            parts.append(o)
        for i in range(N):
            a = i * math.tau / N
            x, z = pol(1, a)
            parts.append(ball(f'bead{i}', (x * .945, -.050, z * .945), .026, au, sub=2))
            q = S.crystal(f'tip{i}', .075 if i % 3 else .13, .028, au, 4, .28, 4, .6, .004)
            q.matrix_world = Matrix.Translation((x * .96, 0, z * .96)) @ Vector((x, 0, z)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            parts.append(q)
        parts.append(ball('heart', (0, -.045, 0), .044, S.gem('heartgem', hexc('ff3f6e'), hexc('ff86a6'), 1.6, .04, .3, lines=0), (1, .6, 1), 2))
        self.gold = parts
        for o in parts + [p[0] for p in self.panes]:
            o.parent = self.e

    def set(self, x, y, r, spin, lit, glow=.05):
        self.e.matrix_world = Matrix.Translation((x, 0, -y)) @ Matrix.Rotation(math.radians(9), 4, 'Z') @ Matrix.Rotation(spin, 4, 'Y') @ Matrix.Scale(r, 4)
        s = 0
        for o, k, ring, col in self.panes:
            e = float(lit(np.float32(k), ring))
            o.color = (*[float(v) for v in col], .10 + e)
            s += e
        for o in self.gold:
            o.color = (1, 1, 1, glow * (.4 + s / len(self.panes)))
        return s / len(self.panes)


def rose(which):
    def f(quick):
        import lysa2 as L
        box_, ts, px_ = {'cast': (L.CAST, L.JOBS['lysa-s2-spark']['ts'], 1.5), 'bless': (L.BLESS, L.JOBS['lysa-s2-rose']['ts'], 1.5), 'halo': (L.HALO, L.JOBS['lysa-s2-halo']['ts'], 2)}[which]
        px = S.scene(*box_, quick, samples=24, bounces=3, px=px_)
        S.sky(hexc('fff2d8') * .8, hexc('a8843c') * .55, hexc('1c1006'), 1.0, ((-2.2, .55, .20, .7, (7, 6, 4.4)), (-.9, .2, .16, .6, (3, 2.8, 1.8)), (1.4, .7, .3, .3, (1.4, 2.4, 2.0))))
        B.light('SUN', (-60, -60, 100), hexc('fff4dc'), 3.6)
        B.light('SUN', (80, -30, -50), hexc('35d99a'), 1.0)
        w = Rose()

        def update(t):
            x, y, r, spin, lit, _ = L.state(which, t)
            w.set(x, y, r, spin, lit)
        ts, im = S.run(ts, update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Aren
def knight_sword():
    """1 unit from pommel to point along +z, the hilt's cross at .21; its flat faces the viewer (-y)"""
    au = S.steel('swordgold', (1.0, .60, .17), .15, .30, scale=9.0, bump=.10, glow=hexc('ffb43a'))
    dk = S.steel('darkgold', (.42, .20, .05), .30, .5, scale=8.0, bump=.4)
    lit = S.light_mat('rune', hexc('ffd98a'))
    V, Fc = [], []
    secs = [(.215, .037), (.30, .034), (.62, .031), (.86, .027), (.94, .017), (1.0, 0)]
    for z, w in secs:                                                        # hexagon with a fuller let into both faces
        t, fw = .0125 * min(1, w / .027), w * .26
        fu = .55 if z < .70 else 1.0
        V += [(-w, 0, z), (-fw * 1.5, -t, z), (-fw * .6, -t * fu, z), (fw * .6, -t * fu, z), (fw * 1.5, -t, z), (w, 0, z), (fw * 1.5, t, z), (fw * .6, t * fu, z), (-fw * .6, t * fu, z), (-fw * 1.5, t, z)]
    n = 10
    for a in range(len(secs) - 1):
        for i in range(n):
            Fc.append((a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i))
    P = [raw('blade', V, Fc, au)]
    P.append(box('rfuller', (0, -.0074, .47), (.0075, .0016, .44), lit, 0))
    for i in range(4):                                                       # runes beside it
        P.append(box(f'r{i}', (0, -.0074, .72 + i * .032), (.013 - .002 * i, .0016, .0055), lit, 0))
    bm = bmesh.new()                                                         # the guard: two swept wings
    prof = [(0, .222, .030), (.045, .214, .024), (.085, .222, .018), (.120, .243, .013), (.142, .268, .005)]
    rows = []
    for s in (-1, 1):
        rows = []
        for x, z, r in prof:
            rows.append([bm.verts.new((s * x, math.cos(a) * r * .62, z + math.sin(a) * r)) for a in (j * math.tau / 10 for j in range(10))])
        for a, b in zip(rows, rows[1:]):
            for j in range(10):
                bm.faces.new((a[j], a[(j + 1) % 10], b[(j + 1) % 10], b[j]))
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P.append(S.obj('guard', bm, au, smooth=True))
    for s in (-1, 1):
        for j, (x, z, ln) in enumerate(((.058, .222, .055), (.088, .230, .045), (.112, .244, .035))):   # feathers of the wing
            c = S.crystal(f'q{s}{j}', ln, .0075, au, j, .3, 4, .8, .001)
            c.matrix_world = Matrix.Translation((s * x, 0, z)) @ Vector((s * .35, 0, -1)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            P.append(c)
    g = S.gem('ruby', hexc('ff5a1c'), hexc('ffb060'), 1.7, .04, .3, lines=0)
    P += [ball('gem', (0, -.018, .222), .019, g, (1, .7, 1.25), 2), turned('bezel', [(-.020, .001), (-.021, .024), (-.016, .027), (-.010, .024)], au, 'Z', 24)]
    P[-1].matrix_world = Matrix.Translation((0, 0, .222)) @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Scale(-1, 4, (0, 0, 1))
    P += [turned('grip', [(.055, .012), (.06, .0145), (.125, .0165), (.195, .0145), (.20, .012)], dk, 'Z', 20), turned('pommel', [(0, .004), (.004, .016), (.018, .025), (.034, .025), (.048, .016), (.056, .010)], au, 'Z', 8, False)]
    w = helix('wire', .062, .192, .0158, 9, .0022, au, 0, 200)
    w.matrix_world = Matrix.Rotation(-math.pi / 2, 4, 'Y')
    P.append(w)
    return P


def swords(quick):
    import aren2 as A
    px = S.scene(*A.BOX, quick, samples=24, bounces=4)
    S.sky(hexc('ffedcc') * .6, hexc('8a5418') * .34, hexc('1a0a02') * .7, 1.0, ((-2.55, .25, .34, .8, (2.0, 1.35, .60)), (-.60, .2, .30, .7, (1.0, .62, .25)), (-1.57, .2, .10, .5, (.9, .55, .22)), (-2.0, .5, .05, .6, (8, 7, 5)), (1.4, .7, .3, .3, (3, 2.2, 1.4))))
    B.light('SUN', (-50, -80, 90), hexc('fff3da'), 3.0)
    B.light('SUN', (90, -20, -30), hexc('ff9e36'), 1.4)
    base = knight_sword()
    sets = []
    for i in range(7):
        if i == 0:
            c = base
        else:
            c = []
            for o in base:
                q = o.copy()
                bpy.context.collection.objects.link(q)
                c.append(q)
        local = [o.matrix_world.copy() for o in base] if i == 0 else sets[0][2]
        sets.append((bpy.data.objects.new(f'sword{i}', None), c, local))
        bpy.context.collection.objects.link(sets[-1][0])

    def update(t):
        flash = math.exp(-((t - .16) / .07) ** 2) + .8 * math.exp(-((t - .40) / .08) ** 2)
        for n, ((_, parts, local), (x, y, ln, a, roll)) in enumerate(zip(sets, A.fan(t))):
            k = ln * 1.06
            M = Matrix.Translation((x, .5 * (6 - n) * 3, -y)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Diagonal((k * 1.75, k * 1.75, k, 1)) @ Matrix.Translation((0, 0, -.03))
            for o, l in zip(parts, local):
                o.matrix_world = M @ l
                o.color = (1, 1, 1, 2.5 + 5 * flash if o.name.startswith('r') else .05 + .22 * flash)
    ts, im = S.run(A.JOBS['aren-s2-swords']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ Sylas
def dark_moon():
    """a dead moon: craters that only show where the light rakes them"""
    m = B.Mat('moon')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    h = None
    for sc, k in ((1.6, 1.0), (3.4, .55), (7.5, .28)):                        # bowls with raised lips
        d = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': sc, 'Randomness': 1.0}, feature='F1').outputs[0]
        bowl = m.ramp(d, [(0, 0.0), (.28, .05), (.38, 1.0), (.50, .55), (.62, .5)])
        q = m.math('MULTIPLY', bowl, k)
        h = q if h is None else m.math('ADD', h, q)
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 3.0, 'Detail': 10.0, 'Roughness': .68}).outputs[0]
    h = m.math('ADD', h, m.math('MULTIPLY', n, .6))
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', h, .1)), [(.3, hexc('0a1220')), (.55, hexc('1c2c42')), (.8, hexc('4a647e'))])
    bp = m.n('ShaderNodeBump', {'Height': h, 'Strength': 1.0, 'Distance': .11})
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .25}).outputs['Facing']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .62, 'Specular IOR Level': .4, 'Normal': bp.outputs[0], 'Emission Color': hexc('4fdcff'), 'Emission Strength': m.math('MULTIPLY', m.math('POWER', fr, 9.0), 1.1)})
    return ball('moon', (0, 0, 0), 1, m.surface(b.outputs[0]), sub=6)


def sight_blade(i, st, ed, lit):
    """1 unit long, its point at the origin, its foot at +x"""
    V = [(0, 0, 0), (.30, 0, .150), (.62, 0, .085), (1.0, 0, .230), (.90, 0, 0), (1.0, 0, -.230), (.62, 0, -.085), (.30, 0, -.150), (.34, -.075, 0), (.34, .075, 0), (.80, -.055, 0), (.80, .055, 0)]
    Fc = []
    for t, u, fl in ((8, 10, 1), (9, 11, -1)):
        f = [(0, 1, t), (1, 2, u, t), (2, 3, 4, u), (4, 5, 6, u), (6, 7, t, u), (7, 0, t)]
        Fc += [q[::fl] for q in f]
    o = raw(f'blade{i}', V, Fc, st)
    g = box(f'groove{i}', (.50, -.075, 0), (.42, .02, .010), lit, 0)
    e = S.crystal(f'point{i}', .26, .045, ed, 3, .4, 4, .9, .004)
    e.matrix_world = Matrix.Translation((.24, -.02, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
    return [o, g, e]


def moon_scene(which, frames):
    def f(quick):
        import sylas1 as Y
        bx = {'charge': Y.CHARGE, 'fly': Y.FLYBOX, 'brand': Y.BRAND, 'mark-in': Y.MARKIN, 'mark': Y.MARK}[which]
        px = S.scene(*bx, quick, samples=26, bounces=4, px=2 if which == 'mark' else 1.5)
        S.sky(hexc('cfe8ff') * .5, hexc('1e4a78') * .34, hexc('02060e'), 1.0, ((-2.3, .5, .12, .7, (6.6, 7.6, 8.2)), (-.7, .3, .16, .5, (1.6, 3.4, 5.2)), (1.4, .7, .3, .3, (2, 2.6, 3))))
        B.light('SUN', (-70, 10, 70), hexc('dff6ff'), 5.0)                    # rakes the moon from behind its shoulder
        B.light('SUN', (-50, -90, 80), hexc('f2fbff'), 1.4)
        B.light('SUN', (70, 0, -60), hexc('29bfe6'), 2.4)
        moon = dark_moon()
        st, ed, lit = S.steel('blued', hexc('4a6684'), .20, .5, scale=4.0, bump=.3), S.steel('edge', hexc('d4ecfa'), .12, .2, scale=4.0), S.light_mat('vein', hexc('46e0ff'))
        blades = [sight_blade(i, st, ed, lit) for i in range(4)]
        local = [[o.matrix_world.copy() for o in b] for b in blades]
        arcs = []
        if which == 'brand':                                                 # the graduated ring of the sight, in four quarters
            for i in range(4):
                a = np.linspace(.20, math.pi / 2 - .20, 24)
                out = [(math.cos(q), math.sin(q)) for q in a] + [(.94 * math.cos(q), .94 * math.sin(q)) for q in a[::-1]]
                arcs.append((flat(f'arc{i}', [out], .012, .008, ed), i))
                for j in range(9):
                    q = .26 + j * (math.pi / 2 - .52) / 8
                    ln = .11 if j % 4 == 0 else .055
                    t = box(f'tick{i}{j}', (0, 0, 0), (ln, .02, .010), lit if j % 4 == 0 else ed, 0)
                    t.matrix_world = Matrix.Rotation(-q, 4, 'Y') @ Matrix.Translation((.94 - ln / 2, -.01, 0))
                    t.parent = None
                    arcs.append((t, i))
            keep = [o.matrix_world.copy() for o, _ in arcs]
        bolt = dusk_bolt(1.30, True) if which == 'fly' else None

        def update(t):
            x, y, r, r0, r1, w, rot, al, ring = Y.sight(which, t)
            moon.matrix_world = Matrix.Translation((x, 0, -y)) @ Matrix.Rotation(.5 + t * (.5 if which != 'mark' else 0), 4, 'Y') @ Matrix.Rotation(.7, 4, 'Z') @ Matrix.Scale(r * .985, 4)
            for i, (b, lo) in enumerate(zip(blades, local)):
                a = rot + i * math.pi / 2
                L = max(r1 - r0, .1)
                M = Matrix.Translation((x, -6, -y)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation((r0, 0, 0)) @ Matrix.Rotation(.5, 4, 'X') @ Matrix.Diagonal((L, w * 5, w * 5, 1))
                for o, l in zip(b, lo):
                    o.hide_render = al < .05
                    o.matrix_world = M @ l
                    o.color = (1, 1, 1, 7)
            if arcs:
                sp = 1.2 * (1 - smooth(prog(t, .04, .245)))                   # the ring turns and drops into its notch
                for (o, i), k in zip(arcs, keep):
                    o.hide_render = al < .05
                    o.matrix_world = Matrix.Translation((x, 4, -y)) @ Matrix.Rotation(-sp - i * math.pi / 2, 4, 'Y') @ Matrix.Scale(ring, 4) @ k
                    o.color = (1, 1, 1, 5)
            if bolt:
                bolt[0].matrix_world = Matrix.Translation((4, 0, 0)) @ Matrix.Rotation(t * 1.05 + .3, 4, 'X')
                for q in bolt[1]:
                    q.color = (1, 1, 1, 7)
        ts, im = S.run(frames(Y), update, quick)
        return ts, px, im
    return f


SCENES = {'han-bell-near': bell('near'), 'han-bell-far': bell('far'), 'han-flakes': flakes, 'lysa-rose-cast': rose('cast'), 'lysa-rose-bless': rose('bless'), 'lysa-rose-halo': rose('halo'), 'aren-swords': swords,
          'sylas-moon-charge': moon_scene('charge', lambda Y: [t for t in Y.JOBS['sylas-s1-eclipse']['ts'] if t < .32]), 'sylas-moon-fly': moon_scene('fly', lambda Y: range(7)),
          'sylas-moon-brand': moon_scene('brand', lambda Y: Y.JOBS['sylas-s1-brand']['ts']), 'sylas-moon-in': moon_scene('mark-in', lambda Y: Y.JOBS['sylas-s1-mark-in-hd']['ts']),
          'sylas-moon-mark': moon_scene('mark', lambda Y: Y.JOBS['sylas-s1-mark-hd']['ts'])}
