"""Mordrienne S2 Cinderbind Hex — the ground under the enemies opens an eye. Its lids are black stone; the emerald iris looks from one
to the other while she works, then widens, and when she strikes again the eye burns up through them and shuts in ash.
Eye, lids and splinters come from Blender (b_curse.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import candle

INK, MOSS, JADE, VENOM, PALE = hexc('050a08'), hexc('0c3324'), hexc('12b56e'), hexc('8dffb4'), hexc('f3fff4')
HEX = [(0, MOSS * 0), (.12, MOSS * 1.1), (.4, JADE * .8), (.8, JADE * 1.4 + VENOM * .15), (1.4, VENOM * 2.4), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 30
RX, RY = 90, 43                                                              # the 2 x 2 on the ground
SNAP = .87                                                                   # her second strike, after the first


class HD(kit.HD):
    burn = (.10, .10, .10)


EYE, GAZE = (270, 190, 135, 112), (270, 270, 135, 216)


def state(t):
    """where the eye looks -1..1, its pupil 0 slit .. 1 wide, how far the lids stand open, light, how far it is there, how far it has crumbled: shared with the Blender scene"""
    op = smooth(clamp((t - .06) / .16)) * (1 - .10 * math.sin(clamp((t - .30) / .08) * math.pi)) * (1 + .22 * smooth(prog(t, SNAP - .05, SNAP + .05)))
    shut = smooth(prog(t, SNAP + .26, SNAP + .36))
    look = -.85 * smooth(prog(t, .22, .30)) + 1.75 * smooth(prog(t, .42, .50)) - .90 * smooth(prog(t, .64, .72))
    pu = .10 + .10 * math.sin(t * 13) * (t < .6) + .85 * smooth(prog(t, .66, .84)) - .95 * smooth(prog(t, SNAP + .02, SNAP + .10))
    hit = math.exp(-((t - SNAP - .08) / .05) ** 2)
    e = (.55 + .45 * clamp(t / .2) + .5 * smooth(prog(t, .66, .86)) + 1.3 * hit) * (1 - .75 * shut)
    return look, clamp(pu), op * .80 * (1 - shut), e, smooth(clamp(t / .09)), smooth(prog(t, SNAP + .34, SNAP + .66))


def watch(ts, px=2.0):
    """origin = the middle of the area on the ground; t = 0 on her first strike, SNAP on the second, the hit .10 later"""
    r = random.Random(6)
    mot = [(r.uniform(-84, 84), r.uniform(-34, 34), r.uniform(20, 70), r.uniform(.1, 1.0), r.uniform(.3, .55), r.uniform(.6, 1.6)) for _ in range(40)]
    for t in ts:
        L = HD(*EYE, px)
        _, _, op, e, born, crumble = state(t)
        g = np.exp(-(((L.X / RX) ** 2 + (L.Y / RY) ** 2)) * .9)
        L.add((g * .22 * e * born * (1 - crumble))[..., None] * JADE)
        z = clamp(t / .30)
        shock(L, 0, 0, 40 + 66 * out3(z), 14 * (1 - z) + 1.5, 1.2 * (1 - z) ** 1.3, t, HEX, RY / RX, 3)
        n = sample('fine', L.X / 150 + .3, L.Y / 110, 5)
        keep = None if crumble <= 0 else sstep(crumble * 1.2 - .10, crumble * 1.2 + .05, n)
        blend.lay(L, 'mordrienne-eye', t, born, 1.0, mask=keep, deep=.12)
        if crumble > 0:                                                       # it falls to ash from green edges
            m = HD(*EYE, px)
            blend.lay(m, 'mordrienne-eye', t)
            L.add(heat(np.clip(m.a, 0, 1) * np.exp(-((n - crumble * 1.2 + .02) / .045) ** 2) * 1.2 * (1 - crumble), HEX))
        L.add((np.exp(-(((L.X - state(t)[0] * 27) / 40) ** 2 + (L.Y / 34) ** 2)) * .16 * e * op)[..., None] * VENOM)
        if t > SNAP:
            zz = clamp((t - SNAP - .06) / .34)
            shock(L, 0, 0, 40 + 84 * out3(zz), 18 * (1 - zz) + 1.5, 1.7 * (1 - zz) ** 1.3 * (zz > 0), t, HEX, RY / RX, 4)
        for x, y, v, b, lf, s in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y + v * q) ** 2) / (.95 * s) ** 2)) * 1.4 * math.sin(math.pi * q), HEX))
        yield L


_r = random.Random(4)
SHARDS = [(TAU * i / 24 + _r.uniform(-.2, .2), _r.uniform(60, 230), _r.uniform(150, 420), _r.uniform(8, 20), _r.uniform(-6, 6), _r.uniform(0, TAU), _r.uniform(-9, 9), _r.uniform(.34, .58)) for i in range(24)]   # angle, speeds, size, spin, life


def burn(ts, px=2.0):
    """origin = the middle of the area; t = 0 on her second strike, the hit at .10. the gaze stands up out of the pupil, the rim takes fire"""
    r = random.Random(4)
    rim = [(TAU * i / 30 + r.uniform(-.07, .07), r.uniform(26, 62), r.uniform(0, .05), r.uniform(0, 9)) for i in range(30)]
    sp = Spray(140, 6, (80, 420), (.2, .5), a=(-math.pi, 0), born=(.07, .13), grav=330, flat=1, spread=(60, 14))
    up = Spray(90, 8, (120, 520), (.18, .42), a=(-math.pi * .62, -math.pi * .38), born=(.06, .34), grav=-40, flat=1, spread=(16, 6))
    for t in ts:
        B, L = HD(*GAZE, px), HD(*GAZE, px)
        hit = math.exp(-((t - .10) / .045) ** 2)
        k = clamp((t - .05) / .05) * (1 - smooth(prog(t, .30, .50)))
        w = 6 + 25 * k ** .8
        h = out3(clamp((t - .05) / .08))
        v = -B.Y / 206
        sway = (sample('cloud', v * .25 - t * .9, np.float32(.3), 6) - .5) * 20 * np.clip(v, 0, 1)
        n = sample('ridge', (B.X + sway) / 80, B.Y / 260 + t * 2.6, 5)
        c = sample('cloud', (B.X + sway) / 110 + .4, B.Y / 200 + t * 2.0, 7)
        q = np.abs(B.X + sway) / (w * (1.05 - .45 * np.clip(v, 0, 1)) * (.62 + .75 * c))
        m = np.exp(-(q ** 2.4)) * sstep(-.05, .02, v) * sstep(h * 1.02, h * .70, v + .22 * (c - .5)) * np.clip(1.08 - v, 0, 1) ** .5
        B.cover(np.exp(-(q / 1.35) ** 2.4) * sstep(-.05, .02, v) * sstep(h * 1.02, h * .72, v + .22 * (c - .5)) * min(1, k * 1.5), INK * .9 + MOSS * .35 * c[..., None], .78)
        B.add(heat(m * (.20 + 1.9 * n ** 1.9 + np.exp(-(q / .32) ** 2) * 1.2) * k * (1 + .6 * hit), HEX))
        rays(B, 0, -8, 150, .9 * hit, t, HEX, 4, inner=.14)
        for a, fh, b, sd in sorted(rim, key=lambda z: math.sin(z[0])):          # fire along the lids
            f = out3(clamp((t - .07 - b) / .08)) * (1 - smooth(prog(t, .30 + b * 2, .62 + b * 2)))
            if f > .02:
                x = math.cos(a) * RX * .92
                y = math.copysign(abs(math.sin(a)) ** 1.2, math.sin(a)) * RY * .86
                C = L if math.sin(a) > .12 else B
                candle(C, x, y + 3, fh * (.30 + .70 * f) * (.62 if math.sin(a) > .12 else 1), .85 * f, t * 1.7, HEX, sd, INK)
        blend.lay(B, 'mordrienne-shards-far', t, 1, 1.0, deep=.10)
        blend.lay(L, 'mordrienne-shards-near', t, 1, 1.0, deep=.10)
        flare(L, 0, -10, 150, 1.1 * hit, HEX, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -4), HEX, 1.9)
        sparks(B, up.at(t, 0, -10), HEX, 1.9)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'mordrienne-s2-eye': dict(fn=watch, ts=S(0, 47 * F), ms=1000 / 30),
    'mordrienne-s2-gaze': dict(fn=burn, ts=S(0, 23 * F), ms=1000 / 30, split=True),
}
