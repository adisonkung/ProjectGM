"""The spirit tiger's head: a signed-distance sculpture, ray-marched to position / normal / material maps for a few jaw angles.
usage: python tiger.py -> tiger.npz"""
import math
import os

import numba as nb
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# (part, centre x fwd / y side / z up, radii, blend); part 0 fur, 1 nose, 5 inner ear; mirrored in y when y != 0
SKULL = [
    (0, (-.05, 0, .16), (.92, .80, .76), .0), (0, (.34, 0, .46), (.60, .56, .40), .22), (0, (.80, 0, .27), (.66, .25, .25), .16),
    (0, (1.00, 0, .00), (.60, .43, .32), .16), (0, (1.30, .20, -.08), (.35, .25, .24), .07), (0, (.22, .66, -.16), (.60, .36, .52), .20),
    (0, (.02, .88, -.30), (.44, .26, .46), .16), (0, (.70, .36, .53), (.32, .22, .12), .07), (0, (.98, .26, .43), (.20, .14, .09), .08), (0, (.60, .50, .12), (.34, .20, .15), .10),
    (0, (-.80, 0, -.14), (.80, .66, .70), .28), (0, (-.20, .62, .80), (.15, .29, .30), .10), (1, (1.56, 0, .13), (.17, .20, .12), .05),
    (4, (.50, 0, -.42), (.62, .27, .22), .06),
]
JAW = [(0, (.62, 0, -.60), (.80, .40, .19), .0), (0, (1.24, 0, -.56), (.28, .25, .19), .10), (0, (.10, .52, -.52), (.46, .24, .30), .12)]
HINGE = (.05, -.34)


def build(jaw):
    P, T = [], []
    ca, sa = math.cos(-jaw), math.sin(-jaw)
    for grp, parts in ((0, SKULL), (1, JAW)):
        for mat, c, r, k in parts:
            for s in ((1, -1) if c[1] else (1,)):
                x, y, z = c[0], c[1] * s, c[2]
                a = 0.0
                if grp:
                    dx, dz = x - HINGE[0], z - HINGE[1]
                    x, z, a = HINGE[0] + dx * ca - dz * sa, HINGE[1] + dx * sa + dz * ca, -jaw
                P.append((x, y, z, *r, k, a, mat))
    # teeth: cones (base, direction, length, radius)
    for s in (1, -1):
        for x, y, ln, r in ((1.40, .20, .44, .085), (1.12, .27, .17, .06), (.92, .30, .15, .06), (1.53, .07, .13, .04)):
            T.append((x, y * s, -.20, .06, 0, -1, ln, r))
        for x, y, ln, r in ((1.33, .17, .42, .08), (1.06, .24, .22, .06), (.86, .26, .20, .06), (1.42, .05, .16, .04)):
            dx, dz = x - HINGE[0], -.53 - HINGE[1]
            T.append((HINGE[0] + dx * ca - dz * sa, y * s, HINGE[1] + dx * sa + dz * ca, -sa * 1.0 + .0, 0, ca, ln, r))
    return np.array(P, np.float64), np.array(T, np.float64)


@nb.njit(fastmath=True, cache=True)
def field(x, y, z, P, T):
    d, m = 1e9, 0
    for i in range(P.shape[0]):
        cx, cy, cz, rx, ry, rz, k, a, mat = P[i]
        px, py, pz = x - cx, y - cy, z - cz
        if a != 0:
            c, s = math.cos(-a), math.sin(-a)
            px, pz = px * c - pz * s, px * s + pz * c
        q = math.sqrt((px / rx) ** 2 + (py / ry) ** 2 + (pz / rz) ** 2)
        g = math.sqrt((px / rx ** 2) ** 2 + (py / ry ** 2) ** 2 + (pz / rz ** 2) ** 2) + 1e-9
        e = q * (q - 1) / g
        if k > 0 and d < 1e8:
            h = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = int(mat)
            d = min(d, e) - h * h * k * .25
        elif e < d:
            d, m = e, int(mat)
    # carve: eye sockets, ear cups, nostrils
    ay = abs(y)
    s = math.sqrt(((x - .93) / 1.0) ** 2 + ((ay - .40) / 1.0) ** 2 + ((z - .345) / .55) ** 2) - .135
    if -s > d:
        d = -s
    e = math.sqrt(((x + .06) / .12) ** 2 + ((ay - .64) / .19) ** 2 + ((z - .84) / .20) ** 2)
    e = (e - 1) * .10
    if -e > d:
        d, m = -e, 5
    s = math.sqrt((x - 1.70) ** 2 + (ay - .10) ** 2 + (z - .11) ** 2) - .055
    if -s > d:
        d = -s
    e = math.sqrt((x - .875) ** 2 + (ay - .375) ** 2 + (z - .345) ** 2) - .105
    if e < d:
        d, m = e, 2
    for i in range(T.shape[0]):
        bx, by, bz, ux, uy, uz, ln, r = T[i]
        n = math.sqrt(ux * ux + uy * uy + uz * uz)
        ux, uy, uz = ux / n, uy / n, uz / n
        px, py, pz = x - bx, y - by, z - bz
        h = min(max(px * ux + py * uy + pz * uz, -.05), ln)
        rr = r * (1 - max(h, 0) / ln) ** .8 + .004
        px, py, pz = px - ux * h, py - uy * h, pz - uz * h
        e = math.sqrt(px * px + py * py + pz * pz) - rr
        if e < d:
            d, m = e, 3
    return d, m


@nb.njit(parallel=True, fastmath=True, cache=True)
def march(W, H, scale, ox, oy, R, P, T):
    out = np.zeros((H, W, 8), np.float32)
    for j in nb.prange(H):
        for i in range(W):
            sx, sz = (i + .5 - ox) / scale, -(j + .5 - oy) / scale
            t = -4.0
            for _ in range(110):
                x = R[0, 0] * sx + R[0, 1] * t + R[0, 2] * sz
                y = R[1, 0] * sx + R[1, 1] * t + R[1, 2] * sz
                z = R[2, 0] * sx + R[2, 1] * t + R[2, 2] * sz
                d, m = field(x, y, z, P, T)
                if d < .003:
                    e = .004
                    gx = field(x + e, y, z, P, T)[0] - field(x - e, y, z, P, T)[0]
                    gy = field(x, y + e, z, P, T)[0] - field(x, y - e, z, P, T)[0]
                    gz = field(x, y, z + e, P, T)[0] - field(x, y, z - e, P, T)[0]
                    n = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
                    gx, gy, gz = gx / n, gy / n, gz / n
                    ao = 0.0
                    for k in range(1, 6):
                        h = .07 * k
                        ao += (h - field(x + gx * h, y + gy * h, z + gz * h, P, T)[0]) / 2 ** k
                    out[j, i, 0], out[j, i, 1], out[j, i, 2] = x, y, z
                    out[j, i, 3] = R[0, 0] * gx + R[1, 0] * gy + R[2, 0] * gz
                    out[j, i, 4] = R[0, 1] * gx + R[1, 1] * gy + R[2, 1] * gz
                    out[j, i, 5] = R[0, 2] * gx + R[1, 2] * gy + R[2, 2] * gz
                    out[j, i, 6] = m + 1
                    out[j, i, 7] = max(0.0, 1 - 4.5 * ao)
                    break
                t += d * .8
                if t > 4:
                    break
    return out


def view(yaw, pitch):
    """columns = screen right, into the screen, screen up in head space"""
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    right = np.array([cy, sy, 0])
    fwd = np.array([-sy * cp, cy * cp, -sp])
    return np.stack([right, fwd, np.cross(right, fwd)], 1)


JAWS = (4, 14, 24, 34, 42)
W, H, SC, OX, OY = 440, 380, 122, 190, 185


def main():
    R = view(math.radians(40), math.radians(4))
    a = np.stack([march(W, H, SC, OX, OY, R, *build(math.radians(j))) for j in JAWS])
    np.savez_compressed(f'{HERE}/tiger.npz', a=a.astype(np.float16))
    return a


if __name__ == '__main__':
    import sys, time
    t = time.time()
    a = main()
    print(a.shape, time.time() - t)
    if len(sys.argv) > 1:
        from PIL import Image
        r = []
        for b in a[[0, 2, 4]]:
            l = np.array([.45, -.6, .65]) / np.linalg.norm([.45, -.6, .65])
            s = np.clip((b[..., 3:6] * l).sum(-1), 0, 1) * .75 + .2
            s = s * (.35 + .65 * b[..., 7])
            tint = np.array([[0, 0, 0], [1, .6, .3], [.5, .2, .2], [.4, 1, 1], [1, 1, .9], [1, .1, .05], [.6, .3, .3]])[b[..., 6].astype(int)]
            r.append((s[..., None] * tint * 255).clip(0, 255).astype(np.uint8))
        Image.fromarray(np.hstack(r)).save(sys.argv[1])
