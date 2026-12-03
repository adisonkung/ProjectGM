"""Draw the live Sky City plot and road anchors over the shipped art."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
layout = json.loads((ROOT / 'src/app/core/data/island/sky-city-layout.json').read_text())
assets = ROOT / 'public/island/aurora_city'
size = (layout['world']['w'], layout['world']['h'])
city = Image.open(assets / 'base.webp').convert('RGBA').resize(size, Image.Resampling.LANCZOS)

layers = [plot['art'] for plot in layout['plots'].values() if 'art' in plot]
for overlay in [layout['spire'], *sorted(layers, key=lambda layer: layer['depth'])]:
    x, y, w, h = overlay['box']
    art = Image.open(assets / overlay['file']).convert('RGBA').resize((w, h), Image.Resampling.LANCZOS)
    city.alpha_composite(art, (x, y))

draw = ImageDraw.Draw(city)
for key, plot in layout['plots'].items():
    x, y, w, h = plot['hit']
    draw.rectangle((x, y, x + w, y + h), outline='#ffee84', width=4)
    draw.text((x + 6, y + 6), key, fill='#ffee84')
    px, py = plot['plate']
    draw.ellipse((px - 9, py - 9, px + 9, py + 9), fill='#fdb16f')
    for wx, wy in plot.get('work', []):
        draw.ellipse((wx - 8, wy - 8, wx + 8, wy + 8), fill='#cd94ff')

nodes = layout['nodes']
for a, b in layout['edges']:
    draw.line((*nodes[a], *nodes[b]), fill='#61e2ee', width=6)
for key, (x, y) in nodes.items():
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill='#ff6565')
    draw.text((x + 12, y - 9), key, fill='white')

target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/sky-city-layout.png')
city.resize((size[0] // 2, size[1] // 2), Image.Resampling.LANCZOS).save(target)
print(target)
