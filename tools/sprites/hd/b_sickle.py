"""Sicklehorn. The horned moon of moonstone that fills between his antlers; the sickles of bone that close over a hero and those that break out of three
lanes behind his charge; the mushrooms that shine where his light has run through the soil."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_beasts import mix
from b_ground import hold_floor
from b_roots import ELEV, FL, Root, attr, frames, tilt_out
from b_spore import Toad
from kit import clamp, hexc, out3, smooth


def dusk(k=1.0):
    S.sky(hexc('d4dcff') * .52 * k, hexc('5a4ab0') * .40 * k, hexc('08061c'), 1.0, ((-2.35, .45, .16, .8, (6.5, 7.5, 9)), (-.75, .35, .12, .7, (2.0, 4.6, 6)), (1.3, .8, .3, .3, (2.4, 1.6, 4))))
    B.light('SUN', (-70, -70, 90), hexc('f2f0ff'), 3.8 * k)
    B.light('SUN', (80, 50, 40), hexc('46c8ff'), 3.4 * k)


def bone_horn(name='horn', hot=1.0):
    """antler: dark and furrowed where it leaves the ground, ivory further up, ground sharp at the point. object colour alpha = the light in its furrows and its point"""
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    u = k.outputs[1]
    co = attr(m, 'rest').outputs['Vector']
    gr = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.42, .42, .045)}).outputs[0], 'Scale': 1.0, 'Detail': 9.0, 'Roughness': .68}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .5, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    t = m.math('ADD', m.math('MULTIPLY', u, 1.15), m.math('MULTIPLY', m.math('SUBTRACT', gr, .5), .85))
    col = m.ramp(t, [(.02, hexc('120c1c')), (.22, hexc('3c2c4a')), (.44, hexc('7c6c80')), (.68, hexc('b8aeb2')), (.95, hexc('e0d8d2'))])
    furrow = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', gr, .46)), 15.0)), 0.0), 1.8)
    col = mix(m, m.math('MULTIPLY', furrow, m.math('SUBTRACT', .95, m.math('MULTIPLY', u, .6))), col, hexc('1a1026'))
    # growth rings swell round it, closer together toward the point
    ring = m.math('SINE', m.math('MULTIPLY', m.math('POWER', u, 1.25), 88.0))
    ring = m.math('MULTIPLY', ring, m.math('MAXIMUM', m.math('SUBTRACT', .85, u), 0.0))
    e = m.math('ADD', m.math('MULTIPLY', m.math('POWER', u, 12.0), 1.5), m.math('MULTIPLY', furrow, m.math('ADD', .10, m.math('MULTIPLY', m.math('POWER', m.math('SUBTRACT', 1.0, u), 2.0), .9))))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', m.math('ADD', gr, m.math('MULTIPLY', ring, .35)), m.math('SUBTRACT', m.math('MULTIPLY', f, .25), m.math('MULTIPLY', furrow, .5))), 'Strength': .75, 'Distance': 1.4})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .38, 'Coat Weight': .45, 'Coat Roughness': .16, 'Subsurface Weight': .10, 'Subsurface Radius': (1.0, .8, .9), 'Subsurface Scale': 2.0, 'Normal': bp.outputs[0],
                                                      'Emission Color': m.ramp(u, [(.0, hexc('8a4dff')), (.55, hexc('3ab8ff')), (1.0, hexc('a8f8ff'))]), 'Emission Strength': m.math('MULTIPLY', e, m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], hot))}).outputs[0])


# ------------------------------------------------------------------ the horned moon
def moonstone():
    """milk and water: pale, lit from inside, a blue sheen that wanders over it"""
    m = B.Mat('moonstone')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.7, 'Detail': 7.0, 'Roughness': .62, 'Distortion': 1.4}).outputs[0]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .4}).outputs['Facing']
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .8), m.math('MULTIPLY', fr, .3)), [(.26, hexc('3a4a9a')), (.46, hexc('7a8ccc')), (.62, hexc('b8c0e4')), (.85, hexc('6abce0'))])
    vein = m.math('POWER', m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.math('ABSOLUTE', m.math('SUBTRACT', n, .5)), 22.0)), 0.0), 2.0)
    e = m.math('MULTIPLY', m.math('ADD', m.math('ADD', .16, m.math('MULTIPLY', vein, 1.0)), m.math('MULTIPLY', m.math('POWER', fr, 3.0), .8)), m.n('ShaderNodeObjectInfo').outputs['Alpha'])
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .10, 'IOR': 1.54, 'Transmission Weight': .25, 'Subsurface Weight': .5, 'Subsurface Radius': (.6, .8, 1.0), 'Subsurface Scale': .12, 'Coat Weight': 1.0, 'Coat Roughness': .03,
                                                      'Emission Color': m.ramp(vein, [(.0, hexc('6a8cff')), (1.0, hexc('9af4ff'))]), 'Emission Strength': e}).outputs[0])


def crescent(name, mat, silver, c=.27, R=.78, thick=.15, n=150):
    """horns up, 1 unit in radius, in the plane x-z; ground from both sides to an edge. its rims are bound in silver"""
    a = np.linspace(-math.pi, math.pi, 4001)
    b = c * np.cos(a)                                                        # how far the inner circle lies along this ray (its middle is c above)
    r = -b + np.sqrt(np.maximum(b * b - c * c + R * R, 0))
    ok = a[r < .995]
    a = np.linspace(ok[0], ok[-1], n)
    b = c * np.cos(a)
    r = np.minimum(-b + np.sqrt(np.maximum(b * b - c * c + R * R, 0)), 1)
    d = np.stack([np.sin(a), -np.cos(a)], 1)
    w = 1 - r
    V, rows = [], []
    for q, y in ((0, 0), (.30, -.62), (.58, -1.0), (.80, -.55), (1, 0), (.80, .55), (.58, 1.0), (.30, .62)):
        p = d * (r + w * q)[:, None]
        rows.append(np.stack([p[:, 0], y * thick * np.clip(w / .47, 0, 1) ** .8, p[:, 1]], 1))
    V = np.concatenate(rows)
    F = [(i * n + j, i * n + j + 1, ((i + 1) % 8) * n + j + 1, ((i + 1) % 8) * n + j) for i in range(8) for j in range(n - 1)]
    o = B.mesh(name, V, F, mat, True)
    e = o.modifiers.new('e', 'EDGE_SPLIT')
    e.split_angle = math.radians(16)
    rim = []
    for q in (0, 1):
        p = d * (r + w * q)[:, None]
        t = Root(f'{name}{q}', silver, n, 10, 3 + q, 0, 0, 0, 1, 40, 0, .25)
        t.lay(np.stack([p[:, 0], 0 * a, p[:, 1]], 1), .022 * np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 12, .1, 1), 0)
        rim.append(t.o)
    return [o] + rim


def moon(quick):
    """the same moon turned a little further in every picture, -1..1"""
    px = S.scene(120, 120, 60, 60, quick, samples=40, bounces=6, px=2)
    dusk(1.1)
    parts = crescent('cr', moonstone(), S.steel('silver', hexc('c8d4f0'), .16, .4, scale=3.0, glow=hexc('5ff5ff')))

    def update(q):
        M = Matrix.Scale(47, 4) @ Matrix.Rotation(q * .62, 4, 'Z') @ Matrix.Rotation(-.16, 4, 'X')
        for o in parts:
            o.matrix_world = M
            o.color = (1, 1, 1, .50 if o is parts[0] else .08)
    ts, im = S.run(np.linspace(-1, 1, 13), update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the snare
def snare(near):
    """time: 0..1 the horns come up and close; 10..11 once round while they hold; 20..21 they let go"""
    def f(quick):
        import sicklehorn as V
        px = S.scene(*V.SNAREBOX, quick, tilt=ELEV, samples=30, bounces=3, px=2)
        dusk()
        hold_floor()
        mat, soil = bone_horn(), S.stone('soil', hexc('08060e'), hexc('1c1626'), hexc('54465f'), .14)
        H = [(Root(f'h{i}', mat, V.NH, 34, 20 + i, 2, .5, .16, 8, 120, 1, .55), [Root(f't{i}{j}', mat, 34, 18, 40 + 3 * i + j, 0, .3, 0, 4, 40, 0, .4) for j in range(2)], i) for i in range(6)]
        r = random.Random(3)
        cl = [(S.plate(f'c{i}', r.uniform(4.5, 8), r.uniform(2.5, 4), soil, i, 7), i % 6, r.uniform(0, 6.28), r.uniform(5, 10), r.uniform(.4, 1.0), r.uniform(0, 6)) for i in range(30)]

        def update(q):
            up, ph, off = (q, 0, 0) if q < 5 else (1, q - 10, 0) if q < 15 else (1, 0, q - 20)
            light = 1.0 + .35 * math.sin(2 * math.pi * ph) + 1.8 * math.exp(-((up - .85) / .16) ** 2) * (q < 5)
            for main, tn, i in H:
                show = (V.HORNS[i][2] > 0) == near
                g = V.horn_up(i, up)
                P, W = V.horn3(i, g, math.sin(2 * math.pi * ph + i) * (5 < q < 15), off)
                main.lay(P, W * (g > .03) + .01, light * (1 - .8 * off))
                main.o.visible_camera = show
                T, N, M = frames(P)
                for j, o in enumerate(tn):                                    # small tines on its outer side
                    c = int((.40, .62)[j] * (V.NH - 1))
                    s = clamp((g - .45 - .2 * j) * 3.2) * V.HORNS[i][3] * (.25, .15)[j]
                    out = np.array([P[c, 0], P[c, 1], 0.0])
                    out /= np.linalg.norm(out) + 1e-6
                    e = np.linspace(0, 1, 34)[:, None]
                    o.lay(P[c] + (out * .95 + T[c] * .10 + np.array([0, 0, .05])) * e * s + np.array([0, 0, .50]) * e ** 2.2 * s, W[c] * .62 * (1 - e[:, 0]) ** .7 * (s > .5) + .01, light * (1 - .8 * off))
                    o.o.visible_camera = show
            for o, i, a, rad, lean, sp in cl:
                g = out3(clamp(V.horn_up(i, up) * 3)) * (1 - smooth(clamp(off * 1.6)))
                x, y = V.HORNS[i][1:3]
                tilt_out(o, Vector((x + math.cos(a) * rad * g, -y / FL + math.sin(a) * rad * 1.3 * g, -2.5 + 3.5 * g)), a, -lean * g, sp, max(.01, g))
                o.visible_camera = (y > 0) == near
        ts, im = S.run(V.SNARE_POSES, update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ Crescent Gore
def tines(near):
    def f(quick):
        import sicklehorn as V
        px = S.scene(*V.GOREBOX, quick, tilt=ELEV, samples=22, bounces=3, px=1.25)
        dusk()
        hold_floor()
        mat, soil = bone_horn(hot=.8), S.stone('soil', hexc('08060e'), hexc('1c1626'), hexc('54465f'), .10, hexc('5ff5ff'), 1.0)
        r = random.Random(6)
        T_ = []
        for i, q in enumerate(V.TINES):
            if (q[1] > 8) != near:
                continue
            small = [Root(f's{i}{j}', mat, 34, 18, 100 + 4 * i + j, 0, .3, 0, 5, 50, 0, .4) for j in range(3)]
            pl = [(S.plate(f'p{i}{j}', r.uniform(8, 15), r.uniform(4, 7), soil, 9 * i + j, 7), (j + r.uniform(-.3, .3)) * math.tau / 8, r.uniform(12, 20), r.uniform(.5, 1.15), r.uniform(0, 6)) for j in range(8)]
            T_.append((Root(f'm{i}', mat, V.NH, 36, 60 + i, 2, .5, .18, 11, 170, 2, .55), small, pl, q, i))

        def update(t):
            for main, small, pl, q, i in T_:
                x, y, h, b, sd = q
                g = out3(clamp((t - b) / .12)) * (1 + .05 * math.exp(-((t - b - .13) / .03) ** 2))
                sink = smooth(clamp((t - .62 - .03 * (i % 4)) / .46))
                P, W = V.tine3(q, g)
                P[:, 2] -= h * .75 * sink
                light = .55 + 2.0 * math.exp(-max(0, t - b) * 6) * (t > b)
                main.lay(P, W * (g > .04) + .01, light)
                T, N, M = frames(P)
                for j, o in enumerate(small):
                    c = int((.30, .50, .68)[j] * (V.NH - 1))
                    s = clamp((g - .30 - .12 * j) * 2.6) * h * (.34, .26, .19)[j] * (h > (0, 80, 95)[j])
                    e = np.linspace(0, 1, 34)[:, None]
                    sg = (1, -1, 1)[j]
                    d = np.array([.86 * sg, (-.55, -.35, .5)[j], .18])
                    o.lay(P[c] + d * e * s + np.array([.10 * sg, 0, .78]) * e ** 2.0 * s, W[c] * .66 * (1 - e[:, 0]) ** .7 * (s > .5) + .01, light)
                for o, a, rad, lean, sp in pl:
                    u = out3(clamp((t - b + .01) / .14))
                    up = .4 * math.sin(math.pi * clamp((t - b) / .30))
                    tilt_out(o, Vector((x - 4 + math.cos(a) * rad * (.55 + .45 * u), -y / FL + math.sin(a) * rad * 1.35 * (.55 + .45 * u), -5 + 7 * u + 16 * up - 14 * sink)), a, -lean * u, sp, max(.01, min(1, u)))
                    o.color = (1, 1, 1, 1.4 * math.exp(-max(0, t - b) * 5))
        ts, im = S.run(V.JOBS['sicklehorn-gore']['ts'], update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ mushrooms
def shroom_mats():
    def one(name, stops, glow, k0, k1):
        m = B.Mat(name)
        k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
        n = m.n('ShaderNodeTexNoise', {'Vector': attr(m, 'rest').outputs['Vector'], 'Scale': 4.0, 'Detail': 5.0}).outputs[0]
        col = m.ramp(m.math('ADD', m.math('MULTIPLY', k.outputs[1], .75), m.math('MULTIPLY', n, .3)), stops)
        e = m.math('ADD', k0, m.math('MULTIPLY', m.math('POWER', k.outputs[1], 3.0), k1))
        e = m.math('ADD', e, m.math('MULTIPLY', k.outputs[2], .9))
        return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .28, 'Subsurface Weight': .5, 'Subsurface Radius': (.3, .7, 1.0), 'Subsurface Scale': .3, 'Coat Weight': .6, 'Coat Roughness': .1, 'Emission Color': glow, 'Emission Strength': e}).outputs[0])
    return (one('cap', [(.15, hexc('3a1c8a')), (.50, hexc('1a7ac8')), (.90, hexc('8af4ff'))], hexc('3ad0ff'), .10, .9), one('gills', [(.0, hexc('8af4ff')), (1.0, hexc('dcfdff'))], hexc('7af4ff'), .8, 1.0),
            one('stalk', [(.1, hexc('6a7ab8')), (.8, hexc('dce8ff'))], hexc('5ad8ff'), .06, .6))


def shrooms(quick):
    """five little groups, their feet at the origin"""
    px = S.scene(48, 40, 24, 32, quick, tilt=ELEV, samples=36, bounces=4, px=2)
    dusk()
    hold_floor()
    mats = shroom_mats()
    G = []
    r = random.Random(4)
    for i in range(5):
        g = []
        for j in range(1 + (i * 2) % 3 + (i > 2)):
            t = Toad(f'{i}{j}', mats, r.uniform(.7, 1.0), r.uniform(1.6, 2.6), 10 * i + j)
            s = (6.4, 4.2, 3.4, 2.8)[j]
            t.pose(.1, r.uniform(-.25, .25), s)
            for o in t.parts:
                o.matrix_world = Matrix.Translation(((0, 9, -8, 3)[j], (0, 4, 6, -12)[j], 0))
            g.append(t)
        G.append(g)

    def update(i):
        for j, g in enumerate(G):
            for t in g:
                t.show(j == i)
    ts, im = S.run(range(5), update, False)
    return ts, px, im


SCENES = {'sickle-moon': moon, 'sickle-snare-far': snare(False), 'sickle-snare-near': snare(True), 'sickle-tines-far': tines(False), 'sickle-tines-near': tines(True), 'sickle-shrooms': shrooms}
