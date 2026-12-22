"""Signed-distance sculptures for the drafts: a skull and an eastern dragon's head, ray-marched to normal / material maps for a few jaw angles.
usage: python sculpt.py [preview.png] -> heads.npz"""
import math
import os

import numba as nb
import numpy as np

from tiger import view

HERE = os.path.dirname(os.path.abspath(__file__))
# ellipsoid: (material, centre x forward / y side / z up, radii, blend, tilt in the x-z plane); y != 0 is mirrored; blend < 0 carves
SKULL = dict(
    head=[(0, (-.08, 0, .36), (.78, .64, .62), .0, 0), (0, (.42, 0, .30), (.42, .56, .46), .20, 0), (0, (.64, .30, .43), (.25, .27, .13), .06, .28), (0, (.56, 0, -.06), (.36, .34, .34), .16, 0),
          (0, (.70, 0, -.26), (.30, .32, .20), .10, 0), (0, (.48, .50, .00), (.34, .13, .11), .08, .25), (0, (.04, .60, .02), (.36, .10, .10), .08, 0),
          (2, (.74, .27, .20), (.30, .185, .185), -.05, 0), (2, (.98, .075, -.02), (.22, .070, .13), -.03, .1), (0, (.34, .74, .20), (.26, .20, .16), -.10, 0), (2, (.30, 0, -.42), (.52, .24, .22), -.05, 0)],
    jaw=[(0, (.60, 0, -.66), (.34, .27, .13), .0, 0), (0, (.34, .32, -.60), (.46, .11, .17), .10, .12), (0, (-.04, .44, -.32), (.19, .10, .36), .12, 0), (0, (.82, 0, -.70), (.14, .17, .14), .08, 0)],
    hinge=(-.06, -.14),
    up=[(.95, .05, .17, .046), (.92, .14, .17, .048), (.85, .215, .19, .050), (.75, .265, .15, .048), (.63, .285, .14, .050), (.50, .29, .12, .050)],
    down=[(.86, .05, .15, .042), (.83, .13, .15, .044), (.76, .20, .17, .046), (.66, .245, .14, .046), (.54, .27, .13, .048)],
    lip=(-.34, -.62), horns=[], lift=0.0)
DRAGON = dict(
    head=[(0, (-.30, 0, .10), (.70, .52, .50), .0, 0), (0, (.34, 0, .10), (.66, .40, .32), .22, .06), (0, (1.00, 0, .00), (.62, .30, .21), .16, .04), (0, (1.46, 0, .06), (.26, .30, .19), .10, 0),
          (0, (1.52, .15, .15), (.13, .12, .10), .06, 0), (0, (.34, .33, .36), (.36, .15, .10), .06, -.22), (0, (.20, .44, .02), (.36, .16, .22), .12, 0), (0, (.94, 0, .22), (.42, .10, .08), .10, .02),
          (0, (-.28, .52, -.10), (.36, .12, .26), .12, .3), (2, (.44, .37, .20), (.15, .12, .085), -.03, -.25), (2, (1.66, .13, .13), (.07, .05, .045), -.02, 0), (4, (.70, 0, -.20), (.78, .21, .10), -.04, 0)],
    jaw=[(0, (.66, 0, -.40), (.80, .25, .11), .0, .0), (0, (1.28, 0, -.36), (.22, .22, .12), .10, 0), (0, (.04, .32, -.32), (.40, .12, .20), .10, 0), (4, (.80, 0, -.28), (.58, .15, .07), .04, .05), (0, (1.16, 0, -.54), (.18, .05, .16), .06, .5)],
    hinge=(-.02, -.22),
    up=[(1.58, .10, .13, .034), (1.46, .20, .34, .056), (1.28, .235, .16, .040), (1.10, .245, .20, .046), (.92, .25, .16, .042), (.74, .26, .18, .044), (.56, .27, .14, .040)],
    down=[(1.40, .06, .12, .032), (1.32, .165, .31, .052), (1.12, .19, .15, .038), (.94, .20, .18, .042), (.76, .21, .14, .040), (.58, .22, .16, .040)],
    lip=(-.13, -.33),
    # antlers and brow / jaw spikes: base, direction, length, radii, material
    horns=[((-.14, .24, .46), (-.62, .22, .72), .62, .085, .060, 5), ((-.52, .37, .90), (-.95, .18, .28), .74, .062, .014, 5), ((-.36, .32, .72), (.10, .22, .95), .42, .050, .010, 5), ((-.84, .43, 1.00), (-.30, .10, .95), .34, .036, .008, 5),
           ((-.50, .52, .02), (-.95, .34, .10), .50, .085, .008, 0), ((-.42, .50, -.24), (-.90, .36, -.28), .44, .075, .008, 0), ((.10, .42, .42), (-.85, .30, .40), .34, .060, .008, 0)], lift=0.0)


def build(d, jaw):
    E, C = [], []
    ca, sa = math.cos(-jaw), math.sin(-jaw)
    hx, hz = d['hinge']

    def turn(x, z):
        dx, dz = x - hx, z - hz
        return hx + dx * ca - dz * sa, hz + dx * sa + dz * ca
    for grp in ('head', 'jaw'):
        for m, c, r, k, a in d[grp]:
            for s in ((1, -1) if c[1] else (1,)):
                x, y, z = c[0], c[1] * s, c[2]
                if grp == 'jaw':
                    x, z = turn(x, z)
                    a2 = a - jaw
                else:
                    a2 = a
                E.append((x, y, z, *r, k, a2, m))
    for s in (1, -1):
        for x, y, ln, r in d['up']:
            C.append((x, y * s, d['lip'][0], .10, 0, -1, ln, r, .006, 3, 0))
        for x, y, ln, r in d['down']:
            X, Z = turn(x, d['lip'][1])
            C.append((X, y * s, Z, -sa, 0, ca, ln, r, .006, 3, 0))
        for b, v, ln, r0, r1, m in d['horns']:
            C.append((b[0], b[1] * s, b[2], v[0], v[1] * s, v[2], ln, r0, r1, m, .06))
    order = sorted(range(len(E)), key=lambda i: E[i][6] < 0)
    return np.array([E[i] for i in order], np.float64), np.array(C, np.float64)


@nb.njit(fastmath=True, cache=True)
def field(x, y, z, E, C):
    d, m = 1e9, 0
    for i in range(E.shape[0]):
        cx, cy, cz, rx, ry, rz, k, a, mat = E[i]
        px, py, pz = x - cx, y - cy, z - cz
        c, s = math.cos(a), math.sin(a)
        px, pz = px * c + pz * s, -px * s + pz * c
        q = math.sqrt((px / rx) ** 2 + (py / ry) ** 2 + (pz / rz) ** 2)
        g = math.sqrt((px / rx ** 2) ** 2 + (py / ry ** 2) ** 2 + (pz / rz ** 2) ** 2) + 1e-9
        e = q * (q - 1) / g
        if k < 0:
            h = max(-k - abs(-e - d), 0.0) / -k
            if -e > d:
                m = int(mat)
            d = max(d, -e) + h * h * -k * .25
        elif k > 0 and d < 1e8:
            h = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = int(mat)
            d = min(d, e) - h * h * k * .25
        elif e < d:
            d, m = e, int(mat)
    for i in range(C.shape[0]):
        bx, by, bz, ux, uy, uz, ln, r0, r1, mat, k = C[i]
        n = math.sqrt(ux * ux + uy * uy + uz * uz)
        ux, uy, uz = ux / n, uy / n, uz / n
        px, py, pz = x - bx, y - by, z - bz
        h = min(max(px * ux + py * uy + pz * uz, -.03), ln)
        rr = r0 + (r1 - r0) * max(h, 0) / ln
        px, py, pz = px - ux * h, py - uy * h, pz - uz * h
        e = math.sqrt(px * px + py * py + pz * pz) - rr
        if k > 0:
            q = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = int(mat)
            d = min(d, e) - q * q * k * .25
        elif e < d:
            d, m = e, int(mat)
    return d, m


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


VIEWS = {'skull': (SKULL, (2, 14, 28, 40), 380, 360, 130, 165, 180, 34, 4), 'dragon': (DRAGON, (6, 18, 30, 40), 470, 400, 130, 228, 215, 26, 6)}


def main():
    out = {}
    for k, (d, jaws, W, H, sc, ox, oy, yaw, pitch) in VIEWS.items():
        R = view(math.radians(yaw), math.radians(pitch))
        a = np.stack([march(W, H, sc, ox, oy, R, *build(d, math.radians(j))) for j in jaws])
        a[..., :3] *= 127
        a[..., 4] *= 127
        a[..., 5] *= 50                                                      # x forward, -2.5 .. 2.5
        out[k] = np.clip(np.round(a), -127, 127).astype(np.int8)
    np.savez_compressed(f'{HERE}/heads.npz', **out)
    return out


_H = None


def head(name, jaw):
    """normals, silhouette, extra (material 0..5, ambient occlusion, forward position) for a jaw opening 0..1"""
    global _H
    if _H is None:
        z = np.load(f'{HERE}/heads.npz')
        _H = {k: z[k] / np.array([127, 127, 127, 1, 127, 50], np.float32) for k in z.files}
    a = _H[name][int(round(max(0, min(1, jaw)) * 3))]
    return a[..., :3], (a[..., 3] > 0).astype(np.float32), a[..., 3:6]


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    a = main()
    print({k: v.shape for k, v in a.items()}, round(time.time() - t, 1), 's')
    if len(sys.argv) > 1:
        from PIL import Image
        rows = []
        for k, v in a.items():
            r = []
            for b in v / np.array([127, 127, 127, 1, 127, 50], np.float32):
                l = np.array([.45, -.6, .65]) / np.linalg.norm([.45, -.6, .65])
                s = np.clip((b[..., :3] * l).sum(-1), 0, 1) * .75 + .2
                s = s * (.35 + .65 * b[..., 4])
                tint = np.array([[0, 0, 0], [.9, .9, .85], [1, 0, 0], [.25, .1, .1], [1, 1, .8], [.8, .2, .2], [1, .7, .2]])[b[..., 3].astype(int)]
                r.append((s[..., None] * tint * 255).clip(0, 255).astype(np.uint8))
            rows.append(np.hstack(r)[:, :1680])
        w = max(r.shape[1] for r in rows)
        Image.fromarray(np.vstack([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows])).save(sys.argv[1])
