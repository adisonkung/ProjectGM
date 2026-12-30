#!/usr/bin/env python3
"""
Small copies of big pictures for the places that draw them small: a 512 px icon behind a 20 px glyph costs 1 MB of memory, a 768 px
portrait in a 40 px circle 2 MB. `smallArt()` (src/app/core/data/small-art.ts) names the copy: public/<path> → public/small/<path>.

  python3 tools/ui/small_art.py        after adding or changing one of these pictures (only changed ones are written)
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import io
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import light_webp  # noqa: E402

PUBLIC = Path(__file__).resolve().parents[2] / 'public'
# longest edge = twice (sharp screens) the largest slot that uses the copy
SETS = [
    ('ui/generated/{battle,craft,feature,stats,ui,utility}/*.webp', 160),
    ('ui/generated/items/*/*.webp', 160),
    ('ui/generated/equipment/swords/foreground/*.webp', 256),
    ('ui/equipment/tiered/*/*.webp', 256),
    ('ui/equipment/patch-one/*.webp', 256),
    ('portraits/*.webp', 320),
    ('banners/*.webp', 960),
    ('backgrounds/*.webp', 1200),
    ('ui/eldervane/citadel.webp', 480),
    ('ui/branding/eldervane-wordmark-champagne.webp', 640),
    ('ui/tower/portal*.webp', 1536),                       # 8 × 8 frames: 192 px each, blurred by the flight anyway
]
# a hero's picture behind a whole page, for phones (`keyArt()`): all its pixels, a lighter quality than an eye finds on a hand-sized screen
KEY_ART = PUBLIC / 'small/key-art'
KEY_QUALITY = 80
# the plates and lights of the Ultimates, for phones (`cutinArt()`)
CUTIN = (1280, 80, 84)                                     # longest edge, quality, alpha quality
CUTIN_LIGHT = (900, 70, 60)                                # wakes and sprays drift over it at a third of their strength


def files():
    for pattern, edge in SETS:
        head, _, rest = pattern.partition('{')
        names = [pattern] if not rest else [head + n + rest.split('}', 1)[1] for n in rest.split('}', 1)[0].split(',')]
        for name in names:
            for path in sorted(PUBLIC.glob(name)):
                if not path.stem.endswith('-large'):          # the big showcase version of an item
                    yield path, edge


def make(job):
    path, edge = job
    out = PUBLIC / 'small' / path.relative_to(PUBLIC)
    out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(path) as im:
        image = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info else 'RGB')
    if max(image.size) <= edge:
        data = path.read_bytes()
    else:
        k = edge / max(image.size)
        size = (max(1, round(image.width * k)), max(1, round(image.height * k)))
        # premultiplied, so a clear pixel's hidden colour never bleeds into an edge
        image = image.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA') if image.mode == 'RGBA' else image.resize(size, Image.LANCZOS)
        made = light_webp.encode(image)
        if made:
            data = made[0]
        else:                                                  # pure grain: no quality passes the measure, the best one looks right
            best = io.BytesIO()
            image.save(best, 'WEBP', quality=light_webp.QUALITIES[-1], alpha_quality=95, method=6)
            data = best.getvalue()
    if not out.exists() or out.read_bytes() != data:
        out.write_bytes(data)
    return path, path.stat().st_size, len(data)


def key_art(path):
    out = KEY_ART / path.name
    data = io.BytesIO()
    with Image.open(path) as im:
        im.convert('RGB').save(data, 'WEBP', quality=KEY_QUALITY, method=6)
    if not out.exists() or out.read_bytes() != data.getvalue():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data.getvalue())
    return path, path.stat().st_size, len(data.getvalue())


def cutin(path):
    out = PUBLIC / 'small' / path.relative_to(PUBLIC)
    edge, quality, alpha = CUTIN_LIGHT if path.stem.endswith(('-wake', '-spray')) else CUTIN
    data = io.BytesIO()
    with Image.open(path) as im:
        k = min(1, edge / max(im.size))
        im.convert('RGBA').convert('RGBa').resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).convert('RGBA') \
            .save(data, 'WEBP', quality=quality, alpha_quality=alpha, method=6)
    if not out.exists() or out.read_bytes() != data.getvalue():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data.getvalue())
    return path, path.stat().st_size, len(data.getvalue())


if __name__ == '__main__':
    banners = sorted((PUBLIC / 'banners').glob('*.webp'))
    cutins = sorted((PUBLIC / 'ui/cutins').rglob('*.webp'))
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(make, files()))
        keys = list(pool.map(key_art, banners)) + list(pool.map(cutin, cutins))
    made = {PUBLIC / 'small' / p.relative_to(PUBLIC) for p, _, _ in rows} | {KEY_ART / p.name for p in banners} \
        | {PUBLIC / 'small' / p.relative_to(PUBLIC) for p in cutins}
    rows += keys
    for old in (PUBLIC / 'small').rglob('*.webp'):             # the big picture is gone (sprites/ belongs to tools/sprites/optimize.py)
        if old not in made and 'sprites' not in old.parts:
            old.unlink()
    print(f'{len(rows)} pictures, {sum(r[1] for r in rows) / 1e6:.1f} MB → {sum(r[2] for r in rows) / 1e6:.1f} MB')
