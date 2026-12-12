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
RAVEN = ART.crop((0, 0, 637, 592))
CROWN = ART.crop((637, 0, 1254, 571))
SPIRES = ART.crop((0, 592, 619, 1254))
RIFT = ART.crop((625, 678, 1254, 1146))
INK, WINE, ROSE = (25, 5, 41), (144, 1, 47), (255, 14, 87)
VIOLET, MOON = (123, 49, 234), (255, 227, 255)
COAL, RED, AMBER, HEAT = (37, 8, 14), (234, 9, 14), (255, 103, 12), (255, 242, 169)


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


def light(f, x, y, r, a, color=ROSE, angle=0):
    stamp(f, glow(color), x, y, r*2, a)
    stamp(f, glow((255, 254, 230)), x, y, r*.87, a)
    if r >= 8:
        for turn in [angle, angle+90]:
            stamp(f, glow(MOON if color in (ROSE, VIOLET) else HEAT), x, y, r*2, a, r*.16, turn)


def brush(f, path, radius, a, fire=False, rough=0, seed=0):
    """Paint a tapered blade, with ember or violet fringes on the trailing edge."""
    if a < .01:
        return
    velocity = np.gradient(path, axis=0)
    normal = np.column_stack((-velocity[:, 1], velocity[:, 0]))
    normal /= np.maximum(.001, np.linalg.norm(normal, axis=1, keepdims=True))
    u = np.linspace(0, 1, len(path))
    width = radius*np.sin(pi*u)**.76*(.46+.98*u)
    ragged = rough*(.28*np.sin(71*u+seed)+.24*np.sin(117*u-seed)+.15*np.sin(213*u))
    margin = int(2.4*radius)+5
    low = np.floor(path.min(axis=0)).astype(int)-margin
    high = np.ceil(path.max(axis=0)).astype(int)+margin
    layer = Image.new('RGBA', tuple((high-low)*2))
    pen = ImageDraw.Draw(layer)
    palette = (COAL, RED, AMBER, HEAT) if fire else (INK, WINE, ROSE, MOON)
    for i, (shift, size) in enumerate([(-.46, 1.20), (-.16, .99), (.15, .56), (.32, .19)]):
        offset = width*(shift + ragged*(1-i/3))
        band = width*size
        outer = path+normal*(offset+band)[:, None]
        inner = path+normal*(offset-band)[:, None]
        polygon = (np.vstack([outer, inner[::-1]])-low)*2
        pen.polygon([tuple(point) for point in np.rint(polygon).astype(int)],
                    fill=(*palette[i], round(255*min(a, 1))))
    part = layer.resize(tuple(high-low), Image.Resampling.LANCZOS)
    f.alpha_composite(part.filter(ImageFilter.GaussianBlur(radius*.37)), tuple(low))
    f.alpha_composite(part, tuple(low))


def slash(f, t, start, mid, end, width, seed, fire=False, strength=1):
    """The tip crosses the contact point first. The wake then narrows and breaks apart."""
    if not 0 < t < 1:
        return
    start, mid, end = np.array([start, mid, end], dtype=float)
    bend = mid-(start+end)*.5
    along = end-start
    rng = Random(seed)
    for i in range(9):
        age = t if not i else t-rng.uniform(.02, .11)
        if age <= 0:
            continue
        head = 1-(1-min(1, age/.46))**1.85
        tail = ease((age-.087)/.913)
        if i:
            tail = max(tail, rng.uniform(0, .68))
            head = min(head, tail+rng.uniform(.21, .64))
        if head-tail < .01:
            continue
        u = np.linspace(tail, head, 72)
        k = 4*u*(1-u)
        path = start+np.outer(u, along)+np.outer(k, bend)
        if i:
            drift = rng.uniform(-1.9, 1.9)*width*(.45+age)+np.sin(19*u+t*12+i)*2
            path += np.outer(k*drift, np.array((-along[1], along[0]))/np.linalg.norm(along))
        r = width*(1-.64*age)*(rng.uniform(.045, .23) if i else 1)
        brush(f, path, r, pulse(age, .105, .41)*strength*(.62 if i else 1), fire, .84, seed+t*15)
        if not i:
            light(f, *path[-1], width*1.45, pulse(age/.49)*strength, AMBER if fire else ROSE)


def scatter(f, t, x, y, rx, ry, n, seed, fire=False, reverse=False):
    """Seed each shard once. Carry its velocity, spin and gravity through the strip."""
    rng = Random(seed)
    for i in range(n):
        q = (t-rng.uniform(0, .18))/.82
        rad = rng.random()*tau
        size = rng.uniform(3, 12)
        speed = rng.uniform(.32, 1)
        spin = rng.uniform(-4, 4)
        if not 0 < q < 1:
            continue
        reach = speed*(1-(1-q)**3)
        if reverse:
            reach = speed*(1-q*q)
        px = x+rx*cos(rad)*reach
        py = y+ry*(sin(rad)*reach+.52*q*q-.38*q)
        a = pulse(q, .085, .37)
        if i%3 == 0:
            light(f, px, py, size, a, AMBER if fire else ROSE)
        else:
            color = ((COAL, RED, HEAT, AMBER) if fire else (INK, VIOLET, ROSE, MOON))[i%4]
            angle = rad+spin*q*q
            length = size*(1.5-q)
            v = np.array([cos(angle), sin(angle)])*length
            w = np.array([-v[1], v[0]])*.21
            p = np.array([px, py])
            points = [tuple(z) for z in [p-v, p+w, p+.54*v, p-w]]
            ImageDraw.Draw(f).polygon(points, (*color, round(a*255)))


def spiral(f, phase, x, y, rx, height, a, fire=False, count=47):
    rng = Random(13)
    for i in range(count):
        q = (phase+rng.random()) % 1
        theta = tau*(.57*q+rng.random())
        radius = rx*rng.uniform(.54, 1)
        size = rng.uniform(5, 14)
        px, py = x+radius*cos(theta), y+.14*rx*sin(theta)-height*q
        level = sin(pi*q)*a
        if i%3:
            light(f, px, py, size, level, AMBER if fire else ROSE)
        else:
            stamp(f, glow(RED if fire else VIOLET), px, py, size, level, 2.3*size, 32*sin(theta))


def eddy(f, phase, x, y, rx, ry, a, fire=False, tilt=0):
    for i in range(3):
        u = np.linspace(0, 1, 64)
        theta = tau*(phase+i/3+u*.318)
        radius = rx*(.87+.12*u+.032*np.cos(6*theta))
        xx = x+radius*np.cos(theta)
        yy = y+ry*np.sin(theta)+tilt*(u-.5)
        brush(f, np.column_stack((xx, yy)), rx*.056, a, fire, .9, i+phase*tau)
        light(f, xx[-1], yy[-1], rx*.12, a, AMBER if fire else VIOLET)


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
    for i in range(5):
        y = 92+(i-2)*14*np.sin(pi*u)+8*np.sin(i+u*8-t*tau)
        brush(f, np.column_stack((15+164*u, y)), 3 if i else 8, .76, seed=i+t*tau)
    stamp(f, RAVEN, 154, 85-3*sin(t*tau), 199, 1, 137+18*sin(t*tau))
    for i in range(27):
        q = (i*.61+t) % 1
        light(f, 214-193*q, 92+sin(i*9+q*3)*54*q, 8, sin(q*pi), ROSE if i%2 else VIOLET)


def contact(f, t):
    for i, (p, q) in enumerate([((26, 157), (127, 21)), ((32, 29), (122, 160)), ((14, 101), (143, 74))]):
        slash(f, (t-i*.125)/.75, p, (77, 92), q, 11, 5+i)
    light(f, 77, 92, 59, pulse(t, .26, .33), ROSE, 26)
    scatter(f, t, 77, 92, 65, 76, 47, 9)


def requiem(f, t, hit):
    # Opposite sweeps at 250 ms spacing. The third folds around the marked targets.
    primary = [((26, 150), (194, 96), (98, 14)),
               ((44, 22), (201, 108), (61, 161)),
               ((34, 91), (116, 127), (247, 29))]
    echo = [((18, 94), (112, 120), (236, 61)),
            ((51, 155), (143, 92), (225, 19)),
            ((56, 20), (176, 66), (220, 161))]
    slash(f, .095+.905*t, *primary[hit], 22+hit*2, 16+hit)
    slash(f, (t-.06)/.94, *echo[hit], 13, 21+hit)
    if hit == 2:
        slash(f, (t-.13)/.87, (232, 127), (92, 83), (169, 21), 19, 49)
    light(f, 136, 88, 52+9*hit, pulse(t, .18, .22), ROSE, 36-64*hit)
    scatter(f, t, 136, 88, 122, 76, 51+hit*15, 45+hit)


def retreat(f, t):
    r = 93*(.92-.68*ease(t))
    a = ease(t/.36)
    eddy(f, t*.68, 114, 181, 92, 16, a)
    stamp(f, glow(VIOLET), 114, 123, 2.2*r, a, 195)
    for side in (-1, 1):
        slash(f, .72*t, (114+side*35, 192), (114+side*r*.92, 109),
              (114-side*27, 27), 17, 61+side)
    spiral(f, t, 114, 184, r, 156, a)
    light(f, 114, 119, 72, ease((t-.52)/.48), ROSE)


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
    eddy(f, phase, x, y, 103, 18, a)
    spiral(f, phase, x, y, 107, 163, a, count=72)
    if returning:
        scatter(f, (i-27)/6, x, 113, 101, 83, 63, 82)
    else:
        px = 116+46*ease(q)
        stamp(f, RAVEN, px, 99-12*sin(tau*phase)-21*ease(q),
              187*open_wing, a, 140*open_wing+16*cos(tau*phase), -12+9*sin(tau*phase))
    light(f, x, 120, 57, a*(.44+.53*ease(q)), ROSE)
    if 0 < q < 1:
        slash(f, q, (36, 187), (153, 104), (197, 21), 20, 46)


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
            stamp(f, glow(VIOLET if i%2 else ROSE), x, y, 1.6*length, a, 13, angle)
            stamp(f, glow(MOON), x, y, length, a*.77, 4, angle)
        else:
            u = np.linspace(0, 1, 32)
            path = np.column_stack((x+(u-.5)*29, y+4*np.sin(pi*u)+u*9*sin(6*q+index)))
            brush(f, path, 3, a*.86, seed=i)
    for i in range(16):
        q = (t+i*.36) % 1
        light(f, 22+186*q, 39+20*sin(i*7+5*q), 7, sin(pi*q), VIOLET if i%2 else ROSE)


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
              (x+dx, y+dy), 14, 92+i)
        # Each wound contracts into the execution star during the silence.
        end = 1-ease((ms-1930)/410)
        length = (.48+.24*ease((ms-1190)/600)+.06*sin(ms*.012+i))*end
        u = np.linspace(-1, 1, 32)
        path = np.column_stack((x+u*length*dx, y+u*length*dy))
        brush(f, path, 3.4, .82*end, seed=i)
        light(f, x+dx*length, y+dy*length, 10, end, VIOLET)
    scatter(f, (ms-1000)/1010, x, y, 111, 105, 93, 32, reverse=True)
    light(f, x, y, 25+35*ease((ms-1450)/555), ease((2380-ms)/400), ROSE, 23)


def execution(f, t):
    # Damage is 160 ms into this clip. Inward arcs collapse, then explode radially.
    q = t*12/4
    x, y = 154, 140
    a = pulse(t, .31, .39)
    stamp(f, glow(VIOLET), x, y, 282, a, 225)
    for i in range(6):
        angle = tau*(i/6+.058)
        dx, dy = 130*cos(angle), 103*sin(angle)
        slash(f, q*.77, (x+dx, y+dy), (x+.56*dx-.2*dy, y+.56*dy+.2*dx),
              (x, y), 14, i+63)
        slash(f, (q-.84)/1.92, (x, y), (x+.51*dx+.18*dy, y+.51*dy-.18*dx),
              (x+dx, y+dy), 20, i+25)
    stamp(f, glow(ROSE), 154, 208, 244*ease(q), a, 47)
    for i in (-1, 1):
        slash(f, (q-.53)/2.19, (x-121*i, 158), (x, 204), (x+128*i, 123),
              11, 87+i, strength=.78)
    scatter(f, (q-.74)/2.01, x, y-13, 139, 94, 93, 41)
    light(f, x, y, 127, pulse(q/2.35, .425, .435)**3, ROSE, 16)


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


def coals(f, t, x, y, radius, a, n=13):
    # Fragments orbit the feet at different heights, bobbing without a seam.
    for i in range(n):
        angle = (i/n+t)*tau
        px = x+radius*cos(angle)
        py = y+radius*.21*sin(angle)-16*(1+sin(i*14+2*tau*t))
        size = 7+3*cos(i*5)
        stamp(f, SPIRES, px, py, size*1.78, a, size*2.35, 25*sin(angle))
        light(f, px, py+size*.64, size*1.12, a, AMBER)


def debt(f, t):
    x, y = 111, 168
    stamp(f, glow(RED), x, y-16, 192, .86, 109)
    stamp(f, RIFT, x, y-2, 157, .83, 66)
    eddy(f, t, x, y, 91, 21, .9, True)
    coals(f, t, x, y-4, 78, .96, 9)
    for side in (-1, 1):
        h = 64+17*sin(t*tau+side)
        stamp(f, SPIRES, x+side*64, y-h*.36, 57, .89, h, -side*22)
    spiral(f, t, x, y, 84, 125, .94, True, 28)


def eruption(f, t):
    # Blood Debt retaliates 160 ms (five frames) after the threshold hit.
    a = pulse(t, .26, .41)
    stamp(f, RIFT, 151, 201, 282, pulse(t, .16, .49), 119)
    for i in (-1, 1, 0):
        q = t-abs(i)*.042
        h = (220-91*abs(i))*ease(q/.26)*(1-.31*ease((q-.41)/.59))
        stamp(f, SPIRES, 151+76*i, 209-h*.388, 180-66*abs(i), a, h, -19*i)
    light(f, 151, 183, 113, pulse(t, .26, .31), AMBER)
    scatter(f, (t-.09)/.91, 151, 153, 137, 109, 96, 42, True)


def reprisal(f, t):
    x, y = 113, 183
    a = ease(t/.65)
    stamp(f, RIFT, x, y, 190, .74*a, 81)
    stamp(f, glow(RED), x, 119, 192, a, 198)
    for i in range(3):
        u = np.linspace(0, 1, 78)
        phase = tau*(i/3+u*.63+1.32*t)
        radius = 89*(1-u*.62)*(.52+.48*a)
        xx = x+radius*np.cos(phase)
        yy = y-135*u*a+radius*.23*np.sin(phase)
        brush(f, np.column_stack((xx, yy)), 8, a*.89, True, 1, i+t*18)
    light(f, x, 72, 59, a*a, AMBER, -20)
    scatter(f, t, x, 91, 103, 81, 66, 78, True, True)


def crimson_wave(f, t):
    # The near edge is already fully extended on contact. Peel it away from above.
    a = ease((1-t)/.79)
    stamp(f, glow(RED), 141, 158, 171, a, 287)
    for i in range(5):
        u = np.linspace(ease(t)*.91, 1, 85)
        x = 46+4*u+(130-13*i)*np.sin(pi*u)+11*np.sin(13*u+13*t+i)
        y = 25+266*u+16*cos(i*2+t*5)
        brush(f, np.column_stack((x, y)), (28-4*i)*(1-.64*t), a, True, .93, i+t*23)
    slash(f, .19+.81*t, (25, 75), (190, 159), (39, 251), 26, 24, True)
    light(f, 142, 157, 93, ease((.55-t)/.55), AMBER, 12)
    scatter(f, t, 138, 157, 101, 125, 86, 33, True)


def coronation(f, t):
    x, y = 154, 256
    a = ease(t/.43)
    raise_up = ease((t-.08)/.58)
    stamp(f, glow(RED), x, 155, 294, a, 286)
    stamp(f, RIFT, x, y, 262, a, 111)
    stamp(f, CROWN, x, 182-98*raise_up+8*sin(11*t), 167+28*raise_up, a, 137)
    eddy(f, t*1.67, x, y, 129, 24, a, True)
    coals(f, t, x, y-8, 121, a)
    spiral(f, t*1.9, x, y, 135, 212, a, True, 77)
    for i in (-1, 1):
        for j in range(3):
            q = (t*1.65+j/3) % 1
            px = x+i*(84+j*13)
            h = 63+121*q
            stamp(f, glow(AMBER if j == 1 else RED), px, y-h/2, 31, a*sin(pi*q), h*1.4)
    light(f, x, 116-26*raise_up, 66, a, AMBER, 30)


def edge(f, t):
    a = ease(t/.66)
    stamp(f, glow(RED), 95, 56, 189, a, 65)
    for side in [-1, 1]:
        u = np.linspace(0, 1, 55)
        path = np.column_stack((15+162*u, 56+side*(22-15*t)*np.sin(t*9+u*7)*np.sin(pi*u)))
        brush(f, path, 9, a, True, 1, t*16)
    light(f, 28+t*136, 56, 38, a, AMBER)
    scatter(f, t, 96, 56, 82, 35, 41, 68, True, True)


def dominion_burst(f, t):
    # Full-size floor break on contact. Three overlapping spire fans collapse
    # at separate rates, leaving a glowing rim and independently falling debris.
    x, y = 190, 284
    stamp(f, RIFT, x, y, 356, ease((1-t)/.5), 144-38*t)
    stamp(f, glow(RED), x, 201, 342, ease((.91-t)/.58), 327)
    for i in [-1, 1, 0]:
        q = t+.14*abs(i)+.03*i
        a = ease((.86-q)/.55)
        h = (284-94*abs(i))*(.85+.15*sin(q*pi*3))*(1-.74*ease((q-.27)/.6))
        stamp(f, SPIRES, x+i*(88+8*sin(9*t)), y-.39*h, 272-113*abs(i), a, h, -i*16)
    for i in [-1, 1]:
        slash(f, .17+.83*t, (x, y), (x+142*i, 206), (x+115*i, 47), 19, 38+i, True)
    light(f, x, y-34, 121, ease((.52-t)/.42), AMBER)
    scatter(f, t, x, 178, 171, 139, 157, 94, True)
    # Lift and rain down the ejected pieces of obsidian.
    rng = Random(42)
    for i in range(46):
        dx = rng.uniform(-163, 163)
        height = rng.uniform(60, 231)
        size = rng.uniform(5, 27)
        px = x+dx*(1-(1-t)**3)
        py = y-4*t*(1-t)*height
        stamp(f, SPIRES, px, py, size, pulse(t, .22, .58), size*1.32, i*50+t*240)


def dominion(f, t):
    # Stacks behind Blood Debt. Keep the lower half clear for its orbit.
    a = .83+.14*cos(t*tau)
    stamp(f, glow(RED), 128, 105, 196, a, 182)
    stamp(f, CROWN, 128, 50+6*sin(t*tau), 106, a, 81)
    for side in [-1, 1]:
        h = 102+22*cos(t*tau+side)
        stamp(f, SPIRES, 128+side*67, 189-h*.44, 93, .72, h, -side*21)
        u = np.linspace(0, 1, 78)
        theta = tau*(u*.59+t)
        path = np.column_stack((128+side*(61+19*np.cos(theta)+6*np.sin(theta*3)),
                                198-151*u+9*np.sin(theta)))
        brush(f, path, 5, a, True, 1, t*tau)
    spiral(f, t, 128, 191, 107, 168, .9, True, 34)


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
