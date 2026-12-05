"""Bai Long S1 (Dragon Thrust) VFX — user 2026-12-05.

python3 tools/sprites/bailong_s1_vfx.py [--preview out.png]

Sources (black background, additive art) in assets/heroes/BaiLong/v4/vfx/:
  bl_s1_flare.webp  spear-tip spark burst (streaks toward the right)
  bl_s1_bolt.webp   the dragon-headed energy bolt (head on the right)

Outputs (public/sprites/, unmixed from black → RGBA, baked at 2 × board size = 160 px per cell, FX scale 1/3):
  fx-bailong-s1-flare.png  burst at the spear tip on release (8 frames)
  fx-bailong-s1-bolt.png   the bolt shooting straight down the lane: it emerges from the spear tip, races through
                           cells 1–3 and fades out over cells 4–5 (head x = 0.5 + TRAVEL·t cells — the same law the
                           engine uses for `DAMAGE.travel`, so each of the 3 damage cells lands as the head reaches it)
  fx-bailong-s1-hit.png    smaller burst on every unit the bolt hits
Pivot of the bolt strip = its left edge on the bolt's centreline, placed on the `spearTip` anchor.
Run `npm run sprites:optimize` afterwards.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'assets/heroes/BaiLong/v4/vfx'
OUT = ROOT / 'public/sprites'

PXC = 160                  # baked px per board cell (2 × 80 atlas px)
TRAVEL = 9.0               # cells / s — must match the kit's DAMAGE.travel
TIP = 96 / 80              # spear tip, cells ahead of the feet at the release frame (S1 DAMAGE frame)
FPS = 40
FADE = (3.4, 5.4)          # head position (cells) over which the whole bolt fades
BOLT_LEN = 3.0             # visible bolt length, cells
THICK = 1.5                # extra thickness (reads on the bright field)
GAIN = 1.5                 # brightness boost before unmixing
FLARE_C = (535, 636)       # flare source: hot centre
BOLT_HEAD = (1873, 338)    # bolt source: nose tip on the centreline
BOLT_TAIL = 96


def unmix(rgb):
    """black-background additive art → premultiplied-free RGBA (colour / coverage)"""
    a = rgb.max(axis=2, keepdims=True)
    col = np.where(a > 1e-4, rgb / np.maximum(a, 1e-4), 0)
    return np.dstack([col, a])


def load(name):
    return np.array(Image.open(SRC / name).convert('RGB')).astype(np.float32) / 255


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def paste_add(dst, img, x, y, k=1.0):
    """additive paste of an RGB (black bg) image with its top-left at (x, y), clipped"""
    h, w = img.shape[:2]
    X0, Y0 = max(0, int(x)), max(0, int(y))
    X1, Y1 = min(dst.shape[1], int(x) + w), min(dst.shape[0], int(y) + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    dst[Y0:Y1, X0:X1] += img[Y0 - int(y):Y1 - int(y), X0 - int(x):X1 - int(x)] * k


def bolt_strip():
    src = load('bl_s1_bolt.webp')
    k = BOLT_LEN * PXC / (BOLT_HEAD[0] - BOLT_TAIL)
    b = cv2.resize(src, None, fx=k, fy=k * THICK, interpolation=cv2.INTER_AREA) * GAIN
    hx, hy = BOLT_HEAD[0] * k, BOLT_HEAD[1] * k * THICK
    W = int((FADE[1] + 0.25 - TIP) * PXC) + 8
    H = 150
    cy = H / 2
    n = int(np.ceil((FADE[1] - 0.5) / TRAVEL * FPS)) + 2
    frames = []
    for i in range(n):
        t = i / FPS
        head = 0.5 + TRAVEL * t                           # cells ahead of the feet
        # launch whoosh: the bolt is a little shorter while it leaves the spear, then reaches full length
        stretch = 0.75 + 0.25 * ss(0.0, 0.08, t)
        bi = cv2.resize(b, None, fx=stretch, fy=1.0, interpolation=cv2.INTER_LINEAR)
        fr = np.zeros((H, W, 3), np.float32)
        x = (head - TIP) * PXC - hx * stretch
        paste_add(fr, bi, x, cy - hy, 1.0)
        # emerging from the spear tip: soft edge at the strip's left border (= the tip)
        ramp = np.clip(np.arange(W) / 14.0, 0, 1)[None, :, None]
        fr *= ramp
        fr *= (1 - ss(FADE[0], FADE[1], head)) * (0.93 + 0.07 * np.sin(i * 2.3))
        frames.append(fr)
    return frames, (0.0, cy / H), W, H


def flare_strip(size_cells, n, grow=(0.45, 1.1)):
    src = load('bl_s1_flare.webp')
    ys, xs = np.nonzero(src.max(2) > 0.1)
    reach = max(xs.max() - FLARE_C[0], FLARE_C[0] - xs.min(), FLARE_C[1] - ys.min(), ys.max() - FLARE_C[1])
    k = size_cells * PXC / (2 * reach) * grow[1]
    S = int(2 * reach * k) + 8
    frames = []
    for i in range(n):
        u = i / max(n - 1, 1)
        g = grow[0] + (1 - grow[0]) * ss(0, 0.35, u)       # pop out, then hold size
        kk = k * g / grow[1]
        im = cv2.resize(src, None, fx=kk, fy=kk, interpolation=cv2.INTER_AREA)
        fr = np.zeros((S, S, 3), np.float32)
        paste_add(fr, im, S / 2 - FLARE_C[0] * kk, S / 2 - FLARE_C[1] * kk)
        fr *= (1.15 - 0.15 * u) * (1 - ss(0.45, 1.0, u))
        frames.append(fr)
    return frames, (0.5, 0.5), S, S


def save(frames, name):
    strip = np.concatenate([unmix(np.clip(f, 0, 1)) for f in frames], axis=1)
    Image.fromarray((strip * 255).round().astype(np.uint8), 'RGBA').save(OUT / name, optimize=True)
    return strip


def main():
    out = {}
    for name, (frames, pivot, w, h) in (
        ('fx-bailong-s1-bolt.png', bolt_strip()),
        ('fx-bailong-s1-flare.png', flare_strip(1.5, 8)),
        ('fx-bailong-s1-hit.png', flare_strip(1.0, 8, (0.6, 1.05))),
    ):
        save(frames, name)
        out[name] = (len(frames), w, h, pivot)
        print(f'{name}: frames {len(frames)}  {w}×{h}  pivot [{pivot[0]:.4f}, {pivot[1]:.4f}]')
    if '--preview' in sys.argv:
        dst = Path(sys.argv[sys.argv.index('--preview') + 1])
        frames, _, W, H = bolt_strip()
        rows = [np.clip(f, 0, 1) for f in frames[::2]]
        sheet = np.concatenate(rows, axis=0)
        for c in range(1, 6):          # cell borders (cells ahead of the feet)
            x = int((c + 0.5 - TIP) * PXC)
            if 0 <= x < W:
                sheet[:, x] = [0.6, 0.2, 0.2]
        Image.fromarray((sheet * 255).astype(np.uint8)).save(dst)
    return out


if __name__ == '__main__':
    main()
