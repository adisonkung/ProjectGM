"""Bake Elira and Lucien's skill strips. Requires NumPy and Pillow, then npm run sprites:optimize."""
import json
from functools import lru_cache
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/sprites'
ART = Image.open(ROOT / 'assets/generated/hearth-miracle/crests.png').convert('RGBA')
SUN = ART.crop((0, 0, 628, 594))
DOME = ART.crop((627, 0, 1254, 566))
WING = ART.crop((1, 624, 315, 1214))
CROSS = ART.crop((680, 599, 1202, 1253))
HEADS = json.loads(Path(__file__).with_name('lucien_report.json').read_text())['staffHead']
GOLD, SKY, IVORY = (255, 153, 22), (23, 179, 255), (255, 249, 200)
RUBY, ASH, FIRE = (225, 0, 43), (22, 10, 38), (255, 86, 32)


def ease(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def pulse(t, peak=.22, hold=.55):
    return ease(t/peak)*ease((1-t)/(1-hold))


def stamp(f, art, x, y, w, a=1, h=None, angle=0):
    if a < .008 or w < 1:
        return
    h = h if h is not None else w * art.height / art.width
    part = art.resize((round(w), max(1, round(h))), Image.Resampling.BICUBIC)
    if angle:
        part = part.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    if a < 1:
        part.putalpha(part.getchannel('A').point(lambda p: round(a*p)))
    f.alpha_composite(part, (round(x-part.width/2), round(y-part.height/2)))


@lru_cache(None)
def glow(color):
    y, x = np.mgrid[-48:49, -48:49] / 48
    im = Image.new('RGBA', (97, 97), color)
    im.putalpha(Image.fromarray(np.uint8(255 * np.maximum(0, 1 - np.hypot(x, y))**2)))
    return im


def flash(f, x, y, r, a, color=GOLD):
    stamp(f, glow(color), x, y, 2*r, a)
    stamp(f, glow(IVORY), x, y, .88*r, a)
    stamp(f, glow((255, 255, 255)), x, y, r*1.87, a, h=r*.14)
    stamp(f, glow(IVORY), x, y, .12*r, a, h=r*2.5)


def motes(f, t, x, y, rx, height, count, a, color, *, seed=34, inward=False, heal=False):
    """Staggered birth phases. A whole cycle returns all particles to the same pose."""
    rng = Random(seed)
    for i in range(count):
        q = (rng.random()+t) % 1
        phase = tau*(rng.random()+q*.41)
        radius = rx*rng.uniform(.5, 1)*(1-.92*q if inward else 1)
        px = x + radius*cos(phase)
        py = y - q*height + .11*rx*sin(phase)
        size = rng.uniform(4, 12)
        opacity = a*sin(pi*q)**1.4
        if heal and i % 4 == 0:
            for angle in (0, 90):
                stamp(f, glow(color), px, py, size*2.1, opacity, size, angle)
                stamp(f, glow(IVORY), px, py, size*1.46, opacity, size*.51, angle)
        elif i % 3:
            flash(f, px, py, size, opacity, color)
        else:
            stamp(f, glow(color), px, py, size, opacity, size*2.3, -27*cos(phase))


def ribbon(f, x, y, width, color, a, blur=2):
    """A varying-width brush swept along the sampled flight path."""
    if a < .015:
        return
    p = np.stack([x, y], axis=1)
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], axis=1)
    n /= np.maximum(.01, np.linalg.norm(n, axis=1, keepdims=True))
    n *= width[:, None]
    low = np.floor(p.min(axis=0) - width.max() - 3*blur - 1).astype(int)
    high = np.ceil(p.max(axis=0) + width.max() + 3*blur + 1).astype(int)
    layer = Image.new('RGBA', tuple(2*(high-low)))
    pen = ImageDraw.Draw(layer)
    for scale, c, amount in [(1, color, .87), (.36, IVORY if color != ASH else RUBY, 1)]:
        shape = np.vstack([p+n*scale, (p-n*scale)[::-1]])
        pen.polygon([tuple(pt) for pt in np.rint(2*(shape-low)).astype(int)],
                    fill=(*c, round(min(1, a*amount)*255)))
    part = layer.resize(tuple(high-low), Image.Resampling.LANCZOS)
    f.alpha_composite(part.filter(ImageFilter.GaussianBlur(blur)), tuple(low))
    f.alpha_composite(part, tuple(low))


def helix(f, t, x, y, rx, height, a, colors, inward=False):
    # The head accelerates upwards and the tapered tail follows the same helix.
    for i, color in enumerate(colors):
        q = t*1.57 - i*.047
        if not 0 < q < 1.47:
            continue
        u = np.linspace(max(0, q-.49), min(1, q), 90)
        angle = tau*(u*1.16+i/len(colors)) + .8
        reach = rx*(.94-.65*u if inward else .61+.34*np.sin(pi*u))
        xx = x + reach*np.cos(angle)
        yy = y - height*u + .2*reach*np.sin(angle)
        width = rx*.065*np.sin(np.linspace(0, pi, len(u)))**.82*(1+.21*np.cos(angle*3))
        width *= .86+.14*np.sin(u*63-t*37)
        ribbon(f, xx, yy, width, color, a*pulse(q/1.47, .17, .68))
        for j in range(4, 86, 6):
            flash(f, xx[j]+6*sin(j), yy[j]+9*cos(j*3), 8, a*sin(pi*j/90), color)
        flash(f, xx[-1], yy[-1], .21*rx, a*pulse(q, .12, .71), color)


def orbit(f, t, x, y, rx, ry, a, colors):
    for i, color in enumerate(colors):
        u = np.linspace(0, 1, 80)
        angle = tau*(t+i/len(colors)+u*.31)
        xx, yy = x+rx*np.cos(angle), y+ry*np.sin(angle)
        width = rx*.036*np.sin(pi*u)**.66*(.46+.66*u)
        ribbon(f, xx, yy, width, color, a)
        flash(f, xx[-1], yy[-1], rx*.14, a, color)


def write(name, count, size, draw, loop=False):
    w, h = size
    strip = Image.new('RGBA', (w*count, h))
    for i in range(count):
        frame = Image.new('RGBA', size)
        draw(frame, i/(count if loop else count-1))
        strip.paste(frame, (i*w, 0))
    strip.save(OUT / ('fx-'+name+'.png'), compress_level=5)


def prayer(f, t, ult=False):
    x, y = f.width/2, f.height-32
    a = pulse(t, .26, .66)
    r = x*(.54+.32*ease(t/.57))
    stamp(f, glow(SKY), x, y-58, x*1.95, a, 170)
    stamp(f, glow(GOLD), x, y, r*2.15, a, r*.55)
    orbit(f, t, x, y, r, r*.20, a, (GOLD, SKY, GOLD))
    if ult:
        for i in range(11):
            q = (t-.018*abs(i-5))/.91
            px = x+(i-5)*14*(1-.59*ease(q))
            stamp(f, glow(SKY if i%2 else GOLD), px, y-70, 31, pulse(q), 204)
            flash(f, px, y-153*ease(q/.68), 14, pulse(q))
    else:
        helix(f, t, x, y, r, y-36, a, (GOLD, SKY, GOLD), True)
    motes(f, t, x, y, r, y-20, 42, a, GOLD)
    py = y-(y-(70 if ult else 49))*ease(t/.68)
    stamp(f, SUN, x, py, r*(.5+(.99 if ult else .61)*ease(t/.67)), a)
    flash(f, x, py-6, 48 if ult else 29, pulse(t, .62, .71), SKY)


def blessing(f, t):
    a = pulse(t, .14, .49)
    x, y = 86, 164
    stamp(f, glow(SKY), x, y-68, 138, a, 184)
    stamp(f, glow(GOLD), x, y, 151, a, 41)
    orbit(f, t*.82, x, y, 71, 14, a, (SKY, IVORY, GOLD))
    helix(f, t, x, y, 68, 122, a, (GOLD, SKY))
    py = y-35-76*ease(t/.78)
    stamp(f, SUN, x, py, 104*pulse(t, .23, .54), a)
    flash(f, x, py-7, 48, pulse(t, .22, .32))
    motes(f, t*.84, x, y, 71, 141, 35, a, SKY, heal=True)


def veil(f, t):
    a = pulse(t, .19, .53)
    x, y = 102, 180
    r = 86*(.58+.42*ease(t/.19))
    stamp(f, glow(SKY), x, y-56, r*2.3, a, 195)
    orbit(f, t, x, y, r, 17, a, (SKY, GOLD, SKY))
    # The ward rises in facets. Their projected widths change as they pass the sides.
    for i in range(9):
        angle = tau*(i/9+t*.44)
        px = x + r*cos(angle)
        py = y + r*.16*sin(angle)
        h = (127+7*cos(3*angle))*pulse(t-i*.008, .18, .56)
        w = 24*abs(sin(angle))+3
        if h > 2:
            part = Image.new('RGBA', (64, 144))
            pen = ImageDraw.Draw(part)
            pen.polygon([(1, 123), (1, 31), (32, 1), (62, 31), (62, 123), (32, 142)],
                        (39, 145, 255, 79), (179, 251, 255, 202), 3)
            pen.polygon([(3, 116), (32, 5), (32, 140)], (211, 249, 255, 100))
            pen.polygon([(32, 5), (45, 31), (32, 51), (19, 31)], (255, 204, 74, 231))
            pen.polygon([(62, 31), (54, 82), (33, 139), (62, 124)], (39, 89, 214, 195))
            pen.line([(2, 46), (32, 7), (61, 47)], (255, 223, 153, 208), 3)
            stamp(f, part, px, py-h/2, 2*w, a, h)
            stamp(f, glow(SKY), px, py-h*.64, w*2.7, a*.83, h*.84)
            flash(f, px, py-h*(.72+.17*sin(5*angle)), w*.66, a)
            flash(f, px, py-h, 14, a, SKY)
    motes(f, t, x, y, r, 155, 39, a, SKY)


def seal(f, t):
    a = pulse(t, .25, .41)
    y = 99-44*ease(t/.68)
    stamp(f, SUN, 76, y, 93*pulse(t, .28, .46), a)
    flash(f, 76, y-10, 48, pulse(t, .3, .36), SKY)
    helix(f, t, 76, 142, 67, 103, a, (IVORY, SKY), True)


def sanctuary(f, t, stage):
    # Four complete 1.30 s cycles between formation (800 ms) and expiry (6 s).
    # The open and close clips meet the same phase of the continuous orbit.
    opening, closing = stage == 'main', stage == 'dissolve'
    phase = (t-1)*.8/1.3 if opening else t*.8/1.3 if closing else t
    build = ease(t/.54) if opening else 1
    a = build * (ease((1-t)/.83) if closing else 1)
    x, y = 216, 270
    r = 201*(.34+.66*build)
    breath = sin(phase*tau)
    stamp(f, glow(SKY), x, y-61, 425, a*(.91+.08*breath), 263)
    stamp(f, glow(GOLD), x, y, 423, a, 119)
    # Grow from the floor. On expiry, break the canopy apart from the crown downward.
    roof = ease((t-.08)/.67) if opening else 1
    h = 288*(.13+.87*roof)
    layer = Image.new('RGBA', f.size)
    stamp(layer, DOME, x, y-h*.303, 2.07*r, 1, h)
    yy, xx = np.mgrid[:f.height, :f.width]
    u = (xx-x)/210
    bright = (.82+.08*breath+.12*np.cos(5*u+phase*tau))
    if closing:
        wave = 316*ease(t/.87) + 29*np.cos(u*13+t*6) + 13*np.sin(u*38)
        bright *= np.clip((yy-wave+30)/54, 0, 1)
    alpha = np.asarray(layer.getchannel('A'))*bright*a
    layer.putalpha(Image.fromarray(np.uint8(np.clip(alpha, 0, 255))))
    f.alpha_composite(layer)
    orbit(f, phase, x, y, r*.96, 47, a, (SKY, GOLD, IVORY))
    orbit(f, -phase, x, y, r*.76, 32, a*.86, (IVORY, SKY))
    # Moving light beads along the vault and stardust rising through the glass.
    for i in range(16):
        q = (i/8+phase) % 1
        rad = q*pi*.5
        px = x + (-1 if i < 8 else 1)*r*.97*cos(rad)
        py = y - h*.58*sin(rad)
        flash(f, px, py, 9+i%4*4, a*sin(pi*q), SKY if i%2 else GOLD)
    motes(f, phase, x, y, r*.87, 174, 91, a, SKY)
    motes(f, phase*2, x, y, r*.71, 193, 47, a, GOLD, seed=8)
    flash(f, x, y-h*.61, 39+9*breath, a*(1-ease(t/.27) if closing else 1))
    if closing or opening:
        k = pulse(t, .28, .42)
        rng = Random(8)
        for i in range(80):
            angle = rng.uniform(0, pi)
            q = (t-rng.random()*.24)/.76
            speed = rng.uniform(.3, 1)
            if not 0 < q < 1:
                continue
            px = x+cos(angle)*(128+65*ease(q*2)*speed)
            py = y-(149 if closing else 28)*sin(angle)-91*speed*ease(q*1.9)+61*q*q
            flash(f, px, py, rng.uniform(5, 18), pulse(q), SKY if i%2 else GOLD)
        flash(f, x, y-67, 114, k)


def elira():
    write('elira-s1-main', 18, (172, 208), prayer)
    write('elira-s1-impact', 24, (172, 196), blessing)
    write('elira-s2-main', 36, (204, 218), veil)
    write('elira-s2-impact', 20, (152, 168), seal)
    write('elira-ult-charge', 18, (208, 234), lambda f, t: prayer(f, t, True))
    for stage in ['main', 'field', 'dissolve']:
        loop = stage == 'field'
        write('elira-ult-'+stage, 26 if loop else 20, (432, 360),
              lambda f, t: sanctuary(f, t, stage), loop)


def staff(f, t, ult=False):
    if ult:
        # Sample exactly the same stepped pose track as the character, including the long prayer hold.
        ms = 400+40*round(t*61)
        ends = np.cumsum([100]*4+[86]*7+[260]*5+[100]*8+[250]*2)
        step = np.searchsorted(ends, ms, side='right')
        px, py = HEADS['ult'][step]
        a = pulse(t, .26, .78)
    else:
        px, py = HEADS['skill'][round(t*26)]
        a = pulse(t, .23, .52)
    x, y = 62+2*(px-130), 274+2*(py-155)
    width = (117 if ult else 91)*(.42+.58*a)*(1+.06*sin(t*tau*3))
    stamp(f, glow(RUBY), x, y, width*1.39, a)
    # Keep the ruby centred on the gem while the staff rises.
    stamp(f, CROSS, x, y+.181*width, width, a)
    flash(f, x, y, .26*width, a*(.83+.17*sin(t*30)), RUBY)
    motes(f, t*2, x, y+35, 49, 81, 21, a, FIRE, inward=True)


def cinders(f, t, x, y, r, a, up=True):
    # Short, irregular tongues of sacred ash. A delayed gold edge catches the tips.
    rng = Random(63)
    for i in range(15):
        q = (t-rng.uniform(0, .21))/.8
        side = (-1 if i%2 else 1)
        k = rng.uniform(.53, 1)
        if not 0 < q < 1:
            continue
        u = np.linspace(0, 1, 32)
        h = .13+1.39*ease(min(1, q*1.45))
        foot = .26*ease(q)+.48*ease((q-.58)/.42)
        v = foot+u*(h-foot)
        drift = .1*np.sin(v*9-t*12+i*3)
        reach = .25+.65*np.sin(v*1.6) if up else .24+.62*np.cos(v*1.49)
        xx = x+side*r*k*(reach+drift)
        yy = y-r*k*v+sin(i*13)*r*.12
        width = r*.13*np.sin(u*pi)**.81*(1.05-u*.7)*(1+.21*np.sin(v*25+i))
        ribbon(f, xx, yy, width, (ASH, RUBY, ASH, GOLD)[i%4], a*pulse(q, .21, .63))
        flash(f, xx[-1], yy[-1], 12, a*pulse(q), FIRE)


def absolution(f, t, heal=False):
    x, y = 103, 190
    a = pulse(t, .19, .52)
    color = GOLD if heal else RUBY
    stamp(f, glow(color), x, y-42, 170, a, 183)
    orbit(f, -t, x, y, 83, 20, a, (ASH, color, GOLD))
    if heal:
        for i in range(7):
            phase = t*6+i*tau/7
            px = x+67*sin(phase)
            stamp(f, glow(GOLD), px, y-75, 19, a, 159+32*cos(phase))
            flash(f, px, y-127*ease(t/.65), 18, a)
    else:
        cinders(f, t, x, y, 91, a, False)
    motes(f, t, x, y, 86, 163, 42, a, color, inward=not heal, heal=heal)
    if heal:
        py = 130-62*ease(t/.69)
        stamp(f, CROSS, x, py, 93*a, a)
        flash(f, x, py-14, 44, pulse(t, .26, .37))
    else:
        flash(f, x, y-77, 48, pulse(t, .45, .6), RUBY)


def tether(f, t):
    # A braided stream that grows from the ally, then carries pulses back to the caster.
    a = pulse(t, .16, .72)
    start, end = ease((t-.72)/.28), ease(t/.32)
    if end <= start:
        return
    u = np.linspace(start, end, 128)
    for i, color in enumerate((ASH, RUBY, GOLD)):
        def flow(s):
            return 42+(14*sin(1+i)+10*np.sin(tau*(1.37*s-2.3*t+i/3)))*np.sin(pi*s)
        w = (9, 5, 3)[i]*np.sin(np.linspace(0, pi, len(u)))**.55
        ribbon(f, 10+236*u, flow(u), w, color, a)
        for j in range(4):
            q = (t*2.46+i*.17+j/4) % 1
            if start < q < end:
                flash(f, 10+236*q, flow(q), 11 if j else 21, a*sin(pi*q), RUBY if i else GOLD)
    flash(f, 10+236*end, 19*sin(t*21)*sin(end*pi)+42, 19, a)


def black_wings(f, x, y, width, lift, a):
    # Each side pivots about its shoulder. The outer tips unfold ahead of the lower feathers.
    half = width*.49
    angle = 13*lift-6
    for side in (-1, 1):
        art = WING if side == -1 else ImageOps.mirror(WING)
        stamp(f, art, x+side*(half*.47+5), y-.09*width*lift,
              half*(.74+.26*lift), a, width*(.63-.12*lift), side*angle)


def feathers(f, t, x, y, radius, a, count=28):
    rng = Random(480)
    for i in range(count):
        q = (t+rng.random()) % 1
        dx = (-1 if i%2 else 1)*radius*(.18+q*.67)*rng.uniform(.72, 1)
        py = y - q*radius*rng.uniform(.55, 1.24)+.24*radius*q*q
        length = rng.uniform(9, 25)
        spin = rng.uniform(-50, 50)+q*149
        opacity = a*sin(pi*q)
        stamp(f, QUILL, x+dx, py, length*(.18+.22*abs(cos(6*q+i))), opacity, length, spin)
        flash(f, x+dx, py, 7, opacity*.76, FIRE)


QUILL = Image.new('RGBA', (32, 84))
pen = ImageDraw.Draw(QUILL)
pen.polygon([(30, 0), (26, 28), (20, 49), (16, 54), (19, 52), (8, 76), (0, 83),
             (4, 58), (10, 36), (6, 40), (18, 17)], fill=ASH)
pen.polygon([(30, 0), (23, 27), (3, 80), (15, 37)], fill=RUBY)


def martyr(f, t, source):
    x, y = 126, 200
    a = pulse(t, .23, .62)
    stamp(f, glow(RUBY), x, y-62, 216, a, 186)
    orbit(f, t*1.28, x, y, 91, 18, a, (RUBY, ASH, GOLD))
    if source:
        stamp(f, CROSS, x, y-84-16*ease(t/.42), 92, a*.95)
        flash(f, x, y-113, 27, a)
    else:
        black_wings(f, x, 122, 198, sin(pi*t), a)
    feathers(f, t, x, y, 118, a)
    if source:
        cinders(f, t, x, y, 105, a)
    else:
        flash(f, x, y-61, 89, pulse(t, .42, .51), RUBY)
    motes(f, t, x, y, 96, 147, 37, a, FIRE, inward=True)


def vigil(f, t):
    x, y = 175, 245
    a = pulse(t, .27, .77)
    flare = pulse(t, .765, .79)
    lift = .45-.23*cos(t*4*pi)+.32*ease((t-.63)/.14)
    stamp(f, glow(RUBY), x, y-97, 315, a, 253)
    stamp(f, glow(GOLD), x, y, 313, a, 61)
    orbit(f, t*1.31, x, y, 132, 26, a, (ASH, RUBY, GOLD, ASH))
    stamp(f, CROSS, x, y-126, 148+20*flare, a*.83)
    flash(f, x, y-154, 62, a, RUBY)
    black_wings(f, x, y-74, 284*(.36+.55*ease(t/.31)+.08*flare), lift, a)
    feathers(f, t*1.86, x, y, 183, a, 61)
    motes(f, t*2.2, x, y, 145, 209, 79, a, FIRE, inward=True)
    for j in range(9):
        phase = t*13+j*tau/9
        px = x+107*cos(phase)
        stamp(f, glow(RUBY if j%2 else GOLD), px, y-53+sin(phase)*18, 16, a*.91, 126+52*cos(phase*2))
    flash(f, x, y-107, 113, flare**6)


def release(f, t):
    x, y = 122, 217
    a = pulse(t, .31, .51)
    py = y-60-69*ease(t/.67)
    stamp(f, glow(RUBY), x, y-77, 227, a, 230)
    stamp(f, glow(GOLD), x, y-82, 118, a, 235)
    stamp(f, CROSS, x, py, 138*pulse(t, .42, .5), a)
    cinders(f, t, x, y, 106, a)
    orbit(f, -t, x, y, 99, 21, a, (GOLD, RUBY, GOLD))
    flash(f, x, py-25, 81, pulse(t, .42857, .432)**3)
    feathers(f, t, x, y, 121, a)
    motes(f, t, x, y, 99, 189, 49, a, GOLD, heal=True)


def miracle(f, t):
    # 20 intervals at 42 ms. Match the arrival radius .54 + 5.86 cells/sec to 3 cells.
    x, y = 270, 215
    progress = min(1, 2*t)
    r = (.54+2.46*progress)*81
    ry = r*.48
    a = pulse(t, .14, .54)
    stamp(f, glow(RUBY), x, y, r*2.16, a, ry*2.5)
    stamp(f, glow(GOLD), x, y-27, 1.69*r, a, 2.12*ry)
    # The wave front splits into scalloped plumes, then sheds sparks from its rim.
    for i in range(14):
        angle = tau*(i/14+t*.18)
        px, py = x+r*.89*cos(angle), y+ry*.89*sin(angle)
        h = 37+66*sin(pi*progress*.8)**2*(.69+.28*sin(angle*3+t*19))
        stamp(f, glow(GOLD if i%2 else FIRE), px, py-h*.29, r*.45, a, h*1.4, -24*cos(angle))
    orbit(f, t*.48, x, y, r, ry, a, (GOLD, IVORY, RUBY, GOLD))
    orbit(f, -t*.39, x, y, .9*r, .88*ry, a, (ASH, GOLD, ASH, FIRE))
    for i in range(28):
        angle = tau*(i/28+t*.24)
        u = np.linspace(0, 1, 31)
        phi = angle+u*(.31+.04*sin(i*7+t*15))
        reach = r*(.71+.27*u)
        xx = x+reach*np.cos(phi)
        yy = y+.48*reach*np.sin(phi)-(32+28*cos(i*5)**2)*u*u*pulse(t, .49, .65)
        width = np.sin(pi*u)**.73*(11-6*u)*(.38+.62*progress)
        ribbon(f, xx, yy, width, (ASH, GOLD, RUBY, IVORY)[i%4], a*.93)
    for i in range(6):
        u = np.linspace(0, 1, 60)
        phi = tau*(i+u)/6+t*.79
        reach = r*(.97-.17*np.sin(pi*u))
        xx = x+reach*np.cos(phi)
        yy = y+.48*reach*np.sin(phi)-48*np.sin(pi*u)*pulse(t, .53, .61)
        ribbon(f, xx, yy, np.sin(pi*u)**.8*3.7, IVORY if i%2 else RUBY, a)
    rng = Random(81)
    for i in range(142):
        theta = rng.random()*tau
        origin = rng.uniform(.02, .49)
        q = (t-origin)/.51
        speed = rng.uniform(.35, 1)
        if 0 < q < 1:
            rr = 44+392*origin+22*q
            flash(f, x+rr*cos(theta), y+.48*rr*sin(theta)-92*speed*q,
                  7+i%13, pulse(q), FIRE if i%3 else GOLD)
    flash(f, x, y-50, 104, pulse(t, .14, .25))


def lucien():
    write('lucien-s1-cross', 27, (162, 280), staff)
    write('lucien-s1-heal', 20, (206, 222), lambda f, t: absolution(f, t, True))
    write('lucien-s1-gain', 18, (206, 222), absolution)
    write('lucien-s2-source', 32, (252, 238), lambda f, t: martyr(f, t, True))
    write('lucien-s2-link', 32, (256, 84), tether)
    write('lucien-s2-absorb', 24, (252, 238), lambda f, t: martyr(f, t, False))
    write('lucien-ult-aura', 63, (350, 292), vigil)
    write('lucien-ult-staff', 62, (162, 280), lambda f, t: staff(f, t, True))
    write('lucien-ult-release', 22, (244, 254), release)
    write('lucien-ult-wave', 21, (540, 360), miracle)


if __name__ == '__main__':
    elira()
    lucien()
