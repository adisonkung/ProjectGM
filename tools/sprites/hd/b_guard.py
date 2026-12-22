"""Those who stand guard, sculpted in colossus.py and cast here: Yue Zheng's general of the mountain gate, Garrick's lion shields."""
import math

import bpy
import cv2
import numba as nb
import numpy as np
from mathutils import Matrix

import colossus
import solid as B
import studio as S
import tiger
from b_beasts import mix
from kit import clamp, hexc, shape

GOLD, PLATE, CLOTH, FACE, EYE, PLUME, BEAST, STEEL, LEATHER = range(1, 10)


# ------------------------------------------------------------------ clay to mesh
@nb.njit(fastmath=True, cache=True, parallel=True)
def fill(G, lo, h, P, K, TP, TT, only):
    """distance on a grid; blocks far from the skin are only marked in or out. only = the tiger's head alone, in its own space"""
    nx, ny, nz = G.shape
    c = 8
    def_ = h * c * .87 * 1.6
    for bi in nb.prange((nx + c - 1) // c):
        for bj in range((ny + c - 1) // c):
            for bk in range((nz + c - 1) // c):
                x, y, z = lo[0] + (bi + .5) * c * h, lo[1] + (bj + .5) * c * h, lo[2] + (bk + .5) * c * h
                d = tiger.field(x, y, z, TP, TT)[0] if only else colossus.field(x, y, z, P, K, TP, TT)[0]
                near = abs(d) < def_
                for i in range(bi * c, min(nx, bi * c + c)):
                    for j in range(bj * c, min(ny, bj * c + c)):
                        for k in range(bk * c, min(nz, bk * c + c)):
                            if near:
                                x, y, z = lo[0] + i * h, lo[1] + j * h, lo[2] + k * h
                                d = tiger.field(x, y, z, TP, TT)[0] if only else colossus.field(x, y, z, P, K, TP, TT)[0]
                            G[i, j, k] = d


@nb.njit(fastmath=True, cache=True, parallel=True)
def stuff(C, P, K, TP, TT, only):
    o = np.zeros(C.shape[0], np.int32)
    for i in nb.prange(C.shape[0]):
        x, y, z = C[i]
        m = tiger.field(x, y, z, TP, TT)[1] if only else colossus.field(x, y, z, P, K, TP, TT)[1]
        o[i] = int(round(m))
    return o


def cast(name, clay, h, lo, hi, mats, only=False, other=None):
    """a sculpture as one mesh, its materials by the number it was modelled with (mats = {number: material}, 0 = anything else)"""
    from skimage.measure import marching_cubes
    P, K, (TP, TT) = clay
    lo, hi = np.array(lo, float), np.array(hi, float)
    G = np.empty(tuple(np.ceil((hi - lo) / h).astype(int) + 1), np.float32)
    nb.set_num_threads(min(nb.get_num_threads(), bpy.context.scene.render.threads or 2))
    fill(G, lo, h, P, K, TP, TT, only)
    V, F, _, _ = marching_cubes(G, 0.0, spacing=(h,) * 3)
    V = V + lo
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    c = V[F].mean(1)
    m = stuff(c - .02 * h * n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9), P, K, TP, TT, only)
    if other is not None:
        m = other(c, m)
    keys = sorted(mats)
    slot = np.zeros(32, int)
    for i, q in enumerate(keys):
        slot[q] = i
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3)
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype=np.int32))
    for q in keys:
        me.materials.append(mats[q])
    me.polygons.foreach_set('material_index', slot[m].astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ what they are made of
def lames(m, wide, high, drop=.42):
    """rows of scales, each hanging over the next, seen from the front: (relief, 0..1 on the hem of each, a number per scale)"""
    co = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Object']})
    v = m.math('ADD', m.math('DIVIDE', co.outputs[2], high), 200.0)
    r0 = m.math('FLOOR', v)

    def scale(row):
        u = m.math('ADD', m.math('DIVIDE', co.outputs[0], wide), m.math('MULTIPLY', m.math('MODULO', row, 2.0), .5))
        a = m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', u), .5)), 2.0)
        low = m.math('SUBTRACT', row, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', a, a)), drop))
        return m.math('FLOOR', u), a, m.math('SUBTRACT', v, low)              # which one, how far from its middle, how high over its hem
    up = scale(m.math('ADD', r0, 1.0))
    here = scale(r0)
    q = m.math('GREATER_THAN', up[2], 0.0)
    pick = lambda i: m.math('ADD', m.math('MULTIPLY', up[i], q), m.math('MULTIPLY', here[i], m.math('SUBTRACT', 1.0, q)))
    n, a, h = pick(0), pick(1), pick(2)
    hem = m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', h, 5.0), 1.0))
    rel = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('POWER', a, 4.0), .7)), m.math('SUBTRACT', 1.25, m.math('MINIMUM', h, 1.25)))
    rnd = m.n('ShaderNodeTexWhiteNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: n, 1: m.math('ADD', r0, q), 2: 0.0}).outputs[0]}, noise_dimensions='3D').outputs[0]
    return rel, hem, rnd


def lacquer(name='lacquer', deep=hexc('3a0402'), red=hexc('9a0b05'), lit=hexc('dc260e'), wide=8.4, high=7.6):
    """red lacquered plates, laced in rows, a gold hem on each"""
    m = B.Mat(name)
    h, lip, rnd = lames(m, wide, high)
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .11, 'Detail': 7.0, 'Roughness': .7}).outputs[0]
    k = m.math('ADD', m.math('MULTIPLY', n, .7), m.math('MULTIPLY', rnd, .34))
    col = m.ramp(k, [(.20, deep), (.52, red), (.88, lit)])
    au = m.math('GREATER_THAN', lip, .30)
    col = mix(m, au, col, hexc('f0ab3e'))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', h, m.math('MULTIPLY', n, .12)), 'Strength': .9, 'Distance': 2.4})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': m.math('ADD', .25, m.math('MULTIPLY', au, .7)), 'Roughness': m.math('ADD', .24, m.math('MULTIPLY', n, .20)), 'Coat Weight': .8, 'Coat Roughness': .08, 'Normal': bp.outputs[0]})
    return m.surface(b.outputs[0])


def field_mat(name='field', deep=hexc('4a0302'), red=hexc('b00c04'), lit=hexc('e01c08')):
    """the face of his shield: old crimson lacquer, polished"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .05, 'Detail': 7.0, 'Roughness': .66, 'Distortion': 1.4}).outputs[0]
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.28, deep), (.55, red), (.85, lit)]), 'Metallic': .15, 'Roughness': .45, 'Specular IOR Level': .15, 'Coat Weight': .45, 'Coat Roughness': .05, 'Normal': m.n('ShaderNodeBump', {'Height': n, 'Strength': .35, 'Distance': 2.0}).outputs[0]})
    return m.surface(b.outputs[0])


def cloth(name, dark, lit, sheen, scale=.10, glow=None):
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (1.0, 1.0, .16)}).outputs[0], 'Scale': scale, 'Detail': 6.0, 'Roughness': .6}).outputs[0]
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .9, 'Distance': 4.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.30, dark), (.70, lit)]), 'Roughness': .8, 'Sheen Weight': .7, 'Sheen Tint': sheen, 'Normal': bp.outputs[0]})
    if glow is not None:
        b.inputs['Emission Color'].default_value = (*[float(c) for c in glow], 1)
        m.t.links.new(m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('POWER', n, 3.0)), b.inputs['Emission Strength'])
    return m.surface(b.outputs[0])


def plume_mat(name='plume', dark=hexc('5a0302'), lit=hexc('e81a06')):
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .55, 'Detail': 4.0, 'Distortion': 1.2}).outputs[0]
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': m.ramp(n, [(.30, dark), (.66, lit)]), 'Roughness': .6, 'Specular IOR Level': .2, 'Sheen Weight': .22, 'Sheen Tint': hexc('ff6a3a'), 'Normal': m.n('ShaderNodeBump', {'Height': n, 'Strength': .8, 'Distance': 2.0}).outputs[0]})
    return m.surface(b.outputs[0])


def eyes(name, col, base=1.0):
    """light; strength = object colour green x 8"""
    m = B.Mat(name)
    g = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[1]
    return m.surface(m.n('ShaderNodeEmission', {'Color': col, 'Strength': m.math('ADD', base * .12, m.math('MULTIPLY', g, 8.0))}).outputs[0])


def old_gold(name='gold', base=(1.0, .60, .17), rough=.20, worn=.42, glow=hexc('ff9a2a')):
    return S.steel(name, base, rough, worn, scale=.13, bump=.35, glow=glow)


# ------------------------------------------------------------------ Yue Zheng
class General:
    """the guardian; his arms go up with the shield, so he is cast anew for every height of it"""
    LO, HI = (-128, -128, -24), (128, 56, 306)

    def __init__(self, h=1.0):
        au = old_gold()
        self.mats = {0: au, GOLD: au, PLATE: lacquer(), CLOTH: cloth('robe', hexc('0c0406'), hexc('3a1016'), hexc('ff5a2a')), FACE: S.steel('mask', (.085, .070, .078), .30, .6, scale=.2, bump=.4),
                     EYE: eyes('eyes', hexc('ffc65a')), PLUME: plume_mat(), BEAST: old_gold('beast', (1.0, .66, .24), .16, .30), STEEL: S.steel('iron', (.34, .34, .38), .26, .5), LEATHER: S.steel('hide', (.10, .045, .03), .55, .4, metal=0.0), 10: field_mat()}
        self.h, self.got = h, {}

    def at(self, lift):
        k = round(clamp(lift) * 24)
        if k not in self.got:
            lo, hi = list(self.LO), list(self.HI)
            self.got[k] = cast(f'general{k}', colossus.general(k / 24), self.h, lo, hi, self.mats, other=lambda c, m: np.where((m == PLATE) & (c[:, 1] < -50) & (np.abs(c[:, 0]) < 48), 10, m))
        for q, o in self.got.items():
            o.hide_render = q != k
        return self.got[k]


def room_fire():
    S.sky(hexc('ffc08a') * .22, hexc('5a1608') * .22, hexc('3a0c02') * .6, 1.0, ((-2.3, .55, .11, .8, (12, 9.2, 6.2)), (-.75, .3, .07, .7, (7, 3.2, 1.2)), (1.35, .6, .28, .4, (5, 2.2, 1.0)), (-1.9, -.25, .6, .06, (6, 2.6, .8))))
    B.light('SUN', (-60, -84, 86), hexc('fff0de'), 2.7)
    B.light('SUN', (84, 46, 60), hexc('ff7a34'), 2.6)                         # the fire behind him
    B.light('SUN', (-90, 60, 30), hexc('ff5a24'), 1.4)


def general(job):
    def f(quick):
        import yuezhengult as V
        px = S.scene(*V.BOX[job], quick, samples=20, bounces=4, px=1.25)
        bpy.context.scene.render.use_persistent_data = False
        room_fire()
        g = General(1.6 if quick else .9)
        low = [B.light('POINT', (s * 70, y, 0), hexc('ff6a1e'), 0, 26) for s, y in ((-1, -80), (1, -80), (0, -120))]

        def update(t):
            y, lift, e, glow = V.stand(job, t)
            o = g.at(lift)
            z = -(V.BACK + y)
            o.matrix_world = Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(7), 4, 'X') @ Matrix.Scale(V.SIZE, 4)
            o.color = (1, max(glow, 0) / 2, 1, .02 + .05 * e)
            for q in low:
                q.location.z = -V.BACK + 16
                q.data.energy = 8e4 * e
        ts, im = S.run(V.JOBS[f'yuezheng-ult-{job}']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Garrick's lion shield
SIDE = [(160, 6), (190, 24), (214, 30), (300, 20), (307, 250), (287, 330), (237, 404), (160, 462)]


def relief():
    """the shield on a grid of 320 x 470: (height toward us, gold 0..1, silhouette)"""
    W, H = 320, 470
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    out = SIDE + [(320 - a, b) for a, b in SIDE[::-1][1:-1]]
    A = shape((W, H), [out])
    d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5)
    h = 40 * np.sqrt(np.clip(1 - ((x - 160) / 190) ** 2, 0, 1)) - 10
    rim = np.clip(1 - np.abs(d - 13) / 13, 0, 1) ** .5
    h = h + 11 * rim + 4 * np.exp(-((d - 25) / 2) ** 2) + 3 * np.exp(-((d - 37) / 1.7) ** 2)
    gold = (d < 29) + np.exp(-((d - 37) / 2.2) ** 2)
    P = np.array(out + out[:1], float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    for q in np.linspace(0, s[-1], 31)[:-1]:                                  # rivets along the rim
        p = np.array([np.interp(q, s, P[:, i]) for i in (0, 1)])
        c = np.array([160, 215])
        p = p + (c - p) / np.linalg.norm(c - p) * 14
        h = h + 6 * np.clip(1 - ((x - p[0]) ** 2 + (y - p[1]) ** 2) / 26, 0, 1) ** .5

    def vine(pts, w, z):
        nonlocal h, gold
        pts = np.array(pts, float)
        u = np.linspace(0, 1, len(pts))
        q = np.linspace(0, 1, 90)
        from scipy.interpolate import CubicSpline
        X, Y = CubicSpline(u, pts)(q).T
        dd = np.full_like(h, 1e9)
        ww = np.zeros_like(h)
        for a, b, k in zip(X, Y, q):
            r = np.hypot(x - a, y - b)
            m = r < dd
            dd = np.where(m, r, dd)
            ww = np.where(m, w * (1 - k) ** .6 + .6, ww)
        g = np.clip(1 - (dd / ww) ** 2, 0, 1) ** .5
        h = h + z * g
        gold = gold + (g > .05)
    for s_ in (-1, 1):                                                        # leaf scrolls: down to the foot, up in the corners
        X = lambda a: 160 + s_ * a
        vine([(X(3), 414), (X(20), 386), (X(52), 366), (X(76), 338), (X(74), 312), (X(56), 312), (X(56), 328), (X(66), 328)], 4.2, 5)
        vine([(X(20), 386), (X(15), 366), (X(27), 352), (X(39), 358), (X(36), 368), (X(28), 366)], 3.2, 4)
        vine([(X(52), 366), (X(74), 360), (X(88), 338), (X(92), 312), (X(90), 288)], 3.0, 4)
        vine([(X(66), 350), (X(56), 346), (X(50), 336)], 2.6, 3)
        vine([(X(104), 66), (X(88), 60), (X(66), 66), (X(50), 60), (X(38), 66), (X(40), 78), (X(50), 76)], 3.4, 4)
        vine([(X(104), 66), (X(108), 84), (X(102), 104), (X(108), 120), (X(102), 132), (X(92), 126)], 3.4, 4)
        vine([(X(100), 72), (X(86), 82), (X(82), 96)], 2.8, 3)
    h = cv2.GaussianBlur(h, (0, 0), .9)
    return h, np.clip(gold, 0, 1), A


def enamel():
    """vertex colour red: gold leaf; the rest is dark blue enamel over hammered steel. object colour alpha = light in the gold's edges"""
    m = B.Mat('enamel')
    a = m.n('ShaderNodeSeparateColor', {0: m.n('ShaderNodeVertexColor', layer_name='k').outputs[0]}).outputs[0]
    a = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', a, .35), 3.4), 0.0), 1.0)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .045, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    ham = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': .10}, feature='SMOOTH_F1').outputs[0]
    blue = m.ramp(n, [(.28, hexc('050c24')), (.55, hexc('12307e')), (.86, hexc('3f7ae6'))])
    au = m.ramp(n, [(.25, hexc('6b3c0e')), (.52, hexc('f0a83c')), (.85, hexc('ffe39a'))])
    hgt = m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, a), m.math('MULTIPLY', ham, .5)), m.math('MULTIPLY', n, .5))
    bp = m.n('ShaderNodeBump', {'Height': hgt, 'Strength': .5, 'Distance': 5.0})
    e = m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, a), .10), m.math('MULTIPLY', a, .06)))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': mix(m, a, blue, au), 'Metallic': m.math('ADD', .55, m.math('MULTIPLY', a, .45)), 'Roughness': m.math('ADD', .20, m.math('MULTIPLY', n, .18)), 'Coat Weight': m.math('SUBTRACT', 1.0, a), 'Coat Roughness': .05,
                                         'Normal': bp.outputs[0], 'Emission Color': hexc('58a0ff'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def ghost_mat(name='ghost', col=hexc('2f7dff')):
    """nothing but the light on its edges"""
    m = B.Mat(name)
    geo = m.n('ShaderNodeNewGeometry')
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    pt = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .505), 14.0), 0.0), 1.0)
    e = m.math('ADD', m.math('POWER', fr, 1.7), pt)
    e = m.math('MULTIPLY', e, m.math('MULTIPLY', m.math('SUBTRACT', 1.0, geo.outputs['Backfacing']), m.n('ShaderNodeObjectInfo').outputs['Alpha']))
    mx = m.n('ShaderNodeAddShader')
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[0])
    m.t.links.new(m.n('ShaderNodeEmission', {'Color': col, 'Strength': e}).outputs[0], mx.inputs[1])
    return m.surface(mx.outputs[0])


def lion_clay():
    """mane in three rows round the head, and the ring in its teeth; the head itself is the tiger's, without its stripes. 1 unit = 1 cell of the relief"""
    c = colossus.Clay()
    for row, (n, r0, r1, dep, w, ph) in enumerate(((17, 66, 118, 2, 11, 0), (15, 62, 102, 12, 11.5, .5), (13, 56, 86, 21, 11, 0))):
        for i in range(n):
            a = math.tau * (i + ph) / n
            a = math.atan2(math.sin(a), math.cos(a))
            if abs(a) > math.pi - .34 and row:
                continue                                                      # the ring hangs here
            s_, c_ = math.sin(a), math.cos(a)
            f = math.copysign(min(1, abs(s_) * 2.2), s_)                      # it parts at the brow and falls to both sides
            k = 1.0 - .10 * c_ + .05 * math.cos(i * 2.4)
            P = [(s_ * q * k + c_ * b * f, -y, c_ * q * k - s_ * b * f) for q, b, y in ((r0 * .5, 0, dep + 4), (r0 + (r1 - r0) * .30, -4, dep + 9), (r0 + (r1 - r0) * .68, 1, dep + 7), (r1, 11, dep + 1))]
            c.limb(P, (w * .9, w, w * .62, 1.0), GOLD, 1.5)
            c.limb([tuple(np.array(p) + (0, -w * .66, 0)) for p in P[:3]] + [P[3]], (w * .30, w * .36, w * .26, .5), GOLD, .8)   # a ridge down each lock
    c.add(colossus.TOR, (0, -62, -84), (30, 5.4, 1), GOLD, R=colossus.rot(pitch=80))
    return c.arr(), np.zeros(8), tiger.build(0)


def lion_mats():
    return enamel(), S.steel('mane', (.72, .36, .07), .24, .6, scale=.05, bump=.3), S.steel('lion', (1.0, .58, .15), .17, .25, scale=.05, bump=.2), eyes('leyes', hexc('9ad4ff'), 1.6)


def lion_shield(name, mats=None, fine=1):
    """parts of the shield, 470 tall, the point of its foot at the origin, its face to -y; mats: (skin, gold of the mane, gold of the face, eyes) or one for all"""
    h, au, A = relief()
    st = 2 if fine > 1 else 1
    H, W = h.shape
    ys, xs = np.mgrid[0:H:st, 0:W:st]
    ix = -np.ones(xs.shape, int)
    on = A[::st, ::st] > .5
    ix[on] = np.arange(on.sum())
    V = np.stack([xs[on] - 160.0, -h[::st, ::st][on], 462.0 - ys[on]], 1)
    q = on[:-1, :-1] & on[1:, :-1] & on[1:, 1:] & on[:-1, 1:]
    F = np.stack([ix[:-1, :-1][q], ix[1:, :-1][q], ix[1:, 1:][q], ix[:-1, 1:][q]], 1)
    skin, dark, gold_, eye = mats if isinstance(mats, tuple) else (mats,) * 4
    o = B.mesh(f'{name}-skin', V, F, skin, True)
    c = o.data.color_attributes.new('k', 'FLOAT_COLOR', 'POINT')
    k = au[::st, ::st][on]
    c.data.foreach_set('color', np.stack([k, k * 0, k * 0, k * 0 + 1], 1).astype(np.float32).ravel())
    e = o.modifiers.new('s', 'SOLIDIFY')
    e.thickness, e.offset = 9, 1
    mane = cast(f'{name}-mane', lion_clay(), 1.3 * fine, (-140, -80, -140), (140, 14, 140), {0: dark})
    head = cast(f'{name}-head', (np.zeros((1, 24)), np.zeros(8), tiger.build(math.radians(9))), .022 * fine, (-.4, -1.5, -1.5), (2.2, 1.5, 1.4), {0: gold_, 2: eye}, True)
    at = Matrix.Translation((0, -h[200, 160], 462 - 208))
    mane.matrix_world = at
    # the head looks along its own +x: turn that to -y
    head.matrix_world = at @ Matrix.Translation((0, 2, 4)) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((46, 66, 64, 1))
    return [o, mane, head]



def shields(quick):
    """the great one and the two that lock on to it"""
    import garrick1 as V
    from b_ground import room_steel
    from b_hearth import carry
    px = S.scene(*V.BOX, quick, samples=20, bounces=4, px=2)
    room_steel()
    B.light('SUN', (-60, -80, 90), hexc('fff4e2'), 2.8)
    B.light('SUN', (80, 20, -60), hexc('4f94ff'), 1.8)
    lamp = B.light('POINT', (0, -70, 0), hexc('4f9cff'), 0, 20)
    P = lion_shield('s', lion_mats(), 1.5)
    sets = [(carry(P), P)]
    for i in (1, 2):
        Q = [bpy.data.objects.new(f'{o.name}{i}', o.data) for o in P]
        for o, q in zip(P, Q):
            bpy.context.collection.objects.link(q)
            q.matrix_world = o.matrix_world
        sets.append((carry(Q), Q))

    def update(t):
        for i, ((put, parts), (x, y, h, an, e, on)) in enumerate(zip(sets, V.pose(t))):
            put(Matrix.Translation((x, 16 * (i > 0), -y)) @ Matrix.Rotation(an, 4, 'Y') @ Matrix.Rotation(math.radians(5), 4, 'X') @ Matrix.Rotation(-.30 * (x > 0) + .30 * (x < 0), 4, 'Z') @ Matrix.Scale(h / 470, 4))
            for o in parts:
                o.hide_render = not on
                o.color = (1, .22 + .9 * e, 1, .10 + 1.5 * e)
        x, y, *_, e, _ = V.pose(t)[0]
        lamp.data.energy = 5e4 + 3e5 * e
    ts, im = S.run(V.JOBS['garrick-s1-wall']['ts'], update, quick)
    return ts, px, im


def outline(quick):
    """the same shield as light and nothing else"""
    import garrick1 as V
    px = S.scene(*V.BOX, quick, samples=64, bounces=2, px=2)
    for o in lion_shield('g', ghost_mat(), 1.5):
        o.matrix_world = Matrix.Rotation(math.radians(5), 4, 'X') @ Matrix.Scale(V.H0 / 470, 4) @ o.matrix_world
        o.color = (1, 1, 1, 1.0)
    ts, im = S.run([0], lambda t: None, quick)
    return ts, px, im


SCENES = {'yuezheng-guard-gather': general('gather'), 'yuezheng-guard-bastion': general('bastion'), 'garrick-shields': shields, 'garrick-outline': outline}
