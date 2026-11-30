#!/usr/bin/env python3
"""Bake the approved ImageGen Glassbind and Winterglass VFX into runtime strips.

Run from the repository with Pillow and NumPy installed:
    python3 tools/sprites/mirelle_vfx.py
    npm run sprites:optimize
"""

from math import cos, pi, sin
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/generated/mirelle-vfx'
OUTPUT = ROOT / 'public/sprites'
FIELD_SIZE = (304, 252)
FIELD_PIVOT = (152, 190)


def frames(sheet, rows, size, pivot, scale):
    """Cut each row with its painted ground line fixed at the runtime pivot."""
    result = []
    for top, bottom, ground in rows:
        for column in range(4):
            left = round(column * sheet.width / 4)
            right = round((column + 1) * sheet.width / 4)
            tile = sheet.crop((left, top, right, bottom))
            alpha = np.asarray(tile.getchannel('A'), dtype=np.float32)
            y, x = np.indices(alpha.shape)
            edge = np.minimum.reduce((x, y, tile.width - x - 1, tile.height - y - 1))
            alpha *= np.clip(edge / 8, 0, 1) * np.clip((alpha - 5) / 15, 0, 1)
            tile.putalpha(Image.fromarray(alpha.astype(np.uint8)))
            tile = tile.resize((round(tile.width * scale[0]), round(tile.height * scale[1])),
                               Image.Resampling.LANCZOS)
            cell = Image.new('RGBA', size)
            cell.alpha_composite(tile, (pivot[0] - tile.width // 2,
                                       round(pivot[1] - (ground - top) * scale[1])))
            result.append(cell)
    return result


def write(name, cells):
    w, h = cells[0].size
    strip = Image.new('RGBA', (w * len(cells), h))
    for index, cell in enumerate(cells):
        strip.alpha_composite(cell, (index * w, 0))
    strip.save(OUTPUT / f'fx-mirelle-{name}.png', optimize=True)


def opacity(cell, multiplier):
    result = cell.copy()
    result.putalpha(cell.getchannel('A').point([round(i * multiplier) for i in range(256)]))
    return result


def star(draw, x, y, r, color):
    draw.polygon([(x-r, y), (x-r*.16, y-r*.16), (x, y-r), (x+r*.16, y-r*.16),
                  (x+r, y), (x+r*.16, y+r*.16), (x, y+r), (x-r*.16, y+r*.16)], fill=color)


def field_loop(base):
    """Keep the approved pillar silhouette and move glints/snow on a closed path."""
    rng = random.Random(61)
    snow = [(rng.random(), rng.uniform(32, 119), rng.uniform(19, 110),
             rng.random(), rng.uniform(.6, 1.65)) for _ in range(39)]
    for frame in range(16):
        phase = frame / 16
        accents = Image.new('RGBA', FIELD_SIZE)
        draw = ImageDraw.Draw(accents)
        for index in range(6):
            angle = 2*pi*(phase + index/6)
            x = 152 + 128*cos(angle)
            y = 190 + 41*sin(angle)
            brightness = round(65 + 112*(.5 + .5*cos(angle + phase*2*pi))**2)
            star(draw, x, y, 2, (194, 232, 255, brightness))
        for angle, radius, height, start, size in snow:
            lift = (phase + start) % 1
            x = 152 + radius*cos(2*pi*(angle + phase))
            y = 190 + radius*.33*sin(2*pi*(angle + phase)) - lift*height
            alpha = round(113*sin(pi*lift)**1.3)
            draw.ellipse((x, y, x + size, y + size), fill=(198, 232, 255, alpha))
        yield Image.alpha_composite(base, accents)


def shattering(base, frames):
    """Keep the perimeter through the first crack, then scatter separately moving ice chips."""
    rng = random.Random(560)
    chips = [(rng.uniform(0, 2*pi), rng.uniform(30, 113), rng.uniform(44, 180),
              rng.uniform(120, 285), rng.uniform(0, .13), rng.uniform(1.7, 5)) for _ in range(43)]
    for i, frame in enumerate(frames):
        image = Image.new('RGBA', frame.size)
        if i < 2:
            held = opacity(base.resize((304, 245), Image.Resampling.LANCZOS), 1 - i*.65)
            image.alpha_composite(held, (36, 14))
        image = Image.alpha_composite(image, opacity(frame, min(1, (i+1)*.58, (9-i)/3)))
        debris = Image.new('RGBA', frame.size)
        draw = ImageDraw.Draw(debris)
        for angle, radius, speed, lift, delay, size in chips:
            t = i*.08 - delay
            height = lift*t - 450*t*t
            if t <= 0 or height <= 0:
                continue
            x = 188 + (radius + speed*t)*cos(angle)
            y = 199 + (radius*.35 + speed*t*.34)*sin(angle) - height
            a = round(219*max(0, 1-t/.62))
            skew = sin(angle + 17*t)*size
            draw.polygon([(x-skew, y-size*2), (x+size, y+size*.15), (x+skew, y+size),
                          (x-size*.6, y+size*.18)], fill=(122, 184, 236, a))
            draw.line((x-skew, y-size*2, x+skew, y+size), fill=(216, 244, 255, a), width=1)
        yield Image.alpha_composite(image, debris)


def main():
    glassbind = Image.open(SOURCE / 'glassbind.png').convert('RGBA')
    charge = Image.open(SOURCE / 'winterglass-charge.png').convert('RGBA')
    winterglass = Image.open(SOURCE / 'winterglass-field.png').convert('RGBA')
    write('s2-main', frames(glassbind, [(63, 354, 258), (401, 644, 520)],
                            (256, 224), (128, 160), (.77, .73)))
    write('s2-bind', frames(glassbind, [(757, 945, 873), (1074, 1221, 1161)],
                            (96, 82), (48, 61), (.41, .42)))
    write('ult-charge', frames(charge, [(88, 329, 276), (369, 656, 582)],
                               (166, 214), (83, 174), (.56, .66)))

    formation = frames(winterglass, [(0, 230, 166), (232, 506, 435)],
                       FIELD_SIZE, FIELD_PIVOT, (.78, .84))
    held = formation[6]
    write('ult-main', [*formation[:7], held])
    write('ult-field', list(field_loop(held)))
    breaking = frames(winterglass, [(505, 748, 673), (760, 1027, 945)],
                      (376, 268), (188, 199), (.97, .87))
    write('ult-shatter', list(shattering(held, breaking)))

    remains = frames(winterglass, [(760, 1027, 945)], FIELD_SIZE, FIELD_PIVOT, (.78, .73))
    write('ult-residual', [opacity(remain, alpha) for remain, alpha in
                           zip(remains, (.12, .25, .18, .10))])


if __name__ == '__main__':
    main()
