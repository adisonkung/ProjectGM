"""Yue Zheng S2 Tiger Gate Ram — a tiger of living flame leaps out of the shield and bites."""
import math
import os
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smoke, smooth, sparks, sstep)
from tiger import JAWS, OX, OY, SC

COAL, CRIM, RED, FIRE, GOLD, PALE = hexc('1a0503'), hexc('7e0c08'), hexc('f02410'), hexc('ff6a12'), hexc('ffb93c'), hexc('fff3cf')
FLAME = [(0, RED * 0), (.10, CRIM * .6), (.30, RED * .6), (.62, RED * 1.0 + FIRE * .55), (1.1, FIRE * 2.0 + GOLD * .7), (1.9, GOLD * 4 + PALE), (3.2, PALE * 8)]
F = 1 / 30
HIT = .12
M = None


class HD(kit.HD):
    burn = (.20, .09, .015)


def maps(jaw):
    global M
    if M is None:
        M = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tiger.npz'))['a'].astype(np.float32)
    return M[int(np.argmin([abs(j - jaw) for j in JAWS]))]


def head(L, t, x, y, scale, jaw, gone, gain=1.0):
    """origin of the sculpture (between the eyes and the cheeks) at x, y; scale = atlas px per head unit"""
    m = maps(jaw)
    k = scale * L.k / SC
    M2 = np.array([[k, 0, 0], [0, k, 0]], np.float32)
    M2[:, 2] = L.to((x, y)) - k * np.array([OX, OY])
    src = m
    if k < .6:
        src = cv2.resize(m, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        M2[:, :2] *= 2
    # the back of the head streams away: sample it through a moving warp
    inv = cv2.invertAffineTransform(M2)
    gx, gy = np.meshgrid(np.arange(L.W, dtype=np.float32), np.arange(L.H, dtype=np.float32))
    hx = (L.X - x) / scale
    away = sstep(.35, -1.35, hx)
    w1 = sample('cloud', L.X / 120 + t * 2.6, L.Y / 70, 2) - .5
    w2 = sample('cloud', L.X / 120 + t * 2.6, L.Y / 70 + .4, 5) - .5
    amp = scale * L.k * (.02 + .55 * away + .5 * gone)
    qx, qy = gx + w1 * amp * 1.2, gy + w2 * amp
    ux, uy = (inv[0, 0] * qx + inv[0, 2]).astype(np.float32), (inv[1, 1] * qy + inv[1, 2]).astype(np.float32)
    part = cv2.remap(src[..., 6], ux, uy, cv2.INTER_NEAREST)
    o = np.dstack([cv2.remap(src[..., c:c + 4], ux, uy, cv2.INTER_LINEAR) for c in (0, 4)])
    a = cv2.remap((src[..., 6] > 0).astype(np.float32), ux, uy, cv2.INTER_LINEAR)
    part = np.round(part).astype(int)
    px, py, pz = o[..., 0], o[..., 1], o[..., 2]
    nx, nf, nu, ao = o[..., 3], -o[..., 4], o[..., 5], np.clip(o[..., 7], 0, 1)
    er = sstep(-.55, -1.45, px) * .95 + gone * 1.15
    a = a * sstep(er - .12, er + .10, sample('fine', L.X / 90 + t * 2.2, L.Y / 60, 4))
    ay = np.abs(py)
    # stripes: bands that bend from the crown down over the cheeks
    warp = (sample('cloud', px * .22 + .1, pz * .22 + ay * .1, 3) - .5) * 1.5
    crown = np.cos((px * 5.2 + ay * 3.4 + warp * 2.4) * 1.55)
    cheek = np.cos((px * 3.4 - pz * 4.6 + warp * 2.6) * 1.35)
    side = sstep(.30, -.05, pz)
    st = sstep(.24, .46, crown * (1 - side) + cheek * side) * sstep(1.0, .62, px) * sstep(.02, .16, ay + sstep(.2, .6, pz))
    st = np.maximum(st, np.exp(-(ay / .055) ** 2) * sstep(.45, .6, pz) * .9)
    # fur flowing back from the nose
    an = np.arctan2(pz - .1, py * .9 + 1e-3) / TAU
    fur = sample('ridge', an * 3.0 + warp * .04, px * .20 + t * 1.2, 1)
    fine = sample('fine', an * 7, px * .35 + t * .9, 6)
    lam = np.clip(nx * .50 + nf * .45 + nu * .62, 0, 1)
    low = np.clip(nx * .55 - nu * .55 + nf * .2, 0, 1) * sstep(1.9, .3, np.hypot(px - 1.0, pz + .5))
    fres = np.clip(1 - nf, 0, 1) ** 2.2
    e = (.10 + .55 * lam ** 1.4 + .95 * fur ** 1.7 * (.4 + lam) + .16 * fine) * (1 - .97 * st) * (.18 + .82 * ao) + fres * 1.55 * (.4 + .6 * ao) * (1 - .7 * st) + low * .5 * (1 - .8 * st)
    base = COAL * .8 + CRIM * (.30 * lam)[..., None] * (1 - st)[..., None]
    fur_m = (part == 1) | (part == 6) | (part == 0)
    e = np.where(part == 6, .25 + .9 * fur + fres, e)
    e = np.where(part == 2, .10 + .9 * lam ** 6 + fres * .8, e)                       # nose
    e = np.where(part == 5, 1.1 + 1.5 * sample('ridge', L.X / 60, L.Y / 60 - t * 2, 8), e)   # throat: a furnace
    e = np.where(part == 3, 2.3, e)
    e = np.where(part == 4, .75 + 1.5 * lam + fres * .5, e)
    base = np.where((part == 4)[..., None], PALE * .55 * (.25 + .75 * lam * ao)[..., None], base)
    L.cover(a, base, 1.0)
    L.add(heat(e * gain * (1 - .4 * gone), FLAME) * a[..., None])
    return a


def pose(t):
    g = out3(clamp(t / .10))
    lunge = 44 * smooth(clamp(t / HIT)) + 10 * out3(clamp((t - HIT) / .2))
    jaw = 42 * smooth(clamp(t / .055)) * (1 - smooth(prog(t, HIT - .02, HIT + .035))) + 4
    return -8 + lunge, -4 - 7 * math.sin(math.pi * clamp(t / .2)), 50 * (.42 + .58 * g) * (1 + .06 * math.exp(-max(0, t - HIT) * 20) * (t > HIT)), jaw, smooth(prog(t, .20, .44))


def tiger(ts, px=2.0):
    """origin = the shield face; rides the dash, bites at 0.12 s, then burns away"""
    w, h, ox, oy = 350, 270, 170, 150
    sp = Spray(130, 3, (60, 300), (.16, .42), a=(math.pi * .55, math.pi * 1.45), born=(0, .22), grav=-60, flat=1, spread=(60, 50))
    bite = Spray(120, 4, (140, 460), (.16, .40), born=(HIT, HIT + .03), grav=200)

    def feed(f, t):
        x, y, s, _, gone = pose(t)
        if gone > .8:
            return
        q = np.hypot((f.X - x + .55 * s) / (1.10 * s), (f.Y - y - .05 * s) / (.78 * s))
        n = sample('fine', f.X / 130 + t * 1.6, f.Y / 80, 7)
        m = sstep(1.0, .8, q) * sstep(.45, .8, n)
        f.splat(m * .85, .02, 1.25 * (1 - gone * .6), -330 * (1 - gone), None)
        if gone > .05:
            f.splat(sstep(1.2, .5, np.hypot((f.X - x) / (1.4 * s), (f.Y - y) / (.85 * s))) * sstep(.5, .8, n) * .5, .03, 1.2, None, None)
    sm = Sim(Fluid(w, h, ox, oy, res=2, rise=900, cool=6.0, fade=3, churn=1700, swirl=16), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        x, y, s, jaw, gone = pose(t)
        L.add((np.exp(-(((L.X - x) / 95) ** 2 + ((L.Y - y) / 72) ** 2) * 1.8) * .55 * (1 - gone))[..., None] * RED)
        smoke(L, fl, COAL, CRIM * .7, .85)
        fire(L, fl, FLAME, .80, t, 1.7, body=COAL)
        head(L, t, x, y, s, jaw, gone, .52 + .35 * math.exp(-t * 18))
        # tongues licking over the mane
        sd = sstep(.1, -.9, (L.X - x) / s)
        q = np.clip(fl.on(L, fl.t), 0, 3)
        L.add(heat(q ** 2.2 * (.3 + 1.6 * sample('ridge', L.X / 110, L.Y / 80 + t * 2, 9)) * sd * .45, FLAME))
        c = 1 - prog(t, 0, .10)
        flare(L, -6, 0, 100, 1.6 * c ** 1.5, FLAME, (0, math.pi / 2))
        if t > HIT - .01:
            c = 1 - prog(t, HIT, HIT + .15)
            jx, jy = x + 1.18 * s, y + .36 * s
            rays(L, jx, jy, 84, 1.1 * c ** 1.6, t, FLAME, 6, .9)
            flare(L, jx, jy, 110, 2.0 * c ** 2, FLAME, (0, math.pi / 2))
            sparks(L, bite.at(t, jx, jy), FLAME)
        sparks(L, sp.at(t, x - 30, y), FLAME, 2.0)
        yield L


def burst(ts, px=2.0):
    """origin = the ground under the target: fire and stone when the tiger breaks over it"""
    w, h, ox, oy = 340, 250, 130, 195
    D = .10
    sp = Spray(190, 5, (120, 460), (.24, .66), a=(math.pi * .95, math.pi * 2.05), born=(D * .4, D + .05), grav=300)
    st = Debris(30, 7, (110, 380), (3, 8.5), a=(-math.pi + .15, -.15), spread=60, born=(D * .4, D))

    def feed(f, t):
        if .02 < t < D + .14:
            n = sample('fine', f.X / 160 + t, .3, 2)
            m = np.exp(-(((f.X - 10) / 70) ** 2 + ((f.Y + 6) / 11) ** 2)) * sstep(.25, .7, n)
            f.splat(m * .8 * smooth(prog(t, .02, .06)), .10, 1.5, (f.X - 6) * 3.2, -430 * np.exp(-((f.X - 6) / 60) ** 2) - 60)
    sm = Sim(Fluid(w, h, ox, oy, res=1.8, rise=1500, cool=3.6, fade=1.9, churn=1900, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = t - D * .4
        hit = math.exp(-max(q, 0) * 6) * (q > 0)
        fade = 1 - smooth(prog(t, .40, .72))
        L.add((np.exp(-(((L.X - 4) / 125) ** 2 + (L.Y / 36) ** 2) * 1.6) * (.9 * hit + .16 * fade) * (.4 + .9 * sample('fine', L.X / 150, L.Y / 50, 3)))[..., None] * FIRE)
        cracks(L, 4, 0, 108, clamp(q / .10), (1.4 * math.exp(-max(q, 0) * 4.5) + .3) * fade, FLAME, 33, 9, dark=fade)
        if q > 0:
            shock(L, 4, 0, 26 + 128 * out3(clamp(q / .42)), 24 * (1 - clamp(q / .45)) + 3, 1.9 * (1 - clamp(q / .45)) ** 1.5, t, FLAME, seed=5)
        smoke(L, fl, COAL, CRIM * .9 + .02, .72 * fade, .6 + 2.0 * hit)
        fire(L, fl, FLAME, 1.15, t, 1.5, body=COAL)
        if q > 0:
            c = 1 - prog(q, 0, .16)
            rays(L, 0, -22, 105, 1.1 * c ** 1.5, t, FLAME, 9, .8)
        rocks(L, st.at(t, 0, -2, 8, (.48, .70)), np.array([.6, .5, .45]), GOLD * (2.4 * hit + .5), (0, -10, 20), rim=FIRE * 1.4 * math.exp(-t * 3))
        sparks(L, sp.at(t, 0, -12, 26), FLAME)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'yuezheng-s2-tiger': dict(fn=tiger, ts=S(0, .46, F / 1.5), ms=1000 / 45),
    'yuezheng-s2-burst': dict(fn=burst, ts=S(0, .73), ms=1000 / 30),
}
