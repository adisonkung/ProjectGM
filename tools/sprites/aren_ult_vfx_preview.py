"""Aren — Golden Omnislash VFX concept preview (user 2026-12-05: "vfx ลองสร้างตัวอย่างให้เห็นภาพที").

python3 tools/sprites/aren_ult_vfx_preview.py <out dir> [seed]

Renders a review clip (60 FPS MP4 + a contact sheet) from the REAL baked atlas (public/sprites/hero-aren.png) and the
REAL engine timing (charge clip + five random strike clips, same DAMAGE frames as SHEETS['hero-aren.png']), with a
procedural golden VFX layer drawn on top — a look proposal, not game assets yet:
  charge   rune circle centred between the feet + light pillar + rising flame streaks + motes spiralling in +
           sword-tip flare; CHARGE_PEAK = flash + shockwave
  vanish   gold afterimage that dissolves upward + a thin vertical light slit
  arrive   gold burst ring at the new cell
  slash    the white trails painted in the strike sheets recoloured gold, with bloom
  impact   gold star flash + sparks on the struck enemy, the enemy flashes white and shakes
  return   one last vanish at the final cell, arrive + settle ring at home
"""
import math
import random
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FPS = 60
S = 1.6                            # review zoom (game board: 80 px cells, hero 78 px tall)
W, H = 1280, 470
CELL = int(80 * S)
FLOOR_Y = [300, 375, 450]          # feet line of lanes 0-2 on screen (zoomed board, lanes squeezed to fit)
COL0 = -CELL // 2                  # screen x of board column 0 (cell centre = COL0 + c*CELL + CELL/2)

# sheet layout (must match SHEETS['hero-aren.png'])
CW, CH, RX, RY = 240, 200, 110, 185
ROWS = {'idle': (0, 19, 110), 'ult': (7, 10, None), 'omni1': (8, 12, 30), 'omni2': (9, 8, 30), 'omni3': (10, 10, 30),
        'omni4': (11, 13, 30), 'omni5': (12, 10, 30), 'omniFinal': (5, 25, 32)}
ULT_STEPS = [55, 50, 40, 40, 40, 40, 40, 55, 230, 175]
HIT = {'omni1': 6, 'omni2': 4, 'omni3': 6, 'omni4': 5, 'omni5': 6, 'omniFinal': 7}
GAP = 0.02

GOLD = np.array([255, 200, 70], np.float32)
GOLD_HI = np.array([255, 244, 196], np.float32)


def load_atlas():
    a = np.array(Image.open(ROOT / 'public/sprites/hero-aren.png').convert('RGBA')).astype(np.float32) / 255
    return a


def cell(atlas, row, i):
    c = atlas[row * CH:(row + 1) * CH, i * CW:(i + 1) * CW]
    return cv2.resize(c, (int(CW * S), int(CH * S)), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def goldify(fr):
    """recolour the painted white trails gold (bright + unsaturated pixels), keeps the hero's own colours"""
    rgb, al = fr[..., :3], fr[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    white = np.clip((mn - 0.55) / 0.25, 0, 1) * np.clip(1 - (mx - mn) / 0.28, 0, 1)
    tint = GOLD / 255 * 0.8 + GOLD_HI / 255 * 0.2
    out = fr.copy()
    out[..., :3] = rgb * (1 - white[..., None]) + (tint * (0.75 + 0.25 * rgb.mean(-1, keepdims=True))) * white[..., None]
    return out, white * al


def golden_body(fr):
    """golden form: recolour the whole sprite gold by luminance (shading kept), a little of the original stays"""
    rgb = fr[..., :3]
    lum = (rgb * np.array([0.3, 0.55, 0.15], np.float32)).sum(-1, keepdims=True)
    lo, hi = np.array([120, 55, 5], np.float32) / 255, np.array([255, 225, 120], np.float32) / 255
    gold = lo + (hi - lo) * np.clip(lum * 1.25 + 0.05, 0, 1)
    out = fr.copy()
    out[..., :3] = gold * 0.82 + rgb * 0.18
    return out


def flame_noise(h, w, seed):
    """tall-stretched noise (vertical tongues), tiled 2x vertically so it can scroll up"""
    r = np.random.default_rng(seed)
    n = np.zeros((2 * h, w), np.float32)
    for cell_w, cell_h, amp in ((10, 40, 0.6), (5, 18, 0.4)):
        small = r.random((2 * h // cell_h + 2, w // cell_w + 2)).astype(np.float32)
        n += cv2.resize(small, (w + 2 * cell_w, 2 * h + 2 * cell_h), interpolation=cv2.INTER_CUBIC)[:2 * h, :w] * amp
    return n


def ssj_aura(mask, t, noise):
    """flickering golden flame aura around the body silhouette, tongues rising and spiky at the top"""
    h, w = mask.shape
    soft = np.clip(cv2.GaussianBlur(cv2.dilate(mask, np.ones((9, 9), np.uint8)), (0, 0), 6) * 1.6, 0, 1)
    rise = np.zeros_like(soft)
    for k in range(1, 13):   # drag the silhouette upward: flames lick high above the head
        rise = np.maximum(rise, np.roll(soft, -k * 8, axis=0) * (1 - k / 14))
    body = np.clip(cv2.GaussianBlur(mask, (0, 0), 14) * 2.2, 0, 1)
    field = np.maximum(rise, body)
    off = int(t * 420) % h
    nz = noise[off:off + h]
    flame = np.clip((field * (0.55 + nz) - 0.45) * 2.2, 0, 1)
    flicker = 0.85 + 0.15 * math.sin(t * 47) * math.sin(t * 23)
    shell = flame * (1 - cv2.dilate(mask, np.ones((3, 3), np.uint8)) * 0.92) * flicker
    return shell


def over(dst, src, x, y, flip=False):
    """alpha-composite RGBA float `src` onto RGB float `dst` with top-left at (x, y)"""
    if flip:
        src = src[:, ::-1]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a


def add(dst, layer):
    np.add(dst, layer, out=dst)


def glow_layer(mask, color, sigma, gain):
    g = cv2.GaussianBlur(mask, (0, 0), sigma)
    return g[..., None] * (np.asarray(color, np.float32) / 255) * gain


def disc(h, w, cx, cy, r, soft):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - cx, (yy - cy))
    return np.clip(1 - (d - r) / max(soft, 1e-3), 0, 1)


def ring(h, w, cx, cy, rx, ry, width):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - cx) / max(rx, 1), (yy - cy) / max(ry, 1))
    return np.clip(1 - np.abs(d - 1) * max(rx, ry) / width, 0, 1)


class Clip:
    def __init__(self, seed):
        rnd = random.Random(seed)
        self.home = (1, 1)
        self.foes = [(0, 6), (1, 7), (2, 5)]
        self.events = []      # (t, kind, data)
        t = sum(ULT_STEPS) / 1000
        self.charge_end = t
        self.charge_peak = sum(ULT_STEPS[:8]) / 1000     # CHARGE_PEAK = step 8
        pos = self.home
        self.timeline = [(0.0, t, 'ult', None, self.home, False)]
        for i in range(5):
            name = 'omniFinal' if i == 4 else rnd.choice(('omni1', 'omni2', 'omni3', 'omni5'))
            foe = rnd.randrange(3)
            fr, fc = self.foes[foe]
            side = rnd.choice((-1, 1))
            dest = (fr, fc + side)
            n, ms = ROWS[name][1], ROWS[name][2]
            dur = n * ms / 1000
            self.events.append((t, 'vanish', pos))
            self.events.append((t, 'arrive', dest))
            self.events.append((t + HIT[name] * ms / 1000, 'impact', foe))
            self.timeline.append((t, t + dur, name, foe, dest, side > 0))
            pos = dest
            t += dur + GAP
        self.events.append((t, 'vanish', pos))
        self.events.append((t, 'arrive', self.home))
        self.events.append((t, 'settle', self.home))
        self.timeline.append((t, t + 1.2, 'idle', None, self.home, False))
        self.total = t + 1.2


def screen(cellrc):
    r, c = cellrc
    return COL0 + c * CELL + CELL // 2, FLOOR_Y[r]


def render(out_dir: Path, seed: int):
    out_dir.mkdir(parents=True, exist_ok=True)
    atlas = load_atlas()
    bg = np.array(Image.open(ROOT / 'public/backgrounds/forest-1.webp').convert('RGB')).astype(np.float32) / 255
    bh = int(bg.shape[0] * W / bg.shape[1])
    bg = cv2.resize(bg, (W, bh), interpolation=cv2.INTER_AREA)[bh - H:bh]
    bg *= 0.82
    slime = np.array(Image.open(ROOT / 'public/sprites/enemy-slime.png').convert('RGBA')).astype(np.float32) / 255
    slime_idle = [slime[0:100, i * 132:(i + 1) * 132] for i in range(4)]
    clip = Clip(seed)
    frames = int(clip.total * FPS)
    rng = np.random.default_rng(seed)
    motes = []          # [x, y, vx, vy, life, max]
    sparks = []
    flames = []         # rising flame streaks of the charge
    aura_noise = flame_noise(H, W, seed + 11)
    ssj_sparks = []     # [x, y, vx, vy, life]
    proc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                             str(out_dir / 'golden-omnislash-preview.mp4')], stdin=subprocess.PIPE)
    thumbs = []
    thumb_at = [0.2, clip.charge_peak + 0.05] + [e[0] + 0.02 for e in clip.events if e[1] == 'arrive'][:3] + \
               [e[0] + 0.02 for e in clip.events if e[1] == 'impact'] + [clip.total - 0.8]
    for f in range(frames):
        t = f / FPS
        img = bg.copy()
        fx = np.zeros_like(img)
        # --- enemies (flash + shake when hit)
        for k, rc in enumerate(clip.foes):
            x, y = screen(rc)
            hit_age = min([t - e[0] for e in clip.events if e[1] == 'impact' and e[2] == k and t >= e[0]] or [9])
            sx = int(4 * math.sin(hit_age * 90)) if hit_age < 0.18 else 0
            spr = cv2.resize(slime_idle[int(t * 6 + k) % 4], (int(132 * S), int(100 * S)), interpolation=cv2.INTER_CUBIC).clip(0, 1)
            if hit_age < 0.08:
                spr[..., :3] = spr[..., :3] * 0.45 + np.array([1, .9, .6]) * 0.55
            over(img, spr, x - int(66 * S) + sx, y - int(86 * S), flip=True)
        # --- hero
        seg = [s for s in clip.timeline if s[0] <= t][-1]   # the gap between strikes holds the last pose
        t0, t1, name, foe, at, left = seg
        row, n, ms = ROWS[name]
        local = t - t0
        if name == 'ult':
            acc, i = 0, 0
            for i, st in enumerate(ULT_STEPS):
                acc += st / 1000
                if local < acc:
                    break
        elif name == 'idle':
            i = int(local / 0.11) % n
        else:
            i = min(n - 1, int(local / (ms / 1000)))  # held on the last frame through the gap
        fr = cell(atlas, row, i)
        white = None
        golden = name.startswith('omni')
        if golden:   # user 2026-12-05: golden powered-up form during the teleport strikes
            fr, white = goldify(fr)
            fr = golden_body(fr)
        hx, hy = screen(at)
        # face the struck enemy
        if foe is not None:
            left = screen(clip.foes[foe])[0] < hx
        x0 = hx - int((CW - RX if left else RX) * S)
        y0 = hy - int(RY * S)
        # appear: fade in during the first 70 ms after a blink
        since = min([t - e[0] for e in clip.events if e[1] == 'arrive' and t >= e[0]] or [9])
        if since < 0.07:
            fr = fr.copy(); fr[..., 3] *= since / 0.07
        if golden:
            bm = np.zeros((H, W), np.float32)
            fa = fr[..., 3][:, ::-1] if left else fr[..., 3]
            ys, xs = slice(max(0, y0), min(H, y0 + fr.shape[0])), slice(max(0, x0), min(W, x0 + fr.shape[1]))
            bm[ys, xs] = fa[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
            aura = ssj_aura(bm, t, aura_noise)
            # flame behind the body: outer orange, gold core, pale tips
            img = img * (1 - np.clip(aura, 0, 1)[..., None] * 0.45) + glow_layer(aura, (255, 140, 20), 2, 1.1)
            add(fx, glow_layer(aura, GOLD, 1, 0.8))
            add(fx, glow_layer(aura, GOLD_HI, 6, 0.2))
            add(fx, glow_layer(bm, GOLD, 12, 0.2))
            ys_, xs_ = np.nonzero(bm > 0.5)
            if len(ys_):
                for _ in range(3):
                    j = rng.integers(len(ys_))
                    ssj_sparks.append([float(xs_[j]), float(ys_[j]), rng.normal(0, 30), -rng.uniform(150, 320), rng.uniform(0.2, 0.45)])
        over(img, fr, x0, y0, flip=left)
        if ssj_sparks:
            sl = np.zeros((H, W), np.float32)
            keep = []
            for sp in ssj_sparks:
                sp[0] += sp[2] / FPS; sp[1] += sp[3] / FPS; sp[4] -= 1 / FPS
                if sp[4] > 0 and 0 <= sp[0] < W and 0 <= sp[1] < H:
                    cv2.line(sl, (int(sp[0]), int(sp[1])), (int(sp[0] - sp[2] * 0.02), int(sp[1] - sp[3] * 0.02)), min(1.0, sp[4] * 3), 2)
                    keep.append(sp)
            ssj_sparks = keep
            add(fx, glow_layer(sl, GOLD_HI, 1, 1.4))
            add(fx, glow_layer(sl, GOLD, 4, 1.0))
        if white is not None:
            m = np.zeros((H, W), np.float32)
            wm = white[:, ::-1] if left else white
            ys, xs = slice(max(0, y0), min(H, y0 + fr.shape[0])), slice(max(0, x0), min(W, x0 + fr.shape[1]))
            m[ys, xs] = wm[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
            add(fx, glow_layer(m, GOLD, 5, 1.6))
            add(fx, glow_layer(m, (255, 150, 40), 16, 1.1))
        # --- charge (user 2026-12-05: centred under the body between both feet, and grander):
        #     rune circle (2 counter-rotating dashed rings + filled disc) under the feet centre, a light pillar,
        #     rising flame streaks, motes spiralling in, sword-tip flare; at CHARGE_PEAK a flash + shockwave
        if t < clip.charge_end + 0.25:
            ends = t >= clip.charge_end
            fade = 1.0 if not ends else max(0.0, 1 - (t - clip.charge_end) / 0.25)
            k = min(1, t / 0.3)
            # feet centre of the CURRENT frame (the charge stance is wide: the root sits on the front foot)
            al = fr[..., 3][:, ::-1] if left else fr[..., 3]
            ys_, xs_ = np.nonzero(al > 0.4)
            if len(ys_):
                low = ys_ > ys_.max() - 10 * S
                cx = x0 + int((xs_[low].min() + xs_[low].max()) / 2)
                cy = y0 + int(ys_.max())
                top = (x0 + int(xs_[ys_ == ys_.min()].mean()), y0 + int(ys_.min()))
            else:
                cx, cy = screen(clip.home); top = (cx, cy - 120)
            pulse = 0.8 + 0.2 * math.sin(t * 18)
            gain = fade * k
            # rune circle
            R = 70 * k + 10
            add(fx, ring(H, W, cx, cy, R, R * 0.28, 3.5)[..., None] * GOLD / 255 * 1.5 * pulse * fade)
            add(fx, ring(H, W, cx, cy, R * 0.72, R * 0.72 * 0.28, 2.5)[..., None] * GOLD_HI / 255 * 1.0 * fade)
            runes = np.zeros((H, W), np.float32)
            for ring_r, spd, n in ((R * 1.12, 140, 12), (R * 0.86, -200, 8)):
                for j in range(n):
                    a0 = (t * spd + j * 360 / n) % 360
                    cv2.ellipse(runes, (cx, cy), (int(ring_r), int(ring_r * 0.28)), 0, a0, a0 + 360 / n * 0.45, 1.0, 2)
            add(fx, glow_layer(runes, GOLD_HI, 1, 1.6 * gain))
            add(fx, glow_layer(runes, GOLD, 6, 1.3 * gain))
            add(fx, disc(H, W, cx, cy, 0, R * 0.9)[..., None] * GOLD / 255 * 0.4 * gain)
            # light pillar from the feet up past the head
            yy, xx = np.mgrid[0:H, 0:W]
            hgt = 260 * S * min(1, t / 0.4)
            up = np.clip((cy - yy) / max(hgt, 1), 0, 1)
            col = np.exp(-((xx - cx) / (26 * S * (0.8 + 0.2 * pulse))) ** 2) * (yy <= cy) * (1 - up) ** 1.4
            add(fx, col[..., None] * GOLD / 255 * 0.28 * gain)
            core = np.exp(-((xx - cx) / (7 * S)) ** 2) * (yy <= cy) * (1 - up) ** 2
            add(fx, core[..., None] * GOLD_HI / 255 * 0.22 * gain)
            # body glow
            body = np.zeros((H, W), np.float32)
            ys, xs = slice(max(0, y0), min(H, y0 + fr.shape[0])), slice(max(0, x0), min(W, x0 + fr.shape[1]))
            body[ys, xs] = al[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
            add(fx, glow_layer(body, GOLD, 5, 0.45 * gain * pulse))
            add(fx, glow_layer(body, (255, 140, 30), 18, 0.4 * gain))
            # flame streaks rising around the body
            if not ends:
                for _ in range(2):
                    flames.append([cx + rng.normal(0, 30 * S), cy - rng.uniform(0, 8), rng.normal(0, 6), -rng.uniform(220, 380), 0, rng.uniform(.25, .45)])
                # motes spiralling in from the rim
                for _ in range(4):
                    ang = rng.uniform(0, 2 * math.pi); rr = R * 1.4
                    motes.append([cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.3 - rng.uniform(0, 30),
                                  -math.cos(ang) * rr * 1.6, -rng.uniform(120, 240), 0, rng.uniform(.4, .7)])
            # sword-tip flare (grows through the raise, blazes from the peak)
            peak = clip.charge_peak
            fl = min(1, max(0, (t - 0.2) / max(peak - 0.2, 1e-3))) * fade
            if fl > 0:
                sx_, sy_ = top
                star = np.zeros((H, W), np.float32)
                L = (12 + 22 * fl) * S * (0.85 + 0.15 * math.sin(t * 30))
                for ang in (0, 90, 45, 135):
                    th = math.radians(ang + t * 60)
                    ln = L if ang % 90 == 0 else L * 0.5
                    cv2.line(star, (int(sx_ - ln * math.cos(th)), int(sy_ - ln * math.sin(th))),
                             (int(sx_ + ln * math.cos(th)), int(sy_ + ln * math.sin(th))), 1.0, 2)
                add(fx, glow_layer(star, GOLD_HI, 1.5, 1.8 * fl))
                add(fx, glow_layer(star, GOLD, 7, 1.1 * fl))
                add(fx, disc(H, W, sx_, sy_, 4 * fl, 12)[..., None] * GOLD_HI / 255 * 0.8 * fl)
            # CHARGE_PEAK: flash + shockwave
            pa = t - peak
            if 0 <= pa < 0.35:
                a = 1 - pa / 0.35
                rr = 40 + pa * 700
                add(fx, ring(H, W, cx, cy, rr, rr * 0.3, 6)[..., None] * GOLD / 255 * 1.8 * a)
                add(fx, ring(H, W, cx, cy - 60 * S, rr * 0.7, rr * 0.7, 3)[..., None] * GOLD_HI / 255 * 0.5 * a * (rr > 90))
                if pa < 0.08:
                    add(fx, np.full((H, W, 1), 0.18 * (1 - pa / 0.08), np.float32) * GOLD_HI / 255)
                if pa < 1 / FPS:
                    for _ in range(40):
                        ang = rng.uniform(0, 2 * math.pi); sp = rng.uniform(200, 560)
                        sparks.append([cx, cy - 50 * S, math.cos(ang) * sp, math.sin(ang) * sp * 0.6 - 160, 0, rng.uniform(.3, .6)])
        # --- event bursts
        for (te, kind, data) in clip.events:
            age = t - te
            if age < 0 or age > 0.6:
                continue
            if kind == 'vanish' and age < 0.3:
                x, y = screen(data)
                a = 1 - age / 0.3
                slit = np.zeros((H, W), np.float32)
                cv2.line(slit, (x, y - int(150 * S)), (x, y + 4), 1.0, 2)
                add(fx, glow_layer(slit, GOLD_HI, 2, 2.2 * a))
                add(fx, glow_layer(slit, GOLD, 10, 1.4 * a))
                add(fx, disc(H, W, x, y - 60 - age * 160, 14 * (1 - age), 22)[..., None] * GOLD / 255 * a * 0.5)
                if age < 1 / FPS:
                    for _ in range(26):
                        motes.append([x + rng.normal(0, 14), y - rng.uniform(5, 80), rng.normal(0, 30), -rng.uniform(80, 220), 0, rng.uniform(.3, .6)])
            if kind in ('arrive', 'settle') and age < 0.35:
                x, y = screen(data)
                a = 1 - age / 0.35
                r = 14 + age * (220 if kind == 'arrive' else 160)
                add(fx, ring(H, W, x, y - 2, r, r * 0.3, 4)[..., None] * GOLD / 255 * 1.6 * a)
                if kind == 'arrive':
                    add(fx, disc(H, W, x, y - 55, 16 * a, 30)[..., None] * GOLD / 255 * 0.55 * a)
            if kind == 'impact' and age < 0.32:
                x, y = screen(clip.foes[data]); y -= int(30 * S)
                a = 1 - age / 0.32
                star = np.zeros((H, W), np.float32)
                L = 70 * (0.5 + age * 2)
                for ang in (0, 90, 45, 135):
                    th = math.radians(ang + 15)
                    ln = L if ang % 90 == 0 else L * 0.55
                    cv2.line(star, (int(x - ln * math.cos(th)), int(y - ln * math.sin(th))),
                             (int(x + ln * math.cos(th)), int(y + ln * math.sin(th))), 1.0, 3 if ang % 90 == 0 else 2)
                add(fx, glow_layer(star, GOLD_HI, 2, 2.0 * a))
                add(fx, glow_layer(star, GOLD, 9, 2.4 * a))
                add(fx, ring(H, W, x, y, 20 + age * 300, 20 + age * 300, 5)[..., None] * GOLD / 255 * 1.4 * a)
                add(fx, disc(H, W, x, y, 10 * a + 3, 18)[..., None] * GOLD_HI / 255 * 0.9 * a)
                if age < 1 / FPS:
                    for _ in range(34):
                        ang = rng.uniform(0, 2 * math.pi); sp = rng.uniform(180, 520)
                        sparks.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp - 120, 0, rng.uniform(.25, .5)])
        # --- particles
        pl = np.zeros((H, W), np.float32)
        for p in motes:
            p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[4] += 1 / FPS
            if 0 <= p[0] < W and 0 <= p[1] < H:
                cv2.circle(pl, (int(p[0]), int(p[1])), 2, float(1 - p[4] / p[5]), -1)
        motes[:] = [p for p in motes if p[4] < p[5]]
        for p in sparks:
            ox, oy = p[0], p[1]
            p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[3] += 900 / FPS; p[2] *= 0.96; p[4] += 1 / FPS
            cv2.line(pl, (int(ox), int(oy)), (int(p[0]), int(p[1])), float(1 - p[4] / p[5]), 2)
        sparks[:] = [p for p in sparks if p[4] < p[5]]
        for p in flames:
            ox, oy = p[0], p[1]
            p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[4] += 1 / FPS
            a = 1 - p[4] / p[5]
            cv2.line(pl, (int(ox), int(oy + 18 * S)), (int(p[0]), int(p[1])), float(a * 0.45), 1)
        flames[:] = [p for p in flames if p[4] < p[5]]
        add(fx, glow_layer(pl, GOLD_HI, 1, 1.6))
        add(fx, glow_layer(pl, GOLD, 5, 1.2))
        out = 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(fx, 0, 1))   # screen blend
        frame = (np.clip(out, 0, 1) * 255).astype(np.uint8)
        proc.stdin.write(frame.tobytes())
        if thumb_at and t >= thumb_at[0]:
            thumbs.append((t, frame))
            thumb_at.pop(0)
    proc.stdin.close()
    proc.wait()
    # contact sheet
    tw, th = W // 2, H // 2
    cols = 3
    rows_n = math.ceil(len(thumbs) / cols)
    sheet = Image.new('RGB', (tw * cols, th * rows_n), (20, 20, 24))
    labels = ['CHARGE', 'CHARGE PEAK', 'ARRIVE 1', 'ARRIVE 2', 'ARRIVE 3', 'HIT 1', 'HIT 2', 'HIT 3', 'HIT 4', 'HIT 5', 'RETURN']
    from PIL import ImageDraw
    for k, (tt, fr) in enumerate(thumbs):
        im = Image.fromarray(fr).resize((tw, th), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im)
        d.text((8, 6), f'{labels[k] if k < len(labels) else ""}  {tt:.2f}s', fill=(255, 230, 150))
        sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
    sheet.save(out_dir / 'golden-omnislash-frames.png')
    print({'seconds': round(clip.total, 2), 'strikes': [s[2] for s in clip.timeline[1:-1]], 'frames': frames})


if __name__ == '__main__':
    render(Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/reviews/aren-omnislash-vfx'), int(sys.argv[2]) if len(sys.argv) > 2 else 5)
