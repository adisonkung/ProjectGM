#!/usr/bin/env python3
"""
The bright moment of a six-star hero's star: public/ui/gilded/star_gleam.webp, laid over star_lit.webp by app-hero-stars.
Same colours as the aura, sheen and glint of awakened-star.component.scss, in one picture, so a row of stars needs no mask.

  python3 tools/ui/star_gleam.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

GILDED = Path(__file__).resolve().parents[2] / 'public/ui/gilded'
STAR, SIZE = 128, 192                      # the star, and the picture around it (1.5 times: `.gleam` in hero-stars.component.scss)
SUPER = 4


def over(base, colour, alpha):
    """premultiplied: `colour` (0-1) with this coverage laid over"""
    alpha = np.clip(alpha, 0, 1)[..., None]
    return np.concatenate([np.asarray(colour)[None, None] * alpha, alpha], -1) + base * (1 - alpha)


def rgb(text):
    return [int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)]


star = Image.open(GILDED / 'star_lit.webp').convert('RGBa').resize((STAR, STAR), Image.LANCZOS)
pad = (SIZE - STAR) // 2
shape = np.zeros((SIZE, SIZE, 4))
shape[pad:pad + STAR, pad:pad + STAR] = np.asarray(star) / 255
y, x = np.mgrid[0:SIZE, 0:SIZE] + .5
u, v = (x - SIZE / 2) / STAR, (y - SIZE / 2) / STAR     # in stars, from the middle

halo = np.clip(1 - np.hypot(u, v) / .74, 0, 1) ** 1.6
picture = over(np.zeros((SIZE, SIZE, 4)), rgb('f6d097'), .3 * halo)
# three grains of gold dust, where the aura of a big star has them
for gx0, gy0, r, colour in ((-.43, .03, .027, 'ffe8ae'), (.25, -.29, .034, 'ffdda0'), (.42, .22, .024, 'ffdc98')):
    away = np.hypot(u - gx0, v - gy0)
    picture = over(picture, rgb('f3c472'), .5 * np.clip(1 - away / (r * 2.6), 0, 1))
    picture = over(picture, rgb(colour), np.clip((r - away) * STAR + .5, 0, 1))
# the sheen as it crosses the middle: a slanted band of light, only on the star. The star itself is not in the picture, so it
# never shows twice when the two land on different pixels.
band = np.exp(-(((u * np.cos(.38) + v * np.sin(.38)) / .13) ** 2))
picture = over(picture, rgb('ffe9b4'), .55 * band * shape[..., 3])

# the glint: a four-pointed star a third as wide, top right
n = SIZE * SUPER
gy, gx = (np.mgrid[0:n, 0:n] + .5) / SUPER
g = STAR * .33
dx, dy = np.abs(gx - (pad + STAR * (1 - .04) - g / 2)) / (g / 2), np.abs(gy - (pad + STAR * .08 + g / 2)) / (g / 2)
inside = (np.sqrt(np.clip(dx, 0, None)) + np.sqrt(np.clip(dy, 0, None)) < 1).astype(float)
cover = inside.reshape(SIZE, SUPER, SIZE, SUPER).mean((1, 3))
picture = over(picture, rgb('fff3d2'), cover)

flat = np.clip(picture, 0, 1)
alpha = flat[..., 3:]
out = np.concatenate([np.where(alpha > 0, flat[..., :3] / np.maximum(alpha, 1e-6), 0), alpha], -1)
Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype('uint8'), 'RGBA').save(GILDED / 'star_gleam.webp', quality=90, alpha_quality=95, method=6)
print('star_gleam.webp', (GILDED / 'star_gleam.webp').stat().st_size, 'bytes')
