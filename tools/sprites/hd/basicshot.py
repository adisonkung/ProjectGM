"""The basic attacks of the nine who shoot. Three small strips each: what leaves the hand (origin = the point it leaves from), the shot (origin = its
middle, eight frames, the last one is left behind at the target) and what it does there (origin = the middle of the target). The solids are renders of
their other skills, so a shot looks like a small brother of the skill."""
import math
import random

import numpy as np

import kit
from basicmelee import bits, touch, tumble
from blend import lay, put
from elira1 import DAWN, GOLD as HONEY, RUST as UMBER
from extra import hoop, mach
from fei1 import AMBER as STRAW, DEEP as MOSS, INK as BARK, JADE, WIND
from kit import TAU, Spray, arc, blade, clamp, flare, heat, hexc, out3, prog, rays, relit, sample, shock, silk, smooth, sparks, sstep
from linxue1 import AMBER as POLLEN, LIGHT, WATER as SPRING, splash
from lucien1 import BLOOD as WINE, GRACE, INK as PITCH
from lysa1 import FOREST, GILT, INK as PINE, PRAYER
from mordrienne1 import DEEP as VENOM, HEX, INK as SOOT, sigil
from nyra1 import ARC, PLUM, VOID
from sylas1 import DUSK, INK as SHADE, NAVY
from tangxun2 import kunai, steel, wind_line
from tangxun1 import WIND as GALE

F = 1 / 40
UP = (0, math.pi / 2)


class HD(kit.HD):
    burn = (.09, .09, .09)


def tail(L, t, ln, w, stops, body, e=1.0, seed=3, start=6, grow=9.0, dark=.6):
    """the torn wake behind a small shot flying toward +x"""
    s = start - L.X
    u = np.clip(s / ln, 0, 1.2)
    n = sample('ridge', s / 170 - t * 3, L.Y / 40 + .3 * seed, seed + 2)
    c = sample('cloud', s / 120 - t * 2.4, L.Y / 60 + .2 * seed, seed)
    b = (s > 0) * np.exp(-(L.Y / (w + grow * u ** .7)) ** 2 * 1.4) * np.clip(1 - u, 0, 1) ** .8
    L.cover(b * sstep(.2, .65, c), body, dark * e)
    L.add(heat(b * (n ** 1.6 * 1.7 + .2 * c) * e, stops))


def coil(L, t, ln, amp, cols, e=1.0, turns=8.0, n=2, start=4, w=(.9, 2.8), tear=.1):
    """ribbons wound round the wake; they are gone when the shot has arrived"""
    if e < .5:
        return
    k = np.linspace(0, 1, 46)
    for j in range(n):
        ph = k * turns - t * 25 + j * TAU / n
        p = np.stack([start - k * ln, np.sin(ph) * amp * (.35 + .65 * k)], 1)
        silk(L, p, (w[0] + w[1] * np.abs(np.cos(ph))) * np.sin(np.pi * np.clip(k * .92 + .06, 0, 1)) ** .6, t, cols, j + 2, tear + .6 * (e < 1), 1.2, e)


def shot(box, draw, n=8):
    """a projectile strip: draw(canvas, i, t, e, reach of the wake 0..1); the last frame is the fading rest at the target"""
    def fly(idx, px=2.0):
        for i in idx:
            L = HD(*box, px)
            i = int(i)
            draw(L, i, i * .05, .32 if i == n - 1 else 1.0, min(1, .35 + i / 5))
            yield L
    return fly


def dust(L, seed, ln, half, stops, e=1.0, n=12, front=6):
    r = random.Random(seed)
    sparks(L, [(x, y, x - r.uniform(5, 15), y, r.uniform(.22, .55), r.uniform(.25, .75) * e) for x, y in ((r.uniform(-ln, front), r.uniform(-half, half)) for _ in range(n))], stops, 2.0)


# ------------------------------------------------------------------ Sylas: dusk
def sylas_loose(ts, px=2.0):
    """the bolt leaves at t = .02"""
    sp = Spray(20, 5, (70, 260), (.09, .22), a=(-.6, .6), grav=20, flat=1, born=(.01, .04))
    for t in ts:
        L = HD(112, 92, 38, 46, px)
        z = clamp((t - .005) / .21)
        for s in (-1, 1):                                                     # a thin moon breaks open on the string
            arc(L, -4 + 12 * out3(z), 0, 20 + 12 * z, s * (1.45 * out3(clamp(z * 1.8))), 1.3, 9, 1.7 * (1 - z) ** 1.2, t, DUSK, (SHADE, NAVY * .8), 3 + s, 1.0, s, 1 - z)
        if z > 0:
            hoop(L, 6 + 24 * out3(z), 0, 6 + 15 * out3(z), 4.5 * (1 - z) + 1, 1.4 * (1 - z) ** 1.5, t, DUSK, 3, .32, dark=SHADE)
        flare(L, 3, 0, 58, 1.5 * math.exp(-((t - .025) / .035) ** 2), DUSK, UP)
        sparks(L, sp.at(t, 2, 0), DUSK, 1.9)
        yield L


def _sylas(L, i, t, e, g):
    tail(L, t, 96 * g, 2.6, DUSK, SHADE * 1.6, e, 3, 4, 7)
    mach(L, 25, 0, .34, 80 * g, .8 * e, t, DUSK, 5, 4, None)
    if e == 1:
        put(L, 'sylas-bolt', i % 7, 4, 0, .72)
        flare(L, 26, 0, 36, 1.0, DUSK, UP)
    dust(L, i, 90 * g, 11, DUSK, e)


def sylas_hit(ts, px=2.0):
    sp = Spray(34, 6, (90, 340), (.12, .30), a=(-1.3, 1.3), grav=160, flat=1)
    for t in ts:
        L = HD(156, 128, 62, 64, px)
        c = 1 - prog(t, 0, .19)
        if c > 0:
            g = out3(clamp(t / .05))
            blade(L, (-34, 0), (-34 + 84 * g, 0), 4.0 * c ** 1.1 + .3, 1.6 * c, t, DUSK, 3, SHADE)
            blade(L, (13, -29), (13 - 26 * g, -29 + 58 * g), 2.8 * c ** 1.2 + .2, 1.3 * c, t, DUSK, 5, SHADE)
        put(L, 'sylas-shrapnel', t + .02, 0, 0, .46, 0, 1 - smooth(prog(t, .18, .32)), 1.15)
        touch(L, t, 0, 0, DUSK, .80, .95, 0, 4, SHADE)
        sparks(L, sp.at(t), DUSK, 1.9)
        yield L


# ------------------------------------------------------------------ Mordrienne: a hex, flicked off the wand
def flick(ts, px=2.0):
    """the ember leaves at .06"""
    r = random.Random(3)
    ash = [(r.uniform(0, TAU), r.uniform(14, 28), r.uniform(0, .02), r.uniform(.5, 1.1)) for _ in range(14)]
    for t in ts:
        L = HD(84, 84, 38, 42, px)
        u, q = clamp(t / .055), t - .06
        out = 1 - smooth(prog(q, .04, .20))
        for a, R, b, s in ash:                                                # ash drawn into it
            z = (t - b) / .06
            if 0 < z < 1:
                k = R * (1 - z) ** 1.3
                X, Y = math.cos(a + z * 1.6) * k * .7, math.sin(a + z * 1.6) * k
                L.add(heat(np.exp(-(((L.X - X) ** 2 + (L.Y - Y) ** 2) / s ** 2)) * 1.6 * math.sin(math.pi * z), HEX))
        sigil(L, 1 + 5 * out3(clamp(q / .2)), 0, (6 + 7 * out3(u) + 6 * out3(clamp(q / .2))), u, .95 * out, t, t * .9, .55, .45, .5)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / (2.5 + 2 * u)) ** 2) * 1.2 * out ** 2, HEX))
        flare(L, 2, 0, 48, (.3 * u + 1.3 * math.exp(-(q / .035) ** 2)) * out, HEX, UP)
        yield L


def _hex(L, i, t, e, g):
    ln = 78 * g
    s = 3 - L.X
    u = np.clip(s / ln, 0, 1.2)
    wob = 4.5 * np.sin(s / 15 - t * 26) * u                                   # a flame that whips behind it
    b = (s > -2) * np.exp(-((L.Y - wob) / (5.2 * np.clip(1 - u, 0, 1) ** .7 + .4)) ** 2) * np.clip(1 - u, 0, 1) ** .5
    n = sample('ridge', s / 120 - t * 3, (L.Y - wob) / 46, 4)
    sm = (s > 0) * np.exp(-((L.Y + 2 * u - wob * .6) / (4 + 10 * u)) ** 2) * np.clip(1.15 - u, 0, 1) ** .8 * sstep(.35, .75, sample('cloud', s / 90 - t * 2, L.Y / 50, 6))
    L.cover(sm, SOOT * 1.5 + VENOM * .15, .75 * e)                            # ash
    L.cover(b, SOOT, .7 * e)
    L.add(heat(b * (.45 + 1.5 * n ** 1.4) * 1.05 * e, HEX))
    if e == 1:
        L.add(heat(np.exp(-(np.hypot(L.X / 1.3, L.Y) / 4.0) ** 2) * 1.9, HEX))
        sigil(L, -3, 0, 11, 1, .62, t, i * .055, .40, .35, .3)
        flare(L, 3, 0, 32, .9, HEX, UP)
    dust(L, i + 5, ln, 12, HEX, e, 9, 2)


def hexed(ts, px=2.0):
    r = random.Random(5)
    frag = [(TAU * k / 6 + r.uniform(-.2, .2), r.uniform(60, 130), r.uniform(-6, 6)) for k in range(6)]
    sp = Spray(34, 9, (50, 230), (.16, .34), grav=-60, flat=1)
    for t in ts:
        L = HD(150, 140, 72, 74, px)
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 30) ** 2)) * .40 * (1 - clamp(t / .28)) ** 2)[..., None] * hexc('27e07a'))
        o = clamp(t / .07)
        br = smooth(prog(t, .13, .33))
        sigil(L, 0, 0, 11 + 15 * out3(o) + 5 * br, o, 1.0 * (1 - br) ** 1.3, t, .06 + t * .35, .82, .35 * (1 - br), .35 + .65 * br)
        for k in range(9):                                                    # it burns away in tongues
            a = TAU * k / 9 + .3
            q = clamp((t - .05 - .006 * k) / .22)
            if 0 < q < 1:
                X, Y = math.cos(a) * 26 * .82, math.sin(a) * 26
                h = 24 * math.sin(math.pi * q) ** .8
                up = (Y - L.Y) / max(h, 1)
                dx = L.X - X - 3 * np.sin(up * 3 + t * 18 + k) * np.clip(up, 0, 1)
                m = np.exp(-(dx / (3.6 * np.clip(1 - up, .02, 1) ** .8 + .2)) ** 2) * (up > -.12) * np.clip(1 - up, 0, 1) ** .6
                L.cover(m, SOOT + VENOM * .2, .6)
                L.add(heat(m ** 1.3 * 1.4 * (1 - q) ** .5, HEX))
        flare(L, 0, 0, 78, 1.7 * (1 - clamp(t / .11)) ** 2, HEX, UP)
        sparks(L, sp.at(t), HEX, 1.9)
        yield L


# ------------------------------------------------------------------ Lucien: a bead of the rosary
def toll(ts, px=2.0):
    """origin = the head of his staff, the bead leaves at .20; the cross on the staff stays"""
    for t in ts:
        L = HD(84, 84, 42, 42, px)
        u, q = clamp(t / .18), t - .20
        out = 1 - smooth(prog(q, .02, .18))
        rho, th = np.hypot(L.X, L.Y), np.arctan2(L.Y, L.X)
        R_ = 10 + 2 * out3(u) + 7 * out3(clamp(q / .2))
        spin = th + t * 2.4
        thorn = np.exp(-((rho - R_ - 4.0 * np.clip(np.cos(spin * 9), 0, 1) ** 12) / (.75 + .8 * np.clip(np.cos(spin * 9), 0, 1) ** 10)) ** 2)
        m = thorn * (np.mod(th / TAU + .25, 1) < u * 1.02)                    # a thin crown of thorns closes round it
        L.cover(np.clip(L.blur(m, 1.0) * 1.3, 0, 1) * out, PITCH, .6)
        L.add(heat(m * 1.7 * out, GRACE))
        L.add(heat(np.exp(-(rho / 9) ** 2) * (.25 * u + .45 * math.exp(-(q / .05) ** 2)) * out, GRACE))
        flare(L, 0, 0, 62, (.3 * u + 1.2 * math.exp(-(q / .04) ** 2)) * out, GRACE, UP)
        yield L


THREAD = (PITCH, WINE * 1.1, hexc('ffb850') * .5, [(0, WINE * 0), (.5, hexc('d21a30') * .8), (1, hexc('ffb850') * 1.6)])


def _bead(L, i, t, e, g):
    tail(L, t, 84 * g, 2.4, GRACE, PITCH * 1.6, .85 * e, 5, 2, 6)
    coil(L, t, 82 * g, 8, THREAD, e, 6.5)
    if e == 1:
        for k in range(3):                                                    # smaller ones on the thread behind it
            x = -17 - 15 * k
            put(L, 'lucien-bead', 0, x, 3.2 * math.sin(x / 9 - t * 25), .42 - .06 * k, i * .7 + k, 1, 1.0)
        put(L, 'lucien-bead', 0, 2, 0, .92, i * .5, 1, 1.15)
        flare(L, 4, 0, 44, 1.25, GRACE, UP)
    dust(L, i + 3, 76 * g, 11, GRACE, e, 9, 2)


def cross(ts, px=2.0):
    """a cross of light, and the thread breaks"""
    bd = bits(6, 4, 0, 0, (-2.6, .8), (60, 170), (.34, .55), 4)
    sp = Spray(30, 7, (50, 240), (.14, .32), grav=120, flat=1)
    for t in ts:
        L = HD(144, 144, 70, 74, px)
        c = 1 - prog(t, .02, .27)
        g = out3(clamp(t / .06))
        for (x0, y0), (x1, y1), w in (((0, -40), (0, 46), 4.2), ((-26, -14), (26, -14), 3.7)):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 if x0 else -14
            if c > 0:
                blade(L, (mx + (x0 - mx) * g, my + (y0 - my) * g), (mx + (x1 - mx) * g, my + (y1 - my) * g), w * c ** .9 + .3, 1.7 * c, t, GRACE, 3, PITCH)
        z = clamp(t / .26)
        rho, th = np.hypot(L.X, L.Y + 10), np.arctan2(L.Y + 10, L.X)
        k = np.clip(np.cos(th * 11 + .4), 0, 1)
        m = np.exp(-((rho - 8 - 22 * out3(z) - 5.5 * k ** 12) / (.85 + .9 * k ** 10)) ** 2) * (1 - z) ** 1.2
        L.cover(np.clip(L.blur(m, 1.0) * 1.2, 0, 1), PITCH, .55)
        L.add(heat(m * 1.6, GRACE))
        flare(L, 0, -13, 74, 1.7 * (1 - clamp(t / .11)) ** 2, GRACE, UP)
        tumble(L, t, 'lucien-bead', bd, 1.0, 1.1, (.18, .33), 260, 1, 0)
        sparks(L, sp.at(t, 0, -12), GRACE, 1.9)
        yield L


# ------------------------------------------------------------------ Elira: a small star out of the hearth
def kindle(ts, px=2.0):
    """origin = the gem of her staff, the star leaves at .08"""
    sp = Spray(18, 7, (20, 110), (.16, .32), born=(.06, .11), grav=-40, spread=(3, 3))
    for t in ts:
        L = HD(92, 92, 46, 46, px)
        u, q = clamp(t / .075), t - .08
        out = 1 - smooth(prog(q, .02, .18))
        for k in range(6):
            z = clamp((t - .005 * k) / .08)
            if 0 < z < 1:
                a, r = TAU * k / 6 + 2.4 * z, 30 * (1 - z) ** 1.3
                L.add(heat(np.exp(-(((L.X - math.cos(a) * r) ** 2 + (L.Y - math.sin(a) * r) ** 2) / 2.2)) * 2.0 * math.sin(math.pi * z), DAWN))
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / (4 + 5 * u)) ** 2) * (.9 * u + .6 * math.exp(-(q / .05) ** 2)) * out, DAWN))
        put(L, 'elira-star', 0, 0, 0, (.10 + .12 * out3(u)), 0, u * (q < 0), 1.1)
        z = clamp(q / .2)
        if 0 < z < 1:
            hoop(L, 4 + 10 * out3(z), 0, 6 + 18 * out3(z), 4.5 * (1 - z) + 1, 1.4 * (1 - z) ** 1.5, t, DAWN, 3, .6, dark=UMBER * .5)
        flare(L, 0, 0, 52, (.3 * u + 1.4 * math.exp(-(q / .04) ** 2)) * out, DAWN, UP)
        sparks(L, sp.at(t), DAWN, 1.7)
        yield L


def _star(L, i, t, e, g):
    tail(L, t, 82 * g, 3.0, DAWN, UMBER * .9, .9 * e, 4, 4, 8, .45)
    if e == 1:
        put(L, 'elira-star', i % 4 * .1, 0, 0, .27, 0, 1, 1.15)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / 8) ** 2) * .5, DAWN))
        flare(L, 0, 0, 46, 1.1, DAWN, UP)
    r = random.Random(i + 1)
    for _ in range(11):                                                       # it sheds small glowing motes
        x, y, s = r.uniform(-84 * g, 2), r.uniform(-11, 11), r.uniform(.7, 1.7)
        L.add(heat(np.exp(-(((L.X - x) ** 2 + (L.Y - y) ** 2) / s ** 2)) * r.uniform(.6, 1.9) * e, DAWN))


def dawn(ts, px=2.0):
    r = random.Random(8)
    mot = [(r.uniform(-28, 28), r.uniform(-22, 24), r.uniform(30, 90), r.uniform(.8, 1.9), r.uniform(0, .10), r.uniform(.18, .28)) for _ in range(20)]
    sp = Spray(28, 6, (60, 260), (.12, .28), grav=60, flat=1)
    for t in ts:
        L = HD(144, 140, 72, 74, px)
        z = clamp(t / .30)
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 32) ** 2)) * .42 * (1 - z) ** 2)[..., None] * HONEY)
        rho, th = np.hypot(L.X, L.Y), np.arctan2(L.Y, L.X)
        o = out3(clamp(t / .12))
        for k, (R_, w, e) in enumerate(((32, 5.6, 1.1), (20, 4.4, 1.3))):     # two rings of petals of light open, like a sunflower
            a = np.angle(np.exp(1j * 8 * (th + k * TAU / 16 + t * .5))) / 8
            s = rho / (R_ * o + 1)
            half = w * np.clip(np.sin(np.pi * np.clip(s, 0, 1) ** 1.25), 0, 1) ** .8 + .1
            d = np.abs(a) * rho
            pet = np.clip((half - d) * L.k * .5 + .5, 0, 1) * (s < 1) * (s > .18)
            f = (1 - z) ** 1.3
            vein = sample('ridge', a * 1.6 + k * .4, s * .5 - t, 4)
            L.cover(pet * f * (.35 + .65 * s), UMBER * .9 + HONEY * .35, .34)
            L.add(heat((pet * (.10 + .9 * vein ** 1.6) * (1.1 - .6 * s) + np.exp(-((half - d) / .8) ** 2) * (s < 1) * (s > .15) * .75) * e * f, DAWN))
        L.add(heat(np.exp(-(rho / 7) ** 2) * 2.2 * (1 - z) ** 1.5, DAWN))
        flare(L, 0, 0, 82, 1.7 * (1 - clamp(t / .12)) ** 2, DAWN, UP)
        for x, y, v, s, b, lf in mot:
            q = (t - b) / lf
            if 0 < q < 1:
                L.add(heat(np.exp(-(((L.X - x - 3 * math.sin(q * 6 + x)) ** 2 + (L.Y - y + v * (t - b)) ** 2) / s ** 2)) * 2.0 * math.sin(math.pi * q), DAWN))
        sparks(L, sp.at(t), DAWN, 1.8)
        yield L


# ------------------------------------------------------------------ Tang Xun: a throwing knife on the wind
def sleeve(ts, px=2.0):
    """the knife leaves at .02"""
    for t in ts:
        L = HD(116, 92, 40, 46, px)
        z = clamp((t - .005) / .22)
        for s, r in ((-1, 24), (1, 16)):                                      # the wind of the sleeve
            arc(L, -6 + 16 * out3(z), -2 * s, r + 11 * z, s * (-.6 + 1.9 * out3(z)), 1.5, 9, 1.4 * (1 - z) ** 1.1, t, GALE, (BARK, MOSS), 4 + s, .8, s, 1 - z)
        if z > 0:
            hoop(L, 8 + 26 * out3(z), 0, 5 + 15 * out3(z), 4 * (1 - z) + 1, 1.3 * (1 - z) ** 1.5, t, GALE, 3, .32, dark=BARK)
        wind_line(L, -20, 62, 0, 8, t, 1.6 * (1 - z) ** 1.3 * (z > 0))
        flare(L, 6, 0, 52, 1.3 * math.exp(-((t - .03) / .035) ** 2), GALE, UP)
        yield L


def _knife(L, i, t, e, g):
    tail(L, t, 92 * g, 2.0, GALE, BARK * 1.4, .8 * e, 6, 2, 5, .4)
    wind_line(L, -96 * g, 20, 0, 9, t, 1.0 * e)
    mach(L, 24, 0, .30, 76 * g, .75 * e, t, GALE, 5, 3.5, None)
    if e == 1:
        N, A = kunai()
        relit(L, N, A, 2, 0, .165, 0, steel(t, .06, (20, -16)))
        flare(L, 24, 0, 34, 1.1, GALE, UP)
    dust(L, i, 90 * g, 10, GALE, e, 9)


def gust(ts, px=2.0):
    sp = Spray(30, 5, (100, 380), (.10, .26), a=(-.9, .9), grav=120, flat=1)
    lv = bits(5, 6, 0, 0, (-1.2, 1.0), (80, 220), (.55, .85), 3)
    for t in ts:
        L = HD(160, 122, 60, 60, px)
        c = 1 - prog(t, .0, .20)
        g = out3(clamp(t / .05))
        if c > 0:                                                             # through, and the wind closes behind it in two cuts
            blade(L, (-36, 0), (-36 + 92 * g, 0), 3.2 * c ** 1.1 + .3, 1.6 * c, t, GALE, 3, BARK)
        z = clamp((t - .02) / .25)
        for s, a in ((-1, .0), (1, 1.0)):
            if 0 < z < 1:
                arc(L, 2, 0, 30 + 9 * z, s * (-1.5 + 2.8 * out3(z)) + a, 1.9 * (1 - .4 * z), 11, 1.6 * (1 - z) ** 1.1, t, GALE, (BARK, MOSS), 4 + s, .82, s, 1 - z)
        touch(L, t, 0, 0, GALE, .75, .9, 0, 5, BARK)
        tumble(L, t, 'sylvara-leaf', lv, .62, np.array([.75, 1.05, .85], np.float32), (.18, .33), 70, .4, 1.6)
        sparks(L, sp.at(t), GALE, 1.9)
        yield L


# ------------------------------------------------------------------ Lin Xue: a lotus bud on a thread of water
BROOK = (JADE * .55, hexc('86ffd0') * .55, hexc('e9fff4') * .9, SPRING[3])      # her water, lighter: a thin thread of it has to show on grass


def dew(ts, px=2.0):
    """origin = the flower of her staff, the bud leaves at .06"""
    pt = bits(4, 3, 0, 0, (-1.4, 1.0), (40, 110), (.42, .62), 2)
    for t in ts:
        L = HD(96, 92, 42, 50, px)
        u, q = clamp(t / .055), t - .06
        out = 1 - smooth(prog(q, .02, .18))
        k = np.linspace(0, 1, 40)
        for j in range(2):                                                    # water winds up round the flower
            ph = k * 4.2 + j * math.pi + t * 16
            p = np.stack([np.cos(ph) * 17 * (1 - .4 * k), 9 - 18 * k * u + np.sin(ph) * 5], 1)
            silk(L, p, 2.6 * np.sin(np.pi * k) ** .7 * u, t, BROOK, j + 2, .1 + 1.0 * (1 - out), 1.2, 1.1 * out)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / 9) ** 2) * (.3 * u + .35 * math.exp(-(q / .05) ** 2)) * out, POLLEN))
        z = clamp(q / .2)
        if 0 < z < 1:
            hoop(L, 5 + 14 * out3(z), 0, 6 + 17 * out3(z), 4.5 * (1 - z) + 1, 1.3 * (1 - z) ** 1.5, t, LIGHT, 3, .42)
        flare(L, 0, 0, 50, (.2 * u + .8 * math.exp(-(q / .04) ** 2)) * out, LIGHT, UP)
        tumble(L, q, 'linxue-petal', pt, 1.0, .95, (.09, .18), 60)
        yield L


def _bud(L, i, t, e, g):
    tail(L, t, 74 * g, 2.6, LIGHT, SPRING[0] * 1.2, .55 * e, 4, -4, 6, .4)
    coil(L, t, 84 * g, 10, BROOK, e, 6.0, 2, 8, (1.2, 3.2))
    if e == 1:
        put(L, 'linxue-lotus', .34 + .05 * math.sin(i * 1.7), -9, 0, .62, math.pi / 2 + .06 * math.sin(i * 1.3), 1, .92)
        flare(L, 12, 0, 32, .7, LIGHT, UP)
    r = random.Random(i + 9)
    for _ in range(2):
        put(L, 'linxue-petal', r.uniform(0, 1), r.uniform(-74 * g, -24), r.uniform(-11, 11), r.uniform(.34, .5), r.uniform(0, 6), e, .95)


def open_lotus(ts, px=2.0):
    """origin = the middle of the target"""
    pt = bits(9, 7, 0, -2, (-2.9, -.2), (60, 170), (.45, .75), 4)
    sp = Spray(26, 4, (60, 230), (.14, .30), a=(-2.8, -.3), grav=420, flat=1)
    for t in ts:
        L = HD(150, 140, 75, 80, px)
        z = clamp(t / .33)
        al = 1 - smooth(prog(t, .17, .34))
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 30) ** 2)) * .30 * (1 - z) ** 2)[..., None] * hexc('ffb0cc'))
        for q in (0, .05):                                                    # rings run out over water that is not there
            w = clamp((t - q) / .28)
            if 0 < w < 1:
                shock(L, 0, 15, 10 + 34 * out3(w), 7 * (1 - w) + 1, 1.2 * (1 - w) ** 1.4, t, LIGHT, .34, 3)
        splash(L, 0, 13, clamp(t / .30), 34, 6, .9)
        put(L, 'linxue-lotus', clamp(.25 + t / .13), 0, 14, .70 + .22 * out3(clamp(t / .14)), 0, al, .95)
        L.add(heat(np.exp(-((L.X / 11) ** 2 + ((L.Y - 4) / 8) ** 2)) * .8 * al * (1 - z), POLLEN))
        flare(L, 0, 0, 74, 1.5 * (1 - clamp(t / .11)) ** 2, LIGHT, UP)
        tumble(L, t - .06, 'linxue-petal', pt, 1.0, .95, (.16, .28), 150)
        sparks(L, sp.at(t, 0, 10), LIGHT, 1.7)
        yield L


# ------------------------------------------------------------------ Lysa: a spark of the blessing
LEAF = np.array([6.0, 1.25, .5], np.float32)                                # Sylvara's leaf, gilded


def bless(ts, px=2.0):
    """origin = the crystal of her staff, the spark leaves at .015"""
    r = random.Random(4)
    lf = [(TAU * k / 7 + r.uniform(-.2, .2), r.uniform(.60, .76)) for k in range(7)]
    for t in ts:
        L = HD(104, 92, 40, 46, px)
        u, q = clamp(t / .012), t - .015
        out = 1 - smooth(prog(q, .03, .20))
        z = clamp(q / .22)
        for a, s in lf:                                                       # a small wreath flies open
            R_ = 7 + 19 * out3(z)
            put(L, 'sylvara-leaf', 0, 4 + 9 * out3(z) + math.cos(a + t * 3) * R_ * .55, math.sin(a + t * 3) * R_, s, a + t * 3 + math.pi / 2, u * out, LEAF)
        if 0 < z < 1:
            hoop(L, 4 + 18 * out3(z), 0, 6 + 17 * out3(z), 4.5 * (1 - z) + 1, 1.4 * (1 - z) ** 1.5, t, PRAYER, 3, .36, dark=PINE)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / 5.5) ** 2) * 1.1 * u * out ** 2, PRAYER))
        flare(L, 2, 0, 62, 1.5 * math.exp(-((t - .02) / .035) ** 2), PRAYER, UP)
        yield L


VEIL = (hexc('27d98a') * .45, hexc('b6ffd9') * .5, hexc('fffdee') * .9, [(0, FOREST * 0), (.5, hexc('27d98a') * .7), (1, hexc('fff0b8') * 1.3)])


def _spark(L, i, t, e, g):
    tail(L, t, 82 * g, 3.0, PRAYER, PINE * 1.8, .9 * e, 5, 4, 7, .5)
    coil(L, t, 80 * g, 8.5, VEIL, .9 * e, 6.0)
    if e == 1:
        L.add(heat(np.exp(-(np.hypot(L.X / 1.35, L.Y) / 3.8) ** 2) * 1.6, PRAYER))
        for s in (-1, 1):                                                     # two gilded leaves for wings
            put(L, 'sylvara-leaf', 0, -6, s * 6, .80, s * (2.55 + .12 * math.sin(i * 2.1)), 1, LEAF)
        flare(L, 3, 0, 42, 1.0, GILT, UP)
    r = random.Random(i + 2)
    for _ in range(2):
        put(L, 'sylvara-leaf', r.uniform(0, 8), r.uniform(-76 * g, -26), r.uniform(-11, 11), r.uniform(.44, .58), r.uniform(0, 6), e, LEAF)


def laurel(ts, px=2.0):
    r = random.Random(6)
    lv = [(k, TAU * k / 12, r.uniform(.78, .94)) for k in range(12)]
    sp = Spray(30, 5, (60, 250), (.14, .30), grav=70, flat=1)
    for t in ts:
        L = HD(144, 136, 72, 70, px)
        z = clamp(t / .32)
        al = 1 - smooth(prog(t, .17, .33))
        L.add((np.exp(-((L.X / 34) ** 2 + (L.Y / 30) ** 2)) * .40 * (1 - z) ** 2)[..., None] * hexc('27d98a'))
        R_ = 12 + 18 * out3(clamp(t / .12)) + 26 * smooth(prog(t, .16, .34))
        for k, a, s in lv:                                                    # the wreath closes round the blow, then blows apart
            b = a + .9 * out3(z)
            for w in (-.42, .42):
                put(L, 'sylvara-leaf', 8 * smooth(prog(t, .16, .34)) * (k % 3), math.cos(b) * R_, math.sin(b) * R_ * .92, s * (.4 + .6 * out3(clamp(t / .10))), b + math.pi / 2 + w, al, LEAF)
        hoop(L, 0, 0, 6 + 20 * out3(z), 4 * (1 - z) + 1, 1.1 * (1 - z) ** 1.6, t, PRAYER, 4, .95)
        rays(L, 0, 0, 42, .8 * (1 - z) ** 2.6, t, PRAYER, 5, inner=.12)
        flare(L, 0, 0, 74, 1.4 * (1 - clamp(t / .12)) ** 2, GILT, UP)
        sparks(L, sp.at(t), PRAYER, 1.9)
        yield L


# ------------------------------------------------------------------ Fei: one arrow, and the wind that goes with it
def pluck(ts, px=2.0):
    """origin = the arrowhead, it leaves at .02"""
    fd = bits(3, 4, -4, 0, (-1.0, 1.0), (50, 130), (.26, .34), 3)
    for t in ts:
        L = HD(120, 92, 42, 46, px)
        z = clamp((t - .005) / .22)
        for i, x in enumerate((-4, 14)):
            w = clamp((z - .1 * i) / .85)
            if 0 < w < 1:
                hoop(L, x + 17 * out3(w), 0, (11 + 6 * i) * (.4 + .9 * out3(w)), 4.5 * (1 - w) + 1, 1.5 * (1 - w) ** 1.4, t, WIND if i else STRAW, i + 1, dark=BARK)
        for s in (-1, 1):
            arc(L, -8, 0, 25 + 8 * z, s * (.2 + .8 * z), 1.4, 8, 1.1 * (1 - z), t, WIND, (BARK, MOSS), 4 + s, 1.0, s, 1 - .9 * z)
        flare(L, 4, 0, 54, 1.4 * math.exp(-((t - .03) / .035) ** 2), STRAW, UP)
        tumble(L, t, 'fei-down', fd, 1.0, 1.0, (.14, .26), 60, .25, .4)
        yield L


def _arrow(L, i, t, e, g):
    tail(L, t, 82 * g, 2.0, WIND, BARK * 1.4, .75 * e, 4, -22, 6, .4)
    k = np.linspace(0, 1, 44)
    for s in (-1, 1):                                                         # two lines of wind turn round the shaft
        p = np.stack([30 - k * 116 * g, s * np.sin(k * 6.5 - t * 24) * (3 + 7 * k)], 1)
        ok, u, d = L.path(p, 4)
        m = np.exp(-(d / (1.1 * (1 - u) ** .6 + .25)) ** 2) * ok * (1 - u) ** .7 * e
        L.cover(m, np.array([.42, .82, .66], np.float32), .6)
        L.add(heat(m ** 2 * .9, WIND))
    if e == 1:
        put(L, 'fei-arrow', i % 7, 6, 0, .47, 0, 1, 1.05)
        flare(L, 37, 0, 30, .8, STRAW, UP)
    dust(L, i + 3, 90 * g, 10, WIND, e, 9)


def pierce(ts, px=2.0):
    fd = bits(6, 9, 0, 0, (-1.1, 1.1), (70, 210), (.30, .42), 3)
    sp = Spray(32, 7, (90, 360), (.12, .28), a=(-1.0, 1.0), grav=130, flat=1)
    for t in ts:
        L = HD(160, 124, 62, 62, px)
        c = 1 - prog(t, 0, .20)
        g = out3(clamp(t / .055))
        if c > 0:
            blade(L, (-36, 0), (-36 + 90 * g, 0), 3.6 * c ** 1.1 + .3, 1.6 * c, t, WIND, 3, BARK)
        for i in range(2):
            z = clamp((t - .05 * i) / .24)
            if 0 < z < 1:
                hoop(L, 2 + (12 + 14 * i) * out3(z), 0, 7 + (27 - 7 * i) * out3(z), 5.5 * (1 - z) + 1, 1.5 * (1 - z) ** 1.5, t, STRAW if i else WIND, 3 + i, .42, dark=BARK)
        rays(L, 0, 0, 48, 1.1 * (1 - clamp(t / .2)) ** 2, t, WIND, 6, inner=.14)
        flare(L, 0, 0, 78, 1.8 * (1 - clamp(t / .11)) ** 2, STRAW, UP)
        tumble(L, t, 'fei-down', fd, 1.0, 1.0, (.18, .34), 70, .3, .5)
        sparks(L, sp.at(t), WIND, 1.9)
        yield L


# ------------------------------------------------------------------ Nyra: a splinter of her crystal
def gleam(ts, px=2.0):
    """origin = the crystal beside her, the splinter leaves at .10"""
    r = random.Random(2)
    ch = [(TAU * k / 5 + r.uniform(-.3, .3), r.uniform(.12, .20)) for k in range(5)]
    for t in ts:
        L = HD(96, 96, 44, 48, px)
        u, q = clamp(t / .09), t - .10
        out = 1 - smooth(prog(q, .02, .18))
        for k, (a, s) in enumerate(ch):                                       # small splinters gather round it
            z = clamp((t - .008 * k) / .10)
            if 0 < z < 1:
                R_ = 30 * (1 - z) ** 1.2
                b = a + 1.8 * z
                put(L, 'nyra-lone', k, math.cos(b) * R_ * .7, math.sin(b) * R_, s, b + math.pi / 2, math.sin(math.pi * z) ** .5, 1.1)
        L.add(heat(np.exp(-((L.X / 6) ** 2 + (L.Y / 11) ** 2)) * (.6 * u + .9 * math.exp(-(q / .05) ** 2)) * out, ARC))
        z = clamp(q / .2)
        if 0 < z < 1:
            hoop(L, 5 + 16 * out3(z), 0, 7 + 18 * out3(z), 5 * (1 - z) + 1, 1.5 * (1 - z) ** 1.5, t, ARC, 3, .36, dark=VOID)
        flare(L, 2, 0, 58, (.3 * u + 1.5 * math.exp(-(q / .04) ** 2)) * out, ARC, UP)
        yield L


def _splinter(L, i, t, e, g):
    tail(L, t, 92 * g, 2.6, ARC, VOID * 1.6 + PLUM * .35, .7 * e, 3, -6, 8)
    mach(L, 24, 0, .36, 80 * g, .8 * e, t, ARC, 5, 4, None)
    if e == 1:
        put(L, 'nyra-lone', i, 4, 0, .98, math.pi / 2, 1, 1.25)
        for s, x, y in ((.30, -13, -7), (.26, -19, 7)):                        # two chips keep it company
            put(L, 'nyra-lone', i + 3, x, y + math.sin(i * 2 + x), s, math.pi / 2 + .06 * (1 if y < 0 else -1), 1, 1.05)
        flare(L, 25, 0, 34, 1.0, ARC, UP)
    dust(L, i, 88 * g, 11, ARC, e, 10)


def cluster(ts, px=2.0):
    r = random.Random(7)
    sp_ = [(TAU * k / 9 + r.uniform(-.16, .16), r.uniform(.50, .86), k) for k in range(9)]
    fr = bits(9, 5, 0, 0, (-3.1, 3.1), (70, 210), (.14, .24), 6)
    sp = Spray(32, 6, (80, 320), (.12, .28), grav=140, flat=1)
    for t in ts:
        L = HD(150, 138, 74, 70, px)
        z = clamp(t / .30)
        L.add((np.exp(-((L.X / 32) ** 2 + (L.Y / 30) ** 2)) * .42 * (1 - z) ** 2)[..., None] * hexc('9a35ff'))
        o = out3(clamp(t / .055))
        al = 1 - smooth(prog(t, .13, .22))
        for a, s, k in sp_:                                                   # a small geode bursts open
            R_ = 23 * s / .57 * o
            put(L, 'nyra-lone', k, math.cos(a) * R_, math.sin(a) * R_ * .92, s * (.3 + .7 * o), a + math.pi / 2, al, 1.15)
        tumble(L, t - .11, 'nyra-lone', fr, 1.35, 1.15, (.10, .20), 160, 1, 1)
        hoop(L, 0, 0, 7 + 25 * out3(z), 3.5 * (1 - z) + 1, 1.0 * (1 - z) ** 1.6, t, ARC, 4, .9)
        rays(L, 0, 0, 44, .7 * (1 - clamp(t / .14)) ** 2.4, t, ARC, 5, inner=.12)
        flare(L, 0, 0, 72, 1.3 * (1 - clamp(t / .11)) ** 2, ARC, UP)
        sparks(L, sp.at(t), ARC, 1.9)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
FLY = (150, 60, 104, 30)
_fly = lambda f, box=FLY: dict(fn=shot(box, f), ts=list(range(8)), ms=50, sym=True)
_one = lambda f, n: dict(fn=f, ts=S(0, n), ms=25)
JOBS = {
    'sylas-atk-loose': _one(sylas_loose, .25), 'sylas-atk-bolt': _fly(_sylas), 'sylas-atk-shard': _one(sylas_hit, .325),
    'mordrienne-atk-flick': _one(flick, .25), 'mordrienne-atk-ember': _fly(_hex), 'mordrienne-atk-hexed': _one(hexed, .35),
    'lucien-atk-crown': _one(toll, .40), 'lucien-atk-bead': _fly(_bead), 'lucien-atk-cross': _one(cross, .35),
    'elira-atk-kindle': _one(kindle, .275), 'elira-atk-star': _fly(_star), 'elira-atk-dawn': _one(dawn, .35),
    'tangxun-atk-sleeve': _one(sleeve, .25), 'tangxun-atk-knife': _fly(_knife), 'tangxun-atk-gust': _one(gust, .35),
    'linxue-atk-dew': _one(dew, .25), 'linxue-atk-bud': _fly(_bud), 'linxue-atk-bloom': _one(open_lotus, .35),
    'lysa-atk-bless': _one(bless, .25), 'lysa-atk-spark': _fly(_spark), 'lysa-atk-laurel': _one(laurel, .35),
    'fei-atk-pluck': _one(pluck, .275), 'fei-atk-arrow': _fly(_arrow), 'fei-atk-pierce': _one(pierce, .35),
    'nyra-atk-gleam': _one(gleam, .30), 'nyra-atk-splinter': _fly(_splinter), 'nyra-atk-cluster': _one(cluster, .325),
}
