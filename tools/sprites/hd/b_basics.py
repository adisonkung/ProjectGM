"""The solids of three basic attacks: gravel that Han's staff throws up, Mirelle's splinter of ice and the flower of frost it breaks into,
Sylvara's plain arrow. Small things, seen for a moment."""
import math
import random

from mathutils import Euler, Matrix, Vector

import solid as B
import studio as S
from b_arms import vane
from b_ground import gold, join, room_steel, turned
from b_ice import clear_ice, room_ice
from b_thorn import leafy, room_green
from kit import clamp, hexc, out3, prog, smooth


def gravel(quick):
    """what comes off the ground when the staff strikes"""
    import basics as V
    px = S.scene(*V.SWEEP, quick, samples=20, bounces=3, px=2)
    room_steel(True)
    B.light('SUN', (-60, -80, 90), hexc('fff0d0'), 3.6)
    lamp = B.light('POINT', (V.REACH[0], -40, -V.REACH[1]), hexc('ffb640'), 0, 10)
    mat = S.stone('grit', hexc('1c120a'), hexc('54391f'), hexc('a87c4a'), .14, hexc('ffb040'), 1.0)
    r = random.Random(5)
    P = []
    for i in range(20):
        a = r.uniform(-1.35, .25) if i % 6 else r.uniform(-2.4, -1.6)
        s = r.uniform(2.2, 6.2) * (1 if i % 3 else 1.25)
        P.append((S.chip(f'r{i}', s * 1.15, mat, i, r.uniform(.45, .8), .3), a, r.uniform(90, 280), r.uniform(-1, 1), [r.uniform(0, 6) for _ in range(3)], [r.uniform(-14, 14) for _ in range(3)], r.uniform(.24, .37)))

    def update(t):
        q = t - V.HIT
        for o, a, v, dp, ph, w, lf in P:
            z = q / lf
            o.hide_render = not 0 < z < 1
            if o.hide_render:
                continue
            x, y = V.REACH[0] + math.cos(a) * v * q, V.REACH[1] + 8 + math.sin(a) * v * q + 420 * q * q
            y = min(y, 4 + 6 * dp)
            o.matrix_world = Matrix.Translation((x, -30 * dp * z, -y)) @ Euler([p + k * q for p, k in zip(ph, w)]).to_matrix().to_4x4() @ Matrix.Scale(min(1, z * 12) * (1 - smooth(prog(z, .7, 1))), 4)
            o.color = (1, 1, 1, .9 * math.exp(-q * 9))
        lamp.data.energy = 3e5 * math.exp(-max(0, q) * 14) * (q > 0)
    ts, im = S.run([t for t in V.JOBS['han-atk-sweep']['ts'] if t > V.HIT], update, quick)
    return ts, px, im


def cold():
    room_ice()
    B.light('SUN', (-60, -80, 90), hexc('f4fbff'), 3.4)
    B.light('SUN', (60, 30, -40), hexc('4aa8ff'), 2.2)


def needle(quick):
    """a long splinter with two small ones beside it, turning as they fly: point at +x"""
    import basics as V
    px = S.scene(*V.DARTBOX, quick, samples=30, bounces=6, px=3)
    cold()
    ice = clear_ice()
    P = []
    for i, (x, y, z, ln, r, a) in enumerate(((-19, 0, 0, 48, 5.6, 0), (-31, -5, -9.5, 21, 2.4, .10), (-35, 4, 9.0, 18, 2.1, -.08))):
        o = S.crystal(f'i{i}', ln, r, ice, i + 3, .55, 6, .16, .3)
        o.color = (1, 1, 1, 1.5)
        P.append((o, Matrix.Translation((x, y, -z)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Y')))

    def update(i):
        for j, (o, m) in enumerate(P):
            o.matrix_world = m @ Matrix.Rotation(i * (1.05 if j else .75) + j, 4, 'Z')
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


def frost(quick):
    """the splinter breaks: six blades of ice stand out from the wound for a blink, then they fall apart"""
    import basics as V
    px = S.scene(*V.CHIPBOX, quick, samples=26, bounces=5, px=3)
    cold()
    lamp = B.light('POINT', (0, -30, 0), hexc('bfeaff'), 0, 8)
    ice = clear_ice()
    r = random.Random(8)
    pet, fly = [], []
    for i in range(9):
        a = math.tau * i / 9 + r.uniform(-.2, .2)
        d = Vector((math.cos(a) * .95, r.uniform(-.8, .1), -math.sin(a) * .85))
        ln = r.uniform(19, 31) * (1 if i % 2 else .8)
        pet.append((S.crystal(f'p{i}', ln, ln * r.uniform(.16, .21), ice, i, .42, 6, .5, .4), d.normalized(), r.uniform(60, 150), r.uniform(-7, 7), r.uniform(.22, .33)))
    for i in range(16):
        a = r.uniform(-1.3, 1.3) if i % 4 else r.uniform(0, 6)
        s = r.uniform(3, 7.5)
        fly.append((S.crystal(f'f{i}', s * 2, s * .5, ice, i + 20, .4, 5, .6, .25, True), a, r.uniform(80, 240), r.uniform(-1, 1), [r.uniform(0, 6) for _ in range(3)], [r.uniform(-16, 16) for _ in range(3)], r.uniform(.20, .33)))

    def update(t):
        g = out3(clamp(t / .06))
        for o, d, v, w, lf in pet:
            k = smooth(prog(t, .09, lf))
            q = max(0, t - .09)
            o.hide_render = k >= .98
            p = d * (2 + v * q) - Vector((0, 0, 330 * q * q))
            o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(w * q, 4, 'Y') @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Scale((.15 + .85 * g) * (1 - .8 * k), 4)
            o.color = (1, 1, 1, 1 + 3 * math.exp(-t * 16))
        for o, a, v, dp, ph, w, lf in fly:
            z = t / lf
            o.hide_render = z >= 1
            o.matrix_world = Matrix.Translation((math.cos(a) * v * t, -40 * dp * z, -(math.sin(a) * v * t + 260 * t * t))) @ Euler([p + k * t for p, k in zip(ph, w)]).to_matrix().to_4x4() @ Matrix.Scale(max(.01, min(1, z * 10) * (1 - smooth(prog(z, .55, 1)))), 4)
            o.color = (1, 1, 1, 1 + 2 * math.exp(-t * 12))
        lamp.data.energy = 1.6e5 * math.exp(-t * 14)
    ts, im = S.run(V.JOBS['mirelle-atk-chip']['ts'], update, quick)
    return ts, px, im


def shaft(quick):
    """an arrow of pale wood, a leaf-shaped head of green glass in a gold socket, green vanes; point at +33"""
    import basics as V
    px = S.scene(*V.DARTBOX, quick, samples=26, bounces=5, px=3)
    room_green()
    B.light('SUN', (-60, -80, 90), hexc('fffbe6'), 3.6)
    B.light('SUN', (70, 10, -50), hexc('8dff5a'), 1.5)
    au = gold()
    P = [turned('shaft', [(-31, .9), (-30, 1.35), (14, 1.45), (15, 1.4)], S.stone('ash', hexc('6a421c'), hexc('c08a4a'), hexc('ffdc9a'), .4, bump=.3), sides=18),
         turned('sock', [(9, 1.5), (10.5, 2.7), (12.5, 2.9), (14, 2.2), (17, 2.6), (19, 1.8)], au, sides=20), turned('nock', [(-33, 1.0), (-32.5, 1.8), (-30, 1.8), (-29.5, 1.2)], au, sides=16)]
    h = S.crystal('head', 21, 4.4, S.gem('leafglass', hexc('1fd068'), hexc('b4ffb0'), 1.6, .04, .35, veins=.2, core=1.0), 4, .45, 4, .45, .3)
    h.matrix_world = Matrix.Translation((14, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((1, .6, 1, 1))
    h.color = (1, 1, 1, 1.6)
    lf = leafy('vane')
    for i in range(3):
        v = vane(f'v{i}', 11, 6.4, lf)
        v.matrix_world = Matrix.Rotation(i * math.tau / 3 + .3, 4, 'X') @ Matrix.Translation((-28, 0, .9))
        v.color = (1, .15, 1, .45)
        P.append(v)
    e = join(P + [h], 'arrow')

    def update(i):
        e.matrix_world = Matrix.Rotation(i * .85, 4, 'X')
    ts, im = S.run(range(7), update, quick)
    return ts, px, im


SCENES = {'han-gravel': gravel, 'mirelle-needle': needle, 'mirelle-frost': frost, 'sylvara-plain': shaft}
