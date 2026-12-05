"""Aren S1 / S2 VFX (user 2026-12-05: "simple but pretty and smooth"), drawn in code in the Golden Omnislash palette.

S1 Rising Slash  · ar-s1-glow  soft gold halo behind the baked white crescent (self, on the hit)
                 · ar-s1-hit   upward star flash + ring + sparks thrown upward (target, on the hit)
S2 Battle Spirit · ar-s2-burst the body aura flares out + light shaft + sword-tip star (self, on activation)
                 · ar-s2-aura  seamless loop while `battle_spirit` lasts: mirrored rising flame tongues + gold motes
                               around the body (character at the centre, no ring under the feet, no outline)

Normal blending (additive gold disappears on the bright grass maps). Every layer is supersampled ×3, soft (gaussian) and has many short frames (30–50 ms) so it reads smooth.
usage: python3 tools/sprites/aren_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys

import cv2
import numpy as np
from PIL import Image

SS = 3  # supersampling
GOLD = np.array([255, 200, 90], np.float32) / 255
GOLD_HI = np.array([255, 240, 190], np.float32) / 255
AMBER = np.array([255, 150, 30], np.float32) / 255  # saturated edge: reads on bright grass
WHITE = np.array([1, 1, 1], np.float32)
DEEP = np.array([220, 100, 10], np.float32) / 255  # dark amber rim: contrast on bright grass (Ult)


class Canvas:
    """Additive light buffer (premultiplied colour), downsampled + converted to straight RGBA at the end."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = np.zeros((h * SS, w * SS, 3), np.float32)
        self.a = np.zeros((h * SS, w * SS), np.float32)

    def add(self, mask, color, alpha=1.0):
        self.c += mask[..., None] * color * alpha
        self.a += mask * alpha

    def grid(self):
        y, x = np.mgrid[0:self.h * SS, 0:self.w * SS].astype(np.float32)
        return x / SS, y / SS

    def glow(self, mask, sigma):
        return cv2.GaussianBlur(mask, (0, 0), sigma * SS)

    def image(self):
        a = np.clip(self.a, 0, 1)
        c = np.clip(self.c, 0, None)
        rgb = np.where(a[..., None] > 1e-4, c / np.maximum(a[..., None], 1e-4), 0)
        rgb = np.clip(rgb, 0, 1)
        out = np.dstack([rgb * a[..., None], a])  # premultiplied for the downsample
        out = cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_AREA)
        a = out[..., 3]
        rgb = np.where(a[..., None] > 1e-4, out[..., :3] / np.maximum(a[..., None], 1e-4), 0)
        return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]) * 255 + 0.5).astype(np.uint8), 'RGBA')


def ease_out(t):
    return 1 - (1 - t) ** 3


def disc(x, y, cx, cy, r):
    return np.clip(r - np.hypot(x - cx, y - cy) + 0.5, 0, 1)


def star(cv, x, y, cx, cy, size, alpha, color=GOLD_HI, stretch=1.0):
    """4-point sparkle: two thin crossed streaks + a soft core."""
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    v = np.clip(1 - dx / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dy / (size * stretch), 0, 1) ** 2
    h = np.clip(1 - dy / (size * 0.09 + 0.3), 0, 1) * np.clip(1 - dx / (size * 0.75), 0, 1) ** 2
    m = np.maximum(v, h)
    cv.add(m, color, alpha)
    cv.add(cv.glow(disc(x, y, cx, cy, size * 0.18), size * 0.18), GOLD, alpha * 0.9)


def strip(frames):
    w, h = frames[0].size
    out = Image.new('RGBA', (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    return out


# ── S1 Rising Slash ──────────────────────────────────────────────────────────────────────────────────────────────
def s1_glow(n=14):
    """Halo around the baked crescent (atlas: centre +30 / −97 px from the feet, radius ≈ 80 px, open to the left)."""
    W = H = 260
    frames = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy, r = 130, 130, 80 + 8 * ease_out(t)
        ang = np.degrees(np.arctan2(y - cy, x - cx))  # 0 = right, +90 = down
        # crescent: thick on the right, thinning toward the top and the lower-left tips
        span = np.clip(1 - np.abs(((ang - 10) + 180) % 360 - 180) / 135, 0, 1)
        band = np.clip(1 - np.abs(np.hypot(x - cx, y - cy) - r) / (5 + 15 * span), 0, 1) * span
        a = (1 - t) ** 1.25
        cv.add(cv.glow(band, 18), AMBER, 0.7 * a)
        cv.add(cv.glow(band, 9), AMBER, 1.4 * a)
        cv.add(cv.glow(band, 2.5), GOLD_HI, 1.1 * a)
        cv.add(cv.glow(band ** 3, 1.2), WHITE, 0.8 * a)
        rnd = random.Random(7)  # sparkles drift off the arc
        for k in range(26):
            th = math.radians(rnd.uniform(-120, 140))
            rr = r + rnd.uniform(-6, 12) + 46 * ease_out(t) * rnd.uniform(0.3, 1)
            px, py = cx + math.cos(th) * rr, cy + math.sin(th) * rr - 10 * t
            life = max(0, 1 - t * rnd.uniform(1.0, 1.6))
            cv.add(cv.glow(disc(x, y, px, py, 2.4), 1.4), AMBER, 0.9 * life)
            cv.add(disc(x, y, px, py, 1.3), GOLD_HI, 1.4 * life)
        frames.append(cv.image())
    return strip(frames), W, H


def s1_hit(n=14):
    W = H = 160
    frames = []
    rnd0 = random.Random(11)
    sparks = [(rnd0.uniform(-150, -30), rnd0.uniform(45, 120), rnd0.uniform(0.8, 1.6)) for _ in range(18)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        cx, cy = 80, 84
        flash = max(0, 1 - t * 1.8)
        if flash > 0:
            star(cv, x, y, cx, cy, 52 * (0.7 + 0.5 * ease_out(min(1, t * 3))), min(1, flash * 1.4), stretch=1.3)
            cv.add(cv.glow(disc(x, y, cx, cy, 14 * (0.6 + t)), 6), AMBER, 1.1 * flash)
            cv.add(cv.glow(disc(x, y, cx, cy, 6), 3), WHITE, 1.2 * flash)
        # ring
        rr = 10 + 46 * ease_out(t)
        ring = np.clip(1 - np.abs(np.hypot((x - cx), (y - cy) * 1.6) - rr) / 2.2, 0, 1)
        cv.add(cv.glow(ring, 1.6), AMBER, 1.3 * (1 - t) ** 1.5)
        cv.add(ring, GOLD_HI, 0.8 * (1 - t) ** 1.5)
        # upward diagonal cut flash
        if t < 0.45:
            u = t / 0.45
            d = np.abs((x - cx) * 0.8 + (y - cy) * 0.6)
            along = (x - cx) * 0.6 - (y - cy) * 0.8
            cut = np.clip(1 - d / (2.4 * (1 - u) + 0.4), 0, 1) * np.clip(1 - np.abs(along) / (60 * (0.5 + u)), 0, 1)
            cv.add(cv.glow(cut, 0.8), GOLD_HI, 1 - u)
        for ang, speed, size in sparks:  # thrown upward, slowing, falling a little
            th = math.radians(ang)
            d = speed * ease_out(t) * 0.55
            px, py = cx + math.cos(th) * d, cy + math.sin(th) * d + 26 * t * t
            cv.add(cv.glow(disc(x, y, px, py, size), 0.7), GOLD_HI, 1.3 * (1 - t) ** 1.2)
        frames.append(cv.image())
    return strip(frames), W, H


# ── S2 Battle Spirit ─────────────────────────────────────────────────────────────────────────────────────────────
# user 2026-12-05: no ring under the feet — the first version's rising particles, the character at their centre.
# Canvases 180 × 220, centre (90, 120) = the body centre (≈ 40 atlas px above the feet).
AW, AH, ACX, ACY = 180, 220, 90, 120
ARX, ARY = 30, 50  # extent of the particles around a 78 px body


def s2_burst(n=20):
    """Activation: a warm flare from the body, a light shaft, a star on the raised sword tip, motes thrown out."""
    frames = []
    rnd0 = random.Random(23)
    motes = [(rnd0.uniform(0, 2 * math.pi), rnd0.uniform(0, 0.3), rnd0.uniform(1.0, 1.7)) for _ in range(24)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(AW, AH)
        x, y = cv.grid()
        k = 0.7 + 0.6 * ease_out(t)  # warm flare centred on the body, no outline
        haze = np.clip(1 - np.hypot((x - ACX) / (34 * k), (y - ACY) / (58 * k)), 0, 1) ** 1.2
        cv.add(cv.glow(haze, 7), AMBER, 0.55 * (1 - t) ** 1.2)
        # light shaft through the body
        top = ACY + ARY - 210 * ease_out(min(1, t * 1.6))
        wpil = 13 * (1 - t) ** 0.8 + 1
        pil = (np.clip(1 - np.abs(x - ACX) / wpil, 0, 1) ** 1.5 * (y > top) * (y < ACY + ARY)
               * np.clip((y - top) / 50, 0, 1)).astype(np.float32)
        cv.add(cv.glow(pil, 4), AMBER, 0.8 * (1 - t) ** 1.4)
        cv.add(cv.glow(pil * (np.abs(x - ACX) < wpil * 0.3), 1.5), GOLD_HI, 0.5 * (1 - t) ** 2)
        st = max(0, 1 - abs(t - 0.12) / 0.3)  # raised sword tip: +13 / −107 px from the feet
        if st > 0:
            star(cv, x, y, ACX + 13, ACY + 40 - 107, 28, st, stretch=1.3)
        for ang, delay, size in motes:  # burst outward and upward
            u = (t - delay) / (1 - delay)
            if 0 < u < 1:
                rr = 1 + 0.9 * ease_out(u)
                px = ACX + math.cos(ang) * ARX * rr
                py = ACY + math.sin(ang) * ARY * rr - 30 * u
                fade = math.sin(math.pi * u)
                cv.add(cv.glow(disc(x, y, px, py, size * 1.6), 1.0), AMBER, 0.9 * fade)
                cv.add(disc(x, y, px, py, size * 0.8), GOLD_HI, 1.2 * fade)
        frames.append(cv.image())
    return strip(frames), AW, AH


def s2_aura(n=24):
    """Seamless loop while the buff lasts (user 2026-12-05: the particles of the first version, character at the centre):
    no outline, no ring under the feet — amber flame tongues and gold motes rise around the body, placed in mirrored
    pairs so the character sits in the middle, over a faint warm haze centred on the body. Everything moves on whole
    periods of the loop."""
    frames = []
    rnd0 = random.Random(31)
    tongues = []
    for k in range(5):  # mirrored pairs
        ox, ph, h = rnd0.uniform(10, 30), (k + rnd0.uniform(0, 0.5)) / 5, rnd0.uniform(60, 95)
        tongues += [(ox, ph, h), (-ox, (ph + 0.5) % 1, h)]
    motes = []
    for k in range(8):
        ox, ph, h, size, speed = rnd0.uniform(6, 36), rnd0.random(), rnd0.uniform(70, 115), rnd0.uniform(1.0, 1.7), rnd0.choice([1, 2])
        motes += [(ox, ph, h, size, speed), (-ox, (ph + 0.37) % 1, h, size, speed)]
    feet = ACY + 40  # canvas centre = body centre, the feet 40 px below it
    for i in range(n):
        p = i / n
        cv = Canvas(AW, AH)
        x, y = cv.grid()
        breathe = 0.5 + 0.5 * math.cos(2 * math.pi * p)
        haze = np.clip(1 - np.hypot((x - ACX) / 34, (y - ACY) / 58), 0, 1) ** 1.2
        cv.add(cv.glow(haze, 6), AMBER, 0.18 + 0.08 * breathe)
        for ox, ph, h in tongues:  # soft rising tongues from the feet past the head
            u = (p + ph) % 1
            fy = feet - 6 - h * u
            tongue = np.clip(1 - np.hypot((x - ACX - ox * (1 - 0.25 * u)) / 5.5, (y - fy) / 18), 0, 1)
            cv.add(cv.glow(tongue, 2.5), AMBER, 0.75 * math.sin(math.pi * u))
            cv.add(cv.glow(tongue ** 3, 1.2), GOLD_HI, 0.5 * math.sin(math.pi * u))
        for ox, ph, h, size, speed in motes:
            u = (p * speed + ph) % 1
            px = ACX + ox + 3 * math.sin(2 * math.pi * (u * 2 + ph))
            py = feet - 4 - h * u
            fade = math.sin(math.pi * u)
            cv.add(cv.glow(disc(x, y, px, py, size * 1.6), 1.0), AMBER, 0.9 * fade)
            cv.add(disc(x, y, px, py, size * 0.8), GOLD_HI, 1.2 * fade)
        frames.append(cv.image())
    return strip(frames), AW, AH


# ── Ult Golden Omnislash ─────────────────────────────────────────────────────────────────────────────────────────
# user 2026-12-05: the Ultimate VFX in game (until now only in the preview video). Same palette, normal blending.
def ring_mask(x, y, cx, cy, r, width, flat=1.0):
    return np.clip(1 - np.abs(np.hypot(x - cx, (y - cy) / flat) - r) / width, 0, 1)


def ult_charge(n=22):
    """Charge (CHARGE_START → the first strike, ≈ 0.7 s): a gold rune circle on the ground under the feet, two
    counter-rotating rune rings, a light pillar rising through the body and motes spiralling inward. 220 × 260, the
    feet at (110, 200)."""
    W, H, FX_, FY = 240, 270, 120, 210
    frames = []
    rnd0 = random.Random(41)
    motes = [(rnd0.uniform(0, 2 * math.pi), rnd0.uniform(0, 0.55), rnd0.uniform(1.0, 1.8), rnd0.uniform(60, 95)) for _ in range(28)]
    flat = 0.32
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        grow = ease_out(min(1, t * 2.2))
        fade = 1 if t < 0.85 else (1 - t) / 0.15
        r = 70 * grow + 4
        # ground circle: outer ring + inner ring + rotating ticks between them
        outer = ring_mask(x, y, FX_, FY, r, 1.6, flat)
        inner = ring_mask(x, y, FX_, FY, r * 0.72, 1.2, flat)
        ang = np.arctan2((y - FY) / flat, x - FX_)
        rr = np.hypot(x - FX_, (y - FY) / flat)
        ticks = (np.cos(ang * 16 + t * 9) > 0.82) * np.clip(1 - np.abs(rr - r * 0.86) / 4, 0, 1)
        ticks2 = (np.cos(ang * 9 - t * 7) > 0.9) * np.clip(1 - np.abs(rr - r * 0.58) / 3, 0, 1)
        runes = np.maximum(np.maximum(outer, inner), np.maximum(ticks, ticks2)).astype(np.float32)
        floor = np.clip(1 - rr / max(r, 1), 0, 1).astype(np.float32)
        cv.add(cv.glow(floor, 4), AMBER, 0.4 * fade * grow)
        cv.add(cv.glow(runes, 4), DEEP, 1.0 * fade)
        cv.add(cv.glow(runes, 1.6), AMBER, 1.6 * fade)
        cv.add(cv.glow(runes, 0.5), GOLD_HI, 1.4 * fade)
        # pillar through the body, growing upward
        top = FY - 210 * ease_out(min(1, max(0, t - 0.1) * 1.6))
        wpil = 15 * (0.6 + 0.4 * math.sin(math.pi * min(1, t * 1.3)))
        pil = (np.clip(1 - np.abs(x - FX_) / wpil, 0, 1) ** 1.6 * (y > top) * (y < FY)
               * np.clip((y - top) / 60, 0, 1) * np.clip((FY - y) / 20, 0, 1)).astype(np.float32)
        cv.add(cv.glow(pil, 6), DEEP, 0.45 * fade)
        cv.add(cv.glow(pil, 3), AMBER, 0.8 * fade)
        cv.add(cv.glow(pil * (np.abs(x - FX_) < wpil * 0.3), 1.4), GOLD_HI, 0.8 * fade)
        # motes spiralling inward and upward
        for a0, delay, size, rad in motes:
            u = (t - delay) / 0.45
            if 0 < u < 1:
                a = a0 + 3.2 * u
                d = rad * (1 - ease_out(u))
                px = FX_ + math.cos(a) * d
                py = FY - 40 + math.sin(a) * d * 0.55 - 40 * u
                f = math.sin(math.pi * u) * fade
                cv.add(cv.glow(disc(x, y, px, py, size * 1.6), 1.0), AMBER, 0.9 * f)
                cv.add(disc(x, y, px, py, size * 0.8), GOLD_HI, 1.2 * f)
        frames.append(cv.image())
    return strip(frames), W, H


def ult_peak(n=12):
    """CHARGE_PEAK: a bright flash on the body + a gold shockwave ring + rays. 240 × 240, centre = body centre."""
    W = H = 240
    C = 120
    frames = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        flash = max(0, 1 - t * 2.2)
        if flash > 0:
            star(cv, x, y, C, C, 70 * (0.6 + 0.6 * ease_out(min(1, t * 3))), flash, stretch=1.4)
            cv.add(cv.glow(disc(x, y, C, C, 26), 10), AMBER, 0.9 * flash)
            cv.add(cv.glow(disc(x, y, C, C, 9), 4), WHITE, 1.1 * flash)
        rr = 14 + 96 * ease_out(t)
        ring = ring_mask(x, y, C, C, rr, 2.6, 0.55)
        a = (1 - t) ** 1.4
        cv.add(cv.glow(ring, 5), DEEP, 0.9 * a)
        cv.add(cv.glow(ring, 2.5), AMBER, 1.4 * a)
        cv.add(ring, GOLD_HI, 1.0 * a)
        frames.append(cv.image())
    return strip(frames), W, H


def ult_hit(n=12, seed=51, big=1.0):
    """One strike landing: a gold star flash, a crossing cut, a ring and sparks. 180 × 180 (centre)."""
    W = H = int(180 * big)
    C = W / 2
    frames = []
    rnd0 = random.Random(seed)
    sparks = [(rnd0.uniform(0, 360), rnd0.uniform(50, 120) * big, rnd0.uniform(0.9, 1.7)) for _ in range(int(20 * big))]
    cut_ang = rnd0.uniform(25, 55)
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        flash = max(0, 1 - t * 2.0)
        if flash > 0:
            cv.add(cv.glow(disc(x, y, C, C, 22 * big), 9 * big), DEEP, 0.9 * flash)
            star(cv, x, y, C, C, 48 * big * (0.7 + 0.5 * ease_out(min(1, t * 3))), min(1, flash * 1.4), stretch=1.2)
            cv.add(cv.glow(disc(x, y, C, C, 12 * big * (0.6 + t)), 5 * big), AMBER, 1.1 * flash)
            cv.add(cv.glow(disc(x, y, C, C, 5 * big), 2.5 * big), WHITE, 1.2 * flash)
        if t < 0.5:  # the cut: a thin bright line through the target, fading
            u = t / 0.5
            th = math.radians(cut_ang)
            d = np.abs((x - C) * math.sin(th) - (y - C) * math.cos(th))
            along = (x - C) * math.cos(th) + (y - C) * math.sin(th)
            cut = np.clip(1 - d / (2.6 * (1 - u) + 0.4), 0, 1) * np.clip(1 - np.abs(along) / (75 * big * (0.6 + 0.6 * u)), 0, 1)
            cv.add(cv.glow(cut, 4.0), DEEP, 0.9 * (1 - u))
            cv.add(cv.glow(cut, 2.0), AMBER, 1.2 * (1 - u))
            cv.add(cv.glow(cut, 0.6), GOLD_HI, 1.2 * (1 - u))
        rr = 8 + 50 * big * ease_out(t)
        ring = ring_mask(x, y, C, C, rr, 2.4, 0.6)
        cv.add(cv.glow(ring, 3), DEEP, 0.9 * (1 - t) ** 1.5)
        cv.add(cv.glow(ring, 1.6), AMBER, 1.4 * (1 - t) ** 1.5)
        cv.add(ring, GOLD_HI, 0.7 * (1 - t) ** 1.5)
        for ang, speed, size in sparks:
            th = math.radians(ang)
            d = speed * ease_out(t) * 0.6
            px, py = C + math.cos(th) * d, C + math.sin(th) * d + 20 * t * t
            cv.add(cv.glow(disc(x, y, px, py, size), 0.7), GOLD_HI, 1.3 * (1 - t) ** 1.2)
        frames.append(cv.image())
    return strip(frames), W, H


def ult_final(n=20):
    """Strike 5 (the rising-slash finisher): a bigger hit + a light column bursting upward from the target."""
    img, w, h = ult_hit(n, seed=61, big=1.45)
    frames = [img.crop((k * w, 0, (k + 1) * w, h)) for k in range(n)]
    W, H = w, int(h * 1.6)  # extra room above for the column
    off = H - h
    out = []
    for i, f in enumerate(frames):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        C, CY = W / 2, off + h / 2
        top = CY - 300 * ease_out(min(1, t * 2.5))
        wc = 18 * (1 - t) ** 0.7 + 1
        col = (np.clip(1 - np.abs(x - C) / wc, 0, 1) ** 1.5 * (y > top) * (y < CY + 20)
               * np.clip((y - top) / 60, 0, 1)).astype(np.float32)
        cv.add(cv.glow(col, 8), DEEP, 0.6 * (1 - t) ** 1.3)
        cv.add(cv.glow(col, 4), AMBER, 1.0 * (1 - t) ** 1.3)
        cv.add(cv.glow(col * (np.abs(x - C) < wc * 0.3), 1.5), GOLD_HI, 0.7 * (1 - t) ** 1.8)
        bg = cv.image()
        bg.alpha_composite(f, (0, off))
        out.append(bg)
    return strip(out), W, H


def ult_flare(n=10):
    """On Aren at each strike: a short gold flare around the body (the golden form, simple). 160 × 200, centre (80, 110)."""
    W, H, C, CY = 160, 200, 80, 110
    frames = []
    rnd0 = random.Random(71)
    motes = [(rnd0.uniform(-30, 30), rnd0.uniform(0, 1), rnd0.uniform(1.0, 1.6)) for _ in range(12)]
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        k = 0.85 + 0.3 * ease_out(t)
        haze = np.clip(1 - np.hypot((x - C) / (30 * k), (y - CY) / (52 * k)), 0, 1) ** 1.3
        a = math.sin(math.pi * min(1, t * 1.2 + 0.15))
        cv.add(cv.glow(haze, 6), DEEP, 0.45 * a)
        cv.add(cv.glow(haze, 4), AMBER, 0.75 * a)
        cv.add(cv.glow(haze ** 3, 3), GOLD_HI, 0.5 * a)
        for ox, ph, size in motes:
            u = min(1, t + ph * 0.3)
            px, py = C + ox, CY + 40 - 90 * u
            f = math.sin(math.pi * u) * (1 - t)
            cv.add(cv.glow(disc(x, y, px, py, size * 1.6), 1.0), AMBER, 0.9 * f)
            cv.add(disc(x, y, px, py, size * 0.8), GOLD_HI, 1.2 * f)
        frames.append(cv.image())
    return strip(frames), W, H


def ult_return(n=14):
    """Back home: a gold arrival ring on the ground + a short vertical slit of light. 180 × 220, the feet at (90, 170)."""
    W, H, C, FY = 180, 220, 90, 170
    frames = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        a = (1 - t) ** 1.3
        ring = ring_mask(x, y, C, FY, 10 + 46 * ease_out(t), 1.8, 0.32)
        cv.add(cv.glow(ring, 4), DEEP, 0.9 * a)
        cv.add(cv.glow(ring, 2), AMBER, 1.4 * a)
        cv.add(ring, GOLD_HI, 0.8 * a)
        hgt = 120 * (1 - ease_out(t))
        wid = 7 * (1 - t) + 0.5
        slit = (np.clip(1 - np.abs(x - C) / wid, 0, 1) * (y > FY - hgt) * (y < FY)).astype(np.float32)
        cv.add(cv.glow(slit, 2), AMBER, 0.8 * a)
        cv.add(slit, GOLD_HI, 0.9 * a)
        frames.append(cv.image())
    return strip(frames), W, H


def ult_vanish(n=12):
    """Golden Omnislash blink-out (user 2026-12-05, from the preview): a tall vertical slit of light where Aren leaves,
    a soft afterimage disc rising off the spot and gold motes scattering up. 160 × 240, the feet at (80, 200)."""
    W, H, C, FY = 160, 240, 80, 200
    rng = np.random.default_rng(73)
    motes = [(rng.normal(0, 14), rng.uniform(-90, -10), rng.normal(0, 18), -rng.uniform(60, 150), rng.uniform(1.2, 2.4))
             for _ in range(22)]
    frames = []
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(W, H)
        x, y = cv.grid()
        a = (1 - t) ** 1.2
        hgt = 150 * (0.55 + 0.45 * ease_out(min(1, t * 3)))
        wid = 9 * (1 - t) ** 0.8 + 0.6
        top = FY - hgt
        fall = np.clip((y - top) / max(hgt, 1), 0, 1) * (y < FY + 2)
        slit = (np.clip(1 - np.abs(x - C) / wid, 0, 1) * fall ** 0.6).astype(np.float32)
        cv.add(cv.glow(slit, 6), DEEP, 0.9 * a)
        cv.add(cv.glow(slit, 3), AMBER, 1.3 * a)
        cv.add(slit, GOLD_HI, 1.1 * a)
        cy = FY - 45 - 70 * ease_out(t)
        cv.add(cv.glow(disc(x, y, C, cy, 16 * (1 - 0.5 * t)), 8), GOLD, 0.7 * a)
        ring = ring_mask(x, y, C, FY, 8 + 30 * ease_out(t), 1.6, 0.3)
        cv.add(cv.glow(ring, 2), AMBER, 1.1 * a)
        cv.add(ring, GOLD_HI, 0.6 * a)
        for mx, my, vx, vy, r in motes:
            px, py = C + mx + vx * t * 0.5, FY + my + vy * t * 0.5
            m = disc(x, y, px, py, r * (1 - 0.6 * t))
            cv.add(cv.glow(m, 2), AMBER, 0.9 * a)
            cv.add(m, GOLD_HI, 1.0 * a)
        frames.append(cv.image())
    return strip(frames), W, H


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    for name, fn in [('s1-glow', s1_glow), ('s1-hit', s1_hit), ('s2-burst', s2_burst), ('s2-aura', s2_aura),
                     ('ult-charge', ult_charge), ('ult-peak', ult_peak), ('ult-hit', ult_hit), ('ult-final', ult_final),
                     ('ult-flare', ult_flare), ('ult-return', ult_return), ('ult-vanish', ult_vanish)]:
        img, w, h = fn()
        path = f'{out}/fx-aren-{name}.png'
        img.save(path)
        print(path, img.size, w, h, img.size[0] // w, 'frames')


if __name__ == '__main__':
    main()
