"""Draeven S2 Sovereign's Reprisal — blood gathers under him and runs up his blade; when he strikes, a hand of blood as tall as the
column comes down on the three lanes, rakes them with five claws, stands a breath and bursts. Draft: the hand is drawn in code."""
import math
import random

import numpy as np

import kit
from kit import TAU, Spray, blade, clamp, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import drop, flesh, gore

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
WET = (GORE * .45 + INK * .5, BLOOD * .95, PALE * .60)
ROPE = (GORE * .5 + INK * .4, BLOOD * 1.0, PALE * .7)
F = 1 / 40


class HD(kit.HD):
    burn = (.0, .09, .08)


def rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c])


def hand(L, x, y, an, spread, curl, gone, glow, t, sc=1.0):
    """a clawed hand seen from the back, fingers down; (x, y) = the middle of the palm"""
    caps = []
    P = lambda q: rot(np.asarray(q, np.float32) * sc, an) + (x, y)

    def limb(a, b, r0, r1, z=0):
        a, b = P(a), P(b)
        caps.append((a[0], a[1], b[0], b[1], r0 * sc, r1 * sc, z))
    limb((-3, -86), (0, -44), 6, 15, -6)                                       # it is torn off above the wrist
    limb((-3, -60), (-1, -30), 16, 20, -3)
    for k in range(4):                                                      # the back of the hand
        limb((-13 + 9 * k, -30), (-25 + 17 * k, 16), 12, 11.5, 1)
    limb((-12, -10), (14, -8), 21, 21, -4)
    tips = []
    for k, (bx, l1, l2, l3) in enumerate(((-26, 30, 25, 29), (-9, 36, 30, 33), (9, 35, 30, 33), (26, 29, 24, 28))):
        a = (k - 1.5) * .17 * spread
        p0 = np.array([bx, 18.0])
        p1 = p0 + l1 * np.array([math.sin(a), math.cos(a)]) * (1 - .10 * curl)
        a2 = a * .5 - .06
        p2 = p1 + l2 * np.array([math.sin(a2), math.cos(a2)]) * (1 - .22 * curl)
        a3 = a2 - .20 - .25 * curl
        p3 = p2 + l3 * np.array([math.sin(a3), math.cos(a3)])
        limb(p0, p1, 10.0, 8.2, 3)
        limb(p1, p2, 8.4, 6.6, 5)
        q = p2 + (p3 - p2) * .55 + np.array([2.5, 0])
        limb(p2, q, 6.2, 4.0, 3)
        limb(q, p3, 4.0, .5, 1)
        tips.append(P(p3))
    p0, p1, p2, p3 = (-24, -12), (-47, 6), (-55, 30), (-48, 58)                 # thumb
    limb(p0, p1, 12, 9, 2)
    limb(p1, p2, 8.6, 6.4, 3)
    limb(p2, p3, 5.8, .6, 2)
    tips.insert(0, P(p3))
    flesh(L, caps, WET, RED, gone=gone, seed=3, glow=glow)
    return tips


def claw(ts, px=2.0):
    """origin = his feet; the column struck is one cell ahead, three lanes tall; the hit comes at t = .08"""
    X = 88
    r = random.Random(4)
    gash = [(-54, 1.6), (-30, 2.6), (-8, 3.2), (16, 2.8), (38, 1.9)]
    sp = Spray(130, 3, (90, 460), (.18, .5), a=(-math.pi, .1), born=(.06, .12), grav=520, flat=.9, spread=(50, 8))
    sb = Spray(120, 6, (60, 340), (.2, .5), born=(.42, .52), grav=520, flat=.9, spread=(34, 60))
    drip = [(r.uniform(-46, 46), r.uniform(-150, 40), r.uniform(.40, .62), r.uniform(8, 20), r.uniform(1.4, 2.8)) for _ in range(26)]
    for t in ts:
        L = HD(270, 380, 40, 276, px)
        dn = clamp(t / .095) ** 1.5
        st = clamp((t - .095) / .05)
        gone = smooth(prog(t, .40, .66))
        y = -196 + 160 * dn + 5 * math.sin(st * math.pi) + 26 * gone
        x = X + 14 * (1 - dn)
        hit = math.exp(-((t - .09) / .035) ** 2)
        # the pool that opens under the claws
        z = out3(clamp((t - .07) / .20)) * (1 - smooth(prog(t, .62, .86)))
        if z > 0:
            rx = (L.X - X) / (74 * z + 1)
            ry = (L.Y - 62) / (24 * z + 1)
            n = sample('fine', L.X / 150, L.Y / 80, 4)
            m = sstep(1.02, .90, np.hypot(rx, ry) + .30 * (n - .5))
            L.cover(m, GORE * .55 + BLOOD * .5 * (sample('ridge', L.X / 130, L.Y / 60 - t * .2, 5) ** 2)[..., None], .88)
            L.add(heat(m * np.clip(sample('ridge', L.X / 130, L.Y / 60 - t * .2, 5) - .6, 0, 1) ** 1.2 * 1.5, RED))
        if t > .05:
            zz = clamp((t - .07) / .32)
            shock(L, X, 62, 26 + 70 * out3(zz), 15 * (1 - zz) + 1.5, 1.7 * (1 - zz) ** 1.3, t, RED, .34, 3)
        tips = None
        # five wounds left hanging in the air behind the claws
        for k, (gx, w) in enumerate(gash):
            u = clamp((t - .012 * abs(k - 2)) / .10)
            c = 1 - smooth(prog(t, .16 + .02 * k, .50))
            if u > 0 and c > 0:
                y1 = -170 + 252 * u ** 1.4
                blade(L, (X + gx + 30, -186), (X + gx - 6, max(y1, -150)), (3.1 * w) * c ** .7 + .4, .95 * c, t + k, RED, k + 2, INK, 9)
        al = clamp(t / .025)
        if gone < .99 and al > 0:
            tips = hand(L, x, y, .10 - .10 * dn, 1.25 - .35 * st, .9 * st, gone, .25 + 1.1 * hit + .3 * st, t, .98)
            # the arm comes out of nothing: ribbons of blood wind into the wrist, thin at the top
            for k in range(6):
                a0 = k * TAU / 6 + t * 7
                sp_ = lambda q, rad: x - 2 + rad * math.cos(a0 + q * 3.6)
                p = curve([(sp_(0, 30), y - 190 + 9 * (k % 3)), (sp_(.3, 22), y - 158), (sp_(.6, 15), y - 126), (sp_(.85, 9), y - 96), (sp_(1, 5), y - 66)], 14)
                gore(L, p, np.linspace(.3, 1, len(p)) ** 1.3 * 6.2 * (1 - gone) * al, t + k, ROPE, RED, .8, k + 1, 3)
            if st > 0:
                for q in tips[1:]:
                    L.add(heat(np.exp(-(((L.X - q[0]) / 9) ** 2 + ((L.Y - q[1]) / 5) ** 2)) * (1.6 * hit + .5) * (1 - gone), RED))
        for dx, dy, b, ln, w in drip:                                        # it runs off as it lets go
            s = t - b
            if 0 < s < .34:
                yy = dy - 30 + 60 * s + 620 * s * s
                if yy < 70:
                    drop(L, X + dx, yy, w * 1.15, ln * min(1, s * 9), ROPE, RED)
        rays(L, X, 40, 120, 1.0 * hit, t, RED, 5, inner=.12, flat=.8)
        flare(L, X, 44, 120, 1.7 * hit, RED, (0,))
        sparks(L, sp.at(t, X, 58), RED, 1.9)
        sparks(L, sb.at(t, X, -30), RED, 1.7)
        yield L


def well(ts, px=2.0):
    """origin = his feet: the blood he is owed gathers under him and climbs to the blade held behind"""
    r = random.Random(2)
    st = [(TAU * i / 6 + r.uniform(-.2, .2), r.uniform(30, 46), r.uniform(.02, .16), r.uniform(-.4, .4)) for i in range(6)]
    drops = [(r.uniform(-44, 44), r.uniform(0, .52), r.uniform(.30, .46), r.uniform(1.2, 2.6)) for _ in range(34)]
    for t in ts:
        B, L = HD(190, 170, 100, 138, px), HD(190, 170, 100, 138, px)
        u = out3(clamp(t / .26))
        end = 1 - smooth(prog(t, .70, .86))
        n = sample('fine', B.X / 150, B.Y / 80, 4)
        q = np.hypot(B.X / 58, B.Y / 20)
        m = sstep(u * 1.04, u * 1.04 - .12, q + .28 * (n - .5)) * end
        rp = .5 + .5 * np.cos(q * 26 - t * 22)
        B.cover(m, GORE * .55 + BLOOD * (.30 * rp ** 3 * np.clip(1.1 - q, 0, 1))[..., None], .9)
        B.add(heat((np.exp(-((q - u * .94 + .28 * (n - .5)) / .035) ** 2) * .9 + m * rp ** 8 * .55 * np.clip(1.1 - q, 0, 1)) * end, RED))
        for a, rad, b, w in sorted(st, key=lambda k: math.sin(k[0])):          # streams winding up round him to the sword (up, behind)
            k = out3(clamp((t - b) / .34))
            if k <= 0:
                continue
            aa = a + t * 1.3
            pts = curve([(math.cos(aa) * rad, math.sin(aa) * rad * .34), (math.cos(aa + 1.2) * rad * .86, -26 + math.sin(aa + 1.2) * 9),
                         (math.cos(aa + 2.5) * rad * .62 - 8, -56 + math.sin(aa + 2.5) * 7), (-26 + w * 14, -72), (-44, -72)], 14)
            i0, i1 = int(len(pts) * smooth(prog(t, .46 + b * .5, .78)) * .96), int(len(pts) * k)
            if i1 - i0 > 4:
                C = L if math.sin(aa + .8) > .55 else B
                p = pts[i0:i1]
                gore(C, p, 2.9 * np.sin(np.linspace(.18, math.pi * .96, len(p))) ** .7, t + a, ROPE, RED, 1, 2, 3.0)
        for x, b, lf, w in drops:
            s = (t - b) / lf
            if 0 < s < 1:
                yy = -86 * s ** 1.4
                xx = x * (1 - s * .55) - 26 * s
                drop(L, xx, yy, w, w * 4.2, ROPE, RED, math.sin(math.pi * s) ** .5)
        g = .5 + 1.4 * math.exp(-((t - .68) / .06) ** 2)
        L.add(heat(np.exp(-(((L.X + 44) / 9) ** 2 + ((L.Y + 72) / 7) ** 2)) * 1.1 * g * u * end, RED))
        flare(L, -44, -72, 52, 1.2 * (g - .5) * end, RED, (.5, .5 + math.pi / 2))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'draeven-s2-well': dict(fn=well, ts=S(0, 26 / 30, 1 / 30), ms=1000 / 30, split=True),
    'draeven-s2-claw': dict(fn=claw, ts=S(0, 34 * F), ms=1000 / 40),
}
