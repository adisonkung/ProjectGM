"""Vaelric idle v2 (user 2026-12-10): the old idle rocked left/right because every frame was rooted on its own.
Source: assets/heroes/VaelricV2/idle.png (8 x 7 cells of 512, 55 frames, read-only). It is already registered
(the feet and the right edge never move), so every frame gets ONE shared transform: no per-frame root -> no jitter.

Writes row 0 of public/sprites/hero-vaelric.png with frames 0, 2, ..., 54 (28 frames). If needed, the atlas is
widened to 28 columns, and the other rows keep their pixels. Scale = the old idle body height (77 px) / F0 body,
and the bounding-box centre / feet line match the old idle F0, so the other rows still line up.
Run this AFTER vaelric.py / vaelric_ult.py (they rewrite the atlas), then `npm run sprites:optimize`.
usage: python3 tools/sprites/vaelric_idle_v2.py [src] [atlas]
"""
import sys

import cv2
import numpy as np
from PIL import Image

CELL, CW, CH = 512, 260, 170
FEET_Y, CENTER_X, BODY = 155, 131.5, 77   # old idle F0 in the atlas (feet line 154)
ALPHA_CUT = 96                            # the sheet is drawn pixelated: hard edges like the other rows
FRAMES = list(range(0, 55, 2))


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'assets/heroes/VaelricV2/idle.png'
    out = sys.argv[2] if len(sys.argv) > 2 else 'public/sprites/hero-vaelric.png'
    sheet = np.array(Image.open(src).convert('RGBA')).astype(np.float32) / 255
    cells = [sheet[i // 8 * CELL:(i // 8 + 1) * CELL, i % 8 * CELL:(i % 8 + 1) * CELL] for i in FRAMES]
    ys, xs = np.nonzero(cells[0][..., 3] > 0.16)
    s = BODY / (ys.max() - ys.min())
    tx = CENTER_X - s * (xs.min() + xs.max()) / 2
    ty = FEET_Y - s * ys.max()
    size = (round(CELL * s), round(CELL * s))
    ox, oy = round(tx), round(ty)   # one integer offset for every frame
    atlas = Image.open(out).convert('RGBA')
    cols = max(atlas.width // CW, len(FRAMES))
    canvas = Image.new('RGBA', (cols * CW, atlas.height))
    canvas.paste(atlas, (0, 0))
    canvas.paste(Image.new('RGBA', (cols * CW, CH)), (0, 0))  # clear row 0
    for k, c in enumerate(cells):
        pm = c.copy()
        pm[..., :3] *= pm[..., 3:]                 # premultiplied resize, no dark fringe
        small = cv2.resize(pm, size, interpolation=cv2.INTER_AREA)
        r = np.zeros((CH, CW, 4), np.float32)
        x0, y0 = max(ox, 0), max(oy, 0)
        x1, y1 = min(ox + size[0], CW), min(oy + size[1], CH)
        r[y0:y1, x0:x1] = small[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        a = r[..., 3:]
        rgb = np.where(a > 1e-4, r[..., :3] / np.maximum(a, 1e-4), 0)
        alpha = np.where(a[..., 0] * 255 >= ALPHA_CUT, 1.0, 0.0)
        px = np.dstack([np.clip(rgb, 0, 1), alpha])
        canvas.paste(Image.fromarray((px * 255 + .5).astype(np.uint8), 'RGBA'), (k * CW, 0))
    canvas.save(out)
    print(out, canvas.size, 'cols', cols, 'idle frames', len(FRAMES), 'scale %.4f' % s)


if __name__ == '__main__':
    main()
