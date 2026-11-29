"""Pack approved cleaned PixelLab frames without resampling or colour keying.
Run from repo root. Source alpha is authoritative: dark outlines and detached flame hands survive.
Character source faces left; canonical runtime sheets face right. VFX keep a shared canvas/anchor.
"""
from pathlib import Path
import json
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/monsters/daily-patch-1'
OUT = ROOT / 'public/sprites'
EXTRAS = {'spirit-examiner': ['attack_raise'], 'grand-training-sentinel': ['ground_slam', 'stomp'],
          'ancient-forge-guardian': ['roar', 'vent_charge']}
report = {}
for source in sorted(SOURCE.glob('*/manifest.json')):
    name = source.parent.name
    data = json.loads(source.read_text())
    actions = data['animations']
    order = ['idle', 'float' if 'float' in actions else 'walk', 'hurt', 'death', 'attack'] + EXTRAS.get(name, [])
    combined = [('vent_charge', 'roar'), ('vent_charge', 'vent_charge')] if name == 'ancient-forge-guardian' else []
    sheet = Image.new('RGBA', (256 * (16 if combined else 8), 256 * (len(order) + len(combined))))
    for row, action in enumerate(order):
        for frame, item in enumerate(actions[action]['frames']):
            image = Image.open(source.parent / item['file']).convert('RGBA')
            assert image.size == (256, 256)
            sheet.paste(ImageOps.mirror(image), (frame * 256, row * 256))
    for j, pair in enumerate(combined):
        for half, action in enumerate(pair):
            for frame, item in enumerate(actions[action]['frames']):
                image = Image.open(source.parent / item['file']).convert('RGBA')
                sheet.paste(ImageOps.mirror(image), ((half * 8 + frame) * 256, (len(order) + j) * 256))
    sheet.save(OUT / f'enemy-{name}.png', optimize=True)
    report[name] = {'rows': order, 'frames': [actions[a]['frame_count'] for a in order],
                    'sourceFacing': 'left', 'runtimeFacing': 'right', 'resampled': False}

projectile = ImageOps.mirror(Image.open(SOURCE / 'relic-scavenger/projectile_separate.png'))
projectile.save(OUT / 'fx-relic-bolt.png')
VFX = {
    'Forge Core Detonation — Charge.png': 'forge-core-warning',
    'Forge Core Detonation — Ground Explosion.png': 'forge-core-explosion',
    'Furnace Breath — Charge.png': 'furnace-charge',
    'Furnace Breath — Main.png': 'furnace-main',
    'Furnace Breath — Ground Residual Loop.png': 'furnace-residual',
    'Trial Pulse-Charge.png': 'trial-pulse-charge',
    'Trial Pulse-Main.png': 'trial-pulse-wave',
}
for name, key in VFX.items():
    image = Image.open(SOURCE / 'vfx' / name).convert('RGBA')
    cols = 3 if key == 'furnace-residual' else 4
    n = cols * 2
    w = (image.width + cols - 1) // cols
    h = (image.height + 1) // 2
    strip = Image.new('RGBA', (w * n, h))
    boxes = []
    for i in range(n):
        col, row = i % cols, i // cols
        box = (round(col * image.width / cols), round(row * image.height / 2),
               round((col + 1) * image.width / cols), round((row + 1) * image.height / 2))
        frame = image.crop(box)
        # Pad only on right/bottom: no independent trimming/centering between charge and explosion.
        padded = Image.new('RGBA', (w, h)); padded.paste(frame, (0, 0))
        if key in ('furnace-main', 'furnace-residual', 'trial-pulse-wave'): padded = ImageOps.mirror(padded)
        strip.paste(padded, (i * w, 0)); boxes.append(box)
    strip.save(OUT / f'fx-{key}.png', optimize=True)
    report[key] = {'sourceSize': image.size, 'cell': [w, h], 'boxes': boxes, 'resampled': False}
(SOURCE / 'import-report.json').write_text(json.dumps(report, indent=2) + '\n')
print('Packed 8 character sheets, 7 VFX strips and separate relic bolt')
