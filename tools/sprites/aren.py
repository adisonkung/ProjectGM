"""Aren (user 2026-12-05, iloveimg-compressed_24.zip): character atlas, portrait, banner and skill icons.

python3 tools/sprites/aren.py [source dir] [public dir] [--report]
Default source: assets/heroes/Aren (user-supplied, never modified).

Sources (palette PNG with transparency, reading order, every sheet faces right):
  idle.png          8 × 7 cells of 512 · 56-frame breathing loop
  run.png           8 × 7 of 512 · run stride
  hurt.png          8 × 7 of 512 · flinch F12–F39 → recover
  death.png         8 × 7 of 512 · kneel → collapse F45–F47 → lie still (drawn ~1.8 × larger)
  basic_attack.png  5 × 5 of 1024 · 22 frames: raise → slash F7–F9 (baked white arc) → low lunge → return
  skill1.png        8 × 7 of 1024 · Rising Slash: crouch → upward slash F13–F15 (baked crescent) → airborne → land
  skill2.png        8 × 7 of 768 · Battle Spirit: raise the sword vertically and hold it
  ultimat_1.png     8 × 7 of 1024 · several sword arcs (baked white trails)
  ultimate_2.png    8 × 7 of 1024 · thrust with a streak, a blue crescent, then raising the sword overhead
Ultimate (user): the two ult sheets are cut into FIVE strike moves (`omni1` … `omni5`, played at random by the
Golden Omnislash action, one per teleport strike); the charge row = raising the sword overhead (ultimate_2 F42–F49).

Scale: each sheet mapped into idle space (SIFT against idle F0, checked side by side), the idle body is BODY_PX tall,
the feet of each sheet's first frame sit on the cell root. Cells bottom-anchored, root 15 px above the cell bottom.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELL_W, CELL_H = 240, 200
ROOT_X, ROOT_Y = 110, CELL_H - 15
BODY_PX = 78
IDLE_BODY = 259          # idle F0, crown → feet in a 512 cell
K = BODY_PX / IDLE_BODY

SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 0.922),
    'hurt': ('hurt.png', 512, 1.0),
    'death': ('death.png', 512, 0.562),
    'basic': ('basic_attack.png', 1024, 0.767),
    's1': ('skill1.png', 1024, 0.892),
    's2': ('skill2.png', 768, 0.67),
    'u1': ('ultimat_1.png', 1024, 0.755),
    'u2': ('ultimate_2.png', 1024, 0.845),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

# atlas rows: (anim, [(sheet, source frame 0-based), …]) — the omni rows become SheetDef.casts
ROWS = [
    ('idle', P('idle', R(0, 56, 3))),                                                           # 19 · loop
    ('walk', P('run', R(0, 16))),                                                               # 16
    ('hurt', P('hurt', (0, 12, 13, 14, 15, 18, 24, 36, 39, 41, 44, 48))),                        # 12
    ('attack', P('basic', (0, 2, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20))),                   # 14 · slash F8 = idx 6
    ('die', P('death', (0, 8, 11, 12, 13, 14, 16, 20, 30, 40, 44, 45, 46, 47, 48, 50, 55))),    # 17
    # Rising Slash: crouch → upward slash (F14 = idx 7) → airborne crescent → land
    ('skill', P('s1', (0, 3, 5, 7, 9, 11, 13, 14, 15, 16, 18, 20, 22, 24, 26, 28, 30, 31, 32, 33, 34, 36, 40, 46, 52))),
    # Battle Spirit: raise the sword (F16 = idx 8, buff) → hold → lower
    ('skill2', P('s2', (0, 4, 8, 10, 12, 13, 14, 15, 16, 20, 24, 28, 32, 36, 38, 40, 42, 44, 46, 48, 52))),
    # Golden Omnislash charge: stance → sword raised overhead (held while the gauge burns, then vanish)
    ('ult', P('u2', (0, 41, 42, 43, 44, 45, 46, 47, 48, 49))),
    # the five strike moves (DAMAGE frame in brackets, source frame)
    ('omni1', P('u1', R(5, 17))),                         # back-sweep arc        [F11 = idx 6]
    ('omni2', P('u1', R(16, 24))),                        # rising crescent       [F20 = idx 4]
    ('omni3', P('u1', (28, 29, 30, 31, 32, 33, 34, 35, 36, 38))),  # overhead arc → ground [F34 = idx 6]
    ('omni4', P('u2', (6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 22))),  # draw-back thrust [F11 = idx 5]
    ('omni5', P('u2', R(23, 33))),                        # blue crescent sweep   [F29 = idx 6]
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
    """feet centre x + ground y (bottom 4 % of the opaque body)"""
    m = frame[..., 3] > 128
    ys, xs = np.nonzero(m)
    g = ys.max()
    low = ys > g - 0.04 * (g - ys.min())
    return float(np.median(xs[low])), float(g)


def to_cell(frame: np.ndarray, scale: float, anchor) -> np.ndarray:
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
    m = frame[..., 3] > 40
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    sc = scale * K
    return ((xs.min() - anchor[0]) * sc, (ys.min() - anchor[1]) * sc, (xs.max() - anchor[0]) * sc, (ys.max() - anchor[1]) * sc)


def ui_art(src: Path, public: Path) -> list:
    """portrait (≤ 768), banner (≤ 1600), skill icons (160) — full composition, aspect kept"""
    out = []
    for name, dest, limit in (('portrait.png', 'portraits/aren.webp', 768), ('banner.png', 'banners/aren.webp', 1600),
                              ('icon_skill1.png', 'skills/aren-s1.webp', 160), ('icon_skill2.png', 'skills/aren-s2.webp', 160),
                              ('icon_ultimate.png', 'skills/aren-ult.webp', 160)):
        im = Image.open(src / name).convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        path = public / dest
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, 'WEBP', quality=94 if limit > 200 else 92, method=6)
        out.append({dest: list(im.size)})
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = Path(args[0] if args else 'assets/heroes/Aren')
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-aren.png', optimize=True)
    ui = ui_art(src, public)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ui': ui}, indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
