"""Yue Zheng's war drum: red lacquer and gold, a tiger painted on the hide, tigers' heads on its posts, two mallets; and his two banners."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
import tiger
from b_arms import tube
from b_beasts import mix
from b_ground import ball, box, helix, turned
from b_guard import cast, eyes, old_gold
from kit import TAU, curve, hexc


def picture(name, im):
    """h x w x 3 linear -> an image for a texture"""
    H, W = im.shape[:2]
    q = bpy.data.images.new(name, W, H, float_buffer=True)
    q.colorspace_settings.name = 'Non-Color'
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = im[::-1]
    q.pixels.foreach_set(px.ravel())
    return q


def lacquer(name='red', deep=hexc('2a0302'), red=hexc('7c0a06'), lit=hexc('b01c0e')):
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .06, 'Detail': 7.0, 'Roughness': .65}).outputs[0]
    col = m.ramp(n, [(.28, deep), (.52, red), (.82, lit)])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .18, m.math('MULTIPLY', n, .18)), 'Coat Weight': 1.0, 'Coat Roughness': .05, 'Specular IOR Level': .5,
                                         'Normal': m.n('ShaderNodeBump', {'Height': n, 'Strength': .25, 'Distance': 1.5}).outputs[0]})
    return m.surface(p.outputs[0])


def hide(R):
    """the skin: parchment, ink and cinnabar. object colour alpha = light in the red and in the eyes"""
    import cv2
    import yuezheng1 as V
    f = cv2.resize(V.face(), (512, 512), interpolation=cv2.INTER_CUBIC)
    m = B.Mat('hide')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    uv = m.n('ShaderNodeMapping', {'Vector': co, 'Location': (.5, .5, 0), 'Scale': (.485 / R, .485 / R, 1)}).outputs[0]
    tx = m.n('ShaderNodeTexImage', {'Vector': uv}, extension='EXTEND')
    tx.image = picture('face', np.dstack([np.clip(f, 0, 1), f[..., 0] * 0]))
    s = m.n('ShaderNodeSeparateColor', {0: tx.outputs[0]})
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .07, 'Detail': 8.0, 'Roughness': .7, 'Distortion': .8}).outputs[0]
    r = m.math('DIVIDE', m.n('ShaderNodeVectorMath', {0: co}, operation='LENGTH').outputs['Value'], R)
    col = m.ramp(m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', n, .8), .25), m.math('MULTIPLY', m.math('POWER', r, 6.0), .42)), [(.18, hexc('6b3c18')), (.45, hexc('d9a766')), (.70, hexc('f6dcae')), (.95, hexc('fff2d6'))])
    col = mix(m, s.outputs[0], col, hexc('0d0705'))
    col = mix(m, s.outputs[1], col, hexc('b8150a'))
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', s.outputs[1], 1.0), m.math('MULTIPLY', m.math('SUBTRACT', 1.0, s.outputs[0]), .035)), m.n('ShaderNodeObjectInfo').outputs['Alpha'])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .48, 'Specular IOR Level': .35, 'Subsurface Weight': .15, 'Subsurface Radius': (1.0, .5, .2), 'Subsurface Scale': 2.0,
                                         'Normal': m.n('ShaderNodeBump', {'Height': n, 'Strength': .3, 'Distance': 1.0}).outputs[0], 'Emission Color': hexc('ff5a1a'), 'Emission Strength': e})
    return m.surface(p.outputs[0])


def scroll(name, pts, r, mat, end=.35):
    """a curl of wrought gold: points (x, y, z) world, thinning to its end"""
    o, put = tube(name, mat, 30, 6)
    c = curve([(p[0], p[2]) for p in pts], 30)
    y = np.interp(np.linspace(0, 1, 30), np.linspace(0, 1, len(pts)), [p[1] for p in pts])
    put([(a, -b, -d) for (a, b), d in zip(c, y)], np.linspace(1, end, 30) * r)
    return o


def drum_model(R, x0, z0):
    """the drum in its stand. (x0, z0) = middle of the skin. -> skin, tigers"""
    red, au, wood = lacquer(), old_gold(), lacquer('wood', hexc('140403'), hexc('3c0906'), hexc('64130b'))
    M = Matrix.Translation((x0, -8, z0)) @ Matrix.Rotation(math.radians(-20), 4, 'Z') @ Matrix.Rotation(math.radians(90 - 5), 4, 'X')     # +z of the drum looks at us, a little to the right and up
    set_ = lambda o: setattr(o, 'matrix_world', M @ o.matrix_world) or o
    q = np.linspace(0, 1, 15)
    set_(turned('barrel', [(-2.5 - 42 * (1 - v), R + 1.0 + 6.0 * math.sin(v * math.pi)) for v in q], red, 'Z', 96))
    for z, r in ((-2.0, 1.0), (-42, 1.0)):                                    # hoops
        set_(turned('hoop', [(z - 5.0, R + r + .5), (z - 4.4, R + 4.0), (z - 2.6, R + 4.9), (z + .8, R + 4.4), (z + 1.8, R + 1.8), (z + 1.6, R - 3.6), (z + .2, R - 4.0)], au, 'Z', 128))
    set_(turned('band', [(-26, R + 6.2), (-25.4, R + 8.4), (-20, R + 8.6), (-19.4, R + 6.2)], au, 'Z', 96))
    for i in range(34):                                                       # studs all round
        a = i * TAU / 34
        set_(ball(f's{i}', (math.cos(a) * (R - .8), math.sin(a) * (R - .8), .4), 2.1, au, (1, 1, .8), 2))
        if i % 2:
            set_(ball(f'u{i}', (math.cos(a) * (R + 8.6), math.sin(a) * (R + 8.6), -22.7), 1.9, au, sub=2))
    skin = set_(turned('skin', [(-1.2, R - 2.4), (-.6, R - 3.0), (0, R * .5), (.1, .2)], hide(R - 4.5), 'Z', 96))
    for s in (-1, 1):                                                         # rings on the barrel
        set_(ball(f'b{s}', (s * (R + 7.5), 0, -33), 4.6, au, sub=3))
    # the stand
    F = Matrix.Translation((x0 - 5, 4, 0)) @ Matrix.Rotation(math.radians(-9), 4, 'Z')
    st = lambda o: setattr(o, 'matrix_world', F @ o.matrix_world) or o
    beasts = []
    head = None
    for s in (-1, 1):
        X = s * 62
        st(box(f'post{s}', (X, 0, 66), (9.5, 10, 122), red, 1.6))
        for z in (13, 32, 100, 122):
            st(box(f'c{s}{z}', (X, 0, z), (12.6, 13, 5), au, 1.4))
        st(box(f'cap{s}', (X, 0, 129), (15, 15, 4.5), au, 1.6, .7))
        st(box(f'foot{s}', (X, 0, 4), (17, 46, 8), wood, 2.0))
        st(box(f'foot2{s}', (X, 0, 9.5), (12, 30, 5), red, 1.6))
        for w in (-1, 1):
            st(scroll(f'fs{s}{w}', [(X, w * 18, 10), (X + s * 7, w * 21, 12), (X + s * 15, w * 23, 8), (X + s * 17, w * 23, 15), (X + s * 10, w * 22, 17)], 2.6, au))
        st(scroll(f'br{s}', [(X - s * 4, -2, 34), (X - s * 14, -2, 32), (X - s * 23, -2, 24), (X - s * 26, -2, 16)], 3.6, au, .9))
        st(scroll(f'bt{s}', [(X - s * 4, -2, 103), (X - s * 12, -2, 106), (X - s * 20, -2, 113), (X - s * 24, -2, 122)], 3.2, au, .9))
        st(scroll(f'wg{s}', [(X + s * 5, 0, 119), (X + s * 15, 0, 122), (X + s * 24, 0, 132), (X + s * 21, 0, 142), (X + s * 14, 0, 137)], 3.6, au))
        if head is None:                                                      # tigers of cast gold look down from the posts
            head = cast('tigers', (np.zeros((1, 24)), np.zeros(8), tiger.build(math.radians(18))), .035, (-.4, -1.5, -1.5), (2.2, 1.5, 1.4), {0: old_gold('beast', (1.0, .70, .28), .22, .2), 2: eyes('teyes', hexc('ff7a1a'), 1.5)}, True)
            t = head
        else:
            t = bpy.data.objects.new('tigers2', head.data)
            bpy.context.collection.objects.link(t)
        t.matrix_world = Matrix.Translation((X, -1, 143)) @ Matrix.Rotation(math.radians(8), 4, 'X') @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((9.5, 12.5, 12.5, 1))
        st(t)
        beasts.append(t)
    st(box('beam', (0, 1, 17), (122, 8, 8), red, 1.4))
    st(box('beam2', (0, 1, 125), (122, 8, 8), red, 1.4))
    for x in (-34, 0, 34):
        st(box(f'bc{x}', (x, 1, 125), (9, 10, 10), au, 1.2))
    st(scroll('ck1', [(0, -1, 131), (-9, -1, 134), (-19, -1, 143), (-14, -1, 150), (-7, -1, 145)], 3.0, au))
    st(scroll('ck2', [(0, -1, 131), (9, -1, 134), (19, -1, 143), (14, -1, 150), (7, -1, 145)], 3.0, au))
    st(ball('pearl', (0, -2, 141), 6.4, S.gem('fire', hexc('ff5a10'), hexc('ff9a3a'), 1.6, .04, .3, lines=.3), sub=3))
    return skin, beasts


class Mallet:
    """head at the origin, its haft along +z, 78 long"""

    def __init__(self, i, au, wood):
        cloth_ = S.steel(f'wrap{i}', (.55, .03, .012), .55, .5, 0.0, scale=.4, bump=.6, glow=hexc('ff4a10'))
        self.o = [ball(f'mh{i}', (0, 0, 0), 9.5, cloth_, (1, 1, 1.12), 4), turned(f'mt{i}', [(8, 6.5), (9, 8.2), (12, 8.0), (14, 4.4), (17, 4.0), (18, 2.5)], au, 'Z', 32), turned(f'ms{i}', [(14, 2.3), (16, 2.6), (74, 2.6), (75, 2.2)], wood, 'Z', 20), turned(f'mp{i}', [(73, 2.4), (74, 4.0), (78, 4.0), (80, 1.5)], au, 'Z', 20)]
        for k in range(8):
            a = k * TAU / 8
            self.o.append(ball(f'mk{i}{k}', (math.cos(a) * 9.4, math.sin(a) * 9.4, 0), 1.3, au, sub=2))
        self.l = [q.matrix_world.copy() for q in self.o]

    def pose(self, x, y, dep, aim, on, glow):
        M = Matrix.Translation((x, -dep, -y)) @ Vector((aim[0], -aim[2], -aim[1])).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for q, l in zip(self.o, self.l):
            q.hide_render = not on
            q.matrix_world = M @ l
            q.color = (1, 1, 1, glow)


def room_fire(k=1.0):
    S.sky(hexc('ffd2a0') * .42 * k, hexc('6a2410') * .30 * k, hexc('3a0c02') * .7 * k, 1.0, ((-2.3, .55, .13, .8, (11, 8.8, 6.0)), (-.75, .3, .08, .7, (6, 3.0, 1.2)), (1.35, .6, .28, .4, (4, 2.0, .9)), (-1.8, -.25, .6, .06, (5, 2.2, .7))))


def drum(quick):
    import yuezheng1 as V
    px = S.scene(*V.BOX, quick, samples=24, bounces=4, px=1.25)
    room_fire()
    B.light('SUN', (-60, -84, 86), hexc('fff0de'), 2.8)
    B.light('SUN', (84, 46, 60), hexc('ff7a34'), 2.0)
    low = [B.light('POINT', (V.DX + s * 80, -60, 6), hexc('ff6a1e'), 0, 20) for s in (-1, 1)]
    skin, beasts = drum_model(V.R, V.DX, -V.DY)
    au, wood = old_gold('mgold'), lacquer('haft', hexc('1c0504'), hexc('6a1008'), hexc('a02412'))
    ms = [Mallet(i, au, wood) for i in range(3)]

    def update(t):
        ring = V.ringing(t)
        skin.color = (1, 1, 1, .18 + 1.9 * ring)
        for o in beasts:
            o.color = (1, .25 + .75 * ring, 1, .02 + .06 * ring)
        for m, p in zip(ms, V.mallets(t)):
            m.pose(*p)
        for q in low:
            q.data.energy = 9e4 + 3.6e5 * ring
    ts, im = S.run([t for t in V.JOBS['yuezheng-s1-call']['ts'] if t < V.GONE], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the banners
def flag_image():
    """crimson silk, two lines of gold round it, three claws in a ring. u runs from the pole, 520 x 740"""
    import yuezheng1 as V
    W, H = 520, 740
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    rng = np.random.default_rng(4)
    import cv2
    n = cv2.resize(rng.random((H // 4, W // 4)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    col = hexc('a80c08') * (.72 + .5 * n)[..., None] * (1.1 - .35 * x / W)[..., None]
    d = np.minimum(np.minimum(y, H - y), (V.hem((y + .5) / H) * W - x) * .88)
    au = ((d > 12) & (d < 30)) | ((d > 40) & (d < 46))
    k = np.abs(np.mod((x + y) / 26, 1) - .5) * 2                              # a key running between the lines
    au |= (d > 30) & (d < 40) & (k < .28)
    cx, cy = W * .40, H * .5
    r = np.hypot(x - cx, y - cy)
    au |= (np.abs(r - 134) < 9) | (np.abs(r - 116) < 3)
    for q in (-1, 0, 1):
        u = (x - cx) - q * 48 - (y - cy) * .24 - 16 * np.cos((y - cy) / 70)
        w = 17 * np.sqrt(np.clip(1 - ((y - cy) / (88 - 14 * abs(q))) ** 2, 0, 1))
        au |= np.abs(u) < w
    return np.where(au[..., None], hexc('f2ae44') * (.8 + .4 * n)[..., None], col).astype(np.float32)


def silk_mat():
    m = B.Mat('flag')
    uv = m.n('ShaderNodeUVMap', uv_map='u').outputs[0]
    tx = m.n('ShaderNodeTexImage', {'Vector': uv}, extension='EXTEND')
    tx.image = picture('flag', flag_image())
    s = m.n('ShaderNodeSeparateColor', {0: tx.outputs[0]})
    au = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', s.outputs[1], .10), 6.0), 0.0), 1.0)
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': tx.outputs[0], 'Metallic': m.math('MULTIPLY', au, .85), 'Roughness': m.math('SUBTRACT', .42, m.math('MULTIPLY', au, .14)), 'Sheen Weight': .5, 'Sheen Tint': hexc('ff8a5a'), 'Specular IOR Level': .5,
                                         'Emission Color': tx.outputs[0], 'Emission Strength': m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], .35)})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': hexc('e02010')})
    mx = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', m.math('SUBTRACT', 1.0, au), .30)})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def flags(quick):
    import yuezheng1 as V
    px = S.scene(*V.GUARD, quick, samples=24, bounces=4, px=1.5)
    room_fire(1.1)
    B.light('SUN', (-60, -84, 86), hexc('fff0de'), 3.0)
    B.light('SUN', (70, 90, 50), hexc('ff7a34'), 2.6)                         # through the cloth
    au, red, mat = old_gold(), lacquer(), silk_mat()
    nu, nv = 56, 70
    U, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]
    O = []
    for s in (-1, 1):
        x = V.POLE + s * 80
        turned(f'pole{s}', [(0, 2.4), (2, 2.9), (132, 2.3), (134, 1.6)], red, 'Z', 20).location = (x, 0, -2)
        for z in (6, 32, 117):
            turned(f'pb{s}{z}', [(z, 2.4), (z + .8, 3.6), (z + 4, 3.6), (z + 4.8, 2.4)], au, 'Z', 24).location = (x, 0, 0)
        turned(f'fn{s}', [(128, 2.4), (129, 5.0), (131, 5.4), (133, 3.0), (135, 3.0)], au, 'Z', 24).location = (x, 0, 0)
        sp = S.crystal(f'sp{s}', 21, 4.6, au, 3, .30, 4, .5, .4)               # the point of a spear
        sp.matrix_world = Matrix.Translation((x, 0, 133)) @ Matrix.Diagonal((1.15, .5, 1, 1))
        for k in (-1, 1):
            c = S.crystal(f'hk{s}{k}', 12, 2.4, au, 3, .3, 4, .7, .3)
            c.matrix_world = Matrix.Translation((x, 0, 132)) @ Vector((k * .8, 0, .62)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .6, 1, 1))
        h = helix(f'co{s}', 109, 118, 3.0, 4, .8, au, 0, 80)
        h.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
        o = B.mesh(f'flag{s}', np.zeros((nu * nv, 3)), F, mat, True)
        ix = np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get('vertex_index', ix)
        uv = o.data.uv_layers.new(name='u')
        uv.data.foreach_set('uv', np.stack([(U * V.hem(W)).ravel()[ix], 1 - W.ravel()[ix]], 1).astype(np.float32).ravel())
        O.append((o, s, x))

    def update(t):
        for o, s, x in O:
            X, Y, Z = V.flying(U, W, t, s)
            o.data.vertices.foreach_set('co', np.stack([x + s * X, -Y, Z], -1).astype(np.float32).ravel())
            o.data.update()
            o.color = (1, 1, 1, .5)
    ts, im = S.run(V.JOBS['yuezheng-s1-guard']['ts'], update, quick)
    return ts, px, im


SCENES = {'yuezheng-drum': drum, 'yuezheng-flags': flags}
