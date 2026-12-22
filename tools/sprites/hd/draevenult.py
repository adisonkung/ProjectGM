"""Draeven Ultimate Blood Dominion — while he holds the blade a small crown of blood turns over his head; the stroke drives it into
the ground, and it comes up again as wide as his domain: a crown of black iron and blood whose points close over the enemies,
then runs back into the pool. Draft: the crown is drawn in code."""
import math
import random

import numpy as np

import kit
from extra import cover, window
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from sketch import drop, lines, pane

INK, GORE, BLOOD, SCAR, ROSE, PALE = hexc('080204'), hexc('3a0208'), hexc('9c0414'), hexc('f01c2c'), hexc('ff8a80'), hexc('fff2ee')
RED = [(0, GORE * 0), (.12, GORE * 1.3), (.4, BLOOD * 1.3), (.8, SCAR * 1.4), (1.4, SCAR * 2.0 + ROSE * .8), (2.6, ROSE * 2 + PALE * 3), (4, PALE * 9)]
ROPE = (GORE * .6, BLOOD * 1.3, PALE * .9)
IRON = hexc('2a1418')
F = 1 / 30
SUN = np.array([-.55, -.45, .70])                                            # world light: x right, y toward the viewer is -, z up


class HD(kit.HD):
    burn = (.0, .09, .08)


def crown(B, L, cx, cy, rx, ry, H, turn, lift, shut, e, t, gone, n=12, melt=0.0, gem=1.0):
    """points of iron standing on a ring. lift 0..1 = how far it is out of the ground, shut = how far the points lean in"""
    k = H / 100
    band = 24 * k
    drop = (1 - lift) * (H * 1.12)
    P = lambda a, r, z: (cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r - max(0, z - drop) * (1 - melt * .55))
    parts = []
    step = TAU / n

    def face(a0, a1, z0, z1, r0=1.0, r1=1.0):
        return [P(a0, r0, z0), P(a1, r0, z0), P(a1, r1, z1), P(a0, r1, z1)]
    for i in range(n * 3):                                                   # the band
        a = turn + (i + .5) * step / 3
        parts.append((math.sin(a), 0, a, i))
    for i in range(n):
        parts.append((math.sin(turn + i * step) + .001, 1, turn + i * step, i))
    tex = {id(C): sample('fine', C.X / 90, C.Y / 90, 6) for C in (B, L)}
    eat = {id(C): sstep(gone * 1.2 - .12, gone * 1.2 + .04, sample('fine', C.X / 120, C.Y / 120, 4)) if gone > 0 else None for C in (B, L)}
    s0 = max(.6, k)
    for d, kind, a, i in sorted(parts, key=lambda q: q[0]):
        C = L if d > 0 else B
        out = 1 if d > 0 else -1                                             # the near half shows its outside, the far half its inside
        nrm = lambda da, up=.25: np.array([math.cos(a + da) * out, math.sin(a + da) * out, up])
        lam = lambda v: clamp(float(v @ np.array([SUN[0], .45, SUN[2]])) / float(np.linalg.norm(v)))
        if kind == 0:
            a0, a1 = a - step / 6 * 1.04, a + step / 6 * 1.04
            sl, m = pane(C, face(a0, a1, 0, band))
            if sl is None:
                continue
            if gone > 0:
                m = m * eat[id(C)][sl]
            q = lam(nrm(0))
            cover(C, sl, m, IRON * (.25 + 1.3 * q) + BLOOD * (.06 + .42 * q ** 2))
            if lift > .3 and gone < .9:
                lines(C, sl, [(*P(a0, 1, band), *P(a1, 1, band), .9 * s0, .9), (*P(a0, 1, band * .22), *P(a1, 1, band * .22), .6 * s0, .5)], RED, (.40 + .8 * e) * (1 - gone))
            continue
        big = i % 2 == 0
        h = H * (1.0 if big else .66)
        w = step * (.47 if big else .34)
        lean = (1.16 - .52 * shut) if big else (1.12 - .34 * shut)
        mid = 1 + (lean - 1) * .28 + .05
        zt, zs, zb = band + h, band + h * .34, band * .9
        for s, da in ((-1, -.55), (1, .55)):                                  # two faces with a ridge between them
            poly = [P(a, 1.02, zb), P(a + s * w * .42, 1.0, zb), P(a + s * w * .30, 1.0, band + h * .12), P(a + s * w, mid, zs), P(a + s * w * .36, mid + (lean - mid) * .42, band + h * .60), P(a, lean, zt), P(a, mid + .02, zs)]
            sl, m = pane(C, poly)
            if sl is None:
                continue
            if gone > 0:
                m = m * eat[id(C)][sl]
            q = lam(nrm(da * 1.5, .45))
            tx = tex[id(C)][sl][..., None]
            wet = np.clip((cy - C.Y[sl]) / (H * 1.3), 0, 1)[..., None]
            col = IRON * (.20 + 1.15 * q) * (.5 + .8 * tx) + BLOOD * (.05 + .95 * q ** 1.3) * (1.05 - .85 * wet) * (.35 + 1.0 * tx) + PALE * (q ** 4 * .16 * tx ** 2)
            cover(C, sl, m, col)
            if gone < .9 and lift > .15:
                hot = 1.0 if s < 0 else .55
                lines(C, sl, [(*poly[4], *poly[5], .75 * s0, .95 * hot), (*poly[3], *poly[4], .7 * s0, .7 * hot), (*poly[6], *poly[5], .7 * s0, .55), (*poly[2], *poly[3], .6 * s0, .5 * hot)], RED, (.45 + 1.0 * e) * (1 - gone))
        if big and gem and lift > .5:                                         # a ruby under every tall point
            gx, gy = P(a, 1.03, band * .60)
            r = 5.2 * k * gem
            sl = window(C, (gx - r * 3, gy - r * 3), (gx + r * 3, gy + r * 3))
            if sl is None:
                continue
            X, Y = C.X[sl] - gx, C.Y[sl] - gy
            d2 = np.hypot(X, Y)
            vis = clamp(abs(math.sin(a)) * 3) * (1 - gone)
            cover(C, sl, np.clip((r - d2) * C.k * .8 + .5, 0, 1) * vis, BLOOD * .9)
            C.light[sl] += heat((np.exp(-(d2 / (r * .8)) ** 2) * (.5 + 1.1 * e) + np.exp(-(((X + r * .35) ** 2 + (Y + r * .35) ** 2) / (r * .3) ** 2)) * 1.4) * vis, RED)


def domain(ts, px=2.0):
    """origin = the ground in the middle of the two columns ahead; the hit comes at t = 0"""
    RX, RY = 104, 47
    r = random.Random(5)
    drip = [(r.uniform(0, TAU), r.uniform(.2, .95), r.uniform(.70, 1.0), r.uniform(7, 18), r.uniform(1.4, 2.7)) for _ in range(34)]
    sp = Spray(190, 3, (90, 480), (.2, .55), a=(-math.pi, 0), born=(0, .06), grav=520, flat=1, spread=(96, 26))
    s2 = Spray(90, 8, (40, 220), (.2, .45), a=(-math.pi, 0), born=(.12, .17), grav=300, flat=1, spread=(40, 16))
    for t in ts:
        B, L = HD(330, 280, 165, 206, px), HD(330, 280, 165, 206, px)
        lift = out3(clamp((t + .012) / .10))
        shut = smooth(clamp((t - .07) / .10)) * 1.0 - .10 * math.exp(-((t - .20) / .04) ** 2)
        melt = smooth(prog(t, .74, 1.10))
        gone = smooth(prog(t, .84, 1.12))
        end = 1 - smooth(prog(t, 1.02, 1.30))
        hit = math.exp(-(t / .045) ** 2) + .8 * math.exp(-((t - .16) / .035) ** 2)
        e = .35 + 1.3 * hit + .12 * math.sin(t * 24)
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
        crown(B, L, 0, 0, RX, RY, 112, .13, lift * (1 - .75 * melt), shut * (1 - .5 * melt), e, t, gone, 14, melt)
        for a, k, b, ln, w in drip:                                          # blood runs off the iron
            s = t - (b - .55)
            C = L if math.sin(a) > 0 else B
            if 0 < s < .55 and lift > .8:
                x, y0 = math.cos(a) * RX, math.sin(a) * RY
                yy = y0 - 24 - 80 * k + 30 * s + 420 * s * s
                if yy < y0 + 2:
                    drop(C, x, yy, w, ln * min(1, s * 8), ROPE, RED)
        flare(L, 0, -14, 190, 1.2 * math.exp(-(t / .05) ** 2) + .7 * math.exp(-((t - .16) / .04) ** 2), RED, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, 0), RED, 1.9)
        sparks(L, s2.at(t, 0, -70), RED, 1.9)
        yield B, L


def oath(ts, px=2.0):
    """origin = his feet: drops of blood rise and make a crown over his head while he holds the blade; it falls with the stroke at .95"""
    r = random.Random(3)
    dr = [(r.uniform(0, TAU), r.uniform(20, 48), r.uniform(0, .55), r.uniform(.28, .42), r.uniform(1.2, 2.8)) for _ in range(40)]
    for t in ts:
        B, L = HD(150, 180, 75, 162, px), HD(150, 180, 75, 162, px)
        fall = smooth(prog(t, .90, 1.02))
        a = 1 - smooth(prog(t, .98, 1.06))
        y = -112 + 4 * math.sin(t * 5) - 10 * smooth(prog(t, .78, .90)) + 96 * fall
        make = smooth(clamp((t - .12) / .34))
        e = .35 + 1.1 * math.exp(-((t - .46) / .06) ** 2) + .8 * smooth(prog(t, .78, .92))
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
                drop(C, xx, yy, w, w * (2.6 + 3 * math.sin(math.pi * s)), ROPE, RED, al)
        if make > 0 and a > 0:
            C = L
            C.add((np.exp(-((C.X / 30) ** 2 + ((C.Y - y + 8) / 20) ** 2)) * .16 * e * a)[..., None] * SCAR)
            crown(B, L, 0, y, 20, 7.4, 24, t * 1.7, make, .15, e, t, clamp(1 - make * 1.2) + (1 - a), 10, 0, 1.2)
        if fall > 0:                                                         # a red streak where it fell
            c = 1 - prog(t, .94, 1.10)
            L.add(heat(np.exp(-((L.X / (12 * c + .5)) ** 2)) * sstep(-122, -100, L.Y) * sstep(4, -10, L.Y) * (L.Y < y) * 1.0 * c, RED))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'draeven-ult-crown': dict(fn=domain, ts=S(0, 39 * F), ms=1000 / 30, split=True),
    'draeven-ult-oath': dict(fn=oath, ts=S(0, 33 * F), ms=1000 / 30, split=True),
}
