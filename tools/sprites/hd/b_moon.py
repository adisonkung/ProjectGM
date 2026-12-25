"""Alpha Wolf. The full moon as a ball of old rock with its seas and craters, the row of black firs that stands before it and bows to the howl, splinters
of moon glass, the three hooks of it that go through a hero, and the mane of cold light every wolf wears that heard the order."""
import math
import random

import numpy as np
from mathutils import Euler, Matrix

import solid as B
import studio as S
from b_ground import ball, hold_floor
from b_roots import ELEV, FL, UP, Root, attr
from kit import TAU, hexc, sample


def _s(kind, x, y, seed):
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    n = len(x)
    pad = -n % 1024
    return sample(kind, np.pad(x, (0, pad)).reshape(-1, 1024), np.pad(y, (0, pad)).reshape(-1, 1024), seed).ravel()[:n]


# ------------------------------------------------------------------ the moon
def rock_ball(quick):
    """the moon itself, radius 1: seas, craters, rays of bright dust"""
    r = np.random.default_rng(7)
    m = B.Mat('moon')
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    f = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': 7.0, 'Detail': 9.0, 'Roughness': .7}).outputs[0]
    col = m.ramp(m.math('ADD', k.outputs[0], m.math('MULTIPLY', m.math('SUBTRACT', f, .5), .35)), [(.10, hexc('8a93b0')), (.42, hexc('c4c4cc')), (.70, hexc('efe8d8')), (1.0, hexc('fffdf4'))])
    bp = m.n('ShaderNodeBump', {'Height': f, 'Strength': .5, 'Distance': .03})
    m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .95, 'Specular IOR Level': .1, 'Normal': bp.outputs[0], 'Emission Color': col, 'Emission Strength': .22}).outputs[0])
    o = ball('moon', (0, 0, 0), 1, m.m, sub=8 if not quick else 7)
    n = len(o.data.vertices)
    P = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get('co', P)
    P = P.reshape(-1, 3)
    P /= np.linalg.norm(P, axis=1, keepdims=True)
    h, bright = np.zeros(n), np.zeros(n)
    # seas: dark, flat, a little lower
    sea = np.zeros(n)
    for c, q in (((-.42, -.80, .42), .36), ((.12, -.86, .50), .26), ((-.55, -.80, -.05), .34), ((.42, -.86, .22), .20), ((-.18, -.95, .02), .22), ((.62, -.72, -.05), .16), ((-.30, -.80, -.45), .20)):
        c = np.array(c) / np.linalg.norm(c)
        d = np.linalg.norm(P - c, axis=1) + .16 * (_s('cloud', P[:, 0] * .7 + .3, P[:, 2] * .7 + .1, 5) - .5) * 2
        sea = np.maximum(sea, np.clip((q * 1.15 - d) / .09, 0, 1))
    # craters: a bowl, a raised lip, and young ones throw bright rays
    for i in range(1500):
        c = r.normal(size=3)
        c /= np.linalg.norm(c)
        q = .012 + .13 * r.random() ** 9
        d = np.linalg.norm(P - c, axis=1) / q
        near = d < 2.2
        if not near.any():
            continue
        dn = d[near]
        old = 1 - .8 * sea[near] * (q < .06)
        deep = .20 if q < .05 else .11
        h[near] += q * old * (np.where(dn < 1, -deep * (1 - dn ** 2.6) + deep * .45 * dn ** 8, deep * .45 * np.exp(-(np.abs(dn - 1) / .22) ** 1.3)) + .04 * np.exp(-(dn / .14) ** 2) * (q > .06))
        bright[near] += .16 * np.exp(-((dn - 1) / .16) ** 2) * old
    for c, q in (((-.12, -.80, -.62), .055), ((.40, -.78, .52), .04), ((-.66, -.60, .44), .03)):
        c = np.array(c) / np.linalg.norm(c)
        d = np.linalg.norm(P - c, axis=1)
        u = np.cross(c, (0, 0, 1.0))
        u /= np.linalg.norm(u)
        a = np.arctan2(P @ np.cross(c, u), P @ u)
        ray = np.clip(_s('ridge', a / TAU * 5, d * .3, 8) - .42, 0, 1) * 2.0
        bright += np.exp(-d / .42) * (.10 + ray) * .55 + .5 * np.exp(-(d / q) ** 2)
        h += q * np.where(d < q, -.25 * (1 - (d / q) ** 2.4), .09 * np.exp(-(d - q) / (q * .3)))
    o.data.vertices.foreach_set('co', (P * (1 + 1.1 * h - .004 * sea)[:, None]).astype(np.float32).ravel())
    a = o.data.attributes.new('k', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.stack([.74 - .56 * sea + bright, sea, bright], -1).astype(np.float32).ravel())
    o.data.update()
    return o


def moon(quick):
    """one ball of radius 1 unit = 60 px, lit a little from the left so that its craters stand out"""
    px = S.scene(140, 140, 70, 70, quick, samples=48, bounces=2, px=2)
    S.sky(hexc('c8d8ff') * .20, hexc('9ab4ff') * .16, hexc('5a78c8') * .16, 1.0)
    B.light('SUN', (-62, -62, 46), hexc('fffaf0'), 4.2)
    rock_ball(quick).matrix_world = Matrix.Scale(60, 4)
    ts, im = S.run((0,), lambda t: None, False)
    return ts, px, im


# ------------------------------------------------------------------ the firs
def fir(name, mat, seed, h):
    """an old fir: whorls of boughs that hang and lift their tips, needles on both sides of each. returns object and its points at rest"""
    r = np.random.default_rng(seed)
    V, F, K = [], [], []
    nz, ns = 14, 7
    for i in range(nz):                                                      # the stem
        z = i / (nz - 1)
        for j in range(ns):
            a = TAU * j / ns
            q = h * .024 * (1 - z) ** .8 + .2
            V.append((math.cos(a) * q, math.sin(a) * q, z * h))
            K.append((0, 1, 0))
    for i in range(nz - 1):
        for j in range(ns):
            F.append((i * ns + j, i * ns + (j + 1) % ns, (i + 1) * ns + (j + 1) % ns, (i + 1) * ns + j))
    nw = 13 + int(h / 14)
    for w in range(nw):
        z = .10 + .88 * (w / (nw - 1)) ** .92
        R = h * (.27 * (1 - z) ** .82 + .012) * r.uniform(.86, 1.12)
        nb = max(5, int(12 * (1 - z) ** .4 + 2))
        a0 = r.uniform(0, 6)
        for b in range(nb):
            a = a0 + TAU * (b + r.uniform(-.22, .22)) / nb
            ln = R * r.uniform(.72, 1.12)
            m = 7
            c, s = math.cos(a), math.sin(a)
            drop = r.uniform(.30, .52)
            pts = [np.array([c * ln * u, s * ln * u, z * h - ln * drop * (u - .42 * u ** 2.4) * 1.25]) for u in np.linspace(0, 1, m)]
            side = np.array([-s, c, 0])
            for q in range(1, m):
                u = q / (m - 1)
                nl = ln * (.40 * (1 - .62 * u)) * r.uniform(.8, 1.2)
                for sg in (-1, 1):
                    for e in range(2):
                        p = pts[q] * (1 - e * .4) + pts[q - 1] * (e * .4)
                        d = side * sg * .80 + np.array([c, s, 0]) * .62 + np.array([0, 0, r.uniform(-.42, .02)])
                        tip = p + d * nl
                        back = pts[q - 1] * .6 + pts[q] * .4
                        i0 = len(V)
                        V += [tuple(p), tuple(back), tuple(tip)]
                        K += [(u * .55, 0, 1), (u * .4, 0, 1), (min(1, u * .55 + .55), 0, 1)]
                        F.append((i0, i0 + 1, i0 + 2))
    V = np.array(V)
    o = B.mesh(name, V, F, mat)
    at = o.data.attributes.new('k', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', np.array(K, np.float32).ravel())
    return o, V


def fir_mat():
    m = B.Mat('fir')
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': .10, 'Detail': 3.0}).outputs[0]
    col = m.ramp(m.math('ADD', k.outputs[0], m.math('MULTIPLY', m.math('SUBTRACT', n, .5), .7)), [(.05, hexc('050a16')), (.45, hexc('12284a')), (.80, hexc('3a64a0')), (1.0, hexc('b8d4ff'))])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .55, 'Specular IOR Level': .5})
    t = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    x = m.n('ShaderNodeMixShader', {0: .45})
    m.t.links.new(p.outputs[0], x.inputs[1])
    m.t.links.new(t.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


def moonlight(k=1.0):
    S.sky(hexc('7a9cff') * .34 * k, hexc('3a5ac0') * .30 * k, hexc('060a1c'), 1.0)
    B.light('SUN', (6, 86, 62), hexc('dce8ff'), 7.0 * k)                      # the moon stands behind them
    B.light('SUN', (-60, -80, 60), hexc('8fb0ff'), 1.5 * k)


def firs(quick):
    """time = how far they bow away from him, -1..1"""
    import alphawolf as V
    px = S.scene(*V.FIRBOX, quick, tilt=ELEV, samples=22, bounces=3, px=1.25)
    moonlight()
    hold_floor()
    mat = fir_mat()
    rock = S.stone('crag', hexc('060a18'), hexc('1c2c50'), hexc('7090c8'), .09)
    T_ = [(fir(f'f{i}', mat, sd, h / UP), x, y, h / UP, sd) for i, (x, y, h, sd) in enumerate(V.FIRS)]
    r = random.Random(4)
    for i in range(34):
        x = r.uniform(-205, 205)
        o = S.rock(f'r{i}', r.uniform(4, 13) * (1 if abs(x) > 60 else .55), rock, i, r.uniform(.5, .8), 3)
        o.matrix_world = Matrix.Translation((x, -(r.uniform(-20, -2)) / FL, -1)) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z')

    def update(b):
        for (o, P), x, y, h, sd in T_:
            u = np.clip(P[:, 2] / h, 0, 1)
            s = 1 if x > 0 else -1
            g = b * (.75 + .5 * ((sd * .37) % 1)) * math.exp(-abs(x) / 420)
            Q = P.copy()
            Q[:, 0] += s * g * h * .60 * u ** 1.7 + abs(g) * h * .03 * np.sin(P[:, 2] * .3 + P[:, 0] * .2)
            Q[:, 2] -= abs(g) ** 2 * h * .24 * u ** 2.2
            o.data.vertices.foreach_set('co', Q.astype(np.float32).ravel())
            o.data.update()
            o.matrix_world = Matrix.Translation((x, -y / FL, -1))
    ts, im = S.run(V.BOWS, update, quick)
    return ts, px, im


# ------------------------------------------------------------------ moon glass
def moon_glass(name='moonglass'):
    return S.gem(name, hexc('8fb0ff'), hexc('b8d4ff'), 1.5, .04, .72, veins=.6, core=.35, edge=.8, lines=1.5)


def cold(k=1.0):
    S.sky(hexc('dce8ff') * .55 * k, hexc('5a7cff') * .40 * k, hexc('0a1030'), 1.0, ((-2.35, .45, .16, .8, (8, 9, 11)), (-.75, .35, .12, .7, (3, 4.4, 8)), (-1.5, .8, .5, .10, (4, 5, 8)), (1.3, .8, .3, .3, (2, 2.4, 4))))
    B.light('SUN', (-70, -70, 90), hexc('f0f4ff'), 3.6 * k)
    B.light('SUN', (80, 50, 40), hexc('5b86ff'), 4.0 * k)


def splinters(quick):
    """four splinters turning over, twelve pictures each"""
    px = S.scene(40, 40, 20, 20, quick, samples=26, bounces=6, px=2)
    cold()
    g = moon_glass()
    P = [S.crystal(f's{i}', (18, 14, 16, 11)[i], (3.6, 4.2, 2.6, 3.4)[i], g, i + 3, .40, 5, .7, .3, double=True) for i in range(4)]

    def update(q):
        i, k = divmod(int(q), 12)
        for j, o in enumerate(P):
            o.hide_render = j != i
            o.matrix_world = Euler((k * TAU / 12, .5 + i * .8, .7 * math.sin(k * TAU / 12))).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -4))
            o.color = (1, 1, 1, .42)
    ts, im = S.run(range(48), update, quick)
    return ts, px, im


def claws(quick):
    """three hooks of moon glass follow each other down through him"""
    import alphawolf as V
    px = S.scene(*V.CLAWBOX, quick, samples=30, bounces=6, px=2)
    cold(1.1)
    g = moon_glass()
    H = [Root(f'h{i}', g, 70, 26, i + 3, 0, .2, 0, 6, 60, 0, .22) for i in range(3)]

    def update(t):
        for i, o in enumerate(H):
            P = V.cut_path(i)
            a, b, show = V.hook(i, t)
            if not show:
                o.lay(np.zeros((70, 3)), np.zeros(70))
                continue
            q = np.linspace(a, b, 70)
            j = np.arange(len(P))
            X, Y = np.interp(q * (len(P) - 1), j, P[:, 0]), np.interp(q * (len(P) - 1), j, P[:, 1])
            k = np.linspace(0, 1, 70)
            o.lay(np.stack([X, -10 - 5 * np.sin(k * 2.4), -Y], 1), 7.4 * np.sin(np.clip(k * .5 + .5, 0, 1) * math.pi) ** .8 * np.clip(k / .30, 0, 1) ** .8 + .08, flat=.62)
            o.o.color = (1, 1, 1, .55)
    ts, im = S.run([t for t in V.JOBS['alpha-claw']['ts'] if t < V.HOOKS], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ the mane of light
def ghost(name='ghost'):
    """cold light with a body: dark inside, bright where it is seen edge on, gone at the tips"""
    m = B.Mat(name)
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    u, f = k.outputs[1], k.outputs[2]
    fr = m.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    e = m.math('ADD', m.math('MULTIPLY', m.math('POWER', fr, 1.4), 2.6), m.math('ADD', .40, m.math('MULTIPLY', m.math('POWER', f, 3.0), 2.4)))
    col = m.ramp(u, [(.0, hexc('dce8ff')), (.35, hexc('7aa0ff')), (1.0, hexc('3a5cff'))])
    b = m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('0c1840'), 'Roughness': .3, 'Coat Weight': .6, 'Emission Color': col, 'Emission Strength': m.math('MULTIPLY', e, m.math('SUBTRACT', 1.15, m.math('MULTIPLY', u, .75)))})
    x = m.n('ShaderNodeMixShader', {0: m.math('MINIMUM', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, u), 2.2), .92)})
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1])
    m.t.links.new(b.outputs[0], x.inputs[2])
    return m.surface(x.outputs[0])


def mane(quick):
    """a loop: locks of light stream back from the neck and the spine"""
    import alphawolf as V
    px = S.scene(*V.MANEBOX, quick, samples=20, bounces=3, px=1.5)
    S.sky(hexc('dce8ff') * .3, hexc('5a7cff') * .2, hexc('0a1030'), 1.0)
    B.light('SUN', (-50, -80, 90), hexc('dce8ff'), 2.4)
    g = ghost()
    L_ = [(Root(f'l{i}', g, 46, 12, i, 0, .4, 0, 3, 46, 0, .3), q) for i, q in enumerate(V.LOCKS)]

    def update(t):
        for o, q in L_:
            P, W = V.lock(q, t / V.T0)
            o.lay(np.stack([P[:, 0], -q[7] * 6 + 0 * P[:, 0], -P[:, 1]], 1), W, flat=.55)
    ts, im = S.run([V.T0 * i / 24 for i in range(24)], update, quick)
    return ts, px, im


SCENES = {'alpha-moon': moon, 'alpha-firs': firs, 'alpha-splinters': splinters, 'alpha-hooks': claws, 'alpha-mane': mane}
