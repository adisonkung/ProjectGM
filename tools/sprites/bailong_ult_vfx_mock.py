"""Bai Long Ultimate VFX choreography mock (2026-12-04) — a TIMING ANIMATIC, not final art.

python3 tools/sprites/bailong_ult_vfx_mock.py <out dir>

Draws a procedural stand-in dragon over the real in-game ult row (public/sprites/hero-bailong.png, row 7) on the
actual step timing from sprites.ts, so the user can review the six VFX sets before generating painted art:
  1 Charge aura      CHARGE_START 0.08 → 0.77   dragon spirals up around him
  2 Figure-8         twirl 0.97 → 1.60          one horizontal ∞ loop, front crossing / back crossing
  3 Move back        1.60 → 1.77                dragon settles behind him, head facing forward
  4 Fire breath      thrust, hit 2 at 1.81      breath from behind him along the thrust
  5 Ascent coil      leap 2.27 → 2.63           helix up following the leap
  6 Dive + explosion 2.63 → hit 3 at 2.855      dives into the slam point, ground explosion
The body follows the head by ARC LENGTH (snake motion), so it stays extended while the head hovers.
Outputs: mock.mp4 (60 FPS), contact.png (one frame per set).
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ATLAS = ROOT / 'public/sprites/hero-bailong.png'
BG = ROOT / 'public/backgrounds/forest-1.webp'
FONT = ROOT / 'public/fonts/noto-sans-thai/noto-sans-thai-600.woff'
CW, CH, RX, RY, ROW = 240, 230, 120, 215, 7
STEPS = [80, 70, 70, 70, 380, 50, 50, 50, 50, 50, 50] + [40] * 20 + [40, 90, 60, 70, 90, 60, 90] + \
        [45] * 6 + [90] + [45] * 5 + [120, 70] + [60] * 7
FPS, S = 60, 2.5
W, H = 1280, 720
FEET = np.array([470.0, 640.0])
HIT = [1.13, 1.37, 1.81, 2.03, 2.855]   # twirl ×2 · fire breath ×2 · slam (user 2026-12-05: 5 hits)
TEND = 3.75
SLAM = np.array([88.0, -2.0])

START = np.cumsum([0] + STEPS)  # seconds ×1000


def frame_at(t):
    ms = t * 1000
    return int(min(len(STEPS) - 1, np.searchsorted(START, ms, side='right') - 1))


def ss(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


# character centre track (atlas px from the feet) for the leap — measured from the baked frames
_atlas = np.array(Image.open(ATLAS).convert('RGBA'))
_CENTRE = []
for i in range(len(STEPS)):
    m = _atlas[ROW * CH:(ROW + 1) * CH, i * CW:(i + 1) * CW, 3] > 60
    ys, xs = np.nonzero(m)
    _CENTRE.append((xs.mean() - RX, ys.mean() - RY))


def centre(t):
    return np.array(_CENTRE[frame_at(t)])


def raw_head(t):
    """head position (x, y atlas px from the feet, y up = negative) + depth z (−1 behind … +1 in front)"""
    if t < 0.77:                                              # 1 charge spiral (2.25 turns rising)
        u = ss(0.08, 0.77, t) if t > 0.08 else 0
        th = u * 2.25 * 2 * np.pi - np.pi / 2
        return np.array([34 * np.cos(th), -8 - 62 * u + 10 * np.sin(th)]), np.sin(th)
    if t < 0.97:                                              # rise to the ∞ start (right lobe tip)
        u = ss(0.77, 0.97, t)
        a = np.array([34 * np.cos(2.25 * 2 * np.pi - np.pi / 2), -70 + 10 * np.sin(2.25 * 2 * np.pi - np.pi / 2)])
        return a + (np.array([78, -48]) - a) * u, 0.3
    if t < 1.60:                                              # 2 figure-8 (lemniscate, one loop)
        ph = (t - 0.97) / 0.63 * 2 * np.pi
        d = 1 + np.sin(ph) ** 2
        return np.array([8 + 70 * np.cos(ph) / d, -48 + 58 * np.sin(ph) * np.cos(ph) / d]), np.sin(ph)
    if t < 1.77:                                              # 3 move behind, head forward
        u = ss(1.60, 1.77, t)
        a = np.array([78, -48])
        b = np.array([-34, -104])
        mid = np.array([-60, -70])
        p = (1 - u) ** 2 * a + 2 * (1 - u) * u * mid + u * u * b
        return p, -1
    if t < 2.27:                                              # 4 breath (rear up, lunge on hit 2)
        k = ss(1.77, 1.84, t) - 0.6 * ss(1.95, 2.25, t)
        return np.array([-34 + 14 * k, -104 + 6 * k]), -1
    if t < 2.63:                                              # 5 ascent coil around the leaping body
        c = centre(t)
        u = ss(2.27, 2.63, t)
        th = u * 1.5 * 2 * np.pi + np.pi
        return np.array([c[0] + 38 * np.cos(th), c[1] - 40 - 30 * u + 10 * np.sin(th)]), np.sin(th)
    if t < 2.71:                                              # 6a crest above the apex
        u = ss(2.63, 2.71, t)
        a = np.array([centre(2.62)[0] + 38 * np.cos(4 * np.pi), centre(2.62)[1] - 70])
        return a + (np.array([20, -240]) - a) * u, 1
    if t < 2.855:                                             # 6b dive (ease-in) into the slam point
        u = ((t - 2.71) / (2.855 - 2.71)) ** 2
        return np.array([20, -240]) + (SLAM - np.array([20, -240])) * u, 1
    u = (t - 2.855)                                           # keeps going into the ground (clipped)
    return SLAM + np.array([60, 900]) * u, 1


def head(t):
    """raw path with short cross-fades at the phase seams"""
    for seam in (0.77, 0.97, 1.60, 1.77, 2.27, 2.63, 2.71):
        if seam <= t < seam + 0.05:
            p0, z0 = raw_head(seam - 1e-4)
            p1, z1 = raw_head(t)
            u = ss(seam, seam + 0.05, t)
            return p0 + (p1 - p0) * u, z0 + (z1 - z0) * u
    return raw_head(t)


BODY_LEN, SEGS = 170.0, 34


class Dragon:
    def __init__(self):
        self.hist = []   # [(x, y, z)]

    def push(self, p, z):
        if not self.hist or np.hypot(*(p - np.array(self.hist[-1][:2]))) > 0.6:
            self.hist.append((p[0], p[1], z))

    def body(self):
        """segment points by arc length back from the head (index 0 = head)"""
        pts = np.array(self.hist[::-1])
        if len(pts) < 2:
            return pts
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))])
        want = np.linspace(0, BODY_LEN, SEGS)
        want = want[want <= d[-1]]
        return np.stack([np.interp(want, d, pts[:, i]) for i in range(3)], 1)


def scr(p):
    return FEET + np.array(p[:2]) * S


def draw_dragon(img, glow, seg, alpha, front, t):
    """img/glow float RGB; draw segments of one depth side (front = z ≥ 0)"""
    if len(seg) < 2 or alpha <= 0:
        return
    n = len(seg)
    for i in range(n - 1, -1, -1):
        x, y, z = seg[i]
        if (z >= 0) != front:
            continue
        if y > 4:   # under the ground
            continue
        u = i / max(SEGS - 1, 1)
        r = (9.5 * (1 - u) ** 0.8 + 1.6) * S * (0.92 + 0.08 * z)
        c = tuple(int(v) for v in scr((x, y)))
        shade = 0.72 + 0.28 * (z + 1) / 2
        cv2.circle(glow, c, int(r * 1.7), (0.10 * alpha, 0.35 * alpha, 0.55 * alpha), -1, cv2.LINE_AA)
        cv2.circle(img, c, int(r), (0.62 * shade, 0.88 * shade, 1.0 * shade), -1, cv2.LINE_AA)
        cv2.circle(img, (c[0], c[1] - int(r * 0.35)), int(r * 0.55), (0.95 * shade, 0.98 * shade, 1.0 * shade), -1,
                   cv2.LINE_AA)
        if i % 3 == 1 and i < n - 2:   # dorsal fin
            fin = scr((x, y - 1.15 * r / S))
            cv2.circle(img, tuple(int(v) for v in fin), max(2, int(r * 0.32)), (0.35, 0.7, 0.95), -1, cv2.LINE_AA)
    x, y, z = seg[0]
    if (z >= 0) == front and y <= 4:
        dirv = np.array(seg[0][:2]) - np.array(seg[min(2, n - 1)][:2])
        if np.hypot(*dirv) < 1e-3:
            dirv = np.array([1.0, 0])
        dirv /= np.hypot(*dirv)
        nrm = np.array([-dirv[1], dirv[0]])
        if nrm[1] > 0:
            nrm = -nrm
        h = np.array([x, y])
        snout = scr(h + dirv * 13)
        cv2.ellipse(img, tuple(int(v) for v in scr(h + dirv * 4)), (int(13 * S), int(8 * S)),
                    float(np.degrees(np.arctan2(dirv[1], dirv[0]))), 0, 360, (0.8, 0.94, 1.0), -1, cv2.LINE_AA)
        cv2.circle(img, tuple(int(v) for v in snout), int(4 * S), (0.85, 0.96, 1.0), -1, cv2.LINE_AA)
        for sgn in (1, -0.4):   # horns
            a = scr(h - dirv * 3 + nrm * 6)
            b = scr(h - dirv * (17 + 4 * sgn) + nrm * (14 + 6 * sgn))
            cv2.line(img, tuple(int(v) for v in a), tuple(int(v) for v in b), (0.95, 0.85, 0.55), max(2, int(1.6 * S)),
                     cv2.LINE_AA)
        eye = scr(h + dirv * 6 + nrm * 3)
        cv2.circle(img, tuple(int(v) for v in eye), max(2, int(1.6 * S)), (0.15, 0.55, 1.0), -1, cv2.LINE_AA)
        for k in (-1, 1):   # whiskers
            a = scr(h + dirv * 14)
            b = scr(h + dirv * 8 + nrm * 10 * k - dirv * 12 + np.array([0, 4 * np.sin(t * 14 + k)]))
            cv2.line(img, tuple(int(v) for v in a), tuple(int(v) for v in b), (0.75, 0.92, 1.0), max(1, int(S)),
                     cv2.LINE_AA)
        cv2.circle(glow, tuple(int(v) for v in scr(h)), int(16 * S), (0.1 * alpha, 0.3 * alpha, 0.5 * alpha), -1,
                   cv2.LINE_AA)


RNG = np.random.default_rng(7)
FIRE = RNG.random((260, 4))   # spawn time, angle jitter, speed, size
EXPL = RNG.random((140, 4))


def draw_fire(glow, mouth, t):
    """breath cone along the thrust: dense particles, white-gold core, blue fringe"""
    for sp, aj, spd, sz in FIRE:
        t0 = 1.76 + sp * 0.34
        age = t - t0
        if age < 0 or age > 0.30:
            continue
        ang = np.radians(16 + (aj - 0.5) * 26 * (0.4 + age / 0.3))
        dist = (70 + 230 * spd) * age / 0.30 * (1 + 0.6 * ss(1.79, 1.83, t0))
        p = mouth + np.array([np.cos(ang), np.sin(ang)]) * dist
        f = 1 - age / 0.30
        r = (5 + 13 * sz) * (0.6 + age / 0.3) * S
        c = tuple(int(v) for v in scr(p))
        cv2.circle(glow, c, int(r * 1.8), (0.9 * f, 0.35 * f, 0.05 * f), -1, cv2.LINE_AA)
        cv2.circle(glow, c, int(r), (1.0 * f, 0.85 * f, 0.45 * f), -1, cv2.LINE_AA)


def draw_explosion(glow, img, t):
    age = t - HIT[-1]
    if age < 0:
        return
    p = scr(SLAM)
    c = tuple(int(v) for v in p)
    if age < 0.10:   # flash
        f = 1 - age / 0.10
        cv2.circle(glow, c, int(70 * S * (0.4 + age * 6)), (0.7 * f, 0.85 * f, 1.0 * f), -1, cv2.LINE_AA)
    for k, (d0, spd, wid) in enumerate([(0, 1.0, 5), (0.06, 0.75, 3), (0.13, 0.55, 2)]):   # ground rings
        a = age - d0
        if 0 < a < 0.55:
            f = 1 - a / 0.55
            rx = int((20 + 260 * spd * (a / 0.55) ** 0.6) * S)
            cv2.ellipse(glow, c, (rx, int(rx * 0.22)), 0, 0, 360, (0.35 * f, 0.8 * f, 1.0 * f), int(wid * S),
                        cv2.LINE_AA)
    if age < 0.45:   # light pillar
        f = 1 - age / 0.45
        w = int((22 + 30 * age) * S)
        top = int(p[1] - 260 * S * min(1, age / 0.08))
        cv2.rectangle(glow, (c[0] - w // 2, top), (c[0] + w // 2, c[1]), (0.4 * f, 0.85 * f, 1.0 * f), -1)
    for sp, ang, spd, sz in EXPL:   # debris / sparks
        a = age - sp * 0.05
        if a < 0 or a > 0.6:
            continue
        th = np.radians(-180 * ang)
        v = (120 + 260 * spd) * S
        q = p + np.array([np.cos(th) * v * a, np.sin(th) * v * a + 520 * S * a * a])
        if q[1] > p[1] + 8:
            continue
        f = 1 - a / 0.6
        cv2.circle(glow, tuple(int(x) for x in q), max(1, int((1.5 + 3 * sz) * S)), (0.6 * f, 0.9 * f, 1.0 * f), -1,
                   cv2.LINE_AA)


def aura(glow, t):
    """set 1: base aura under him while charging"""
    f = ss(0.08, 0.30, t) * (1 - ss(0.70, 0.90, t))
    if f <= 0:
        return
    c = tuple(int(v) for v in FEET)
    pulse = 1 + 0.06 * np.sin(t * 22)
    cv2.ellipse(glow, c, (int(52 * S * pulse), int(12 * S * pulse)), 0, 0, 360, (0.2 * f, 0.6 * f, 1.0 * f),
                int(3 * S), cv2.LINE_AA)
    cv2.ellipse(glow, (c[0], c[1] - int(36 * S)), (int(30 * S), int(52 * S)), 0, 0, 360,
                (0.08 * f, 0.3 * f, 0.6 * f), -1, cv2.LINE_AA)


PHASES = [(0.08, 0.77, '1 Charge aura · ออร่ามังกร'), (0.77, 0.97, '(ยกทวน)'),
          (0.97, 1.60, '2 Figure-8 · มังกรหมุนเลข 8'), (1.60, 1.77, '3 Move back · มังกรไปข้างหลัง'),
          (1.77, 2.27, '4 Fire breath · พ่นไฟตอนแทง'), (2.27, 2.63, '5 Ascent coil · ม้วนขึ้นฟ้า'),
          (2.63, 3.75, '6 Dive + explosion · พุ่งลงระเบิด')]


def label(t):
    for a, b, s in PHASES:
        if a <= t < b:
            return s
    return 'idle'


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/reviews/bailong-ult-vfx-mock')
    out.mkdir(parents=True, exist_ok=True)
    bg = Image.open(BG).convert('RGB')
    sc = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * sc), round(bg.height * sc)), Image.Resampling.LANCZOS)
    bg = np.array(bg.crop(((bg.width - W) // 2, bg.height - H, (bg.width - W) // 2 + W, bg.height)), np.float32) / 255
    bg = bg[..., ::-1] * 0.4
    font = ImageFont.truetype(str(FONT), 26)
    small = ImageFont.truetype(str(FONT), 18)
    dragon = Dragon()
    vid = cv2.VideoWriter(str(out / 'mock_raw.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), FPS, (W, H))
    snaps = {0.55: None, 1.30: None, 1.72: None, 1.84: None, 2.50: None, 2.80: None, 2.90: None}
    n = int(TEND * FPS)
    for k in range(n):
        t = k / FPS
        p, z = head(t)
        if t >= 0.08:
            dragon.push(p, float(z))
        seg = dragon.body()
        alpha = ss(0.08, 0.30, t) * (1 - ss(3.05, 3.30, t))
        if t > HIT[-1] + 0.02:   # dissolves into the blast
            seg = seg[seg[:, 1] < -2] if len(seg) else seg
        img_b = np.zeros((H, W, 3), np.float32)
        glow_b = np.zeros_like(img_b)
        img_f = np.zeros_like(img_b)
        glow_f = np.zeros_like(img_b)
        fire = np.zeros_like(img_b)
        aura(glow_b, t)
        draw_dragon(img_b, glow_b, seg, alpha, False, t)
        draw_dragon(img_f, glow_f, seg, alpha, True, t)
        if 1.76 <= t < 2.12 and len(seg):
            dirv = np.array([1.0, 0.27])
            draw_fire(fire, np.array(seg[0][:2]) + dirv * 14, t)
        draw_explosion(glow_f, img_f, t)
        frame = bg.copy()
        # back layer
        frame += cv2.GaussianBlur(glow_b, (0, 0), 14)[..., ::-1] * 0.9
        mb = (img_b.max(2, keepdims=True) > 0).astype(np.float32) * alpha
        frame = frame * (1 - mb) + img_b[..., ::-1] * mb
        # character (2.5× nearest-neighbour off the real atlas cell)
        f = frame_at(t)
        cell = _atlas[ROW * CH:(ROW + 1) * CH, f * CW:(f + 1) * CW].astype(np.float32) / 255
        cell = cv2.resize(cell, (int(CW * S), int(CH * S)), interpolation=cv2.INTER_LINEAR)
        x0 = int(FEET[0] - RX * S)
        y0 = int(FEET[1] - RY * S)
        ys0, ye = max(0, y0), min(H, y0 + cell.shape[0])
        xs0, xe = max(0, x0), min(W, x0 + cell.shape[1])
        cc = cell[ys0 - y0:ye - y0, xs0 - x0:xe - x0]
        a = cc[..., 3:]
        frame[ys0:ye, xs0:xe] = frame[ys0:ye, xs0:xe] * (1 - a) + cc[..., 2::-1] * a
        # front layer
        mf = (img_f.max(2, keepdims=True) > 0).astype(np.float32) * alpha
        frame = frame * (1 - mf) + img_f[..., ::-1] * mf
        frame += cv2.GaussianBlur(glow_f, (0, 0), 10)[..., ::-1] * 0.95 + glow_f[..., ::-1] * 0.35
        frame += cv2.GaussianBlur(glow_b, (0, 0), 30)[..., ::-1] * 0.25
        frame += cv2.GaussianBlur(fire, (0, 0), 6)[..., ::-1] * 1.1 + fire[..., ::-1] * 0.4
        # ground line + camera shake on hits
        shake = 0
        for i, h in enumerate(HIT):
            if 0 <= t - h < 0.18:
                shake = (2, 3, 4, 5, 10)[i] * (1 - (t - h) / 0.18) * np.sin((t - h) * 120)
        frame = np.clip(frame, 0, 1)
        im = Image.fromarray((frame[..., ::-1] * 255).astype(np.uint8))
        if shake:
            im = im.transform(im.size, Image.Transform.AFFINE, (1, 0, 0, 0, 1, shake))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 54), fill=(10, 10, 16))
        d.text((18, 12), label(t), font=font, fill=(240, 230, 200))
        d.text((W - 330, 16), f't {t:0.3f} s   frame {f:02d}', font=small, fill=(200, 200, 210))
        bar_y = H - 26
        d.rectangle((40, bar_y, W - 40, bar_y + 8), fill=(40, 40, 52))
        for a0, b0, _ in PHASES:
            d.rectangle((40 + (W - 80) * a0 / TEND, bar_y, 40 + (W - 80) * b0 / TEND, bar_y + 8),
                        outline=(90, 90, 110))
        for h in HIT:
            x = 40 + (W - 80) * h / TEND
            d.rectangle((x - 2, bar_y - 6, x + 2, bar_y + 14), fill=(255, 120, 90))
        x = 40 + (W - 80) * t / TEND
        d.rectangle((x - 1, bar_y - 10, x + 1, bar_y + 18), fill=(255, 255, 255))
        d.text((18, H - 58), 'MOCK · มังกรวาดด้วยโค้ดเพื่อดูจังหวะเท่านั้น ไม่ใช่ภาพจริง', font=small,
               fill=(255, 200, 120))
        arr = np.array(im)
        vid.write(arr[..., ::-1])
        for s in snaps:
            if snaps[s] is None and t >= s:
                snaps[s] = arr
    vid.release()
    tiles = [Image.fromarray(v).resize((W // 2, H // 2)) for v in snaps.values()]
    sheet = Image.new('RGB', (W, (H // 2) * ((len(tiles) + 1) // 2)), (8, 8, 12))
    for i, tl in enumerate(tiles):
        sheet.paste(tl, ((i % 2) * (W // 2), (i // 2) * (H // 2)))
    sheet.save(out / 'contact.png')
    print(out)


if __name__ == '__main__':
    main()
