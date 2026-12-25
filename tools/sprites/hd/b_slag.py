"""Ancient Forge Guardian: the pool of slag his breath leaves, black crust drifting on it. And the broken pieces all the bosses of this round throw about."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_ground import hold_floor
from b_roots import ELEV, tilt_out
from kit import TAU, clamp, hexc, out3, sample


def furnace_light(k=1.0):
    S.sky(hexc('ffd0a0') * .34 * k, hexc('8a3a18') * .34 * k, hexc('2a0a04'), 1.0)
    B.light('SUN', (-70, -70, 95), hexc('ffe0c0'), 2.6 * k)
    B.light('SUN', (80, 40, 40), hexc('ff7a2a'), 1.8 * k)


def crust(name='crust', scale=.05):
    """cooled slag: black, blistered, its seams still alight. object colour alpha = how hot, red = how far it is through"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale, 'Detail': 10.0, 'Roughness': .68, 'Distortion': .5}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 6, 'Detail': 6.0, 'Roughness': .72}).outputs[0]
    bend = m.n('ShaderNodeVectorMath', {0: m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': scale * 2, 'Detail': 5.0}).outputs[1], 1: (.8 / scale,) * 3}, operation='MULTIPLY').outputs[0]
    cr = m.n('ShaderNodeTexVoronoi', {'Vector': m.n('ShaderNodeVectorMath', {0: co, 1: bend}, operation='ADD').outputs[0], 'Scale': scale * 1.5}, feature='DISTANCE_TO_EDGE').outputs[0]
    crk = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', cr, 9.0)), 0.0)
    col = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .65), m.math('MULTIPLY', f, .35)), [(.32, hexc('080403')), (.52, hexc('241410')), (.72, hexc('5e3c2e')), (.92, hexc('a07860'))])
    # the lower a face looks, the more of the glow below it shows
    nz = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
    low = m.math('MAXIMUM', m.math('SUBTRACT', .42, nz), 0.0)
    e = m.math('MULTIPLY', m.math('ADD', m.math('MULTIPLY', m.math('POWER', crk, 2.0), .9), m.math('MULTIPLY', low, .55)), m.n('ShaderNodeObjectInfo').outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', m.math('ADD', n, m.math('MULTIPLY', f, .5)), m.math('MULTIPLY', crk, .5)), 'Strength': 1.0, 'Distance': 2.0})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .55, 'Coat Weight': .3, 'Coat Roughness': .3, 'Normal': bp.outputs[0], 'Emission Color': m.ramp(e, [(.0, hexc('ff1e02')), (.5, hexc('ff4a08')), (1.0, hexc('ff8a1e'))]), 'Emission Strength': e}).outputs[0])


def melt():
    """iron still liquid. object colour red = time, alpha = heat"""
    m = B.Mat('melt')
    co = m.n('ShaderNodeTexCoord').outputs['Object']
    oi = m.n('ShaderNodeObjectInfo')
    t = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']}).outputs[0]
    p = m.n('ShaderNodeVectorMath', {0: co, 1: m.n('ShaderNodeCombineXYZ', {0: 0.0, 1: 0.0, 2: m.math('MULTIPLY', t, 34.0)}).outputs[0]}, operation='ADD').outputs[0]
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': p, 'Scale': (1, .5, 1)}).outputs[0], 'Scale': .055, 'Detail': 6.0, 'Roughness': .6, 'Distortion': 1.8}).outputs[0]
    e = m.ramp(n, [(.30, hexc('8a0c02')), (.46, hexc('ff3c06')), (.58, hexc('ff8a1a')), (.74, hexc('ffd870'))])
    s = m.math('MULTIPLY', m.math('ADD', .35, m.math('MULTIPLY', m.math('POWER', n, 2.0), 7.0)), oi.outputs['Alpha'])
    bp = m.n('ShaderNodeBump', {'Height': n, 'Strength': .5, 'Distance': 3.0})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('200402'), 'Roughness': .18, 'Normal': bp.outputs[0], 'Emission Color': e, 'Emission Strength': s}).outputs[0])


def pool(quick):
    import furnace as V
    px = S.scene(*V.POOLBOX, quick, tilt=ELEV, samples=24, bounces=3, px=1.5)
    furnace_light()
    hold_floor(-1.0)
    lava, skin = melt(), crust()
    r = random.Random(7)
    # the pool itself: a low dome with a ragged shore
    nr, na = 26, 120
    Q, A = np.meshgrid(np.linspace(0, 1, nr), np.arange(na) * TAU / na, indexing='ij')
    F = [(i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na) for i in range(nr - 1) for j in range(na)]
    o = B.mesh('pool', np.zeros((nr * na, 3)), F, lava, True)
    shore = 1 + .34 * (sample('cloud', (A / TAU * 2).astype(np.float32), np.full_like(A, .3).astype(np.float32), 5) - .5) + .10 * (sample('fine', (A / TAU * 3).astype(np.float32), np.full_like(A, .6).astype(np.float32), 6) - .5)
    fl = []
    for i in range(32):
        a, q = r.uniform(0, TAU), math.sqrt(r.random())
        fl.append((S.plate(f'c{i}', r.uniform(10, 19) * (1.15 - .4 * q), r.uniform(3.0, 5.5), skin, i, 7), a, q * .95, r.uniform(-.5, .5), r.uniform(0, 6), r.uniform(.02, .9) * (1.15 - .75 * q), r.uniform(-.06, .06)))
    rim = [(S.rock(f'r{i}', r.uniform(3.5, 8.0), skin, i, .62, 2), TAU * (i + r.uniform(-.3, .3)) / 40, r.uniform(.97, 1.10)) for i in range(40)]

    def update(t):
        k, cool = V.pool_state(t)
        R = shore * V.PR * k
        o.data.vertices.foreach_set('co', np.stack([np.cos(A) * R * Q, np.sin(A) * R * Q * .92, 4.0 * (1 - Q ** 3) * k + .8 * np.sin(A * 3 + t * 5) * Q * (1 - Q) - 1.0 * Q ** 6], -1).astype(np.float32).ravel())
        o.data.update()
        o.color = (t * .5, 1, 1, 1.15 - .55 * cool)
        for p, a, q, lean, sp, b, dr in fl:                                  # crust forms from the shore inwards, tips and closes up
            u = out3(clamp((t - .10 - b) / .30))
            aa = a + dr * t
            j = int(aa / TAU * na) % na
            d = q * R[0, j] * .93
            tilt_out(p, Vector((math.cos(aa) * d, math.sin(aa) * d * .92, 3.2 * (1 - q ** 3) - 2.0 + 3.4 * u + .8 * math.sin(t * 7 + sp))), a, lean * .45 * (1 - .6 * cool) + .10 * math.sin(t * 5 + sp), sp, max(.01, u * (1 + .18 * cool)))
            p.color = (1, 1, 1, 1.35 * (1 - .72 * cool))
        for p, a, q in rim:
            j = int(a / TAU * na) % na
            d = R[0, j] * q
            p.matrix_world = Matrix.Translation((math.cos(a) * d, math.sin(a) * d * .92, .5)) @ Matrix.Rotation(a * 5, 4, 'Z')
            p.color = (1, 1, 1, 1.5 * (1 - .75 * cool))
            p.hide_render = k < .2
    ts, im = S.run(V.JOBS['furnace-slag']['ts'], update, quick)
    return ts, px, im


# ------------------------------------------------------------------ broken pieces
def rubble(quick):
    """kinds x three forms x twelve poses, all of radius 8: torn soil, cream stone, dead root and black earth, hot slag. In the order of titan.KINDS"""
    px = S.scene(26, 26, 13, 13, quick, samples=22, bounces=2, px=2)
    from b_drill import cream
    from b_roots import turf
    mats = [turf('soil', ('2c4a14', '5a7a24', '9cb03e'), ('140c0a', '46301e', '8a6a44')), cream(), S.stone('rot', hexc('08060c'), hexc('2a2432'), hexc('74687e'), .16), crust(scale=.075)]
    P = [[S.rock(f'{k}{j}', 8, m, 10 * k + j, (.8, .62, .72)[j], 3) for j in range(3)] for k, m in enumerate(mats)]
    state = [None]

    def update(i):
        k, q = divmod(int(i), 36)
        j, a = divmod(q, 12)
        if state[0] != k:
            state[0] = k
            for o in list(bpy.data.objects):
                if o.type == 'LIGHT':
                    bpy.data.objects.remove(o)
            if k == 2:
                S.sky(hexc('b8c4ff') * .50, hexc('5a3a9a') * .42, hexc('0a0418'), 1.0)
                B.light('SUN', (-70, -70, 90), hexc('e4e0ff'), 4.0)
                B.light('SUN', (80, 50, 40), hexc('4ad8ff'), 3.0)
            elif k == 3:
                furnace_light(1.2)
            else:
                S.sky(hexc('dcecff') * .60, hexc('9ab070') * .34, hexc('1c1808') * .8, 1.0)
                B.light('SUN', (-70, -70, 95), hexc('fff0d8'), 4.4)
        for kk, row in enumerate(P):
            for jj, o in enumerate(row):
                o.hide_render = (kk, jj) != (k, j)
        P[k][j].matrix_world = Euler((a * TAU / 12, .4 + .6 * math.sin(a * TAU / 12), .3 * math.cos(a * TAU / 12))).to_matrix().to_4x4()
        P[k][j].color = (1, 1, 1, 1.6)
    ts, im = S.run(range(144), update, quick)
    return ts, px, im


SCENES = {'furnace-pool': pool, 'boss-rubble': rubble}
