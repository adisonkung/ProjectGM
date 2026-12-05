"""Bai Long Ultimate — the painted VFX parts B–E (docs/art/BAILONG_ULT_VFX_SPEC.md) driven by code.

Used by bailong_ult_vfx_hybrid.py. Every glow part is a black-background painting blended ADDITIVELY (black = no
light); the rocks are a transparent PNG drawn normally. Nothing here is frame-based: positions, sizes, rotation and
fades are computed per frame, so the effects stay smooth at any frame rate.

Canvases are float RGB (additive) or float RGBA premultiplied (over), screen pixels, same as the hybrid renderer.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parents[2] / 'assets/heroes/BaiLong/v4/vfx'


def _ss(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _load(name, limit=900):
    im = Image.open(SRC / name)
    rgba = im.mode == 'RGBA'
    im = im.convert('RGBA' if rgba else 'RGB')
    k = min(1.0, limit / max(im.size))
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.LANCZOS)
    a = np.array(im).astype(np.float32) / 255
    if rgba:
        a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
    return a, k


def _trim(img, thr=0.04):
    lum = img[..., 3] if img.shape[2] == 4 else img.max(2)
    ys, xs = np.nonzero(lum > thr)
    if not len(xs):
        return img
    return img[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]


def _cells(img, cols, rows):
    h, w = img.shape[0] // rows, img.shape[1] // cols
    return [_trim(img[r * h:(r + 1) * h, c * w:(c + 1) * w]) for r in range(rows) for c in range(cols)]


class Parts:
    def __init__(self):
        self.circle, _ = _load('bl_fx_circle.png', 900)
        self.aura, _ = _load('bl_fx_aura.png', 900)
        fl, _ = _load('bl_fx_flames.png', 1400)
        self.flames = _cells(fl, 4, 2)
        self.breath, kb = _load('bl_fx_breath.png', 1400)
        self.breath_tip = np.array([22, 395]) * kb          # narrow white end of the cone (source px)
        sp, _ = _load('bl_fx_sparks.png', 1400)
        self.sparks = _cells(sp, 4, 2)
        mi, _ = _load('bl_fx_mist.png', 1600)
        self.mist = _cells(mi, 4, 1)
        self.trail, kt = _load('bl_fx_trail.png', 1400)
        self.trail_tip = np.array([1905, 330]) * kt
        self.shock, _ = _load('bl_fx_shockwave.png', 900)
        self.pillar, kp = _load('bl_fx_pillar.png', 1200)
        self.pillar_base = np.array([333, 2110]) * kp
        self.flash, _ = _load('bl_fx_flash.png', 800)
        rk, _ = _load('bl_fx_rocks.png', 1400)
        self.rocks = _cells(rk, 4, 2)
        # flipbooks (user 2026-12-05): charge flame loop (alpha, behind him) + its dissipation (black bg, additive)
        meta = json.loads((SRC / 'bl_fx_charge_loop_wide.json').read_text())
        lp = np.array(Image.open(SRC / 'bl_fx_charge_loop_wide.webp').convert('RGBA')).astype(np.float32) / 255
        lp = np.dstack([lp[..., :3] * lp[..., 3:], lp[..., 3:]])
        cw, ch = lp.shape[1] / meta['columns'], lp.shape[0] / meta['rows']
        iw, ih = int(cw), int(ch)
        self.loop = [lp[round(r * ch):round(r * ch) + ih, round(c * cw):round(c * cw) + iw]
                     for r in range(meta['rows']) for c in range(meta['columns'])][:meta['frames']]
        self.loop_fps = meta['fps']
        self.loop_foot = np.array(meta['footAnchorPx']) / meta['frameWidth'] * self.loop[0].shape[1]
        en = np.array(Image.open(SRC / 'bl_fx_charge_end.webp').convert('RGB')).astype(np.float32) / 255
        ew, eh = en.shape[1] // 3, en.shape[0] // 2
        self.end = [en[r * eh:(r + 1) * eh, c * ew:(c + 1) * ew] for r in range(2) for c in range(3)]
        self.end_foot = np.array([ew * 0.5, eh * 0.92])
        self.rng = np.random.default_rng(11)
        r = self.rng
        self.fire_p = r.random((150, 5))      # breath flame puffs: spawn, angle, speed, size, which
        self.tongue_p = r.random((16, 5))     # flame tongues rising off the charge aura
        self.mote_p = r.random((40, 5))
        self.rock_p = r.random((14, 6))       # angle, speed, spin, size, which, delay
        self.mist_p = r.random((8, 4))
        self.burst_p = r.random((36, 5))

    # ── primitives ────────────────────────────────────────────────────────────────────────────────────────────
    @staticmethod
    def put(dst, img, anchor_src, at, sx, sy=None, rot=0.0, k=1.0, squash=1.0):
        """warp img so anchor_src lands on `at`; scale sx/sy, rotate rot (rad, screen); squash = extra vertical
        scale applied AFTER rotation (a top-down disc seen on the ground). additive for RGB dst, over for RGBA."""
        if k <= 0.002:
            return
        sy = sx if sy is None else sy
        c, s = np.cos(rot), np.sin(rot)
        A = np.array([[c * sx, -s * sy], [s * sx, c * sy]], np.float64)
        A = np.diag([1.0, squash]) @ A
        t = np.asarray(at, np.float64) - A @ np.asarray(anchor_src, np.float64)
        h, w = img.shape[:2]
        corners = (A @ np.array([[0, 0], [w, 0], [0, h], [w, h]], np.float64).T).T + t
        x0, y0 = np.floor(corners.min(0)).astype(int) - 1
        x1, y1 = np.ceil(corners.max(0)).astype(int) + 1
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, dst.shape[1]), min(y1, dst.shape[0])
        if X1 <= X0 or Y1 <= Y0:
            return
        M = np.hstack([A, (t - [X0, Y0])[:, None]])
        warped = cv2.warpAffine(img, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                borderValue=0)
        reg = dst[Y0:Y1, X0:X1]
        if dst.shape[2] == 4:
            warped = warped * k
            reg[:] = warped + reg * (1 - warped[..., 3:])
        else:
            reg += warped[..., :3] * k

    @staticmethod
    def flow(img, t, along, amp, waves, speed, grow, seed=0.0):
        """living flame: a displacement field of travelling sine waves (several octaves) warps the painting every
        frame. along = 'up' (vertical flame, waves rise) or 'out' (horizontal cone, waves run away from x = 0);
        grow(u) scales the amplitude along the flow (0 at the root, 1 at the tip) so the base stays anchored."""
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        if along == 'up':
            u = 1 - yy / h
            ph = yy
            cross = xx
        else:
            u = xx / w
            ph = -xx
            cross = yy
        g = grow(u)
        d1 = np.zeros_like(xx)
        for i, (kf, sp, a) in enumerate(waves):
            d1 += a * np.sin(kf * ph / max(h, w) * 2 * np.pi + speed * sp * t + seed * (i + 1) * 1.7)
        d2 = 0.35 * np.sin(cross / max(h, w) * 9 * np.pi + speed * 0.7 * t + seed)
        d1 *= amp * g
        d2 *= amp * g
        if along == 'up':
            mx, my = xx + d1, yy + d2 * 0.6
        else:
            mx, my = xx + d2 * 0.6, yy + d1
        return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def centre(self, img):
        return np.array([img.shape[1] / 2, img.shape[0] / 2])

    # ── 1 charge: dragon sigil on the ground + body aura + rising mist / sparks ──────────────────────────────
    def flip(self, frames, fps, t, loop=True):
        """flipbook frame at time t, cross-fading to the next frame so 24 fps plays smoothly at 60"""
        x = t * fps
        i = int(np.floor(x))
        u = x - i
        n = len(frames)
        if loop:
            a, b = frames[i % n], frames[(i + 1) % n]
        else:
            if i >= n - 1:
                return frames[-1]
            a, b = frames[max(i, 0)], frames[max(i, 0) + 1]
        return a * (1 - u) + b * u

    def charge(self, add_b, add_f, feet, S, t, over_b=None):
        # painted flame loop (flipbook) burning round his feet, then its dissipation flipbook
        fl = _ss(0.06, 0.26, t) * (1 - _ss(0.84, 0.92, t))
        width = 150 * S
        if fl > 0 and over_b is not None:
            img = self.flip(self.loop, self.loop_fps, t)
            self.put(over_b, img, self.loop_foot, feet + np.array([0, 4 * S]), width / img.shape[1], k=fl)
        ea = t - 0.84
        if 0 <= ea < 0.3:
            img = self.flip(self.end, 6 / 0.3, ea, loop=False)
            self.put(add_b, img, self.end_foot, feet + np.array([0, 4 * S]), width * 0.9 / img.shape[1],
                     k=1.2 * (1 - _ss(0.18, 0.3, ea)))
        f = _ss(0.06, 0.30, t) * (1 - _ss(0.86, 1.10, t))
        if f <= 0:
            return
        grow = 0.75 + 0.25 * _ss(0.06, 0.40, t)
        d = 165 * S * grow                                            # sigil diameter (screen px)
        sx = d / self.circle.shape[1]
        pulse = 1 + 0.08 * np.sin(t * 18)
        self.put(add_b, self.circle, self.centre(self.circle), feet, sx, rot=t * 1.4, k=0.95 * f * pulse, squash=0.26)
        for i, (a, b, c, dd, w) in enumerate(self.tongue_p):
            life = (t * 2.2 + a) % 1.0
            img = self.flames[int(w * 8) % 8]
            side = (b - 0.5) * 2
            pos = feet + np.array([side * 34 * S * (1 - 0.4 * life), -(14 + 70 * c) * S - life * 46 * S])
            self.put(add_b, img, self.centre(img), pos, (0.06 + 0.05 * dd) * (1 - 0.5 * life),
                     rot=-np.pi / 2 + side * 0.5 + 0.6 * np.sin(t * 6 + i), k=0.6 * f * np.sin(np.pi * life))
        # rising mist + sparks round the sigil
        for i, (a, b, c, dd) in enumerate(self.mist_p[:6]):
            life = (t * 0.9 + a) % 1.0
            img = self.mist[i % 4]
            pos = feet + np.array([(b - 0.5) * 120 * S, -life * 70 * S])
            self.put(add_b, img, self.centre(img), pos, 0.22 * (0.6 + life), k=0.5 * f * np.sin(np.pi * life))
        for i, (a, b, c, dd, w) in enumerate(self.mote_p[:18]):
            life = (t * 1.6 + a) % 1.0
            img = self.sparks[[0, 2, 6][int(w * 3)]]
            ang = b * 2 * np.pi
            pos = feet + np.array([np.cos(ang) * 70 * S * (1 - 0.3 * life), -12 * S - life * 90 * S + np.sin(ang) * 14 * S])
            self.put(add_f, img, self.centre(img), pos, 0.09 + 0.05 * c, rot=ang, k=f * np.sin(np.pi * life))

    # ── motes off the dragon body + light trail behind the tail ──────────────────────────────────────────────
    def body_motes(self, add_f, add_b, pts, alpha, t):
        """pts: [(screen xy, z)] along the body"""
        if alpha <= 0 or len(pts) < 4:
            return
        for i in range(2, len(pts), 2):
            p, z = pts[i]
            ph = t * 3.0 + i * 0.73
            life = ph % 1.0
            off = np.array([np.sin(i * 2.1 + t * 5), -1.0]) * (8 + 40 * life)
            img = self.sparks[0 if i % 4 == 0 else 2]
            self.put(add_f if z >= 0 else add_b, img, self.centre(img), np.asarray(p) + off, 0.07 + 0.03 * (1 - life),
                     rot=t * 3 + i, k=alpha * (1 - life) * 0.9)

    def tail_trail(self, add, tail, forward, speed, alpha):
        """light streak behind the tail tip, its bright end on the tail, length by speed"""
        if alpha <= 0 or speed < 1:
            return
        n = np.hypot(*forward)
        if n < 1e-3:
            return
        L = np.clip(speed * 4, 30, 240)
        sx = L / self.trail.shape[1]
        self.put(add, self.trail, self.trail_tip, tail, sx, sx * 1.4, rot=np.arctan2(forward[1], forward[0]),
                 k=alpha * min(1.0, speed / 25) * 0.55)

    # ── hit flashes ──────────────────────────────────────────────────────────────────────────────────────────
    def flash_at(self, add, pos, age, size, k=1.0):
        if 0 <= age < 0.16:
            u = age / 0.16
            sx = size * (0.6 + 0.6 * u) / self.flash.shape[1]
            self.put(add, self.flash, self.centre(self.flash), pos, sx, rot=0.3 * u, k=k * (1 - u) ** 1.5)

    # ── 4 fire breath: painted cone from the mouth + flame puffs + embers ────────────────────────────────────
    def breath_fx(self, add, mouth, direction, S, t, t0=1.76, t1=2.14):
        if not (t0 <= t < t1 + 0.25) or mouth is None:
            return
        ang = np.arctan2(direction[1], direction[0])
        grow = _ss(t0, t0 + 0.07, t)
        fade = 1 - _ss(t1 - 0.06, t1 + 0.04, t)
        L = 235 * S * grow * (1 + 0.05 * np.sin(t * 43) + 0.03 * np.sin(t * 71))
        sx = max(L, 1) / (self.breath.shape[1] - self.breath_tip[0])
        sy = sx * (1.05 + 0.1 * np.sin(t * 37))
        # living cone: waves run from the mouth outward, two counter-phased layers (one flipped) interleave
        waves = ((1.5, 1.0, 1.0), (3.5, 1.5, 0.6), (8.0, 2.4, 0.3))
        grow_a = lambda u: u ** 1.3  # noqa: E731
        hb = self.breath.shape[0]
        c1 = self.flow(self.breath, t, 'out', 0.11 * hb, waves, 26.0, grow_a, 0.0)
        c2 = self.flow(self.breath[::-1], t + 0.21, 'out', 0.13 * hb, waves, 31.0, grow_a, 2.1)
        tip2 = np.array([self.breath_tip[0], hb - self.breath_tip[1]])
        mix = 0.5 + 0.5 * np.sin(t * 19)
        flick = 0.88 + 0.12 * np.sin(t * 57) * np.sin(t * 23)
        rot = ang + 0.04 * np.sin(t * 29)
        self.put(add, c1, self.breath_tip, mouth, sx, sy, rot=rot, k=0.85 * fade * flick * (0.6 + 0.4 * mix))
        self.put(add, c2, tip2, mouth, sx * 1.06, sy * 0.92, rot=rot - 0.03, k=0.6 * fade * flick * (1 - 0.4 * mix))
        dv = np.array([np.cos(ang), np.sin(ang)])
        nv = np.array([-dv[1], dv[0]])
        for sp, aj, spd, sz, w in self.fire_p:
            ts = t0 + sp * (t1 - t0)
            age = t - ts
            if age < 0 or age > 0.26:
                continue
            u = age / 0.26
            dist = (40 + 230 * spd) * S * u ** 0.75
            curl = np.sin(u * 7 + sp * 20) * 10 * S * u
            pos = mouth + dv * dist + nv * ((aj - 0.5) * 80 * S * u + curl)
            img = self.flames[int(w * 8) % 8]
            self.put(add, img, self.centre(img), pos, (0.07 + 0.11 * sz) * (0.4 + 1.1 * u),
                     rot=ang + (aj - 0.5) * 1.2 + u * (sz - 0.5) * 3,
                     k=0.75 * fade * (1 - u) * np.sin(np.pi * min(1, u * 4)))

    # ── 6 explosion: flash, pillar, shockwave ring, rocks, mist, sparks ──────────────────────────────────────
    def explosion(self, add_b, add_f, over, ground, S, t, t_hit):
        age = t - t_hit
        if age < 0 or age > 1.0:
            return
        # shockwave disc on the ground (behind + in front halves share the same additive canvas: draw once)
        for d0, sc, kk in ((0.0, 1.0, 1.0), (0.08, 0.7, 0.7)):
            a = age - d0
            if 0 < a < 0.6:
                u = a / 0.6
                d = (60 + 520 * sc * u ** 0.55) * S
                self.put(add_f, self.shock, self.centre(self.shock), ground, d / self.shock.shape[1], k=kk * (1 - u) ** 1.3,
                         squash=0.24)
        # pillar of light
        if age < 0.7:
            # living pillar: waves race upward through two counter-phased warped layers; it shoots up, then thins
            # from the bottom while the top keeps rising, and flame tongues / motes spiral up round it
            u = age / 0.7
            hgt = 300 * S * _ss(0, 0.09, age) * (1 + 0.18 * u) * (1 + 0.04 * np.sin(t * 47))
            sy = max(hgt, 1) / self.pillar_base[1]
            sx = sy * (1.15 - 0.55 * u) * (1 + 0.06 * np.sin(t * 33))
            fade = 1 - _ss(0.3, 0.7, age)
            hp = self.pillar.shape[0]
            waves = ((1.5, 1.0, 1.0), (3.5, 1.6, 0.55), (7.5, 2.4, 0.28))
            grow = lambda v: 0.2 + v ** 1.1  # noqa: E731
            p1 = self.flow(self.pillar, t, 'up', 0.035 * hp, waves, 30.0, grow, 0.0)
            p2 = self.flow(self.pillar[:, ::-1], t + 0.13, 'up', 0.045 * hp, waves, 37.0, grow, 1.9)
            base2 = np.array([self.pillar.shape[1] - self.pillar_base[0], self.pillar_base[1]])
            mix = 0.5 + 0.5 * np.sin(t * 21)
            flick = 0.9 + 0.1 * np.sin(t * 61) * np.sin(t * 17)
            self.put(add_f, p1, self.pillar_base, ground, sx, sy, k=0.85 * fade * flick * (0.6 + 0.4 * mix))
            self.put(add_f, p2, base2, ground, sx * 0.9, sy * 1.08, k=0.6 * fade * flick * (1 - 0.4 * mix))
            for i, (a, b, c, dd, w) in enumerate(self.tongue_p):
                life = (age * 2.6 + a) % 1.0
                if age < 0.05:
                    break
                ang = b * 2 * np.pi + age * 9
                r = (14 + 22 * c) * S * (1 - 0.5 * life)
                pos = ground + np.array([np.cos(ang) * r, -life * hgt * 0.9 + np.sin(ang) * r * 0.25])
                img = self.flames[int(w * 8) % 8] if i % 2 else self.sparks[0]
                sc = (0.07 + 0.05 * dd) if i % 2 else 0.1
                self.put(add_f, img, self.centre(img), pos, sc * (1 - 0.4 * life), rot=-np.pi / 2 + np.cos(ang) * 0.6,
                         k=0.8 * fade * np.sin(np.pi * life))
        # flash
        self.flash_at(add_f, ground + np.array([0, -20 * S]), age, 260 * S, k=1.4)
        # rocks (ballistic, spinning)
        for ang, spd, spin, sz, w, dl in self.rock_p:
            a = age - dl * 0.04
            if a < 0 or a > 0.75:
                continue
            th = np.radians(-30 - 120 * ang)
            v = (110 + 220 * spd) * S
            pos = ground + np.array([np.cos(th) * v * a, np.sin(th) * v * a + 620 * S * a * a])
            if pos[1] > ground[1] + 6:
                continue
            img = self.rocks[int(w * 8) % 8]
            k = 1 - _ss(0.5, 0.75, a)
            self.put(over, img, self.centre(img), pos, 0.07 + 0.08 * sz,
                     rot=(spin - 0.5) * 18 * a, k=k)
        # mist rolling out on the ground
        for i, (a0, b, c, dd) in enumerate(self.mist_p):
            a = age - a0 * 0.08
            if a < 0:
                continue
            u = min(1, a / 0.9)
            img = self.mist[i % 4]
            side = 1 if i % 2 else -1
            pos = ground + np.array([side * (20 + 160 * u * (0.6 + b)) * S, -(6 + 30 * c * u) * S])
            self.put(add_b, img, self.centre(img), pos, (0.2 + 0.25 * u) * (0.8 + dd * 0.4), k=0.7 * (1 - u))
        # spark burst
        for ang, spd, sz, w, dl in self.burst_p:
            a = age - dl * 0.03
            if a < 0 or a > 0.55:
                continue
            th = np.radians(-10 - 160 * ang)
            v = (160 + 320 * spd) * S
            pos = ground + np.array([np.cos(th) * v * a, np.sin(th) * v * a + 380 * S * a * a])
            img = self.sparks[[0, 1, 2, 3, 5][int(w * 5)]]
            self.put(add_f, img, self.centre(img), pos, 0.06 + 0.06 * sz, rot=th, k=1 - a / 0.55)
