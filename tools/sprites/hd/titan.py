"""Code-drawn stand-ins shared by the boss skills: chiselled rock spires, bark, briars, braided roots, mushrooms, slabs of earth.
The final version gets these solids from Blender (blend.py)."""
import math
import random

import cv2
import numpy as np

from extra import cover, window
from kit import TAU, clamp, curve, from_height, heat, relit, sample, smooth, sstep

Q = 2.4                                                                       # sprite px per atlas px
_S = {}


def spire(w, h, seed, bend=0.0, blunt=0.0):
    """a splinter of rock standing on its broad end, hewn into flat faces: normals, silhouette, seams; foot in the middle of the lower edge"""
    key = (w, h, seed, bend, blunt)
    if key in _S:
        return _S[key]
    r = random.Random(seed)
    W, H = int((w * 2.5 + 10) * Q), int((h + 6) * Q)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    z = (H - 1 - y) / Q / h
    U = (x - W / 2) / Q - bend * w * np.clip(z, 0, 1) ** 2
    n1 = sample('cloud', U / 90 + seed * .13, z * h / 90, seed)
    prof = w * (blunt + (1 - blunt) * np.clip(1 - z, 0, 1) ** .78) * (1 + .12 * np.sin(z * 9 + seed)) * np.clip((1 - z) * h / 5, 0, 1) ** .5 + 1e-3
    d = np.full_like(U, 1e3)
    for i in range(4):
        ph = -1.22 + 2.44 * (i + r.uniform(.25, .75)) / 4
        c = 0
        for k in range(3):                                                  # every face is broken two or three times on its way up
            zk, s = r.uniform(.12, .85), r.uniform(-.16, .16)
            c = c + s * sstep(zk - .02, zk + .02, z + .10 * U / w)
        d = np.minimum(d, (prof * (1.0 + r.uniform(-.20, .12) + c) - U * math.sin(ph)) / math.cos(ph))
    A = np.clip(d * Q * .5 + .5, 0, 1) * (z < 1) * (z > -.01)
    seam = sample('ridge', U / 70 + seed * .3, z * h / 110 + .12 * n1, seed + 2)
    dep = np.clip(d, 0, None) + (sample('fine', U / 60, z * h / 60, seed + 3) - .5) * .7 - np.clip(seam - .72, 0, 1) * 7
    N = from_height(cv2.GaussianBlur((dep * Q).astype(np.float32), (0, 0), 1.0))
    # clefts wide enough to be seen from afar: a few that run from the foot upward, forking
    run = np.zeros_like(U)
    for i in range(3):
        c = r.uniform(-.55, .55) * prof + 7 * (sample('cloud', z * h / 120 + i * .31, np.float32(seed * .17), seed + 5 + i) - .5) + r.uniform(-4, 4) * z
        wd = (1.5 + .5 * i) * min(1.0, .35 + w / 38) * np.clip(1 - z / r.uniform(.55, .95), 0, 1) ** .7 + 1e-3
        run = np.maximum(run, np.exp(-((U - c) / wd) ** 2) * (z < .95) * np.clip(wd * 2, 0, 1))
    _S[key] = N, A.astype(np.float32), np.maximum(np.clip((seam - .70) / .30, 0, 1) ** 1.3 * .5, run).astype(np.float32)
    return _S[key]


def stone(alb, key=(-.55, -.45, .70), kcol=(1.5, 1.42, 1.3), amb=(.34, .37, .46), under=None, foot=(0, 0), reach=60, stops=None, glow=0.0, fade=1.0, h=100, seed=1):
    """shader for a spire: daylight from the upper left, `under` = coloured light that comes up from the ground at `foot`"""
    k = np.asarray(key, np.float32) / np.linalg.norm(key)
    alb, kcol, amb = (np.asarray(v, np.float32) for v in (alb, kcol, amb))

    def f(n, X, Y, e):
        lam = np.clip((n * k).sum(-1), 0, 1)
        sky = np.clip(n[..., 2] * .5 + .5, 0, 1)
        g = (.66 + .62 * sample('fine', X / 80, Y / 80, seed) * (.6 + .8 * sample('cloud', X / 70, Y / 70, seed + 1)))[..., None]
        c = alb * g * (sky[..., None] * amb + (lam ** 1.25)[..., None] * kcol)
        low = np.exp(-np.maximum(foot[1] - Y, 0) / reach)
        if under is not None:
            up = np.clip(.45 - n[..., 2] * .75 - n[..., 0] * np.sign(X - foot[0]) * .5, 0, 1.4) * low
            c = c + alb * g * up[..., None] * np.asarray(under, np.float32)
        c = c * (1 - .8 * e)[..., None]
        return c.astype(np.float32), heat(e * glow * (.55 + .9 * low) * fade, stops) if stops is not None else None
    return f


def stand(L, s, x, foot, shade, k=1.0, lean=0.0, up=1.0, alpha=1.0, gone=0.0, seed=1, flip=False):
    """a spire with its foot at (x, foot); up = how much of it is out of the ground"""
    N, A, E = s
    h, w = A.shape
    ln = h / Q * k
    sink = (1 - up) * ln
    sx, sy = math.sin(lean), -math.cos(lean)
    cx, cy = x + sx * (ln / 2 - sink), foot + sy * (ln / 2 - sink)

    def mask(X, Y):
        m = np.clip((foot + 1.5 + 2.5 * (sample('fine', X / 60, np.float32(seed * .3), seed) - .5) - Y) * L.k * .5 + .5, 0, 1)
        if gone > 0:
            m = m * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 90, Y / 90, seed) * .7 + .3 * np.clip((foot - Y) / ln, 0, 1))
        return m
    relit(L, N, A, cx, cy, k / Q, lean, shade, alpha, flip=flip, mask=mask, extra=E)


# ------------------------------------------------------------------ wood
def bark(L, pts, widths, alb, t=0.0, seed=1, key=(-.5, -.62, .60), kcol=(1.55, 1.45, 1.2), amb=(.34, .40, .42), under=None, foot=0.0, reach=50, stops=None, sap=0.0, run=0.0,
         alpha=1.0, gone=0.0, below=None, rough=1.0, knots=0.0, moss=None, twist=5.0):
    """a root: fibres wind along it, light catches the ridges, sap glows in the clefts; below = ground line that swallows it"""
    w = float(np.max(widths))
    if w < .3:
        return
    p = np.asarray(pts, np.float32)
    lo, hi = p.min(0) - w * 1.3 - 2, p.max(0) + w * 1.3 + 2
    sl = window(L, lo, hi)
    if sl is None:
        return
    ok, u, d = L.path(p, w * 1.3 + 1)
    ok, u, d, X, Y = ok[sl], u[sl], d[sl], L.X[sl], L.Y[sl]
    if not ok.any():
        return
    n = len(p)
    kk = np.linspace(0, 1, n)
    ln = float(np.hypot(*np.diff(p, axis=0).T).sum())
    ww = np.interp(u, kk, widths).astype(np.float32) + 1e-3
    s = u * ln
    if knots:
        ww = ww * (1 + knots * (sample('cloud', s / 120, np.float32(seed * .37), seed) - .5) * 2)
    v = d / ww
    tg = np.gradient(p, axis=0)
    tg /= np.hypot(tg[:, 0], tg[:, 1])[:, None] + 1e-6
    tx, ty = np.interp(u, kk, tg[:, 0]).astype(np.float32), np.interp(u, kk, tg[:, 1]).astype(np.float32)
    # the fibres wind round the stem: v is the angle across it
    th = np.arcsin(np.clip(v, -1, 1)) / math.pi
    q = th * (.55 + w / 60) + s / (twist * 60) + seed * .31
    f1 = sample('ridge', q, s / 420 + seed * .17, seed)
    f2 = sample('fine', q * 1.7, s / 150, seed + 1)
    a = np.clip((ww * (1 + .10 * (f1 - .5)) - np.abs(d)) * L.k * .8 + .5, 0, 1) * ok * (ww > .2)
    if below is not None:
        a = a * np.clip((below + 2 * (sample('fine', X / 50, np.float32(seed * .3), seed) - .5) - Y) * L.k * .5 + .5, 0, 1)
    if gone > 0:
        a = a * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, seed))
    if alpha != 1:
        a = a * alpha
    vb = np.clip(v + ((f1 - .45) * .55 + (f2 - .5) * .35) * rough, -1, 1)
    nx, ny, nz = -ty * vb, tx * vb, np.sqrt(np.maximum(1 - vb * vb, 0))
    k = np.asarray(key, np.float32) / np.linalg.norm(key)
    lam = np.clip(nx * k[0] + ny * k[1] + nz * k[2], 0, 1)
    sky = np.clip(.5 - ny * .5, 0, 1)
    cleft = np.clip((f1 - .62) / .38, 0, 1) ** 1.4
    alb = np.asarray(alb, np.float32)
    base = alb * (.62 + .75 * f2)[..., None] * (1 - .72 * cleft)[..., None]
    if moss is not None:
        m = sstep(.45, .85, -ny * .6 + .75 * sample('cloud', s / 130, v * .2 + seed * .2, seed + 4))
        base = base * (1 - m)[..., None] + np.asarray(moss, np.float32) * (m * (.6 + .8 * f2))[..., None]
    col = base * (sky[..., None] * np.asarray(amb, np.float32) + (lam ** 1.3)[..., None] * np.asarray(kcol, np.float32))
    if under is not None:
        col = col + base * (np.clip(.35 + ny * .8, 0, 1) * np.exp(-np.maximum(foot - Y, 0) / reach))[..., None] * np.asarray(under, np.float32)
    cover(L, sl, a, col.astype(np.float32))
    if stops is not None and sap > 0:
        fl = .35 + 1.3 * np.exp(-((np.mod(u * 1.0 - run, 1) - .5) / .16) ** 2) if run is not None else 1
        L.light[sl] += heat(cleft * fl * sap * a, stops)
    return a


def braid(L, pts, w, n, turns, alb, phase=0.0, taper=None, size=.62, seed=1, **kw):
    """n roots twisted round each other along a path; w = half width of the whole"""
    p = np.asarray(pts, np.float32)
    m = len(p)
    k = np.linspace(0, 1, m)
    tp = np.ones(m) if taper is None else np.asarray(taper, np.float32)
    tg = np.gradient(p, axis=0)
    tg /= np.hypot(tg[:, 0], tg[:, 1])[:, None] + 1e-6
    nn = np.stack([-tg[:, 1], tg[:, 0]], 1)
    segs = []
    for i in range(n):
        a = phase + TAU * i / n + TAU * turns * k
        q = p + nn * (np.sin(a) * w * (1 - size * .5) * tp)[:, None]
        dep = np.cos(a)
        cut = np.flatnonzero(np.diff(np.sign(dep)) != 0) + 1
        for c in np.split(np.arange(m), cut):
            if len(c) < 1:
                continue
            c = np.arange(max(0, c[0] - 2), min(m, c[-1] + 3))
            if len(c) > 3:
                segs.append((float(dep[c].mean()), i, c, q))
    for dep, i, c, q in sorted(segs, key=lambda s: s[0]):
        kc = dict(kw)
        shade = .62 + .38 * clamp(dep * .5 + .5)
        kc['kcol'] = tuple(np.asarray(kw.get('kcol', (1.55, 1.45, 1.2))) * shade)
        kc['amb'] = tuple(np.asarray(kw.get('amb', (.34, .40, .42))) * shade)
        bark(L, q[c], np.maximum(w * size * tp[c], .3), alb, seed=seed + i, **kc)


def thorn(L, x, y, ln, a, w, alb, tipc, alpha=1.0, below=None):
    """one hooked thorn"""
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v: (x + c * u - s * v, y + s * u + c * v)
    poly = [P(-1, -w), P(ln * .45, -w * .52), P(ln, w * .55), P(ln * .5, w * .55), P(-1, w)]
    p = np.asarray(poly, np.float32)
    sl = window(L, p.min(0) - 2, p.max(0) + 2)
    if sl is None or ln < 1:
        return
    o = np.array([sl[1].start, sl[0].start], np.float32)
    m = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), np.uint8)
    cv2.fillPoly(m, [np.round((L.to(p) - o) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = np.clip((X * c + Y * s) / ln, 0, 1), (-X * s + Y * c) / w
    m = m.astype(np.float32) / 255 * alpha
    if below is not None:
        m = m * (L.Y[sl] < below)
    lit = np.clip(.45 - .55 * v * (1 if c > 0 else -1) + .25, .12, 1.2)[..., None]
    cover(L, sl, m, (np.asarray(alb) * (1 - u)[..., None] + np.asarray(tipc) * u[..., None]) * lit)


def briar(L, pts, widths, alb, tipc, seed=1, every=13, size=9, grow=1.0, **kw):
    """a stem with thorns on both sides"""
    p = np.asarray(pts, np.float32)
    r = random.Random(seed)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    todo = []
    q, side = every * .6, r.choice((-1, 1))
    while q < s[-1] - 3:
        x, y = np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])
        x2, y2 = np.interp(min(q + 3, s[-1]), s, p[:, 0]), np.interp(min(q + 3, s[-1]), s, p[:, 1])
        w = float(np.interp(q, s, widths))
        a = math.atan2(y2 - y, x2 - x)
        todo.append((x + math.cos(a + side * math.pi / 2) * w * .7, y + math.sin(a + side * math.pi / 2) * w * .7, size * r.uniform(.7, 1.15) * clamp(w / 3.0) * grow, a + side * r.uniform(.95, 1.25), max(1.0, w * .62)))
        q += every * r.uniform(.7, 1.3)
        side = -side
    for i, th in enumerate(todo):
        thorn(L, *th, alb, tipc, kw.get('alpha', 1.0) * clamp((1 - kw.get('gone', 0) * 1.3) * 4 - (i * .37 % 1) * 2), kw.get('below'))
    bark(L, pts, widths, alb, seed=seed, **kw)


# ------------------------------------------------------------------ leaves
def leaf(L, x, y, ln, a, turn, col, alpha=1.0, glow=0.0, stops=None):
    """a small leaf seen under any angle"""
    c, s = math.cos(a), math.sin(a)
    w = ln * .34 * max(.12, abs(turn))
    sl = window(L, (x - ln, y - ln), (x + ln, y + ln))
    if sl is None or alpha <= .02:
        return
    X, Y = L.X[sl] - x, L.Y[sl] - y
    u, v = (X * c + Y * s) / ln, -X * s + Y * c
    prof = w * np.clip(1 - (2 * u) ** 2, 0, 1) ** .7 * (1 - .5 * u) + 1e-3
    m = np.clip((prof - np.abs(v)) * L.k * .8 + .4, 0, 1) * (np.abs(u) < .5) * alpha
    lit = (.55 + .6 * np.clip(.5 - v / prof * .6 * np.sign(turn), 0, 1) + .35 * (turn > 0))[..., None] * (1 - .35 * np.exp(-(v / .5) ** 2))[..., None]
    cover(L, sl, m, np.asarray(col) * lit)
    if glow and stops is not None:
        L.light[sl] += heat(m * glow, stops)


class Leaves:
    """leaves thrown up or drifting"""

    def __init__(self, n, seed, speed, size=(4, 8), life=(.6, 1.2), a=(-math.pi, 0), spread=(20, 6), born=(0, .1), grav=70, cols=()):
        r = random.Random(seed)
        self.g, self.cols = grav, cols
        self.p = [(r.uniform(*a), r.uniform(*speed), r.uniform(*size), r.uniform(*life), r.uniform(*born), r.uniform(-spread[0], spread[0]), r.uniform(-spread[1], spread[1]),
                   r.uniform(0, TAU), r.uniform(-7, 7), r.uniform(0, TAU), r.uniform(5, 12), r.randrange(len(cols))) for _ in range(n)]

    def draw(self, L, t, x=0, y=0, glow=0.0, stops=None, floor=None):
        for a, v, sz, lf, bo, dx, dy, ro, sp, tu, ts, c in self.p:
            q = (t - bo) / lf
            if not 0 < q < 1:
                continue
            s = t - bo
            dist = v * (1 - math.exp(-2.6 * s)) / 2.6
            px, py = x + dx + math.cos(a) * dist + 6 * math.sin(s * 5 + tu), y + dy + math.sin(a) * dist + self.g * s * s
            if floor is not None and py > floor + dy:
                py = floor + dy
            leaf(L, px, py, sz, ro + sp * s, math.sin(tu + ts * s), self.cols[c], clamp(q * 10) * clamp((1 - q) * 3), glow, stops)


# ------------------------------------------------------------------ slabs of ground
def slab(L, x, y, w, h, tilt, seed, top, side, under=(0, 0, 0), alpha=1.0, thick=.42):
    """a plate of turf broken out of the ground: grass on top, earth on the broken edge"""
    r = random.Random(seed)
    n = 7
    c, s = math.cos(tilt), math.sin(tilt)
    pts = []
    for i in range(n):
        a = TAU * i / n + r.uniform(-.3, .3)
        k = r.uniform(.72, 1.05)
        px, py = math.cos(a) * w * k, math.sin(a) * h * k
        pts.append((x + px * c - py * s * .4, y + px * s + py * c))
    p = np.asarray(pts, np.float32)
    dn = np.array([s * -.5, 1.0]) * h * thick * 2.2
    for q, col, em in ((np.concatenate([p, p + dn]), side, under), (p, top, (0, 0, 0))):
        q = cv2.convexHull(q.astype(np.float32))[:, 0]
        sl = window(L, q.min(0) - 2, q.max(0) + 2)
        if sl is None:
            return
        o = np.array([sl[1].start, sl[0].start], np.float32)
        m = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), np.uint8)
        cv2.fillPoly(m, [np.round((L.to(q) - o) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        g = .55 + .9 * sample('fine', (L.X[sl] - x) / 70, (L.Y[sl] - y) / 70, seed)
        cover(L, sl, m.astype(np.float32) / 255 * alpha, np.asarray(col) * g[..., None] + np.asarray(em) * np.clip((L.Y[sl] - y) / (h * 2) + .2, 0, 1)[..., None])


# ------------------------------------------------------------------ mushrooms
def cap_sprite(seed, high=.72, warts=9):
    """a toadstool cap from slightly above: normals, silhouette, (warts + 2 * rim light)"""
    key = ('cap', seed, high, warts)
    if key in _S:
        return _S[key]
    r = random.Random(seed)
    W, H = 220, 190
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x - W / 2) / 104, (y - 150) / 104                               # the rim is an ellipse round (0, 0), the crown stands `high` over it
    f = .30
    rim = 1 + .05 * np.sin(np.arctan2(Y / f, X) * 5 + seed)
    # upper surface: half an ellipsoid; the front edge of the rim hangs a little lower
    q = np.sqrt(np.clip(1 - (X / rim) ** 2, 0, 1))
    top, low = -high * q ** .9, f * q
    A = np.clip((Y - top) * 52 + .5, 0, 1) * np.clip((low - Y) * 52 + .5, 0, 1) * (np.abs(X) < rim)
    k = np.clip((low - Y) / np.maximum(low - top, 1e-3), 0, 1)               # 0 at the front rim, 1 at the far edge
    nx, nzu = X / rim, np.sin(k * math.pi * .62 + .18)
    ny = -np.cos(k * math.pi * .62 + .18)
    s = np.sqrt(np.clip(1 - nx * nx * .92, 0.02, 1))
    N = np.dstack([nx * .96, ny * s, nzu * s])
    b = (sample('cloud', X * .35 + seed * .2, Y * .35, seed) - .5) * .35
    N[..., 0] += b
    N[..., 2] += (sample('cloud', X * .35, Y * .35 + seed * .3, seed + 1) - .5) * .35
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-6
    wt = np.zeros_like(X)
    for i in range(warts):
        a, d = r.uniform(-1.0, 1.0), r.uniform(.12, .92)
        qx = a * .86
        qq = math.sqrt(max(0, 1 - qx * qx))
        cy = f * qq - d * (f * qq + high * qq ** .9)
        rr = r.uniform(.05, .11) * (1 - .5 * abs(qx))
        wt = np.maximum(wt, np.clip((1 - np.hypot((X - qx) / rr, (Y - cy) / (rr * (.55 + .4 * d)))) * 3, 0, 1))
    hem = np.exp(-((low - Y) / .055) ** 2) * A
    _S[key] = N.astype(np.float32), A.astype(np.float32), (np.round(wt * 15) / 15 + 2 * np.clip(hem, 0, 1)).astype(np.float32)
    return _S[key]


def mushroom(L, x, foot, h, w, seed, pal, stops, lean=0.0, glow=1.0, alpha=1.0, gone=0.0, sun=(-.45, -.60, .66), swell=1.0, below=None):
    """pal = (stem, cap dark, cap, sheen, wart); h = to the rim, w = half width of the cap. A sixth colour makes the warts blisters that shine"""
    if h * swell < 2 or alpha <= .02:
        return
    stem, dark, base, sheen, wart = (np.asarray(c, np.float32) for c in pal[:5])
    sore = 2.0 if len(pal) > 5 else 0
    tx, ty = x + lean * h, foot - h
    k = np.linspace(0, 1, 18)
    pts = np.stack([x + lean * h * k ** 1.6, foot - h * k], 1)
    ww = w * (.26 + .16 * (1 - k) ** 2.4 + .05 * np.sin(k * 7))
    bark(L, pts, ww, stem, seed=seed, rough=.45, kcol=(1.3, 1.1, 1.05), amb=(.42, .36, .42), alpha=alpha, gone=gone, below=below, twist=2.5, under=np.asarray(stops[-2][1]) * .22, foot=foot - h * .2, reach=h)
    # the underside glows onto the stem
    L.add(heat(np.exp(-(((L.X - tx) / (w * .72)) ** 2 + ((L.Y - ty - w * .14) / (w * .22)) ** 2)) * .85 * glow * alpha * (1 - gone), stops))
    N, A, E = cap_sprite(seed % 7, .62 + .16 * ((seed * 37) % 5) / 4)
    s = np.asarray(sun, np.float32) / np.linalg.norm(sun)
    hv = s + np.array([0, -1, 0], np.float32)
    hv /= np.linalg.norm(hv)

    def f(n, X, Y, e):
        hem, wt = np.floor(e / 2 + .02), np.mod(e, 2)
        hem, wt = np.clip(e / 2, 0, 1) * (e > 1.02), np.clip(np.where(e > 1.02, e - 2 * np.clip(e / 2, 0, 1), e), 0, 1)
        lam = np.clip((n * s).sum(-1), 0, 1)
        sp = np.clip((n * hv).sum(-1), 0, 1)
        v = sample('ridge', (X - tx) / 70 + seed * .2, (Y - ty) / 70, seed)
        c = dark + base * (lam ** 1.15 * (.75 + .5 * v))[..., None] + sheen * (sp ** 40 * 1.3 + sp ** 9 * .10)[..., None]
        c = c * (1 - wt)[..., None] + wart * ((.25 + .9 * lam) * wt)[..., None]
        fr = np.clip(1 + n[..., 1], 0, 1) ** 2.2
        return c.astype(np.float32), heat((hem * 1.5 + fr * .28 + np.clip(v - .62, 0, 1) * (1.1 + sore * .9) * (1 - wt) + wt * sore * .55) * glow, stops)
    g = None
    if gone > 0:
        g = lambda X, Y: sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', X / 80, Y / 80, seed))
    q = w / 104 * swell
    a = lean * .9
    off = (150 - 95) * q                                                      # the sprite's middle against the rim
    relit(L, N, A, tx + math.sin(a) * off, ty - math.cos(a) * off + w * .05, q, a, f, alpha, mask=g, extra=E)


# ------------------------------------------------------------------ cloth and dust
def cloth(L, x, y, w, h, t, cols, seed=1, drop=1.0, gone=0.0, alpha=1.0, sway=6.0, stops=None, hem=.6, lean=0.0):
    """a long torn standard hanging from (x, y): cols = (shadow, base, sheen)"""
    sl = window(L, (x - w - sway * 2 - abs(lean) * h - 4, y - 3), (x + w + sway * 2 + abs(lean) * h + 4, y + h * 1.05 + 3))
    if sl is None or drop <= .02:
        return
    v = np.clip((L.Y[sl] - y) / h, -.02, 2)
    dx = sway * np.maximum(v, 0) ** 1.3 * np.sin(v * 4.2 - t * 3.1 + seed) + lean * h * v
    u = (L.X[sl] - x - dx) / (w * (1 - .10 * v + .05 * np.sin(v * 7 - t * 3 + seed)))
    torn = .70 + .26 * sample('cloud', u * .30 + seed * .3, np.float32(seed * .1), seed) + .16 * (sample('fine', u * .6 + seed * .2, np.float32(.3), seed + 1) - .5)
    end = np.minimum(torn, drop * 1.05)
    k = L.k * .8
    a = np.clip((1 - np.abs(u)) * w * k + .5, 0, 1) * np.clip((end - v) * h * k + .5, 0, 1) * (v > 0)
    hole = sample('fine', u * .35 + seed * .13, v * h / 170, seed + 2)
    a = a * sstep(.95 - .10 * v, .90 - .10 * v, hole * (.6 + .45 * v))
    if gone > 0:
        a = a * sstep(gone * 1.25 - .14, gone * 1.25 + .04, sample('fine', L.X[sl] / 90, L.Y[sl] / 90, seed))
    f = np.clip(np.sin(u * 5.2 + 1.7 * np.sin(v * 3 - t * 2.6 + seed) + seed) * (.35 + .65 * v) * .5 + .5, 0, 1)
    g = np.sin(u * 11 + 2.1 * np.sin(v * 4 - t * 2.2) + seed * 2) * .5 + .5
    wv = .84 + .32 * sample('fine', L.X[sl] / 30, L.Y[sl] / 30, seed)
    sh, ba, se = (np.asarray(c, np.float32) for c in cols)
    cover(L, sl, a * alpha, (sh + ba * (f ** 1.3 * .85 + .15 * g)[..., None] + se * (f ** 8 * .55)[..., None]) * wv[..., None])
    if stops is not None:
        L.light[sl] += heat((np.exp(-((np.abs(u) - .86) / .05) ** 2) * hem + np.exp(-((end - v) * h / 3) ** 2) * hem * .6) * a * alpha, stops)


_P = {}


def puff_sprite(i):
    """a ball of dust, lit from above: normals, density"""
    if i not in _P:
        n = 128
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        x, y = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
        c = sample('cloud', x * .28 + i * .19, y * .28 + i * .31, 11 + i) * .7 + sample('fine', x * .30 + i * .4, y * .30, 21 + i) * .3
        rho = np.hypot(x, y)
        d = np.clip(1.02 - rho - .62 * (1 - c), 0, 1)
        h = np.sqrt(np.clip(1 - rho ** 2, 0, 1)) * 26 + c * 34
        _P[i] = from_height(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.6)), sstep(.0, .42, d).astype(np.float32)
    return _P[i]


def puffs(L, items, col, lit=(1.0, .95, .88), glow=None, stops=None):
    """[(x, y, radius, alpha, kind, turn)]: smoke and dust as soft balls, the far ones first"""
    col, lit = np.asarray(col, np.float32), np.asarray(lit, np.float32)
    for x, y, r, al, i, a in sorted(items, key=lambda q: q[1]):
        N, A = puff_sprite(int(i) % 6)

        def f(n, X, Y):
            v = np.clip(.40 + .62 * n[..., 2] - .26 * n[..., 0], .10, 1.25)[..., None]
            c = (col * v * lit).astype(np.float32)
            return (c, heat(np.clip(-n[..., 2] + .1, 0, 1) * glow, stops)) if glow else c
        relit(L, N, A, x, y, r / 58, a, f, clamp(al))


class Dust:
    """dust driven outward over the ground from a ring of radius r0"""

    def __init__(self, n, seed, r0, reach, size=(10, 22), life=(.55, 1.0), flat=.46, lift=26, a=(0, TAU)):
        r = random.Random(seed)
        self.flat = flat
        self.p = [(r.uniform(*a), r0 * r.uniform(.7, 1.1), reach * r.uniform(.45, 1.05), r.uniform(*size), r.uniform(*life), r.uniform(0, .06), lift * r.uniform(.2, 1.1), r.randrange(6), r.uniform(0, TAU), r.uniform(-1, 1)) for _ in range(n)]

    def at(self, t, x=0, y=0, front=None, alpha=.8):
        out = []
        for a, r0, rc, sz, lf, bo, up, k, tu, sp in self.p:
            q = (t - bo) / lf
            if not 0 < q < 1 or (front is not None and (math.sin(a) > 0) != front):
                continue
            r = r0 + rc * (1 - (1 - q) ** 2.6)
            out.append((x + math.cos(a) * r, y + math.sin(a) * r * self.flat - up * q - sz * .35, sz * (.55 + .9 * q), alpha * clamp(q * 9) * (1 - q) ** 1.1, k, tu + sp * q))
        return out
