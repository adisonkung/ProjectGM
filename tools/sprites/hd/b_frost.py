"""Mirelle's winterglass: one snowflake of plate glass, six-fold to the last branch, that turns over a frozen mirror inside a crown of ice;
and the pieces it falls into."""
import math
import random

import bmesh
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_drum import picture
from b_ice import clear_ice
from kit import TAU, clamp, hexc, smooth

UP, ELEV = math.cos(B.ELEV), B.ELEV


# ------------------------------------------------------------------ the flake, 1 unit to the end of an arm, in the xz plane
def bars():
    """(from, to, half width there and there, half thickness, point at both ends) of every rod of glass"""
    out = []
    for i in range(6):
        a = TAU * i / 6 + math.pi / 2
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        out.append((u * 0, u * .90, .038, .024, .030))
        for f, ln, w in ((.40, .27, .024), (.58, .34, .022), (.755, .20, .018)):
            for s in (1, -1):
                b = u * .5 + v * s * math.sin(math.pi / 3)
                p = u * f
                out.append((p, p + b * ln, w, w * .62, .017))
                if f == .58:
                    for z, l2 in ((.50, .11), (.74, .075)):
                        for s2 in (1, -1):
                            n = np.array([-b[1], b[0]])
                            c = b * .5 + n * s2 * math.sin(math.pi / 3)
                            q = p + b * ln * z
                            out.append((q, q + c * l2, .012, .008, .010))
                elif f == .40:
                    q = p + b * ln * .62
                    n = np.array([-b[1], b[0]])
                    for s2 in (1, -1):
                        c = b * .5 + n * s2 * math.sin(math.pi / 3)
                        out.append((q, q + c * .065, .011, .008, .009))
        w = np.array([math.cos(a + TAU / 6), math.sin(a + TAU / 6)])
        for r, k, th in ((.31, .021, .017), (.135, .016, .014)):              # two hexagons round the middle
            out.append((u * r, w * r, k, k, th))
        m = (u + w) / 2
        m = m / np.linalg.norm(m)
        out.append((m * .13, m * .262, .013, .013, .012))
    return out


def rod(bm, p, q, w0, w1, th):
    p, q = Vector((p[0], 0, p[1])), Vector((q[0], 0, q[1]))
    d = (q - p).normalized()
    s, up = Vector((d.z, 0, -d.x)), Vector((0, 1, 0))
    A = [bm.verts.new(p + s * w0), bm.verts.new(p + up * th), bm.verts.new(p - s * w0), bm.verts.new(p - up * th)]
    C = [bm.verts.new(q + s * w1), bm.verts.new(q + up * th * .7), bm.verts.new(q - s * w1), bm.verts.new(q - up * th * .7)]
    e, b = bm.verts.new(q + d * w1 * 1.9), bm.verts.new(p - d * w0 * .9)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((A[i], A[j], C[j], C[i]))
        bm.faces.new((C[i], C[j], e))
        bm.faces.new((A[j], A[i], b))


def slab(bm, pts, th, inset=.82):
    """a cut plate: a polygon with a slope all round, on both faces"""
    c = sum((Vector((x, 0, z)) for x, z in pts), Vector()) / len(pts)
    P = [Vector((x, 0, z)) for x, z in pts]
    rim = [bm.verts.new(p) for p in P]
    n = len(P)
    for s in (-1, 1):
        top = [bm.verts.new(c + (p - c) * inset + Vector((0, s * th, 0))) for p in P]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rim[i], rim[j], top[j], top[i]))
        bm.faces.new(top)


def flake_mesh():
    bm = bmesh.new()
    for p, q, w0, w1, th in bars():
        rod(bm, p, q, w0 * 1.25, w1 * 1.3, th * 1.15)
    for i in range(6):
        a = TAU * i / 6 + math.pi / 2
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        w = u * .945
        slab(bm, [w - u * .13, w + v * .066, w + u * .055, w - v * .066], .030, .55)      # a stone at the end of each arm
        for f, r in ((.58, .066), (.40, .052)):
            slab(bm, [u * f + (u * math.cos(k * TAU / 6) + v * math.sin(k * TAU / 6)) * r for k in range(6)], .034, .62)
        k = math.radians(60)
        w2 = np.array([math.cos(a + k), math.sin(a + k)])
        slab(bm, [u * .15, u * .295, w2 * .295, w2 * .15], .006, .92)          # thin panes in the middle
    slab(bm, [(math.cos(k * TAU / 6 + math.pi / 2) * .125, math.sin(k * TAU / 6 + math.pi / 2) * .125) for k in range(6)], .036, .55)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def winterglass(name='winterglass'):
    """clear glass, blue in its thickness, light along every cut. The same in all six directions.
    object colour red = how far it has grown from the middle (1.2 = all of it), alpha = light"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    r = m.n('ShaderNodeVectorMath', {0: co}, operation='LENGTH').outputs['Value']
    oi = m.n('ShaderNodeObjectInfo')
    grown = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    geo = m.n('ShaderNodeNewGeometry')
    bn = m.n('ShaderNodeBevel', {'Radius': .9}, samples=6).outputs[0]
    dt = m.n('ShaderNodeVectorMath', {0: bn, 1: geo.outputs['True Normal']}, operation='DOT_PRODUCT').outputs['Value']
    ed = m.math('POWER', m.math('MAXIMUM', m.math('MINIMUM', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, dt), 9.0), 1.0), 0.0), 1.4)
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .30}).outputs['Facing']
    front = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', r, grown)), 14.0)), 0.0), 2.0)
    core = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', r, 3.2)), 0.0), 2.0)
    e = m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', m.math('ADD', m.math('MULTIPLY', ed, 2.2), m.math('MULTIPLY', core, 1.2)), m.math('MULTIPLY', m.math('POWER', fr, 3.0), .30)))
    e = m.math('ADD', e, m.math('MULTIPLY', front, 7.0))
    col = m.ramp(r, [(.0, hexc('eefaff')), (.30, hexc('9adcff')), (.70, hexc('63bdf6')), (1.0, hexc('b9ecff'))])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .035, 'IOR': 1.36, 'Transmission Weight': .72, 'Coat Weight': 1.0, 'Coat Roughness': .01, 'Emission Color': hexc('7fd2ff'), 'Emission Strength': e})
    mx = m.n('ShaderNodeMixShader', {0: m.math('LESS_THAN', r, grown)})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1])
    m.t.links.new(b.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def flake():
    return S.obj('flake', flake_mesh(), winterglass())


def shivers(cells):
    """the flake cut along the borders of `cells` [(middle, polygon)], x right and y down in units of its reach -> objects with their middle at the origin"""
    base = flake_mesh()
    mat = winterglass('shiver')
    out = []
    for i, (c, poly) in enumerate(cells):
        bm = base.copy()
        P = [Vector((p[0], 0, -p[1])) for p in poly]
        o = Vector((c[0], 0, -c[1]))
        for a, b in zip(P, P[1:] + P[:1]):
            d = b - a
            if d.length < 1e-6:
                continue
            n = Vector((d.z, 0, -d.x)).normalized()
            if n.dot(a - o) < 0:
                n = -n
            got = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=a, plane_no=n, clear_outer=True)
            cut = [e for e in got['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                bmesh.ops.holes_fill(bm, edges=cut, sides=0)
            if not bm.faces:
                break
        if not bm.faces:
            bm.free()
            out.append(None)
            continue
        for v in bm.verts:
            v.co -= o
        out.append(S.obj(f'sh{i}', bm, mat))
    base.free()
    return out


# ------------------------------------------------------------------ the ground
def mirror_floor(R):
    """ice, frozen black, the flower cut into it and full of light. 1 unit = its radius R"""
    import mirelleult as V
    m = B.Mat('mirror')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    uv = m.n('ShaderNodeMapping', {'Vector': co, 'Location': (.5, .5, 0), 'Scale': (.47, .47, 1)}).outputs[0]
    tx = m.n('ShaderNodeTexImage', {'Vector': uv}, extension='EXTEND')
    g = V.engraving(900, .94)
    tx.image = picture('flower', np.dstack([g, g, g]))
    g = m.n('ShaderNodeSeparateColor', {0: tx.outputs[0]}).outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 2.6, 'Detail': 8.0, 'Roughness': .62, 'Distortion': .8}).outputs[0]
    v = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 3.0, 'Detail': 4.0}).outputs[1], 1: (.35, .35, .35)}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': 3.4}, feature='DISTANCE_TO_EDGE').outputs[0]
    crack = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', v, 24.0), 1.0)), 2.0)
    r = m.n('ShaderNodeVectorMath', {0: co}, operation='LENGTH').outputs['Value']
    frost = m.math('MINIMUM', m.math('MAXIMUM', m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', n, .60), 2.4), m.math('MULTIPLY', m.math('POWER', r, 10.0), .75)), 0.0), 1.0)
    col = mix(m, frost, m.ramp(n, [(.3, hexc('020c20')), (.6, hexc('062650')), (.85, hexc('12508c'))]), hexc('8cc8ec'))
    col = mix(m, m.math('MAXIMUM', g, m.math('MULTIPLY', crack, .28)), col, hexc('e8f8ff'))
    oi = m.n('ShaderNodeObjectInfo')
    br = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]    # red: how broken it is
    e = m.math('MULTIPLY', oi.outputs['Alpha'], m.math('ADD', m.math('MULTIPLY', g, 1.7), m.math('MULTIPLY', crack, m.math('ADD', .05, m.math('MULTIPLY', br, 4.0)))))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('ADD', .06, m.math('MULTIPLY', frost, .40)), 'IOR': 1.6, 'Specular IOR Level': .9, 'Coat Weight': .6, 'Coat Roughness': .03,
                                         'Normal': m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('MULTIPLY', n, .2), g), 'Strength': .5, 'Distance': .02}).outputs[0], 'Emission Color': hexc('7fd2ff'), 'Emission Strength': e})
    rnd = random.Random(5)
    bm = bmesh.new()
    top, low = [], []
    for i in range(72):                                                       # a rim that broke as it froze
        a = i * TAU / 72
        k = 1 + .035 * math.cos(a * 6) + rnd.uniform(-.03, .03)
        top.append(bm.verts.new((math.cos(a) * k, math.sin(a) * k, 0)))
        low.append(bm.verts.new((math.cos(a) * k * .97, math.sin(a) * k * .97, -.03)))
    bm.faces.new(top)
    for i in range(72):
        j = (i + 1) % 72
        bm.faces.new((top[j], top[i], low[i], low[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj('mirror', bm, m.surface(b.outputs[0]))


class Crown:
    """teeth of ice round the rim: every tooth a tall one with two daughters"""

    def __init__(self, near, mat):
        import mirelleult as V
        self.T = []
        for a, k, h, w, lean, i in V.CROWN:
            if (math.sin(a) > 0) != near:
                continue
            for q, (dh, dw, dl) in enumerate(((1, 1, 0), (.60, .8, -.36), (.52, .74, .38), (.30, .6, .75), (.26, .6, -.70))):
                o = S.crystal(f'c{i}{q}', h * dh / UP, w * dw, mat, i * 5 + q, .55, 6, .8, .3)
                out = math.cos(a) * .42 + lean + dl
                p = Vector((math.cos(a) * V.RIM * k + (q - 1) * w * .35 * (q > 0), -math.sin(a) * V.RIM * k + (2 * (q % 2) - 1) * w * .3 * (q > 0), -2))
                self.T.append((o, p, Vector((math.sin(out), -.16 * math.sin(a), math.cos(out))), i, a))

    def pose(self, grow, glow, gone=0.0):
        for o, p, d, i, a in self.T:
            g = grow(i, a) * (1 - smooth(clamp(gone * 1.6 - .6 * ((i * 5) % 9) / 9)))
            o.hide_render = g <= .02
            if g > .02:
                o.matrix_world = Matrix.Translation(p) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((.4 + .6 * g, .4 + .6 * g, g, 1))
                o.color = (1, 1, 1, glow)


def cold_light():
    S.sky(hexc('c4e8ff') * .42, hexc('0e3a7c') * .42, hexc('010814'), 1.0, ((-2.3, .45, .16, .8, (9.5, 10, 11)), (-.75, .3, .10, .7, (2.6, 4.4, 7)), (.55, .8, .3, .3, (3.4, 4.6, 5.4)), (2.4, .7, .10, .5, (4, 5, 6)), (-1.5, -.35, .5, .10, (.8, 1.6, 2.8))))
    B.light('SUN', (-70, -60, 90), hexc('f6fcff'), 3.0)
    B.light('SUN', (80, 60, 40), hexc('8accff'), 2.0)


def standing(R, rot, u, dx=0.0):
    """the flake over the field, square to our eye but for a slow sway"""
    import mirelleult as V
    y = V.MID + 3 * math.sin(TAU * u)
    return Matrix.Translation((dx, 0, -y / UP)) @ Matrix.Rotation(-ELEV, 4, 'X') @ Matrix.Rotation(.36 * math.sin(TAU * u), 4, 'Z') @ Matrix.Rotation(rot, 4, 'Y') @ Matrix.Scale(R, 4)


def far(job):
    """all that stands behind her: mirror, the far half of the crown, the flake (whole, or in pieces)"""
    def f(quick):
        import mirelleult as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=20, bounces=6, px=1.25)
        cold_light()
        lamp = B.light('POINT', (0, -30, 100), hexc('a8e2ff'), 0, 16)
        crown = Crown(False, clear_ice())
        floor = mirror_floor(V.RIM)
        fl = flake()
        P = [q for q in zip(shivers([(m, p) for m, p, *_ in V.BITS]), V.BITS) if q[0]] if job == 'shatter' else []

        def update(t):
            q = V.state(job, t)
            crown.pose(q['grow'], .35 * q['e'], q['gone'])
            floor.hide_render = q['floor'] <= .02
            floor.matrix_world = Matrix.Scale(V.RIM * max(q['floor'], .02), 4)
            floor.color = (q['crack'], 1, 1, .45 * q['e'])
            fl.hide_render = q['grown'] <= .02 or job == 'shatter'
            fl.matrix_world = standing(V.RAD, q['rot'], q['u'])
            fl.color = (q['grown'], 1, 1, .40 * q['e'])
            for o, b in P:
                shiver(o, b, t, V, False, q)
            lamp.data.energy = 4e4 * q['e'] + 5e5 * q['burst']
        ts, im = S.run(V.JOBS[f'mirelle-ult-{job}']['ts'], update, quick)
        return ts, px, im
    return f


def shiver(o, bit, t, V, near, q):
    """one piece: it hangs where it was until the flake lets go, then it falls and lies"""
    x, y, dep, s, spin, ax = V.fall(bit, t)
    o.hide_render = s <= .02 or (bit[5] > 0) != near
    if o.hide_render:
        return
    M = standing(V.RAD, V.TURN, V.END) @ Matrix.Translation((bit[0][0], 0, -bit[0][1]))
    p = M.translation + Vector((x, -dep, -(y - .34 * dep) / UP))
    p.z = max(p.z, 3)
    o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(spin * 1.3, 4, Vector(ax)) @ M.to_3x3().normalized().to_4x4() @ Matrix.Scale(V.RAD * s * (1 - .035 * q['crack']), 4)
    o.color = (9, 1, 1, .45 * q['e'] + 1.0 * q['burst'])


def near_side(job):
    """what stands before her: the near teeth, and the pieces that fall this way"""
    def f(quick):
        import mirelleult as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=20, bounces=6, px=1.25)
        cold_light()
        crown = Crown(True, clear_ice())
        P = [q for q in zip(shivers([(m, p) for m, p, *_ in V.BITS]), V.BITS) if q[0]] if job == 'shatter' else []

        def update(t):
            q = V.state(job, t)
            crown.pose(q['grow'], .35 * q['e'], q['gone'])
            for o, b in P:
                shiver(o, b, t, V, True, q)
        ts, im = S.run([0] if job == 'hold' else V.JOBS[f'mirelle-ult-{job}']['ts'], update, quick and job != 'hold')
        return ts, px, im
    return f


def small(quick):
    """the one that turns over her hand, 38 to the end of an arm"""
    import mirelleult as V
    px = S.scene(*V.HAND, quick, samples=24, bounces=6, px=2)
    cold_light()
    B.light('POINT', (10, -60, 20), hexc('a8e2ff'), 5e4, 10)
    fl = flake()

    def update(t):
        fl.matrix_world = Matrix.Rotation(.5 * math.sin(t * 3.4), 4, 'Z') @ Matrix.Rotation(-t * 1.3, 4, 'Y') @ Matrix.Scale(38, 4)
        fl.color = (9, 1, 1, .5 + .4 * t)
    ts, im = S.run(V.JOBS['mirelle-ult-gather']['ts'], update, quick)
    return ts, px, im


SCENES = {f'mirelle-{j}-{k}': f(j) for j in ('rise', 'hold', 'shatter') for k, f in (('far', far), ('near', near_side))} | {'mirelle-small': small}
