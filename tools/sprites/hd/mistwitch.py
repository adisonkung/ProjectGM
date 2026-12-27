"""Mist Witch, F8-16. Black Fog — she turns her lantern over and night runs out of it; where it lies down a marsh grows out of the ground, with black
reeds and little lamps that lead nobody home. Veil Curse — she spins a web in the air, ring by ring while she casts; it closes round the strongest
hero and hangs there with the dew of the fog on it, and every thread holds a movement back."""
import math
import random

import numpy as np

import kit
import titan as T
from extra import cover, window
from kit import TAU, Spray, clamp, flare, heat, hexc, out3, prog, rays, sample, shock, smooth, sparks, sstep
from vapor import plume

NIGHT, INDIGO, LILAC, LAMP, PALE = hexc('07060f'), hexc('1d1a3c'), hexc('a99be8'), hexc('ffd98a'), hexc('fffaf0')
FOG = (hexc('100e20') * 1.0, hexc('6f6aa6') * .80)
WAN = [(0, LILAC * 0), (.10, INDIGO * 1.1), (.32, hexc('4a42a0') * .55), (.70, LILAC * .85), (1.2, LILAC * 1.3 + PALE * .6), (1.9, PALE * 2.6), (3.2, PALE * 7)]
WARM = [(0, LAMP * 0), (.12, hexc('5a2f08') * .6), (.36, LAMP * .45), (.75, LAMP * 1.3), (1.3, LAMP * 2.0 + PALE * .7), (2.1, PALE * 4), (3.2, PALE * 7)]


class HD(kit.HD):
    burn = (.13, .12, .14)


# ------------------------------------------------------------------ Black Fog
def lamp(L, x, y, s, e, light=0.0, swing=0.0):
    """a little iron lantern with a warm flame; (x, y) = its ring"""
    if e <= .02:
        return
    c, si = math.cos(swing), math.sin(swing)
    P = lambda u, v: (x + (u * c - v * si) * s, y + (u * si + v * c) * s)
    L.add(heat(np.exp(-(((L.X - P(0, 11)[0]) / (15 * s)) ** 2 + ((L.Y - P(0, 11)[1]) / (16 * s)) ** 2)) * (.34 + .5 * light) * e, WARM))
    glass = L.poly([P(-4.2, 6), P(4.2, 6), P(3.4, 16), P(-3.4, 16)])
    L.cover(glass, hexc('4a2408') * .8, .7 * e)
    fx, fy = P(0, 12)
    L.add(heat((glass * .45 + np.exp(-(((L.X - fx) / (1.9 * s)) ** 2 + ((L.Y - fy) / (3.4 * s)) ** 2)) * 1.9) * (1 + light) * e, WARM))
    iron = L.poly([P(-5.6, 6.4), P(5.6, 6.4), P(1.4, 1.6), P(-1.4, 1.6)], [P(-4.6, 15.6), P(4.6, 15.6), P(4.0, 17.8), P(-4.0, 17.8)],
                  [P(-4.6, 6), P(-3.6, 6), P(-3.0, 16), P(-4.0, 16)], [P(4.6, 6), P(3.6, 6), P(3.0, 16), P(4.0, 16)], [P(-.55, 6), P(.55, 6), P(.5, 16), P(-.5, 16)])
    L.cover(iron, NIGHT * 1.6 + LAMP * .035, e)
    r = np.hypot(L.X - x, L.Y - y) / s
    L.cover(np.exp(-((r - 2.0) / .55) ** 2), NIGHT * 1.6, e)


def bank(A, y, amp, wide, ph, e, seed, way=1, tone=1.0, dens=.92):
    """one long roll of fog lying on the ground line y"""
    sl = window(A, (-wide - 6, y - amp * 1.9), (wide + 6, y + 16))
    if sl is None or e <= .02:
        return
    X, Y = A.X[sl], A.Y[sl]
    env = np.clip(1 - (X / wide) ** 2, 0, 1) ** .55
    n = sample('cloud', X / 230 + way * ph + seed * .37, np.float32(seed * .21), seed)
    n2 = sample('cloud', X / 104 + way * ph * 2 + seed * .2, Y / 80 + .5 * seed, seed + 3)
    top = y - env * amp * (.30 + 1.05 * n + .32 * (n2 - .5)) * (.3 + .7 * e)
    d = sstep(-3, 9, Y - top) * sstep(y + 14, y - 4, Y) * env ** .8
    wis = sample('cloud', X / 150 + way * ph, (Y - top) / 60 + seed * .3 - .0, seed + 6)
    d = d * sstep(.02, .42, wis + .55 * np.clip((Y - top) / amp, 0, 1))
    li = np.exp(-np.maximum(Y - top, 0) / 8.5) * (.40 + .75 * n2) + .20 * wis
    cover(A, sl, d * dens * e, FOG[0] * tone + FOG[1] * tone * li[..., None])
    A.light[sl] += heat(d * np.exp(-np.maximum(Y - top, 0) / 5) * .30 * n2 * e, WAN)


_r = random.Random(6)
REEDS = [(_r.uniform(-84, 84), _r.uniform(-26, 40), _r.uniform(24, 52), _r.uniform(-.20, .20), i, _r.random() < .45) for i in range(26)]
LAMPS = [(-58, 6, 40, .95, 0), (40, -18, 52, .85, 2.1), (66, 22, 34, 1.05, 4.0), (-14, 30, 30, .9, 5.2)]                # x, ground, height, size, beat


def reed(A, x, y, h, lean, i, head, ph, e):
    k = np.linspace(0, 1, 20)
    h = h * e
    sw = (.09 * math.sin(TAU * ph + i * 1.3) + lean)
    p = np.stack([x + sw * h * k ** 1.8, y - h * k], 1)
    ok, u, d = A.path(p, 4)
    w = 1.15 * (1 - u) ** .5 + .25
    if head:
        w = np.maximum(w, 2.2 * np.sqrt(np.clip(1 - ((u - .80) / .13) ** 2, 0, 1)))
    m = np.clip((w - np.abs(d)) * A.k * .8 + .5, 0, 1) * ok
    A.cover(m, NIGHT * 1.3 + INDIGO * (.35 * np.clip(.5 - d / np.maximum(w, .3) * .5, 0, 1) * u)[..., None], min(1, e * 2))


def marsh(kind):
    TL, IN, OUT = 1.8, .6, .6

    def fn(ts, px=1.25):
        for t in ts:
            B, L = HD(280, 210, 140, 126, px), HD(280, 210, 140, 126, px)
            ph = (t - IN if kind == 'rise' else t) / TL
            e = smooth(clamp(t / .5)) if kind == 'rise' else 1 - smooth(clamp(t / OUT)) if kind == 'sink' else 1.0
            grow = out3(clamp((t - .12) / .42)) if kind == 'rise' else (1 - smooth(clamp(t / .45))) if kind == 'sink' else 1.0
            rx, ry = 108 * (.25 + .75 * out3(clamp(t / .42)) if kind == 'rise' else 1), 62
            q = np.hypot(B.X / rx, (B.Y - 4) / (ry * rx / 108))
            th = np.arctan2((B.Y - 4) / ry, B.X / rx) / TAU
            n = sample('cloud', th * 2 + .06 * math.sin(TAU * ph), q * .5 - ph, 4)
            n2 = sample('ridge', B.X / 210 + ph, B.Y / 90, 5)
            B.cover(sstep(1.04, .72, q + .26 * (n - .5)) * .90 * e, NIGHT + INDIGO * (.20 + .55 * n ** 2)[..., None])
            B.add(heat(sstep(1.0, .5, q) * (n2 ** 2 * .42 + .06) * e, WAN))
            for x, y, h, s, b in LAMPS:                                         # their light lies on the black water
                B.add(heat(np.exp(-(((B.X - x) / 17) ** 2 + ((B.Y - y) / 6.5) ** 2)) * (.42 + .12 * math.sin(TAU * ph + b)) * grow * e, WARM))
            layers = [(-52, 26, 74, 7, 1), (-38, 30, 94, 1, -1), (-29, 15, 92, 2, 1), (-6, 27, 108, 3, -1), (14, 26, 110, 4, 1), (34, 24, 98, 5, -1), (50, 18, 74, 6, 1)]
            # (ground line, height, half width, seed, way); the third is thin: it only takes the feet of whoever stands in the upper lane
            todo = [(y, 'bank', (y, am, w, sd, wy)) for y, am, w, sd, wy in layers] + [(y, 'reed', (x, y, h, ln, i, hd)) for x, y, h, ln, i, hd in REEDS] + [(y + .5, 'lamp', (x, y, h, s, b)) for x, y, h, s, b in LAMPS]
            for y, what, a in sorted(todo, key=lambda z: z[0]):
                A = B if y < (-30 if what == 'bank' else -12) else L
                if what == 'bank':
                    yy, am, w, sd, wy = a
                    bank(A, yy, am, w * rx / 108, ph, e, sd, wy, .80 + .05 * sd, .62 if sd == 2 else .55 if sd == 3 else .80 if A is L else .92)
                elif what == 'reed':
                    x, yy, h, ln, i, hd = a
                    if abs(x) < rx:
                        reed(A, x, yy, h, ln, i, hd, ph, grow)
                else:
                    x, yy, h, s, b = a
                    bob = 2.4 * math.sin(TAU * ph + b)
                    lamp(A, x + 2 * math.sin(TAU * ph + b + 1), yy - (h + bob) * (.25 + .75 * grow) - 16, s, grow * min(1, e * 1.4), .10 * math.sin(TAU * ph * 2 + b) + (.9 * math.exp(-max(0, t - .3) * 7) if kind == 'rise' else 0), .10 * math.sin(TAU * ph + b))
            yield B, L
    return fn


def pour(ts, px=1.5):
    """origin = her feet, 1.5 s: the night runs out of her lantern"""
    r = random.Random(4)
    mo = [(r.uniform(-70, 90), r.uniform(-14, 18), r.uniform(.2, 1.2), r.uniform(.3, .5), r.uniform(.3, .9)) for _ in range(50)]
    for t in ts:
        B, L = HD(230, 200, 100, 158, px), HD(230, 200, 100, 158, px)
        k = smooth(clamp(t / 1.3))
        u = smooth(prog(t, .15, .5))
        hx, hy = 21 + 5 * u, -58 - 18 * u
        rho = np.hypot(B.X - 8, (B.Y - 2) / .40)
        n = sample('cloud', B.X / 130 + t * .2, B.Y / 60, 5)
        r0 = 18 + 62 * k
        B.cover(sstep(r0, r0 * .55, rho + 26 * (n - .5)) * .86 * clamp(t * 3), NIGHT + INDIGO * (.2 + .6 * n ** 2)[..., None])
        bank(B, -7, 18, 34 + 52 * k, t * .5, k, 2, 1)
        fall = smooth(prog(t, .30, .70))
        if fall > .02:
            plume(L, hx, hy + 8, -(-hy + 2) * fall, 6, 21, -4, t * 1.3, .92, *FOG, WAN, .25, 4, 1, .92, .14, 46)
        bank(L, 11, 17, 26 + 50 * k, t * .5, k, 4, -1, 1.05, .82)
        gl = .55 + .45 * math.sin(t * 13) ** 2
        L.add(heat(np.exp(-(np.hypot(L.X - hx, L.Y - hy) / (9 + 8 * k)) ** 2) * (.55 + .7 * k * gl) * clamp(t * 5), WARM))
        L.add(heat(np.exp(-(np.hypot(L.X - hx, L.Y - hy) / 3.2) ** 2) * 1.6 * clamp(t * 5), WARM))
        for i, (a, hh) in enumerate(((2.5, 62), (3.6, 88), (.25, 84))):         # three of her lamps come up out of it
            g = out3(clamp((t - .45 - .28 * i) / .4))
            if g > .02:
                lamp(B, math.cos(a) * 54 + 2 * math.sin(t * 3 + i), 4 - hh * g - 14, .85, min(1, g * 2), .5 * math.exp(-max(0, t - .5 - .28 * i) * 6), .12 * math.sin(t * 3 + i * 2))
        it = []
        for x, y, b, lf, w in mo:
            z = (t - b) / lf
            if 0 < z < 1:
                f = lambda s: (hx + (x - hx) * s ** .8, hy + (y - hy) * s ** 1.7)
                it.append((*f(max(0, z - .06)), *f(z), w, math.sin(math.pi * z) * .8))
        sparks(L, it, WAN, 1.2)
        if t > 1.25:
            flare(L, hx, hy, 56 * prog(t, 1.25, 1.48) + 2, .7, WARM, (0, math.pi / 2))
        yield B, L


# ------------------------------------------------------------------ Veil Curse
def make_web(spokes, rings, seed, rx, ry):
    r = random.Random(seed)
    an = [TAU * (i + r.uniform(-.24, .24)) / spokes for i in range(spokes)]
    ln = [r.uniform(.90, 1.12) for _ in range(spokes)]
    rad = [(j + 1) / rings + r.uniform(-.018, .018) for j in range(rings)]
    return an, ln, rad, rx, ry


WEB = make_web(13, 8, 3, 58, 66)
SPUN = make_web(12, 8, 8, 46, 46)


def web_items(web, cx, cy, spoke, ring, ph=0.0, sway=0.0, k=1.0):
    """threads of a web grown so far: spoke 0..1, ring 0..rings. -> streaks, beads"""
    an, ln, rad, rx, ry = web
    n = len(an)
    P = lambda i, q: (cx + math.cos(an[i % n]) * rx * k * ln[i % n] * q + sway * math.sin(TAU * ph + q * 3 + i) * q, cy + math.sin(an[i % n]) * ry * k * ln[i % n] * q + sway * .6 * math.cos(TAU * ph + i * 1.7) * q)
    it, beads = [], []
    for i in range(n):
        s = clamp(spoke * 1.6 - .6 * ((i * 5) % n) / n)
        if s > .02:
            a, b = P(i, 0), P(i, .5 * s)
            c = P(i, s)
            it += [(*a, *b, .85, .85), (*b, *c, .85, .75)]
    for j, q in enumerate(rad):
        f = clamp(ring - j)
        if f <= 0:
            continue
        for i in range(int(math.ceil(f * n))):
            part = clamp(f * n - i)
            a, b = P(i, q), P(i + 1, q)
            m = ((a[0] + b[0]) / 2 + (cx - (a[0] + b[0]) / 2) * .10, (a[1] + b[1]) / 2 + (cy - (a[1] + b[1]) / 2) * .10 + 1.0)   # each piece hangs a little toward the middle
            pr = a
            for z in (.25, .5, .75, 1.0):
                if z > part + .01:
                    break
                x = (1 - z) ** 2 * a[0] + 2 * z * (1 - z) * m[0] + z * z * b[0]
                y = (1 - z) ** 2 * a[1] + 2 * z * (1 - z) * m[1] + z * z * b[1]
                it.append((*pr, x, y, .65, .62))
                if (i * 7 + j * 3 + int(z * 4)) % 4 == 0:
                    beads.append((x, y + .8, .9 + .5 * ((i + j) % 3) / 2, (i * 3 + j * 5) % 11))
                pr = (x, y)
    return it, beads


def draw_web(A, it, beads, e, ph=0.0, light=0.0, body=.55):
    if not it or e <= .02:
        return
    m = A.streaks(it)
    A.cover(np.clip(A.blur(m, .9) * 1.5, 0, 1) * body * e, NIGHT)
    A.add(heat((m * (.62 + 1.3 * light) + A.blur(m, 1.3) * (.35 + .9 * light)) * e, WAN))
    for x, y, r, b in beads:                                                    # dew
        sl = window(A, (x - r * 5, y - r * 5), (x + r * 5, y + r * 5))
        if sl is None:
            continue
        X, Y = A.X[sl] - x, A.Y[sl] - y
        tw = .35 + .65 * max(0, math.sin(TAU * (ph + b / 11))) ** 4
        A.light[sl] += heat((np.exp(-(X * X + Y * Y) / (r * r)) * (1.0 + 1.6 * tw) + np.exp(-(X * X + Y * Y) / (r * 3) ** 2) * .22 * tw) * e, WAN if b % 3 else WARM)


def spin(ts, px=1.75):
    """origin = her feet, 2.2 s: a ring of the web for every quarter of a second"""
    for t in ts:
        B, L = HD(220, 230, 96, 190, px), HD(220, 230, 96, 190, px)
        cx, cy = 34, -112
        k = smooth(clamp(t / 1.9))
        hx, hy = 21, -88
        B.add(heat(np.exp(-(((B.X - cx) / 52) ** 2 + ((B.Y - cy) / 50) ** 2)) * .22 * k, WAN))
        plume(B, cx, cy + 56, 110, 40, 48, 0, t * .5, .60 * k, *FOG, WAN, .10, 3, 1, .62, .02, 80)
        ring = clamp((t - .28) / 1.62) * 8
        fold = smooth(prog(t, 1.98, 2.2))
        it, beads = web_items(SPUN, cx + 26 * fold, cy + 10 * fold, clamp(t / .34), ring, t * .4, 1.2, (1 - .45 * fold) * (1 + .03 * math.sin(t * 6)))
        draw_web(L, it, beads, 1, t * 1.3, .22 + .7 * fold)
        j = min(7, int(ring))                                                   # where she is spinning
        if .28 < t < 1.92:
            i = (ring - j) * 12
            a0, a1 = SPUN[0][int(i) % 12], SPUN[0][(int(i) + 1) % 12] + (TAU if int(i) == 11 else 0)
            a = a0 + (a1 - a0) * (i % 1)
            x, y = cx + math.cos(a) * 46 * SPUN[2][j], cy + math.sin(a) * 46 * SPUN[2][j]
            m = L.streaks([(hx, hy, x, y, .8, .8)])
            L.add(heat(m * .9 + L.blur(m, 1.4) * .5, WAN))
            L.add(heat(np.exp(-(np.hypot(L.X - x, L.Y - y) / 2.8) ** 2) * 1.9, WAN))
            flare(L, x, y, 26, .9, WAN, (0, math.pi / 2))
        L.add(heat(np.exp(-(np.hypot(L.X - hx, L.Y - hy) / 6) ** 2) * (.6 + .5 * k), WAN))
        yield B, L


T3 = 1.8
WRAP = [((-44, -88), (26, 2)), ((46, -84), (-26, 4)), ((-54, -48), (50, -30)), ((-40, -14), (54, -58))]


def veil(kind):
    """on the hero. Origin = the feet"""
    IN, OUT = .5, .55

    def fn(ts, px=1.5):
        r = random.Random(9)
        sp = Spray(46, 5, (40, 190), (.2, .5), size=(.2, .7), born=(0, .1), grav=60, flat=1, spread=(30, 40))
        fl = [(r.uniform(-50, 50), r.uniform(-104, -10), r.uniform(1.0, 1.8), r.uniform(0, .12), r.uniform(-14, 14), r.randrange(11)) for _ in range(34)]
        for t in ts:
            B, L = HD(170, 180, 85, 145, px), HD(170, 180, 85, 145, px)
            ph = (t - IN if kind == 'on' else t) / T3
            gone = smooth(prog(t, .02, .36)) if kind == 'off' else 0
            e = clamp(t / .06) if kind == 'on' else 1 - gone
            hit = math.exp(-((t - .20) / .05) ** 2) if kind == 'on' and t < .2 else math.exp(-(t - .20) / .09) if kind == 'on' else 0
            draw = out3(clamp(t / .20)) if kind == 'on' else 1
            big = 1 + 1.1 * (1 - draw) if kind == 'on' else 1 + .10 * gone
            B.add(heat(np.exp(-((B.X / 34) ** 2 + ((B.Y - 1) / 10) ** 2)) * .22 * e, WAN))
            plume(B, 0, 8, 66, 34, 28, 0, ph, .75 * e * draw, *FOG, WAN, .12, 5, 1, .70, .04, 62)
            it, beads = web_items(WEB, 0, -46, 1, 8 * clamp((t - .06) / .22) if kind == 'on' else 8, ph, 1.1, big)
            if kind == 'off':                                                   # the threads snap from the outside in
                rr = random.Random(2)
                it = [q for q in it if rr.random() > gone * 1.15]
                it = [(x0, y0 + 26 * gone ** 2, x1, y1 + 30 * gone ** 2, w, en) for x0, y0, x1, y1, w, en in it]
            draw_web(B, it, beads if kind != 'off' else [], e, ph, .9 * hit + .10)
            wr, wb = [], []
            for i, (a, b) in enumerate(WRAP):                                  # and some of them run across the body
                u = clamp((t - .10 - .025 * i) / .10) if kind == 'on' else 1
                if u <= 0:
                    continue
                pr = None
                for z in np.linspace(0, u, 9):
                    bow = math.sin(math.pi * z)
                    x = a[0] + (b[0] - a[0]) * z + (3.0 + .8 * math.sin(TAU * ph + i)) * bow * (1 if i % 2 else -1) * (1 + 3 * gone)
                    y = a[1] + (b[1] - a[1]) * z + 3.5 * bow + 30 * gone ** 2
                    if pr and (kind != 'off' or random.Random(i * 31 + int(z * 9)).random() > gone):
                        wr.append((*pr, x, y, .5, .62))
                        if int(z * 8.1) % 2 == i % 2:
                            wb.append((x, y + .8, 1.0, (i * 4 + int(z * 9)) % 11))
                    pr = (x, y)
            draw_web(L, wr, wb if kind != 'off' else [], e, ph, .7 * hit, .4)
            bank(L, 10, 13, 40, ph, .8 * e * draw, 5, 1, 1.0, .62)
            if kind == 'on':
                flare(L, 0, -46, 110, 1.2 * hit, WAN, (.5, .5 + math.pi / 2))
                z = clamp((t - .18) / .28)
                if 0 < z < 1:
                    shock(B, 0, 0, 12 + 48 * out3(z), 9 * (1 - z) + 1.5, 1.0 * (1 - z), t, WAN, .36, 5)
                sparks(L, sp.at(t - .16, 0, -46), WAN, 1.4)
            if kind == 'off':
                for x, y, s, b, vx, c in fl:                                    # the dew falls
                    q = t - b
                    if q > 0:
                        X, Y = x + vx * q, y + 210 * q * q
                        if Y < 8:
                            L.add(heat(np.exp(-((L.X - X) ** 2 + (L.Y - Y) ** 2) / s ** 2) * 1.5 * (1 - smooth(prog(t, .35, .55))), WAN if c % 3 else WARM))
            yield B, L
    return fn


JOBS = {
    'witch-pour': T.job(pour, 1.5, 18),
    'witch-fog-rise': T.job(marsh('rise'), .6, 20),
    'witch-fog': T.job(marsh('hold'), 1.8, 14),
    'witch-fog-sink': T.job(marsh('sink'), .6, 18),
    'witch-spin': T.job(spin, 2.2, 16),
    'witch-web-on': T.job(veil('on'), .5, 28),
    'witch-web': T.job(veil('hold'), T3, 12),
    'witch-web-off': T.job(veil('off'), .55, 22),
}
