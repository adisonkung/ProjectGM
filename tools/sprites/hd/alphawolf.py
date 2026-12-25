"""Alpha Wolf, F3, the pack leader. Alpha Howl — night gathers behind him while he draws breath and a full moon climbs up behind a row of black
firs; at the howl the moon flares, the firs bow away from him and the sound runs over the field in rings. Every wolf that heard it carries a
mane of moonlight for as long as the order lasts. Charge-Claw — a streak of the same silver leaps at the hero, three hooks of moon glass go
through him one after another and splinter, and the cuts stay open for a moment. The solids are Blender models (b_moon)."""
import math
import random

import numpy as np

import kit
from blend import lay, put
from extra import hoop
from kit import (TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep)
from titan import job

FL = .46
NIGHT, INDIGO, BLUE, SILVER, IVORY, WARM = hexc('060a1c'), hexc('1a2a66'), hexc('5b86ff'), hexc('bcd2ff'), hexc('fbf7e6'), hexc('ffd9a0')
MOON = [(0, BLUE * 0), (.10, INDIGO * .5), (.34, BLUE * .42), (.72, BLUE * .75 + SILVER * .55), (1.2, SILVER * 2.0), (1.9, SILVER * 2.6 + IVORY * 1.8), (3.2, IVORY * 8)]


class HD(kit.HD):
    burn = (.12, .12, .10)


def night(L, x, y, r, k, t, seed=4):
    """a piece of night sky behind him: the moon needs the dark"""
    rho, th = np.hypot(L.X - x, (L.Y - y) * 1.04), np.arctan2(L.Y - y, L.X - x) / TAU
    n = sample('cloud', th * 2 + t * .05, rho / 260 - t * .05, seed)
    m = sstep(1.0, .30, rho / r + (n - .5) * .62)
    L.cover(m * k, NIGHT + INDIGO * (.34 * n + .20 * np.exp(-(rho / (r * .62)) ** 2))[..., None], .93)
    st = random.Random(9)
    it = []
    for _ in range(46):
        a, q = st.uniform(0, TAU), r * math.sqrt(st.random()) * .92
        sx, sy = x + math.cos(a) * q, y + math.sin(a) * q
        if q > 66:
            it.append((sx, sy, sx + .1, sy, st.uniform(.5, 1.1), k * (.35 + .5 * abs(math.sin(t * st.uniform(2, 5) + a * 7)))))
    sparks(L, it, MOON, 1.2)


# ------------------------------------------------------------------ what Blender models (b_moon)
FIRBOX = (460, 210, 230, 180)
FIRS = ((-206, -26, 118, 1), (-168, -40, 156, 2), (-138, -18, 108, 3), (-104, -34, 128, 4), (-78, -14, 78, 5), (-50, -26, 62, 6), (-22, -18, 36, 7), (18, -24, 34, 8), (52, -20, 58, 9), (82, -30, 88, 10), (108, -14, 116, 11),
        (142, -38, 160, 12), (174, -20, 112, 13), (208, -30, 130, 14))
BOWS = [-.36 + 1.36 * i / 11 for i in range(12)]                              # how far they lean away from him
CLAWBOX = (150, 150, 75, 120)
HOOKS = .26
MANEBOX = (190, 150, 105, 122)
T0 = 1.2                                                                       # the mantle repeats after this
CUTS = ((-17, 0, 0.0), (0, 0, .035), (17, 0, .07))
_r = random.Random(11)
LOCKS = [((lambda q: (-34 + 52 * q + _r.uniform(-3, 3), -33 - 22 * q + _r.uniform(-2, 5), _r.uniform(34, 60) * (.75 + .5 * q), math.pi + _r.uniform(.28, .86), _r.random(), _r.choice((1, 1, 2)), _r.uniform(2.2, 4.4), _r.uniform(-1, 1)))((i + _r.random()) / 44)) for i in range(44)]


def lock(q, ph):
    """one lock of the mane at the phase ph of its loop: canvas points, radii"""
    x, y, ln, a, p, f, w, _ = q
    k = np.linspace(0, 1, 46)
    an = a + (.10 + .55 * k) * np.sin(TAU * (k * .8 - ph * f + p)) - .55 * k
    X, Y = x + np.cumsum(np.cos(an)) * ln / 46, y + np.cumsum(np.sin(an)) * ln / 46
    return np.stack([X, Y], 1), w * np.clip(k / .10, .35, 1) * (1 - k) ** .75 * (1 + .25 * np.sin(k * 7 - TAU * ph * f + p * 9)) + .04


def cut_path(i, n=60):
    """a hook falls in from above and pulls back at the end"""
    k = np.linspace(0, 1, n)
    return np.stack([CUTS[i][0] + 34 - 58 * k + 30 * k ** 2.6, -94 + 96 * k ** .92 + 3 * i], 1)


def hook(i, t):
    """which part of its way the hook fills: tail, point, is it there"""
    q = t - CUTS[i][2]
    p = 1.12 * out3(clamp((q + .012) / .115))
    return max(0, p - .80), min(1, p), p > .3 and q < .16


# ------------------------------------------------------------------ Alpha Howl
MX, MY, MR = 4, -112, 68
JX, JY = 33, -57                                                              # his jaws while he howls


def splinters(L, items, gain=1.0):
    """[(x, y, size, kind, pose 0..1, turn, alpha)]: moon glass in the air"""
    for x, y, s, k, p, a, al in items:
        put(L, 'alpha-splinters', (k % 4) * 12 + int(p * 12) % 12, x, y, s, a, al, gain)


def sky(B, t, k, rise, e, t0=0.0, bow=0.0, stand=1.0, swell=1.0):
    """night, the moon in it and the black firs before it. rise 0..1 how high the moon is, stand 0..1 how far the firs are out of the mist"""
    night(B, MX, MY + 14, 178 * swell, k, t + t0)
    y = MY + 150 * (1 - rise)
    rho = np.hypot(B.X - MX, B.Y - y) - MR
    for j, (w, g) in enumerate(((9, 1.0), (30, .50), (74, .24))):
        B.add(heat(np.exp(-np.maximum(rho, 0) / w) * sstep(-3, 1, rho) * g * e * clamp(k * 2), MOON))
    put(B, 'alpha-moon', 0, MX, y, MR / 60 * (1 + .03 * (swell - 1)), 0, clamp(k * 1.6), .80 + .42 * e)
    B.add(heat(np.exp(-(rho / 1.7) ** 2) * .55 * e * clamp(k * 2 - .4), MOON))
    halo = np.exp(-((rho - 46 - 5 * math.sin(t * 1.3)) / 2.2) ** 2) * (.4 + .6 * sample('cloud', np.arctan2(B.Y - y, B.X - MX) / TAU * 2, np.float32(.3), 4))       # ice in the air draws a ring round it
    B.add(heat(halo * .32 * e * k, MOON))
    for i, (yy, w, sp) in enumerate(((-166, 8, -.05), (-104, 7, .07))):      # clouds draw across it
        n = sample('cloud', B.X / 230 + (t + t0) * sp + i * .3, (B.Y - yy) / 90, 9 + i)
        m = np.exp(-((B.Y - yy - 14 * (n - .5)) / w) ** 2) * sstep(.40, .80, n) * np.exp(-(B.X / 150) ** 2) * k
        B.cover(m, INDIGO * .55 + SILVER * (.16 + .3 * n)[..., None], .72)
    foot = np.clip((-1 - B.Y) / 5, 0, 1)
    lay(B, 'alpha-firs', bow, clamp(k * 1.5), .85 + .35 * e, dy=(1 - stand) * 96, mask=foot)
    n = sample('cloud', B.X / 200 - (t + t0) * .10, B.Y / 70, 6)              # mist round their feet
    q = .8 * sample('cloud', B.X / 90 + (t + t0) * .06, B.Y / 60, 8)
    m = np.exp(-((B.Y + 9 - 20 * (n - .5)) / 15) ** 2) * sstep(1.10, .72, np.abs(B.X) / 232 + .22 * q) * sstep(.10, .55, n + .10) * k
    B.cover(m, INDIGO * .45 + SILVER * (.08 + .34 * n)[..., None], .88)


def ground_light(B, k, t, r=140):
    g = sample('cloud', B.X / 180 - t * .12, B.Y / 60, 6)
    B.add(heat(np.exp(-((B.X / r) ** 2 + (B.Y / (r * FL)) ** 2)) * (.24 + .42 * g) * k, MOON))


def gather(ts, px=1.25):
    """origin = his feet, 2 s: the moon climbs behind the firs; wind, breath and light run to him"""
    r = random.Random(5)
    lf = [(r.uniform(150, 215) * r.choice((-1, 1)), r.uniform(-36, 34), r.uniform(0, 1.6), r.uniform(.45, .75), r.uniform(-26, 6), r.uniform(.4, 1.2)) for _ in range(110)]
    up = [(r.uniform(-120, 120), r.uniform(-22, 26), r.uniform(0, 1.5), r.uniform(.7, 1.3), r.uniform(60, 150), r.uniform(.5, 1.5)) for _ in range(60)]
    sh = [(r.uniform(-150, 150), r.uniform(-26, 30), r.uniform(.3, 1.3), r.uniform(.7, 1.0), r.uniform(.35, .75), r.randrange(4), r.random(), r.uniform(0, 6), r.uniform(30, 110)) for _ in range(20)]
    for t in ts:
        B, L = HD(480, 340, 240, 268, px), HD(480, 340, 240, 268, px)
        k = smooth(clamp(t / .75))
        ris = out3(clamp((t - .15) / 1.45))
        sky(B, t, k, ris, .40 + .60 * smooth(prog(t, .8, 1.95)), 0, -.30 * smooth(prog(t, .7, 1.9)) + .05 * math.sin(t * 3), out3(clamp((t - .05) / .9)))
        ground_light(B, k, t)
        it = []
        for x0, y0, b, l, bend, w in lf:
            z = (t - b) / l
            if 0 < z < 1:
                q = lambda u: (x0 * (1 - u) ** .85, y0 * (1 - u) + bend * math.sin(math.pi * u) - 30 * u)
                it.append((*q(max(0, z - .10)), *q(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it[::2], MOON, 1.0)
        sparks(B, it[1::2], MOON, 1.1)
        it = []
        for x0, y0, b, l, v, w in up:
            z = (t - b) / l
            if 0 < z < 1:
                yy = y0 - v * z * l
                it.append((x0 + 5 * math.sin(z * 7 + x0), yy, x0 + 5 * math.sin(z * 7.2 + x0), yy - 2.4, w, math.sin(math.pi * z)))
        sparks(L, it, MOON, 1.2)
        for x0, y0, b, l, s, kd, po, a, hh in sh:                             # splinters of ice lift off the grass
            z = (t - b) / l
            if 0 < z < 1.6:
                z = min(z, 1)
                splinters(L if y0 > 4 else B, [(x0 * (1 - .25 * z), y0 - hh * z ** 1.3, s * clamp((t - b) * 5), kd, po + t * .5, a + t * .6, clamp((t - b) * 5))])
        yield B, L


def howl(ts, px=1.25):
    """the howl. Origin = his feet, 1.5 s: the moon flares, the firs bow away from him, the sound goes out in rings from his jaws and over the grass"""
    sp = Spray(150, 4, (60, 420), (.35, .95), size=(.3, 1.3), born=(0, .25), grav=-30, flat=.9)
    r = random.Random(7)
    sh = [(r.uniform(-math.pi, .15), r.uniform(120, 420), r.uniform(.45, 1.05), r.randrange(4), r.random(), r.uniform(0, 6), r.uniform(-5, 5), r.uniform(0, .10), r.uniform(-70, 70)) for _ in range(46)]
    fr = [(r.uniform(-215, 215), r.uniform(-130, -10), r.uniform(.05, .3), r.uniform(.5, .95), r.uniform(60, 190), r.uniform(-40, 30), r.uniform(.5, 1.5)) for _ in range(150)]
    for t in ts:
        B, L = HD(620, 390, 270, 300, px), HD(620, 390, 270, 300, px)
        end = 1 - smooth(prog(t, .85, 1.45))
        hit = math.exp(-t * 4.5)
        bow = out3(clamp(t / .16)) * math.exp(-t * 1.5) * (.62 + .38 * math.cos(t * 9)) - .25 * math.exp(-t * 14)
        sky(B, t, end, 1.0 - .02 * hit, (1.0 + .75 * hit) * (.3 + .7 * end), 2, max(-.36, min(1, bow)), 1 - .6 * smooth(prog(t, .95, 1.5)), 1 + .10 * out3(clamp(t / .3)))
        # shafts of moonlight open like a fan and turn slowly
        th, rho = np.arctan2(B.Y - MY, B.X - MX) / TAU, np.hypot(B.X - MX, B.Y - MY)
        n = sample('ridge', th * 4 + t * .03, np.float32(.37), 5) * sample('cloud', th * 7 - t * .05, np.float32(.6), 6)
        fan = sstep(MR - 2, MR + 14, rho) * np.exp(-np.maximum(rho - MR, 0) / (60 + 120 * out3(clamp(t / .3)))) * sstep(.16, .55, n) * np.clip((6 - B.Y) / 40, 0, 1)
        B.add(heat(fan * (.35 + 1.0 * hit) * end, MOON))
        ground_light(B, (.9 + .8 * hit) * end, t + 2, 175)
        for i in range(4):                                                   # the call itself
            z = clamp((t - .02 - .15 * i) / .62)
            if 0 < z < 1:
                hoop(L if i % 2 == 0 else B, JX + 14 + 150 * out3(z), JY - 14 - 66 * out3(z), 7 + 78 * out3(z), 9 * (1 - z) + 2.5, 1.35 * (1 - z) ** 1.2, t, MOON, 3 + i, .44, math.radians(-24), INDIGO * .5)
        for i in range(3):
            z = clamp((t - .02 - .16 * i) / .60)
            if 0 < z < 1:
                shock(B, 0, 0, 26 + 235 * out3(z), 26 * (1 - z) + 4, 1.5 * (1 - z) ** 1.1, t, MOON, FL, 5 + i)
        it = []
        for x0, y0, b, l, vx, vy, w in fr:                                    # the frost is blown off the boughs
            z = (t - b) / l
            if 0 < z < 1:
                s = 1 if x0 > 0 else -1
                xx, yy = x0 + s * vx * z * l, y0 + vy * z * l + 14 * math.sin(z * 6 + x0)
                it.append((xx - s * 5, yy + 1, xx, yy, w, math.sin(math.pi * z) * .9))
        sparks(B, it, MOON, 1.1)
        for a, v, s, kd, po, tu, sp_, b, x0 in sh:
            q = t - b
            if q > 0:
                d = v * (1 - math.exp(-2.4 * q)) / 2.4
                splinters(B if kd % 2 else L, [(x0 * .5 + math.cos(a) * d, -24 + math.sin(a) * d * .85 + 60 * q * q, s, kd, po + sp_ * q * .4, tu + sp_ * q, clamp(q * 20) * (1 - smooth(prog(q, .55, 1.15))))])
        sparks(L, sp.at(t, 0, -40), MOON, 1.6)
        flare(L, JX + 6, JY - 4, 120, 1.4 * hit, MOON, (0, math.pi / 2))
        yield B, L


def mantle(on, off):
    """a mane of moonlight that streams off a wolf's back while the order holds. Origin = its feet"""
    def fn(ts, px=1.5):
        r = random.Random(2)
        mo = [(r.uniform(-52, 26), r.random(), r.uniform(28, 62), r.uniform(.5, 1.4), r.randrange(1, 3)) for _ in range(24)]
        for t in ts:
            B, L = HD(190, 150, 105, 122, px), HD(190, 150, 105, 122, px)
            e = smooth(clamp(t / .30)) if on else 1 - smooth(clamp(t / .45)) if off else 1.0
            ph = t / T0
            # a breath of night behind it, so that it shows on bright grass
            u, v = B.X + 14 + .5 * (B.Y + 50), (B.Y + 60) / 30
            c = sample('cloud', u / 140 + ph, B.Y / 110, 7)
            B.cover(np.exp(-(u / 40) ** 2 - v ** 2) * sstep(.25, .65, c + .15) * e, NIGHT * 2 + INDIGO * .5, .55)
            n = sample('fine', B.X / 70, B.Y / 70, 5)
            m = sstep(1 - e - .15, 1 - e + .12, n * .7 + .35 * np.clip((B.X + 60) / 90, 0, 1)) if e < 1 else np.ones_like(B.X)
            lay(B, 'alpha-mane', (ph % 1 - .008) * T0, 1.0, (1.0 + (1.6 * math.exp(-t * 6) if on else 0)) * (.6 + .4 * e), mask=m)
            rho = np.hypot(B.X, B.Y / FL)
            th = np.arctan2(B.Y / FL, B.X) / TAU
            z = sample('ridge', th * 3 + ph, rho / 190, 4)
            B.add(heat((np.exp(-((rho - 31) / 3.0) ** 2) * (.30 + 1.1 * z) + np.exp(-(rho / 40) ** 2) * .20) * e * .8, MOON))
            it = []
            for x, b, h, w, mm in mo:
                q = (b + ph * mm) % 1
                xx, yy = x - 30 * q ** 1.4, -22 - h * q
                it.append((xx + 4 * math.sin(q * 7 + x), yy, xx + 4 * math.sin(q * 7.3 + x) - .8, yy - 2.0, w, math.sin(math.pi * q) * e))
            sparks(L, it, MOON, 1.3)
            if on:
                z = clamp(t / .4)
                shock(B, 0, 0, 10 + 42 * out3(z), 9 * (1 - z) + 2, 1.4 * (1 - z), t, MOON, FL, 6)
            yield B, L
    return fn


# ------------------------------------------------------------------ Charge-Claw


def claw(ts, px=2.0):
    """origin = the hero's feet, 0.75 s: the leap arrives, three hooks come down through him"""
    sp = Spray(80, 3, (90, 420), (.16, .5), a=(-.9, 1.4), size=(.3, 1.1), born=(0, .08), grav=240, flat=.9)
    r = random.Random(4)
    gl = [(r.uniform(-2.7, .4), r.uniform(60, 260), r.uniform(.35, .80), r.randrange(4), r.random(), r.uniform(0, 6), r.uniform(-6, 6), i % 3) for i in range(24)]
    fur = [(r.uniform(-34, 30), r.uniform(-74, -8), r.uniform(.03, .12), r.uniform(.3, .55), r.uniform(20, 120), r.uniform(-50, 40), r.uniform(.6, 1.6)) for _ in range(34)]
    for t in ts:
        L = HD(320, 190, 215, 125, px)
        hit = math.exp(-t * 9)
        e = 1 - smooth(prog(t, .05, .30))
        if e > .01:                                                         # the way he came
            for i, (y, w, sd) in enumerate(((-34, 15, 3), (-52, 7, 5), (-18, 8, 7))):
                x0 = -196 + 150 * smooth(prog(t, .04, .30))
                u = np.clip((L.X - x0) / (24 - x0), 0, 1)
                n = sample('ridge', L.X / 330 - t * 2.2, (L.Y - y) / 34, sd)
                v = (L.Y - y + 9 * np.sin(u * 3 + i)) / (w * (.25 + .75 * u) + .1)
                L.cover(np.exp(-v ** 2) * u * sstep(30, 0, L.X) * e, NIGHT * 2 + INDIGO * .6, .45)
                L.add(heat(np.exp(-v ** 2) * u ** 1.3 * (.25 + 2.0 * n ** 1.6) * e * sstep(30, 8, L.X), MOON))
        for i, (dx, dy, b) in enumerate(CUTS):
            q = t - b
            if q <= 0:
                continue
            u = clamp(q / .055)
            wide = (1 - prog(q, .12, .62)) ** .8
            k = np.linspace(0, 1, 60)
            pts = cut_path(i)
            m = max(3, int(60 * out3(u)))
            ww = (6.6 - .6 * abs(i - 1)) * np.sin(math.pi * np.clip(k * .96 + .04, 0, 1)) ** .8 * wide
            ok, s, d = L.path(pts[:m], 17)
            if not ok.any():
                continue
            pw = np.interp(s * (m - 1) / 59, k, ww).astype(np.float32) + 1e-3
            fr = 1.6 * (sample('fine', s * .5 + i * .3, d / 60, 5 + i) - .5)
            v = (d + fr) / pw
            L.cover(np.clip((pw * 1.05 - np.abs(d + fr)) * L.k * .7 + .5, 0, 1) * ok * min(1, wide * 2), NIGHT * .6, .93)         # the cut is dark inside
            side = np.exp(-((d + fr + pw * .82) / (pw * .30 + .35)) ** 2) * 1.6 + np.exp(-((d + fr - pw * .9) / .8) ** 2) * .7
            lit = .35 + .65 * smooth(prog(q, .10, .20))                      # as long as the hook fills it, the hook is what shines
            L.add(heat(side * ok * wide * (1.0 + 1.1 * math.exp(-q * 10)) * lit, MOON))
            L.add(heat(np.exp(-np.maximum(np.abs(d) - pw, 0) / 3.6) * ok * .30 * wide * lit, MOON))
        if t < HOOKS:
            lay(L, 'alpha-hooks', t, 1 - smooth(prog(t, .17, HOOKS)), 1.15)
        for a, v, s, kd, po, tu, sq, i in gl:                                 # they splinter when they are through
            q = t - .13 - CUTS[i][2]
            if q > 0:
                p = cut_path(i)[int(40 + 19 * po)]
                splinters(L, [(p[0] + math.cos(a) * v * q, p[1] + math.sin(a) * v * q + 300 * q * q, s, kd, po + sq * q * .5, tu + sq * q, 1 - smooth(prog(q, .26, .50)))], 1.1)
        rays(L, 4, -40, 80, .30 * hit, t, MOON, 5, .9)
        flare(L, 4, -42, 96, .55 * hit, MOON, (-.95, -.95 + math.pi / 2))
        it = []
        for x0, y0, b, l, vx, vy, w in fur:
            z = (t - b) / l
            if 0 < z < 1:
                xx, yy = x0 + vx * z * l, y0 + vy * z * l + 60 * (z * l) ** 2
                it.append((xx - 6, yy + 1.5, xx, yy, w, (1 - z) * .9))
        sparks(L, it, MOON, 1.0)
        sparks(L, sp.at(t, 6, -44), MOON)
        yield L


JOBS = {
    'alpha-howl-gather': job(gather, 2.0, 20),
    'alpha-howl-call': job(howl, 1.5, 24),
    'alpha-mantle-on': job(mantle(True, False), .4, 24),
    'alpha-mantle': job(mantle(False, False), T0, 20),
    'alpha-mantle-off': job(mantle(False, True), .45, 24),
    'alpha-claw': job(claw, .75, 30, split=False),
}
