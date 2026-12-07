"""Bai Long v4 (user rework 2026-12-04, iloveimg-compressed_18.zip) — character atlas + portrait + banner.

python3 tools/sprites/bailong_v4.py [source dir] [public dir] [--report]
Default source: assets/heroes/BaiLong/v4 (user-supplied, never modified).

Replaces the old pixel-art Bai Long entirely. Motions only — no separate VFX layer yet (user: "ยังไม่ต้องใช้ vfx").
The trails / crescent / dust that the artist painted INTO the motion sheets stay as part of the frames.

Sources (RGBA, reading order):
  idle.png          8 × 7 cells of 512 · 54 frames, upright breathing loop with the spear held vertical
  run.png           8 × 7 of 512 · 56 frames, a 16-frame run stride repeated
  hurt.png          8 × 7 of 768 · 56 frames, a small flinch (F4–F8) then idle
  death.png         8 × 7 of 512 · 56 frames: stagger → kneel → collapse → lie still
  basic_attack.png  5 × 4 of 1024 · 20 frames: stance → wind-up → thrust F8–F10 → return
  skill1.png        8 × 7 of 1024 · 56 frames: stance → crouch → LUNGE F18–F21 (baked forward slide) → hold → recoil
  skill2.png        8 × 7 of 1024 · 56 frames: raise spear overhead → crescent sweep F12–F16 (baked blue arc) →
                    slide in the dust → recover
  ulti_1.png        8 × 7 of 1024 · 56 frames: raise → TWIRL (baked white arcs) F9–F31 → THRUST F32–F36 → hold
  ulti_2.png        8 × 7 of 1024 · 56 frames: crouch F8–F13 → LEAP F14–F29 → SLAM F32 (ground contact, baked
                    slash + dust) → recover
The Ultimate row = one continuous combo built from both ult sheets (user): short charge crouch → twirl → thrust →
leap and slam the ground.

Scale: every sheet is mapped into idle space (SIFT, idle F0 = 1), the idle body (crown top y 20 → feet y 497) is
BODY_PX tall, the feet of each sheet's F0 sit on the cell root. Cells are bottom-anchored like every hero sheet
(root 15 px above the cell bottom), taller than usual for the leap.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELL_W, CELL_H = 240, 230
ROOT_X, ROOT_Y = 120, CELL_H - 15
BODY_PX = 78
IDLE_BODY = 477          # idle F0: crown top y 20 → feet y 497 (512 px cells)
K = BODY_PX / IDLE_BODY

# sheet: (file, source cell px, scale into idle space) — SIFT against idle F0 / death F0 / skill1 F0
SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 1.40),
    'hurt': ('hurt.png', 768, 0.667),
    'death': ('death.png', 512, 1.53),
    'basic': ('basic_attack.png', 1024, 1.415),
    's1': ('skill1.png', 1024, 1.46),
    's2': ('skill2.png', 1024, 1.445),
    'u1': ('ulti_1.png', 1024, 1.365),   # drawn ~6 % larger than ulti_2 (SIFT 0.935 on the shared thrust stance)
    'u2': ('ulti_2.png', 1024, 1.46),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731

# atlas rows: (anim, [(sheet, source frame 0-based), …])
ROWS = [
    ('idle', [('idle', i) for i in R(0, 54, 3)]),                                             # 18 · loop
    ('walk', [('run', i) for i in R(0, 16)]),                                                 # 16 · one stride
    ('hurt', [('hurt', i) for i in (2, 4, 5, 6, 7, 8, 10, 13, 17, 22)]),                       # 10 · flinch → idle
    ('attack', [('basic', i) for i in (0, 2, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19)]),      # 14 · thrust F8
    ('die', [('death', i) for i in (0, 4, 8, 10, 12, 14, 16, 18, 20, 23, 30, 40, 43, 44, 45, 46, 47, 48, 50, 54)]),
    # S1 lunge thrust: stance → crouch F8–F17 → LUNGE F18–F21 → hold → recoil → stance
    ('skill', [('s1', i) for i in (0, 4, 8, 11, 14, 16, 17, 18, 19, 20, 21, 22, 24, 27, 30, 33, 36, 38, 40, 42, 44, 47, 51, 55)]),
    # S2 crescent sweep: settle → raise overhead F8–F11 → sweep F12–F16 → crescent + dust slide → recover
    ('skill2', [('s2', i) for i in (0, 3, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 43, 47, 52)]),
    # Ult combo: CHARGE crouch (u2 F0→F12, held) → rise → TWIRL (u1 F4–F31) → THRUST (u1 F32–F38) → crouch →
    #            LEAP (u2 F14–F31) → SLAM F32 → dust → recover
    ('ult', [('u2', 0), ('u2', 4), ('u2', 8), ('u2', 11), ('u2', 12), ('u2', 9), ('u2', 5),
             ('u1', 5), ('u1', 7), ('u1', 9), ('u1', 11), ('u1', 12), ('u1', 13), ('u1', 14), ('u1', 15), ('u1', 16),
             ('u1', 17), ('u1', 18), ('u1', 19), ('u1', 20), ('u1', 21), ('u1', 22), ('u1', 23), ('u1', 24),
             ('u1', 25), ('u1', 26), ('u1', 27), ('u1', 28), ('u1', 29), ('u1', 30), ('u1', 31),
             ('u1', 32), ('u1', 33), ('u1', 34), ('u1', 36), ('u1', 38),
             ('u2', 10), ('u2', 13), ('u2', 14), ('u2', 15), ('u2', 16), ('u2', 18), ('u2', 20), ('u2', 22),
             ('u2', 24), ('u2', 26), ('u2', 28), ('u2', 29), ('u2', 30), ('u2', 31),
             ('u2', 32), ('u2', 33), ('u2', 35), ('u2', 37), ('u2', 40), ('u2', 43), ('u2', 46), ('u2', 49), ('u2', 53)]),
]
COLS = max(len(r[1]) for r in ROWS)


def load(path: Path, cell: int) -> list:
    im = Image.open(path).convert('RGBA')
    cols = im.width // cell
    out = []
    for i in range(cols * (im.height // cell)):
        r, c = divmod(i, cols)
        out.append(np.array(im.crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell))))
    return out


def feet(frame: np.ndarray):
    """feet centre x + ground y of a standing frame (bottom 4 % of the opaque body, the spear's thin shaft ignored)"""
    m = frame[..., 3] > 128
    ys, xs = np.nonzero(m)
    g = ys.max()
    low = ys > g - 0.04 * (g - ys.min())
    return float(xs[low].mean()), float(g)


def to_cell(frame: np.ndarray, scale: float, anchor) -> np.ndarray:
    """scale (sheet → idle space) × K, sheet anchor (feet x, ground y) on the cell root; premultiplied INTER_AREA"""
    sc = scale * K
    fx, gy = anchor
    p = frame.astype(np.float32) / 255
    p = np.dstack([p[..., :3] * p[..., 3:], p[..., 3:]])
    n = round(frame.shape[0] * sc)
    sm = cv2.resize(p, (n, n), interpolation=cv2.INTER_AREA)
    x0 = round(ROOT_X - fx * sc)
    y0 = round(ROOT_Y - gy * sc)
    cell = np.zeros((CELL_H, CELL_W, 4), np.float32)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    w = min(n - sx0, CELL_W - dx0)
    h = min(n - sy0, CELL_H - dy0)
    if w > 0 and h > 0:
        cell[dy0:dy0 + h, dx0:dx0 + w] = sm[sy0:sy0 + h, sx0:sx0 + w]
    al = cell[..., 3:]
    rgb = np.where(al > 1e-3, cell[..., :3] / np.maximum(al, 1e-3), 0)
    return (np.clip(np.dstack([rgb, al]), 0, 1) * 255).astype(np.uint8)


def extent(frame: np.ndarray, scale: float, anchor):
    """bbox of the frame relative to the root, atlas px (left, top, right, bottom) — to size the cell"""
    m = frame[..., 3] > 40
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    sc = scale * K
    return ((xs.min() - anchor[0]) * sc, (ys.min() - anchor[1]) * sc, (xs.max() - anchor[0]) * sc, (ys.max() - anchor[1]) * sc)


def ui_art(src: Path, public: Path) -> list:
    """portrait (≤ 768) + banner (≤ 1600) — full composition, aspect kept (same rule as the 2026-10-30 refresh)"""
    out = []
    for kind, limit in (('portrait', 768), ('banner', 1600)):
        im = Image.open(src / f'{kind}.png').convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        dest = public / f'{kind}s' / 'bailong.webp'
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, 'WEBP', quality=94, method=6)
        out.append({kind: list(im.size)})
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = Path(args[0] if args else 'assets/heroes/BaiLong/v4')
    public = Path(args[1] if len(args) > 1 else 'public')
    hashes, sheets = {}, {}
    for name, (file, cell, scale) in SHEETS.items():
        path = src / file
        hashes[file] = hashlib.sha256(path.read_bytes()).hexdigest()
        fr = load(path, cell)
        sheets[name] = (fr, scale, feet(fr[0]))
    atlas = np.zeros((CELL_H * len(ROWS), CELL_W * COLS, 4), np.uint8)
    meta, ext = {}, {}
    for row, (anim, picks) in enumerate(ROWS):
        box = [0, 0, 0, 0]
        for i, (sh, idx) in enumerate(picks):
            fr, scale, anchor = sheets[sh]
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = to_cell(fr[idx], scale, anchor)
            e = extent(fr[idx], scale, anchor)
            if e:
                box = [min(box[0], e[0]), min(box[1], e[1]), max(box[2], e[2]), max(box[3], e[3])]
        meta[anim] = {'row': row, 'frames': len(picks), 'source': [f'{s}:{i}' for s, i in picks]}
        ext[anim] = [round(v) for v in box]
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-bailong.png', optimize=True)
    ui = ui_art(src, public)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    if '--report' in sys.argv:
        print(json.dumps(report, indent=1))
    else:
        print(json.dumps({'cols': COLS, 'extent': ext, 'ui': ui}))


if __name__ == '__main__':
    main()
