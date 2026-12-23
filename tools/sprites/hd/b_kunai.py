"""Tang Xun's thirteen knives: jade let into bright steel, a collar of gold, a ring at the end."""
import math

import bpy
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import jade
from b_ground import helix, turned
from b_relics import raw
from kit import hexc


def knife():
    """1 unit from the ring (z = 0) to the point; its flat faces the viewer (-y)"""
    st = S.steel('blade', (.74, .88, .84), .17, .35, scale=9.0, bump=.10, glow=hexc('4dffc2'))
    dk = S.steel('dark', (.10, .19, .17), .30, .6, scale=12.0, bump=.4)
    au = S.steel('gold', (1.0, .62, .20), .18, .3, scale=9.0, bump=.1, glow=hexc('ffb43a'))
    gr = jade()
    V, Fc = [], []
    secs = [(.395, .030, .016), (.43, .088, .026), (.47, .102, .028), (.60, .074, .025), (.80, .040, .017), (1.0, 0, 0)]
    for z, w, t in secs:                                                      # a leaf with a ridge down each face, hollow ground
        V += [(-w, 0, z), (-w * .45, -t * .42, z), (0, -t, z), (w * .45, -t * .42, z), (w, 0, z), (w * .45, t * .42, z), (0, t, z), (-w * .45, t * .42, z)]
    for a in range(len(secs) - 1):
        for i in range(8):
            Fc.append((a * 8 + i, a * 8 + (i + 1) % 8, (a + 1) * 8 + (i + 1) % 8, (a + 1) * 8 + i))
    Fc.append(tuple(range(7, -1, -1)))
    P = [raw('bl', V, Fc, st)]
    for s in (-1, 1):                                                         # the jade let into both faces
        q = [(0, .435), (.034, .49), (.020, .62), (0, .74), (-.020, .62), (-.034, .49)]
        n = len(q)
        v = [(x * 1.0, s * .024, z) for x, z in q] + [(x * .55, s * .036, .55 + (z - .55) * .8) for x, z in q]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
        P.append(raw(f'in{s}', v, f if s < 0 else [x[::-1] for x in f], gr))
    P += [turned('collar', [(.355, .020), (.362, .046), (.385, .050), (.40, .038), (.412, .044), (.425, .020)], au, 'Z', 20),
          turned('grip', [(.135, .020), (.14, .027), (.25, .031), (.35, .026), (.36, .020)], dk, 'Z', 16)]
    w = helix('wrap', .145, .35, .030, 7, .0075, S.steel('cord', hexc('0f8a62'), .5, .3, 0.0, scale=20.0), 0, 160)
    w.matrix_world = Matrix.Rotation(-math.pi / 2, 4, 'Y')
    P.append(w)
    bpy.ops.mesh.primitive_torus_add(major_radius=.062, minor_radius=.019, major_segments=40, minor_segments=12, location=(0, 0, .068), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.data.materials.append(au)
    for p in o.data.polygons:
        p.use_smooth = True
    P.append(o)
    return P


class Thirteen:
    def __init__(self, n=13):
        base = knife()
        self.local = [o.matrix_world.copy() for o in base]
        self.sets = [base]
        for i in range(1, n):
            q = []
            for o in base:
                c = o.copy()
                bpy.context.collection.objects.link(c)
                q.append(c)
            self.sets.append(q)

    def pose(self, i, x, y, depth, aim, roll, ln, glow, show):
        """(x, y) = the middle of the knife on the canvas, aim = where its point looks (x, y down, toward us)"""
        d = Vector((aim[0], -aim[2], -aim[1])).normalized()
        n = Vector((0, 1, 0)) - d * d.y                                       # its flat looks at us, as far as its direction allows
        n = n.normalized() if n.length > .05 else Vector((0, 0, 1))
        M = Matrix.Translation((x, -depth, -y)) @ Matrix((n.cross(d), n, d)).transposed().to_4x4() @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Diagonal((ln * 1.3, ln * 1.3, ln, 1)) @ Matrix.Translation((0, 0, -.5))
        for o, l in zip(self.sets[i], self.local):
            o.hide_render = not show
            if show:
                o.matrix_world = M @ l
                o.color = (1, 1, 1, (.9 if o.name.startswith('in') else .10) * glow)


def room():
    S.sky(hexc('eafff6') * .9, hexc('2b7f63') * .42, hexc('020b07'), 1.0, ((-2.3, .5, .14, .7, (7.4, 8, 7.6)), (-.7, .3, .12, .6, (3.6, 4.4, 4.0)), (1.4, .7, .3, .3, (1.8, 2.8, 2.4)), (-1.57, -.3, .6, .08, (2.2, 2.0, 1.2))))
    B.light('SUN', (-60, -80, 90), hexc('fffdf4'), 3.2)
    B.light('SUN', (80, 20, -60), hexc('4affc0'), 1.6)


def scene_of(job, near=None):
    def f(quick):
        import tangxunult as V
        px = S.scene(*V.BOX[job], quick, samples=20, bounces=3, px={'halo': 1.5}.get(job, 1.25))
        room()
        K = Thirteen(V.N)

        def update(t):
            for i, (x, y, dep, aim, roll, ln, glow, front, on) in enumerate(V.knives(job, t)):
                K.pose(i, x, y, dep, aim, roll, ln, glow, on and (near is None or front == near))
        ts, im = S.run(V.JOBS[f'tangxun-ult-{job}']['ts'], update, quick)
        return ts, px, im
    return f


SCENES = {'tangxun-halo': scene_of('halo'), 'tangxun-storm-far': scene_of('tempest', False), 'tangxun-storm-near': scene_of('tempest', True), 'tangxun-stuck-far': scene_of('snare', False), 'tangxun-stuck-near': scene_of('snare', True)}
