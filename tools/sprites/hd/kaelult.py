"""Kael Ultimate Ashen Rupture — his sword catches fire and burns as a pillar over his head; the first cut brings it down, the second
lets it go: two crossed crescents of fire run along the ground, ash and flame torn off behind them, and the ground opens under
their crossing."""
import math
import random

import numpy as np

import kit
from kael import BLOOD, BURN, COAL, EMBER
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, clamp, cracks, curve, fire, flare, heat, hexc, out3, prog, rays, sample, shock, smoke, smooth,
                 sparks, sstep)

F = 1 / 30
SPEED, START = 960.0, 40.0                                                   # px / s of the wave, where its crossing begins (damage in cell k at (k - .5) / 12 s)
END = .355
CUT = .54                                                                    # from CHARGE_START to the first cut
HAND, TIP = np.array([-3., -72.]), np.array([-17., -104.])                   # the raised sword


class HD(kit.HD):
    burn = (.15, .11, .06)


def oath(ts, px=1.5):
    """origin = his feet, t = 0 at CHARGE_START (.26); the first cut at .54"""
    w, h, ox, oy = 300, 350, 150, 304
    d = (TIP - HAND) / np.hypot(*(TIP - HAND))
    r = random.Random(4)
    mot = [(r.uniform(0, TAU), r.uniform(40, 110), r.uniform(0, .42), r.uniform(.2, .34), r.uniform(.8, 1.9), r.uniform(-30, 40)) for _ in range(110)]
    ash = [(r.uniform(-70, 70), r.uniform(-20, 4), r.uniform(120, 330), r.uniform(0, .5), r.uniform(.3, .5), r.uniform(1.2, 3.2), r.uniform(0, 9)) for _ in range(60)]

    def feed(f, t):
        on = clamp(t / .10) * (1 - smooth(prog(t, .50, .60)))
        a = np.arctan2(f.Y / .34, f.X)
        q = np.hypot(f.X, f.Y / .34)
        n = sample('fine', a / TAU * 5 + t * 1.6, q / 90, 7)
        ring = np.exp(-((q - 54 + 26 * prog(t, .1, .5)) / 11) ** 2) * sstep(.42, .82, n)
        f.splat(ring * on, .02, 1.3, -np.sin(a) * 150, -250)
        u = (f.X - HAND[0]) * d[0] + (f.Y - HAND[1]) * d[1]
        v = -(f.X - HAND[0]) * d[1] + (f.Y - HAND[1]) * d[0]
        top = 40 + 120 * smooth(clamp(t / .36))
        bl = np.exp(-(v / (9 * np.clip(1.05 - u / top, .1, 1))) ** 2) * (u > 4) * (u < top * .8) * sstep(.40, .8, sample('fine', u / 70 - t * 3, v / 40, 5))
        f.splat(bl * on * .8, .01, 1.25, d[0] * 210, d[1] * 210)
    sm = Sim(Fluid(w, h, ox, oy, res=1.6, rise=760, cool=4.2, fade=2.0, churn=1300, swirl=15), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        k = smooth(clamp(t / .36))
        out = 1 - smooth(prog(t, CUT - .02, CUT + .14))
        peak = math.exp(-((t - .39) / .07) ** 2)
        B.add((np.exp(-((B.X / 84) ** 2 + ((B.Y + 100) / 120) ** 2)) * (.16 * k + .14 * peak) * out)[..., None] * EMBER)
        cracks(B, 0, 2, 92, .2 + .8 * k, (.5 + .7 * k) * out, BURN, 6, 11, dark=out)
        rays(B, TIP[0], TIP[1] - 20, 180, (.20 * k + .65 * peak) * out, t, BURN, 5, inner=.22)
        smoke(B, fl, COAL, BLOOD * .55, .80 * (.3 + .7 * out))
        fire(B, fl, BURN, 1.05 * (.25 + .75 * out), t, 1.55, body=COAL)
        top = HAND + d * (44 + 118 * k)                                        # the blade inside the fire
        ln = float(np.hypot(*(top - HAND)))
        X, Y = B.X - HAND[0], B.Y - HAND[1]
        u, v = (X * d[0] + Y * d[1]) / ln, -X * d[1] + Y * d[0]
        v = v + (sample('cloud', u * ln / 300 - t * 1.3, np.float32(.2), 6) - .5) * 16 * np.clip(u, 0, 1)
        n = sample('ridge', u * ln / 170 - t * 3.2, v / 50 + .2, 3)
        wd = 17 * np.clip(u * 5, 0, 1) ** .5 * np.clip(1 - u, 0, 1) ** .8 * (.55 + .9 * sample('cloud', u * ln / 90 - t * 2.4, np.sign(v) * .3, 4)) + .3
        q = np.abs(v) / wd
        on = (u > 0) & (u < 1)
        for A, g in ((B, 1.0), (L, .55)):
            A.add(heat((np.exp(-(q * 1.0) ** 2.2) * (.30 + 1.9 * n ** 1.4) + np.exp(-(np.abs(v) / (2.4 * np.clip(1.1 - u, 0, 1) + .3)) ** 1.6) * 1.6 + np.exp(-(q / 2.4) ** 2) * .30) * on * k * out * g, BURN))
        flare(L, *(HAND + d * 34), 120, (.3 * k + 1.5 * peak) * out, BURN, (0, math.pi / 2))
        q = np.hypot(L.X, L.Y / .34)
        z = clamp((t - .33) / .3)
        if 0 < z < 1:
            shock(L, 0, 0, 20 + 100 * out3(z), 16 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t, BURN, .34, 3)
        for a, R, b, lf, s, dy in mot:                                        # it draws the embers in
            z = (t - b) / lf
            if 0 < z < 1:
                rr = R * (1 - z) ** 1.2
                x, y = HAND + d * 30
                L.add(heat(np.exp(-(((L.X - x - math.cos(a + z * 2.2) * rr) ** 2 + (L.Y - y - dy * (1 - z) - math.sin(a + z * 2.2) * rr * .8) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * z) ** .6, BURN))
        for x, y, v, b, lf, s, ph in ash:
            z = (t - b) / lf
            if 0 < z < 1:
                a = min(1, (1 - z) * 3) * min(1, z * 6)
                L.cover(np.clip((s * (.5 + .5 * abs(math.cos(ph + t * 9))) - np.hypot(L.X - x - 12 * math.sin(z * 4 + ph), (L.Y - y + v * z) * 1.4)) * L.k * .5 + .5, 0, 1) * a, COAL * 1.4 + EMBER * .25 * (1 - z))
        yield B, L


def sweep(ts, px=1.5):
    """the first cut: the pillar comes down in front of him. origin = his feet, t = 0 at the first STRIKE_START (.80)"""
    sp = Spray(90, 5, (120, 420), (.16, .4), a=(-.5, 1.2), born=(.05, .14), grav=260, flat=1, spread=(12, 20))
    for t in ts:
        L = HD(330, 290, 130, 214, px)
        u = clamp((t - .02) / .13)
        head = math.radians(-128) + math.radians(172) * smooth(u)
        fd = 1 - smooth(prog(t, .14, .34))
        sp_ = math.radians(30 + 128 * math.sin(math.pi * min(1, u * .62 + .02)))
        if u > 0:
            arc(L, 2, -50, 112, head, sp_, 62 * (.5 + .5 * fd), 1.35 * fd, t, BURN, COAL, 4, .86, edge=2.7, cover=.75, drift=1.8)
            arc(L, 6, -48, 92, head - .06, sp_ * .8, 34 * fd + 1, .9 * fd, t * 1.3, BURN, BLOOD, 7, .86, edge=1.6, cover=.4, drift=2.2)
        hit = math.exp(-((t - .13) / .04) ** 2)
        flare(L, 112, -14, 110, 1.2 * hit, BURN, (.4, .4 + math.pi / 2))
        sparks(L, sp.at(t, 92, -30), BURN, 2.1)
        yield L


def crescent(L, pts, width, e, t, seed):
    """one arm of the cross: a razor edge in front, fire streaming off behind"""
    ok, u, d = L.path(pts, width * 3.4 + 4)
    if not ok.any():
        return
    env = np.clip(4 * u * (1 - u), 0, 1) ** 1.05
    n = sample('ridge', u * 1.4 + seed * .2, d / 70 - t * 1.4, seed)
    c = sample('cloud', u * 1.1 + seed * .3, d / 90 - t * 1.0, seed + 1)
    w = width * env * (.55 + .95 * c) + 1e-3
    front = d < 0                                                             # the side it flies to
    q = np.where(front, -d / (width * .16 * env + .5), d / (w * 2.3))
    i = np.where(front, np.exp(-q ** 1.6), np.exp(-(q * 1.35) ** 1.5) * (.42 + 2.0 * n ** 1.7)) * (env > .02) * ok
    core = np.exp(-(np.abs(d - width * .08) / (width * .13 * env + .30)) ** 1.5) * ok * (env > .02)
    L.cover(np.exp(-(np.maximum(d, 0) / (w * 1.9)) ** 2) * np.where(front, np.exp(-q ** 2), 1) * (env > .02) * ok * .75 * min(1, e), COAL * .8 + BLOOD * .25)
    L.add(heat((core * 2.7 + i * 1.15) * e, BURN))


def arms(x, s, t):
    """the two crossed crescents with their crossing at (x, -88)"""
    out = []
    for k in (1, -1):
        p = [(-84, -104 * k), (-34, -62 * k), (6, -6 * k), (32, 50 * k), (44, 106 * k)]
        p = curve([(x + a * s, -92 + b * s * .92) for a, b in p], 60)
        out.append(p if k > 0 else p[::-1])
    return out


def furrow(L, x1, t, e, seed=4):
    """the ground opens as far as x1: a jagged trench, lips of thrown-up earth, fire inside"""
    r = random.Random(seed)
    xs = np.linspace(24, 372, 48)
    mid = np.array([r.uniform(-2.6, 2.6) for _ in xs])
    up, lo = np.array([r.uniform(.6, 1.25) for _ in xs]), np.array([r.uniform(.6, 1.25) for _ in xs])
    g = np.clip((x1 - xs) / 46, 0, 1) ** .7 * np.clip((xs - 20) / 40, .25, 1) * np.clip((380 - xs) / 70, 0, 1)
    n = int((g > .02).sum())
    if n < 3:
        return
    xs, mid, up, lo, g = (q[:n] for q in (xs, mid, up, lo, g))
    W = 7.5
    top, bot = np.stack([xs, 3 + mid - W * up * g], 1), np.stack([xs, 3 + mid + W * .95 * lo * g], 1)
    lip = L.poly(np.vstack([top - np.stack([0 * g, 3.4 * g], 1), (bot + np.stack([0 * g, 3.0 * g], 1))[::-1]]))
    hole = L.poly(np.vstack([top, bot[::-1]]))
    n = sample('fine', L.X / 60, L.Y / 30, 5)
    L.cover(lip * .85 * min(1, e * 1.4), hexc('4a2c1c') * (.35 + .8 * n)[..., None])
    L.cover(hole * min(1, e * 1.6), COAL * .35)
    fl = sample('ridge', L.X / 90 - t * .5, L.Y / 34 + t * .2, 6)
    ed = np.clip(L.blur(hole, 1.5) - hole * .55, 0, 1)
    L.add(heat((hole * (.14 + 1.5 * fl ** 2.0) + ed * .55 + L.blur(hole, 7) * .22) * e, BURN))


def cross(ts, px=1.25):
    """origin = his feet, t = 0 when he lets it go (1.40)"""
    w, h, ox, oy = 520, 300, 66, 236
    db = [(START + 28 * i, Debris(7, 20 + i, (60, 230), (1.6, 5.4), a=(-2.5, -.6), spread=14, grav=460)) for i in range(12)]
    sp = [(START + 46 * i, Spray(26, 40 + i, (80, 400), (.16, .42), a=(-2.8, -.2), born=(0, .03), grav=260)) for i in range(8)]
    burst = Spray(110, 9, (120, 520), (.18, .5), a=(-1.7, 1.0), born=(0, .04), grav=260)

    def feed(f, t):
        if t < END:
            x = START + SPEED * t
            for p in arms(x, 1, t):
                q = p[::4]
                m = np.zeros_like(f.X)
                for a, b in q:
                    m = np.maximum(m, np.exp(-(((f.X - a + 6) / 10) ** 2 + ((f.Y - b) / 9) ** 2)))
                f.splat(m * sstep(.52, .86, sample('fine', f.X / 70 + t * 2, f.Y / 70, 7)) * .55, .010, 1.05, 420, None)
        x1 = min(372, START + SPEED * t)
        m = (f.X > 26) * (f.X < x1) * np.exp(-((f.Y - 1) / 5) ** 2) * sstep(.62, .85, sample('fine', f.X / 80 + t * .8, np.float32(t * .7), 9)) * (1 - prog(t, .45, .8))
        f.splat(m * .6, .02, 1.0, None, -110)
    sm = Sim(Fluid(w, h, ox, oy, res=1.15, rise=520, cool=7.5, fade=5.5, churn=900, swirl=12), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        x = START + SPEED * min(t, END)
        fly = 1 - smooth(prog(t, END - .03, END + .06))
        cool = 1 - smooth(prog(t, .50, 1.0))
        furrow(B, x + 30, t, 1.1 * cool)
        smoke(L, fl, COAL, BLOOD * .5, .72)
        fire(L, fl, BURN, .95, t, 1.55, body=COAL)
        B.add(heat(np.exp(-(((B.X - x) / 90) ** 2 + ((B.Y - 4) / 12) ** 2)) * .8 * fly, BURN))
        if fly > .02:
            s = .55 + .45 * out3(clamp(t / .09)) + .25 * (1 - fly)
            L.add((np.exp(-(((L.X - x + 26) / 74) ** 2 + ((L.Y + 90) / 96) ** 2)) * .34 * fly)[..., None] * EMBER)
            for i, p in enumerate(arms(x, s, t)):
                crescent(L, p, 25, 1.2 * fly, t, 3 + 5 * i)
            flare(L, x + 16, -92, 130, 1.25 * fly, BURN, (0, math.pi / 2))
        e = math.exp(-((t - END - .01) / .05) ** 2)
        rays(L, x + 10, -70, 170, 1.2 * e, t, BURN, 5, inner=.15)
        flare(L, x + 10, -70, 150, 1.4 * e, BURN, (0, math.pi / 2))
        for x0, d in db:
            q = t - (x0 - START) / SPEED
            if 0 < q < .75:
                kit.rocks(L, d.at(q, x0, 2, 6, fade=(.42, .68), glow=.5), .45, EMBER * 1.8, (x0, 0, 30), albedo=(.13, .08, .06))
        for x0, d in sp:
            q = t - (x0 - START) / SPEED
            if q > 0:
                sparks(L, d.at(q, x0, 0, floor=10), BURN, 2.0)
        if t > END:
            sparks(L, burst.at(t - END, x, -70), BURN, 2.2)
        yield B, L


def crush(ts, px=1.5):
    """origin = the middle of a body the wave runs through"""
    w, h, ox, oy = 240, 230, 112, 130

    def feed(f, t):
        if t < .10:
            q = np.hypot(f.X + 6, f.Y)
            f.splat(np.exp(-(q / 17) ** 2) * sstep(.2, .7, sample('fine', f.X / 50 + t * 3, f.Y / 50, 5)), .05, 1.5, f.X * 13 + 210, f.Y * 13)
    sm = Sim(Fluid(w, h, ox, oy, res=1.8, rise=700, cool=5.0, fade=2.6, churn=1500, swirl=14), feed)
    sp = Spray(80, 3, (120, 460), (.16, .42), a=(-2.2, 1.3), born=(0, .03), grav=240)
    db = Debris(12, 5, (80, 260), (1.4, 4), a=(-2.6, -.1), spread=12, grav=430)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-(t / .045) ** 2)
        c = (1 - clamp(t / .3)) ** 1.6
        smoke(L, fl, COAL, BLOOD * .5, .75)
        fire(L, fl, BURN, 1.1, t, 1.6, body=COAL)
        rays(L, 0, 0, 100, 1.25 * c, t, BURN, 4, inner=.12)
        for a in (-.95, .95):
            d = np.array([math.cos(a), math.sin(a)])
            kit.blade(L, -d * 74, d * 74, 9 * c + 1, 1.5 * c, t, BURN, 5, ragged=2)
        flare(L, 0, 0, 120, 1.8 * hit, BURN, (0, math.pi / 2))
        kit.rocks(L, db.at(t, 0, 10, 70, fade=(.3, .48), glow=.5), .45, EMBER * 1.8, (0, 0, 30), albedo=(.13, .08, .06))
        sparks(L, sp.at(t), BURN, 2.2)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'kael-ult-oath': dict(fn=oath, ts=S(0, 21 * F), ms=1000 / 30, split=True),
    'kael-ult-sweep': dict(fn=sweep, ts=S(0, .36, 1 / 40), ms=25),
    'kael-ult-cross': dict(fn=cross, ts=S(0, 1.0, 1 / 40), ms=25, split=True),
    'kael-ult-crush': dict(fn=crush, ts=S(0, 15 * F), ms=1000 / 30),
}
