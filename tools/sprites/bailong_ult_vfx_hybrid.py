"""Bai Long Ultimate — White Dragon preview and continuous rig for the in-game bake.

python3 tools/sprites/bailong_ult_vfx_hybrid.py <out dir>

The painted jaws, antlers and plume ride a shaded, arc-length sampled spine.
The three rising orbits flow into a breath, a vertical loop and a ground dive.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bailong_ult_vfx_mock as M  # noqa: E402
import bailong_ult_vfx_rig as R  # noqa: E402
import bailong_ult_vfx_parts as P  # noqa: E402

M.BODY_LEN, M.SEGS = 376.0, 76

HEAD_L = 66.0           # neck → snout (atlas px)
NECK = (1690, 350)      # A1 px: where the head sprite joins the body (behind the skull, under the mane)
SNOUT = (1988, 334)
MOUTH = (1920, 362)     # A2 px: inside the open jaws (fire comes from here, not the nose)
RAISE = 0.29            # rad: head lifts while breathing fire
TAIL_JOIN = (300, 372)  # A1 px: where the tail plume joins the body
R_NECK, R_TAIL = 14.2, 5.3


def head_mask(shape):
    """soft ellipse round the skull + mane, plus the antlers; drops the neck, body and front leg"""
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    e = np.sqrt(((xx - 1810) / 250) ** 2 + ((yy - 285) / 150) ** 2)
    m = np.clip((1.0 - e) / 0.22 + 0.5, 0, 1)
    antler = (xx > 1530) & (yy < 265)
    return np.maximum(m, antler.astype(np.float32))[..., None]


def sprites():
    a1 = R.load_rgba(R.SRC / 'bl_dragon_closed.webp')
    a2 = R.align(a1, R.load_rgba(R.SRC / 'bl_dragon_open.webp'))
    k = HEAD_L * M.S / np.hypot(SNOUT[0] - NECK[0], SNOUT[1] - NECK[1])
    hm = head_mask(a1.shape)
    out = {}
    for name, img in (('closed', a1), ('open', a2)):
        x0 = 1500
        crop = (img * hm)[:, x0:]
        small = cv2.resize(crop, (round(crop.shape[1] * k), round(crop.shape[0] * k)), interpolation=cv2.INTER_AREA)
        out[name] = (small, np.array([(NECK[0] - x0) * k, NECK[1] * k]), np.array([(SNOUT[0] - x0) * k, SNOUT[1] * k]))
    tail = a1[:, :TAIL_JOIN[0] + 30].copy()
    ramp = np.clip((TAIL_JOIN[0] + 30 - np.arange(tail.shape[1])) / 70, 0, 1)[None, :, None]
    tail *= ramp
    kt = k * 1.6
    small = cv2.resize(tail, (round(tail.shape[1] * kt), round(tail.shape[0] * kt)), interpolation=cv2.INTER_AREA)
    out['tail'] = (small, np.array([TAIL_JOIN[0] * kt, TAIL_JOIN[1] * kt]), np.array([20 * kt, 330 * kt]))
    return out


def place(layer, sprite, pivot, tip, at, direction, mirror, weight, t):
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
    if t > 2.835:  # let the mane clear the low turn, clip only on contact
        w[ground:] = 0
    layer[:] = w + layer * (1 - w[..., 3:])


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def hybrid_head(t):
    """Snout and depth in atlas units. The original hit clock drives all five contacts."""
    if t < 1.77:
        u = np.clip((t - 0.97) / 0.80, 0, 1)
        g = M.ss(0.97, 1.685, t)
        # retain three orbits, blend velocities through the charge/twirl boundary
        if t < 0.97:
            v = np.clip((t - 0.08) / 0.89, 0, 1)
            turns = 1.25 * v * v * (1.62 - 0.62 * v)
        else:
            turns = 1.25 + 1.75 * (1 - (1 - u) ** 1.4) - 0.87 * u * (1 - u) ** 3
        a = -np.pi / 2 + 2 * np.pi * turns
        r = 100 - 21 * g
        return np.array([r * np.cos(a) - 40 * g, -41 - 96 * g + np.sin(a) * (28 + 5 * g)]), np.sin(a)
    if t < 2.10:
        k = M.ss(1.77, 1.86, t) - 0.55 * M.ss(1.95, 2.25, t)
        return np.array([-40 + 22 * k, -170 + 12 * k]), -1
    if t < 2.71:
        knots = [2.10, 2.22, 2.33, 2.43, 2.53, 2.63, 2.71]
        pts = [
            [-20, -168, -1],
            [-22, -160, -1],
            [74, -80, 0.85],
            [34, -37, 1],
            [-58, -45, -0.85],
            [-115, -132, -1],
            [-80, -234, -0.85],
            [16, -279, 1],
            [122, -262, 1],
        ]
        n = int(np.searchsorted(knots, t, side='right') - 1)
        v = (t - knots[n]) / (knots[n + 1] - knots[n])
        q = _cr(*np.array(pts[n : n + 4], float), v)
        return q[:2], np.clip(q[2], -1, 1)
    if t < M.HIT[-1]:
        u = (t - 2.71) / (M.HIT[-1] - 2.71)
        return np.array([16 + 72 * (1 - (1 - u) ** 2.25), -279 + 277 * (0.10 * u + 0.90 * u**2.1)]), 1
    return M.SLAM + np.array([20, 1170]) * (t - M.HIT[-1]), 1


JOINTS = []   # (screen pos, z, radius px) of the neck / tail joints, filled by body_layers for the glow pass


def _spine(seg, ih):
    """smoothed, densely resampled centreline from the neck to the tail: (screen xy, z, u 0 neck → 1 tail)"""
    body = seg[ih:].astype(np.float64)
    if len(body) < 2:
        return None
    # light smoothing along the body removes the kinks of the follow-the-head chain (ends stay put)
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(body[:1], 4, 0), body, np.repeat(body[-1:], 4, 0)])
    sm = np.stack([np.convolve(pad[:, j], k, 'valid') for j in range(3)], 1)
    w = np.clip(np.r_[np.arange(4), np.full(max(len(sm) - 8, 0), 4), np.arange(4)[::-1]][:len(sm)] / 4, 0, 1)[:, None]
    sm = body * (1 - w) + sm * w
    xy = np.array([M.scr(q[:2]) for q in sm], np.float64)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    if d[-1] < 2:
        return None
    s_ = np.arange(0, d[-1], 1.5)
    out = np.stack([np.interp(s_, d, xy[:, 0]), np.interp(s_, d, xy[:, 1]),
                    np.interp(s_, d, sm[:, 2]), np.interp(s_, d, sm[:, 1])], 1)
    u = np.interp(s_, d, np.linspace(0, 1, len(xy)) * (len(seg) - 1 - ih) / max(M.SEGS - 1 - ih, 1))
    return out, u


def tube(lb, lf, seg, ih, alpha, now):
    """smooth shaded tube (distance field per pixel, z-buffered, soft front / back split)"""
    sp = _spine(seg, ih)
    if sp is None or alpha <= 0:
        return
    pts, u = sp
    H, W = lb.shape[:2]
    r = (R_TAIL + (R_NECK - R_TAIL) * (1 - u) ** 0.55) * M.S
    r *= np.clip(u / 0.04, 0.75, 1.0)                     # slight neck taper, the head sprite covers the join
    r *= 0.92 + 0.08 * pts[:, 2]
    ground = M.FEET[1] + 4 * M.S
    key = np.full((H, W), -1e9, np.float32)
    nn = np.zeros((H, W), np.float32)
    nxy = np.zeros((H, W, 2), np.float32)
    zz = np.zeros((H, W), np.float32)
    cov = np.zeros((H, W), np.float32)
    axis = np.zeros_like(nn)
    bend = np.zeros_like(nn)
    for i in range(len(pts) - 1):
        a, b = pts[i, :2], pts[i + 1, :2]
        ra, rb = r[i], r[i + 1]
        if pts[i, 3] > 4 and pts[i + 1, 3] > 4:
            continue
        R_ = max(ra, rb) + 1.5
        x0, x1 = int(max(0, min(a[0], b[0]) - R_)), int(min(W, max(a[0], b[0]) + R_ + 1))
        y0, y1 = int(max(0, min(a[1], b[1]) - R_)), int(min(H, max(a[1], b[1]) + R_ + 1))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        ab = b - a
        L2 = max(ab @ ab, 1e-6)
        t_raw = ((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / L2
        # interior pieces: perpendicular distance over a widened span (no round caps → no stripes between pieces)
        lo = 0.0 if i == 0 else -1.6
        hi = 1.0 if i == len(pts) - 2 else 2.6
        tt = np.clip(t_raw, lo, hi)
        cx, cy = a[0] + tt * ab[0], a[1] + tt * ab[1]
        dx, dy = xx - cx, yy - cy
        d = np.sqrt(dx * dx + dy * dy)
        rr = np.maximum(ra + (rb - ra) * tt, 0.5)
        n = d / rr
        c = np.clip(rr - d + 0.5, 0, 1) * ((t_raw >= lo - 1e-3) & (t_raw <= hi + 1e-3))
        z = pts[i, 2] + (pts[i + 1, 2] - pts[i, 2]) * tt
        kk = np.where(c > 0, z * 3 - n * 0.4 - np.abs(t_raw - np.clip(t_raw, 0, 1)) * 0.05, -1e9)
        sl = (slice(y0, y1), slice(x0, x1))
        better = kk > key[sl]
        axis[sl] = np.where(better, u[i] + tt * (u[i + 1] - u[i]), axis[sl])
        bend[sl] = np.where(better, (ab[0] * dy - ab[1] * dx) / (np.sqrt(L2) * rr), bend[sl])
        key[sl] = np.where(better, kk, key[sl])
        nn[sl] = np.where(better, np.minimum(n, 1), nn[sl])
        zz[sl] = np.where(better, z, zz[sl])
        nxy[sl] = np.where(better[..., None], np.stack([dx, dy], -1) / np.maximum(d, 1e-3)[..., None], nxy[sl])
        cov[sl] = np.maximum(cov[sl], c)
    cov[int(ground):] = 0
    sel = cov > 0
    if not sel.any():
        return
    v = np.clip(bend[sel], -1, 1)
    length = axis[sel]
    h = nn[sel]
    ny = nxy[..., 1][sel] * h
    nz = np.sqrt(np.maximum(0, 1 - h * h))
    az = np.arcsin(v)
    row = az * 3.25
    y = (row + 0.5) % 1 - 0.5
    x = (length * 34 + 0.5 * np.floor(row + 0.5) - 0.36 * np.cos(y * np.pi) + 0.15 * np.sin(6 * length)) % 1
    # Pearl scales, fine scalloped indigo shadows and narrow champagne highlights
    frost = np.exp(-(((x - 0.15) / 0.14) ** 2))
    light = np.exp(-(((x - 0.83) / 0.13) ** 2))
    belly = np.clip(0.5 + ny * 0.95, 0, 1)
    cloud = 0.5 + 0.5 * np.cos(az * 7 + np.sin(length * 22 - now * 4) * 1.2)
    spec = np.exp(-(((ny + 0.44) * 4.6) ** 2))
    ripple = (0.5 + 0.5 * np.cos(23 * length + now * 6 + v)) ** 6

    def tint(r, g, b):
        return np.array([r, g, b], np.float32)

    col = tint(0.30, 0.66, 0.96) + tint(0.45, 0.225, 0.035) * nz[:, None] + tint(0.12, 0.08, 0.02) * cloud[:, None]
    col -= tint(0.19, 0.124, 0.04) * (frost * nz)[:, None]
    col += tint(0.15, 0.115, 0.06) * ((light + 0.44 * spec) * nz)[:, None]
    col -= tint(0.18, 0.12, 0.04) * belly[:, None]
    col += tint(0.28, 0.18, 0.04) * (spec * 0.58 + ripple * 0.66)[:, None]
    line = np.exp(-(((np.abs(v) - 0.79 - 0.045 * np.sin(18 * length - now * 4)) * 22) ** 2))
    col += tint(0.43, 0.15, 0) * line[:, None]
    col *= (0.91 + 0.09 * (zz[sel] + 1) / 2)[:, None]
    fade = 1.0 - np.clip((length - 0.87) / 0.13, 0, 1) ** 1.85
    if len(seg) < M.SEGS:
        fade *= np.clip((u[-1] - length) / 0.095, 0, 1)
    a = (cov[sel] * alpha * fade)[:, None]
    wf = np.clip((zz[sel] + 0.16) / 0.32, 0, 1)[:, None]
    rgba = np.concatenate([col * a, a], -1)
    lf[sel] = rgba * wf
    lb[sel] = rgba * (wf < 0.999)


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
    JOINTS.clear()
    tube(lb, lf, seg, ih, alpha, t)
    # tail plume (points backward along the last segments)
    if n >= M.SEGS - 1:
        tdir = M.scr(seg[-1]) - M.scr(seg[-4])
        L = lf if seg[-1][2] >= 0 else lb
        for mirror, w in ((False, flip_w), (True, 1 - flip_w)):
            if w > 0.01:
                place(L, spr['tail'], spr['tail'][1], spr['tail'][2], M.scr(seg[-2]), tdir, mirror, w * alpha, t)
        JOINTS.append((M.scr(seg[-2]), seg[-2][2], R_TAIL * 2.4 * M.S))
    # painted head (neck at segment ih, snout toward segment 0)
    if n > ih:
        neck = M.scr(seg[ih])
        JOINTS.append((neck, seg[ih][2], R_NECK * 0.9 * M.S))
        hd = M.scr(seg[0]) - neck
        if np.hypot(*hd) < 1e-3:
            hd = np.array([1.0, 0])
        # breath: the head rears up a little on the neck (user 2026-12-05)
        lift = RAISE * M.ss(1.66, 1.78, t) * (1 - M.ss(2.04, 2.16, t)) * (2 * flip_w - 1)
        c_, s_ = np.cos(-lift), np.sin(-lift)
        hd = np.array([c_ * hd[0] - s_ * hd[1], s_ * hd[0] + c_ * hd[1]])
        L = lf if seg[0][2] >= 0 else lb
        for mirror, w in ((False, flip_w), (True, 1 - flip_w)):
            if w < 0.01:
                continue
            for name, wm in (('closed', 1 - mouth), ('open', mouth)):
                if wm > 0.01:
                    sp = spr[name]
                    place(L, sp, sp[1], sp[2], neck, hd, mirror, w * wm * alpha, t)
        # mouth point: NECK→MOUTH split along / across the NECK→SNOUT axis of the sprite
        u_ = hd / np.hypot(*hd)
        ax = np.array(SNOUT, float) - NECK
        kpx = HEAD_L * M.S / np.hypot(*ax)
        ax /= np.hypot(*ax)
        m = np.array(MOUTH, float) - NECK
        along, across = m @ ax, ax[0] * m[1] - ax[1] * m[0]
        nrm = np.array([-u_[1], u_[0]]) * (2 * flip_w - 1)
        mouth_pt = neck + (u_ * along + nrm * across) * kpx
        return lb, lf, mouth_pt, u_
    return lb, lf, None, None


# Flowing dorsal light and mist follow the spine, including the last turn before the slam.
def silk(back, pts, alpha, t):
    if len(pts) < 12 or alpha < 0.01:
        return
    q = np.array([a for a, z in pts[10:]])
    side = np.gradient(q, axis=0)
    side = np.stack([side[:, 1], -side[:, 0]], 1)
    side /= np.maximum(np.linalg.norm(side, axis=1)[:, None], 1)
    img = np.zeros_like(back)
    for k in range(15):
        start = 3 + (k // 3) * 9
        end = min(len(q), start + 24)
        if end - start < 3:
            continue
        u = np.arange(end - start) / 23
        scale = 1.0 - start / M.SEGS
        curl = np.sin(8 * u - 6 * t + 2 * k) * 6 * u + np.sin(u * np.pi) * (11 + k % 3 * 6)
        width = scale * (18 + curl + 6 * u) * np.sin(np.pi * 0.91 * u + 0.16) ** 0.5
        width *= -1 if k % 3 == 1 else 1
        path = q[start:end] + side[start:end] * width[:, None]
        color = (0.13, 0.58, 0.95) if k % 3 != 0 else (0.66, 0.86, 1.0)
        for j, (a, b) in enumerate(zip(path[:-1], path[1:])):
            f = alpha * np.sin(u[j] * np.pi) ** 0.86 * min(1, (end - start - j) / 5)
            if f > 0:
                cv2.line(
                    img,
                    tuple(np.int32(a)),
                    tuple(np.int32(b)),
                    tuple(x * f for x in color),
                    max(1, round(4 * (1 - u[j]) * scale)),
                    cv2.LINE_AA,
                )
    img[int(M.FEET[1]) :] = 0
    back += cv2.GaussianBlur(img, (5, 5), 0.8) * 0.72 + cv2.GaussianBlur(img, (0, 0), 5) * 1.5


# keep each new light attached to the dragon as it coils
def plume(fx, front, back, pts, alpha, t):
    if len(pts) < 3:
        return
    silk(back, pts, alpha, t)
    for i in range(3, len(pts), 2):
        p, z = pts[i]
        if p[1] > M.FEET[1]:
            continue
        age = (t * 1.3 + i * 0.618) % 1
        ang = i * 2.399 + t * 2
        pos = p + np.array([np.cos(ang) * 28, np.sin(ang) * 16 - 56 * age])
        img = fx.sparks[0 if i % 4 == 1 else 2]
        fx.put(
            front if z >= 0 else back,
            img,
            fx.centre(img),
            pos,
            0.11 + 0.025 * np.cos(i),
            rot=ang,
            k=alpha * np.sin(np.pi * age) * 0.85,
        )
        if i % 6 == 3:
            img = fx.mist[i % 4]
            fx.put(
                back,
                img,
                fx.centre(img),
                p + np.array([8 * np.cos(i), -10 - 35 * age]),
                0.25 + 0.09 * age,
                rot=ang * 0.4,
                k=0.33 * alpha * np.sin(np.pi * age),
            )


class UltLayers:
    """the hybrid's VFX canvases for time t (stepped in order: the dragon body is a trail)"""

    def __init__(self):
        self.spr = sprites()
        self.dragon = M.Dragon()
        self.face, self.sign = 1.0, 1.0
        self.fx = P.Parts()
        self.prev_tail = None
        self.last_t = 0.08

    def step(self, t):
        H, W = M.H, M.W
        # Integrate fast turns at five samples per frame. Let the head travel below
        # the ground so the rest of the body follows it into the burst in order.
        if t >= 0.08:
            for sample in np.linspace(self.last_t, t, 6)[1:]:
                p, z = hybrid_head(sample)
                self.dragon.push(p, float(z))
            self.last_t = t
        seg = self.dragon.body()
        if len(seg) >= 3:
            vx = seg[0][0] - seg[2][0]
            if abs(vx) > 1.5:
                self.sign = 1.0 if vx > 0 else -1.0
        if t >= 1.74:
            self.sign = 1.0                  # breath + loop + dive: the head only rotates, never mirrors
        self.face += (self.sign - self.face) * min(1, (1 / M.FPS) / 0.045)
        flip_w = float(np.clip((self.face + 1) / 2, 0, 1))
        mouth = M.ss(1.70, 1.77, t) * (1 - M.ss(2.08, 2.20, t)) + M.ss(2.66, 2.74, t)
        alpha = M.ss(0.29, 0.42, t) * (1 - M.ss(3.05, 3.30, t))
        lb, lf, snout, _ = body_layers(seg, alpha, flip_w, self.spr, mouth, t)
        glow_b = np.zeros((H, W, 3), np.float32)
        glow_f = np.zeros_like(glow_b)
        add_b = np.zeros_like(glow_b)           # painted glow parts (RGB, additive) behind / in front of him
        add_f = np.zeros_like(glow_b)
        over = np.zeros((H, W, 4), np.float32)  # rocks (normal blend)
        over_b = np.zeros_like(over)            # charge flame flipbook (normal blend, behind him)
        for pos, zz, rad in JOINTS:              # soft bloom over the neck / tail joints
            if pos[1] > M.FEET[1]:  # the head and tail continue below the floor, their light stays above it
                continue
            g = glow_f if zz >= 0 else glow_b
            cv2.circle(g, tuple(int(v) for v in pos), int(rad), (0.22 * alpha, 0.42 * alpha, 0.55 * alpha), -1, cv2.LINE_AA)
        self.fx.charge(add_b, add_f, M.FEET.copy(), 1.26 * M.S, t, over_b)
        if len(seg) > 4 and t < 3.21:
            plume(self.fx, add_f, add_b, [(M.scr(q), q[2]) for q in seg], alpha, t)
            tail = M.scr(seg[-1])
            if self.prev_tail is not None and seg[-1][1] < 2:
                fwd = M.scr(seg[-4]) - tail
                spd = np.hypot(*(tail - self.prev_tail))
                self.fx.tail_trail(add_f if seg[-1][2] >= 0 else add_b, tail, fwd, spd, alpha)
            self.prev_tail = tail
        # twirl hits 1–2 at the spear sweep, fire-breath hits 3–4 where the flame meets the target
        self.fx.flash_at(add_f, M.scr((58, -48)), t - M.HIT[0], 100 * M.S * 0.5, k=0.85)
        self.fx.flash_at(add_f, M.scr((66, -56)), t - M.HIT[1], 115 * M.S * 0.5, k=0.95)
        self.fx.flash_at(add_f, M.scr((104, -42)), t - M.HIT[2], 135 * M.S * 0.5, k=1.0)
        self.fx.flash_at(add_f, M.scr((110, -38)), t - M.HIT[3], 145 * M.S * 0.5, k=1.0)
        if snout is not None:
            aim = M.scr((112, -41)) - snout
            angle = np.arctan2(aim[1], aim[0]) + 0.014 * np.sin(15 * t)
            self.fx.breath_fx(add_f, snout, np.array([np.cos(angle), np.sin(angle)]), 1.2 * M.S, t)
        self.fx.explosion(add_b, add_f, over, M.scr(M.SLAM), M.S, t, M.HIT[-1])
        # Extinguish falling sparks below the shockwave instead of clipping the strip.
        if t >= M.HIT[-1]:
            depth = (np.arange(H) - M.FEET[1]) / M.S
            add_f *= (1 - M.ss(48, 78, depth))[:, None, None]
        return dict(glow_b=glow_b, glow_f=glow_f, add_b=add_b, add_f=add_f, over=over, over_b=over_b, lb=lb, lf=lf)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/reviews/bailong-ult-vfx-hybrid')
    out.mkdir(parents=True, exist_ok=True)
    M.S, M.FEET = 1.75, np.array([470., 640.])
    H, W = M.H, M.W
    bg = Image.open(M.BG).convert('RGB')
    sc = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * sc), round(bg.height * sc)), Image.Resampling.LANCZOS)
    bg = np.array(bg.crop(((bg.width - W) // 2, bg.height - H, (bg.width - W) // 2 + W, bg.height)), np.float32) / 255
    bg = bg[..., ::-1] * 0.4
    font = ImageFont.truetype(str(M.FONT), 26)
    small = ImageFont.truetype(str(M.FONT), 18)
    layers = UltLayers()
    vid = cv2.VideoWriter(str(out / 'raw.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), M.FPS, (W, H))
    snaps = {0.40: None, 0.75: None, 1.30: None, 1.40: None, 1.84: None, 1.98: None, 2.40: None, 2.80: None,
             2.90: None, 3.05: None}
    for k in range(int(M.TEND * M.FPS)):
        t = k / M.FPS
        L = layers.step(t)
        glow_b, glow_f, add_b, add_f, over, over_b, lb, lf = (L[k_] for k_ in ('glow_b', 'glow_f', 'add_b', 'add_f', 'over', 'over_b', 'lb', 'lf'))
        frame = bg.copy()
        frame += cv2.GaussianBlur(glow_b, (0, 0), 14)[..., ::-1] * 0.9
        frame += add_b[..., ::-1] + cv2.GaussianBlur(add_b, (0, 0), 8)[..., ::-1] * 0.4
        frame += cv2.GaussianBlur(over_b[..., :3], (0, 0), 10)[..., ::-1] * 0.5
        frame = frame * (1 - over_b[..., 3:]) + over_b[..., 2::-1]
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
        frame = frame * (1 - over[..., 3:]) + over[..., 2::-1]
        frame += add_f[..., ::-1] + cv2.GaussianBlur(add_f, (0, 0), 8)[..., ::-1] * 0.4
        frame += cv2.GaussianBlur(glow_b, (0, 0), 30)[..., ::-1] * 0.25
        shake = 0
        for i, hh in enumerate(M.HIT):
            if 0 <= t - hh < 0.18:
                shake = (2, 3, 4, 5, 10)[i] * (1 - (t - hh) / 0.18) * np.sin((t - hh) * 120)
        frame = np.clip(frame, 0, 1)
        im = Image.fromarray((frame[..., ::-1] * 255).astype(np.uint8))
        if shake:
            im = im.transform(im.size, Image.Transform.AFFINE, (1, 0, 0, 0, 1, shake))
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, W, 54), fill=(10, 10, 16))
        dr.text((18, 12), M.label(t), font=font, fill=(240, 230, 200))
        dr.text((W - 330, 16), f't {t:0.3f} s   frame {f:02d}', font=small, fill=(200, 200, 210))
        dr.text((18, H - 58), 'ลำตัวแบบตัวอย่างแรก + หัว/หาง A1/A2 + ชิ้น VFX B–E ที่ gen มา (ขยับด้วยโค้ด)', font=small,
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
