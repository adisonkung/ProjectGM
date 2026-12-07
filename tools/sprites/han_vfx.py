"""Han VFX (user 2026-12-07: "ใส่ VFX ไปก่อนเลยนะได้เห็นภาพชัดๆ"), drawn in code in the spec palette:
radiant amber, golden ochre, pale ivory-gold, deep bronze, warm golden orange, earth brown.

Normal attack  · hn-atk-arc       short amber staff arc sweeping forward + pale-gold flash at the reach (on the caster)
S1 Mountain    · hn-s1-trail      heavy downward amber-gold staff arc: overhead → the ground in front (STRIKE_START)
Breaker        · hn-s1-hit        concentrated golden-orange burst, angular stone chips, short ground shockwave, dust
                                  (on the target) — the ground fragments are visual only (single-target skill)
S2 Iron Body   · hn-s2-burst      golden energy rising from the ground + a reinforcement pulse hugging the body
               · hn-s2-aura       loop while iron_body lasts: soft amber contour flames close to the silhouette, thin
                                  rising streaks, small gold motes (low intensity, no sphere / shield)
Ult Unshakable · hn-ult-charge    amber energy gathering at the feet + angular spirit fragments rising (CHARGE_START)
Mountain       · hn-ult-mountain  a mountain-shaped spirit silhouette rising behind Han, then dissolving (under)
               · hn-ult-pulse     golden-white flash at the staff foot + a broad flat amber ring sweeping outward
                                  (the taunt pulse — no damage) + stone chips rising
               · hn-ult-taunt     compact angular amber pulse on every enemy that really received the taunt
                                  (appliedStatusFx: immune foes never show it)
               · hn-ult-aura      loop while unshakable_mountain lasts: angular mountain contours + bronze peaks behind
                                  the body, rising gold particles — distinct from the soft Iron Body flames (under)

Normal blending with a dark bronze rim (light additive colours vanish on the bright grass maps). Drawn at 1.5 × atlas
pixels (FxDef scale 4/9: × FX_SCALE 1.5 = 2/3 atlas px per drawn px), supersampled ×3. Han atlas: root (130, 185) in a 260 × 200 cell, idle body 80 px.
usage: python3 tools/sprites/han_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys

import numpy as np

from aren_vfx import Canvas, disc, ease_out, ring_mask, strip

AMBER = np.array([255, 165, 40], np.float32) / 255
GOLD = np.array([255, 210, 95], np.float32) / 255
IVORY = np.array([255, 245, 205], np.float32) / 255
ORANGE = np.array([245, 125, 25], np.float32) / 255
BRONZE = np.array([150, 85, 25], np.float32) / 255
EARTH = np.array([110, 75, 45], np.float32) / 255
STONE = np.array([150, 125, 95], np.float32) / 255
WHITE = np.array([1, 1, 1], np.float32)
S = 1.5  # drawn px per atlas px


def seg(x, y, x0, y0, x1, y1, r):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / L2, 0, 1)
    d = np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
    return np.clip(r - d + 0.5, 0, 1)


def sparkle(cv, x, y, cx, cy, size, alpha, color=IVORY, core=GOLD):
    if size < 0.5 or alpha <= 0:
        return
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    v = np.clip(1 - dx / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dy / size, 0, 1) ** 2
    h = np.clip(1 - dy / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dx / (size * 0.75), 0, 1) ** 2
    cv.add(np.maximum(v, h), color, alpha)
    cv.add(cv.glow(disc(x, y, cx, cy, size * 0.2), size * 0.2), core, alpha * 0.8)


def chip(cv, x, y, cx, cy, size, ang, color, alpha):
    """small angular stone fragment (a rotated diamond)"""
    c, s = math.cos(ang), math.sin(ang)
    u = (x - cx) * c + (y - cy) * s
    v = -(x - cx) * s + (y - cy) * c
    m = np.clip(1 - (np.abs(u) / size + np.abs(v) / (size * 0.6)), 0, 1) > 0
    cv.add(m.astype(np.float32), color, alpha)
    cv.add(cv.glow(m.astype(np.float32), 0.6), EARTH, 0.4 * alpha)


def arc_band(x, y, cx, cy, rx, ry, a0, a1, w0, w1):
    """an elliptical band from angle a0 to a1 (radians, y down), width tapering w0 → w1 along it"""
    ang = np.arctan2((y - cy) / ry, (x - cx) / rx)
    lo, hi = min(a0, a1), max(a0, a1)
    # unwrap to the band's span
    ang = np.where(ang < lo - math.pi, ang + 2 * math.pi, ang)
    ang = np.where(ang > hi + math.pi, ang - 2 * math.pi, ang)
    k = np.clip((ang - a0) / (a1 - a0), 0, 1)
    inside = (ang >= lo) & (ang <= hi)
    r = np.hypot((x - cx) / rx, (y - cy) / ry)
    w = (w0 + (w1 - w0) * k) / max(rx, ry)
    return np.clip(1 - np.abs(r - 1) / np.maximum(w, 1e-3), 0, 1) * inside, k


# ------------------------------------------------------------------ basic Staff Strike
def atk_arc(n=10):
    """canvas 210 × 150, feet at (60, 140): sweep around (10, −58) atlas, radius 76 × 24, behind → the reach"""
    W, H, FX, FY = 210, 150, 60, 140
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = FX + 10 * S, FY - 58 * S
        head = -math.pi * 0.95 + math.pi * 1.0 * ease_out(min(1, t * 2.2))
        tail = head - 1.6 * (1 - 0.6 * t)
        a = 1 if t < 0.45 else max(0, (1 - t) / 0.55)
        band, k = arc_band(x, y, cx, cy, 78 * S, 30 * S, tail, head, 1.5, 17)
        band = band * k ** 0.9
        cv.add(cv.glow(band, 2.2), BRONZE, 0.6 * a)
        cv.add(cv.glow(band, 1.0), AMBER, 0.95 * a)
        cv.add(band ** 2.5, IVORY, 0.85 * a)
        if 0.25 < t < 0.85:  # pale-gold flash at the reach (≈ the enemy body)
            ft = (t - 0.25) / 0.6
            px, py = FX + 84 * S, FY - 55 * S
            cv.add(cv.glow(disc(x, y, px, py, 9 * (1 - 0.5 * ft)), 4), AMBER, 0.8 * (1 - ft))
            sparkle(cv, x, y, px, py, 26 * (1 - 0.5 * ft), 1 - ft)
            rng = random.Random(3)
            for s in range(6):
                ang = rng.uniform(-1.0, 1.0)
                d = 6 + 22 * ease_out(ft)
                qx, qy = px + math.cos(ang) * d, py + math.sin(ang) * d
                cv.add(seg(x, y, qx, qy, qx + math.cos(ang) * 6, qy + math.sin(ang) * 6, 0.8), GOLD, 1 - ft)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S1 Mountain Breaker
def s1_trail(n=12):
    """canvas 210 × 240, feet at (70, 225): overhead (−4, −124) → the staff tip on the ground (48, −4), ellipse 62 × 78 around (−4, −46)"""
    W, H, FX, FY = 210, 240, 70, 225
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = FX - 4 * S, FY - 46 * S
        start = -math.pi * 0.62
        head = start + (math.pi * 0.62 + 0.55) * ease_out(min(1, t * 1.9))
        tail = max(start - 0.3, head - 2.1 * (1 - 0.5 * t))
        a = 1 if t < 0.55 else max(0, (1 - t) / 0.45)
        band, k = arc_band(x, y, cx, cy, 62 * S, 78 * S, tail, head, 0.6, 12)
        band = band * k ** 1.1
        cv.add(cv.glow(band, 3.5), ORANGE, 0.55 * a)
        cv.add(cv.glow(band, 1.6), BRONZE, 0.5 * a)
        cv.add(cv.glow(band, 0.8), AMBER, 1.0 * a)
        cv.add(band ** 3, IVORY, 0.95 * a)   # the sharp golden edge
        if t > 0.5:
            ft = (t - 0.5) / 0.5
            sparkle(cv, x, y, FX + 48 * S, FY - 4 * S, 24 * (1 - 0.6 * ft), 1 - ft, color=WHITE, core=AMBER)
        out.append(cv.image())
    return out


def s1_hit(n=14):
    """canvas 180 × 150, ground point at (90, 120): flash + golden burst, chips, flat shockwave, dust"""
    W, H, GX, GY = 180, 150, 90, 120
    rng = random.Random(17)
    chips = [(rng.uniform(-2.6, -0.5), rng.uniform(25, 60), rng.uniform(3, 5.5), rng.uniform(0, 3)) for _ in range(10)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        cy = GY - 30
        # dust (earth, low, spreading)
        dust = disc(x, (y - GY) * 2.4 + GY, GX, GY, 18 + 50 * ease_out(t))
        cv.add(cv.glow(dust, 7), EARTH, 0.45 * math.sin(math.pi * min(1, t * 1.3)))
        # flat ground shockwave
        cv.add(cv.glow(ring_mask(x, y, GX, GY, 14 + 58 * ease_out(t), 2.4, flat=0.22), 1), AMBER, 0.95 * a)
        cv.add(ring_mask(x, y, GX, GY, 14 + 58 * ease_out(t), 0.9, flat=0.22), IVORY, 0.8 * a)
        # concentrated burst
        r = 30 * (0.6 + 0.6 * ease_out(t))
        cv.add(cv.glow(disc(x, y, GX, cy, r), r * 0.35), ORANGE, 0.75 * a)
        cv.add(cv.glow(disc(x, y, GX, cy, r * 0.45 * (1 - 0.7 * t)), 4), IVORY, a)
        sparkle(cv, x, y, GX, cy, 36 * (1 - 0.5 * t), a * 1.1, color=WHITE, core=AMBER)
        for ang, d, size, rot in chips:   # chips thrown up, falling back
            dd = d * ease_out(min(1, t * 1.4))
            px = GX + math.cos(ang) * dd
            py = GY - 6 + math.sin(ang) * dd + 70 * t * t
            chip(cv, x, y, px, py, size * (1 - 0.3 * t), rot + 6 * t, STONE, min(1, 2.2 * a))
            cv.add(cv.glow(disc(x, y, px, py, size * 0.5), 1), GOLD, 0.5 * a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S2 Iron Body
def s2_burst(n=16):
    """canvas 140 × 190, feet at (70, 175): rising energy from the ground + a pulse hugging the body"""
    W, H, FX, FY = 140, 190, 70, 175
    rng = random.Random(23)
    streaks = [(rng.uniform(-28, 28), rng.uniform(0, 0.4), rng.uniform(40, 110)) for _ in range(14)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        a = min(1, t * 4) * (1 if t < 0.6 else (1 - t) / 0.4)
        body = np.clip(1 - np.hypot((x - FX - 4 * S) / (22 * S), (y - FY + 42 * S) / (44 * S)), 0, 1)
        cv.add(cv.glow(body, 5), AMBER, 0.35 * a)
        # the reinforcement pulse: a brief brightening of the body haze, never a ring / sphere
        cv.add(cv.glow(body ** 2, 3), GOLD, 0.55 * a * math.sin(math.pi * min(1, t * 1.6)))
        cv.add(cv.glow(disc(x, (y - FY) * 3.5 + FY, FX, FY, 30 + 10 * t), 3), AMBER, 0.6 * a)
        for ox, ph, h in streaks:
            u = min(1, max(0, (t - ph) / 0.6))
            if u <= 0:
                continue
            y0 = FY - h * S * ease_out(u)
            cv.add(cv.glow(seg(x, y, FX + ox * S, y0 + 16, FX + ox * S, y0, 0.9), 0.7), GOLD, a * math.sin(math.pi * u))
        # luminous contours on the shoulders / forearms
        for sx, sy in ((-14, -62), (18, -62), (26, -48), (-16, -44)):
            sparkle(cv, x, y, FX + sx * S, FY + sy * S, 10 * a, a * (1 - t) * 1.2)
        out.append(cv.image())
    return out


def s2_aura(n=24):
    """loop: soft amber contour flames hugging the body, thin rising streaks, small motes (whole periods)"""
    W, H, FX, FY = 140, 190, 70, 175
    rng = random.Random(29)
    tongues = []
    for k in range(4):
        ox, ph, h = rng.uniform(12, 24), (k + rng.uniform(0, 0.5)) / 4, rng.uniform(55, 80)
        tongues += [(ox, ph, h), (-ox, (ph + 0.5) % 1, h)]
    motes = []
    for k in range(6):
        ox, ph, h, sp = rng.uniform(4, 28), rng.random(), rng.uniform(60, 100), rng.choice([1, 2])
        motes += [(ox, ph, h, sp), (-ox, (ph + 0.37) % 1, h, sp)]
    out = []
    for i in range(n):
        p = i / n
        cv = Canvas(W, H)
        x, y = cv.grid()
        breathe = 0.5 + 0.5 * math.cos(2 * math.pi * p)
        cx = FX + 4 * S
        haze = np.clip(1 - np.hypot((x - cx) / (20 * S), (y - FY + 42 * S) / (44 * S)), 0, 1) ** 1.3
        cv.add(cv.glow(haze, 5), AMBER, 0.16 + 0.07 * breathe)
        for ox, ph, h in tongues:
            u = (p + ph) % 1
            fy = FY - 4 - h * S * u
            tg = np.clip(1 - np.hypot((x - cx - ox * S * (1 - 0.3 * u)) / 4.5, (y - fy) / 14), 0, 1)
            cv.add(cv.glow(tg, 2), AMBER, 0.6 * math.sin(math.pi * u))
            cv.add(cv.glow(tg ** 3, 1), IVORY, 0.4 * math.sin(math.pi * u))
        for ox, ph, h, sp in motes:
            u = (p * sp + ph) % 1
            px = cx + ox * S + 3 * math.sin(2 * math.pi * (u * 2 + ph))
            py = FY - 6 - h * S * u
            f = math.sin(math.pi * u)
            cv.add(cv.glow(disc(x, y, px, py, 2.2), 1), AMBER, 0.85 * f)
            cv.add(disc(x, y, px, py, 1.1), IVORY, 1.1 * f)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ Ult Unshakable Mountain
def ult_charge(n=20):
    """canvas 200 × 210, feet at (100, 190): ground glow + angular fragments spiralling up"""
    W, H, FX, FY = 200, 210, 100, 190
    rng = random.Random(41)
    frags = [(rng.uniform(0, 2 * math.pi), rng.uniform(0, 1), rng.uniform(22, 40), rng.uniform(3, 5)) for _ in range(16)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        a = min(1, t * 3) * (1 if t < 0.85 else (1 - t) / 0.15)
        cv.add(cv.glow(disc(x, (y - FY) * 3.2 + FY, FX, FY, 34 + 14 * t), 5), AMBER, 0.7 * a)
        cv.add(ring_mask(x, y, FX, FY, 40 - 18 * t, 1.4, flat=0.3), GOLD, 0.9 * a)
        cv.add(ring_mask(x, y, FX, FY, 58 - 30 * t, 1.0, flat=0.3), IVORY, 0.6 * a)
        for ang, ph, r, size in frags:
            u = (t * 1.6 + ph) % 1
            aa = ang + u * 4
            front = math.sin(aa)
            px = FX + math.cos(aa) * r * (1 - 0.5 * u)
            py = FY - 8 - u * 110
            alpha = a * math.sin(math.pi * u) * (0.6 + 0.4 * (front > 0))
            chip(cv, x, y, px, py, size, aa * 2, GOLD, alpha)
            cv.add(cv.glow(disc(x, y, px, py, size), 1.5), AMBER, 0.6 * alpha)
        out.append(cv.image())
    return out


def ult_mountain(n=26):
    """canvas 320 × 260, feet at (160, 240): a three-peak mountain silhouette rising behind Han, then dissolving"""
    W, H, FX, FY = 320, 260, 160, 240
    rng = random.Random(53)
    motes = [(rng.uniform(-120, 120), rng.uniform(0, 1), rng.uniform(1, 2.2)) for _ in range(30)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        rise = ease_out(min(1, t * 2.5))
        a = 1 if t < 0.5 else max(0, (1 - t) / 0.5)
        base = FY - 6
        # peaks: (centre x, height, half width)
        peaks = ((0, 175, 95), (-70, 115, 70), (72, 125, 72))
        prof = np.full_like(x, 1e9)
        for px, ph, hw in peaks:   # the union of the peaks = the highest edge
            prof = np.minimum(prof, base - ph * rise + np.abs(x - FX - px) * ph / hw)
        inside = (y >= prof) & (y <= base)
        edge = np.clip(1 - np.abs(y - prof) / 2.2, 0, 1) * (y <= base) * (prof < base)
        fill = inside * np.clip((base - y) / 180, 0, 1) ** 0.7
        # dissolve from the top as it fades
        cut = base - 200 * (1 - max(0, (t - 0.5) / 0.5))
        keep = (y > cut) | (t < 0.5)
        cv.add(cv.glow(fill * keep, 3), BRONZE, 0.35 * a)
        cv.add(cv.glow(fill * keep, 1), AMBER, 0.22 * a)
        cv.add(cv.glow(edge * keep, 1.6), GOLD, 0.95 * a)
        cv.add(edge * keep, IVORY, 0.7 * a)
        # layered golden energy rising
        for k in range(5):
            ux = FX + (k - 2) * 34
            u = (t * 1.3 + k * 0.17) % 1
            yy = base - 30 - u * 170 * rise
            cv.add(cv.glow(seg(x, y, ux, yy + 30, ux, yy, 1.1), 1), GOLD, 0.7 * a * math.sin(math.pi * u))
        for ox, ph, size in motes:
            u = (t + ph) % 1
            px, py = FX + ox, base - u * 200
            cv.add(cv.glow(disc(x, y, px, py, size * 1.4), 1), AMBER, 0.8 * a * math.sin(math.pi * u))
        out.append(cv.image())
    return out


def ult_pulse(n=18):
    """canvas 420 × 170, ground point = the staff foot at (210, 140): flash, broad flat ring, rising chips"""
    W, H, GX, GY = 420, 170, 210, 140
    rng = random.Random(59)
    chips = [(rng.uniform(-30, 30), rng.uniform(25, 75), rng.uniform(2.5, 5), rng.uniform(0, 3)) for _ in range(14)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = 1 - t
        cv = Canvas(W, H)
        x, y = cv.grid()
        r1 = 20 + 185 * ease_out(t)
        r2 = 10 + 130 * ease_out(max(0, t - 0.12) / 0.88)
        cv.add(cv.glow(disc(x, (y - GY) * 3.6 + GY, GX, GY, r1), 6), AMBER, 0.28 * a)
        cv.add(cv.glow(ring_mask(x, y, GX, GY, r1, 4, flat=0.25), 1.5), ORANGE, 0.9 * a)
        cv.add(ring_mask(x, y, GX, GY, r1, 1.6, flat=0.25), IVORY, 0.9 * a)
        cv.add(ring_mask(x, y, GX, GY, r2, 2, flat=0.25), GOLD, 0.7 * a)
        if t < 0.5:
            ft = t / 0.5
            cv.add(cv.glow(disc(x, y, GX, GY - 10, 26 * (1 - 0.6 * ft)), 6), IVORY, 1 - ft)
            sparkle(cv, x, y, GX, GY - 10, 60 * (1 - 0.5 * ft), 1 - ft, color=WHITE, core=AMBER)
        for ox, d, size, rot in chips:
            u = ease_out(min(1, t * 1.3))
            px, py = GX + ox * (1 + u), GY - 4 - d * u + 30 * t * t
            chip(cv, x, y, px, py, size, rot + 5 * t, STONE, min(1, 2 * a))
        out.append(cv.image())
    return out


def ult_taunt(n=14):
    """canvas 90 × 90 over the enemy: four amber chevrons snapping inward + a compact angular flash"""
    W = H = 90
    cx, cy = 45, 45
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = min(1, t * 5) * (1 if t < 0.6 else (1 - t) / 0.4)
        cv = Canvas(W, H)
        x, y = cv.grid()
        d = 34 - 18 * ease_out(min(1, t * 2))
        for k in range(4):
            ang = k * math.pi / 2 + math.pi / 4
            px, py = cx + math.cos(ang) * d, cy + math.sin(ang) * d
            for s in (-1, 1):   # chevron pointing inward
                q = ang + math.pi + s * 0.7
                m = seg(x, y, px, py, px - math.cos(q - math.pi) * 13, py - math.sin(q - math.pi) * 13, 1.8)
                cv.add(cv.glow(m, 1), BRONZE, 0.7 * a)
                cv.add(m, GOLD, a)
        diamond = np.clip(1 - (np.abs(x - cx) + np.abs(y - cy)) / (10 + 10 * t), 0, 1)
        cv.add(cv.glow(diamond, 2), AMBER, 0.8 * a * (1 - t))
        sparkle(cv, x, y, cx, cy, 16 * (1 - t), a * (1 - t), color=IVORY, core=AMBER)
        out.append(cv.image())
    return out


def ult_aura(n=24):
    """loop behind Han: angular mountain contours (two nested peak outlines breathing), bronze ground band, rising
    gold particles — hard edges vs the soft Iron Body flames"""
    W, H, FX, FY = 170, 200, 85, 185
    rng = random.Random(67)
    parts = []
    for k in range(8):
        ox, ph = rng.uniform(8, 40), rng.random()
        parts += [(ox, ph), (-ox, (ph + 0.5) % 1)]
    out = []
    for i in range(n):
        p = i / n
        cv = Canvas(W, H)
        x, y = cv.grid()
        breathe = 0.5 + 0.5 * math.cos(2 * math.pi * p)
        base = FY - 2
        for k, (h, hw, al) in enumerate(((150, 60, 0.85), (112, 46, 0.6))):
            hh = h * (0.97 + 0.03 * breathe)
            prof = base - hh + np.abs(x - FX) * hh / hw
            edge = np.clip(1 - np.abs(y - prof) / 1.6, 0, 1) * (y <= base) * (prof < base)
            cv.add(cv.glow(edge, 1.4), AMBER, al * (0.7 + 0.3 * breathe))
            cv.add(edge, GOLD if k else IVORY, al * 0.8)
        cv.add(cv.glow(disc(x, (y - base) * 4 + base, FX, base, 44), 3), BRONZE, 0.55)
        cv.add(ring_mask(x, y, FX, base, 40 + 2 * breathe, 1.2, flat=0.25), GOLD, 0.7)
        for ox, ph in parts:
            u = (p + ph) % 1
            px, py = FX + ox, base - 4 - u * 130
            chip(cv, x, y, px, py, 2.4, u * 6, GOLD, 0.9 * math.sin(math.pi * u))
        out.append(cv.image())
    return out


FX = {
    'fx-han-atk-arc.png': atk_arc,
    'fx-han-s1-trail.png': s1_trail,
    'fx-han-s1-hit.png': s1_hit,
    'fx-han-s2-burst.png': s2_burst,
    'fx-han-s2-aura.png': s2_aura,
    'fx-han-ult-charge.png': ult_charge,
    'fx-han-ult-mountain.png': ult_mountain,
    'fx-han-ult-pulse.png': ult_pulse,
    'fx-han-ult-taunt.png': ult_taunt,
    'fx-han-ult-aura.png': ult_aura,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    for name, fn in FX.items():
        frames = fn()
        strip(frames).save(f'{out}/{name}')
        print(name, len(frames), frames[0].size)


if __name__ == '__main__':
    main()
