"""Draeven S2 Sovereign's Reprisal — blood gathers under him and runs up his blade; when he strikes, a clawed hand of blood
comes down on the three lanes, rakes them with five claws, stands a breath and bursts. Blood and hand come from Blender (b_gore.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, blade, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
F = 1 / 40


class HD(kit.HD):
    burn = (.0, .09, .08)


CLAW, WELL = (230, 300, 40, 206), (190, 170, 100, 138)
X, LAND, FLOOR, SIZE = 88, -30, 34, .64                                       # one cell ahead; the height of the palm when it is down; the floor under it; user 2026-12-22: "อยากให้เล็กลง"
_r = random.Random(4)
SHED = [(_r.uniform(-34, 34), _r.uniform(-84, 40), _r.uniform(-4, 26), _r.uniform(.30, .50), _r.uniform(1.1, 2.7), _r.uniform(-60, 60), _r.uniform(-60, 30)) for _ in range(44)]   # x, y, depth, when, size, speed


def pose(t):
    """palm x, y, turn, spread and curl of the fingers, how much of it is there, how far it has run away, its light: shared with the Blender scene"""
    dn = clamp(t / .095) ** 1.5
    st = clamp((t - .095) / .05)
    gone = smooth(prog(t, .32, .56))
    hit = math.exp(-((t - .09) / .035) ** 2)
    return X + 12 * (1 - dn), LAND - 104 * (1 - dn) + 4 * math.sin(st * math.pi) + 16 * gone, .10 - .10 * dn, 1.25 - .35 * st, .9 * st, clamp(t / .025), gone, .30 + 1.2 * hit + .25 * st


def claw(ts, px=2.0):
    """origin = his feet; the column struck is one cell ahead, three lanes tall; the hit comes at t = .08"""
    gash = [(-40, 1.5), (-20, 2.2), (-2, 2.7), (15, 2.4), (31, 1.6)]
    sp = Spray(110, 3, (90, 420), (.18, .5), a=(-math.pi, .1), born=(.06, .12), grav=520, flat=.9, spread=(40, 7))
    sb = Spray(80, 6, (50, 260), (.2, .45), born=(.34, .44), grav=520, flat=.9, spread=(24, 40))
    for t in ts:
        L = HD(*CLAW, px)
        gone = pose(t)[6]
        hit = math.exp(-((t - .09) / .035) ** 2)
        # the pool that opens under the claws
        z = out3(clamp((t - .07) / .20)) * (1 - smooth(prog(t, .56, .80)))
        if z > 0:
            n = sample('fine', L.X / 150, L.Y / 80, 4)
            m = sstep(1.02, .90, np.hypot((L.X - X) / (60 * z + 1), (L.Y - FLOOR) / (20 * z + 1)) + .30 * (n - .5))
            L.cover(m, GORE * .55 + BLOOD * .5 * (sample('ridge', L.X / 130, L.Y / 60 - t * .2, 5) ** 2)[..., None], .88)
            L.add(heat(m * np.clip(sample('ridge', L.X / 130, L.Y / 60 - t * .2, 5) - .6, 0, 1) ** 1.2 * 1.5, RED))
        if t > .05:
            zz = clamp((t - .07) / .32)
            shock(L, X, FLOOR, 20 + 56 * out3(zz), 12 * (1 - zz) + 1.5, 1.6 * (1 - zz) ** 1.3, t, RED, .34, 3)
        # five wounds, one across all three lanes, hang in the air behind the claws and close
        for k, (gx, w) in enumerate(gash):
            u = clamp((t - .012 * abs(k - 2)) / .10)
            c = 1 - smooth(prog(t, .14 + .02 * k, .40))
            if u > .16 and c > 0:
                blade(L, (X + gx * .86 + 18, -100), (X + gx * .86 - 4, max(-86 + 156 * u ** 1.4, -80)), (2.1 * w) * c ** .7 + .3, .62 * c, t + k, RED, k + 2, INK, 7)
        n = sample('fine', L.X / 90, L.Y / 130, 5) * .75 + .25 * np.clip((L.Y + 130) / 170, 0, 1)
        keep = sstep(-70, -46, L.Y - pose(t)[1] + 26 * (sample('fine', L.X / 26, L.Y / 150 + t * .6, 9) - .5))                # the arm runs out into drops above the wrist: a short hand
        if gone > 0:
            keep = keep * sstep(gone * 1.25 - .16, gone * 1.25 + .04, n)
        blend.lay(L, 'draeven-hand', t, clamp(t / .025), .80, mask=keep, deep=.16)
        rays(L, X, 18, 96, .9 * hit, t, RED, 5, inner=.12, flat=.8)
        flare(L, X, 22, 100, 1.5 * hit, RED, (0,))
        sparks(L, sp.at(t, X, FLOOR - 4), RED, 1.9)
        sparks(L, sb.at(t, X, -30), RED, 1.6)
        yield L


_r = random.Random(2)
STREAMS = [(TAU * i / 6 + _r.uniform(-.2, .2), _r.uniform(30, 46), _r.uniform(.02, .16), _r.uniform(-.4, .4)) for i in range(6)]
BEADS = [(_r.uniform(-44, 44), _r.uniform(0, .52), _r.uniform(.30, .46), _r.uniform(1.0, 2.4)) for _ in range(34)]                # x, when, life, size


def stream(st, t, n):
    """one stream winding up round him to the sword (up, behind): points with depth, the part of it that is there, whether it runs in front"""
    a, rad, b, w = st
    k = out3(clamp((t - b) / .34))
    aa = a + t * 1.3
    p = curve([(math.cos(aa) * rad, math.sin(aa) * rad * .34), (math.cos(aa + 1.2) * rad * .86, -26 + math.sin(aa + 1.2) * 9),
               (math.cos(aa + 2.5) * rad * .62 - 8, -56 + math.sin(aa + 2.5) * 7), (-26 + w * 14, -72), (-44, -72)], n)
    d = np.interp(np.linspace(0, 1, n), [0, .33, .66, 1], [math.sin(aa) * rad * .9, math.sin(aa + 1.2) * rad * .8, math.sin(aa + 2.5) * rad * .5, 0])
    return np.concatenate([p, d[:, None]], 1), smooth(prog(t, .46 + b * .5, .78)) * .96, k, math.sin(aa + .8) > .55


def well(ts, px=2.0):
    """origin = his feet: the blood he is owed gathers under him and climbs to the blade held behind"""
    for t in ts:
        B, L = HD(*WELL, px), HD(*WELL, px)
        u = out3(clamp(t / .26))
        end = 1 - smooth(prog(t, .70, .86))
        n = sample('fine', B.X / 150, B.Y / 80, 4)
        q = np.hypot(B.X / 58, B.Y / 20)
        m = sstep(u * 1.04, u * 1.04 - .12, q + .28 * (n - .5)) * end
        rp = .5 + .5 * np.cos(q * 26 - t * 22)
        B.cover(m, GORE * .55 + BLOOD * (.30 * rp ** 3 * np.clip(1.1 - q, 0, 1))[..., None], .9)
        B.add(heat((np.exp(-((q - u * .94 + .28 * (n - .5)) / .035) ** 2) * .9 + m * rp ** 8 * .55 * np.clip(1.1 - q, 0, 1)) * end, RED))
        blend.lay(B, 'draeven-well-far', t, 1, .82, deep=.14)
        blend.lay(L, 'draeven-well-near', t, 1, .82, deep=.14)
        g = .5 + 1.4 * math.exp(-((t - .68) / .06) ** 2)
        L.add(heat(np.exp(-(((L.X + 44) / 9) ** 2 + ((L.Y + 72) / 7) ** 2)) * 1.1 * g * u * end, RED))
        flare(L, -44, -72, 52, 1.2 * (g - .5) * end, RED, (.5, .5 + math.pi / 2))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'draeven-s2-well': dict(fn=well, ts=S(0, 26 / 30, 1 / 30), ms=1000 / 30, split=True),
    'draeven-s2-claw': dict(fn=claw, ts=S(0, 34 * F), ms=1000 / 40),
}
