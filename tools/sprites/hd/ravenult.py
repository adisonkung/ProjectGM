"""Raven's Ultimate, Executioner's Descent — a giant axe of shadow steel gathers at the apex, falls with him and splits the floor."""
import math
import random

import cv2
import numpy as np

import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, arc, blade, clamp, cracks, curve, fire, flare, from_height, heat, hexc, metal, out3, prog, rays, relit, rocks, sample,
                 shape, shock, smoke, smooth, sparks, spike, sstep)
from raven import BLOOD, FIRE, HOT, PALE, RED, WINE


class HD(kit.HD):
    burn = (.20, .055, .035)


STRIKE, HIT = .28, .46                                 # from the apex (FINAL_ANTICIPATION) to the damage
ROOT = ((0.0, -92.9), (0.22, -89.8), (0.28, -80), (0.325, -72.2), (0.37, -56.3), (0.415, -34.9), (0.46, 0))
SHARD = (WINE * .8, FIRE)
F = 1 / 30
Q = 3.4                                                # sprite px per axe unit
SW, SH, PX, PY = 190, 150, 14, 74                      # sprite in axe units, pivot (the grip) inside it


def pose(t):
    y = float(np.interp(t, [r[0] for r in ROOT], [r[1] for r in ROOT]))
    s = prog(t, STRIKE - .03, HIT)
    a = math.radians(-168 - 14 * smooth(prog(t, 0, STRIKE)) + 177 * s ** 1.7)
    return (6 - 48 * s ** 2, y - 46 + 4 * s), a


_AXE = None


def axe_sprite():
    """bearded great axe, haft along +x, edge toward +y: normals, silhouette and a map of (edge, runes, blade)"""
    global _AXE
    if _AXE is None:
        W, H = int(SW * Q), int(SH * Q)
        T = lambda p: (np.asarray(p, np.float32) + (PX, PY)) * Q
        edge = curve([(76, 62), (90, 68), (112, 71), (136, 68), (160, 57), (170, 44)], 60)
        blade_p = np.concatenate([edge, curve([(170, 44), (158, 38), (146, 24), (139, 6)], 24), curve([(101, 6), (98, 22), (88, 40), (76, 62)], 24)])
        back = np.concatenate([curve([(104, -5), (106, -20), (97, -36), (112, -50)], 24), curve([(112, -50), (118, -40), (124, -34), (131, -46)], 18),
                               curve([(131, -46), (135, -30), (133, -18), (137, -5)], 24)])
        Ab, Ak = shape((W, H), [T(blade_p)]), shape((W, H), [T(back)])
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        ax, ay = x / Q - PX, y / Q - PY
        hw = 3.4 + .7 * np.cos(ax * .9) * (ax < 70) * (ax > 4)                                    # wrapped grip
        haft = np.clip((hw - np.abs(ay)) * Q + .5, 0, 1) * sstep(-3, -2, ax) * (1 - sstep(152, 153, ax))
        col = np.clip((8.5 - np.abs(ay)) * Q + .5, 0, 1) * np.clip((21 - np.abs(ax - 120)) * Q + .5, 0, 1)
        d_edge = np.full((H, W), 1e3, np.float32)
        e = T(edge)
        m = np.ones((H, W), np.uint8)
        cv2.polylines(m, [np.round(e).astype(np.int32)], False, 0, 1)
        d_edge = cv2.distanceTransform(m, cv2.DIST_L2, 5) / Q
        dist = lambda A: cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5) / Q
        db, dk = dist(Ab), dist(Ak)
        h = np.zeros((H, W), np.float32)
        h = np.maximum(h, (np.minimum(d_edge * .34, 5.2) + 1.6 * sstep(0, 1.6, db) + 1.3 * (sstep(12, 13.2, d_edge) - sstep(16, 17, d_edge))) * (Ab > .5))
        h = np.maximum(h, np.minimum(dk * .8, 5) * (Ak > .5))
        h = np.maximum(h, (np.sqrt(np.clip(hw ** 2 - ay ** 2, 0, None)) * 1.0 + .3) * (haft > .5))
        h = np.maximum(h, (np.sqrt(np.clip(8.5 ** 2 - ay ** 2, 0, None)) * .75 + 2 + .8 * np.cos((ax - 120) * .9)) * (col > .5))
        h += .35 * sample('fine', x / 300, y / 300, 2) + .55 * (sample('cloud', x / 700, y / 700, 7) > .82)          # chips
        # veins of blood light: three carved lines that fan out from the collar toward the edge
        ru = np.zeros((H, W), np.uint8)
        for a, b, c in (((110, 9), (106, 26), (95, 46)), ((120, 9), (121, 30), (122, 54)), ((130, 9), (138, 28), (150, 45)), ((116, -8), (112, -22), (112, -40))):
            p = curve([a, b, c], 30)
            for i in range(29):
                cv2.line(ru, *[tuple(int(v) for v in np.round(T(q) * 16)) for q in (p[i], p[i + 1])], 255, max(1, int(Q * 1.9 * math.sin(math.pi * (i + 3) / 34))), cv2.LINE_AA, 4)
        for i in range(5):
            c = T((120 + 9 * math.cos(i * TAU / 5 - .3), 26 + 8 * math.sin(i * TAU / 5 - .3)))
            cv2.circle(ru, tuple(int(v) for v in c), int(Q * 1.1), 255, -1, cv2.LINE_AA)
        ru = ru.astype(np.float32) / 255 * np.maximum(Ab, Ak)
        h -= ru * 1.2
        A = np.maximum.reduce([Ab, Ak, haft, col])
        N = from_height(cv2.GaussianBlur(h * Q, (0, 0), 1.2))
        E = np.dstack([np.exp(-d_edge / 1.5) * Ab, ru, Ab, haft * (1 - col) * (1 - np.maximum(Ab, Ak))]).astype(np.float32)
        _AXE = N, A, E
    return _AXE


def axe(L, piv, a, k, t, alpha=1.0, glow=1.0, erode=0.0, shiftdown=False):
    N, A, E = axe_sprite()
    off = np.array([SW / 2 - PX, SH / 2 - PY]) * k
    c = np.array(piv) + np.array([off[0] * math.cos(a) - off[1] * math.sin(a), off[0] * math.sin(a) + off[1] * math.cos(a)])
    body = metal(hexc('3b2b3a'), RED * 1.3, (c[0], c[1] + 30), np.array([.55, .42, .55]), 1.1, rim=RED * .8 + HOT * .1, wear=.5, reach=120)

    def shade(n, X, Y, e):
        ed, ru, bl, hf = (e[..., i] for i in range(4))
        v = sample('ridge', X / 120, Y / 120 - t * 1.2, 5)
        i = (ed * 3.4 + ru * (1.3 + 1.8 * v) + bl * v ** 2.2 * .55) * glow
        return body(n, X, Y) * (1 - .4 * hf[..., None]), heat(i, FIRE)
    m = None
    if erode > 0:
        def m(X, Y):
            z = sample('fine', X / 120, Y / 120 + t * .6, 8) * .7 + sample('cloud', X / 200, Y / 200, 4) * .3 + (.35 * (Y - piv[1]) / 120 if shiftdown else 0)
            return sstep(erode * 1.25 - .10, erode * 1.25 + .06, z)
    relit(L, N, A, c[0], c[1], k / Q, a, shade, alpha, mask=m, extra=E)
    if erode > 0:                                      # the torn border burns
        pass
    return c


def fall(ts, px=2.0):
    """origin = Raven's feet; from the apex to the damage"""
    w, h, ox, oy = 470, 420, 225, 355
    sp = Spray(80, 3, (30, 150), (.18, .42), born=(0, .40), grav=-40, flat=1, spread=(50, 40))

    def feed(f, t):
        piv, a = pose(t)
        k = .78 + .34 * smooth(clamp(t / .24))
        for u, v, r in ((92, 40, 17), (122, 48, 20), (152, 36, 16), (120, -26, 14)):
            x, y = piv[0] + k * (u * math.cos(a) - v * math.sin(a)), piv[1] + k * (u * math.sin(a) + v * math.cos(a))
            m = np.exp(-(((f.X - x) ** 2 + (f.Y - y) ** 2) / r ** 2))
            f.splat(m * .5, .10, .55 if t < STRIKE else .9, None, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=260, cool=5, fade=2.2, churn=1500, swirl=14), feed)
    rng = random.Random(5)
    thr = [(rng.uniform(0, TAU), rng.uniform(95, 165), rng.uniform(1.0, 2.2)) for _ in range(18)]
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        piv, a = pose(t)
        g = smooth(clamp(t / .22))
        k = .78 + .34 * g
        c = np.array(piv) + k * np.array([120 * math.cos(a) - 24 * math.sin(a), 120 * math.sin(a) + 24 * math.cos(a)])
        L.add((np.exp(-(((L.X - c[0]) / 90) ** 2 + ((L.Y - c[1]) / 90) ** 2) * 1.8) * (.12 + .34 * math.sin(math.pi * clamp(t / .28))))[..., None] * RED)
        smoke(L, fl, hexc('0c0209'), WINE * 1.6, .78, 1.0)
        fire(L, fl, FIRE, .55, t, 1.8)
        for i, (an, r, sp_) in enumerate(thr):                                 # threads of blood light reeled into the shape
            v = clamp(t / .27 - i * .016)
            if not 0 < v < 1:
                continue
            q = np.linspace(0, min(1, v / .36), 26)
            uu = v - q * .35
            rr = r * (1 - uu) ** 1.6
            p = np.stack([c[0] + np.cos(an + sp_ * uu) * rr, c[1] + np.sin(an + sp_ * uu) * rr * .85], 1)
            if np.ptp(p[:, 0]) + np.ptp(p[:, 1]) < 2:
                continue
            ok, ku, d = L.path(p, 7)
            L.add(heat(np.where(ok, np.exp(-(d / (1.3 * (1 - ku) + .2)) ** 2) * (1 - ku) * sstep(0, .06, ku), 0) * math.sin(math.pi * v) * 1.7, FIRE))
        if t > STRIKE - .02:                                                     # the swept edge
            piv0, a0 = pose(max(STRIKE - .03, t - .10))
            span = max(.12, a - a0) * 1.35
            arc(L, piv[0], piv[1], 176 * k, a + .36, span, 96 * k, 1.25, t, FIRE, (WINE, BLOOD * .7), 3, edge=3.0, drift=2.0)
        axe(L, piv, a, k, t, 1.0, .75 + .7 * math.exp(-abs(t - .24) * 16) + .5 * prog(t, STRIKE, HIT), 1 - g if g < 1 else 0)
        e = math.exp(-abs(t - .23) * 26)
        gx, gy = piv[0] + k * (166 * math.cos(a) - 48 * math.sin(a)), piv[1] + k * (166 * math.sin(a) + 48 * math.cos(a))
        flare(L, gx, gy, 90, 2.2 * e, FIRE, (0, math.pi / 2))
        sparks(L, sp.at(t, c[0], c[1]), FIRE, 2.2)
        yield L


def crater(ts, px=2.0):
    """origin = the ground under the target: the floor splits, blood light wells up, then it cools"""
    w, h, ox, oy = 460, 230, 230, 115
    fl = .4
    rub = random.Random(8)
    stones = sorted([(rub.uniform(0, TAU), rub.uniform(.45, 1.15), rub.uniform(3.5, 10), rub.randrange(6), rub.random()) for _ in range(44)], key=lambda q: math.sin(q[0]) * q[1])
    for t in ts:
        L = HD(w, h, ox, oy, px)
        end = 1 - smooth(prog(t, .92, 1.38))
        hit = math.exp(-t * 4)
        rho = np.hypot(L.X / 150, L.Y / 54)
        n = sample('fine', L.X / 170, L.Y / 62, 3)
        # scorched, sunken floor
        L.cover(sstep(1.02, .30, rho + (n - .5) * .5) * out3(clamp(t / .1)), np.array([.012, .006, .009], np.float32) + .02 * n[..., None] * np.array([1, .7, .8]), .72 * end)
        L.add((np.exp(-(rho / .82) ** 2) * (1.0 * hit + .24 * end) * (.35 + .95 * n))[..., None] * RED)
        u = clamp(t / .14)
        cracks(L, 0, 0, 178, u, (1.7 * hit + .55 * end), FIRE, 17, 11, flat=fl, width=4.2, dark=end)
        cracks(L, 0, 0, 120, u, (1.2 * hit + .35 * end), FIRE, 5, 8, flat=fl, width=2.2, dark=end * .8)
        for i in range(2):
            z = clamp((t - .05 * i) / (.46 + .1 * i))
            if 0 < z < 1:
                shock(L, 0, 0, 30 + (170 - 30 * i) * out3(z), 26 * (1 - z) + 3, (2.0 - .6 * i) * (1 - z) ** 1.5, t, FIRE, flat=fl, seed=5 + i)
        it = []
        for a, r, s, kd, po in stones:                                          # slabs heaved up around the rim
            up = 9 * math.sin(math.pi * clamp(t / .22)) * (1.3 - r * .5)
            it.append((math.cos(a) * r * 128, math.sin(a) * r * 128 * fl - up - s * .3, s * out3(clamp(t / .07)), kd, po, end, .55 * hit + .12))
        rocks(L, it, np.array([.95, .8, .9]), RED * (1.6 * hit + .8), (0, 0, 10), rim=RED * (.9 * hit + .35))
        yield L


def quake(ts, px=2.0):
    """origin = the ground under the target: the axe stands in the floor and burns to shreds, blood shards and stone fly up"""
    w, h, ox, oy = 480, 380, 235, 315
    piv, a = pose(HIT)
    sp = Spray(260, 5, (140, 560), (.26, .74), a=(math.pi * .98, math.pi * 2.02), born=(0, .05), grav=320, spread=(40, 6))
    st = Debris(46, 9, (140, 460), (3.5, 11), a=(-math.pi + .2, -.2), spread=90, born=(0, .04), grav=380)
    rng = random.Random(31)
    shards = [(x, rng.uniform(-13, 15), rng.uniform(95, 200) * (1 - abs(x) / 230), rng.uniform(10, 18)) for x in (rng.uniform(-135, 135) for _ in range(15))]
    shards.sort(key=lambda q: q[1])

    def feed(f, t):
        if t < .10:
            m = np.exp(-((f.X / 105) ** 2 + ((f.Y + 4) / 14) ** 2)) * sstep(.2, .7, sample('fine', f.X / 170, .4 + t, 2))
            f.splat(m * .8, .30, 1.1, f.X * 3.6, -620 * np.exp(-(f.X / 80) ** 2) - 60)
        if .10 < t < .46:                                                       # the axe smoulders away
            m = np.exp(-(((f.X + 10) / 70) ** 2 + ((f.Y + 34) / 40) ** 2)) * sstep(.55, .85, sample('fine', f.X / 120, f.Y / 120 - t, 4))
            f.splat(m * .5, .05, .9, None, None)
    sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=760, cool=3.8, fade=1.5, churn=1900, swirl=15), feed)
    for t in ts:
        L = HD(w, h, ox, oy, px)
        fl = sm.to(t)
        hit = math.exp(-t * 6)
        L.add((np.exp(-((L.X / 125) ** 2 + ((L.Y + 40) / 95) ** 2) * 1.6) * .7 * hit)[..., None] * RED)
        smoke(L, fl, hexc('0c0209') * 1.6, WINE * 2.2 + BLOOD * .25, .80 * (1 - smooth(prog(t, .5, .8))), .7 + 1.8 * hit)
        fire(L, fl, FIRE, .95, t, 1.6)
        d = smooth(prog(t, .10, .50))
        if d < 1:
            axe(L, (piv[0] - 78, piv[1]), a, 1.12, t, 1.0, 1.0 + 1.4 * hit + d, d, True)
        for i, (x, y, hh, wd) in enumerate(shards):
            v = t - .015 - abs(x) * .0007
            if v <= 0:
                continue
            up, gone = out3(clamp(v / .10)), smooth(prog(v, .17, .46))
            if gone < 1:
                spike(L, x, y, hh * up * (1 + .1 * gone), wd * (1 - .5 * gone), x * .30 * up, t, i + 1, SHARD, 1.25 * (1 - .4 * gone), gone)
        c = 1 - prog(t, 0, .20)
        rays(L, 0, -8, 180, 1.5 * c ** 1.5, t, FIRE, 12, .72)
        flare(L, 0, -8, 230, 2.8 * c ** 2, FIRE, (0, math.pi / 2))
        rocks(L, st.at(t, 0, -4, 6, (.56, .78)), np.array([1.0, .85, .95]), RED * (2.6 * hit + .7), (0, -10, 20), rim=RED * 1.3 * math.exp(-t * 2.5))
        sparks(L, sp.at(t, 0, -4, 22), FIRE)
        yield L


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
JOBS = {
    'raven-ult-axe': dict(fn=fall, ts=S(0, HIT, HIT / 14), ms=HIT * 1000 / 14),
    'raven-ult-crater': dict(fn=crater, ts=S(0, 1.4), ms=1000 / 30),
    'raven-ult-quake': dict(fn=quake, ts=S(0, .8), ms=1000 / 30),
}
