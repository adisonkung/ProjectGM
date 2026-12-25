"""Grand Training Sentinel. The drill floor that lies buried under the turf: twelve carved flagstones bound in brass; the ring of eight arch stones that shuts
round his heart; and the breaker of turquoise glass that rolls down the lane."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_crown import _torus
from b_ground import ball, box, hold_floor
from b_guard import old_gold
from b_roots import ELEV, FL, attr
from b_void import segment
from kit import TAU, clamp, hexc, out3, smooth


def daylight(k=1.0):
    S.sky(hexc('e4f0ff') * .60 * k, hexc('b0b890') * .36 * k, hexc('1c1a10') * .8, 1.0, ((-2.3, .5, .16, .6, (5, 5, 4.8)), (1.4, .6, .3, .4, (2.4, 3.2, 3.0))))
    B.light('SUN', (-70, -70, 90), hexc('fff4e0'), 4.2 * k)
    B.light('SUN', (80, 50, 40), hexc('5af0e0'), 1.6 * k)


def cream():
    """the cream stone he is built of, worn at its edges, dark where dirt sits"""
    m = B.Mat('cream')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .07, 'Detail': 10.0, 'Roughness': .68}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .55, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 4.0)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', f, .3)), edge), [(.26, hexc('5a4a34')), (.46, hexc('9a8a6c')), (.62, hexc('c2b496')), (.88, hexc('e8dcc0'))])
    ao = m.n('ShaderNodeAmbientOcclusion', {'Distance': 7.0}, samples=5).outputs[1]
    col = mix(m, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, ao), .85), col, hexc('4a3822'))
    pit = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': .42}).outputs[0]
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('ADD', n, m.math('MULTIPLY', f, .35)), m.math('MULTIPLY', m.math('MINIMUM', pit, .25), .8)), 'Strength': .55, 'Distance': 1.4})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .72, 'Specular IOR Level': .35, 'Normal': bp.outputs[0]}).outputs[0])


def channel(path, w, z, y=None, mat=None, name='ch', deep=1.0):
    """straight strokes as bars; path in the plane x-y at the height z, or in x-z at the depth y"""
    out = []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        a, b = np.asarray(a, float), np.asarray(b, float)
        A, C = (Vector((a[0], a[1], z)), Vector((b[0], b[1], z))) if y is None else (Vector((a[0], y, a[1])), Vector((b[0], y, b[1])))
        o = box(f'{name}{i}', (0, 0, 0), (w, w, (C - A).length + w), mat, 0)
        q = (C - A).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        o.matrix_world = Matrix.Translation((A + C) / 2) @ q @ Matrix.Diagonal((1, 1, 1, 1))
        out.append(o)
    return out


# ------------------------------------------------------------------ the floor
class Flag:
    """one flagstone: the slab, a brass frame let into it, the square spiral alight, clods that hang from below"""

    def __init__(self, i, w, d, h, mats, seed):
        stone, brass, lit, soil = mats
        r = random.Random(seed)
        P = [box(f'sl{i}', (0, 0, 0), (w, d, h), stone, 2.2, .94, 2)]
        z = h / 2
        a, b = w / 2 - 6, d / 2 - 13
        fr = [(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)]
        self.brass = channel(fr, 3.4, z - .4, mat=brass, name=f'fr{i}')
        for x in (-1, 1):                                                    # studs in the corners
            for y in (-1, 1):
                self.brass.append(box(f'st{i}{x}{y}', (x * a, y * b, z + .3), (7.0, 7.0 / FL * .8, 3.4), brass, .9))
        sp = np.array([(-1.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0), (-1.0, .45), (.45, .45), (.45, -.45), (-.45, -.45), (-.45, 0.0), (0.0, 0.0)]) * (a - 8.5, b - 19)
        if i % 2:
            sp = sp * (-1, 1)
        self.groove = channel(sp, 4.6, z - 1.5, mat=soil, name=f'gr{i}')
        self.lit = channel(sp, 2.5, z + .1, mat=lit, name=f'li{i}')
        for o in self.groove + self.lit:                                     # as wide in the picture across as along
            o.matrix_world = o.matrix_world @ Matrix.Diagonal((1.35, 1.35, 1, 1))
        cl = []
        for j in range(11):
            c = S.rock(f'cl{i}{j}', r.uniform(5, 11), soil, 40 * i + j, .7, 2)
            c.matrix_world = Matrix.Translation((r.uniform(-.42, .42) * w, r.uniform(-.44, .44) * d, -h / 2 - r.uniform(0, 3)))
            cl.append(c)
        self.parts = P + self.brass + self.groove + self.lit + cl
        self.local = [o.matrix_world.copy() for o in self.parts]

    def lay(self, M, glow, show=True):
        for o, l in zip(self.parts, self.local):
            o.hide_render = not show
            if show:
                o.matrix_world = M @ l
                o.color = (1, 1, 1, float(glow) if o in self.lit else .03)


def floor(quick):
    """twelve flagstones leap up beside him, row after row, and fall back"""
    import sentinel as V
    px = S.scene(*V.SLAMBOX, quick, tilt=ELEV, samples=20, bounces=3, px=1.25)
    daylight(.80)
    hold_floor()
    mats = cream(), S.steel('bronze', hexc('c07818'), .42, .5, .75, scale=.2, bump=.3), S.light_mat('lit', hexc('38f0dc')), S.stone('soil', hexc('120c06'), hexc('4a3420'), hexc('8c6a42'), .10)
    F_ = [(Flag(i, V.SW, V.SD / FL * .56, V.SH, mats, i), q) for i, q in enumerate(V.SLABS)]

    def update(t):
        for f, q in F_:
            up, tip, near, z, show = V.slab_state(q, t)
            M = Matrix.Translation((q['x'], -q['y'] / FL, z)) @ Matrix.Rotation(tip, 4, 'Y') @ Matrix.Rotation(near, 4, 'X')
            f.lay(M, .7 + 2.2 * math.exp(-max(0, t - q['b']) * 5), show)
    ts, im = S.run(V.JOBS['sentinel-slam']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the gate round his heart
class Gate:
    def __init__(self):
        import sentinel as V
        stone, au, lit = cream(), old_gold('brass', (1.0, .56, .16), .24, .4), S.light_mat('lit', hexc('38f0dc'))
        soil = S.stone('soil', hexc('0a3a40'), hexc('0f6068'), hexc('1a9098'), .2)
        gem = S.gem('jewel', hexc('18c8c0'), hexc('8affee'), 1.6, .03, .5, lines=1.2)
        da = TAU / 8
        R, w = V.RR, V.GW
        self.S = []
        for i in range(8):
            sg = segment(f'sg{i}', R, w, 15, da * .93, stone, i + 3, 0)
            rim = [segment(f'rm{i}{k}', R + k * (w / 2 - 1.8), 4.2, 17.5, da * .95, au, i + 20 + k, 7.0 if k > 0 else 0) for k in (-1, 1)]
            sp = np.array([(-1.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0), (-1.0, .45), (.45, .45), (.45, -.45), (-.45, -.45), (-.45, 0.0), (0.0, 0.0)]) * 7.2
            sp = [(R + a, b) for b, a in sp]
            gr = channel(sp, 2.6, 0, -7.0, soil, f'g{i}')
            li = channel(sp, 1.5, 0, -8.0, lit, f'l{i}')
            jw = [S.crystal(f'j{i}{k}', 8, 3.4, gem, i + k, .4, 6, .8, .4) for k in (-1, 1)]
            for k, o in zip((-1, 1), jw):
                a = k * da * .335
                o.matrix_world = Matrix.Translation((math.cos(a) * R, -4.5, math.sin(a) * R)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            parts = [(sg, 0)] + [(o, .05) for o in rim] + [(o, 0) for o in gr] + [(o, 1) for o in li] + [(o, .45) for o in jw]
            self.S.append([(o, o.matrix_world.copy(), g) for o, g in parts])
        # what lies inside: a thin ring of brass with eight points that turns the other way
        self.ring = [S.obj('ri', _torus(V.RR - V.GW / 2 - 13, 1.5, 96), au, smooth=True), S.obj('ri2', _torus(V.RR - V.GW / 2 - 19, .8, 96), au, smooth=True)]
        self.pt = [S.crystal(f'pt{i}', 15, 3.0, au if i % 2 else gem, i, .35, 4, .9, .3) for i in range(16)]

    def lay(self, state, ring, turn, lit):
        for i, parts in enumerate(self.S):
            M, e, show = state(i)
            for o, l, g in parts:
                o.hide_render = not show
                if show:
                    o.matrix_world = M @ l
                    o.color = (1, 1, 1, g * e if g else .03)
        import sentinel as V
        R = V.RR - V.GW / 2 - 13
        for o in self.ring:
            o.hide_render = ring <= .02
            o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(max(ring, .01), 4)
            o.color = (1, 1, 1, .05)
        for i, o in enumerate(self.pt):
            o.hide_render = ring <= .02
            a = TAU * i / 16 + turn
            d = (R - 1) * ring
            o.matrix_world = Matrix.Translation((math.cos(a) * d, -1, math.sin(a) * d)) @ Matrix.Rotation(-a - math.pi / 2, 4, 'Y') @ Matrix.Scale(max(ring, .01) * (1 if i % 2 == 0 else .62), 4)
            o.color = (1, 1, 1, .35 * lit)


def lock(quick):
    """origin = his heart: from every side a stone comes in, and the last one shuts the ring"""
    import sentinel as V
    px = S.scene(*V.GATEBOX, quick, samples=24, bounces=4, px=1.5)
    daylight()
    lamp = B.light('POINT', (0, -14, 0), hexc('5af8e8'), 0, 10)
    G = Gate()

    def update(t):
        def state(i):
            z, push, a, e = V.gate_state(i, t)
            q = 1 - out3(z)
            M = Matrix.Rotation(-a, 4, 'Y') @ Matrix.Translation((push, -q * 30, 0)) @ Matrix.Rotation(q * 1.5 * (1 if i % 2 else -1), 4, 'X') @ Matrix.Rotation(q * .8, 4, 'Z')
            return M, .8 + 3.2 * e, z > .02
        k = smooth(clamp((t - .25) / .6))
        G.lay(state, k, -1.6 * t - 1.4 * smooth(clamp((t - .74) / .23)), .6 + k)
        lamp.data.energy = 5e4 * k + 1.5e5 * smooth(clamp((t - .74) / .23))
    ts, im = S.run(V.JOBS['sentinel-gate']['ts'], update, quick)
    return ts, px, im


def fling(quick):
    import sentinel as V
    px = S.scene(*V.BURSTBOX, quick, samples=20, bounces=4, px=1.5)
    daylight()
    lamp = B.light('POINT', (0, -14, 0), hexc('5af8e8'), 0, 10)
    G = Gate()
    r = random.Random(5)
    P = [(r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(.8, 1.25)) for _ in range(8)]

    def update(t):
        def state(i):
            a, b, c = P[i]
            th = V.gate_state(i, 1.0)[2]
            d = 88 * c * (1 - math.exp(-4.6 * t)) + 3.5
            M = Matrix.Translation((0, 0, -70 * t * t)) @ Matrix.Rotation(-th, 4, 'Y') @ Matrix.Translation((d, -d * .22, 0)) @ Matrix.Translation((V.RR, 0, 0)) @ Matrix.Rotation(a * t, 4, 'X') @ Matrix.Rotation(b * t, 4, 'Z') @ Matrix.Translation((-V.RR, 0, 0))
            return M, .8 + 5 * math.exp(-t * 5), True
        G.lay(state, 1 + 1.5 * out3(clamp(t / .5)) if t < .5 else 0, -3.0 - 4 * t, 2 * math.exp(-t * 4))
        lamp.data.energy = 3e5 * math.exp(-t * 7)
    ts, im = S.run(V.JOBS['sentinel-gate-burst']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the breaker
def surf():
    """deep turquoise glass with light running up inside it, white where it breaks. k = (along the curve, foam, across)"""
    m = B.Mat('surf')
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    s, foam = k.outputs[0], k.outputs[1]
    co = attr(m, 'rest').outputs['Vector']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (1.0, 2.6, 1.0)}).outputs[0], 'Scale': 1.0, 'Detail': 6.0, 'Roughness': .6, 'Distortion': .5}, noise_dimensions='3D').outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (4.0, 4.0, 1.0)}).outputs[0], 'Scale': 1.6, 'Detail': 6.0, 'Roughness': .7}).outputs[0]
    vein = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', n, .5)), 13.0)), 0.0), 2.0)
    w = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', foam, m.math('MULTIPLY', m.math('SUBTRACT', f, .5), 1.3)), .52), 5.0), 0.0), 1.0)
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    deep = m.ramp(m.math('ADD', m.math('MULTIPLY', m.math('POWER', s, 1.6), .85), m.math('MULTIPLY', n, .3)), [(.10, hexc('012a32')), (.40, hexc('06707c')), (.70, hexc('18b8bc')), (.95, hexc('5af0e0'))])
    deep = mix(m, m.math('MULTIPLY', k.outputs[2], .55), deep, hexc('02333c'))                                                       # the hollow is dark
    col = mix(m, w, deep, hexc('effffa'))
    e = m.math('ADD', m.math('ADD', m.math('MULTIPLY', vein, m.math('ADD', .25, m.math('MULTIPLY', s, 1.2))), m.math('MULTIPLY', m.math('POWER', fr, 3.0), .7)), m.math('MULTIPLY', w, .40))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', w, m.math('MULTIPLY', f, .8))), 'Strength': .55, 'Distance': 3.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .06, m.math('MULTIPLY', w, .6)), 'IOR': 1.33, 'Transmission Weight': m.math('MULTIPLY', m.math('SUBTRACT', 1.0, w), .45), 'Normal': bp.outputs[0],
                                         'Emission Color': m.ramp(m.math('ADD', vein, w), [(.0, hexc('0fa8b4')), (.6, hexc('38f0dc')), (1.0, hexc('d6fff6'))]), 'Emission Strength': e})
    x = m.n('ShaderNodeMixShader', {0: m.math('POWER', m.math('MAXIMUM', m.math('MINIMUM', m.math('MULTIPLY', m.math('SUBTRACT', s, .10), 3.6), 1.0), 0.0), 1.5)})      # its back runs out into nothing
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1])
    m.t.links.new(b.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


def breaker(quick):
    """twelve pictures, once round: it stands, the light runs up its back and over"""
    import sentinel as V
    from b_grove import tex
    px = S.scene(*V.WAVEBOX, quick, tilt=ELEV, samples=30, bounces=6, px=1.5)
    daylight(1.05)
    hold_floor()
    from kit import curve
    nu, r = 96, np.random.default_rng(4)
    # its section: the back of the wave and the hollow wall under the lip, both from the tail to the tip of the lip
    O = curve([(-190, 0), (-130, 6), (-82, 24), (-42, 56), (-8, 88), (28, 99), (60, 88), (76, 64), (70, 42)], nu).astype(np.float64)
    I = curve([(-190, -7), (-120, -7), (-56, -7), (-6, -7), (8, 6), (0, 30), (8, 56), (28, 71), (50, 64), (70, 42)], nu).astype(np.float64)
    M = (O + I) / 2
    # slices from the near end to the far one; both ends are rounded off towards the middle of the section
    th = np.linspace(0, math.pi / 2, 9)
    W = np.concatenate([np.full(8, -1.0), np.linspace(-1, 1, 70), np.full(8, 1.0)])
    fat = np.concatenate([np.cos(th[:0:-1]), np.ones(70), np.cos(th[1:])])
    end = np.concatenate([-np.sin(th[:0:-1]), np.zeros(70), np.sin(th[1:])])
    nv, m = len(W), 2 * nu
    F = [(i * nv + j, i * nv + j + 1, ((i + 1) % m) * nv + j + 1, ((i + 1) % m) * nv + j) for i in range(m) for j in range(nv - 1)]
    o = B.mesh('wave', np.zeros((m * nv, 3)), F, surf(), True)
    u = np.concatenate([np.linspace(0, 1, nu), np.linspace(1, 0, nu)])[:, None]                       # round the section
    inner = np.concatenate([np.zeros(nu), np.ones(nu)])[:, None]
    sec, mid = np.concatenate([O, I[::-1]]), np.concatenate([M, M[::-1]])
    claw = .5 + .5 * np.sin(W * 17 + 2 * np.sin(W * 5))
    foam = np.clip((u - .80) / .16, 0, 1) ** 1.3 * (.75 + .35 * claw[None, :]) + .30 * np.exp(-((u - .36) / .05) ** 2) * inner
    k = o.data.attributes.new('k', 'FLOAT_VECTOR', 'POINT')
    k.data.foreach_set('vector', np.stack([u + 0 * W, foam, inner + 0 * W], -1).astype(np.float32).ravel())
    rest = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    # spray: (where along the wave, its turn in the loop, size, side drift, kind)
    white = S.stone('spray', hexc('8ff0e6'), hexc('dffcf6'), hexc('ffffff'), .3)
    drop = ball('drop', (0, 0, 0), 1, white, sub=1)
    sp = [(twin(drop, i), r.uniform(-1, 1), r.random(), r.uniform(.7, 1.6) if i % 5 else r.uniform(1.8, 3.0), r.uniform(-1, 1), i % 3) for i in range(190)]

    def height(w):
        return (1 - .20 * np.clip(w, 0, 1) ** 2 - .10 * np.clip(-w, 0, 1) ** 2), 6 - 30 * np.abs(w - .1) ** 1.8

    def update(t):
        ph = t / V.W0
        h, lag = height(W)
        h = h * (1 + .05 * np.sin(W * 5 + TAU * ph))
        p = mid[:, None] + (sec - mid)[:, None] * fat[None, :, None]
        d = tex('cloud', (u * .9 - ph) % 1 + 0 * W, W * .35 + .5, 5) - .5
        q = tex('fine', (u * 1.0 - ph) % 1 + 0 * W, W * .5 + .5, 6) - .5
        lip = np.clip((u - .86) / .14, 0, 1) ** 2
        X = p[..., 0] + lag * np.minimum(u * 1.6, 1) + 5 * q * u + lip * (5 * np.sin(W * 9 + TAU * ph) - 7 * claw)
        Z = p[..., 1] * h + (8 * d * np.sin(math.pi * np.clip(u, 0, 1)) + 2.5 * q) * (1 - inner * .6) - lip * (6 + 17 * claw)
        Y = (W * 80 + end * 15) * (1 + .05 * np.sin(u * 7))
        o.data.vertices.foreach_set('co', np.stack([X, Y + 0 * X, Z], -1).astype(np.float32).ravel())
        # the light runs up inside it; twice round the same circle of noise, so that the loop closes
        rest.data.foreach_set('vector', np.stack([u * 5 + math.cos(TAU * ph) * .8 + 0 * W, W * 1.2 + end * .5 + 0 * u, inner * 2 + math.sin(TAU * ph) * .8 + 0 * W], -1).astype(np.float32).ravel())
        o.data.update()
        o.update_tag()
        for b, w, b0, size, dr, kind in sp:
            z = (b0 + ph) % 1
            hh, lg = height(np.float64(w))
            if kind == 0:                                                    # torn off the crest, left behind
                x, zz = 34 + lg - 74 * z, 99 * hh + 6 + 22 * z - 40 * z * z
            elif kind == 1:                                                  # falls from the lip
                x, zz = 70 + lg - 16 * z + 5 * dr, (34 - 6 * dr) * hh - 44 * z * z
            else:                                                            # boils where it comes down
                x, zz = 44 + lg + 22 * dr - 26 * z, 26 * math.sin(math.pi * z) * (.4 + .6 * abs(dr))
            put(b, (x, w * 84 + 8 * dr, max(zz, 0)), size * math.sin(math.pi * z) ** .6 + .01)
    ts, im = S.run(V.JOBS['sentinel-breaker']['ts'], update, quick)
    return ts, px, im


def twin(o, i):
    import bpy
    if not i:
        return o
    q = bpy.data.objects.new(f'drop{i}', o.data)
    bpy.context.collection.objects.link(q)
    return q


def put(o, at, size):
    o.matrix_world = Matrix.Translation(at) @ Matrix.Scale(size, 4)


SCENES = {'sentinel-floor': floor, 'sentinel-lock': lock, 'sentinel-fling': fling, 'sentinel-surf': breaker}
