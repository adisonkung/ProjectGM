"""The basic attacks of the nine who fight hand to hand. They come every second, so each is one stroke that is over in under half a second: it follows
the way of the weapon in the sheet, touches the enemy one step ahead and leaves a handful of something of its own. Origin = the feet of the hero.
Drawn by code; the few solids (petals, drops, chips, a crescent) are renders of their other skills."""
import math
import random

import numpy as np

import kit
from blend import put
from extra import hoop
from kit import (TAU, Fluid, Sim, Spray, arc, blade, clamp, cracks, fire, flare, heat, hexc, out3, prog, rays, sample, shock, silk, smoke, smooth, sparks, sstep)
from aren1 import AMBER, GOLD, INK as SOOT, RUST, SOUL
from bailong2 import INK as DEEP, MOON, NAVY, WATER
from draeven2 import GORE, INK as TAR, RED
from garrick2 import FORGE, INK as COLD, NAVY as MIDNIGHT, STEEL
from kael import BLOOD as RUDDY, BURN, COAL, EMBER
from moye1 import BLOOD as ROSES, INK as PLUM, WINE
from vaelric1 import BLOOD as SCAR, INK as NIGHT, SILVER
from yuezheng import COAL as ASHES, CRIM, FLAME
from raven import FIRE as RUBY, WINE as SHADE

F = 1 / 40
R = math.radians


class HD(kit.HD):
    burn = (.10, .08, .08)


def stroke(L, t, cx, cy, r, a0, a1, dur, W, stops, body, e=2.0, flat=1.0, life=.24, seed=1, cover=.8, edge=2.7, tail=.9, ease=1.25, span=9.0):
    """one swing of a blade from angle a0 to a1 (degrees, clockwise): the light runs ahead with the edge, then the stroke tears open from its tail on.
    returns where the edge is"""
    u = clamp(t / dur)
    head = R(a0 + (a1 - a0) * u ** ease)
    gone = smooth(prog(t, dur, dur + life))
    s = min(span, head - R(a0)) * (1 - tail * gone * .8)
    if head - R(a0) > .60 and gone < 1:                                       # never a splinter of it on its own
        arc(L, cx, cy, r + 5 * gone, head + .05 * gone, max(s, .06), W * (.55 + .45 * u), e * (1 - .55 * gone), t, stops, body, seed, flat, 1, 1 - gone, edge, cover)
    return cx + math.cos(head) * r, cy + math.sin(head) * r * flat, head


def touch(L, t, x, y, stops, size=1.0, e=1.0, tilt=0.0, seed=4, dark=None):
    """where it meets the enemy: a star, a short burst, a ring of air"""
    if t <= 0:
        return
    z = clamp(t / .20)
    flare(L, x, y, 84 * size, 1.8 * e * (1 - clamp(t / .12)) ** 2, stops, (tilt, tilt + math.pi / 2))
    rays(L, x, y, 50 * size, 1.1 * e * (1 - z) ** 2, t, stops, seed, .95, inner=.12)
    hoop(L, x + 10 * out3(z), y, (8 + 26 * out3(z)) * size, 6 * (1 - z) + 1.2, 1.4 * e * (1 - z) ** 1.5, t, stops, seed, .46, dark=dark)


def tumble(L, t, name, items, scale, gain=1.0, life=(.2, .36), grav=120, turn=1.0, step=1.0, floor=None):
    """solid bits that fly off: (x, y, angle, speed, size, phase, spin)"""
    for x, y, a, v, s, ph, w in items:
        if t <= 0:
            return
        d = v * t * (1 - .8 * min(t, .6))
        al = clamp(t / .03) * (1 - smooth(prog(t, *life)))
        yy = y + math.sin(a) * d + grav * t * t
        if floor is not None:
            yy = min(yy, floor)
        put(L, name, (ph * step + w * t * step * .4), x + math.cos(a) * d, yy, s * scale, ph + w * t * turn, al, gain)


def bits(n, seed, x, y, a, v, s, spread=6):
    r = random.Random(seed)
    return [(x + r.uniform(-spread, spread), y + r.uniform(-spread, spread), r.uniform(*a), r.uniform(*v), r.uniform(*s), r.uniform(0, 6), r.uniform(-11, 11)) for _ in range(n)]


def ember(L, fl, a, b, t):
    """what is still alight of a flame: it is eaten from its thin wisps to its heart between a and b"""
    k = smooth(prog(t, a, b))
    return sstep(.95 * k, .95 * k + .22, np.clip(fl.on(L, fl.t), 0, 3)) * (1 - k)


DUSKY = [(0, SCAR[1][1] * 0), (.5, SCAR[1][1] * .30), (1.3, SCAR[2][1] * .9), (2.4, SCAR[3][1] * 1.3), (4, SCAR[4][1])]     # red that hardly shows in the ink


# ------------------------------------------------------------------ Bai Long: the spear drives a coil of moonlit water before it
def tide(ts, px=1.5):
    """t = 0 at .13 of the clip; the point is at the enemy at .11"""
    sp = Spray(46, 4, (120, 420), (.12, .30), a=(-.75, .75), born=(.09, .13), grav=260, flat=1)
    dr = Spray(26, 9, (20, 90), (.16, .30), a=(-2.6, -.5), born=(.02, .16), grav=300, flat=1, spread=(34, 5))
    for t in ts:
        L = HD(236, 130, 40, 112, px)
        q = t - .11
        tip = 48 + 34 * smooth(clamp(t / .11)) + 26 * out3(clamp(q / .10))
        c = 1 - smooth(prog(t, .14, .34))
        root = 12 + 46 * smooth(prog(t, .10, .30))
        if c > 0 and tip - root > 6:
            k = np.linspace(0, 1, 50)
            for j in range(2):                                                # two ribbons of water wound round the shaft
                ph = k * 7.5 - t * 34 + j * math.pi
                amp = 10.5 * np.sin(np.pi * np.clip(k * .9 + .02, 0, 1)) ** .6 * (1 + .5 * (1 - c))
                p = np.stack([root + (tip - root) * k, -52 + np.sin(ph) * amp], 1)
                w = (1.8 + 4.4 * np.abs(np.cos(ph))) * np.clip(k * 5, 0, 1) * np.clip((1 - k) * 4, 0, 1) ** .7
                silk(L, p, w, t, WATER, j + 2, .10 + .9 * (1 - c), 1.2, 1.1 * c)
            blade(L, (root - 8, -52), (tip + 6, -52), 3.4 * c ** .8 + .3, 1.35 * c, t, MOON, 3, DEEP)
        for i, x in enumerate((54, 74)):                                      # the air it pushes
            z = clamp((t - .06 - .05 * i) / .20)
            if 0 < z < 1:
                hoop(L, x + 16 * out3(z), -52, (6 + 17 * out3(z)) * (1 + .25 * i), 6 * (1 - z) + 1.2, 1.5 * (1 - z) ** 1.4, t, MOON, i + 2, .32, dark=NAVY * .5)
        if q > -.02:
            z = clamp((q + .02) / .20)
            for s in (-1, 1):                                                 # a crescent opens on the point, like the moon on water
                arc(L, 50 + 20 * out3(z), -52, 29 + 8 * z, s * (1.35 * out3(clamp(z * 1.6))), 1.35, 11, 1.7 * (1 - z) ** 1.1, t, MOON, (DEEP, NAVY * .8), 3 + s, 1.0, s, 1 - z)
            flare(L, 70, -52, 84, 1.8 * (1 - clamp(q / .12)) ** 2 * (q > 0), MOON, (0, math.pi / 2))
            sparks(L, sp.at(t, 70, -52), MOON, 2.0)
        sparks(L, dr.at(t, 52, -50), MOON, 1.4)
        yield L


# ------------------------------------------------------------------ Yue Zheng: a thrust that breathes fire
def breath(ts, px=1.5):
    """t = 0 at .11 of the clip; the blade is out at .09"""
    w, h, ox, oy = 216, 150, 40, 124
    sp = Spray(54, 6, (100, 380), (.12, .32), a=(-1.0, .9), born=(.07, .13), grav=140, flat=1)

    def feed(f, t):
        if .035 < t < .15:                                                    # along the blade, drawn out by the thrust
            u = clamp((t - .035) / .055)
            x1 = 34 + 58 * u
            m = np.exp(-((f.Y + 54) / 5.5) ** 2) * sstep(26, 40, f.X) * sstep(x1 + 6, x1 - 6, f.X)
            f.splat(m * sstep(.2, .55, sample('fine', f.X / 90 - t * 7, f.Y / 40, 3)), .05, 1.45, 330 * (1 - clamp((t - .09) / .06)), None)
        if .08 < t < .135:                                                    # and it bursts on the enemy
            d = np.hypot(f.X - 68, (f.Y + 53) * 1.05)
            m = np.exp(-((d - 13 - (t - .08) * 260) / 6) ** 2) * sstep(.3, .6, sample('fine', np.arctan2(f.Y + 53, f.X - 68) / TAU * 2, t * 3, 5))
            f.splat(m, .06, 1.5, (f.X - 62) * 13, (f.Y + 53) * 13)
    sm = Sim(Fluid(w, h, ox, oy, res=1.8, rise=620, cool=5.6, fade=4.5, churn=1500, swirl=16), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        k = ember(L, fl, .15, .32, t)
        L.add((np.exp(-(((L.X - 66) / 46) ** 2 + ((L.Y + 54) / 26) ** 2) * 1.6) * .34 * math.exp(-abs(t - .09) * 14) * smooth(prog(t, .035, .075)))[..., None] * EMBER)
        smoke(L, fl, ASHES, CRIM * .6, .55 * (1 - smooth(prog(t, .14, .30))))
        fire(L, fl, FLAME, 1.25, t, 1.9, body=ASHES, side=k)
        c = 1 - prog(t, .08, .22)
        g = out3(clamp((t - .035) / .06))
        if t > .035 and c > 0:
            blade(L, (18, -54), (18 + 84 * g, -54), 3.6 * c ** .8 + .3, 1.5 * c, t, FLAME, 4, ASHES)
        touch(L, t - .09, 68, -53, FLAME, .9, 1.0, seed=5, dark=ASHES)
        sparks(L, sp.at(t, 68, -53), FLAME, 2.1)
        yield L


# ------------------------------------------------------------------ Mo Ye: the long blade over her head, the short one behind it
def orchid(ts, px=1.5):
    """t = 0 at .12 of the clip; the cut lands at .12"""
    pt = bits(7, 5, 54, -44, (-1.9, .9), (70, 210), (.45, .75))
    sp = Spray(36, 8, (90, 340), (.12, .28), a=(-1.6, .9), born=(.10, .15), grav=160, flat=1)
    for t in ts:
        L = HD(206, 150, 92, 126, px)
        stroke(L, t, -6, -47, 62, -158, 42, .13, 30, ROSES, (PLUM * 1.4, WINE * .9), 2.5, seed=4, life=.22, span=3.3)
        q = t - .17                                                           # the short blade comes up through it
        c = 1 - prog(q, 0, .16)
        if q > 0 and c > 0:
            g = out3(clamp(q / .045))
            blade(L, (30, -18), (30 + 62 * g, -18 - 58 * g), 5 * c ** .8 + .3, 1.8 * c, t, ROSES, 5, PLUM, 5)
        touch(L, t - .115, 57, -42, ROSES, .85, .95, -.75, 3, PLUM)
        tumble(L, t - .11, 'linxue-petal', pt, 1.0, np.array([.50, .03, .10], np.float32), (.16, .32), 150, 1)
        sparks(L, sp.at(t, 56, -42), ROSES, 2.0)
        yield L


# ------------------------------------------------------------------ Garrick: the iron bell is struck
def toll(ts, px=1.5):
    """t = 0 at .25 of the clip; the hammer lands at .10"""
    sp = Spray(58, 3, (120, 430), (.14, .36), a=(-2.3, .5), born=(.09, .13), grav=420, flat=1)
    st = bits(7, 7, 70, -34, (-2.4, -.2), (90, 240), (.18, .40))
    for t in ts:
        L = HD(236, 170, 88, 142, px)
        stroke(L, t, 10, -46, 72, -158, 14, .10, 40, STEEL, (COLD * 1.2, MIDNIGHT * .8), 2.1, seed=3, life=.18, edge=1.9, span=2.6)
        q = t - .09
        if q > 0:
            L.add((np.exp(-(((L.X - 68) / 46) ** 2 + ((L.Y + 36) / 40) ** 2) * 1.5) * .5 * math.exp(-q * 13))[..., None] * hexc('2f80ff'))
            for i in range(3):                                                # the sound of it: rings that stand in the air
                z = clamp((q - .045 * i) / .24)
                if 0 < z < 1:
                    hoop(L, 70, -36, 9 + (40 - 5 * i) * out3(z), 4.5 * (1 - z) + 1, (1.7 - .35 * i) * (1 - z) ** 1.4, t, FORGE if i == 1 else STEEL, 3 + i, .62, dark=COLD)
            c = 1 - clamp(q / .13)
            rays(L, 70, -36, 48, 1.1 * c ** 1.8, t, FORGE, 6, .9, inner=.10)
            flare(L, 70, -36, 84, 1.7 * c ** 2, STEEL, (0, math.pi / 2))
        tumble(L, q, 'boss-rubble', st, .85, 1.5, (.20, .34), 330, 1, 8)
        sparks(L, sp.at(t, 70, -36), FORGE, 2.2)
        yield L


# ------------------------------------------------------------------ Kael: a cut that catches fire
def cinder(ts, px=1.5):
    """t = 0 at .14 of the clip; the sword is down at .10"""
    w, h, ox, oy = 214, 160, 82, 134
    CX, CY, RR, FL = 8, -38, 74, .90
    A = lambda t: R(-126 + 152 * clamp(t / .10) ** 1.2)
    sp = Spray(48, 5, (60, 300), (.16, .38), a=(-1.3, 1.2), born=(.08, .14), grav=260, flat=1)

    def feed(f, t):
        if .036 < t < .115:                                                   # with the stroke, not before it
            a = A(t)
            dx, dy = f.X - CX, (f.Y - CY) / FL
            rho, th = np.hypot(dx, dy), np.arctan2(dy, dx)
            lag = np.angle(np.exp(1j * (a - th)))                                 # it burns behind the edge, along the cut
            m = sstep(44, 60, rho) * sstep(78, 72, rho) * sstep(.02, .20, lag) * sstep(.95, .45, lag)
            f.splat(np.clip(m, 0, 1) * sstep(.2, .6, sample('fine', rho / 60, th * 2 - t * 5, 4)), .06, 1.35, -math.sin(a) * 130, math.cos(a) * 130)
    sm = Sim(Fluid(w, h, ox, oy, res=1.8, rise=420, cool=6.4, fade=5.5, churn=900, swirl=12), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        smoke(L, fl, COAL, RUDDY * .4, .5 * (1 - smooth(prog(t, .13, .28))))
        fire(L, fl, BURN, 1.15, t, 2.0, body=COAL, side=ember(L, fl, .11, .30, t))
        stroke(L, t, CX, CY, RR, -126, 26, .10, 28, BURN, (COAL * 1.3, RUDDY * .5), 2.3, FL, .20, 2, .7, span=2.3)
        touch(L, t - .085, 66, -36, BURN, .85, 1.0, .5, 6, COAL)
        sparks(L, sp.at(t, 66, -34), BURN, 2.0)
        yield L


# ------------------------------------------------------------------ Vaelric: ink and a red edge
def ink(ts, px=1.5):
    """t = 0 at .235 of the clip; the cut lands at .045. The stroke painted into the sheet stays under it to .5"""
    sp = Spray(42, 6, (110, 430), (.12, .30), a=(-1.2, .9), born=(.04, .07), grav=180, flat=1)
    r = random.Random(4)
    blots = [(r.uniform(-1.2, .5), r.uniform(60, 230), r.uniform(1.2, 3.4), r.uniform(.16, .30)) for _ in range(15)]
    for t in ts:
        L = HD(204, 150, 80, 122, px)
        stroke(L, t, 6, -10, 80, -138, -6, .05, 46, DUSKY, (NIGHT * .7, hexc('8d0a1e') * .10), 1.0, 1.0, .27, 5, 1.0, 1.2, .6, 1.1, 2.4)
        stroke(L, t, 6, -10, 82, -138, -4, .05, 11, SCAR, None, 1.5, 1.0, .22, 7, 0, 3.0, .8, 1.1, 2.2)
        q = t - .04
        c = 1 - prog(q, 0, .15)
        if q > 0 and c > 0:                                                   # one hair-thin line where it went through
            g = out3(clamp(q / .04))
            blade(L, (30, -52), (30 + 70 * g, -52 + 32 * g), 2.6 * c + .2, 2.2 * c, t, SILVER, 3, NIGHT)
        touch(L, q, 64, -36, SCAR, .85, .9, .43, 5, NIGHT)
        if q > 0:
            for a, v, s, lf in blots:                                         # drops of ink off the blade
                z = q / lf
                if z < 1:
                    x, y = 62 + math.cos(a) * v * q, -36 + math.sin(a) * v * q + 260 * q * q
                    ux, uy = math.cos(a) * v, math.sin(a) * v + 520 * q
                    n = math.hypot(ux, uy)
                    ux, uy = ux / n, uy / n
                    al, ac = (L.X - x) * ux + (L.Y - y) * uy, -(L.X - x) * uy + (L.Y - y) * ux
                    m = np.clip((s * (1 - z) - np.hypot(al / 2.2, ac)) * L.k + .5, 0, 1)
                    L.cover(m, NIGHT * 1.4 + hexc('8d0a1e') * .12, .95)
        sparks(L, sp.at(t, 64, -36), SCAR, 2.0)
        yield L


# ------------------------------------------------------------------ Draeven: the great sword throws blood
def spill(ts, px=1.5):
    """t = 0 at .255 of the clip; the edge is at the enemy at .085"""
    r = random.Random(9)
    drops = [(r.uniform(-115, 6), r.uniform(.72, 1.02), r.uniform(60, 210), r.uniform(.55, 1.15), r.uniform(.18, .34)) for _ in range(17)]
    sp = Spray(50, 5, (100, 380), (.14, .34), a=(-1.3, 1.1), born=(.075, .12), grav=360, flat=1)
    CX, CY, RR, D = 18, -38, 80, .105
    for t in ts:
        L = HD(230, 176, 84, 146, px)
        stroke(L, t, CX, CY, RR, -140, 20, D, 48, RED, (TAR * 1.2, GORE * 1.2), 1.35, .98, .26, 3, .92, 2.1, .8, 1.2, 2.5)
        stroke(L, t, CX - 3, CY + 2, RR - 17, -146, 14, D, 12, RED, None, 1.0, .98, .18, 8, 0, 1.4, .9, 1.2, 2.0)
        touch(L, t - .08, 70, -38, RED, .95, 1.05, .2, 6, TAR)
        for a, rr, v, s, lf in drops:                                         # let go one after the other as the edge comes by
            born = D * clamp((a + 146) / 166) ** (1 / 1.2)
            q = t - born
            if 0 < q < lf:
                th = R(a)
                vx, vy = -math.sin(th) * v + math.cos(th) * 60, math.cos(th) * v + math.sin(th) * 60
                x, y = CX + math.cos(th) * RR * rr + vx * q, CY + math.sin(th) * RR * rr + vy * q + 420 * q * q
                put(L, 'draeven-drop', .02 + q * .1, x, y, s * (1 - .4 * q / lf), math.atan2(vy + 840 * q, vx) - math.pi / 2, 1 - smooth(prog(q, lf * .6, lf)), 1.15)
        sparks(L, sp.at(t, 70, -38), RED, 1.9)
        yield L


# ------------------------------------------------------------------ Aren: a clean cut of gold
def gilt(ts, px=1.5):
    """t = 0 at .16 of the clip; the cut lands at .08"""
    sp = Spray(50, 4, (90, 360), (.14, .36), a=(-1.5, 1.0), born=(.07, .12), grav=150, flat=1)
    r = random.Random(12)
    mot = [(r.uniform(-120, 14), r.uniform(.70, 1.06), r.uniform(-34, -6), r.uniform(.18, .36), r.uniform(.7, 1.6)) for _ in range(24)]
    CX, CY, RR, D = 20, -32, 76, .095
    for t in ts:
        L = HD(216, 160, 80, 132, px)
        stroke(L, t, CX, CY, RR, -138, 16, D, 34, SOUL, (SOOT * 1.3, RUST * .8), 2.3, 1.0, .22, 5, .72, 2.9, .85, 1.2, 2.5)
        stroke(L, t - .02, CX - 2, CY + 1, RR - 22, -130, 10, D, 8, SOUL, None, 1.3, 1.0, .15, 2, 0, 2.4, .9, 1.2, 1.7)
        touch(L, t - .075, 68, -36, SOUL, .95, 1.0, 0, 4, SOOT)
        for a, rr, vy, lf, s in mot:                                          # gold dust hangs where the edge went
            q = t - D * clamp((a + 146) / 162)
            if 0 < q < lf:
                z = q / lf
                x, y = CX + math.cos(R(a)) * RR * rr + 5 * math.sin(a + q * 9), CY + math.sin(R(a)) * RR * rr + vy * q
                L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / (s * (1 - .5 * z)) ** 2)) * 2.2 * math.sin(math.pi * min(1, z * 1.4 + .25)) * (1 - z), SOUL))
        sparks(L, sp.at(t, 68, -36), SOUL, 2.0)
        yield L


# ------------------------------------------------------------------ Raven: the axe goes into the ground
def chop(ts, px=1.5):
    """t = 0 at .27 of the clip; the axe bites at .09"""
    w, h, ox, oy = 232, 176, 78, 146
    sp = Spray(54, 7, (120, 440), (.16, .38), a=(-2.7, -.3), born=(.085, .12), grav=520, flat=1)
    st = bits(9, 3, 70, -4, (-2.7, -.4), (110, 280), (.18, .42), 8)
    rb = bits(6, 8, 70, -8, (-2.4, -.5), (120, 260), (.5, .9), 6)

    def feed(f, t):
        if .08 < t < .15:
            f.splat(np.exp(-(((f.X - 70) / 24) ** 2 + ((f.Y - 1) / 5) ** 2)) * .8, .34, .3, (f.X - 70) * 9, -190)
    sm = Sim(Fluid(w, h, ox, oy, res=1.5, rise=200, cool=5, fade=3.4, churn=1500, swirl=14), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        q = t - .085
        fade = 1 - smooth(prog(t, .26, .45))
        if q > 0:
            cracks(L, 70, 2, 44, clamp(q / .06), (1.5 * math.exp(-q * 8) + .25) * fade, RUBY, 12, 7, dark=fade)
            z = clamp(q / .24)
            shock(L, 70, 2, 9 + 42 * out3(z), 9 * (1 - z) + 1.2, 1.5 * (1 - z) ** 1.5, t, RUBY, .32, 4)
        smoke(L, fl, hexc('5a463a') * .5, hexc('8d7460') * .5, .62 * fade)
        stroke(L, t, 4, -42, 76, -124, 34, .09, 40, RUBY, (hexc('0a0206') * 1.4, SHADE * 1.1), 1.3, .92, .18, 6, .9, 2.2, .9, 1.35, 2.3)
        if q > 0:
            c = 1 - clamp(q / .13)
            rays(L, 71, -8, 58, 1.2 * c ** 2, t, RUBY, 6, .8, inner=.12)
            flare(L, 71, -8, 92, 1.8 * c ** 2, RUBY, (0, math.pi / 2))
        tumble(L, q, 'boss-rubble', st, .9, 1.4, (.24, .36), 480, 1, 8, 6)
        tumble(L, q, 'nyra-lone', rb, .34, np.array([1.2, .04, .06], np.float32), (.20, .34), 420, 1, 1, 4)
        sparks(L, sp.at(t, 71, -6, 5), RUBY, 2.1)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'bailong-atk-tide': dict(fn=tide, ts=S(0, .325), ms=25),
    'yuezheng-atk-breath': dict(fn=breath, ts=S(0, .35), ms=25),
    'moye-atk-orchid': dict(fn=orchid, ts=S(0, .375), ms=25),
    'garrick-atk-toll': dict(fn=toll, ts=S(0, .375), ms=25),
    'kael-atk-cinder': dict(fn=cinder, ts=S(0, .35), ms=25),
    'vaelric-atk-ink': dict(fn=ink, ts=S(0, .35), ms=25),
    'draeven-atk-spill': dict(fn=spill, ts=S(0, .375), ms=25),
    'aren-atk-gilt': dict(fn=gilt, ts=S(0, .35), ms=25),
    'raven-atk-chop': dict(fn=chop, ts=S(0, .425), ms=25),
}
