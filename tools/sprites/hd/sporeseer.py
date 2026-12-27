"""Spore Seer, F8-10. Spore Burst — a lantern mushroom of light swells over his raised staff while the spores of the wood run into it. Over the
hero he has marked the same cap opens as high as a tree, a ring of little lights comes up round the feet and everything bursts into glowing dust;
some of it stays in the air for as long as the haze lasts. His plain shot is a small lantern of the same kind."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from vapor import plume

FL = .38
T0 = 1.6
TEAL, SEA, AMBER, PALE, INK = hexc('2fe0b8'), hexc('0c6a5a'), hexc('ffb84a'), hexc('f4ffe8'), hexc('031613')
GLOW = [(0, TEAL * 0), (.10, SEA * .45), (.32, SEA * .8 + TEAL * .22), (.70, TEAL * 1.15), (1.15, TEAL * 1.5 + AMBER * .5), (1.9, AMBER * 1.4 + PALE * 2.2), (3.2, PALE * 7)]
HONEY = [(0, AMBER * 0), (.12, hexc('5a2c04') * .7), (.36, AMBER * .55), (.75, AMBER * 1.4), (1.3, AMBER * 2.2 + PALE * .5), (2.1, AMBER * 2 + PALE * 3), (3.2, PALE * 7)]


class HD(kit.HD):
    burn = (.10, .15, .10)


def cap(L, x, y, w, ph, e=1.0, light=0.0, high=.92, f=.26, gone=0.0, seed=1, body=.62, tails=0.0):
    """a mushroom cap of light seen a little from below: a clear dome with ribs and spots, honey-coloured gills under it. (x, y) = the middle of its rim"""
    if w < 2 or e <= .01:
        return
    sl = window(L, (x - w * 1.75, y - w * (high + .75)), (x + w * 1.75, y + w * (f + .75)))
    if sl is None:
        return
    X, Y = (L.X[sl] - x) / w, (L.Y[sl] - y) / w
    px = 1 / (w * L.k)
    wob = 1 + .035 * np.sin(np.arctan2(Y / f, X) * 6 + TAU * ph + seed)
    q = np.sqrt(np.clip(1 - (X / wob) ** 2, 0, 1))
    top = -high * q ** .82
    n = sample('fine', L.X[sl] / 80, L.Y[sl] / 80, seed + 3)
    left = sstep(gone * 1.2 - .12, gone * 1.2 + .06, n) if gone else 1.0
    dome = np.clip((Y - top) / px * .7 + .5, 0, 1) * np.clip((f * q - Y) / px * .7 + .5, 0, 1) * (np.abs(X) < wob) * left
    k = np.clip((Y - f * q) / np.minimum(top - f * q, -1e-3), 0, 1)              # 0 at the near rim, 1 at the crown
    fr = np.clip(1 - np.sqrt(np.clip(1 - np.maximum(np.abs(X / wob) ** 2.2, k ** 3), 0, 1)), 0, 1)
    lam = np.clip(.55 - .55 * X - .35 * (1 - k), .08, 1.2)
    cover(L, sl, dome * body * min(1, e * 1.4), INK + SEA * (.20 + .55 * lam)[..., None])
    lon = X / np.maximum(q * .0 + np.sqrt(np.clip(1 - (k * .98) ** 2, .02, 1)), .08)            # meridians
    ribs = np.exp(-(((lon * 3.2 + .5) % 1 - .5) / .10) ** 2) * (np.abs(lon) < 1.05)
    veil = sample('cloud', lon * .20 + seed * .2, k * .5 - ph, seed)
    spots = np.zeros_like(X)
    r = random.Random(seed)
    for i in range(11):
        a, kk, s = r.uniform(-.82, .82), r.uniform(.16, .90), r.uniform(.05, .115)
        cx = a * math.sqrt(max(0, 1 - kk * kk * .9))
        cy = f * math.sqrt(max(0, 1 - cx * cx)) + kk * (-high * max(0, 1 - cx * cx) ** .41 - f * math.sqrt(max(0, 1 - cx * cx)))
        spots = np.maximum(spots, np.clip((1 - np.hypot((X - cx) / s, (Y - cy) / (s * .72))) * s / px * .5, 0, 1) * (.6 + .4 * math.sin(TAU * ph + i * 2.1)))
    i = dome * (fr ** 1.5 * 1.15 + ribs * .20 * (1 - k) + .12 + .32 * veil ** 2 + spots * .95 + np.exp(-(((X + .34) / .20) ** 2 + ((k - .70) / .13) ** 2)) * .45)
    L.light[sl] += heat(i * e * (1 + 1.3 * light), GLOW)
    # the underside: gills run together in the middle
    rho, th = np.hypot(X, Y / f), np.arctan2(Y / f, X) / TAU
    under = np.clip((1 - rho) * f / px * .7 + .5, 0, 1) * left
    gill = .5 + .5 * np.cos(th * TAU * 34)
    cover(L, sl, under * .85 * min(1, e * 1.4), hexc('2a1604') + AMBER * (.16 * gill * rho)[..., None])
    L.light[sl] += heat(under * (.30 + .62 * gill ** 2 * rho + .9 * np.exp(-(rho / .34) ** 2)) * e * (.85 + 1.4 * light), HONEY)
    L.light[sl] += heat(np.exp(-((rho - 1) * f / .028) ** 2) * (np.abs(Y) < f * 1.2) * .75 * e * left * (1 - gone), GLOW)
    halo = np.exp(-(np.maximum(np.hypot(X, Y + high * .35) - .85, 0) / .15) ** 1.1) * (1 - np.clip(dome + under, 0, 1)) * (1 - gone) ** 2
    L.light[sl] += heat(halo * (.22 + .7 * light) * e, GLOW)
    if tails:
        for j in range(9):                                                     # threads hang from the rim and swing
            a = math.pi * (j + .5) / 9
            sx, sy = x + math.cos(a) * w * .92, y + math.sin(a) * w * f * .92
            ln = w * tails * (.55 + .35 * math.sin(j * 2.7) ** 2)
            u = np.linspace(0, 1, 16)
            p = np.stack([sx + w * .10 * np.sin(u * 4 - TAU * ph + j) * u, sy + ln * u], 1)
            ok, uu, d = L.path(p, 4)
            L.add(heat(np.exp(-(d / (.8 + .3 * uu)) ** 2) * ok * (1 - uu) ** .8 * .75 * e * (1 - gone), GLOW))
            L.add(heat(np.exp(-(((L.X - p[-1][0]) ** 2 + (L.Y - p[-1][1]) ** 2) / (1.7) ** 2)) * .9 * e * (1 - gone), HONEY))


def glowcap(L, x, y, h, w, ph, e, light=0.0, seed=1, lean=0.0, gone=0.0):
    """one of the little lights: a pale stem and a clear cap"""
    if e <= .03:
        return
    h, w = h * e, w * e
    k = np.linspace(0, 1, 14)
    p = np.stack([x + lean * h * k ** 1.5, y - h * k], 1)
    ok, u, d = L.path(p, w * .4 + 2)
    ww = w * (.20 + .10 * (1 - u) ** 2)
    m = np.clip((ww - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok * (1 - gone)
    L.cover(m, SEA * .35 + PALE * (.35 * np.clip(.5 - d / ww * .5, 0, 1) * (.4 + .6 * u))[..., None])
    L.add(heat(m * (.12 + .5 * u ** 3), GLOW))
    cap(L, x + lean * h, y - h, w, ph, 1.0, light, .85, .24, gone, seed, .80)


def motes(L, items, ph, e, stops=GLOW, gain=1.4):
    for x, y, r, b, up, sw, m, s in items:
        q = (b + ph * m) % 1
        X, Y = x + sw * math.sin(q * 5 + s), y - up * q
        rr = (L.X - X) ** 2 + (L.Y - Y) ** 2
        L.add(heat((np.exp(-rr / r ** 2) * gain + np.exp(-rr / (r * 3.4) ** 2) * .17) * math.sin(math.pi * q) ** .7 * e, stops))


# ------------------------------------------------------------------ the cast: 1.5 s
def flame_at(t):
    """the light of his staff: down for a moment, then held up"""
    u = smooth(prog(t, .14, .32))
    return 25 - 2 * u, -40 - 30 * u


def lantern(ts, px=1.5):
    r = random.Random(3)
    inn = [(r.uniform(-120, 130), r.uniform(-150, 8), r.uniform(.15, 1.1), r.uniform(.34, .55), r.uniform(-.8, .8), r.uniform(.9, 2.1)) for _ in range(70)]
    grove = [(-44, 3, 15, 7, .3, 2, -.3), (-58, -6, 10, 5, .5, 3, -.4), (42, 6, 13, 6.5, .42, 4, .3), (55, -4, 17, 8, .62, 5, .25), (-26, 10, 9, 4.6, .7, 6, -.1), (24, 12, 8, 4.4, .82, 7, .15), (70, 7, 9, 4.6, .9, 8, .4)]
    for t in ts:
        B, L = HD(270, 250, 125, 215, px), HD(270, 250, 125, 215, px)
        k = smooth(clamp(t / 1.35))
        fx, fy = flame_at(t)
        B.add(heat(np.exp(-((B.X / 74) ** 2 + ((B.Y - 3) / 26) ** 2)) * (.16 + .16 * k) * clamp(t * 4), GLOW))
        for x, y, h, w, b, sd, ln in sorted(grove, key=lambda q: q[1]):         # his own ground answers
            u = clamp((t - b) / .22)
            glowcap(B if y < 5 else L, x, y, h, w, t / T0, out3(u) * (1 + .15 * math.sin(math.pi * u)), .25 * k, sd, ln)
        g = smooth(clamp((t - .28) / 1.05))
        w = 34 * g ** .8 * (1 + .03 * math.sin(t * 11))
        cy = fy - 12 - 16 * g
        L.add(heat(np.exp(-(((L.X - fx) / (16 + 26 * g)) ** 2 + ((L.Y - cy + 6) / (16 + 26 * g)) ** 2)) * (.18 + .16 * k), GLOW))
        cap(L, fx, cy, w, t / T0, min(1, g * 3), .35 * smooth(prog(t, 1.15, 1.48)), .95, .25, 0, 3, .62, .62)
        L.add(heat(np.exp(-(((L.X - fx) / 3.4) ** 2 + ((L.Y - fy - 1) / 5.0) ** 2)) * (1.0 + .5 * k) * clamp(t * 5), HONEY))
        for x, y, b, lf, bend, s in inn:
            z = (t - b) / lf
            if 0 < z < 1:
                q = z ** 1.7
                dx, dy = fx - x, cy - 6 - y
                X, Y = x + dx * q - dy * bend * .5 * q * (1 - q), y + dy * q + dx * bend * .5 * q * (1 - q)
                rr = (L.X - X) ** 2 + (L.Y - Y) ** 2
                L.add(heat((np.exp(-rr / (s * (1.15 - .5 * z)) ** 2) * 1.5 + np.exp(-rr / (s * 3.2) ** 2) * .16) * math.sin(math.pi * min(1, z * .92 + .08)) ** .5, GLOW if s > 1.3 else HONEY))
        if t > 1.2:
            flare(L, fx, cy - 6, 90 * prog(t, 1.2, 1.48), .9, GLOW, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ on the hero he marked
RING = [(math.cos(a) * 46, math.sin(a) * 46 * FL + 2, 13 + 6 * ((i * 5) % 3), 6.4 + 1.3 * ((i * 7) % 3), i) for i, a in enumerate(TAU * (np.arange(9) + .35) / 9)]
_r = random.Random(12)
DUST = [(_r.uniform(-math.pi, .1), _r.uniform(50, 230), _r.uniform(.45, 1.05), _r.uniform(.9, 2.3), _r.uniform(0, .10), _r.uniform(0, 6), _r.random() < .3) for _ in range(90)]


def burst(ts, px=1.5):
    """origin = the feet; it goes off at 0"""
    sp = Spray(70, 5, (90, 330), (.18, .5), size=(.25, .9), born=(0, .05), grav=30, flat=1)
    for t in ts:
        B, L = HD(280, 270, 140, 215, px), HD(280, 270, 140, 215, px)
        hit = math.exp(-t / .07)
        out = 1 - smooth(prog(t, .72, 1.08))
        B.cover(np.exp(-(np.hypot(B.X / 60, (B.Y - 2) / (60 * FL)) ** 4)) * .40 * out, INK)
        B.add(heat(np.exp(-((B.X / 62) ** 2 + ((B.Y - 3) / 24) ** 2)) * (.34 + .8 * hit) * out, GLOW))
        rays(B, 0, -42, 135, 1.3 * hit, t, GLOW, 5, inner=.05, n=1.1)
        for x, y, h, w, i in sorted(RING, key=lambda q: q[1]):
            u = clamp((t - .02 - .018 * i) / .16)
            g = clamp((t - .74 - .02 * i) / .20)
            glowcap(B if y < 2 else L, x, y, h, w, t / T0 + i * .3, out3(u) * (1 + .25 * math.sin(math.pi * u)), .9 * math.exp(-max(0, t - .05) * 5) + .15, i + 2, x / 260, g)
        # the great cap: it springs open over the head and is gone in a cloud of light
        g = out3(clamp(t / .20))
        gone = smooth(prog(t, .24, .62))
        w = 24 + 30 * g + 9 * gone
        cap(L, 0, -88 - 10 * g - 10 * gone, w, t / T0, clamp(t / .03) * (1 - .4 * gone), 1.1 * hit + .25, .86, .27, gone, 3, .50 * (1 - gone), .75 * g)
        z = clamp(t / .42)
        if z < 1:
            shock(L, 0, 0, 20 + 78 * out3(z), 15 * (1 - z) + 2, 1.7 * (1 - z) ** 1.3, t, GLOW, FL, 4)
        L.add(heat(np.exp(-((L.X / 26) ** 2 + ((L.Y + 40) / 34) ** 2)) * .55 * hit, GLOW))
        flare(L, 0, -44, 120, 1.3 * hit, GLOW, (0, math.pi / 2))
        for a, v, lf, s, b, p, am in DUST:                                     # glowing dust that hangs in the air
            q = (t - b) / lf
            if 0 < q < 1:
                d = v * (1 - math.exp(-3.4 * q * lf)) / 3.4
                X, Y = math.cos(a) * d + 7 * math.sin(q * 4 + p), -52 + math.sin(a) * d * 1.1 + 22 * q * q
                rr = (L.X - X) ** 2 + (L.Y - Y) ** 2
                L.add(heat((np.exp(-rr / s ** 2) * 1.6 + np.exp(-rr / (s * 3.4) ** 2) * .20) * (1 - q) ** .7, HONEY if am else GLOW))
        sparks(L, sp.at(t, 0, -46), GLOW, 1.6)
        yield B, L


_r = random.Random(18)
HANG = [(_r.uniform(-34, 34), _r.uniform(-34, 4), _r.uniform(1.0, 2.1), _r.random(), _r.uniform(26, 74), _r.uniform(3, 11), 1, _r.uniform(0, 6)) for _ in range(20)]
HANG2 = [(_r.uniform(-30, 30), _r.uniform(-20, 4), _r.uniform(.9, 1.5), _r.random(), _r.uniform(30, 70), _r.uniform(3, 9), 1, _r.uniform(0, 6)) for _ in range(7)]


def haze(ts, px=1.5):
    """stays with the hero while the haze lasts"""
    for t in ts:
        ph = t / T0
        B, L = HD(130, 160, 65, 130, px), HD(130, 160, 65, 130, px)
        rho = np.hypot(B.X, (B.Y - 2) / FL)
        n = sample('cloud', B.X / 90 + ph, B.Y / 40, 5)
        B.add(heat(np.exp(-(rho / 32) ** 2) * (.18 + .4 * n ** 2), GLOW))
        plume(B, 0, 4, 84, 22, 30, 4, ph, .75, INK, SEA * 1.3, GLOW, .35, 5, 1, .42, .02, 60)
        for i, a in enumerate((2.6, .35, 4.4)):
            glowcap(B if math.sin(a) < 0 else L, math.cos(a) * 29, math.sin(a) * 29 * FL + 2, 9 + 2 * i, 4.8 + .5 * i, ph, 1, .15 + .2 * (1 + math.sin(TAU * ph + i * 2)), i + 3, math.cos(a) * .2)
        motes(L, HANG, ph, 1.0)
        motes(L, HANG2, ph, 1.0, HONEY)
        yield B, L


def shot(idx, n=8, px=2.0):
    """origin = the middle of the lantern"""
    r0 = random.Random(2)
    tr = [(r0.uniform(0, 1), r0.uniform(-7, 7), r0.uniform(.8, 1.8), r0.random() < .35) for _ in range(26)]
    for i in idx:
        L = HD(170, 70, 120, 36, px)
        e = .35 if i == n - 1 else 1.0
        t = i * .05
        ln = 26 + 60 * min(1, i / 4)
        s = np.clip(-L.X / ln, 0, 1.2)
        nz = sample('ridge', -L.X / 150 - t * 2.4, L.Y / 50 + .3, 5)
        b = (L.X < 2) * np.exp(-((L.Y + 2) / (4.5 + 5 * s)) ** 2 * 1.4) * np.clip(1 - s, 0, 1) ** 1.1
        L.cover(b, INK, .45 * e)
        L.add(heat(b * (.22 + 1.2 * nz ** 1.6) * e, GLOW))
        for q0, y, sz, am in tr:
            q = (q0 + t * 2.2) % 1
            X, Y = -ln * 1.15 * q, y * (.4 + q) + 2 * math.sin(q * 9 + y)
            rr = (L.X - X) ** 2 + (L.Y - Y) ** 2
            L.add(heat((np.exp(-rr / sz ** 2) * 1.4 + np.exp(-rr / (sz * 3) ** 2) * .15) * (1 - q) * e, HONEY if am else GLOW))
        if e == 1:
            cap(L, 0, 2, 13.5, i / 8, 1, .35, .95, .28, 0, 3, .70, .5)
            flare(L, 0, -2, 34, .55, GLOW, (0, math.pi / 2))
        else:
            rays(L, 0, 0, 24, .8, t, GLOW, 3)
        yield L


JOBS = {
    'spore-seer-lantern': T.job(lantern, 1.5, 20),
    'spore-seer-burst': T.job(burst, 1.1, 24),
    'spore-seer-haze': T.job(haze, T0, 15),
    'spore-seer-shot': dict(fn=shot, ts=list(range(8)), ms=50, sym=True),
}
