#!/usr/bin/env python3
"""The hall behind the ranking page: the painted heroes' hall, warm and dark, so that gold and portraits stand in front of it.
python3 tools/ui/ranking_hall.py  (Pillow, numpy) -> public/ui/ranking/hall.webp"""
from pathlib import Path
import numpy as np
from PIL import Image

PUBLIC = Path(__file__).resolve().parents[2] / 'public'
a = np.asarray(Image.open(PUBLIC / 'ui/heroes-hall.png').convert('RGB').resize((1280, 720), Image.LANCZOS), float) / 255
light = a @ [.3, .59, .11]
# candle gold where the painting is bright, warm ink where it is dark; a fifth of its own colour stays
warm = np.stack([light ** 1.15 * 1.12, light ** 1.45 * .84, light ** 1.9 * .6], -1)
out = .8 * warm + .2 * a * [1.1, .85, .7]
y, x = np.mgrid[0:1:720j, 0:1:1280j]
out *= (.34 + .5 * np.exp(-((x - .5) ** 2 / .09 + (y - .3) ** 2 / .16)))[..., None]
out += np.array([15, 11, 9]) / 255 * .8
(PUBLIC / 'ui/ranking').mkdir(exist_ok=True)
Image.fromarray((out.clip(0, 1) * 255).astype('uint8')).save(PUBLIC / 'ui/ranking/hall.webp', quality=84, method=6)
