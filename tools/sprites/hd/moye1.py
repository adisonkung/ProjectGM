"""Mo Ye S1 Orchid Sever — the first thrust opens a black orchid in the wound, the second cut takes it in two and the
halves come apart in petals. The flower comes from Blender (b_flora.py)."""
import math

import numpy as np

import blend
import kit
from kit import (Spray, blade, clamp, flare, heat, hexc, out3, prog, rays, smooth, sparks)

INK, WINE, CRIM, ROSE, PALE = hexc('0c0207'), hexc('4a0620'), hexc('c4113f'), hexc('ff5f8c'), hexc('fff0f4')
BLOOD = [(0, WINE * 0), (.12, WINE * .8), (.4, CRIM * .75), (.8, CRIM * 1.5 + ROSE * .3), (1.4, ROSE * 2.6), (2.6, PALE * 5), (4, PALE * 9)]
F = 1 / 40
CUT = .25                                                                    # the second hit, after the first
SLASH = (.80, -.60)                                                          # its direction
BOX = (230, 220, 115, 112)
opened = lambda t: clamp((t - .02) / .19)                                    # the flower, shared with the Blender scene
glow = lambda t: .30 + .9 * math.exp(-((t - .05) / .05) ** 2) + 1.2 * math.exp(-(max(0, t - CUT) / .05) ** 2) * (t > CUT)
left = lambda t: 1 - smooth(prog(t - CUT, .10, .50))


class HD(kit.HD):
    burn = (.14, .10, .12)


def bloom(ts, px=2.0):
    """origin = the target's body, t = 0 on the first hit"""
    sp1 = Spray(50, 3, (120, 420), (.10, .28), a=(-.7, .7), grav=160, flat=1)
    sp2 = Spray(110, 5, (110, 460), (.16, .44), a=(-1.3, .1), born=(CUT, CUT + .04), grav=260, flat=1, spread=(20, 14))
    dx, dy = SLASH
    for t in ts:
        L = HD(*BOX, px)
        cut = max(0, t - CUT)
        gone = 1 - left(t)
        u, g = opened(t), glow(t)
        L.add((np.exp(-(np.hypot(L.X, L.Y) / 58) ** 2 * 1.5) * (.05 + .13 * u) * (1 - gone) * (1 + g))[..., None] * CRIM)
        blend.lay(L, 'moye-orchid', t, 1, 1.25, deep=.55)
        if cut <= 0 and u > .5:                                              # the throat glows like a coal
            L.add(heat(np.exp(-((L.X / 5) ** 2 + ((L.Y - 3) / 6) ** 2)) * 1.6 * u * g, BLOOD))
        c = 1 - prog(t, 0, .13)
        if c > 0:                                                            # the thrust
            blade(L, (-92, 5), (-92 + 178 * out3(clamp(t / .04)), -3), 5 * c + .3, 1.7 * c, t, BLOOD, 3, INK)
            flare(L, 0, 0, 104, 1.9 * c ** 2, BLOOD, (0, math.pi / 2))
        if cut > 0:                                                          # the cut
            c = 1 - prog(cut, 0, .22)
            k = out3(clamp(cut / .045))
            blade(L, (-dx * 100, -dy * 100), (-dx * 100 + dx * 205 * k, -dy * 100 + dy * 205 * k), 9 * c ** .8 + .3, 2.0 * c, t, BLOOD, 5, INK, 0)
            rays(L, 0, 0, 74, 1.1 * c ** 2.4, t, BLOOD, 4, inner=.16)
            flare(L, 0, 0, 128, 2.0 * c ** 2.4, BLOOD, (math.atan2(dy, dx), math.atan2(dy, dx) + math.pi / 2))
        sparks(L, sp1.at(t), BLOOD, 2.2)
        sparks(L, sp2.at(t), BLOOD, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'moye-s1-orchid': dict(fn=bloom, ts=S(0, 32 * F), ms=25)}
