"""Heads for the drafts: the signed-distance sculptures of sculpt.py ray-marched into normal / material maps for four jaw angles (kept in
the render cache, not in Git). The final version meshes the same sculptures in Blender."""
import math
import os

import numba as nb
import numpy as np

from blend import CACHE
from kit import from_height, heat, relit, sample, sstep
from sculpt import DRAGON, build, field
from tiger import view

# a horned viper: x forward, y side (mirrored), z up
SNAKE = dict(
    head=[(0, (-.42, 0, .08), (.60, .44, .32), .0, 0), (0, (-.34, .36, -.02), (.44, .28, .25), .16, -.05), (0, (.30, 0, .06), (.66, .36, .25), .24, .04), (0, (.86, 0, .02), (.32, .27, .17), .14, .05),
          (0, (1.08, 0, .06), (.12, .16, .11), .06, 0), (0, (.16, .28, .24), (.38, .11, .09), .06, -.10), (2, (.34, .30, .11), (.15, .10, .095), -.03, -.12), (2, (1.10, .09, .09), (.05, .04, .035), -.02, 0),
          (4, (.42, 0, -.18), (.72, .24, .09), -.04, 0)],
    jaw=[(0, (.34, 0, -.33), (.74, .29, .10), .0, 0), (0, (-.16, .30, -.24), (.40, .13, .17), .10, 0), (4, (.44, 0, -.24), (.58, .20, .06), .04, .03)],
    hinge=(-.30, -.16),
    up=[(.86, .15, .46, .046), (.62, .23, .12, .026), (.46, .25, .10, .024), (.30, .26, .10, .022)],
    down=[(.88, .12, .16, .026), (.68, .20, .10, .022), (.50, .22, .10, .022)],
    lip=(-.12, -.26),
    horns=[((.06, .28, .28), (-.55, .22, .75), .46, .070, .010, 5), ((-.22, .34, .26), (-.80, .28, .50), .34, .055, .008, 5), ((-.62, .40, .12), (-.90, .34, .24), .30, .050, .008, 5), ((-.66, .44, -.12), (-.95, .34, -.06), .28, .046, .008, 5)], lift=0.0)
VIEWS = {'snake': (SNAKE, (2, 16, 30, 44), 400, 330, 130, 190, 175, 24, 12), 'dragon': (DRAGON, (6, 18, 30, 40), 470, 400, 130, 228, 215, 26, 6)}


@nb.njit(parallel=True, fastmath=True, cache=True)
def march(W, H, scale, ox, oy, R, E, C):
    out = np.zeros((H, W, 6), np.float32)
    for j in nb.prange(H):
        for i in range(W):
            sx, sz = (i + .5 - ox) / scale, -(j + .5 - oy) / scale
            t = -4.0
            for _ in range(130):
                x = R[0, 0] * sx + R[0, 1] * t + R[0, 2] * sz
                y = R[1, 0] * sx + R[1, 1] * t + R[1, 2] * sz
                z = R[2, 0] * sx + R[2, 1] * t + R[2, 2] * sz
                d, m = field(x, y, z, E, C)
                if d < .003:
                    e = .004
                    gx = field(x + e, y, z, E, C)[0] - field(x - e, y, z, E, C)[0]
                    gy = field(x, y + e, z, E, C)[0] - field(x, y - e, z, E, C)[0]
                    gz = field(x, y, z + e, E, C)[0] - field(x, y, z - e, E, C)[0]
                    n = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
                    gx, gy, gz = gx / n, gy / n, gz / n
                    ao = 0.0
                    for k in range(1, 6):
                        h = .06 * k
                        ao += (h - field(x + gx * h, y + gy * h, z + gz * h, E, C)[0]) / 2 ** k
                    out[j, i, 0] = R[0, 0] * gx + R[1, 0] * gy + R[2, 0] * gz
                    out[j, i, 1] = R[0, 1] * gx + R[1, 1] * gy + R[2, 1] * gz
                    out[j, i, 2] = R[0, 2] * gx + R[1, 2] * gy + R[2, 2] * gz
                    out[j, i, 3] = m + 1
                    out[j, i, 4] = max(0.0, 1 - 4.5 * ao)
                    out[j, i, 5] = x
                    break
                t += d * .75
                if t > 4:
                    break
    return out


_H = {}


def head(name, jaw):
    """normals, silhouette, extra (material 0..6: 1 skin, 3 eye, 4 tooth, 5 mouth, 6 horn; occlusion; forward position) for a jaw opening 0..1"""
    if name not in _H:
        f = f'{CACHE}/bust-{name}.npy'
        if not os.path.exists(f):
            d, jaws, W, H, sc, ox, oy, yaw, pitch = VIEWS[name]
            R = view(math.radians(yaw), math.radians(pitch))
            a = np.stack([march(W, H, sc, ox, oy, R, *build(d, math.radians(j))) for j in jaws])
            np.save(f'{f}.{os.getpid()}.npy', a)
            os.replace(f'{f}.{os.getpid()}.npy', f)
        _H[name] = np.load(f)
    a = _H[name][int(round(max(0, min(1, jaw)) * 3))]
    return a[..., :3], (a[..., 3] > 0).astype(np.float32), a[..., 3:6]


_S = {}


def scaly(name, jaw):
    """the head with small scales worked into its cheeks and neck, for relit(): normals, silhouette, (tooth, mouth + 2 x eye, horn, occlusion)"""
    key = name, int(round(max(0, min(1, jaw)) * 3))
    if key not in _S:
        N, A, E = head(*key[:1], key[1] / 3)
        h, w = A.shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        row = np.floor(y / 9)
        cx, cy = np.mod(x + (row % 2) * 7, 14) - 7, np.mod(y, 9)
        b = from_height(np.clip(1 - np.sqrt((cx / 7) ** 2 + ((cy - 1) / 9) ** 2), 0, 1) * 5.0)
        k = (E[..., 0] == 1) * sstep(1.05, .15, E[..., 2])
        N2 = N + b * np.array([1, 0, 1], np.float32) * k[..., None] * .8
        N2 = N2 / np.maximum(np.linalg.norm(N2, axis=-1, keepdims=True), 1e-3)
        m = E[..., 0]
        _S[key] = N2.astype(np.float32), A.astype(np.float32), np.dstack([m == 4, (m == 5) + 2.0 * (m == 3), m == 6, E[..., 1]]).astype(np.float32)
    return _S[key]


def hide(pal, stops, key_from, glow=1.0, eye=2.6, rim=.55):
    """a shader for scaly(): pal = (deep shadow, skin, light, horn, mouth)"""
    deep, skin, light, horn_c, gum = (np.asarray(c, np.float32) for c in pal)

    def f(n, X, Y, x):
        tooth, red, horn, ao = x[..., 0:1], np.clip(x[..., 1:2], 0, 1), x[..., 2:3], np.clip(x[..., 3:4], 0, 1)
        ey = np.clip(x[..., 1:2] - 1, 0, 1)
        up = np.clip(n[..., 2:3] * .5 + .5, 0, 1)
        base = skin * np.clip(1 - horn - red - tooth, 0, 1) + horn_c * horn + gum * red + tooth * (light * .4 + .35)
        shade = deep + (1 - deep) * up ** 1.3
        dx, dy = key_from[0] - X, key_from[1] - Y
        dist = np.sqrt(dx * dx + dy * dy + 500)
        lam = np.clip((n[..., 0] * dx - n[..., 2] * dy + 20 * -n[..., 1]) / dist, 0, 1)[..., None]
        col = base * shade * (.30 + .70 * ao) * 1.25 + lam * light * .40 * (.3 + .7 * ao)
        r = np.clip(1 + n[..., 1:2], 0, 1) ** 2.2
        sp = np.clip(n[..., 2] * .72 - n[..., 1] * .55 + n[..., 0] * .35, 0, 1) ** 26
        e = heat((r[..., 0] * rim + sp * .9 + ey[..., 0] * eye) * glow, stops)
        return (col * (1 - ey)).astype(np.float32), e
    return f


def bust(L, name, jaw, x, y, scale, angle, pal, stops, key_from, glow=1.0, alpha=1.0, flip=False, mask=None, **k):
    """the head with its neck at (x, y)"""
    N, A, E = scaly(name, jaw)
    relit(L, N, A, x, y, scale, angle, hide(pal, stops, key_from, glow, **k), alpha, flip=flip, extra=E, mask=mask)


def serpent(L, p, w, t, pal, stops, glow=1.0, gone=0.0, seed=1, u0=0.0, u1=1.0, row=6.0, fin=1.0, side=1, ends=None, caps=True, cut=None):
    """a stretch of the body (u0..u1 of the whole, counted from the neck): overlapping scales, a plated belly, a fin of light on the back.
    pal = (shadow, light, belly, plates); side = which way the back looks; ends(u) = alpha along it;
    caps = False leaves the ends open (stretches laid one over the other); cut(X, Y) = where it is seen"""
    ok, u, d = L.path(p, float(np.max(w)) * (2.4 if fin else 1.2) + 2)
    if not ok.any():
        return
    n = len(p)
    ww = np.interp(u, np.linspace(0, 1, n), w).astype(np.float32) + 1e-3
    ln = float(np.hypot(*np.diff(np.asarray(p), axis=0).T).sum())
    s0 = u0 / max(u1 - u0, 1e-3) * ln                                         # so the scales run on from one stretch to the next
    v = d / ww * side
    a = np.clip((ww - np.abs(d)) * L.k + .5, 0, 1) * ok
    if gone > 0:
        a = a * sstep(gone * 1.25 - .12, gone * 1.25 + .05, sample('fine', L.X / 90, L.Y / 90 + t, seed) * .7 + .3 * (1 - u))
    if ends is not None:
        a = a * ends(u0 + (u1 - u0) * u)
    if not caps:
        ok = ok & (u > 1e-5) & (u < 1 - 1e-5)
        a = a * ok
    if cut is not None:
        a = a * cut(L.X, L.Y)
    vv = np.clip(v, -1, 1)
    th = np.arcsin(vv)
    s = (u * ln + s0) / row
    r = np.floor(th * 3.0)
    cx = np.mod(s + (np.mod(r, 2)) * .5, 1) - .15
    cy = np.mod(th * 3.0, 1) - .5
    sc = np.clip(1 - np.sqrt(cx ** 2 * 1.4 + cy ** 2 * 2.6), 0, 1)
    belly = sstep(.38, .52, v)
    plate = np.abs(np.mod(s * .8, 1) - .5) * 2
    lit = np.clip(.62 - .75 * vv - .1, 0, 1) ** 1.2
    dark, light, under, plates = pal
    col = (dark + (light - dark) * (lit * (.45 + .75 * sc))[..., None]) * (1 - belly[..., None]) + (under + plates * plate[..., None]) * belly[..., None]
    L.cover(a, col, .98)
    e = (np.exp(-((np.abs(v) - .94) / .10) ** 2) * .9 + np.exp(-((v + .52) / .14) ** 2) * (.4 + 1.2 * sc) + .06) * a
    L.add(heat(e * glow, stops))
    if fin:
        f = sample('ridge', (u * ln + s0) / 120 - t * 1.4, .3 + v * .10, seed + 4)
        q = -v - .9
        m = ok * (q > 0) * np.clip(1 - q / (.5 + 1.0 * f), 0, 1) * max(0, 1 - gone) * fin
        if ends is not None:
            m = m * ends(u0 + (u1 - u0) * u)
        if cut is not None:
            m = m * cut(L.X, L.Y)
        L.cover(m ** .7, dark * 1.2, .65)
        L.add(heat(m * (.25 + 1.6 * f ** 1.6) * glow, stops))


if __name__ == '__main__':
    import sys
    from PIL import Image
    rows = []
    for k in VIEWS:
        r = []
        for j in range(4):
            N, A, E = head(k, j / 3)
            l = np.array([.45, -.6, .65]) / np.linalg.norm([.45, -.6, .65])
            s = (np.clip((N * l).sum(-1), 0, 1) * .75 + .2) * (.35 + .65 * E[..., 1])
            tint = np.array([[0, 0, 0], [.9, .9, .85], [1, 0, 0], [1, .8, .1], [1, 1, .8], [.8, .2, .2], [1, .7, .2]])[E[..., 0].astype(int)]
            r.append((s[..., None] * tint * 255).clip(0, 255).astype(np.uint8))
        rows.append(np.hstack(r)[:, :1600])
    Image.fromarray(np.vstack([np.pad(r, ((0, 0), (0, 1600 - r.shape[1]), (0, 0))) for r in rows])).save(sys.argv[1])
