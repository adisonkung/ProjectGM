"""Forest Oblivion, the two skills of the ground: the mouth that opens in it, with fangs of dead root worn to bone at their points and the crust that breaks
inwards round them; and the drowned birches that stand in the black mere."""
import math
import random

import numpy as np
from mathutils import Vector

import solid as B
import studio as S
from b_beasts import mix
from b_ground import hold_floor
from b_roots import ELEV, FL, Root, attr, frames, night, tilt_out, winding, wood
from kit import clamp, hexc


def fang_mat():
    """dead root that turns to worn bone; the light of the core lies in its clefts. object colour alpha = that light"""
    m = B.Mat('fang')
    k = m.n('ShaderNodeSeparateXYZ', {0: attr(m, 'k').outputs['Vector']})
    cleft, u = k.outputs[0], k.outputs[1]
    co = attr(m, 'rest').outputs['Vector']
    gr = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.34, .34, .040)}).outputs[0], 'Scale': 1.0, 'Detail': 9.0, 'Roughness': .68}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .5, 'Detail': 5.0, 'Roughness': .7}).outputs[0]
    root = m.ramp(m.math('ADD', m.math('MULTIPLY', gr, .85), m.math('MULTIPLY', f, .15)), [(.30, hexc('07050b')), (.50, hexc('241c2e')), (.70, hexc('6e5f7e'))])
    tooth = m.ramp(m.math('ADD', m.math('MULTIPLY', gr, .7), m.math('MULTIPLY', u, .3)), [(.30, hexc('4a3a44')), (.52, hexc('a89a98')), (.74, hexc('f0e8dc'))])
    q = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', m.math('ADD', u, m.math('MULTIPLY', m.math('SUBTRACT', gr, .5), .9)), .46), 5.0), 0.0), 1.0)
    col = mix(m, q, root, tooth)
    col = mix(m, m.math('MULTIPLY', cleft, .8), col, hexc('050308'))
    e = m.math('MULTIPLY', m.math('MULTIPLY', m.math('POWER', cleft, 2.0), m.math('SUBTRACT', 1.1, u)), m.math('MULTIPLY', m.n('ShaderNodeObjectInfo').outputs['Alpha'], 1.6))
    bp = m.n('ShaderNodeBump', {'Height': m.math('ADD', gr, m.math('MULTIPLY', f, .3)), 'Strength': .8, 'Distance': 1.6})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': m.math('SUBTRACT', .66, m.math('MULTIPLY', q, .30)), 'Coat Weight': m.math('MULTIPLY', q, .5), 'Coat Roughness': .2, 'Normal': bp.outputs[0],
                                                      'Emission Color': m.ramp(u, [(.0, hexc('8a3cff')), (.6, hexc('3ad0ff'))]), 'Emission Strength': e}).outputs[0])


def mouth(near):
    """time: 100 + t while it is only a warning, t in the bite"""
    def f(quick):
        import oblivion2 as V
        px = S.scene(*V.MAWBOX, quick, tilt=ELEV, samples=20, bounces=3, px=1.25)
        night(.95)
        # the ground hides what is under it, but not inside the mouth: there it is only too dark to see further down
        n = 90
        a = np.arange(n) * math.tau / n
        ring = lambda k: np.stack([np.cos(a) * V.RX * k, np.sin(a) * V.RY * k / FL, a * 0], 1)
        for o in (B.mesh('ground', np.concatenate([ring(1.03), ring(20)]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), B.mesh('deep', np.concatenate([ring(1.10) - (0, 0, 17), [(0, 0, -17)]]), [(i, (i + 1) % n, n) for i in range(n)])):
            o.is_holdout = True
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        mat, thin = fang_mat(), wood('rotthin', hexc('060409'), hexc('1c1624'), hexc('5c5068'), hexc('6ae8ff'), wet=.25)
        crust = S.stone('crust', hexc('040306'), hexc('17121e'), hexc('4a4056'), .07, hexc('8a3cff'), 1.0)
        G = []
        for q in V.FANGS + V.TEETH:
            if (q['y'] > 6) != near:
                continue
            big = q['h'] > 50
            i = q['i']
            main = Root(f'f{i}', mat, V.NF, 34 if big else 18, 50 + i, 3, .9, .30, q['w'], q['h'] * 1.5, 2)
            wind = [Root(f'w{i}{j}', thin, V.NF, 12, 90 + 3 * i + j, 2, 1.2, .2, 3, q['h'] * 1.5, 0) for j in range(2 if big else 0)]
            hook = [Root(f'h{i}{j}', mat, 16, 10, 200 + 4 * i + j, 0, 0, 0, 2, 14, 0, .3) for j in range(4 if big else 0)]
            rh = random.Random(i)
            G.append((q, main, wind, hook, [(rh.uniform(.14, .62), rh.uniform(0, 6.28), rh.uniform(9, 16)) for _ in hook]))
        r = random.Random(8)
        P_ = []
        for ring, (n, k0, s0, s1) in enumerate(((44, 1.04, 11, 19), (34, .93, 8, 14))):
            for i in range(n):
                a = math.tau * (i + r.uniform(-.35, .35)) / n
                y = math.sin(a) * V.RY * k0
                o = S.plate(f'p{ring}{i}', r.uniform(s0, s1), r.uniform(5, 9), crust, 60 * ring + i, 7)
                if (y > 6) == near:
                    P_.append((o, a, k0 * r.uniform(.97, 1.04), r.uniform(.25, .62) * (1 if ring else .7), r.uniform(0, 6), ring))
                else:
                    o.hide_render = True

        def update(c):
            warn = c >= 100
            t = c - 100 if warn else c
            for q, main, wind, hook, hk in G:
                up, shut, light, sink = V.fang_state(q, t, warn)
                P, W = V.fang3(q, up, shut, sink)
                main.lay(P, W * (up > .03) + .01, light)
                for j, o in enumerate(wind):
                    e = np.linspace(0, 1, V.NF)
                    o.lay(winding(P, W, j * 3.1 + q['i'], 1.7, 1.02), W * .26 * np.clip((.66 - e) / .2, 0, 1) ** .6 * (up > .1) + .01, light, t)
                T, N, M = frames(P)
                for o, (u, b, ln) in zip(hook, hk):
                    i = int(u * (V.NF - 1))
                    d = N[i] * math.cos(b) + M[i] * math.sin(b)
                    e = np.linspace(0, 1, 16)[:, None]
                    g = clamp((up - .35) * 3)
                    o.lay(P[i] + d * W[i] * .7 + (d * e + T[i] * e ** 2 * .7) * ln * g, W[i] * .30 * (1 - e[:, 0]) ** .8 * g + .01, light * .5)
            sink, close, lit = V.lip_state(t, warn)
            for o, a, k0, lean, sp, ring in P_:
                g = clamp(sink * 1.5 - .5 * ((a * 7) % 1))
                rr = k0 - .05 * g * ring
                tilt_out(o, Vector((math.cos(a) * V.RX * rr, -math.sin(a) * V.RY * rr / FL, 1.5 - (5 + 9 * ring) * g * (1 - close))), -math.atan2(math.sin(a) * V.RY / FL, math.cos(a) * V.RX), lean * g * (1 - close), sp, 1.0)
                o.color = (1, 1, 1, lit)
        ts, im = S.run([100 + t for t in V.JOBS['oblivion-maw-warn']['ts'] if t > .25] + list(V.JOBS['oblivion-maw']['ts']), update, quick)
        return ts, px, im
    return f


# ------------------------------------------------------------------ the drowned birches
def birch_bark():
    m = B.Mat('birch')
    co = attr(m, 'rest').outputs['Vector']
    n = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeMapping', {'Vector': co, 'Scale': (.05, .05, .42)}).outputs[0], 'Scale': 1.0, 'Detail': 6.0, 'Roughness': .62}).outputs[0]
    f = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': .30, 'Detail': 7.0, 'Roughness': .7}).outputs[0]
    col = m.ramp(f, [(.30, hexc('4a4658')), (.50, hexc('9a96a8')), (.70, hexc('d8d6de'))])
    scar = m.math('MINIMUM', m.math('MAXIMUM', m.math('MULTIPLY', m.math('SUBTRACT', n, .53), 14.0), 0.0), 1.0)                            # black bands across it
    col = mix(m, m.math('MULTIPLY', scar, .92), col, hexc('0c0a12'))
    low = m.math('MAXIMUM', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeNewGeometry').outputs['Position']}).outputs[2], .045)), 0.0)
    col = mix(m, m.math('MINIMUM', m.math('MULTIPLY', low, 1.4), 1.0), col, hexc('0a0812'))                                               # rotten where the water stands
    bp = m.n('ShaderNodeBump', {'Height': m.math('SUBTRACT', f, m.math('MULTIPLY', scar, .6)), 'Strength': .7, 'Distance': 1.0})
    return m.surface(m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .55, 'Coat Weight': .35, 'Coat Roughness': .2, 'Normal': bp.outputs[0]}).outputs[0])


def birches(quick):
    """one tree in every picture, its foot at the origin"""
    import oblivion2 as V
    px = S.scene(*V.BIRCHBOX, quick, tilt=ELEV, samples=34, bounces=3, px=1.5)
    night(1.05)
    hold_floor()
    mat, rag = birch_bark(), wood('rag', hexc('0a0812'), hexc('2a2a3a'), hexc('6a7088'), hexc('6ae8ff'))
    sets = []
    for i, (x, y, h, w, lean, sd) in enumerate(V.TREES):
        r = np.random.default_rng(sd + 3)
        H = h / math.cos(ELEV)
        out = []

        def limb(p0, d, ln, w0, depth, seed):
            k = np.linspace(0, 1, 60 if depth == 0 else 30)
            d = d / np.linalg.norm(d)
            a, b = r.uniform(-1, 1, 3), r.uniform(-1, 1, 3)
            droop = np.array([0, 0, -.10 if depth else 0]) * ln
            P = p0 + d * (k * ln)[:, None] + (a * (np.sin(k * 4.5) * .045)[:, None] + b * (np.sin(k * 10 + seed) * .018)[:, None]) * ln * (1 if depth else .8) + droop * (k ** 2)[:, None]
            W = w0 * (1 - (.62 if depth == 0 else .92) * k) * np.clip((1.004 - k) * 40, .12, 1) ** .5 + .12
            if depth == 0:
                W = W * (1 + .55 * np.exp(-k / .05))
            o = Root(f't{i}{len(out)}', mat, len(k), (26, 14, 8, 6)[depth], int(r.integers(999)), 2 if depth == 0 else 0, .4, .12, w0, ln, 2 if depth == 0 else 0, .7)
            o.lay(P, W)
            out.append(o.o)
            if depth < 3:
                m = (8, 4, 2)[depth]
                for j in range(m):
                    u = r.uniform(.36 if depth == 0 else .25, .97)
                    c = int(u * (len(k) - 1))
                    t = P[min(c + 1, len(k) - 1)] - P[max(c - 1, 0)]
                    t = t / np.linalg.norm(t)
                    s = np.cross(t, r.normal(size=3))
                    s /= np.linalg.norm(s)
                    limb(P[c], t * r.uniform(.35, .8) + s * r.uniform(.6, 1.0), ln * r.uniform(.20, .38) * (1.15 - .5 * u if depth == 0 else 1.1), W[c] * r.uniform(.40, .62), depth + 1, float(r.uniform(0, 6)))
            if depth in (1, 2) and r.random() < .55:                          # rags of weed hang from the boughs
                c = int(r.uniform(.3, .95) * (len(k) - 1))
                q = np.linspace(0, 1, 24)
                l2 = r.uniform(8, 24)
                g = Root(f'g{i}{len(out)}', rag, 24, 6, int(r.integers(999)), 0, 0, 0, 1, l2, 0, .8)
                g.lay(P[c] + np.stack([1.6 * np.sin(q * 5 + c), 0 * q, -q * l2], 1), (.9 + .5 * np.sin(q * 9)) * (1 - q) ** .6 + .05)
                out.append(g.o)
        limb(np.array([0, 0, -5.0]), np.array([math.sin(lean), r.uniform(-.06, .06), math.cos(lean)]), H, w * .92, 0, 0.0)
        for j in range(5):                                                    # its feet
            a = math.tau * (j + r.uniform(-.3, .3)) / 5
            q = np.linspace(0, 1, 26)
            o = Root(f'r{i}{j}', mat, 26, 12, 300 + 9 * i + j, 0, .5, 0, w * .4, 26, 0, .7)
            R = w * .5 + q * r.uniform(8, 16)
            o.lay(np.stack([np.cos(a) * R, np.sin(a) * R, 7 * (1 - q) ** 2 - 3 * q - 1], 1), w * .52 * (1 - q) ** .8 + .05)
            out.append(o.o)
        sets.append(out)

    def update(i):
        for j, s in enumerate(sets):
            for o in s:
                o.hide_render = j != i
    ts, im = S.run(range(len(sets)), update, False)
    return ts, px, im


SCENES = {'oblivion-mouth-far': mouth(False), 'oblivion-mouth-near': mouth(True), 'oblivion-birches': birches}
