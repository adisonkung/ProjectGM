"""Fei VFX (user 2026-12-07: "สร้าง vfx ให้ก่อนเลยนะได้เห็นภาพ"), drawn in code in the spec palettes.

Normal attack       · fe-arrow       wooden arrow, metal head, feather fletching, small trail (projectile; last frame =
                                     a compact physical impact)
S1 Swift Volley     · fe-s1-arrow    fast narrow arrow with a pale-green / ivory trail and wind streaks (one asset,
                                     spawned once per shot; last frame = cut sparks)
                    · fe-s1-hit      compact sharp flash + ivory / pale-green cutting sparks on every hit
S2 Piercing Shot    · fe-s2-charge   pale-jade energy gathering at the arrowhead + gold glints (on the drawn bow)
                    · fe-s2-arrow    reinforced arrow: pale-gold head, jade sheath, long thick speed trail
                    · fe-s2-hit      concentrated jade / gold burst with directional shards (single target)
Ult Fivefold Spirit · fe-ult-charge  jade wind ribbons + rising motes around the kneeling archer (under + over)
Arrow               · fe-ult-flash   release flash at the bow, every shot
                    · fe-ult-arrow   spiritual energy arrow (ivory-jade core, emerald sheath, gold edge, long trail)
                    · fe-ult-hit     sharp jade burst + ivory-gold core + wind cuts, every arrow
Icons: skills/fei-{s1,s2,ult}.webp only when assets/heroes/Fei has no icon art (user icons arrived 2026-12-07 → fei.py)

Normal blending with a darker rim (light additive colours vanish on the bright grass maps). Drawn at 1.5 × atlas
pixels (FxDef scale 2/3), supersampled ×3.
usage: python3 tools/sprites/fei_vfx.py [out_dir=public/sprites] [public=public]  → then `npm run sprites:optimize`
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from aren_vfx import Canvas, disc, ease_out, ring_mask, strip

JADE = np.array([120, 235, 170], np.float32) / 255
JADE_D = np.array([20, 130, 85], np.float32) / 255
EMERALD = np.array([40, 190, 110], np.float32) / 255
IVORY = np.array([250, 248, 225], np.float32) / 255
PALE = np.array([215, 255, 180], np.float32) / 255
GOLD = np.array([255, 215, 110], np.float32) / 255
WOOD = np.array([120, 78, 40], np.float32) / 255
STEEL = np.array([200, 205, 210], np.float32) / 255
FEATHER = np.array([235, 230, 215], np.float32) / 255
WHITE = np.array([1, 1, 1], np.float32)


def seg(x, y, x0, y0, x1, y1, r):
    """soft capsule from (x0,y0) to (x1,y1), radius r"""
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / L2, 0, 1)
    d = np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
    return np.clip(r - d + 0.5, 0, 1)


def tri(x, y, tip, base, half):
    """arrowhead pointing +x: tip x, base x, half height at the base (centred on y=cy passed in y)"""
    k = np.clip((tip - x) / max(tip - base, 1e-3), 0, 1)
    return ((x <= tip) & (x >= base) & (np.abs(y) <= half * k + 0.5)).astype(np.float32)


def sparkle(cv, x, y, cx, cy, size, alpha, color=IVORY, core=JADE):
    if size < 0.5 or alpha <= 0:
        return
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    v = np.clip(1 - dx / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dy / size, 0, 1) ** 2
    h = np.clip(1 - dy / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dx / (size * 0.75), 0, 1) ** 2
    cv.add(np.maximum(v, h), color, alpha)
    cv.add(cv.glow(disc(x, y, cx, cy, size * 0.2), size * 0.2), core, alpha * 0.8)


def draw_arrow(cv, x, y, tipx, cy, length, shaft=1.1, head=(7, 3.2), fletch=True, head_col=STEEL):
    """a physical arrow along +x with its point at (tipx, cy)"""
    tail = tipx - length
    cv.add(seg(x, y, tail, cy, tipx - head[0], cy, shaft), WOOD, 1)
    cv.add(seg(x, y, tail, cy - 0.3, tipx - head[0], cy - 0.3, shaft * 0.45), np.array([170, 120, 70], np.float32) / 255, 0.7)
    cv.add(tri(x, y - cy, tipx, tipx - head[0], head[1]), head_col, 1)
    cv.add(tri(x, y - cy + 0.8, tipx - 1, tipx - head[0], head[1] * 0.35), WHITE, 0.6)
    if fletch:
        for s in (-1, 1):
            f = seg(x, y, tail + 1, cy + s * 0.4, tail + 7, cy + s * 0.4, 0.6)
            f = np.maximum(f, ((x > tail) & (x < tail + 7) & (s * (y - cy) > 0) & (s * (y - cy) < 2.8 - (x - tail) * 0.25)).astype(np.float32))
            cv.add(f, FEATHER, 0.95)


def trail(cv, x, y, x0, x1, cy, w, col, dark, alpha=1.0):
    """tapered speed trail from x0 (faint) to x1 (bright), width w at x1"""
    k = np.clip((x - x0) / max(x1 - x0, 1), 0, 1) * (x <= x1)
    m = k * np.clip(1 - np.abs(y - cy) / (0.5 + w * k), 0, 1)
    cv.add(cv.glow(m, 1.4), dark, 0.55 * alpha)
    cv.add(cv.glow(m, 0.6), col, 0.85 * alpha)


def burst(cv, x, y, cx, cy, t, r, rng, col, dark, core, shards=10, size=1.0, spread=1.0):
    """compact burst: core flash, expanding ring, directional shards (mostly forward = +x)"""
    a = 1 - t
    cv.add(cv.glow(disc(x, y, cx, cy, r * (0.5 + 0.5 * t)), r * 0.35), dark, 0.7 * a)
    cv.add(cv.glow(disc(x, y, cx, cy, r * 0.45 * (1 - 0.6 * t)), r * 0.2), core, a)
    cv.add(ring_mask(x, y, cx, cy, r * (0.4 + 0.9 * ease_out(t)), 1.4 * size, flat=0.85), col, 0.9 * a)
    for k in range(shards):
        ang = (rng.uniform(-0.9, 0.9) * spread) if k % 3 else rng.uniform(-math.pi, math.pi)
        d0 = r * 0.3 + r * 1.3 * ease_out(t)
        ln = (3 + rng.uniform(0, 4)) * size * (1 - 0.5 * t)
        px, py = cx + math.cos(ang) * d0, cy + math.sin(ang) * d0
        cv.add(seg(x, y, px, py, px + math.cos(ang) * ln, py + math.sin(ang) * ln, 0.7 * size), col if k % 2 else core, a)
    sparkle(cv, x, y, cx, cy, r * 1.1 * (1 - 0.4 * t), a, color=WHITE, core=col)


# ------------------------------------------------------------------ basic
def arrow(n=5):
    out = []
    for i in range(n):
        cv = Canvas(72, 24)
        x, y = cv.grid()
        if i < n - 1:
            trail(cv, x, y, 8, 34, 12, 1.2, IVORY, np.array([150, 140, 110], np.float32) / 255, 0.5)
            draw_arrow(cv, x, y, 62, 12, 36)
        else:
            t = 0.25
            burst(cv, x, y, 40, 12, t, 6, random.Random(5), IVORY, np.array([140, 110, 70], np.float32) / 255, WHITE, shards=7, size=0.7)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S1 Swift Volley
def s1_arrow(n=5):
    out = []
    rng = random.Random(11)
    streaks = [(rng.uniform(0, 30), rng.uniform(-6, 6), rng.uniform(8, 18)) for _ in range(5)]
    for i in range(n):
        cv = Canvas(96, 28)
        x, y = cv.grid()
        if i < n - 1:
            ph = i / (n - 1)
            trail(cv, x, y, 6, 58, 14, 2.0, PALE, JADE_D, 0.9)
            for (sx, sy, ln) in streaks:
                ox = (sx + ph * 20) % 40 + 10
                cv.add(cv.glow(seg(x, y, ox, 14 + sy, ox + ln, 14 + sy * 0.8, 0.5), 0.5), JADE, 0.55)
            draw_arrow(cv, x, y, 86, 14, 34, head=(7, 3.0))
            cv.add(cv.glow(disc(x, y, 84, 14, 3), 1.5), PALE, 0.6)
        else:
            burst(cv, x, y, 60, 14, 0.2, 6, random.Random(7), PALE, JADE_D, IVORY, shards=8, size=0.8)
        out.append(cv.image())
    return out


def s1_hit(n=9):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(72, 72)
        x, y = cv.grid()
        burst(cv, x, y, 36, 36, t, 9, random.Random(21), PALE, JADE_D, IVORY, shards=10, size=0.9)
        # two crossed cut lines
        a = (1 - t) ** 1.5
        L = 10 + 14 * ease_out(t)
        for s in (-1, 1):
            cv.add(cv.glow(seg(x, y, 36 - L, 36 - s * L * 0.45, 36 + L, 36 + s * L * 0.45, 0.8), 0.4), IVORY, a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S2 Piercing Shot
def s2_charge(n=16):
    out = []
    rng = random.Random(31)
    pts = [(rng.uniform(0, 2 * math.pi), rng.uniform(16, 26), rng.uniform(0, 0.5)) for _ in range(14)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(72, 72)
        x, y = cv.grid()
        cx, cy = 36, 36
        grow = ease_out(min(1, t * 1.4))
        fade = 1 if t < 0.85 else (1 - t) / 0.15
        cv.add(cv.glow(disc(x, y, cx, cy, 5 + 6 * grow), 4), JADE_D, 0.55 * fade)
        cv.add(cv.glow(disc(x, y, cx, cy, 3 + 3 * grow), 1.5), JADE, 0.9 * fade)
        cv.add(cv.glow(disc(x, y, cx, cy, 1.5 + 1.5 * grow), 0.8), IVORY, fade)
        # compressed wind ring spinning in
        cv.add(ring_mask(x, y, cx, cy, 14 - 6 * grow, 1.0, flat=0.55), PALE, 0.6 * fade)
        for (ang, r0, ph) in pts:
            k = (t - ph) / 0.5
            if 0 <= k <= 1:
                rr = r0 * (1 - ease_out(k))
                px, py = cx + math.cos(ang + k * 2) * rr, cy + math.sin(ang + k * 2) * rr * 0.7
                cv.add(cv.glow(disc(x, y, px, py, 1.1), 0.6), GOLD if int(ang * 10) % 3 == 0 else PALE, math.sin(k * math.pi) * fade)
        if t > 0.6:
            sparkle(cv, x, y, cx, cy, 8 + 6 * (t - 0.6) / 0.4, fade, color=WHITE, core=GOLD)
        out.append(cv.image())
    return out


def s2_arrow(n=5):
    out = []
    for i in range(n):
        cv = Canvas(140, 32)
        x, y = cv.grid()
        if i < n - 1:
            ph = i / (n - 1)
            trail(cv, x, y, 4, 100, 16, 4.5, JADE, JADE_D, 1)
            trail(cv, x, y, 40, 104, 16, 1.6, IVORY, JADE, 0.9)
            for k in range(4):
                ox = 20 + ((k * 23 + ph * 30) % 70)
                for s in (-1, 1):
                    cv.add(cv.glow(seg(x, y, ox, 16 + s * (6 + k % 2 * 2), ox + 14, 16 + s * (5 + k % 2 * 2), 0.5), 0.4), PALE, 0.6)
            draw_arrow(cv, x, y, 130, 16, 40, shaft=1.5, head=(10, 4.2), head_col=GOLD)
            cv.add(cv.glow(disc(x, y, 126, 16, 4), 2.5), GOLD, 0.55)
        else:
            burst(cv, x, y, 100, 16, 0.15, 8, random.Random(9), JADE, JADE_D, IVORY, shards=10)
        out.append(cv.image())
    return out


def s2_hit(n=12):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(110, 110)
        x, y = cv.grid()
        burst(cv, x, y, 55, 55, t, 15, random.Random(41), JADE, JADE_D, GOLD, shards=16, size=1.3, spread=0.8)
        a = (1 - t) ** 1.2
        # radial streaks, the forward ones longer
        for k in range(8):
            ang = k * math.pi / 4
            L = (16 + 22 * ease_out(t)) * (1.5 if abs(math.cos(ang)) > 0.9 and math.cos(ang) > 0 else 1)
            r0 = 8 + 12 * t
            cv.add(cv.glow(seg(x, y, 55 + math.cos(ang) * r0, 55 + math.sin(ang) * r0, 55 + math.cos(ang) * L,
                                  55 + math.sin(ang) * L, 0.8), 0.5), GOLD if k % 2 else IVORY, a * 0.9)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ Ultimate
def ult_charge(n=24, layer='front'):
    """jade wind ribbons circling the kneeling body + rising motes; 'back' = the far half of the ribbons + a ground glow"""
    out = []
    rng = random.Random(61)
    motes = [(rng.uniform(-30, 30), rng.uniform(0, 1), rng.uniform(0.5, 1)) for _ in range(18)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(120, 150)
        x, y = cv.grid()
        cx, gy = 60, 130
        a = min(1, t * 4) * (1 if t < 0.85 else (1 - t) / 0.15)
        if layer == 'back':
            cv.add(cv.glow(disc(x, (y - gy) * 3 + gy, cx, gy, 30), 5), JADE_D, 0.45 * a)
            cv.add(ring_mask(x, y, cx, gy, 26 + 3 * math.sin(t * 9), 1.2, flat=0.3), JADE, 0.6 * a)
        # three ribbons spiralling up
        for k in range(3):
            base = t * 2 * math.pi * 1.5 + k * 2 * math.pi / 3
            pts = []
            for s in range(28):
                u = s / 27
                ang = base + u * 2.4
                front = math.sin(ang) > 0
                if (layer == 'front') != front:
                    pts.append(None)
                    continue
                r = 26 - 8 * u
                pts.append((cx + math.cos(ang) * r, gy - 8 - u * 80, u))
            for p, q in zip(pts, pts[1:]):
                if p and q:
                    w = 1.6 * math.sin(p[2] * math.pi) + 0.3
                    cv.add(cv.glow(seg(x, y, p[0], p[1], q[0], q[1], w), 0.6), JADE if k else PALE, 0.8 * a * math.sin(p[2] * math.pi))
        if layer == 'front':
            for (mx, ph, sp) in motes:
                k2 = (t * sp + ph) % 1
                cv.add(cv.glow(disc(x, y, cx + mx * (1 - 0.3 * k2), gy - 10 - k2 * 100, 1.2), 0.6), GOLD if mx > 20 else PALE,
                       math.sin(k2 * math.pi) * a)
        out.append(cv.image())
    return out


def ult_flash(n=8):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(64, 64)
        x, y = cv.grid()
        a = (1 - t) ** 1.3
        cv.add(cv.glow(disc(x, y, 32, 32, 6 + 10 * t), 3), JADE_D, 0.5 * a)
        sparkle(cv, x, y, 32, 32, 10 + 10 * ease_out(t), a, color=WHITE, core=JADE)
        cv.add(ring_mask(x, y, 32, 32, 6 + 18 * ease_out(t), 1.2, flat=0.6), PALE, 0.8 * a)
        out.append(cv.image())
    return out


def ult_arrow(n=6):
    out = []
    for i in range(n):
        cv = Canvas(150, 36)
        x, y = cv.grid()
        cy = 18
        if i < n - 1:
            ph = i / (n - 1)
            trail(cv, x, y, 2, 112, cy, 6, EMERALD, JADE_D, 1)
            trail(cv, x, y, 30, 118, cy, 2.6, JADE, EMERALD, 1)
            trail(cv, x, y, 70, 122, cy, 1.0, IVORY, JADE, 1)
            for k in range(5):
                ox = 10 + ((k * 19 + ph * 40) % 90)
                s = 1 if k % 2 else -1
                cv.add(cv.glow(seg(x, y, ox, cy + s * (7 + k % 3), ox + 12, cy + s * (6 + k % 3) - s * 2, 0.6), 0.5), PALE, 0.7)
            # luminous arrow: shaft, long head with a gold cutting edge
            cv.add(cv.glow(seg(x, y, 84, cy, 128, cy, 1.4), 0.8), IVORY, 1)
            cv.add(cv.glow(tri(x, y - cy, 144, 126, 5), 1.0), JADE, 0.9)
            cv.add(tri(x, y - cy, 144, 126, 4), IVORY, 1)
            cv.add(seg(x, y, 128, cy - 3.4, 143, cy - 0.4, 0.5), GOLD, 1)
            cv.add(seg(x, y, 128, cy + 3.4, 143, cy + 0.4, 0.5), GOLD, 1)
            for s in (-1, 1):  # energy fletching
                cv.add(cv.glow(seg(x, y, 84, cy, 78, cy + s * 6, 0.8), 0.6), JADE, 0.9)
        else:
            burst(cv, x, y, 112, cy, 0.15, 9, random.Random(13), JADE, JADE_D, IVORY, shards=10)
        out.append(cv.image())
    return out


def ult_hit(n=12):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(100, 100)
        x, y = cv.grid()
        burst(cv, x, y, 50, 50, t, 13, random.Random(71), JADE, JADE_D, IVORY, shards=14, size=1.2, spread=0.9)
        a = (1 - t) ** 1.4
        for s, off in ((1, 0), (-1, 4)):  # elegant wind cuts
            L = 10 + 20 * ease_out(t)
            cv.add(cv.glow(seg(x, y, 50 - L, 50 + off - s * L * 0.35, 50 + L, 50 + off + s * L * 0.35, 0.9), 0.5), PALE, a)
        cv.add(cv.glow(disc(x, y, 50, 50, 4 * (1 - t)), 1.2), GOLD, a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ icons (160 px, until the art arrives)
def icon(kind):
    S = 160
    cv = Canvas(S, S)
    x, y = cv.grid()
    bg = np.clip(1 - np.hypot(x - 80, y - 80) / 110, 0, 1)
    cv.add(np.ones_like(x), np.array([14, 40, 32], np.float32) / 255, 1)
    cv.add(bg, np.array([30, 90, 60], np.float32) / 255, 0.9)

    def flying(ang, cx, cy, ln, col, glow):
        ca, sa = math.cos(ang), math.sin(ang)
        x0, y0 = cx - ca * ln, cy - sa * ln
        for k in range(4):  # wind streaks
            o = (k - 1.5) * 7
            cv.add(cv.glow(seg(x, y, x0 - ca * 20 - sa * o, y0 - sa * 20 + ca * o, x0 + ca * ln * 0.5 - sa * o, y0 + sa * ln * 0.5 + ca * o, 1.3), 1.2), glow, 0.5)
        cv.add(cv.glow(seg(x, y, x0, y0, cx, cy, 3.2), 3), glow, 0.6)
        cv.add(seg(x, y, x0, y0, cx, cy, 2.2), col, 1)
        hx, hy = cx + ca * 14, cy + sa * 14
        for s in (-1, 1):
            cv.add(seg(x, y, hx, hy, cx - sa * s * 6, cy + ca * s * 6, 1.8), IVORY, 1)
        for s in (-1, 1):
            cv.add(seg(x, y, x0, y0, x0 - ca * 10 - sa * s * 6, y0 - sa * 10 + ca * s * 6, 2), FEATHER, 1)

    if kind == 's1':
        for k, oy in enumerate((-30, 0, 30)):
            flying(-0.15, 120 - k * 6, 80 + oy, 70, np.array([200, 160, 100], np.float32) / 255, JADE)
    elif kind == 's2':
        cv.add(cv.glow(seg(x, y, 10, 80, 120, 80, 12), 10), JADE_D, 0.8)
        cv.add(cv.glow(seg(x, y, 30, 80, 130, 80, 5), 4), JADE, 0.9)
        flying(0, 128, 80, 100, GOLD, GOLD)
        sparkle(cv, x, y, 134, 80, 28, 1, color=WHITE, core=GOLD)
    else:
        cv.add(cv.glow(disc(x, y, 40, 80, 18), 10), GOLD, 0.9)
        cv.add(cv.glow(disc(x, y, 40, 80, 8), 4), IVORY, 1)
        for k in range(5):
            ang = (k - 2) * 0.32
            flying(ang, 40 + math.cos(ang) * 110, 80 + math.sin(ang) * 110, 70, IVORY, JADE)
    im = cv.image().convert('RGB')
    return im


FX = {
    'fx-fei-arrow.png': arrow,
    'fx-fei-s1-arrow.png': s1_arrow,
    'fx-fei-s1-hit.png': s1_hit,
    'fx-fei-s2-charge.png': s2_charge,
    'fx-fei-s2-arrow.png': s2_arrow,
    'fx-fei-s2-hit.png': s2_hit,
    'fx-fei-ult-charge-back.png': lambda: ult_charge(layer='back'),
    'fx-fei-ult-charge.png': lambda: ult_charge(layer='front'),
    'fx-fei-ult-flash.png': ult_flash,
    'fx-fei-ult-arrow.png': ult_arrow,
    'fx-fei-ult-hit.png': ult_hit,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    public = Path(sys.argv[2] if len(sys.argv) > 2 else 'public')
    for name, fn in FX.items():
        frames = fn()
        strip(frames).save(f'{out}/{name}')
        print(name, len(frames), frames[0].size)
    (public / 'skills').mkdir(parents=True, exist_ok=True)
    # the supplied icons (fei.py) win; these code-drawn ones only fill in when the art is missing
    if (Path('assets/heroes/Fei') / 'icon_skill1.png').exists():
        return
    for k in ('s1', 's2', 'ult'):
        icon(k).save(public / 'skills' / f'fei-{k}.webp', 'WEBP', quality=92, method=6)


if __name__ == '__main__':
    main()
