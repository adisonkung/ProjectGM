"""Bai Long S1 Dragon Thrust — a white dragon of river water leaves the spear, runs down three cells and snaps its jaws.
The dragon comes from Blender (b_wyrm.py)."""
import math

import numpy as np

import blend
import kit
from kit import (Fluid, Sim, Spray, blade, clamp, fire, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep, strands)
from extra import hoop

INK, NAVY, BLUE, SKY, PEARL = hexc('04101f'), hexc('0b3f86'), hexc('1f9dff'), hexc('9fe4ff'), hexc('f6fdff')
GOLD, SUN = hexc('ffdc8c'), hexc('d9962e')
RIVER = [(0, NAVY * 0), (.12, NAVY * .8), (.4, BLUE * .7), (.8, BLUE * 1.2 + SKY * .4), (1.4, SKY * 2.4), (2.6, PEARL * 5), (4, PEARL * 9)]
WATER = (NAVY * .5 + BLUE * .35, BLUE * .55 + SKY * .35, PEARL * .95, [(0, BLUE * 0), (.5, SKY * .7), (1, PEARL * 1.6)])
MANE = (NAVY * .55, BLUE * .55, SKY * .9, [(0, BLUE * 0), (.5, BLUE * 1.0), (1, SKY * 1.6)])
F = 1 / 40
REACH, BITE = 320, .28                                                      # px from the spear tip to where the jaws close, and when. Shown at .64 (bake.SIZE): 205 px in the game
SC = .245
HEAD, WAVE, SWING = 23.0, 11.6, 21.0                                          # a small head; the body lies in long waves behind it (user 2026-12-23)
BOX = (496, 210, 74, 112)


class HD(kit.HD):
    burn = (.10, .12, .14)


def where(t):
    """the nose along the lane"""
    if t < BITE:
        return REACH * (t / BITE) ** .92
    return REACH + 26 * out3(clamp((t - BITE) / .2))


def pose(t):
    """where everything is: shared by the light layers here and by the Blender scene"""
    x, hy = where(t), -4 + math.sin(t * 13) * 4
    amp = SWING * smooth(prog(t, 0, .16))
    jaw = smooth(prog(t, .02, .16)) if t < BITE - .035 else 1 - smooth(prog(t, BITE - .035, BITE + .01))
    back = x - 1.55 * HEAD
    tail = max(-46, back - 268)
    p = w = None
    if back > tail + 12:                                                      # the body winds behind the head, the tail leaves the spear last
        k = np.linspace(0, 1, 70)
        env = np.sin(np.pi * np.clip(k * .95 + .05, 0, 1)) ** .7
        p = np.stack([back + (tail - back) * k, hy + 3 + np.sin(k * WAVE - t * 17) * amp * env + 4 * k], 1)
        w = 8.8 * np.clip(1 - k, 0, 1) ** .62 * np.clip(.80 + k * 2.2, 0, 1) + .7
    return dict(nose=x, head=(x - HEAD, hy), jaw=jaw, amp=amp, grow=.55 + .45 * out3(clamp(t / .10)), roll=.04 * math.sin(t * 20), glow=.8 + 1.6 * math.exp(-abs(t - BITE) * 22), body=(p, w), gone=smooth(prog(t, BITE + .09, .58)))


def thrust(ts, px=2.0):
    """origin = the spear tip"""
    w, h, ox, oy = BOX
    sp = Spray(110, 4, (120, 520), (.16, .42), a=(-1.2, 1.2), born=(BITE, BITE + .05), grav=260, flat=.9)
    dr = Spray(70, 9, (30, 170), (.20, .46), born=(.02, .34), spread=(10, 12), grav=230)

    def feed(f, t):
        if t < BITE + .05:
            x = where(t) - 46
            f.splat(np.exp(-(((f.X - x) / 26) ** 2 + ((f.Y - 4) / 12) ** 2)) * .55, .22, .55, -120, None)
        if BITE < t < BITE + .05:
            f.splat(np.exp(-(((f.X - REACH) / 24) ** 2 + (f.Y / 18) ** 2)) * .8, .4, .9, 260, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.3, rise=0, cool=4.2, fade=2.6, churn=1300, swirl=12), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = pose(t)
        x, gone, glow = q['nose'], q['gone'], q['glow']
        smoke(L, fl, NAVY * .6, BLUE * .55, .55 * (1 - gone * .6), 1 + glow * .4)
        fire(L, fl, RIVER, .75, t, 1.9)
        p, w_ = q['body']
        ropes = []
        if p is not None:                                                     # ropes of water wound round the body, half behind it, half in front
            k = np.linspace(0, 1, len(p))
            env = np.sin(np.pi * np.clip(k * .95 + .05, 0, 1)) ** .7
            for i, (o, ph) in enumerate(((14, 0), (17, 2.2))):
                a = k * 15 - t * 20 + ph
                ropes.append((p + np.stack([0 * k, np.sin(a) * o * env], 1), 3.0 * np.sin(np.pi * np.clip(k * .94 + .04, 0, 1)) ** .8, np.cos(a) > 0, i))
            for r, wd, near, i in ropes:
                strands(L, r, wd * ~near, t, WATER, i + 2, .20 + .6 * gone, 1.0, .7)
        for i in range(7):                                                    # spray torn off the mane
            a0 = math.pi + (i - 3) * .30
            k = np.linspace(0, 1, 30)
            r = np.stack([x - 42 + np.cos(a0) * k * (40 + 5 * (i % 3)) - 12 * k * k, q['head'][1] - 4 + np.sin(a0) * k * 28 + np.sin(k * 6 - t * 22 + i) * 6 * k + (i - 3) * 2], 1)
            silk(L, r, 3.6 * smooth(clamp((x - 30) / 50)) * np.sin(np.pi * np.clip(k * .86 + .12, 0, 1)) ** .8, t, MANE, i + 5, .25 + .75 * gone, 1.0 + .4 * glow, .8)
        z = prog(t, BITE, BITE + .20)
        if 0 < z < 1:
            hoop(L, REACH - 8, 0, 18 + 60 * out3(z), 11 * (1 - z) + 2, 2.2 * (1 - z) ** 1.5, t, RIVER, 5, .42, dark=INK)
        rest = None if gone <= 0 else sstep(gone * 1.25 - .12, gone * 1.25 + .05, sample('fine', L.X / 90, L.Y / 90 + t, 3) * .7 + .3 * np.clip((L.X - x + 260) / 260, 0, 1))
        before = L.a.copy()
        blend.lay(L, 'bailong-dragon', t, smooth(clamp(t / .03)) * (1 - .4 * smooth(prog(t, BITE + .10, .52))), 1.1, mask=rest, deep=.18)
        if rest is not None:                                                  # it goes back to water from the edge inward
            L.add(heat(np.exp(-((rest - .5) / .22) ** 2) * np.clip(L.a - before, 0, 1) * 1.1, RIVER))
        for r, wd, near, i in ropes:
            strands(L, r, wd * near, t, WATER, i + 2, .34 + .6 * gone, 1.3, 1.0)
        c = 1 - prog(t, 0, .13)
        if c > 0:                                                             # it bursts out of the point
            hoop(L, 8 + 30 * (1 - c), 0, 14 + 42 * out3(1 - c), 9 * c + 2, 2.0 * c ** 1.3, t, RIVER, 3, .32, dark=INK)
            flare(L, 0, 0, 90, 2.0 * c ** 2, RIVER, (0, math.pi / 2))
        z = prog(t, BITE, BITE + .20)
        if 0 < z < 1:                                                         # the jaws meet
            rays(L, REACH + 6, 4, 78, 1.0 * (1 - z) ** 2, t, RIVER, 7, .9, inner=.30)
            flare(L, REACH + 6, 6, 110, 1.6 * (1 - z) ** 3, RIVER, (0, math.pi / 2))
        sparks(L, dr.at(t, x - 60, 0), RIVER, 1.9)
        sparks(L, sp.at(t, REACH - 10, 0), RIVER)
        yield L


def splash(ts, px=2.0):
    """origin = a struck body: the river breaks over it (small, so the dragon stays in view)"""
    sp = Spray(80, 6, (110, 420), (.16, .40), a=(-2.6, .4), grav=420, flat=1)
    for t in ts:
        L = HD(190, 180, 90, 100, px)
        c = 1 - prog(t, 0, .22)
        u = out3(clamp(t / .09))
        for s, a in ((3, -.55), (6, .35)):
            d = np.array([math.cos(a), math.sin(a)])
            blade(L, -d * 46, -d * 46 + d * 96 * u, 5 * c ** .8 + .3, 1.0 * c ** 1.4, t, RIVER, s, INK, 5 if a < 0 else -5)
        z = clamp(t / .32)
        shock(L, 0, 38, 10 + 48 * out3(z), 11 * (1 - z) + 1.5, 1.5 * (1 - z) ** 1.4, t, RIVER, .36, 2)
        rays(L, 0, 0, 50, .6 * c ** 2.6, t, RIVER, 4, inner=.2)
        flare(L, 0, 0, 70, .9 * c ** 3.2, RIVER, (0, math.pi / 2))
        sparks(L, sp.at(t), RIVER)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-s1-dragon': dict(fn=thrust, ts=S(0, 24 * F), ms=25),
    'bailong-s1-splash': dict(fn=splash, ts=S(0, 14 * F), ms=25),
}
