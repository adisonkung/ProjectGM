"""Six more code-drawn skill effects (user 2026-12-22: "ทำทั้ง 6 สกิล"), same kit and look as vfx_ref_samples.py.

  tangxun   S1 Piercing Fang          jade wind winds into a fang at his hand, drills through the line, bites every unit
  tangxun   S2 Severing Chain         blades 1 / 2 nail a jade chain to the target and tie it, blade 3 cuts it apart
  raven     Ult Executioner's Descent a giant shadow axe follows his swing, the ground splits open in blood light
  yuezheng  S2 Tiger Gate Ram         a crimson-gold flame tiger leaps out of the shield and bites
  kael      S1 Sundering Edge         an armour plate is split in two, its halves fall away
  kael      S2 Relentless Cross       the first cut keeps burning, the second closes the cross, then it bursts

Coordinates: atlas px around each effect's origin (x forward, y down). Baked by vfx_ref_bake.py.
"""
import math
import random

import cv2
import numpy as np

from vfx_kit import Layer, bolt, clamp, curve, out3, prog, rgb, smooth

TAU = 2 * math.pi
WHITE = rgb('ffffff')
SPAN = 320                                         # tethers are authored four cells long and stretched to the real distance


def at(o, *pts):
    return [(o[0] + x, o[1] + y) for x, y in pts]


def turn(p, a):
    p = np.asarray(p, np.float32)
    c, s = math.cos(a), math.sin(a)
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c], -1)


def shaded(L, p, w, stops, mask=1.0, glow=None, blur=2.0):
    """one stroke in nested colours [(width factor, colour, alpha)]"""
    if glow is not None:
        L.over(L.blur(L.ribbon(p, np.asarray(w) * 1.7 + 1), blur) * mask, glow, 0.75)
    for f, c, a in stops:
        L.over(L.ribbon(p, np.asarray(w) * f) * mask, c, a)


def flash(L, x, y, r, f, stops, n=8, a0=0.2, flat=0.75):
    """a contact star: tapered rays around a small hot core, soft at the edge"""
    if f <= 0:
        return
    for i in range(n):
        a = a0 + i * TAU / n
        ln = r * (1.15 if i % 2 else 0.72) * (0.45 + 0.55 * f)
        k = np.linspace(0, 1, 16)
        p = np.stack([x + np.cos(a) * ln * k, y + np.sin(a) * ln * k * flat], 1)
        w = r * 0.24 * f * (1 - k) ** 0.8
        L.over(L.ribbon(p, w * 1.5), stops[0], 0.8)
        L.over(L.ribbon(p, w), stops[1])
        L.over(L.ribbon(p, w * 0.45), stops[2])
    m = L.blob(x, y, r * 0.62, r * 0.62 * flat, 1.6) * f
    L.over(m, stops[1], 0.9)
    L.over(np.clip(m * 1.8 - 0.55, 0, 1), stops[2], 1)


# ================================================================== Tang Xun
T_INK, T_DEEP, T_JADE, T_MINT, T_PALE = rgb('04211d'), rgb('0a5a47'), rgb('1fb88a'), rgb('8ff5c9'), rgb('effff6')
WIND = ((1.45, T_INK, 0.75), (1.0, T_DEEP, 1), (0.72, T_JADE, 1), (0.30, T_MINT, 1))


def fang(L, tip, ln, h, a=0.0, alpha=1.0, down=1):
    """a carved jade fang, point at `tip`, laid back along angle a + 180 deg"""
    k = np.linspace(0, 1, 40)
    x = -ln * (1 - k)
    y = -down * h * 0.95 * (1 - k) ** 1.9
    p = turn(np.stack([x, y], 1), a) + np.array(tip)
    w = h * np.sin(np.pi / 2 * np.clip(k * 4.2 + 0.02, 0, 1)) ** 0.6 * (1 - k) ** 0.72
    L.over(L.blur(L.ribbon(p, w + 5), 2.4), T_JADE, 0.55 * alpha)
    L.over(L.ribbon(p, w + 2.6), T_INK, 0.95 * alpha)
    L.over(L.ribbon(p, w), T_DEEP, alpha)
    n = turn(np.array([0, -down]), a)
    L.over(L.ribbon(p + n * (w * 0.12)[:, None], w * 0.72), T_JADE, alpha)
    L.over(L.ribbon(p + n * (w * 0.22)[:, None], w * 0.42), T_MINT, alpha)
    L.over(L.ribbon(p + n * (w * 0.30)[:, None], w * 0.18), WHITE, alpha)
    L.over(L.ribbon(p[2:9] - n * (w[2:9] * 0.1)[:, None], np.full(7, 1.1)), T_INK, 0.6 * alpha)


def helix(L, x0, x1, amp, turns, spin, wid, front, alpha=1.0, n=90, yoff=0.0):
    """a wind ribbon wound around the flight axis; amp / wid are functions of k (0 tail .. 1 head)"""
    k = np.linspace(0, 1, n)
    ph = spin - k * turns * TAU
    p = np.stack([x0 + (x1 - x0) * k + np.cos(ph) * amp(k) * 0.32, yoff + np.sin(ph) * amp(k)], 1)
    vis = np.cos(ph) > 0 if front else np.cos(ph) <= 0
    w = wid(k) * (0.45 + 0.55 * np.abs(np.cos(ph)))
    run = []
    for i in range(n + 1):
        if i < n and vis[i]:
            run.append(i)
        elif run:
            a, b = max(0, run[0] - 1), min(n, run[-1] + 2)
            if b - a > 2:
                for f, c, al in (WIND if front else WIND[:2]):
                    L.over(L.ribbon(p[a:b], w[a:b] * f), c, al * alpha)
            run = []


def tx_coil(t):
    """origin = his raised hand; 0 .. 0.44 s: wind threads wind in and leave a fang on the palm"""
    L = Layer(170, 130, 78, 65)
    u = clamp(t / 0.44)
    rng = random.Random(4)
    for i in range(9):
        a0, r0, sp = rng.uniform(0, TAU), rng.uniform(34, 60), rng.uniform(3.2, 4.8)
        v = clamp(u * 1.35 - i * 0.045)
        if not 0 < v < 1:
            continue
        th = [a0 + sp * (v - j * 0.03) for j in range(18)]
        rr = [4 + r0 * (1 - out3(clamp(v - j * 0.03))) ** 0.9 for j in range(18)]
        p = np.array([(math.cos(a) * r, math.sin(a) * r * 0.72) for a, r in zip(th, rr)])
        w = np.linspace(1, 0, 18) * 4.6 * math.sin(math.pi * v)
        shaded(L, p, w, WIND)
    g = smooth(clamp(u * 1.3 - 0.2))
    if g > 0:
        ln, h = 62 * g, 21 * g
        for f in (False, True):
            if f:
                fang(L, (40 * g, 0), ln, h, 0.0)
            helix(L, -30 * g, 44 * g, lambda k: (17 - 11 * k) * g, 1.7, t * 24, lambda k: 6.5 * np.sin(np.pi * k) ** 0.7 * g, f)
    c = L.blob(6, 0, 26 * g + 8, 20 * g + 6, 2.2) * (0.5 + 0.2 * math.sin(t * 40))
    L.over(c, T_PALE, 0.55)
    return L


def tx_release(t):
    """origin = his hand, on the release: pressure rings thrown forward along the shot"""
    L = Layer(150, 110, 40, 55)
    u = clamp(t / 0.4)
    for i, (x, r) in enumerate(((4, 17), (26, 25), (52, 32))):
        v = clamp((u - i * 0.07) / 0.72)
        if not 0 < v < 1:
            continue
        th = np.linspace(0, TAU, 70)
        R = r * (0.35 + 0.75 * out3(v))
        p = np.stack([x + 14 * out3(v) + np.cos(th) * R * 0.34, np.sin(th) * R], 1)
        w = 5.5 * (1 - v) ** 1.2 * (0.55 + 0.45 * np.cos(th * 2 + i))
        shaded(L, p, w, WIND)
    c = L.blob(4, 0, 34 * (1 - u) + 1, 24 * (1 - u) + 1, 2)
    L.ramp(c * (1 - u) * 1.5, [(0, T_DEEP), (0.4, T_JADE), (0.75, T_MINT), (1, WHITE)], 1, 0.6)
    return L


def tx_fang(i, n=9):
    """projectile, origin = just behind the point; frames 0 .. n-2 fly, the last one is the end of the line"""
    L = Layer(236, 84, 190, 42)
    if i == n - 1:
        for f in (False, True):
            helix(L, -90, 26, lambda k: 14 + 10 * k, 2.2, 3, lambda k: 5 * np.sin(np.pi * k), f, 0.55)
        return L
    tail = 60 + 112 * i / (n - 2)
    sp = i * 1.9
    for f in (False, True):
        if f:
            fang(L, (34, 1), 92, 30)
            L.over(L.ribbon([(-20, -2), (6, -1), (38, 1)], [0, 1.6, 0]), WHITE)
        for j in (0, 1):
            helix(L, -tail, 22, lambda k: 21 * (1 - k) ** 0.55 * (0.45 + 0.55 * np.clip(k * 3, 0, 1)) + 4, 2.4, sp + j * math.pi,
                  lambda k: 8.5 * np.clip(k * 2.2, 0, 1) * np.clip((1 - k) * 6, 0, 1), f)
    k = np.linspace(0, 1, 30)
    for s in (-1, 1):                              # bow wave at the point
        p = np.stack([44 - 50 * k, s * (2 + 23 * k ** 0.75)], 1)
        shaded(L, p, 4.2 * np.sin(np.pi * k) ** 0.8, WIND[1:])
    return L


def tx_wake(t):
    """hand -> target: the drilled corridor of wind, torn apart"""
    L = Layer(SPAN + 40, 90, 10, 45)
    u = clamp(t / 0.5)
    fade = 1 - smooth(u)
    tear = np.clip((L.noise(7, 9, (t * 40, 0)) - u * 1.1) * 5 + 0.6, 0, 1)
    A = Layer(L.w, L.h, L.ox, L.oy)
    core = np.stack([np.linspace(0, SPAN, 80), 2 * np.sin(np.linspace(0, 9, 80) - t * 20)], 1)
    shaded(A, core, 9 * fade ** 1.6 * np.sin(np.linspace(0.15, math.pi - 0.05, 80)) ** 0.5, ((1.5, T_INK, 0.7), (1, T_DEEP, 1), (0.7, T_JADE, 1), (0.35, T_PALE, 1)))
    for f in (False, True):
        for j, (tn, a0, w0) in enumerate(((2.6, 7, 8.5), (3.7, 12, 5.0))):
            helix(A, 6 + 20 * j, SPAN, lambda k: a0 + 13 * out3(u) * (1 - 0.6 * k) + 4 * np.sin(k * 7 + j * 2), tn, -t * 20 + j * 2.4,
                  lambda k: w0 * fade * np.clip(k * 5, 0, 1) * np.clip((1 - k) * 5, 0, 1) * (0.7 + 0.3 * np.sin(k * 13 + j)), f, 0.95, 200)
    L.c, L.a = A.c * tear[..., None], A.a * tear
    rng = random.Random(2)
    d = L.dots([(rng.uniform(0, SPAN), rng.uniform(-14, 14) * (1 + 1.5 * u), rng.uniform(0.7, 1.7) * fade, 1) for _ in range(40)])
    L.over(L.blur(d, 0.8), T_DEEP, 0.8)
    L.over(d, T_MINT)
    return L


def tx_bite(t):
    """origin = the pierced body: two fangs close on it, then the gust tears out behind"""
    L = Layer(210, 150, 72, 75)
    u = clamp(t / 0.6)
    b = clamp(t / 0.10)
    hold = 1 - smooth(prog(t, 0.11, 0.22))
    # the gust out of the back
    rng = random.Random(6)
    g = out3(clamp(t / 0.22))
    for i in range(11):
        a = rng.uniform(-0.62, 0.62)
        ln = rng.uniform(56, 112)
        k = np.linspace(0, 1, 34)
        r0 = 20 * prog(t, 0.05, 0.5)
        s = r0 + (ln * g - r0) * k
        side = np.sin(k * 5 + i + t * 9) * 7 * k
        p = np.stack([np.cos(a) * s - np.sin(a) * side, np.sin(a) * s + np.cos(a) * side], 1)
        w = rng.uniform(5, 10) * np.sin(np.pi * k ** 0.8) ** 0.9 * (1 - smooth(prog(t, 0.14, 0.55)))
        shaded(L, p, w, WIND)
    th = np.linspace(0, TAU, 80)
    for i in range(2):
        v = clamp((t - 0.03 * i) / 0.34)
        if 0 < v < 1:
            R = 16 + (34 + 14 * i) * out3(v)
            p = np.stack([8 + 26 * i * v + np.cos(th) * R * 0.38, np.sin(th) * R], 1)
            shaded(L, p, 6 * (1 - v) ** 1.3 * (0.6 + 0.4 * np.sin(th * 3 + i)), WIND)
    if hold > 0:
        gap = 24 * (1 - smooth(b)) + 2
        for x, z in ((-16, 0.8), (16, 1.0)):        # the upper and lower pair of a jaw
            fang(L, (x + 8, -gap + 10), 50 * z, 19 * z, math.pi / 2 - 0.10, hold, 1)
            fang(L, (x + 2, gap - 10), 44 * z, 17 * z, -math.pi / 2 + 0.10, hold, -1)
    f = clamp(1 - abs(t - 0.09) / 0.09)
    L.ramp(L.blob(2, 0, 44, 34, 2.1) * f * 1.4, [(0, T_DEEP), (0.35, T_JADE), (0.7, T_MINT), (1, WHITE)], 1, 0.6)
    for _ in range(20):
        a, v, s = rng.uniform(-0.9, 0.9), rng.uniform(50, 150), rng.uniform(1.6, 3.6) * (1 - u)
        x, y = math.cos(a) * v * out3(u), math.sin(a) * v * out3(u) * 0.8 + 40 * t * t
        r = rng.uniform(0, 6) + t * 12
        L.over(L.poly([(x + math.cos(r + q) * s * m, y + math.sin(r + q) * s * m) for q, m in ((0, 1.8), (2, 0.7), (3.4, 1.3), (5, 0.7))]), T_MINT if _ % 3 else T_DEEP)
    return L


def link(L, x, y, a, face, alpha=1.0, ln=15.0, hot=0.0):
    """one chain link: an open oval seen flat, or its edge"""
    if alpha <= 0.02:
        return
    if face:
        th = np.linspace(0, TAU, 34)
        p = turn(np.stack([np.cos(th) * ln * 0.5, np.sin(th) * ln * 0.29], 1), a) + np.array([x, y])
        L.over(L.ribbon(p, np.full(34, 5.0)), T_INK, 0.95 * alpha)
        L.over(L.ribbon(p, np.full(34, 3.0)), T_JADE + (T_MINT - T_JADE) * hot, alpha)
        q = np.sin(th + a) < -0.1
        L.over(L.ribbon(p, np.where(q, 1.3, 0.0)), T_PALE, alpha)
    else:
        p = turn(np.array([[-ln * 0.52, 0], [-ln * 0.2, 0], [ln * 0.2, 0], [ln * 0.52, 0]]), a) + np.array([x, y])
        L.over(L.ribbon(p, [3.4, 5.4, 5.4, 3.4]), T_INK, 0.95 * alpha)
        L.over(L.ribbon(p, [1.8, 3.4, 3.4, 1.8]), T_DEEP + (T_MINT - T_DEEP) * hot, alpha)
        L.over(L.ribbon(p - np.array([0, 0.7]), [0.5, 1.2, 1.2, 0.5]), T_MINT, alpha)


def tx_chain(t, bow, broken=False):
    """hand -> target: a taut jade chain; `broken` = after blade 3, the links fly apart from the cut near the target"""
    L = Layer(SPAN + 40, 120, 10, 60)
    n = 29
    rng = random.Random(3 + int(bow))
    ks = (np.arange(n) + 0.5) / n
    amp = 0 if broken else 6 * math.exp(-t * 9)
    y = bow * np.sin(ks * math.pi) + amp * np.sin(ks * math.pi * 5 - t * 60)
    x = ks * SPAN
    a = np.arctan2(np.gradient(y), np.gradient(x))
    if not broken:
        glow = L.ribbon(np.stack([x, y], 1), np.full(n, 9.0))
        L.over(L.blur(glow, 2.4), T_JADE, 0.5)
    for i in range(n):
        dx = dy = rot = 0.0
        al, hot = 1.0, clamp(1 - abs(ks[i] - (t * 4.2 % 1.3)) * 6)
        if broken:
            late = abs(ks[i] - 0.86) * 0.12
            v = max(0.0, t - late)
            dx, dy = rng.uniform(-70, 30) * v, rng.uniform(-120, 40) * v + 300 * v * v
            rot, al, hot = rng.uniform(-14, 14) * v, 1 - smooth(clamp(v / 0.34)), clamp(1 - v * 9)
        link(L, x[i] + dx, y[i] + dy, a[i] + rot, i % 2 == 0, al, 15, hot)
    return L


def tx_bind(t, ring, front):
    """origin = the target's body: a loop of chain whips around it and pulls tight"""
    L = Layer(150, 110, 75, 55)
    g = out3(clamp(t / 0.13))
    R, tilt, y0 = 62 - 20 * g, (0.20, -0.24)[ring], (9, -9)[ring]
    n = 22
    rot = (1 - g) * 2.4 * (1, -1)[ring] + t * 0.5 + 0.03 * math.sin(t * 70)
    for i in range(n):
        th = rot + i * TAU / n
        if (math.sin(th) > 0) != front:
            continue
        p = turn(np.array([math.cos(th) * R, math.sin(th) * R * 0.34]), tilt)
        d = turn(np.array([-math.sin(th) * R, math.cos(th) * R * 0.34]), tilt)
        link(L, p[0], p[1] + y0, math.atan2(d[1], d[0]), i % 2 == 0, clamp(g * 1.6), 13.5 if abs(math.sin(th)) > 0.4 else 10, clamp(1 - t * 6))
    if front:
        f = clamp(1 - t / 0.12)
        L.ramp(L.blob(-20, y0, 30, 24, 2) * f * 1.4, [(0, T_DEEP), (0.4, T_JADE), (0.8, T_MINT), (1, WHITE)], 1, 0.6)
    return L


def kunai(L, x, ln, h, body=T_DEEP, edge=T_PALE):
    p = [(x, 0), (x - ln * 0.42, -h / 2), (x - ln, 0), (x - ln * 0.42, h / 2)]
    c = np.mean(p, 0)
    L.over(L.poly([tuple(c + (np.array(q) - c) * 1.22) for q in p]), T_INK)
    L.over(L.poly(p), body)
    L.over(L.poly([p[0], p[1], p[2]]), edge)
    L.over(L.poly([(x - 3, -0.4), (x - ln * 0.44, -h * 0.26), (x - ln * 0.9, 0)]), T_MINT)


def tx_blade(i, n=9):
    """projectile: a throwing blade dragging the chain behind it"""
    L = Layer(200, 50, 165, 25)
    tail = 1 if i == n - 1 else 2 + round(8 * i / (n - 2))
    for j in range(tail, 0, -1):
        k = j / 11
        link(L, -16 - 12.5 * j, math.sin(j * 0.9 - i * 1.6) * 3.2 * k * 2, 0.12 * math.cos(j * 0.9 - i), j % 2 == 0, 1 - 0.75 * k, 15, 0.3)
    if i < n - 1:
        L.over(L.blur(L.ribbon([(-60, 0), (-10, 0), (26, 0)], [0, 16, 3]), 3), T_JADE, 0.6)
        kunai(L, 26, 46, 15)
    return L


def tx_cutter(i, n=9):
    """projectile: the severing blade, a crescent of shadow with a jade edge"""
    L = Layer(200, 90, 150, 45)
    k = np.linspace(-1, 1, 50)
    fade = 0.4 if i == n - 1 else 1
    tail = 30 + 90 * i / (n - 2)
    rng = random.Random(9)
    for j in range(9):
        y0 = rng.uniform(-26, 26)
        q = np.linspace(0, 1, 24)
        ln = tail * rng.uniform(0.5, 1)
        p = np.stack([8 - abs(y0) * 0.7 - ln * q, y0 * (1 - 0.35 * q) + np.sin(q * 6 + j + i) * 3 * q], 1)
        w = rng.uniform(5, 9) * (1 - q) ** 0.8 * np.clip(q * 5, 0, 1)
        shaded(L, p, w, ((1.4, T_INK, 0.8), (0.9, T_DEEP, 0.9), (0.35, T_JADE, 0.9)), fade)
    p = np.stack([28 - 30 * k ** 2, 33 * k], 1)
    w = 19 * (1 - np.abs(k)) ** 0.7
    L.over(L.blur(L.ribbon(p, w + 6), 3), T_JADE, 0.7 * fade)
    L.over(L.ribbon(p - np.array([4, 0]), w + 2.5), T_INK, fade)
    L.over(L.ribbon(p + np.stack([w * 0.22, w * 0], 1), w * 0.55), T_JADE, fade)
    L.over(L.ribbon(p + np.stack([w * 0.34, w * 0], 1), w * 0.26), T_PALE, fade)
    return L


def tx_sever(t):
    """origin = the target's body: one shadow cut, the chain loops burst off it"""
    L = Layer(250, 200, 125, 105)
    u = clamp(t / 0.75)
    k = np.linspace(0, 1, 70)
    g = out3(clamp(t / 0.09))
    e = smooth(prog(t, 0.16, 0.58))
    p = curve([(-92, -66), (-34, -26), (26, 12), (98, 40)], 70) * 1.0
    p[:, 1] -= 14 * np.sin(np.pi * k)
    a, b = 0, max(3, int(70 * g))
    w = 27 * np.sin(np.pi * k) ** 0.75 * (1 - 0.75 * e) * np.clip((k - e * 1.05) * 3 + 1 - e, 0, 1)
    if b - a > 3:
        q, v = p[a:b], w[a:b]
        L.over(L.blur(L.ribbon(q, v * 1.5), 4), T_JADE, 0.6 * (1 - e))
        L.over(L.ribbon(q, v * 1.25), T_INK, 1 - e * 0.6)
        L.over(L.ribbon(q + np.array([1.5, -3]), v * 0.62), T_DEEP, 1 - e * 0.6)
        L.over(L.ribbon(q + np.array([2.5, -5]) * 1.0, v * 0.42), T_JADE, 1 - e * 0.6)
        L.over(L.ribbon(q + np.array([3, -7]), v * 0.20), WHITE, 1 - e * 0.5)
    rng = random.Random(12)
    for i in range(24):
        an, sp = rng.uniform(0, TAU), rng.uniform(90, 230)
        s = sp * (1 - math.exp(-t * 4)) / 4 * 1.7
        x, y = math.cos(an) * (30 + s), math.sin(an) * (13 + s * 0.8) - 40 * t + 210 * t * t
        link(L, x, y, an + rng.uniform(-15, 15) * t, i % 2 == 0, 1 - smooth(prog(t, 0.28, 0.72)), 13.5, clamp(1 - t * 4))
    for i in range(10):
        an = rng.uniform(-math.pi, math.pi)
        q = np.linspace(0, 1, 26)
        ln = rng.uniform(40, 82) * out3(clamp(t / 0.25))
        s = ln * (0.25 + 0.75 * q)
        pp = np.stack([np.cos(an) * s - np.sin(an) * np.sin(q * 4 + i) * 8 * q, (np.sin(an) * s + np.cos(an) * np.sin(q * 4 + i) * 8 * q) * 0.75], 1)
        shaded(L, pp, 6.5 * np.sin(np.pi * q) * (1 - smooth(prog(t, 0.12, 0.5))), WIND[:3])
    f = clamp(1 - t / 0.13)
    L.ramp(L.blob(0, -4, 54, 40, 2) * f * 1.4, [(0, T_INK), (0.3, T_DEEP), (0.55, T_JADE), (0.8, T_MINT), (1, WHITE)], 1, 0.6)
    return L


# ================================================================== Raven, Ultimate
R_INK, R_SMOKE, R_BLOOD, R_RED, R_HOT, R_PALE = rgb('10040a'), rgb('2b0b14'), rgb('7a0818'), rgb('d8162c'), rgb('ff6a52'), rgb('ffe9da')
X_OMEN, X_STRIKE, X_HIT = 0.0, 0.28, 0.46          # from FINAL_ANTICIPATION (apex) to the damage
X_ROOT = ((0.0, -92.9), (0.22, -89.8), (0.28, -80), (0.325, -72.2), (0.37, -56.3), (0.415, -34.9), (0.46, 0))
AXE_HEAD = [(104, 5), (99, 18), (86, 38), (82, 53), (98, 49), (118, 46), (138, 47), (156, 51), (150, 36), (137, 17), (134, 5)]
AXE_EDGE = [(82, 53), (98, 57), (119, 58), (140, 56), (156, 51), (138, 47), (118, 46), (98, 49)]
AXE_BACK = [(110, -4), (113, -17), (120, -29), (125, -16), (128, -4)]


def axe(L, pivot, a, k=1.0, alpha=1.0, mask=1.0, heat=1.0):
    def pl(pts, grow=0.0):
        q = np.asarray(pts, np.float32)
        if grow:
            c = q.mean(0)
            d = q - c
            q = c + d * (1 + grow / (np.hypot(*d.T)[:, None] + 1e-3))
        return turn(q * k, a) + np.array(pivot)
    haft = pl([(6, 0), (60, 0.8), (146, 0)])
    parts = [pl(AXE_HEAD, 3), pl(AXE_BACK, 3)]
    m = np.maximum(L.poly(*parts), L.ribbon(haft, [6 * k, 8.5 * k, 8 * k]))
    L.over(L.blur(m, 5) * mask, R_RED, 0.75 * alpha * heat)
    L.over(m * mask, R_INK, alpha)
    L.over(L.ribbon(haft, [2, 4 * k, 3.6 * k]) * mask, R_SMOKE, alpha)
    L.over(L.poly(pl(AXE_HEAD), pl(AXE_BACK)) * mask, R_SMOKE, alpha)
    L.over(L.poly(pl([(107, 8), (103, 20), (92, 37), (90, 47), (117, 43), (147, 46), (143, 35), (133, 19), (130, 8)])) * mask, R_BLOOD, 0.9 * alpha)
    for q in ([(112, 10), (110, 24), (104, 38)], [(120, 9), (121, 25), (123, 41)], [(127, 10), (133, 25), (141, 41)]):
        L.over(L.ribbon(pl(q), [1.0, 2.6 * k, 0.6]) * mask, R_RED, alpha)
    L.over(L.poly(pl(AXE_EDGE)) * mask, R_RED, alpha)
    e = curve([(82, 53), (98, 56), (119, 57), (140, 55), (156, 51)], 40)
    L.over(L.ribbon(pl(e), 4.6 * k * np.sin(np.linspace(0.1, math.pi - 0.1, 40)) ** 0.5) * mask, R_HOT, alpha)
    L.over(L.ribbon(pl(e), 2.0 * k * np.sin(np.linspace(0.1, math.pi - 0.1, 40)) ** 0.5) * mask, R_PALE, alpha)


def axe_pose(t):
    y = float(np.interp(t, [r[0] for r in X_ROOT], [r[1] for r in X_ROOT]))
    s = prog(t, X_STRIKE - 0.03, X_HIT)
    a = math.radians(-168 - 14 * smooth(prog(t, 0, X_STRIKE)) + 177 * s ** 1.7)
    return (6 - 48 * s ** 2, y - 46 + 4 * s), a


def raven_axe(t):
    """origin = Raven's feet; from the apex to the damage: the shadow axe gathers behind him and follows his chop"""
    L = Layer(400, 350, 190, 315)
    piv, a = axe_pose(t)
    g = smooth(clamp(t / 0.24))
    k = 0.72 + 0.30 * g
    # the swept band of the edge
    if t > X_STRIKE:
        n = 40
        ts = np.linspace(max(X_STRIKE - 0.02, t - 0.13), t, n)
        out, inn = [], []
        for q in ts:
            pv, an = axe_pose(q)
            out.append(turn(np.array([158, 46]) * k, an) + np.array(pv))
            inn.append(turn(np.array([84, 34]) * k, an) + np.array(pv))
        out, inn = np.array(out), np.array(inn)
        for b in range(20):
            i0 = int(n * b / 20)
            f = (b + 1) / 20
            m = L.poly(np.concatenate([out[i0:], (out[i0:] + (inn[i0:] - out[i0:]) * (0.25 + 0.75 * f))[::-1]]))
            L.over(m, R_SMOKE + (R_RED - R_SMOKE) * f ** 1.5, 0.13)
        w = np.linspace(0, 1, n) ** 1.5 * 9
        L.over(L.ribbon(out, w), R_HOT, 0.9)
        L.over(L.ribbon(out, w * 0.45), R_PALE)
    # smoke drawn into the shape
    rng = random.Random(5)
    c = turn(np.array([115, 24]) * k, a) + np.array(piv)
    for i in range(12):
        v = clamp(t / 0.26 - i * 0.03)
        if not 0 < v < 1:
            continue
        an, r = rng.uniform(0, TAU), rng.uniform(50, 95)
        q = np.linspace(0, 1, 20)
        rr = r * (1 - out3(v)) + 26 * q * (1 - v) + 4
        p = c + np.stack([np.cos(an + q * 1.1 + v * 2) * rr, np.sin(an + q * 1.1 + v * 2) * rr * 0.8], 1)
        shaded(L, p, 8 * np.sin(np.pi * q) * math.sin(math.pi * v), ((1.4, R_INK, 0.8), (0.9, R_BLOOD, 0.9), (0.3, R_RED, 1)))
    mask = 1.0 if g >= 1 else np.clip((L.noise(10, 3) - (1 - g) * 1.1) * 6 + 0.6, 0, 1)
    axe(L, piv, a, k, 0.97, mask)
    return L


def crack_paths(seed=17):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(10):
        a = i * TAU / 10 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(88, 132)
        d = np.array([math.cos(a) * r, math.sin(a) * r * 0.40])
        out.append((bolt((0, 0), d, rng, 9, 4), rng.uniform(7, 11)))
        b = d * rng.uniform(0.45, 0.6)
        a2 = a + rng.choice((-1, 1)) * rng.uniform(0.5, 0.8)
        out.append((bolt(b, b + np.array([math.cos(a2) * r * 0.42, math.sin(a2) * r * 0.17]), rng, 5, 3), 4.5))
    return out


CRACKS = crack_paths()


def raven_crater(t):
    """origin = the ground under the target: the floor splits, blood light in the cracks, then it cools"""
    L = Layer(350, 190, 175, 95)
    g = out3(clamp(t / 0.16))
    cool = smooth(prog(t, 0.35, 1.15))
    end = 1 - smooth(prog(t, 0.95, 1.4))
    L.over(L.blob(0, 0, 150 * g + 1, 62 * g + 1, 1.1) * (0.45 + 0.55 * L.noise(12, 4)), R_INK, 0.72 * end)
    L.over(L.blob(0, 0, 118 * g + 1, 46 * g + 1, 1.5), R_BLOOD, 0.6 * (1 - cool) * end)
    ms = {}
    for f in (1.7, 1.0, 0.5, 0.2):
        m = np.zeros((L.H, L.W), np.float32)
        for p, w in CRACKS:
            n = max(2, int(len(p) * g))
            m = np.maximum(m, L.ribbon(p[:n], w * f * (1 - np.linspace(0, 1, len(p))[:n]) ** 0.7 + 0.3))
        ms[f] = m
    beat = 0.85 + 0.15 * math.sin(t * 22)
    L.over(L.blur(ms[1.7], 5), R_RED, 0.85 * (1 - cool) * end)
    L.over(ms[1.7], R_INK, 0.95 * end)
    L.over(ms[1.0], R_BLOOD * (1 - 0.45 * cool), end)
    L.over(ms[0.5], R_RED, (1 - cool) * beat * end)
    L.over(ms[0.2], R_PALE, (1 - smooth(prog(t, 0.2, 0.7))) * end)
    v = clamp(t / 0.32)
    if v < 1:
        th = np.linspace(0, TAU, 110)
        R = 30 + 126 * out3(v)
        p = np.stack([np.cos(th) * R, np.sin(th) * R * 0.42], 1)
        w = 12 * (1 - v) ** 1.2 * (0.7 + 0.3 * np.sin(th * 5))
        shaded(L, p, w, ((1.4, R_INK, 0.7), (1, R_BLOOD, 1), (0.6, R_RED, 1), (0.25, R_HOT, 1)))
    return L


def raven_quake(t):
    """origin = the ground under the target: the axe stands in the floor and tears to shreds, blood blades and stone fly up"""
    L = Layer(360, 290, 180, 240)
    piv, a = axe_pose(X_HIT)
    rng = random.Random(31)
    # blades of blood light out of the cracks
    for i in range(13):
        x = rng.uniform(-104, 104)
        y = rng.uniform(-14, 18)
        h = rng.uniform(46, 104) * (1 - abs(x) / 190)
        v = t - 0.02 - abs(x) * 0.0009
        if v <= 0:
            continue
        up, gone = out3(clamp(v / 0.13)), smooth(prog(v, 0.16, 0.44))
        k = np.linspace(0, 1, 26)
        lean = x * 0.26
        p = np.stack([x + lean * k * up, y - h * k * up - 18 * gone * k], 1)
        w = rng.uniform(9, 16) * (1 - k) ** 0.8 * np.sin(np.pi / 2 * np.clip(k * 5, 0, 1)) * (1 - gone)
        shaded(L, p, w, ((1.5, R_INK, 0.85), (1, R_BLOOD, 1), (0.66, R_RED, 1), (0.26, R_HOT, 1)))
    # the axe, dissolving upwards
    d = smooth(prog(t, 0.12, 0.52))
    if d < 1:
        yy = np.linspace(0, 1, L.H, dtype=np.float32)[:, None]
        mask = np.clip((L.noise(8, 7) * 0.7 + yy * 0.5 - d * 1.25) * 6 + 0.6, 0, 1)
        axe(L, (piv[0] - 78, piv[1]), a, 1.02, 1.0, mask, 1 - d)
    for i in range(14):
        v = t - 0.12 - rng.uniform(0, 0.22)
        x0, y0 = rng.uniform(-62, 66), rng.uniform(-44, 6)
        ph, ln = rng.uniform(0, 6), rng.uniform(22, 48)
        if not 0 < v < 0.5:
            continue
        k = np.linspace(0, 1, 22)
        p = np.stack([x0 + np.sin(k * 4 + ph + v * 6) * 7, y0 - 120 * v - ln * k], 1)
        shaded(L, p, 7 * np.sin(np.pi * k) * math.sin(math.pi * v / 0.5), ((1.4, R_INK, 0.75), (0.9, R_SMOKE, 1), (0.35, R_RED, 1)))
    # stone
    for i in range(26):
        an, sp = rng.uniform(-math.pi + 0.25, -0.25), rng.uniform(130, 330)
        x, y = math.cos(an) * sp * t * 0.9, math.sin(an) * sp * t + 330 * t * t
        s, r = rng.uniform(2.5, 7.5), rng.uniform(0, 6) + t * rng.uniform(-10, 10)
        if y > 16:
            continue
        q = np.array([(math.cos(r + b) * s * f, math.sin(r + b) * s * f) for b, f in ((0, 1.2), (1.3, 0.8), (2.5, 1.1), (3.9, 0.9), (5.1, 1))])
        L.over(L.poly(q * 1.25 + (x, y)), R_INK)
        L.over(L.poly(q + (x, y)), rgb('5d4a4a') if i % 3 else R_BLOOD)
        L.over(L.poly(q[[0, 3, 4]] * 0.8 + (x, y - 0.6)), rgb('93807b') if i % 3 else R_RED)
    f = clamp(1 - t / 0.16)
    flash(L, 2, 0, 80, f, (R_BLOOD, R_RED, R_PALE), 12, 0.13, 0.55)
    dts = L.dots([(math.cos(b) * v * out3(clamp(t * 1.6)), -10 + math.sin(b) * v * 0.75 * out3(clamp(t * 1.6)) + 90 * t * t, r * clamp(1 - t / 0.8), 1)
                  for b, v, r in [(rng.uniform(math.pi, TAU), rng.uniform(40, 150), rng.uniform(0.9, 2.1)) for _ in range(50)]])
    L.over(L.blur(dts, 1.2), R_RED, 0.8)
    L.over(dts, rgb('ffb08a'))
    return L


# ================================================================== Yue Zheng, S2
Y_INK, Y_CRIM, Y_RED, Y_FIRE, Y_GOLD, Y_PALE = rgb('2a0706'), rgb('8c1210'), rgb('d92a18'), rgb('ff7a1e'), rgb('ffc64a'), rgb('fff4cf')
Z_HIT = 0.12


def tongue(L, p, w, cool=0.0, a=1.0):
    shaded(L, p, w, ((1.35, Y_INK, 0.7 * a), (1.0, Y_CRIM, a), (0.76, Y_RED, a), (0.48, Y_FIRE, a * (1 - cool)), (0.22, Y_GOLD, a * (1 - cool))))


def yz_tiger(t):
    """origin = the shield face: flame takes the shape of a tiger's head, leaps out and closes its jaws on the hit"""
    L = Layer(310, 210, 145, 105)
    g = out3(clamp(t / 0.10))
    gone = smooth(prog(t, 0.24, 0.46))
    if gone >= 1:
        return L
    k = 0.46 + 0.50 * g + 0.14 * gone
    x0 = -20 + 46 * smooth(clamp(t / Z_HIT)) + 16 * out3(clamp((t - Z_HIT) / 0.25))
    jaw = math.radians(40 * smooth(clamp(t / 0.08)) * (1 - smooth(prog(t, Z_HIT - 0.01, Z_HIT + 0.06))) + 5)

    def P(pts, a=0.0, hinge=(-4, 13)):
        q = np.asarray(pts, np.float32)
        if a:
            q = turn(q - hinge, a) + hinge
        return q * k + (x0, 0)

    def shape(pts, a=0.0, n=70):
        p = np.asarray(pts, np.float32)
        return P(curve(np.vstack([p, p[:1]]), n), a)
    up = -jaw * 0.45                               # the skull tips back a little while the jaws are open
    head = Layer(L.w, L.h, L.ox, L.oy)
    # mane: flame streaming back from the skull and the ruff
    rng = random.Random(8)
    for i in range(17):
        v = i / 16
        ang = -2.35 + 3.9 * v
        bx, by = -22 + math.cos(math.pi + (v - 0.5) * 2.6) * 14, -30 + 66 * v
        ln = rng.uniform(34, 62) * (0.6 + 0.4 * g)
        q = np.linspace(0, 1, 26)
        dirx, diry = -1, (v - 0.5) * 1.0
        wv = np.sin(q * 5.5 + i * 1.7 - t * 30) * 8 * q
        p = np.stack([bx + dirx * ln * q, by + diry * ln * q + wv - 10 * q * q], 1)
        tongue(head, P(p, up), rng.uniform(12, 19) * k * (1 - q) ** 0.75 * np.clip(q * 5 + 0.5, 0, 1))
    low = [(-12, 14), (4, 17), (20, 20), (32, 17), (40, 19), (40, 30), (28, 37), (8, 37), (-10, 31)]
    skull = [(-34, 8), (-33, -16), (-24, -31), (-6, -36), (9, -32), (19, -25), (31, -22), (42, -18), (47, -9), (46, 3), (41, 12), (28, 13), (10, 14), (-4, 17), (-16, 29), (-28, 25)]
    ear1, ear2 = [(-30, -24), (-31, -50), (-12, -35)], [(-12, -34), (-6, -53), (6, -32)]
    # dark mouth, lower jaw, teeth, skull
    mouth = np.concatenate([P([(-6, 12), (40, 8)], up), P([(38, 22), (-6, 18)], jaw)])
    head.over(head.poly(mouth), Y_INK)
    lj = shape(low, jaw)
    for grow, c in ((3.4, Y_INK), (0, Y_CRIM)):
        head.over(head.poly(lj) if not grow else np.maximum(head.poly(lj), head.ribbon(lj, np.full(len(lj), grow * 2))), c)
    head.over(head.poly(shape([(0, 21), (22, 24), (36, 21), (39, 27), (26, 32), (8, 31)], jaw)), Y_RED)
    head.over(head.poly(shape([(18, 25), (34, 23), (37, 27), (26, 30)], jaw)), Y_FIRE)
    for x, h in ((32, 15), (24, 6), (16, 5), (9, 5)):
        head.over(head.poly(P([(x - 3.4, 20), (x + 1.2, 20 - h), (x + 3.2, 20)], jaw)), Y_PALE)
    for e in (ear2, ear1):
        q = P(e, up)
        head.over(np.maximum(head.poly(q), head.ribbon(np.vstack([q, q[:1]]), np.full(4, 6.0))), Y_INK)
        head.over(head.poly(q), Y_RED)
        c = q.mean(0)
        head.over(head.poly(c + (q - c) * 0.5), Y_GOLD)
    for x, h in ((37, 20), (28, 7), (20, 6), (12, 5)):
        head.over(head.poly(P([(x - 4, 7), (x + 0.4, 9 + h), (x + 4, 7)], up)), Y_PALE)
    sk = shape(skull, up)
    head.over(np.maximum(head.poly(sk), head.ribbon(sk, np.full(len(sk), 6.5))), Y_INK)
    head.over(head.poly(sk), Y_RED)
    head.over(head.poly(shape([(-22, -10), (-8, -30), (10, -27), (21, -21), (40, -16), (44, -3), (30, 6), (8, 8), (-10, 10)], up)), Y_FIRE)
    head.over(head.poly(shape([(17, -19), (31, -18), (42, -13), (43, 1), (34, 9), (20, 8), (15, -3)], up)), Y_GOLD)
    head.over(head.poly(shape([(21, -3), (34, -3), (43, 1), (40, 11), (24, 11)], up)), Y_PALE, 0.9)
    head.over(head.poly(shape([(35, -18), (45, -17), (48, -8), (42, -6)], up)), Y_INK)
    # stripes, brow, eye
    for s, w in (([(-6, -36), (-3, -26), (3, -20)], 5), ([(4, -34), (7, -26), (12, -21)], 4.5), ([(-16, -34), (-13, -23), (-7, -15)], 5),
                 ([(-33, -6), (-22, -5), (-12, -1)], 5.5), ([(-32, 6), (-20, 6), (-9, 8)], 5.5), ([(-27, 20), (-17, 16), (-7, 14)], 5)):
        q = curve(P(s, up), 16)
        head.over(head.ribbon(q, w * k * np.linspace(1, 0, 16) ** 0.8), Y_INK)
    head.over(head.ribbon(curve(P([(2, -13), (12, -14), (25, -6)], up), 18), 5.5 * k * np.sin(np.linspace(0.3, math.pi, 18))), Y_INK)
    head.over(head.poly(shape([(6, -10), (14, -10), (21, -4), (13, -3)], up, 24)), WHITE)
    head.over(head.poly(shape([(12, -9), (16, -8), (15, -4), (12, -4)], up, 16)), Y_CRIM)
    for y in (3, 7):
        q = curve(P([(28, y + 1), (12, y + 7), (-6, y + 16)], up), 18)
        head.over(head.ribbon(q, np.linspace(1.5, 0, 18) * k), Y_PALE, 0.85)
    # flame licking off the outline, and the dissolve
    halo = L.blur(head.a, 6)
    L.over(halo, Y_RED, 0.65 * (1 - gone))
    m = 1.0 if gone <= 0 else np.clip((L.noise(9, 6, (-t * 160, 0)) - gone * 1.1) * 5 + 0.55, 0, 1)
    al = clamp(t / 0.04)
    L.c = L.c * (1 - (head.a * m * al)[..., None]) + head.c * (m * al)[..., None] if np.ndim(m) else L.c * (1 - (head.a * al)[..., None]) + head.c * al
    L.a = L.a * (1 - head.a * m * al) + head.a * m * al
    d = L.dots([(x0 + rng.uniform(-90, 70) - 60 * t, rng.uniform(-60, 56) - 70 * t, rng.uniform(0.8, 2.2) * (1 - gone), 1) for _ in range(26)])
    L.over(L.blur(d, 1), Y_RED, 0.8)
    L.over(d, Y_GOLD)
    return L


def yz_burst(t):
    """origin = the ground under the target: a spark at the teeth, then, as the tiger breaks up, shock front and flame"""
    L = Layer(290, 190, 95, 150)
    flash(L, 12, -36, 34, clamp(1 - t / 0.10), (Y_CRIM, Y_GOLD, WHITE), 6, 0.2, 0.9)
    t -= 0.11
    if t <= 0:
        return L
    u = clamp(t / 0.62)
    rng = random.Random(14)
    th = np.linspace(0, TAU, 90)
    v = clamp(t / 0.36)
    if v < 1:
        R = 22 + 74 * out3(v)
        p = np.stack([12 + np.cos(th) * R, np.sin(th) * R * 0.34], 1)
        tongue(L, p, 11 * (1 - v) * (0.65 + 0.35 * np.sin(th * 4)))
    g, cool = out3(clamp(t / 0.16)), smooth(prog(t, 0.14, 0.45))
    for i in range(15):
        a = -1.25 + 1.5 * i / 14 + rng.uniform(-0.12, 0.12)
        ln = rng.uniform(58, 122) * (0.65 + 0.35 * math.cos(a + 0.3))
        q = np.linspace(0, 1, 30)
        s = 10 + ln * g * q + 34 * cool
        side = np.sin(q * 5 + i * 2.1 - t * 16) * 8 * q
        p = np.stack([np.cos(a) * s - np.sin(a) * side, -38 + np.sin(a) * s + np.cos(a) * side - 16 * q * u], 1)
        tongue(L, p, rng.uniform(11, 20) * np.sin(np.pi * q ** 0.7) ** 0.9 * (1 - smooth(prog(t, 0.12, 0.56))), cool * 0.7)
    # shock front: one crescent pushed forward
    c = clamp(t / 0.26)
    if c < 1:
        k = np.linspace(-1, 1, 50)
        p = np.stack([20 + 70 * out3(c) - 34 * k ** 2, -40 + 62 * k * (0.7 + 0.3 * c)], 1)
        w = 22 * (1 - np.abs(k)) ** 0.7 * (1 - c) ** 0.8
        shaded(L, p, w, ((1.4, Y_INK, 0.8), (1, Y_RED, 1), (0.68, Y_GOLD, 1), (0.34, WHITE, 1)))
    f = clamp(1 - t / 0.12)
    flash(L, 6, -40, 50, f, (Y_CRIM, Y_GOLD, WHITE), 8, 0.2, 0.9)
    d = L.dots([(math.cos(a) * s * out3(u), -40 + math.sin(a) * s * out3(u) + 70 * t * t, r * (1 - u), 1)
                for a, s, r in [(rng.uniform(-1.5, 0.7), rng.uniform(50, 165), rng.uniform(1, 2.4)) for _ in range(44)]])
    L.over(L.blur(d, 1.1), Y_RED, 0.8)
    L.over(d, Y_GOLD)
    return L


# ================================================================== Kael
K_INK, K_ASH, K_BLOOD, K_EMBER, K_GOLD, K_PALE = rgb('1c0f0d'), rgb('4a2a22'), rgb('a11d10'), rgb('ff5a1c'), rgb('ffc24e'), rgb('fff6dc')
S_DARK, S_MID, S_LIT, S_EDGE = rgb('39424f'), rgb('73808f'), rgb('b9c6d2'), rgb('eef5fa')
CUT = math.radians(-66)                            # the split runs from the lower left to the upper right


def half_plane(L, c, a, side, off=0.0):
    yy, xx = np.mgrid[0:L.H, 0:L.W].astype(np.float32)
    px, py = L.px(c)
    d = (-(xx - px) * math.sin(a) + (yy - py) * math.cos(a)) * side - off * 3
    return np.clip(d + 0.5, 0, 1)


def plate(L):
    """an armour plate (heater shield) seen a little from the side"""
    out = curve([(-31, -40), (0, -46), (31, -40), (33, -8), (22, 22), (0, 46), (-22, 22), (-33, -8), (-31, -40)], 90) * (0.92, 1)

    def s(k):
        return L.poly(out * k + (0, 0))
    L.over(np.maximum(s(1), L.ribbon(out, np.full(90, 6.0))), K_INK)
    L.over(s(1.0), rgb('8a5a1c'))
    L.over(s(0.96), K_GOLD)
    L.over(s(0.86), rgb('6d4417'))
    L.over(s(0.82), S_DARK)
    L.over(s(0.82) * half_plane(L, (0, 0), math.pi / 2, 1), S_MID)
    L.over(L.poly(np.array([(-25, -34), (-3, -38), (-3, 4), (-24, -4)]) * 0.96), S_LIT, 0.75)
    L.over(L.ribbon([(0, -38), (0, 0), (0, 37)], [5, 8, 3]), S_LIT)
    L.over(L.ribbon([(0.8, -38), (0.8, 0), (0.8, 37)], [2, 3, 1]), S_EDGE)
    L.over(L.ribbon([(-26, -13), (0, -11), (26, -13)], [5, 7, 5]), S_LIT)
    L.over(L.ribbon([(-26, -14.4), (0, -12.4), (26, -14.4)], [1.6, 2.4, 1.6]), S_EDGE)
    L.over(L.dots([(0, -11, 9.5, 1)]), K_INK)
    L.over(L.dots([(0, -11, 8, 1)]), K_GOLD)
    L.over(L.dots([(-1.6, -13, 4, 1)]), K_PALE)
    L.over(L.dots([(x, y, 1.9, 1) for x, y in ((-22, -31), (22, -31), (-23, -2), (23, -2), (-13, 20), (13, 20))]), K_GOLD)


_PLATE = {}


def plate_half(side):
    if side not in _PLATE:
        P = Layer(120, 120, 60, 60)
        plate(P)
        h = half_plane(P, (0, -4), CUT, side)
        P.c *= h[..., None]
        P.a *= h
        r = np.clip(half_plane(P, (0, -4), CUT, side) - half_plane(P, (0, -4), CUT, side, 3.2), 0, 1) * (P.a > 0.5)
        _PLATE[side] = (np.dstack([P.c, P.a]), r)
    return _PLATE[side]


def stamp(L, im, x, y, a, alpha):
    """a prepared premultiplied square buffer, rotated and placed with its centre at (x, y)"""
    h, w = im.shape[:2]
    cx, cy = L.px([x, y])
    M = cv2.getRotationMatrix2D((w / 2, h / 2), -math.degrees(a), 1)
    M[:, 2] += (cx - w / 2, cy - h / 2)
    q = cv2.warpAffine(im, M, (L.W, L.H), flags=cv2.INTER_LINEAR)
    if q.ndim == 2:
        return q * alpha
    q = q * alpha
    L.c = L.c * (1 - q[..., 3:]) + q[..., :3]
    L.a = L.a * (1 - q[..., 3]) + q[..., 3]
    return None


def kael_sunder(t):
    """origin = the target's body: the plate shows for an instant, the cut runs through it, the halves fall away"""
    L = Layer(260, 240, 130, 125)
    u = clamp(t / 0.8)
    n = np.array([-math.sin(CUT), math.cos(CUT)])
    v = max(0.0, t - 0.055)
    fade = 1 - smooth(prog(t, 0.44, 0.78))
    f = clamp(1 - t / 0.12)
    L.over(L.blob(0, -4, 72, 72, 2.4), K_EMBER, 0.4 * clamp(1 - t / 0.3))
    for side in (1, -1):
        im, rim = plate_half(side)
        d = n * side * (30 * out3(clamp(v / 0.16)) + 46 * v)
        x, y = d[0], -4 + d[1] - 34 * v + 230 * v * v
        rot = side * (0.10 * out3(clamp(v / 0.1)) + 1.9 * v)
        stamp(L, im, x, y, rot, fade)
        r = stamp(L, rim, x, y, rot, fade)
        hot = 1 - smooth(prog(t, 0.18, 0.62))
        L.over(L.blur(r, 1.8), K_EMBER, 0.9 * hot)
        L.over(r, K_PALE * hot + K_EMBER * (1 - hot), 0.35 + 0.65 * hot)
    # splinters of steel and gold
    rng = random.Random(19)
    for i in range(30):
        a, sp = rng.uniform(0, TAU), rng.uniform(80, 270)
        s = sp * (1 - math.exp(-t * 5)) / 5 * 1.9
        x, y = math.cos(a) * s, -4 + math.sin(a) * s * 0.8 + 170 * t * t
        sz, r = rng.uniform(2, 6.2) * (1 - smooth(prog(t, 0.35, 0.75))), rng.uniform(0, 6) + t * rng.uniform(-16, 16)
        if t < 0.05 or sz < 0.4:
            continue
        q = np.array([(math.cos(r + b) * sz * m, math.sin(r + b) * sz * m) for b, m in ((0, 1.7), (2.1, 0.7), (3.5, 1.2), (5, 0.6))])
        L.over(L.poly(q * 1.35 + (x, y)), K_INK)
        L.over(L.poly(q + (x, y)), (S_LIT, S_MID, K_GOLD)[i % 3])
        L.over(L.poly(q[[0, 1, 2]] * 0.7 + (x, y)), S_EDGE if i % 3 < 2 else K_PALE)
    # the cut
    c = clamp(t / 0.30)
    if c < 1:
        d = np.array([math.cos(CUT), math.sin(CUT)])
        k = np.linspace(-1, 1, 60)
        ln = 112 * out3(clamp(t / 0.05 + 0.25))
        p = d * (k * ln)[:, None] + (0, -4)
        w = 15 * (1 - np.abs(k)) ** 0.6 * (1 - c) ** 1.3
        L.over(L.blur(L.ribbon(p, w * 2), 5), K_EMBER, 0.95)
        shaded(L, p, w, ((1.5, K_BLOOD, 1), (1.1, K_EMBER, 1), (0.75, K_GOLD, 1), (0.42, WHITE, 1)))
    flash(L, 0, -4, 46, f, (K_EMBER, K_GOLD, WHITE), 6, CUT, 0.9)
    dt = L.dots([(math.cos(a) * s * out3(u), -4 + math.sin(a) * s * out3(u) + 90 * t * t, r * (1 - u), 1)
                 for a, s, r in [(rng.uniform(0, TAU), rng.uniform(40, 120), rng.uniform(0.9, 2)) for _ in range(36)]])
    L.over(L.blur(dt, 1), K_EMBER, 0.8)
    L.over(dt, K_GOLD)
    return L


def burn(L, a, ln, t, w0, grow=1.0, heat=1.0, seed=1, bow=7):
    """a cut that keeps burning: a white-hot line with flame climbing off it"""
    d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    k = np.linspace(-1, 1, 70)
    m = k <= -1 + 2 * grow
    if m.sum() < 4:
        return
    p = d * (k * ln)[:, None] + n * (bow * (1 - k ** 2))[:, None]
    w = w0 * (1 - np.abs(k)) ** 0.55
    rng = random.Random(seed)
    for i in range(17):
        q0 = rng.uniform(-0.86, 0.86)
        if q0 > -1 + 2 * grow:
            continue
        o = d * q0 * ln + n * bow * (1 - q0 ** 2)
        cyc = (t * rng.uniform(1.8, 2.8) + rng.random()) % 1
        h = rng.uniform(26, 46) * (1 - abs(q0) * 0.55) * heat * (0.45 + 0.55 * math.sin(math.pi * cyc))
        q = np.linspace(0, 1, 18)
        f = np.stack([o[0] + np.sin(q * 5 + i + t * 14) * 3.6 * q, o[1] + 2 - h * q], 1)
        shaded(L, f, 10 * (1 - q) ** 0.8 * heat, ((1.4, K_INK, 0.55), (1, K_BLOOD, 0.95), (0.66, K_EMBER, 1), (0.3, K_GOLD, 1)))
    L.over(L.blur(L.ribbon(p[m], w[m] * 1.9), 3.6), K_EMBER, 0.85 * heat)
    shaded(L, p[m], w[m], ((1.5, K_INK, 0.8), (1.25, K_BLOOD, 1), (0.95, K_EMBER, 1), (0.62, K_GOLD, 1), (0.32, WHITE, heat)))


def spray(L, t, seed, n=26, life=0.4, r=(30, 96), y=-2):
    rng = random.Random(seed)
    u = clamp(t / life)
    d = L.dots([(math.cos(a) * s * out3(u), y + math.sin(a) * s * out3(u) * 0.85 + 80 * t * t, z * (1 - u), 1)
                for a, s, z in [(rng.uniform(0, TAU), rng.uniform(*r), rng.uniform(1, 2.2)) for _ in range(n)]])
    L.over(L.blur(d, 1), K_EMBER, 0.8)
    L.over(d, K_GOLD)


A1, A2 = math.radians(38), math.radians(-38)


def kael_cut(t, back=False):
    """origin = the target's body: cut 1, still burning when cut 2 arrives (0.42 s later)"""
    L = Layer(170, 150, 85, 85)
    burn(L, A1, 62, t, 15 - 5 * smooth(prog(t, 0.05, 0.25)), out3(clamp(t / 0.07 + 0.2)), 1.0, 2)
    f = clamp(1 - t / 0.10)
    L.ramp(L.blob(0, 0, 36, 30, 2) * f * 1.3, [(0, K_BLOOD), (0.4, K_EMBER), (0.75, K_GOLD), (1, WHITE)], 1, 0.6)
    spray(L, t, 4)
    return L


def kael_cross(t):
    """origin = the target's body: cut 2 closes the cross, it blazes, then bursts along its four arms"""
    L = Layer(270, 230, 135, 125)
    B = 0.27                                       # the cross bursts
    pre = clamp(t / B)
    out = smooth(prog(t, B, B + 0.26))
    if out < 1:
        ln = 66 + 14 * smooth(pre) + 46 * out3(clamp((t - B) / 0.14))
        w = (13 + 5 * pre ** 2) * (1 - out)
        burn(L, A1, ln, t + 0.42, w, 1, 1 - out, 2)
        burn(L, A2, ln, t, w * 1.12 + 6 * clamp(1 - t / 0.08), out3(clamp(t / 0.07 + 0.2)), 1 - out, 3, -7)
        c = L.blob(0, 0, 26 + 16 * pre, 22 + 14 * pre, 2) * (0.5 + 0.6 * pre) * (1 - out)
        L.ramp(c, [(0, K_BLOOD), (0.4, K_EMBER), (0.75, K_GOLD), (1, WHITE)], 1, 0.6)
    spray(L, t, 5)
    v = t - B
    if v > 0:
        e = smooth(prog(v, 0.10, 0.5))
        rng = random.Random(23)
        for i in range(20):                        # flame thrown along the arms
            a = (A1, A2, A1 + math.pi, A2 + math.pi)[i % 4] + rng.uniform(-0.34, 0.34)
            q = np.linspace(0, 1, 26)
            ln = rng.uniform(52, 112) * out3(clamp(v / 0.15))
            s = 14 + 30 * e + ln * q
            side = np.sin(q * 5 + i * 1.7 - v * 14) * 7 * q
            p = np.stack([np.cos(a) * s - np.sin(a) * side, np.sin(a) * s + np.cos(a) * side - 22 * q * v * 2], 1)
            shaded(L, p, rng.uniform(9, 16) * np.sin(np.pi * q ** 0.75) * (1 - e), ((1.4, K_INK, 0.7), (1, K_BLOOD, 1), (0.7, K_EMBER, 1), (0.34, K_GOLD, 1)))
        r = clamp(v / 0.32)
        if r < 1:
            th = np.linspace(0, TAU, 90)
            R = 20 + 76 * out3(r)
            shaded(L, np.stack([np.cos(th) * R, np.sin(th) * R * 0.8], 1), 9 * (1 - r) * np.abs(np.cos(th * 2 + 0.2)) ** 0.7, ((1.4, K_INK, 0.6), (1, K_BLOOD, 1), (0.6, K_EMBER, 1), (0.25, K_PALE, 1)))
        f = clamp(1 - v / 0.12)
        flash(L, 0, 0, 74, f, (K_BLOOD, K_GOLD, WHITE), 8, A1, 1)
        spray(L, v, 6, 46, 0.6, (50, 130))
    return L
