"""Bake the two guardians as independent VFX strips. Run npm run sprites:optimize afterwards."""
import math
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'assets/generated/bastion-vfx'
SPRITES = ROOT / 'public/sprites'
TAU = math.tau


@dataclass(frozen=True)
class Guardian:
    beast: Image.Image
    shield: Image.Image
    plume: Image.Image
    flake: Image.Image
    light: tuple[int, int, int]


def tile(sheet, bounds, width):
    part = sheet.crop(bounds)
    part = part.crop(part.getchannel('A').point(lambda a: 255 if a > 24 else 0).getbbox())
    return part.resize((width, round(width * part.height / part.width)), Image.Resampling.LANCZOS)


def read_art():
    beasts = Image.open(ART / 'guardians.png').convert('RGBA')
    details = Image.open(ART / 'accents.png').convert('RGBA')
    return [
        Guardian(tile(beasts, (x, 0, x + 627, 580), 400),
                 tile(beasts, (x, 580, x + 627, 1254), 180),
                 tile(details, (u, 512, u + 768, 1024), 200),
                 tile(details, (u, 0, u + 768, 512), 48), light)
        for x, u, light in [(0, 0, (42, 143, 255)), (627, 768, (255, 62, 29))]
    ]


def smooth(value):
    v = max(0, min(1, value))
    return v * v * (3 - 2 * v)


def envelope(t, rise, fade_start):
    return smooth(t / rise) * smooth((1 - t) / (1 - fade_start))


def stamp(frame, art, x, y, width, opacity=1, angle=0, flip=False, height=None):
    if opacity < .008 or width < 1:
        return
    h = height or width * art.height / art.width
    sprite = art.resize((round(width), max(1, round(h))), Image.Resampling.BICUBIC)
    if flip:
        sprite = ImageOps.mirror(sprite)
    if angle:
        sprite = sprite.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    if opacity < 1:
        sprite.putalpha(sprite.getchannel('A').point(lambda a: round(a * opacity)))
    frame.alpha_composite(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)))


@lru_cache(None)
def bloom(color):
    y, x = np.mgrid[-64:65, -64:65] / 64
    distance = np.sqrt(x*x + y*y)
    alpha = np.clip(1 - distance, 0, 1) ** 2
    light = Image.new('RGBA', (129, 129), color)
    light.putalpha(Image.fromarray(np.uint8(255 * alpha)))
    return light


def flash(frame, x, y, radius, color, alpha):
    stamp(frame, bloom(color), x, y, radius * 2, alpha)
    stamp(frame, bloom((255, 255, 255)), x, y, radius * .77, alpha)


def flecks(frame, g, t, x, y, rx, height, size, amount, count, seed=19):
    """Each feather or leaf has its own rise, tumble, and depth. Cycle exactly at loop joins."""
    rng = random.Random(seed)
    for i in range(count):
        age = (t + rng.random()) % 1
        depth = rng.uniform(.66, 1)
        sway = math.sin(TAU * age + rng.random() * TAU)
        px = x + rx * (depth + .115 * sway) * (1 if i % 2 else -1)
        py = y - height * age + rng.uniform(-7, 7)
        a = amount * math.sin(math.pi * age) ** .8
        if i % 3 == 1:
            stamp(frame, g.flake, px, py, size * depth, a, sway * 60 + age * 150, i % 2 == 0)
        else:
            flash(frame, px, py, size * rng.uniform(.20, .5), g.light, a)


def guard(frame, g, t, x, y, width):
    a = envelope(t, .25, .52)
    spread = smooth(t / .33)
    # The crest locks into place, then its edges break into drifting feathers or maple leaves.
    cy = y + 18 * (1 - spread) - 9 * smooth((t - .48) / .52)
    flash(frame, x, cy, width * .85, g.light, a)
    stamp(frame, g.shield, x, cy, width * (.43 + .63 * spread - .07 * smooth((t - .33) / .16)), a)
    flash(frame, x, cy - width * .06, width * .47, g.light, envelope(t, .22, .24))
    flecks(frame, g, t, x, y + width * .49, width * .56, width, width * .25, a, 16)


def taunt(frame, g, t):
    flecks(frame, g, t, 64, 117, 53, 107, 21, envelope(t, .13, .52), 21)


def aura(frame, g, t, x, y, radius, height, strength):
    # Low pools of light and independently breathing plumes leave the body readable.
    phase = TAU * t
    stamp(frame, bloom(g.light), x, y, 2.2 * radius, strength, height=radius * .79)
    for side in [-1, 1]:
        beat = math.sin(phase + side)
        stamp(frame, g.plume, x + side * radius * (.60 + .04 * beat), y - radius * .17,
              radius * (.93 + .1 * beat), strength, 12 * side, side < 0)
    flecks(frame, g, t, x, y, radius * .83, height, radius * .34, strength, 22)


def surge(frame, g, t, dragon):
    # Staggered banks roll out from contact. No outlines or geometric shock rings.
    x, y = 240, 163
    flash(frame, x, y - 15, 148, g.light, envelope(t, .05, .12))
    for side in [-1, 1]:
        for i in range(3):
            age = (t - .08 * i) / .83
            a = envelope(age, .14, .44)
            if not a:
                continue
            reach = 1 - (1 - age) ** 3
            px = x + side * (20 + (138 - 32 * i) * reach)
            py = y + 15 * i - (34 + (28 if dragon else 7)) * math.sin(age * math.pi)
            tilt = 22 * math.sin(age * math.pi) if dragon else 8 * (1 - age)
            stamp(frame, g.plume, px, py, 82 + 77 * reach, a, tilt * side, side < 0)
    rng = random.Random(51)
    for i in range(44):
        age = (t - rng.random() * .19) / .81
        a = envelope(age, .1, .58)
        speed = rng.uniform(85, 211)
        px = x + (1 if i % 2 else -1) * speed * (1 - (1 - age) ** 2)
        py = y - math.sin(age * math.pi) * rng.uniform(28, 139) + age * 21
        if i % 3 == 0:
            stamp(frame, g.flake, px, py, rng.uniform(19, 43), a, 280 * age + i * 42, i % 2 == 0)
        else:
            flash(frame, px, py, rng.uniform(6, 17), g.light, a)


@lru_cache(None)
def mist(size):
    # A fixed multi-scale noise field lets irregular wisps peel off without frame flicker.
    fog = np.zeros(size[::-1], dtype=float)
    rng = np.random.default_rng(25)
    for step in [6, 13, 29, 52]:
        layer = Image.fromarray(rng.integers(0, 256, (step, step), dtype=np.uint8))
        fog += np.asarray(layer.resize(size, Image.Resampling.BICUBIC)) / 1020
    return fog


def manifest(art, enter, leave, dragon):
    if enter == 1 and not leave:
        return art
    y, x = np.mgrid[:art.height, :art.width]
    x, y = x / art.width, y / art.height
    spread = .56 * (1 - y) + .44 * abs(2*x - 1)
    if dragon:
        spread = .6 * (1 - y) + .4 * x
    fog = mist(art.size)
    visibility = np.clip(7 * (1.42 * enter - .65 * spread - .57 * fog), 0, 1)
    visibility *= np.clip(7 * (.18 + .62 * fog + .38 * (1 - y) - 1.24 * leave), 0, 1)
    result = art.copy()
    result.putalpha(ImageChops.multiply(art.getchannel('A'), Image.fromarray(np.uint8(255 * visibility))))
    return result


def lion(frame, g, t):
    # Charge at 0.30 s, fully open on the 0.80 s stance event, then shed feathers.
    open_wings = smooth(t / .44)
    roar = envelope((t - .38) / .4, .22, .44)
    dissolve = smooth((t - .66) / .34)
    a = envelope(t, .23, .69)
    y = 176 - 54 * open_wings + 8 * roar - 18 * dissolve
    width = 210 + 117 * open_wings + 22 * roar
    height = 161 + 66 * open_wings + 8 * roar
    flash(frame, 180, y, 177, g.light, a)
    plate = manifest(g.beast, smooth(t / .42), dissolve, False)
    stamp(frame, plate, 180, y, width, a, height=height)
    for side in [-1, 1]:
        flash(frame, 180 + side * width * .062, y - height * .071, 28, (76, 226, 255), .8 * roar)
        for i in range(2):
            age = (t * 2 + i * .5) % 1
            stamp(frame, g.plume, 180 + side * (47 + age * 58), 226 - 45 * age, 134,
                  a * math.sin(math.pi * age), side * age * 28, side < 0)
    flecks(frame, g, t, 180, 237, 139, 215, 33, envelope(t, .19, .78), 30)


@lru_cache(None)
def jade():
    # Reuse the shield's carved pearl so the gathered charge and the dragon share a focal point.
    gem = Image.open(ART / 'guardians.png').crop((907, 856, 969, 918))
    y, x = np.mgrid[-31:31, -31:31]
    gem.putalpha(Image.fromarray(np.uint8(255 * np.clip((31 - np.hypot(x, y)) / 3, 0, 1))))
    return gem


def pearl(frame, x, y, r, a):
    flash(frame, x, y, 4.1 * r, (0, 238, 215), a)
    stamp(frame, jade(), x, y, 1.62 * r, a)
    flash(frame, x - .17 * r, y - .21 * r, .68 * r, (223, 255, 245), a)


def gather(frame, g, t):
    # A pearl lifts on two banks of clouds and is driven into the ground with the shield.
    a = envelope(t, .16, .82)
    lift = smooth(t / .54) * (1 - smooth((t - .85) / .15))
    y = 155 - 104 * lift
    for i in range(6):
        age = (t * 1.4 + i / 6) % 1
        angle = TAU * (age * .65 + i * .5)
        x = 144 + math.cos(angle) * (92 - age * 60)
        py = 169 - age * (164 - y) + 12 * math.sin(angle)
        stamp(frame, g.plume, x, py, 108 - age * 36, a * math.sin(math.pi * age), angle * 6, i % 2 == 0)
    flecks(frame, g, t, 144, 188, 98, 165, 28, a, 30)
    pearl(frame, 144, y, 14 + 12 * lift, a)


def dragon_spirit(frame, g, t):
    # The coil springs up from the left and the head dives back toward the pearl.
    coil = smooth(t / .205)
    dive = smooth((t - .23) / .4)
    dissolve = smooth((t - .6) / .4)
    a = envelope(t, .125, .68)
    x = 156 + 40 * coil - 9 * dive
    y = 219 - 84 * coil + 15 * dive - 25 * dissolve
    flash(frame, x, y, 192, g.light, a)
    art = manifest(g.beast, smooth(t / .205), dissolve, True)
    stamp(frame, art, x, y, 232 + 113 * coil + 9 * dive, a,
          -19 * (1 - coil) - 4 * dive, height=164 + 90 * coil)
    for side in [-1, 1]:
        stamp(frame, g.plume, 192 + side * (65 + 40 * dive), 250 - 24 * dive, 150, a, side * dive * 16, side < 0)
    pearl(frame, x + 25 - 24 * dive, y - 10 - 9 * dive, 13 + 6 * math.sin(math.pi * t), a)
    flecks(frame, g, t, 192, 272, 154, 245, 34, envelope(t, .12, .82), 35)


def clouds(frame, g, t, front):
    # Two depth passes for the same orbit. Crossfade at both sides of the caster.
    for i in range(6):
        angle = TAU * (t + i / 6)
        depth = math.sin(angle)
        mix = smooth(.5 + depth * 2)
        px = 152 + math.cos(angle) * 99
        py = 131 + 29 * depth + 4 * math.sin(3 * angle)
        stamp(frame, g.plume, px, py, 88, .81 * (mix if front else 1 - mix),
              9 * math.cos(angle), i % 2 == 0)
    if not front:
        flecks(frame, g, t, 152, 149, 113, 120, 26, .94, 28)


def bake(key, size, frames, draw, guardian, *args):
    width, height = size
    strip = Image.new('RGBA', (width * frames, height))
    for index in range(frames):
        frame = Image.new('RGBA', size)
        draw(frame, guardian, index / frames, *args)
        strip.paste(frame, (width * index, 0))
    path = SPRITES / f'fx-{key}.png'
    if not path.exists() or ImageChops.difference(Image.open(path), strip).getbbox(alpha_only=False):
        strip.save(path)


def main():
    blue, red = read_art()
    bake('garrick-s1-brace', (184, 176), 24, guard, blue, 92, 78, 127)
    bake('garrick-s1-guard', (176, 156), 24, aura, blue, 88, 128, 74, 113, .96)
    bake('garrick-ult-lion', (360, 280), 36, lion, blue)
    bake('garrick-ult-wave', (480, 232), 27, surge, blue, False)
    bake('garrick-ult-seal', (236, 186), 24, aura, blue, 118, 152, 101, 136, .94)
    bake('garrick-ult-ward', (128, 140), 24, aura, blue, 64, 113, 50, 95, .70)
    bake('yuezheng-s1-wall', (144, 144), 24, guard, red, 72, 72, 103)
    bake('yuezheng-s1-pulse', (128, 128), 20, taunt, red)
    bake('yuezheng-s1-guard', (176, 156), 24, aura, red, 88, 128, 73, 108, .95)
    bake('yuezheng-ult-gather', (288, 220), 35, gather, red)
    bake('yuezheng-ult-dragon', (384, 310), 36, dragon_spirit, red)
    bake('yuezheng-ult-wave', (480, 232), 27, surge, red, True)
    bake('yuezheng-ult-seal-back', (304, 184), 24, clouds, red, False)
    bake('yuezheng-ult-seal-front', (304, 184), 24, clouds, red, True)
    bake('yuezheng-ult-ward', (128, 128), 24, guard, red, 64, 63, 85)


if __name__ == '__main__':
    main()
