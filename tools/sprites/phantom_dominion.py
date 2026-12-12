"""Bake Vaelric and Draeven skill VFX with NumPy and Pillow. Follow with npm run sprites:optimize."""
from functools import lru_cache
from math import pi, tau, sin, cos
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/sprites'
ART = Image.open(ROOT / 'assets/generated/phantom-dominion/spirits.png').convert('RGBA')
CROWN = ART.crop((637, 0, 1254, 571))
RIFT = ART.crop((625, 678, 1254, 1146))
INK, GARNET = (16, 1, 13), (105, 0, 22)
SCARLET, PEARL = (248, 0, 44), (255, 227, 215)
RED, AMBER, HEAT = (234, 9, 14), (255, 103, 12), (255, 242, 169)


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
            stamp(f, glow(PEARL if color in (SCARLET, GARNET) else HEAT), x, y, r*2, a, r*.16, turn)


def brush(f, path, radius, a, fire=False):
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
    palette = ((88, 1, 25), RED, AMBER, (255, 188, 50), HEAT) if fire else (
        INK, (32, 0, 10), GARNET, SCARLET, PEARL)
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


def scatter(f, t, x, y, rx, ry, n, seed, fire=False, reverse=False):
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
        color = AMBER if fire else (GARNET if i%2 else SCARLET)
        if i%4 == 0:
            light(f, px, py, size*1.5, a, color)
        else:
            angle = -180/pi*(rad+spin*q*q)
            length = size*(2.7-1.6*q)
            stamp(f, glow(color), px, py, length*1.45, a, size*1.32, angle)
            if fire or i%3:
                stamp(f, glow(HEAT if fire else PEARL), px, py, length, a, size*.61, angle)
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


def bake(name, size, count, draw, loop=False):
    w, h = size
    strip = Image.new('RGBA', (w*count, h))
    for i in range(count):
        f = Image.new('RGBA', size)
        draw(f, i/(count if loop else count-1))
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


def funeral(f, t):
    # Match each new painted crosscut to the first frame of its phantom.
    frame = round(t*59)
    beats = (0, 4, 9, 14, 20, 26)
    index = max(i for i, beat in enumerate(beats) if frame >= beat)
    age = frame-beats[index]
    x, y = 126, 120
    art = original('cuts', index, 6)
    # The original centre is at (128, 200). Retain the entire visible area.
    stamp(f, art, x, y, 173, 1, 270)
    light(f, x, y, 44, ease((4-age)/4), SCARLET, 27)
    if frame >= 26:
        scatter(f, (frame-26)/24, x, y, 108, 102, 68, 92, reverse=True)
        light(f, x, y, 59, pulse((frame-26)/32, .74, .76), SCARLET, -17)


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
    bake('vaelric-ult-cuts', (252, 240), 60, funeral)
    bake('vaelric-ult-impact', (308, 248), 12, execution)


def corona(f, x, y, rx, ry, phase, a, eclipse=0, wave=False, opening=False):
    """A liquid solar surface. Advect colour inside a smooth elliptical rim.

    Radius stays independent of the noise so even the hottest edge is continuous.
    For the travelling wave, open the left side and let the colour roll inward.
    """
    if a < .005 or min(rx, ry) < 1:
        return
    yy, xx = np.indices((f.height, f.width), dtype=np.float32)
    dx, dy = (xx-x)/rx, (yy-y)/ry
    r = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)
    t = tau*phase
    swirl = theta+2.8*(1-r)
    flow = .5+.24*np.sin(3*swirl-t)+.16*np.sin(5*swirl+t+2*np.cos(theta*3-t))+.1*np.cos(9*swirl-2*t)
    width = (.34 if wave else .13)+(.16 if wave else .075)*flow
    dist = (r-1)/width
    rim = np.exp(-((r-1)*41)**2)
    mantle = np.exp(-dist**2*2.3)
    bloom = np.exp(-dist**2*.85)
    inner = np.clip((1-r)*12, 0, 1)
    band = .5+.5*np.sin(r*59+swirl*2+t+flow*7)
    band *= .64+.36*np.sin(18*swirl+t+flow*5)
    # Concentric eddies move under the unbroken outer lip.
    plasma = (.47+.53*band)*flow*np.exp(-((dist+.75)**2)*2)
    intensity = np.clip(.08*bloom+mantle*(.15+.49*flow+.37*band)+rim*.54+plasma*.82, 0, 1)
    colors = np.array([[48, 1, 19], [158, 3, 28], [240, 22, 9], [255, 117, 8],
                       [255, 196, 52], [255, 250, 185]])
    alpha = np.maximum(eclipse*inner, np.clip(bloom*(.52+flow)+mantle*.6+rim, 0, 1))
    if wave:
        # A single broad breaker, with an open tail facing the caster.
        alpha *= np.clip((np.cos(theta)+.45)*1.45, 0, 1)
    if opening:
        alpha *= np.clip(.5+1.16*np.cos(2*theta-t), 0, 1)
    # Let the far bloom fade inside the cell even at maximum expansion.
    border = np.minimum(np.minimum(xx, f.width-1-xx), np.minimum(yy, f.height-1-yy))
    fade = np.minimum(1, border/20)
    alpha *= fade*fade*(3-2*fade)
    pixels = np.empty((*r.shape, 4), dtype=np.uint8)
    for c in range(3):
        pixels[:, :, c] = np.interp(intensity, np.linspace(0, 1, len(colors)), colors[:, c])
    pixels[:, :, 3] = np.clip(alpha*(255*a), 0, 255)
    f.alpha_composite(Image.fromarray(pixels))


def embers(f, phase, x, y, radius, a, n):
    # Small molten beads drift up and cool, without a jump at the loop seam.
    rng = Random(47)
    for i in range(n):
        q = (phase+rng.random()) % 1
        theta = (i/n+phase)*tau
        px = x+radius*cos(theta)*(.98-.23*q)
        py = y+radius*(.21*sin(theta)-q*1.38)
        size = rng.uniform(6, 18)
        opacity = a*sin(pi*q)
        stamp(f, glow(RED), px, py, size*1.42, opacity, size*2)
        stamp(f, glow(HEAT), px, py, size*.75, opacity, size, 21*sin(theta))


def debt(f, t):
    x, y = 111, 168
    stamp(f, glow(RED), x, y-19, 196, .94, 119)
    corona(f, x, y, 85, 22, t, 1, .54)
    # Two staggered ribbons of heat rise from opposite sides of the pool.
    u = np.linspace(-1, 1, 114)
    for j in range(2):
        side = 2*j-1
        h = 78+16*cos(t*tau+j*pi)
        xx = x+side*(55+17*np.cos(3*u+t*tau+j*pi)+18*u)
        yy = y+4-h*(u+1)*.5
        brush(f, np.column_stack((xx, yy)), 9, .75, True)
    embers(f, t, x, y, 86, 1, 46)
    for i in range(3):
        theta = tau*(i/3+t)
        light(f, x+85*cos(theta), y+22*sin(theta), 18, 1, AMBER)


def eruption(f, t):
    # Twisting jets crest at the retaliation hit 160 ms after the trigger.
    a = pulse(t, .26, .41)
    rise = ease(t/.26)
    x, y = 151, 209
    corona(f, x, y, 116*rise, 32*rise, t, pulse(t, .15, .55), .71)
    u = np.linspace(0, 1, 120)
    h = rise*(179+12*sin(pi*t))
    stamp(f, glow(AMBER), x, y-h*.43, 142, a, 210)
    for i in range(3):
        theta = tau*(i/3+u*.6+t*.86)
        radius = (88-43*u)*rise
        path = np.column_stack((x+radius*np.cos(theta), y-h*u+radius*.19*np.sin(theta)))
        brush(f, path, 21, a, True)
    light(f, x, y-64*rise, 123, pulse(t, .26, .32), AMBER)
    scatter(f, (t-.09)/.91, x, 137, 139, 111, 94, 42, True)


def reprisal(f, t):
    # The small eclipse spins up behind the shoulders before the crest is released.
    a = ease(t/.65)
    r = 79*(.42+.58*a)
    stamp(f, glow(RED), 113, 112, 218, a, 213)
    corona(f, 113, 109, r, r, t, a, opening=True)
    for i in (-1, 1):
        theta = pi*t+(i+1)*pi/2+.76
        light(f, 113+r*cos(theta), 109+r*sin(theta), 37, a, AMBER, 27)
    scatter(f, t, 113, 112, 106, 102, 67, 78, True, True)


def crimson_wave(f, t):
    # A rolling wall of fire. The outer front is at full reach on contact.
    a = ease((1-t)/.79)
    x, y = 77+16*t, 155+10*t
    rx, ry = 111-39*t*t, 103-19*t*t
    corona(f, x, y, rx, ry, t, a, .59, True)
    u = np.linspace(0, 1, 126)
    # The lower curl turns back into the core as the front breaks.
    theta = -1.68+u*(5.6+1.3*t)+t*.69
    r = 1-.79*u**2
    xx = x+13+rx*r*np.cos(theta)
    yy = y+14+ry*r*np.sin(theta)
    brush(f, np.column_stack((xx, yy)), 26*(1-.56*t), a, True)
    light(f, xx[43], yy[43], 75, a, AMBER, 8)
    scatter(f, t, 137, 155, 109, 137, 100, 33, True)


def coronation(f, t):
    x, y = 154, 256
    a = ease(t/.43)
    rise = ease((t-.08)/.58)
    r = 117*(.49+.51*rise)
    stamp(f, glow(RED), x, 155, 298, a, 301)
    corona(f, x, y, 119, 33, t, a, .61)
    corona(f, x, 161, r, r, t, a, .88)
    stamp(f, CROWN, x, 184-99*rise+6*sin(11*t), 159+32*rise, a, 141)
    embers(f, t, x, y, 133, a, 89)
    light(f, x, 116-26*rise, 61, a, AMBER, 30)


def edge(f, t):
    # A reflection sliding along the blade, without a sawtooth outline.
    a = ease(t/.66)
    stamp(f, glow(RED), 95, 56, 189, a, 61)
    u = np.linspace(0, 1, 80)
    path = np.column_stack((13+164*u, 56+6*np.sin(pi*u)*cos(t*pi)))
    brush(f, path, 13, a, True)
    light(f, 28+t*136, 56, 43, a, AMBER)
    scatter(f, t, 96, 56, 82, 35, 46, 68, True, True)


def dominion_burst(f, t):
    # The crown's eclipse detonates into a solar shockwave. Uncover the targets
    # from the centre out, while the hot edge and embers linger on the ground.
    x, y = 190, 284
    a = ease((1-t)/.67)
    rise = 1-(1-min(1, t/.48))**3
    stamp(f, RIFT, x, y, 341, a*.79, 126-36*t)
    corona(f, x, y, 148, 43, t, a, .47)
    r = 70+60*rise
    cy = y-74-51*rise
    corona(f, x, cy, r, r, t, a, .92*ease(1-t/.56))
    stamp(f, glow(RED), x, cy, 340, a, 296)
    stamp(f, glow(AMBER), x, cy, 295, a, 238)
    # Broad, short-lived flare across the impact axis.
    stamp(f, glow(HEAT), x, cy+12, 369, a, 46)
    for side in (-1, 1):
        u = np.linspace(0, 1, 130)
        theta = pi*(.41-u*1.37-.6*t)
        reach = r*(1.03-.57*u**3)
        path = np.column_stack((x+side*reach*np.cos(theta), cy+reach*np.sin(theta)))
        brush(f, path, 19, a, True)
    light(f, x, cy, 149, ease((.58-t)/.5), AMBER, 12)
    scatter(f, t, x, 176, 172, 144, 176, 94, True)


def dominion(f, t):
    # The crown and eclipse sit above the separately timed Blood Debt aura.
    a = .83+.14*cos(t*tau)
    stamp(f, glow(RED), 128, 106, 234, a, 208)
    r = 85+3*sin(t*tau)
    corona(f, 128, 113, r, r, t, a, .62)
    stamp(f, CROWN, 128, 51+6*sin(t*tau), 119, a, 88)
    embers(f, t, 128, 190, 100, .91, 34)


def draeven():
    bake('draeven-s1-loop', (222, 208), 19, debt, True)
    bake('draeven-s1-eruption', (302, 274), 20, eruption)
    bake('draeven-s2-charge', (226, 232), 20, reprisal)
    bake('draeven-s2-wave', (256, 316), 18, crimson_wave)
    bake('draeven-ult-body', (308, 318), 33, coronation)
    bake('draeven-ult-sword', (190, 112), 12, edge)
    bake('draeven-ult-impact', (380, 365), 25, dominion_burst)
    bake('draeven-ult-dominion', (256, 236), 32, dominion, True)


if __name__ == '__main__':
    vaelric()
    draeven()
