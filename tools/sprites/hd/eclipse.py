"""A black sun: the hole itself and the burning disc round it, with the light really bent. Every pixel is a ray that is followed back past the
hole (Schwarzschild, lengths in radii of the horizon) and remembers where it went through the disc: that is what folds the far side of the
disc up over the top and draws the thin ring round the black."""
import math

import cv2
import numba as nb
import numpy as np

from kit import TAU, heat, sample, sstep

RIN, ROUT = 2.7, 15.0


@nb.njit(fastmath=True, cache=True)
def trace(X, Y, tilt, roll, rout):
    """X, Y in horizon radii, y up -> for the first three passes through the disc (r, angle, light toward us)"""
    h, w = X.shape
    out = np.zeros((3, h, w, 3), np.float32)
    ct, st, cr, sr = math.cos(tilt), math.sin(tilt), math.cos(roll), math.sin(roll)
    nx, ny, nz = -sr * ct, cr * ct, st                                       # the axis of the disc, x right / y up / z toward us
    ax, ay, az = cr, sr, 0.0
    bx, by, bz = ny * az - nz * ay, nz * ax - nx * az, nx * ay - ny * ax
    for i in range(h):
        for j in range(w):
            x, y, z = float(X[i, j]), float(Y[i, j]), 26.0
            if x * x + y * y > (rout * 1.08) ** 2:
                continue
            vx, vy, vz = 0.0, 0.0, -1.0
            h2 = x * x + y * y
            s, k = x * nx + y * ny + z * nz, 0
            for _ in range(420):
                r2 = x * x + y * y + z * z
                r = math.sqrt(r2)
                if r < 1.0 or (z < -26 and vz < 0) or (r > 34):
                    break
                dt = max(.03, .10 * (r - .85))
                g = -1.5 * h2 / (r2 * r2 * r)
                vx, vy, vz = vx + g * x * dt, vy + g * y * dt, vz + g * z * dt
                x1, y1, z1 = x + vx * dt, y + vy * dt, z + vz * dt
                s1 = x1 * nx + y1 * ny + z1 * nz
                if s * s1 < 0 and k < 3:
                    u = s / (s - s1)
                    cx, cy, cz = x + (x1 - x) * u, y + (y1 - y) * u, z + (z1 - z) * u
                    q = math.sqrt(cx * cx + cy * cy + cz * cz)
                    if q < rout:
                        a, b = cx * ax + cy * ay + cz * az, cx * bx + cy * by + cz * bz
                        out[k, i, j, 0], out[k, i, j, 1] = q, math.atan2(b, a)
                        # how fast that piece of the disc comes toward where the light goes
                        tx, ty, tz = (-b * ax + a * bx) / q, (-b * ay + a * by) / q, (-b * az + a * bz) / q
                        n = math.sqrt(vx * vx + vy * vy + vz * vz)
                        out[k, i, j, 2] = -(tx * vx + ty * vy + tz * vz) / n
                        k += 1
                x, y, z, s = x1, y1, z1, s1
    return out


def stream(r, a, t, seed):
    """threads of fire that run round the hole, the inner ones faster; two copies take turns so that they never wind up"""
    out = 0
    T = .9
    for k in (0, .5):
        u = (t / T + k) % 1
        q = a / TAU - 1.5 * (u - .5) * T * (3 / np.maximum(r, 2)) ** 1.5 + k * .37
        n = .62 * sample('ridge', q * 3, r * .055 + .3 * k, seed) + .38 * sample('fine', q * 5, r * .13 + k, seed + 1)
        out = out + n * (1 - abs(2 * u - 1))
    return out


def sun(L, x, y, S, e, t, stops, dark, tilt=.23, roll=-.10, size=1.0, veil=1.0, seed=5, mask=None, black=1.0):
    """paints it at (x, y); S = px per horizon radius (the black is 2.6 of them), size 0..1 = how far the disc reaches, veil = the outer smoke"""
    R = (ROUT * 1.08) * S
    k = L.k
    x0, x1 = max(0, int((x - R + L.ox) * k)), min(L.W, int((x + R + L.ox) * k) + 1)
    y0, y1 = max(0, int((y - R + L.oy) * k)), min(L.H, int((y + R + L.oy) * k) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    sl = np.s_[y0:y1, x0:x1]
    h, w = y1 - y0, x1 - x0                                                   # its ring is finer than a pixel: drawn at twice the size
    X = (((np.arange(w * 2, dtype=np.float32) + .5) / (2 * k) + x0 / k - L.ox - x) / S)[None, :].repeat(h * 2, 0)
    Y = (-((np.arange(h * 2, dtype=np.float32) + .5) / (2 * k) + y0 / k - L.oy - y) / S)[:, None].repeat(w * 2, 1)
    H = trace(X.astype(np.float64), Y.astype(np.float64), tilt, roll, ROUT)
    m = np.ones_like(X, np.float32) if mask is None else cv2.resize(mask[sl], (w * 2, h * 2), interpolation=cv2.INTER_LINEAR)
    light, c, thru = np.zeros((*X.shape, 3), np.float32), np.zeros((*X.shape, 3), np.float32), np.ones_like(X)

    def cover(q, col):
        nonlocal light, c, thru
        light, c, thru = light * (1 - q[..., None]), c * (1 - q[..., None]) + q[..., None] * col, thru * (1 - q)
    b = np.hypot(X, Y)
    cover(sstep(5.4, 3.0, b) * m * .8 * size, dark)                           # the sky round it goes out
    cover(np.clip((2.62 - b) * S * k + .5, 0, 1) * m * black, dark * .10)     # nothing comes back from here
    lim = 3.2 + (ROUT - 3.2) * size
    hole = np.clip((2.6 - b) * S * k * .5 + .5, 0, 1) * m * black             # bloom must not wash over it
    for i in (2, 1, 0):                                                       # the last pass lies deepest
        r, an, los = H[i, ..., 0], H[i, ..., 1], H[i, ..., 2]
        on = (r > RIN) * sstep(lim, lim * .70, r) * sstep(RIN, RIN + .35, r)
        n = stream(r, an, t, seed)
        hot = (3.0 / np.maximum(r, 2)) ** 1.75
        body = sstep(9.5, 5.5, r)
        wisp = np.clip(n * 1.7 - .38, 0, 1) * veil                            # further out it tears into smoke
        d = (body * (.62 + .38 * n) + (1 - body) * wisp) * on
        dop = np.clip(1 + .42 * los * np.sqrt(3 / np.maximum(r, 2.7)), .3, 2) ** 1.5
        cover(np.clip(d, 0, 1) * m * (.94 if i == 0 else .80), dark * .9)
        hole = hole * (1 - np.clip(d * 1.4, 0, 1))
        light = light + heat(d * m * (hot * 2.3 * (.25 + 1.5 * n ** 1.5) + .34 * n ** 2) * dop * e, stops)
    g = np.exp(-((b - 2.64) / .055) ** 2) * 1.6 + np.exp(-np.abs(b - 2.64) / .32) * .35 * (b > 2.6)      # light that went round and round
    light = light + heat(g * m * e, stops)
    dim = 1 / (1 + light.max(-1))                                             # one white pixel in four must not make all four white
    light, dim, c, thru, hole = (cv2.resize(np.ascontiguousarray(q, np.float32), (w, h), interpolation=cv2.INTER_AREA) for q in (light * dim[..., None], dim, c, thru, hole))
    light = light / dim[..., None]
    T = thru[..., None]
    L.light[sl], L.c[sl], L.a[sl] = L.light[sl] * T + light, L.c[sl] * T + c, 1 - (1 - L.a[sl]) * thru
    if L.void is None:
        L.void = np.zeros((L.H, L.W), np.float32)
    L.void[sl] = np.maximum(L.void[sl] * thru, hole * .92)
