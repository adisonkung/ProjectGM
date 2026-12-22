"""Draeven Ultimate Blood Dominion — while he holds the blade a small crown of blood turns over his head; the stroke drives it into
the ground, and it comes up again as wide as his domain: a crown of black iron and blood whose points close over the enemies,
then runs back into the pool. Crown and drops come from Blender (b_gore.py)."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
F = 1 / 30


class HD(kit.HD):
    burn = (.0, .09, .08)


DOMAIN, OATH = (330, 280, 165, 206), (150, 180, 75, 162)
RX, RY = 104, 47


def state(t):
    """the great crown: how far it is out of the ground, how far its points have closed, how far it has sunk back, how far it is eaten away, end of the pool, light"""
    lift = out3(clamp((t + .012) / .10))
    shut = smooth(clamp((t - .07) / .10)) * 1.0 - .10 * math.exp(-((t - .20) / .04) ** 2)
    melt = smooth(prog(t, .74, 1.10))
    hit = math.exp(-(t / .045) ** 2) + .8 * math.exp(-((t - .16) / .035) ** 2)
    return lift * (1 - .75 * melt), shut * (1 - .5 * melt), melt, smooth(prog(t, .84, 1.12)), 1 - smooth(prog(t, 1.02, 1.30)), .35 + 1.3 * hit + .12 * math.sin(t * 24)


def hover(t):
    """the small crown over his head: height, how far it is made, how much of it is left, light, turn"""
    fall = smooth(prog(t, .90, 1.02))
    return -112 + 4 * math.sin(t * 5) - 10 * smooth(prog(t, .78, .90)) + 96 * fall, smooth(clamp((t - .12) / .34)), 1 - smooth(prog(t, .98, 1.06)), \
        .35 + 1.1 * math.exp(-((t - .46) / .06) ** 2) + .8 * smooth(prog(t, .78, .92)), t * 1.7


def drop(L, x, y, w, ln, alpha=1.0, turn=0.0):
    """a rendered drop; (x, y) = its lowest point, w = half its width, ln = its length"""
    blend.put(L, 'draeven-drop', int(clamp((ln / w * 3 - 6) / 30) * 6 + .5), x, y, w / 3, turn, alpha, .8)


def domain(ts, px=2.0):
    """origin = the ground in the middle of the two columns ahead; the hit comes at t = 0"""
    r = random.Random(5)
    drip = [(r.uniform(0, TAU), r.uniform(.2, .95), r.uniform(.70, 1.0), r.uniform(7, 18), r.uniform(1.4, 2.7)) for _ in range(34)]
    sp = Spray(190, 3, (90, 480), (.2, .55), a=(-math.pi, 0), born=(0, .06), grav=520, flat=1, spread=(96, 26))
    s2 = Spray(90, 8, (40, 220), (.2, .45), a=(-math.pi, 0), born=(.12, .17), grav=300, flat=1, spread=(40, 16))
    for t in ts:
        B, L = HD(*DOMAIN, px), HD(*DOMAIN, px)
        lift, _, _, gone, end, e = state(t)
        # the pool: a black mirror with red running under it
        z = out3(clamp((t + .03) / .16))
        n = sample('fine', B.X / 260, B.Y / 130, 4)
        q = np.hypot(B.X / (RX * 1.32), B.Y / (RY * 1.36))
        m = sstep(z * 1.02, z * 1.02 - .10, q + .24 * (n - .5)) * end
        rp = .5 + .5 * np.cos(q * 30 - t * 16)
        v = sample('ridge', B.X / 210 + t * .05, B.Y / 90 - t * .15, 5)
        B.cover(m, GORE * .45 + BLOOD * (.28 * rp ** 4 + .55 * np.clip(v - .55, 0, 1) * 2)[..., None], .92)
        B.add(heat((np.exp(-((q + .24 * (n - .5) - z * .95) / .022) ** 2) * .9 + m * np.clip(v - .62, 0, 1) * 2.4 * (.4 + e * .5) + m * np.exp(-(q / .55) ** 2) * .22 * e) * end, RED))
        zz = clamp((t + .01) / .40)
        shock(B, 0, 0, 60 + 100 * out3(zz), 26 * (1 - zz) + 2, 1.9 * (1 - zz) ** 1.3, t, RED, RY / RX, 3)
        rays(B, 0, -20, 180, 1.0 * math.exp(-(max(t, 0) / .10) ** 2), t, RED, 5, inner=.18, flat=.8)
        for C, side in ((B, 'far'), (L, 'near')):
            keep = None if gone <= 0 else sstep(gone * 1.2 - .12, gone * 1.2 + .04, sample('fine', C.X / 120, C.Y / 120, 4))
            blend.lay(C, f'draeven-crown-{side}', t, 1, .92, mask=keep, deep=.12)
        for a, k, b, ln, w in drip:                                          # blood runs off the iron
            s = t - (b - .55)
            C = L if math.sin(a) > 0 else B
            if 0 < s < .55 and lift > .2:
                x, y0 = math.cos(a) * RX, math.sin(a) * RY
                yy = y0 - 24 - 80 * k + 30 * s + 420 * s * s
                if yy < y0 + 2:
                    drop(C, x, yy, w, ln * min(1, s * 8))
        flare(L, 0, -14, 190, 1.2 * math.exp(-(t / .05) ** 2) + .7 * math.exp(-((t - .16) / .04) ** 2), RED, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0), RED, 1.9)
        sparks(L, s2.at(t, 0, -70), RED, 1.9)
        yield B, L


def oath(ts, px=2.0):
    """origin = his feet: drops of blood rise and make a crown over his head while he holds the blade; it falls with the stroke at .95"""
    r = random.Random(3)
    dr = [(r.uniform(0, TAU), r.uniform(20, 48), r.uniform(0, .55), r.uniform(.28, .42), r.uniform(1.2, 2.8)) for _ in range(40)]
    for t in ts:
        B, L = HD(*OATH, px), HD(*OATH, px)
        y, make, a, e, _ = hover(t)
        fall = smooth(prog(t, .90, 1.02))
        n = sample('fine', B.X / 140, B.Y / 70, 4)
        q = np.hypot(B.X / 48, B.Y / 17) + .30 * (n - .5)
        m = sstep(out3(clamp(t / .3)), out3(clamp(t / .3)) - .14, q) * a
        rp = .5 + .5 * np.cos(q * 24 - t * 18)
        B.cover(m, GORE * .5 + BLOOD * (.35 * rp ** 4)[..., None], .88)
        B.add(heat((m * rp ** 8 * .5 * np.clip(1.05 - q, 0, 1) + np.exp(-((q - .93 * out3(clamp(t / .3))) / .03) ** 2) * .6) * a, RED))
        for an, rad, b, lf, w in dr:
            s = (t - b) / lf
            if 0 < s < 1:
                k = smooth(s)
                xx, zz = math.cos(an + 2.6 * k) * (rad * (1 - k) + 19 * k), math.sin(an + 2.6 * k)
                yy = zz * (rad * (1 - k) + 19 * k) * .34 + (y + 2) * k
                C = L if zz > 0 else B
                al = min(1, s * 5)
                drop(C, xx, yy, w, w * (2.6 + 3 * math.sin(math.pi * s)), al)
        if make > 0 and a > 0:
            C = L
            C.add((np.exp(-((C.X / 30) ** 2 + ((C.Y - y + 8) / 20) ** 2)) * .16 * e * a)[..., None] * SCAR)
            for q, side in ((B, 'far'), (L, 'near')):
                blend.lay(q, f'draeven-oath-{side}', t, min(1, make * 3) * a, .92, deep=.12)
        if fall > 0:                                                         # a red streak where it fell
            c = 1 - prog(t, .94, 1.10)
            L.add(heat(np.exp(-((L.X / (12 * c + .5)) ** 2)) * sstep(-122, -100, L.Y) * sstep(4, -10, L.Y) * (L.Y < y) * 1.0 * c, RED))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'draeven-ult-crown': dict(fn=domain, ts=S(0, 39 * F), ms=1000 / 30, split=True),
    'draeven-ult-oath': dict(fn=oath, ts=S(0, 33 * F), ms=1000 / 30, split=True),
}
