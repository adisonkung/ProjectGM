"""Sylvara S1 / S2 VFX for the painted rework (user 2026-12-10): skill 1 reuses the basic-attack sheet, so both skills get
their own emerald / gold layers drawn in code. These are what set the skills apart from the basic attack.

S1 Emerald Piercer · sy2-s1-charge  emerald motes spiral in to the arrowhead, grow until the release, then flash,
                                     with a vertical wind ring at the bow (self, on CHARGE_START)
S2 Verdant Snare    · sy2-s2-aura    leaf circle under the kneeling archer + leaves spiralling up, which burst outward
                                     on the release (self, on CHARGE_START, under)
                    · sy2-s2-release green-gold flash + leaf shards + wind ring at the bow grip (self, on PROJECTILE_SPAWN)

The style follows aren_vfx.py: normal blend, supersampled, soft, with short frames. Drawn at 1 atlas px (FxDef scale 2/3).
usage: python3 tools/sprites/sylvara_v2_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aren_vfx import Canvas, disc, ease_out, star, strip  # noqa: E402

EMERALD = np.array([40, 200, 110], np.float32) / 255
JADE_HI = np.array([200, 255, 200], np.float32) / 255
DEEP = np.array([10, 120, 60], np.float32) / 255  # dark rim: reads on bright grass
GOLD = np.array([255, 210, 100], np.float32) / 255
WHITE = np.array([1, 1, 1], np.float32)


def ellipse_ring(x, y, cx, cy, rx, ry, width):
    d = np.hypot((x - cx) / max(rx, 1e-3), (y - cy) / max(ry, 1e-3))
    return np.clip(1 - np.abs(d - 1) * min(rx, ry) / width, 0, 1)


def leaf(cv, x, y, cx, cy, ang, size, alpha, color=EMERALD):
    """A small almond leaf (two arcs), rotated by ang."""
    c, s = math.cos(ang), math.sin(ang)
    u = (x - cx) * c + (y - cy) * s
    v = -(x - cx) * s + (y - cy) * c
    half = size * 0.38 * np.clip(1 - (u / size) ** 2, 0, 1)
    m = np.clip(half - np.abs(v) + 0.5, 0, 1) * (np.abs(u) < size)
    cv.add(m, DEEP, alpha * 0.6)
    cv.add(m * np.clip(1 - np.abs(v) / (half + 0.5), 0, 1), color, alpha)
    cv.add(np.clip(1 - np.abs(v) / 0.6, 0, 1) * (np.abs(u) < size * 0.8), JADE_HI, alpha * 0.5)


# ── S1 Emerald Piercer: charge at the arrowhead → release flash ─────────────────────────────────────────────────────
def s1_charge(n=20, release=15):
    W = H = 150
    cx, cy = 75, 75
    rnd = random.Random(3)
    motes = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(30, 62), rnd.uniform(0.6, 1.0), rnd.uniform(0, 1)) for _ in range(22)]
    frames = []
    for i in range(n):
        cv = Canvas(W, H)
        x, y = cv.grid()
        if i < release:
            t = i / (release - 1)  # 0 → 1 charge
            g = 0.25 + 0.75 * ease_out(t)
            cv.add(cv.glow(disc(x, y, cx, cy, 10 + 12 * g), 10), EMERALD, 0.85 * g)
            cv.add(cv.glow(disc(x, y, cx, cy, 16 + 10 * g), 16), GOLD, 0.3 * g)
            cv.add(cv.glow(disc(x, y, cx, cy, 4 + 6 * g), 3), JADE_HI, 1.0 * g)
            cv.add(disc(x, y, cx, cy, 1.5 + 2 * g), WHITE, 0.9 * g)
            # a slowly turning ring that tightens
            ring = ellipse_ring(x, y, cx, cy, 34 - 16 * t, 34 - 16 * t, 2.2)
            ang = np.arctan2(y - cy, x - cx) + t * 4
            cv.add(cv.glow(ring * (0.5 + 0.5 * np.cos(ang * 3)), 1.2), EMERALD, 1.0 * g)
            cv.add(ring * (0.5 + 0.5 * np.cos(ang * 3)), GOLD, 0.6 * g)
            for th0, r0, sp, ph in motes:  # motes spiral in
                k = (t * sp + ph) % 1
                rr = r0 * (1 - k)
                th = th0 + k * 2.4
                px, py = cx + math.cos(th) * rr, cy + math.sin(th) * rr
                a = math.sin(k * math.pi) * (0.4 + 0.6 * t)
                cv.add(cv.glow(disc(x, y, px, py, 2.4), 1.4), EMERALD, 1.0 * a)
                cv.add(disc(x, y, px, py, 1.3), JADE_HI, 1.3 * a)
            if t > 0.6:
                star(cv, x, y, cx, cy, 10 + 10 * (t - 0.6) / 0.4, 0.8 * (t - 0.6) / 0.4, JADE_HI)
        else:
            t = (i - release) / max(1, n - release - 1)  # 0 → 1 release
            a = (1 - t) ** 1.3
            cv.add(cv.glow(disc(x, y, cx, cy, 18 * (1 - 0.5 * t)), 10), EMERALD, 0.9 * a)
            star(cv, x, y, cx, cy, 34 + 20 * t, a, WHITE, stretch=0.6)
            # vertical wind ring thrown forward
            ring = ellipse_ring(x, y, cx + 4 + 30 * ease_out(t), cy, 6 + 6 * t, 26 + 30 * ease_out(t), 2.2)
            cv.add(cv.glow(ring, 3), EMERALD, 0.9 * a)
            cv.add(ring, JADE_HI, 0.9 * a)
            ring2 = ellipse_ring(x, y, cx - 6 + 14 * t, cy, 4 + 4 * t, 16 + 18 * ease_out(t), 1.6)
            cv.add(ring2, GOLD, 0.7 * a)
            # speed streaks
            for k in range(5):
                yy = cy + (k - 2) * 8
                m = np.clip(1 - np.abs(y - yy) / 0.9, 0, 1) * (x > cx - 40 + 40 * t) * (x < cx + 10 + 60 * t)
                cv.add(m, JADE_HI, 0.6 * a)
        frames.append(cv.image())
    return strip(frames), W, H


# ── S2 Verdant Snare: ground leaf circle + rising leaves, burst on release ────────────────────────────────────────────
def s2_aura(n=24, release=9):
    W, H = 220, 200
    cx, cy = 110, 160  # feet
    rnd = random.Random(9)
    leaves = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.55, 1.0), rnd.uniform(0, 1), rnd.uniform(5, 8)) for _ in range(16)]
    frames = []
    for i in range(n):
        cv = Canvas(W, H)
        x, y = cv.grid()
        grow = ease_out(min(1, i / release))
        fade = 1.0 if i <= release else (1 - (i - release) / (n - release - 1)) ** 1.2
        burst = 0 if i <= release else ease_out((i - release) / (n - release - 1))
        rx = 50 + 18 * grow + 30 * burst
        ring = ellipse_ring(x, y, cx, cy, rx, rx * 0.3, 2.2)
        cv.add(cv.glow(ring, 5), EMERALD, 0.6 * fade * grow)
        cv.add(ring, JADE_HI, 0.7 * fade * grow)
        inner = ellipse_ring(x, y, cx, cy, rx * 0.65, rx * 0.65 * 0.3, 1.4)
        ang = np.arctan2((y - cy) / 0.3, x - cx) - i * 0.35
        cv.add(inner * (0.5 + 0.5 * np.cos(ang * 6)), GOLD, 0.6 * fade * grow)
        cv.add(cv.glow(disc(x, (y - cy) / 0.3 + cy, cx, cy, rx * 0.8), 8) * 0.35, EMERALD, 0.5 * fade * grow)
        # a soft column of light during the charge
        col = np.clip(1 - np.abs(x - cx) / (30 + 10 * grow), 0, 1) * np.clip((cy - y) / 120, 0, 1) * np.clip(1 - (cy - y) / 140, 0, 1)
        cv.add(cv.glow(col, 6), EMERALD, 0.25 * fade * grow * (1 - burst))
        for th0, rf, ph, size in leaves:  # leaves spiral up, then fly outward
            k = (i / n * 1.4 + ph) % 1
            th = th0 + k * 3
            rr = rx * rf * (0.6 + 0.4 * k) + 70 * burst * rf
            px = cx + math.cos(th) * rr
            py = cy + math.sin(th) * rr * 0.3 - 110 * k * (1 - 0.5 * burst)
            a = math.sin(k * math.pi) * fade * grow
            leaf(cv, x, y, px, py, th + k * 4, size, 0.9 * a)
        frames.append(cv.image())
    return strip(frames), W, H


def s2_release(n=14):
    W = H = 160
    cx, cy = 80, 80
    rnd = random.Random(21)
    shards = [(rnd.uniform(-70, 70), rnd.uniform(40, 80), rnd.uniform(5, 8)) for _ in range(12)]
    frames = []
    for i in range(n):
        t = i / (n - 1)
        a = (1 - t) ** 1.2
        cv = Canvas(W, H)
        x, y = cv.grid()
        cv.add(cv.glow(disc(x, y, cx, cy, 22 * (1 - 0.6 * t)), 12), EMERALD, 1.0 * a)
        star(cv, x, y, cx, cy, 30 + 16 * t, a, WHITE, stretch=0.7)
        ring = ellipse_ring(x, y, cx + 10 * t, cy, 8 + 14 * ease_out(t), 20 + 40 * ease_out(t), 2.4)
        cv.add(cv.glow(ring, 3), EMERALD, 0.9 * a)
        cv.add(ring, GOLD, 0.8 * a)
        for ang, dist, size in shards:  # leaf shards thrown forward
            th = math.radians(ang)
            d = dist * ease_out(t)
            px, py = cx + math.cos(th) * d, cy + math.sin(th) * d
            leaf(cv, x, y, px, py, th + t * 3, size, 0.9 * (1 - t))
        frames.append(cv.image())
    return strip(frames), W, H


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    for name, fn in [('s1-charge', s1_charge), ('s2-aura', s2_aura), ('s2-release', s2_release)]:
        img, w, h = fn()
        path = f'{out}/fx-sylvara-v2-{name}.png'
        img.save(path)
        print(path, img.size, w, h, img.size[0] // w, 'frames')


if __name__ == '__main__':
    main()
