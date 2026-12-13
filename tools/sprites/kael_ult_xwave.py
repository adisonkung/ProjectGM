"""Ashen Rupture — a pair of incandescent scythe blades travelling at DAMAGE.travel.

Run python3 tools/sprites/kael_ult_xwave.py [output.png] [--preview sample.png].
The foot pivot stays fixed. Both blades meet at (0.5 + 12 t) cells ahead of the
caster, with a curved wake and ballistic embers that move independently of the cut.
"""
import argparse
from math import cos, pi, sin
from pathlib import Path
from random import Random

import cv2
import numpy as np
from PIL import Image

FPS, FRAMES = 60, 32
CELL, SPEED = 80, 12
WIDTH, HEIGHT = 816, 280
LEFT, FEET = 120, 216
RAMP = [(57, 3, 12), (116, 6, 11), (191, 15, 7), (243, 50, 6), (255, 108, 14),
        (255, 177, 32), (255, 227, 118), (255, 251, 214), (255, 255, 255)]


def smooth(u):
    v = np.clip(u, 0, 1)
    return v * v * (3 - 2 * v)


def blade(x, y, side, t, power):
    # Signed distance across each curved cutting edge. A broad back-swept
    # flame tapers away from the bright edge as the wave accelerates out.
    u = side * y / (107 + 5 * sin(19*t + side))
    taper = smooth((1 - np.abs(u)) * 1.2)
    phase = 15*t + side*1.6
    edge = 88*u - 24*u*u + 5*np.sin(4*u + phase)*u
    dist = x - edge
    width = (2 + 21*taper**.57) * (1 + .09*np.sin(11*u + phase))
    d = dist / width
    curl = np.sin(8*u - phase + 3*d + np.sin(14*u + phase))
    striation = .5 + .5*np.cos(27*d + 2*curl + 8*u - 2*phase)
    core = np.exp(-((d-.17)*3.35)**2) * .84
    shell = np.exp(-2*d*d) * (.28 + .19*striation)
    bevel = np.exp(-((d-.56)*13)**2) * .47
    accent = np.exp(-((dist-9-10*taper-1.6*curl)/1.3)**2) * (.27+.22*np.sin(8*u-phase))
    heat = (core + shell + bevel + accent) * smooth(taper*10)
    # Hot filaments peel off with the air flow, each following a different arc.
    wake = np.maximum(-dist, 0) / (35 + 119*power)
    flutter = np.sin(19*u + 6*wake - 2*phase + 1.7*curl)
    fire = np.maximum(0, .54 + .26*curl + .19*flutter + .15*striation)
    heat += .39*fire**2 * taper**.38 * np.exp(-3.5*wake) * smooth(-d*1.3)
    # Sweep the secondary flame along the cutting edge, tapering at both ends.
    for j in range(2):
        offset = (22 + j*21 + 10*np.sin(u*6 - phase + j))*taper**.5
        thin = (dist+offset) / (1 + 3*taper)
        heat += np.exp(-thin*thin)*(.17+.14*np.cos(9*u+phase+j))*smooth(taper*5)
    # Curl back from each of the four points into a trailing silk-like plume.
    drift = np.clip((-x-38)/152, 0, 1)
    profile = -69 - drift*(24 + 10*np.sin(phase + 4*drift)) + .35*(x+38)*(1-drift)**3
    fold = side*y - profile
    reach = smooth((1-drift)*1.4)*smooth((-x+6)/47)
    for j in range(3):
        r = fold - 7*j*(1-drift) - 7*np.sin(4*drift+phase*.66+j)
        heat += reach*np.exp(-(r/(1.2 + (5-j)*reach))**2)*(.45-.09*j)
    return heat


def sparks(heat, frame, cx, cy):
    # Constant birth parameters for every frame keep the particles coherent.
    rng = Random(411)
    for i in range(177):
        birth = rng.uniform(-2, 25)
        age = (frame - birth) / FPS
        life = rng.uniform(.09, .28)
        v = rng.uniform(-.84, .84)
        floor = i % 3 == 0
        side = 1 if i % 2 else -1
        vx, vy = rng.uniform(-160, 490), rng.uniform(-310, 155)
        length, radius = rng.uniform(3, 15), rng.uniform(.6, 1.9)
        if not 0 <= age < life:
            continue
        x = cx - age*(CELL*SPEED - vx) + (26 if floor else 94*v - 39*v*v)
        y = (FEET-3 if floor else cy + side*96*v) + age*((vy-155 if floor else vy)+635*age)
        a = np.arctan2(vy+1270*age, vx-CELL*SPEED)
        intensity = sin(pi*age/life)**.7
        if i % 11 == 0:
            glint(heat, x, y, 9, .85*intensity)
        else:
            streak(heat, x, y, length, radius, a, intensity*.88)


def streak(heat, x, y, length, width, angle, light):
    reach = int(2*length)+2
    x0, x1 = max(0, int(x)-reach), min(WIDTH, int(x)+reach)
    y0, y1 = max(0, int(y)-reach), min(HEIGHT, int(y)+reach)
    if x1 <= x0 or y1 <= y0:
        return
    v, u = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    u -= x
    v -= y
    c, s = cos(angle), sin(angle)
    heat[y0:y1, x0:x1] += light*np.exp(-((u*c+v*s)/length)**2-((v*c-u*s)/width)**2)


def glint(heat, x, y, length, light):
    for a, k in [(-.15, 1.), (pi/2-.15, .72)]:
        streak(heat, x, y, length*k, 1.05, a, light)


def frame(f):
    t = f / FPS
    cx, cy = LEFT + (.5 + SPEED*t)*CELL, FEET - 78
    power = smooth(f/5)
    fade = smooth((FRAMES-f)/10)
    scale = (.43 + .57*power) * (.76 + .24*fade)
    row, col = np.indices((HEIGHT, WIDTH), dtype=np.float32)
    x, y = (col-cx)/scale, (row-cy)/scale
    heat = sum(blade(x, y, side, t, power) for side in (-1, 1))
    heat += np.exp(-((x/36)**2 + (y/19)**2))*.25
    glint(heat, cx, cy, 47*scale, .95)
    # Ground flare at the foot of the descending blade.
    streak(heat, cx-10, FEET, 64, 5, 0, .51*power)
    sparks(heat, f, cx, cy)
    glow = cv2.GaussianBlur(heat, (0, 0), 3.2)
    halo = cv2.GaussianBlur(heat, (0, 0), 11)
    level = np.clip(.83*heat + .19*glow + .10*halo, 0, 1)
    rgba = np.empty((HEIGHT, WIDTH, 4), np.uint8)
    for k, colors in enumerate(zip(*RAMP)):
        rgba[..., k] = np.interp(level, np.linspace(0, 1, len(colors)), colors)
    border = np.minimum.reduce([col, WIDTH-1-col, row, HEIGHT-1-row])
    coverage = np.clip(heat*2.4 + glow*1.8 + halo*1.4, 0, 1)
    rgba[..., 3] = 255*smooth(border/14)*coverage*fade*smooth((col-LEFT+64)/80)
    rgba[rgba[..., 3] == 0] = 0
    return rgba


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, default=Path('public/sprites/fx-kael-ult-xwave.png'))
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    frames = [frame(i) for i in range(FRAMES)]
    Image.fromarray(np.concatenate(frames, axis=1)).save(args.output)
    if args.preview:
        samples = frames[2::6]
        bg = Image.new('RGBA', (WIDTH, HEIGHT*len(samples)), (40, 48, 57, 255))
        for i, sample in enumerate(samples):
            bg.alpha_composite(Image.fromarray(sample), (0, i*HEIGHT))
        bg.convert('RGB').save(args.preview)
