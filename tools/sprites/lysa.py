"""Lysa (user 2026-12-06, iloveimg-compressed_25.zip): character atlas, portrait, banner and skill icons.

python3 tools/sprites/lysa.py [source dir] [public dir] [--report]
Default source: assets/heroes/Lysa (user-supplied, never modified).

Sources (RGBA PNG, reading order, every sheet faces right):
  idle.png          8 × 7 cells of 512 · 56-frame breathing loop
  run.png           6 × 6 of 512 · 32 frames, two strides (0–15 / 16–31)
  hurt.png          8 × 7 of 1024 · flinch F14–F16 → recover
  death.png         8 × 7 of 1024 · fall F8–F11 → kneel → collapse F32 → lie still
  basic-attack.png  8 × 7 of 1024 · swing F11–F15 → staff thrust F16 (bolt release) → return F38–F41
  skill1.png        7 × 7 of 512 · Mend: the staff raised high F0–F6, then back to the stance
  skill2.png        8 × 7 of 512 · Guard Blessing: gather F11–F18 → hand extended F19–F47 → return
  ultimate.png      8 × 7 of 512 · 51 frames: arms spread F4–F8 → staff raised F11–F13 → held high
No separate revival-recovery sheet was supplied: the `revive` row is the death sheet played backwards.
No S1 icon was supplied: an emerald healing burst is drawn in code (`mend_icon`).

Scale: each sheet mapped into idle space (body height without the staff, checked side by side), the idle body is
BODY_PX tall, the feet of each sheet's first frame sit on the cell root.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CELL_W, CELL_H = 220, 190
ROOT_X, ROOT_Y = 110, CELL_H - 15
BODY_PX = 78
IDLE_BODY = 417          # idle F0, crown → feet in a 512 cell (staff excluded)
K = BODY_PX / IDLE_BODY

SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 2.09),
    'hurt': ('hurt.png', 1024, 1.568),
    'death': ('death.png', 1024, 1.562),
    'basic': ('basic-attack.png', 1024, 1.70),
    's1': ('skill1.png', 512, 1.544),
    's2': ('skill2.png', 512, 2.085),
    'ult': ('ultimate.png', 512, 2.095),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

ROWS = [
    ('idle', P('idle', R(0, 56, 3))),                                                            # 19 · loop
    ('walk', P('run', R(0, 16))),                                                                # 16
    ('hurt', P('hurt', (0, 12, 14, 15, 16, 17, 18, 20, 24, 30, 40, 50))),                        # 12
    # swing → staff thrust (F16 = idx 8, bolt) → hold → return
    ('attack', P('basic', (0, 6, 10, 11, 12, 13, 14, 15, 16, 18, 21, 26, 32, 37, 39, 41, 44, 48))),  # 18
    ('die', P('death', (0, 4, 8, 9, 10, 11, 12, 14, 18, 24, 30, 31, 32, 33, 34, 36, 40))),       # 17
    # Mend: raise the staff (F4 = idx 4, heal) → lower
    ('skill', P('s1', (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 13, 16, 20))),                             # 13
    # Guard Blessing: gather → hand extended (F19 = idx 12, buff) → hold → return
    ('skill2', P('s2', (0, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 26, 32, 40, 47, 49, 51, 53, 55))),  # 22
    # Second Prayer: arms spread → staff raised (F14 = idx 12) → held high while the prayer lands
    ('ult', P('ult', (0, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 22, 28, 34, 40, 46, 48, 50))),  # 22
    # revival recovery: the death sheet backwards (lying → kneel → stand)
    ('revive', P('death', (33, 32, 31, 24, 18, 12, 11, 10, 9, 8, 4, 0))),                        # 12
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
    """feet centre x + ground y (bottom 4 % of the opaque body, the staff foot excluded by the median)"""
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
    sm = cv2.resize(p, (n, n), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
    sm = np.clip(sm, 0, 1)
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


def mend_icon(size: int = 640) -> Image.Image:
    """S1 Mend icon (not supplied): a gold-rimmed emerald healing burst with a leaf-cross, on a dark frame"""
    s = size
    im = Image.new('RGB', (s, s), (14, 28, 22))
    d = ImageDraw.Draw(im)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = np.hypot(xx - s / 2, yy - s / 2) / (s / 2)
    bg = np.dstack([18 + 30 * (1 - r), 46 + 90 * np.clip(1 - r, 0, 1) ** 1.5, 34 + 50 * (1 - r)])
    im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    glow = Image.new('L', (s, s), 0)
    gd = ImageDraw.Draw(glow)
    for k in range(12):                                  # soft rays
        a = k * np.pi / 6
        x1, y1 = s / 2 + np.cos(a) * s * 0.46, s / 2 + np.sin(a) * s * 0.46
        gd.line([(s / 2, s / 2), (x1, y1)], fill=150, width=int(s * 0.035))
    gd.ellipse([s * 0.28, s * 0.28, s * 0.72, s * 0.72], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(s * 0.05))
    em = Image.new('RGB', (s, s), (120, 255, 170))
    im = Image.composite(em, im, glow)
    d = ImageDraw.Draw(im)
    c, w, h = s / 2, s * 0.085, s * 0.26               # cross
    gold = (250, 214, 110)
    for box in ([c - w, c - h, c + w, c + h], [c - h, c - w, c + h, c + w]):
        d.rounded_rectangle(box, radius=int(w * 0.6), fill=(240, 255, 236), outline=gold, width=int(s * 0.018))
    for k in range(4):                                   # leaves on the diagonals
        a = np.pi / 4 + k * np.pi / 2
        lx, ly = c + np.cos(a) * s * 0.25, c + np.sin(a) * s * 0.25
        d.ellipse([lx - s * 0.05, ly - s * 0.05, lx + s * 0.05, ly + s * 0.05], fill=(70, 210, 120), outline=gold,
                  width=int(s * 0.012))
    d.ellipse([s * 0.04, s * 0.04, s * 0.96, s * 0.96], outline=gold, width=int(s * 0.03))
    d.rectangle([0, 0, s - 1, s - 1], outline=(120, 92, 40), width=int(s * 0.02))
    return im


def ui_art(src: Path, public: Path) -> list:
    """portrait (≤ 768), banner (≤ 1600), skill icons (160) — full composition, aspect kept"""
    out = []
    items = (('portrait.png', 'portraits/lysa.webp', 768), ('banner.png', 'banners/lysa.webp', 1600),
             (None, 'skills/lysa-s1.webp', 160), ('icon_skill2.png', 'skills/lysa-s2.webp', 160),
             ('icon_ultimate.png', 'skills/lysa-ult.webp', 160))
    for name, dest, limit in items:
        im = mend_icon() if name is None else Image.open(src / name).convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        path = public / dest
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, 'WEBP', quality=94 if limit > 200 else 92, method=6)
        out.append({dest: list(im.size)})
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = Path(args[0] if args else 'assets/heroes/Lysa')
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-lysa.png', optimize=True)
    ui = ui_art(src, public)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ui': ui}, indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
