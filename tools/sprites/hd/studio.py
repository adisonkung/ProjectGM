"""Materials, models and lights shared by the Blender scenes (b_*.py)."""
import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

import solid as B

FLAT = B.ELEV
PX = 1.5
QUICK = float(os.environ.get('HD_QUICK_PX', '.6'))                            # size of a --quick render against the real one
BOX = None                                                                   # frame box of the scene being rendered


def scene(w, h, ox, oy, quick=False, tilt=False, samples=20, bounces=6, px=PX):
    global BOX
    BOX = (w, h, ox, oy)
    s = B.reset(12 if quick else samples, bounces)
    s.cycles.transmission_bounces = bounces
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 4
    s.cycles.sample_clamp_direct = 12
    B.camera(w, h, ox, oy, px * (QUICK if quick else 1), FLAT if tilt is True else float(tilt))      # tilt: the board's angle, or an angle of its own
    return px * (QUICK if quick else 1)


def run(ts, update, quick=False, step=1):
    out = []
    ts = list(ts)
    if quick:
        ts = [ts[i] for i in np.unique(np.linspace(0, len(ts) - 1, int(os.environ.get("HD_QUICK_N", "6"))).astype(int))]
    for t in ts:
        update(t)
        out.append(B.render())
    return ts, out


def sky(top, mid, low, strength=1.0, strips=()):
    """a reflection room: gradient plus bright vertical / horizontal strips. strips = [(axis angle, height, width, tall, colour)]"""
    w = bpy.context.scene.world.node_tree
    for n in list(w.nodes):
        if n.type != 'OUTPUT_WORLD':
            w.nodes.remove(n)
    out = next(n for n in w.nodes if n.type == 'OUTPUT_WORLD')
    N = lambda k, **p: _node(w, k, **p)
    tc = N('ShaderNodeTexCoord')
    sep = N('ShaderNodeSeparateXYZ')
    w.links.new(tc.outputs['Generated'], sep.inputs[0])
    m = N('ShaderNodeMapRange')
    w.links.new(sep.outputs[2], m.inputs[0])
    m.inputs[1].default_value, m.inputs[2].default_value = -1, 1
    r = N('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    e.new(.5)
    for q, (p, c) in zip(e, ((.12, low), (.52, mid), (.92, top))):
        q.position, q.color = p, (*[float(v) for v in c], 1)
    w.links.new(m.outputs[0], r.inputs[0])
    col = r.outputs[0]
    for ang, hz, wd, tall, c in strips:
        d = Vector((math.cos(ang) * math.cos(hz), math.sin(ang) * math.cos(hz), math.sin(hz)))
        side = Vector((-math.sin(ang), math.cos(ang), 0))
        up = d.cross(side)
        f = None
        for ax, wdt in ((side, wd), (up, tall)):
            dot = N('ShaderNodeVectorMath', operation='DOT_PRODUCT')
            w.links.new(tc.outputs['Generated'], dot.inputs[0])
            dot.inputs[1].default_value = ax
            ab = N('ShaderNodeMath', operation='ABSOLUTE')
            w.links.new(dot.outputs['Value'], ab.inputs[0])
            sm = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
            w.links.new(ab.outputs[0], sm.inputs[0])
            for i, v in enumerate((wdt * .8, wdt * 1.2, 1, 0)):
                sm.inputs[i + 1].default_value = v
            f = sm.outputs[0] if f is None else _mul(w, f, sm.outputs[0])
        dot = N('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        w.links.new(tc.outputs['Generated'], dot.inputs[0])
        dot.inputs[1].default_value = d
        gt = N('ShaderNodeMath', operation='GREATER_THAN')
        w.links.new(dot.outputs['Value'], gt.inputs[0])
        gt.inputs[1].default_value = 0
        f = _mul(w, f, gt.outputs[0])
        mix = N('ShaderNodeMix', data_type='RGBA', blend_type='ADD')
        w.links.new(f, mix.inputs[0])
        w.links.new(col, mix.inputs[6])
        mix.inputs[7].default_value = (*[float(v) for v in c], 1)
        col = mix.outputs[2]
    bg = N('ShaderNodeBackground')
    w.links.new(col, bg.inputs[0])
    bg.inputs[1].default_value = strength
    w.links.new(bg.outputs[0], out.inputs[0])
    return bg


def _node(t, k, **p):
    n = t.nodes.new(k)
    for a, v in p.items():
        setattr(n, a, v)
    return n


def _mul(t, a, b):
    n = _node(t, 'ShaderNodeMath', operation='MULTIPLY')
    t.links.new(a, n.inputs[0])
    t.links.new(b, n.inputs[1])
    return n.outputs[0]


# ------------------------------------------------------------------ materials. object colour: rgb = tint of the glow, alpha = its strength
def gem(name, body, glow, ior=1.54, rough=.05, trans=.82, veins=1.0, core=1.0, milk=0.0, edge=1.3, lines=1.0):
    """cut crystal: clear faces over a lit heart, fine inclusions, glow that falls off toward the point"""
    m = B.Mat(name)
    tc = m.n('ShaderNodeTexCoord')
    z = m.n('ShaderNodeSeparateXYZ', {0: tc.outputs['Generated']}).outputs[2]
    inc = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': .09, 'Detail': 6.0, 'Roughness': .62, 'Distortion': 1.6}).outputs[0]
    v = m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', inc, .5)), 9.0))
    v = m.math('POWER', m.math('MAXIMUM', v, 0.0), 3.0)
    oi = m.n('ShaderNodeObjectInfo')
    root = m.math('POWER', m.math('SUBTRACT', 1.0, z), 3.2)
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .30}).outputs['Facing']
    e = m.math('ADD', m.math('MULTIPLY', root, 1.0 * core), m.math('MULTIPLY', v, .30 * veins))
    e = m.math('ADD', e, m.math('MULTIPLY', m.math('POWER', fr, 4.0), .22))
    e = m.math('MULTIPLY', e, oi.outputs['Alpha'])
    # light caught along the cut edges
    geo = m.n('ShaderNodeNewGeometry')
    bn = m.n('ShaderNodeBevel', {'Radius': edge}, samples=6).outputs[0]
    dt = m.n('ShaderNodeVectorMath', {0: bn, 1: geo.outputs['True Normal']}, operation='DOT_PRODUCT').outputs['Value']
    ed = m.math('MINIMUM', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, dt), 9.0), 1.0)
    e = m.math('ADD', e, m.math('MULTIPLY', m.math('POWER', m.math('MAXIMUM', ed, 0.0), 1.4), m.math('ADD', .55 * lines, m.math('MULTIPLY', oi.outputs['Alpha'], .8 * lines))))
    # every face takes its own tone, so the cut reads even when it is small
    face = m.n('ShaderNodeTexWhiteNoise', {'Vector': m.n('ShaderNodeVectorMath', {0: geo.outputs['True Normal'], 1: (7.0, 7.0, 7.0)}, operation='SNAP').outputs[0]}, noise_dimensions='3D').outputs[0]
    body = np.asarray(body)
    k = m.math('ADD', m.math('MULTIPLY', z, .45), m.math('MULTIPLY', face, .55))
    col = m.ramp(k, [(.05, body * .10), (.45, body * .55), (.72, body), (.98, body * .5 + .5 * np.asarray(glow) + .12)])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'IOR': ior, 'Transmission Weight': trans, 'Coat Weight': 1.0, 'Coat Roughness': .015,
                                         'Emission Color': glow, 'Emission Strength': e})
    if milk:
        b.inputs['Subsurface Weight'].default_value = milk
    return m.surface(b.outputs[0])


def steel(name, base, rough=.28, worn=.5, metal=1.0, scale=.12, glow=None, bump=.25):
    m = B.Mat(name)
    tc = m.n('ShaderNodeTexCoord')
    n = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': scale, 'Detail': 8.0, 'Roughness': .7}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': scale * 6, 'Detail': 4.0}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 7.0)
    base = np.asarray(base)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), edge), [(.25, base * (1 - worn * .75)), (.55, base), (.95, np.minimum(base * 2.2 + .12, 1))])
    r = m.math('ADD', rough, m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .5 * worn))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', n, m.math('MULTIPLY', f, .3)), 'Strength': bump, 'Distance': 1.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': metal, 'Roughness': r, 'Normal': bp.outputs[0]})
    if glow is not None:
        oi = m.n('ShaderNodeObjectInfo')
        b.inputs['Emission Color'].default_value = (*[float(c) for c in glow], 1)
        m.t.links.new(oi.outputs['Alpha'], b.inputs['Emission Strength'])
    return m.surface(b.outputs[0])


def light_mat(name, col):
    """pure light; strength = object colour alpha"""
    m = B.Mat(name)
    oi = m.n('ShaderNodeObjectInfo')
    return m.surface(m.n('ShaderNodeEmission', {'Color': col, 'Strength': oi.outputs['Alpha']}).outputs[0])


def stone(name, dark, mid, light, scale=.05, glow=None, bump=.9, strata=0.0):
    """broken rock: layered noise in colour and relief, pale worn edges, optional light in its cracks (object colour alpha)"""
    m = B.Mat(name)
    tc = m.n('ShaderNodeTexCoord')
    co = tc.outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale, 'Detail': 10.0, 'Roughness': .68, 'Distortion': .5}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 7, 'Detail': 6.0, 'Roughness': .7}).outputs[0]
    # cracks wander, thin out and stop: a bent cell pattern that only shows in patches
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 2.4, 'Detail': 5.0, 'Roughness': .65}).outputs[1], 1: (.9 / scale,) * 3}, operation='MULTIPLY').outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': scale * .85}, feature='DISTANCE_TO_EDGE').outputs[0]
    where = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * .9, 'Detail': 3.0}).outputs[0]
    where = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', where, .46), 9.0), 0.0), 1.0)
    crk = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', cr, 20.0), 1.0)), where)
    geo = m.n('ShaderNodeNewGeometry')
    edge = m.math('MULTIPLY', m.math('SUBTRACT', geo.outputs['Pointiness'], .5), 5.0)
    k = m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .75), m.math('MULTIPLY', f, .25)), edge)
    if strata:
        wv = m.n('ShaderNodeTexWave', {'Vector': co, 'Scale': scale * 1.2, 'Distortion': 5.0, 'Detail': 3.0}, bands_direction='Z').outputs[1]
        k = m.math('ADD', k, m.math('MULTIPLY', m.math('SUBTRACT', wv, .5), strata))
    col = m.ramp(k, [(.22, dark), (.55, mid), (.88, light)])
    hgt = m.math('SUBTRACT', m.math('ADD', n, m.math('MULTIPLY', f, .35)), m.math('MULTIPLY', crk, .30))
    bp = m.n('ShaderNodeBump', {'Height': hgt, 'Strength': bump, 'Distance': 3.0})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .82, 'Specular IOR Level': .35, 'Normal': bp.outputs[0]})
    if glow is not None:
        oi = m.n('ShaderNodeObjectInfo')
        b.inputs['Emission Color'].default_value = (*[float(c) for c in glow], 1)
        m.t.links.new(m.math('MULTIPLY', m.math('POWER', crk, 2.0), oi.outputs['Alpha']), b.inputs['Emission Strength'])
    return m.surface(b.outputs[0])


# ------------------------------------------------------------------ models
def obj(name, bm, mat, smooth=False, bevel=0.0, seg=2):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, seg, 'ANGLE', math.radians(28)
    return o


def crystal(name, ln, r, mat, seed=1, cut=.62, sides=6, foot=.6, bevel=.5, double=False):
    """a natural point along +z, its root at the origin"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    a0 = rnd.uniform(0, 6)
    rad = [r * rnd.uniform(.72, 1.12) for _ in range(sides)]
    ang = [a0 + (i + rnd.uniform(-.16, .16)) * math.tau / sides for i in range(sides)]
    ring = lambda z, k: [bm.verts.new((math.cos(a) * q * k, math.sin(a) * q * k, z(i) if callable(z) else z)) for i, (a, q) in enumerate(zip(ang, rad))]
    tilt, ph = rnd.uniform(.04, .16), rnd.uniform(0, 6)
    rows = [ring(0.0, foot), ring(ln * .20, .96), ring(lambda i: ln * (cut + tilt * math.cos(ang[i] - ph)), 1.0)]
    tip = bm.verts.new((r * rnd.uniform(-.25, .25), r * rnd.uniform(-.25, .25), ln))
    for a, b in zip(rows, rows[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    for i in range(sides):
        bm.faces.new((rows[-1][i], rows[-1][(i + 1) % sides], tip))
    if double:
        t2 = bm.verts.new((0, 0, -ln * .42))
        for i in range(sides):
            bm.faces.new((rows[0][(i + 1) % sides], rows[0][i], t2))
    else:
        bm.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, bevel=bevel)


def chip(name, s, mat, seed=1, flat=.4, bevel=.25):
    """a splinter: hull of a few random points"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    for _ in range(9):
        bm.verts.new((rnd.uniform(-1, 1) * s * .42, rnd.uniform(-1, 1) * s * flat * .42, rnd.uniform(-1, 1) * s))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    return obj(name, bm, mat, bevel=bevel)


def rock(name, s, mat, seed=1, squash=1.0, sub=3):
    """a broken lump: a sphere cut by random planes, then roughened"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    planes = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(.45, .85)) for _ in range(11)]
    for v in bm.verts:
        p = v.co.copy()
        for n, d in planes:
            q = p.dot(n)
            if q > d:
                p -= n * (q - d)
        p *= 1 + .10 * noise.noise(p * 2.3 + Vector((seed * 3.1, 0, 0)))
        v.co = Vector((p.x * s, p.y * s, p.z * s * squash))
    return obj(name, bm, mat)


def spire(name, h, r, mat, seed=1):
    """a crag along +z: a few split blades of rock fused at the root, all flat broken faces"""
    rnd = random.Random(seed)
    parts = [(0, 0, 1.0, 1.0)] + [(math.cos(a) * r * .52, math.sin(a) * r * .52, rnd.uniform(.45, .80), rnd.uniform(.55, .75)) for a in (rnd.uniform(0, 2) + i * math.tau / 4 for i in range(4))]
    bm = bmesh.new()
    for x, y, kh, kr in parts:
        b2 = bmesh.new()
        n = rnd.choice((5, 6, 7))
        a0, hh, rr = rnd.uniform(0, 6), h * kh, r * kr
        px, py = x * .5 + rnd.uniform(-.25, .25) * rr, y * .5 + rnd.uniform(-.25, .25) * rr
        for z, k in ((0, 1.0), (.22, .98), (.48, .72), (.74, .38), (.92, .13)):
            for i in range(n):
                a = a0 + (i + rnd.uniform(-.30, .30)) * math.tau / n
                q = rr * k * rnd.uniform(.78, 1.10)
                f = z
                b2.verts.new((x + (px - x) * f + math.cos(a) * q, y + (py - y) * f + math.sin(a) * q, hh * (z + rnd.uniform(-.06, .06) * (z > 0))))
        b2.verts.new((px, py, hh))
        bmesh.ops.convex_hull(b2, input=b2.verts)
        for v in [v for v in b2.verts if not v.link_faces]:
            b2.verts.remove(v)
        bmesh.ops.subdivide_edges(b2, edges=b2.edges, cuts=3, use_grid_fill=True)
        for v in b2.verts:                                                   # chipped: steps along the grain, never round
            c = v.co
            d = noise.noise(Vector((c.x * .10 + seed, c.y * .10, c.z * .035))) + .5 * noise.noise(Vector((c.x * .30, c.y * .30 + seed, c.z * .10)))
            v.co += Vector((c.x - x, c.y - y, 0)).normalized() * round(d * 5) / 5 * rr * .20 * (1 - .5 * c.z / hh)
        me = bpy.data.meshes.new('t')
        b2.to_mesh(me)
        b2.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return obj(name, bm, mat)


def plate(name, r, th, mat, seed=1, n=9):
    """a slab of floor: ragged outline, rough top and broken sides"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    ang = sorted((i + rnd.uniform(-.34, .34)) * math.tau / n for i in range(n))
    pts = [Vector((math.cos(a) * r * rnd.uniform(.72, 1.14), math.sin(a) * r * rnd.uniform(.72, 1.14), 0)) for a in ang]
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        for k in range(5):
            p = a.lerp(b, k / 5)
            p += Vector((-(b - a).y, (b - a).x, 0)).normalized() * noise.noise(p * .16 + Vector((seed, 0, 0))) * r * .08
            out.append(p)
    f = bm.faces.new([bm.verts.new(p) for p in out])
    if f.normal.z < 0:
        f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    vs = [v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in vs:
        v.co = Vector((v.co.x * .80 + rnd.uniform(-1, 1) * r * .05, v.co.y * .80 + rnd.uniform(-1, 1) * r * .05, -th * rnd.uniform(.75, 1.25)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, bevel=.7, seg=1)


# ------------------------------------------------------------------ placing: canvas x right / y down, depth toward the viewer
def put(o, x, y, depth=0.0, aim=None, roll=0.0, scale=1.0, glow=None, tint=None, show=True):
    """aim = direction of the model's +z in canvas space (x, y down, toward viewer)"""
    o.hide_render = not show or min(scale if hasattr(scale, '__len__') else (scale,)) <= 0
    if o.hide_render:
        return
    q = Vector((aim[0], -aim[2], -aim[1])).to_track_quat('Z', 'Y') if aim is not None else Matrix.Identity(3).to_quaternion()
    s = scale if hasattr(scale, '__len__') else (scale,) * 3
    o.matrix_world = Matrix.Translation((x, -depth, -y)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Diagonal((*s, 1))
    if glow is not None:
        c = tint if tint is not None else (1, 1, 1)
        o.color = (*[float(v) for v in c], float(glow))


def euler(o, loc, rot, scale=1.0, glow=None, show=True):
    """world space (ground scenes): x forward, y away, z up"""
    o.hide_render = not show or min(scale if hasattr(scale, '__len__') else (scale,)) <= 0
    if o.hide_render:
        return
    s = scale if hasattr(scale, '__len__') else (scale,) * 3
    from mathutils import Euler
    o.matrix_world = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
    if glow is not None:
        o.color = (1, 1, 1, float(glow))
