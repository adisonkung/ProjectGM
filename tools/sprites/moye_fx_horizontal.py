"""Horizontal Ult impact for Mo Ye (user 2026-12-09: the new motions have no leap / downward stab, so every VFX lies
horizontally). Reads fx-moye-ult-impact.png (the old upward burst from the ground, baked by moye_ult.py) and writes
fx-moye-ult-impact-h.png: every frame turned 90° clockwise, so the slashes fan out forward along the thrust and the
ground spray sits on Mo Ye's side. The source strip is untouched, so this can be re-run. Then `npm run sprites:optimize`.
usage: python3 -I tools/sprites/moye_fx_horizontal.py
"""
from PIL import Image

SRC, OUT, FRAMES = 'public/sprites/fx-moye-ult-impact.png', 'public/sprites/fx-moye-ult-impact-h.png', 7

img = Image.open(SRC).convert('RGBA')
w, h = img.width // FRAMES, img.height
out = Image.new('RGBA', (h * FRAMES, w))
for i in range(FRAMES):
    out.paste(img.crop((i * w, 0, (i + 1) * w, h)).rotate(-90, expand=True), (i * h, 0))
out.save(OUT)
print(OUT, out.size, 'frame', h, 'x', w)
