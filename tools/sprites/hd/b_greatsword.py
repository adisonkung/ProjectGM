"""Aren's greatsword of the sun: a blade as long as a house, letters down its middle, the sun itself for a guard."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import solid as B
import studio as S
from b_arms import tube
from b_glass import sun_disc, sun_gold
from b_ground import ball, box, helix, turned
from b_relics import flat, raw
from kit import clamp, curve, hexc

HILT, LONG = 128, 640                                                        # from the pommel down: where the blade begins, where it ends


def greatsword():
    """point down, the point at the origin, 640 tall, its flat to the viewer. -> (parts with their place, letters with their height 0..1, gems)"""
    au, dk = sun_gold(), sun_gold('dark', True)
    st = S.steel('sunsteel', (1.0, .88, .66), .12, .10, scale=.05, bump=.05, glow=hexc('ffc45a'))
    lit = S.light_mat('letter', hexc('ffdf9a'))
    Z = lambda y: LONG - y
    V, Fc = [], []
    secs = [(HILT + 10, 40, 11), (HILT + 60, 37, 11), (300, 33, 10), (500, 30, 8.5), (566, 22, 7), (640, 0, 0)]
    for y, w, t in secs:                                                      # ground hollow from the ridge to a second bevel at the edge; a fuller down the middle
        fu = .58 if y < 540 else 1.0
        half = [(-w, 0), (-w * .80, -t * .42), (-w * .36, -t), (-w * .26, -t * fu), (w * .26, -t * fu), (w * .36, -t), (w * .80, -t * .42)]
        V += [(x, d, Z(y)) for x, d in half] + [(-x, -d, Z(y)) for x, d in half]
    n = 14
    for a in range(len(secs) - 1):
        for i in range(n):
            Fc.append((a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i))
    P = [raw('blade', V, Fc, st)]
    P[0].data.materials.append(dk)
    for p in P[0].data.polygons:                                              # the floor of the fuller is dark, so that the letters stand out
        p.material_index = int(abs(p.normal.y) > .9 and abs(p.center.x) < 8 and p.center.z > Z(540))
    for s in (-1, 1):                                                         # a wire of gold along the fuller
        v = [(s * 11.6, -11.0, Z(HILT + 96)), (s * 8.8, -8.8, Z(520)), (s * 9.9, -8.6, Z(520)), (s * 13.4, -10.8, Z(HILT + 96))]
        v += [(x, y - 1.2, z) for x, y, z in v]
        P.append(raw(f'wire{s}', v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4)], au))
    letters = []
    r = random.Random(3)
    for i in range(11):                                                       # letters: a stem, a bend, a stroke across
        y = HILT + 116 + i * 33
        k = 1 - .25 * i / 10
        stem = [(r.choice((-5, 0, 5)) * k, -13 + 13 * j) for j in range(3)]
        for j, (a, b) in enumerate(zip(stem, stem[1:])):
            d = Vector((b[0] - a[0], 0, -(b[1] - a[1])))
            o = box(f'l{i}{j}', (0, 0, 0), (3.0 * k, 2.2, d.length + 1.5), lit, 0)
            o.matrix_world = Matrix.Translation(((a[0] + b[0]) / 2, -7.6, Z(y + (a[1] + b[1]) / 2))) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            letters.append((o, 1 - (y - HILT) / (LONG - HILT)))
        if r.random() < .75:
            o = box(f'x{i}', (0, 0, 0), (12 * k, 2.2, 2.8), lit, 0)
            o.matrix_world = Matrix.Translation((0, -7.6, Z(y + r.choice((-8, 0, 7))))) @ Matrix.Rotation(r.choice((-.5, 0, .5)), 4, 'Y')
            letters.append((o, 1 - (y - HILT) / (LONG - HILT)))
    cut = lambda name, pts, th, bev, mat, y=0.0: (lambda o: (setattr(o, 'matrix_world', Matrix.Translation((0, y, Z(HILT))) @ o.matrix_world), P.append(o)))(flat(name, [pts], th, bev, mat, 3))
    mir = lambda pts: pts + [(-x, y) for x, y in pts[::-1] if abs(x) > .01]
    cut('root', mir([(0, 8), (52, 8), (47, -30), (30, -44), (16, -62), (0, -104)]), 11.5, 2.0, au)                    # the collar the blade is set in
    cut('root2', mir([(0, 4), (40, 4), (37, -26), (24, -36), (11, -52), (0, -86)]), 13.4, 1.2, dk)
    cut('root3', mir([(0, 2), (26, 2), (24, -20), (15, -28), (6, -40), (0, -66)]), 14.6, 1.2, au)
    for s in (-1, 1):                                                         # the guard: its wings are tongues of the sun's fire
        for j, (pts, w, th, y, mat) in enumerate((
                ([(16, 6), (52, 10), (88, 34), (112, 78), (110, 104)], 15, 5.5, 0, au), ([(20, 2), (60, -2), (98, 14), (126, 46)], 13, 7.5, -2, dk),
                ([(22, -4), (62, -14), (98, -8), (124, 10)], 11, 9.0, -3, au), ([(22, -12), (54, -26), (84, -28), (104, -18)], 9, 7.5, -1, dk))):
            c = curve(pts, 26)
            d = np.gradient(c, axis=0)
            m = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
            k = np.linspace(0, 1, 26)[:, None]
            q = w * np.sin(np.pi * np.clip(k * .80 + .20, 0, 1)) ** .8 * (.35 + .65 * np.clip(k * 3, 0, 1)) * .5 + .4 * (1 - k)
            pl = np.vstack([c + m * q, (c - m * q)[::-1]])
            cut(f'w{j}{s}', [(s * a, b) for a, b in pl][::s], th, 2.0, mat, y)
            rib = tube(f'rb{j}{s}', au, 26, 4)                                # a keel along each
            rib[1]([(s * a, -Z(HILT) - b, th + 3.0 - y) for a, b in c], 2.6 * (1 - k[:, 0]) ** .7 + .3)
            P.append(rib[0])
        P.append(ball(f'st{s}', (s * 44, -12, Z(HILT) + 8), 5.0, S.gem(f'a{s}', hexc('ff8a14'), hexc('ffc45a'), 1.6, .04, .35, lines=.4), (1, .6, 1), 2))
    P += [turned('grip', [(Z(110), 11), (Z(104), 13.5), (Z(74), 15), (Z(44), 13), (Z(38), 10)], dk, 'Z', 28),
          turned('bands', [(Z(108), 14), (Z(106), 18), (Z(100), 18), (Z(98), 14)], au, 'Z', 28), turned('bands2', [(Z(48), 13), (Z(46), 16.5), (Z(41), 16.5), (Z(39), 13)], au, 'Z', 28),
          turned('pommel', [(Z(38), 9), (Z(34), 17), (Z(26), 23), (Z(16), 23), (Z(6), 15), (Z(2), 8)], au, 'Z', 8, False)]
    w = helix('cord', Z(99), Z(47), 14.4, 9, 1.7, au, 0, 220)
    w.matrix_world = Matrix.Rotation(-math.pi / 2, 4, 'Y')
    P.append(w)
    amber = S.gem('amber', hexc('ff8a14'), hexc('ffc45a'), 1.6, .04, .35, lines=.4)
    gems = [ball('pg', (0, -20, Z(21)), 9, amber, (1, .6, 1), 2)]
    sun = sun_disc()                                                          # and in the middle of it the sun
    return [(o, o.matrix_world.copy()) for o in P + gems], [(o, o.matrix_world.copy(), h) for o, h in letters], gems + [q for q in P if q.name.startswith('st')], sun


def stand(which):
    def f(quick):
        import arenult as V
        px = S.scene(*V.BOX[which], quick, samples=24, bounces=4, px=1.25 if which == 'judgement' else 1.5)
        S.sky(hexc('ffedcc') * .55, hexc('8a5418') * .22, hexc('1a0a02') * .7, 1.0, ((-2.5, .25, .26, .9, (4.4, 3.4, 1.9)), (-.62, .2, .22, .8, (2.0, 1.3, .55)), (-2.05, .5, .05, .7, (11, 9.6, 7)), (-1.2, .1, .05, .9, (5, 4, 2.6)), (1.4, .7, .3, .3, (3, 2.2, 1.4))))
        B.light('SUN', (-60, -80, 80), hexc('fff3da'), 2.3)
        B.light('SUN', (90, -10, -20), hexc('ff9e36'), 1.6)
        lamp = B.light('POINT', (0, -40, 0), hexc('ffb84a'), 0, 14)
        parts, letters, gems, (flames, inner, still, heart) = greatsword()

        def update(t):
            tip, k, yaw, glow, runes, hit = V.stood(which, t)
            M = Matrix.Translation((0, 0, -tip)) @ Matrix.Rotation(math.radians(5), 4, 'X') @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4)
            for o, m in parts:
                o.matrix_world = M @ m
                o.color = (1, 1, 1, .02 + .07 * glow + .12 * hit)
            for o in gems:
                o.color = (1, 1, 1, .8 + 1.6 * glow)
            for o, m, h in letters:
                o.matrix_world = M @ m
                o.color = (1, 1, 1, .12 + (2.2 + 3.4 * glow) * clamp((runes - h) / .08) + 9 * math.exp(-((h - runes) / .05) ** 2) * (0 < runes < 1.05))
            D = M @ Matrix.Translation((0, -13, LONG - HILT)) @ Matrix.Scale(.66, 4)
            for o, s in ((flames, .4 + 1.1 * t), (inner, -1.4 * t), (still, 0), (heart, 0)):
                o.matrix_world = D @ Matrix.Rotation(s, 4, 'Y')
                for c in o.children:
                    c.color = (1, 1, 1, .9 + 2.4 * glow + 3 * hit if o is heart else .03 + .10 * glow + .16 * hit)
            lamp.data.energy = 1.6e5 * hit + 5e4 * glow
            lamp.location = (0, -46, max(8, 14 - tip))
        ts, im = S.run([t for t in V.JOBS[f'aren-ult-{which}']['ts'] if t < V.LAST[which]], update, quick)
        return ts, px, im
    return f


SCENES = {'aren-fall': stand('oath'), 'aren-judge': stand('judgement')}
