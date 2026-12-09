"""Nyra VFX + her procedural weapon (user 2026-12-09, NYRA spec): the Amethyst Arcane Crystal is drawn here in code —
there is no crystal PNG in the source pack — as a faceted hexagonal bipyramid (crown 38 %, pavilion 62 %), each visible
facet shaded from one fixed upper-left light through the spec palette, ridge highlights, a dark obsidian rim, an inner
core glow. No cage / ring / chain / neon: the outline never changes, only the facets shimmer (±10° turn).

Palette (spec): #190D2B obsidian · #351458 deep violet · #6030A0 royal violet · #9451D6 amethyst · #C48AF5 lilac ·
#E0A2FF bright lilac · #F4DEFF pale glint.

Crystal companion · fx-nyra-crystal        idle loop: bob ±3 % of Nyra's height (1.8 s … baked 2.16 s period), drift
                                           ±1 %, rock ±5°, slow glow pulse, facet shimmer — follows her (companion)
Shared warp       · fx-nyra-warp-out       dissolve: shrink + implode ring + motes pulled in
                  · fx-nyra-warp-in        manifest: motes gather, ring opens, the crystal reforms (ends on the idle pose)
Normal attack     · fx-nyra-atk-flare      a short glow pulse on the crystal at the release
Arcane Bolt       · fx-nyra-bolt           projectile: amethyst orb + tapered trail (last frame = contact)
                  · fx-nyra-bolt-hit       small violet burst
S1 Amethyst Rush  · fx-nyra-s1-charge      the crystal brightens, sparks gather, it turns to aim
                  · fx-nyra-rush           projectile = the crystal itself, tip first, motion trail + afterimages
                  · fx-nyra-rush-hit       the crystal strikes and shatters into dissolving shards
S2 Amethyst       · fx-nyra-s2-rune        a ground formation drawn in under the 2 × 2 area (flat, under the units)
Eruption          · fx-nyra-s2-erupt       amethyst spikes erupt from the ground + burst + dust, then crumble
Ult Arcane        · fx-nyra-ult-charge     the crystal charges: rising glow, spiralling motes, growing aura
Catastrophe       · fx-nyra-ult-giant      a giant crystal (3.2 × size) manifests high above the target area, hangs, then
                                           plunges — touching the ground exactly on its last frame (= the damage event)
                  · fx-nyra-ult-impact     heavy impact: flash, flat shockwave, glowing fractures, shards, dust, the giant
                                           crystal shattering and dissolving

Normal blending, dark rims (light additive colours vanish on bright grass maps). Drawn at 1.5 × atlas px (FxDef scale
4/9, projectiles 0.5128 — × PROJECTILE_SCALE 1.3 = 2/3 atlas px per drawn px), supersampled. Nyra atlas: root (130,
185) in a 260 × 200 cell, idle body 78 px. Crystal: 25 atlas px tall (32 % of her height).
usage: python3 tools/sprites/nyra_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

from aren_vfx import Canvas, disc, ease_out, ring_mask, strip
from han_vfx import seg

hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255  # noqa: E731
OBSIDIAN, DEEP, ROYAL, AMETHYST, LILAC, BRIGHT, GLINT = (hexc(c) for c in (
    '#190D2B', '#351458', '#6030A0', '#9451D6', '#C48AF5', '#E0A2FF', '#F4DEFF'))
RAMP = [DEEP, ROYAL, AMETHYST, LILAC, BRIGHT]
S = 1.5            # drawn px per atlas px
CRYSTAL = 25 * S   # crystal height, drawn px
SS = 4             # crystal supersampling
LIGHT = np.array([-0.55, -0.65, 0.52])
LIGHT /= np.linalg.norm(LIGHT)


def u8(c):
    return tuple(int(round(v * 255)) for v in c)


def ramp(b):
    b = min(0.999, max(0.0, b)) * (len(RAMP) - 1)
    i = int(b)
    f = b - i
    return RAMP[i] * (1 - f) + RAMP[i + 1] * f


def crystal_layer(W, H, cx, cy, h, rot=0.0, turn=15.0, alpha=1.0, glow=0.6, squash=1.0, bright=0.0):
    """RGBA float (straight) layer: the faceted crystal centred at (cx, cy), height h, rotated `rot` degrees
    (clockwise), facets turned `turn` degrees, `bright` lifts every facet toward the glint colour"""
    if h < 1 or alpha <= 0:
        return np.zeros((H, W, 4), np.float32)
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = 0.22 * h * squash
    gy = -0.12 * h                         # girdle height (crown 38 %, pavilion 62 %)
    top, bot = np.array([0, -0.5 * h, 0]), np.array([0, 0.5 * h, 0])
    ring = [np.array([r * math.sin(math.radians(turn + 60 * k)), gy, r * math.cos(math.radians(turn + 60 * k))])
            for k in range(6)]
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def proj(p):
        x, y = p[0], p[1]
        return ((cx + x * cr - y * sr) * SS, (cy + x * sr + y * cr) * SS)

    faces = []
    for k in range(6):
        a, b = ring[k], ring[(k + 1) % 6]
        for apex in (top, bot):
            n = np.cross(b - a, apex - a) if apex is top else np.cross(apex - a, b - a)
            n = n / (np.linalg.norm(n) + 1e-9)
            if n[2] <= 0.02:
                continue
            z = (a[2] + b[2] + apex[2]) / 3
            lit = 0.25 + 0.75 * max(0.0, float(np.dot(n, LIGHT)))
            if apex is bot:
                lit *= 0.82                  # the pavilion sits a little darker
            faces.append((z, [proj(apex), proj(a), proj(b)], lit))
    faces.sort(key=lambda f: f[0])
    rim = [proj(top)] + [proj(ring[k]) for k in range(6) if ring[k][0] >= 0 or True]
    # silhouette: convex hull of the projected points → dark obsidian rim (drawn first, slightly fat)
    pts = np.array([proj(top), proj(bot)] + [proj(p) for p in ring], np.float32)
    hull = cv2.convexHull(pts).reshape(-1, 2)
    d.polygon([tuple(p) for p in hull], fill=u8(OBSIDIAN) + (255,), outline=u8(OBSIDIAN) + (255,), width=int(2.2 * SS))
    for z, poly, lit in faces:
        col = ramp(lit)
        col = col * (1 - bright) + GLINT * bright
        d.polygon(poly, fill=u8(col) + (255,))
    # ridges: the edges facing the light catch a glint, the rest stays a soft violet seam
    for z, poly, lit in faces:
        a, b, c = poly
        w = max(1, int(0.55 * SS))
        d.line([a, b], fill=u8(GLINT if lit > 0.75 else LILAC) + (int(200 * min(1, lit + 0.2)),), width=w)
    d.polygon([tuple(p) for p in hull], outline=u8(OBSIDIAN) + (255,), width=int(1.1 * SS))
    _ = rim
    lay = np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    a = np.clip(lay[..., 3], 0, 1)
    rgb = lay[..., :3]
    # inner core light + a soft amethyst halo around the stone
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    core = np.clip(1 - np.hypot((x - cx) / (0.16 * h + 1), (y - (cy - 0.05 * h)) / (0.3 * h + 1)), 0, 1) ** 1.6
    rgb = rgb * (1 - 0.55 * core[..., None] * a[..., None]) + BRIGHT * (0.55 * core[..., None] * a[..., None])
    out = np.dstack([rgb, a * alpha])
    if glow > 0:
        halo = cv2.GaussianBlur(a, (0, 0), max(1.0, 0.22 * h)) * glow * alpha
        out = over(np.dstack([np.broadcast_to(AMETHYST, (H, W, 3)), np.clip(halo, 0, 1)]), out)
    return out


def over(bottom, top):
    """straight-alpha 'over' composite of two float RGBA layers"""
    ta, ba = top[..., 3:], bottom[..., 3:]
    oa = ta + ba * (1 - ta)
    rgb = np.where(oa > 1e-5, (top[..., :3] * ta + bottom[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-5), 0)
    return np.dstack([rgb, oa])


def light(cv):
    """the additive Canvas as a float RGBA layer"""
    im = np.asarray(cv.image(), np.float32) / 255
    return im


def to_img(layer):
    return Image.fromarray((np.clip(layer, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def sparkle(cv, x, y, cx, cy, size, alpha, color=GLINT):
    """small 4-point arcane glint"""
    if size < 0.4 or alpha <= 0:
        return
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    v = np.clip(1 - dx / (size * 0.12 + 0.35), 0, 1) * np.clip(1 - dy / size, 0, 1) ** 2
    h = np.clip(1 - dy / (size * 0.12 + 0.35), 0, 1) * np.clip(1 - dx / (size * 0.7), 0, 1) ** 2
    m = np.maximum(v, h)
    cv.add(cv.glow(m, 0.8), AMETHYST, 0.6 * alpha)
    cv.add(m, color, alpha)


def shard_poly(cx, cy, size, ang, ratio=0.45):
    c, s = math.cos(ang), math.sin(ang)
    pts = [(size, 0), (0, size * ratio), (-size * 0.7, 0), (0, -size * ratio)]
    return [(cx + px * c - py * s, cy + px * s + py * c) for px, py in pts]


def shards_layer(W, H, items):
    """little faceted crystal splinters: items = (cx, cy, size, ang, alpha)"""
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx, cy, size, ang, a in items:
        if a <= 0 or size < 0.5:
            continue
        p = shard_poly(cx * SS, cy * SS, size * SS, ang)
        d.polygon(p, fill=u8(OBSIDIAN) + (int(255 * a),))
        q = shard_poly(cx * SS, cy * SS, size * SS * 0.7, ang)
        d.polygon(q, fill=u8(LILAC) + (int(255 * a),))
        d.line([q[0], q[2]], fill=u8(GLINT) + (int(255 * a),), width=max(1, SS // 2))
    lay = np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    return lay


def blank(W, H):
    return np.zeros((H, W, 4), np.float32)


# ------------------------------------------------------------------ the crystal companion (idle loop)
CW, CH = 84, 104       # crystal canvas, centre (42, 52)


def idle_pose(t):
    """loop phase t ∈ [0, 1): bob, drift, rock, glow, facet turn — the companion's resting motion"""
    bob = 0.03 * 78 * S * math.sin(2 * math.pi * t)            # ±3 % of Nyra's height
    drift = 0.01 * 78 * S * math.sin(2 * math.pi * t + 1.1)    # ±1 %
    rock = 5 * math.sin(2 * math.pi * t + 0.7)                 # ±5°
    glow = 0.5 + 0.18 * math.sin(2 * math.pi * t * 2)          # slow pulse
    turn = 15 + 10 * math.sin(2 * math.pi * t)                 # facet shimmer, outline steady
    return drift, bob, rock, glow, turn


def crystal_idle(n=48):
    out = []
    for i in range(n):
        dx, dy, rock, glow, turn = idle_pose(i / n)
        out.append(to_img(crystal_layer(CW, CH, CW / 2 + dx, CH / 2 + dy, CRYSTAL, rock, turn, glow=glow)))
    return out


def atk_flare(n=10):
    """a quick brightening of the crystal at the release (drawn over the idle crystal)"""
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = math.sin(math.pi * min(1, t * 1.3)) if t < 0.77 else 0
        cv = Canvas(CW, CH)
        x, y = cv.grid()
        r = 10 + 10 * t
        cv.add(cv.glow(disc(x, y, CW / 2, CH / 2, r), r * 0.6), AMETHYST, 0.7 * a)
        cv.add(cv.glow(disc(x, y, CW / 2, CH / 2, r * 0.35), 2.5), GLINT, 0.8 * a)
        sparkle(cv, x, y, CW / 2 + 9, CH / 2 - 4, 10 * a, a)
        out.append(cv.image())
    return out


def warp(n=12, inward=True):
    """dissolve (inward) / manifest (outward) at the crystal: ring, motes, the crystal shrinking / reforming"""
    rng = random.Random(7 if inward else 8)
    motes = [(rng.uniform(0, 2 * math.pi), rng.uniform(14, 30), rng.uniform(0.6, 1.4)) for _ in range(12)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        k = t if inward else 1 - t                     # k: 0 = full crystal, 1 = gone
        cv = Canvas(CW, CH)
        x, y = cv.grid()
        # ring: implodes on vanish, opens on reappear
        rr = 24 * (1 - ease_out(t)) + 4 if inward else 6 + 22 * ease_out(t)
        ra = math.sin(math.pi * t)
        cv.add(cv.glow(ring_mask(x, y, CW / 2, CH / 2, rr, 1.4, flat=0.55), 1.3), ROYAL, 0.75 * ra)
        cv.add(ring_mask(x, y, CW / 2, CH / 2, rr, 0.7, flat=0.55), LILAC, 0.9 * ra)
        for ang, d, sz in motes:
            u = t if inward else 1 - t
            dd = d * (1 - u) if inward else d * u
            px, py = CW / 2 + math.cos(ang) * dd, CH / 2 + math.sin(ang) * dd
            sparkle(cv, x, y, px, py, 3.2 * sz, math.sin(math.pi * t) * 0.9)
        cv.add(cv.glow(disc(x, y, CW / 2, CH / 2, 7 * math.sin(math.pi * k)), 3), GLINT, 0.8 * math.sin(math.pi * k))
        lay = light(cv)
        dx, dy, rock, glow, turn = idle_pose(0)
        h = CRYSTAL * (1 - k) ** 0.8
        cry = crystal_layer(CW, CH, CW / 2 + dx * (1 - k), CH / 2 + dy * (1 - k), h, rock * (1 - k), turn,
                            alpha=(1 - k) ** 0.6, glow=glow, bright=0.6 * k)
        out.append(to_img(over(lay, cry) if k < 0.98 else lay))
    return out


# ------------------------------------------------------------------ Arcane Bolt
def bolt(n=7):
    """projectile 96 × 40, head at (64, 20) pointing right: orb + tapered trail; last frame = contact flash"""
    W, H, HX, HY = 96, 40, 64, 20
    out = []
    for i in range(n):
        cv = Canvas(W, H)
        x, y = cv.grid()
        if i < n - 1:
            ph = i / (n - 1)
            for k in range(6):                         # tapered trail
                tx = HX - 8 - k * 7
                cv.add(cv.glow(disc(x, y, tx, HY + math.sin(ph * 6 + k) * 1.2, 5.5 - 0.8 * k), 2), ROYAL, 0.55 - 0.08 * k)
            cv.add(cv.glow(disc(x, y, HX, HY, 9), 4), AMETHYST, 0.85)
            cv.add(cv.glow(disc(x, y, HX, HY, 6), 1.5), OBSIDIAN, 0.35)
            cv.add(cv.glow(disc(x, y, HX, HY, 5), 1.5), LILAC, 0.95)
            cv.add(cv.glow(disc(x, y, HX + 1, HY - 1, 2.4), 1), GLINT, 1)
            sparkle(cv, x, y, HX - 14, HY + (4 if i % 2 else -4), 4, 0.8)
        else:
            cv.add(cv.glow(disc(x, y, HX, HY, 13), 4), AMETHYST, 0.9)
            cv.add(cv.glow(disc(x, y, HX, HY, 6), 2), GLINT, 1)
        out.append(cv.image())
    return out


def burst(n=12, size=1.0, seed=3):
    """canvas 120 × 120 centre (60, 60): violet flash, ring, motes + a few splinters"""
    W, H, CX, CY = 120, 120, 60, 60
    rng = random.Random(seed)
    sp = [(rng.uniform(0, 2 * math.pi), rng.uniform(16, 34) * size, rng.uniform(2.5, 4.5) * size, rng.uniform(0, 3))
          for _ in range(7)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        r = 14 * size * (0.6 + 0.7 * ease_out(t))
        cv.add(cv.glow(disc(x, y, CX, CY, r), r * 0.5), AMETHYST, 0.75 * a)
        cv.add(cv.glow(disc(x, y, CX, CY, r * 0.4 * (1 - 0.7 * t)), 3), GLINT, a)
        cv.add(cv.glow(ring_mask(x, y, CX, CY, 8 + 26 * size * ease_out(t), 1.2, flat=0.9), 1), LILAC, 0.8 * a)
        sparkle(cv, x, y, CX, CY, 22 * size * (1 - 0.4 * t), a)
        lay = light(cv)
        items = [(CX + math.cos(ang) * d * ease_out(min(1, t * 1.4)), CY + math.sin(ang) * d * ease_out(min(1, t * 1.4)),
                  sz * (1 - 0.5 * t), rot + 6 * t, min(1, 1.8 * a)) for ang, d, sz, rot in sp]
        out.append(to_img(over(lay, shards_layer(W, H, items))))
    return out


# ------------------------------------------------------------------ S1 Amethyst Rush
def s1_charge(n=16):
    """the crystal brightens (drawn over the idle crystal), sparks gather toward it"""
    rng = random.Random(11)
    motes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0, 1), rng.uniform(18, 34)) for _ in range(10)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(CW, CH)
        x, y = cv.grid()
        a = min(1, t * 2.5)
        r = 12 + 6 * t
        cv.add(cv.glow(disc(x, y, CW / 2, CH / 2, r), r * 0.7), AMETHYST, 0.55 * a)
        for ang, ph, d in motes:
            u = (t * 1.6 + ph) % 1
            dd = d * (1 - u)
            sparkle(cv, x, y, CW / 2 + math.cos(ang) * dd, CH / 2 + math.sin(ang) * dd, 3.5, a * math.sin(math.pi * u))
        lay = light(cv)
        dx, dy, rock, glow, turn = idle_pose(0)
        # the stone itself brightens and tips toward the target (the aim before the rush)
        cry = crystal_layer(CW, CH, CW / 2, CH / 2, CRYSTAL, rock + 70 * ease_out(max(0, (t - 0.55) / 0.45)), turn + 40 * t,
                            alpha=1, glow=0.6 + 0.5 * t, bright=0.35 * t)
        out.append(to_img(over(lay, cry)))
    return out


def rush(n=7):
    """projectile 150 × 64, the crystal tip at (112, 32) pointing right, trail + afterimages; last frame = contact"""
    W, H, TX, TY = 150, 64, 112, 32
    h = CRYSTAL * 1.1
    out = []
    for i in range(n):
        lay = blank(W, H)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx = TX - h / 2
        if i < n - 1:
            streak = seg(x, y, cx - 80, TY, cx, TY, 5.5)
            cv.add(cv.glow(streak, 3), ROYAL, 0.55)
            cv.add(seg(x, y, cx - 60, TY, cx, TY, 1.6), LILAC, 0.8)
            for k in range(3):                           # streak motes
                sparkle(cv, x, y, cx - 22 - 18 * k - (i * 5) % 18, TY + (5 if (i + k) % 2 else -5), 3.5, 0.8 - 0.2 * k)
            lay = light(cv)
            for k, al in ((2, 0.18), (1, 0.32)):         # afterimages
                lay = over(lay, crystal_layer(W, H, cx - 16 * k, TY, h, 90, 20 + 15 * k, alpha=al, glow=0))
            lay = over(lay, crystal_layer(W, H, cx, TY, h, 90, 20 + 8 * i, glow=0.7, bright=0.15))
        else:
            cv.add(cv.glow(disc(x, y, TX, TY, 14), 5), AMETHYST, 0.9)
            cv.add(cv.glow(disc(x, y, TX, TY, 6), 2), GLINT, 1)
            lay = light(cv)
        out.append(to_img(lay))
    return out


def rush_hit(n=16):
    """canvas 140 × 140 centre (70, 70): the crystal's strike — flash, cross glint, shards flying, dissolve motes"""
    W, H, CX, CY = 140, 140, 70, 70
    rng = random.Random(21)
    sp = [(rng.uniform(0, 2 * math.pi), rng.uniform(22, 46), rng.uniform(3.5, 6.5), rng.uniform(0, 3)) for _ in range(11)]
    motes = [(rng.uniform(0, 2 * math.pi), rng.uniform(10, 40)) for _ in range(12)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        r = 18 * (0.5 + 0.8 * ease_out(min(1, t * 1.6)))
        cv.add(cv.glow(disc(x, y, CX, CY, r), r * 0.5), AMETHYST, 0.8 * a ** 1.3)
        cv.add(cv.glow(disc(x, y, CX, CY, r * 0.45 * (1 - 0.8 * t)), 3), GLINT, a ** 1.2)
        cv.add(cv.glow(ring_mask(x, y, CX, CY, 10 + 40 * ease_out(t), 1.6, flat=0.85), 1.2), LILAC, 0.85 * a)
        sparkle(cv, x, y, CX, CY, 34 * (1 - 0.5 * t), a ** 1.2)
        for ang, d in motes:                             # dissolving motes drift up
            dd = d * ease_out(t)
            sparkle(cv, x, y, CX + math.cos(ang) * dd, CY + math.sin(ang) * dd - 16 * t, 2.6, a * 0.9)
        lay = light(cv)
        items = [(CX + math.cos(ang) * d * ease_out(min(1, t * 1.3)),
                  CY + math.sin(ang) * d * ease_out(min(1, t * 1.3)) + 14 * t * t, sz * (1 - 0.6 * t), rot + 7 * t,
                  min(1, 2 * a)) for ang, d, sz, rot in sp]
        out.append(to_img(over(lay, shards_layer(W, H, items))))
    return out


# ------------------------------------------------------------------ S2 Amethyst Eruption
def s2_rune(n=20):
    """canvas 260 × 120, ground centre (130, 60): a flat amethyst formation drawn in, held, faded after the eruption"""
    W, H, CX, CY = 260, 120, 130, 60
    FLAT = 0.36
    out = []
    for i in range(n):
        t = i / (n - 1)
        draw = ease_out(min(1, t / 0.45))
        a = 1 if t < 0.8 else (1 - t) / 0.2
        cv = Canvas(W, H)
        x, y = cv.grid()
        yy = (y - CY) / FLAT + CY
        ang = np.arctan2(yy - CY, x - CX)
        sweep = ((ang + math.pi) / (2 * math.pi) <= draw).astype(np.float32)
        for rr, w, col, al in ((100, 2.0, ROYAL, 0.75), (96, 0.9, LILAC, 0.9), (70, 1.0, AMETHYST, 0.75), (40, 0.8, LILAC, 0.6)):
            ring = ring_mask(x, y, CX, CY, rr, w, flat=FLAT) * sweep
            cv.add(cv.glow(ring, 1.4), OBSIDIAN, 0.45 * a)
            cv.add(ring, col, al * a)
        # six facet spokes between the rings (crystal motif — not a pentagram / neon sigil)
        for k in range(6):
            th = math.radians(30 + 60 * k + 25 * t)
            if (k + 1) / 6 > draw + 0.01:
                continue
            x0, y0 = CX + math.cos(th) * 40, CY + math.sin(th) * 40 * FLAT
            x1, y1 = CX + math.cos(th) * 96, CY + math.sin(th) * 96 * FLAT
            cv.add(seg(x, y, x0, y0, x1, y1, 0.9), LILAC, 0.7 * a)
            mx, my = CX + math.cos(th) * 70, CY + math.sin(th) * 70 * FLAT
            cv.add(cv.glow(disc(x, (y - my) / FLAT + my, mx, my, 4), 1.2), BRIGHT, 0.75 * a * draw)
        cv.add(cv.glow(disc(x, yy, CX, CY, 90), 18), AMETHYST, 0.22 * a * draw)
        out.append(cv.image())
    return out


def s2_erupt(n=18):
    """canvas 260 × 230, ground centre (130, 190): spikes erupt (full height by frame 2), burst, dust, crumble"""
    W, H, GX, GY = 260, 230, 130, 190
    rng = random.Random(31)
    spikes = [(GX + dx, rng.uniform(46, 96) * (1.15 - abs(dx) / 140), rng.uniform(-18, 18), rng.uniform(0.7, 1.1))
              for dx in (-82, -52, -24, 0, 26, 54, 84)]
    spikes.sort(key=lambda s: -abs(s[0] - GX))
    chips = [(rng.uniform(-2.8, -0.35), rng.uniform(30, 90), rng.uniform(3, 6), rng.uniform(0, 3)) for _ in range(14)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        grow = ease_out(min(1, t / 0.12))
        fade = 1 if t < 0.55 else max(0, (1 - t) / 0.45)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cv.add(cv.glow(disc(x, (y - GY) * 2.8 + GY, GX, GY, 50 + 70 * ease_out(t)), 10), ROYAL, 0.28 * math.sin(math.pi * min(1, t * 1.1)))
        cv.add(cv.glow(ring_mask(x, y, GX, GY, 20 + 110 * ease_out(t), 2.2 * (1 - 0.6 * t), flat=0.3), 1.6), AMETHYST, 0.8 * (1 - t))
        b = (1 - t) ** 1.6
        cv.add(cv.glow(disc(x, y, GX, GY - 40, 46 * (0.5 + 0.6 * ease_out(min(1, t * 2)))), 16), AMETHYST, 0.7 * b)
        cv.add(cv.glow(disc(x, y, GX, GY - 40, 14 * (1 - 0.7 * t)), 4), GLINT, b)
        lay = light(cv)
        for sx, hgt, lean, wid in spikes:              # crystal spikes, back to front
            h = hgt * grow * (1 if t < 0.55 else 1 - 0.35 * (t - 0.55) / 0.45)
            if h < 2:
                continue
            cy = GY - h / 2 + 4
            sp = crystal_layer(W, H, sx + lean * h / 200, cy, h, lean * 0.35, 20, alpha=fade, glow=0.45 * fade, squash=wid * 0.75)
            lay = over(lay, sp)
        items = []
        for ang, d, sz, rot in chips:                   # chips thrown up, falling back
            dd = d * ease_out(min(1, t * 1.4))
            py = GY - 10 + math.sin(ang) * dd + 120 * t * t
            if py < GY + 4:
                items.append((GX + math.cos(ang) * dd, py, sz * (1 - 0.3 * t), rot + 6 * t, min(1, 2.2 * (1 - t))))
        out.append(to_img(over(lay, shards_layer(W, H, items))))
    return out


# ------------------------------------------------------------------ Ult Arcane Catastrophe
def ult_charge(n=25):
    """canvas 140 × 150 centre (70, 75): the crystal charging (over the idle one): aura grows, motes spiral in"""
    W, H, CX, CY = 140, 150, 70, 75
    rng = random.Random(41)
    motes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0, 1), rng.uniform(30, 60)) for _ in range(18)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = min(1, t * 3)
        cv = Canvas(W, H)
        x, y = cv.grid()
        r = 16 + 22 * t
        pulse = 0.8 + 0.2 * math.sin(t * 20)
        cv.add(cv.glow(disc(x, y, CX, CY, r * 1.3), r * 0.6), OBSIDIAN, 0.35 * a)
        cv.add(cv.glow(disc(x, y, CX, CY, r), r * 0.6), AMETHYST, 0.6 * a * pulse)
        cv.add(cv.glow(ring_mask(x, y, CX, CY, 30 - 14 * (t * 3 % 1), 0.9, flat=1), 1), LILAC, 0.6 * a)
        for ang, ph, d in motes:
            u = (t * 2.2 + ph) % 1
            th = ang + 3 * u
            dd = d * (1 - u)
            sparkle(cv, x, y, CX + math.cos(th) * dd, CY + math.sin(th) * dd, 3.8, a * math.sin(math.pi * u))
        lay = light(cv)
        dx, dy, rock, glow, turn = idle_pose(0)
        cry = crystal_layer(W, H, CX, CY - 4 * t, CRYSTAL * (1 + 0.15 * t), rock * (1 - t), turn + 120 * t * t,
                            glow=0.6 + 0.6 * t, bright=0.45 * t * pulse)
        out.append(to_img(over(lay, cry)))
    return out


GIANT = CRYSTAL * 3.2


def ult_giant(n=13):
    """canvas 220 × 420, ground (110, 400): manifest high above (frames 0–5), hang (6–8), plunge (9–12) — the tip
    touches the ground exactly on the last frame (the damage event)"""
    W, H, GX, GY = 220, 420, 110, 400
    top_y = GY - 300                                   # hover centre, well above the target
    land_y = GY - GIANT / 2 + 6                        # tip slightly into the ground
    out = []
    for i in range(n):
        cv = Canvas(W, H)
        x, y = cv.grid()
        if i <= 5:                                     # manifest: ring opens, the giant crystal forms
            u = i / 5
            cy, h, al, br = top_y, GIANT * (0.35 + 0.65 * ease_out(u)), min(1, 0.2 + u), 0.6 * (1 - u)
            cv.add(cv.glow(ring_mask(x, y, GX, cy, 30 + 60 * ease_out(u), 2.0, flat=0.35), 2), AMETHYST, 0.8 * (1 - u * 0.6))
            cv.add(ring_mask(x, y, GX, cy, 30 + 60 * ease_out(u), 0.8, flat=0.35), LILAC, 0.9 * (1 - u * 0.6))
            cv.add(cv.glow(disc(x, y, GX, cy, 50), 20), AMETHYST, 0.35)
        elif i <= 8:                                   # hang: a breath of stillness
            cy, h, al, br = top_y - 4 * (i - 5), GIANT, 1, 0.1
            cv.add(cv.glow(disc(x, y, GX, cy, 46), 18), AMETHYST, 0.3)
        else:                                          # plunge: accelerating, motion streak above
            u = (i - 8) / (n - 1 - 8)
            cy, h, al, br = top_y - 12 + (land_y - top_y + 12) * u * u, GIANT, 1, 0.2 * u
            streak = seg(x, y, GX, cy - h / 2 - 90 * u, GX, cy - h / 3, 14 * (0.5 + u))
            cv.add(cv.glow(streak, 6), ROYAL, 0.6)
            cv.add(seg(x, y, GX, cy - h / 2 - 70 * u, GX, cy - h / 3, 3), LILAC, 0.8)
        # target shadow on the ground grows as it falls
        sh = 0.2 + 0.6 * (i / (n - 1))
        cv.add(cv.glow(disc(x, (y - GY) * 3.2 + GY, GX, GY, 30 + 30 * (i / (n - 1))), 6), OBSIDIAN, 0.55 * sh)
        lay = light(cv)
        lay = over(lay, crystal_layer(W, H, GX, cy, h, 0, 20 + 6 * i, alpha=al, glow=0.8, bright=br))
        out.append(to_img(lay))
    return out


def ult_impact(n=22):
    """canvas 380 × 260, ground (190, 190): flash, flat shockwave, glowing fractures, the giant crystal shattering into
    shards, dust"""
    W, H, GX, GY = 380, 260, 190, 190
    rng = random.Random(61)
    shards = [(rng.uniform(-3.0, -0.15), rng.uniform(40, 150), rng.uniform(5, 11), rng.uniform(0, 3)) for _ in range(22)]
    cracks = []
    for _ in range(11):
        ang = rng.uniform(0, 2 * math.pi)
        pts, px, py = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(5):
            ang += rng.uniform(-0.45, 0.45)
            step = rng.uniform(12, 26)
            px, py = px + math.cos(ang) * step, py + math.sin(ang) * step * 0.32
            pts.append((px, py))
        cracks.append(pts)
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        dust = disc(x, (y - GY) * 2.6 + GY, GX, GY, 40 + 120 * ease_out(t))
        cv.add(cv.glow(dust, 12), ROYAL, 0.3 * math.sin(math.pi * min(1, t * 1.15)))
        grow = ease_out(min(1, t * 3))
        for pts in cracks:                               # fractures: glow, then the dark line lingers
            m = len(pts) - 1
            for j in range(m):
                if j / m > grow:
                    break
                (x0, y0), (x1, y1) = pts[j], pts[j + 1]
                line = seg(x, y, GX + x0, GY + y0, GX + x1, GY + y1, 1.5 - 0.2 * j)
                cv.add(cv.glow(line, 1.6), BRIGHT, 0.85 * max(0, 1 - t * 1.4))
                cv.add(line, OBSIDIAN, 0.85 * (1 - t ** 3))
        for k, (r0, r1, w, col) in enumerate(((20, 175, 3.4, AMETHYST), (12, 125, 2.0, LILAC))):
            rr = r0 + (r1 - r0) * ease_out(t)
            ring = ring_mask(x, y, GX, GY, rr, w * (1 - 0.5 * t), flat=0.28)
            cv.add(cv.glow(ring, 1.8), OBSIDIAN, 0.5 * a)
            cv.add(ring, col, (0.95 if k else 0.85) * a)
        cy = GY - 40
        r = 56 * (0.5 + 0.7 * ease_out(min(1, t * 1.6)))
        b = a ** 1.5
        cv.add(cv.glow(disc(x, y, GX, cy, r), r * 0.45), AMETHYST, 0.85 * b)
        cv.add(cv.glow(disc(x, y, GX, cy, r * 0.45 * (1 - 0.8 * t)), 5), GLINT, b)
        sparkle(cv, x, y, GX, cy, 70 * (1 - 0.5 * t), b)
        lay = light(cv)
        # the giant crystal: still standing at frame 0, cracks apart and dissolves into the shards
        if i <= 3:
            u = i / 3
            lay = over(lay, crystal_layer(W, H, GX, GY - GIANT / 2 + 6 + 10 * u, GIANT * (1 - 0.15 * u), 0, 26,
                                          alpha=1 - u, glow=0.6 * (1 - u), bright=0.5 + 0.4 * u))
        items = []
        for ang, d, sz, rot in shards:
            dd = d * ease_out(min(1, t * 1.3))
            px = GX + math.cos(ang) * dd
            py = GY - 50 + math.sin(ang) * dd + 150 * t * t
            if py < GY + 6:
                items.append((px, py, sz * (1 - 0.4 * t), rot + 7 * t, min(1, 2.2 * a)))
        out.append(to_img(over(lay, shards_layer(W, H, items))))
    return out


FX = {
    'fx-nyra-crystal.png': crystal_idle,
    'fx-nyra-warp-out.png': lambda: warp(12, True),
    'fx-nyra-warp-in.png': lambda: warp(12, False),
    'fx-nyra-atk-flare.png': atk_flare,
    'fx-nyra-bolt.png': bolt,
    'fx-nyra-bolt-hit.png': lambda: burst(12, 0.8, 3),
    'fx-nyra-s1-charge.png': s1_charge,
    'fx-nyra-rush.png': rush,
    'fx-nyra-rush-hit.png': rush_hit,
    'fx-nyra-s2-rune.png': s2_rune,
    'fx-nyra-s2-erupt.png': s2_erupt,
    'fx-nyra-ult-charge.png': ult_charge,
    'fx-nyra-ult-giant.png': ult_giant,
    'fx-nyra-ult-impact.png': ult_impact,
}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else 'public/sprites'
    only = [a for a in args[1:]]
    for name, fn in FX.items():
        if only and not any(o in name for o in only):
            continue
        frames = fn()
        strip(frames).save(f'{out}/{name}')
        print(name, len(frames), frames[0].size)


if __name__ == '__main__':
    main()
