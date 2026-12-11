"""Echo Trial shadow aura: two seamless loop strips (back flames, front wisps + embers).

python3 tools/vfx/echo_aura.py [out_dir] [--preview x.png]
→ public/vfx/echo-aura-back.webp / echo-aura-front.webp (FRAMES × W×H, one row).
Frame box = 1.3 cells wide × 1.75 cells tall, feet at FEET_Y. Seeded, so a rebake gives the same art.
"""
import sys, math
import numpy as np
from PIL import Image

W, H, FRAMES = 208, 280, 24
FEET_Y = 262                      # feet line inside the frame (px)
SEED = 4127
rng = np.random.default_rng(SEED)

# periodic value noise: loops in time (t wraps every FRAMES) and scrolls upward
def lattice(nx, ny, nt):
    return rng.random((nt, ny, nx)).astype(np.float32)

def sample(g, x, y, t):
    nt, ny, nx = g.shape
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); t0 = int(math.floor(t))
    fx = x - x0; fy = y - y0; ft = t - t0
    sx = fx * fx * (3 - 2 * fx); sy = fy * fy * (3 - 2 * fy); st = ft * ft * (3 - 2 * ft)
    def at(tt):
        a = g[tt % nt]
        v00 = a[y0 % ny, x0 % nx]; v10 = a[y0 % ny, (x0 + 1) % nx]
        v01 = a[(y0 + 1) % ny, x0 % nx]; v11 = a[(y0 + 1) % ny, (x0 + 1) % nx]
        return (v00 * (1 - sx) + v10 * sx) * (1 - sy) + (v01 * (1 - sx) + v11 * sx) * sy
    return at(t0) * (1 - st) + at(t0 + 1) * st

OCT = [(lattice(8, 12, 6), 8, 1.0), (lattice(16, 24, 6), 16, .5), (lattice(32, 48, 6), 32, .25)]

def fbm(xn, yn, phase):
    """xn, yn in [0,1); phase in [0,1) — every octave scrolls up a whole number of periods per loop"""
    out = np.zeros_like(xn); tot = 0
    for k, (g, n, amp) in enumerate(OCT):
        ny = g.shape[1]
        y = (yn + phase * (1 + k)) * ny           # whole lattice periods per loop → seamless
        out += amp * sample(g, xn * n, y, phase * g.shape[0]); tot += amp
    return out / tot

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx = W / 2
u = (xx - cx) / (W * .5)                          # −1 … 1
h = np.clip((FEET_Y - yy) / (FEET_Y - 10), -0.2, 1.2)  # 0 at feet, 1 at top

def ramp(stops, v):
    v = np.clip(v, 0, 1)
    xs = [s[0] for s in stops]
    return np.stack([np.interp(v, xs, [s[1][i] for s in stops]) for i in range(3)], -1)

PAL = [(0, (4, 2, 8)), (.4, (16, 7, 30)), (.65, (40, 14, 74)), (.82, (92, 28, 140)), (.94, (176, 40, 112)), (1, (236, 96, 150))]

def back(phase):
    n = fbm(xx / W, yy / (H * 2.4), phase)              # tall streaks → flame tongues
    m = fbm(xx / W * 2 + .5, yy / (H * 1.2), phase)     # finer licks on the rim
    width = .5 - .2 * np.clip(h, 0, 1) ** 1.2 + (m - .5) * .12
    side = np.abs(u) / np.maximum(width, .05)
    shell = np.exp(-((side - .9) / .3) ** 2)             # brightest just outside the body edge
    veil = np.clip(1 - side, 0, 1) ** .6 * .62            # dark smoke behind the body itself
    tongue = np.clip(1.45 - h * (1.05 - (n - .5) * 1.5), 0, 1) ** 1.2
    ground = np.exp(-((FEET_Y - yy) / 10) ** 2) * np.clip(1 - np.abs(u) / .9, 0, 1)
    d = np.clip((shell * (.5 + m) + veil) * tongue + ground * .7, 0, 1.2)
    heat = np.clip(shell * tongue * (.55 + m * .65) + (n - .5) * .35 - h * .1, 0, 1)
    col = ramp(PAL, heat)
    a = np.clip(d * 1.7, 0, 1) * np.clip((FEET_Y + 10 - yy) / 10, 0, 1) * np.clip((yy - 6) / 70, 0, 1) ** 1.3
    return col, a

EMBERS = [(rng.random(), rng.uniform(-.55, .55), rng.uniform(.5, 1.2), rng.uniform(1.2, 2.6)) for _ in range(10)]
WISPS = [(rng.random(), rng.choice([-1, 1]) * rng.uniform(.35, .6), rng.uniform(.6, 1.0)) for _ in range(5)]

def front(phase):
    col = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32)
    n = fbm(xx / W + .37, yy / H, phase)
    for off, side, height in WISPS:             # thin black smoke ribbons curling up at the flanks
        p = (phase + off) % 1
        base = FEET_Y - p * (FEET_Y - 30) * height
        sway = side + .08 * np.sin((yy / H) * 9 + p * 6.283)
        dist = np.abs(u - sway) / (.07 + .05 * (1 - h))
        band = np.exp(-dist ** 2) * np.exp(-((yy - base) / 55) ** 2) * math.sin(p * math.pi)
        band *= .6 + n * .8
        a = np.maximum(a, band * .7)
    col[:] = (10, 4, 18)
    for off, x, speed, size in EMBERS:          # crimson-violet embers rising and fading
        p = (phase * speed + off) % 1
        ey = FEET_Y - 10 - p * (FEET_Y - 40)
        ex = cx + (x + .05 * math.sin(p * 12 + off * 9)) * W * .5
        r2 = (xx - ex) ** 2 + (yy - ey) ** 2
        g = np.exp(-r2 / (2 * size ** 2)) * math.sin(p * math.pi)
        halo = np.exp(-r2 / (2 * (size * 3) ** 2)) * math.sin(p * math.pi) * .35
        tint = np.array((220, 50, 110)) if off < .5 else np.array((150, 80, 230))
        w = np.clip(g + halo, 0, 1)
        col = col * (1 - w[..., None]) + tint * w[..., None]
        a = np.maximum(a, w)
    return col, np.clip(a, 0, 1)

def strip(fn):
    out = np.zeros((H, W * FRAMES, 4), np.uint8)
    for f in range(FRAMES):
        c, a = fn(f / FRAMES)
        out[:, f * W:(f + 1) * W, :3] = np.clip(c, 0, 255).astype(np.uint8)
        out[:, f * W:(f + 1) * W, 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else 'public/vfx'
    b, fr = strip(back), strip(front)
    b.save(f'{out}/echo-aura-back.webp', lossless=False, quality=90, alpha_quality=100, method=6)
    fr.save(f'{out}/echo-aura-front.webp', lossless=False, quality=90, alpha_quality=100, method=6)
    if '--preview' in sys.argv:
        dst = sys.argv[sys.argv.index('--preview') + 1]
        sheet = Image.new('RGBA', (W * 6, H), (70, 90, 60, 255))
        for i in range(6):
            f = i * 4
            sheet.alpha_composite(b.crop((f * W, 0, (f + 1) * W, H)), (i * W, 0))
            sheet.alpha_composite(fr.crop((f * W, 0, (f + 1) * W, H)), (i * W, 0))
        sheet.save(dst)
    print('echo aura', W, H, FRAMES)
