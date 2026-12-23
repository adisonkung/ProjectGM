"""Elira's chapel: ribs of moulded gold on small pedestals, a dome of stained glass between them, the lantern where they meet and the star
over it. Everything stands still, so each part is one picture; elirault.py lets it grow, shine and go, with the help of a map of heights."""
import math

import bpy
import cv2
import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_ground import turned
from b_wyrm import canvas, cut
from kit import TAU, hexc, sstep

DEEP = .40 / .34                                                             # the ground of the board lies a little flatter than the field she covers
UP = 1 / math.cos(B.ELEV)


def at(a, h, k=1.0):
    """a point of the dome: direction, height 0..1, k = how far out"""
    import elirault as V
    r = V.R * V.prof(h) * k
    return np.stack(np.broadcast_arrays(np.cos(a) * r, -np.sin(a) * r * DEEP, np.asarray(h) * V.H * UP), -1).astype(float)


def rod(name, P, rad, mat, res=5):
    o, put = tube(name, mat, len(P), res)
    put(canvas(P), np.broadcast_to(rad, len(P)))
    return o


# ------------------------------------------------------------------ the glass, painted flat: two bays side by side, from the ground to the crown
def paint(near=False, W=1536, H=1536):
    """colour, how much glass there is, and the leads"""
    import elirault as V
    r = np.random.default_rng(5)
    h = np.linspace(0, 1, H)[:, None]
    u = np.linspace(0, 2, W, endpoint=False)[None]
    bay = np.floor(u)
    wide = V.R * V.prof(h) * TAU / V.N                                        # px across a bay at this height
    rr = V.R * V.prof(h[:, 0])
    s = np.r_[0, np.cumsum(np.hypot(np.diff(rr), np.diff(h[:, 0]) * V.H * UP))][:, None]        # px up along the dome
    X, Y = (u - bay - .5) * wide, np.broadcast_to(s, (H, W))
    end = float(s[-1, 0])
    at_h = lambda q: float(np.interp(q, h[:, 0], s[:, 0]))
    hexs = lambda *c: np.array([hexc(q) for q in c])
    AZ, SKY, ROSE, SUN, CLEAR = hexs('0b3fd0', '1f7dff', '4a5cff', '0f9ae0'), hexs('6fc4ff', 'a8dcff', '8fb4ff'), hexs('f0457e', 'ff8ab0', 'c03aa0'), hexs('ffc24a', 'ffdc7a', 'ffa83c'), hexs('dff2ff', 'fff2d8', 'ffe2ea')
    col = np.zeros((H, W, 3), np.float32)
    lead = np.full((H, W), 99.0, np.float32)
    g = np.zeros((H, W), np.float32)
    hsh = lambda a, b=0, c=0: np.mod(np.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453, 1)

    def area(mask, pal, key, glass=1.0):
        i = np.minimum((key * len(pal)).astype(int), len(pal) - 1)
        tone = .72 + .5 * np.mod(key * 7.13, 1)
        c = pal[i] * tone[..., None]
        m = mask[..., None].astype(np.float32)
        col[:] = col * (1 - m) + c * m
        g[:] = np.where(mask, glass, g)

    def line(d, only=None):
        d = np.abs(d)
        lead[:] = np.minimum(lead, d if only is None else np.where(only, d, 99))
    # quarries: diamonds of nearly clear glass that take colour on the way up
    q = 21.0
    c1, c2 = (X + Y * .72) / q, (X - Y * .72) / q
    k1, k2 = np.floor(c1), np.floor(c2)
    key = hsh(k1, k2, bay)
    up = sstep(.40, .72, h)
    base = np.where((key > .84)[..., None], CLEAR[1], np.where((key < .07)[..., None], ROSE[1], CLEAR[0] * (1 - up[..., None]) + (SKY[0] * (1 - key[..., None]) + AZ[1] * key[..., None]) * up[..., None]))
    col[:] = base * (.8 + .4 * hsh(k1 + 3, k2))[..., None]
    g[:] = .45 + .55 * up
    d = np.minimum(np.abs(c1 - np.round(c1)), np.abs(c2 - np.round(c2))) * q * .81
    lead[:] = d
    # a rose in every bay
    cy, R0 = at_h(.715), 34.0
    dx, dy = X, Y - cy
    rho, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    inside = rho < R0
    n = 8
    pet = np.mod(th / TAU * n + .5, 1) - .5
    idx = np.mod(np.floor(th / TAU * n + .5), n)
    area(inside, AZ, hsh(idx, 4, bay))
    ring = np.abs(rho - R0 * .84) < R0 * .16
    beads = np.mod(np.floor(th / TAU * 24), 24)
    area(ring & inside, np.vstack([SKY[:1], AZ[1:2], SUN[1:2], AZ[:1]]), np.mod(beads, 4) / 4 + .1)
    line(np.mod(th / TAU * 24, 1) * rho * TAU / 24, ring & inside)
    e = np.sqrt(((rho - R0 * .43) / (R0 * .235)) ** 2 + (pet * TAU / n * rho / (R0 * .125)) ** 2)      # petals
    area((e < 1) & inside, ROSE, np.mod(idx * .37 + bay * .2, 1))
    line((e - 1) * R0 * .125, inside & (rho < R0 * .70))
    e2 = np.hypot(dx, dy) / (R0 * .17)
    area(e2 < 1, SUN, 0 * rho + .4)
    line((e2 - 1) * R0 * .17, inside)
    line(rho - R0 * .68, inside)
    line(rho - R0)
    # long petals run up to the crown from over the rose
    lo, hi = at_h(.845), end
    for j, off in enumerate((-.25, .25)):
        z = np.clip((Y - lo) / (hi - lo), 0, 1)
        hw = wide * .235 * np.clip(z / .16, 0, 1) ** .55
        dd = np.abs(X - off * wide) - hw
        m = (dd < 0) & (Y > lo)
        area(m, np.vstack([AZ[:2], AZ[2:3]]), hsh(j + 1.0 + 0 * X, 2, bay))
        line(dd, Y > lo)
        e3 = np.hypot((X - off * wide) * 1.0, (Y - lo - 20) * .8) / np.maximum(hw * .45, 1e-3)
        area(m & (e3 < 1) & (hw > 5), SUN, 0 * rho + .5)
        line((e3 - 1) * hw * .45, m & (hw > 5))
    # a border of small stones along the ribs
    edge = wide * .5 - np.abs(X)
    bw = 6.5
    b = (edge < bw) & (h > .50)
    st = np.floor(Y / 13)
    area(b, np.vstack([AZ[:1], SKY[:1], AZ[2:3], SUN[1:2]]), np.mod(st, 4) / 4 + .1)
    line(edge - bw, h > .50)
    line((np.mod(Y / 13, 1) - .5) * 13 - 6.5, b)
    ld = np.clip(1.15 - lead / 1.25, 0, 1)
    noise = cv2.GaussianBlur(r.random((H, W)).astype(np.float32), (0, 0), 14)
    noise = (noise - noise.min()) / np.ptp(noise)
    col *= (.72 + .56 * noise)[..., None]
    col = np.maximum(col * 1.30 - col.mean(-1, keepdims=True) * .30, 0)
    lo, hi = (.50, .70) if near else (.16, .40)                               # people stand behind the near side
    g = g * sstep(lo, hi, h)
    ld *= sstep(lo, hi, h) * (1 if near else .5)
    return col, g, ld.astype(np.float32)


def image(name, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    q = np.ones((h, w, 4), np.float32)
    q[..., :a.shape[2]] = a
    im.pixels.foreach_set(q.ravel())                                          # row 0 = the ground
    im.pack()
    return im


def stained(near):
    """object colour alpha = the light behind it"""
    col, g, ld = paint(near)
    m = B.Mat('stained')
    uv = m.n('ShaderNodeUVMap', uv_map='u').outputs[0]
    t1 = m.n('ShaderNodeTexImage', {'Vector': uv}, extension='REPEAT')
    t1.image = image('panes', col)
    t2 = m.n('ShaderNodeTexImage', {'Vector': uv}, extension='REPEAT')
    t2.image = image('leads', np.dstack([g, ld, ld]))
    q = m.n('ShaderNodeSeparateColor', {0: t2.outputs[0]})
    glass, lead = q.outputs[0], q.outputs[1]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .11, 'Detail': 4.0, 'Distortion': 1.2}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .45}).outputs['Facing']
    e = m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], m.math('ADD', .45, m.math('MULTIPLY', n, .9)))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', n, .5), lead), 'Strength': .5, 'Distance': 1.6})
    gl = m.n('ShaderNodeBsdfPrincipled', {'Base Color': t1.outputs[0], 'Roughness': .07, 'Specular IOR Level': .5, 'Coat Weight': .35, 'Coat Roughness': .02, 'Normal': bp.outputs[0], 'Emission Color': t1.outputs[0], 'Emission Strength': e})
    au = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('f0a83a'), 'Metallic': 1.0, 'Roughness': .28, 'Normal': bp.outputs[0], 'Emission Color': hexc('ffb040'), 'Emission Strength': .22})
    see = m.math('MINIMUM', m.math('MULTIPLY', glass, m.math('ADD', .66 if near else .42, m.math('MULTIPLY', fr, .5))), 1.0)
    a = m.n('ShaderNodeMixShader', {0: see})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], a.inputs[1])
    m.t.links.new(gl.outputs[0], a.inputs[2])
    b = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', lead, .85 if near else 1.0)})
    m.t.links.new(a.outputs[0], b.inputs[1])
    m.t.links.new(au.outputs[0], b.inputs[2])
    return m.surface(b.outputs[0])


def dome(near, mat):
    import elirault as V
    na, nh = 360, 90
    H, A = np.meshgrid(np.linspace(0, .985, nh), np.linspace(0, 1, na + 1), indexing='ij')
    P = at(A * TAU, H).reshape(-1, 3)
    w = na + 1
    F = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(nh - 1) for j in range(na)]
    o = B.mesh('dome', P, F, mat, True)
    uv = o.data.uv_layers.new(name='u')
    ix = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get('vertex_index', ix)
    uv.data.foreach_set('uv', np.stack([A.ravel()[ix] * V.N / 2, H.ravel()[ix]], 1).astype(np.float32).ravel())
    return o


def height():
    m = B.Mat('height')
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeNewGeometry').outputs['Position']}).outputs[2]
    import elirault as V
    return m.surface(m.n('ShaderNodeEmission', {'Color': m.n('ShaderNodeCombineXYZ', {0: m.math('DIVIDE', z, V.H * UP), 1: 0.0, 2: 0.0}).outputs[0], 'Strength': 1.0}).outputs[0])


def room_morning(k=1.0):
    S.sky(hexc('fff6e2') * .85, hexc('b08a4c') * .55, hexc('2a1808'), k, ((-2.2, .55, .18, .7, (8, 7.2, 5.6)), (-.9, .25, .14, .6, (3.4, 3.4, 3.0)), (1.4, .7, .3, .3, (1.6, 2.6, 3.6))))
    B.light('SUN', (-60, -70, 100), hexc('fff2da'), 3.4 * k)
    B.light('SUN', (80, 30, 20), hexc('9ccaff'), 1.3 * k)


def part(which, near):
    """which: 'glass', 'gold', and their heights 'glassmap', 'goldmap'"""
    def f(quick):
        import elirault as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=4 if 'map' in which else 56, bounces=4, px=1.6)
        room_morning(.45 if 'glass' in which else 1.0)
        B.light('POINT', (0, 0, V.H * .95), hexc('ffc868'), 3e5, 12)
        if 'gold' in which:
            gilt(V, near, height() if 'map' in which else S.steel('gilt', (1.0, .52, .13), .20, .40, scale=.12, bump=.25, glow=hexc('ffa52c')))
        else:
            dome(near, height() if 'map' in which else stained(near)).color = (1, 1, 1, .62)
        cut(near)
        ts, im = S.run([0], lambda t: None)
        return ts, px, im
    return f


def gilt(V, near, au):
    N = V.N
    done = []
    for i in range(N):
        a = TAU * i / N + 1e-4
        if (math.sin(a) > 0) != near:
            continue
        h = np.linspace(.03, .985, 80)
        k = .72 if near else 1.0
        t = np.array([-math.sin(a), -math.cos(a) * DEEP, 0])
        t /= np.linalg.norm(t)
        P = at(a, h, 1.004)
        taper = 1 - .45 * h
        done.append(rod(f'rib{i}', P, 2.5 * taper * k, au))
        for sd in (-1, 1):
            done.append(rod(f'rb{i}{sd}', P + t * sd * (3.0 * taper * k)[:, None] * 1.0, 1.05 * taper * k, au, 4))
        for j, q in enumerate((.30, .42, .54, .645, .75, .85, .93)):          # leaves of gold on the ribs
            if near and q < .5:
                continue
            p = at(a, q, 1.015)
            c = S.crystal(f'cr{i}{j}', 9.5 * (1 - .4 * q), 2.2, au, j, .42, 5, .5, .2)
            out = Vector((math.cos(a), -math.sin(a) * DEEP, .9)).normalized()
            c.matrix_world = Matrix.Translation(p) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            done.append(c)
        b = at(a, 0.0)                                                         # the pedestal it stands on
        q = turned(f'ped{i}', [(-1, 0), (-1, 9), (2, 9), (3.5, 7), (5, 7.6), (6.5, 5), (13, 4.2), (14.5, 6.2), (16, 6.6), (17, 5.2), (18.5, 3.2), (20, 0)], au, axis='Z', sides=20)
        q.matrix_world = Matrix.Translation(b) @ Matrix.Scale(.86 if near else 1, 4)
        done.append(q)
    lo, hi = (0, math.pi) if near else (math.pi, TAU)
    a = np.linspace(lo - .02, hi + .02, 170)
    bands = [(0.004, 3.0, 1.0), (.020, 1.5, 1.022)] + ([(.800, 1.7, 1.01), (.832, 1.0, 1.01)] if near else [(.112, 1.5, 1.0), (.655, 1.7, 1.0), (.69, 1.0, 1.0)])
    for j, (h, r, k) in enumerate(bands):
        done.append(rod(f'band{j}', at(a, h, k), r * (.85 if near else 1), au))
    if not near:                                                              # a small arcade along the foot of the far wall
        m = N * 3
        for i in range(m):
            a0, a1 = math.pi + math.pi * i / m * 1.0, math.pi + math.pi * (i + 1) / m
            mid = (a0 + a1) / 2
            for p0 in (a0, a1):
                q = np.linspace(0, 1, 14)
                w = p0 + (mid - p0) * np.sin(q * math.pi / 2)
                done.append(rod(f'arc{i}{p0 > mid}', at(w, .035 + .075 * (1 - np.cos(q * math.pi / 2)), 1.0), .95, au, 3))
    for h, r in ((.985, 3.4), (.945, 1.9)):                                    # the lantern: rings, small columns, a cap
        a = np.linspace(lo - .02, hi + .02, 90)
        done.append(rod(f'crown{h}', at(a, h, 1.0 if h < .98 else 1.6), r, au))
    for i in range(12):
        w = TAU * (i + .5) / 12
        if (math.sin(w) > 0) != near:
            continue
        p = at(w, .985, 1.6)
        c = turned(f'col{i}', [(0, 0), (0, 2.6), (1.5, 2.6), (2.5, 1.3), (13, 1.2), (14, 2.4), (16, 2.4), (16.5, 0)], au, axis='Z', sides=12)
        c.matrix_world = Matrix.Translation(p)
        t = S.crystal(f'tip{i}', 11, 1.9, au, i, .3, 6, .8, .1)
        t.matrix_world = Matrix.Translation(p + np.array([0, 0, 18]))
        done += [c, t]
    p = at(np.linspace(lo - .02, hi + .02, 90), .985, 1.6) + np.array([0, 0, 17])
    done.append(rod('cap', p, 2.2, au))
    for o in done:
        o.color = (1, 1, 1, .10)


def star(quick):
    """a star of cut gold, eight points, turning about its upright axis; time = 0..1 of a quarter turn. 40 px from its middle to the long point"""
    px = S.scene(110, 120, 55, 60, quick, samples=48, bounces=4, px=3)
    room_morning()
    B.light('SUN', (-30, -90, 40), hexc('fff0c8'), 3.0)
    au = S.steel('star', (1.0, .66, .22), .12, .25, scale=.3, bump=.1, glow=hexc('ffc04a'))
    V, F = [], []
    pts = []
    for i in range(16):
        a = TAU * i / 16
        r = 11.5 if i % 2 else (47 if i % 8 == 4 else 38 if i % 4 == 0 else 22)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    e = [(x, 0, z) for x, z in pts] + [(0, -9.5, 0), (0, 9.5, 0)]
    for i in range(16):
        j = (i + 1) % 16
        F += [(i, j, 16), (j, i, 17)]
    V = e
    a = B.mesh('s1', V, F, au)
    b = B.mesh('s2', [(x * .74, y * .8, z * .52) for x, y, z in V], F, au)      # a second one across it, so it is a star from every side
    for o in (a, b):
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments = .35, 2

    def update(k):
        for o, w in ((a, 0), (b, math.pi / 2)):
            o.matrix_world = Matrix.Rotation(k * math.pi + w, 4, 'Z')
            o.color = (1, 1, 1, 1.1)
    ts, im = S.run([i / 36 for i in range(36)], update, quick)
    return ts, px, im


SCENES = {f'elira-{w}-{k}': part(w, n) for w in ('glass', 'gold', 'glassmap', 'goldmap') for k, n in (('far', False), ('near', True))} | {'elira-star': star}
