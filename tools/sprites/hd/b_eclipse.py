"""Vaelric's Ultimate: his swords, by the dozen. They stand round the black sun like its rays, run with its disc in a swarm, and come down as
gravestones; the broken ground that the sun draws up; and the splinters of black glass that are drawn to him before he steps through."""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

import eclipse as E
import solid as B
import studio as S
from b_arms import tube
from b_glass import black_glass
from b_ground import turned
from b_relics import raw
from b_wyrm import cut
from kit import hexc


def room_red(k=1.0, flash=1.0):
    """k: how light the air is that the glass reflects; flash: the bright strips in it"""
    S.sky(hexc('d8a8bc') * .50 * k, hexc('5a1424') * .45 * k, hexc('12020a'), 1.0, [(a, h, w, l, tuple(flash * v for v in c)) for a, h, w, l, c in (
        (-2.3, .5, .10, .8, (11, 8, 9)), (-.8, .2, .08, .8, (8, 2.2, 3)), (1.35, .5, .3, .4, (6, 3.6, 4.4)), (-1.9, -.4, .5, .07, (6, 1.4, 2)), (-1.2, .9, .4, .10, (9, 6, 7)), (-1.57, .1, .05, .5, (9, 6.4, 7.4)))])
    B.light('SUN', (-60, -80, 80), hexc('fff0f2'), 2.0 * flash)
    B.light('SUN', (70, -40, -30), hexc('ff3450'), 1.6)


def katana():
    """one unit from the butt (z = 0) to the point, its flat to the viewer (-y), its edge to the right"""
    st = S.steel('black', (.050, .046, .058), .16, .5, scale=7.0, bump=.06, glow=hexc('ff1c38'))
    ed = S.steel('edge', (.74, .68, .74), .20, .15, scale=9.0, bump=.04, glow=hexc('ff5a68'))
    dk = S.steel('iron', (.07, .05, .055), .34, .7, scale=14.0, bump=.4)
    au = S.steel('old', (.72, .46, .22), .26, .6, scale=9.0, bump=.3)
    ray = S.steel('ray', hexc('16080c'), .5, .3, 0.0, scale=20.0)
    red = S.steel('silk', hexc('74040f'), .5, .3, 0.0, scale=22.0, bump=.5)
    V, F, G = [], [], []
    n = 22
    line = lambda u: .055 * u * u                                             # the sweep of the blade, back from the edge
    for i in range(n):
        u = i / (n - 1)
        z = .285 + .715 * u
        k = 1 - .22 * u
        tip = max(0.0, (u - .93) / .07)
        back, front = -.0165 * k, .0205 * k * (1 - tip ** 1.6) - .0165 * k * tip ** 1.6
        mid = back + (front - back) * .46                                     # the line where the edge begins
        x = -line(u)
        t = .0068 * k * (1 - .8 * tip)
        V += [(x + back, 0, z), (x + back + .004, -t, z), (x + mid, -t * .92, z), (x + front, 0, z), (x + mid, t * .92, z), (x + back + .004, t, z)]
    for i in range(n - 1):
        for j in range(6):
            (G if j in (2, 3) else F).append((i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j))
    P = [raw('blade', V, F + G, st)]
    P[0].data.materials.append(ed)
    for i, p in enumerate(P[0].data.polygons):
        p.material_index = int(i >= len(F))
    P += [turned('collar', [(.262, .018), (.266, .021), (.290, .020), (.294, .016)], au, 'Z', 16),
          turned('guard', [(.246, .010), (.247, .046), (.251, .052), (.257, .052), (.261, .046), (.262, .010)], dk, 'Z', 28), turned('rim', [(.249, .049), (.251, .056), (.257, .056), (.259, .049)], au, 'Z', 28),
          turned('grip', [(.012, .013), (.02, .0165), (.12, .0150), (.235, .0170), (.246, .0160)], ray, 'Z', 14), turned('butt', [(.0, .008), (.002, .016), (.016, .0195), (.026, .0175)], au, 'Z', 16)]
    for k in (0, 1):                                                          # the red silk crosses over itself down the grip
        o, put = tube(f'cord{k}', red, 120, 5)
        u = [i / 119 for i in range(120)]
        a = [(-1) ** k * q * 6 * math.tau + k * math.pi for q in u]
        put([(math.cos(b) * .0180, -(.030 + .210 * q), math.sin(b) * .0180) for q, b in zip(u, a)], [.0050] * 120)
        P.append(o)
    return P


class Swords:
    def __init__(self, n):
        base = katana()
        self.local = [o.matrix_world.copy() for o in base]
        self.sets = [base]
        for i in range(1, n):
            q = []
            for o in base:
                c = o.copy()
                bpy.context.collection.objects.link(c)
                q.append(c)
            self.sets.append(q)

    def pose(self, i, M, glow, show=True, thick=1.0):
        """M: where the butt is and which way it points; its size is the length"""
        for o, l in zip(self.sets[i], self.local):
            o.hide_render = not show
            if show:
                o.matrix_world = M @ Matrix.Diagonal((thick, thick, 1, 1)) @ l
                o.color = (1, 1, 1, glow)


def frame(p, d, roll=0.0, ln=1.0, flat=(0, 1, 0)):
    """butt at p, looking along d, its flat as near to `flat` as that allows"""
    d = Vector(d).normalized()
    n = Vector(flat) - d * d.dot(Vector(flat))
    n = n.normalized() if n.length > .05 else d.orthogonal().normalized()
    return Matrix.Translation(p) @ Matrix((n.cross(d), n, d)).transposed().to_4x4() @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Scale(ln, 4)


def forge_light(k=1.0):
    S.sky(hexc('e8c4d0') * .13 * k, hexc('5a0f20') * .08 * k, hexc('100208'), 1.0, ((-2.3, .5, .12, .8, (3.6, 2.9, 3.2)), (-.8, .2, .08, .8, (3.0, .35, .6)), (1.35, .5, .3, .4, (2.4, .9, 1.2)), (-1.57, .1, .04, .5, (3.4, 2.2, 2.6))))
    B.light('SUN', (-60, -80, 90), hexc('ffeef0'), 1.5 * k)
    B.light('SUN', (80, -30, -30), hexc('ff2c48'), .55 * k)


def wheel(quick):
    """the great blades, points out"""
    import vaelricult as V
    px = S.scene(*V.BOX9, quick, samples=22, bounces=3, px=1.25)
    forge_light()
    lamp = B.light('POINT', (0, -30, -V.SUN[1]), hexc('ff3048'), 0, 20)
    K = Swords(V.WHEEL)

    def update(t):
        S_, size, e, sh = V.grown(t)
        lamp.data.energy = 7e5 * e * size
        for i, q in enumerate(V.rays_of_steel(t)):
            if q is None:
                K.pose(i, None, 0, False)
                continue
            a, r, ln, g, ro = q
            d = Vector((math.cos(a), 0, math.sin(a)))
            K.pose(i, frame(Vector((V.SUN[0], 26, -V.SUN[1])) + d * r, d + Vector((0, .10, 0)), ro, ln * (.4 + .6 * g)), .012 + .5 * (1 - g) + .02 * e, thick=2.0)
    ts, im = S.run(held(V), update, quick)
    return ts, px, im


held = lambda V: [V.BREAK * (i + .5) / 48 for i in range(48)]                 # this part plays at 24 a second (STEP in bake.py)


def swarm(near):
    """the small ones, in the plane of the disc"""
    def f(quick):
        import vaelricult as V
        px = S.scene(*V.BOX9, quick, samples=18, bounces=3, px=1.25)
        forge_light(1.15)
        B.light('POINT', (0, 0, -V.SUN[1]), hexc('ff4a58'), 9e5, 16)
        K = Swords(len(V.SWARM))
        ct, st, cr, sr = math.cos(V.TILT), math.sin(V.TILT), math.cos(V.ROLL), math.sin(V.ROLL)      # the axes of eclipse.trace, in world directions
        n = Vector((-sr * ct, -st, cr * ct))
        a1 = Vector((cr, 0, sr))
        b1 = Vector(a1.cross(n))
        c0 = Vector((V.SUN[0], 0, -V.SUN[1]))

        def update(t):
            S_ = V.grown(t)[0]
            for i, (r, a, h, ln, g, ro) in enumerate(V.swarm(t)):
                p = (a1 * math.cos(a) + b1 * math.sin(a)) * r * S_ + n * h * S_
                d = a1 * math.sin(a) - b1 * math.cos(a)                       # it flies point first
                K.pose(i, frame(c0 + p - d * ln * .5, d - p.normalized() * .18, ro, ln), .03, g > .05 and S_ > 2 and (p.y < 0) == near, 1.9)
        ts, im = S.run(held(V), update, quick)
        return ts, px, im
    return f


def lifted(near):
    def f(quick):
        import vaelricult as V
        px = S.scene(*V.BOX9, quick, samples=20, bounces=3, px=1.25)
        forge_light()
        B.light('POINT', (0, -20, -V.SUN[1]), hexc('ff3048'), 1.6e6, 24)
        m = S.stone('basalt', hexc('0c080b'), hexc('2c2228'), hexc('86747c'), .11, hexc('ff2a40'), 1.0)
        O = [S.rock(f'r{i}', q[4], m, i, .62 + .3 * (i % 3) / 2, 3) for i, q in enumerate(V.ROCK)]

        def update(t):
            for o, q in zip(O, V.lifted(t)):
                o.hide_render = q is None or (q[2] > 0) != near
                if not o.hide_render:
                    x, y, dep, s, w = q
                    o.matrix_world = Matrix.Translation((x, -dep, -y)) @ Euler(w).to_matrix().to_4x4() @ Matrix.Scale(s / V.ROCK[int(o.name[1:])][4], 4)
                    o.color = (1, 1, 1, .10)
        ts, im = S.run(held(V), update, quick)
        return ts, px, im
    return f


def graves(near):
    """they fall out of the broken sun and stand in the ground"""
    def f(quick):
        import vaelricult as V
        px = S.scene(*V.BOX9, quick, tilt=True, samples=22, bounces=3, px=1.25)
        forge_light(1.1)
        flash = B.light('POINT', (0, 0, 90), hexc('ff4a5a'), 0, 30)
        G = V.GRAVES + [V.GREAT]
        K = Swords(len(G))
        m = S.stone('clod', hexc('0c080b'), hexc('2a2026'), hexc('7c6a72'), .16, hexc('ff2a40'), 1.0)
        r = random.Random(4)
        mound = []
        for i, g in enumerate(G):                                               # each has thrown up a little earth
            for j in range(3 if i < len(G) - 1 else 9):
                a, big = r.uniform(0, 6.3), 1 + 2 * (i == len(G) - 1)
                mound.append((S.rock(f'm{i}{j}', r.uniform(1.6, 4.0) * big, m, i * 3 + j, .6, 2), i, math.cos(a) * r.uniform(3, 7) * big, math.sin(a) * r.uniform(3, 9) * big, r.uniform(0, 6)))
        cut(near, True)

        def update(t):
            flash.data.energy = 5e6 * math.exp(-t / .10) + 4e4
            for i, (x, y, ln, lean, w, turn, bur) in enumerate(G):
                z = (t - w) / V.FALL                                          # 1 = in the ground
                up = Vector((lean[0], lean[1], 1)).normalized()
                if z < -1.2:
                    K.pose(i, None, 0, False)
                    continue
                e = min(1.0, z)
                h = 420 * (1 - e) ** 1.0 if e < 1 else 0.0
                shake = math.exp(-(t - w - V.FALL) / .05) * math.sin((t - w) * 150) * .06 if z >= 1 else 0
                d = (up + Vector((shake, 0, 0))).normalized()
                K.pose(i, frame(Vector((x, y, 0)) + d * (ln * (1 - bur) + h), -d, turn, ln, (0, -1, 0)), .012 + .6 * math.exp(-max(0, t - w - V.FALL) / .10) * (z > 0), z > -1.2, 1.6 if i < len(G) - 1 else 1.45)
            for o, i, dx, dy, ro in mound:
                q = G[i]
                k = float(E.sstep(0, .05, t - q[4] - V.FALL))
                o.hide_render = k <= 0
                o.matrix_world = Matrix.Translation((q[0] + dx, q[1] + dy, k)) @ Matrix.Rotation(ro, 4, 'Z') @ Matrix.Scale(max(.01, k), 4)
                o.color = (1, 1, 1, .05)
        ts, im = S.run(V.JOBS['vaelric-ult-burial']['ts'], update, quick)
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


SCENES = {'vaelric-wheel': wheel, 'vaelric-swarm-far': swarm(False), 'vaelric-swarm-near': swarm(True), 'vaelric-lifted-far': lifted(False), 'vaelric-lifted-near': lifted(True),
          'vaelric-graves-far': graves(False), 'vaelric-graves-near': graves(True), 'vaelric-drift-far': drift(False), 'vaelric-drift-near': drift(True)}
