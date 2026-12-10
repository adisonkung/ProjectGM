"""Loading-screen runners (user 2026-12-10): Aren and Lysa run one after the other.

Crops the walk row of each hero's in-game atlas into a square strip that the battle entry
screen draws as a black silhouette. Re-run after rebaking hero-aren.png / hero-lysa.png.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/ui/battle-entry'
W, H = 96, 64      # strip tile (px); CSS draws it at 78 × 52
BODY = 56          # body height (head to feet) inside the tile
# sheet, cell w/h, root x/y, walk row, frames
HEROES = {
    'aren': ('hero-aren.png', 240, 200, 110, 185, 1, 16),
    'lysa': ('hero-lysa.png', 220, 190, 110, 175, 1, 16),
}

def strip(sheet, cw, ch, rx, ry, row, n):
    img = Image.open(ROOT / 'public/sprites' / sheet).convert('RGBA')
    frames = [img.crop((i * cw, row * ch, (i + 1) * cw, (row + 1) * ch)) for i in range(n)]
    boxes = [f.getbbox() for f in frames]
    top = min(b[1] for b in boxes)
    left = min(b[0] for b in boxes); right = max(b[2] for b in boxes)
    scale = min(BODY / (ry - top), (W - 2) / (right - left))
    cx = (left + right) / 2   # centre the union of all poses (staff included)
    out = Image.new('RGBA', (W * n, H))
    for i, f in enumerate(frames):
        w, h = round(cw * scale), round(ch * scale)
        f = f.resize((w, h), Image.LANCZOS)
        out.paste(f, (i * W + round(W / 2 - cx * scale), round(H - 2 - ry * scale)), f)
    return out

if __name__ == '__main__':
    for name, spec in HEROES.items():
        path = OUT / f'{name}-run.webp'
        strip(*spec).save(path, format='WEBP', lossless=True)
        print(path.relative_to(ROOT))
