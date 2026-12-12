"""Paint Mo Ye and Lin Xue's separate spell tracks. Run npm run sprites:optimize after baking."""
from functools import lru_cache
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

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
    return (tile(dark, (0, 0, 624, 626), 300),
            tile(dark, (0, 648, 623, 1240), 210), tile(dark, (628, 638, 1254, 1240), 160),
            tile(flower, (0, 0, 639, 610), 280), tile(bird, (0, 0, 657, 610), 180),
            tile(spring, (0, 672, 781, 1190), 248), tile(spring, (791, 632, 1254, 1225), 88))


BUTTERFLY, INK, ORCHID, LOTUS, CRANE, WAVE, PETAL = read_plates()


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


def stroke(draw, points, radius, color, opacity):
    """Offset a sampled path along its normals. Both tips taper to a point."""
    if opacity < .015:
        return
    velocity = np.gradient(points, axis=0)
    normals = np.column_stack((-velocity[:, 1], velocity[:, 0]))
    normals /= np.maximum(.001, np.linalg.norm(normals, axis=1, keepdims=True))
    offset = normals * radius[:, None]
    outline = np.vstack((points + offset, (points - offset)[::-1]))
    draw.polygon([tuple(p) for p in np.rint(3 * outline).astype(int)],
                 fill=(*color, round(255 * min(1, opacity))))


def cut(f, t, start, contact, end, width, seed, intensity=1):
    """Draw the moving edge, its delayed ink wake and the fibres it sheds.

    The three points describe the full sweep in the target's local space.
    Every pass resamples a different interval of that path as the edge advances.
    """
    if not 0 < t < 1:
        return
    start, contact, end = np.array([start, contact, end], dtype=float)
    bend = contact - (start + end) / 2
    direction = end - start
    rng = Random(seed)
    layer = Image.new('RGBA', (3*f.width, 3*f.height))
    pen = ImageDraw.Draw(layer)

    def tip(age):
        return 1 - (1 - min(1, age / .53)) ** 1.85

    def brush(age, thickness, offset, color, opacity, wobble, first=0, last=1):
        if not 0 < age < 1:
            return
        head = min(last, tip(age))
        tail = max(first, smooth((age - .115) / .885))
        if head - tail < .01:
            return
        u = np.linspace(tail, head, 72)
        curve = 4 * u * (1 - u)
        path = start + np.outer(u, direction) + np.outer(curve, bend)
        # The trailing ink expands outwards after contact, leaving the core thin and fast.
        drift = curve * (offset + .29 * age + wobble * np.sin(17*u + seed - age*9))
        path += np.outer(drift, bend * .30 + np.array([-direction[1], direction[0]]) * .053)
        phase = (u - tail) / (head - tail)
        taper = np.sin(pi * phase) ** .83 * (.34 + .84 * phase)
        texture = 1 + wobble * (.85 * np.sin(u*79 + seed - age*18) + .55*np.sin(u*147 + age*9))
        radius = thickness * width * taper * texture * (1 - .77 * age)
        stroke(pen, path, radius, color, intensity * opacity * pulse(age, .15, .46))

    # Irregular slivers break away from the back of the slash before its final fade.
    for i in range(13):
        start_u = rng.uniform(0, .76)
        brush(t - rng.uniform(.01, .13), rng.uniform(.038, .19), rng.uniform(-1.7, 1.3),
              ((48, 1, 34), (165, 4, 60), (249, 24, 86))[i % 3], .87, .39,
              start_u, min(1, start_u + rng.uniform(.09, .38)))
    brush(t - .075, 1.18, -.32, (52, 2, 36), .83, .20)
    brush(t - .04, .92, -.20, (147, 2, 59), .96, .15)
    brush(t - .018, .68, -.06, (237, 0, 80), 1, .09)
    brush(t, .47, .08, (255, 62, 116), 1, .035)
    brush(t, .25, .14, (255, 212, 224), 1, .015)
    brush(t, .13, .16, (255, 255, 249), 1, 0)
    brush(t - .043, .067, -.60, (255, 131, 176), .93, .045, .14, .93)
    # Eject small ink chips along the local tangent as the edge passes. Each chip moves
    # independently of the shortening tail and keeps its initial velocity between frames.
    for i in range(36):
        born = rng.uniform(.04, .38)
        speed = rng.uniform(.035, .18)
        drift = rng.uniform(-.13, .13)
        radius = rng.uniform(.035, .12) * width
        q = (t - born) / .51
        if not 0 < q < 1:
            continue
        u = tip(born)
        tangent = direction + 4 * (1 - 2*u) * bend
        tangent /= max(1, np.linalg.norm(tangent))
        velocity = speed * tangent + drift * np.array([-tangent[1], tangent[0]])
        velocity *= min(f.size) * .77
        pos = start + u*direction + 4*u*(1-u)*bend + velocity*q
        chip = pos + np.outer([-.2, 0, .1], velocity * (1 - q))
        stroke(pen, chip, np.array([0, radius, 0]), ((92, 0, 41), WINE, (255, 183, 209))[i % 3],
               intensity * pulse(q, .13, .42))
    blade = layer.resize(f.size, Image.Resampling.LANCZOS)
    f.alpha_composite(blade.filter(ImageFilter.GaussianBlur(width * .32)))
    f.alpha_composite(blade)


def sparks(f, t, x, y, rx, ry, seed, count=30, thrust=False):
    """Throw pointed petals from contact. Individual drag and gravity bend their paths."""
    rng = Random(seed)
    for i in range(count):
        q = (t - .12 * rng.random()) / .88
        angle = rng.uniform(0, tau)
        speed = rng.uniform(.42, 1)
        size = rng.uniform(5, 14)
        spin = rng.uniform(-250, 250)
        if not 0 < q < 1:
            continue
        v = cos(angle)
        dx = (.34 + .66 * v if thrust else v) * rx
        dy = sin(angle) * ry
        reach = (1 - (1 - q)**3) * speed
        px = x + dx * reach
        py = y + dy * reach + (.44*q*q - .30*q) * ry
        a = pulse(q, .09, .38)
        if i % 4 == 0:
            stamp(f, ORCHID, px, py, size, a, angle * 57 + spin * q, height=size * .48)
        elif i % 4 == 1:
            flare(f, px, py, size * .57, WINE, a)
        else:
            # Shortening streaks give way to tumbling flecks as the spray slows down.
            length = size * (.26 + 1.16 * (1 - q)**3)
            stamp(f, PETAL, px, py, length * .29, a, 118 - angle*57 + spin*q*q,
                  height=length)


def glint(f, x, y, size, a):
    flare(f, x, y, size, WINE, a)
    for angle in (34, -56):
        stamp(f, light((255, 239, 250)), x, y, size*1.68, a, angle, height=size*.24)


def sever(f, t):
    # Curved leading cut, then a rising countercut 15 frames (250 ms) later.
    frame = 32*t
    cut(f, frame/21, (31, 19), (104, 88), (34, 161), 13, 7)
    cut(f, (frame - 15)/17, (28, 152), (91, 87), (153, 34), 12, 14)


def contact(f, t, second):
    x, y = f.width / 2, f.height / 2
    glint(f, x, y, x * .84, pulse(t, .11, .18))
    sparks(f, t, x, y, x - 10, y * .73, 87 if second else 34, 32 if second else 19)


def vanish(f, t, ultimate):
    # A tight curl unspools along the movement direction while the departure smoke dissipates.
    trail = smooth(t / .68)
    a = pulse(t, .19, .29)
    stamp(f, INK, 57 + trail*79, 68, 105 + 88*trail, .53*a, 4, True, 89)
    cut(f, t, (14, 105), (127, 59), (258, 77), 14, 9)
    cut(f, (t-.08)/.92, (29, 30), (123, 78), (247, 52), 8, 24, .91)
    for i in range(5 if ultimate else 3):
        q = (t - i*.032) / .86
        px = 50 + (194 - i*24) * smooth(q / .95)
        py = 66 + 39*sin(i*4 + q*4) * smooth(q/.44)
        size = 29 - i*3
        stamp(f, BUTTERFLY, px, py, size*(.26 + .74*abs(cos(11*q+i))), pulse(q, .19, .56),
              -54 + i*12, height=size)
    sparks(f, t, 75, 65, 164, 51, 52, thrust=True)


def return_shadow(f, t):
    # Keep the new pose readable through a low rising spiral.
    stamp(f, INK, 92, 112 - 32*t, 101 + 36*t, .42*pulse(t, .19, .27), 14)
    cut(f, t, (155, 127), (42, 92), (124, 32), 9, 11)
    cut(f, (t - .09)/.91, (19, 110), (137, 74), (89, 18), 6, 18, .81)
    sparks(f, t, 92, 84, 78, 60, 22)


def cross(f, t):
    cut(f, t, (26, 51), (110, 105), (192, 172), 16, 18)
    cut(f, (t - .064)/.936, (49, 185), (110, 105), (177, 24), 12, 28)
    cut(f, (t - .24)/.76, (30, 157), (168, 97), (98, 32), 8, 45, .81)
    glint(f, 110, 105, 79, pulse(t/.64, .18, .26))
    sparks(f, t, 110, 105, 95, 81, 31, 44)


def spinning_cut(f, t, step):
    # Lead with the tip. The widest part of each crescent meets the 90 ms strike cue.
    paths = [((27, 48), (162, 110), (24, 183)),
             ((218, 170), (87, 110), (229, 39)),
             ((14, 162), (161, 107), (51, 18))]
    cut(f, t, *paths[step], 15 + 2*step, 13 + step)
    if step == 2:
        cut(f, (t - .13)/.87, (26, 50), (135, 117), (231, 183), 10, 19)
    hit = (t - .21) / .79
    glint(f, 127, 110, 54 + 5*step, pulse(hit/.64, .17, .24))
    sparks(f, hit, 127, 110, 110, 86, 17 + step, 24 + step*5)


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
    # A short, fast horizontal core followed by two diverging petal wakes.
    cut(f, t / .78, (14, 113), (181, 96), (386, 82), 18, 22)
    cut(f, (t - .035)/.965, (45, 36), (172, 111), (321, 178), 13, 36)
    cut(f, (t - .07)/.93, (61, 175), (160, 90), (345, 24), 11, 15)
    glint(f, 138, 100, 105, pulse(t/.64, .14, .21))
    sparks(f, t, 138, 100, 244, 78, 36, 78, thrust=True)


def remnants(f, t):
    # Two staggered curls recoil from the thrust and disintegrate behind the target.
    cut(f, t, (31, 72), (220, 116), (97, 190), 15, 3, .87)
    cut(f, (t - .08)/.92, (266, 167), (82, 131), (206, 32), 10, 22, .88)
    sparks(f, t, 161, 108, 144, 86, 97, 53)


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
