"""Jadecrest Guardian. The print of his paw sunk into the floor and the claws of jade that come up through it; bamboo of jade with gold at every joint, once as
the ring he lands in and once as the forest behind him; the karst towers, the great bi disc, and the yoke of jade that is left round the ankles."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_aegis import au, split, wire
from b_beasts import mix
from b_ground import ball, hold_floor, turned
from b_grove import tex
from b_roots import ELEV, FL, UP, Root, attr, dark, tilt_out
from kit import TAU, clamp, hexc, out3, sstep


def glade(k=1.0):
    S.sky(hexc('eafff4') * .62 * k, hexc('5ac89a') * .40 * k, hexc('06140e'), 1.0, ((-2.35, .5, .16, .7, (7, 8, 7.4)), (-.8, .3, .14, .6, (2.0, 5.0, 3.6)), (1.4, .6, .3, .4, (2.4, 4.6, 3.6))))
    B.light('SUN', (-70, -70, 95), hexc('fffaf0'), 4.0 * k)
    B.light('SUN', (80, 50, 40), hexc('5affc0'), 3.0 * k)


def field(name, X, Y, Z, keep, mat, attrs=None):
    """a surface over a grid of points; keep = which of them there are; attrs = {name: (h, w, 3)}"""
    h, w = X.shape
    idx = np.arange(h * w).reshape(h, w)
    q = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
    F = np.stack([idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]], -1).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(h * w)
    me.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for n, v in (attrs or {}).items():
        a = me.attributes.new(n, 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', v.astype(np.float32).ravel())
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ jade
def jade(name='jade', dark_=hexc('011a13'), mid=hexc('066a48'), light=hexc('3fc492'), pale=hexc('d2ffe8'), along=True, scale=.030, gold=1.0, clear=.25):
    """old polished jade: clouds and pale veins deep in it, a few seams mended with gold; paler towards the point. object colour: alpha = light in it, red = none of the gold"""
    m = B.Mat(name)
    co = attr(m, 'rest').outputs['Vector'] if along else m.n('ShaderNodeTexCoord').outputs['Object']
    u = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']}).outputs[1] if along else 0.0
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale, 'Detail': 7.0, 'Roughness': .62, 'Distortion': 1.6}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * .9, 'Detail': 4.0, 'Roughness': .55, 'Distortion': 1.1}).outputs[0]
    v = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', f, .5)), 15.0)), 0.0), 1.6)
    k = m.math('ADD', m.math('MULTIPLY', n, .85), m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', u, 0.0), 1.5), .42) if along else .10)
    col = m.ramp(k, [(.24, dark_), (.52, mid), (.78, light), (1.0, pale)])
    col = mix(m, m.math('MULTIPLY', v, .30), col, light)
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 1.8, 'Detail': 4.0}).outputs[1], 1: (.55 / scale,) * 3}, operation='MULTIPLY').outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': scale * .62}, feature='DISTANCE_TO_EDGE').outputs[0]
    where = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .47), 12.0), 0.0), 1.0)
    seam = m.math('MULTIPLY', m.math('MULTIPLY', m.math('LESS_THAN', cr, .020), where), gold)
    col = mix(m, seam, col, hexc('ffc04a'))
    oi = m.n('ShaderNodeObjectInfo')
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    e = m.math('ADD', m.math('ADD', m.math('MULTIPLY', v, .30), m.math('MULTIPLY', m.math('POWER', fr, 3.0), .55)), m.math('MULTIPLY', m.math('POWER', m.math('SUBTRACT', 1.0, u), 5.0), .55) if along else 0.0)
    e = m.math('ADD', e, m.math('MULTIPLY', seam, .9))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('SUBTRACT', .20, m.math('MULTIPLY', seam, .02)), 'Metallic': seam, 'Transmission Weight': m.math('MULTIPLY', m.math('SUBTRACT', 1.0, seam), clear), 'IOR': 1.52,
                                         'Subsurface Weight': .30, 'Subsurface Radius': (.5, 1.0, .75), 'Subsurface Scale': 7.0, 'Coat Weight': 1.0, 'Coat Roughness': .04,
                                         'Emission Color': mix(m, seam, hexc('4affb4'), hexc('ffb038')), 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    return m.surface(b.outputs[0])


def paving(name='paving'):
    """the grey flagstones of his court, moss in the cracks"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .05, 'Detail': 10.0, 'Roughness': .70}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .45, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3)), edge), [(.26, hexc('1c2224')), (.50, hexc('4c5458')), (.70, hexc('858c8c')), (.94, hexc('ccd4cc'))])
    col = mix(m, k.outputs[0], col, hexc('0a1a14'))                            # broken stone is dark and damp
    oi = m.n('ShaderNodeObjectInfo')
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .4)), 'Strength': .7, 'Distance': 2.0})
    v = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .028, 'Detail': 5.0, 'Roughness': .62, 'Distortion': 1.3}).outputs[0]
    v = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', v, .5)), 11.0)), 0.0), 1.5)
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', v, 1.5), m.math('MULTIPLY', n, .40)), m.math('MULTIPLY', k.outputs[1], oi.outputs['Alpha']))      # jade light runs over the bottom of it
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .72, 'Specular IOR Level': .4, 'Normal': bp.outputs[0], 'Emission Color': m.ramp(v, [(.0, hexc('0fa870')), (.7, hexc('4affb0')), (1.0, hexc('d8ffec'))]), 'Emission Strength': e})
    x = m.n('ShaderNodeMixShader', {0: k.outputs[2]})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1])
    m.t.links.new(b.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


# ------------------------------------------------------------------ the print of the paw
def print_(quick):
    """0 the broken stone in daylight; 1 only the light that runs over its bottom"""
    import jadecrest as V
    px = S.scene(*V.PRINTBOX, quick, tilt=math.asin(V.LOOK), samples=36, bounces=3, px=1.25)
    S.sky(hexc('e8f0f0') * .50, hexc('9aa8a4') * .30, hexc('0c1210'), 1.0)
    B.light('SUN', (-70, -50, 62), hexc('fffaf0'), 3.6)
    B.light('SUN', (80, 50, 40), hexc('8affcc'), .8)
    W, H, ox, oy = V.PRINTBOX
    st = .7
    X, Y = np.meshgrid(np.arange(-ox, W - ox, st, dtype=np.float32), np.arange(-oy, H - oy, st, dtype=np.float32))
    w = (tex('cloud', X / 130, Y / 130, 5) - .5) * 9
    d, _ = V.paw(X + w * .6, Y + w)
    r1, r2, c = tex('ridge', X / 90, Y / 90, 3), tex('fine', X / 60, Y / 60, 4), tex('cloud', X / 60, Y / 60, 8)
    # the slabs round the print have broken and tip into it
    P = np.random.default_rng(5).uniform((-ox, -oy), (W - ox, H - oy), (150, 2))
    best, sec, who = np.full(X.shape, 1e9), np.full(X.shape, 1e9), np.zeros(X.shape, int)
    for i, (a, b) in enumerate(P):
        q = np.hypot(X - a, Y - b)
        m = q < best
        sec = np.where(m, best, np.minimum(sec, q))
        best = np.where(m, q, best)
        who = np.where(m, i, who)
    crack = np.exp(-((sec - best) / 1.6) ** 2)
    R = np.random.default_rng(6)
    off, tx, ty = R.uniform(-1, 1, 150)[who], R.uniform(-.10, .10, 150)[who], R.uniform(-.10, .10, 150)[who]
    slab = 2.6 * off + tx * (X - P[who, 0]) + ty * (Y - P[who, 1])
    near = np.exp(-np.maximum(-d, 0) / 13)
    ins = sstep(-2.0, 7.0, d + 3.4 * (r2 - .5))
    Z = -19 * ins + (5.0 * np.exp(-((d + 6) / 6.5) ** 2) + slab * near) * (1 - ins) - 2.4 * crack * near * (1 - ins) + (2.2 * (c - .5) + 1.2 * (r1 - .5)) * (.4 + .6 * ins)
    alpha = sstep(-24, -9, d + 13 * (c - .5) - 5 * crack)
    k = np.stack([np.clip(ins * (1 - .55 * sstep(4, 16, d)) + .8 * crack * near, 0, 1), ins * sstep(1, 8, d), alpha], -1)
    o = field('print', X, -Y / V.LOOK, Z, alpha > .01, paving(), dict(k=k))

    def update(q):
        if q:
            dark()
        o.color = (1, 1, 1, 1.0 if q else 0)
    ts, im = S.run([0, 1], update, False)
    return ts, px, im


# ------------------------------------------------------------------ the claws
class Claw:
    def __init__(self, i, mat, stone, seed):
        self.r = Root(f'c{i}', mat, 70, 40, seed, 0, .15, 0, 16, 150, 0, .10)
        a = self.r.A                                                          # a keel in front, a hollow behind
        self.r.R = self.r.R * (1 + .16 * np.exp(-(np.angle(np.exp(1j * a)) / .45) ** 2) - .10 * np.exp(-(np.angle(np.exp(1j * (a - math.pi))) / .7) ** 2))
        r = random.Random(seed)
        self.s = []
        for j in range(6):
            an = TAU * (j + r.uniform(-.3, .3)) / 6
            self.s.append((S.plate(f'c{i}s{j}', r.uniform(8, 14), r.uniform(4, 7), stone, seed * 9 + j, 7), an, r.uniform(.45, .9), r.uniform(0, 6), r.uniform(.9, 1.25)))

    def lay(self, x, y, h, w, lean, up, glow, slabs):
        """picture px of its root, height, half width, how far it bends on; up 0..1"""
        if up <= .01:
            self.r.lay(np.zeros((70, 3)), np.zeros(70))
        else:
            k = np.linspace(0, 1, 70)
            hh = (h * up + 16) / .94
            P = np.stack([x + lean * up * (k * .35 + 1.0 * k ** 2.4), np.full(70, -y / .34), hh * (k - .42 * .34 * k ** 3.2) - 16], 1)
            W = w * (.55 + .45 * up) * (1 - k) ** .72 * np.clip(k * 9 + .75, 0, 1) + .05
            self.r.lay(P, W, glow, flat=.78)
        for o, a, le, sp, q in self.s:
            tilt_out(o, Vector((x + math.cos(a) * w * q, (-y + 0) / .34 + math.sin(a) * w * q * 1.7, 1.0 + 2.0 * slabs)), a, -le * slabs, sp, slabs * min(1, w / 15) if slabs > .03 else 0)


def claws(near):
    """as long as they come up; later pictures are the last one. + 10: only their light"""
    def f(quick):
        import jadecrest as V
        px = S.scene(*V.CLAWBOX, quick, tilt=True, samples=34, bounces=6, px=1.25)
        glade()
        hold_floor()
        mat, st = jade(), S.stone('slab', hexc('161c1c'), hexc('4c5454'), hexc('9aa29c'), .07)
        C = [(Claw(i, mat, st, i + 3), q, b) for q, b, i in V.ITEMS if (q[1] >= -20) == near]
        mode = [0]

        def update(q):
            t = q % 10
            if q >= 10 and not mode[0]:
                mode[0] = 1
                dark()
            for c, (x, y, h, w, ln), b in C:
                s = t - b
                up = out3(clamp(s / .12)) * (1 + .10 * math.exp(-max(s, 0) * 9) * math.sin(s * 34)) if s > 0 else 0
                c.lay(x, y + 6, h, w, ln, up, 1.0 if q >= 10 else .22, out3(clamp(s / .10)) if s > 0 else 0)
        ts = [t for t in V.JOBS['jade-paw-slam']['ts'] if t < V.STILL] + [V.STILL]
        ts, im = S.run(ts + [10 + t for t in ts], update, quick)
        return ts, px, im
    return f


def chips(quick):
    """four broken pieces of jade, twelve poses each"""
    px = S.scene(30, 30, 15, 15, quick, samples=30, bounces=6, px=2)
    glade()
    g = jade('chip', along=False, scale=.11, gold=.6)
    P = [S.crystal('c0', 20, 3.8, g, 4, .42, 5, .7, .3, double=True), S.chip('c1', 9, g, 5, .5), S.crystal('c2', 14, 4.6, g, 9, .5, 5, .8, .3, double=True), S.chip('c3', 8, g, 11, .7)]

    def update(q):
        i, k = divmod(int(q), 12)
        for j, o in enumerate(P):
            o.hide_render = j != i
            o.matrix_world = Euler((k * TAU / 12, .5 + i * .8, .7 * math.sin(k * TAU / 12))).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -4 if j % 2 == 0 else 0))
            o.color = (1, 1, 1, .5)
    ts, im = S.run(range(48), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ bamboo
def cane(name='cane', cols=('04402a', '0f8a58', '5fd898', 'd6ffe4'), glow=1.0):
    """a stalk of clear green jade, gold at the joints. k = (joint, along, which stalk)"""
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    co = attr(m, 'rest').outputs['Vector']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.5, .5, .045)}).outputs[0], 'Scale': 1.0, 'Detail': 6.0, 'Roughness': .6}).outputs[0]
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .75), m.math('MULTIPLY', k.outputs[2], .30)), [(.28, hexc(cols[0])), (.50, hexc(cols[1])), (.74, hexc(cols[2])), (.96, hexc(cols[3]))])
    j = m.math('GREATER_THAN', k.outputs[0], .52)
    col = mix(m, m.math('MULTIPLY', k.outputs[0], .8), col, hexc('eafff0'))      # white bloom beside the joint
    col = mix(m, j, col, hexc('ffbe48'))
    oi = m.n('ShaderNodeObjectInfo')
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .3}).outputs['Facing']
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .18, 'Metallic': j, 'Coat Weight': 1.0, 'Coat Roughness': .05, 'Subsurface Weight': .25, 'Subsurface Radius': (.5, 1.0, .7), 'Subsurface Scale': 4.0,
                                         'Emission Color': mix(m, j, hexc('3affa4'), hexc('ffb038')), 'Emission Strength': m.math('MULTIPLY', m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('POWER', fr, 2.5), .8), .06), glow), oi.outputs['Alpha'])})
    return m.surface(b.outputs[0])


def blade_mat(name='leaf', cols=('0a4a2a', '1f8a48', '5cc066', 'd8f08a')):
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', k.outputs[1], .45), m.math('MULTIPLY', k.outputs[2], .55)), [(.05, hexc(cols[0])), (.40, hexc(cols[1])), (.72, hexc(cols[2])), (1.0, hexc(cols[3]))])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .34, 'Coat Weight': .5, 'Coat Roughness': .15})
    t = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    x = m.n('ShaderNodeMixShader', {0: .42})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(t.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


class Bamboo:
    """one stalk with its leaves; bends, sways, is cut through"""

    def __init__(self, name, mats, seed, h, w, step=34, size=(28, 50), fans=2, bare=.34, cut=None):
        r = random.Random(seed)
        self.h, self.w = h, w
        n, m = max(14, int(h / 2.6)), 12
        k = np.linspace(0, 1, n)
        if cut:                                                               # two rings lie in the cut, nothing between them
            k = np.sort(np.r_[k, cut, cut + 1e-6])
            n += 2
        z = k * h / step + r.random()
        joint = np.abs(np.mod(z + .5, 1) - .5) * step
        side = np.where(np.mod(z + .5, 1) > .5, 1.0, .75)
        self.R = w * (1 - .45 * k) * (1 + .22 * np.exp(-(joint / 1.7) ** 2) - .06 * np.exp(-((joint - 4) / 2.5) ** 2) * side) * np.clip((1 - k) * h / 16, 0, 1) ** .6 + .05
        A = np.arange(m) * TAU / m
        self.k, self.A = k, A
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) if not (cut and k[i] == cut) for j in range(m)]
        ph = r.random()
        K = np.stack(np.broadcast_arrays(np.exp(-(joint / 2.0) ** 2)[:, None], k[:, None], np.full((n, m), ph)), -1).reshape(-1, 3)
        rest = np.stack(np.broadcast_arrays(np.cos(A)[None] * w, np.sin(A)[None] * w, (k * h + seed * 31)[:, None]), -1).reshape(-1, 3)
        # the leaves: fans of three to five on thin twigs at the joints
        V, FL_, LK, L0 = [], [], [], []
        base = n * m
        nodes = [q for q in (np.arange(1, int(h / step) + 2) - z[0]) * step / h if bare < q < .985]
        for q in nodes + [.985]:
            for _ in range(fans):
                a = r.uniform(0, TAU)
                tw = np.array([math.cos(a), math.sin(a) * .8, .55 + .5 * r.random()])
                tw /= np.linalg.norm(tw)
                tl = r.uniform(6, 17) * (1.25 - .5 * q)
                c = tw * tl
                # the twig
                i0 = len(V)
                for u in (0, 1):
                    for d in ((.7, 0, 0), (-.4, .6, 0), (-.4, -.6, 0)):
                        V.append(c * u + np.array(d) * (1.1 - .5 * u))
                        L0.append(q)
                        LK.append((0, 0, ph))
                FL_ += [(i0 + j, i0 + (j + 1) % 3, i0 + 3 + (j + 1) % 3, i0 + 3 + j) for j in range(3)]
                for j in range(r.randint(3, 5)):
                    b = a + r.uniform(-1.1, 1.1)
                    d = np.array([math.cos(b), math.sin(b) * .8, r.uniform(-.55, .35)])
                    d /= np.linalg.norm(d)
                    sd = np.cross(d, (0, 0, 1.0))
                    sd /= np.linalg.norm(sd)
                    nm = np.cross(sd, d)
                    ro = r.uniform(-.9, .9)
                    sd = sd * math.cos(ro) + nm * math.sin(ro)
                    ln = r.uniform(*size) * (1.1 - .35 * q)
                    wd, dr, lk = ln * r.uniform(.060, .085), r.uniform(.18, .42), r.random()
                    i0, s = len(V), 7
                    for i in range(s):
                        u = i / (s - 1)
                        p = c * .95 + d * ln * u - np.array([0, 0, 1]) * ln * dr * u * u
                        hw = wd * min(1, u * 6 + .15) ** .7 * (1 - u) ** .62 + .02
                        for e in (-1, 0, 1):
                            V.append(p + sd * hw * e + np.array([0, 0, 1]) * (abs(e) * hw * .35))
                            L0.append(q)
                            LK.append((0, u, lk))
                    for i in range(s - 1):
                        for e in range(2):
                            FL_.append((i0 + i * 3 + e, i0 + i * 3 + e + 1, i0 + (i + 1) * 3 + e + 1, i0 + (i + 1) * 3 + e))
        self.V, self.L0 = np.array(V), np.array(L0)
        F2 = [tuple(base + i for i in f) for f in FL_]
        self.o = B.mesh(name, np.zeros((base + len(V), 3)), F + F2, mats[0], True)
        self.o.data.materials.append(mats[1])
        self.o.data.polygons.foreach_set('material_index', np.r_[np.zeros(len(F), np.int32), np.ones(len(F2), np.int32)])
        for nm, v in (('k', np.concatenate([K, np.array(LK)])), ('rest', np.concatenate([rest, self.V]))):
            a = self.o.data.attributes.new(nm, 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', v.astype(np.float32).ravel())

    def way(self, k, h, lean, sway):
        x = lean * k ** 1.8 + sway * k ** 1.5
        dx = 1.8 * lean * np.maximum(k, 1e-4) ** .8 + 1.5 * sway * np.maximum(k, 1e-4) ** .5
        q = np.arctan2(dx, h)
        return x, h * k - .5 * np.abs(lean) * k ** 2.2 * np.minimum(np.abs(lean) / h, 1) * 1.2, q

    def lay(self, foot, up=1.0, lean=0.0, sway=0.0, glow=.3, cut=None, leaf=1.0):
        """foot in the world; up: how much of its height has come out; cut = (height share, dx, dz, turn): what has become of all that is above it"""
        self.o.hide_render = up <= .03
        if self.o.hide_render:
            return
        h = self.h * up
        x, z, q = self.way(self.k, h, lean, sway)
        R = self.R * (.55 + .45 * min(up, 1))
        c, s, ca, sa = np.cos(q)[:, None], np.sin(q)[:, None], np.cos(self.A)[None], np.sin(self.A)[None]
        P = np.stack(np.broadcast_arrays(x[:, None] + ca * R[:, None] * c, sa * R[:, None], z[:, None] - ca * R[:, None] * s), -1).reshape(-1, 3)
        x, z, q = self.way(self.L0, h, lean, sway)
        V = self.V * leaf
        c, s = np.cos(q), np.sin(q)
        Q = np.stack([x + V[:, 0] * c + V[:, 2] * s, V[:, 1], z - V[:, 0] * s + V[:, 2] * c], -1)
        P = np.concatenate([P, Q])
        if cut:
            kc, dx, dz, ro = cut
            m = np.concatenate([np.repeat(self.k, len(self.A)), self.L0]) > kc
            x, z, _ = self.way(np.array([kc]), h, lean, sway)
            ro, dz = max(-1.5, min(1.5, ro)), max(dz, self.w - z[0])                # until it lies on the floor
            q = P[m] - np.array([x[0], 0, z[0]])
            c, s = math.cos(ro), math.sin(ro)
            P[m] = np.stack([x[0] + dx + q[:, 0] * c + q[:, 2] * s, q[:, 1], z[0] + dz - q[:, 0] * s + q[:, 2] * c], -1)
        self.o.data.vertices.foreach_set('co', P.astype(np.float32).ravel())
        self.o.data.update()
        self.o.update_tag()
        self.o.matrix_world = Matrix.Translation(foot)
        self.o.color = (1, 1, 1, float(glow))


def soil(i, x, y, w, mat, r):
    """the floor it has broken"""
    o = []
    for j in range(5):
        a = TAU * (j + r.uniform(-.3, .3)) / 5
        p = S.plate(f'so{i}{j}', r.uniform(4, 8), r.uniform(2.5, 4), mat, i * 7 + j, 6)
        o.append((p, a, r.uniform(.3, .75), r.uniform(0, 6), Vector((x + math.cos(a) * w * 1.1, -y / FL + math.sin(a) * w * 1.9, 1.5))))
    return o


def ring(near):
    """the grove he lands in: up in a blink, bent away from him, then the wind goes through it"""
    def f(quick):
        import jadecrest as V
        px = S.scene(*V.RINGBOX, quick, tilt=ELEV, samples=20, bounces=4, px=1)
        glade()
        hold_floor()
        mats = cane(), blade_mat()
        st = S.stone('soil', hexc('161c1c'), hexc('4c5454'), hexc('9aa29c'), .09)
        G = [(Bamboo(f'g{i}', mats, q['s'], q['h'] / UP, q['w'] * .74, size=(24, 44), cut=V.cane_cut(q)), q) for i, q in enumerate(V.RING) if (q['y'] >= 0) == near]
        r = random.Random(3)
        D = [(soil(i, q['x'], q['y'], q['w'], st, r), q) for i, (_, q) in enumerate(G)]

        def update(t):
            for b, q in G:
                up, bend, sway, e, cut = V.cane_state(q, t)
                b.lay((q['x'], -q['y'] / FL, 0), up, bend, sway, .20 + .9 * e, cut, clamp(.35 + up * .65))
            for o, q in D:
                g = out3(clamp((t - .02 - .12 * q['r']) / .10))
                for p, a, le, sp, at in o:
                    tilt_out(p, at, a, -le * g, sp, g if g > .05 else 0)
        ts, im = S.run(V.JOBS['jade-pounce-land']['ts'], update, quick)
        return ts, px, im
    return f


def shoots(near):
    """young bamboo in its sheaths, pushing out of the floor in a ring"""
    def f(quick):
        import jadecrest as V
        px = S.scene(*V.SHOOTBOX, quick, tilt=ELEV, samples=26, bounces=4, px=2)
        glade()
        hold_floor()
        g, gold = jade('sheath', along=False, scale=.10, gold=0, mid=hexc('17a070')), au()
        st = S.stone('soil', hexc('161c1c'), hexc('4c5454'), hexc('9aa29c'), .12)
        r = random.Random(4)
        Q = []
        for i, q in enumerate(V.SHOOTS):
            if (q['y'] >= 0) != near:
                continue
            h = q['h'] / UP
            parts = [(split(turned(f's{i}', [(0, 0), (0, 4.6), (h * .30, 4.9), (h * .62, 3.2), (h * .88, 1.2), (h * 1.05, .05)], g, 'Z', 16), 60), Matrix.Identity(4))]
            for j in range(7):                                               # sheaths, one over the other, a thread of gold on their tips
                u, a = j / 7, j * 2.4 + q['s']
                c = S.crystal(f's{i}{j}', h * (.46 - .16 * u), 2.9 * (1 - .45 * u), g if j % 3 else gold, 40 * i + j, .30, 5, .85, .15)
                rr = 3.6 * (1 - .75 * u)
                d = Vector((math.cos(a) * .24, math.sin(a) * .24, 1)).normalized()
                parts.append((c, Matrix.Translation((math.cos(a) * rr, math.sin(a) * rr, h * .60 * u)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()))
            Q.append((parts, q, h, soil(100 + i, q['x'], q['y'], 5, st, r)))

        def update(t):
            for parts, q, h, so in Q:
                up = V.shoot_state(q, t)
                M = Matrix.Translation((q['x'], -q['y'] / FL, -h * 1.1 * (1 - min(up, 1.1)))) @ Matrix.Rotation(.22 * math.cos(q['a']), 4, 'Y')
                for o, l in parts:
                    o.hide_render = up <= .02
                    o.matrix_world = M @ l
                    o.color = (1, 1, 1, .45)
                for p, a, le, sp, at in so:
                    tilt_out(p, at, a, -le * min(1, up), sp, .75 * min(1, up) if up > .05 else 0)
        ts = [t for t in V.JOBS['jade-pounce-mark']['ts'] if t < .55] + [.6]
        ts, im = S.run(ts, update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ the scene behind him
def from_the_disc(k=1.0):
    """evening: the light stands behind everything"""
    S.sky(hexc('8affd0') * .20 * k, hexc('1f8a68') * .22 * k, hexc('020a08'), 1.0)
    B.light('SUN', (4, 86, 44), hexc('8affcc'), 5.0 * k)
    B.light('SUN', (-60, -80, 60), hexc('7ad8b4'), .75 * k)


def forest(quick):
    """time = how far the bamboo leans away from him, -.36 .. 1; + 10: how much of it has grown"""
    import jadecrest as V
    px = S.scene(*V.FORESTBOX, quick, tilt=True, samples=20, bounces=4, px=1)
    from_the_disc()
    hold_floor()
    mats = cane('night', ('01140e', '04382a', '0f6a4c', '3fb88a'), .5), blade_mat('nleaf', ('01160e', '05402a', '107048', '4ab878'))
    F_ = [(Bamboo(f'f{i}', mats, sd, h / .94, w * .84, 30, (30, 52), 4, .26), x, y, h, sd, le) for i, (x, y, h, w, sd, le) in enumerate(V.FOREST)]

    def update(q):
        up, bow = (q - 10, 0) if q >= 5 else (1, q)
        for b, x, y, h, sd, le in F_:
            s = 1 if x > V.DX else -1
            g = bow * (.82 + .36 * ((sd * .37) % 1))
            b.lay((x, -y / .34, 0), up, s * g * h * .46 + le, 0, .35, None, clamp(.3 + .7 * up))
    ts, im = S.run(V.BOWS, update, quick)
    return ts, px, im


def karst_mat():
    m = B.Mat('karst')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (1, 1, .22)}).outputs[0], 'Scale': .06, 'Detail': 10.0, 'Roughness': .68}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .22, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    up = m.n('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']}).outputs[2]
    moss = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('ADD', m.math('SUBTRACT', up, .30), m.math('MULTIPLY', m.math('SUBTRACT', f, .5), 1.4)), 5.0), 0.0), 1.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3)), [(.28, hexc('1a2c28')), (.50, hexc('5a7a70')), (.75, hexc('b4d0c4'))])
    col = mix(m, moss, col, m.ramp(f, [(.3, hexc('06281a')), (.7, hexc('1c6a44'))]))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .5)), 'Strength': 1.0, 'Distance': 3.5})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .85, 'Specular IOR Level': .25, 'Normal': bp.outputs[0]}).outputs[0])


def peaks(quick):
    """the karst towers, small trees on their shoulders"""
    import jadecrest as V
    px = S.scene(*V.PEAKBOX, quick, samples=40, bounces=2, px=1.25)
    S.sky(hexc('9affd8') * .30, hexc('2a9a78') * .26, hexc('020a08'), 1.0)
    B.light('SUN', (-60, -80, 60), hexc('a8f0d4'), .9)
    L = B.light('POINT', (V.DX, 70, 226), hexc('7affc8'), 2.6e6, 60)          # the disc hangs between them
    L.data.use_shadow = True
    mat, tr = karst_mat(), S.stone('tree', hexc('021a10'), hexc('0f5a38'), hexc('5ab884'), .14, bump=1.0)
    r = random.Random(8)
    for i, (cx, w, h, y0) in enumerate(V.KARST):
        nz, na = 150, 120
        z = np.linspace(0, 1, nz) ** .8
        a = np.arange(na) * TAU / na
        U, A = np.meshgrid(z, a, indexing='ij')
        R = w * np.clip(1 - U ** 4.2, 0, 1) ** .55 * (1 + .30 * (1 - U) ** 2)
        q = A / TAU
        gul = tex('ridge', q * 3 + i * .37, U * h / 420 + i * .2, 5) - .5
        big = tex('cloud', q * 1 + i * .31, U * h / 260 + i * .4, 6) - .5
        led = np.mod(U * h / 27 + 1.4 * tex('cloud', q * 2 + .3 * i, U * .5, 7), 1)
        R = R * (1 + .52 * big + .34 * gul) - 3.0 * sstep(.72, .98, led) * sstep(.10, .3, U) * (w / 44)
        X, Y, Z = cx + np.cos(A) * R + 20 * big * U, y0 + np.sin(A) * R * .55, U * h + 6 * gul * U
        Fc = [(k * na + j, k * na + (j + 1) % na, (k + 1) * na + (j + 1) % na, (k + 1) * na + j) for k in range(nz - 1) for j in range(na)]
        B.mesh(f'k{i}', np.stack([X, Y, Z], -1).reshape(-1, 3), Fc, mat, True)
        for j in range(int(w * 2.4)):                                        # trees cling to the ledges and stand on the top
            k = min(nz - 2, int(nz * (r.uniform(.30, .999) ** .45)))
            c = r.randrange(na)
            if math.sin(a[c]) > .35:
                continue
            s = r.uniform(1.5, 3.6)
            o = S.rock(f't{i}{j}', s, tr, i * 50 + j, r.uniform(.75, 1.2), 2)
            o.matrix_world = Matrix.Translation((X[k, c], Y[k, c] - 1, Z[k, c] + s * .55))
    ts, im = S.run([0], lambda t: None, False)
    return ts, px, im


def disc(quick):
    """the bi disc from the front: 0 lit from before it, 1 only the light that comes through it"""
    import jadecrest as V
    px = S.scene(*V.DISCBOX, quick, samples=64, bounces=4, px=1.5)
    S.sky(hexc('eafff4') * .26, hexc('5ac89a') * .14, hexc('06140e'), 1.0, ((-2.35, .5, .16, .7, (5, 6, 5.4)),))
    B.light('SUN', (-90, -40, 88), hexc('fff8ea'), 3.0)
    B.light('SUN', (90, -40, -20), hexc('5affc0'), .8)
    q = 3.0
    _, a, gold, h, rho, th = V.relief(q)
    n = a.shape[0] // 2
    v, u = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32) / q
    H = h * 4 * 1.6 - 1.6 * np.clip(gold, 0, 1)
    m = B.Mat('bi')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    c1 = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .010, 'Detail': 7.0, 'Roughness': .60, 'Distortion': .8}).outputs[0]
    c2 = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .008, 'Detail': 6.0, 'Roughness': .6, 'Distortion': .9}).outputs[0]
    vein = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', c2, .5)), 22.0)), 0.0), 1.6)
    col = m.ramp(c1, [(.26, hexc('0a4a36')), (.48, hexc('17805a')), (.66, hexc('4cb48a')), (.88, hexc('c2ecd4'))])
    col = mix(m, m.math('MULTIPLY', vein, .40), col, hexc('e0f8ea'))
    rust = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', c1, .62), 3.0), 0.0), .5)
    col = mix(m, rust, col, hexc('b8905a'))                                    # the brown skin old jade has in places
    g = m.math('MINIMUM', k.outputs[0], 1.0)
    col = mix(m, g, col, hexc('ffb93e'))
    oi = m.n('ShaderNodeObjectInfo')
    e = m.math('MULTIPLY', k.outputs[1], m.math('ADD', m.math('MULTIPLY', m.math('POWER', c1, 1.6), 1.8), m.math('MULTIPLY', vein, .7)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .16, m.math('MULTIPLY', g, .06)), 'Metallic': g, 'Subsurface Weight': .12, 'Subsurface Radius': (.5, 1.0, .75), 'Subsurface Scale': 1.6, 'Coat Weight': .9, 'Coat Roughness': .05,
                                         'Emission Color': m.ramp(m.math('ADD', c1, m.math('MULTIPLY', vein, .4)), [(.3, hexc('0f9a6a')), (.6, hexc('3fe39a')), (.95, hexc('d2ffe6'))]), 'Emission Strength': m.math('MULTIPLY', e, oi.outputs['Alpha'])})
    m.surface(b.outputs[0])
    P = [field('bi', u, -H, -v, a > .5, m.m, dict(k=np.stack([np.clip(gold * 1.6, 0, 1), np.clip(1 - h, 0, 1), th], -1)))]
    gl = au()
    for i in range(9):                                                       # nine studs of gold on its lip, each in a setting of leaves
        an = -math.pi / 2 + TAU * i / 9
        c = Vector((math.cos(an) * (V.DR - 7), -6.0, -math.sin(an) * (V.DR - 7)))
        P.append(ball(f'st{i}', c, 5.0, gl, (1, .8, 1), 3))
        for j in range(8):
            f_ = S.crystal(f'sf{i}{j}', 5.6, 1.7, gl, j, .4, 4, .6, .2)
            d = TAU * j / 8 + an
            f_.matrix_world = Matrix.Translation(c + Vector((math.cos(d) * 4, 1.6, math.sin(d) * 4))) @ Vector((math.cos(d), -.25, math.sin(d))).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            P.append(f_)
    # a ring of gold round it: flames that lean the way it turns, large and small
    R = V.DR + 9
    ring_ = [Vector((math.cos(x) * R, 2, math.sin(x) * R)) for x in np.linspace(0, TAU, 180, endpoint=False)]
    P.append(wire('halo', ring_, 1.7, gl, True))
    for i in range(36):                                                      # drops of gold stand on it like the petals of a flame
        an = TAU * i / 36 - math.pi / 2
        ln, w = ((16, 3.4), (6, 1.5), (10, 2.2), (6, 1.5))[i % 4]
        q_ = np.linspace(0, 1, 11)
        P.append(wire(f'fl{i}', [Vector((math.cos(an) * (R + 1 + ln * u), 2, math.sin(an) * (R + 1 + ln * u))) for u in q_], w, gl, radii=[math.sin(math.pi * min(1, .12 + .88 * u ** .62)) ** 1.2 + .03 for u in q_]))
    for i in range(18):                                                      # it is held by thin bars
        an = TAU * (i + .5) / 18
        P.append(wire(f'ba{i}', [Vector((math.cos(an) * (V.DR - 1), 2, math.sin(an) * (V.DR - 1))), Vector((math.cos(an) * R, 2, math.sin(an) * R))], .9, gl))

    def update(i):
        if i:
            dark()
        for o in P:
            o.color = (1, 1, 1, 1.0 if i and o is P[0] else 0)
    ts, im = S.run([0, 1], update, False)
    return ts, px, im


# ------------------------------------------------------------------ the yoke
def yoke(quick):
    """a heavy ring in four pieces, a clasp of gold at each joint. 0 far half, 1 near half; + 10 only the light in its cracks"""
    import jadecrest as V
    px = S.scene(*V.YOKEBOX, quick, tilt=math.asin(12.5 / 33), samples=40, bounces=5, px=3)
    glade(.95)
    g = jade('yoke', hexc('011410'), hexc('054432'), hexc('1f8a64'), hexc('7fe0b8'), along=False, scale=.055, gold=.5, clear=.12)
    gold, lit = au(), S.light_mat('lit', hexc('4affb0'))
    P = []
    R = 33
    for i in range(4):
        a0, a1 = TAU * (i + .5) / 4 + .10, TAU * (i + 1.5) / 4 - .10
        A = np.linspace(a0, a1, 40)
        sw = 1 + .24 * np.sin(np.linspace(0, math.pi, 40)) ** 1.5               # thicker in the middle of each piece
        o = wire(f'y{i}', [(math.cos(a) * R, math.sin(a) * R, 0) for a in A], 4.0, g, radii=sw, res=6)
        P.append((o, .35))
        for s in (-1, 1):                                                    # a groove with light in it above, thorns outside
            P.append((wire(f'yl{i}{s}', [(math.cos(a) * (R + s * 2.0 * w), math.sin(a) * (R + s * 2.0 * w), 3.62 * w) for a, w in zip(A[5:-5], sw[5:-5])], .42, lit), 1.0))
        for j, a in enumerate(np.linspace(a0 + .24, a1 - .24, 3)):
            c = S.crystal(f'yc{i}{j}', 7.0 if j == 1 else 5.0, 2.0, g, i * 3 + j, .3, 5, .9, .2)
            c.matrix_world = Matrix.Translation((math.cos(a) * (R + 3.6), math.sin(a) * (R + 3.6), .4)) @ Vector((math.cos(a), math.sin(a), .15)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            P.append((c, .5))
        a = TAU * (i + .5) / 4                                               # the clasp
        for d, r_, w in ((0, 5.9, .10), (-.13, 5.1, .035), (.13, 5.1, .035)):
            P.append((wire(f'yk{i}{d}', [(math.cos(a + d + e) * R, math.sin(a + d + e) * R, 0) for e in np.linspace(-w, w, 7)], r_, gold, res=6), 0))
        c = ball(f'yg{i}', (math.cos(a) * R, math.sin(a) * R, 5.4), 2.3, lit, (1, 1, .8), 3)
        P.append((c, .7))
        c = ball(f'yh{i}', (math.cos(a) * (R + 5.0), math.sin(a) * (R + 5.0), .8), 2.4, gold, (1, 1, 1), 3)
        P.append((c, 0))
    cam = bpy.context.scene.camera.data
    mode = [0]

    def update(q):
        k, i = divmod(int(q), 10)
        if k and not mode[0]:
            mode[0] = 1
            dark()
        cam.clip_start, cam.clip_end = (.1, 2000) if i else (2000, 6000)      # cut through its middle, across the line of sight
        for o, e in P:
            o.color = (1, 1, 1, e * (2.6 if k else .4))
    ts, im = S.run([0, 1, 10, 11], update, False)
    return ts, px, im


SCENES = {'jade-print': print_, 'jade-claws-far': claws(False), 'jade-claws-near': claws(True), 'jade-chips': chips, 'jade-ring-far': ring(False), 'jade-ring-near': ring(True),
          'jade-shoots-far': shoots(False), 'jade-shoots-near': shoots(True), 'jade-forest': forest, 'jade-peaks': peaks, 'jade-disc': disc, 'jade-yoke': yoke}
