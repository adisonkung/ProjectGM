"""Bai Long Ultimate — rigged dragon preview (2026-12-04).

python3 tools/sprites/bailong_ult_vfx_rig.py <out dir>

The dragon is ONE straight side-view painting (A1 mouth closed / A2 mouth open, docs/art/BAILONG_ULT_VFX_SPEC.md)
bent along the flight path of the timing mock (bailong_ult_vfx_mock.py) with a triangle mesh:
  * body columns follow the path by arc length (snake motion), the head is rigid from the neck to the snout
  * the strip rolls over (vertical squash through 0) when the flight turns left/right, so the antlers stay on top
  * front / back of Bai Long per column from the path depth
  * the open-mouth head cross-fades in for the fire breath and the dive
Fire / aura / explosion are still the procedural placeholders of the mock.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bailong_ult_vfx_mock as M  # noqa: E402

SRC = M.ROOT / 'assets/heroes/BaiLong/v4/vfx'
LEN_ATLAS = 230.0           # dragon length along the path (atlas px)
THICK = 1.6                # extra thickness (A1 is very slender)
U_HEAD = 0.74               # strip u where the rigid head (neck → snout) starts
COLS = 72


def load_rgba(p):
    a = np.array(Image.open(p).convert('RGBA')).astype(np.float32) / 255
    return np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])   # premultiplied


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 0.16)
    return xs.min(), ys.min(), xs.max(), ys.max()


def build_strips():
    """A1 / A2 aligned (same bbox), cropped, scaled to screen px → (closed, open, height, centre row)"""
    a1 = load_rgba(SRC / 'bl_dragon_closed.webp')
    a2 = load_rgba(SRC / 'bl_dragon_open.webp')
    x0, y0, x1, y1 = bbox(a1)
    b0, c0, b1, c1 = bbox(a2)
    k = (x1 - x0) / (b1 - b0)
    a2 = cv2.resize(a2, (round(a2.shape[1] * k), round(a2.shape[0] * k)), interpolation=cv2.INTER_AREA)
    b0, c0, b1, c1 = bbox(a2)
    canvas = np.zeros_like(a1)
    dx, dy = x0 - b0, y0 - c0
    h = min(a2.shape[0], canvas.shape[0] - max(0, dy))
    w = min(a2.shape[1], canvas.shape[1] - max(0, dx))
    canvas[max(0, dy):max(0, dy) + h, max(0, dx):max(0, dx) + w] = a2[max(0, -dy):max(0, -dy) + h, max(0, -dx):max(0, -dx) + w]
    a2 = canvas
    # body centre line of A1 (opaque core), used as the strip's spine
    core = a1[..., 3] > 0.85
    cols = [np.median(np.nonzero(core[:, x])[0]) if core[:, x].any() else np.nan for x in range(a1.shape[1])]
    yc = np.nanmedian(np.array(cols)[int(x0 + 0.15 * (x1 - x0)):int(x0 + 0.7 * (x1 - x0))])
    a1, a2 = a1[y0:y1 + 1, x0:x1 + 1], a2[y0:y1 + 1, x0:x1 + 1]
    # head mask: open head only from U_HEAD − 0.03 on (feathered), body always from A1
    u = np.linspace(0, 1, a1.shape[1])
    m = np.clip((u - (U_HEAD - 0.05)) / 0.04, 0, 1)[None, :, None]
    a2 = a1 * (1 - m) + a2 * m
    Lpx = LEN_ATLAS * M.S
    ks = Lpx / a1.shape[1]
    size = (round(Lpx), round(a1.shape[0] * ks * THICK))
    s1 = cv2.resize(a1, size, interpolation=cv2.INTER_AREA)
    s2 = cv2.resize(a2, size, interpolation=cv2.INTER_AREA)
    return s1, s2, (yc - y0) * ks * THICK


class Path_:
    def __init__(self):
        self.pts = []

    def push(self, p, z):
        if not self.pts or np.hypot(p[0] - self.pts[-1][0], p[1] - self.pts[-1][1]) > 0.25:
            self.pts.append((p[0], p[1], z))

    def sample(self, d):
        """points at arc distances d (atlas px) back from the head; None where the path is not that long yet"""
        P = np.array(self.pts[::-1])
        if len(P) < 2:
            return None, 0
        ad = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
        out = np.stack([np.interp(d, ad, P[:, i]) for i in range(3)], 1)
        return out, ad[-1]


def warp(layer, strip, src_quads, dst_quads):
    """inverse-mapped triangle mesh: strip (premultiplied) → layer (premultiplied, over)"""
    if not dst_quads:
        return
    allp = np.array([p for q in dst_quads for p in q])
    X0, Y0 = np.floor(allp.min(0)).astype(int) - 2
    X1, Y1 = np.ceil(allp.max(0)).astype(int) + 2
    X0, Y0 = max(X0, 0), max(Y0, 0)
    X1, Y1 = min(X1, layer.shape[1]), min(Y1, layer.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    mx = np.full((Y1 - Y0, X1 - X0), -1, np.float32)
    my = np.full_like(mx, -1)
    gy, gx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    for sq, dq in zip(src_quads, dst_quads):
        for tri in ((0, 1, 2), (0, 2, 3)):
            s = np.float32([sq[i] for i in tri])
            d = np.float32([dq[i] for i in tri])
            e1, e2 = d[1] - d[0], d[2] - d[0]
            if abs(e1[0] * e2[1] - e1[1] * e2[0]) < 0.5:
                continue
            A = cv2.getAffineTransform(d, s)
            msk = np.zeros(mx.shape, np.uint8)
            cv2.fillConvexPoly(msk, np.round((d - [X0, Y0]) * 4).astype(np.int32), 1, cv2.LINE_8, 2)
            sel = msk > 0
            mx[sel] = A[0, 0] * gx[sel] + A[0, 1] * gy[sel] + A[0, 2]
            my[sel] = A[1, 0] * gx[sel] + A[1, 1] * gy[sel] + A[1, 2]
    out = cv2.remap(strip, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    reg = layer[Y0:Y1, X0:X1]
    reg[:] = out + reg * (1 - out[..., 3:])


def dragon_mesh(path, strip_h, yc, roll, mouth_t):
    """→ per column (dst top, dst bottom, z) or None"""
    Lpx = LEN_ATLAS
    u = np.linspace(0, 1, COLS)
    d = (1 - u) * Lpx
    P, avail = path.sample(d)
    if P is None:
        return None
    dn = (1 - U_HEAD) * Lpx
    pn = P[np.argmin(abs(u - U_HEAD))]
    ph = P[-1]
    th = np.array(ph[:2]) - np.array(pn[:2])
    if np.hypot(*th) < 1e-3:
        th = np.array([1.0, 0])
    th = th / np.hypot(*th)
    cols = []
    for i in range(COLS):
        if d[i] > avail + 1e-6:
            cols.append(None)
            continue
        if u[i] >= U_HEAD:   # rigid head
            c = np.array(pn[:2]) + th * (u[i] - U_HEAD) * Lpx
            t = th
            z = ph[2]
        else:
            c = P[i, :2]
            j0, j1 = max(i - 1, 0), min(i + 1, COLS - 1)
            t = P[j1, :2] - P[j0, :2]
            n_ = np.hypot(*t)
            t = t / n_ if n_ > 1e-4 else th
            z = P[i, 2]
        nrm = np.array([t[1], -t[0]]) * roll          # strip "up" = left of travel, flipped by roll
        cs = M.scr(c)
        top = cs + nrm * yc
        bot = cs - nrm * (strip_h - yc)
        cols.append((top, bot, z, c[1]))
    return cols


def render_dragon(layer_b, layer_f, strip, cols, alpha):
    w = strip.shape[1]
    sq_b, dq_b, sq_f, dq_f = [], [], [], []
    for i in range(COLS - 1):
        a, b = cols[i], cols[i + 1]
        if a is None or b is None:
            continue
        if a[3] > 3 and b[3] > 3:   # under the ground
            continue
        x0, x1 = w * i / (COLS - 1), w * (i + 1) / (COLS - 1)
        h = strip.shape[0]
        sq = [(x0, 0), (x1, 0), (x1, h), (x0, h)]
        dq = [tuple(a[0]), tuple(b[0]), tuple(b[1]), tuple(a[1])]
        if (a[2] + b[2]) / 2 >= 0:
            sq_f.append(sq); dq_f.append(dq)
        else:
            sq_b.append(sq); dq_b.append(dq)
    s = strip * alpha
    warp(layer_b, s, sq_b, dq_b)
    warp(layer_f, s, sq_f, dq_f)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/reviews/bailong-ult-vfx-rig')
    out.mkdir(parents=True, exist_ok=True)
    s1, s2, yc = build_strips()
    H, W = M.H, M.W
    bg = Image.open(M.BG).convert('RGB')
    sc = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * sc), round(bg.height * sc)), Image.Resampling.LANCZOS)
    bg = np.array(bg.crop(((bg.width - W) // 2, bg.height - H, (bg.width - W) // 2 + W, bg.height)), np.float32) / 255
    bg = bg * 0.4   # RGB
    font = ImageFont.truetype(str(M.FONT), 26)
    small = ImageFont.truetype(str(M.FONT), 18)
    path = Path_()
    roll, last_sign = 1.0, 1.0
    prev = None
    vid = cv2.VideoWriter(str(out / 'rig_raw.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), M.FPS, (W, H))
    snaps = {0.55: None, 1.12: None, 1.30: None, 1.72: None, 1.86: None, 2.40: None, 2.50: None, 2.60: None, 2.80: None, 2.92: None}
    for k in range(int(M.TEND * M.FPS)):
        t = k / M.FPS
        p, z = M.head(t)
        if t >= 0.08:
            path.push(p, float(z))
        # roll: antlers up whichever way it flies (hysteresis on the heading)
        if prev is not None:
            vx = p[0] - prev[0]
            if abs(vx) > 0.35:
                s = 1.0 if vx > 0 else -1.0
                if s != last_sign:
                    last_sign = s
        prev = p
        if 1.60 <= t < 2.71:
            last_sign = 1.0                       # behind him / coiling up: no roll flips
        roll += (last_sign - roll) * min(1, (1 / M.FPS) / 0.06)
        mouth = M.ss(1.72, 1.79, t) * (1 - M.ss(2.08, 2.20, t)) + M.ss(2.66, 2.74, t)
        strip = s1 * (1 - mouth) + s2 * mouth
        alpha = M.ss(0.08, 0.30, t) * (1 - M.ss(3.05, 3.30, t))
        cols = dragon_mesh(path, strip.shape[0], yc, roll, mouth)
        lb = np.zeros((H, W, 4), np.float32)
        lf = np.zeros_like(lb)
        if cols:
            render_dragon(lb, lf, strip, cols, alpha)
        glow_b = np.zeros((H, W, 3), np.float32)
        glow_f = np.zeros_like(glow_b)
        fire = np.zeros_like(glow_b)
        M.aura(glow_b, t)
        if 1.76 <= t < 2.12 and cols and cols[-1] is not None:
            top, bot = cols[-1][0], cols[-1][1]
            sn = (top + bot) / 2
            M.draw_fire(fire, (sn - M.FEET) / M.S + np.array([4, 2]), t)
        M.draw_explosion(glow_f, None, t)
        frame = bg[..., ::-1].copy()   # BGR
        # back dragon + its glow
        gb = cv2.GaussianBlur(lb[..., :3], (0, 0), 9)
        frame += (cv2.GaussianBlur(glow_b, (0, 0), 14)[..., ::-1] * 0.9) + gb[..., ::-1] * np.array([1.0, 0.9, 0.5]) * 0.55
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
        gf = cv2.GaussianBlur(lf[..., :3], (0, 0), 9)
        frame += gf[..., ::-1] * np.array([1.0, 0.9, 0.5]) * 0.55
        frame = frame * (1 - lf[..., 3:]) + lf[..., 2::-1]
        frame += cv2.GaussianBlur(glow_f, (0, 0), 10)[..., ::-1] * 0.95 + glow_f[..., ::-1] * 0.35
        frame += cv2.GaussianBlur(fire, (0, 0), 6)[..., ::-1] * 1.1 + fire[..., ::-1] * 0.4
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
        dr.text((18, H - 58), 'มังกร = ภาพ A1/A2 จริง ดัดตามทางบิน · ไฟ/ออร่า/ระเบิด ยังเป็นภาพชั่วคราว', font=small,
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
