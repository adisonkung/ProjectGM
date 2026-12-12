"""Paint Mo Ye and Lin Xue's separate spell tracks. Run npm run sprites:optimize after baking."""
from functools import lru_cache
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'assets/generated/orchid-lotus'
OUT = ROOT / 'public/sprites'
WINE = (242, 4, 77)
JADE = (5, 242, 219)
HONEY = (255, 199, 65)


def tile(sheet, box, width):
    part = sheet.crop(box)
    part = part.crop(part.getchannel('A').point(lambda a: 255 if a > 45 else 0).getbbox())
    return part.resize((width, round(width * part.height / part.width)), Image.Resampling.LANCZOS)


def read_plates():
    dark = Image.open(ART / 'orchid.png').convert('RGBA')
    spring = Image.open(ART / 'lotus.png').convert('RGBA')
    # The crane's beak shares a few columns with the upper tip of the outer lotus petal.
    flower = spring.crop((0, 0, 639, 610))
    flower.paste((0, 0, 0, 0), (598, 216, 639, 275))
    bird = spring.crop((597, 0, 1254, 610))
    bird.paste((0, 0, 0, 0), (0, 275, 50, 610))
    return (tile(dark, (0, 0, 624, 626), 300), tile(dark, (627, 0, 1254, 627), 270),
            tile(dark, (0, 648, 623, 1240), 210), tile(dark, (628, 638, 1254, 1240), 160),
            tile(flower, (0, 0, 639, 610), 280), tile(bird, (0, 0, 657, 610), 180),
            tile(spring, (0, 672, 781, 1190), 248), tile(spring, (791, 632, 1254, 1225), 88))


BUTTERFLY, CUT, INK, ORCHID, LOTUS, CRANE, WAVE, PETAL = read_plates()


def smooth(t):
    t = min(1, max(0, t))
    return t*t*(3 - 2*t)


def pulse(t, peak, hold):
    return smooth(t / peak) * smooth((1 - t) / (1 - hold))


def stamp(f, art, x, y, width, alpha=1, angle=0, flip=False, height=None):
    if alpha < .008 or width < 1:
        return
    h = height or art.height * width / art.width
    part = art.resize((round(width), max(1, round(h))), Image.Resampling.BICUBIC)
    if flip:
        part = ImageOps.mirror(part)
    if angle:
        part = part.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    if alpha < 1:
        part.putalpha(part.getchannel('A').point(lambda a: round(a * alpha)))
    f.alpha_composite(part, (round(x - part.width / 2), round(y - part.height / 2)))


@lru_cache(None)
def light(color):
    y, x = np.mgrid[-48:49, -48:49] / 48
    a = np.clip(1 - np.hypot(x, y), 0, 1) ** 2
    image = Image.new('RGBA', (97, 97), color)
    image.putalpha(Image.fromarray(np.uint8(255 * a)))
    return image


def flare(f, x, y, r, color, a):
    stamp(f, light(color), x, y, r * 2, a)
    stamp(f, light((255, 252, 238)), x, y, r * .85, a)


def drift(f, t, x, y, radius, height, amount, count, dark=False):
    """Phase offsets keep each sprite on a continuous rising path with invisible wrap."""
    rng = Random(182)
    for i in range(count):
        q = (t + rng.random()) % 1
        angle = tau * (q * .65 + rng.random())
        size = rng.uniform(8, 19) * radius / 90
        px = x + cos(angle) * radius * rng.uniform(.6, 1)
        py = y - q * height + sin(angle) * radius * .16
        a = amount * sin(pi * q)
        if i % 3 == 0:
            stamp(f, ORCHID if dark else PETAL, px, py, size, a, angle * 75,
                  height=size * (.62 + .52 * sin(angle)**2))
        else:
            flare(f, px, py, 4 + size * .38, WINE if dark else HONEY, a)


def scatter(f, t, x, y, rx, ry, count, seed, horizontal=False):
    """A ballistic spray. The final thrust sends most of the particles past the contact."""
    rng = Random(seed)
    for i in range(count):
        q = (t - .14 * rng.random()) / .86
        a = pulse(q, .09, .55)
        angle = rng.uniform(0, tau)
        reach = (1 - (1 - q)**3) * rng.uniform(.48, 1)
        vx = cos(angle) if not horizontal else .32 + .68 * cos(angle)
        px = x + vx * rx * reach
        py = y + sin(angle) * ry * reach + (.48*q*q - .28*q) * ry
        size = rng.uniform(7, 21) * min(1, rx / 66)
        if i % 6 == 1:
            flap = abs(cos(q * 10 + i))
            stamp(f, BUTTERFLY, px, py, size * (.5 + .88 * flap), a, angle * 28, height=size)
        elif i % 3 == 0:
            stamp(f, ORCHID, px, py, size, a, 260 * q + i * 31, height=size * .53)
        else:
            flare(f, px, py, size * .66, WINE, a)


def sweep(f, x, y, t, length, tilt, direction, alpha):
    # Swing the bright lip past the target, with the thick trailing ink on the outside.
    angle = tilt + direction * (44 - 77 * smooth(t / .78))
    w = length * (.51 + .49 * smooth(t / .36))
    stamp(f, CUT, x + direction * (t - .32) * length * .22, y, w,
          alpha, angle, direction > 0, w * .55)


def sever(f, t):
    # The second stroke crosses the first 250 ms after the initial thrust.
    for start, length, tilt, direction in [(0, 112, 44, 1), (.469, 132, -41, -1)]:
        q = (t - start) / .531
        if 0 < q < 1:
            sweep(f, 91, 91, q, length, tilt, direction, pulse(q, .16, .38))


def contact(f, t, second):
    x, y = f.width / 2, f.height / 2
    if second:
        stamp(f, ORCHID, x, y, 58 + 36 * smooth(t / .55), pulse(t, .19, .29) * .8, 45 * t)
    flare(f, x, y, x * .8, WINE, pulse(t, .11, .21))
    scatter(f, t, x, y, x - 8, y * .75, 26 if second else 15, 87 if second else 34)


def vanish(f, t, ultimate):
    # Three independent clouds and a flock leave the original cell. Reappearance has its own cue.
    for i in range(3):
        q = (t - i * .09) / .82
        a = pulse(q, .16, .34)
        px = 60 + (120 - 25*i) * smooth(q / .82)
        py = 72 + (i - 1) * 14 - 12 * q
        stamp(f, INK, px, py, 109 + 49 * smooth(q), .88 * a, i * 8 - 9, True)
    for i in range(7 if ultimate else 5):
        q = (t - i * .027) / .82
        a = pulse(q, .17, .59)
        px = 52 + (191 - i*16) * smooth(q / .94)
        py = 69 + 35 * sin(i * 4 + q * 3) * smooth(q / .44)
        size = 42 - i*4
        stamp(f, BUTTERFLY, px, py, size * (.35 + .64 * abs(cos(10*q+i))), a,
              -55 + i * 9, height=size)
    flare(f, 54, 68, 56, WINE, pulse(t, .1, .15))


def return_shadow(f, t):
    a = pulse(t, .22, .37)
    for side in [-1, 1]:
        stamp(f, INK, 92 + side * (13 + 21*t), 87 - 30*t, 94, .55*a, side * 54, side < 0)
    stamp(f, BUTTERFLY, 92, 68, 45 + 82 * smooth(t / .47), .79 * a, height=108)
    scatter(f, t, 92, 80, 80, 59, 27, 22)


def cross(f, t):
    for side in [-1, 1]:
        q = (t - (.08 if side > 0 else 0)) / .9
        if 0 < q < 1:
            sweep(f, 110, 105, q, 163, side * 49, side, pulse(q, .17, .28))
    flare(f, 110, 105, 75, WINE, pulse(t, .13, .18))
    scatter(f, t, 110, 105, 96, 80, 41, 31)


def spinning_cut(f, t, step):
    # A 90 ms lead-in from each STRIKE_START before contact.
    side = (1, -1, 1)[step]
    sweep(f, 127, 110, t, 167 + step * 14, (23, -40, 9)[step], side, pulse(t, .31, .43))
    flare(f, 127, 110, 64, WINE, pulse((t - .20) / .80, .14, .22))
    scatter(f, (t - .24) / .76, 127, 110, 107, 78, 26 + step * 4, 17 + step)


def wings(f, t):
    a = pulse(t, .34, .61)
    opening = smooth(t / .5)
    beat = smooth((t - .53) / .34)
    for side in [-1, 1]:
        stamp(f, INK, 158 + side * (41 + 33 * opening), 132 - 39 * opening, 157, a * .75, side * 28, side < 0)
    stamp(f, BUTTERFLY, 158, 128 - 20 * opening, 66 + 223 * opening - 128 * beat, a,
          height=124 + 83 * opening)
    drift(f, t, 158, 202, 132, 186, a, 37, True)
    flare(f, 158, 111, 76, WINE, pulse(t, .5, .55))


def execution(f, t):
    # A lateral thrust through the target. The shot and its fading debris use separate layers.
    advance = smooth(t / .29)
    a = pulse(t, .15, .35)
    for side in [-1, 1]:
        stamp(f, INK, 139 + advance*57, 99 + side*17, 276, .75*a, side*12, True, 78)
        stamp(f, CUT, 126 + advance*79, 100 + side*12, 160 + advance*126, a, side * (4 + 12*t), True, 59)
    flare(f, 138, 100, 93, WINE, pulse(t, .15, .24))
    scatter(f, t, 138, 100, 245, 77, 76, 36, True)


def remnants(f, t):
    a = pulse(t, .18, .33)
    stamp(f, ORCHID, 161, 105, 80 + 105 * smooth(t / .72), .72*a, 35*t)
    scatter(f, t, 161, 108, 144, 87, 53, 97)


def tide(f, t, x, y, radius, a):
    stamp(f, light(JADE), x, y, radius * 2, a, height=radius * .76)
    for side in [-1, 1]:
        phase = tau * t + side
        stamp(f, WAVE, x + side * radius * (.44 + .07 * sin(phase)),
              y - radius * (.11 + .04 * cos(phase)), radius, a, 5 * side, side > 0,
              radius * (.46 + .10 * sin(phase)))


def bloom(f, x, y, w, open_amount, alpha):
    # The inner cup rises first. The separate outer leaves fan out from a common base.
    for i in range(-3, 4):
        spread = smooth((open_amount - .07 * abs(i)) / .79)
        tilt = i * 21 * spread
        px = x + i * w * .119 * spread
        py = y - w * (.29 - .042 * abs(i) * spread)
        stamp(f, PETAL, px, py, w * .215, alpha, 27 - tilt, height=w * .48)
    stamp(f, LOTUS, x, y - w * .234, w * (.44 + .56 * open_amount), alpha, height=w * .55)
    flare(f, x, y - w * .30, w * .46, HONEY, alpha * .84)


def prayer(f, t, secondary):
    x, y = f.width / 2, f.height * .82
    a = pulse(t, .11, .43)
    rise = smooth(t / .29)
    tide(f, t, x, y, x * .89 * (.48 + .52 * rise), a)
    bloom(f, x, y - x * (.29 + .54 * rise + .22 * t), 1.31 * x, rise, a)
    flare(f, x, y - x * .52, x * .98, JADE, pulse(t, .08, .13))
    drift(f, t, x, y, x * .86, y * .95, a, 14 if secondary else 26)


@lru_cache(None)
def bubble():
    # Pearlescent glass with a clear centre so the protected character remains legible.
    y, x = np.mgrid[-96:97, -96:97] / 96
    r = np.hypot(x, y)
    gloss = np.exp(-((x + .49)**2 + (y + .66)**2) * 48)
    rim = np.exp(-((r - .926) / .054)**2)
    intensity = np.clip(gloss + rim * (.44 + .38 * np.cos(3 * x + 4 * y)), 0, 1)
    rgb = np.array(JADE) + intensity[..., None] * np.array([250, 13, 36])
    a = np.clip(.06 + r**4 * .32 + intensity, 0, 1) * np.clip((1 - r) * 15, 0, 1)
    return Image.fromarray(np.uint8(np.dstack([rgb, 255 * a])))


def guard(f, t, a=1, radius=69):
    beat = sin(tau * t)
    size = radius * (1 + .023 * beat)
    stamp(f, bubble(), 90, 154 - size, 2 * size, a)
    tide(f, t, 90, 149, size, a * .91)
    for side in [-1, 1]:
        for i in range(3):
            angle = i * 23 + 6 * beat
            stamp(f, PETAL, 90 + side * size * (.48 + i * .18), 145 - i * 14,
                  size * .29, a, 26 - side * angle, height=size * .66)
    drift(f, t, 90, 150, size * 1.05, 132, a, 16)


def mend(f, t):
    # 60 Hz, from T020. The wash rises on cleanse, blooms on heal and closes on Qi Guard.
    frame = 47 * t
    a = pulse(t, .18, .48)
    wash = smooth(frame / 18)
    tide(f, t, 90, 149, 79, a)
    for side in [-1, 1]:
        stamp(f, WAVE, 90 + side * 43, 135 - 67 * wash, 92, a, 66 * side, side < 0)
    flare(f, 90, 89, 90, JADE, pulse(t, .22, .36))
    bloom(f, 90, 106 - 40 * wash, 102, wash, pulse(t, .375, .48))
    drift(f, t, 90, 150, 74, 139, a, 26)
    # Match the phase of the attached shell at T058 so moving particles cross-fade in place.
    guard(f, (frame - 38) / 30, pulse((frame - 18) / 29, 10/29, 20/29), 40 + 29 * smooth((frame - 18) / 10))


def gather(f, t):
    a = pulse(t, .24, .78)
    tide(f, t, 122, 186, 110, a)
    drift(f, t * 1.45, 122, 188, 94, 166, a, 42)
    for i in range(12):
        q = (t * 1.13 + i/12) % 1
        angle = q * tau * 1.18 + pi * i
        x = 122 + cos(angle) * (90 - q * 66)
        y = 180 - q * 135 + sin(angle) * 12
        stamp(f, PETAL, x, y, 23, sin(pi*q)*a, 28 + sin(angle)*62)
    lift = smooth(t / .55) * (1 - .53 * smooth((t - .76) / .24))
    bloom(f, 122, 152 - lift * 74, 36 + lift * 76, lift, a)


def spring(f, t):
    # T070–T143. Water surges out before the team heal. The cranes climb through the cleanse.
    frame = 73 * t
    a = pulse(t, .127, .73)
    tide(f, t * 1.7, 208, 243, 195 * (.37 + .63 * smooth(frame / 24)), a)
    for side in [-1, 1]:
        for i in range(2):
            q = (frame - 7 - 15*i) / 46
            stamp(f, WAVE, 208 + side * (56 + 64 * smooth(q)), 222 - 36*sin(pi*q),
                  148, pulse(q, .31, .58), side*15, side > 0)
    opening = smooth(frame / 25)
    bloom(f, 208, 236 - 46*opening - 12*t, 106 + 131*opening, opening, a)
    for side in [-1, 1]:
        q = (frame - 12 - (3 if side < 0 else 0)) / 57
        flight = smooth(q / .94)
        x = 208 + side * (57 + 82 * flight)
        y = 138 - 81 * smooth(q / .78)
        stamp(f, CRANE, x, y, 76 + 47 * sin(pi*q), pulse(q, .29, .72), side * 9, side > 0)
    drift(f, t * 1.32, 208, 253, 179, 225, a, 56)
    for trigger in (22, 34, 48):
        flare(f, 208, 121, 132, HONEY, pulse((frame - trigger + 5) / 19, .26, .33) * .85)


def revival(f, t):
    a = pulse(t, .2, .51)
    tide(f, t, 100, 208, 87, a)
    stamp(f, CRANE, 100, 153 - smooth(t)*88, 119 + 40*sin(t*pi), a, -15)
    flare(f, 100, 132, 97, HONEY, pulse(t, .16, .24))
    drift(f, t, 100, 211, 83, 184, a, 30)


def bake(name, width, height, count, painter, *args, loop=False):
    strip = Image.new('RGBA', (width*count, height))
    for i in range(count):
        frame = Image.new('RGBA', (width, height))
        painter(frame, i / (count if loop else count - 1), *args)
        strip.paste(frame, (width*i, 0))
    path = OUT / f'fx-{name}.png'
    if not path.exists() or Image.open(path) != strip:
        strip.save(path)


def main():
    bake('moye-s1-main', 182, 182, 33, sever)
    bake('moye-s1-impact1', 118, 118, 15, contact, False)
    bake('moye-s1-impact2', 154, 154, 21, contact, True)
    bake('moye-s2-main', 280, 138, 23, vanish, False)
    bake('moye-s2-reappear', 184, 160, 18, return_shadow)
    bake('moye-s2-impact', 220, 210, 22, cross)
    bake('moye-ult-trail', 280, 138, 19, vanish, True)
    for step in range(3):
        bake(f'moye-ult-arc{step+1}', 254, 220, 19, spinning_cut, step)
    bake('moye-ult-aura', 316, 230, 24, wings)
    bake('moye-ult-impact-h', 400, 200, 22, execution)
    bake('moye-ult-residual', 322, 224, 28, remnants)
    bake('linxue-s1-bloom', 176, 188, 35, prayer, False)
    bake('linxue-s1-splash', 112, 124, 24, prayer, True)
    bake('linxue-s2-main', 180, 180, 48, mend)
    bake('linxue-s2-guard', 180, 180, 30, guard, loop=True)
    bake('linxue-ult-charge', 244, 224, 66, gather)
    bake('linxue-ult-main', 416, 304, 74, spring)
    bake('linxue-ult-revive', 200, 246, 26, revival)


if __name__ == '__main__':
    main()
