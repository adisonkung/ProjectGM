"""Raven VFX (user 2026-12-09: "ใส่ VFX ไปก่อนเลยนะ"), drawn in code in the spec palette: shadow black, deep blood
crimson, burgundy, bright scarlet, pale crimson highlights. No fire, lightning or gore.

Normal attack  · rv-atk-slash     small crimson downward axe arc on the caster (overhead → the ground in front)
               · rv-atk-hit       small crimson impact on the target
S1 Crimson     · rv-s1-slash      one downward slash crescent on the target, reused for each of the two hits
Double Cleave  · rv-s1-hit        compact scarlet impact + dark splinters, one per hit
S2 Crimson     · rv-s2-slash      one wide horizontal crescent at chest height, behind → in front (STRIKE_START)
Sweep          · rv-s2-hit        horizontal cut flash on every enemy the sweep hits
Ult            · rv-ult-charge    A: crimson-black energy gathering at the axe head + a dark ground stain (CHARGE_START)
Executioner's  · rv-ult-slam      B: a huge downward crescent from above the apex to the ground in front (STRIKE_START)
Descent        · rv-ult-impact    C: heavy ground impact on the target: flash, radial shockwave, ground cracks, stone
                                  fragments thrown up, dark dust (the damage event itself comes from the clip)

Normal blending with a shadow-black rim (light additive colours vanish on the bright grass maps). Drawn at 1.5 × atlas
pixels (FxDef scale 4/9: × FX_SCALE 1.5 = 2/3 atlas px per drawn px), supersampled ×3. Raven atlas: root (130, 185) in
a 260 × 200 cell, idle body 80 px.
usage: python3 tools/sprites/raven_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys

import numpy as np

from aren_vfx import Canvas, disc, ease_out, ring_mask, strip
from han_vfx import arc_band, seg

SHADOW = np.array([22, 8, 12], np.float32) / 255
BLOOD = np.array([125, 10, 22], np.float32) / 255
BURGUNDY = np.array([88, 14, 36], np.float32) / 255
SCARLET = np.array([235, 35, 45], np.float32) / 255
PALE = np.array([255, 190, 190], np.float32) / 255
STONE = np.array([96, 82, 80], np.float32) / 255
S = 1.5  # drawn px per atlas px


def blade(cv, band, a, width=1.0):
    """a crimson crescent: shadow rim → blood body → scarlet edge → pale highlight"""
    cv.add(cv.glow(band, 2.6 * width), SHADOW, 0.7 * a)
    cv.add(cv.glow(band, 1.4 * width), BLOOD, 0.9 * a)
    cv.add(band ** 1.6, SCARLET, 0.95 * a)
    cv.add(band ** 4, PALE, 0.85 * a)


def cut_star(cv, x, y, cx, cy, size, alpha, ang=0.0):
    """a thin cross-shaped cut flash, rotated"""
    if size < 0.5 or alpha <= 0:
        return
    c, s = math.cos(ang), math.sin(ang)
    u = (x - cx) * c + (y - cy) * s
    v = -(x - cx) * s + (y - cy) * c
    long = np.clip(1 - np.abs(v) / (size * 0.08 + 0.4), 0, 1) * np.clip(1 - np.abs(u) / size, 0, 1) ** 1.5
    short = np.clip(1 - np.abs(u) / (size * 0.08 + 0.4), 0, 1) * np.clip(1 - np.abs(v) / (size * 0.45), 0, 1) ** 2
    m = np.maximum(long, short)
    cv.add(cv.glow(m, 1.2), BLOOD, alpha)
    cv.add(m, PALE, alpha)


def shard(cv, x, y, cx, cy, size, ang, color, alpha):
    """an angular splinter / stone fragment (rotated diamond) with a dark rim"""
    if alpha <= 0:
        return
    c, s = math.cos(ang), math.sin(ang)
    u = (x - cx) * c + (y - cy) * s
    v = -(x - cx) * s + (y - cy) * c
    m = (np.clip(1 - (np.abs(u) / size + np.abs(v) / (size * 0.55)), 0, 1) > 0).astype(np.float32)
    cv.add(cv.glow(m, 0.7), SHADOW, 0.6 * alpha)
    cv.add(m, color, alpha)


# ------------------------------------------------------------------ basic Axe Strike
def atk_slash(n=10):
    """canvas 200 × 200, feet at (60, 185): overhead (−10, −110) → the axe on the ground (+62, 0)"""
    W, H, FX, FY = 200, 200, 60, 185
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = FX + 4 * S, FY - 46 * S
        start = -math.pi * 0.62
        head = start + (math.pi * 0.62 + 0.62) * ease_out(min(1, t * 2.0))
        tail = max(start - 0.2, head - 1.7 * (1 - 0.5 * t))
        a = 1 if t < 0.5 else max(0, (1 - t) / 0.5)
        band, k = arc_band(x, y, cx, cy, 56 * S, 62 * S, tail, head, 0.6, 13)
        blade(cv, band * k ** 1.2, a, 0.8)
        out.append(cv.image())
    return out


def small_hit(n=10, seed=5, size=1.0):
    """canvas 120 × 120, centre (60, 60): crimson flash + cut star + splinters"""
    W, H, CX, CY = 120, 120, 60, 60
    rng = random.Random(seed)
    sp = [(rng.uniform(0, 2 * math.pi), rng.uniform(16, 34) * size, rng.uniform(2, 3.5) * size) for _ in range(7)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        r = 15 * size * (0.6 + 0.7 * ease_out(t))
        cv.add(cv.glow(disc(x, y, CX, CY, r), r * 0.45), BLOOD, 0.75 * a)
        cv.add(cv.glow(disc(x, y, CX, CY, r * 0.4 * (1 - 0.7 * t)), 3), PALE, a)
        cut_star(cv, x, y, CX, CY, 30 * size * (1 - 0.4 * t), a, ang=-0.6)
        for ang, d, sz in sp:
            dd = d * ease_out(min(1, t * 1.5))
            shard(cv, x, y, CX + math.cos(ang) * dd, CY + math.sin(ang) * dd, sz, ang, SCARLET, min(1, 1.8 * a))
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S1 Crimson Double Cleave
def s1_slash(n=10):
    """canvas 140 × 200, the cut lands at (70, 150): a vertical crescent falling onto the target"""
    W, H, CX, GY = 140, 200, 70, 150
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = CX - 34, GY - 60
        start = -math.pi * 0.45
        head = start + (math.pi * 0.45 + 0.35) * ease_out(min(1, t * 2.4))
        tail = max(start - 0.1, head - 1.5 * (1 - 0.55 * t))
        a = 1 if t < 0.4 else max(0, (1 - t) / 0.6)
        band, k = arc_band(x, y, cx, cy, 52, 92, tail, head, 0.6, 15)
        blade(cv, band * k ** 1.1, a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S2 Crimson Sweep
def s2_slash(n=12):
    """canvas 300 × 160, feet at (90, 145): a flat wide crescent at chest height (−45 atlas), behind → in front"""
    W, H, FX, FY = 300, 160, 90, 145
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = FX + 6 * S, FY - 42 * S
        start = -math.pi * 1.05   # behind, slightly above
        head = start + (math.pi * 1.2) * ease_out(min(1, t * 1.9))
        tail = max(start - 0.15, head - 2.2 * (1 - 0.5 * t))
        a = 1 if t < 0.45 else max(0, (1 - t) / 0.55)
        band, k = arc_band(x, y, cx, cy, 110 * S * 0.82, 26 * S, tail, head, 0.7, 19)
        blade(cv, band * k ** 1.0, a, 1.2)
        out.append(cv.image())
    return out


def s2_hit(n=10):
    """canvas 120 × 80, centre (60, 40): a horizontal cut line + flash"""
    W, H, CX, CY = 120, 80, 60, 40
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        L = 18 + 36 * ease_out(min(1, t * 2))
        line = seg(x, y, CX - L, CY + 3, CX + L, CY - 3, 1.6 * (1 - 0.6 * t))
        cv.add(cv.glow(line, 2.2), BLOOD, 0.9 * a)
        cv.add(line, PALE, a)
        cv.add(cv.glow(disc(x, y, CX, CY, 9 * (1 - 0.5 * t)), 4), SCARLET, 0.7 * a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ Ult Executioner's Descent
def ult_charge(n=20):
    """canvas 200 × 180, feet at (80, 165): energy gathering at the low axe head (+32, −14) + a dark ground stain"""
    W, H, FX, FY = 200, 180, 80, 165
    rng = random.Random(23)
    motes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0, 1), rng.uniform(26, 48)) for _ in range(16)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        a = min(1, t * 3) * (1 if t < 0.85 else (1 - t) / 0.15)
        ax, ay = FX + 32 * S, FY - 14 * S
        cv.add(cv.glow(disc(x, (y - FY) * 3.4 + FY, FX + 10, FY, 40 + 10 * t), 6), SHADOW, 0.65 * a)
        cv.add(ring_mask(x, y, FX + 10, FY, 52 - 26 * t, 1.2, flat=0.28), BURGUNDY, 0.8 * a)
        pulse = 0.75 + 0.25 * math.sin(t * 14)
        r = 9 + 9 * t
        cv.add(cv.glow(disc(x, y, ax, ay, r * 1.3), r * 0.7), SHADOW, 0.7 * a)
        cv.add(cv.glow(disc(x, y, ax, ay, r), r * 0.5), BLOOD, 0.85 * a * pulse)
        cv.add(cv.glow(disc(x, y, ax, ay, r * 0.35), 2.5), SCARLET, a * pulse)
        for ang, ph, d in motes:   # dark motes pulled in toward the axe
            u = (t * 1.8 + ph) % 1
            dd = d * (1 - u)
            px, py = ax + math.cos(ang) * dd, ay + math.sin(ang) * dd * 0.8
            al = a * math.sin(math.pi * u)
            cv.add(seg(x, y, px, py, px + math.cos(ang) * 5, py + math.sin(ang) * 4, 0.9), SCARLET, al)
        out.append(cv.image())
    return out


def ult_slam(n=14):
    """canvas 240 × 300, feet at (80, 285): a huge crescent from high above (the apex) down to the ground (+58, 0)"""
    W, H, FX, FY = 240, 300, 80, 285
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = FX + 2 * S, FY - 70 * S
        start = -math.pi * 0.6
        head = start + (math.pi * 0.6 + 0.62) * ease_out(min(1, t * 1.7))
        tail = max(start - 0.2, head - 2.0 * (1 - 0.45 * t))
        a = 1 if t < 0.55 else max(0, (1 - t) / 0.45)
        band, k = arc_band(x, y, cx, cy, 58 * S, 90 * S, tail, head, 0.8, 23)
        blade(cv, band * k ** 1.1, a, 1.4)
        out.append(cv.image())
    return out


def ult_impact(n=18):
    """canvas 300 × 200, ground point at (150, 150): flash, radial shockwave, cracks, stone fragments, dark dust"""
    W, H, GX, GY = 300, 200, 150, 150
    rng = random.Random(61)
    stones = [(rng.uniform(-2.9, -0.25), rng.uniform(30, 80), rng.uniform(3.5, 7), rng.uniform(0, 3)) for _ in range(16)]
    cracks = []
    for _ in range(9):
        ang = rng.choice([rng.uniform(-0.35, 0.35), rng.uniform(math.pi - 0.35, math.pi + 0.35)])
        pts, px, py = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(4):
            ang += rng.uniform(-0.5, 0.5)
            step = rng.uniform(10, 22)
            px, py = px + math.cos(ang) * step, py + math.sin(ang) * step * 0.3
            pts.append((px, py))
        cracks.append(pts)
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        # dark dust, low and spreading
        dust = disc(x, (y - GY) * 2.6 + GY, GX, GY, 26 + 90 * ease_out(t))
        cv.add(cv.glow(dust, 9), SHADOW, 0.55 * math.sin(math.pi * min(1, t * 1.2)))
        # ground cracks: drawn in quickly, glow fades, the dark line lingers
        grow = ease_out(min(1, t * 3))
        for pts in cracks:
            m = len(pts) - 1
            for j in range(m):
                if j / m > grow:
                    break
                (x0, y0), (x1, y1) = pts[j], pts[j + 1]
                line = seg(x, y, GX + x0, GY + y0, GX + x1, GY + y1, 1.3 - 0.2 * j)
                cv.add(cv.glow(line, 1.4), SCARLET, 0.8 * max(0, 1 - t * 1.6))
                cv.add(line, SHADOW, 0.9 * (1 - t ** 3))
        # radial shockwave (two rings, flat on the ground)
        for k, (r0, r1, w, col) in enumerate(((16, 120, 3.0, BLOOD), (10, 85, 1.8, SCARLET))):
            rr = r0 + (r1 - r0) * ease_out(t)
            ring = ring_mask(x, y, GX, GY, rr, w * (1 - 0.5 * t), flat=0.26)
            cv.add(cv.glow(ring, 1.6), SHADOW, 0.6 * a)
            cv.add(ring, col, (0.95 if k else 0.85) * a)
        # flash + crimson burst
        cy = GY - 24
        r = 34 * (0.5 + 0.7 * ease_out(min(1, t * 1.6)))
        burst = a ** 1.4
        cv.add(cv.glow(disc(x, y, GX, cy, r), r * 0.4), BLOOD, 0.8 * burst)
        cv.add(cv.glow(disc(x, y, GX, cy, r * 0.45 * (1 - 0.8 * t)), 4), PALE, burst)
        cut_star(cv, x, y, GX, cy, 48 * (1 - 0.5 * t), burst, ang=math.pi / 2)
        # stone fragments thrown up, falling back
        for ang, d, size, rot in stones:
            dd = d * ease_out(min(1, t * 1.4))
            px = GX + math.cos(ang) * dd
            py = GY - 6 + math.sin(ang) * dd + 110 * t * t
            if py < GY + 4:
                shard(cv, x, y, px, py, size * (1 - 0.3 * t), rot + 7 * t, STONE, min(1, 2.4 * a))
        out.append(cv.image())
    return out


FX = {
    'fx-raven-atk-slash.png': atk_slash,
    'fx-raven-atk-hit.png': lambda: small_hit(10, 5, 0.8),
    'fx-raven-s1-slash.png': s1_slash,
    'fx-raven-s1-hit.png': lambda: small_hit(12, 9, 1.15),
    'fx-raven-s2-slash.png': s2_slash,
    'fx-raven-s2-hit.png': s2_hit,
    'fx-raven-ult-charge.png': ult_charge,
    'fx-raven-ult-slam.png': ult_slam,
    'fx-raven-ult-impact.png': ult_impact,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    for name, fn in FX.items():
        frames = fn()
        strip(frames).save(f'{out}/{name}')
        print(name, len(frames), frames[0].size)


if __name__ == '__main__':
    main()
