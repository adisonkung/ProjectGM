"""Ashen Rupture, painted Kael. Run this after legacy bakes, then npm run sprites:optimize.

Coordinates are relative to the feet, positive Y upward. One cell is 80 px.
The back pass builds to a fiery X and collapses into the blade. A smaller
periodic pass crosses in front of the boots and lights the held sword.
"""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[2] / 'public/sprites'
# Smoke, red reflected light, vermilion, amber, white-hot core.
RAMP = [(26, 4, 5), (93, 9, 5), (192, 20, 4), (253, 53, 3),
        (255, 119, 11), (255, 190, 48), (255, 239, 154), (255, 255, 241)]


def smooth(t):
    u = np.clip(t, 0, 1)
    return u*u*(3-2*u)


class Flame:
    def __init__(self, width, height, feet):
        row, col = np.indices((height, width), dtype=np.float32)
        self.x, self.y = col-width/2, feet-row
        self.heat = np.zeros_like(row)
        self.border = smooth(np.minimum.reduce([row, col, height-1-row, width-1-col])/12)

    def streak(self, x, y, length, width, angle, energy):
        # Local elliptical kernels give the embers tapered tails at subpixel positions.
        c, s = cos(angle), sin(angle)
        h, w = self.heat.shape
        i, j = x-self.x[0, 0], self.y[0, 0]-y
        rx, ry = 2*(abs(c)*length+width), 2*(abs(s)*length+width)
        box = np.s_[max(0, int(j-ry)):min(h, int(j+ry)+1), max(0, int(i-rx)):min(w, int(i+rx)+1)]
        u, v = self.x[box]-x, self.y[box]-y
        self.heat[box] += energy*np.exp(-((c*u+s*v)/length)**2-((c*v-s*u)/width)**2)

    def glint(self, x, y, size, angle, power):
        self.streak(x, y, size, .88, angle, power)
        self.streak(x, y, size*.57, .76, angle+pi/2, power)
        self.streak(x, y, size*.25, size*.25, 0, power*.86)

    def finish(self, alpha):
        fire = self.heat
        glow = gaussian_filter(fire, 3.5)*.53 + gaussian_filter(fire, 10)*.32
        level = np.clip(fire+.48*glow, 0, 1)
        rgba = np.empty((*fire.shape, 4), dtype=np.uint8)
        for k, colors in enumerate(zip(*RAMP)):
            rgba[..., k] = np.interp(level, np.linspace(0, 1, len(colors)), colors)
        rgba[..., 3] = 255*self.border*alpha*np.minimum(1, fire*3.4+glow*2.4)
        return Image.fromarray(rgba)


def plume(f, t, lift, gather, side):
    """Advect hot strands through the inside of each smooth, tapering arc."""
    height = 38+(205+12*side)*lift
    spread = 1-.90*gather
    u = (f.y-103*gather)/(height*spread)
    phase = tau*(1.38*t+.12*side)
    bend = 3.65*(u-.5)+.63*sin(phase)
    radius = (43+38*lift)*spread
    center = side*radius*np.sin(bend)-27*gather+5*spread*np.sin(9*u-phase)
    # Compensate for the slope so the core doesn't get thin through the crossing.
    slope = radius*3.65*np.cos(bend)/(height*spread)
    distance = side*(f.x-center)/np.sqrt(1+slope*slope)
    mask = smooth((u+.05)/.2)*smooth((1-u)/.37)
    width = (6+14*lift)*spread*(.15+mask)*(.87+.13*np.sin(16*u-phase*2))
    d = distance/width
    flow = 21*u-3.2*phase+side
    curl = np.sin(flow+1.6*np.sin(6*u-phase)+d*2)
    grain = .5+.5*np.sin(26*d+flow+2.5*curl)
    body = np.exp(-2.2*d*d)*(.27+.12*curl+.21*grain)
    core = np.exp(-((d-.22-.1*curl)*5)**2)*(.32+.46*grain)
    f.heat += (body+core)*mask**.55*(1+.12*np.sin(phase+u*6))
    # Loose filaments lag behind the moving crest like the painted X wave.
    for i in range(6):
        strand = (1 if i%2 else -1)*(.72+.21*i+.22*np.sin(9*u-phase+i))
        strength = (.5+.5*np.cos(flow*.61+3*i))**2
        f.heat += mask*strength*np.exp(-((d-strand)*10)**2)*.57


def clinker(img, t, lift, gather):
    """Basalt chips rise on the updraft with a hot, slowly turning facet."""
    draw = ImageDraw.Draw(img)
    rng = Random(347)
    for i in range(28):
        u = (rng.random()+t*.98) % 1
        side = 1 if i%2 else -1
        x = side*(rng.uniform(40, 113)+13*sin(u*tau+i))
        y = u*rng.uniform(95, 236)*lift
        a = sin(pi*u)*lift*(1-gather)
        size = a*rng.uniform(2.2, 8.4)
        if size < 1:
            continue
        angle = i+t*5*side
        pts = [(152+x+size*cos(angle+j*tau/5), 278-y-1.43*size*sin(angle+j*tau/5)) for j in range(5)]
        draw.polygon(pts, fill=(48, 12, 8, int(a*255)))
        draw.polygon([pts[0], pts[1], pts[2], (152+x, 278-y)], fill=(244, 65, 8, int(240*a)))
        draw.line(pts[:2], fill=(255, 206, 83, int(255*a)))


def charge(t):
    f = Flame(304, 320, 278)
    lift = smooth(t/.62)
    gather = smooth((t-.75)/.23)
    for side in [-1, 1]:
        plume(f, t, lift, gather, side)
    # A rotating bed of coals and the spark drawn into the raised sword.
    radius = 58+42*lift
    x, y = f.x/radius, f.y/21
    r, theta = np.hypot(x, y), np.arctan2(y, x)
    phase = 2*theta-11*t+4*r
    f.heat += (1-gather)*(.33+.73*np.cos(phase)**4)*np.exp(-((r-.96)*10)**2)
    f.heat += (1-gather)*np.exp(-r*r*1.5)*.47
    f.streak(-27, 102, 36, 9, 1.3, .66*lift)
    f.glint(-27, 104, 20+36*gather, .22, lift*(.6+gather))
    rng = Random(101)
    for i in range(185):
        u = (t*rng.uniform(1, 1.72)+rng.random()) % 1
        angle = rng.uniform(0, tau)+u*2.8
        radius = rng.uniform(34, 121)
        x = radius*cos(angle)
        y = u*(78+lift*171)+14*sin(angle)
        x, y = x*(1-gather)-27*gather, y*(1-gather)+104*gather
        energy = sin(pi*u)*rng.uniform(.36, 1.31)*(1-gather)*smooth(t/.27)
        if i%29 == 0:
            f.glint(x, y, 14, .39, energy)
        else:
            f.streak(x, y, rng.uniform(1, 6), rng.uniform(.48, 1.45), 1.57+.85*sin(angle), energy)
    alpha = smooth(t/.12)*smooth((1-t)/.13)
    img = f.finish(alpha)
    clinker(img, t, lift, gather)
    return img


def orbit(phase):
    """Two identical fronts exchange positions each half turn. Never draw across the face."""
    f = Flame(244, 182, 146)
    x, y = f.x/90, (f.y-13-.16*f.x)/20
    angle = np.arctan2(y, x)
    r = np.hypot(x, y)
    # Only the near part of the orbit passes in front of the character.
    near = smooth((-y+.17)/.58)
    hot = (1+np.cos(angle*2+tau*phase))/2
    f.heat += near*hot**2*np.exp(-((r-1)*9)**2)*1.24
    f.heat += near*hot*np.exp(-((r-.79)*18)**2)*.46
    rng = Random(847)
    for i in range(47):
        u = (phase+rng.random()) % 1
        a = i*2.4+u*1.86
        x = cos(a)*rng.uniform(57, 104)
        y = 5+sin(a)*13+u*rng.uniform(16, 60)
        f.streak(x, y, 3.6, .85, a+pi/2, sin(pi*u)**2)
    # Tip and guard of the held pose, relative to the foot pivot in atlas pixels.
    f.streak(-21, 88, 17, 2.9, 1.94, .82)
    f.glint(-16-12*phase, 73+30*phase, 20, .17, sin(pi*phase)**2)
    f.glint(-28, 103, 17, .27, .54+.4*cos(tau*phase))
    return f.finish(1)


def bake(name, draw, count):
    frames = [draw((i+.5)/count) for i in range(count)]
    w, h = frames[0].size
    strip = Image.new('RGBA', (w*count, h))
    for i, frame in enumerate(frames):
        strip.paste(frame, (w*i, 0))
    strip.save(OUT / f'fx-kael-ult-{name}.png')


if __name__ == '__main__':
    bake('charge', charge, 36)
    bake('orbit', orbit, 15)
