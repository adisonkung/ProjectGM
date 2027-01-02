"""The sand behind the arena page: the painting of the arena card, large, dark and out of focus, so that the lists stand in front of it.
python3 tools/ui/arena_ground.py  (Pillow, numpy) -> public/ui/arena/ground.webp"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
W, H = 1440, 810
art = Image.open(ROOT / 'assets/ui/home-k7/card_arena_bg.png').convert('RGB')
big = art.resize((W, round(art.height * W / art.width)), Image.LANCZOS)
# the painting ends a little early: the sand goes on, mirrored, where the light is gone anyway
page = Image.new('RGB', (W, H))
page.paste(big, (0, 0))
if big.height < H: page.paste(big.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, W, H - big.height)), (0, big.height))
soft = page.filter(ImageFilter.GaussianBlur(1.1))
a = np.asarray(soft, dtype=np.float32) / 255
y, x = np.mgrid[0:H, 0:W] / np.array([H, W], dtype=np.float32).reshape(2, 1, 1)
light = .92 - .5 * np.clip(y - .55, 0, 1) - .28 * np.clip(.5 - x, 0, 1)
out = a * light[..., None] + np.random.default_rng(4).normal(0, .006, (H, W, 1))   # grain: no bands in the dark
(ROOT / 'public/ui/arena').mkdir(exist_ok=True)
Image.fromarray((out.clip(0, 1) * 255).astype('uint8')).save(ROOT / 'public/ui/arena/ground.webp', quality=80, method=6)
