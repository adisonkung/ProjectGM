"""Mordrienne's manor: black gables and leaning spires full of green fire, the iron before it, the serpent that slides round it, and the
ring of thorns behind her while she calls it."""
import math
import random

import numpy as np
from mathutils import Matrix

import sculpt
import solid as B
import studio as S
from b_arms import tube
from b_beasts import Head, mix
from b_city import DARK, GILT, IRON, LAMP, ROCK, SLATE, VOID, Works, masonry, slates
from b_ground import ball
from b_wyrm import Wyrm, bend, canvas, cut, face, unit
from kit import TAU, clamp, hexc, smooth


def room_hex(k=1.0):
    S.sky(hexc('cfe9e0') * .50 * k, hexc('24493d') * .34 * k, hexc('010604'), 1.0, ((-2.3, .5, .12, .7, (5.6 * k, 6.6 * k, 6.2 * k)), (-.75, .3, .10, .6, (1.4, 4.4, 2.8)), (1.35, .6, .3, .4, (1.0, 3.4, 2.0))))
    B.light('SUN', (-60, -70, 90), hexc('e9f6ff'), 3.0 * k)
    B.light('SUN', (80, 50, 20), hexc('22e08a'), 1.5 * k)


# ------------------------------------------------------------------ the house
def lancet(w, x, y, z, wd, h, lit=True, n=6):
    """a pointed window in a moulded frame"""
    def pts(a, hh, z0):
        up = [(x + a * math.cos(math.pi / 2 * i / n) ** .8, z0 + hh * (.55 + .45 * math.sin(math.pi / 2 * i / n))) for i in range(n + 1)]
        return [(x - a, z0), (x + a, z0)] + up + [(2 * x - q, r) for q, r in up[:-1][::-1]]
    a = wd / 2
    w.slab(pts(a + 2.2, h + 3.6, z - 1.4), y - 1.6, y + 1, DARK)
    w.slab(pts(a, h, z), y - 2.0, y + 1, LAMP if lit else VOID)
    if wd > 6:                                                                # mullion and a bar
        w.box(x, y - 2.3, z, 1.0, .8, h * .93, IRON).box(x, y - 2.3, z + h * .50, wd, .8, 1.0, IRON)
    w.box(x, y - 1.8, z - 3.2, wd + 6.4, 3.4, 2.0, DARK)


def crest(w, x, y0, y1, z):
    """iron thorns along a ridge"""
    n = max(2, int(abs(y1 - y0) / 6))
    for i in range(n + 1):
        w.drum(x, y0 + (y1 - y0) * i / n, [(z - 2, .9), (z + 6 + 3 * (i % 2), .1)], IRON, 5)


def gable(w, x, y0, y1, wd, h, roof):
    a = wd / 2
    w.slab([(x - a, 0), (x + a, 0), (x + a, h), (x, h + roof - 5), (x - a, h)], y0, y1, ROCK)
    w.box(x, (y0 + y1) / 2, 0, wd + 4, y1 - y0 + 5, 6, DARK)
    for s in (-1, 1):
        k = roof / a
        p, q = (x, h + roof), (x + s * (a + 6), h + roof - (a + 6) * k)
        out = [p, q, (q[0], q[1] - 4), (x, h + roof - 5)]
        w.slab(out if s < 0 else out[::-1], y0 - 4, y1 + 2, SLATE)
        out = [(x, h + roof + 2.5), (q[0] + s * 1.5, q[1] + 1), (q[0] + s * 1.5, q[1] - 3), (x, h + roof - 4)]
        w.slab(out if s < 0 else out[::-1], y0 - 5.4, y0 - 3.4, GILT)
        for i in range(1, 5):                                                 # crockets up the verge
            u = i / 5
            w.drum(x + s * (a + 6) * u, y0 - 4.6, [(h + roof - (a + 6) * u * k + 1, 1.6), (h + roof - (a + 6) * u * k + 6, .3)], GILT, 5)
    crest(w, x, y0, y1, h + roof)
    w.drum(x, y0 - 4.4, [(h + roof, 1.6), (h + roof + 5, 2.6), (h + roof + 7, .9), (h + roof + 20, .15)], IRON, 6)


def spire(w, x, y, r, h, roof, lit=(0, 1, 1)):
    n = 8
    w.drum(x, y, [(0, r + 4), (6, r + 4), (8, r + 1.5), (h * .5, r + .4), (h - 5, r - .6)], ROCK, n)
    for z in (h * .34, h * .64):
        w.drum(x, y, [(z, r - .4), (z + .6, r + 1.8), (z + 2.8, r + 1.8), (z + 3.4, r - .4)], DARK, n)
    w.ring(x, y, r + .8, n * 2, (2.2, 3, 5), h - 6, DARK)
    w.drum(x, y, [(h - 2, r - 1), (h, r + 4), (h + 4, r + 4), (h + 4.5, r + 2.6)], GILT, n)
    P = [(h + 4 + roof * q, (r + 4.4) * (1 - q) ** 1.10 + .3) for q in np.linspace(0, 1, 12)]
    w.drum(x, y, P, SLATE, n)
    for i in range(n):                                                        # hips of the roof
        a = TAU * i / n
        for q in (.12, .30, .48, .66):
            rr, z = (r + 4.4) * (1 - q) ** 1.10, h + 4 + roof * q
            w.drum(x + math.sin(a) * rr, y - math.cos(a) * rr, [(z, 1.2), (z + 5, .15)], GILT, 4)
    t = h + 4 + roof
    w.drum(x, y, [(t - 6, 1.6), (t - 4, 2.6), (t - 2, 1.2), (t + 2, .9), (t + 4, 2.4), (t + 6, .8), (t + 20, .12)], IRON, 7)
    for z, on in zip((.14, .42, .72), lit):
        lancet(w, x, y - (r + .4) * math.cos(math.pi / n) - .6, h * z, r * .52, h * .17, on, 5)
    for s in (-1, 1):                                                         # and round the corner
        q = math.radians(45 * s)
        c, d = x + math.sin(q) * (r - .2) * .95, y - math.cos(q) * (r - .2) * .95
        w.box(c, d, h * .74, 2.6, 2.6, h * .12, LAMP)
    for s in (-1, 1):                                                         # a lit dormer in the roof
        if r > 14 and s > 0:
            z, d = h + roof * .16, y - (r + 4) * .80
            w.slab([(x - 4, z), (x + 4, z), (x + 4, z + 8), (x, z + 15), (x - 4, z + 8)], d - 3, d + 8, ROCK)
            w.box(x, d - 3.2, z + 1.5, 3.6, .8, 7, LAMP)
            for e in (-1, 1):
                out = [(x, z + 17), (x + e * 6, z + 6.6), (x + e * 6, z + 4.6), (x, z + 14.6)]
                w.slab(out if e < 0 else out[::-1], d - 4.4, d + 9, SLATE)


def buttress(w, x, y, h):
    w.box(x, y, 0, 8, 14, h * .55, ROCK).box(x, y + 1, h * .55, 9.4, 13, 2.4, DARK).box(x, y + 2.5, h * .55 + 2, 7, 9, h * .45, ROCK)
    w.box(x, y + 2.5, h, 8.6, 10.6, 2.4, DARK)
    w.drum(x, y + 2.5, [(h + 2, 4.4), (h + 10, 3.4), (h + 11, 4.2), (h + 26, .3)], SLATE, 4)


def house():
    lamp = B.Mat('hexlamp')
    co = lamp.n('ShaderNodeTexCoord').outputs['Object']
    n = lamp.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .09, 'Detail': 4.0}).outputs[0]
    lamp = lamp.surface(lamp.n('ShaderNodeEmission', {'Color': lamp.ramp(n, [(.30, hexc('0c9a52')), (.52, hexc('2cff94')), (.72, hexc('caff9a'))]), 'Strength': lamp.math('MULTIPLY', lamp.n('ShaderNodeObjectInfo').outputs['Alpha'], lamp.math('ADD', .5, n))}).outputs[0])
    void = B.Mat('void')
    void = void.surface(void.n('ShaderNodeBsdfDiffuse', {'Color': hexc('010403')}).outputs[0])
    w = Works([masonry('rock', hexc('0c1413'), hexc('232f2d'), hexc('566864'), 9.0, 5.6), masonry('trim', hexc('121a1a'), hexc('394744'), hexc('7c8f88'), 8.0, 6.0),
               slates('roof', hexc('05090b'), hexc('0f1b1f'), hexc('2c4346'), hexc('010202')), S.steel('verdigris', hexc('6f8f7c'), .40, .7, .8, scale=.3, bump=.5), lamp, S.steel('iron', (.045, .055, .055), .36, .5, scale=.3, bump=.4), void])
    gable(w, -62, 8, 42, 44, 44, 38)
    gable(w, 62, 8, 42, 44, 44, 38)
    spire(w, -94, 18, 13, 70, 54)
    spire(w, 94, 18, 13, 60, 48, (1, 0, 1))
    spire(w, 0, 52, 12, 130, 58, (0, 0, 1))
    gable(w, 0, 0, 46, 66, 82, 66)
    spire(w, -40, 14, 15, 104, 72, (1, 1, 1))
    spire(w, 40, 14, 15, 118, 80, (1, 0, 1))
    for s in (-1, 1):
        buttress(w, s * 20, -5, 56)
        lancet(w, s * 62, 8, 14, 12, 30)
        lancet(w, s * 77, 8, 14, 5.5, 20)
        lancet(w, s * 47 + 0, 8, 14, 5.5, 20)
        w.drum(s * 76, 30, [(60, 3.4), (84, 3.0), (85, 4.4), (88, 4.4), (88, 2)], ROCK, 6)       # chimneys
    # the door under its porch
    w.box(0, -12, 0, 34, 18, 3, DARK).box(0, -9, 3, 28, 12, 3, DARK)
    lancet(w, 0, -1, 6, 17, 34)
    for s in (-1, 1):
        w.drum(s * 12.5, -8, [(6, 2.4), (8, 1.6), (32, 1.5), (34, 2.6), (36, 2.6)], DARK, 8)
    for s in (-1, 1):
        out = [(0, 60), (s * 18, 38), (s * 18, 34), (0, 54)]
        w.slab(out if s < 0 else out[::-1], -14, 0, SLATE)
        w.slab([(0, 62), (s * 19, 38.6), (s * 19, 35), (0, 57)] if s < 0 else [(0, 62), (s * 19, 38.6), (s * 19, 35), (0, 57)][::-1], -15.4, -13.6, GILT)
    w.drum(0, -14.4, [(60, 1.2), (74, .1)], IRON, 5)
    # the round window: two rings of stone, thorns outside
    for r0, r1, y0, mt in ((15.6, 18.4, -4.4, GILT), (18.4, 21.6, -3.0, DARK)):
        k = 28
        for i in range(k):
            a, b = TAU * i / k, TAU * (i + .92) / k
            P = lambda t, r: (math.cos(t) * r, 84 + math.sin(t) * r)
            w.slab([P(a, r0), P(a, r1), P(b, r1), P(b, r0)], y0, 1, mt)
    for i in range(12):
        a = TAU * (i + .5) / 12
        c, s = math.cos(a), math.sin(a)
        w.slab([(c * 21 - s * 1.8, 84 + s * 21 + c * 1.8), (c * 21 + s * 1.8, 84 + s * 21 - c * 1.8), (c * 27, 84 + s * 27)], -3.4, -1.4, GILT)
    w.slab([(math.cos(TAU * i / 24) * 16, 84 + math.sin(TAU * i / 24) * 16) for i in range(24)], -1.4, 0, VOID)
    V = np.array(w.v, float)                                                  # nothing here stands quite straight
    z = V[:, 2]
    V[:, 0] += 5.0 * np.sin(z / 62 + V[:, 0] / 46) * np.clip(z / 90, 0, 1) + np.clip(V[:, 0] / 40, -1, 1) * np.clip(z - 100, 0, None) ** 1.6 * .006
    w.v = [tuple(q) for q in V]
    return w.build('manor')


def manor(quick):
    import mordult as V
    px = S.scene(*V.BOX, quick, tilt=True, samples=48, bounces=4, px=1.6)
    room_hex(.72)
    y = V.DEPTH
    o = house()
    o.location = (0, y, 0)
    o.color = (1, 1, 1, 2.3)
    m = S.stone('rubble', hexc('060a09'), hexc('1c2725'), hexc('5a6b65'), .10, hexc('2dff96'), .9)
    r = random.Random(4)
    for i in range(70):
        x = r.uniform(-116, 116)
        q = S.rock(f'r{i}', r.uniform(1.8, 7), m, i, r.uniform(.5, .85), 2)
        q.location = (x, y + 4 - r.uniform(8, 24) * (1.0 if abs(x) > 22 else 1.9), 0)
        q.color = (1, 1, 1, 1.5)
    for x, yy, z, e in ((0, -26, 84, 1.0), (0, -34, 18, 1.2), (-62, -20, 28, .7), (62, -20, 28, .7), (-40, -16, 86, .5), (40, -16, 98, .5), (-94, -10, 50, .35), (94, -10, 44, .35)):
        B.light('POINT', (x, y + yy, z), hexc('35ff95'), 4.2e4 * e, 8)
    ts, im = S.run([0], lambda t: None)
    return ts, px, im


def fence(quick):
    """spears of iron in half a ring before the house, the gate open; time = how far they are out of the ground"""
    import mordult as V
    px = S.scene(*V.RAIL, quick, tilt=True, samples=32, bounces=4, px=1.6)
    room_hex(1.1)
    B.light('POINT', (0, 30, 40), hexc('35ff95'), 9e4, 20)
    w = Works([None] * 5 + [S.steel('iron', (.07, .085, .085), .30, .55, scale=.4, bump=.4), S.steel('verdigris', hexc('6f8f7c'), .40, .7, .8, scale=.3, bump=.5)])
    R = V.R * .97
    for i in range(33):
        a = math.pi * (.045 + .91 * i / 32)
        if abs(i - 16) < 2:
            continue
        x, y, post = math.cos(a) * R, -math.sin(a) * R, i % 5 == 1 or i in (14, 18)
        if post:
            w.drum(x, y, [(0, 3.4), (3, 3.4), (4, 2.3), (27, 2.1), (28, 3.4), (30, 3.4), (31, 1.4), (34, 2.8), (37, 1.2), (47, .1)], IRON, 8)
            for k in range(5):
                q = TAU * k / 5
                w.drum(x + math.cos(q) * 2.4, y + math.sin(q) * 2.4, [(29, .7), (35, .1)], VOID, 4)
        else:
            w.drum(x, y, [(0, .85), (24, .8), (25, 1.9), (27, 1.4), (35, .1)], IRON, 6)
            for s in (-1, 1):                                                 # barbs under the point
                w.drum(x + s * 1.9 * math.sin(a), y + s * 1.9 * math.cos(a), [(22, .5), (28, .1)], IRON, 4)
    for lo, hi in ((.045, .43), (.57, .955)):                                 # rails
        for z in (7, 20):
            q = np.linspace(lo, hi, 30) * math.pi
            for a, b in zip(q, q[1:]):
                P = [(math.cos(t) * r, -math.sin(t) * r, z + h) for h in (0, 1.6) for t in (a, b) for r in (R + .8, R - .8)]
                for f in ((0, 2, 6, 4), (1, 5, 7, 3), (4, 6, 7, 5)):
                    w.quad([P[k] for k in f], [(0, 0)] * 4, IRON)
    w.mats = [q or w.mats[IRON] for q in w.mats]
    o = w.build('fence')
    cut(None, True)

    def update(k):
        o.location = (0, 0, -50 * (1 - k))
        o.color = (1, 1, 1, 0)
    ts, im = S.run(np.linspace(0, 1, 9)[1:], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the serpent
def viper_scale():
    """black glass scales with a green edge; the belly is old horn. colour layer as in b_beasts.Serpent"""
    m = B.Mat('viperscale')
    a = m.n('ShaderNodeVertexColor', layer_name='k')
    s = m.n('ShaderNodeSeparateColor', {0: a.outputs[0]})
    r, belly, fin = s.outputs[0], s.outputs[1], s.outputs[2]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .035, 'Detail': 2.0}).outputs[0]
    pat = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .48), 12.0), 0.0), 1.0)
    col = mix(m, pat, m.ramp(r, [(.05, hexc('010504')), (.55, hexc('0c2a1e')), (.85, hexc('1f6a48')), (1.0, hexc('6fd49a'))]), m.ramp(r, [(.05, hexc('010302')), (.6, hexc('06140f')), (1.0, hexc('2f7a56'))]))
    col = mix(m, belly, col, m.ramp(r, [(.0, hexc('241f10')), (.5, hexc('8a8450')), (1.0, hexc('dcd9a4'))]))
    col = mix(m, fin, col, m.ramp(r, [(.0, hexc('0b3a26')), (.5, hexc('27c97a')), (1.0, hexc('c8ff9a'))]))
    oi = m.n('ShaderNodeObjectInfo').outputs['Alpha']
    e = m.math('MULTIPLY', oi, m.math('ADD', m.math('MULTIPLY', m.math('POWER', r, 6.0), m.math('MULTIPLY', m.math('SUBTRACT', 1.0, belly), .35)), m.math('MULTIPLY', fin, m.math('ADD', .3, m.math('MULTIPLY', r, 1.2)))))
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .22, 'Coat Weight': .9, 'Coat Roughness': .06, 'Specular IOR Level': .6, 'Emission Color': hexc('2cff94'), 'Emission Strength': e})
    return m.surface(b.outputs[0])


VENOM = dict(hide=('020705', '0f3323', '2f7d57', 'a8e6bc'), mask=('010403', '0b241a', '2f6a4c'), eye=(.40, .135), line='010302', tooth='fffbe0', gum='5a1030', hole='010302', light='2cff94', scales=(.55, 1.0))
HORNS = [([(.02, .36, .36), (-.34, .50, .66), (-.92, .58, .78), (-1.36, .54, 1.04)], .110, .010), ([(-.30, .46, .22), (-.74, .66, .34), (-1.24, .72, .30)], .085, .010),
         ([(-.62, .52, .02), (-1.02, .70, .02), (-1.40, .70, -.10)], .070, .008), ([(-.40, 0, .38), (-.62, 0, .62), (-1.0, 0, .74)], .070, .008), ([(-.02, .34, -.34), (-.30, .46, -.52), (-.72, .48, -.54)], .060, .008)]


class Viper:
    def __init__(self, quick):
        self.h = Head('viper', sculpt.VIPER, face(VENOM), .032 if quick else .014, (-1.20, -.85, -.75), (1.35, .85, .65))
        horn = S.steel('horn', hexc('b9b27e'), .34, .6, .1, scale=2.0, bump=.4)
        for i, (pts, r0, r1) in enumerate(HORNS):
            for sd in (-1, 1) if pts[0][1] else (1,):
                P = bend([(x, y * sd, z) for x, y, z in pts], 40)
                k = np.linspace(0, 1, 40)
                o, put = tube(f'h{i}{sd}', horn, 40, 6)
                put(canvas(P), (r0 + (r1 - r0) * k ** .85) * (1 + .09 * np.sin(k * 46) * (1 - k)))
                o.parent = self.h.e if i < 4 else self.h.j
        lit = S.light_mat('look', hexc('c8ff3a'))
        for sd in (-1, 1):
            o = ball(f'eye{sd}', (0, 0, 0), 1.0, lit, sub=3)
            o.parent = self.h.e
            o.matrix_local = Matrix.Translation((.40, sd * .275, .135)) @ Matrix.Rotation(.36, 4, 'Y') @ Matrix.Diagonal((.140, .070, .056, 1))
            o.color = (1, 1, 1, 5)
            p = ball(f'pupil{sd}', (0, 0, 0), 1.0, S.steel('pupil', (.004, .012, .006), .2, 0), sub=2)
            p.parent = self.h.e
            p.matrix_local = Matrix.Translation((.41, sd * .336, .132)) @ Matrix.Diagonal((.018, .026, .052, 1))
        self.tongue = [tube(f't{i}', S.steel('tongue', hexc('d0205a'), .3, .2, 0, glow=hexc('ff3a7a')), 14, 3) for i in (0, 1)]
        self.s = Wyrm(470, viper_scale())

    def pose(self, way, w, glow, jaw, size, t, turn=.35):
        """way(d) = points (n, 3) of the world at the distances d behind the head, and which way its back looks"""
        d = np.arange(0, 471, 4.0)
        P, U = way(d)
        T = unit(np.gradient(P, axis=0))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        self.s.along(P, T, U, s, w(d / 470), glow, .55)
        f0 = -T[0]
        f = unit(f0 + np.array([0, -turn, 0]))
        u = unit(U[0] - f * (f @ U[0]))
        o = P[0] + f0 * 10
        self.h.e.matrix_world = Matrix.Translation(o) @ Matrix(np.stack([f, np.cross(u, f), u], 1).tolist()).to_4x4() @ Matrix.Scale(size, 4)
        hx, hz = self.h.d['hinge']
        self.h.j.matrix_local = Matrix.Translation((hx, 0, hz)) @ Matrix.Rotation(math.radians(2 + 40 * jaw), 4, 'Y') @ Matrix.Translation((-hx, 0, -hz))
        for q in self.h.parts:
            q.color = (1, 1, 1, glow)
        k = np.linspace(0, 1, 14)
        out = .35 + .65 * jaw                                                 # it tastes the air
        for (q, put), sd in zip(self.tongue, (-1, 1)):
            b = o + f * .70 * size - u * (.20 + .10 * jaw) * size
            fork = np.clip(k - .6, 0, 1)
            put(canvas(b + np.outer(k * size * .95 * out, f) + np.outer(np.sin(k * 4 - t * 30) * 2.2 * k - k * 3, u) + np.outer(sd * fork * size * .35, np.cross(u, f))), .9 * (1 - k * .75))
            q.color = (1, 1, 1, .5)


def slide(job, near):
    def f(quick):
        import mordult as V
        px = S.scene(*V.BOX, quick, tilt=True, samples=22, bounces=4, px=1.25)
        room_hex(1.15)
        B.light('POINT', (0, V.DEPTH - 40, 70), hexc('35ff95'), 7e4, 30)
        o = Viper(quick)
        cut(near, True, V.DEPTH + 14)

        def update(t):
            u, deep = V.serpent_at(job, t)

            def way(d):
                p, n = V.ring3(u - d / V.ROUND)
                return p - [0, 0, deep], n
            o.pose(way, V.girth, .8, .34 + .34 * math.sin(TAU * u * 2) ** 2, 33, t)
        ts, im = S.run(V.JOBS[f'mordrienne-ult-{job}']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ her mark
def crown(quick):
    """the mark behind her head: a ring of thorned black iron with one long point; time = how far it is closed"""
    px = S.scene(120, 140, 60, 84, quick, samples=40, bounces=4, px=3)
    room_hex(1.3)
    mat = S.steel('thorn', (.06, .075, .07), .26, .5, scale=.3, bump=.4, glow=hexc('2cff94'))
    R = 35
    T = []
    for i in range(3):
        T.append((tube(f'r{i}', mat, 120, 5), i))
    r = random.Random(3)
    th = []
    for i in range(30):
        a = TAU * i / 30 + r.uniform(-.05, .05)
        th.append((S.crystal(f't{i}', 9 if i % 5 else 15, 1.7, mat, i, .3, 5, .9, .1), a, r.uniform(-.5, .5), i))
    pt = S.crystal('point', 46, 4.6, mat, 5, .22, 4, .5, .3)

    def update(g):
        for (o, put), i in T:                                                 # three stems wound round each other
            a = -math.pi / 2 + (np.linspace(0, 1, 120) - .5) * TAU * g
            q = R + 1.9 * np.cos(a * 7 + i * 2.1)
            put(np.stack([np.cos(a) * q, np.sin(a) * q, 2.2 * np.sin(a * 7 + i * 2.1)], 1), 1.25 * np.clip((1 - np.abs(np.linspace(-1, 1, 120)) ** 14) + .1, 0, 1))
            o.color = (1, 1, 1, .05)
        for o, a, roll, i in th:
            on = abs((a + math.pi / 2 + math.pi) % TAU - math.pi) < math.pi * g
            s = 1 if i % 3 else -.6
            S.put(o, math.cos(a) * R, math.sin(a) * R, 0, (s * math.cos(a) - roll * math.sin(a), s * math.sin(a) + roll * math.cos(a), .25), i, 1, .15, show=on)
        S.put(pt, 0, -R + 6, 1, (0, -1, 0), .3, max(.02, smooth(clamp(g * 1.4 - .2))), .06)
    ts, im = S.run([float(q) for q in np.linspace(.08, 1, 12)], update, quick)
    return ts, px, im


SCENES = {'mordrienne-manor': manor, 'mordrienne-fence': fence, 'mordrienne-crown': crown} | {
    f'mordrienne-viper-{j}-{k}': slide(j, n) for j in ('rise', 'hold', 'fall') for k, n in (('far', False), ('near', True))}
