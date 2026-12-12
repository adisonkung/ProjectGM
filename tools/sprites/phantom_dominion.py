"""Bake Vaelric and Draeven skill VFX with NumPy and Pillow. Follow with npm run sprites:optimize."""
from functools import lru_cache
from math import pi, tau, sin, cos
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/sprites'
INK, GARNET = (16, 1, 13), (105, 0, 22)
SCARLET, PEARL = (248, 0, 44), (255, 227, 215)


def ease(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def pulse(t, rise=.2, hold=.5):
    return ease(t/rise)*ease((1-t)/(1-hold))


def stamp(f, art, x, y, w, a=1, h=None, angle=0):
    if w < 1 or a < .007:
        return
    if h is None:
        h = w*art.height/art.width
    part = art.resize((round(w), max(1, round(h))), Image.Resampling.BICUBIC)
    if angle:
        part = part.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    if a < 1:
        part.putalpha(part.getchannel('A').point(lambda v: round(v*a)))
    f.alpha_composite(part, (round(x-part.width/2), round(y-part.height/2)))


@lru_cache(None)
def glow(rgb):
    y, x = np.mgrid[-50:51, -50:51]/50
    im = Image.new('RGBA', (101, 101), rgb)
    im.putalpha(Image.fromarray(np.uint8(255*np.maximum(0, 1-np.hypot(x, y))**2)))
    return im


def light(f, x, y, r, a, color=SCARLET, angle=0):
    stamp(f, glow(color), x, y, r*2, a)
    stamp(f, glow((255, 254, 230)), x, y, r*.87, a)
    if r >= 8:
        for turn in [angle, angle+90]:
            stamp(f, glow(PEARL), x, y, r*2, a, r*.16, turn)


def brush(f, path, radius, a):
    """Sweep a continuous colour gradient across a tapered, antialiased ribbon."""
    if a < .01 or radius < .1:
        return
    velocity = np.gradient(path, axis=0)
    normal = np.column_stack((-velocity[:, 1], velocity[:, 0]))
    normal /= np.maximum(.001, np.linalg.norm(normal, axis=1, keepdims=True))
    u = np.linspace(0, 1, len(path))
    width = radius*np.sin(pi*u)**1.05*(.6+.9*u)
    margin = int(2.2*radius)+4
    low = np.floor(path.min(axis=0)).astype(int)-margin
    high = np.ceil(path.max(axis=0)).astype(int)+margin
    # The outer edge is a single unbroken curve. Only the inside carries a wash.
    layer = Image.new('RGBA', tuple((high-low)*3))
    pen = ImageDraw.Draw(layer)
    palette = (INK, (32, 0, 10), GARNET, SCARLET, PEARL)
    for k in range(21):
        v = k/20
        c = min(3, k//5)
        rgb = tuple(round(p+(q-p)*(4*v-c)) for p, q in zip(palette[c], palette[c+1]))
        outer = path+normal*(width*(1-.47*v))[:, None]
        inner = path+normal*(width*(-1.38+1.68*v))[:, None]
        polygon = (np.vstack([outer, inner[::-1]])-low)*3
        pen.polygon(np.rint(polygon).astype('i').ravel().tolist(),
                    fill=(*rgb, round(255*min(a, 1)*(.2+.8*ease(v*1.8)))))
    part = layer.resize(tuple(high-low), Image.Resampling.LANCZOS)
    f.alpha_composite(part.filter(ImageFilter.GaussianBlur(radius*.55)), tuple(low))
    f.alpha_composite(part, tuple(low))


def slash(f, t, start, mid, end, width):
    """One crimson leading edge, a silk afterimage and a travelling point of light."""
    if not 0 < t < 1:
        return
    start, mid, end = np.array([start, mid, end], dtype=float)
    bend = mid-(start+end)*.5
    along = end-start
    normal = np.array([-along[1], along[0]])/np.linalg.norm(along)
    for delay, weight, gap in [(0, 1, 0), (.05, .19, -1.46), (.105, .085, .93)]:
        age = (t-delay)/(1-delay)
        if age <= 0:
            continue
        head = 1-(1-min(1, age/.47))**2.1
        tail = ease((age-.075)/.925)
        u = np.linspace(tail, head, 106)
        path = start+np.outer(u, along)+np.outer(4*u*(1-u), bend)
        path += np.outer(np.sin(pi*u)*width*(gap*(1+.5*age)-.56*age), normal)
        brush(f, path, width*weight*(1-.57*age), pulse(age, .1, .36)*(1 if not delay else .74))
        if not delay:
            light(f, *path[-1], width*2, pulse(age/.52), GARNET, -24)


def scatter(f, t, x, y, rx, ry, n, seed, reverse=False):
    """Seed each mote once. Its glow follows the direction of travel."""
    rng = Random(seed)
    for i in range(n):
        q = (t-rng.uniform(0, .18))/.82
        rad = rng.random()*tau
        size = rng.uniform(3, 10)
        speed = rng.uniform(.32, 1)
        spin = rng.uniform(-1, 1)
        if not 0 < q < 1:
            continue
        reach = speed*((1-q*q) if reverse else (1-(1-q)**3))
        px = x+rx*cos(rad)*reach
        py = y+ry*(sin(rad)*reach+.52*q*q-.38*q)
        a = pulse(q, .085, .37)
        color = GARNET if i%2 else SCARLET
        if i%4 == 0:
            light(f, px, py, size*1.5, a, color)
        else:
            angle = -180/pi*(rad+spin*q*q)
            length = size*(2.7-1.6*q)
            stamp(f, glow(color), px, py, length*1.45, a, size*1.32, angle)
            if i%3:
                stamp(f, glow(PEARL), px, py, length, a, size*.61, angle)
            else:
                stamp(f, cinder(), px, py, length, a, size*.8, angle)


@lru_cache(None)
def original(name, index=0, count=1):
    """Vaelric's supplied V5 art, extracted from the original game strips."""
    path = ROOT / 'assets/generated/phantom-dominion/vaelric-v5' / f'fx-vaelric-ult-{name}.png'
    with Image.open(path) as sheet:
        width = sheet.width//count
        return sheet.crop((index*width, 0, (index+1)*width, sheet.height)).convert('RGBA')


@lru_cache(None)
def cinder():
    # Curved, two-tone flecks spin individually as the vortex pulls them up.
    im = Image.new('RGBA', (72, 32))
    draw = ImageDraw.Draw(im)
    draw.polygon([(1, 3), (32, 11), (52, 8), (71, 1), (52, 22), (28, 30)], fill=INK)
    draw.polygon([(1, 3), (30, 20), (53, 16), (71, 1), (52, 22), (28, 30)], fill=GARNET)
    draw.polygon([(30, 26), (55, 17), (71, 1), (54, 21)], fill=SCARLET)
    return im


def vortex(f, phase, x, y, radius, height, power, front=None):
    """Lift soot from a pool of shadow. The two flows orbit in depth, with
    independent particle lifetimes and a clear centre for the caster."""
    if power < .005:
        return
    if not front:
        stamp(f, glow(INK), x, y, radius*2.26, power, 53)
        stamp(f, glow(SCARLET), x, y-5, radius*1.95, power, 28)
    rng = Random(141)
    particles = []
    # Matched pairs exchange places over a half turn. This closes the 12-frame
    # loop without doubling angular speed or jumping across the seam.
    for j in range(120):
        age = (phase+rng.random()) % 1
        angle = pi*(phase+.98*age)+rng.gauss(0, .38)
        width = radius*(.94-.37*age+.11*cos(tau*age))*rng.uniform(.63, 1.05)
        scale = rng.uniform(.5, 1.15)
        for theta in (angle, angle+pi):
            depth = sin(theta)
            px = x+width*cos(theta)
            py = y+width*.19*depth-height*age**1.3
            a = power*ease(age/.11)*ease((1-age)/.37)*(.79+.21*depth)
            if front is not None:
                # Blend between the two depth passes and keep soot off the face.
                near = ease((depth+.22)/.44)*ease((.82-age)/.29)
                a *= near if front else 1-near
                if front and j%4 == 0:
                    a *= .35
            particles.append((depth, j, px, py, a, scale, theta))
    for _, j, px, py, a, scale, theta in sorted(particles):
        if j%4 == 0:
            stamp(f, glow(INK), px, py, 54*scale, a, 41*scale)
        elif j%4 == 1:
            stamp(f, cinder(), px, py, 18*scale, a, 7*scale*(1+.73*cos(theta)),
                  26+48*sin(theta)+j%3*24)
        else:
            stamp(f, glow(SCARLET), px, py, 25*scale, a, 16*scale)
            stamp(f, glow(PEARL), px, py, 4*scale, a, 10*scale, 68*sin(theta))
    # Dust at the base completes one orbit across the loop seam.
    for i in range(53):
        theta = tau*(phase+i/53)
        if front is not None and (sin(theta) > 0) != front:
            continue
        px = x+radius*(.76+.17*sin(i*9))*cos(theta)
        py = y+.16*radius*sin(theta)-5*cos(3*theta+i)
        stamp(f, glow(SCARLET if i%3 else INK), px, py, 26, power, 9, -14*cos(theta))
        if i%6 == 0:
            light(f, px, py, 10, power, SCARLET)


@lru_cache(None)
def feather(size):
    # Taper low-energy bloom before it reaches a neighbouring cell.
    w, h = size
    y, x = np.mgrid[:h, :w]
    d = np.minimum(np.minimum(x, w-1-x), np.minimum(y, h-1-y))
    u = np.minimum(1, d/14)
    return u*u*(3-2*u)


def bake(name, size, count, draw, loop=False):
    w, h = size
    strip = Image.new('RGBA', (w*count, h))
    for i in range(count):
        f = Image.new('RGBA', size)
        draw(f, i/(count if loop else count-1))
        if name.startswith('draeven-'):
            alpha = np.asarray(f.getchannel('A'))
            f.putalpha(Image.fromarray(np.uint8(alpha*feather(size))))
        strip.paste(f, (i*w, 0))
    strip.save(OUT / ('fx-'+name+'.png'), compress_level=5)


def crossing(f, t):
    # Streaks and dark flecks peel away from the dash, with no static summon.
    rng = Random(65)
    for j in range(110):
        age = (t+rng.random()) % 1
        px = 211-181*age
        py = 89+rng.uniform(-1, 1)*(44+21*age)+8*sin(tau*age+j)
        a = sin(pi*age)**.68
        if j%3 == 0:
            stamp(f, glow(INK), px, py, 83, a, 45)
        elif j%3 == 1:
            stamp(f, cinder(), px, py, 41*age+9, a, 10, 13*sin(age*tau+j))
        else:
            stamp(f, glow(SCARLET), px, py, 64, a, 11)
            stamp(f, glow(PEARL), px, py, 26, a, 3)
    stamp(f, original('dash-1'), 143, 87, 208, .96, 58, 180)
    light(f, 210, 87, 31, .86+.13*cos(t*tau), SCARLET)


def contact(f, t):
    for i, (p, q) in enumerate([((26, 157), (127, 21)), ((32, 29), (122, 160)), ((14, 101), (143, 74))]):
        slash(f, (t-i*.125)/.75, p, (77, 92), q, 8)
    light(f, 77, 92, 59, pulse(t, .26, .33), SCARLET, 26)
    scatter(f, t, 77, 92, 65, 76, 47, 9)


def requiem(f, t, hit):
    # Opposite sweeps at 250 ms spacing. The third folds around the marked targets.
    primary = [((26, 150), (194, 96), (98, 14)),
               ((44, 22), (201, 108), (61, 161)),
               ((34, 91), (116, 127), (247, 29))]
    echo = [((18, 94), (112, 120), (236, 61)),
            ((51, 155), (143, 92), (225, 19)),
            ((56, 20), (176, 66), (220, 161))]
    slash(f, .095+.905*t, *primary[hit], 14+hit*2)
    slash(f, (t-.06)/.94, *echo[hit], 8)
    if hit == 2:
        slash(f, (t-.13)/.87, (232, 127), (92, 83), (169, 21), 10)
    light(f, 136, 88, 52+9*hit, pulse(t, .18, .22), SCARLET, 36-64*hit)
    scatter(f, t, 136, 88, 122, 76, 51+hit*15, 45+hit)


def retreat(f, t):
    # Keep the original five painted silhouettes. Fill the intervals with
    # migrating shadow dust, then let the existing return cue reverse the strip.
    k = 4*t
    i = int(k)
    for frame, alpha in [(i, 1-k+i), (i+1, k-i)]:
        if alpha > 0:
            art = original('retreat', frame, 5)
            stamp(f, art, 114, 104, 167, alpha, 179)
    vortex(f, .43*t, 114, 181, 86, 149, .79*ease(t/.56))


def charge_front(f, t):
    i = round(t*17)
    power = ease((i+1)/7)
    vortex(f, (i-6)/12, 125, 174, 98, 118+36*power, power, front=True)


def vanish(f, t):
    # 240 ms gather, 480 ms orbit, 400 ms collapse and a separate 240 ms return.
    i = round(t*33)
    phase = (i-6)/12
    x, y = 125, 174
    if i >= 28:
        q = (i-28)/5
        stamp(f, original('vanish', 7+(i-28)//2, 10), x, 101, 238, 1-q, 201)
        scatter(f, (i-27)/6, x, 113, 101, 83, 66, 82)
        return
    power = ease((i+1)/7)
    collapse = ease((i-18)/6)
    fade = ease((27-i)/4)
    # Elevate the particles then draw them sharply into a single point. The
    # glow is under the pose until vanish, when the cross-flash takes over.
    stamp(f, glow(INK), x, 109, 202, power*fade, 189)
    stamp(f, glow(GARNET), x, 125, 153, power*fade, 160)
    vortex(f, phase, x, y-67*collapse, 98*(1-.86*collapse),
           (118+36*power)*(1-.91*collapse), power*fade, front=False if i < 18 else None)
    if i < 18:
        # Use only the grounding ink splash. The arc above the shoulders
        # comes entirely from particles exchanging depth as they climb.
        stamp(f, original('vanish', min(1, i//2), 10), x, 101, 238, .8, 201)
        focus = 110-49*power+6*sin(phase*tau)
        stamp(f, glow(SCARLET), x, 103, 53, power, 177)
        stamp(f, glow(PEARL), x, 97, 8, power, 152)
        light(f, x, focus, 39, power*(.8+.19*cos(phase*tau)), SCARLET)
    else:
        stamp(f, original('vanish', 5+(i-18)//2, 10), x, 101, 238, fade, 201)
        light(f, x, 106, 93, pulse((i-18)/9, .55, .62), SCARLET, 15)
        scatter(f, (i-18)/9, x, 99, 107, 79, 57, 61, reverse=True)


def shadow_stream(f, t, index):
    # Preserve the five ink trails and the engine's outward reveal. A pulse
    # passes through each one every 240 ms without replaying the initial hit.
    stamp(f, original(f'dash-{index+1}'), 116, 39, 232, .96, 31)
    for i in range(12):
        q = (t+i*.31) % 1
        a = sin(pi*q)
        x, y = 16+195*q, 39+10*q*sin(i*9+q*4+index)
        stamp(f, glow(SCARLET), x, y, 37, a*.78, 10)
        stamp(f, glow(PEARL), x, y, 16, a*.88, 3)


def execution(f, t):
    # The supplied impact peaks four frames in, 160 ms after the clip starts.
    i = round(t*11)
    floor = (211, 211, 212, 211, 211, 211, 211, 212, 209, 212, 211, 211)[i]
    f.alpha_composite(original('impact', i, 12), (0, 208-floor))


def vaelric():
    bake('vaelric-s1-main', (160, 164), 8,
         lambda f, t: scatter(f, t, 80, 82, 71, 64, 56, 5))
    bake('vaelric-s1-loop', (262, 177), 12, crossing, True)
    bake('vaelric-s1-impact', (154, 184), 16, contact)
    for i in range(3):
        bake(f'vaelric-s2-impact-{i+1}', (276, 184), 16, lambda f, t: requiem(f, t, i))
    bake('vaelric-ult-retreat', (228, 216), 10, retreat)
    bake('vaelric-ult-orbit', (250, 212), 18, charge_front)
    bake('vaelric-ult-vanish', (250, 212), 34, vanish)
    for i in range(5):
        bake(f'vaelric-ult-dash-{i+1}', (232, 78), 8, lambda f, t: shadow_stream(f, t, i), True)
    # The A2 cut strip is baked separately by node tools/sprites/vaelric_cuts.cjs.
    bake('vaelric-ult-impact', (308, 248), 12, execution)


# Draeven: oxblood, lacquer black and a hot white reflection (original skill icons).
BLOOD, WINE, QUARTZ = (234, 0, 13), (65, 0, 8), (255, 231, 223)


def tide(f, x, y, radius, phase, alpha, depth=.245):
    """A shallow pool with a rolling caustic. The outside contour stays elliptical."""
    if alpha < .005 or radius < 1:
        return
    yy, xx = np.ogrid[:f.height, :f.width]
    dx, dy = (xx-x)/radius, (yy-y)/(radius*depth)
    r = np.hypot(dx, dy)
    az = np.arctan2(dy, dx)
    bend = 2*az-tau*phase+3*(1-r)
    glint = (.5+.5*np.cos(bend))**3
    wave = .5+.5*np.sin(r*23+np.sin(bend)*2-tau*phase)
    lip = np.exp(-((r-.9)*22)**2)
    shine = lip*(.46+.65*glint)+(.07+.29*glint)*wave
    shade = .07+.13*r+shine+.23*np.exp(-((r-.9)*7)**2)
    pixels = np.empty((f.height, f.width, 4), dtype=np.uint8)
    for i, colors in enumerate(zip(INK, WINE, BLOOD, (255, 61, 50), QUARTZ)):
        pixels[:, :, i] = np.interp(shade, [0, .25, .54, .76, 1], colors)
    pixels[:, :, 3] = 255*alpha*np.clip((1.14-r)*5, 0, 1)*(.69+.31*np.minimum(1, shine*3))
    f.alpha_composite(Image.fromarray(pixels))
    for i in range(2):
        theta = pi*(phase+i)
        light(f, x+.9*radius*cos(theta), y+.9*radius*depth*sin(theta), radius*.24, alpha, BLOOD, -8)


@lru_cache(None)
def droplet():
    """Liquid bead with a dark rim and an off-axis specular highlight."""
    bead = Image.new('RGBA', (44, 64))
    pen = ImageDraw.Draw(bead)
    pen.ellipse((2, 1, 42, 62), fill=INK)
    pen.ellipse((6, 6, 41, 60), fill=WINE)
    pen.ellipse((10, 14, 40, 60), fill=BLOOD)
    pen.ellipse((11, 10, 30, 49), fill=(134, 0, 9))
    pen.ellipse((9, 12, 18, 26), fill=QUARTZ)
    return bead


def blood_mist(f, phase, x, y, radius, height, power, seed, count=132):
    """Rise through a rotating volume. Each particle resets at zero opacity."""
    rng = Random(seed)
    for j in range(count):
        u = (phase+rng.random()) % 1
        theta = rng.uniform(0, tau)+u*pi*1.19
        spread = radius*rng.uniform(.45, 1)*(.7+.3*sin(pi*u))
        px = x+spread*cos(theta)
        py = y+spread*.21*sin(theta)-height*u**1.35*rng.uniform(.68, 1)
        a = power*pulse(u, .16, .48)*(.78+.22*sin(theta))
        s = rng.uniform(.57, 1.21)
        if j < count*.37:
            stamp(f, glow(INK if j%3 else BLOOD), px, py, 55*s, a, 76*s, 35*sin(theta))
        elif j%4 == 0:
            stamp(f, glow(BLOOD), px, py, 26*s, a)
            stamp(f, droplet(), px, py, 9*s, a, 13*s, 42*sin(theta))
        else:
            stamp(f, glow(BLOOD), px, py, 23*s, a, 19*s)
            stamp(f, glow(QUARTZ), px, py, 8*s, a, 12*s, 46*sin(theta))


def stream(f, path, width, power):
    """Continuous satin stroke, with a narrow specular band on its leading edge."""
    if power < .005 or width < .4:
        return
    u = np.linspace(0, 1, len(path))
    velocity = np.gradient(path, axis=0)
    normal = np.column_stack((-velocity[:, 1], velocity[:, 0]))
    normal /= np.maximum(.001, np.linalg.norm(normal, axis=1, keepdims=True))
    # Constrain the inner edge at tight turns so it never folds back on itself.
    curvature = np.linalg.norm(np.gradient(normal, axis=0), axis=1)
    limit = .64*np.linalg.norm(velocity, axis=1)/np.maximum(curvature, .001)
    w = np.minimum(limit, width*np.sin(pi*u)**1.18*(.57+.93*u))[:, None]
    margin = int(width*1.5)+3
    low = np.floor(path.min(axis=0)).astype(int)-margin
    high = np.ceil(path.max(axis=0)).astype(int)+margin
    silk = Image.new('RGBA', tuple((high-low)*3))
    pen = ImageDraw.Draw(silk)
    for left, right, color in [(-1.03, 1.16, INK), (-.86, 1.03, WINE), (-.77, .88, (152, 0, 9)),
                               (-.66, .5, BLOOD), (-.59, -.05, (255, 48, 42)), (-.46, -.26, QUARTZ),
                               (.27, .72, WINE), (.55, .62, BLOOD)]:
        polygon = np.vstack((path+left*w*normal, (path+right*w*normal)[::-1]))
        pen.polygon(np.rint((polygon-low)*3).astype('i').ravel().tolist(), fill=(*color, round(255*power)))
    part = silk.resize(tuple(high-low), Image.Resampling.LANCZOS)
    f.alpha_composite(part.filter(ImageFilter.GaussianBlur(width*.43)), tuple(low))
    f.alpha_composite(part, tuple(low))


def orbit(f, x, y, radius, height, phase, width, power):
    # Two smooth arcs pass around the same tilted orbit, never fixed on the sides.
    for i in range(2):
        theta = np.linspace(-2.68, 0, 96)+tau*phase+i*pi
        xx = radius*np.cos(theta)
        yy = radius*.41*np.sin(theta)-height*np.cos(theta)
        stream(f, np.column_stack((x+xx, y+yy)), width, power)
        light(f, x+xx[-18], y+yy[-18], width*2.8, power, BLOOD, -17)


def debt(f, t):
    x, y = 111, 168
    stamp(f, glow(WINE), x, y-33, 209, .97, 133)
    tide(f, x, y, 88+3*cos(t*tau), t*2, 1)
    blood_mist(f, t, x, y, 87, 152, 1, 214, 195)


def eruption(f, t):
    # Counterstrike: a pressure wave breaks through the pool at 160 ms.
    rise = ease(t/.26)
    a = pulse(t, .26, .4)
    tide(f, 151, 209, 126*rise, t, pulse(t, .13, .45))
    blood_mist(f, t, 151, 209, 109, 195*rise, a, 41)
    orbit(f, 151, 196-75*rise, 119*rise, 38*rise, t*.72, 16, a)
    light(f, 151, 144, 128, pulse(t, .26, .3), BLOOD, 12)
    scatter(f, (t-.13)/.87, 151, 135, 148, 132, 109, 65)


def reprisal(f, t):
    # Funnel droplets toward the hand behind his shoulder during the drawn-back pose.
    a = ease(t/.66)
    blood_mist(f, .64*t, 113, 183, 88, 165, a, 33)
    # Draw the same curve as the release in reverse behind his back.
    angle = np.linspace(.98*pi*t-1.5, .98*pi*t+1.26, 112)
    path = np.column_stack((110+79*np.cos(angle), 105+76*np.sin(angle)))
    stream(f, path, 14, a)
    light(f, *path[-17], 28, a, BLOOD, -18)
    scatter(f, t, 63, 86, 52, 66, 50, 78, reverse=True)
    light(f, 63, 86, 28+35*a, a, BLOOD, -32)


def crimson_wave(f, t):
    # A single smooth crescent at full reach on impact. Its tail sweeps down and evaporates.
    a = ease((1-t)/.8)
    u = np.linspace(.86*ease(t), 1, 140)
    theta = (u-.5)*3.61
    x = 76+(116-18*t)*np.cos(theta)+13*u
    y = 156+(124-16*t)*np.sin(theta)
    stream(f, np.column_stack((x, y)), 33*(1-.79*t), a)
    q = (ease(t/.69)-.5)*3.1
    light(f, 82+(116-18*t)*cos(q), 156+(124-16*t)*sin(q), 69, a, BLOOD, 13)
    scatter(f, t, 140, 152, 105, 143, 105, 33)


def coronation(f, t):
    # A rotating mantle folds down as the heavy swing starts at 950 ms.
    a = ease(t/.52)
    lift = a*(1-ease((t-.86)/.18))
    tide(f, 154, 256, 122*a, 2*t, a)
    stamp(f, glow(WINE), 154, 153, 283, a, 274)
    blood_mist(f, t, 154, 256, 115, 224, a, 91, 248)
    orbit(f, 154, 216-86*lift, 119*a, 65*lift, .88*t, 16, a)
    scatter(f, t, 154, 145, 147, 130, 85, 82, reverse=True)


def edge(f, t):
    # The held blade is nearly horizontal. A ribbon of light flows from guard to tip.
    a = ease(t/.45)
    u = np.linspace(0, 1, 90)
    path = np.column_stack((14+162*u, 56+16*np.sin(tau*(u-.57*t))))
    stream(f, path, 10, a)
    stamp(f, glow(BLOOD), 95, 56, 188, a, 70)
    light(f, 30+126*t, 56+16*sin(tau*t*.43), 40, a, BLOOD)


@lru_cache(None)
def relic():
    """Spectral greatsword from the Blood Dominion icon, point at (88, 262)."""
    art = Image.new('RGBA', (176*3, 264*3))
    pen = ImageDraw.Draw(art)

    def polygon(points, color):
        pen.polygon([(3*x, 3*y) for x, y in points], fill=color)

    def mirror(points, color):
        polygon(points, color)
        polygon([(176-x, y) for x, y in points], color)

    # Hilt and ruby pommel.
    polygon([(78, 15), (88, 2), (98, 15), (95, 61), (81, 61)], QUARTZ)
    polygon([(80, 15), (88, 5), (96, 15), (93, 61), (83, 61)], INK)
    polygon([(82, 15), (88, 8), (94, 15), (88, 21)], BLOOD)
    for y in range(26, 57, 6):
        polygon([(82, y), (94, y-4), (94, y-2), (82, y+3)], (159, 31, 34))
    # The long bevel reflects red along one face and almost white along the other.
    mirror([(88, 52), (62, 64), (73, 196), (88, 262)], QUARTZ)
    mirror([(88, 56), (65, 65), (75, 195), (88, 257)], BLOOD)
    mirror([(88, 56), (69, 67), (78, 191), (88, 245)], INK)
    polygon([(88, 67), (107, 70), (98, 187), (88, 240)], WINE)
    mirror([(88, 77), (80, 97), (88, 219)], BLOOD)
    mirror([(88, 92), (85, 103), (88, 202)], QUARTZ)
    # Swept guard with a recessed, faceted jewel.
    mirror([(88, 49), (44, 56), (20, 45), (5, 30), (13, 56), (33, 71),
            (57, 75), (88, 106)], QUARTZ)
    mirror([(88, 51), (44, 59), (21, 49), (10, 40), (17, 55), (35, 69),
            (58, 72), (88, 102)], INK)
    mirror([(88, 65), (47, 65), (20, 54), (34, 65), (60, 70), (88, 91)], BLOOD)
    mirror([(88, 41), (66, 68), (88, 98)], WINE)
    mirror([(88, 47), (71, 68), (88, 91)], QUARTZ)
    mirror([(88, 51), (75, 68), (88, 86)], BLOOD)
    mirror([(88, 56), (83, 68), (88, 81)], QUARTZ)
    return art


def dominion_burst(f, t):
    # Slam on the first frame. Ripples spread out while droplets rise and fall.
    x, y = 190, 284
    a = ease((1-t)/.54)
    flash = ease((.47-t)/.41)
    tide(f, x, y, 120+43*ease(t/.45), t*1.6, a, .35)
    stamp(f, glow(WINE), x, 179, 379, a, 349)
    stamp(f, glow(BLOOD), x, 163, 162, a, 325)
    blood_mist(f, t*.71, x, y, 143, 244, a, 11, 215)
    sink = 16*ease(t/.16)+8*ease(t)
    stamp(f, relic(), x, y-130+sink, 176, a)
    light(f, x, y-194+sink, 57, a, BLOOD, 32)
    # Sweep the impact reflection back up the blade.
    light(f, x, y-35-147*ease(t/.54), 49, pulse(t/.59), BLOOD, 16)
    # One helix spirals up the blade. Let the guard remain visible above the spray.
    u = np.linspace(0, 1, 174)
    az = tau*(1.26*u+.63*t)
    r = (134-50*u)*(1-.35*t)
    # Constant pitch avoids a cusp at the projected left and right extrema.
    path = np.column_stack((x+r*np.cos(az), y-8-173*u-49*t))
    stream(f, path, 12, a)
    light(f, *path[103], 31, a, BLOOD, -12)
    scatter(f, .08+.92*t, x, 218, 173, 127, 152, 17)
    stamp(f, glow(BLOOD), x, y-12, 355, a, 91)
    stamp(f, glow(QUARTZ), x, y-8, 319, flash, 26)
    light(f, x, y-13, 132, flash, BLOOD, 9)


def dominion(f, t):
    # Blood Debt already supplies the floor and mist while both buffs are active.
    # Half a turn exchanges the identical crescents across the loop boundary.
    a = .87+.12*cos(tau*t)
    orbit(f, 128, 120+12*sin(tau*t), 102, 46*cos(tau*t), t*.5, 10, a)
    blood_mist(f, t, 128, 198, 105, 186, a, 107, 88)


def draeven():
    bake('draeven-s1-loop', (222, 208), 27, debt, True)
    bake('draeven-s1-eruption', (302, 274), 24, eruption)
    bake('draeven-s2-charge', (226, 232), 26, reprisal)
    bake('draeven-s2-wave', (256, 316), 24, crimson_wave)
    bake('draeven-ult-body', (308, 318), 44, coronation)
    bake('draeven-ult-sword', (190, 112), 15, edge)
    bake('draeven-ult-impact', (380, 365), 32, dominion_burst)
    bake('draeven-ult-dominion', (256, 236), 40, dominion, True)


if __name__ == '__main__':
    vaelric()
    draeven()
