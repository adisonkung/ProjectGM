"""Hollow Maw, F17, below half his life. Scarlet Fever — his blood boils. Vessels of light break open in the ground round him and beat with
his heart, the toadstools on his back swell with every beat and breathe out red spore smoke, and it never stops until he is dead.

The caps are the Blender toadstools of his roar (b_spore.py)."""
import math
import random

import numpy as np

import kit
import titan as T
from blend import put
from hollowmaw import HOT, NIGHT, PLAGUE, RED, ROSE, WINE, toad
from vapor import plume
from kit import TAU, Fluid, Spray, clamp, cracks, curve, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep

FL = .42
T0 = 1.6                                                                      # two heart beats
ON = 1.25


class HD(kit.HD):
    burn = (.12, .07, .02)


def beat(ph):
    """two beats in a loop: lub-dub"""
    q = (ph * 2) % 1
    return math.exp(-((q - .10) / .07) ** 2) + .62 * math.exp(-((q - .30) / .08) ** 2) + .15 * math.exp(-((q - 1.10) / .07) ** 2)


# ------------------------------------------------------------------ vessels in the ground
def _grow():
    r = random.Random(21)
    out = []
    for i in range(11):
        a = TAU * (i + r.uniform(-.3, .3)) / 11
        stack = [(math.cos(a) * 16, math.sin(a) * 16, a, r.uniform(95, 158), 3.5, 0.0)]
        while stack:
            x, y, a, ln, w, born = stack.pop()
            n = max(5, int(ln / 7))
            bend, pts = r.uniform(-.10, .10), [(x, y)]
            for s in range(n):
                bend = .72 * bend + r.uniform(-.21, .21)
                a += bend
                x, y = x + math.cos(a) * ln / n, y + math.sin(a) * ln / n
                pts.append((x, y))
                if w > .75 and 1 < s < n - 1 and r.random() < .30:
                    stack.append((x, y, a + r.choice((-1, 1)) * r.uniform(.5, 1.15), ln * (1 - s / n) * r.uniform(.5, .85), w * (1 - .6 * s / n) * .70, born + (s + 1) * ln / n))
            if len(pts) > 3:
                out.append((curve(pts, 4 * len(pts)), w, born, ln))
    return out


VEINS = _grow()


def vessels(B, ph, reach, e, dead=0.0):
    """swollen veins of light: dark walls, blood in them, every beat runs outward. reach in px"""
    w_, g_ = np.zeros((B.H, B.W), np.float32), np.zeros((B.H, B.W), np.float32)
    lum, edge = np.zeros_like(w_), np.zeros_like(w_)
    for p, w, born, ln in VEINS:
        u = clamp((reach - born) / ln)
        if u <= .03:
            continue
        q = p[:max(4, int(len(p) * u))] * np.array([1, FL], np.float32)
        ok, k, d = B.path(q, w + 4)
        s = born + k * ln * u
        run = np.exp(-(((s / 170 - ph * 2 + .06) % 1 - .5) / .13) ** 2)            # the beat on its way out
        ww = w * np.clip(1 - k * u, 0, 1) ** .55 * (1 + .40 * run) + .10
        a = np.clip((ww - np.abs(d)) * B.k * .8 + .5, 0, 1) * ok
        v = np.clip(d / ww, -1, 1)
        w_ = np.maximum(w_, np.clip((ww * 1.35 + .8 - np.abs(d)) * B.k * .5 + .3, 0, 1) * ok)
        g_ = np.maximum(g_, a)
        lum = np.maximum(lum, a * (.24 + .62 * run) * (1 - v * v * .7) + a * np.exp(-((v + .35) / .22) ** 2) * (.12 + .60 * run))
        edge = np.maximum(edge, np.where(ok, np.exp(-np.maximum(np.abs(d) - ww, 0) / 3.2), 0) * (.08 + .34 * run))
    f = .5 + sample('cloud', B.X / 120, B.Y / 60, 3) * .8
    B.cover(w_ * .9 * e, NIGHT)
    B.add(heat((lum * 1.15 + edge * .8) * e * f, PLAGUE))


# ------------------------------------------------------------------ his back
CAPS = ((-38, -100, 20, 0, -.35), (-16, -112, 27, 2, -.12), (10, -112, 22, 1, .10), (-54, -84, 15, 3, -.55), (26, -100, 15, 4, .35))
_r = random.Random(3)
SPORES = [(_r.uniform(-62, 38), _r.uniform(-120, -84), _r.random(), _r.uniform(60, 150), _r.uniform(-70, 6), _r.uniform(.9, 2.2), _r.uniform(0, 6)) for _ in range(46)]
FACE = (57, -92)


def back(B, L, ph, e, burst=0.0):
    b = beat(ph)
    B.add((np.exp(-(((B.X + 12) / 88) ** 2 + ((B.Y + 98) / 66) ** 2)) * (.16 + .20 * b + .3 * burst) * e)[..., None] * RED)
    # what the caps breathe out drifts off behind him
    plume(B, -30, -92, 128 + 26 * burst, 19, 46, -66, ph, e, hexc('2c0410') * .8, hexc('b01030') * 1.0, PLAGUE, .85 + .55 * b + burst, 3, 1, .88, .05)
    plume(B, 6, -98, 98 + 20 * burst, 13, 30, -34, ph + .37, e, hexc('2c0410') * .8, hexc('d0203a') * 1.0, PLAGUE, .95 + .6 * b + burst, 6, 1, .85, .05)
    for x, y, b0, up, dx, s, p in SPORES:
        q = (b0 + ph) % 1
        X, Y = x + dx * q + 8 * math.sin(q * 6 + p), y - up * q ** .85
        rr = (L.X - X) ** 2 + (L.Y - Y) ** 2
        L.add(heat((np.exp(-rr / s ** 2) * 1.5 + np.exp(-rr / (s * 3.4) ** 2) * .16) * math.sin(math.pi * q) ** .6 * (.7 + .5 * b) * e, PLAGUE))


def eyes(L, ph, e):
    """his eyes burn; the light is dragged back like two threads"""
    x, y = FACE
    for i, (dx, dy) in enumerate(((0, 0), (9, 3))):
        k = np.linspace(0, 1, 24)
        p = np.stack([x + dx - 46 * k, y + dy - 4 * k - 5 * np.sin(k * 5 - TAU * ph + i) * k], 1)
        ok, u, d = L.path(p, 6)
        L.add(heat(np.exp(-(d / (1.9 * (1 - u) + .3)) ** 2) * ok * (1 - u) ** 1.4 * 1.0 * e * (.7 + .4 * beat(ph)), PLAGUE))
        L.add(heat(np.exp(-(((L.X - x - dx) / 3.0) ** 2 + ((L.Y - y - dy) / 2.2) ** 2)) * 1.7 * e, PLAGUE))


def floor(B, ph, reach, e):
    b = beat(ph)
    rho = np.hypot(B.X, B.Y / FL)
    n = sample('cloud', B.X / 170, B.Y / 80, 5) * .6 + sample('ridge', B.X / 120, B.Y / 60, 4) * .4
    B.cover(sstep(reach + 8, reach * .55, rho + 34 * (n - .5)) * .58 * e, hexc('22030c') * .8)
    B.add((np.exp(-(rho / 92) ** 2) * (.13 + .22 * b) * e)[..., None] * RED)
    vessels(B, ph, reach, e)
    for o in (.10, .60):                                                       # each first beat sends a ring over the floor
        z = ((ph - o * 1.0) % 1) / .42
        if 0 < z < 1:
            shock(B, 0, 2, 34 + 104 * out3(z), 11 * (1 - z) + 2, .72 * (1 - z) ** 1.3 * e * clamp(z * 6), ph * 0 + z * .3, PLAGUE, FL, 4)


def fever(ts, px=1.25):
    for t in ts:
        B, L = HD(370, 330, 190, 258, px), HD(370, 330, 190, 258, px)
        ph = t / T0
        floor(B, ph, 158, 1.0)
        back(B, L, ph, 1.0)
        eyes(L, ph, 1.0)
        yield B, L


def onset(ts, px=1.25):
    """origin = his feet. He draws the plague in, his heart stops for a moment, then it breaks out of him"""
    r = random.Random(8)
    GO = .42
    inn = [(r.uniform(0, TAU), r.uniform(110, 240), r.uniform(0, .22), r.uniform(.25, .9), r.uniform(-.9, .9)) for _ in range(230)]
    sp = Spray(170, 4, (90, 430), (.3, .85), size=(.25, .9), born=(GO, GO + .1), grav=70, flat=.95, spread=(40, 20))
    dst = T.Dust(36, 6, 70, 130, (14, 28), (.55, 1.0), FL, 30)
    for t in ts:
        B, L = HD(500, 370, 250, 280, px), HD(500, 370, 250, 280, px)
        q = t - GO
        hit = math.exp(-(q / .05) ** 2) if q < 0 else math.exp(-q / .13)
        pre = smooth(clamp(t / GO)) * (q < 0)
        e = smooth(prog(q, 0, .30))
        ph = (t - ON) / T0
        it = []
        for a, d, b, w, bend in inn:
            z = (t - b) / .22
            if 0 < z < 1:
                f = lambda s: (-6 + math.cos(a + bend * s) * d * (1 - s ** 1.7), -84 + math.sin(a + bend * s) * d * .8 * (1 - s ** 1.7))
                it.append((*f(max(0, z - .15)), *f(z), w, z ** .6))
        sparks(B, it, PLAGUE, 1.5)
        B.add(heat(np.exp(-(((B.X + 8) / 58) ** 2 + ((B.Y + 92) / 46) ** 2)) * .8 * pre, PLAGUE))
        rays(B, -6, -88, 250, 1.6 * hit * (q > -.03), t * .6, PLAGUE, 6, inner=.07, n=1.2)
        floor(B, ph, 158 * out3(clamp(q / .32)) + .01, e)
        T.puffs(B, dst.at(q, front=False, alpha=.62), hexc('4a1428') * .85, glow=.24, stops=PLAGUE)
        for i, (x, y, w, k, ln) in enumerate(CAPS):                             # the caps on his back shoot up and burst
            u = clamp((q - .015 * i) / .14)
            pop = .34 + .05 * i
            if u > 0 and q < pop + .14:
                g = clamp((q - pop) / .14)
                sw = smooth(prog(q, pop - .2, pop))
                toad(B, x, y + 26, w * u ** .55 * (1 + .16 * math.sin(math.pi * u) + .18 * sw), k, max(sw, .4), ln, 1 - g)
            if q > pop:
                s = q - pop
                L.add(heat(np.exp(-(((L.X - x - ln * 30) / (w * (1 + 2.4 * s))) ** 2 + ((L.Y - y + w) / (w * .9 * (1 + 2 * s))) ** 2)) * (.15 + 1.1 * sample('cloud', (L.X - x) / (50 + 150 * s), (L.Y - y) / (50 + 150 * s), i) ** 2) * 1.2 * math.exp(-s * 8), PLAGUE))
        back(B, L, ph, e, .9 * hit * (q > 0))
        eyes(L, ph, max(e, .6 * pre))
        for b, s in ((0, 1.0), (.10, .7), (.22, .45)):
            z = clamp((q - b) / .6)
            if 0 < z < 1:
                shock(L if b == 0 else B, 0, 2, 30 + 210 * out3(z), 24 * (1 - z) + 3, 1.9 * s * (1 - z) ** 1.3, t, PLAGUE, FL, 3)
        T.puffs(L, dst.at(q, front=True, alpha=.45), hexc('4a1428') * .85, glow=.2, stops=PLAGUE)
        flare(L, 4, -92, 190, 1.4 * hit * (q > -.03), PLAGUE, (0, math.pi / 2))
        sparks(L, sp.at(t, -4, -86), PLAGUE, 1.7)
        yield B, L


JOBS = {
    'hollow-maw-fever-on': T.job(onset, ON, 24),
    'hollow-maw-fever': T.job(fever, T0, 20),
}
