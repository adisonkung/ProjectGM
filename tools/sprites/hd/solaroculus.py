"""Solar Oculus, the eye of the eclipse: gold, ivory and red enamel, and the only light it knows is the sun's.
Solar Seals — a sundial of gold unfolds on every marked cell; its hand of light runs once round while the cast lasts, then the noon falls
through it. Ring Sweep — a rod of sunlight with golden hoops riding on it, and a furrow of fire down the lane it has cut. Eclipse
Judgement — a blazing sun stands up behind the eye and the moon slides over it (what is left of the crescent is the time left to break
it); at totality the corona opens, and three times noon breaks over everybody."""
import math
import random

import numpy as np

import kit
import titan as T
from kit import (TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex)
from extra import hoop
from sketch import screen, solids
from titan import job

FL = .46
GOLD, AMBER, EMBER, UMBER, STRAW, WHITE = hexc('ffc145'), hexc('f08a1c'), hexc('c8341a'), hexc('2e0c04'), hexc('ffedb8'), hexc('fffdf6')
SUN = [(0, GOLD * 0), (.10, UMBER * .9), (.32, EMBER * .45 + AMBER * .15), (.70, AMBER * .95), (1.2, GOLD * 2.2), (1.9, GOLD * 2.5 + STRAW * 2.0), (3.2, WHITE * 8)]
PEARL = [(0, STRAW * 0), (.12, hexc('3a3148') * .5), (.40, hexc('c9b8d8') * .45), (.9, hexc('fff1dc') * 1.0), (1.6, STRAW * 2.2), (3.0, WHITE * 7)]
NIGHT = hexc('0a0714')
BRASS, LAPIS, ENAMEL = hexc('c07f1c') * .62, hexc('1b2350') * .55, hexc('8e1a14') * .50
DUST = hexc('a99a84') * .50


class HD(kit.HD):
    burn = (.16, .13, .08)


def clamp01(v):
    return np.clip(v, 0, 1)


# ------------------------------------------------------------------ the dial
DR, H12 = 70, 12


def dial(L, k, hand, e, t, seed=1, gone=0.0, alpha=1.0, hot=0.0):
    """a sundial lying in the board's perspective: k = how far it has unfolded; hand 0..1 = how much of the hour ring is alight"""
    if k <= .02:
        return
    R = DR * k
    f = []
    P = lambda r, a, z: (r * math.cos(a), r * math.sin(a) * SQ, z)
    n = 36
    A = [TAU * i / n for i in range(n + 1)]
    for a0, a1 in zip(A, A[1:]):                                              # rim, foot, a groove, the plate
        f.append(([P(R, a0, 0), P(R, a1, 0), P(R, a1, 6), P(R, a0, 6)], BRASS * .8, None))
        f.append(([P(R, a0, 6), P(R, a1, 6), P(R * .93, a1, 8), P(R * .93, a0, 8)], BRASS * 1.4, GOLD * .3 * hot))
        f.append(([P(R * .93, a0, 8), P(R * .93, a1, 8), P(R * .89, a1, 6), P(R * .89, a0, 6)], BRASS * .7, None))
    for i in range(H12):                                                      # twelve hours: blue and red enamel
        a0, a1 = TAU * i / H12, TAU * (i + 1) / H12
        q = [P(R * .88, a0 + (a1 - a0) * j / 4, 6) for j in range(5)] + [P(R * .56, a1 - (a1 - a0) * j / 4, 6) for j in range(5)]
        on = clamp((hand * H12 - ((i + .5) % H12)) * 2) if hand < 1 else 1
        f.append((q, (LAPIS if i % 2 else ENAMEL) * 1.25, (GOLD * .34 + AMBER * .30) * on * e))
        f.append(([P(R * .54, a0 + (a1 - a0) * j / 4, 7) for j in range(5)] + [P(R * .20, a1 - (a1 - a0) * j / 4, 7) for j in range(5)], BRASS * (1.15 if i % 2 else .95), None))
    for i in range(4):                                                        # rays that stand out over the rim
        a = TAU * i / 4 + TAU / 8
        f.append(([P(R * 1.02, a - .13, 5), P(R * 1.24, a, 4), P(R * 1.02, a + .13, 5)], BRASS * 1.5, GOLD * .2 * hot))
    mask = (lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 70, Y / 70, 4 + seed))) if gone > 0 else None
    kw = dict(key=(-.6, -.5, .62), kcol=(1.9, 1.75, 1.45), amb=(.36, .36, .50), rim=(3.0, 2.5, 1.5), alpha=alpha, mask=mask, seed=3 + seed, grain=.22)
    solids(L, f, **kw)
    h = 44 * k                                                                # the gnomon: a blade of gold with a window in it
    G = [([(-R * .34, 1.6, 7), (R * .30, 1.6, 7), (-R * .30, 1.0, 7 + h)][::-1], BRASS * 1.1, None), ([(-R * .34, -1.6, 7), (R * .30, -1.6, 7), (-R * .30, -1.0, 7 + h)], BRASS * 1.6, GOLD * .35 * hot),
         ([(-R * .27, -1.8, 12), (R * .08, -1.8, 12), (-R * .25, -1.8, 7 + h * .62)], ENAMEL * .7, AMBER * .7 * e), ([(R * .30, -1.6, 7), (R * .30, 1.6, 7), (-R * .30, 1.0, 7 + h), (-R * .30, -1.0, 7 + h)], BRASS * 2.0, None)]
    return G, kw


SQ = 1.0                                                                      # depth is squeezed by the view already (screen(): .34); a dial tips a little towards the viewer
TIP = 1.32


def hand_light(B, hand, e, k, t):
    """the light that has run round the hours, its leading edge a needle"""
    x, y = B.X, B.Y / (.34 * TIP)
    rho, th = np.hypot(x, y) / (DR * k + 1e-3), np.mod(np.arctan2(-y, x), TAU) / TAU
    d = np.mod(hand - th, 1)
    on = (d < hand) if hand < 1 else np.ones_like(d, bool)
    ring = np.exp(-((rho - .72) / .11) ** 2)
    n = sample('ridge', th * 3 + t * .1, rho * .5, 5)
    B.add(heat(ring * on * (.10 + .30 * n) * e, SUN))
    if hand < 1:
        B.add(heat(np.exp(-d * TAU * rho * 9) * (rho < .90) * (rho > .14) * 1.5 * e, SUN))


class tipped:
    """draws the dial tipped towards the viewer: the board shows more of its face"""

    def __enter__(self):
        import sketch
        self.s = sketch
        self.old = sketch.SINE, sketch.COSE
        sketch.SINE, sketch.COSE = .34 * TIP, .89
        return self

    def __exit__(self, *_):
        self.s.SINE, self.s.COSE = self.old


def seal(ts, px=1.5):
    """origin = the marked cell, 1.9 s: the dial unfolds, the hand of light runs once round"""
    r = random.Random(3)
    mo = [(r.uniform(0, TAU), r.uniform(20, 62), r.random(), r.uniform(50, 150), r.uniform(.4, 1.2), r.uniform(.6, 1.3)) for _ in range(40)]
    for t in ts:
        B, L = HD(230, 330, 115, 260, px), HD(230, 330, 115, 260, px)
        k = out3(clamp(t / .32)) * (1 + .06 * math.exp(-t * 6) * math.sin(t * 30))
        hand = clamp((t - .18) / 1.60)
        q = smooth(prog(t, 1.2, 1.9))
        sh = np.exp(-((B.X / (DR * 1.25)) ** 4 + (B.Y / (DR * .52)) ** 4))
        B.cover(sh * k, NIGHT * .4, .55)
        rho = np.hypot(B.X / (DR * 1.30), B.Y / (DR * .60))
        B.add(heat(np.exp(-((rho - 1) * 30) ** 2 / 3.0) * (.5 + .5 * q) * k, SUN))
        with tipped():
            G, kw = dial(B, k, hand, .5 + .9 * q, t, 1, 0, 1, math.exp(-t * 4) + q) or (None, None)
            hand_light(B, hand, 1.0 + .5 * q, k, t)
            if G:
                solids(B, G, **kw)
        if t < .5:
            shock(B, 0, 0, 20 + 70 * out3(t / .5), 12 * (1 - t / .5) + 2, 1.1 * (1 - t / .5), t, SUN, FL, 3)
        beam = np.exp(-(L.X / (1.2 + 9 * q)) ** 2) * sstep(4, -8, L.Y) * sstep(-250, -120, L.Y)     # a thread of light from above, wider and wider
        n = sample('ridge', L.X / 50, L.Y / 420 - t * .9, 8)
        L.add(heat(beam * (.12 + .55 * q) * (.5 + n) * k, SUN))
        it = []
        for a, rr, ph, hh, w, sp in mo:
            u = (t * sp + ph) % 1
            it.append((rr * math.cos(a), rr * .45 * math.sin(a) - hh * u, rr * math.cos(a), rr * .45 * math.sin(a) - hh * u - 3.5, w, math.sin(math.pi * u) * k * (.3 + .7 * q)))
        sparks(L, it, SUN, 1.1)
        yield B, L


def loop_(L, x0, x1, h, w, e, t, seed):
    """a prominence: an arch of fire that stands on two feet"""
    k = np.linspace(0, 1, 40)
    a = np.pi * k
    p = np.stack([(x0 + x1) / 2 - (x1 - x0) / 2 * np.cos(a), -h * np.sin(a) ** .8 + 2], 1)
    ok, u, d = L.path(p, w * 3 + 4)
    n = sample('ridge', u * .8 - t * 2.2 + seed * .3, d / 46 + seed * .2, seed)
    c = sample('cloud', u * .6 - t * 1.6, d / 60 + .3 * seed, seed + 2)
    ww = w * (.7 + .8 * c)
    q = np.abs(d) / ww
    L.cover(np.exp(-(q * 1.1) ** 2) * ok * min(1, e), UMBER * .5, .55)
    L.add(heat(ok * (np.exp(-(q * 1.6) ** 2) * (.25 + 1.7 * n ** 1.5) + np.exp(-(np.abs(d) / (w * .16 + .4)) ** 1.4) * 1.0) * e, SUN))


def noon(ts, px=1.5):
    """origin = the marked cell, 1.1 s: noon falls through the dial, fire loops stand up out of it"""
    sp = Spray(150, 5, (90, 460), (.2, .7), a=(-math.pi, 0), size=(.25, 1.0), born=(0, .12), grav=180, spread=(40, 10))
    db = Debris(20, 7, (90, 300), (1.6, 5), a=(-math.pi * .95, -math.pi * .05), spread=60, grav=440)
    ds = T.Dust(16, 9, 56, 60, (9, 19), (.4, .8), .5, 20)
    r = random.Random(6)
    lp = [(r.uniform(-62, -20), r.uniform(16, 66), r.uniform(56, 128), r.uniform(5, 9), r.uniform(0, .12), r.uniform(.45, .7), r.randrange(9)) for _ in range(6)]
    for t in ts:
        B, L = HD(330, 460, 165, 370, px), HD(330, 460, 165, 370, px)
        hit = math.exp(-t * 6)
        gone = smooth(prog(t, .60, 1.0))
        body = smooth(clamp(t / .05)) * (1 - smooth(prog(t, .26, .55)))
        sh = np.exp(-((B.X / (DR * 1.25)) ** 4 + (B.Y / (DR * .52)) ** 4))
        B.cover(sh * (1 - gone), NIGHT * .4, .55)
        cracks(B, 0, 0, 104, clamp(t / .08), (1.2 * hit + .2) * (1 - gone), SUN, 5, 9, FL, dark=1 - gone, width=2.8)
        with tipped():
            G, kw = dial(B, 1.0, 1.0, 1.0 + 1.6 * hit, t, 1, gone, 1, 1.2 * hit + .2)
            hand_light(B, 1.0, (1.0 + 1.8 * hit) * (1 - gone), 1, t)
            solids(B, G, **kw)
        for i in range(2):
            z = clamp((t - .06 * i) / .45)
            if 0 < z < 1:
                shock(B, 0, 0, 40 + 100 * out3(z), 20 * (1 - z) + 2, 1.6 * (1 - z), t, SUN, FL, 4 + i)
        for A, w0, g in ((B, 34, .85), (L, 9, .8)):                           # the shaft: wide behind, a thin core in front of who stands in it
            w = w0 * body + .1
            v = A.X / w
            foot = sstep(8, -6, A.Y + (A.X / 50) ** 2 * 4)
            n = sample('ridge', A.X / 90, A.Y / 620 - t * 2.6, 6)
            n2 = sample('ridge', A.X / 44 + .4, A.Y / 380 - t * 3.6, 7)
            up = sstep(-360, -240, A.Y)
            A.add(heat(np.exp(-np.abs(v) ** 2.6) * foot * up * (.30 + 1.2 * n ** 1.5 + .8 * n2 ** 2 + 1.1 * np.exp(-(v * 3) ** 2)) * g * body * 1.3, SUN))
            if A is B:
                A.add(heat((np.exp(-((np.abs(v) - 1.0) * w / 1.6) ** 2)) * foot * up * body * .9, SUN))
        for x0, x1, h, w, b, l, sd in lp:
            z = (t - b) / l
            if 0 < z < 1:
                loop_(B if sd % 2 else L, x0, x1, h * out3(min(1, z * 1.6)), w * (1 - .6 * z), 1.3 * math.sin(math.pi * min(1, z * 1.05)) ** .6 * (1 - z) ** .5, t, sd)
        rays(L, 0, -6, 120, 1.2 * hit, t, SUN, 4, .8)
        T.puffs(L, ds.at(t - .02, 0, 4, True, .5), DUST)
        T.puffs(B, ds.at(t - .02, 0, 0, False, .5), DUST)
        kit.rocks(L, db.at(t, 0, 0, 12, (.6, .95), glow=.3 * hit), .7, GOLD, (0, 0, 30), albedo=(.24, .22, .24))
        sparks(L, sp.at(t, 0, 0, 24), SUN, 1.8)
        yield B, L


# ------------------------------------------------------------------ the eye itself
def gaze(ts, px=1.25):
    """origin = the iris, 3 s: sunlight runs into the eye along long curved threads, small hoops of gold shut round it"""
    r = random.Random(4)
    lf = [(r.uniform(0, TAU), r.uniform(110, 235), r.uniform(0, 2.55), r.uniform(.35, .65), r.uniform(.5, 1.5), r.uniform(.7, 1.9)) for _ in range(230)]
    for t in ts:
        L = HD(480, 480, 240, 240, px)
        k = smooth(clamp(t / 2.6))
        rho, th = np.hypot(L.X, L.Y), np.arctan2(L.Y, L.X)
        ann = sstep(26, 60, rho)                                              # the eye stays in sight
        vortex(L, 0, 0, 190, .50 * k, t * .55, SUN, 5, 4, 3.0, 1.0, .20, 1.0)
        for i in range(3):
            z = (t / 1.0 + i / 3) % 1
            hoop(L, 0, 0, 64 + 130 * (1 - z) ** 1.3, 5, .75 * math.sin(math.pi * z) * (.4 + .6 * k), t, SUN, 3 + i, 1.0)
        L.add(heat(np.exp(-(rho / (11 + 9 * k)) ** 2) * (.25 + 1.3 * k), SUN))
        L.add(heat(np.exp(-((rho - 46) / 2.0) ** 2) * (.5 + .5 * np.cos(th * 12 + t * 3)) ** 4 * .9 * k, SUN))
        it = []
        for a, q0, b, l, w, bend in lf:
            z = (t - b) / l
            if 0 < z < 1:
                f = lambda u: (math.cos(a + bend * u) * (q0 * (1 - u) ** .9 + 8), math.sin(a + bend * u) * (q0 * (1 - u) ** .9 + 8))
                it.append((*f(max(0, z - .07)), *f(z), w, math.sin(math.pi * min(1, z * 1.1)) * .8))
        sparks(L, it, SUN, 1.3)
        flare(L, 0, 0, 80 + 170 * k, .25 + 1.0 * k ** 2, SUN, (0, math.pi / 2))
        yield (L,)


# ------------------------------------------------------------------ Ring Sweep
BL = 900


def rod(ts, px=1.25):
    """origin = the iris, .65 s, laid along the line to the lane's far end: a rod of sunlight, hoops of gold ride on it"""
    r = random.Random(5)
    st = [(r.random(), r.uniform(-1, 1), r.uniform(2.2, 4.2), r.uniform(40, 130), r.uniform(.5, 1.4)) for _ in range(90)]
    for t in ts:
        L = HD(BL, 170, 0, 85, px)
        L.open_x = True
        head = BL * 1.1 * clamp(t / .09)
        fade = 1 - smooth(prog(t, .42, .65))
        w = (22 + 9 * math.exp(-t * 9)) * (.25 + .75 * fade) * (1 + .06 * math.sin(t * 70))
        on = sstep(head + 4, head - 30, L.X) * sstep(-2, 8, L.X)
        env = np.minimum(1, .40 + L.X / 190)
        q = L.Y / (w * env)
        n1 = sample('ridge', L.X / 900 - t * 4.2, q * .22, 5)
        n2 = sample('ridge', L.X / 420 - t * 6.0, q * .5 + .3, 6)
        L.cover(sstep(1.9, 1.0, np.abs(q)) * on * fade, UMBER * .7, .62)
        i = np.exp(-(q / .26) ** 2) * 2.6 + sstep(1.12, .85, np.abs(q)) * (.35 + 1.2 * n1 ** 1.6 + .8 * n2 ** 2.2) + np.exp(-((np.abs(q) - 1) / .10) ** 2) * .8
        i = i + np.where(np.abs(q) > 1, np.exp(-(np.abs(q) - 1) * w / 7), 0) * .40
        L.add(heat(i * on * fade, SUN))
        for s in (0, 1, 2):                                                   # tongues of plasma wound round it
            ph = L.X / 46 - t * 34 + s * TAU / 3
            amp = 1.55 + .35 * math.sin(s * 2 + t * 9)
            b = np.exp(-((q - amp * np.sin(ph)) * w * env / 1.7) ** 2) * (np.cos(ph) > -.2) * sstep(30, 130, L.X)
            L.add(heat(b * on * fade * .9 * (.4 + n1), SUN))
        for k in range(7):                                                    # the hoops
            x = ((k + .3) / 7 * BL + t * 1500) % BL
            if x < head:
                hoop(L, x, 0, w * (2.0 + .25 * math.sin(k)) * min(1, .5 + x / 200), 7, 1.5 * fade, t, SUN, 3 + k, .30)
        it = []
        for ph, v, sp, ln, ww in st:
            x = ((ph + t * sp) % 1) * BL
            if x < head:
                it.append((x, v * w * 1.9, x + ln, v * w * 1.9, ww, .8 * fade))
        sparks(L, it, SUN, 1.4)
        yield (L,)


def lens(ts, px=1.25):
    """origin = the iris, .65 s, turned with the rod"""
    sp = Spray(70, 3, (120, 480), (.15, .45), a=(-1.2, 1.2), size=(.3, 1.0), born=(0, .15), grav=0, flat=1)
    for t in ts:
        L = HD(420, 380, 190, 190, px)
        hit = math.exp(-t * 8)
        fade = 1 - smooth(prog(t, .42, .64))
        for i, (x, rr) in enumerate(((26, 66), (58, 50), (88, 37))):          # three lenses of gold line up before the eye
            z = clamp((t - .02 * i) / .10)
            hoop(L, x * out3(z), 0, rr * (1 + .5 * hit), 9, 1.5 * fade, t, SUN, 3 + i, .30)
        L.add(heat(np.exp(-((L.X / 34) ** 2 + (L.Y / 27) ** 2)) * (1.7 * fade + 1.6 * hit), SUN))
        rays(L, 0, 0, 170, 1.0 * hit + .28 * fade, t, SUN, 6)
        flare(L, 0, 0, 260 * (.5 + .5 * fade), (1.2 + 1.2 * hit) * fade, SUN, (0, math.pi / 2))
        sparks(L, sp.at(t, 20, 0), SUN, 1.8)
        yield (L,)


FW = 760


def furrow(ts, px=1.25):
    """origin = the lane, where his body ends; 1.3 s: the floor of the lane is cut open, fire stands in the cut"""
    r = random.Random(7)
    tg = [(r.uniform(10, FW - 10), r.uniform(34, 104), r.uniform(8, 17), r.uniform(0, .12), r.uniform(.45, .95), r.randrange(40)) for _ in range(88)]
    sp = [(x, Spray(9, 20 + i, (60, 300), (.2, .6), a=(-2.4, -.7), size=(.25, .9), grav=260)) for i, x in enumerate(np.linspace(20, FW - 20, 26))]
    for t in ts:
        B, L = HD(FW, 200, 0, 150, px), HD(FW, 200, 0, 150, px)
        B.open_x = L.open_x = True
        head = FW * 1.1 * clamp(t / .10)
        cool = smooth(prog(t, .25, 1.0))
        gone = smooth(prog(t, .85, 1.28))
        on = sstep(head, head - 30, B.X) * sstep(0, 130, B.X) ** 1.3
        wob = (sample('cloud', B.X / 260, .3, 4) - .5) * 13
        n = sample('cloud', B.X / 130, .2, 6)
        d = np.abs(B.Y - wob)
        hw = (4 + 9 * n) * (1 - .5 * gone) * (.25 + .75 * sstep(0, 150, B.X))
        B.cover(np.exp(-(d / (hw * 2.1)) ** 2) * on * (1 - gone), np.array([.02, .012, .012], np.float32), .88)
        cr = sample('ridge', B.X / 100, B.Y / 60, 7)
        B.cover(np.clip(cr - .72, 0, 1) * 4 * np.exp(-(d / 30) ** 2) * on * (1 - gone), np.array([.02, .012, .012], np.float32), .8)
        lava = np.exp(-(d / hw) ** 2)
        m = sample('cloud', B.X / 90 - t * .3, B.Y / 40, 8)
        B.add(heat(lava * on * (1.3 * (1 - cool) + .8 * (1 - gone)) * (.25 + .9 * m), SUN))
        B.add(heat(np.clip(cr - .74, 0, 1) * 5 * np.exp(-(d / 26) ** 2) * on * (1 - cool) * 1.2, SUN))
        B.add(heat(np.exp(-(d / 34) ** 2) * on * .34 * (1 - cool), SUN))
        for x, h, w, b, l, sd in sorted(tg, key=lambda q: q[5]):
            z = (t - .10 * x / FW - b) / l
            if 0 < z < 1:
                y = (float(sample('cloud', np.array([[x / 260]]), np.array([[.3]]), 4)[0, 0]) - .5) * 13
                A = L if sd % 3 == 0 else B
                k = math.sin(math.pi * min(1, z * 1.02)) ** .7
                X, Y = A.X - x, y + 3 - A.Y
                H = h * k * (.15 + .85 * smooth(clamp(x / 150))) + 1
                v = np.clip(Y / H, -.2, 1.2)
                sway = (sample('cloud', Y / 90 + t * 2.0 + sd * .13, np.full_like(Y, sd * .17), 9) - .5) * 26 * np.clip(v, 0, 1)
                ww = w * np.clip(1 - v, 0, 1) ** .7 * (.7 + .5 * np.clip(v * 4, 0, 1)) + .1
                q = np.abs(X - sway) / ww
                nn = sample('ridge', X / 60 + sd * .3, Y / 100 - t * 2.4, 5)
                A.add(heat(np.exp(-(q * 1.25) ** 2) * (v > -.1) * (v < 1) * (.35 + 1.4 * nn ** 1.3) * (1.35 - .6 * np.clip(v, 0, 1)) * k * (1 - .5 * cool), SUN))
        for x, s in sp:
            sparks(L, s.at(t - .10 * x / FW, x, 0, 14), SUN, 1.6)
        yield B, L


# ------------------------------------------------------------------ Eclipse Judgement
RS, RM = 176, 172                                                            # the sun, the moon


def sky(B, k):
    rho = np.hypot(B.X, B.Y)
    B.cover(np.exp(-(rho / 330) ** 4) * k, NIGHT, .66)


def corona(B, e, t, open_=1.0, seed=5):
    """pearl streamers round the black disc, longer along the equator, with thin rays between them"""
    rho, th = np.hypot(B.X, B.Y) / RM, np.arctan2(B.Y, B.X) / TAU
    n = sample('ridge', th * 4 + .02 * math.sin(t), rho * .10 - t * .10, seed)
    n2 = sample('fine', th * 7, rho * .05 - t * .07, seed + 1)
    c = sample('cloud', th * 3 + .3, rho * .12 - t * .06, seed + 2)
    reach = (.24 + .62 * c ** 1.6 + .26 * np.abs(np.cos(th * TAU + .35)) ** 3) * open_
    q = np.maximum(rho - 1, 0) / np.maximum(reach, .03)
    i = np.exp(-q * 2.1) * (.30 + 1.35 * n ** 1.4 + .55 * n2 ** 2) * (rho > .985)
    B.add(heat(i * e, PEARL))
    B.add(heat(np.exp(-np.maximum(rho - 1, 0) * RM / 3.6) * (rho > .99) * 1.5 * e, SUN))                                                # the thin red-gold rim
    return rho


def moon(B, x, y, a=1.0, shine=0.0):
    """the dark face of the moon: seas and craters in earthlight"""
    X, Y = (B.X - x) / RM, (B.Y - y) / RM
    rho = np.hypot(X, Y)
    m = clamp01((1 - rho) * RM * B.k * .7 + .5)
    z = np.sqrt(np.maximum(1 - rho ** 2, 0))
    sea = sample('cloud', X * .33 + .2, Y * .33 + .4, 21)
    f = sample('fine', X * .5, Y * .5, 22)
    g = 0
    for cx, cy, cr in ((-.35, -.30, .13), (.28, .42, .16), (.10, -.52, .09), (-.52, .32, .10), (.52, -.18, .11), (-.08, .12, .07), (.62, .30, .06), (-.20, .62, .08), (-.68, -.12, .07)):
        d = np.hypot(X - cx, Y - cy) / cr
        lx = ((X - cx) * -.6 + (Y - cy) * -.7) / cr
        g = g + np.exp(-((d - 1) / .16) ** 2) * (.5 + .5 * np.clip(lx, -1, 1)) - .5 * np.exp(-(d / .8) ** 4) * (.5 - .5 * np.clip(lx, -1, 1))
    v = (.55 + .55 * f + .8 * np.clip(g, -1, 1.2)) * (.55 + .45 * (sea > .5)) * (.35 + .65 * z)
    col = hexc('4a4058')[None, None] * .16 * v[..., None]
    B.cover(m, col.astype(np.float32), a)
    if shine:
        B.add(heat(np.exp(-((1 - rho) * RM / 9) ** 2) * m * shine, PEARL))


def rise(ts, px=1.25):
    """origin = the iris, 3 s: the sun, and the moon that comes over it"""
    for t in ts:
        B, L = HD(760, 700, 380, 350, px), HD(760, 700, 380, 350, px)
        up = out3(clamp(t / .55))
        dark = smooth(clamp(t / 2.7))
        sky(B, up * (.35 + .65 * dark))
        u = smooth(prog(t, .30, 2.86))
        x, y = 372 * (1 - u) ** 1.12, -150 * (1 - u) ** 1.12
        R = RS * (.72 + .28 * up)
        X, Y = B.X / R, B.Y / R
        rho, th = np.hypot(X, Y), np.arctan2(Y, X) / TAU
        disc = clamp01((1 - rho) * R * B.k * .7 + .5)
        g1 = sample('cloud', X * .55 + t * .03, Y * .55 - t * .02, 11)
        g2 = sample('ridge', X * .7 - t * .03, Y * .7 + t * .04, 12)
        gr = sample('fine', X * 1.1 + t * .05, Y * 1.1, 13)
        limb = np.sqrt(np.maximum(1 - rho ** 2, 0))
        cov = np.hypot(B.X - x, B.Y - y) < RM                                 # light the moon already hides
        vis = 1 - clamp01((RM - np.hypot(B.X - x, B.Y - y)) * B.k * .7 + .5)
        B.cover(disc * up, EMBER * .6, 1)
        B.add(heat(disc * vis * up * (.35 + .55 * limb + .75 * g2 ** 1.6 + .45 * g1 + .25 * gr), SUN))
        # the fire round its rim, where the moon does not stand
        n = sample('ridge', th * 3, rho * .35 - t * .25, 6)
        c = sample('cloud', th * 2 + .2, rho * .30 - t * .20, 7)
        flame = np.exp(-np.maximum(rho - 1, 0) / (.05 + .12 * c)) * (rho > .98)
        B.add(heat(flame * (.35 + 1.25 * n ** 1.4) * up * (1 - .65 * dark) * (vis * .8 + .2), SUN))
        B.add(heat(np.exp(-np.maximum(rho - 1, 0) / .30) * (rho > 1) * .24 * up * (1 - .5 * dark), SUN))
        for i, (a, h) in enumerate(((2.55, 46), (3.65, 38), (4.35, 52), (1.95, 34))):                                                   # prominences on the side that is hidden last
            p = np.array([math.cos(a), math.sin(a)]) * R
            q = np.hypot(B.X - p[0], B.Y - p[1])
            B.add(heat(np.exp(-((q - h * (.62 + .08 * math.sin(t * 2 + i))) / 3.2) ** 2) * (rho > 1) * .9 * up * vis * (.4 + n), SUN))
        moon(B, x, y, clamp((t - .28) / .12) * sstep(1.75, 1.12, np.hypot(B.X, B.Y) / RS), .10 * dark)          # a new moon does not show beside the sun, only before it
        last = smooth(prog(t, 2.50, 2.95))
        if last > 0:
            corona(B, .75 * last, t, .35 + .5 * last)
        # Baily's bead: the last point of the sun
        bead = smooth(prog(t, 2.30, 2.80)) * (1 - smooth(prog(t, 2.93, 3.0)))
        bx, by = -RM * .93, RM * .37
        L.add(heat(np.exp(-(((L.X - bx) / 15) ** 2 + ((L.Y - by) / 15) ** 2)) * 1.8 * bead, SUN))
        flare(L, bx, by, 260 * bead + 1, 1.3 * bead, SUN, (0, math.pi / 2))
        yield B, L


def total(ts, px=1.25):
    """origin = the iris, 2.7 s: totality; at 0, .8 and 1.6 s noon breaks out of it, then the moon moves on"""
    sp = [Spray(90, 40 + i, (180, 620), (.3, .8), size=(.3, 1.2), born=(0, .05), grav=0, flat=1) for i in range(3)]
    for t in ts:
        B, L = HD(860, 760, 430, 380, px), HD(860, 760, 430, 380, px)
        leave = smooth(prog(t, 2.0, 2.65))
        beat = max(math.exp(-(t - .8 * i) * 4.2) * (t >= .8 * i) for i in range(3))
        k = 1 - leave
        sky(B, k)
        for i in range(3):
            z = (t - .8 * i) / .62
            if 0 < z < 1:                                                     # a wave of light leaves the black disc
                hoop(B, 0, 0, RM + 210 * out3(z), 46 * (1 - z) + 4, 1.7 * (1 - z) ** 1.2, t, SUN, 3 + i, 1.0)
                sparks(L, sp[i].at(t - .8 * i, 0, 0), SUN, 1.5)
        rho = corona(B, (1.05 + 1.5 * beat) * k, t, 1.0 + .55 * beat)
        rays(B, 0, 0, 400, .85 * beat * k, t, SUN, 6, 1, 1.4, .42)
        n = sample('ridge', np.arctan2(B.Y, B.X) / TAU * 4, rho * .3 - t * .3, 8)
        B.add(heat(np.exp(-np.maximum(rho - 1, 0) / .06) * (rho > .985) * n * 1.5 * k, SUN))
        a = 1 - smooth(prog(t, 2.15, 2.65))
        moon(B, 0, 0, a, (.16 + .5 * beat) * a)
        L.add(heat(np.exp(-(np.hypot(L.X, L.Y) / (20 + 16 * beat)) ** 2) * (.6 + 1.7 * beat) * k, SUN))
        flare(L, 0, 0, 300 * (.35 + .65 * beat), (.4 + 1.5 * beat) * k, SUN, (0, math.pi / 2))
        yield B, L


def sentence(ts, px=1.5):
    """origin = a hero's feet, .95 s: a shaft with a crescent for its foot; crescents of light turn on the floor as they do under a tree in an eclipse"""
    sp = Spray(64, 5, (70, 320), (.2, .55), a=(-math.pi, 0), size=(.25, .9), born=(0, .06), grav=160, spread=(18, 5))
    r = random.Random(5)
    cs = [(r.uniform(0, TAU), r.uniform(26, 66), r.uniform(7, 13), r.uniform(0, .08), r.uniform(-.5, .5)) for _ in range(13)]
    for t in ts:
        B, L = HD(230, 360, 115, 300, px), HD(230, 360, 115, 300, px)
        hit = math.exp(-t * 8)
        body = smooth(clamp(t / .04)) * (1 - smooth(prog(t, .16, .42)))
        gone = smooth(prog(t, .40, .92))

        def crescent(A, x, y, s, a, e):
            X, Y = (A.X - x) / s, (A.Y - y) / (s * .5)
            c, q = math.cos(a), math.sin(a)
            X, Y = X * c + Y * q, -X * q + Y * c
            m = sstep(1.0, .86, np.hypot(X, Y)) * sstep(.80, .94, np.hypot(X - .42, Y))
            A.add(heat(m * e, SUN))
        crescent(B, 0, 0, 40 * (.6 + .4 * out3(clamp(t / .1))), t * 2.6, (1.3 * hit + .75) * (1 - gone))
        crescent(B, 0, 0, 54 * (.6 + .4 * out3(clamp(t / .14))), 2.6 - t * 1.8, (1.0 * hit + .5) * (1 - gone))
        for a, q, s, b, w in cs:
            crescent(B, math.cos(a + w * t) * q * 1.15, math.sin(a + w * t) * q * .52, s * out3(clamp((t - b) / .12)) + .1, a + t * 2, (.55 + .7 * hit) * (1 - gone))
        z = clamp(t / .42)
        if z < 1:
            shock(B, 0, 0, 18 + 76 * out3(z), 16 * (1 - z) + 2, 1.4 * (1 - z), t, SUN, FL, 4)
        for A, w0, g in ((B, 20, .9), (L, 5.5, .9)):
            w = w0 * body + .1
            v = A.X / w
            foot = sstep(6, -5, A.Y + (A.X / 40) ** 2 * 3)
            n = sample('ridge', A.X / 70, A.Y / 560 - t * 2.8, 6)
            up = sstep(-290, -190, A.Y)
            A.add(heat(np.exp(-np.abs(v) ** 2.6) * foot * up * (.35 + 1.3 * n ** 1.5 + 1.0 * np.exp(-(v * 3) ** 2)) * g * body * 1.3, SUN))
            if A is B:
                A.add(heat(np.exp(-((np.abs(v) - 1.0) * w / 1.4) ** 2) * foot * up * body * .8, SUN))
        rays(L, 0, -4, 74, 1.1 * hit, t, SUN, 4, .7)
        sparks(L, sp.at(t, 0, 0, 14), SUN, 1.7)
        yield B, L


JOBS = {
    'solar-dial-seal': job(seal, 1.9, 20), 'solar-dial-noon': job(noon, 1.1, 24), 'solar-gaze': job(gaze, 3.0, 20, split=False, sym=True),
    'solar-rod': job(rod, .65, 28, split=False, open=True), 'solar-lens': job(lens, .65, 28, split=False), 'solar-furrow': job(furrow, 1.3, 22, open=True),
    'solar-eclipse-rise': job(rise, 3.0, 15), 'solar-eclipse-total': job(total, 2.7, 18), 'solar-sentence': job(sentence, .95, 24),
}
