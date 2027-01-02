"""The ground of the arena: the painting of the arena card turned into a battle map. Its gate stands at both ends, one for each team, and the
sand in front of it is laid out far enough for five rows.  python3 tools/backgrounds/arena.py  (Pillow, numpy, opencv)
-> public/backgrounds/arena.webp, then run tools/ui/small_art.py"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
W, H, CUT = 1672, 941, 489                 # size of the other maps, and the line where the sand begins
SEAM, FLOOR = 325, 352                     # of the painting: the fire bowl both halves meet in, and the foot of the wall
rng = np.random.default_rng(11)
art = Image.open(ROOT / 'assets/ui/home-k7/card_arena_bg.png').convert('RGB')
k = (W / 2) / (art.width - SEAM)


def big(box, size):
    return np.asarray(art.crop(box).resize(size, Image.LANCZOS), np.float32) / 255


def sharp(a, r, amount):
    return a + (a - cv2.GaussianBlur(a, (0, 0), r)) * amount


# ---- the wall: the right half, and the same one the other way round
half = big((SEAM, FLOOR - CUT / k, art.width, FLOOR), (W // 2, CUT))
wall = sharp(np.concatenate([half[:, ::-1], half], 1), 1.4, .7).clip(0, 1)
y, x = np.mgrid[0:CUT, 0:W].astype(np.float32); u = np.abs(x / W - .5) * 2
wall = wall ** (.62 + .2 * u[..., None])    # the painting leaves the far side in the dark; here people fight in front of it
wall *= np.array([1.02, .98, .95], np.float32)

# ---- the sand: pieces of the painted sand without its light, overlapping, then one light over all of it
src = big((SEAM, FLOOR + 10, art.width, art.height), (W // 2, round((art.height - FLOOR - 10) * k)))
flat = src / (cv2.GaussianBlur(src, (0, 0), sigmaX=60, sigmaY=34) + .02)
flat = 1 + (flat - flat.mean((0, 1))) * .5
ph, pw = 96, 300; h = H - CUT
total, weight = np.zeros((h + 2 * ph, W + 2 * pw, 3), np.float32), np.zeros((h + 2 * ph, W + 2 * pw, 1), np.float32)
win = (np.hanning(ph + 2)[1:-1, None] * np.hanning(pw + 2)[None, 1:-1])[..., None].astype(np.float32) ** 1.5
for ty in range(0, h + ph, 34):
    for tx in range(-int(rng.integers(0, 80)), W + pw, 96):
        sy, sx = rng.integers(0, flat.shape[0] - ph), rng.integers(0, flat.shape[1] - pw)
        p = flat[sy:sy + ph, sx:sx + pw]; p = p[:, ::-1] if rng.random() < .5 else p
        if tx < 0: continue
        total[ty:ty + ph, tx:tx + pw] += p * win; weight[ty:ty + ph, tx:tx + pw] += win
sand = (total / np.maximum(weight, 1e-4))[ph // 2:ph // 2 + h, pw // 2:pw // 2 + W]
sand = 1 + (sand - 1) * 1.2                 # overlapping took contrast away
y, x = np.mgrid[0:h, 0:W].astype(np.float32); u, v = np.abs(x / W - .5) * 2, y / h
base = np.array([.63, .46, .29], np.float32)
light = .8 + .34 * np.exp(-((u - .74) / .34) ** 2 - ((v - .04) / .42) ** 2) + .1 * np.exp(-(u / .6) ** 2 - ((v - .35) / .4) ** 2) - .26 * np.clip(v - .55, 0, 1) - .12 * np.clip(u - .8, 0, 1)
sand = sand * base * light[..., None] + np.array([.05, .02, 0], np.float32) * (light[..., None] - .8)
sand[:9] *= np.linspace(.62, 1, 9)[:, None, None]          # the shadow at the foot of the wall

out = np.concatenate([wall, sharp(sand, 1.2, .6)], 0)
dust = np.exp(-np.abs(np.arange(H) - CUT + 14) / 26.)[:, None, None] * .12
out = out * (1 - dust) + np.array([.74, .53, .33], np.float32) * dust
Image.fromarray((out.clip(0, 1) * 255).round().astype('uint8')).save(ROOT / 'public/backgrounds/arena.webp', quality=90, method=6)
