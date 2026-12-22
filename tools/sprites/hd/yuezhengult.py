"""Yue Zheng Ultimate Mountain Seal Bastion — the guardian of the mountain gate gets up out of the fire behind him: a general in red
plate and gold as tall as a tower. He lifts his tiger shield as Yue Zheng lifts his, and plants it with him. He is sculpted in colossus.py
and cast in b_guard.py."""
import math
import random

import numpy as np

import blend
import kit
from kit import TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, out3, prog, rays, rocks, sample, shock, smoke, smooth, sparks, sstep
from yuezheng import COAL, CRIM, FIRE, FLAME, GOLD, RED

F = 1 / 30
SLAM = (.965, 1.05)                                                          # the shield comes down while he slams his; contact = the end of gather
BACK, SIZE = -12, .84                                                        # he stands this far behind the hero's feet; atlas px per unit of the sculpture
BOX = {'gather': (330, 340, 165, 288), 'bastion': (440, 340, 220, 266)}


class HD(kit.HD):
    burn = (.18, .09, .03)


def stand(job, t):
    """how far he still is in the ground, how high he holds the shield, the fire at his feet, the light in his eyes: shared with the Blender scene"""
    if job == 'gather':
        up = out3(clamp((t - .10) / .58))
        fall = clamp((t - SLAM[0]) / (SLAM[1] - SLAM[0])) ** 1.6
        lift = smooth(clamp((t - .40) / .40)) * (1 - fall)
        return 215 * (1 - up) - 6 * lift + 4 * fall, lift, 1.15, 1.7 * smooth(prog(t, .58, .72)) + .9 * math.exp(-((t - .72) / .06) ** 2)
    hit = math.exp(-(t / .055) ** 2)
    return 4 * math.exp(-t * 6) + 2.4 * math.exp(-t * 12) * math.sin(t * 80), 0.0, 1.1 + 1.6 * math.exp(-t * 7), 1.6 + 2 * hit


def general(L, job, t, gone=0.0, ground=None):
    y, lift, _, _ = stand(job, t)
    X, Y = L.X, L.Y
    top = BACK - 285 * SIZE
    m = np.ones_like(X)
    if ground is not None:
        m = m * np.clip((ground - Y) * .5, 0, 1)
    low = (BACK + y - Y) / SIZE                                               # his robe is smoke below the knees, beside the shield
    m = m * np.maximum(sstep(-2, 32, low + 26 * (sample('cloud', X / 90, Y / 70 + t * .5, 4) - .5)), (np.abs(X) < 43) * (lift < .15) * 1.0)
    edge = 0
    if gone > 0:
        n = sample('fine', X / 90, Y / 90, 5) * .62 + .38 * np.clip((Y - top) / (BACK - top), 0, 1)
        k = sstep(gone * 1.25 - .14, gone * 1.25 + .05, n)
        m, edge = m * k, np.exp(-((k - .45) / .24) ** 2) * (1 - gone)
    blend.lay(L, f'yuezheng-guard-{job}', t, 1, .78, mask=m.astype(np.float32), deep=.16)
    if gone > 0:                                                              # he burns away along the hem
        L.add(heat(edge * np.clip(L.a, 0, 1) * 1.2, FLAME))


def ring_feed(r, a, b, amp, seed=2):
    def feed(f, t):
        if a < t < b:
            q = np.hypot(f.X / r, f.Y / (r * .36))
            n = sample('fine', np.arctan2(f.Y / .36, f.X) / TAU * 1.6 + t * .5, .3 + t, seed)
            m = np.exp(-((q - 1) / .16) ** 2) * sstep(.35, .75, n)
            k = smooth(prog(t, a, a + .10)) * (1 - smooth(prog(t, b - .2, b)))
            f.splat(m * amp * k, .14, 1.3, f.X * .9, np.float32(-60))
    return feed


def embers(B, L, t, mot):
    for a, d, v, b, lf, s in mot:
        q = (t - b) / lf
        if 0 < q < 1:
            x, y = math.cos(a + q * 1.6) * d * (1 - .3 * q), math.sin(a + q * 1.6) * d * .36 - v * q ** 1.3
            C = L if math.sin(a + q * 1.6) > 0 else B
            C.add(heat(np.exp(-(((C.X - x) ** 2 + (C.Y - y) ** 2) / s ** 2)) * 1.7 * math.sin(math.pi * q), FLAME))


def gather(ts, px=1.25):
    """origin = his feet, t = 0 when he lifts the shield; the big shield touches the ground at the end"""
    w, h, ox, oy = BOX['gather']
    r = random.Random(4)
    mot = [(r.uniform(0, TAU), r.uniform(40, 112), r.uniform(60, 210), r.uniform(0, .8), r.uniform(.35, .7), r.uniform(.8, 1.7)) for _ in range(90)]
    feed = ring_feed(92, .03, 1.2, .70)

    def both(f, t):
        feed(f, t)
        if .06 < t < .80:                                                     # the fire he gets up out of
            m = np.exp(-(((f.X) / 62) ** 2 + ((f.Y - BACK) / 9) ** 2)) * sstep(.3, .75, sample('fine', f.X / 120 + t * .8, .4, 6))
            f.splat(m * .85 * math.sin(math.pi * prog(t, .06, .80)) ** .6, .16, 1.4, f.X * 1.4, np.float32(-190))
    sm = Sim(Fluid(w, h, ox, oy, res=2.4, rise=700, cool=3.2, fade=2.0, churn=1000, swirl=11), both)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        B.add((np.exp(-((B.X / 118) ** 2 + (B.Y / 44) ** 2)) * .34 * clamp(t / .25))[..., None] * RED)
        cracks(B, 0, BACK, 118, out3(clamp((t - .02) / .4)), .5 + .5 * math.exp(-((t - .3) / .2) ** 2), FLAME, 6, 11, .36)
        up = out3(clamp((t - .10) / .58))
        y = stand('gather', t)[0]
        B.add((np.exp(-((B.X / 96) ** 2 + ((B.Y - y + 110) / 110) ** 2)) * (.16 * up + .16 * math.exp(-((t - .72) / .12) ** 2)))[..., None] * FIRE)
        rays(B, 0, y - 176, 170, .42 * math.exp(-((t - .72) / .10) ** 2), t, FLAME, 5, inner=.35)
        if t > .10:
            general(B, 'gather', t, ground=BACK + 6)
        k = math.exp(-((t - .72) / .05) ** 2)
        for s in (-1, 1):
            flare(B, s * 6 * SIZE, BACK + y - 207 * SIZE, 60, .9 * k, FLAME, (0,))
        fire(B, fl, FLAME, .72, t, 1.5, side=np.clip(.5 - B.Y / 6, 0, 1), body=COAL)
        fire(L, fl, FLAME, .62, t, 1.5, side=np.clip(.5 + L.Y / 6, 0, 1), body=COAL)
        embers(B, L, t, mot)
        yield B, L


def bastion(ts, px=1.25):
    """origin = his feet, t = 0 when both shields land"""
    w, h, ox, oy = BOX['bastion']
    db = Debris(40, 5, (110, 380), (2.4, 8), spread=110, grav=520)
    sp = Spray(220, 6, (110, 520), (.2, .6), a=(-math.pi, .05), born=(0, .04), grav=360, flat=.9, spread=(60, 8))
    feed = ring_feed(140, -.01, .46, 1.15, 3)

    def both(f, t):
        feed(f, t)
        if t < .07:                                                           # the blow drives fire out sideways
            m = np.exp(-((f.Y - 2) / 9) ** 2) * np.exp(-((np.abs(f.X) - 66) / 26) ** 2) * (.4 + .9 * sample('fine', f.X / 90, .4, 5))
            f.splat(m, .45, 1.4, np.sign(f.X) * 620, np.float32(-150))
    sm = Sim(Fluid(w, h, ox, oy, res=2.2, rise=1000, cool=3.3, fade=1.9, churn=1500, swirl=14), both)
    r = random.Random(9)
    ash = [(r.uniform(-84, 84), BACK - r.uniform(0, 220), r.uniform(.50, .84), r.uniform(.22, .42), r.uniform(40, 130)) for _ in range(90)]
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-(t / .055) ** 2)
        gone = smooth(prog(t, .56, .98))
        end = 1 - smooth(prog(t, .78, 1.06))
        B.add((np.exp(-((B.X / 190) ** 2 + (B.Y / 60) ** 2)) * (.8 * hit + .22 * end))[..., None] * RED)
        cracks(B, 0, BACK + 4, 190, out3(clamp(t / .10)), (.7 * math.exp(-t * 4) + .35) * end, FLAME, 6, 14, .36, dark=end)
        for b, k in ((0, 1.0), (.16, .55)):                                    # the wall he means: two rings of light
            z = clamp((t - b) / .46)
            if 0 < z < 1:
                shock(B, 0, BACK + 8, 60 + 140 * out3(z), 24 * (1 - z) + 2, 2.0 * k * (1 - z) ** 1.2, t, FLAME, .36, 3)
        rays(B, 0, -60, 220, .85 * hit, t, FLAME, 6, inner=.3)
        smoke(B, fl, COAL * 1.4, CRIM * .7, .5, 1, np.clip(.5 - B.Y / 8, 0, 1))
        if gone < 1:
            general(B, 'bastion', t, gone)
        k = math.exp(-((t - .05) / .09) ** 2)                                  # the tiger on the shield roars
        B.add(heat(np.exp(-(((B.X) / 30) ** 2 + ((B.Y - BACK + 84 * SIZE) / 26) ** 2)) * .55 * k, FLAME))
        fire(B, fl, FLAME, .80, t, 1.6, side=np.clip(.5 - (B.Y + 20) / 8, 0, 1), body=COAL)
        fire(L, fl, FLAME, .62, t, 1.7, side=np.clip(.5 + (L.Y - 12) / 8, 0, 1), body=COAL)
        rocks(L, db.at(t, 0, BACK, 14, (.55, .85), .4 * hit), np.array([.42, .34, .30]), GOLD * (2.0 * hit + .5), (0, -10, 40), rim=FIRE * 1.3 * math.exp(-t * 3))
        flare(L, 0, -2, 220, 1.7 * hit, FLAME, (0,))
        sparks(L, sp.at(t, 0, BACK + 4, 40), FLAME, 2.1)
        for x, y, b, lf, v in ash:                                            # what is left of him goes up, and into the plates round the hero
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x * (1 - .5 * q) - 8 * math.sin(q * 5 + x)) ** 2 + (L.Y - y + v * q) ** 2) / 1.6)) * 1.9 * math.sin(math.pi * q), FLAME))
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'yuezheng-ult-gather': dict(fn=gather, ts=S(0, 1.05, 1.05 / 31), ms=1050 / 31, split=True),
    'yuezheng-ult-bastion': dict(fn=bastion, ts=S(0, 34 * F), ms=1000 / 30, split=True),
}
