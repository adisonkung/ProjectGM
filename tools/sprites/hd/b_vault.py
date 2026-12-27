"""Regulus, what breaks: the marble of his hall under the lance and the lesser weapons, the thorns of ruby that come up through it, and the twelve swords
of the seal that are thrown aside when the lance goes in."""
import math
import random

from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_ground import hold_floor
from b_regalia import TILT, nero, regal, ruby, sword, treasury
from b_roots import tilt_out
from kit import TAU, clamp, hexc, out3, prog, smooth

GLOW = dict(gold=(1.0, .52, .12), fire=(1.0, .20, .05), ruby=(1.0, .05, .08))


def breach(kind):
    """seconds since the hit; + 10 what lies on the near side"""
    def f(quick):
        import regulushit as V
        c = V.BREACH[kind]
        px = S.scene(*c['box'], quick, tilt=TILT, samples=22, bounces=3, px=c.get('px', 1.25))
        treasury(1.05)
        hold_floor()
        lamp = B.light('POINT', (0, 0, 16), GLOW[c['glow']], 0, 12)
        m = nero()
        r = random.Random(c['seed'])
        P = []
        for j, (n, r0, size, th, lean, rise) in enumerate(c['rings']):
            for i in range(n):
                a = TAU * (i + r.uniform(-.24, .24)) / n + j * .7
                d = r0 * r.uniform(.86, 1.14)
                P.append((S.plate(f'p{j}{i}', size * r.uniform(.84, 1.2), th * r.uniform(.8, 1.2), m, r.randrange(999), 7), Vector((math.cos(a) * d, math.sin(a) * d, 0)), a, lean * r.uniform(.7, 1.2), r.uniform(0, TAU), rise * r.uniform(.6, 1.3), r0 / 1100 + r.uniform(0, .015)))
        for i in range(c.get('spires', 0)):                                   # slabs that stand on edge round the wound
            a = TAU * (i + r.uniform(-.2, .2)) / c['spires'] + .3
            z = c['tall'] * r.uniform(.70, 1.1) * (1.0 if math.sin(a) > -.2 else .60)          # lower before him
            d = c['hole'] * r.uniform(.8, 1.2)
            P.append((S.plate(f'w{i}', z, z * .30, m, r.randrange(999), 6), Vector((math.cos(a) * d, math.sin(a) * d, 0)), a, r.uniform(.92, 1.22), r.uniform(0, TAU), z * .52, r.uniform(0, .02)))
        t0, t1 = c['sink']

        def update(q):
            front, t = q >= 9, q % 10
            hit, sink = math.exp(-t / .16), smooth(prog(t, t0, t1))
            col = GLOW[c['glow']]
            for o, p, a, lean, sp, rise, lag in P:
                v = t - .008 - lag
                g = out3(clamp(v / .09)) + .50 * math.sin(math.pi * clamp(v / .22))
                tilt_out(o, p + Vector((math.cos(a), math.sin(a), 0)) * 6 * g + Vector((0, 0, -4 + (4 + rise) * g - (22 + 1.6 * rise) * sink)), a, -lean * min(1.2, g) * (1 - .55 * sink), sp, 1.0 if v > 0 else 0)
                o.color = (*col, 3.4 * hit + .55 * (1 - sink))
                o.visible_camera = (p.y < -2) == front
            lamp.data.energy = c['lamp'] * (hit + .16 * (1 - sink))
        ts = list(V.JOBS[c['job']]['ts'])
        ts, im = S.run(ts + [10 + t for t in ts], update, quick)
        return ts, px, im
    return f


def thorns(quick):
    """points of ruby that stand up out of the floor under each of them; + 10 the near ones"""
    import regulushit as V
    px = S.scene(*V.BREACH['doom']['box'], quick, tilt=TILT, samples=44, bounces=6, px=1.5)
    S.sky(hexc('ffd8b0') * .30, hexc('8c3a24') * .22, hexc('1c0408'), 1.0, ((-2.35, .5, .10, .7, (2.6, 1.9, 1.4)), (-.8, .3, .08, .6, (2.0, .8, .3))))
    B.light('SUN', (-70, -70, 95), hexc('fff0d8'), 2.6)
    B.light('SUN', (80, 40, 40), hexc('ff7a3c'), 2.0)
    hold_floor()
    m = S.gem('thorn', hexc('c40620'), hexc('ff2628'), 1.7, .03, .60, veins=1.2, lines=1.3)
    lamp = B.light('POINT', (0, 0, 14), (1, .22, .16), 0, 12)
    r = random.Random(11)
    P = []
    for i in range(17):
        a = TAU * (i + r.uniform(-.25, .25)) / 17
        d = r.uniform(.40, 1.0) if i % 3 else r.uniform(.15, .4)
        far = math.sin(a) > 0
        h = r.uniform(52, 98) * (1.15 - .42 * d) * (1.0 if far else .66)
        foot = Vector((math.cos(a) * 60 * d, math.sin(a) * 60 * d, 0))
        out = Vector((math.cos(a) * (.20 + .5 * d), math.sin(a) * (.16 + .4 * d), 1)).normalized()
        P.append((S.crystal(f't{i}', h + 12, h * r.uniform(.095, .125), m, 3 * i + 1, r.uniform(.50, .66), 6, .8, .4), foot, out, r.uniform(0, 6), h, r.uniform(0, .045), far))
        for j in range(2):                                                   # small ones lean on it
            b = a + (j - .5) * 1.5
            k = h * r.uniform(.30, .50)
            P.append((S.crystal(f't{i}{j}', k + 8, k * .15, m, 5 * i + j, .6, 6, .8, .3), foot + Vector((math.cos(b), math.sin(b), 0)) * h * .12, (out + Vector((math.cos(b), math.sin(b), 0)) * .55).normalized(), r.uniform(0, 6), k, .03 + r.uniform(0, .04), far))

    def update(q):
        front, t = q >= 9, q % 10
        for o, foot, d, roll, h, lag, far in P:
            u = clamp((t - .004 - lag) / .08)
            up = out3(u) * (1 + .10 * math.sin(math.pi * clamp((t - lag) / .22)))
            o.hide_render = u <= .02
            o.matrix_world = Matrix.Translation(foot - d * 10 - d * (h + 4) * (1 - up)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
            o.color = (1, 1, 1, .42 + 3.2 * math.exp(-max(0, t - lag) / .10))
            o.visible_camera = far != front
        lamp.data.energy = 5e5 * math.exp(-t / .12) + 5e4
    ts = list(V.JOBS['regulus-doom-fall']['ts'])
    ts, im = S.run(ts + [10 + t for t in ts], update, quick)
    return ts, px, im


def fling(quick):
    """the lance goes in and the swords of the seal are blown out of it, turning"""
    import regulus as W
    import regulushit as V
    px = S.scene(*V.BREACH['lance']['box'], quick, tilt=TILT, samples=26, bounces=3, px=1.25)
    treasury(1.1)
    hold_floor()
    gold, gem = regal('gold', (1.0, .58, .17), (1.0, .58, .17)), ruby()
    r = random.Random(21)
    R = W.SEAL['verdict']['r']
    P = []
    for i in range(12):
        a = -math.pi / 2 + TAU * i / 12
        P.append((sword(f's{i}', R * .60, 1.0, gold, gold, gem), -a, r.uniform(210, 330), r.uniform(150, 260) * (1.0 if math.sin(a) < .2 else .62), r.uniform(4.5, 8.5) * r.choice((-1, 1)), r.uniform(-2.5, 2.5)))

    def update(q):
        front, t = q >= 9, q % 10
        for parts, a, v, up, sp, yaw in P:
            d = R * .42 + v * (1 - math.exp(-2.6 * t)) / 2.6
            z = 9 + up * t - 330 * t * t
            M = Matrix.Translation((math.cos(a) * d, math.sin(a) * d, max(z, 4))) @ Matrix.Rotation(a + yaw * t, 4, 'Z') @ Matrix.Rotation(sp * min(t, .75) - .3, 4, 'Y') @ Matrix.Translation((-R * .33, 0, 0))
            for o, l, role in parts:
                o.matrix_world = M @ l
                o.color = (1, 1, 1, 3.5 * math.exp(-t / .16) + (.35 if role == 'gem' else .04))
                o.visible_camera = (math.sin(a) < -.2) == front
    ts = list(V.JOBS['regulus-lance-fall']['ts'])
    ts, im = S.run(ts + [10 + t for t in ts], update, quick)
    return ts, px, im


def rubble(quick):
    """pieces of his marble, radius 8: three forms x twelve poses"""
    px = S.scene(26, 26, 13, 13, quick, samples=26, bounces=2, px=2)
    treasury(1.1)
    m = nero()
    P = [S.plate(f'r{i}', 8.2, (6.5, 4.0, 5.2)[i], m, 60 + i, (5, 6, 5)[i]) for i in range(3)]

    def update(i):
        j, a = divmod(int(i), 12)
        w = a * TAU / 12
        for k, o in enumerate(P):
            o.hide_render = k != j
        P[j].matrix_world = Matrix.Rotation(w, 4, 'Y') @ Matrix.Rotation(.9 + .7 * math.sin(w + j), 4, 'X') @ Matrix.Rotation(w * 2, 4, 'Z') @ Matrix.Translation((0, 0, 2.6))
        P[j].color = (*GLOW['gold'], .25)
    ts, im = S.run(range(36), update, quick)
    return ts, px, im


SCENES = {'regulus-rubble': rubble, 'regulus-breach-lance': breach('lance'), 'regulus-breach-doom': breach('doom'), 'regulus-breach-cut': breach('cut'), 'regulus-breach-stake': breach('stake'), 'regulus-thorns': thorns, 'regulus-fling': fling}
