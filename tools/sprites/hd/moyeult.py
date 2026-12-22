"""Mo Ye Ultimate Thousand Petal Execution — every cut leaves its line of black petals hanging in the air; when she draws back, a
thousand petals come in from all sides and lie down on each other as one lance; it goes through the target and comes apart.
The petals come from Blender (b_curse.py); her wings of petals (my-ult-aura) stay behind her."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, shock, smooth, sparks

INK, WINE, CRIM, ROSE, PALE = hexc('0c0207'), hexc('4a0620'), hexc('c4113f'), hexc('ff5f8c'), hexc('fff0f4')
BLOOD = [(0, WINE * 0), (.12, WINE * .8), (.4, CRIM * .75), (.8, CRIM * 1.5 + ROSE * .3), (1.4, ROSE * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 40
TOP = -44                                                                    # the height of her blade over the feet


class HD(kit.HD):
    burn = (.14, .10, .12)


# (radius, squash, tilt, leading angle at the end, span, turn, width) of the three cuts, round the target's body
CUTS = [(64, .50, -.42, -.35, 2.7, 1, 15), (72, .46, .50, 3.35, 2.8, -1, 17), (80, .72, -.06, .95, 3.3, 1, 20)]


CUTBOX, LANCE, PIERCE = (260, 230, 130, 118), (450, 280, 280, 180), (450, 280, 170, 144)
LIFE = (.80, .58, .32)                                                       # how long the petals of each cut hang there: until CHARGE_START


def _hung(n):
    """petals along one cut: (place along it, off the line, length, own angle, tumble, shape, drift x, y, red, depth)"""
    r, m = random.Random(20 + n), (19, 22, 28)[n]
    return [((i + r.random()) / m, r.uniform(-2.0, 1.3), r.uniform(22, 42), r.uniform(-1.3, 1.3), r.uniform(-1, 1), r.choice((3, 3, 0, 1, 2)), r.uniform(-11, 11), r.uniform(2, 14), r.random() < .16, r.uniform(-20, 20)) for i in range(m)]


HUNG = [_hung(n) for n in range(3)]


LEN, NECK = 236, -112                                                         # the lance backwards from its point; where its head begins


def _bones(seed=7):
    """the lance as laid petals: (place along it 0 tail .. 1 point, angle round it 0 = toward us, foot x and radius, length, radius at its tip, forward or back, breadth, shape, red, where it comes from: angle, distance, when, tumble)"""
    r = random.Random(seed)
    out = []
    add = lambda s, ph, x, r0, ln, r1, fwd, wide, red=.10: out.append((s, ph, x, r0, ln, r1, fwd, wide, 3, r.random() < red))
    for i in range(12):                                                      # the end of the shaft: petals standing off like fletching
        add(.02 + .004 * i, i * 2.39996, -LEN + 34 + r.uniform(-4, 8), 2.0, r.uniform(38, 50), r.uniform(11, 19), -1, .85, .3)
    for i in range(26):                                                      # shaft: laid back in a long spiral
        s = (i + .5) / 26
        add(.08 + .46 * s, i * 2.39996, -LEN + 58 + (NECK + LEN - 58) * s, 1.6 + 1.0 * s, r.uniform(44, 56), 3.2 + r.uniform(0, 3.4), -1, .58, .16)
    for i in range(11):                                                      # where the head begins a flower stands open, bent back
        add(.56 + .002 * i, i * math.tau / 11 + .2, NECK + 6 + r.uniform(-3, 3), 4.5, r.uniform(34, 44), r.uniform(24, 31), -1, 1.0, .35)
    for i in range(25):                                                      # head: the outer petals end early, the inner ones run on into the point
        s = (i + .5) / 25
        x = NECK - 2 + 44 * s + r.uniform(-3, 3)
        tip = -66 * (1 - s) ** 1.15
        add(.60 + .40 * s, i * 2.39996, x, float(np.interp(s, [0, .35, 1], [7.0, 10.0, 2.6])), tip - x, .2 + 7.0 * (1 - s) ** 1.15, 1, 1.25 - .55 * s, .16)
    return [q + (r.uniform(0, TAU), r.uniform(120, 215), r.uniform(0, .10), r.uniform(-1, 1)) for q in out]


BONES = _bones()
_r = random.Random(11)
FLY = [(_r.uniform(-1, 1), _r.uniform(20, 210), _r.uniform(-150, 90), _r.uniform(-9, 9), _r.uniform(.55, 1.0), _r.uniform(-.6, .6)) for _ in BONES]
RING = [(TAU * i / 40 + _r.uniform(-.1, .1), _r.uniform(80, 330), _r.uniform(18, 34), _r.uniform(-9, 9), _r.uniform(.45, .85), _r.randrange(3), _r.random() < .3) for i in range(60)]     # torn out of the wound


def items(which):
    """(shape, red) of every petal of a scene"""
    if which.startswith('cut'):
        return [(q[5], q[8]) for q in HUNG[int(which[3]) - 1]]
    return [(b[8], b[9]) for b in BONES] + ([(q[5], q[6]) for q in RING] if which == 'pierce' else [])


def lance_petal(b):
    """its place in the finished lance: x of its middle from the point backwards, y, depth, length, angle, turn about its length, pitch toward us"""
    _, ph, x, r0, ln, r1, fwd = b[:7]
    v, w = math.sin(ph), math.cos(ph)
    return x + fwd * ln / 2, v * (r0 + r1) / 2, w * (r0 + r1) / 2, ln, math.atan2(v * (r1 - r0), fwd * ln), fwd * math.atan2(v, w), math.atan2(w * (r1 - r0), ln)


def lance_at(t):
    """its point, how much of it has gathered, how much is left as it flies off"""
    go = prog(t, .29, .36)
    return 104 + 190 * go ** 1.6 - 18 * smooth(prog(t, .14, .27)) * (1 - go), TOP, smooth(clamp(t / .24)), 1 - smooth(prog(t, .30, .36))


def through(t):
    return 40 + 190 * out3(clamp((t + .02) / .10))


def lamp(which, t):
    """a light among the petals: place in the Blender world, power"""
    if which == 'lance':
        cx, cy, g, _ = lance_at(t)
        return (cx - 40, -60, -cy), 1.4e4 * g + 9e4 * math.exp(-((t - .25) / .04) ** 2)
    if which == 'pierce':
        return (through(t) - 60, -60, 0), 1.6e5 * math.exp(-(t / .05) ** 2) + 1.2e4
    return (0, -50, 0), 1.2e5 * math.exp(-((t - .08) / .04) ** 2) + 1.0e4


def petals(which, t):
    """(index, x, y, length, angle, turn about its length, depth, how much is left of it, light, pitch toward us, size, breadth) of every petal there is at t"""
    if which.startswith('cut'):
        n = int(which[3]) - 1
        R, sq, tilt, head, span, turn, W = CUTS[n]
        c, s = math.cos(tilt), math.sin(tilt)
        u = out3(clamp(t / .10))
        go = smooth(prog(t, LIFE[n] - .10, LIFE[n] + .12))
        for i, (k, off, ln, an, tn, kind, vx, vy, red, dep) in enumerate(HUNG[n]):
            q = clamp((u * 1.05 - (1 - k)) * 5)                                # laid down behind the edge
            if q <= 0 or go >= 1:
                continue
            a = head - turn * span * .92 * k
            rr = R + off * W * 1.3 - 5
            x, y = math.cos(a) * rr, math.sin(a) * rr * sq
            d = max(0, t - .10)
            x, y = x * c - y * s + vx * d + 1.5 * math.sin(t * 5 + k * 20), x * s + y * c + vy * d
            x, y = x * (1 + .35 * go), y * (1 + .35 * go) - 10 * go
            along = math.atan2(math.cos(a) * sq * turn, -math.sin(a) * turn) + tilt
            yield i, x, y, ln * 1.08, along + an * (.4 + d) + math.pi, 1.15 * math.sin(tn * 3 + t * (3 + 2 * tn)), math.sin(a) * rr * .5 + dep, 1 - go, .26 + 1.1 * math.exp(-((t - .08) / .04) ** 2), .5 * tn, .4 + .6 * q, 1
    elif which == 'lance':
        cx, cy, g, _ = lance_at(t)
        for i, b in enumerate(BONES):
            px_, py_, dep, ln, an, tu, pitch = lance_petal(b)
            a0, rad, bo, tw = b[10:]
            q = smooth(clamp((t - bo) / .15))
            sw = (1 - q) * 2.1
            x = cx + px_ * q + (1 - q) * (math.cos(a0 + sw) * rad - 60)
            y = cy + py_ * q + (1 - q) * math.sin(a0 + sw) * rad * .62
            yield i, x, y, ln * (.62 + .38 * q), an * q + (1 - q) * (a0 + sw + math.pi / 2), tu * q + (1 - q) * 1.3 * math.sin(tw * 4 + t * 16), dep * q + (1 - q) * 60 * tw, 1, .13 + .3 * (1 - q) + .8 * math.exp(-((t - .25) / .04) ** 2), pitch * q, clamp(t / .05) ** .5, b[7]
    else:
        tip = through(t)
        for i, (b, f) in enumerate(zip(BONES, FLY)):
            px_, py_, dep, ln, an, tu, pitch = lance_petal(b)
            s = b[0]
            d = max(0, t - .05 - .10 * (1 - s))
            k, q = smooth(clamp(d / .30)), d / f[4]
            if q >= 1:
                continue
            drag = d * (1 - .5 * min(1, q))
            v = math.sin(b[1])
            yield i, tip + px_ + f[1] * .75 * drag * (1.0 - .6 * (1 - s)), py_ + (f[2] * .9 + v * 150) * drag + 95 * d * d, ln, an + f[3] * d * .8 * k + f[5] * k, tu * (1 - k) + k * (f[0] * 3 + t * 5), dep + math.cos(b[1]) * 170 * drag, 1 - smooth(clamp((q - .42) / .58)), .22 + 1.1 * math.exp(-(t / .05) ** 2), pitch * (1 - k), 1, b[7] + (1 - b[7]) * k
        for i, (a, v, ln, om, lf, kind, red) in enumerate(RING):
            q = t / lf
            if q < 1:
                d = t * (1 - .45 * q)
                yield len(BONES) + i, math.cos(a) * v * d, math.sin(a) * v * .8 * d + 70 * t * t, ln * 1.05, a + om * t, om + t * 7, 90 * math.sin(om) * d, 1 - smooth(clamp((q - .42) / .58)), .6 + 2.0 * math.exp(-(t / .06) ** 2), 0, min(1, .35 + t * 12), 1


def cut(ts, px=2.0, n=0):
    """origin = the target's body, t = 0 on the strike; the hit comes at .09. the petals stay until she calls them"""
    R, sq, tilt, head, span, turn, W = CUTS[n]
    sp = Spray(60, 4 + n, (90, 380), (.12, .32), born=(.05, .11), grav=180, flat=.9)
    c, s = math.cos(tilt), math.sin(tilt)
    for t in ts:
        L = HD(*CUTBOX, px)
        X, Y = L.X, L.Y
        L.X, L.Y = X * c + Y * s, -X * s + Y * c                              # the canvas seen turned, so a flat arc stands at an angle
        u = out3(clamp(t / .10))
        fade = 1 - smooth(prog(t, .10, .30))
        if fade > .02:
            arc(L, 0, 0, R, head - turn * span * .9 * (1 - u), span * (.35 + .65 * u), W, 1.5, t, BLOOD, (INK, WINE * .5), 5 + n, sq, turn, fade, 2.5, .85)
        L.X, L.Y = X, Y
        blend.lay(L, f'moye-cut{n + 1}', t, 1, 1.15)
        e = math.exp(-((t - .09) / .035) ** 2)
        flare(L, 0, 0, 84, 1.7 * e, BLOOD, (tilt, tilt + math.pi / 2))
        rays(L, 0, 0, 66, .9 * e, t, BLOOD, 4, inner=.18)
        sparks(L, sp.at(t), BLOOD, 2)
        yield L


def draw(ts, px=2.0):
    """origin = her feet, t = 0 when she draws back: the petals come in and make the lance beside her blade; it leaves at .30"""
    for t in ts:
        L = HD(*LANCE, px)
        cx, cy, g, al = lance_at(t)
        L.cover(np.exp(-(((L.X - cx + 112) / 128) ** 4 + ((L.Y - cy) / 25) ** 2)) * g * al, INK * .3, .86)                # a dark breath: her wings are as red as the lance
        L.add(heat(np.exp(-(((L.X - cx + 110) / 130) ** 2 + ((L.Y - cy) / 30) ** 2)) * .16 * g * al, BLOOD))
        blade(L, (cx - 236, cy), (cx + 10, cy), 8 * g, .7 * g * al, t, BLOOD, 3, WINE * .5)
        blend.lay(L, 'moye-lance', t, al, 1.35)
        e = math.exp(-((t - .25) / .035) ** 2)
        flare(L, cx + 4, cy, 90 + 50 * e, (.35 * g + 1.7 * e) * al, BLOOD, (0, math.pi / 2))
        yield L


def pierce(ts, px=2.0):
    """origin = the target's body, t = 0 on the last hit: the lance is through, and lets go of its petals"""
    sp = Spray(170, 5, (120, 620), (.15, .45), a=(-.8, .8), born=(0, .05), grav=220, flat=.9)
    s2 = Spray(90, 6, (60, 320), (.15, .4), born=(0, .05), grav=240, flat=.9)
    for t in ts:
        L = HD(*PIERCE, px)
        tip = through(t)
        e = math.exp(-(t / .06) ** 2)
        c = 1 - prog(t, .02, .34)
        L.add(heat(np.exp(-(((L.X - 40) / 130) ** 2 + (L.Y / 24) ** 2)) * .8 * c ** 1.5, BLOOD))
        z = clamp(t / .30)
        for x, w in ((0, 1.0), (tip * .62, .7)):                                # the air it went through
            rr = np.hypot((L.X - x) / .30, L.Y)
            L.add(heat(np.exp(-((rr - 12 - 74 * w * out3(z)) / (5 * (1 - z) + 1)) ** 2) * 1.2 * (1 - z) ** 1.2 * w, BLOOD))
        shock(L, 0, 62, 20 + 70 * out3(z), 13 * (1 - z) + 1.5, 1.1 * (1 - z) ** 1.3, t, BLOOD, .32, 4)
        blade(L, (tip - 330, 0), (tip + 24, 0), 11 * c + .4, 2.0 * c ** 1.2, t, BLOOD, 6, INK)
        blend.lay(L, 'moye-pierce', t, 1, 1.15)
        rays(L, 0, 0, 130, 1.5 * e, t, BLOOD, 5, inner=.12)
        flare(L, 0, 0, 190, 2.2 * math.exp(-(t / .07) ** 2), BLOOD, (0, math.pi / 2))
        flare(L, tip, 0, 80, 1.2 * c ** 2, BLOOD, (0, math.pi / 2))
        sparks(L, sp.at(t), BLOOD, 2.2)
        sparks(L, s2.at(t), BLOOD, 2.0)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'moye-ult-cut1': dict(fn=lambda ts, px=2.0: cut(ts, px, 0), ts=S(0, 28 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-cut2': dict(fn=lambda ts, px=2.0: cut(ts, px, 1), ts=S(0, 21 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-cut3': dict(fn=lambda ts, px=2.0: cut(ts, px, 2), ts=S(0, 14 / 30, 1 / 30), ms=1000 / 30),
    'moye-ult-lance': dict(fn=draw, ts=S(0, 15 * F), ms=25),
    'moye-ult-pierce': dict(fn=pierce, ts=S(0, 40 * F), ms=25),
}
