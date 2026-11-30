"""Bake Tang Xun's wind and independently animated rear/front knife strips."""
from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/generated/tangxun-ult'
SIZE = 248, 244
PIVOT = 124, 203
KNIFE_FRAMES = 90
WIND_FRAMES = 30
IMPACT_SIZE = (280, 264)
IMPACT_PIVOT = (140, 225)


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
        alpha = (.38 + .51*smooth(p/.18))*(1-.87*smooth((p-.82)/.18))
        source_scale = 1 - .52*smooth((p-.45)/.55)
        w, h = round(SIZE[0]*source_scale), round(SIZE[1]*source_scale)
        tightened = Image.new('RGBA', SIZE)
        tightened.alpha_composite(
            wind.resize((w,h), Image.Resampling.LANCZOS),
            (round(PIVOT[0]*(1-source_scale)), round(PIVOT[1]*(1-source_scale))),
        )
        yield opacity(tightened, alpha)


def blade_texture():
    blade = Image.open(SOURCE / 'knife.png').convert('RGBA')
    alpha = blade.getchannel('A').point(lambda value: max(0, round((value-7)*255/248)))
    blade.putalpha(alpha)
    return blade.crop(alpha.getbbox())


def orbit(p, band, slot):
    # Advance the angle all the way to the finisher while lowering the helix.
    phase = 2*pi*(.88*p + 1.36*p*p + slot/5) + band*1.38
    depth = sin(phase)
    collapse = smooth((p-.17)/.83)
    radius = (89+7*band)*(1-collapse) + (5+band*2)*collapse
    altitude = (93+30*band)*(1-collapse) + (22+band*2)*collapse
    return (PIVOT[0]+radius*cos(phase), PIVOT[1]-altitude+radius*.32*depth, depth)


def knife_frames():
    blade = blade_texture()
    for frame in range(KNIFE_FRAMES):
        p = frame/(KNIFE_FRAMES-1)
        pieces = [Image.new('RGBA', SIZE) for _ in range(2)]
        for number in range(13):
            band, slot = divmod(number, 5)
            x, y, depth = orbit(p, band, slot)
            before_x, before_y, _ = orbit(p-.003, band, slot)
            dx, dy = x-before_x, y-before_y
            length = hypot(dx, dy)
            angle = degrees(atan2(dy, dx))
            gain = smooth((p-number*.0018)/.074)*(1-.58*smooth((p-.971)/.029))
            gain *= .85 + .15*depth
            width = round(34 + 8*depth + 2*band - 8*smooth((p-.70)/.30))
            sprite = blade.resize((width, max(5, round(width*.16))), Image.Resampling.LANCZOS)
            sprite = opacity(sprite.rotate(-angle, Image.Resampling.BICUBIC, expand=True), gain)
            layer = pieces[int(depth >= 0)]
            ImageDraw.Draw(layer).line((x-18*dx/length, y-18*dy/length, x, y),
                                       fill=(119, 238, 184, round(85*gain)), width=1)
            layer.alpha_composite(sprite, (round(x-sprite.width/2), round(y-sprite.height/2)))
        yield pieces


def impact_frames():
    sheet = Image.open(SOURCE / 'impact.png').convert('RGBA')
    for i in range(12):
        row, col = divmod(i, 4)
        top, bottom, ground = ((0, 360, 328), (372, 730, 688), (745, 1086, 1051))[row]
        left, right = round(col*sheet.width/4), round((col+1)*sheet.width/4)
        tile = sheet.crop((left, top, right, bottom))
        alpha = np.array(tile.getchannel('A'), dtype=np.float32)
        yy, xx = np.indices(alpha.shape)
        margin = np.minimum.reduce((xx, yy, tile.width-1-xx, tile.height-1-yy))
        alpha *= np.clip(margin/7, 0, 1)*np.clip((alpha-8)/30, 0, 1)
        tile.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        result = Image.new('RGBA', IMPACT_SIZE)
        tile = tile.resize((266, round(tile.height*.65)), Image.Resampling.LANCZOS)
        result.alpha_composite(tile, (IMPACT_PIVOT[0]-tile.width//2,
                                     IMPACT_PIVOT[1]-round((ground-top)*.65)))
        yield opacity(result, (1, 1, 1, 1, .97, .88, .77, .62, .48, .35, .23, .10)[i])


def render_layers():
    knives = list(knife_frames())
    return {'main': list(wind_frames()),
            'blades-rear': [pair[0] for pair in knives],
            'blades-front': [pair[1] for pair in knives],
            'impact': list(impact_frames())}


def bake(out, layers=None):
    result = {}
    for name, frames in (render_layers() if layers is None else layers).items():
        width, height = frames[0].size
        pivot = IMPACT_PIVOT if name == 'impact' else PIVOT
        strip = Image.new('RGBA', (width*len(frames), height))
        for index, image in enumerate(frames):
            strip.alpha_composite(image, (index*width, 0))
        strip.save(out / f'fx-tangxun-ult-{name}.png', optimize=True)
        result[name] = {'frames': len(frames), 'w': width, 'h': height,
                        'frameMs': 1000/(60 if name.startswith('blades-') else 30),
                        'pivot': [pivot[0]/width,pivot[1]/height], 'dy': 24.75}
        if name == 'main':
            result[name]['delayMs'] = 500
    return result


if __name__ == '__main__':
    bake(ROOT / 'public/sprites')
