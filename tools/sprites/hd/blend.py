"""Blender half of the third set of skill effects (user 2026-12-22: "ถ้า ok ค่อยใช้ blender วาดให้สวยและพรีเมี่ยมขึ้น").

Every solid thing in those skills is modelled and ray-traced here, one picture per effect frame, and laid between the light layers of
the matching module (nyra1.py, han1.py, ...). The pictures are linear and premultiplied, so what glows in them blooms like the rest.

usage: python blend.py [name filter] [--quick]      needs bpy; writes to $HD_CACHE (default: <tmp>/eldervane-hd), read by bake.py
"""
import importlib
import os
import sys
import tempfile
import time

import numpy as np

CACHE = os.environ.get('HD_CACHE', os.path.join(tempfile.gettempdir(), 'eldervane-hd'))
MODULES = ('b_gems', 'b_ground', 'b_arms', 'b_wings', 'b_beasts', 'b_relics', 'b_thorn')
_LOAD = {}


def frame(name, t):
    """the render of `name` nearest to time t: picture, pixels per unit, frame box"""
    if name not in _LOAD:
        f = f'{CACHE}/{name}.npz'
        if not os.path.exists(f) and not os.path.exists(f'{CACHE}/{name}-quick.npz'):
            raise SystemExit(f'{name} is not rendered yet: run `python tools/sprites/hd/blend.py {name}` (needs bpy)')
        z = np.load(f if os.path.exists(f) and not os.environ.get('HD_QUICK') else f'{CACHE}/{name}-quick.npz')
        _LOAD[name] = z['ts'], z['im'], float(z['px']), z['box']
    ts, im, px, box = _LOAD[name]
    return im[int(np.abs(ts - t).argmin())].astype(np.float32), px, box


def lay(L, name, t, alpha=1.0, gain=1.0, dx=0.0, dy=0.0, mask=None, scale=1.0):
    """puts a render in front of what the canvas holds, origin on origin"""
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
    L.light *= 1 - a
    L.c = L.c * (1 - a) + np.minimum(im[..., :3], 12) * q * gain
    L.a = L.a * (1 - a[..., 0]) + a[..., 0]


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
