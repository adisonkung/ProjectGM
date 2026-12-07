"""Bai Long Ultimate — rigged dragon preview (2026-12-04).

python3 tools/sprites/bailong_ult_vfx_rig.py <out dir>

The dragon is ONE straight side-view painting (A1 mouth closed / A2 mouth open, docs/art/BAILONG_ULT_VFX_SPEC.md)
bent along the flight path of the timing mock (bailong_ult_vfx_mock.py) with a triangle mesh:
  * body columns follow the path by arc length (snake motion), the head is rigid from the neck to the snout
  * when the flight turns left/right the dragon cross-fades to its mirrored strip, so the antlers stay on top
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
# proportions (atlas px) — A1 is very slender, so the body is thickened and shortened, the head kept in proportion
BODY_T = 17.0               # body core thickness
BODY_L = 185.0              # tail tip → neck along the path
HEAD_SCALE = 0.47           # uniform scale of the head (source px → screen px)
NECK_X = 1500               # A1 column where the head (mane, antlers) begins
CORE_PX = 75.0              # A1 body core thickness (rows 330–405)
NECK_TAPER = 0.22           # last share of the body that tapers from BODY_T to the head's neck
PATH_SCALE = 1.4            # bigger charge spiral / figure-8 / coil so the longer dragon is not wrapped tight
COLS = 84
LEN_ATLAS = U_HEAD = None   # set by build_strips()


def load_rgba(p):
    a = np.array(Image.open(p).convert('RGBA')).astype(np.float32) / 255
    return np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])   # premultiplied


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 0.16)
    return xs.min(), ys.min(), xs.max(), ys.max()


def align(a1, a2):
    """A2 scaled / moved onto A1 (same alpha bbox)"""
    x0, y0, x1, y1 = bbox(a1)
    b0, c0, b1, c1 = bbox(a2)
    k = (x1 - x0) / (b1 - b0)
    a2 = cv2.resize(a2, (round(a2.shape[1] * k), round(a2.shape[0] * k)), interpolation=cv2.INTER_AREA)
    b0, c0, b1, c1 = bbox(a2)
    canvas = np.zeros_like(a1)
    dx, dy = x0 - b0, y0 - c0
    h = min(a2.shape[0] - max(0, -dy), canvas.shape[0] - max(0, dy))
    w = min(a2.shape[1] - max(0, -dx), canvas.shape[1] - max(0, dx))
    canvas[max(0, dy):max(0, dy) + h, max(0, dx):max(0, dx) + w] = a2[max(0, -dy):max(0, -dy) + h, max(0, -dx):max(0, -dx) + w]
    return canvas


def reshape(img, yc):
    """A1-space image → strip: head uniform HEAD_SCALE, body compressed to BODY_L and thickened to BODY_T
    (tapering into the neck). Returns (strip, centre row)."""
    x0, y0, x1, y1 = bbox(img)
    hs = HEAD_SCALE
    vb = BODY_T * M.S / CORE_PX
    small = cv2.resize(img, (round(img.shape[1] * hs), round(img.shape[0] * hs)), interpolation=cv2.INTER_AREA)
    sx0, sxn, sx1 = x0 * hs, NECK_X * hs, x1 * hs
    ycs = yc * hs
    wb = round(BODY_L * M.S)
    wh = round(sx1 - sxn)
    W = wb + wh
    vmax = vb / hs
    top = max(ycs - y0 * hs, 1) * vmax
    bot = max(y1 * hs - ycs, 1) * vmax
    Hh = int(np.ceil(top + bot)) + 2
    yco = top + 1
    j = np.arange(W, dtype=np.float32)
    u_body = np.clip(j / wb, 0, 1)
    srcx = np.where(j < wb, sx0 + u_body * (sxn - sx0), sxn + (j - wb))
    taper = np.clip((u_body - (1 - NECK_TAPER)) / NECK_TAPER, 0, 1)
    taper = taper * taper * (3 - 2 * taper)
    v = np.where(j < wb, vmax + (1 - vmax) * taper, 1.0)
    yo = np.arange(Hh, dtype=np.float32)[:, None]
    mx = np.repeat(srcx[None, :], Hh, 0).astype(np.float32)
    my = (ycs + (yo - yco) / v[None, :]).astype(np.float32)
    return cv2.remap(small, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), yco, wb / W


def build_strips():
    """→ (closed strip, open strip, centre row); sets LEN_ATLAS / U_HEAD"""
    global LEN_ATLAS, U_HEAD
    a1 = load_rgba(SRC / 'bl_dragon_closed.webp')
    a2 = align(a1, load_rgba(SRC / 'bl_dragon_open.webp'))
    x = np.arange(a1.shape[1])
    m = np.clip((x - (NECK_X + 120)) / 60, 0, 1)[None, :, None]     # open jaw only, body always A1
    a2 = a1 * (1 - m) + a2 * m
    yc = 368.0
    s1, yco, U_HEAD = reshape(a1, yc)
    s2, _, _ = reshape(a2, yc)
    LEN_ATLAS = s1.shape[1] / M.S
    return s1, s2, yco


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


def _smooth(a, sigma):
    if len(a) < 3:
        return a
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)])
    return np.stack([np.convolve(pad[:, i], k, 'valid') for i in range(a.shape[1])], 1)


def dragon_mesh(path, strip_h, yc, roll, mouth_t):
    """→ per column (dst top, dst bottom, z, ground y) or None. Body follows the path (smoothed), the head is rigid
    on the chord neck → snout, tangents come from the final centre line so the neck bends smoothly."""
    Lpx = LEN_ATLAS
    u = np.linspace(0, 1, COLS)
    d = (1 - u) * Lpx
    P, avail = path.sample(d)
    if P is None:
        return None
    ok = d <= avail + 1e-6
    body = u < U_HEAD
    P[body] = _smooth(P[body], 1.6)
    pn = P[np.argmin(abs(u - U_HEAD))]
    th = np.array(P[-1][:2]) - np.array(pn[:2])
    th = th / np.hypot(*th) if np.hypot(*th) > 1e-3 else np.array([1.0, 0])
    C = P[:, :2].copy()
    for i in np.nonzero(~body)[0]:
        C[i] = pn[:2] + th * (u[i] - U_HEAD) * Lpx
    T = np.gradient(C, axis=0)
    T = _smooth(T, 1.2)
    T /= np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-6)[:, None]
    zs = np.where(body, P[:, 2], P[-1, 2])
    # tight bends (a flat ellipse seen edge-on) would fold the ribbon over itself: thin it where the bend radius
    # is smaller than the half thickness, like a tube foreshortening
    ds = Lpx / (COLS - 1)
    curv = np.hypot(*np.gradient(T, axis=0).T) / ds
    hw = max(yc, strip_h - yc) / M.S * 0.8
    thin = np.clip(1 / np.maximum(curv * hw * 1.15, 1e-6), 0.35, 1.0)
    # not emerged yet (path shorter than the body): squeeze to the path start, so the tail tapers in, no hard cut
    thin = np.where(ok, thin, 0.0)
    thin = _smooth(thin[:, None], 2.0)[:, 0]
    cols = []
    for i in range(COLS):
        nrm = np.array([T[i, 1], -T[i, 0]]) * roll * thin[i]   # strip "up" = left of travel, flipped by roll
        cs = M.scr(C[i])
        cols.append((cs + nrm * yc, cs - nrm * (strip_h - yc), zs[i], C[i, 1]))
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


RISE = '--figure8' not in sys.argv     # 2026-12-04 user: charge, then the twirl spirals the dragon bottom → top


def rise_head(t):
    """charge: slow low ring round his feet · twirl (0.97 → 1.77): helix rising from the feet to above-behind his
    shoulder, slowing to a hover with the head facing forward on the back pass (= start of the fire breath)"""
    turns_end = 3.0
    if t < 0.97:
        u = M.ss(0.08, 0.97, t) if t > 0.08 else 0
        rem = 1.75 + 1.25 * (1 - u)
        cx, yc, r = 0.0, -26.0, 64.0
    else:
        u = np.clip((t - 0.97) / 0.80, 0, 1)
        rem = 1.75 * (1 - u) ** 1.35
        e = u * u * (3 - 2 * u)
        cx, yc, r = -34.0 * e, -26.0 - 70.0 * e, 64.0 - 18.0 * e
    th = -np.pi / 2 + 2 * np.pi * (turns_end - rem)
    return np.array([cx + r * np.cos(th), yc + 22 * np.sin(th)]), float(np.sin(th))


if RISE:
    M.PHASES[:4] = [(0.08, 0.97, '1 Charge aura · ออร่ามังกรวนรอบเท้า'),
                    (0.97, 1.77, '2 Twirl · มังกรหมุนจากล่างขึ้นบน'), (1.77, 1.771, ''), (1.771, 1.772, '')]
    M.PHASES[4] = (1.77, 2.27, '3 Fire breath · หยุดพ่นไฟ')
    M.PHASES[5] = (2.27, 2.63, '4 Ascent coil · ม้วนขึ้นฟ้า')
    M.PHASES[6] = (2.63, 3.75, '5 Dive + explosion · พุ่งลงระเบิด')


def scaled_head(t):
    if RISE:
        if t < 1.77:
            return rise_head(t)
        p, z = M.raw_head(t)
        if t < 1.80:                       # tiny seam blend into the breath hover
            p0, z0 = rise_head(1.7699)
            k = M.ss(1.77, 1.80, t)
            p, z = p0 + (p - p0) * k, z0 + (z - z0) * k
        w = M.ss(2.20, 2.32, t) * (1 - M.ss(2.58, 2.70, t))
        if 2.27 <= t < 2.32 or 2.63 <= t < 2.76:
            p, z = M.head(t)
        piv = M.centre(t) + np.array([0, -10])
        return piv + (p - piv) * (1 + (PATH_SCALE - 1) * w), z
    return figure8_head(t)


def figure8_head(t):
    """mock path, its loops widened by PATH_SCALE around the body (charge, figure-8, coil); the move-back /
    breath / dive keep their positions — the scale blends in and out so the path stays continuous"""
    p, z = M.head(t)
    w = (1 - M.ss(1.50, 1.70, t)) + M.ss(2.20, 2.32, t) * (1 - M.ss(2.58, 2.70, t))
    piv = M.centre(t) + np.array([0, -10])
    return piv + (p - piv) * (1 + (PATH_SCALE - 1) * w), z


def trail(path, glow_b, glow_f, alpha):
    """soft light trail along the path past the tail"""
    d = np.linspace(LEN_ATLAS * 0.92, LEN_ATLAS + 90, 24)
    P, avail = path.sample(d)
    if P is None:
        return
    for i, (x, y, z) in enumerate(P):
        if d[i] > avail or y > 3:
            continue
        f = (1 - i / len(d)) * alpha * 0.35
        g = glow_f if z >= 0 else glow_b
        cv2.circle(g, tuple(int(v) for v in M.scr((x, y))), int((6 - 4 * i / len(d)) * M.S),
                   (0.25 * f, 0.7 * f, 1.0 * f), -1, cv2.LINE_AA)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = Path(args[0] if args else 'docs/reviews/bailong-ult-vfx-rig')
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
    snaps = {0.55: None, 1.05: None, 1.30: None, 1.55: None, 1.86: None, 2.40: None, 2.50: None, 2.60: None, 2.80: None, 2.92: None}
    for k in range(int(M.TEND * M.FPS)):
        t = k / M.FPS
        p, z = scaled_head(t)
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
        if (1.60 if not RISE else 1.74) <= t < 2.71:
            last_sign = 1.0                       # behind him / coiling up: no roll flips
        roll += (last_sign - roll) * min(1, (1 / M.FPS) / 0.03)
        mouth = M.ss(1.72, 1.79, t) * (1 - M.ss(2.08, 2.20, t)) + M.ss(2.66, 2.74, t)
        strip = s1 * (1 - mouth) + s2 * mouth
        alpha = M.ss(0.08, 0.30, t) * (1 - M.ss(3.05, 3.30, t))
        # turn-over = quick cross-fade between the upright and the mirrored dragon (no squash through a thin line)
        b = float(np.clip((roll + 1) / 2, 0, 1))
        lb = np.zeros((H, W, 4), np.float32)
        lf = np.zeros_like(lb)
        cols = None
        for sign, wgt in ((1.0, b), (-1.0, 1 - b)):
            if wgt < 0.01:
                continue
            c = dragon_mesh(path, strip.shape[0], yc, sign, mouth)
            if c:
                render_dragon(lb, lf, strip, c, alpha * wgt)
                if wgt >= 0.5:
                    cols = c
        glow_b = np.zeros((H, W, 3), np.float32)
        glow_f = np.zeros_like(glow_b)
        fire = np.zeros_like(glow_b)
        M.aura(glow_b, t)
        trail(path, glow_b, glow_f, alpha)
        if 1.76 <= t < 2.12 and cols and cols[-1] is not None:
            top, bot = cols[-1][0], cols[-1][1]
            sn = (top + bot) / 2
            M.draw_fire(fire, (sn - M.FEET) / M.S + np.array([4, 2]), t)
        M.draw_explosion(glow_f, None, t)
        frame = bg[..., ::-1].copy()   # BGR
        # back dragon + its glow
        gb = cv2.GaussianBlur(lb[..., :3], (0, 0), 12)
        frame += (cv2.GaussianBlur(glow_b, (0, 0), 14)[..., ::-1] * 0.9) + gb[..., ::-1] * np.array([1.0, 0.9, 0.5]) * 0.85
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
        gf = cv2.GaussianBlur(lf[..., :3], (0, 0), 12)
        frame += gf[..., ::-1] * np.array([1.0, 0.9, 0.5]) * 0.85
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
