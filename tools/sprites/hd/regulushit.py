"""Regulus, second part: what happens where his weapons land, the end of a stone of the pact, and the moment he rises in earnest.

The weapons themselves are the painted ones of the game; the scene plants them into these impacts. See regulus.py for the seals. The slabs of marble,
the thorns of ruby, the coins and jewels are modelled in b_vault.py and b_regalia.py."""
import math
import random

import numpy as np

import blend
import titan as T
from kit import TAU, Debris, Spray, clamp, cracks, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep, vortex
from regulus import FIRE, FL, GOLD, HD, NIGHT, RUBY, licks, window

DUST = hexc('3a3048') * .9
LIT = (1.1, .92, .74)

# how the marble breaks (models in b_vault.py): rings of slabs = (how many, how far out, size, thickness, lean, rise), splinters round the wound, when they sink back
BREACH = {
    'lance': dict(job='regulus-lance-fall', box=(480, 420, 240, 340), seed=4, glow='gold', lamp=8e5, spires=8, tall=38, hole=29, sink=(.78, 1.12),
                  rings=((7, 48, 28, 10, .62, 9), (10, 88, 29, 8, .40, 5), (13, 126, 24, 6, .20, 1.5))),
    'doom': dict(job='regulus-doom-fall', box=(330, 330, 165, 258), seed=8, glow='ruby', lamp=2.8e5, sink=(.52, .82),
                 rings=((7, 40, 20, 7, .55, 6), (10, 72, 19, 5.5, .28, 2))),
    'cut': dict(job='regulus-cut', box=(250, 210, 125, 156), seed=2, glow='gold', lamp=1.2e5, sink=(.32, .54), px=1.5,
                rings=((6, 21, 12, 5, .55, 4), (8, 40, 11, 4, .26, 1))),
    'stake': dict(job='regulus-stake', box=(270, 310, 135, 262), seed=5, glow='fire', lamp=2.4e5, spires=6, tall=17, hole=15, sink=(.46, .74),
                  rings=((7, 28, 16, 6.5, .60, 6), (9, 54, 15, 5, .30, 2))),
}


def scorch(B, r, e, q=1.0):
    """the marble round the wound is burnt black"""
    rho = np.hypot(B.X, B.Y / FL) / r
    n = sample('cloud', B.X / 120, B.Y / 50, 5)
    B.cover(sstep(1.05, .25, rho + .55 * (n - .5)) * .72 * e * q, NIGHT * .5)


class Blaze:
    """fire bursts out of a wound in the floor as a sheaf of tongues, tears loose from it and burns away on the way up"""

    def __init__(self, n, seed, ln, w, fan=1.25, lean=0.0, spread=16, born=.05):
        r = random.Random(seed)
        self.p = []
        for i in range(n):
            f = (i + r.uniform(.2, .8)) / n * 2 - 1
            self.p.append((-math.pi / 2 + f * fan + lean, r.uniform(*ln) * (1 - .42 * abs(f) ** 1.5), r.uniform(*w), f * spread, r.uniform(0, born), r.uniform(-.75, .75), r.uniform(3, 8), r.random(), i))

    def draw(self, L, t, stops, life=.5, part=None, gain=1.0, y=0.0):
        items = []
        for a, ln, w, x, b, bend, wave, p, i in self.p:
            s = t - b
            if s <= 0 or (part is not None and i % 3 // 2 != part):
                continue
            q = s / life
            if q >= 1:
                continue
            far = ln * out3(clamp(s / .13)) * (1 + .35 * q)
            near = far * .80 * smooth(prog(q, .16, .95))                        # it lets go of the ground
            k = np.linspace(0, 1, 20)
            d = near + (far - near) * k
            aa = a + bend * (d / ln) ** 1.6 * .9
            pts = np.stack([x + np.cos(aa) * d + wave * np.sin(TAU * (k * .9 - t * 2.2 + p)) * k, y + np.sin(aa) * d - 34 * q * q], 1)
            items.append((pts, w * (1 - k) ** .70 * np.clip(k * 9 + .35 + (near < 2), 0, 1) * (1 - .35 * q), p, .95 * smooth(prog(q, .20, 1.0)), 1.9 * math.exp(-s / .10) + 1.0))
        licks(L, items, t * 1.6, stops, 1.0, gain)


def rubble(L, items, gain=1.0):
    """pieces of his marble in the air, in the form Debris.at gives them"""
    for x, y, r, i, pose, al, _ in items:
        blend.put(L, 'regulus-rubble', (int(i) % 3) * 12 + int(pose * 12) % 12, x, y, r / 7.2, i * 1.7, al, gain)


def coin(L, x, y, r, turn, face, alpha, light=1.0, kind=0):
    """a gold piece, spinning; kind 1..4 a cut stone instead"""
    if alpha <= .02:
        return
    q = face / math.pi % 1
    if kind:
        blend.put(L, 'regulus-jewel', (kind - 1) * 12 + int(q * 12) % 12, x, y, r / 7.0, turn, alpha, light * 1.2)
    else:
        blend.put(L, 'regulus-coin', int(q * 16) % 16, x, y, r / 8, turn, alpha, light)
    glint = max(0, math.cos(face * 2 + turn)) ** 8
    if glint > .3:
        sl = window(L, x, y, r * 2.2)
        if sl is not None:
            u, v = np.abs(L.X[sl] - x) / r, np.abs(L.Y[sl] - y) / r
            L.light[sl] += heat((np.exp(-(u / .12 + v / 1.1)) + np.exp(-(v / .12 + u / 1.1)) + np.exp(-(u * u + v * v) / .10)) * glint * alpha * 1.1, GOLD)


class Coins:
    """the treasury pours out"""

    def __init__(self, n, seed, speed, life=(.7, 1.15), a=(-math.pi + .15, -.15), size=(2.8, 5.0), grav=330, spread=30, born=(0, .06), jewels=6):
        r = random.Random(seed)
        self.g, self.j = grav, jewels                                         # every so many a cut stone
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(*life), r.uniform(*born), r.uniform(-spread, spread), r.uniform(0, TAU), r.uniform(9, 24),
                   r.uniform(0, TAU), r.uniform(-5, 5)) for _ in range(n)]

    def draw(self, L, t, x=0, y=0, light=1.0, part=None):
        for i, (a, v, sz, lf, bo, dx, f, fs, tu, ts) in enumerate(self.p):
            q = (t - bo) / lf
            if not 0 < q < 1 or (part is not None and i % 2 != part):
                continue
            s = t - bo
            d = v * (1 - math.exp(-1.6 * s)) / 1.6
            coin(L, x + dx * .4 + math.cos(a) * d, y + math.sin(a) * d + self.g * s * s, sz, tu + ts * s, f + fs * s, clamp(q * 14) * clamp((1 - q) * 4), light, 1 + i // self.j % 4 if self.j and i % self.j == 2 else 0)


# ------------------------------------------------------------------ the Royal Lance
def lance_fall(ts, px):
    """origin = the floor under the one it was meant for. The lance goes through the marble; fire and gold come up"""
    r = random.Random(5)
    fz = Blaze(17, 4, (120, 235), (15, 27), 1.30, -.10, 20)
    deb = Debris(34, 7, (170, 520), (4.0, 11), (-math.pi + .15, -.15), 430, .95, 44)
    sp = Spray(190, 9, (130, 640), (.30, .95), a=(-math.pi - .1, .1), size=(.25, 1.0), born=(0, .09), grav=300, flat=1.0, spread=(14, 3))
    dst = T.Dust(44, 6, 26, 150, (16, 34), (.6, 1.1), FL, 26)
    cn = Coins(26, 3, (230, 520))
    pillar = [(r.uniform(-24, 24), r.uniform(.6, 1.0), r.uniform(1.0, 4.6), r.uniform(0, .05), r.uniform(.5, 1)) for _ in range(20)]
    for t in ts:
        B, L = (HD(*BREACH['lance']['box'], px) for _ in range(2))
        hit = math.exp(-t / .085)
        dead = 1 - smooth(prog(t, .72, 1.10))
        scorch(B, 118, clamp(t / .05) * dead)
        cracks(B, 0, 0, 176, out3(clamp(t / .15)), (2.0 * math.exp(-t / .42) + .30) * dead, GOLD, 5, 12, FL, dead, 2.9)
        B.add(heat(np.exp(-((B.X / 84) ** 2 + (B.Y / (84 * FL)) ** 2)) * (1.5 * math.exp(-t / .22) + .14) * dead, GOLD))
        for b, g, s in ((0, 205, 1.0), (.09, 150, .6)):
            z = clamp((t - b) / .52)
            if 0 < z < 1:
                shock(B, 0, 0, 24 + g * out3(z), 27 * (1 - z) + 3, 2.1 * s * (1 - z) ** 1.35, t, GOLD, FL, 3)
        burn = sample('cloud', B.X / 130, B.Y / 130, 9) * .7 + sample('fine', B.X / 200, B.Y / 200, 5) * .3
        gone = prog(t, .52, 1.0)                                              # the swords of the seal, thrown aside
        blend.burnt(B, 'regulus-fling', t, burn, gone, GOLD)
        blend.lay(B, 'regulus-breach-lance', t, 1 - smooth(prog(t, 1.02, 1.15)))
        T.puffs(B, dst.at(t, front=False, alpha=.60), DUST, LIT, glow=.30 * math.exp(-t / .3) + .05, stops=GOLD)
        u = clamp(t / .07)                                                    # light shoots up along the shaft
        k = math.exp(-max(0, t - .05) / .15)
        for x, h, w, b, e in pillar:
            hh = 300 * h * out3(clamp((t - b) / .10)) + 1
            q = np.clip(-B.Y / hh, 0, 1.3)
            B.add(heat(np.exp(-((B.X - x * (1 + .5 * q)) / (w * (1.7 - q))) ** 2) * (B.Y < 3) * np.clip(1 - q, 0, 1) ** 1.2 * 2.0 * e * k * u, GOLD))
        fz.draw(B, t, GOLD, .74, 0, 1.0)
        rays(B, 0, -16, 200, 2.0 * hit, t * .8, GOLD, 6, inner=.05, n=1.2)
        cn.draw(B, t, 0, -6, 1.1, 0)
        blend.lay(L, 'regulus-breach-lance', 10 + t, 1 - smooth(prog(t, 1.02, 1.15)))
        blend.burnt(L, 'regulus-fling', 10 + t, burn, gone, GOLD)
        rubble(L, deb.at(t, 0, -4, 16, (.70, 1.0)), 1 + 1.6 * math.exp(-t / .2))
        fz.draw(L, t, GOLD, .60, 1, .9)
        cn.draw(L, t, 0, -6, 1.1, 1)
        T.puffs(L, dst.at(t, front=True, alpha=.50), DUST, LIT, glow=.26 * math.exp(-t / .3) + .04, stops=GOLD)
        flare(L, 0, -24, 215, 4.2 * hit, GOLD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -8, 24), GOLD, 2.0)
        yield B, L


# ------------------------------------------------------------------ the Treasury Rain
def doom_fall(ts, px):
    """origin = the floor under each of them. The ruby of the vault breaks through the marble in thorns, sword light rains into it"""
    r = random.Random(11)
    fz = Blaze(11, 8, (80, 165), (11, 19), 1.05, -.05, 14)
    sp = Spray(120, 4, (100, 470), (.25, .75), a=(-math.pi, 0), size=(.25, .85), born=(0, .10), grav=250, flat=1.0, spread=(26, 5))
    dst = T.Dust(24, 9, 22, 86, (11, 22), (.5, .85), FL, 16)
    fall = [(r.uniform(-56, 56), r.uniform(-.07, .12), r.uniform(.5, 1.3), r.uniform(90, 180)) for _ in range(24)]
    for t in ts:
        B, L = (HD(*BREACH['doom']['box'], px) for _ in range(2))
        hit = math.exp(-t / .07)
        dead = 1 - smooth(prog(t, .50, .82))
        scorch(B, 86, clamp(t / .05) * dead)
        cracks(B, 0, 0, 112, out3(clamp(t / .12)), (1.7 * math.exp(-t / .35) + .3) * dead, RUBY, 9, 10, FL, dead, 2.5)
        B.add(heat(np.exp(-((B.X / 66) ** 2 + (B.Y / (66 * FL)) ** 2)) * (1.4 * math.exp(-t / .2) + .2) * dead, RUBY))
        z = clamp(t / .42)
        if z < 1:
            shock(B, 0, 0, 18 + 118 * out3(z), 20 * (1 - z) + 2.5, 2.0 * (1 - z) ** 1.35, t, RUBY, FL, 7)
        blend.lay(B, 'regulus-breach-doom', t, 1 - smooth(prog(t, .74, .85)))
        T.puffs(B, dst.at(t, front=False, alpha=.50), hexc('44202e') * .9, LIT, glow=.28 * math.exp(-t / .3) + .05, stops=RUBY)
        fz.draw(B, t, FIRE, .56)
        rays(B, 0, -14, 140, 1.7 * hit, t * .8, FIRE, 4, inner=.06)
        it = []
        for x, b, w, ln in fall:                                              # strokes of light, down from the gates
            q = (t - b) / .15
            if 0 < q < 1.6:
                y1 = -6 + x * .05
                y0 = y1 - ln * min(1, q * 2.2) * clamp(1.6 - q)
                k = [i / 7 for i in range(8)]
                it += [(x + .42 * (y1 - y0) * (1 - a), y0 + (y1 - y0) * a, x + .42 * (y1 - y0) * (1 - b_), y0 + (y1 - y0) * b_, w * (.3 + .7 * b_), b_ ** 1.6 * clamp(1.6 - q)) for a, b_ in zip(k, k[1:])]
        sparks(B, it, GOLD, 2.3)
        burn = sample('cloud', B.X / 110, B.Y / 110, 9) * .75 + sample('fine', B.X / 180, B.Y / 180, 5) * .25
        gone = prog(t, .46, .82)
        blend.burnt(B, 'regulus-thorns', t, burn, gone, FIRE, rim=1.5)
        blend.lay(L, 'regulus-breach-doom', 10 + t, 1 - smooth(prog(t, .74, .85)))
        blend.burnt(L, 'regulus-thorns', 10 + t, burn, gone, FIRE, rim=1.5)
        T.puffs(L, dst.at(t, front=True, alpha=.36), hexc('44202e') * .9, LIT, glow=.22 * math.exp(-t / .3) + .04, stops=RUBY)
        flare(L, 0, -24, 150, 3.6 * hit, FIRE, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -10, 20), GOLD, 1.8)
        yield B, L


# ------------------------------------------------------------------ one weapon: his basic attack, and every step of the barrage
def cut(ts, px):
    """origin = the floor under the hero; a single blade came down from the right"""
    sp = Spray(80, 6, (110, 430), (.18, .48), a=(-math.pi - .15, -.9), size=(.25, .85), born=(0, .05), grav=260, flat=1.0, spread=(5, 3))
    deb = Debris(9, 4, (110, 270), (2.6, 6), (-math.pi, -.5), 420, .95, 12)
    dst = T.Dust(12, 3, 10, 50, (8, 15), (.35, .55), FL, 8)
    for t in ts:
        B, L = (HD(*BREACH['cut']['box'], px) for _ in range(2))
        hit = math.exp(-t / .055)
        dead = 1 - smooth(prog(t, .30, .54))
        scorch(B, 44, clamp(t / .04) * dead)
        cracks(B, 0, 0, 62, out3(clamp(t / .09)), (1.7 * math.exp(-t / .2) + .25) * dead, GOLD, 3, 8, FL, dead, 2.1)
        z = clamp(t / .30)
        if z < 1:
            shock(B, 0, 0, 9 + 64 * out3(z), 12 * (1 - z) + 2, 1.8 * (1 - z) ** 1.3, t, GOLD, FL, 5)
        blend.lay(B, 'regulus-breach-cut', t, 1 - smooth(prog(t, .48, .56)))
        T.puffs(B, dst.at(t, front=False, alpha=.45), DUST, LIT, glow=.25 * math.exp(-t / .2), stops=GOLD)
        rays(B, 0, -20, 92, 1.7 * hit, t * .9, GOLD, 3, inner=.06)
        blend.lay(L, 'regulus-breach-cut', 10 + t, 1 - smooth(prog(t, .48, .56)))
        rubble(L, deb.at(t, 0, -4, 8, (.34, .5)), 1 + 1.4 * math.exp(-t / .15))
        flare(L, 0, -24, 112, 3.8 * hit, GOLD, (.52, .52 + math.pi / 2))
        sparks(L, sp.at(t, 0, -20, 14), GOLD, 1.9)
        yield B, L


def stake(ts, px):
    """origin = the middle of the cell the weapon goes into: it opens the molten vein under the lane"""
    fz = Blaze(10, 6, (80, 190), (10, 18), .95, .12, 11)
    sp = Spray(80, 8, (110, 460), (.22, .62), a=(-math.pi - .1, .1), size=(.25, .85), born=(0, .07), grav=290, flat=1.0, spread=(9, 3))
    deb = Debris(12, 9, (130, 360), (3.4, 8.5), (-math.pi + .2, -.2), 430, .95, 22)
    for t in ts:
        B, L = (HD(*BREACH['stake']['box'], px) for _ in range(2))
        hit = math.exp(-t / .06)
        dead = 1 - smooth(prog(t, .46, .74))
        scorch(B, 58, clamp(t / .04) * dead)
        cracks(B, 0, 0, 74, out3(clamp(t / .10)), (1.8 * math.exp(-t / .3) + .35) * dead, FIRE, 13, 9, FL, dead, 2.5)
        B.add(heat(np.exp(-((B.X / 44) ** 2 + (B.Y / (44 * FL)) ** 2)) * (1.5 * math.exp(-t / .2) + .25) * dead, FIRE))
        z = clamp(t / .34)
        if z < 1:
            shock(B, 0, 0, 10 + 74 * out3(z), 14 * (1 - z) + 2, 1.7 * (1 - z) ** 1.3, t, GOLD, FL, 6)
        blend.lay(B, 'regulus-breach-stake', t, 1 - smooth(prog(t, .66, .76)))
        fz.draw(B, t, FIRE, .58)
        rays(B, 0, -12, 112, 1.6 * hit, t * .9, GOLD, 8, inner=.06)
        blend.lay(L, 'regulus-breach-stake', 10 + t, 1 - smooth(prog(t, .66, .76)))
        rubble(L, deb.at(t, 0, -3, 9, (.46, .68)), 1 + 1.6 * math.exp(-t / .18))
        flare(L, 0, -14, 120, 3.6 * hit, GOLD, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, -8, 16), GOLD, 1.8)
        yield B, L


# ------------------------------------------------------------------ a stone of the pact breaks
class Shards:
    """broken pieces of a cut stone, turning: they catch the light by themselves"""

    def __init__(self, n, seed, speed, size, life=(.55, 1.0), grav=300):
        r = random.Random(seed)
        self.g = grav
        self.p = [(r.uniform(0, TAU), r.uniform(*speed), r.uniform(*size) * r.choice((.5, .7, 1, 1.15)), r.uniform(*life), r.uniform(-14, 14), r.uniform(-52, 46), r.uniform(-6, 6), r.random(), r.uniform(.8, 2.2),
                   r.uniform(0, TAU)) for _ in range(n)]

    def draw(self, L, t, y, stone, stops, part):
        for i, (a, v, sz, lf, dx, dy, sp, f, fs, tu) in enumerate(self.p):
            q = t / lf
            if not 0 <= q < 1 or i % 2 != part:
                continue
            d = v * (1 - math.exp(-2.4 * t)) / 2.4
            X, Y = dx + math.cos(a) * d, y + dy + math.sin(a) * d * .85 + self.g * t * t
            pose, al = (f + fs * t) % 1, clamp((1 - q) * 4)
            blend.put(L, 'regulus-jewel', 48 + stone * 36 + i % 3 * 12 + int(pose * 12), X, Y, sz / 8.5, tu + sp * t, al, 1.15 + 3.2 * math.exp(-t / .09))
            glint = max(0, math.cos(TAU * pose * 2 + tu)) ** 10
            sl = window(L, X, Y, sz * 1.8) if glint > .3 else None
            if sl is not None:
                u, v_ = np.abs(L.X[sl] - X) / sz, np.abs(L.Y[sl] - Y) / sz
                L.light[sl] += heat((np.exp(-(u / .07 + v_ / .7)) + np.exp(-(v_ / .07 + u / .7))) * glint * al * 1.5, stops)


def shatter(ts, px, stops, stone):
    """origin = the floor under the stone, its heart 52 px above"""
    H = -52
    sh = Shards(92, 5, (90, 430), (5, 15))
    sp = Spray(150, 7, (90, 520), (.25, .85), size=(.25, .9), born=(0, .06), grav=170, flat=.95, spread=(10, 34))
    dst = T.Dust(20, 4, 16, 84, (10, 20), (.5, .9), FL, 14)
    for t in ts:
        B = L = HD(400, 390, 200, 250, px)                                     # nothing is left standing between two layers
        hit = math.exp(-t / .08)
        g = 1 - smooth(prog(t, .5, .95))
        B.add(heat(np.exp(-((B.X / 60) ** 2 + ((B.Y - H) / 74) ** 2)) * 1.5 * math.exp(-t / .16), stops))
        rays(B, 0, H, 190, 2.1 * hit, t * .7, stops, 9, inner=.05, n=1.3)
        for b, r, e in ((0, 150, 1.0), (.10, 105, .55)):
            z = clamp((t - b) / .5)
            if 0 < z < 1:
                shock(B, 0, 0, 14 + r * out3(z), 20 * (1 - z) + 2.5, 1.9 * e * (1 - z) ** 1.3, t, stops, FL, 4)
        z = clamp(t / .38)
        if z < 1:                                                             # the pact lets go: a ring stands round the heart
            shock(B, 0, H, 20 + 120 * out3(z), 15 * (1 - z) + 2, 1.5 * (1 - z) ** 1.4, t * .8, stops, 1.0, 8)
        T.puffs(B, dst.at(t, front=False, alpha=.45), DUST, LIT, glow=.3 * math.exp(-t / .3), stops=stops)
        wisp = sample('ridge', B.X / 210 + .1 * sample('cloud', B.X / 160, B.Y / 160 + t, 3), B.Y / 260 + t * .8, 6)
        B.add(heat(np.exp(-(((B.X) / (30 + 60 * t)) ** 2 + ((B.Y - H + 90 * t) / (64 + 40 * t)) ** 2)) * wisp ** 1.6 * 1.4 * g * math.exp(-t * 1.6), stops))
        sh.draw(B, t, H, stone, stops, 0)
        sh.draw(L, t, H, stone, stops, 1)
        flare(B, 0, H, 190, 3.0 * hit, stops, (0, math.pi / 2))
        sparks(L, sp.at(t, 0, H, 30), stops, 1.9)
        yield L


# ------------------------------------------------------------------ he gets serious
def awaken(ts, px):
    """origin = his heart. The seal on his power goes, the treasury with it; the mane of fire (regulus-corona) grows out of this"""
    r = random.Random(2)
    mane = [(TAU * (i + r.uniform(-.3, .3)) / 34, r.uniform(150, 300), r.uniform(20, 38), r.uniform(.3, .8), r.random(), r.uniform(0, .05)) for i in range(34)]
    cn = Coins(74, 8, (300, 860), (.8, 1.2), (-math.pi + .05, -.05), (4.2, 8.4), 380, 150, (.04, .16), 4)
    sp = Spray(260, 3, (180, 980), (.35, 1.15), size=(.4, 1.5), born=(0, .10), grav=120, flat=.9)
    inn = [(r.uniform(0, TAU), r.uniform(150, 330), r.uniform(-.24, -.05), r.uniform(.5, 1.6)) for _ in range(150)]
    GO = .22
    for t in ts:
        B, L = HD(840, 660, 420, 350, px), HD(840, 660, 420, 350, px)
        q = t - GO
        hit = math.exp(-(q / .05) ** 2) if q < 0 else math.exp(-q / .13)
        it = []
        for a, d, b, w in inn:                                                # everything is drawn in first
            z = (t + b) / .20 if t + b > 0 else 0
            z = (t - (GO + b)) / .20
            if 0 < z < 1:
                p = lambda s: (math.cos(a + .7 * s) * d * (1 - s ** 1.6), math.sin(a + .7 * s) * d * .8 * (1 - s ** 1.6))
                it.append((*p(max(0, z - .16)), *p(z), w, z ** .6))
        sparks(B, it, FIRE, 1.7)
        if q < 0:
            vortex(B, 0, 0, 210 - 90 * t / GO, 1.9 * smooth(clamp(t / GO)), t * 1.6, FIRE, 4, 3, 2.8, .9, .05, 1.4)
        else:
            items = []
            for a, ln, w, bend, p, b in mane:
                z = (q - b) / .62
                if not 0 < z < 1:
                    continue
                far = ln * out3(clamp((q - b) / .16)) * (1 + .3 * z)
                near = far * .82 * smooth(prog(z, .10, .9))
                k = np.linspace(0, 1, 20)
                d = near + (far - near) * k
                aa = a + bend * (d / 200) ** 1.4
                items.append((np.stack([np.cos(aa) * d, np.sin(aa) * d * .92], 1), w * (1 - k) ** .7 * np.clip(k * 7 + .3, 0, 1), p, .95 * smooth(prog(z, .2, 1)), 1.7 * math.exp(-(q - b) / .12) + .9))
            licks(B, items, t * 1.4, FIRE)
            for b, rr, e, st in ((0, 390, 1.0, GOLD), (.10, 300, .8, FIRE), (.24, 330, .45, FIRE)):
                z = clamp((q - b) / .62)
                if 0 < z < 1:
                    shock(B, 0, 0, 30 + rr * out3(z), 44 * (1 - z) + 4, 2.0 * e * (1 - z) ** 1.3, t * .7, st, .86, 5)
        rays(B, 0, 0, 380, 2.3 * hit, t * .5, FIRE, 7, inner=.04, n=1.5)
        rays(B, 0, 0, 250, 1.4 * hit, t * .4, GOLD, 12, inner=.04, n=1.0)
        hot = 1.15 + 7 * math.exp(-max(q, 0) / .11)                             # still glowing when they leave the blast
        cn.draw(B, q, 0, 40, hot, 0)
        cn.draw(L, q, 0, 40, hot, 1)
        flare(B, 0, 0, 380, 3.0 * hit, GOLD, (0, math.pi / 2))
        sparks(B, sp.at(q), GOLD, 1.9)
        yield B, L


JOBS = {
    'regulus-lance-fall': T.job(lance_fall, 1.15, 20),
    'regulus-doom-fall': T.job(doom_fall, .85, 20),
    'regulus-cut': T.job(cut, .56, 25),
    'regulus-stake': T.job(stake, .76, 20),
    'regulus-break-ruby': T.job(lambda ts, px: shatter(ts, px, RUBY, 0), 1.0, 20, split=False),
    'regulus-break-gold': T.job(lambda ts, px: shatter(ts, px, GOLD, 1), 1.0, 20, split=False),
    'regulus-awaken': T.job(awaken, 1.3, 18),
}
