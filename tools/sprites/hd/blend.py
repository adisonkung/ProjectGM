"""Blender half of the third set of skill effects (user 2026-12-22: "ถ้า ok ค่อยใช้ blender วาดให้สวยและพรีเมี่ยมขึ้น").

Every solid thing in those skills is modelled and ray-traced here, one picture per effect frame, and laid between the light layers of
the matching module (nyra1.py, han1.py, ...). The pictures are linear and premultiplied, so what glows in them blooms like the rest.

usage: python blend.py [name filter] [--quick]      needs bpy; writes to $HD_CACHE (default: <tmp>/eldervane-hd), read by bake.py
"""
import importlib
import math
import os
import sys
import tempfile
import time

import numpy as np

CACHE = os.environ.get('HD_CACHE', os.path.join(tempfile.gettempdir(), 'eldervane-hd'))
MODULES = ('b_gems', 'b_ground', 'b_arms', 'b_wings', 'b_beasts', 'b_relics', 'b_thorn', 'b_ice', 'b_flora', 'b_glass', 'b_hearth', 'b_gore', 'b_curse', 'b_guard', 'b_city', 'b_swarm', 'b_silk',
           'b_kunai', 'b_greatsword', 'b_drum', 'b_koi', 'b_frost', 'b_peaks', 'b_phoenix', 'b_rift',
           'b_wyrm', 'b_manor', 'b_lotus', 'b_eclipse', 'b_chapel', 'b_basics',
           'b_roots', 'b_crown', 'b_spore', 'b_void',
           'b_moon', 'b_grove', 'b_sickle', 'b_maw', 'b_drill', 'b_slag',
           'b_aegis', 'b_jade', 'b_sun', 'b_regalia', 'b_vault', 'b_charms')
_LOAD = {}
TONE = {}                                                                     # name: function that grades the colours of a render, picture in, picture out


def frame(name, t):
    """the render of `name` nearest to time t: picture, pixels per unit, frame box"""
    if name not in _LOAD:
        f = [q for q in (f'{CACHE}/{name}.npz', f'{CACHE}/{name}-quick.npz') if os.path.exists(q)]
        if not f:
            raise SystemExit(f'{name} is not rendered yet: run `python tools/sprites/hd/blend.py {name}` (needs bpy)')
        z = np.load(f[-1 if os.environ.get('HD_QUICK') else 0])
        _LOAD[name] = z['ts'], z['im'], float(z['px']), z['box']
    ts, im, px, box = _LOAD[name]
    im = im[int(np.abs(ts - t).argmin())].astype(np.float32)
    return TONE[name](im) if name in TONE else im, px, box


def lay(L, name, t, alpha=1.0, gain=1.0, dx=0.0, dy=0.0, mask=None, scale=1.0, deep=0.0):
    """puts a render in front of what the canvas holds, origin on origin; deep: how much its dark tones sink to black"""
    import cv2
    im, px, (w, h, ox, oy) = frame(name, t)
    k = scale * L.k / px
    if k < 1:                                                                # shrink cleanly first
        im = cv2.resize(im, (max(1, round(im.shape[1] * k)), max(1, round(im.shape[0] * k))), interpolation=cv2.INTER_AREA)
        k = 1.0
    x, y = (L.ox - ox * scale + dx) * L.k, (L.oy - oy * scale + dy) * L.k
    if k != 1 or x or y or im.shape[:2] != (L.H, L.W):
        im = np.maximum(cv2.warpAffine(im, np.float32([[k, 0, x + (k - 1) / 2], [0, k, y + (k - 1) / 2]]), (L.W, L.H), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_LINEAR), 0)
    q = alpha if mask is None else alpha * mask[..., None]
    a = np.clip(im[..., 3:4], 0, 1) * q
    c = np.minimum(im[..., :3], 12)
    if deep:
        v = c.max(-1, keepdims=True)
        c = c * v / (v + deep * np.clip(im[..., 3:4], 0, 1) + 1e-6)
    L.light *= 1 - a
    L.c = L.c * (1 - a) + c * q * gain
    L.a = L.a * (1 - a[..., 0]) + a[..., 0]


def burnt(L, name, t, n, gone, stops, alpha=1.0, gain=1.0, dy=0.0, mask=None, rim=1.5, dx=0.0):
    """a render that burns away: n = noise 0..1 in the order it goes, gone 0..1; what is just going glows"""
    from kit import heat, sstep
    m = np.ones_like(L.X) if mask is None else mask
    if gone <= 0:
        return lay(L, name, t, alpha, gain, dx, dy, mask=m)
    if gone >= .99:
        return
    k = gone * 1.35 - .05
    T = type(L)(L.w, L.h, L.ox, L.oy, L.px)
    lay(T, name, t, dx=dx, dy=dy, mask=m * np.exp(-((n - k) / .05) ** 2) * (gone < .97))
    lay(L, name, t, alpha, gain, dx, dy, mask=m * sstep(k - .08, k + .07, n))
    L.add(heat(np.clip(T.a, 0, 1) * rim * alpha, stops))


def shine(L, name, t, gain=1.0, mask=None):
    """a render that is nothing but light: it covers nothing, it only adds"""
    T = type(L)(L.w, L.h, L.ox, L.oy, L.px)
    lay(T, name, t, 1.0, gain, mask=mask)
    L.add(T.c)


def shine_at(L, name, t, gain, dx, dy, mask=None):
    """shine, moved"""
    T = type(L)(L.w, L.h, L.ox, L.oy, L.px)
    lay(T, name, t, 1.0, gain, dx, dy, mask=mask)
    L.add(T.c)


def put(L, name, t, x, y, scale=1.0, turn=0.0, alpha=1.0, gain=1.0, mirror=False, floor=None, only_light=False):
    """a small render laid down at (x, y), turned and scaled; only touches the window it covers.
    mirror: upside down, as water shows it; floor: the line below which the ground hides it; only_light: it covers nothing"""
    import cv2
    if alpha <= .01 or scale <= .02:
        return
    im, px, (w, h, ox, oy) = frame(name, t)
    if mirror:
        im, oy = im[::-1].copy(), h - oy
    k = scale * L.k / px
    if k < 1:
        q = cv2.resize(im, (max(1, round(im.shape[1] * k)), max(1, round(im.shape[0] * k))), interpolation=cv2.INTER_AREA)
        fx, fy = q.shape[1] / im.shape[1] * px, q.shape[0] / im.shape[0] * px
        im, k = q, 1.0
    else:
        fx = fy = px
    X, Y = (L.ox + x) * L.k, (L.oy + y) * L.k
    c, s = math.cos(turn) * k, math.sin(turn) * k
    M = np.float32([[c, -s, X - (c * ox * fx - s * oy * fy)], [s, c, Y - (s * ox * fx + c * oy * fy)]])
    q = M[:, :2] @ np.float32([[0, im.shape[1], 0, im.shape[1]], [0, 0, im.shape[0], im.shape[0]]]) + M[:, 2:]
    x0, y0 = np.maximum(0, np.floor(q.min(1))).astype(int)
    x1, y1 = np.minimum((L.W, L.H), np.ceil(q.max(1)) + 1).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    M[:, 2] -= (x0, y0)
    im = np.maximum(cv2.warpAffine(im, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR), 0)
    sl = np.s_[y0:y1, x0:x1]
    if floor is not None:
        im = im * np.clip((floor - L.Y[y0:y1, 0]) * L.k + .5, 0, 1)[:, None, None]
    if only_light:
        L.light[sl] += np.minimum(im[..., :3], 12) * alpha * gain
        return
    a = np.clip(im[..., 3:4], 0, 1) * alpha
    L.light[sl] *= 1 - a
    L.c[sl] = L.c[sl] * (1 - a) + np.minimum(im[..., :3], 12) * alpha * gain
    L.a[sl] = L.a[sl] * (1 - a[..., 0]) + a[..., 0]


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import studio
    quick = '--quick' in sys.argv
    pat = [a for a in sys.argv[1:] if not a.startswith('--')]
    os.makedirs(CACHE, exist_ok=True)
    for m in MODULES:
        try:
            scenes = importlib.import_module(m).SCENES
        except ModuleNotFoundError as e:
            if e.name != m:
                raise
            continue
        for name, fn in scenes.items():
            if pat and not any(q in name for q in pat[0].split(',')):
                continue
            t0 = time.time()
            ts, px, im = fn(quick)
            np.savez_compressed(f'{CACHE}/{name}{"-quick" if quick else ""}.npz', ts=np.asarray(ts, np.float32), px=px, box=np.array(studio.BOX, np.float32), im=np.stack(im).astype(np.float16))
            print(f'{name:22s} {len(im):3d} frames {im[0].shape[1]} x {im[0].shape[0]} {time.time() - t0:6.1f} s', flush=True)


if __name__ == '__main__':
    main()
