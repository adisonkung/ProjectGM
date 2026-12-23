"""The city Garrick guards: a gatehouse under slate roofs, walls with their towers, two stone knights before the gate, the garrison's dead on the walls."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix

import colossus
import solid as B
import studio as S
from b_beasts import mix
from b_ground import hold_floor
from b_guard import CLOTH, EYE, GOLD, LEATHER, STEEL, cast, cloth, eyes, lion_mats, lion_shield
from kit import clamp, hexc, out3, smooth

UP = math.cos(B.ELEV)


# ------------------------------------------------------------------ what it is built of. every face carries its own measure (uv = units along and up)
def masonry(name, dark, mid, light, w=11.0, h=7.0, glow=None):
    """dressed blocks in courses, each its own shade, chipped at the edges, dark joints"""
    m = B.Mat(name)
    uv = m.n('ShaderNodeUVMap', uv_map='u').outputs[0]
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .16, 'Detail': 9.0, 'Roughness': .7}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .035, 'Detail': 4.0}).outputs[0]
    sp = m.n('ShaderNodeSeparateXYZ', {0: uv})
    wob = m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .9)
    v = m.math('DIVIDE', m.math('ADD', sp.outputs[1], wob), h)
    row = m.math('FLOOR', v)
    r1 = m.n('ShaderNodeTexWhiteNoise', {'W': row}, noise_dimensions='1D').outputs[0]
    u = m.math('ADD', m.math('DIVIDE', m.math('ADD', sp.outputs[0], wob), w), m.math('ADD', m.math('MULTIPLY', m.math('MODULO', m.math('ABSOLUTE', row), 2.0), .5), m.math('MULTIPLY', r1, .22)))
    edge = lambda q, s: m.math('MULTIPLY', m.math('SUBTRACT', .5, m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', q), .5))), s)
    d = m.math('MINIMUM', edge(u, w), edge(v, h))                              # distance to the nearest joint
    blk = m.math('MINIMUM', m.math('MAXIMUM', m.math('DIVIDE', m.math('SUBTRACT', d, .14), .8), 0.0), 1.0)
    rnd = m.n('ShaderNodeTexWhiteNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('FLOOR', u), 1: row, 2: 0.0}).outputs[0]}, noise_dimensions='3D').outputs[0]
    k = m.math('ADD', m.math('ADD', m.math('MULTIPLY', n, .42), m.math('MULTIPLY', rnd, .34)), m.math('MULTIPLY', f, .26))
    col = mix(m, blk, np.asarray(dark) * .50, m.ramp(k, [(.26, dark), (.52, mid), (.80, light)]))
    geo = m.n('ShaderNodeNewGeometry')
    bn = m.n('ShaderNodeBevel', {'Radius': .8}, samples=4).outputs[0]
    dt = m.n('ShaderNodeVectorMath', {0: bn, 1: geo.outputs['True Normal']}, operation='DOT_PRODUCT').outputs['Value']
    ed = m.math('MINIMUM', m.math('MULTIPLY', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, dt), 0.0), 7.0), 1.0)
    col = mix(m, m.math('MULTIPLY', ed, .55), col, np.asarray(light) * 1.25)
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('MULTIPLY', blk, 1.0), m.math('MULTIPLY', n, .55)), 'Strength': .85, 'Distance': 1.5})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .84, 'Specular IOR Level': .35, 'Normal': bp.outputs[0]})
    return m.surface(b.outputs[0])


def slates(name='slates', dark=hexc('0c1a3c'), mid=hexc('27488c'), light=hexc('6f9ae0'), joint=hexc('050a18')):
    """roof slates in rounded rows"""
    m = B.Mat(name)
    sp = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeUVMap', uv_map='u').outputs[0]})
    v = m.math('DIVIDE', sp.outputs[1], 5.0)
    row = m.math('FLOOR', v)
    u = m.math('ADD', m.math('DIVIDE', sp.outputs[0], 5.4), m.math('MULTIPLY', m.math('MODULO', m.math('ABSOLUTE', row), 2.0), .5))
    a = m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', u), .5)), 2.0)
    fv = m.math('FRACT', v)
    rnd = m.n('ShaderNodeTexWhiteNoise', {'Vector': m.n('ShaderNodeCombineXYZ', {0: m.math('FLOOR', u), 1: row, 2: 0.0}).outputs[0]}, noise_dimensions='3D').outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .10, 'Detail': 6.0}).outputs[0]
    k = m.math('ADD', m.math('MULTIPLY', rnd, .55), m.math('MULTIPLY', n, .45))
    gap = m.math('MAXIMUM', m.math('GREATER_THAN', a, .90), m.math('LESS_THAN', fv, .10))
    col = mix(m, gap, m.ramp(k, [(.22, dark), (.52, mid), (.84, light)]), joint)
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('SUBTRACT', 1.2, fv), m.math('MULTIPLY', gap, .5)), 'Strength': .9, 'Distance': 1.8})
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .34, 'Specular IOR Level': .7, 'Normal': bp.outputs[0]})
    return m.surface(b.outputs[0])


class Works:
    """collects walls: quads with their measure and material, one object at the end"""

    def __init__(self, mats):
        self.mats, self.v, self.f, self.uv, self.m = mats, [], [], [], []

    def quad(self, pts, uvs, mat):
        n = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(n, n + len(pts))))
        self.uv += uvs
        self.m.append(mat)

    def box(self, x, y, z, w, d, h, mat):
        """x, y = its middle, z = its foot"""
        x0, x1, y0, y1, z1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h
        q = lambda P, U: self.quad(P, U, mat)
        q([(x0, y0, z), (x1, y0, z), (x1, y0, z1), (x0, y0, z1)], [(x0, z), (x1, z), (x1, z1), (x0, z1)])
        q([(x1, y1, z), (x0, y1, z), (x0, y1, z1), (x1, y1, z1)], [(x1, z), (x0, z), (x0, z1), (x1, z1)])
        q([(x1, y0, z), (x1, y1, z), (x1, y1, z1), (x1, y0, z1)], [(y0, z), (y1, z), (y1, z1), (y0, z1)])
        q([(x0, y1, z), (x0, y0, z), (x0, y0, z1), (x0, y1, z1)], [(y1, z), (y0, z), (y0, z1), (y1, z1)])
        q([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        q([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], [(x0, y1), (x1, y1), (x1, y0), (x0, y0)])
        return self

    def drum(self, x, y, prof, mat, n=36):
        """prof = [(height, radius)] from the foot up; the measure runs round at the widest"""
        R = max(r for _, r in prof)
        s = 0
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            ln = math.hypot(z1 - z0, r1 - r0)
            for i in range(n):
                a, b = math.tau * i / n, math.tau * (i + 1) / n
                P = lambda q, r, z: (x + math.sin(q) * r, y - math.cos(q) * r, z)
                self.quad([P(a, r0, z0), P(b, r0, z0), P(b, r1, z1), P(a, r1, z1)], [(a * R, s), (b * R, s), (b * R, s + ln), (a * R, s + ln)], mat)
            s += ln
        z, r = prof[-1]
        if r > .5:
            self.quad([(x + math.sin(math.tau * i / n) * r, y - math.cos(math.tau * i / n) * r, z) for i in range(n)], [(math.sin(math.tau * i / n) * r, math.cos(math.tau * i / n) * r) for i in range(n)], mat)
        return self

    def slab(self, out, y0, y1, mat, side=None):
        """an outline (x, z), counter-clockwise from the front, given depth"""
        self.quad([(x, y0, z) for x, z in out], [(x, z) for x, z in out], mat)
        self.quad([(x, y1, z) for x, z in out[::-1]], [(x, z) for x, z in out[::-1]], mat)
        s = 0
        for a, b in zip(out, out[1:] + out[:1]):
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            self.quad([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])][::-1], [(y1, s), (y1, s + ln), (y0, s + ln), (y0, s)][::-1], mat if side is None else side)
            s += ln
        return self

    def ring(self, x, y, r, n, size, z, mat, ph=0.0):
        """n blocks standing in a ring"""
        w, d, h = size
        for i in range(n):
            a = math.tau * (i + ph) / n
            c, s = math.cos(a), math.sin(a)
            P = lambda u, v, zz: (x + s * (r + v) + c * u, y - c * (r + v) + s * u, zz)
            for q in ([(-1, 1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1)], [(1, -1, 0), (-1, -1, 0), (-1, -1, 1), (1, -1, 1)], [(1, 1, 0), (1, -1, 0), (1, -1, 1), (1, 1, 1)], [(-1, -1, 0), (-1, 1, 0), (-1, 1, 1), (-1, -1, 1)], [(-1, 1, 1), (1, 1, 1), (1, -1, 1), (-1, -1, 1)], [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]):
                self.quad([P(u * w / 2, v * d / 2, z + k * h) for u, v, k in q], [(i * 31 + u * w / 2 + v * d / 2, z + k * h) for u, v, k in q], mat)
        return self

    def build(self, name, bevel=.5):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uv = me.uv_layers.new(name='u')
        uv.data.foreach_set('uv', np.array(self.uv, np.float32).ravel())
        for q in self.mats:
            me.materials.append(q)
        me.polygons.foreach_set('material_index', np.array(self.m, np.int32))
        me.update()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o


ROCK, DARK, SLATE, GILT, LAMP, IRON, VOID = range(7)


def merlons(w, x0, x1, n, y, d, z, h=10):
    """teeth with a sloped cap"""
    s = (x1 - x0) / (2 * n - 1)
    for i in range(n):
        x = x0 + s * (2 * i + .5)
        w.box(x, y, z, s, d, h, ROCK).box(x, y, z + h, s + 2, d + 2, 2.2, DARK)
        if s > 7:
            w.box(x, y - d / 2 - .1, z + 2.6, 1.5, .8, 5.6, VOID)


def loop_(w, x, y, z, h=15, lit=True):
    """an arrow loop in its frame"""
    w.box(x, y, z - 2.5, 8.4, 2.4, 2.5, DARK).box(x, y, z + h, 8.4, 2.4, 2.8, DARK)
    for s in (-1, 1):
        w.box(x + s * 3.1, y, z, 2.2, 2.4, h, DARK)
    w.box(x, y + .8, z, 4.0, 1.2, h, LAMP if lit else VOID)


def tower(w, x, y, r, h, roof):
    w.drum(x, y, [(0, r + 7), (5, r + 7), (6, r + 5.5), (17, r + 2.5), (18, r + .5), (h - 30, r - 1.5)], ROCK)
    for z in (h * .36, h * .66):
        w.drum(x, y, [(z, r - .5), (z + 1, r + 1.8), (z + 3.4, r + 1.8), (z + 4.4, r - .5)], DARK)
    n = 18
    for k, (z, out, hh) in enumerate(((h - 30, 0, 5), (h - 25, 2.6, 5), (h - 20, 5.2, 5))):   # corbels, stepping out
        w.ring(x, y, r + out / 2 - 1, n, (4.0, 5 + out, hh), z, DARK)
    w.drum(x, y, [(h - 30, r - 2), (h - 15, r - 2), (h - 15, r + 7), (h - 13, r + 8), (h - 3, r + 7.4), (h - 2.4, r + 8.6), (h, r + 8.6)], ROCK)
    w.ring(x, y, r + 5.6, 12, (r * .27, 5, 10), h, ROCK, .5).ring(x, y, r + 5.6, 12, (r * .27 + 1.8, 6.6, 2.2), h + 10, DARK, .5)
    loop_(w, x - 6, y - r + .6, h * .20, 16)
    loop_(w, x + 6, y - r + 1.0, h * .46, 14)
    if roof:
        z = h + 2
        w.drum(x, y, [(z - 4, r - 4), (z + 18, r - 4), (z + 18, r - 1), (z + 21, r)], ROCK)
        for a in (-38, 0, 38):                                                # lit windows under the eaves
            q = math.radians(a)
            w.box(x + math.sin(q) * (r - 3.8), y - math.cos(q) * (r - 3.8), z + 5, 5.0, 2.0, 9, LAMP).box(x + math.sin(q) * (r - 3.4), y - math.cos(q) * (r - 3.4), z + 14, 7.2, 2.4, 2, GILT)
        w.drum(x, y, [(z + 20, r + 1), (z + 21, r + 5.4), (z + 23, r + 5.4), (z + 23.6, r + 4)], GILT)
        P = [(z + 23 + roof * q, (r + 4.6) * ((1 - q) ** 1.12 * .93 + .07 * (1 - q) ** 6) + .4) for q in np.linspace(0, 1, 15)]
        w.drum(x, y, P, SLATE)
        t = z + 23 + roof
        w.drum(x, y, [(t - 7, 1.9), (t - 5, 2.8), (t - 3, 1.5), (t + 1, 1.1), (t + 3, 3.2), (t + 5.4, 3.2), (t + 7, 1.0), (t + 20, .3)], GILT, 14)
        # a gabled dormer on the slope that faces us
        d = y - (r + 4.6) * .60
        w.slab([(x - 6, z + 30), (x + 6, z + 30), (x + 6, z + 41), (x, z + 49), (x - 6, z + 41)], d - 6, d + 10, ROCK)
        for s in (-1, 1):
            a, b = (x, z + 51.5), (x + s * 8.4, z + 39.6)
            out = [a, b, (b[0], b[1] - 2.2), (a[0], a[1] - 2.4)]
            w.slab(out if s < 0 else out[::-1], d - 8, d + 12, SLATE)
        w.box(x, d - 6.3, z + 32, 4.6, 1, 9, LAMP)
    else:
        w.drum(x, y, [(h - 1, r - 6), (h + 3, r - 5), (h + 6, 9), (h + 8, 13), (h + 14, 15), (h + 14, 12), (h + 10, 9)], IRON)   # fire bowl


def curtain(w, s, x0, x1, y, low):
    """the long wall between two towers on one side; its walk lies behind the battlement"""
    a, b = sorted((s * x0, s * x1))
    m = (a + b) / 2
    w.box(m, y + 6, 0, b - a, 24, low - 4, ROCK)
    w.slab([(a, 0), (b, 0), (b, 12), (a, 12)], y - 10, y - 6, DARK).box(m, y - 7, 12, b - a, 3, 1.6, DARK)
    for i in range(3):                                                        # buttresses
        x = a + (b - a) * (i + .5) / 3 + (0 if i == 1 else 0)
        if i != 1:
            w.box(x, y - 9, 0, 13, 9, 46, ROCK).box(x, y - 8, 46, 14.6, 9, 2.6, DARK).box(x, y - 7.4, 48.6, 10, 5, 8, ROCK).box(x, y - 7.2, 56.6, 11.4, 6, 2.2, DARK)
    n = 13
    for i in range(n):
        x = a + (b - a) * (i + .5) / n
        w.box(x, y - 7.4, low - 17, 3.6, 4, 4, DARK).box(x, y - 8.6, low - 13, 3.6, 6.4, 4.4, DARK)
    w.box(m, y - 8.6, low - 8.8, b - a, 8, 8.8, ROCK).box(m, y - 9.2, low - 1.6, b - a, 9.4, 2.0, DARK)
    merlons(w, a + 2, b - 2, 7, y - 9, 6, low, 9)


ARCH = 29


def gatehouse(w, y):
    q = np.linspace(0, math.pi, 17)
    arch = [(math.cos(a) * ARCH, 50 + math.sin(a) * 30) for a in q]
    W = 50
    w.slab([(-W, 0), (-ARCH, 0)] + arch[::-1] + [(ARCH, 0), (W, 0), (W, 128), (-W, 128)], y - 12, y + 22, ROCK)
    w.box(0, y + 6, -.6, ARCH * 2, 34, .9, DARK)
    for ring_, (r0, r1, y0) in enumerate(((0, 8.6, y - 16), (9.4, 13.4, y - 14))):   # two orders of voussoirs
        n = 13 if ring_ == 0 else 19
        for i in range(n):
            a, b = math.pi * (i + .06) / n, math.pi * (i + .94) / n
            key = ring_ == 0 and i == n // 2
            R0, R1 = r0, r1 + (5 if key else 0)
            P = lambda t, r: (math.cos(t) * (ARCH + r), 50 + math.sin(t) * (30 + r))
            w.slab([P(b, R0), P(b, R1), P((a + b) / 2, R1 + .4), P(a, R1), P(a, R0)], y0 - (2 if key else 0), y - 10, DARK if (i + ring_) % 2 else ROCK)
    for s in (-1, 1):                                                         # jambs in long and short work
        for i in range(6):
            wd = 13 if i % 2 else 9
            w.box(s * (ARCH + wd / 2), y - 13, 8.3 * i, wd, 7, 7.9, DARK if i % 2 else ROCK)
        w.box(s * 45, y - 14, 0, 9, 9, 118, ROCK).box(s * 45, y - 14, 118, 11, 11, 3, DARK)
        w.box(s * 45, y - 15, 0, 12, 12, 10, DARK)
    for i in range(9):
        w.box(-44 + 11 * i, y - 15, 119, 4.4, 7, 6, DARK)
    w.box(0, y + 1, 124, W * 2 + 6, 36, 9, DARK)
    merlons(w, -W, W, 6, y - 14, 7, 133, 10)
    g = y + 5                                                                 # the hall over the gate, gable to us
    w.slab([(-31, 133), (31, 133), (31, 160), (0, 190), (-31, 160)], g, g + 22, ROCK)
    for s in (-1, 1):
        a, b = (0, 197), (s * 38, 159)
        out = [a, b, (b[0], b[1] - 4), (0, 191.5)]
        w.slab(out if s < 0 else out[::-1], g - 4, g + 26, SLATE)
        out = [(0, 199), (s * 40, 160.4), (s * 40, 157.6), (0, 195.6)]
        w.slab(out if s < 0 else out[::-1], g - 5.4, g - 3.6, GILT)
        w.box(s * 13, g - .6, 143, 6.4, 1.6, 13, LAMP).box(s * 13, g - 1, 156, 9, 2.4, 2.2, DARK).box(s * 13, g - 1, 140.6, 9, 2.4, 2.2, DARK)
    n = 20
    w.slab([(math.cos(a) * 7.4, 168 + math.sin(a) * 7.4) for a in (math.tau * i / n for i in range(n))], g - 1.6, g, GILT)
    w.slab([(math.cos(a) * 5.6, 168 + math.sin(a) * 5.6) for a in (math.tau * i / n for i in range(n))], g - 2.2, g - 1.4, LAMP)
    w.drum(0, g + 6, [(194, 2.0), (198, 1.4), (200, 3.4), (203, 3.4), (205, 1.0), (218, .3)], GILT, 14)


def portcullis(w):
    for i in range(7):
        x = (i - 3) * 8.6
        w.box(x, 0, 5, 3.0, 3.0, 84, IRON).slab([(x - 2.4, 5.5), (x, -3), (x + 2.4, 5.5)], -1.6, 1.6, IRON)
    for z in (15, 30, 45, 60, 75):
        w.box(0, -1.6, z, 60, 2.0, 3.0, IRON)
        for i in range(7):
            w.box((i - 3) * 8.6, -3.0, z + .5, 2.0, 1.2, 2.0, GILT)


# ------------------------------------------------------------------ cloth, crest, people
def banner_image():
    """azure, a lion's face in gold; 240 x 560"""
    import cv2
    W, H = 240, 560
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    n = np.random.default_rng(3).random((H // 3 + 1, W // 3 + 1)).astype(np.float32)
    weave = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
    col = hexc('0b2f86') * (.75 + .5 * weave[..., None]) * (1.15 - .35 * (y / H)[..., None])
    d = np.minimum(np.minimum(x, W - x), y)
    au = ((d > 9) & (d < 17)) | ((d > 22) & (d < 25))
    cx, cy = W / 2, H * .40
    r, th = np.hypot(x - cx, (y - cy) * .92), np.arctan2(x - cx, -(y - cy))
    for k, (cnt, r0, r1, ph) in enumerate(((13, 44, 86, 0), (13, 36, 66, .5))):
        w = np.abs(np.mod(th / math.tau * cnt + ph, 1) - .5) * 2
        au = (au & (r > r1 + 3)) | ((r < r1 - (r1 - r0) * w ** 1.3) & ((r > r0 * .86) | (k == 1)))
    face = ((x - cx) / 27) ** 2 + ((y - cy - 2) / 33) ** 2 < 1
    au |= face
    for s in (-1, 1):
        au &= ~((((x - cx - s * 12) / 6.4) ** 2 + ((y - cy + 5) / 3.4) ** 2) < 1)
        au &= ~((np.abs(x - cx - s * 7) < 1.6) & (y > cy + 3) & (y < cy + 17))
    au &= ~((((x - cx) / 10) ** 2 + ((y - cy - 22) / 4.2) ** 2) < 1)
    for s in (-1, 1):                                                         # two swords crossed under it
        u, v = (x - cx) * .60 + s * (y - H * .70) * .80, -s * (x - cx) * .80 + (y - H * .70) * .60
        au |= (np.abs(v) < 3) & (np.abs(u) < 62) | (np.abs(u - s * 34) < 2.6) & (np.abs(v) < 13)
    col = np.where(au[..., None], hexc('f2b24a') * (.8 + .4 * weave[..., None]), col)
    im = bpy.data.images.new('banner', W, H, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = col[::-1]
    im.pixels.foreach_set(px.ravel())
    return im


class Banner:
    """hangs from a bar, runs out of its roll; w = half width"""

    def __init__(self, name, w, h, mat, bar):
        self.w, self.h = w, h
        nu, nv = 13, 40
        self.U, self.V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]
        self.o = B.mesh(name, np.stack([self.U, self.U * 0, self.V], -1).reshape(-1, 3), F, mat, True)
        uv = self.o.data.uv_layers.new(name='u')
        ix = np.empty(len(self.o.data.loops), np.int32)
        self.o.data.loops.foreach_get('vertex_index', ix)
        uv.data.foreach_set('uv', np.stack([(self.U.ravel()[ix] + 1) / 2, 1 - self.V.ravel()[ix]], 1).astype(np.float32).ravel())
        self.roll = Works([mat] * 7)
        self.bar = Works(bar).box(0, 0, -1.4, w * 2 + 5, 2.4, 2.8, 0).build(name + 'bar')
        self.ball = [S.rock(name + f'b{s}', 2.4, bar[0], 3, 1, 2) for s in (-1, 1)]

    def pose(self, x, y, z, u, t, show=True):
        U, V = self.U, self.V
        self.o.hide_render = not show or u <= .01
        for q in (self.bar, *self.ball):
            q.hide_render = not show
        if not show:
            return
        L = np.minimum(V, u)
        tail = (1 - np.abs(U)) * 7 * np.clip((V - .8) / .2, 0, 1) * (u > .98)
        X = U * self.w * (1 - .05 * np.sin(math.pi * L)) + 1.3 * np.sin(L * 5 - t * 6 + x) * L
        Y = -1.6 - 1.7 * np.sin(U * 4.2 + L * 3 - t * 4.4 + x) * L ** .6 - 1.0 * np.sin(L * 9 - t * 7 + x * .3) * L
        ex = V - L                                                            # what is still rolled up
        a = ex * 40
        r = 3.2 * np.sqrt(np.clip(1 - u, 0, 1)) + .2
        roll = ex > 1e-6
        Z = -L * self.h + tail * 0 - (1 - np.abs(U)) * 0
        Z = Z + (np.abs(U) * -6 + 6) * np.clip((V - .86) / .14, 0, 1) * 1.0
        Y = np.where(roll, Y - r + np.cos(a) * r, Y)
        Z = np.where(roll, -u * self.h - np.sin(a) * r, Z)
        self.o.data.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel())
        self.o.data.update()
        self.o.matrix_world = Matrix.Translation((x, y, z))
        self.bar.matrix_world = Matrix.Translation((x, y, z))
        for q, s in zip(self.ball, (-1, 1)):
            q.matrix_world = Matrix.Translation((x + s * (self.w + 3.6), y, z))


def banner_mat():
    m = B.Mat('banner')
    tx = m.n('ShaderNodeTexImage', {'Vector': m.n('ShaderNodeUVMap', uv_map='u').outputs[0]}, extension='EXTEND')
    tx.image = banner_image()
    e = m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], .30)
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': tx.outputs[0], 'Roughness': .6, 'Sheen Weight': .5, 'Emission Color': tx.outputs[0], 'Emission Strength': e})
    return m.surface(b.outputs[0])


def spirit(name='spirit'):
    """a man of the garrison, long dead: light at his edges, his shape just dark enough to read. object colour alpha = how much of him is there"""
    m = B.Mat(name)
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .42}).outputs['Facing']
    k = m.math('POWER', fr, 1.5)
    z = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    oi = m.n('ShaderNodeObjectInfo')
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('1d4fa6'), 'Roughness': .30, 'Metallic': .5, 'Emission Color': hexc('7cc0ff'), 'Emission Strength': m.math('ADD', .05, m.math('MULTIPLY', k, m.math('ADD', 1.5, m.math('MULTIPLY', m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[1], 5.0))))})
    mx = m.n('ShaderNodeMixShader', {0: m.math('MULTIPLY', oi.outputs['Alpha'], m.math('MINIMUM', m.math('ADD', .74, m.math('MULTIPLY', z, .5)), 1.0))})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1])
    m.t.links.new(b.outputs[0], mx.inputs[2])
    return m.surface(mx.outputs[0])


def night_room():
    S.sky(hexc('c4dcff') * .75, hexc('3a5590') * .55, hexc('060b18'), 1.0, ((-2.3, .5, .12, .6, (5.6, 6.0, 6.8)), (-.6, .3, .2, .5, (1.3, 2.2, 4.2)), (1.4, .7, .3, .3, (2, 2.2, 2.8))))
    B.light('SUN', (-70, -84, 96), hexc('fff2de'), 3.5)
    B.light('SUN', (90, -30, 40), hexc('6aa6ff'), 1.0)
    B.light('SUN', (60, 90, 70), hexc('8fc0ff'), 1.6)


def city(quick):
    import garrickult as V
    px = S.scene(*V.BOX, quick, tilt=True, samples=18, bounces=3, px=1.25)
    night_room()
    hold_floor()
    y = V.BACK
    au = S.steel('gilt', (.95, .56, .17), .24, .55, scale=.13, bump=.35)
    lamp = B.Mat('lamp')
    g = lamp.n('ShaderNodeObjectInfo').outputs['Alpha']
    lamp = lamp.surface(lamp.n('ShaderNodeEmission', {'Color': hexc('ffab45'), 'Strength': lamp.math('MULTIPLY', g, 1.0)}).outputs[0])
    void = B.Mat('void')
    void = void.surface(void.n('ShaderNodeBsdfDiffuse', {'Color': hexc('04070f')}).outputs[0])
    mats = [masonry('rock', hexc('3c4356'), hexc('76809a'), hexc('b9c2d6')), masonry('trim', hexc('262c3c'), hexc('4d566e'), hexc('8b95ae'), 9.0, 8.0), slates(), au, lamp, S.steel('bars', (.10, .11, .14), .36, .7, scale=.3, bump=.5), void]
    parts = []
    for faces, lag, mid in V.PARTS:
        w = Works(mats)
        for f in faces:
            {'curtain': curtain, 'tower': tower, 'gatehouse': gatehouse}[f[0]](w, *f[1:])
        parts.append((w.build(f'part{mid}'), lag, mid))
    w = Works(mats)
    portcullis(w)
    bars = w.build('bars')
    from b_hearth import carry
    crest = lion_shield('crest', lion_mats(), 2)
    setcrest = carry(crest)
    stone = S.steel('statue', (.36, .40, .48), .42, .75, scale=.10, bump=.6)
    kn = cast('knight', colossus.knight(), .9, (-62, -52, -6), (62, 40, 204), {0: stone, STEEL: stone, GOLD: au, CLOTH: cloth('mantle', hexc('0a1430'), hexc('2c4a92'), hexc('8fb8ff')), EYE: eyes('keyes', hexc('9ad8ff'), .3), LEATHER: S.steel('shaft', (.10, .08, .08), .5, .5)})
    k2 = bpy.data.objects.new('knight2', kn.data)
    bpy.context.collection.objects.link(k2)
    sp = spirit()
    so = cast('soldier', colossus.soldier(), .9, (-24, -30, -8), (36, 22, 160), {0: sp})
    men = [(so if i == 0 else bpy.data.objects.new(f'man{i}', so.data), q) for i, q in enumerate(V.MEN)]
    for o, _ in men[1:]:
        bpy.context.collection.objects.link(o)
    bm = banner_mat()
    flags = [(Banner(f'flag{i}', q[5], q[3], bm, [au]), q) for i, q in enumerate(V.FLAGS)]
    pen = []
    for i, (x, z) in enumerate(V.PENNANTS):                                   # pennants on the roofs
        nu = 18
        P = [(0, 0, 0)] * (nu * 2)
        o = B.mesh(f'pen{i}', P, [(j * 2, j * 2 + 2, j * 2 + 3, j * 2 + 1) for j in range(nu - 1)], cloth(f'pn{i}', hexc('12348c'), hexc('2f6ae6'), hexc('9cc8ff')), True)
        pen.append((o, x, z, nu))
    r = random.Random(5)
    rubble = []
    broken = S.stone('broken', hexc('12151f'), hexc('3b4256'), hexc('727c94'), .12)
    for i in range(64):
        x = r.uniform(-255, 255)
        near = y - (28 if abs(x) < 50 else 40 if 48 < abs(x) < 116 else 20 if abs(x) < 208 else 30)
        rubble.append((S.rock(f'ru{i}', r.uniform(1.6, 5.6), broken, i, r.uniform(.6, .9), 2), x, near - r.uniform(-2, 9), r.uniform(0, 6)))
    fire = [B.light('POINT', (s * 232, y - 6, 140), hexc('5aa4ff'), 0, 12) for s in (-1, 1)]
    hz = B.Mat('haze')                                                       # what burns behind the gate
    up = hz.n('ShaderNodeSeparateXYZ', {0: hz.n('ShaderNodeTexCoord').outputs['Generated']}).outputs
    fall = hz.math('MULTIPLY', hz.math('POWER', hz.math('SUBTRACT', 1.0, up[2]), 1.6), hz.math('SUBTRACT', 1.0, hz.math('MULTIPLY', hz.math('ABSOLUTE', hz.math('SUBTRACT', up[0], .5)), 1.3)))
    hz = hz.surface(hz.n('ShaderNodeEmission', {'Color': hexc('2f7dff'), 'Strength': hz.math('MULTIPLY', fall, hz.n('ShaderNodeObjectInfo').outputs['Alpha'])}).outputs[0])
    haze = B.mesh('haze', [(-34, y + 20, 0), (34, y + 20, 0), (34, y + 20, 88), (-34, y + 20, 88)], [(0, 1, 2, 3)], hz)
    inside = B.light('POINT', (0, y + 10, 30), hexc('4a98ff'), 0, 16)
    burst = B.light('POINT', (0, y - 60, 16), hexc('5aa8ff'), 0, 26)

    def update(t):
        s = V.state(t)
        sh = {}
        for o, lag, mid in parts:
            dx, down = V.sink(t, lag)
            o.matrix_world = Matrix.Translation((dx, 0, -down))
            o.color = (1, 1, 1, .35 + 1.7 * s['lamps'])
            o.hide_render = down > 236
            sh[mid] = dx, down
        dx, down = sh[0]
        bars.matrix_world = Matrix.Translation((dx, y - 2, -down + (1 - s['drop']) * 62))
        q = s['bright']
        setcrest(Matrix.Translation((dx, y - 21, 86 - down)) @ Matrix.Rotation(math.radians(8), 4, 'X') @ Matrix.Scale(48 / 470, 4))
        for o in crest:
            o.color = (1, .2 + .8 * q, 1, .15 + 2.0 * q)
            o.hide_render = down > 200
        for o, sd in ((kn, 1), (k2, -1)):
            d2 = V.sink(t, V.KLAG)
            o.matrix_world = Matrix.Translation((sd * V.KX + d2[0], y - 46, -d2[1])) @ Matrix.Diagonal((sd * .72, .72, .72, 1)) @ Matrix.Rotation(math.radians(-8), 4, 'Z')
            o.color = (1, s['wake'], 1, .02)
            o.hide_render = d2[1] > 160
        for o, (x, b, sd) in men:
            a = smooth(clamp((t - b) / .10))
            k = math.exp(-((t - b - .05) / .06) ** 2)
            dn = sh[sd * 160][1]
            o.hide_render = a <= .01
            o.matrix_world = Matrix.Translation((x, y + 4, V.LOW - 6 - dn + 8 * (1 - a) - 8)) @ Matrix.Diagonal((sd * .46, .46, .46, 1))
            o.color = (1, k, 1, a)
        for f, (x, z, part, h, b, _) in flags:
            ddx, dn = sh[part]
            f.pose(x + ddx, y - 12.4, z - dn, out3(clamp((t - b) / .18)), t, dn < z)
            f.o.color = (1, 1, 1, .15 + 1.3 * q)
        for o, x, z, nu in pen:
            ddx, dn = sh[82 if x > 0 else -82]
            u = np.linspace(0, 1, nu)
            zz = 2.6 * np.sin(u * 6 - t * 13 + x) * u
            yy = 3.6 * np.sin(u * 5 - t * 12) * u
            wd = 5.4 * (1 - u)
            P = np.stack([np.repeat(u * 27, 2), np.repeat(yy, 2), np.stack([zz + wd, zz - wd], 1).ravel()], 1)
            o.data.vertices.foreach_set('co', P.astype(np.float32).ravel())
            o.data.update()
            o.matrix_world = Matrix.Translation((x + ddx, y, z - dn))
        for o, x, yy, a in rubble:
            d3 = V.sink(t, .02 + .13 * min(1, abs(x) / 220))
            o.matrix_world = Matrix.Translation((x, yy, .6 - min(12, d3[1]))) @ Matrix.Rotation(a, 4, 'Z')
        for o in fire:
            o.location.z = 142 - sh[232][1]
            o.data.energy = 6e4 * s['fire']
        haze.matrix_world = Matrix.Translation((dx, 0, -down))
        haze.color = (1, 1, 1, .9 + 3.0 * q)
        inside.location.z = 34
        inside.data.energy = 5e4 * (.5 + 1.6 * q) * clamp(1 - down / 120)
        burst.data.energy = 5.5e5 * q
    ts, im = S.run(V.JOBS['garrick-ult-gate']['ts'], update, quick)
    return ts, px, im


SCENES = {'garrick-city': city}
