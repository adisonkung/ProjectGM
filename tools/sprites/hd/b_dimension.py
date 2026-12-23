"""Vaelric's Ultimate: the place itself as a pane of glass. Six cuts crack it, its plates hang there tilted, then all of it flies apart.
And the splinters of black glass that are drawn to him before he steps through."""
import math
import random

import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_glass import black_glass, cut_glass
from b_wyrm import cut
from kit import hexc


def room_red(k=1.0, flash=1.0):
    """k: how light the air is that the glass reflects; flash: the bright strips in it"""
    S.sky(hexc('d8a8bc') * .50 * k, hexc('5a1424') * .45 * k, hexc('12020a'), 1.0, [(a, h, w, l, tuple(flash * v for v in c)) for a, h, w, l, c in (
        (-2.3, .5, .10, .8, (11, 8, 9)), (-.8, .2, .08, .8, (8, 2.2, 3)), (1.35, .5, .3, .4, (6, 3.6, 4.4)), (-1.9, -.4, .5, .07, (6, 1.4, 2)), (-1.2, .9, .4, .10, (9, 6, 7)), (-1.57, .1, .05, .5, (9, 6.4, 7.4)))])
    B.light('SUN', (-60, -80, 80), hexc('fff0f2'), 2.0 * flash)
    B.light('SUN', (70, -40, -30), hexc('ff3450'), 1.6)


def pane(name, p, mat, th=1.6):
    bm = bmesh.new()
    A = [bm.verts.new((x * .985, -th, -y * .985)) for x, y in p]
    C = [bm.verts.new((x * 1.005, th, -y * 1.005)) for x, y in p]
    n = len(A)
    bm.faces.new(A)
    bm.faces.new(C[::-1])
    for j in range(n):
        bm.faces.new((A[j], C[j], C[(j + 1) % n], A[(j + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return S.obj(name, bm, mat, bevel=.4, seg=1)


def plates(job, near=None):
    """job 'held': the cracked pane; 'flying': it breaks (near / far side of whoever stands there)"""
    def f(quick):
        import vaelricult as V
        px = S.scene(*V.BOX9, quick, samples=22, bounces=4, px=1.25)
        room_red(*((.22, .5) if job == 'held' else (.45, .8)))
        mat = cut_glass()
        O = [pane(f'p{i}', p, mat) for i, (p, _, _) in enumerate(V.PLATES)]
        T = []
        if job == 'held':                                                     # splinters that stand out of the lips of every wound
            r = random.Random(12)
            for k, (a, b) in enumerate(V.CUT):
                d = (b - a) / np.hypot(*(b - a))
                n = np.array([-d[1], d[0]])
                for j in range(17):
                    u, s = (j + r.uniform(.1, .9)) / 17, r.choice((-1, 1))
                    ln = r.uniform(12, 30) * (1 - abs(2 * u - 1) ** 2 * .6)
                    o = S.crystal(f't{k}{j}', ln, ln * r.uniform(.10, .17), mat, r.randrange(999), .45, 4, .7, .25)
                    o.scale = (1, .5, 1)
                    T.append((o, k, a + (b - a) * (.10 + .80 * u), n * s + d * r.uniform(-.7, .7), r.uniform(-.2, .9), r.uniform(0, 6), s, u))

        def update(t):
            seen = set()
            for i, c, size, turn, roll, ax, dep, front, left in (V.held(t) if job == 'held' else V.flying(t)):
                if near is not None and bool(front) != near or left <= .02:
                    continue
                seen.add(i)
                O[i].matrix_world = Matrix.Translation((c[0], -dep, -c[1])) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Rotation(roll, 4, Vector((math.cos(ax), 0, -math.sin(ax)))) @ Matrix.Scale(size, 4)
                O[i].color = (left, 1, 1, 1.0)
            for i, o in enumerate(O):
                o.hide_render = i not in seen
            for o, k, p, v, dz, roll, s, u in T:
                w, off = V.gape(t, k)
                lens = (1 - abs(2 * u - 1) ** 1.6) * w
                n = np.array(v)
                q = p + off + n / np.hypot(*n) * lens * .55
                S.put(o, q[0], q[1], 4, (n[0], n[1], dz), roll, (1, .5, 1) if w > 14 else (max(w, .01) / 14,) * 3, 1.2, (1, 1, 1), show=w > .5)
                o.color = (1, 1, 1, 1.2)
        n = round(V.BREAK * 24)                                               # the held pane plays at 24 a second (STEP in bake.py)
        ts, im = S.run([V.BREAK * (i + .5) / n for i in range(n)] if job == 'held' else [t for t in V.JOBS['vaelric-ult-burst']['ts'] if t < V.SHUTS[1] + .03], update, quick)
        return ts, px, im
    return f


def drift(near):
    """black glass lifted off the ground round him, turning, faster and faster; the slit takes it"""
    def f(quick):
        import vaelricult as V
        px = S.scene(300, 280, 150, 224, quick, samples=24, bounces=4, px=1.5)
        room_red(1.2)
        mat = black_glass()
        r = random.Random(6)
        O = [S.chip(f'c{i}', r.uniform(3.5, 10.5), mat, i, r.uniform(.25, .5), .3) for i in range(len(V.DRIFT))]
        cut(near)

        def update(t):
            for o, q in zip(O, V.drifting(t)):
                o.hide_render = q is None
                if q is None:
                    continue
                x, y, dep, s, w = q
                o.matrix_world = Matrix.Translation((x, -dep, -y)) @ Euler(w).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
                o.color = (1, 1, 1, .8)
        ts, im = S.run([t for t in V.JOBS['vaelric-ult-surge']['ts'] if t < V.GO + .12], update, quick)
        return ts, px, im
    return f


SCENES = {'vaelric-held': plates('held'), 'vaelric-break-far': plates('flying', False), 'vaelric-break-near': plates('flying', True), 'vaelric-drift-far': drift(False), 'vaelric-drift-near': drift(True)}
