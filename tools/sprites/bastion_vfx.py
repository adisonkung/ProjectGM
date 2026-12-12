"""Bake Garrick and Yue Zheng's guard/Ultimate FX plates and alpha strips.
Run at the repo root with Pillow, then run npm run sprites:optimize.
"""
import math
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/generated/bastion-vfx/landmarks.png'
SPRITES = ROOT / 'public/sprites'
TAU = math.tau


@dataclass(frozen=True)
class Palette:
    shadow: tuple[int, int, int]
    rim: tuple[int, int, int]
    light: tuple[int, int, int]


LION = Palette((92, 46, 16), (239, 158, 50), (255, 236, 171))
MOUNTAIN = Palette((33, 75, 64), (203, 174, 78), (239, 250, 190))


def clamp(value):
    return max(0, min(1, value))


def smooth(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def envelope(t, rise, fade_start):
    return smooth(t / rise) * (1 - smooth((t - fade_start) / (1 - fade_start)))


def rgba(rgb, opacity):
    return (*rgb, round(255 * clamp(opacity)))


def canvas(size):
    return Image.new('RGBA', size)


def fade(image, opacity):
    result = image.copy()
    result.putalpha(result.getchannel('A').point(lambda alpha: round(alpha * clamp(opacity))))
    return result


def composite_glow(frame, shapes, blur=3):
    frame.alpha_composite(shapes.filter(ImageFilter.GaussianBlur(blur)))
    frame.alpha_composite(shapes)


def ellipse(draw, center, rx, ry, **style):
    x, y = center
    draw.ellipse((x - rx, y - ry, x + rx, y + ry), **style)


def ring(draw, center, rx, ry, phase, palette, opacity, glyphs=True):
    x, y = center
    if glyphs:
        ellipse(draw, center, rx, ry, fill=rgba(palette.shadow, .18 * opacity))
    ellipse(draw, center, rx, ry, outline=rgba(palette.shadow, opacity), width=5)
    ellipse(draw, center, rx - 1, ry - 1, outline=rgba(palette.rim, opacity), width=2)
    if not glyphs:
        return
    ellipse(draw, center, rx * .8, ry * .79, outline=rgba(palette.light, opacity * .68))
    bounds = (x - rx * .97, y - ry * .97, x + rx * .97, y + ry * .97)
    angle = math.degrees(phase)
    for offset in (0, 180):
        draw.arc(bounds, angle + offset, angle + offset + 38, fill=rgba(palette.light, opacity * .92), width=2)
    for index in range(12):
        angle = phase + TAU * index / 12
        px, py = x + math.cos(angle) * rx * .9, y + math.sin(angle) * ry * .88
        size = 4 if index % 3 == 0 else 2
        draw.polygon([(px - size, py), (px, py - size / 2), (px + size, py), (px, py + size / 2)],
                     fill=rgba(palette.light, opacity))


def motes(draw, center, phase, rx, height, palette, opacity, count=22):
    rng = random.Random(12)
    x, y = center
    for _ in range(count):
        life = (phase / TAU + rng.random()) % 1
        angle = phase + rng.uniform(0, TAU)
        radius = rx * rng.uniform(.65, 1.12) * (1 - life * .32)
        px = x + math.cos(angle) * radius
        py = y + math.sin(angle) * radius * .24 - life * height
        size = rng.uniform(1.25, 3.5)
        a = opacity * math.sin(math.pi * life)
        draw.polygon([(px, py - 2 * size), (px + size, py), (px, py + size), (px - size, py)],
                     fill=rgba(palette.rim, .72 * a))
        draw.line((px, py - size, px, py), fill=rgba(palette.light, a), width=1)


def shock(draw, center, progress, radius, palette, opacity):
    expansion = smooth(progress)
    for offset in (0, 11):
        r = 16 + (radius - offset) * expansion
        ring(draw, center, r, r * .24, 0, palette, opacity * (1 - progress) ** 1.4, glyphs=False)
    rng = random.Random(71)
    x, y = center
    for _ in range(30):
        angle = rng.uniform(0, TAU)
        reach = radius * expansion * rng.uniform(.45, 1)
        px = x + math.cos(angle) * reach
        py = y + math.sin(angle) * reach * .24 - math.sin(math.pi * progress) * rng.uniform(10, 70)
        size = rng.uniform(1, 4) * (1 - progress)
        draw.polygon([(px - size, py), (px, py - size * 2), (px + size, py), (px + 1, py + size)],
                     fill=rgba(palette.light, opacity * (1 - progress)))


def forge_strip(key, size, frames, draw_frame):
    width, height = size
    strip = canvas((width * frames, height))
    for index in range(frames):
        frame = canvas(size)
        draw_frame(frame, index / frames)
        strip.alpha_composite(frame, (width * index, 0))
    strip.save(SPRITES / f'fx-{key}.png', optimize=True)


def plate_halves():
    image = Image.open(SOURCE).convert('RGBA')
    halves = []
    for left, right in [(0, image.width // 2), (image.width // 2, image.width)]:
        half = image.crop((left, 0, right, image.height))
        bounds = half.getchannel('A').point(lambda alpha: 255 if alpha > 20 else 0).getbbox()
        halves.append(half.crop(bounds))
    return halves


def place_landmark(frame, art, center, width, rise, opacity):
    if opacity <= 0 or rise <= 0:
        return
    scale = width / art.width
    plate = art.resize((round(width), max(1, round(art.height * scale))), Image.Resampling.LANCZOS)
    # Move the cropped crest up as the silhouette emerges, keeping the base on the floor.
    height = max(1, round(plate.height * rise))
    plate = fade(plate.crop((0, 0, plate.width, height)), opacity)
    x, y = center
    frame.alpha_composite(plate, (round(x - width / 2), round(y - height)))


def guard_cast(frame, t, palette, center, feet):
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    opacity = envelope(t, .22, .44)
    x, y = center
    width = 35 + 8 * smooth(t / .3)
    height = 48
    # The ward opens slightly across the pose, with a translucent face and two bright edges.
    points = [(x, y - height), (x + width, y - height * .64), (x + width * .84, y + height * .32),
              (x, y + height), (x - width * .84, y + height * .32), (x - width, y - height * .64)]
    draw.polygon(points, fill=rgba(palette.shadow, opacity * .26))
    draw.line(points + [points[0]], fill=rgba(palette.rim, opacity * .85), width=4, joint='curve')
    inner = [(x + (px - x) * .77, y + (py - y) * .77) for px, py in points]
    draw.line(inner + [inner[0]], fill=rgba(palette.light, opacity * .68), width=2, joint='curve')
    draw.line([(x - 17, y + 8), (x, y - 13), (x + 17, y + 8)], fill=rgba(palette.light, opacity), width=3)
    if feet:
        ring(draw, feet, 77, 21, t * TAU, palette, opacity * .6)
    motes(draw, (x, y + height), t * TAU, 55, 108, palette, opacity, count=14)
    composite_glow(frame, overlay)


def guard_loop(frame, t, palette, center, radius, height, opacity):
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    phase = t * TAU
    ring(draw, center, radius, radius * .29, phase, palette, opacity)
    motes(draw, center, phase, radius * .78, height, palette, opacity, count=15)
    x, y = center
    for groove in range(5):
        angle = phase + TAU * groove / 5
        life = (t + groove / 5) % 1
        px = x + math.cos(angle) * radius * (.83 - .18 * life)
        py = y + math.sin(angle) * radius * .22 - height * life
        a = math.sin(life * math.pi) ** 2 * opacity
        draw.line([(px - 7, py + 16), (px - 2, py + 7), (px, py)], fill=rgba(palette.rim, a), width=2)
        draw.line((px - 2, py + 6, px, py), fill=rgba(palette.light, a), width=1)
    composite_glow(frame, overlay, 2)


def garrick_gate(frame, t, art):
    center = (180, 234)
    palette = LION
    rise = smooth((t - .10) / .33)
    place_landmark(frame, art, center, 304, rise, envelope(t, .40, .59) * .95)
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    opacity = envelope(t, .14, .58)
    ring(draw, center, 148, 34, t * TAU, palette, opacity)
    motes(draw, center, t * TAU, 150, 178, palette, opacity)
    activation = .5 / 1.152
    if t >= activation:
        shock(draw, center, clamp((t - activation) / .53), 150, palette, 1)
    composite_glow(frame, overlay, 5)


def yue_charge(frame, t):
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    center = (144, 182)
    opacity = envelope(t, .15, .86)
    ring(draw, center, 119 * (.55 + .45 * smooth(t / .3)), 27, t * TAU, MOUNTAIN, opacity)
    # Two climbing ribbons share the spiral's phase, with a soft edge over the landscape.
    for side in (0, math.pi):
        points = []
        for i in range(45):
            k = i / 44
            angle = side + t * TAU * 1.6 + k * 4.8
            x = center[0] + math.cos(angle) * (103 - 56 * k)
            y = center[1] + math.sin(angle) * 20 * (1 - k) - k * 152
            points.append((x, y))
        for i, (start, end) in enumerate(zip(points, points[1:])):
            taper = math.sin(math.pi * (i + 1) / len(points)) ** .75
            draw.line([start, end], fill=rgba(MOUNTAIN.shadow, opacity * .81 * taper), width=max(1, round(9 * taper)))
            draw.line([start, end], fill=rgba(MOUNTAIN.light, opacity * .76 * taper), width=max(1, round(2 * taper)))
    motes(draw, center, 2 * t * TAU, 100, 149, MOUNTAIN, opacity)
    composite_glow(frame, overlay, 5)


def yue_mountain(frame, t, art):
    center = (192, 242)
    palette = MOUNTAIN
    place_landmark(frame, art, center, 326, smooth(t / .21), envelope(t, .19, .50) * .95)
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    shock(draw, center, clamp(t * 1.42), 169, palette, .94)
    x, y = center
    flare = envelope(t, .06, .16)
    draw.polygon([(x - 48, y), (x - 8, y - 21), (x, y - 144), (x + 9, y - 21), (x + 48, y), (x, y + 12)],
                 fill=rgba(palette.light, flare * .73))
    ring(draw, center, 145, 34, t * TAU, palette, envelope(t, .08, .45))
    motes(draw, center, t * TAU, 143, 156, palette, envelope(t, .1, .58))
    composite_glow(frame, overlay, 5)


def yue_field(frame, t, front):
    phase = t * TAU
    overlay = canvas(frame.size)
    draw = ImageDraw.Draw(overlay)
    center = (152, 138)
    if front:
        x, y = center
        draw.arc((x - 127, y - 30, x + 127, y + 30), 7, 173, fill=rgba(MOUNTAIN.rim, .66), width=3)
        for k in range(9):
            angle = phase + k * TAU / 9
            if math.sin(angle) > 0:
                px, py = x + math.cos(angle) * 126, y + math.sin(angle) * 30
                draw.line((px, py - 4, px, py), fill=rgba(MOUNTAIN.light, .75), width=2)
    else:
        ring(draw, center, 132, 31, phase, MOUNTAIN, .82)
        motes(draw, center, phase, 121, 96, MOUNTAIN, .78)
    composite_glow(frame, overlay, 2)


def main():
    gate, mountain = plate_halves()
    forge_strip('garrick-s1-brace', (184, 176), 24, lambda f, t: guard_cast(f, t, LION, (92, 83), (92, 145)))
    forge_strip('garrick-s1-guard', (176, 156), 24, lambda f, t: guard_loop(f, t, LION, (88, 128), 70, 104, .74))
    forge_strip('garrick-ult-gate', (360, 280), 36, lambda f, t: garrick_gate(f, t, gate))
    forge_strip('garrick-ult-seal', (236, 186), 24, lambda f, t: guard_loop(f, t, LION, (118, 152), 102, 134, .58))
    forge_strip('garrick-ult-ward', (128, 140), 24, lambda f, t: guard_loop(f, t, LION, (64, 113), 46, 93, .52))
    forge_strip('yuezheng-s1-wall', (144, 144), 24, lambda f, t: guard_cast(f, t, MOUNTAIN, (72, 72), None))

    def shield_flash(frame, t):
        overlay = canvas(frame.size)
        draw = ImageDraw.Draw(overlay)
        shock(draw, (64, 64), t, 57, MOUNTAIN, envelope(t, .10, .30))
        composite_glow(frame, overlay)

    forge_strip('yuezheng-s1-pulse', (128, 128), 20, shield_flash)
    forge_strip('yuezheng-s1-guard', (176, 156), 24, lambda f, t: guard_loop(f, t, MOUNTAIN, (88, 128), 70, 100, .73))
    forge_strip('yuezheng-ult-gather', (288, 220), 35, yue_charge)
    forge_strip('yuezheng-ult-mountain', (384, 300), 36, lambda f, t: yue_mountain(f, t, mountain))
    forge_strip('yuezheng-ult-seal-back', (304, 184), 24, lambda f, t: yue_field(f, t, False))
    forge_strip('yuezheng-ult-seal-front', (304, 184), 24, lambda f, t: yue_field(f, t, True))
    forge_strip('yuezheng-ult-ward', (128, 128), 24, lambda f, t: guard_cast(f, t, MOUNTAIN, (64, 59), None))


if __name__ == '__main__':
    main()
