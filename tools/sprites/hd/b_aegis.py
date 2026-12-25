"""Aegis Sentinel. His own tower shield nine times over, blued steel in a gold rim; the pair of doors that lies in the floor, the shaft under them and the gothic
gate of gold that climbs out of it; and the giant lance in its three pieces."""
import math
import random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_crown import _torus
from b_ground import ball, box, hold_floor, join, turned
from b_guard import old_gold
from b_roots import dark
from kit import TAU, clamp, curve, hexc


def vault(k=1.0):
    """a cold hall with one warm window"""
    S.sky(hexc('e6eeff') * .62 * k, hexc('5a6cb0') * .42 * k, hexc('140e0a'), 1.0, ((-2.35, .5, .16, .7, (7, 7.4, 8.4)), (-.8, .3, .14, .6, (2.0, 2.8, 5.0)), (-1.55, .8, .5, .10, (3.6, 3.4, 3.0)), (1.4, .6, .3, .4, (2.2, 2.8, 4.4))))
    B.light('SUN', (-70, -70, 90), hexc('fff2dc'), 3.8 * k)
    B.light('SUN', (80, 50, 40), hexc('6ab4ff'), 2.4 * k)


def blued(name='blued', base=hexc('1f2c5a'), rough=.34, metal=.92, coat=.35):
    """steel tempered blue, fine scrolls cut into it"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .05, 'Detail': 8.0, 'Roughness': .68, 'Distortion': .8}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .5, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    v = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .11, 'Detail': 2.0, 'Distortion': 3.2}).outputs[0]
    cut = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', m.math('MULTIPLY', v, 5.0)), .5)), 9.0)), 0.0), 1.6)
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 6.0)
    base = np.asarray(base)
    col = m.ramp(m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', f, .15)), edge), [(.24, base * .30), (.50, base), (.72, base * 1.7 + .02), (.95, base * 2.4 + .20)])
    col = mix(m, m.math('MULTIPLY', cut, .55), col, base * 2.0 + np.array([.05, .06, .10]))
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('ADD', m.math('MULTIPLY', n, .5), m.math('MULTIPLY', f, .2)), m.math('MULTIPLY', cut, .5)), 'Strength': .35, 'Distance': 1.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': metal, 'Roughness': m.math('ADD', rough - .10, m.math('MULTIPLY', n, .24)), 'Normal': bp.outputs[0], 'Coat Weight': coat, 'Coat Roughness': .12})
    return m.surface(b.outputs[0])


def warm(k=1.0):
    """the same hall when the gate stands open: everything takes the colour of its light"""
    S.sky(hexc('ffe2a8') * .50 * k, hexc('b07830') * .42 * k, hexc('3a1c06'), 1.0, ((-2.35, .5, .16, .7, (7, 5.6, 3.4)), (-.8, .3, .14, .6, (4.4, 2.8, 1.2)), (1.4, .6, .3, .4, (1.4, 2.0, 3.4))))
    B.light('SUN', (-70, -70, 90), hexc('ffe6b8'), 2.6 * k)
    B.light('SUN', (80, 50, 40), hexc('ffb050'), 2.0 * k)


def slate(name='slate', dark_=hexc('10131f'), mid=hexc('39415c'), light=hexc('8c96b4'), scale=.05):
    """the blue-grey floor of his hall"""
    return S.stone(name, dark_, mid, light, scale)


def au(name='gold', glow=hexc('ff8a1e')):
    return old_gold(name, (1.0, .58, .17), .22, .45, glow)


def bronze(name='bronze'):
    """the deep gold of his own armour"""
    return old_gold(name, (1.0, .43, .085), .25, .55, hexc('ff8a1e'))


def ice(name='ice', body=hexc('2fc4f4'), glow=hexc('46d6ff')):
    """the light he keeps behind the slit: clear, lit from its heart. object colour alpha = how much"""
    m = B.Mat(name)
    oi = m.n('ShaderNodeObjectInfo')
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .4}).outputs['Facing']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .12, 'Detail': 4.0, 'Distortion': 1.4}).outputs[0]
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, fr), 1.4), m.math('MULTIPLY', n, .7)), oi.outputs['Alpha'])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': body, 'Roughness': .05, 'Transmission Weight': .35, 'IOR': 1.45, 'Coat Weight': 1.0, 'Coat Roughness': .02,
                                         'Emission Color': m.ramp(n, [(.30, glow), (.80, hexc('d8f8ff'))]), 'Emission Strength': e})
    return m.surface(b.outputs[0])


def wire(name, P, r, mat, cyclic=False, res=3, radii=None):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', r, res, True
    sp = c.splines.new('POLY')
    sp.points.add(len(P) - 1)
    for i, (p, q) in enumerate(zip(sp.points, P)):
        p.co = (*[float(v) for v in q], 1)
        p.radius = 1.0 if radii is None else float(radii[i])
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def split(o, deg=32):
    m = o.modifiers.new('e', 'EDGE_SPLIT')
    m.split_angle = math.radians(deg)
    return o


# ------------------------------------------------------------------ the tower shield
SH = 142                                                                      # how high it is here
_HALF = [(0, 0), (.17, .10), (.255, .235), (.27, .55), (.27, .83), (.205, .845), (.175, .905), (.09, .925), (0, 1.0)]
OUT = [(-x, z) for x, z in _HALF[::-1][:-1]] + _HALF[:-1]
IN = [(x * .84, .5 + (z - .5) * .905) for x, z in OUT]


def bow(x):
    return .11 * (1 - (abs(x) / .27) ** 2) + .030 * max(0, 1 - abs(x) / .05)


def on(x, z, d=0.0):
    """a point of the face: x across, z up (share of its height), d in front of the plate"""
    return Vector((x * SH, -(bow(x) + d) * SH, z * SH))


def fine(pts, k):
    o = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        o += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return o


def line(name, pts, r, d, mat, cyclic=False, smooth=True, radii=None):
    p = np.asarray(pts, np.float32)
    if smooth:
        p = curve(p, 26)
    n = len(p)
    return wire(name, [on(float(x), float(z), d) for x, z in p], r * SH, mat, cyclic, radii=radii if radii is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii))


def star4(name, x, z, r, s, d, h, mat):
    """a four-pointed star with a ridge along every ray"""
    P = []
    for i in range(8):
        a = TAU * i / 8 + math.pi / 2
        q = (r if i % 4 == 0 else r * s) if i % 2 == 0 else r * .16
        P.append(on(x + math.cos(a) * q, z + math.sin(a) * q, d))
    c = on(x, z, d + h)
    return B.mesh(name, [c] + P, [(0, 1 + i, 1 + (i + 1) % 8) for i in range(8)], mat)


def tower():
    """parts: (object, what lights it: '' nothing, 's' the slit, 'g' the gold still hot)"""
    steel, gold, lit = blued(), bronze(), ice()
    P = []
    # the plate
    prof = [(x, z) for x, z in IN[8:] ] + [IN[0]]
    prof = sorted([(abs(x), z) for x, z in IN[len(IN) // 2:] + [IN[0]]], key=lambda q: q[1])
    Z = np.linspace(prof[0][1], prof[-1][1], 60)
    W = np.interp(Z, [q[1] for q in prof], [q[0] for q in prof]) + .008
    m = 31
    V = [on(float(w) * (2 * j / (m - 1) - 1), float(z), 0) for z, w in zip(Z, W) for j in range(m)]
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(59) for j in range(m - 1)]
    P.append((B.mesh('plate', V, F, steel, True), ''))
    # the rim: a moulding, its edges sharp
    k = 7
    o, i = fine(OUT, k), fine(IN, k)
    sec = [(0, -.075), (0, .030), (.16, .058), (.50, .070), (.80, .054), (1.0, .046), (1.06, -.004)]
    V, F, n, q = [], [], len(o), len(sec)
    for (ox, oz), (ix, iz) in zip(o, i):
        for s, d in sec:
            V.append(on(ox + (ix - ox) * s, oz + (iz - oz) * s, d))
    for a in range(n):
        for b in range(q - 1):
            F.append((a * q + b, a * q + b + 1, ((a + 1) % n) * q + b + 1, ((a + 1) % n) * q + b))
    P.append((split(B.mesh('rim', V, F, gold, True), 24), 'g'))
    for r_, s, d in ((.0065, .24, .066), (.0050, 1.16, .012)):                 # two beads run round it
        P.append((wire(f'bead{s}', [on(ox + (ix - ox) * s, oz + (iz - oz) * s, d) for (ox, oz), (ix, iz) in zip(o, i)], r_ * SH, gold, True), 'g'))
    # rivets
    for j in range(0, n, 5):
        (ox, oz), (ix, iz) = o[j], i[j]
        p = on(ox + (ix - ox) * .56, oz + (iz - oz) * .56, .070)
        P.append((ball(f'rv{j}', p, .0105 * SH, gold, sub=2), 'g'))
    # the light behind the slit, its setting, the pointed frame round it
    g = [(0, .72), (.0135, .665), (.0135, .245), (0, .155), (-.0135, .245), (-.0135, .665)]
    V = [on(x, z, .012) for x, z in g] + [on(0, .66, .045), on(0, .25, .045)]
    F = [(0, 1, 6), (1, 2, 7, 6), (2, 3, 7), (3, 4, 7), (4, 5, 6, 7), (5, 0, 6)]
    P.append((B.mesh('slit', V, [f[::-1] for f in F], lit), 's'))
    P.append((wire('set', [on(x * 1.95, .44 + (z - .44) * 1.05, .020) for x, z in fine(g, 6)], .0085 * SH, gold, True), 'g'))
    for s in (-1, 1):
        L = lambda name, pts, r=.0062, radii=None: P.append((line(f'{name}{s}', [(s * x, z) for x, z in pts], r, .010, gold, radii=radii), 'g'))
        L('og', [(0, .865), (.030, .800), (.092, .735), (.130, .640), (.137, .50), (.122, .34), (.075, .205), (0, .105)], .0088)
        L('sa', [(.130, .64), (.172, .672), (.192, .725), (.176, .772), (.146, .768), (.140, .735), (.158, .722)], .0062, (1, 1, .9, .7, .4))
        L('sb', [(.137, .50), (.176, .528), (.196, .580), (.178, .622), (.156, .604)], .0058, (1, 1, .8, .4))
        L('sc', [(.137, .50), (.174, .462), (.194, .404), (.172, .368), (.154, .392)], .0058, (1, 1, .8, .4))
        L('sd', [(.118, .32), (.158, .318), (.182, .272), (.150, .238), (.126, .258)], .0058, (1, 1, .8, .4))
        for z in (.33, .44, .55):                                             # thorns that hold the setting
            P.append((line(f'th{z}{s}', [(s * .036, z), (s * .078, z + .012), (s * .126, z)], .0048, .012, gold, radii=(1, .6, 1)), 'g'))
    P.append((star4('st', 0, .800, .072, .74, .020, .030, gold), 'g'))
    gm = S.crystal('gm', .030 * SH, .020 * SH, lit, 4, .35, 4, 1, .1)
    gm.matrix_world = Matrix.Translation(on(0, .800, .040)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    P.append((gm, 's'))
    for x, z, h, w, a in ((0, .985, .115, .026, 0), (-.045, .955, .062, .016, .42), (.045, .955, .062, .016, -.42), (.262, .84, .060, .015, -.5), (-.262, .84, .060, .015, .5)):    # a crest of points
        c = S.crystal(f'fin{x}{z}', h * SH, w * SH, gold, 3, .30, 4, .7, .4)
        c.matrix_world = Matrix.Translation(on(x, z, .02)) @ Matrix.Rotation(-a, 4, 'Y')
        P.append((c, 'g'))
    return P


def shields(quick):
    """nine of them, each turned as it will stand: 0-8 in the daylight of the hall, 10-18 only the light in the slit, 20-28 only the heat of the gold"""
    import aegis as V
    px = S.scene(*V.SHIELDBOX, quick, tilt=True, samples=32, bounces=4, px=1.5)
    vault()
    P = tower()
    e = join([o for o, _ in P], 'shield')
    lamp = B.light('POINT', (0, 0, 0), hexc('46d0ff'), 1.0, 5)
    lamp.data.use_shadow = False
    mode = [-1]

    def update(i):
        k, j = divmod(int(i), 10)
        if k != mode[0]:
            mode[0] = k
            if k:
                dark()
                lamp.hide_render = k != 1
        M = Matrix.Rotation(V.WALL[j]['face'], 4, 'Z') @ Matrix.Rotation(-.05, 4, 'X')
        e.matrix_world = M
        lamp.location = M @ Vector((0, -.34 * SH, .46 * SH))
        lamp.data.energy = 6e4 if k == 1 else 0
        for o, g in P:
            o.color = (1, 1, 1, (.40, 4.0, 0)[k] if g == 's' else (0, 0, 2.6)[k] if g == 'g' else 0)
    ts, im = S.run([k * 10 + j for k in range(3) for j in range(9)], update, quick)
    return ts, px, im


def foot(quick):
    """the floor it has broken with its point"""
    px = S.scene(90, 50, 45, 32, quick, tilt=True, samples=24, bounces=2, px=2)
    vault(.9)
    hold_floor()
    m = slate(scale=.09)
    r = random.Random(3)
    for i in range(9):
        a = TAU * (i + r.uniform(-.3, .3)) / 9
        q = r.uniform(12, 20)
        o = S.plate(f'p{i}', r.uniform(8, 13), r.uniform(4, 6), m, i, 7)
        o.matrix_world = Matrix.Translation((math.cos(a) * q, math.sin(a) * q * 1.6, 1.5)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(r.uniform(-.75, -.35), 4, 'Y')
    for i in range(16):
        a, q = r.uniform(0, TAU), r.uniform(8, 34)
        o = S.rock(f'r{i}', r.uniform(1.4, 4.0), m, i, .8, 2)
        o.matrix_world = Matrix.Translation((math.cos(a) * q, math.sin(a) * q * 1.6, 1)) @ Matrix.Rotation(a * 3, 4, 'Z')
    ts, im = S.run([0], lambda t: None, False)
    return ts, px, im


# ------------------------------------------------------------------ the doors
YD = 72 / .34                                                                 # half their depth in the world
Y0 = 40 / .34                                                                 # their middle: between his lane and the one above
flat = lambda x, y, z=0.0: Vector((x, -y / .34, z))                           # picture px on the plane of the doors


def foil(cx, cy, r, n=4, k=36, a0=0.0):
    """a ring of n lobes, as it shall look in the picture"""
    o = []
    for i in range(n * k // 4):
        a = TAU * i / (n * k // 4)
        q = r * (.70 + .42 * abs(math.cos(n * (a + a0) / 2)) ** .8)
        o.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
    return o


def lancet(x0, x1, y0, y1):
    """a pointed arch that opens at y0 and has its point at y1"""
    w = (x1 - x0) / 2
    ys = y0 + (y1 - y0) * .52
    h = abs(y1 - ys)
    s = 1 if y1 > y0 else -1
    q = np.linspace(0, 1, 12)
    a = [(x0, y0)] + [(x0 + w * v ** 1.0 * (1 - .0 * v), ys + s * h * math.sin(v * math.pi / 2) ** .9) for v in q]
    return a + [(x0 + x1 - x, y) for x, y in a[::-1][1:]]


def leaf(s, mats, DW):
    """one leaf: hinge at the origin, it reaches towards +x; built flat, its face up"""
    steel, gold, lit, eye, iron = mats
    P, N = [], (lambda n: f'{n}{s}')
    P.append((box(N('slab'), (DW / 2, 0, -6), (DW - 1.2, 2 * YD, 12), steel, 1.2), ''))
    rail = lambda n, x0, x1, y0, y1, z, h: P.append((box(N(n), ((x0 + x1) / 2, 0 if y0 is None else -(y0 + y1) / 2 / .34, z), (x1 - x0, 2 * YD - 1 if y0 is None else (y1 - y0) / .34, h), gold, 1.3), 'g'))
    rail('ra', 1, 11, None, None, 1.5, 6)
    rail('rb', DW - 10, DW - 1.0, None, None, 1.5, 6)
    rail('rc', DW / 2 - 3, DW / 2 + 3, None, None, 1.0, 5)
    for n, y in (('rd', -72), ('re', 63)):
        rail(n, 1, DW - 1, y, y + 9, 1.6, 6.4)
    rail('rf', 1, DW - 1, -3.4, 3.4, 1.0, 5)
    W = lambda n, pts, r, z, m, cyc=False, g='g': P.append((wire(N(n), [flat(x, y, z) for x, y in pts], r, m, cyc), g))
    for i, (x0, x1) in enumerate(((13, DW / 2 - 5), (DW / 2 + 5, DW - 12))):
        c = (x0 + x1) / 2
        for q in (-1, 1):
            a = lancet(x0, x1, q * 6, q * 61)
            W(f'la{i}{q}', a, 1.7, 1.2, gold)
            W(f'li{i}{q}', [(c + (x - c) * .86, q * 6 + (y - q * 6) * .955) for x, y in a], .75, 1.0, lit, g='l')
            W(f'fo{i}{q}', foil(c, q * 40, 13.5, 4, 40, math.pi / 4), 1.35, 1.6, gold, True)
            W(f'fi{i}{q}', foil(c, q * 40, 9.4, 4, 40, math.pi / 4), .7, 1.2, lit, True, 'l')
            for e in (-1, 1):                                                 # two smaller arches stand in it
                b = lancet(c + e * (x1 - x0) / 4 - (x1 - x0) / 4 + 1.5, c + e * (x1 - x0) / 4 + (x1 - x0) / 4 - 1.5, q * 6, q * 27)
                W(f'sm{i}{q}{e}', b, 1.15, 1.1, gold)
            g = S.crystal(N(f'ey{i}{q}'), 5.5, 6.5, eye, 5, .30, 4, 1.0, .3)   # an eye of ice in every rose
            g.matrix_world = Matrix.Translation(flat(c, q * 40, .5)) @ Matrix.Diagonal((1, 2.6, 1, 1))
            P.append((g, 'e'))
    for x in (6, DW / 2, DW - 5.5):                                           # bosses where the rails cross
        for y in (-67.5, -34, 0, 34, 67.5):
            if x == DW / 2 and abs(y) == 34:
                continue
            P.append((ball(N(f'bo{x}{y}'), flat(x, y, 4.2), 4.4 if y in (0, 67.5, -67.5) else 3.2, gold, (1, 1, .8), 3), 'g'))
    ring = S.obj(N('ring'), _torus(13, 1.9, 40, 10), gold, smooth=True)         # the ring one would pull
    ring.matrix_world = Matrix.Translation(flat(DW - 22, 0, 6.5)) @ Matrix.Diagonal((1, 1.9, 1, 1)) @ Matrix.Rotation(.18, 4, 'X')
    P.append((ring, 'g'))
    P.append((ball(N('knob'), flat(DW - 22, -4, 6), 5.0, gold, (1, 1, .9), 3), 'g'))
    # its underside: ribs of iron
    for j, x in enumerate((8, DW / 2, DW - 8)):
        P.append((box(N(f'ur{j}'), (x, 0, -14), (7, 2 * YD - 4, 6), iron, 1.4), ''))
    for j, y in enumerate((-66, -33, 0, 33, 66)):
        P.append((box(N(f'uc{j}'), (DW / 2, -y / .34, -14.5), (DW - 4, 16, 7), iron, 1.6), ''))
        for x in (8, DW / 2, DW - 8):
            P.append((ball(N(f'ub{j}{x}'), (x, -y / .34, -18), 3.6, gold, (1, 1, .7), 2), 'g'))
    return P


def doors(quick, near=False):
    """time = how far they stand open (radians); + 10 = only the light that comes from under them and runs in their tracery. near: only what stands before the gate"""
    import aegis as V
    px = S.scene(*V.DOORBOX, quick, tilt=True, samples=28, bounces=4, px=1.25)
    S.sky(hexc('c8c0c0') * .30, hexc('d8a45c') * .72, hexc('140e0a'), 1.0, ((-2.35, .5, .16, .7, (5, 4.8, 4.6)),))        # lying flat they mirror the far horizon: it is warm, so gold is gold
    B.light('SUN', (-70, -70, 90), hexc('fff0d4'), 2.7)
    B.light('SUN', (80, 50, 40), hexc('6ab4ff'), 1.0)
    mats = blued('leaf', hexc('0a1a5c'), .46, .10, .06), bronze(), S.light_mat('lit', hexc('ffa42c')), ice(), S.steel('iron', hexc('161a30'), .5, .6)
    L_ = [(s, leaf(s, mats, V.DW)) for s in (1, -1)]
    E = [(s, join([o for o, _ in p], f'leaf{s}'), p) for s, p in L_]
    K = []                                                                    # the kerb they lie in
    st = slate('kerb', hexc('070910'), hexc('1a2036'), hexc('444e70'), .045)
    w, a, b = 13, V.DW + 7, 72 + 5.5
    for n, c, s in (('k0', (0, -b), (2 * a + w, 11)), ('k1', (0, b), (2 * a + w, 11)), ('k2', (-a, 0), (w, 2 * b)), ('k3', (a, 0), (w, 2 * b))):
        K.append((box(n, (c[0], Y0 - c[1] / .34, -4), (s[0], s[1] / .34, 13), st, 1.6), ''))
    for r_, z, d in ((1.5, 3.0, 0), (.7, 2.8, 3.6)):
        K.append((wire(f'kw{d}', [Vector((x, Y0 - y / .34, z)) for x, y in ((-a - d, -b - d), (a + d, -b - d), (a + d, b + d), (-a - d, b + d))], r_, mats[1], True), 'g'))
    for x in (-a, 0, a):
        for y in (-b, b):
            c = S.crystal(f'kc{x}{y}', 6, 7, mats[1], 2, .3, 4, 1, .4)
            c.matrix_world = Matrix.Translation((x, Y0 - y / .34, 1.5)) @ Matrix.Diagonal((1, 1.9, 1, 1))
            K.append((c, 'g'))
    up = B.light('AREA', (0, Y0, -150), hexc('ffb040'), 0, 230)
    up.rotation_euler = (math.pi, 0, 0)
    side = B.light('POINT', (0, Y0, 30), hexc('ffb848'), 0, 30)
    mode = [0]

    def update(q):
        k = q >= 10
        if k and not mode[0]:
            mode[0] = 1
            dark()
            up.hide_render = side.hide_render = False
        a = q % 10
        for s, e, p in E:
            e.matrix_world = Matrix.Translation((-s * V.DW, Y0, 0)) @ Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Rotation(-a, 4, 'Y')
            for o, g in p:
                o.color = (1, 1, 1, (5.0 if k else .5) if g == 'l' else (1.1 if k else .35) if g == 'e' else 0)
        for o, _ in K:
            o.color = (1, 1, 1, 0)
        if k:
            up.data.energy = 3.0e6
            side.data.energy = 7e5 * clamp(a * 2)
    A = [a for a in V.ANGLES if not near or a > .8]
    if near:                                                                 # cut away behind the middle of the shaft, across the line of sight
        bpy.context.scene.camera.data.clip_end = 2000 + Y0 * math.cos(math.asin(.34))
    ts, im = S.run(A + [10 + a for a in A], update, quick)
    return ts, px, im


def shaft(quick):
    """what one sees when they are open: the far wall of the shaft, arch over arch going down into light"""
    import aegis as V
    px = S.scene(*V.DOORBOX, quick, tilt=True, samples=40, bounces=4, px=1.25)
    S.sky(hexc('ffe0a8') * .05, hexc('ffb050') * .05, hexc('ff9020') * .10, 1.0)
    gold, st = au('g2'), S.stone('shaft', hexc('2a1608'), hexc('8a5a2c'), hexc('e0b070'), .05)
    far = Y0 + YD
    w = V.DW * 2 / 5
    box('wall', (0, far + 20, -120), (V.DW * 2, 14, 260), st, 0)
    lit = S.light_mat('pane', hexc('ffa030'))
    for k, z in enumerate((-8, -88, -168)):
        box(f'band{k}', (0, far + 6, z), (V.DW * 2, 14, 8), st, 1.5)
        wire(f'bw{k}', [(-V.DW, far - 2, z + 1), (V.DW, far - 2, z + 1)], 1.3, gold)
        for i in range(6):
            x = -V.DW + i * w
            c = turned(f'co{k}{i}', [(0, 0), (0, 6), (5, 6), (7, 3.6), (46, 3.4), (48, 5), (51, 6.4), (54, 6.4), (54, 0)], gold, 'Z', 18)
            c.matrix_world = Matrix.Translation((x, far + 2, z - 76))
            if i < 5:
                q = np.linspace(0, 1, 12)
                for r_, d, m in ((2.4, 0, gold), (1.2, 5, st)):
                    a = [(x + d + (w / 2 - d) * v, z - 22 + (19 - d * .6) * math.sin(v * math.pi / 2) ** .9) for v in q]
                    a = a + [(2 * x + w - u, v) for u, v in a[::-1][1:]]
                    wire(f'ar{k}{i}{d}', [(u, far + 3 + d, v) for u, v in a], r_, m)
                p = box(f'pa{k}{i}', (x + w / 2, far + 12.6, z - 46), (w - 15, .6, 52), lit, 0)
                p.color = (1, 1, 1, .20 + .25 * k)
    for x in (-60, 0, 60):
        B.light('POINT', (x, far - 60, -190), hexc('ffb040'), 1.5e6, 40)
    B.light('AREA', (0, Y0, 60), hexc('ffd890'), 8e5, 200)
    ts, im = S.run([0], lambda t: None, False)
    return ts, px, im


# ------------------------------------------------------------------ the gate that stands up out of them
def arch(w, spring, n=22):
    """a pointed arch of half width w that springs at that height, from left to right; and its top"""
    R = w * 1.55
    a1 = math.acos((R - w) / R)
    L = [(-(math.cos(a) * R - (R - w)), spring + math.sin(a) * R) for a in np.linspace(0, a1, n)]
    return L + [(-x, z) for x, z in L[::-1][1:]], L[-1][1]


def gate(quick):
    """0: gold under the light of the hall; 1: only the light that stands behind it"""
    import aegis as V
    px = S.scene(*V.GATEBOX, quick, tilt=True, samples=36, bounces=4, px=1.25)
    warm()
    gold, pale = au(), S.steel('pale', (1.0, .70, .30), .30, .4, scale=.09, bump=.3)
    P = []
    col = lambda n, x, y, r, z1, m=gold: P.append(turned(n, [(0, 0), (0, r * 2.1), (r * .8, r * 2.1), (r * 1.3, r * 1.5), (r * 1.9, r * 1.75), (r * 2.5, r * 1.1), (z1 - r * 3.2, r), (z1 - r * 2.9, r * 1.35), (z1 - r * 2.5, r * 1.1),
                                                              (z1 - r * 1.6, r * 1.35), (z1 - r * .7, r * 2.1), (z1, r * 2.1), (z1, 0)], m, 'Z', 26))
    SP = V.SPRING
    for i, (w, y, r) in enumerate(((100, 0, 4.6), (89, 7, 3.6), (79, 13, 4.0), (70, 19, 2.8))):      # orders, one behind the other
        for s in (-1, 1):
            col(f'c{i}{s}', 0, 0, r, SP + 4)
            P[-1].matrix_world = Matrix.Translation((s * w, y, 0))
        a, top = arch(w, SP)
        P.append(wire(f'a{i}', [(x, y, z) for x, z in a], r * 1.15, gold if i % 2 == 0 else pale))
        P.append(wire(f'b{i}', [(x, y - r * 1.0, z) for x, z in a], r * .45, pale if i % 2 == 0 else gold))
        if i in (1, 3):                                                      # leaves in the hollows between them
            A = np.array(a)
            for j in range(3, len(A) - 3, 2):
                d = A[j + 1] - A[j - 1]
                d /= np.hypot(*d)
                nrm = np.array([-d[1], d[0]])
                c = S.crystal(f'lf{i}{j}', 8, 2.3, gold, j, .45, 5, .6, .3)
                c.matrix_world = Matrix.Translation((A[j][0], y - 3, A[j][1])) @ Vector((nrm[0], -.55, nrm[1])).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                P.append(c)
    a, top = arch(100, SP)
    # the gable over it, its crockets, the finial
    pk = V.PEAK
    for s in (-1, 1):
        for d, r, m in ((0, 3.2, gold), (-6.5, 1.5, pale)):
            P.append(wire(f'g{s}{d}', [(s * (108 + d), -1, SP + 26 - d * .6), (0, -1, pk + d * 1.9)], r, m))
        for j in range(7):
            u = (j + .6) / 7.4
            x, z = s * 108 * (1 - u), SP + 26 + (pk - SP - 26) * u
            c = S.crystal(f'k{s}{j}', 13 - .6 * j, 3.4, gold, j, .42, 5, .5, .4)
            c.matrix_world = Matrix.Translation((x, -1, z)) @ Vector((s * .85, -.1, .62)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            P.append(c)
        # a pier with its pinnacle on either side
        x = s * 119
        P.append(box(f'pi{s}', (x, 4, (SP + 34) / 2), (17, 15, SP + 34), pale, 1.6))
        for z in (3, 50, 100, SP + 4, SP + 34):
            P.append(box(f'pb{s}{z}', (x, 3, z), (21, 19, 5), gold, 1.2))
        for j, z in enumerate((26, 75, 127)):
            q, _ = arch(4.6, z + 6, 8)
            q = [(-4.6, z - 17)] + q + [(4.6, z - 17)]
            P.append(wire(f'pn{s}{j}', [(x + u, -4.2, v) for u, v in q], 1.0, gold))
        for h, r, z in ((62, 9.0, SP + 36),):
            c = S.crystal(f'ps{s}', h, r, gold, 5, .06, 4, 1.0, .5)
            c.matrix_world = Matrix.Translation((x, 4, z)) @ Matrix.Rotation(.4, 4, 'Z')
            P.append(c)
        for j in range(4):
            for e in (-1, 1):
                c = S.crystal(f'pk{s}{j}{e}', 7 - j, 2.0, gold, j, .4, 5, .5, .3)
                k = 1 - (j + .5) / 4.6
                c.matrix_world = Matrix.Translation((x + e * 8.2 * k, 0, SP + 38 + 58 * (1 - k))) @ Vector((e * .9, -.1, .5)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                P.append(c)
    f = turned('fin', [(0, 0), (0, 3.4), (6, 3.0), (8, 5.6), (10, 5.6), (12, 2.6), (17, 2.2), (18, 0)], gold, 'Z', 18)
    f.matrix_world = Matrix.Translation((0, -1, pk - 2))
    P.append(f)
    for a_, h in ((0, 24), (1.25, 13), (-1.25, 13)):
        c = S.crystal(f'fx{a_}', h, 3.4, gold, 3, .34, 4, .6, .4)
        c.matrix_world = Matrix.Translation((0, -1, pk + 13)) @ Matrix.Rotation(a_, 4, 'Y')
        P.append(c)
    # in the gable a trefoil, in the arch two lights, a rose of twelve over them
    q = [(x, -2, z) for x, z in [(math.cos(t) * r_, SP + 172 + math.sin(t) * r_) for t, r_ in ((TAU * i / 60, 12 * (.66 + .5 * abs(math.cos(1.5 * (TAU * i / 60 - math.pi / 2))) ** .8)) for i in range(60))]]
    P.append(wire('tre', q, 1.8, pale, True))
    y = 21
    lt = SP * .60
    for s in (-1, 1):
        a, tp = arch(31, lt)
        a = [(-31, 0)] + a + [(31, 0)]
        P.append(wire(f'lt{s}', [(s * 33.5 + x, y, z) for x, z in a], 2.2, gold))
        a2, _ = arch(13, lt * .92, 12)
        for e in (-1, 1):
            P.append(wire(f'lu{s}{e}', [(s * 33.5 + e * 14.5 + x, y + 1, z) for x, z in [(-13, 0)] + a2 + [(13, 0)]], 1.3, pale))
        P.append(wire(f'ql{s}', [(s * 33.5 + x, y + 1, lt + 27 + z) for x, z in [(math.cos(t) * q_, math.sin(t) * q_) for t, q_ in ((TAU * i / 48, 9 * (.70 + .42 * abs(math.cos(2 * (TAU * i / 48))) ** .8)) for i in range(48))]], 1.3, pale, True))
    cz = V.ROSE
    for r_, w_, m in ((35, 2.6, gold), (31, 1.0, pale), (11, 1.7, gold), (5, 1.3, pale)):
        o = S.obj(f'ro{r_}', _torus(r_, w_, 72, 12), m, smooth=True)
        o.matrix_world = Matrix.Translation((0, y - 1, cz)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        P.append(o)
    for i in range(12):
        a = TAU * i / 12
        P.append(wire(f'sp{i}', [(math.cos(a) * 11, y, cz + math.sin(a) * 11), (math.cos(a) * 24, y, cz + math.sin(a) * 24)], 1.1, gold))
        c = [(a - TAU / 24 + TAU / 12 * u, 24 + 6.4 * math.sin(math.pi * u) ** .8) for u in np.linspace(0, 1, 9)]
        P.append(wire(f'sq{i}', [(math.cos(b + TAU / 24) * r_, y, cz + math.sin(b + TAU / 24) * r_) for b, r_ in c], 1.1, pale))
    # light stands behind it
    back = B.light('AREA', (0, 120, 130), hexc('ffc050'), 0, 210)
    back.data.shape = 'RECTANGLE'
    back.data.size_y = 300
    back.rotation_euler = (math.pi / 2, 0, 0)                                 # it shines towards the viewer, round the edges of the stone
    inn = [B.light('POINT', (x, 10, z), hexc('ffb848'), 0, 14) for x, z in ((0, 40), (0, 130), (-45, 60), (45, 60), (0, SP + 62))]

    def update(k):
        if k:
            dark()
            for o in [back] + inn:
                o.hide_render = False
            back.data.energy = 9e6
            for o in inn:
                o.data.energy = 9e5
        for o in P:
            o.color = (1, 1, 1, 0)
    ts, im = S.run([0, 1], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the lance
def blade(name, mat, r0, r1, xa, xb):
    """a swept wing of the head, in the plane x / z: hollow behind, a rib along its front, thick at the foot"""
    out = [(xb, r0 * .72), (xb - 26, r0 * .95), (xa + 8, r0 + 13), (xa - 14, r0 + 27), (xa - 58, r1), (xa - 40, r0 + 15), (xa - 16, r0 + 5), (xa, r0 - 4), (xa + 20, r0 - 8)]
    c = curve(np.array(out + out[:1], np.float32)[:5], 26).tolist() + curve(np.array(out[4:], np.float32), 22).tolist()[1:]
    n = len(c)
    bm = bmesh.new()
    mid = Vector((np.mean([q[0] for q in c]) + 14, 0, np.mean([q[1] for q in c]) - 6))
    rim = [bm.verts.new((x, 0, z)) for x, z in c]
    for s in (-1, 1):
        inn = [bm.verts.new(Vector((x, 0, z)).lerp(mid, .30) + Vector((0, s * 2.3, 0))) for x, z in c]
        m = bm.verts.new(mid + Vector((0, s * 3.4, 0)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rim[i], rim[j], inn[j], inn[i]) if s > 0 else (rim[j], rim[i], inn[i], inn[j]))
            bm.faces.new((inn[i], inn[j], m) if s > 0 else (inn[j], inn[i], m))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return split(S.obj(name, bm, mat, smooth=True), 26)


def pieces():
    """butt, middle and head round the x axis: [(object, what lights it)]"""
    steel, gold, lit, pale = blued('shaft', hexc('1c2a60'), .30), bronze(), ice(), S.steel('pale', (.98, .78, .42), .26, .4, scale=.09, bump=.3)
    cut = S.gem('cut', hexc('1f9cf0'), hexc('8cecff'), 1.5, .04, .55, veins=.30, core=.55, edge=1.1, lines=1.5)
    T = lambda n, prof, m, g='g', sides=48: (turned(n, prof, m, 'X', sides), g)
    ring = lambda n, x, r, t, m=gold: (turned(n, [(x - t * 1.5, r * .80), (x - t * 1.1, r), (x - t * .5, r + t * .9), (x, r + t * 1.2), (x + t * .5, r + t * .9), (x + t * 1.1, r), (x + t * 1.5, r * .80)], m, 'X', 48), 'g')

    def flutes(n, x0, x1, r, k, thick, turns, m):
        o = []
        for i in range(k):
            q = np.linspace(0, 1, 60)
            a = TAU * i / k + TAU * turns * q
            o.append((wire(f'{n}{i}', [(x0 + (x1 - x0) * u, math.cos(b) * r, math.sin(b) * r) for u, b in zip(q, a)], thick, m), 'g'))
        return o

    def petals(n, x, r, ln, w, k, m, lean=.35, back=False):
        o = []
        for i in range(k):
            a = TAU * i / k
            c = S.crystal(f'{n}{i}', ln, w, m, 3, .40, 4, .55, .4)
            d = Vector((-1 if back else 1, math.cos(a) * lean, math.sin(a) * lean)).normalized()
            c.matrix_world = Matrix.Translation((x, math.cos(a) * r, math.sin(a) * r)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            o.append((c, 'g'))
        return o

    def studs(n, x, r, k, s, m, g='g'):
        return [(ball(f'{n}{i}', (x, math.cos(TAU * i / k) * r, math.sin(TAU * i / k) * r), s, m, sub=2), g) for i in range(k)]
    butt = [T('bp', [(-246, 0), (-240, 3.4), (-232, 8.4), (-226, 9.2), (-220, 6.8), (-217, 5.6)], gold), ring('b1', -212, 11.5, 2.6), T('bn', [(-208, 9), (-203, 7.4)], pale), T('bs', [(-204, 7.6), (-128, 8.4)], steel, ''),
            ring('b2', -122, 11.0, 2.0), ring('b3', -115, 13.0, 2.6), T('bt', [(-112, 10), (-106, 8.2), (-103, 8.2)], gold)]
    butt += flutes('bf', -202, -130, 8.3, 4, 1.0, .75, gold) + petals('bl', -130, 7.5, 20, 3.4, 8, gold, .10, True) + petals('bq', -217, 5.0, 12, 3.0, 8, pale, .55, True)
    mid = [T('m0', [(-101, 8.2), (-95, 9.0)], steel, ''), ring('m1', -86, 17.0, 3.4), T('m2', [(-80, 15), (-72, 10.4)], gold), T('m3', [(-73, 9.4), (-66, 11.0), (-52, 11.0), (-45, 9.4)], lit, 's'), ring('m4', -39, 14.5, 2.2), ring('m5', -32, 13.0, 1.7),
           T('m6', [(-30, 9.8), (-23, 12.4), (-13, 12.4), (-9, 10)], lit, 's'),
           T('m7', [(-10, 12), (-6, 19), (-1, 27), (4, 32.0), (6, 33.0), (8, 32.0), (11, 27), (13, 21), (14, 14)], gold), ring('m8', 6, 32.0, 1.4, pale)]
    mid += petals('mp', -9, 13, 27, 5.2, 12, pale, .95, True) + studs('ms', 1.0, 30.2, 16, 1.9, pale) + petals('mc', -46, 10.5, 9, 2.0, 8, gold, .05) + petals('mk', -72, 10.5, 10, 2.2, 8, gold, .02)
    for i in range(4):                                                       # four ribs of gold hold the first glass
        a = TAU * i / 4
        mid.append((wire(f'mr{i}', [(x, math.cos(a) * r, math.sin(a) * r) for x, r in ((-74, 10), (-68, 12.4), (-59, 13.0), (-50, 12.4), (-43, 10.5))], 1.4, gold), 'g'))
    head = [T('h0', [(17, 13), (24, 17), (28, 24)], steel, ''), ring('h1', 34, 37.0, 3.4), ring('h2', 44, 41.0, 2.6, pale), T('h3', [(47, 39.0), (54, 40.5), (70, 38.5), (84, 33.0), (97, 27.5)], steel, ''), ring('h4', 78, 36.5, 2.0),
            ring('h5', 102, 27.0, 3.0), T('h6', [(105, 25), (112, 21.0)], gold)]
    head += petals('hp', 33, 33, 17, 5.0, 16, gold, .75, True) + studs('hs', 39, 41.0, 16, 2.2, lit, 's') + flutes('hf', 49, 98, 38.0, 0, 1, 0, gold)
    for i in range(8):                                                       # ribs over the steel
        a = TAU * (i + .5) / 8
        head.append((wire(f'hr{i}', [(x, math.cos(a) * r, math.sin(a) * r) for x, r in ((46, 40.5), (56, 41.5), (70, 39.6), (84, 34.2), (100, 27.6))], 1.35, gold), 'g'))
        q = np.linspace(0, 1, 12)                                            # pointed arches between them
        for s in (-1, 1):
            b = a + TAU / 16 + s * TAU / 16 * (1 - np.sin(q * math.pi / 2))
            x = 52 + 24 * q ** 1.0
            r = np.interp(x, (46, 56, 70, 84, 100), (40.5, 41.5, 39.6, 34.2, 27.6)) - .6
            head.append((wire(f'ha{i}{s}', [(u, math.cos(v) * w, math.sin(v) * w) for u, v, w in zip(x, b, r)], .85, pale), 'g'))
    n, V, F = 8, [], []                                                       # the point: a long crystal of ice, eight faces, hollow ground
    prof = [(108, 15), (118, 20.5), (134, 19.5), (170, 12.6), (206, 6.4), (240, .15)]
    for x, r in prof:
        for i in range(n):
            a = TAU * i / n
            q = r * (1.0 if i % 2 == 0 else .74)
            V.append((x, math.cos(a) * q, math.sin(a) * q))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    head.append((B.mesh('tip', V, F, cut), 's'))
    for i in range(4):                                                       # claws that hold it, edges of gold along it
        a = TAU * i / 4
        head.append((wire(f'hc{i}', [(x, math.cos(a) * r, math.sin(a) * r) for x, r in ((104, 24), (112, 25), (124, 23.4), (142, 19.6), (162, 15.0))], 2.4, gold, radii=(1, 1.2, 1, .7, .15)), 'g'))
        head.append((wire(f'he{i}', [(x, math.cos(a) * r, math.sin(a) * r) for x, r in ((150, 16.6), (180, 11.2), (212, 5.8), (238, .8))], .8, pale, radii=(1, 1, .8, .3)), 'g'))
        w = blade(f'hw{i}', gold, 34, 84, 62, 150)
        w.matrix_world = Matrix.Rotation(a, 4, 'X')
        head.append((w, 'g'))
        g = S.crystal(f'hj{i}', 9, 4.6, lit, 6, .3, 6, 1, .3)                  # a drop of ice in the foot of every wing
        g.matrix_world = Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((66, 0, 43)) @ Matrix.Diagonal((1.6, 1.2, 1, 1))
        head.append((g, 's'))
    return butt, mid, head


def lance(quick):
    """piece * 100 + step (a quarter turn in V.ROLLS steps); + 1000 = only the light in it; + 2000 = only its gold, still hot from the joint"""
    import aegis as V
    px = S.scene(*V.LANCEBOX, quick, samples=30, bounces=4, px=1.5)
    vault(1.05)
    P = pieces()
    base = [[(o, g, o.matrix_world.copy()) for o, g in p] for p in P]
    n = V.ROLLS
    lamps = [B.light('POINT', p, hexc('46d0ff'), 0, 8) for p in ((-59, -44, 0), (-18, -44, 0), (150, -46, 20), (190, -30, -10))]
    for o in lamps:
        o.data.use_shadow = False
    mode = [0]

    def update(q):
        k, i, j = int(q) // 1000, int(q) % 1000 // 100, int(q) % 100
        if k != mode[0]:
            mode[0] = k
            dark()
            for o in lamps:
                o.hide_render = k != 1
        R = Matrix.Rotation(TAU / 4 * j / n, 4, 'X')
        for a, p in enumerate(base):
            for o, g, M in p:
                o.hide_render = a != i
                o.matrix_world = R @ M
                o.color = (1, 1, 1, (.45, 2.6, 0)[k] if g == 's' else (0, 0, 2.4)[k] if g == 'g' else 0)
        for a, o in enumerate(lamps):
            o.data.energy = 6e4 if k == 1 and (a < 2) == (i == 1) and i else 0
    ts, im = S.run([i * 100 + j for i in range(3) for j in range(n)] + [1000 + i * 100 + j for i in (1, 2) for j in range(n)] + [2000 + i * 100 + j for i in range(3) for j in range(0, n, 2)], update, quick)
    return ts, px, im


SCENES = {'aegis-shield': shields, 'aegis-foot': foot, 'aegis-leaves': doors, 'aegis-before': lambda quick: doors(quick, True), 'aegis-shaft': shaft, 'aegis-gate': gate, 'aegis-lance': lance}
