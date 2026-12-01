"""Crop the generated Home icon atlas into individually cached, transparent WebPs."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
NAMES = (
    'gem', 'coin', 'plus', 'close',
    'bag', 'grid', 'arena', 'daily',
    'banner', 'isle', 'spark', 'chevron',
    'news-patch', 'news-fix', 'news-emergency', 'gift',
)
source = Image.open(ROOT / 'assets/ui/home-k7/glyphs/master.png').convert('RGBA')
output = ROOT / 'public/ui/home-k7/glyphs'
output.mkdir(parents=True, exist_ok=True)

for index, name in enumerate(NAMES):
    row, col = divmod(index, 4)
    cell = source.crop((
        round(col * source.width / 4), round(row * source.height / 4),
        round((col + 1) * source.width / 4), round((row + 1) * source.height / 4),
    ))
    bounds = cell.getchannel('A').point(lambda value: 255 if value > 12 else 0).getbbox()
    if not bounds or bounds[0] <= 0 or bounds[1] <= 0 or bounds[2] >= cell.width or bounds[3] >= cell.height:
        raise ValueError(f'{name} has empty art or intersects its atlas cell edge')
    glyph = cell.crop(bounds)
    glyph.thumbnail((144, 144), Image.Resampling.LANCZOS)
    icon = Image.new('RGBA', (152, 152))
    icon.alpha_composite(glyph, ((icon.width - glyph.width) // 2, (icon.height - glyph.height) // 2))
    icon.save(output / f'{name}.webp', quality=91, method=6)
