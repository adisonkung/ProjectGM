"""Grown things: Sylvara's living arrow with its thorn vines, and the tree that rises where it struck."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_arms import leaf_mesh, tube, vane
from b_beasts import mix
from b_ground import ball, hold_floor, join, turned
from kit import clamp, hexc, out3, prog, smooth


def room_green():
    S.sky(hexc('f4ffd8') * .7, hexc('5f8a34') * .36, hexc('0a1604'), 1.0, ((-2.3, .5, .14, .6, (6.6, 7, 5.4)), (-.6, .3, .2, .5, (3.2, 3.0, 1.2)), (1.4, .7, .3, .3, (2, 2.8, 1.6))))


def bark(name='bark', scale=.10, glow=hexc('b6ff5a')):
    return S.stone(name, hexc('1c0c04'), hexc('6e3f16'), hexc('d59a48'), scale, glow, .9)


def leafy(name='leaf'):
    """emerald blade, lime veins lit from inside. object colour: green = warmth (0 emerald .. 1 lime gold), alpha = light, red = opacity"""
    m = B.Mat(name)
    co = m.n('ShaderNodeTexCoord').outputs['Generated']
    sep = m.n('ShaderNodeSeparateXYZ', {0: co})
    U, V = sep.outputs[0], m.math('ABSOLUTE', m.math('SUBTRACT', sep.outputs[1], .5))
    oi = m.n('ShaderNodeObjectInfo')
    oc = m.n('ShaderNodeSeparateColor', {0: oi.outputs['Color']})
    rib = m.math('POWER', m.math('SUBTRACT', 1.0, m.math('MINIMUM', m.math('MULTIPLY', V, 14.0), 1.0)), 2.0)
    side = m.math('POWER', m.math('MAXIMUM', m.math('SINE', m.math('MULTIPLY', m.math('SUBTRACT', U, m.math('MULTIPLY', V, .8)), 44.0)), 0.0), 6.0)
    cold = m.ramp(U, [(.0, hexc('04592a')), (.5, hexc('10c24e')), (1.0, hexc('7dff6a'))])
    warm = m.ramp(U, [(.0, hexc('7fc414')), (.5, hexc('e2f02e')), (1.0, hexc('fff27a'))])
    col = mix(m, oc.outputs[1], cold, warm)
    e = m.math('MULTIPLY', m.math('ADD', m.math('ADD', rib, m.math('MULTIPLY', side, .5)), .22), oi.outputs['Alpha'])
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .32, 'Coat Weight': .5, 'Coat Roughness': .1, 'Emission Color': mix(m, rib, col, hexc('f4ffb0')), 'Emission Strength': e})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = m.n('ShaderNodeMixShader', {0: .40})
    m.t.links.new(p.outputs[0], mx.inputs[1])
    m.t.links.new(tr.outputs[0], mx.inputs[2])
    fin = m.n('ShaderNodeMixShader')
    m.t.links.new(oc.outputs[0], fin.inputs[0])
    m.t.links.new(m.n('ShaderNodeBsdfTransparent').outputs[0], fin.inputs[1])
    m.t.links.new(mx.outputs[0], fin.inputs[2])
    return m.surface(fin.outputs[0])


class Vine:
    """a thorned runner wound round the x axis, with a leaf here and there"""

    def __init__(self, i, mat, thorn, leaf, n=80, thorns=26):
        self.n = n
        self.o, self.put = tube(f'vine{i}', mat, n, 5)
        self.th = [S.crystal(f'th{i}{j}', 1, .17, thorn, i * 40 + j, .10, 5, .9, .006) for j in range(thorns)]
        self.lv = [leaf_mesh(f'lv{i}{j}', 1, leaf, .5, j) for j in range(6)]

    def wind(self, x0, x1, r, turns, phase, w, glow):
        """r(k) = radius along it, w = thickness"""
        k = np.linspace(0, 1, self.n)
        a = phase + k * turns * math.tau
        rr = r(k)
        P = np.stack([x0 + (x1 - x0) * k, np.sin(a) * rr, np.cos(a) * rr], 1)  # canvas x, y, toward us
        self.put(P, w * (.35 + .65 * np.sin(np.pi * np.clip(k * .9 + .06, 0, 1))))
        self.o.color = (1, 1, 1, glow)
        show = w > .4
        self.o.hide_render = not show
        for j, o in enumerate(self.th):
            i = int((j + .5) / len(self.th) * (self.n - 1))
            out = Vector((0, math.sin(a[i]), math.cos(a[i])))
            b = j * 2.4
            t = Vector(P[min(i + 1, self.n - 1)] - P[max(i - 1, 0)]).normalized()
            d = (out * math.cos(b) + t.cross(out) * math.sin(b) - t * .55).normalized()
            q = Vector(P[i]) + d * w * .4
            S.put(o, q.x, q.y, q.z, d, 0, w * 2.5, show=show)
        for j, o in enumerate(self.lv):
            i = int((j + .3) / len(self.lv) * (self.n - 1))
            out = Vector((0, math.sin(a[i]), math.cos(a[i])))
            d = Vector((-.75, out.y * .8, out.z * .8)).normalized()
            q = Vector(P[i]) + d * w * 3.0
            o.hide_render = not show
            D = Vector((d.x, -d.z, -d.y))
            nrm = Vector((0, -.8, .6))
            y = nrm.cross(D).normalized()
            o.matrix_world = Matrix.Translation((q.x, -q.z, -q.y)) @ Matrix((D, y, D.cross(y))).transposed().to_4x4() @ Matrix.Scale(w * 5.2, 4)
            o.color = (1, .10 + .05 * j, 1, .35)


def living_arrow():
    """heartwood shaft, emerald head held in gold leaves; along +x, point at 46"""
    from b_ground import gold
    au = gold()
    em = S.gem('emerald', hexc('12c862'), hexc('9bffb4'), 1.6, .04, .30, veins=.15, core=1.2)
    P = [turned('shaft', [(-74, 1.4), (-72, 2.0), (12, 2.4), (14, 2.2)], bark('wood', .3), sides=18), turned('sock', [(4, 2.4), (6, 4.4), (10, 5.2), (13, 4.0), (17, 5.0), (20, 3.6)], au, sides=24)]
    h = S.crystal('head', 38, 7.8, em, 4, .34, 5, .55, .5)
    h.matrix_world = Matrix.Translation((13, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    h.color = (1, 1, 1, 1.4)
    P.append(h)
    for i in range(4):                                                       # sepals that hold the stone
        c = S.crystal(f'se{i}', 20, 2.6, au, i, .3, 4, .6, .2)
        a = i * math.pi / 2 + .4
        c.matrix_world = Matrix.Translation((12, math.cos(a) * 3.6, math.sin(a) * 3.6)) @ Vector((1, math.cos(a) * .22, math.sin(a) * .22)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        P.append(c)
    lf = leafy('vane')
    for i in range(3):
        v = vane(f'v{i}', 24, 11, lf)
        v.matrix_world = Matrix.Rotation(i * math.tau / 3, 4, 'X') @ Matrix.Translation((-70, 0, 1.4))
        v.color = (1, .15, 1, .35)
        P.append(v)
    return join(P, 'arrow'), h


def bolt(which):
    def f(quick):
        import sylvara1 as V
        px = S.scene(*(V.NOCK if which == 'nock' else V.FLY), quick, samples=22, bounces=5)
        room_green()
        B.light('SUN', (-60, -80, 90), hexc('fffbe6'), 3.6)
        B.light('SUN', (70, 10, -50), hexc('8dff5a'), 1.5)
        e, head = living_arrow()
        st, th, lf = S.stone('vine', hexc('07180b'), hexc('1f5a2a'), hexc('8fcf5a'), .22, hexc('d6ff7a'), .9), S.steel('thorn', hexc('c8d27a'), .35, .4, 0.0, scale=3.0), leafy()
        vines = [Vine(i, st, th, lf) for i in range(2)]

        def update(t):
            if which == 'nock':
                u = clamp(t / V.LOOSE)
                e.matrix_world = Matrix.Translation((-16 + 4 * u, 0, 0)) @ Matrix.Rotation(-t * 5, 4, 'X') @ Matrix.Scale(.80 + .10 * u, 4)
                head.color = (1, 1, 1, .8 + 3 * u ** 2)
                g = smooth(clamp(u * 1.5))
                for i, v in enumerate(vines):                                # they climb the shaft from its tail
                    r = 21 * (1 - .55 * u)
                    v.wind(-74, -74 + 84 * g + 1, lambda k: r * (1.15 - .75 * k), 2.1 * g + .1, -t * 11 + i * math.pi, 3.0 * g + .3, .4 + 1.6 * u)
            else:
                e.matrix_world = Matrix.Rotation(t * 1.0, 4, 'X') @ Matrix.Diagonal((1.12, 1.3, 1.3, 1))
                for i, v in enumerate(vines):
                    v.wind(-84, 30, lambda k: 17 - 11 * k + 3 * np.sin(k * 9), 2.3, -t * 1.25 + i * math.pi, 3.5, .9)
        ts = [t for t in V.JOBS['sylvara-s1-nock']['ts'] if t < V.LOOSE] if which == 'nock' else range(7)
        ts, im = S.run(ts, update, quick)
        return ts, px, im
    return f


def skeleton(seed=11):
    """an upright tree: roots and limbs as (points (n, 3) x right / y away / z up, start 0..1, length of growth, radius at the foot), and where leaves and flowers sit"""
    rnd = random.Random(seed)
    limbs, tips = [], []

    def limb(p, d, ln, w, born, depth):
        n, d = 12, Vector(d).normalized()
        pts, dur = [Vector(p)], .36 * ln / 60
        bend = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * .07
        for i in range(n):
            up = Vector((0, 0, .055 if depth < 2 else -.01))                  # boughs lift, twigs do not
            d = (d + bend + up + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * .10).normalized()
            pts.append(pts[-1] + d * ln / n)
            at = born + (i + 1) / n * dur
            if depth < 3 and i in ((4, 7, 9, 11) if depth == 0 else (3, 6, 9)):
                side = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.4, .4)))).normalized()
                limb(pts[-1], d * rnd.uniform(.55, .85) + side, ln * rnd.uniform(.50, .66), w * .58, at, depth + 1)
            if depth >= 2 and i % 2 or depth == 1 and i > 6:
                tips.append((pts[-1].copy(), at))
        tips.append((pts[-1].copy(), at))
        limbs.append((pts, born, dur, w))
    for a, tilt, ln, w in ((.1, .74, 60, 5.2), (3.05, .76, 60, 5.4), (4.4, .52, 52, 4.8), (5.6, .46, 60, 5.0), (2.0, .42, 60, 5.0), (1.2, .05, 58, 5.6)):   # crown
        limb((math.cos(a) * 3, math.sin(a) * 3, 62 + 5 * math.sin(a * 3)), (math.cos(a) * tilt * 1.5, math.sin(a) * tilt, .85), ln, w, .30, 1)
    return limbs, tips


def tree(quick):
    """it stands behind the target: twisted trunk out of the floor, crown of leaves and flowers, then only leaves on the wind"""
    import sylvara1 as V
    px = S.scene(*V.TREE, quick, tilt=True, samples=18, bounces=4)
    room_green()
    hold_floor()
    B.light('SUN', (-60, -70, 100), hexc('fffbe2'), 3.6)
    B.light('SUN', (80, 20, 10), hexc('9dff62'), 1.0)
    heart = B.light('POINT', (V.ROOT[0], V.ROOT[1] - 16, 100), hexc('d8ff9a'), 0, 24)
    foot = B.light('POINT', (V.ROOT[0], V.ROOT[1] - 30, 14), hexc('9dff62'), 0, 10)
    wood, lf = bark('trunk', .075), leafy()
    pet = B.Mat('petal')
    oi = pet.n('ShaderNodeObjectInfo').outputs['Alpha']
    pet = pet.surface(pet.n('ShaderNodeBsdfPrincipled', {'Base Color': hexc('fffbe4'), 'Roughness': .4, 'Subsurface Weight': .4, 'Emission Color': hexc('fff3b0'), 'Emission Strength': oi}).outputs[0])
    rnd = random.Random(3)
    X, Y = V.ROOT
    strands = []                                                             # five stems wring round one another and splay into roots
    for i in range(5):
        a0 = i * math.tau / 5
        pts = []
        for q in np.linspace(0, 1, 30):
            z = -12 + 82 * q
            sp = 42 * max(0, 1 - q / .24) ** 1.9 + 8.6 * (1 - .30 * q) + 14 * max(0, q - .74)
            a = a0 + 4.6 * q
            pts.append(Vector((math.cos(a) * sp, math.sin(a) * sp * 1.2, z if q > .1 else -12 + 12 * q / .1 * 1.2)))
        strands.append((tube(f's{i}', wood, 30, 6), pts, rnd.uniform(4.6, 6.0)))
    limbs, tips = skeleton()
    L = [(tube(f'l{i}', wood, len(p), 4), p, b, d, w) for i, (p, b, d, w) in enumerate(limbs)]
    protos = [leaf_mesh(f'lp{i}', 1, lf, .3 + .25 * i, i) for i in range(4)]
    for p in protos:
        p.hide_render = True
    leaves = []
    for i, (p, born) in enumerate(tips):
        for _ in range(4):
            o = bpy.data.objects.new(f'lf{len(leaves)}', protos[len(leaves) % 4].data)
            bpy.context.collection.objects.link(o)
            j = Vector((rnd.gauss(0, 5), rnd.gauss(0, 6), rnd.gauss(0, 5)))
            leaves.append((o, p + j, born + rnd.uniform(.02, .10), rnd.uniform(14, 22), [rnd.uniform(0, math.tau), rnd.uniform(-.8, .8), rnd.uniform(-.9, .9)], [rnd.uniform(-6, 6) for _ in range(3)],
                           Vector((rnd.uniform(20, 110), rnd.uniform(-40, 20), rnd.uniform(-46, 22))), rnd.random()))
    flowers = []
    for k, i in enumerate(rnd.sample(range(len(tips)), min(24, len(tips)))):
        p, born = tips[i]
        e = join([leaf_mesh(f'pt{k}{j}', 1, pet, .9, j) for j in range(5)] + [ball(f'st{k}', (0, 0, .10), .10, S.light_mat(f'sta{k}', hexc('ffd34a')), sub=1)], f'fl{k}')
        for j, c in enumerate(e.children[:5]):
            c.matrix_local = Matrix.Rotation(j * math.tau / 5, 4, 'Z') @ Matrix.Rotation(-.45, 4, 'Y') @ Matrix.Translation((.45, 0, 0)) @ Matrix.Diagonal((.9, 1.7, 1, 1))
        flowers.append((e, p + Vector((rnd.uniform(-3, 3), -9, rnd.uniform(-2, 5))), born + .14, rnd.uniform(7, 10.5), rnd.uniform(0, 6)))
    root = Vector((X, Y, 0))

    def update(t):
        u, gone, burst = V.grown(t), V.gone(t), math.exp(-t * 6)
        sway = .02 * math.sin(t * 7)
        glow = 5.0 * burst + 1.4 + 2.5 * gone
        for (o, put), pts, w in strands:
            g = clamp(u / .36)
            n = len(pts)
            m = max(.02, g) * (n - 1)
            P, R = [], []
            for i in range(n):
                q = min(i, m)
                a, b_ = int(q), min(int(q) + 1, n - 1)
                p = pts[a].lerp(pts[b_], q - a)
                P.append((p.x + X + sway * p.z, -p.z, -(p.y + Y)))
                R.append(w * (1.25 - .55 * i / n) * (.22 + .78 * clamp(i / n / .24) ** .8) * min(1, .3 + g) * (1 - .9 * smooth(clamp((i - m + 5) / 5)) if g < 1 else 1))
            put(P, R)
            o.color = (1, 1, 1, glow)
        for (o, put), pts, born, dur, w in L:
            g = clamp((u - born) / dur)
            o.hide_render = g <= 0
            if g <= 0:
                continue
            n = len(pts)
            m = g * (n - 1)
            P, R = [], []
            for i in range(n):
                q = min(i, m)
                a, b_ = int(q), min(int(q) + 1, n - 1)
                p = pts[a].lerp(pts[b_], q - a)
                P.append((p.x + X + sway * p.z, -p.z, -(p.y + Y)))
                R.append(max(.25, w * (1 - .72 * i / n) * min(1, .4 + g)))
            put(P, R)
            o.color = (1, 1, 1, glow)
        for o, p, born, s, ph, sp, vel, z in leaves:
            g = out3(clamp((u - born) / .12))
            f = max(0, t - V.FALL - .22 * z)                                  # let go, one after another
            al = 1 - smooth(prog(f, .20, .46))
            o.hide_render = g <= 0 or al <= .02
            if o.hide_render:
                continue
            q = p + vel * f + Vector((12 * math.sin(f * 9 + ph[0]) * f * 3, 0, -60 * f * f))
            o.matrix_world = Matrix.Translation(q + root + Vector((sway * q.z, 0, 0))) @ Euler((ph[1] + sp[0] * f * 1.5, ph[2] + sp[1] * f * 1.5 + .12 * math.sin(t * 9 + ph[0]), ph[0] + sp[2] * f)).to_matrix().to_4x4() @ Matrix.Scale(s * g, 4)
            o.color = (al, clamp(1.2 * z ** 2.6), 1, .62 + 2.4 * math.exp(-max(0, u - born) * 5) + .5 * gone)
        for e, p, born, s, ph in flowers:
            g = out3(clamp((u - born) / .16)) * (1 - smooth(prog(t, V.FALL + .05, V.FALL + .25)))
            for c in e.children:
                c.hide_render = g <= .02
                c.color = (1, 1, 1, .5 + 2.0 * math.exp(-max(0, u - born) * 6))
            e.matrix_world = Matrix.Translation(p + root + Vector((sway * p.z, 0, 0))) @ Matrix.Rotation(1.15, 4, 'X') @ Matrix.Rotation(ph, 4, 'Z') @ Matrix.Scale(max(g, .01) * s, 4)
        heart.data.energy = 1.6e5 * burst + 5e4 * u * (1 - gone)
        foot.data.energy = 1.2e5 * burst + 1e4
    ts, im = S.run(V.JOBS['sylvara-s1-tree']['ts'], update, quick)
    return ts, px, im


SCENES = {'sylvara-nock': bolt('nock'), 'sylvara-fly': bolt('fly'), 'sylvara-tree': tree}
