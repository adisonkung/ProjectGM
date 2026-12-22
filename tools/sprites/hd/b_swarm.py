"""Mo Ye's black butterflies: velvet over glass, veins like leading, and the great pair of wings they are for one breath."""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix
from scipy.interpolate import CubicSpline

import solid as B
import studio as S
from b_beasts import mix
from b_flora import room_blood
from b_ground import ball
from b_arms import tube
from kit import hexc

FORE = ((.02, .02), [(.94, .74), (1.05, .66), (1.04, .50), (.93, .34), (.82, .20), (.70, .08), (.50, -.02)], .15, -.03, 7)
HIND = ((.02, -.03), [(.56, .02), (.76, -.10), (.86, -.27), (.82, -.44), (.70, -.56), (.56, -.62), (.42, -.62), (.27, -.54), (.12, -.38)], .05, .04, 8)
FLAPS = 10                                                                   # phases of a beat in the small renders
VIEWS = ((0, 0), (.55, .55), (.35, -.70))                                    # leaning back, rolled to a side


def stained(name, ink, glass, lit, glow, spot, black=False):
    """uv = (root 0..1 margin, 0..1 across, which wing). object colour alpha = light behind the glass"""
    m = B.Mat(name)
    uv = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    n = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='n').outputs[0]}).outputs[0]
    U, V = uv.outputs[0], uv.outputs[1]
    c = m.math('MULTIPLY', V, n)
    f = m.math('SUBTRACT', m.math('FRACT', c), .5)                             # 0 in the middle of a cell
    a = m.math('ABSOLUTE', f)
    line = lambda d, w: m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MAXIMUM', m.math('DIVIDE', m.math('SUBTRACT', d, w), w), 0.0), 1.0))   # 1 on it
    ed = m.math('MULTIPLY', m.math('SUBTRACT', .5, a), m.math('DIVIDE', m.math('ADD', U, .06), n))      # distance to a vein, in lengths of the wing
    vein = line(ed, .0085 if black else .0060)
    wav = m.math('ADD', U, m.math('MULTIPLY', m.math('MULTIPLY', a, a), .28))
    cross = m.math('MAXIMUM', line(m.math('ABSOLUTE', m.math('SUBTRACT', wav, .47)), .006), line(m.math('ABSOLUTE', m.math('SUBTRACT', wav, .72)), .005))
    margin = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', wav, .845), 60.0), 0.0), 1.0)
    root = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('POWER', U, 1.5 if black else 1.0), 2.3 if black else 3.4)), 0.0)
    lead = m.math('MAXIMUM', m.math('MAXIMUM', vein, cross), m.math('MAXIMUM', margin, root))
    ds = m.math('ADD', m.math('POWER', m.math('MULTIPLY', m.math('SUBTRACT', U, .925), 9.0), 2.0), m.math('POWER', m.math('MULTIPLY', f, 1.7), 2.0))
    dot = m.math('LESS_THAN', ds, .075)
    ns = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY', U, 3.0), 1: m.math('MULTIPLY', V, 5.0), 2: 0.0}).outputs[0], 'Scale': 2.2, 'Detail': 6.0, 'Distortion': .5}).outputs[0]
    pane = m.ramp(m.math('ADD', m.math('MULTIPLY', U, .8), m.math('MULTIPLY', ns, .4)), [(.30, glass * .10), (.66, glass * .7), (1.0, lit)] if black else [(.30, glass * .30), (.62, glass), (.95, lit)])
    col = mix(m, lead, pane, ink)
    col = mix(m, dot, col, spot)
    clear = m.math('SUBTRACT', 1.0, lead)
    e = m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', clear, m.math('ADD', .02 if black else .12, m.math('POWER', m.math('MULTIPLY', U, m.math('ADD', ns, .5)), 3.0 if black else 2.0))), m.n('ShaderNodeObjectInfo').outputs['Alpha']), m.math('MULTIPLY', dot, .35))
    hgt = m.math('ADD', m.math('MULTIPLY', lead, 1.0), m.math('MULTIPLY', ns, .4))
    bp = m.n('ShaderNodeBump', {'Height': hgt, 'Strength': .6, 'Distance': .02})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .16, m.math('MULTIPLY', lead, .36)), 'Specular IOR Level': m.math('SUBTRACT', .7, m.math('MULTIPLY', lead, .5)), 'Coat Weight': clear, 'Coat Roughness': .04, 'Sheen Weight': m.math('MULTIPLY', lead, .12), 'Sheen Tint': hexc('ff5a8a'), 'Normal': bp.outputs[0],
                                         'Emission Color': glow, 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': pane, 'Normal': bp.outputs[0]})
    mx = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', clear, .45)})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


BLACK = lambda: stained('black', hexc('050104'), hexc('30030f'), hexc('7c0a24'), hexc('ff2a56'), hexc('ff9ab0'), True)
RED = lambda: stained('red', hexc('1a0208'), hexc('a00a30'), hexc('ff3a62'), hexc('ff4a70'), hexc('ffd8dc'))


def wing(name, plan, mat, nu=40, nv=113):
    """a fan from the root to the margin, pleated along its veins, scalloped between them, body at x = 0, head up (+z), its top to -y"""
    root, edge, b0, b1, n = plan
    U, V = np.meshgrid(np.linspace(0, 1, nu) ** .8, np.linspace(0, 1, nv), indexing='ij')
    q = np.array(edge)
    k = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    E = CubicSpline(k / k[-1], q)(V)
    r = np.array(root)
    D = E - r
    a = np.abs(np.mod(V * n, 1) - .5) * 2                                     # 1 on a vein
    s = 1 - .055 * (1 - a ** 2) * U ** 6
    if plan is HIND:                                                         # the tail, on the vein at 4/8
        s = s + .46 * np.exp(-((V - .5) / .021) ** 2) * U ** 10 + .10 * np.exp(-((V - .625) / .025) ** 2) * U ** 10
    P = r + D * (U * s)[..., None]
    nrm = np.stack([-D[..., 1], D[..., 0]], -1) / (np.linalg.norm(D, axis=-1, keepdims=True) + 1e-6)
    P = P + nrm * ((b0 + (b1 - b0) * V ** .6) * np.sin(np.pi * U) * np.linalg.norm(D, axis=-1))[..., None] * 1.0
    y = -.020 * a * U ** .7 - .07 * np.sin(np.pi * np.clip(U, 0, 1) * .9) * (1 - .5 * V) + .05 * U ** 3
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    o = B.mesh(name, np.stack([P[..., 0], y, P[..., 1]], -1).reshape(-1, 3), F, mat, True)
    ix = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', ix)
    for nm, X, Y in (('u', U, V), ('n', U * 0 + n, U * 0)):
        uv = o.data.uv_layers.new(name=nm)
        uv.data.foreach_set('uv', np.stack([X.ravel()[ix], Y.ravel()[ix]], 1).astype(np.float32).ravel())
    return o


class Butterfly:
    """1 = the length of one fore wing"""

    def __init__(self, mat, body=True, nu=40):
        self.w = []
        for plan, lag in ((HIND, .12), (FORE, 0)):
            a = wing('w', plan, mat, nu)
            b = bpy.data.objects.new('w2', a.data)
            bpy.context.collection.objects.link(b)
            self.w += [(a, 1, lag), (b, -1, lag)]
        self.b = []
        if body:
            fur = S.steel('fur', (.035, .012, .018), .6, .5, metal=0.0, scale=9, bump=.8)
            for z, r, q in ((.13, .050, 1.0), (.03, .064, 1.5), (-.17, .045, 3.6)):
                self.b.append((ball('b', (0, 0, 0), r, fur, (1, 1, q), 3), Matrix.Translation((0, -.02, z)) @ Matrix.Diagonal((1, 1, q, 1))))
            for s in (-1, 1):
                o, put = tube('an', fur, 14, 3)
                k = np.linspace(0, 1, 14)
                put(np.stack([s * (.01 + .17 * k ** 1.3), -(.17 + .27 * k - .05 * k ** 3), .03 + .05 * k], 1), np.interp(k, [0, .9, 1], [.007, .005, .014]))
                self.b.append((o, Matrix.Identity(4)))

    def pose(self, M, phi, light, show=True):
        """phi = how far the wings stand up toward us (0 = flat)"""
        for o, s, lag in self.w:
            o.hide_render = not show
            a = phi * (1 - lag * 1.2)
            o.matrix_world = M @ Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Rotation(-a, 4, 'Z')
            o.color = (1, 1, 1, light)
        for o, h in self.b:
            o.hide_render = not show
            o.matrix_world = M @ h


def fly(red):
    """small ones: FLAPS phases for each of the views, one wing = 28 px"""
    def f(quick):
        px = S.scene(76, 76, 38, 38, False, samples=30, bounces=4, px=2)
        room_blood()
        B.light('SUN', (-60, -80, 80), hexc('fff0ee'), 3.0)
        B.light('SUN', (60, 70, 50), hexc('ff3a5a'), 3.4)
        b = Butterfly(RED() if red else BLACK(), nu=22)

        def update(i):
            lean, roll = VIEWS[i // FLAPS]
            phi = .42 + .80 * math.sin(i % FLAPS / FLAPS * math.tau)
            b.pose(Matrix.Rotation(lean, 4, 'X') @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Scale(28, 4), phi, .9 if red else .35)
        ts, im = S.run(range(FLAPS * len(VIEWS)), update)
        return ts, px, im
    return f


def great(quick):
    import moye2 as V
    px = S.scene(*V.WINGS, quick, samples=24, bounces=5, px=2)
    room_blood()
    B.light('SUN', (-60, -80, 80), hexc('fff0ee'), 2.8)
    B.light('SUN', (50, 80, 40), hexc('ff3a5a'), 2.2)                         # behind the glass
    lamp = B.light('POINT', (0, 50, 10), hexc('ff4a6c'), 0, 14)
    b = Butterfly(BLACK(), False, 80)

    def update(t):
        size, phi, light, rise = V.spread(t)
        b.pose(Matrix.Translation((0, 6, rise)) @ Euler((.16, 0, 0)).to_matrix().to_4x4() @ Matrix.Scale(size, 4), phi, light, size > 2)
        lamp.data.energy = 9e4 * light
    ts, im = S.run(V.JOBS['moye-s2-wings']['ts'], update, quick)
    return ts, px, im


SCENES = {'moye-fly-black': fly(False), 'moye-fly-red': fly(True), 'moye-great': great}
