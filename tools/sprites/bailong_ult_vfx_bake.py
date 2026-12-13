"""Bai Long Ultimate VFX → in-game frame strips (user 2026-12-05: "เอาเข้าเกมให้หมด").

python3 tools/sprites/bailong_ult_vfx_bake.py [--measure] [--preview out.png]

Renders the approved hybrid preview (tools/sprites/bailong_ult_vfx_hybrid.py: charge flipbook + dragon ring, twirl,
fire breath, loop + dive, slam burst) WITHOUT the character, on a transparent canvas at BS px per atlas px, and splits
it into the part drawn BEHIND the units (layer 'under') and the part IN FRONT of them, per phase, each cropped to its
own bounding box. The phases play from the ult's cast (delayMs = phase start), on the same step timing as the clip
(the preview is built on sprites.ts' ult steps — HIT = DAMAGE events 1.13 / 1.37 / 1.81 / 2.03 / 2.855 s).

Additive light has no coverage of its own: the strips store it as straight-alpha colour with alpha = its brightness
(matches over black, slightly darkens bright backgrounds — the same unmix the other hero VFX use).
Writes public/sprites/fx-bailong-ult-v4-<phase>-<back|front>.png + tools/sprites/bailong_ult_vfx_bake.json (the FxDef
numbers for sprites.ts). Run `npm run sprites:optimize` afterwards.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bailong_ult_vfx_mock as M  # noqa: E402

# Use the preview's rig resolution for its painted head, motes and mane. Downsample
# in premultiplied space to one pixel per atlas pixel to keep the 60 fps strips small.
BS = 1
WIDTH, HEIGHT = 800, 480
FEET = np.array([312, 388])
M.S = 1.75
M.W, M.H = round(WIDTH * M.S), round(HEIGHT * M.S)
M.FEET = FEET * M.S
import bailong_ult_vfx_hybrid as HY  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/sprites'
OUT_FPS = M.FPS
# phase windows (s from the cast): charge · twirl · breath · loop + dive · slam
PHASES = [('charge', 0.0, 0.97), ('twirl', 0.97, 1.74), ('breath', 1.74, 2.12), ('dive', 2.12, 2.855),
          ('slam', 2.855, 3.55)]       # the burst / mist are gone by ~3.5 s
GSC = M.S / 2.5                 # the preview's glow radii were tuned at S = 2.5
TINT = np.array([0.4, 0.85, 1.0], np.float32)   # RGB glow tint of the body (the preview applies it in BGR)


def blur(img, sigma):
    if not img.any():
        return img
    # Downsample diffuse bloom, keeping the painted edges at full resolution.
    small = cv2.resize(img, (M.W // 4, M.H // 4), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma * GSC / 4), (M.W, M.H))


class Acc:
    """premultiplied accumulator: additive light (P only) + normal-over layers (P and A)"""

    def __init__(self, h, w):
        self.P = np.zeros((h, w, 3), np.float32)
        self.A = np.zeros((h, w, 1), np.float32)

    def add(self, rgb):
        self.P += rgb

    def over(self, rgba):
        a = rgba[..., 3:]
        self.P = self.P * (1 - a) + rgba[..., :3]
        self.A = self.A * (1 - a) + a

    def rgba(self):
        P = cv2.resize(np.clip(self.P, 0, 1), (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
        coverage = cv2.resize(self.A, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
        a = np.clip(np.maximum(coverage, P.max(axis=2)), 0, 1)
        col = np.where(a[..., None] > 1e-4, P / np.maximum(a, 1e-4)[..., None], 0)
        rgba = np.rint(np.dstack([np.clip(col, 0, 1), a]) * 255).astype(np.uint8)
        rgba[a < 2.5 / 255] = 0
        return rgba


def compose(L):
    H, W = M.H, M.W
    back, front = Acc(H, W), Acc(H, W)
    back.add(blur(L['glow_b'], 14) * 0.9)
    back.add(L['add_b'] + blur(L['add_b'], 8) * 0.4)
    back.add(blur(L['over_b'][..., :3], 10) * 0.5)
    back.over(L['over_b'])
    back.add(blur(L['lb'][..., :3], 10) * TINT * 0.9)
    back.over(L['lb'])
    front.add(blur(L['lf'][..., :3], 10) * TINT * 0.9)
    front.over(L['lf'])
    front.add(blur(L['glow_f'], 10) * 0.95 + L['glow_f'] * 0.35)
    front.over(L['over'])
    front.add(L['add_f'] + blur(L['add_f'], 8) * 0.4)
    front.add(blur(L['glow_b'], 30) * 0.25)
    return back.rgba(), front.rgba()


def render():
    """→ list of (t, back RGBA, front RGBA) at OUT_FPS (the preview state is stepped at its own 60 FPS)"""
    layers = HY.UltLayers()
    out = []
    for k in range(round(PHASES[-1][2] * OUT_FPS)):
        t = k / OUT_FPS
        b, f = compose(layers.step(t))
        out.append((t, b, f))
    return out


def bbox(frames, thr=2):
    m = np.zeros(frames[0].shape[:2], bool)
    for f in frames:
        m |= f[..., 3] > thr
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    pad = 2
    return (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, WIDTH), min(ys.max() + pad + 1, HEIGHT))


def main():
    cv2.setNumThreads(1)
    frames = render()
    edge = []
    defs = {}
    total = 0
    for name, t0, t1 in PHASES:
        sel = [(t, b, f) for t, b, f in frames if t0 - 1e-6 <= t < t1 - 1e-6]
        for side, idx in (('back', 1), ('front', 2)):
            fr = [x[idx] for x in sel]
            bb = bbox(fr)
            if bb is None:
                continue
            x0, y0, x1, y1 = bb
            if x0 == 0 or y0 == 0 or x1 == WIDTH or y1 == HEIGHT:
                edge.append(f'{name}-{side} touches the canvas edge {bb}')
            crop = [f[y0:y1, x0:x1] for f in fr]
            w, h = x1 - x0, y1 - y0
            total += w * h * len(crop) * 4
            fid = f'fx-bailong-ult-v4-{name}-{side}.png'
            defs[f'bl-ult4-{name}-{side}'] = dict(
                file=fid, frames=len(crop), w=int(w), h=int(h), frameMs=1000 / OUT_FPS,
                delayMs=round(sel[0][0] * OUT_FPS) * 1000 / OUT_FPS, pivot=[round((FEET[0] - x0) / w, 4), round((FEET[1] - y0) / h, 4)],
                layer='under' if side == 'back' else 'over')
            if '--measure' not in sys.argv:
                strip = np.concatenate(crop, axis=1)
                Image.fromarray(strip).save(OUT / fid)
            print(f'{name:7s} {side:5s} {len(crop):3d} × {w}×{h}  delay {sel[0][0]:.3f}  pivot {defs[f"bl-ult4-{name}-{side}"]["pivot"]}')
    print(f'GPU (uncompressed RGBA) ≈ {total / 1e6:.1f} MB')
    if edge:
        raise ValueError(', '.join(edge))
    (Path(__file__).with_suffix('.json')).write_text(json.dumps({'bakeScale': BS, 'fps': OUT_FPS, 'fx': defs}, indent=1))
    if '--preview' in sys.argv:
        dst = Path(sys.argv[sys.argv.index('--preview') + 1])
        picks = [0.5, 1.3, 1.95, 2.6, 2.95, 3.2]
        tiles = []
        for tp in picks:
            t, b, f = min(frames, key=lambda x: abs(x[0] - tp))
            b, f = b.astype(np.float32) / 255, f.astype(np.float32) / 255
            bg = np.full((HEIGHT, WIDTH, 3), (0.18, 0.32, 0.18), np.float32)
            img = bg * (1 - b[..., 3:]) + b[..., :3] * b[..., 3:]
            cv2.circle(img, tuple(int(v) for v in FEET), 6, (1, 0, 0), -1)
            img = img * (1 - f[..., 3:]) + f[..., :3] * f[..., 3:]
            tiles.append(cv2.resize(img, (WIDTH // 2, HEIGHT // 2)))
        rows = [np.concatenate(tiles[i:i + 2], axis=1) for i in range(0, len(tiles), 2)]
        cv2.imwrite(str(dst), (np.clip(np.concatenate(rows, axis=0), 0, 1)[..., ::-1] * 255).astype(np.uint8))


if __name__ == '__main__':
    main()
