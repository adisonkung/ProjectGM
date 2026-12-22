"""Han S2 Iron Body — the golden bell: a bronze temple bell drops over him, tolls, and its metal stays on his skin. (draft)"""
import math

import cv2
import numpy as np

import kit
from extra import hoop
from han1 import GOLD, PALE, SUN
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, flare, heat, hexc, out3, prog, rocks, sample, shock, smoke, smooth, sparks, sstep)

F = 1 / 30
LAND = .165                                                                 # lands as the buff goes on
BRONZE = hexc('b5731e')
FL, CE = .34, .94                                                           # how a ground circle flattens, how a height shortens


class HD(kit.HD):
    burn = (.14, .11, .05)


# (height 0..1, radius 0..1) of a temple bell
PROFILE = np.array([(0, 1.0), (.04, .985), (.09, .93), (.18, .885), (.40, .85), (.62, .80), (.78, .74), (.87, .64), (.94, .47), (.985, .25), (1.0, .0)], np.float32)


def bell(L, x, y, r, h, t, e, side, alpha=1.0, spin=0.0, ring=0.0, gone=0.0, inner=1.0):
    """one half of the bell, near (side 1) or far (side -1). (x, y) = middle of its mouth; e = light inside the metal"""
    X, Y = L.X - x, L.Y - y
    X = X + ring * np.sin(Y / h * 9)                                         # the metal shivers
    z = np.clip(-Y / CE / h, 0, 1)
    for _ in range(9):                                                       # which height does this pixel show?
        rr = np.interp(z, PROFILE[:, 0], PROFILE[:, 1]).astype(np.float32) * r
        c = np.sqrt(np.clip(1 - (X / np.maximum(rr, 1e-3)) ** 2, 0, 1))
        z = .5 * z + .5 * np.clip((side * rr * c * FL - Y) / CE / h, 0, 1)
    rr = np.interp(z, PROFILE[:, 0], PROFILE[:, 1]).astype(np.float32) * r
    ok = np.clip((rr - np.abs(X)) * L.k * .8 + .5, 0, 1)
    low = side * rr * c * FL                                                 # the rim of the mouth
    ok = ok * np.clip((low - Y) * L.k * .8 + .5 + (z > .02) * 9, 0, 1) * (Y <= low + 1) * np.clip((Y + h * CE + 1.5) * L.k * .5, 0, 1)
    if side < 0:                                                             # through the mouth we see only the inside of the far wall
        ok = ok * inner
    th = np.arcsin(np.clip(X / np.maximum(rr, 1e-3), -1, 1)) / TAU * side + spin
    # relief: bands, four panels of bosses, a strip of seal script
    hgt = np.zeros_like(X)
    for z0, w in ((.045, .018), (.115, .010), (.30, .009), (.335, .006), (.60, .009), (.83, .012), (.80, .005)):
        hgt = np.maximum(hgt, np.exp(-((z - z0) / w) ** 2))
    pu = np.mod(th * 8, 1)
    rib = np.exp(-((np.abs(pu - .5) - .46) / .030) ** 2) * (z > .34) * (z < .80)
    bu, bv = np.mod(pu * 3.4 - .2, 1) - .5, np.mod((z - .62) / .055, 1) - .5
    boss = np.exp(-((bu / .24) ** 2 + (bv / .30) ** 2)) * (z > .62) * (z < .785) * (np.abs(pu - .5) < .44)
    g = sample('fine', th * 5 + .1, z * 1.3, 11)
    gx = np.abs(np.mod(th * 40, 1) - .5)
    script = ((g > .55) * (gx < .36)) * (z > .135) * (z < .28) * 1.0
    script = cv2.GaussianBlur(script.astype(np.float32), (0, 0), .5 * L.k)
    hgt = hgt + rib * .8 + boss * 1.2
    gy, gx2 = np.gradient(cv2.GaussianBlur(hgt.astype(np.float32), (0, 0), .45 * L.k))
    nx = np.clip(X / np.maximum(rr, 1e-3), -1, 1) - gx2 * 3.0 * L.k * .5
    slope = np.interp(z, PROFILE[:, 0], np.gradient(-PROFILE[:, 1], PROFILE[:, 0])).astype(np.float32) * r / h
    up = np.clip(slope * .7, 0, 1.6) - gy * 3.0 * L.k * .5
    nz = c * side
    sky = np.clip(.5 + .45 * up - .1 * nx, 0, 1.4)
    band = sstep(-.95, -.25, nx) * sstep(.35, -.15, nx)                       # a long highlight down its left shoulder
    edge = np.clip(np.abs(nx), 0, 1) ** 5
    pat = sample('cloud', th * 3, z * .9, 4)
    col = BRONZE * (.20 + .85 * sky[..., None]) * (.65 + .55 * pat)[..., None] + GOLD * (band ** 2 * .75 * (.6 + .6 * sky))[..., None] + PALE * (np.clip(band * 1.2 - .75, 0, 1) ** 2 * 1.8)[..., None]
    if side < 0:
        col = col * .38
    m = ok * alpha
    if gone > 0:
        m = m * sstep(gone * 1.3 - .15, gone * 1.3 + .05, sample('fine', th * 2, z * .8, 7) * .65 + .35 * (1 - z))
    L.cover(m, col, 1)
    q = script * 1.7 + hgt * .30 + edge * .8 + .12 + np.exp(-(np.abs(low - Y) / 1.3) ** 2) * (z < .05) * 1.2
    if gone > 0:                                                             # burning edge where it flakes away
        k = sample('fine', th * 2, z * .8, 7) * .65 + .35 * (1 - z) - gone * 1.3
        q = q + np.exp(-((k - .02) / .05) ** 2) * 2.5
    L.add(heat(q * m * e, SUN))
    return m


def crown(L, x, y, h, e, alpha):
    """the loop it hangs from"""
    X, Y = L.X - x, L.Y - (y - h * CE - 9)
    d = np.abs(np.hypot(X / 1.15, Y) - 7.5)
    m = np.clip((2.9 - d) * L.k * .8 + .5, 0, 1) * (Y < 7) * alpha
    s = np.clip(1 - d / 2.9, 0, 1)
    L.cover(m, BRONZE * (.3 + .8 * s)[..., None] + PALE * (np.clip(s - .5, 0, 1) * .5 * (Y < 0))[..., None])
    L.add(heat(m * s ** 3 * .5 * e, SUN))


def drop(ts, px=2.0):
    """origin = Han's feet"""
    w, h, ox, oy = 320, 330, 160, 262
    sp = Spray(120, 5, (120, 460), (.18, .5), a=(-math.pi * 1.0, 0), born=(LAND, LAND + .04), grav=420, flat=.55, spread=(58, 6))
    fl2 = Spray(90, 8, (12, 70), (.4, .9), a=(-math.pi, 0), born=(.62, .95), spread=(46, 70), grav=-46, size=(.4, 1.2))
    db = Debris(22, 4, (90, 300), (4, 9), spread=70, born=(LAND, LAND + .02))

    def feed(f, t):
        if LAND < t < LAND + .07:
            for s in (-1, 1):
                f.splat(np.exp(-(((f.X - s * 62) / 14) ** 2 + ((f.Y - 4) / 8) ** 2)) * .8, .7, 0, s * 420, -40)
    sm = Sim(Fluid(w, h, ox, oy, res=1.2, rise=0, cool=4, fade=1.7, churn=500, swirl=5), feed)
    for t in ts:
        B, L = HD(w, h, ox, oy, px), HD(w, h, ox, oy, px)
        a = t - LAND
        fl = sm.to(t)
        y = 6 - 175 * (1 - clamp(t / LAND) ** 1.9) if a < 0 else 6 - 9 * math.exp(-a * 16) * abs(math.sin(a * 34))
        al = smooth(clamp(t / .07))
        toll = math.exp(-a * 6.5) if a > 0 else 0
        gone = smooth(prog(t, .62, 1.02))
        shiver = 1.5 * toll * math.sin(a * 150) if a > 0 else 0
        e = .55 + 2.0 * toll
        for q in range(3):                                                    # the note rolls out over the ground
            z = clamp((a - .13 * q) / .52)
            if 0 < z < 1:
                shock(B, 0, 8, 62 + 84 * out3(z), 14 * (1 - z) + 2, 1.7 * (1 - z) ** 1.4 * (1 - .22 * q), t, SUN, FL, q + 2)
        smoke(B, fl, hexc('8a6a3c') * .35, hexc('d8b880') * .62, .60 * (1 - prog(t, .7, 1.05)), 1.0 + toll)
        bell(B, 0, y, 66, 138, t, e * .8, -1, al * .92, .03 * t, shiver, gone)
        if a > -.02:
            g = np.exp(-((L.X / 46) ** 2 + ((L.Y + 52) / 60) ** 2) * 1.5)      # light held inside
            B.add((g * (.30 + .9 * toll) * (1 - gone))[..., None] * GOLD)
        bell(L, 0, y, 66, 138, t, e, 1, al * (.94 - .42 * smooth(prog(a, .10, .34))), .03 * t, shiver, gone)
        crown(L, shiver, y, 138, e, al * (1 - smooth(prog(t, .60, .78))) * .95)
        if a > 0:
            for q in range(3):                                                # and through the air
                z = clamp((a - .13 * q) / .46)
                if 0 < z < 1:
                    hoop(L, 0, y - 58, 74 + 62 * out3(z), 8 * (1 - z) + 1.5, 1.05 * (1 - z) ** 1.6 * (1 - .2 * q), t, SUN, q + 5, 1.0)
            flare(L, 0, 2, 190, 2.1 * math.exp(-a * 15), SUN, (0,))
            rocks(L, db.at(t, 0, 4, 16, (.62, .92)), np.array([.6, .5, .4]), GOLD * (.5 + 2 * toll), (0, -30, 30), rim=GOLD * .3, albedo=(.20, .15, .10))
            sparks(L, sp.at(t, 0, 8), SUN)
        sparks(L, fl2.at(t, 0, -56), SUN, 2.2)
        yield B, L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {'han-s2-bell': dict(fn=drop, ts=S(0, 33 * F), ms=1000 / 30, split=True)}
