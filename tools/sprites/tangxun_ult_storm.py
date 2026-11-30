"""Bake Tang Xun's wind and independently animated rear/front knife strips."""
from math import atan2, cos, degrees, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/generated/tangxun-ult'
SIZE = 248, 244
PIVOT = 124, 203
KNIFE_FRAMES = 60
WIND_FRAMES = KNIFE_FRAMES // 2


def smooth(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)


def opacity(image, amount):
    result = image.copy()
    result.putalpha(image.getchannel('A').point(lambda value: round(value*amount)))
    return result


def wind_keyframes():
    sheet = Image.open(SOURCE / 'wind.png').convert('RGBA')
    for i in range(8):
        row, col = divmod(i, 4)
        top, bottom, ground = ((0, 428, 395), (441, sheet.height, 833))[row]
        left, right = round(col*sheet.width/4), round((col+1)*sheet.width/4)
        tile = sheet.crop((left, top, right, bottom))
        alpha = np.array(tile.getchannel('A'), dtype=np.float32)
        yy, xx = np.indices(alpha.shape)
        edge = np.minimum.reduce((xx, yy, tile.width-1-xx, tile.height-1-yy))
        # Keep the ribbons and trim the thin matte in the open eye and gutters.
        alpha *= np.clip(edge/9, 0, 1)*np.clip((alpha-12)/52, 0, 1)
        tile.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        tile = ImageEnhance.Color(tile).enhance(1.30)
        tile = tile.resize((229, round(tile.height*.49)), Image.Resampling.LANCZOS)
        result = Image.new('RGBA', SIZE)
        result.alpha_composite(tile, (PIVOT[0]-tile.width//2, PIVOT[1]-round((ground-top)*.49)))
        yield result


def wind_frames():
    keys = list(wind_keyframes())
    # The storm appears after the first surround dive. Its ribs split before the finisher.
    times = [0, .10, .20, .34, .50, .83, .91, 1.]
    for i in range(WIND_FRAMES):
        p = i/(WIND_FRAMES-1)
        j = next((j for j in range(7) if p <= times[j+1]), 6)
        weight = smooth((p-times[j])/(times[j+1]-times[j]))
        # Premultiplied blending keeps transparent brush edges from darkening.
        wind = Image.blend(keys[j].convert('RGBa'), keys[j+1].convert('RGBa'), weight).convert('RGBA')
        alpha = (.38 + .51*smooth(p/.18))*(1-.96*smooth((p-.81)/.19))
        yield opacity(wind, alpha)


def blade_texture():
    blade = Image.open(SOURCE / 'knife.png').convert('RGBA')
    alpha = blade.getchannel('A').point(lambda value: max(0, round((value-7)*255/248)))
    blade.putalpha(alpha)
    return blade.crop(alpha.getbbox())


def knife_frames():
    blade = blade_texture()
    for frame in range(KNIFE_FRAMES):
        p = frame/(KNIFE_FRAMES-1)
        pieces = [Image.new('RGBA', SIZE) for _ in range(2)]
        speed = 2*pi*(.62*p + 1.14*p*p)
        flare = smooth((p-.83)/.17)
        gather = smooth((p-.64)/.19)*(1-flare)
        lift = smooth(p/.23)
        for number in range(13):
            band, slot = divmod(number, 5)
            phase = speed + slot*2*pi/5 + band*1.38
            depth = sin(phase)
            radius = (67+13*band)*(1-.57*gather) + flare*(29+5*band)
            y_scale = .28 + band*.022
            x = PIVOT[0] + radius*cos(phase)
            y = PIVOT[1] - (30+43*band)*(.35+.65*lift) + radius*y_scale*depth
            y -= 24*flare*band
            dx, dy = -sin(phase), y_scale*cos(phase)
            angle = degrees(atan2(dy, dx))
            if gather > .17:
                # Bank the tip into the target while the circle collapses.
                inward = degrees(atan2(PIVOT[1]-67-y, PIVOT[0]-x))
                change = (inward-angle+180) % 360 - 180
                angle += change*gather
            gain = (.66 + .34*smooth((p-number*.007)/.11))*(1-smooth((p-.84-number*.003)/.15))
            gain *= .85 + .15*depth
            width = round(36 + 9*depth + 2*band)
            sprite = blade.resize((width, max(5, round(width*.16))), Image.Resampling.LANCZOS)
            sprite = opacity(sprite.rotate(-angle, Image.Resampling.BICUBIC, expand=True), gain)
            layer = pieces[int(depth >= 0)]
            trail = ImageDraw.Draw(layer)
            trail.line((x-dx*18, y-dy*18, x, y), fill=(119, 238, 184, round(85*gain)), width=1)
            layer.alpha_composite(sprite, (round(x-sprite.width/2), round(y-sprite.height/2)))
        yield pieces


def render_layers():
    knives = list(knife_frames())
    return {'main': list(wind_frames()),
            'blades-rear': [pair[0] for pair in knives],
            'blades-front': [pair[1] for pair in knives]}


def bake(out, layers=None):
    width, height = SIZE
    result = {}
    for name, frames in (render_layers() if layers is None else layers).items():
        strip = Image.new('RGBA', (width*len(frames), height))
        for index, image in enumerate(frames):
            strip.alpha_composite(image, (index*width, 0))
        strip.save(out / f'fx-tangxun-ult-{name}.png', optimize=True)
        result[name] = {'frames': len(frames), 'w': width, 'h': height,
                        'frameMs': 1000/(30 if name == 'main' else 60),
                        'pivot': [PIVOT[0]/width, PIVOT[1]/height],
                        'dy': 24.75, 'delayMs': 500}
    return result


if __name__ == '__main__':
    bake(ROOT / 'public/sprites')
