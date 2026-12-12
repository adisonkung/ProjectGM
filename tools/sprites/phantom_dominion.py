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
# Moonlit feather highlights use the source raven's blue channel for the midtones.
r, g, b, alpha = ART.crop((0, 0, 637, 592)).split()
RAVEN = Image.merge('RGBA', (b, g.point(lambda v: min(255, v*1.34)), r.point(lambda v: min(255, v*1.55)), alpha))
CROWN = ART.crop((637, 0, 1254, 571))
RIFT = ART.crop((625, 678, 1254, 1146))
INK, IRIS = (19, 8, 68), (107, 178, 255)
VIOLET, MOON = (144, 78, 255), (249, 253, 255)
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


def light(f, x, y, r, a, color=IRIS, angle=0):
    stamp(f, glow(color), x, y, r*2, a)
    stamp(f, glow((255, 254, 230)), x, y, r*.87, a)
    if r >= 8:
        for turn in [angle, angle+90]:
            stamp(f, glow(MOON if color in (IRIS, VIOLET) else HEAT), x, y, r*2, a, r*.16, turn)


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
        INK, (65, 31, 159), VIOLET, (157, 175, 255), MOON)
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
    """One silver leading edge, a silk afterimage and a travelling point of light."""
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
            light(f, *path[-1], width*2, pulse(age/.52), VIOLET, -24)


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
        color = AMBER if fire else (VIOLET if i%2 else IRIS)
        if i%4 == 0:
            light(f, px, py, size*1.5, a, color)
        else:
            angle = -180/pi*(rad+spin*q*q)
            length = size*(2.7-1.6*q)
            stamp(f, glow(color), px, py, length*1.45, a, size*1.32, angle)
            stamp(f, glow(HEAT if fire else MOON), px, py, length, a, size*.61, angle)


def spiral(f, phase, x, y, rx, height, a, count=47):
    rng = Random(13)
    for i in range(count):
        q = (phase+rng.random()) % 1
        theta = tau*(.57*q+rng.random())
        radius = rx*rng.uniform(.54, 1)
        size = rng.uniform(5, 14)
        px, py = x+radius*cos(theta), y+.14*rx*sin(theta)-height*q
        level = sin(pi*q)*a
        if i%3:
            light(f, px, py, size, level, IRIS)
        else:
            stamp(f, glow(VIOLET), px, py, size, level, 2.3*size, 32*sin(theta))


def moon_mist(f, phase, x, y, rx, a):
    # The orbit lifts into a pair of trailing veils, always open over the face.
    stamp(f, glow(INK), x, y, rx*2.23, a, 71)
    stamp(f, glow(VIOLET), x, y-4, rx*2.2, a, 48)
    u = np.linspace(0, 1, 110)
    for side in (-1, 1):
        theta = tau*(phase+.5*u)+side*1.4
        xx = x+side*rx*(.88*np.sin(pi*u*.93-.39)+.09*np.sin(theta))
        yy = y+side*11*np.sin(pi*u*2)-u**2*(114+24*cos(tau*phase+side))
        brush(f, np.column_stack((xx, yy)), 5.5, a*.72)
        light(f, xx[60], yy[60], 13, a, IRIS)
        for j in range(6):
            q = (phase+j/6) % 1
            px, py = x+side*rx*(.67+.24*sin(pi*q)), y-115*q
            stamp(f, glow(IRIS), px, py, 18, .72*sin(pi*q)*a, 58, side*28*cos(pi*q))


def bake(name, size, count, draw, loop=False):
    w, h = size
    strip = Image.new('RGBA', (w*count, h))
    for i in range(count):
        f = Image.new('RGBA', size)
        draw(f, i/(count if loop else count-1))
        strip.paste(f, (i*w, 0))
    strip.save(OUT / ('fx-'+name+'.png'), compress_level=5)


def crossing(f, t):
    # The raven's beak leads the dash. Its wake continues in the opposite direction.
    u = np.linspace(0, 1, 80)
    for i in range(3):
        y = 92+(i-1)*26*np.sin(pi*u)+11*np.sin(i+u*6-t*tau)
        brush(f, np.column_stack((15+164*u, y)), 4 if i else 9, .76)
    stamp(f, RAVEN, 154, 85-3*sin(t*tau), 199, 1, 137+18*sin(t*tau))
    for i in range(27):
        q = (i*.61+t) % 1
        light(f, 214-193*q, 92+sin(i*9+q*3)*54*q, 8, sin(q*pi), IRIS if i%2 else VIOLET)


def contact(f, t):
    for i, (p, q) in enumerate([((26, 157), (127, 21)), ((32, 29), (122, 160)), ((14, 101), (143, 74))]):
        slash(f, (t-i*.125)/.75, p, (77, 92), q, 8)
    light(f, 77, 92, 59, pulse(t, .26, .33), IRIS, 26)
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
    light(f, 136, 88, 52+9*hit, pulse(t, .18, .22), IRIS, 36-64*hit)
    scatter(f, t, 136, 88, 122, 76, 51+hit*15, 45+hit)


def retreat(f, t):
    r = 93*(.92-.68*ease(t))
    a = ease(t/.36)
    moon_mist(f, t*.68, 114, 181, 92, a)
    stamp(f, glow(VIOLET), 114, 123, 2.2*r, a, 195)
    for side in (-1, 1):
        slash(f, .72*t, (114+side*35, 192), (114+side*r*.92, 109),
              (114-side*27, 27), 10)
    spiral(f, t, 114, 184, r, 156, a)
    light(f, 114, 119, 72, ease((t-.52)/.48), IRIS)


def vanish(f, t):
    # 6-frame gathering, 12 frames of breathing, 10 of collapse, 6 of return.
    i = round(t*33)
    returning = i >= 28
    phase = (i-6)/12
    q = (i-18)/9
    a = ease((i+1)/7)*ease((28-i)/5)
    if returning:
        a = 1-ease((i-28)/5)
    open_wing = (.43+.53*a+.04*sin(phase*tau))
    x, y = 125, 174
    stamp(f, glow(VIOLET), x, 121, 224, a, 210)
    moon_mist(f, phase, x, y, 103, a)
    spiral(f, phase, x, y, 107, 163, a, count=72)
    if returning:
        scatter(f, (i-27)/6, x, 113, 101, 83, 63, 82)
    else:
        px = 116+46*ease(q)
        stamp(f, RAVEN, px, 99-12*sin(tau*phase)-21*ease(q),
              187*open_wing, a, 140*open_wing+16*cos(tau*phase), -12+9*sin(tau*phase))
    light(f, x, 120, 57, a*(.44+.53*ease(q)), IRIS)
    if 0 < q < 1:
        slash(f, q, (36, 187), (153, 104), (197, 21), 14)


def shadow_stream(f, t, index):
    # Animated texture phase repeats in 240 ms independently of the outward reveal.
    # Leave space around the central victim when six trails overlap. Loose
    # feathers carry the direction while the thin core appears in short bursts.
    rng = Random(84+index)
    for i in range(14):
        q = (t+rng.random()) % 1
        x = 23+191*q
        y = 39+rng.uniform(-19, 19)*sin(pi*q)+5*sin(7*q+i)
        a = sin(pi*q)
        if i % 3:
            length = rng.uniform(10, 37)
            angle = 9*sin(6*q+i)
            stamp(f, glow(VIOLET if i%2 else IRIS), x, y, 1.6*length, a, 13, angle)
            stamp(f, glow(MOON), x, y, length, a*.77, 4, angle)
        else:
            u = np.linspace(0, 1, 32)
            path = np.column_stack((x+(u-.5)*29, y+4*np.sin(pi*u)+u*9*sin(6*q+index)))
            brush(f, path, 3, a*.86)
    for i in range(16):
        q = (t+i*.36) % 1
        light(f, 22+186*q, 39+20*sin(i*7+5*q), 7, sin(pi*q), VIOLET if i%2 else IRIS)


def funeral(f, t):
    ms = round(t*59)*40
    x, y = 126, 120
    for i, beat in enumerate([0, 180, 360, 580, 820, 1050]):
        age = (ms-beat)/455
        if age < 0:
            continue
        angle = [2.44, .84, 1.44, -.3, .34, 1.92][i]
        dx, dy = 102*cos(angle), 103*sin(angle)
        slash(f, .12+.88*age, (x-dx, y-dy), (x+13*sin(angle), y-13*cos(angle)),
              (x+dx, y+dy), 10)
    # A pair of rotating crescents holds the six hits together, then converges.
    power = ease(ms/970)*ease((2280-ms)/335)
    r = 38+49*ease(ms/1680)-64*ease((ms-1840)/340)
    for side in (-1, 1):
        u = np.linspace(0, 1, 112)
        theta = 2.76*u+ms*.0027
        xx = x+side*r*np.cos(theta)
        yy = y+side*r*.84*np.sin(theta)
        brush(f, np.column_stack((xx, yy)), 8, power)
        light(f, xx[-1], yy[-1], 21, power, IRIS)
    scatter(f, (ms-1000)/1010, x, y, 111, 105, 93, 32, reverse=True)
    light(f, x, y, 25+35*ease((ms-1450)/555), ease((2380-ms)/400), IRIS, 23)


def execution(f, t):
    # Two scything wings close on the 160 ms hit and unravel into starlight.
    q = t*12/4
    x, y = 154, 140
    a = pulse(t, .31, .39)
    stamp(f, glow(VIOLET), x, y, 282, a, 225)
    for side in (-1, 1):
        slash(f, q*.78, (x+side*117, 46), (x+side*98, 160), (x, y), 13)
        slash(f, (q-.79)/2.21, (x-side*122, 172), (x+side*61, 127),
              (x+side*123, 26), 21)
    stamp(f, glow(IRIS), x, 208, 244*ease(q), a, 47)
    scatter(f, (q-.74)/2.01, x, y-13, 139, 94, 96, 41)
    light(f, x, y, 134, pulse(q/2.35, .425, .435)**3, IRIS, 16)


def vaelric():
    bake('vaelric-s1-main', (160, 164), 8,
         lambda f, t: scatter(f, t, 80, 82, 71, 64, 56, 5))
    bake('vaelric-s1-loop', (262, 177), 12, crossing, True)
    bake('vaelric-s1-impact', (154, 184), 16, contact)
    for i in range(3):
        bake(f'vaelric-s2-impact-{i+1}', (276, 184), 16, lambda f, t: requiem(f, t, i))
    bake('vaelric-ult-retreat', (228, 216), 10, retreat)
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
