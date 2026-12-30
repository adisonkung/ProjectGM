#!/usr/bin/env python3
"""
Sprite optimizer: public/sprites/*.png (the pipeline's canonical output, kept as-is) → public/sprites/opt/ for the game.

  * WebP: lossy q90 (alpha kept exact enough for soft FX), lossless for `pixelated` sheets; a file whose WebP is not
    at least 8 % smaller stays PNG (re-saved optimised).
  * FX strips wider than LIMIT px (one row of 20–30 frames, up to 11k px — over many GPUs' texture limit and slow to
    decode) are re-packed into a grid of whole frames (cols × rows) no wider than LIMIT. Renderers read the grid from
    the generated atlas (DOM + Pixi). Character sheets keep their grid (rows = clips) — already ≤ 5.5k wide, the
    Pixi layer chunks those when a GPU is smaller.
  * The HDR light strips (tools/sprites/hd) use q84 / alpha 75: dithered glows cost three times as much at q90.
  * Every strip a fight can load also gets a phone's copy in opt/phone/ (`PHONE_SCALE` of its size): a phone shows a cell on 8 mm
    of glass, where 100 pixels are as sharp as the eye gets, and a team's strips weigh a third over a mobile line.
  * Writes generated atlas URLs / grids and visible character-row bounds for the cast bars.
  * Writes the visible rectangle of every frame (sprite-trim.ts): the Pixi layer keeps only those on the GPU.
  * Skips files whose output is newer than the source (re-run after any tools/sprites/* bake).

Run:  npm run sprites:optimize        (dumps the FX / sheet data first: tools/dev/sprite-dump.ts)
      python3 tools/sprites/optimize.py dist/sprite-dump.json [--force | --heads-only | --trims-only | --phone-only]
"""
import hashlib
import io
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'public', 'sprites')
OUT = os.path.join(SRC, 'opt')
HEADS = os.path.join(ROOT, "src", "app", "core", "data", "sprite-heads.generated.ts")
ATLAS = os.path.join(ROOT, 'src', 'app', 'core', 'data', 'sprite-atlas.ts')
TRIM = os.path.join(ROOT, 'src', 'app', 'core', 'data', 'sprite-trim.ts')
DIGITS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
MARGIN = 2                                      # clear pixels kept round a frame (linear sampling at its edge)
LIMIT = 4096
QUALITY = 90
LIGHT = (84, 75)                                # quality, alpha quality of the HDR light strips: a third of the size, no visible loss
LARGE = (78, 73)                                # the biggest of them (round 8): a fifth less again, checked side by side
GLASS = (66, 66)                                # full of fine reflections or sparks (round 9): a third less than LARGE, same look at twice the size
GLASS_STRIPS = tuple(f'fx-{n}' for n in ('vaelric-ult-eclipse', 'vaelric-ult-burial', 'elira-ult-rise', 'elira-ult-hold', 'elira-ult-leave',
                                        'goblin-king-', 'elder-treant-', 'hollow-maw-', 'oblivion-',     # the skills of the bosses: a fight loads them with the whole team
                                        'alpha-howl-', 'alpha-mantle', 'alpha-claw', 'sicklehorn-', 'sentinel-', 'furnace-draw', 'furnace-blast', 'furnace-slag', 'aegis-', 'jade-', 'solar-'))
LARGE_STRIPS = tuple(f'fx-{n}' for n in ('aren-ult-oath', 'aren-ult-judgement', 'aren-ult-cuts', 'yuezheng-s1-call', 'yuezheng-s1-guard', 'linxue-s1-school', 'mirelle-ult-gather', 'mirelle-ult-rise-',
                                         'mirelle-ult-hold', 'mirelle-ult-shatter-', 'han-ult-gather', 'han-ult-peaks', 'han-ult-ward', 'fei-ult-phoenix', 'kael-ult-oath', 'kael-ult-cross',
                                         'tangxun-ult-halo', 'tangxun-ult-tempest', 'tangxun-ult-snare',
                                         'bailong-ult-charge9', 'bailong-ult-breath9', 'bailong-ult-climb9', 'bailong-ult-slam9', 'vaelric-ult-surge',
                                         'linxue-ult-gather', 'linxue-ult-spring', 'linxue-ult-wake', 'elira-ult-gather',
                                         'mordrienne-ult-conjure', 'mordrienne-ult-rise', 'mordrienne-ult-hold', 'mordrienne-ult-fall'))
LIGHT_REPORT = os.path.join(ROOT, 'tools', 'sprites', 'hd', 'report.json')
LIGHT_STRIPS = {f'fx-{n}.png' for n in json.load(open(LIGHT_REPORT))} if os.path.exists(LIGHT_REPORT) else set()
MIN_GAIN = 0.92
PHONE = os.path.join(OUT, 'phone')
PHONE_SCALE = 0.625                             # `PHONE_SCALE` in sprite-files.ts
PHONE_QUALITY = (74, 68)
PHONE_GAIN = 0.7                                # a copy that saves less than this is not worth a second file
PHONE_FROM = 24 * 1024                          # nor is one of a small strip


def plan(file, info):
    """layout for one file: grid for long FX strips, None = unchanged"""
    if info.get('kind') != 'fx':
        return None
    with Image.open(os.path.join(SRC, file)) as im:
        w, h = im.size
    strip = info['strip']
    if w <= LIMIT or strip <= 1:
        return None
    fw = w // strip
    cols = max(1, LIMIT // fw)
    return {'cols': cols, 'rows': math.ceil(strip / cols), 'fw': fw, 'fh': h, 'strip': strip}


def repack(im, lay):
    out = Image.new('RGBA', (lay['cols'] * lay['fw'], lay['rows'] * lay['fh']), (0, 0, 0, 0))
    for i in range(lay['strip']):
        frame = im.crop((i * lay['fw'], 0, (i + 1) * lay['fw'], lay['fh']))
        out.paste(frame, ((i % lay['cols']) * lay['fw'], (i // lay['cols']) * lay['fh']))
    return out


def encode(job):
    file, info, force = job
    src = os.path.join(SRC, file)
    stem = os.path.splitext(file)[0]
    lay = plan(file, info)
    prev = [p for p in (os.path.join(OUT, stem + '.webp'), os.path.join(OUT, stem + '.png')) if os.path.exists(p)]
    meta_path = os.path.join(OUT, stem + '.json')
    if not force and prev and os.path.getmtime(prev[0]) >= os.path.getmtime(src) and os.path.exists(meta_path):
        with open(meta_path) as f:
            meta = json.load(f)
        if meta.get('layout') == lay:
            return meta
    im = Image.open(src).convert('RGBA')
    if lay:
        im = repack(im, lay)
    lossless = bool(info.get('pixelated'))
    buf = io.BytesIO()
    if lossless:
        im.save(buf, 'WEBP', lossless=True, method=4)
    else:
        large = file in LIGHT_STRIPS and file.startswith(LARGE_STRIPS)
        glass = file in LIGHT_STRIPS and file.startswith(GLASS_STRIPS)
        q, aq = GLASS if glass else LARGE if large else LIGHT if file in LIGHT_STRIPS else (QUALITY, 100)
        im.save(buf, 'WEBP', quality=q, alpha_quality=aq, method=6 if large or glass else 4)
    png = io.BytesIO()
    im.save(png, 'PNG', optimize=True)
    src_size = os.path.getsize(src)
    best_png = min(png.tell(), src_size) if not lay else png.tell()
    use_webp = buf.tell() < best_png * MIN_GAIN
    for p in prev:
        os.remove(p)
    if use_webp:
        name, data = stem + '.webp', buf.getvalue()
    elif lay or png.tell() < src_size:
        name, data = stem + '.png', png.getvalue()
    else:
        name, data = stem + '.png', open(src, 'rb').read()
    with open(os.path.join(OUT, name), 'wb') as f:
        f.write(data)
    meta = {'file': file, 'url': 'opt/' + name, 'layout': lay, 'before': src_size, 'after': len(data)}
    with open(meta_path, 'w') as f:
        json.dump(meta, f)
    return meta


def phone(job):
    """the phone's copy of one strip, frame by frame so none bleeds into the next: its version, None when there is none"""
    file, info, meta, force = job
    out = os.path.join(PHONE, os.path.splitext(file)[0] + '.webp')
    src = os.path.join(SRC, file)
    if info['kind'] != 'fx' or info.get('pixelated') or not info.get('used') or meta['after'] < PHONE_FROM:
        return None
    if force or not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        lay = meta['layout'] or {'cols': info['strip'], 'rows': 1}
        with Image.open(src) as im:
            im = im.convert('RGBA').convert('RGBa')
            fw = im.width // info['strip']
            w, h = round(fw * PHONE_SCALE), round(im.height * PHONE_SCALE)
            grid = Image.new('RGBa', (lay['cols'] * w, lay['rows'] * h))
            for i in range(info['strip']):
                frame = im.crop((i * fw, 0, (i + 1) * fw, im.height)).resize((w, h), Image.LANCZOS)
                grid.paste(frame, (i % lay['cols'] * w, i // lay['cols'] * h))
        buf = io.BytesIO()
        grid.convert('RGBA').save(buf, 'WEBP', quality=PHONE_QUALITY[0], alpha_quality=PHONE_QUALITY[1], method=4)
        if buf.tell() > meta['after'] * PHONE_GAIN:
            if os.path.exists(out):
                os.remove(out)
            return None
        with open(out, 'wb') as f:
            f.write(buf.getvalue())
    return version(os.path.relpath(out, SRC))


def write_phone(dump, metas, force, pool):
    os.makedirs(PHONE, exist_ok=True)
    made = pool.map(phone, [(m['file'], dump[m['file']], m, force) for m in metas], chunksize=2)
    for m, v in zip(metas, made):
        m['phone'] = v
    keep = {os.path.splitext(m['file'])[0] + '.webp' for m in metas if m['phone']}
    for f in os.listdir(PHONE):
        if f not in keep:
            os.remove(os.path.join(PHONE, f))
    full = sum(m['after'] for m in metas if m['phone'])
    print(f"{len(keep)} phone copies · {full / 1048576:.1f} MB → {sum(os.path.getsize(os.path.join(PHONE, f)) for f in keep) / 1048576:.1f} MB")


def write_atlas(metas):
    lines = [
        '// GENERATED by tools/sprites/optimize.py (npm run sprites:optimize) — do not edit.',
        '// Game URL of each sprite file (public/sprites/<url>, ?v= changes with the content) and, for re-packed FX strips, the frame grid.',
        'export interface SpriteFile {',
        '  url: string;',
        '  /** FX strip re-packed into a grid: frame i at column i % cols, row ⌊i / cols⌋ */',
        '  cols?: number;',
        '  rows?: number;',
        "  /** version of the phone's copy, opt/phone/<same name>.webp: the same grid at PHONE_SCALE */",
        '  p?: string;',
        '}',
        '',
        'export const SPRITE_ATLAS: Record<string, SpriteFile> = {',
    ]
    for m in sorted(metas, key=lambda m: m['file']):
        grid = f", cols: {m['layout']['cols']}, rows: {m['layout']['rows']}" if m['layout'] else ''
        small = f", p: '{m['phone']}'" if m.get('phone') else ''
        lines.append(f"  '{m['file']}': {{ url: '{m['url']}?v={version(m['url'])}'{grid}{small} }},")
    lines.append('};')
    with open(ATLAS, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def write_sheet_heads(dump):
    lines = ['// GENERATED by tools/sprites/optimize.py — do not edit.',
             '// First visible scanline within each character animation row (source pixels).',
             'export const SPRITE_HEADS: Record<string, readonly (number | null)[]> = {']
    for file, info in sorted(dump.items()):
        source = os.path.join(SRC, file)
        if info['kind'] != 'sheet' or not os.path.exists(source):
            continue
        w, h = info['cellW'], info['cellH']
        with Image.open(source) as im:
            alpha = im.convert('RGBA').getchannel('A')
        solid = alpha.point(lambda value: 255 if value >= 100 else 0)
        tops = []
        for row in range(info['rows']):
            top = None
            for col in range(info['cols']):
                frame = solid.crop((col * w, row * h, (col + 1) * w, (row + 1) * h))
                bounds = frame.getbbox()
                if bounds is not None:
                    top = bounds[1] if top is None else min(top, bounds[1])
            tops.append(top)
        lines.append(f"  '{file}': {json.dumps(tops)},")
    lines.append('};')
    with open(HEADS, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def trim(job):
    """visible rectangle (x, y, w, h inside the frame) of every frame, two base-64 digits per number"""
    url, cols, rows, count = job
    with Image.open(os.path.join(SRC, url)) as im:
        alpha = np.asarray(im.convert('RGBA'))[..., 3] > 2
    h, w = alpha.shape
    fw, fh = w / cols, h / rows
    out = []
    for i in range(count):
        x0, y0 = math.floor(i % cols * fw), math.floor(i // cols * fh)
        x1, y1 = min(w, math.ceil((i % cols + 1) * fw)), min(h, math.ceil((i // cols + 1) * fh))
        cell = alpha[y0:y1, x0:x1]
        ys, xs = np.flatnonzero(cell.any(1)), np.flatnonzero(cell.any(0))
        if not len(ys):
            box = (0, 0, 0, 0)
        else:
            left, top = max(0, int(xs[0]) - MARGIN), max(0, int(ys[0]) - MARGIN)
            box = (left, top, min(x1 - x0, int(xs[-1]) + 1 + MARGIN) - left, min(y1 - y0, int(ys[-1]) + 1 + MARGIN) - top)
        assert max(box) < 4096, url
        out.append(''.join(DIGITS[n >> 6] + DIGITS[n & 63] for n in box))
    return ''.join(out)


def write_trims(dump, pool):
    """read back from the files the game loads, so grid and pixels always belong together"""
    jobs, files = [], []
    for file, info in sorted(dump.items()):
        meta_path = os.path.join(OUT, os.path.splitext(file)[0] + '.json')
        if not os.path.exists(meta_path):
            continue
        with open(meta_path) as f:
            meta = json.load(f)
        lay = meta['layout']
        cols, rows, count = ((lay['cols'], lay['rows'], lay['strip']) if lay else (info['strip'], 1, info['strip'])) if info['kind'] == 'fx' \
            else (info['cols'], info['rows'], info['cols'] * info['rows'])
        files.append(file)
        jobs.append((meta['url'], cols, rows, count))
    boxes = pool.map(trim, jobs, chunksize=4)
    lines = ['// GENERATED by tools/sprites/optimize.py (npm run sprites:optimize) — do not edit.',
             '// Visible rectangle of every frame of the optimised files: x, y, w, h inside the frame, two base-64 digits each',
             '// (0-9 A-Z a-z - _), frames in grid order. Decoded by battle/render/sprite-pack.ts.',
             'export const SPRITE_TRIM: Record<string, string> = {']
    lines += [f"  '{file}': '{box}'," for file, box in zip(files, boxes)]
    lines.append('};')
    with open(TRIM, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def write_stills(dump):
    """first idle frame of every monster: menus show one without loading its whole battle sheet (`smallArt`)"""
    out = os.path.join(ROOT, 'public', 'small', 'sprites')
    os.makedirs(out, exist_ok=True)
    made = set()
    for file, info in dump.items():
        source = os.path.join(SRC, file)
        if info['kind'] != 'sheet' or not file.startswith('enemy-') or info.get('idle') is None or not os.path.exists(source):
            continue
        w, h, y = info['cellW'], info['cellH'], info['idle'] * info['cellH']
        with Image.open(source) as im:
            frame = im.convert('RGBA').crop((0, y, w, y + h))
        made.add(os.path.splitext(file)[0] + '.webp')
        frame.save(os.path.join(out, os.path.splitext(file)[0] + '.webp'), 'WEBP', lossless=True, method=6)
    for old in set(os.listdir(out)) - made:
        os.remove(os.path.join(out, old))
    print(f'{len(made)} monster stills')


def version(url):
    """part of the address: a browser may keep a sheet for good, and a new one is fetched at once"""
    with open(os.path.join(SRC, url), 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    with open(args[0] if args else os.path.join(ROOT, 'dist', 'sprite-dump.json')) as f:
        dump = json.load(f)
    write_sheet_heads(dump)
    if '--heads-only' in sys.argv:
        return
    if '--phone-only' not in sys.argv:
        write_stills(dump)
    if '--trims-only' in sys.argv:
        with Pool(max(1, (os.cpu_count() or 2))) as pool:
            write_trims(dump, pool)
        return
    if '--phone-only' in sys.argv:                  # the big copies stay as they are
        metas = []
        for file in sorted(dump):
            path = os.path.join(OUT, os.path.splitext(file)[0] + '.json')
            if os.path.exists(path):
                with open(path) as f:
                    metas.append(json.load(f))
        with Pool(max(1, (os.cpu_count() or 2))) as pool:
            write_phone(dump, metas, force, pool)
        write_atlas(metas)
        return
    os.makedirs(OUT, exist_ok=True)
    jobs = [(file, info, force) for file, info in sorted(dump.items()) if os.path.exists(os.path.join(SRC, file))]
    with Pool(max(1, (os.cpu_count() or 2))) as pool:
        metas = pool.map(encode, jobs)
    # drop outputs of files that no longer exist / are no longer referenced
    keep = {os.path.splitext(m['url'][4:])[0] for m in metas}
    for f in os.listdir(OUT):
        if f != 'phone' and os.path.splitext(f)[0] not in keep:
            os.remove(os.path.join(OUT, f))
    with Pool(max(1, (os.cpu_count() or 2))) as pool:
        write_phone(dump, metas, force, pool)
    write_atlas(metas)
    with Pool(max(1, (os.cpu_count() or 2))) as pool:
        write_trims(dump, pool)
    before = sum(m['before'] for m in metas)
    after = sum(m['after'] for m in metas)
    print(f'{len(metas)} files · {before / 1048576:.1f} MB → {after / 1048576:.1f} MB ({(1 - after / before) * 100:.0f}% smaller)')
    regrid = [m for m in metas if m['layout']]
    print(f"re-packed into grids (≤ {LIMIT} px): {len(regrid)} · " + ', '.join(f"{m['file']} {m['layout']['cols']}×{m['layout']['rows']}" for m in regrid))
    for m in sorted(metas, key=lambda m: -m['before'])[:8]:
        print(f"  {m['file']:42} {m['before'] // 1024:6d} KB → {m['after'] // 1024:6d} KB  {m['url']}")


if __name__ == '__main__':
    main()
