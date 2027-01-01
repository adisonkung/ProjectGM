#!/usr/bin/env python3
"""
Small copies of big pictures for the places that draw them small: a 512 px icon behind a 20 px glyph costs 1 MB of memory, a 768 px
portrait in a 40 px circle 2 MB. `smallArt()` (src/app/core/data/small-art.ts) names the copy: public/<path> → public/small/<path>.

  python3 tools/ui/small_art.py             after adding or changing one of these pictures (only changed ones are written)
  python3 tools/ui/small_art.py kael.mp4    the same, and make the phone copy of a changed film again
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import io
import subprocess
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
    ('ui/eldervane/dungeon-emblems.webp', 640),            # four signs of 320 px
    ('ui/symbols/*.webp', 640),                            # nine signs of 213 px
    ('ui/summon-pages/{standard,gold,aurora}.webp', 256),
    ('island/airships/merchant.webp', 560),
]
# paintings a page stands on, for touch devices (`sceneArt()`, or `@media (pointer: coarse)` in a style): all their pixels at the
# lighter quality of KEY_QUALITY, half the weight
SCENES = ['ui/forge/celestial-forge.webp', 'ui/eldervane/sanctum.webp', 'ui/eldervane/*-banner.webp', 'ui/tower/climb-*.webp',
          'regulus/hall.webp', 'regulus/emperor.webp', 'island/aurora_city/**/*.webp', 'title/aren.webp', 'title/sky.webp']
# the summon room on a phone (`BOOK_ART_PHONE`): it is drawn with about a megapixel there, so its pictures need no more than these parts
ROOM = PUBLIC / 'ui/summon-book'
ROOM_PARTS = {'bookCovers': .5, 'bookSpines': .5, 'bookBack': .5, 'bookSpine': .5, 'lSky': .5, 'plateA': .8, 'plateC': .8}
ROOM_PART = .62                                            # glows, circles and rays
ROOM_KEEP = {'blank', 'coverFrontHd'}                       # the light follows the gold lines of the cover pixel by pixel: no lighter copy keeps them
# the moving key art (`filmArt()`): kept until its name is given, ffmpeg does not write the same bytes twice
FILMS = ('banners/*.mp4', 1200, 28)                        # width, crf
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


def lighter(path, scale=1.0):
    out = PUBLIC / 'small' / path.relative_to(PUBLIC)
    data = io.BytesIO()
    with Image.open(path) as im:
        clear = im.mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info
        image = im.convert('RGBA' if clear else 'RGB')
        if scale != 1:
            size = (round(image.width * scale), round(image.height * scale))
            image = image.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA') if clear else image.resize(size, Image.LANCZOS)
        image.save(data, 'WEBP', quality=KEY_QUALITY, alpha_quality=88, method=6)
    made = data.getvalue()
    if scale == 1 and len(made) > path.stat().st_size * .9:      # light already
        made = path.read_bytes()
    if not out.exists() or out.read_bytes() != made:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(made)
    return path, path.stat().st_size, len(made)


def room(path):
    return lighter(path, ROOM_PARTS.get(path.stem, ROOM_PART))


def film(path):
    out = PUBLIC / 'small' / path.relative_to(PUBLIC)
    if not out.exists() or path.name in sys.argv[1:]:
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(path), '-an', '-vf', f'scale={FILMS[1]}:-2:flags=lanczos', '-c:v', 'libx264', '-preset', 'veryslow',
                        '-crf', str(FILMS[2]), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], check=True)
    return path, path.stat().st_size, out.stat().st_size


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
    scenes = sorted(p for pattern in SCENES for p in PUBLIC.glob(pattern))
    books = sorted(p for p in ROOM.glob('*.webp') if p.stem not in ROOM_KEEP)
    films = sorted(PUBLIC.glob(FILMS[0]))
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(make, files()))
        keys = list(pool.map(key_art, banners)) + list(pool.map(cutin, cutins)) \
            + list(pool.map(lighter, scenes)) + list(pool.map(room, books))
    keys += [film(p) for p in films]
    made = {PUBLIC / 'small' / p.relative_to(PUBLIC) for p, _, _ in rows} | {KEY_ART / p.name for p in banners} \
        | {PUBLIC / 'small' / p.relative_to(PUBLIC) for p in cutins + scenes + books}
    rows += keys
    for old in (PUBLIC / 'small').rglob('*.webp'):             # the big picture is gone (sprites/ and isle/ belong to tools/sprites)
        if old not in made and not {'sprites', 'isle'} & set(old.parts):
            old.unlink()
    print(f'{len(rows)} pictures, {sum(r[1] for r in rows) / 1e6:.1f} MB → {sum(r[2] for r in rows) / 1e6:.1f} MB')
