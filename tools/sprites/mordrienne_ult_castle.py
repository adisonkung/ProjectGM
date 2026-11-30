"""Bake the Emerald House of Ashes opening, serpent loop, and ending strips."""
from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

SOURCE = Path(__file__).resolve().parents[2] / 'assets/generated/mordrienne-ult'
SIZE = 260, 338
PIVOT = 130, 212
PERIOD_FRAMES = 24


def cut(sheet, limits):
    image = sheet.crop(limits)
    alpha = image.getchannel('A').point(lambda value: max(0, round((value - 8) * 255 / 247)))
    image.putalpha(alpha)
    return image.crop(alpha.getbbox())


def fade(image, amount):
    result = image.copy()
    result.putalpha(image.getchannel('A').point(lambda value: round(value * amount)))
    return result


def fit_at_pivot(dst, image, width, height, opacity):
    resized = image.resize((width, height), Image.Resampling.LANCZOS)
    dst.alpha_composite(fade(resized, opacity), (PIVOT[0] - width // 2, PIVOT[1] + 10 - height))


def serpent_position(phase, u):
    """The tail follows a helix from the base to the upper keep."""
    angle = 2*pi*(phase - 1.46*(1-u))
    radius = 115 - 44*u
    return (PIVOT[0] + radius*cos(angle),
            PIVOT[1] - 7 - 92*u + (17 + 5*u)*sin(angle), sin(angle))


def draw_serpent(phase, head, scales):
    sample_count = 380
    layers = [np.zeros((SIZE[1], SIZE[0], 4), dtype=np.uint8) for _ in range(2)]
    tex_h, tex_w = scales.shape[:2]
    yy, xx = np.ogrid[:SIZE[1], :SIZE[0]]
    nearest = [np.full((SIZE[1], SIZE[0]), np.inf) for _ in layers]
    distance = 0
    x, y, _ = serpent_position(phase, 0)
    for index in range(1, sample_count + 1):
        u = index / sample_count
        px, py, depth = serpent_position(phase, u)
        dx, dy = px - x, py - y
        length = hypot(dx, dy)
        distance += length
        x, y = px, py
        radius = 1.2 + 8.4*sin(u*pi*.62)**.88
        pad = int(radius) + 2
        left, top = max(0, int(x) - pad), max(0, int(y) - pad)
        right, bottom = min(SIZE[0], int(x) + pad), min(SIZE[1], int(y) + pad)
        rx, ry = xx[:, left:right] - x, yy[top:bottom, :] - y
        signed = (-dy*rx + dx*ry) / max(length, .01)
        squared = rx**2 + ry**2
        layer_index = int(depth >= 0)
        ranking = nearest[layer_index][top:bottom, left:right]
        mask = (squared < ranking) & (squared <= radius**2)
        ranking[mask] = squared[mask]
        v = np.clip(np.rint((.5 + signed[mask] / (2*radius))*(tex_h-1)), 0, tex_h-1).astype(int)
        phase_x = int(distance * 3.5) % (2 * tex_w - 2)
        tex_x = min(phase_x, 2*tex_w - 2 - phase_x)
        pixels = scales[v, tex_x].copy()
        pixels[:, 3] = np.rint(pixels[:, 3] * np.clip(radius - np.sqrt(squared[mask]), 0, 1)).astype(np.uint8)
        layers[layer_index][top:bottom, left:right][mask] = pixels

    layers = [Image.fromarray(array) for array in layers]
    x, y, depth = serpent_position(phase, 1)
    before_x, before_y, _ = serpent_position(phase, .99)
    angle = degrees(atan2(y - before_y, x - before_x))
    facing_left = abs(angle) > 90
    if facing_left:
        angle = (angle + 360) % 360 - 180
    face = head.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if facing_left else head
    face = face.rotate(-angle*.67, resample=Image.Resampling.BICUBIC, expand=True)
    layers[int(depth >= 0)].alpha_composite(face, (round(x - face.width*.5), round(y - face.height*.5)))
    return layers


def ground_light(layer, flash, level, phase=0):
    # Low emerald wards trace the same footprint under all three phases.
    draw = ImageDraw.Draw(layer)
    for ring in range(2):
        radius = 117 + ring*7
        box = (130-radius, 212-15-ring*3, 130+radius, 212+15+ring*3)
        for segment in range(4):
            start = round(phase*360 + 90*segment + ring*11)
            draw.arc(box, start, start+68, fill=(69, 249, 134, round(level*(89-ring*40))), width=1)
    if level > .03:
        layer.alpha_composite(fade(flash, level*.7), (112, 194))


def write_strip(out, part, frames):
    width, height = SIZE
    strip = Image.new('RGBA', (width*len(frames), height))
    for index, image in enumerate(frames):
        strip.alpha_composite(image, (index*width, 0))
    strip.save(out / f'fx-mordrienne-ult-{part}.png', optimize=True)


def bake(out):
    castle_sheet = Image.open(SOURCE / 'castle.png').convert('RGBA')
    serpent_sheet = Image.open(SOURCE / 'serpent.png').convert('RGBA')
    cw, ch = castle_sheet.size
    sw, sh = serpent_sheet.size
    castle = ImageEnhance.Brightness(cut(castle_sheet, (132, 0, cw-132, ch))).enhance(1.19)
    head = cut(serpent_sheet, (0, 0, sw//3, sh)).resize((42, 29), Image.Resampling.LANCZOS)
    head = ImageEnhance.Brightness(head).enhance(1.34)
    scale_tile = cut(serpent_sheet, (sw//3, 0, sw*2//3, sh))
    scale_tile = ImageEnhance.Brightness(scale_tile).enhance(1.46)
    scales = np.asarray(scale_tile.resize((228, 64), Image.Resampling.LANCZOS))
    flash = cut(serpent_sheet, (sw*2//3, 0, sw, sh)).resize((36, 40), Image.Resampling.LANCZOS)

    base = Image.new('RGBA', SIZE)
    fit_at_pivot(base, castle, 244, 196, 1)
    loop = []
    for i in range(PERIOD_FRAMES):
        phase = i/PERIOD_FRAMES
        rear, front = draw_serpent(phase, head, scales)
        frame = Image.alpha_composite(rear, base)
        frame = Image.alpha_composite(frame, front)
        ground_light(frame, flash, .29 + .18*(.5 + .5*sin(phase*2*pi)), phase)
        loop.append(frame)

    opening = []
    for i, height in enumerate((4, 15, 43, 94, 156, 196, 196, 196, 196, 196)):
        frame = Image.new('RGBA', SIZE)
        if i >= 2:
            fit_at_pivot(frame, castle, 244, height, min(1, .42 + i*.13))
        ground_light(frame, flash, (.30, .63, .66, .67, .87, 1, .77, .55, .38, .27)[i])
        opening.append(frame)

    ending = [fade(loop[-1], level) for level in (.93, .81, .69, .55, .41, .29, .17, .07)]
    write_strip(out, 'burst', opening)
    write_strip(out, 'field', loop)
    write_strip(out, 'field-end', ending)
    return {'w': SIZE[0], 'h': SIZE[1], 'pivot': [PIVOT[0]/SIZE[0], PIVOT[1]/SIZE[1]],
            'scale': 0.914286, 'frames': {'burst': len(opening), 'field': len(loop), 'end': len(ending)}}


if __name__ == '__main__':
    bake(Path(__file__).resolve().parents[2] / 'public/sprites')
