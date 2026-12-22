"""Ancient Forge Guardian, Forge Core Detonation — a floating heart of basalt cracks with heat, cools, then falls and bursts."""
import math
import random

import numba as nb
import numpy as np

import kit
from kit import (TAU, Debris, Fluid, Sim, Spray, clamp, cracks, fire, flare, heat, hexc, out3, prog, rays, rocks, sample, shock, smoke, smooth, sparks, sstep)

COAL, MAROON, RED, ORANGE, GOLD, PALE = hexc('0d0705'), hexc('5e1206'), hexc('ee2c08'), hexc('ff7412'), hexc('ffbe45'), hexc('fff2cc')
LAVA = [(0, RED * 0), (.10, MAROON * .6), (.30, RED * .55), (.62, RED * .7 + ORANGE * .8), (1.1, ORANGE * 1.9 + GOLD * .8), (1.9, GOLD * 4 + PALE), (3.2, PALE * 8)]
F = 1 / 30
DET, HOVER, CR = 1.0, -128, 50
FL = .30


class HD(kit.HD):
    burn = (.20, .10, .015)


@nb.njit(fastmath=True, cache=True)
def _hash(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


@nb.njit(fastmath=True, cache=True)
def _cells(x, y, z):
    ix, iy, iz = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    f1, f2, best = 9.0, 9.0, 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                i, j, k = ix + a, iy + b, iz + c
                px = i + .15 + .7 * _hash(i, j, k, 1)
                py = j + .15 + .7 * _hash(i, j, k, 2)
                pz = k + .15 + .7 * _hash(i, j, k, 3)
                d = math.sqrt((x - px) ** 2 + (y - py) ** 2 + (z - pz) ** 2)
                if d < f1:
                    f2, f1, best = f1, d, _hash(i, j, k, 4)
                elif d < f2:
                    f2 = d
    return f1, f2, best


@nb.njit(fastmath=True, cache=True)
def _sdf(x, y, z, gap):
    """a heavy rounded block of basalt; its plates stand off it as it swells"""
    r = .30
    qx, qy, qz = abs(x) - (.72 - r), abs(y) - (.72 - r), abs(z) - (.72 - r)
    d = math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, qy, qz), 0.0) - r
    if d > .35:
        return d - .16, 1.0, 0.0
    f1, f2, c = _cells(x * 2.05 + 7, y * 2.05 + 3, z * 2.05 + 5)
    e = f2 - f1
    u = min(max((e - .015) / (.10 + gap), 0), 1)
    u = u * u * (3 - 2 * u)
    return d - u * (.075 + .10 * c + gap * .35) + .02, u, c


@nb.njit(parallel=True, fastmath=True, cache=True)
def _core(n, R, gap):
    out = np.zeros((n, n, 6), np.float32)
    for j in nb.prange(n):
        for i in range(n):
            sx, sz = (i + .5) / n * 3.0 - 1.5, 1.5 - (j + .5) / n * 3.0
            t = -1.7
            for _ in range(70):
                x = R[0, 0] * sx + R[0, 1] * t + R[0, 2] * sz
                y = R[1, 0] * sx + R[1, 1] * t + R[1, 2] * sz
                z = R[2, 0] * sx + R[2, 1] * t + R[2, 2] * sz
                d, u, c = _sdf(x, y, z, gap)
                if d < .006:
                    e = .006
                    gx = _sdf(x + e, y, z, gap)[0] - _sdf(x - e, y, z, gap)[0]
                    gy = _sdf(x, y + e, z, gap)[0] - _sdf(x, y - e, z, gap)[0]
                    gz = _sdf(x, y, z + e, gap)[0] - _sdf(x, y, z - e, gap)[0]
                    m = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
                    out[j, i, 0] = (R[0, 0] * gx + R[1, 0] * gy + R[2, 0] * gz) / m
                    out[j, i, 1] = (R[0, 1] * gx + R[1, 1] * gy + R[2, 1] * gz) / m
                    out[j, i, 2] = (R[0, 2] * gx + R[1, 2] * gy + R[2, 2] * gz) / m
                    out[j, i, 3], out[j, i, 4], out[j, i, 5] = u, c, 1
                    break
                t += max(d * .6, .004)
                if t > 1.7:
                    break
    return out


def rot(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    A = np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
    B = np.array([[1, 0, 0], [0, cp, sp], [0, -sp, cp]])
    C = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return A @ B @ C


def core(L, x, y, r, ang, h, gap, t, alpha=1.0, white=0.0):
    """h = heat in the cracks"""
    n = int(r / .92 * 3.0 * L.k * 1.0)
    m = _core(n, rot(ang, -.62, .10), gap)

    def shade(nr, X, Y, e):
        u, c = e[..., 0], e[..., 1]
        g = sample('fine', X / 60 + c * 3, Y / 60, 3)
        up = np.clip(nr[..., 2] * .5 + .5, 0, 1)
        key = np.clip(-nr[..., 0] * .45 + nr[..., 2] * .75 - nr[..., 1] * .35, 0, 1)
        low = np.clip(-nr[..., 2], 0, 1)
        rock = hexc('6a5a55') * ((.12 + .55 * key ** 1.4 + .2 * up) * (.55 + .7 * c) * (.6 + .7 * g))[..., None]
        rock = rock * (sstep(0, .9, u) * .9 + .1)[..., None] + ORANGE * (low ** 1.5 * .22 * h + .10 * h * (1 - u) + white * .3)[..., None]
        v = sample('ridge', X / 90, Y / 90 - t * .5, 5)
        i = (1 - sstep(.0, .75, u)) * (.55 + 1.3 * v + .9 * (1 - u)) * h * 1.5 + np.clip(v - .62, 0, 1) * 1.6 * h * (c > .55) + np.clip(1 + nr[..., 1], 0, 1) ** 3 * .35 * h + white * .9
        i = i * .55
        return rock, heat(i, LAVA)
    kit.relit(L, m[..., :3], m[..., 5], x, y, r / .92 * 3.0 / n, 0, shade, alpha, extra=m[..., 3:5].copy())


def core_heat(t):
    if t < .44:
        return smooth(prog(t, .04, .34)) * 1.15 + .12
    if t < .76:
        return .12 + 1.15 * (1 - smooth(prog(t, .44, .68)))
    return .12 + 1.9 * smooth(prog(t, .76, .98))


def above(T0):
    def fn(ts, px=2.0):
        """over the target; origin = its feet; 0 .. 0.8 s gather and hover, 0.88 .. 1.0 fall, then the blast"""
        w, h, ox, oy = 420, 390, 210, 300
        rng = random.Random(4)
        bits = [(rng.uniform(0, TAU), rng.uniform(70, 150), rng.uniform(5, 15), rng.randrange(6), rng.random(), rng.uniform(-2, 2), .010 * i) for i in range(24)]
        orb = [(rng.uniform(0, TAU), rng.uniform(50, 68), rng.uniform(2.2, 5.5), rng.randrange(6), rng.random(), rng.uniform(-13, 13)) for _ in range(12)]
        sp = Spray(300, 5, (150, 620), (.28, .85), a=(math.pi * .92, math.pi * 2.08), born=(0, .06), grav=330)
        ch = Spray(110, 9, (8, 60), (.25, .6), born=(0, .85), grav=-90, flat=1, spread=(38, 34))
        st = Debris(54, 7, (150, 520), (4, 14), a=(-math.pi + .12, -.12), spread=50, born=(0, .03), grav=420)

        def feed(f, t):
            if t < .98:
                hy = HOVER * (1 - prog(t, .88, DET) ** 2.4) - 30 * prog(t, .88, DET) ** 2.4
                m = sstep(1.15, .9, np.hypot(f.X / 34, (f.Y - hy + 10) / 34)) * sstep(.55, .85, sample('fine', f.X / 110, f.Y / 110 + t * 2, 3))
                f.splat(m * .5, .01, .25 + .75 * clamp(core_heat(t)), None, None)
            q = t - DET
            if 0 <= q < .13:
                r = np.hypot(f.X, (f.Y + 26)) + 1
                n = sample('cloud', np.arctan2(f.Y + 26, f.X) / TAU * 2, .3, 6)
                m = np.exp(-(r / (42 + 46 * n)) ** 2) * .9
                f.splat(m, .34, 2.4, f.X / r * 620 * (.5 + n), (f.Y + 26) / r * 460 * (.5 + n) - 170)
                m = np.exp(-((f.X / 95) ** 2 + ((f.Y + 2) / 12) ** 2)) * .6
                f.splat(m, .22, .5, f.X * 5.5, -40)
        sm = Sim(Fluid(w, h, ox, oy, res=1.4, rise=900, cool=2.3, fade=1.0, churn=1500, swirl=16), feed, t0=0.0 if T0 < .5 else .55)
        for t in ts:
            L = HD(w, h, ox, oy, px)
            fl = sm.to(t)
            q = t - DET
            if q < 0:
                form, drop, ht = out3(prog(t, .02, .32)), prog(t, .88, DET) ** 2.4, core_heat(t)
                shake = 1.4 * math.sin(t * 90) * smooth(prog(t, .72, .9))
                y = HOVER * (1 - drop) - 34 * drop + 2.5 * math.sin(t * 5)
                L.add((np.exp(-((L.X / 72) ** 2 + ((L.Y - y) / 72) ** 2) * 1.7) * .30 * ht)[..., None] * ORANGE)
                smoke(L, fl, COAL, MAROON * .5 + .01, .55)
                fire(L, fl, LAVA, .75, t, 1.6, body=COAL)
                a = np.array([.62, .55, .55])
                it, itb = [], []
                for an, r, s, kd, po, w_, bo in bits:                             # stones reeled in from around
                    u = prog(t, bo, bo + .24)
                    if u >= 1:
                        continue
                    z = r * (1 - u ** 1.6)
                    it.append((math.cos(an + u) * z, y + math.sin(an + u) * z * .8, s * (.7 + .3 * u), kd, (po + w_ * t) % 1, clamp(u * 5), .5 * u))
                for an, r, s, kd, po, dy in orb:                                 # moons
                    q_ = an + t * 2.6
                    (it if math.sin(q_) > 0 else itb).append((math.cos(q_) * r * form, y + dy + math.sin(q_) * r * .3 * form, s, kd, (po + t * .8) % 1, form * (1 - drop), .35 * ht))
                rocks(L, itb, a, GOLD * (.5 + ht), (0, y, 0), rim=ORANGE * .5 * ht)
                if drop > 0:                                                      # it falls with a tail of fire
                    k = sstep(y + 6, y - 30, L.Y) * np.exp(-((L.Y - y) / 66) ** 2) * np.exp(-(L.X / (24 + (L.Y - y) * .12)) ** 2)
                    n = sample('ridge', L.X / 70, L.Y / 330 + t * 4, 4)
                    L.add(heat(k * (.25 + 1.8 * n ** 1.4) * drop * 1.6, LAVA))
                core(L, shake, y, CR * (.35 + .65 * form) * (1 + .10 * smooth(prog(t, .80, .98))), t * 1.7 + .5, ht, .02 + .16 * smooth(prog(t, .78, .98)), t, clamp(form * 1.6), smooth(prog(t, .93, 1.0)) * .7)
                rocks(L, it, a, GOLD * (.5 + ht), (0, y, 0), rim=ORANGE * .5 * ht)
                sparks(L, ch.at(t, 0, y), LAVA, 1.9)
                e = math.exp(-abs(t - .34) * 14)
                flare(L, 0, y, 100, 1.1 * e + 1.3 * smooth(prog(t, .9, 1.0)), LAVA, (0, math.pi / 2))
            else:
                hit = math.exp(-q * 5)
                fade = 1 - smooth(prog(q, .62, 1.08))
                L.add((np.exp(-((L.X / 135) ** 2 + ((L.Y + 40) / 105) ** 2) * 1.6) * .85 * hit)[..., None] * ORANGE)
                smoke(L, fl, COAL * 1.6 + .004, MAROON * .55 + .028, .88 * fade, .8 + 1.6 * hit)
                fire(L, fl, LAVA, 1.15 * (1 - smooth(prog(q, .45, 1.0))), t, 1.35, body=COAL * 1.5 if fade > .98 else None)
                c = 1 - prog(q, 0, .24)
                rays(L, 0, -24, 190 * (.7 + .3 * out3(clamp(q / .06))), 1.7 * c ** 1.5, t, LAVA, 11, .88)
                flare(L, 0, -24, 240, 3.0 * c ** 2, LAVA, (0, math.pi / 2))
                rocks(L, st.at(q, 0, -22, 4, (.72, 1.05), glow=1.1 * math.exp(-q * 2.2)), np.array([.62, .5, .48]), GOLD * (2.6 * hit + .5), (0, -20, 10), rim=ORANGE * 1.5 * math.exp(-q * 2.4))
                sparks(L, sp.at(q, 0, -18, 26), LAVA)
            yield L
    return fn


def ground(T0):
    def fn(ts, px=2.0):
        """under the units; origin = the target's feet"""
        for t in ts:
            L = HD(420, 150, 210, 75, px)
            q = t - DET
            n = sample('fine', L.X / 170, L.Y / 52, 3)
            if q < 0:
                g, ht = out3(prog(t, 0, .3)), clamp(core_heat(t), 0, 1.6)
                rho = np.hypot(L.X, L.Y / FL)
                L.cover(np.exp(-(rho / (46 * g + 1)) ** 2), COAL, .55)
                L.add((np.exp(-(rho / 88) ** 2) * .34 * ht * (.35 + .95 * n))[..., None] * ORANGE)
                cracks(L, 0, 0, 74, g * .95, .20 + .55 * ht, LAVA, 12, 9, flat=FL, width=1.9)
                th = np.arctan2(L.Y / FL, L.X) / TAU
                for r, w, s in ((60, 2.0, .10), (60 - 26 * prog(t, .66, 1), 1.0, -.2)):          # the mark where it lands
                    z = sample('ridge', th * 3 + t * s, r / 300, 6)
                    L.add(heat(np.exp(-((rho - r * g) / w) ** 2) * (.4 + 1.3 * z) * (.6 + .7 * ht), LAVA))
            else:
                hit, end = math.exp(-q * 3.2), 1 - smooth(prog(q, .72, 1.08))
                rho = np.hypot(L.X / 142, L.Y / 45)
                L.cover(sstep(1.02, .30, rho + (n - .5) * .5) * out3(clamp(q / .1)), COAL * .6 + .010 * n[..., None], .78 * end)
                L.add((np.exp(-(rho / .85) ** 2) * (1.2 * hit + .22 * end) * (.35 + .95 * n))[..., None] * ORANGE)
                u = clamp(q / .13)
                cracks(L, 0, 0, 168, u, 1.7 * hit + .55 * end, LAVA, 12, 12, flat=FL, width=4.4, dark=end)
                cracks(L, 0, 0, 108, u, 1.3 * hit + .35 * end, LAVA, 4, 8, flat=FL, width=2.4, dark=end * .8)
                for i in range(2):
                    z = clamp((q - .05 * i) / (.46 + .1 * i))
                    if 0 < z < 1:
                        shock(L, 0, 0, 28 + (166 - 30 * i) * out3(z), 28 * (1 - z) + 3, (2.2 - .7 * i) * (1 - z) ** 1.5, t, LAVA, flat=FL, seed=5 + i)
            yield L
    return fn


S = lambda a, b, d=F: [a + (i + .5) * d for i in range(round((b - a) / d))]
T = 1000 / 30
JOBS = {
    'forge-core-call': dict(fn=above(0), ts=S(0, .8), ms=T),
    'forge-core-call-ground': dict(fn=ground(0), ts=S(0, .8), ms=T, sym=True),
    'forge-core-blast': dict(fn=above(.8), ts=S(.8, 2.1), ms=T),
    'forge-core-blast-ground': dict(fn=ground(.8), ts=S(.8, 2.1), ms=T, sym=True),
}
