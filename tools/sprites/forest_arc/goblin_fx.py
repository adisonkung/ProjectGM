"""Bake deterministic RGBA strips for the Thorncrown encounters. Pillow only."""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[3] / 'public/sprites'
GOLD, FIRE, RED = '#fff49a', '#ff932c', '#ef3334'
MINT, JADE, WHITE = '#86ffe5', '#21cb93', '#fffeea'


def star(draw, x, y, r, color):
    draw.polygon([(x + cos(i*pi/4)*r*s, y + sin(i*pi/4)*r*s*1.36)
                  for i, s in enumerate([1, .22]*4)], color)


def oval(draw, x, y, w, h, color, width=1):
    draw.ellipse((x-w, y-h, x+w, y+h), outline=color, width=width)


def strip(name, w, h, n, paint):
    atlas = Image.new('RGBA', (n*w, h))
    for i in range(n):
        core = Image.new('RGBA', (w, h))
        alpha = paint(ImageDraw.Draw(core), i/n, Random(78))
        glow = core.filter(ImageFilter.GaussianBlur(w*.026))
        frame = Image.alpha_composite(Image.alpha_composite(glow, glow), core)
        frame.putalpha(frame.getchannel('A').point(lambda a: int(a*min(alpha, 1))))
        atlas.paste(frame, (i*w, 0))
    atlas.save(OUT / ('fx-fa-' + name + '.png'), optimize=True)


def quake(d, t, rng):
    # The hammer hits at frame zero. An expanding double wave rolls over the
    # ground fissures, throwing wedges of stone up and out along ballistic arcs.
    x, y = 160, 121
    spread = 1 - (1-t)**3
    radius = 32 + 114*spread
    for j, color in enumerate([RED, FIRE, WHITE]):
        r = radius + 5 - j*3
        oval(d, x, y, r, .26*r, color, 4-j)
    for i in range(15):
        a = tau*i/15
        k = radius*rng.uniform(.55, .97)
        crack = [(x, y)]
        for q in range(1, 6):
            b = a + rng.uniform(-.14, .14)
            crack.append((x+cos(b)*k*q/5, y+.28*sin(b)*k*q/5))
        d.line(crack, RED, 5)
        d.line(crack, GOLD, 2)
    for i in range(25):
        dx = rng.uniform(-1, 1)
        ox = x+dx*(17+93*spread)
        oy = y+rng.uniform(-18, 18)*spread
        tip = max(0, 1-2*t)*rng.uniform(36, 106)*(1-abs(dx)*.4)
        if tip > 0:
            d.polygon([(ox-9, oy), (ox+dx*tip*.37, oy-tip), (ox+10, oy)], FIRE)
            d.polygon([(ox-5, oy), (ox+dx*tip*.26, oy-tip*.73), (ox+5, oy)], WHITE)
        height = (1-(2*t-1)**2)*rng.uniform(28, 95)
        r = rng.uniform(2, 7)*(1-t*.65)
        top = oy-height
        d.polygon([(ox-r, top), (ox, top-r*1.4), (ox+r, top), (ox, top+r)], '#8f422b', FIRE)
        star(d, ox+6, top-6, r*.68, GOLD)
    return 2.5*(1-t)


def crown(d, x, y, r):
    points = [(x+u*r, y+v*r) for u,v in [
        (-.78,.38), (-1,-.51), (-.42,-.06), (0,-.84), (.42,-.06), (1,-.51), (.78,.38)]]
    d.polygon(points, '#b62534', GOLD, 2)
    d.line([(x-.75*r,y+.51*r),(x+.75*r,y+.51*r)], FIRE, 3)
    star(d, x, y, .26*r, WHITE)


def seal(d, t, rng):
    k = 1-(1-t)**4
    r = 76*k + 3
    for s, color in [(1, GOLD), (.88, FIRE), (.56, RED)]:
        oval(d, 90, 107, r*s, r*.28*s, color, 2)
    for j in range(12):
        a = j*tau/12 + t*pi
        x = 90 + cos(a)*r
        y = 107 + sin(a)*r*.28
        star(d, x, y, rng.uniform(3,6), GOLD)
        d.line([(x, y), (x, y-rng.uniform(22,59)*sin(t*pi))], FIRE, 2)
    crown(d, 90, 85-41*k, r*.4)
    return min(.35+t*3, (1-t)*3)


def vortex(d, t, rng, amber):
    # Two interleaved spirals. Each particle returns below the foot ring
    # individually, so neither the guard nor the phase aura blinks on wrap.
    light, dark = (GOLD, RED) if amber else (GOLD, JADE)
    for r in [64, 71]:
        oval(d, 84, 142, r, r*.24, dark, 2)
    for i in range(48):
        a = rng.random()*tau + t*tau
        p = (rng.random()+t) % 1
        k = sin(p*pi)**.7
        r = rng.uniform(47, 69)*(1-.34*p)
        x, y = 84+r*cos(a), 144-123*p+14*sin(a)
        star(d, x, y, k*rng.uniform(1.8,5), light if i%3 else WHITE)
    for j in range(2):
        arc = []
        for i in range(40):
            p = i/39
            a = j*pi + tau*(t+p*.48)
            arc.append((84+69*cos(a), 132-58*p+11*sin(a)))
        for a,b in zip(arc, arc[1:]):
            d.line([a,b], dark, 3)
        d.line(arc[11:29], light, 1)
    return .83


def ward(d, t, rng):
    # Faceted leaf crest, its left and right lobes light up in sequence.
    x, y = 52, 57 + 2*sin(t*tau)
    for side in (-1, 1):
        points = [(x+side*u, y+v) for u,v in [(0,-46),(36,-31),(29,10),(19,27),(0,42)]]
        d.polygon(points, (18, 128, 100, 98), MINT, 2)
        d.line([(x+side*31,y-26),(x+side*24,y+8),(x,y+36)], GOLD, 2)
        for i in range(3):
            a = y + i*12
            d.polygon([(x,a),(x+side*17,a-16),(x+side*11,a-3)], JADE if i%2 else MINT)
    d.line([(x,y-26),(x,y+23)], GOLD, 2)
    star(d,x,y-7,6+3*sin(t*tau),WHITE)
    for i in range(9):
        p = (rng.random()+t)%1
        star(d, x+(-1)**i*rng.uniform(24,46), 98-87*p, 3*sin(p*pi), MINT)
    return .78+.12*cos(t*tau)


def spores(d, t, rng, burst=False):
    spread = 1-(1-t)**3 if burst else .36+.2*cos(t*tau)
    if burst:
        oval(d, 80, 92, 65*spread, 45*spread, MINT, 3)
    for i in range(32):
        p = (t+rng.random())%1
        a = tau*(i/32+(t*.15 if burst else t))
        r = spread*rng.uniform(22,70)
        x = 80 + cos(a)*r
        y = 91 + sin(a)*r*.68 - (t*38 if burst else p*46)
        size = rng.uniform(1.5, 5.2)*(1-t*.6 if burst else sin(p*pi))
        d.ellipse((x-size,y-size,x+size,y+size), JADE if i%3 else FIRE, MINT if i%3 else GOLD)
        if i%4 == 0:
            star(d,x,y,size*1.45,WHITE)
    star(d,80,89 if burst else 67, (1-t)**3*34 if burst else 6+4*sin(t*tau), GOLD)
    return (1-t)*2 if burst else .95


def spark(d, t, rng):
    d.polygon([(5,16),(37,9),(39,22)], JADE)
    for i in range(8):
        p = (rng.random()+t)%1
        star(d, 7+29*p, 16+rng.uniform(-10,10), 3*p, GOLD)
    d.ellipse((26,7,44,25), MINT, GOLD, 2)
    star(d,35,16,7+2*sin(t*tau), WHITE)
    return 1


if __name__ == '__main__':
    strip('crown-quake', 320, 176, 15, quake)
    strip('royal-seal', 180, 140, 14, seal)
    strip('thorn-fury', 168, 168, 20, lambda *args: vortex(*args, True))
    strip('briar-ward', 104, 112, 16, ward)
    strip('spore-burst', 160, 152, 14, lambda *args: spores(*args, True))
    strip('spore-motes', 160, 152, 20, spores)
    strip('lantern-spore', 52, 32, 8, spark)
