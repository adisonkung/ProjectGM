"""Lysa VFX (user 2026-12-06: "add VFX now so I can see it"), drawn in code in the spec palettes.

Basic Magic Bolt   · ly-bolt       teal-green orb with a short comet tail (projectile; last frame = impact)
                   · ly-atk-flare  small teal star at the staff tip on the release
S1 Mend            · ly-s1-cast    emerald + gold sparkle at the staff crystal
                   · ly-s1-heal    emerald light column + gold motes + soft ground ring on the healed ally
S2 Guard Blessing  · ly-s2-cast    teal-blue gather at the extended hand
                   · ly-s2-crest   teal shield crest with a gold rim flashing on the blessed ally
                   · ly-s2-aura    seamless loop while `guard_blessing` lasts: shimmering barrier outline + gold motes
Ult Second Prayer  · ly-ult-charge emerald magic circle under Lysa while she raises the staff
                   · ly-ult-flash  pale gold star at the staff top (CHARGE_PEAK)
                   · ly-ult-circle resurrection circle beneath the revived ally (under)
                   · ly-ult-pillar vertical rise of emerald / teal light + pale yellow-green motes → burst on the revive
Emergency Self-Revival: ly-revive-cover (a burst that hides her at once, no recovery pose) + ly-ult-circle
                   at her position (SheetDef.selfReviveFx).

Normal blending with a darker rim (light additive colours vanish on the bright grass maps). Drawn at 1.5 × atlas
pixels (FxDef scale 2/3), supersampled ×3, many short frames.
usage: python3 tools/sprites/lysa_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys

import numpy as np

from aren_vfx import Canvas, disc, ease_out, ring_mask, strip

EMERALD = np.array([60, 230, 130], np.float32) / 255
EMERALD_D = np.array([10, 120, 70], np.float32) / 255
TEAL = np.array([60, 210, 220], np.float32) / 255
TEAL_D = np.array([10, 95, 130], np.float32) / 255
GOLD = np.array([255, 210, 100], np.float32) / 255
PALE = np.array([225, 255, 170], np.float32) / 255
WHITE = np.array([1, 1, 1], np.float32)


def sparkle(cv, x, y, cx, cy, size, alpha, color=PALE, core=GOLD):
    if size < 0.5 or alpha <= 0:
        return
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    v = np.clip(1 - dx / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dy / size, 0, 1) ** 2
    h = np.clip(1 - dy / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dx / (size * 0.75), 0, 1) ** 2
    cv.add(np.maximum(v, h), color, alpha)
    cv.add(cv.glow(disc(x, y, cx, cy, size * 0.2), size * 0.2), core, alpha * 0.8)


def motes(cv, x, y, pts, t, color, alpha, size=1.6):
    for (px, py, vy, ph, life) in pts:
        k = (t - ph) / life
        if not 0 <= k <= 1:
            continue
        a = math.sin(k * math.pi) * alpha
        cv.add(cv.glow(disc(x, y, px + math.sin(k * 6 + ph * 9) * 2, py - vy * k, size), 0.8), color, a)


# ------------------------------------------------------------------ basic

def bolt(n=6):
    out = []
    for i in range(n):
        cv = Canvas(66, 40)
        x, y = cv.grid()
        if i < n - 1:
            ph = i / (n - 1)
            cx, cy = 46, 20
            tail = np.clip(1 - (cx - x) / 38, 0, 1) * np.clip(1 - np.abs(y - cy) / (5 + (cx - x) * 0.12), 0, 1) * (x < cx)
            cv.add(cv.glow(tail, 1.5), TEAL_D, 0.7)
            cv.add(cv.glow(tail, 0.8), TEAL, 0.8)
            r = 7 + math.sin(ph * math.pi * 2) * 0.8
            cv.add(cv.glow(disc(x, y, cx, cy, r + 2), 2.5), EMERALD_D, 0.9)
            cv.add(cv.glow(disc(x, y, cx, cy, r), 1.2), EMERALD, 1)
            cv.add(cv.glow(disc(x, y, cx, cy, r * 0.5), 0.8), PALE, 1)
            sparkle(cv, x, y, cx + 2, cy, 7, 0.6 + 0.4 * math.sin(ph * 7))
        else:
            cx, cy = 40, 20
            cv.add(ring_mask(x, y, cx, cy, 13, 2.5), TEAL, 0.9)
            cv.add(cv.glow(disc(x, y, cx, cy, 9), 2), EMERALD, 0.8)
            sparkle(cv, x, y, cx, cy, 14, 1)
        out.append(cv.image())
    return out


def atk_flare(n=8):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(48, 48)
        x, y = cv.grid()
        a = math.sin(t * math.pi)
        cv.add(cv.glow(disc(x, y, 24, 24, 6 + 6 * t), 3), TEAL_D, 0.6 * a)
        sparkle(cv, x, y, 24, 24, 10 + 8 * ease_out(t), a, color=WHITE, core=TEAL)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S1 Mend

def s1_cast(n=14):
    rng = random.Random(3)
    pts = [(48 + rng.uniform(-14, 14), 48 + rng.uniform(-8, 12), rng.uniform(14, 30), rng.uniform(0, 0.5), 0.5) for _ in range(12)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(96, 96)
        x, y = cv.grid()
        a = math.sin(min(1, t * 1.6) * math.pi * 0.5) * (1 - max(0, t - 0.6) / 0.4)
        cv.add(cv.glow(disc(x, y, 48, 48, 10 + 10 * ease_out(t)), 5), EMERALD_D, 0.55 * a)
        cv.add(cv.glow(disc(x, y, 48, 48, 6 + 4 * t), 2), EMERALD, 0.9 * a)
        sparkle(cv, x, y, 48, 48, 14 + 10 * ease_out(min(1, t * 2)), a)
        motes(cv, x, y, pts, t, GOLD, 0.9)
        out.append(cv.image())
    return out


def s1_heal(n=18):
    """pivot = feet (y 200 of 240) — column of light, ring on the ground, leaf-cross sparkle at the chest"""
    rng = random.Random(7)
    W, H, fy = 150, 240, 200
    pts = [(75 + rng.uniform(-30, 30), fy + rng.uniform(-30, 4), rng.uniform(60, 120), rng.uniform(0, 0.55), 0.45) for _ in range(26)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        rise = ease_out(min(1, t * 2.2))
        fade = 1 - max(0, t - 0.55) / 0.45
        top = fy - 160 * rise
        col = np.clip(1 - np.abs(x - 75) / (22 - 6 * t), 0, 1) ** 1.5 * (y < fy) * (y > top) * np.clip((y - top) / 30, 0, 1)
        cv.add(cv.glow(col, 3), EMERALD_D, 0.45 * fade)
        cv.add(cv.glow(col, 1.5), EMERALD, 0.5 * fade)
        cv.add(cv.glow(col * np.clip(1 - np.abs(x - 75) / 7, 0, 1), 1), PALE, 0.6 * fade)
        r = 20 + 36 * ease_out(min(1, t * 1.6))
        cv.add(ring_mask(x, y, 75, fy, r, 3, flat=0.32), EMERALD, 0.9 * fade)
        cv.add(ring_mask(x, y, 75, fy, r * 0.7, 1.5, flat=0.32), GOLD, 0.8 * fade)
        sparkle(cv, x, y, 75, fy - 50, 20 * math.sin(min(1, t * 1.8) * math.pi), 1.0 * fade, color=WHITE, core=EMERALD)
        motes(cv, x, y, pts, t, GOLD, 1.0, 1.8)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ S2 Guard Blessing

def s2_cast(n=14):
    rng = random.Random(5)
    out = []
    ang = [rng.uniform(0, math.tau) for _ in range(10)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(96, 96)
        x, y = cv.grid()
        a = math.sin(t * math.pi)
        for k, g in enumerate(ang):   # motes gathering into the hand
            d = 40 * (1 - ease_out(min(1, t * 1.3 + k * 0.02)))
            px, py = 48 + math.cos(g) * d, 48 + math.sin(g) * d
            cv.add(cv.glow(disc(x, y, px, py, 1.8), 0.8), TEAL, a)
        cv.add(cv.glow(disc(x, y, 48, 48, 8 + 8 * t), 4), TEAL_D, 0.6 * a)
        sparkle(cv, x, y, 48, 48, 12 + 12 * t, a, color=WHITE, core=TEAL)
        out.append(cv.image())
    return out


def shield_mask(x, y, cx, cy, w, h):
    """heater shield: flat top, round sides narrowing to a point"""
    u = (x - cx) / (w / 2)
    v = (y - (cy - h / 2)) / h
    half = np.where(v < 0.45, 1.0, np.sqrt(np.clip(1 - ((v - 0.45) / 0.55) ** 2, 0, 1)))
    inside = (v >= 0) & (v <= 1) & (np.abs(u) <= half)
    edge = np.clip(np.minimum.reduce([half - np.abs(u), v * 3, (1 - v) * 3 + 0.0]) * w / 2, 0, 1)
    return inside.astype(np.float32), edge


def s2_crest(n=16):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(120, 120)
        x, y = cv.grid()
        a = min(1, t * 4) * (1 - max(0, t - 0.6) / 0.4)
        s = 0.8 + 0.2 * ease_out(min(1, t * 3))
        inside, _ = shield_mask(x, y, 60, 60, 54 * s, 64 * s)
        inner, _ = shield_mask(x, y, 60, 60, 44 * s, 54 * s)
        rim = np.clip(inside - inner, 0, 1)
        cv.add(cv.glow(inside, 4), TEAL_D, 0.4 * a)
        cv.add(inner, TEAL, 0.35 * a)
        cv.add(cv.glow(rim, 0.6), GOLD, 1.0 * a)
        sparkle(cv, x, y, 60, 52, 16 * a, a, color=WHITE, core=TEAL)
        # a light sweep across the crest
        band = np.clip(1 - np.abs((x - 20 - 100 * t) + (y - 60) * 0.5) / 6, 0, 1) * inside
        cv.add(band, WHITE, 0.6 * a)
        out.append(cv.image())
    return out


def s2_aura(n=24):
    """seamless loop (phase i / n): barrier outline around the body + slow gold motes; pivot = feet (y 130 of 150)"""
    rng = random.Random(11)
    W, H, fy = 120, 150, 130
    base = [(60 + rng.uniform(-26, 26), fy - rng.uniform(0, 40), rng.uniform(40, 70), rng.random()) for _ in range(10)]
    out = []
    for i in range(n):
        p = i / n
        cv = Canvas(W, H)
        x, y = cv.grid()
        cy = fy - 50
        e = np.hypot((x - 60) / 34, (y - cy) / 56)
        shimmer = 0.55 + 0.45 * np.sin((np.arctan2(y - cy, x - 60) * 3 - p * math.tau))
        rim = np.clip(1 - np.abs(e - 1) * 14, 0, 1)
        cv.add(cv.glow(rim, 1.2), TEAL_D, 0.45)
        cv.add(rim * shimmer, TEAL, 0.7)
        cv.add(np.clip(1 - e, 0, 1) ** 2 * (e < 1), TEAL, 0.08)
        cv.add(ring_mask(x, y, 60, fy, 30, 1.5, flat=0.3), TEAL, 0.5)
        for (px, py, vy, ph) in base:
            k = (p + ph) % 1
            a = math.sin(k * math.pi) * 0.9
            cv.add(cv.glow(disc(x, y, px, py - vy * k, 1.5), 0.6), GOLD, a)
        out.append(cv.image())
    return out


# ------------------------------------------------------------------ Ult Second Prayer

def magic_circle(cv, x, y, cx, cy, r, rot, alpha, flat=0.34, color=EMERALD, dark=EMERALD_D):
    cv.add(cv.glow(ring_mask(x, y, cx, cy, r, 3, flat), 2), dark, 0.5 * alpha)
    cv.add(ring_mask(x, y, cx, cy, r, 2, flat), color, alpha)
    cv.add(ring_mask(x, y, cx, cy, r * 0.78, 1.2, flat), GOLD, 0.9 * alpha)
    cv.add(ring_mask(x, y, cx, cy, r * 0.45, 1.2, flat), color, 0.7 * alpha)
    ang = np.arctan2((y - cy) / flat, x - cx)
    d = np.hypot(x - cx, (y - cy) / flat)
    ticks = (np.cos(ang * 16 + rot) > 0.82) * (d > r * 0.8) * (d < r * 0.97)
    cv.add(ticks.astype(np.float32), GOLD, 0.8 * alpha)
    for k in range(6):   # star points
        g = rot * 0.5 + k * math.tau / 6
        px, py = cx + math.cos(g) * r * 0.62, cy + math.sin(g) * r * 0.62 * flat
        cv.add(cv.glow(disc(x, y, px, py, 2.2), 0.8), PALE, alpha)


def ult_charge(n=24):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(180, 90)
        x, y = cv.grid()
        a = min(1, t * 3) * (1 - max(0, t - 0.75) / 0.25)
        magic_circle(cv, x, y, 90, 45, 30 + 46 * ease_out(min(1, t * 2)), t * 5, a)
        out.append(cv.image())
    return out


def ult_flash(n=12):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(96, 96)
        x, y = cv.grid()
        a = math.sin(t * math.pi)
        cv.add(cv.glow(disc(x, y, 48, 48, 14 + 10 * t), 6), EMERALD_D, 0.5 * a)
        cv.add(ring_mask(x, y, 48, 48, 10 + 30 * ease_out(t), 2), PALE, (1 - t))
        sparkle(cv, x, y, 48, 48, 22 + 12 * a, a, color=WHITE, core=GOLD)
        out.append(cv.image())
    return out


def ult_circle(n=30):
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(190, 96)
        x, y = cv.grid()
        a = min(1, t * 5) * (1 - max(0, t - 0.7) / 0.3)
        r = 28 + 52 * ease_out(min(1, t * 3))
        magic_circle(cv, x, y, 95, 48, r, t * 6, a, color=TEAL, dark=TEAL_D)
        cv.add(cv.glow(np.clip(1 - np.hypot((x - 95) / r, (y - 48) / (r * 0.34)), 0, 1), 3), EMERALD, 0.25 * a)
        out.append(cv.image())
    return out


def ult_pillar(n=28, burst_at=0.45):
    """pivot = feet (y 270 of 300): light rises (0 → burst_at), bursts on the revive, fades"""
    rng = random.Random(23)
    W, H, fy = 160, 300, 270
    pts = [(80 + rng.uniform(-34, 34), fy + rng.uniform(-10, 6), rng.uniform(120, 220), rng.uniform(0, 0.7), 0.4) for _ in range(40)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        rise = ease_out(min(1, t / burst_at))
        fade = 1 - max(0, t - 0.65) / 0.35
        top = fy - 250 * rise
        wdt = 16 + 10 * (t > burst_at) * (1 - (t - burst_at) / (1 - burst_at))
        col = np.clip(1 - np.abs(x - 80) / wdt, 0, 1) ** 1.3 * (y < fy) * (y > top) * np.clip((y - top) / 40, 0, 1)
        cv.add(cv.glow(col, 4), TEAL_D, 0.4 * fade)
        cv.add(cv.glow(col, 2), EMERALD, 0.55 * fade)
        cv.add(cv.glow(col * np.clip(1 - np.abs(x - 80) / 5, 0, 1), 1), PALE, 0.8 * fade)
        if t >= burst_at:
            k = (t - burst_at) / (1 - burst_at)
            cv.add(ring_mask(x, y, 80, fy - 45, 10 + 60 * ease_out(k), 3), PALE, 1 - k)
            cv.add(cv.glow(disc(x, y, 80, fy - 45, 30 * (1 - k) + 4), 8), EMERALD, 0.7 * (1 - k))
            sparkle(cv, x, y, 80, fy - 45, 46 * (1 - k * 0.6), 1 - k, color=WHITE, core=GOLD)
        motes(cv, x, y, pts, t, PALE, 1.0, 1.8)
        out.append(cv.image())
    return out


def revive_cover(n=16):
    """self-revival (user 2026-12-06): a burst of light covers her at once, then breaks into leaves / motes and she is
    simply standing again — pivot = feet (y 200 of 230)"""
    rng = random.Random(31)
    W, H, fy = 150, 230, 200
    cy = fy - 62
    pts = [(75 + rng.uniform(-36, 36), cy + rng.uniform(-50, 50), rng.uniform(30, 90), rng.uniform(0.1, 0.35), 0.55) for _ in range(30)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        grow = ease_out(min(1, t / 0.12))
        hold = 1 - max(0, t - 0.3) / 0.45
        a = grow * max(0, hold)
        e = np.hypot((x - 75) / (44 * (0.6 + 0.4 * grow)), (y - cy) / (78 * (0.6 + 0.4 * grow)))
        body = np.clip(1.15 - e, 0, 1)
        cv.add(cv.glow(body, 6), EMERALD_D, 0.55 * a)
        cv.add(cv.glow(body, 3), EMERALD, 0.85 * a)
        cv.add(cv.glow(np.clip(0.85 - e, 0, 1), 2), PALE, 1.0 * a)
        cv.add(ring_mask(x, y, 75, fy, 20 + 50 * ease_out(t), 2.5, flat=0.32), TEAL, 1 - t)
        sparkle(cv, x, y, 75, cy - 10, 40 * a, a, color=WHITE, core=GOLD)
        motes(cv, x, y, pts, t, GOLD, 1.0, 2.0)
        out.append(cv.image())
    return out


FX = {
    'fx-lysa-revive-cover.png': revive_cover,
    'fx-lysa-bolt.png': bolt,
    'fx-lysa-atk-flare.png': atk_flare,
    'fx-lysa-s1-cast.png': s1_cast,
    'fx-lysa-s1-heal.png': s1_heal,
    'fx-lysa-s2-cast.png': s2_cast,
    'fx-lysa-s2-crest.png': s2_crest,
    'fx-lysa-s2-aura.png': s2_aura,
    'fx-lysa-ult-charge.png': ult_charge,
    'fx-lysa-ult-flash.png': ult_flash,
    'fx-lysa-ult-circle.png': ult_circle,
    'fx-lysa-ult-pillar.png': ult_pillar,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    for name, fn in FX.items():
        frames = fn()
        img = strip(frames)
        img.save(f'{out}/{name}')
        print(name, len(frames), frames[0].size)


if __name__ == '__main__':
    main()
