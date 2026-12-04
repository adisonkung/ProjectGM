"""Bai Long Ultimate — hybrid dragon preview (2026-12-04).

python3 tools/sprites/bailong_ult_vfx_hybrid.py <out dir>

The user preferred the first timing mock (round glowing body, free rotation) over bending the flat painting.
Hybrid: the mock's body (round segments following the head by arc length) on the user's orbit choreography —
every loop goes round BEHIND him and back IN FRONT (never upside down): charge ring, twirl orbits rising bottom → top
into the fire breath, coil, dive — with
the PAINTED head of A1 / A2 (mouth closed / open) and the painted tail plume of A1 riding on it.
The head is rigid, mirrors (quick cross-fade) when the flight turns left/right so the antlers stay on top.
Fire / aura / explosion are the mock placeholders.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bailong_ult_vfx_mock as M  # noqa: E402
import bailong_ult_vfx_rig as R  # noqa: E402

HEAD_L = 58.0           # neck → snout (atlas px)
NECK = (1500, 372)      # A1 px: where the head sprite joins the body
SNOUT = (1988, 334)
TAIL_JOIN = (400, 372)  # A1 px: where the tail plume joins the body
R_NECK, R_TAIL = 7.0, 2.0


def sprites():
    a1 = R.load_rgba(R.SRC / 'bl_dragon_closed.webp')
    a2 = R.align(a1, R.load_rgba(R.SRC / 'bl_dragon_open.webp'))
    k = HEAD_L * M.S / np.hypot(SNOUT[0] - NECK[0], SNOUT[1] - NECK[1])
    out = {}
    for name, img in (('closed', a1), ('open', a2)):
        x0 = NECK[0] - 30
        crop = img[:, x0:].copy()
        # feather the cut at the neck so it melts into the round body
        ramp = np.clip((np.arange(crop.shape[1]) - 0) / 60, 0, 1)[None, :, None]
        crop *= ramp
        small = cv2.resize(crop, (round(crop.shape[1] * k), round(crop.shape[0] * k)), interpolation=cv2.INTER_AREA)
        out[name] = (small, np.array([(NECK[0] - x0) * k, NECK[1] * k]), np.array([(SNOUT[0] - x0) * k, SNOUT[1] * k]))
    tail = a1[:, :TAIL_JOIN[0] + 40].copy()
    ramp = np.clip((TAIL_JOIN[0] + 40 - np.arange(tail.shape[1])) / 60, 0, 1)[None, :, None]
    tail *= ramp
    kt = k * 1.05
    small = cv2.resize(tail, (round(tail.shape[1] * kt), round(tail.shape[0] * kt)), interpolation=cv2.INTER_AREA)
    out['tail'] = (small, np.array([TAIL_JOIN[0] * kt, TAIL_JOIN[1] * kt]), np.array([20 * kt, 330 * kt]))
    return out


def place(layer, sprite, pivot, tip, at, direction, mirror, weight):
    """paste the sprite (premultiplied) with pivot → at and pivot→tip along direction; mirror keeps 'up' up"""
    img, pv, tp = sprite
    if mirror:
        img = img[:, ::-1]
        pv = np.array([img.shape[1] - pv[0], pv[1]])
        tp = np.array([img.shape[1] - tp[0], tp[1]])
    v = tp - pv
    a0 = np.arctan2(v[1], v[0])
    a = np.arctan2(direction[1], direction[0])
    rot = a - a0
    c, s = np.cos(rot), np.sin(rot)
    A = np.array([[c, -s, 0], [s, c, 0]], np.float64)
    A[:, 2] = at - A[:, :2] @ pv
    w = cv2.warpAffine(img, A, (layer.shape[1], layer.shape[0]), flags=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT, borderValue=0) * weight
    ground = int(M.FEET[1] + 4 * M.S)
    w[ground:] = 0
    layer[:] = w + layer * (1 - w[..., 3:])


def body_layers(seg, alpha, flip_w, spr, mouth, t):
    """→ back, front RGBA premultiplied layers (+ head screen pos, head dir)"""
    H, W = M.H, M.W
    lb = np.zeros((H, W, 4), np.float32)
    lf = np.zeros_like(lb)
    n = len(seg)
    if n < 2 or alpha <= 0:
        return lb, lf, None, None
    step = M.BODY_LEN / (M.SEGS - 1)
    ih = int(round(HEAD_L / step))
    # body: dense round slices (4 per segment) from the tail to the neck — reads as one smooth tube
    fine_i = np.arange(ih, n - 1 + 1e-6, 0.25)
    fine = np.stack([np.interp(fine_i, np.arange(n), seg[:, j]) for j in range(3)], 1)
    # three passes (rim → pearl → bright core) so the shading runs continuously along the tube
    for col, kr, dy in (((0.25, 0.55, 1.0), 1.0, -0.2), ((0.45, 0.78, 1.0), 1.0, 0.0), ((0.74, 0.88, 1.0), 0.6, -0.12),
                        ((0.95, 0.98, 1.0), 0.2, -0.32)):
        for i, (x, y, z) in zip(fine_i[::-1], fine[::-1]):
            if y > 4:
                continue
            u = (i - ih) / max(M.SEGS - 1 - ih, 1)
            r = (R_TAIL + (R_NECK - R_TAIL) * (1 - u) ** 0.8) * M.S * (0.92 + 0.08 * z)
            c = M.scr((x, y))
            shade = 0.8 + 0.2 * (z + 1) / 2
            L = lf if z >= 0 else lb
            cv2.circle(L, (int(c[0]), int(c[1] + r * dy)), max(1, int(r * kr)),
                       tuple(v * shade * alpha for v in col) + (alpha,), -1, cv2.LINE_AA)
    # tail plume (points backward along the last segments)
    if n >= M.SEGS - 1:
        tdir = M.scr(seg[-1]) - M.scr(seg[-4])
        L = lf if seg[-1][2] >= 0 else lb
        for mirror, w in ((False, flip_w), (True, 1 - flip_w)):
            if w > 0.01:
                place(L, spr['tail'], spr['tail'][1], spr['tail'][2], M.scr(seg[-2]), tdir, mirror, w * alpha)
    # painted head (neck at segment ih, snout toward segment 0)
    if n > ih:
        neck = M.scr(seg[ih])
        hd = M.scr(seg[0]) - neck
        if np.hypot(*hd) < 1e-3:
            hd = np.array([1.0, 0])
        L = lf if seg[0][2] >= 0 else lb
        for mirror, w in ((False, flip_w), (True, 1 - flip_w)):
            if w < 0.01:
                continue
            for name, wm in (('closed', 1 - mouth), ('open', mouth)):
                if wm > 0.01:
                    sp = spr[name]
                    place(L, sp, sp[1], sp[2], neck, hd, mirror, w * wm * alpha)
        return lb, lf, neck + hd / np.hypot(*hd) * HEAD_L * M.S, hd / np.hypot(*hd)
    return lb, lf, None, None


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/reviews/bailong-ult-vfx-hybrid')
    out.mkdir(parents=True, exist_ok=True)
    spr = sprites()
    H, W = M.H, M.W
    bg = Image.open(M.BG).convert('RGB')
    sc = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * sc), round(bg.height * sc)), Image.Resampling.LANCZOS)
    bg = np.array(bg.crop(((bg.width - W) // 2, bg.height - H, (bg.width - W) // 2 + W, bg.height)), np.float32) / 255
    bg = bg[..., ::-1] * 0.4
    font = ImageFont.truetype(str(M.FONT), 26)
    small = ImageFont.truetype(str(M.FONT), 18)
    dragon = M.Dragon()
    face, sign, prev = 1.0, 1.0, None
    vid = cv2.VideoWriter(str(out / 'raw.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), M.FPS, (W, H))
    snaps = {0.55: None, 1.12: None, 1.30: None, 1.45: None, 1.72: None, 1.86: None, 2.50: None, 2.80: None,
             2.92: None, 3.05: None}
    for k in range(int(M.TEND * M.FPS)):
        t = k / M.FPS
        p, z = R.scaled_head(t)          # charge ring → twirl orbits bottom → top → breath → coil → dive
        if t >= 0.08:
            dragon.push(p, float(z))
        seg = dragon.body()
        if t > M.HIT[2] + 0.02 and len(seg):
            seg = seg[seg[:, 1] < -2]
        if len(seg) >= 3:
            vx = seg[0][0] - seg[2][0]
            if abs(vx) > 1.5:
                sign = 1.0 if vx > 0 else -1.0
        face += (sign - face) * min(1, (1 / M.FPS) / 0.045)
        flip_w = float(np.clip((face + 1) / 2, 0, 1))
        mouth = M.ss(1.70, 1.77, t) * (1 - M.ss(2.08, 2.20, t)) + M.ss(2.66, 2.74, t)
        alpha = M.ss(0.08, 0.30, t) * (1 - M.ss(3.05, 3.30, t))
        lb, lf, snout, hdir = body_layers(seg, alpha, flip_w, spr, mouth, t)
        glow_b = np.zeros((H, W, 3), np.float32)
        glow_f = np.zeros_like(glow_b)
        fire = np.zeros_like(glow_b)
        M.aura(glow_b, t)
        if 1.76 <= t < 2.12 and snout is not None:
            M.draw_fire(fire, (snout - M.FEET) / M.S + np.array([2, 2]), t)
        M.draw_explosion(glow_f, None, t)
        frame = bg.copy()
        frame += cv2.GaussianBlur(glow_b, (0, 0), 14)[..., ::-1] * 0.9
        frame += cv2.GaussianBlur(lb[..., :3], (0, 0), 10)[..., ::-1] * np.array([1.0, 0.85, 0.4]) * 0.9
        frame = frame * (1 - lb[..., 3:]) + lb[..., 2::-1]
        f = M.frame_at(t)
        cell = M._atlas[M.ROW * M.CH:(M.ROW + 1) * M.CH, f * M.CW:(f + 1) * M.CW].astype(np.float32) / 255
        cell = cv2.resize(cell, (int(M.CW * M.S), int(M.CH * M.S)), interpolation=cv2.INTER_LINEAR)
        x0 = int(M.FEET[0] - M.RX * M.S)
        y0 = int(M.FEET[1] - M.RY * M.S)
        ys0, ye = max(0, y0), min(H, y0 + cell.shape[0])
        xs0, xe = max(0, x0), min(W, x0 + cell.shape[1])
        cc = cell[ys0 - y0:ye - y0, xs0 - x0:xe - x0]
        a = cc[..., 3:]
        frame[ys0:ye, xs0:xe] = frame[ys0:ye, xs0:xe] * (1 - a) + cc[..., 2::-1] * a
        frame += cv2.GaussianBlur(lf[..., :3], (0, 0), 10)[..., ::-1] * np.array([1.0, 0.85, 0.4]) * 0.9
        frame = frame * (1 - lf[..., 3:]) + lf[..., 2::-1]
        frame += cv2.GaussianBlur(glow_f, (0, 0), 10)[..., ::-1] * 0.95 + glow_f[..., ::-1] * 0.35
        frame += cv2.GaussianBlur(fire, (0, 0), 6)[..., ::-1] * 1.1 + fire[..., ::-1] * 0.4
        frame += cv2.GaussianBlur(glow_b, (0, 0), 30)[..., ::-1] * 0.25
        shake = 0
        for i, hh in enumerate(M.HIT):
            if 0 <= t - hh < 0.18:
                shake = (3, 4, 10)[i] * (1 - (t - hh) / 0.18) * np.sin((t - hh) * 120)
        frame = np.clip(frame, 0, 1)
        im = Image.fromarray((frame[..., ::-1] * 255).astype(np.uint8))
        if shake:
            im = im.transform(im.size, Image.Transform.AFFINE, (1, 0, 0, 0, 1, shake))
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, W, 54), fill=(10, 10, 16))
        dr.text((18, 12), M.label(t), font=font, fill=(240, 230, 200))
        dr.text((W - 330, 16), f't {t:0.3f} s   frame {f:02d}', font=small, fill=(200, 200, 210))
        dr.text((18, H - 58), 'ลำตัวแบบตัวอย่างแรก + หัว/หางจากภาพ A1/A2 · ไฟ/ออร่า/ระเบิด ยังเป็นภาพชั่วคราว', font=small,
                fill=(255, 200, 120))
        arr = np.array(im)
        vid.write(arr[..., ::-1])
        for s_ in snaps:
            if snaps[s_] is None and t >= s_:
                snaps[s_] = arr
    vid.release()
    tiles = [Image.fromarray(v).resize((W // 2, H // 2)) for v in snaps.values()]
    sheet = Image.new('RGB', (W, (H // 2) * ((len(tiles) + 1) // 2)), (8, 8, 12))
    for i, tl in enumerate(tiles):
        sheet.paste(tl, ((i % 2) * (W // 2), (i // 2) * (H // 2)))
    sheet.save(out / 'contact.png')
    print(out)


if __name__ == '__main__':
    main()
