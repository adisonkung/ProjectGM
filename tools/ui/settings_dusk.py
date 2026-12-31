"""Background of the settings page: dusk behind the tower, far out of focus, with the gold ring and star of the game's menus just
visible in it (needs Pillow and NumPy). Blurred here once, so the page needs no filter.
Usage: python3 tools/ui/settings_dusk.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
W, H = 1280, 720
rng = np.random.default_rng(11)


def blur(x, r):
    im = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


sky = Image.open(ROOT / 'public/ui/eldervane/tower-palace.webp').convert('RGB').resize((W, H), Image.LANCZOS)
sky = blur(blur(np.asarray(sky).astype(np.float32) / 255, 60), 60)
gray = sky.mean(2, keepdims=True)
sky = (gray + (sky - gray) * 1.1) * np.array([1.0, .72, .46])
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = x / W, y / H
glow = np.exp(-(((u - .74) / .42) ** 2 + ((v - .02) / .52) ** 2))[..., None]
out = np.array([17, 12, 9]) / 255 + sky * (.05 + .42 * glow)

# lights out of focus
gold = np.array([1.0, .76, .42])
for _ in range(26):
    cx, cy, r, a = rng.uniform(.3, 1) * W, rng.uniform(0, .95) * H, rng.uniform(5, 26), rng.uniform(.03, .11)
    d = np.hypot(x - cx, y - cy)
    disc = np.clip((r - d) / 3 + .5, 0, 1) * (.65 + .35 * np.clip(d / r, 0, 1) ** 4)
    out += (disc * a * (1.15 - cy / H))[..., None] * gold

# the ring and the four-pointed star, half off the lower right corner
S = 2
ring = Image.new('L', (W * S, H * S))
draw, cx, cy = ImageDraw.Draw(ring), 1010 * S, 520 * S
circle = lambda r, w, c: draw.ellipse([cx - r * S, cy - r * S, cx + r * S, cy + r * S], outline=c, width=int(w * S))
for r, w, c in ((330, 2, 200), (318, 1, 120), (250, 1.5, 150), (150, 1, 110)):
    circle(r, w, c)
for i in range(120):
    a, long = i * np.pi / 60, i % 10 == 0
    r0, r1 = 318, 296 if long else 307
    draw.line([cx + r0 * S * np.cos(a), cy + r0 * S * np.sin(a), cx + r1 * S * np.cos(a), cy + r1 * S * np.sin(a)], fill=190 if long else 90, width=S)
star = [(cx + (250 if i % 2 == 0 else 34) * S * np.cos(i * np.pi / 4), cy + (250 if i % 2 == 0 else 34) * S * np.sin(i * np.pi / 4)) for i in range(8)]
draw.line(star + star[:1], fill=170, width=int(1.5 * S))
line = np.asarray(ring.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
out += ((line * .16 + blur(line, 5) * .16) * np.clip(1.1 - .55 * v, 0, 1))[..., None] * gold

out += rng.normal(0, .0045, (H, W, 1))  # a wide dark gradient would show steps
dst = ROOT / 'public/ui/settings/dusk.webp'
dst.parent.mkdir(parents=True, exist_ok=True)
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, quality=95, method=6)
print(dst.relative_to(ROOT), dst.stat().st_size)
