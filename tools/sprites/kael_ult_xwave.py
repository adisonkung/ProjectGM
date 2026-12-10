"""Kael Ult X wave (user 2026-12-10): after the second slash an X of two crossed ember crescents rushes down the lane.

python3 tools/sprites/kael_ult_xwave.py [out.png] [--preview x.png]
Drawn in code (no source art). One strip, 30 FPS, the travel baked in at the kit's 12 cells / s: the X centre sits at
0.5 + 12 t cells ahead of Kael, so it is over cell k exactly when that cell's travelling damage resolves
((k − 0.5) / 12 s). 1 px = 1 atlas px (FxDef scale 1 / 1.5), 80 px = 1 cell; pivot = Kael's feet.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELL = 80
FPS = 30
SPEED = 12                     # cells / s, = the kit's DAMAGE.travel
FRAMES = 16                    # 11 travelling at full strength (to ~5 cells) + 5 fading out
H, W = 150, 120                # the X: height, width (px)
LEFT, TOP, HEIGHT = 70, 0, 200
FEET_Y = 182                   # the pivot row; the X centre sits 62 px above the feet (body height)
CY = FEET_Y - 62
SS = 3                         # supersampling

CORE = np.array([255, 252, 236], np.float32)
GOLD = np.array([255, 206, 96], np.float32)
EMBER = np.array([255, 118, 28], np.float32)
BLOOD = np.array([176, 26, 10], np.float32)


def crescent(canvas, cx, cy, s, flip):
    """one arm of the X: a curved slash from upper-left to lower-right, thick in the middle, bulging forward"""
    pts_out, pts_in = [], []
    for t in np.linspace(0, 1, 48):
        y = (t - 0.5) * H * s * (-1 if flip else 1)
        x = (t - 0.5) * W * s
        bulge = np.sin(np.pi * t)
        pts_out.append((cx + x + bulge * 34 * s, cy + y))
        pts_in.append((cx + x + bulge * 8 * s, cy + y))
    poly = np.array(pts_out + pts_in[::-1]) * SS
    cv2.fillPoly(canvas, [poly.round().astype(np.int32)], 1.0, cv2.LINE_AA)


def x_mask(cx, cy, s, w, h):
    m = np.zeros((h * SS, w * SS), np.float32)
    crescent(m, cx, cy, s, False)
    crescent(m, cx, cy, s, True)
    return m


def frame(f, w, h):
    t = f / FPS
    cx = LEFT + (0.5 + SPEED * t) * CELL
    s = (0.55, 0.85)[f] if f < 2 else 1.0
    fade = 1.0 if f < 11 else max(0.0, 1 - (f - 10) / 6)
    m = x_mask(cx, CY, s, w, h)
    # motion smear: the X dragged back a little, fading — a continuous blur, not copies
    trail = np.zeros_like(m)
    n = 10
    for k in range(1, n + 1):
        trail = np.maximum(trail, (1 - k / (n + 1)) ** 1.6 * 0.7 * x_mask(cx - k * 5 * (1 if f else 0.4), CY, s, w, h))
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
    trail = cv2.resize(trail, (w, h), interpolation=cv2.INTER_AREA)
    core = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (0, 0), 0.7)
    glow = np.clip(cv2.GaussianBlur(np.maximum(m, trail), (0, 0), 5) * 1.6, 0, 1)
    halo = np.clip(cv2.GaussianBlur(np.maximum(m, trail), (0, 0), 13) * 1.2, 0, 1)
    streak = np.zeros((h, w), np.float32)
    rng = np.random.default_rng(7 + f)
    for _ in range(10):
        y = int(CY + rng.normal(0, H * 0.2))
        L = rng.uniform(60, 150)
        x1 = int(cx - rng.uniform(5, 35)); x0 = int(x1 - L)
        cv2.line(streak, (x0, y), (x1, y), float(rng.uniform(0.3, 0.7)), 1, cv2.LINE_AA)
    streak = cv2.GaussianBlur(streak, (0, 0), 0.7)
    # premultiplied "over" from back to front: blood halo → ember glow + streaks → ember-gold body → white-hot core
    col = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.float32)
    for c, a_ in ((BLOOD, halo * 0.55), (EMBER, glow * 0.85), (EMBER, streak), (GOLD, np.maximum(m, trail * 0.8)),
                  (CORE, core)):
        col = c[None, None] * a_[..., None] + col * (1 - a_[..., None])
        al = a_ + al * (1 - a_)
    rgb = np.clip(col / np.maximum(al[..., None], 1e-4), 0, 255)
    alpha = np.clip(al * fade, 0, 1)
    return np.dstack([rgb, alpha * 255]).astype(np.uint8)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = Path(args[0] if args else 'public/sprites/fx-kael-ult-xwave.png')
    w = int(LEFT + (0.5 + SPEED * (FRAMES - 1) / FPS) * CELL + W)
    w += w % 2
    frames = [frame(f, w, HEIGHT) for f in range(FRAMES)]
    strip = np.concatenate(frames, 1)
    Image.fromarray(strip).save(out, optimize=True)
    print({'file': out.name, 'frames': FRAMES, 'w': w, 'h': HEIGHT, 'pivot': [round(LEFT / w, 4), round(FEET_Y / HEIGHT, 4)]})
    if '--preview' in sys.argv:
        p = sys.argv[sys.argv.index('--preview') + 1]
        bg = Image.new('RGBA', (w, HEIGHT * FRAMES // 2), (60, 64, 76, 255))
        for i in range(0, FRAMES, 2):
            bg.alpha_composite(Image.fromarray(frames[i]), (0, HEIGHT * i // 2))
        bg.convert('RGB').save(p)


if __name__ == '__main__':
    main()
