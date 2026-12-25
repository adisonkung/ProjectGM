"""Forest Oblivion's core: the three rings of black stone that lock round it, rune by rune, while it gathers the night; how they fly apart when
it goes off; and the splinters of the crystal that circle it."""
import math
import random

import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_ground import box
from b_roots import core_gem, night
from kit import TAU, clamp, hexc, out3, smooth


def segment(name, R, w, th, da, mat, seed, spike=0.0):
    """a plate of the ring, in the plane of the picture, its middle at the angle 0: bevelled, drawn out to a thorn in the middle, its ends cut aslant"""
    r = random.Random(seed)
    bm = bmesh.new()
    n = 15
    rows = []
    for y in (-th / 2, th / 2):
        for out in (0, 1):
            row = []
            for i, a in enumerate(np.linspace(-da / 2, da / 2, n)):
                e = abs(a) / (da / 2)
                q = R - w / 2 + 1.6 * e ** 6 if not out else R + w / 2 + spike * max(0, 1 - e / .34) ** 1.25 - 2.6 * e ** 5 + r.uniform(-.25, .25)
                s = a - .055 * (1 if out else -1) * e ** 6                     # aslant
                row.append(bm.verts.new((math.cos(s) * q, y * (.55 if out else 1), math.sin(s) * q)))
            rows.append(row)
    a, b, c, d = rows                                                         # near inner, near outer, far inner, far outer
    for i in range(n - 1):
        for p, q in ((a, b), (b, d), (d, c), (c, a)):
            bm.faces.new((p[i], q[i], q[i + 1], p[i + 1]))
    bm.faces.new((a[0], c[0], d[0], b[0]))
    bm.faces.new((a[-1], b[-1], d[-1], c[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=.7, seg=2)


_arc = lambda x, y, q, a, b, n=5: tuple((x + math.cos(a + (b - a) * i / n) * q, y + math.sin(a + (b - a) * i / n) * q, x + math.cos(a + (b - a) * (i + 1) / n) * q, y + math.sin(a + (b - a) * (i + 1) / n) * q) for i in range(n))
DOT = lambda x, y: ((x - .10, y, x + .10, y),)
GLYPHS = (_arc(.2, 0, .95, 1.2, 5.1, 7) + _arc(.62, 0, .72, 1.75, 4.55, 5),                                                                    # the moon
          _arc(0, -.75, 1.15, .75, 2.4, 5) + _arc(0, .75, 1.15, 3.9, 5.55, 5) + DOT(0, 0),                                                     # the eye
          ((0, -1.1, 0, 1.1), (0, -.5, .6, .05), (0, -.5, -.6, .05), (0, .15, .5, .65), (0, .15, -.5, .65)),                                   # the bough
          ((0, -1, .65, 0), (.65, 0, 0, 1), (0, 1, -.65, 0), (-.65, 0, 0, -1)) + DOT(0, 0),                                                    # the core
          ((-.5, 1, .35, .35), (.35, .35, -.35, -.3), (-.35, -.3, .5, -1)),                                                                     # the root
          _arc(0, -.1, .45, 0, TAU, 8) + ((0, .6, 0, 1.1), (-.6, -.75, -.35, -.5), (.6, -.75, .35, -.5)))                                       # the black sun


class Rings:
    """every segment with its rune, carried by one frame each"""

    def __init__(self):
        import oblivion as V
        stone = S.steel('obsidian', hexc('0d0b14'), .20, .5, .3, scale=.16, bump=.4)
        rune, line = S.light_mat('rune', hexc('5ce6ff')), S.steel('inlay', hexc('5a7c98'), .2, .4, 1.0, scale=.3, glow=hexc('5ce6ff'))
        r = random.Random(3)
        self.S = []
        for j, (R, n, w) in enumerate(V.RINGS):
            da = TAU / n
            for i in range(n):
                sg = segment(f'sg{j}{i}', R, w, 6.5, da * .955, stone, j * 40 + i, V.THORN[j])
                il = [segment(f'il{j}{i}{k}', R + z * w, .8, 7.0, da * .80, line, j * 40 + i + 7) for k, z in enumerate((-.34, .30))]
                run = []
                h = w * .25
                for c, sd in enumerate((0,) if j == 0 else (-.27, .27)):
                    g = GLYPHS[(i * 2 + c * 3 + j) % len(GLYPHS)]
                    for k, (x0, y0, x1, y1) in enumerate(g):
                        q = Matrix.Rotation(-sd * da, 4, 'Y')
                        a, b = (q @ Vector((R - .02 * w + y * h, -3.4, x * h)) for x, y in ((x0, y0), (x1, y1)))
                        o = box(f'ru{j}{i}{c}{k}', (0, 0, 0), (.85, .8, (b - a).length + .5), rune, 0)
                        o.matrix_world = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                        run.append((o, o.matrix_world.copy()))
                self.S.append((j, i, n, R, sg, il, run, r.uniform(-2.5, 2.5), r.uniform(-2.5, 2.5), r.uniform(.6, 1.2)))

    def lay(self, state):
        """state(ring, i, n) -> (matrix, how lit, seen)"""
        for j, i, n, R, sg, il, run, a, b, c in self.S:
            M, lit, seen = state(j, i, n, R, a, b, c)
            for o in [sg] + il + [q for q, _ in run]:
                o.hide_render = not seen
            if not seen:
                continue
            for o in [sg] + il:
                o.matrix_world = M
                o.color = (1, 1, 1, 0 if o is sg else .25 + 1.2 * lit)
            for o, m in run:
                o.matrix_world = M @ m
                o.color = (1, 1, 1, .8 + 4.2 * lit)


def lock(quick):
    """origin = the core: from every side a block turns in and falls into its place, one after another"""
    import oblivion as V
    px = S.scene(*V.RINGBOX, quick, samples=24, bounces=3, px=1.25)
    night(.75)
    lamp = B.light('POINT', (0, -14, 0), hexc('6ae8ff'), 0, 10)
    G = Rings()

    def update(t):
        def state(j, i, n, R, a, b, c):
            t0 = V.closes(j, i, n)
            u = clamp((t - t0 + .34) / .34)
            e = 1 - out3(u) if u < 1 else 0
            th = V.ring_turn(j, t) + TAU * i / n * (1 if j % 2 == 0 else -1)
            near = Matrix.Rotation(-th, 4, 'Y') @ Matrix.Translation((e * 46 * c, -e * 24, e * 12 * a)) @ Matrix.Rotation(e * a * 1.4, 4, 'X') @ Matrix.Rotation(e * b, 4, 'Z')
            return near, 1.6 * math.exp(-((t - t0) / .09) ** 2) + V.ring_light(j, t), u > .02
        G.lay(state)
        lamp.data.energy = 5e4 * V.power(t)
    ts, im = S.run([t for t in V.JOBS['oblivion-pulse-gather']['ts'] if t > .20], update, quick)
    return ts, px, im


def fling(quick):
    """the rings burst"""
    import oblivion as V
    px = S.scene(*V.PULSEBOX, quick, samples=20, bounces=3, px=1.25)
    night(.75)
    lamp = B.light('POINT', (0, -14, 0), hexc('6ae8ff'), 0, 10)
    G = Rings()

    def update(t):
        def state(j, i, n, R, a, b, c):
            th = V.ring_turn(j, 4.0) + TAU * i / n * (1 if j % 2 == 0 else -1)
            d = (1 - math.exp(-3.4 * t)) * (120 + 70 * c) * (.75 + .2 * j)
            z = 46 * t * t
            sc = max(.01, 1 - smooth(clamp((t - .45 - .1 * c) / .35)))
            M = Matrix.Translation((0, 0, -z)) @ Matrix.Rotation(-th, 4, 'Y') @ Matrix.Translation((d, -d * .25 * a, 0)) @ Matrix.Translation((R, 0, 0)) @ Matrix.Rotation(a * 4.5 * t, 4, 'X') @ Matrix.Rotation(b * 4.5 * t, 4, 'Z') @ Matrix.Scale(sc, 4) @ Matrix.Translation((-R, 0, 0))
            return M, 1.8 * math.exp(-t * 4), sc > .03
        G.lay(state)
        lamp.data.energy = 2.4e5 * math.exp(-t * 6)
    ts, im = S.run(V.JOBS['oblivion-pulse-burst']['ts'], update, quick)
    return ts, px, im


def shards(quick):
    """splinters of the core, turning over: three of them, sixteen pictures each"""
    px = S.scene(44, 44, 22, 22, quick, samples=28, bounces=6, px=2)
    night(1.1)
    gem = core_gem()
    P = [S.crystal(f's{i}', (17, 13, 15)[i], (4.6, 4.2, 3.2)[i], gem, i + 4, .45, 6, .7, .35, double=True) for i in range(3)]

    def update(q):
        i, k = divmod(int(q), 16)
        for j, o in enumerate(P):
            o.hide_render = j != i
            o.matrix_world = Euler((k * TAU / 16, .5 + i * .7, .6 * math.sin(k * TAU / 16))).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -4))
            o.color = (1, 1, 1, .55)
    ts, im = S.run(range(48), update, quick)
    return ts, px, im


SCENES = {'oblivion-lock': lock, 'oblivion-fling': fling, 'oblivion-shards': shards}
