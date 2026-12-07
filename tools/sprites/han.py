"""Han — The Iron Wanderer (user 2026-12-07, iloveimg-compressed_29.zip): character atlas, portrait, banner, icons.

python3 tools/sprites/han.py [source dir] [public dir] [--report]
Default source: assets/heroes/Han (user-supplied, never modified).

Sources (palette PNG, reading order, every sheet faces right):
  idle.png          8 × 7 of 512 · 50-frame breathing loop, staff upright
  run.png           6 × 6 of 512 · 33 frames, irregular strides; F0–F9 loops back to F0 (F10 ≈ F0)
  hurt.png          8 × 7 of 512 · hit F10–F13 → doubled over → straighten F36–F44
  death.png         8 × 7 of 512 · stagger F4–F13 → kneel F15–F40 → fall F41–F47 → lie still
  basic_attack.png  5 × 5 of 1024 · 22 frames: wind-up F0–F5 → sweep F6–F8 (white arc + flash) → return
  skill1.png        8 × 7 of 1024 · Mountain Breaker: staff overhead F8–F21 → downward smash F22–F27 → ground F28
  skill2.png        8 × 7 of 512 · Iron Body: fists-up guard, tensing F14–F47 (no staff)
  ultimate.png      8 × 7 of 1024 · raise F0–F9 → slam F10–F12 (orange arc) → planted staff F14–F31 → rise
  banner.png, portrait.png, icon_skill1/2.png, icon_ultimate.png
The white sweep arcs / flashes painted into the sheets are keyed out (near-white, low saturation) and only the
largest connected component is kept; the ultimate's big orange slam-arc frames (F10–F11) are skipped. The VFX are
separate assets (han_vfx.py).

Scale: each sheet mapped into idle space (SIFT on standing frames vs idle F0), the idle body is BODY_PX tall, the
feet of each sheet's first frame sit on the cell root.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELL_W, CELL_H = 260, 200
ROOT_X, ROOT_Y = 130, CELL_H - 15
BODY_PX = 80             # a tank: a touch bigger than the 78 px archers / healers (Garrick 80)
IDLE_BODY = 276          # idle F0, crown → feet in a 512 cell
K = BODY_PX / IDLE_BODY

SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 0.95),
    'hurt': ('hurt.png', 512, 1.0),
    'death': ('death.png', 512, 0.96),
    'basic': ('basic_attack.png', 1024, 0.865),
    's1': ('skill1.png', 1024, 0.855),
    's2': ('skill2.png', 512, 1.0),
    'ult': ('ultimate.png', 1024, 0.845),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

ROWS = [
    ('idle', P('idle', R(0, 50, 3))),                                                            # 17 · loop
    ('walk', P('run', R(0, 10))),                                                                # 10
    ('hurt', P('hurt', (0, 10, 11, 12, 13, 14, 16, 20, 26, 32, 36, 38, 40, 44))),                # 14
    # Staff Strike: wind-up → sweep F6 (held: F7's painted arc covers the body) → F8 hit (idx 8) → hold → return
    ('attack', P('basic', (0, 1, 2, 3, 4, 5, 6, 6, 8, 10, 11, 13, 14, 15, 16, 18, 20, 21))),      # 18
    ('die', P('death', (0, 4, 6, 8, 10, 12, 13, 14, 15, 16, 18, 24, 36, 40, 41, 42, 43, 44, 45, 47, 50))),  # 21
    # Mountain Breaker: ready → staff overhead → downward smash → ground contact F28 (idx 15) → hold → recover
    ('skill', P('s1', (0, 6, 10, 12, 13, 14, 16, 18, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 35, 38, 42, 46, 50, 55))),  # 25
    # Iron Body: guard → tense F16 (idx 6, buff) → hold → relax
    ('skill2', P('s2', (0, 4, 8, 12, 14, 15, 16, 18, 20, 24, 28, 32, 36, 40, 44, 46, 47, 48, 52, 55))),  # 20
    # Unshakable Mountain: raise → overhead F8 (held; F9 carries a painted orange blade) → slam: contact F13 (idx 9, held one frame; the orange arc frames F10–F12 are skipped) →
    # planted staff hold → pull out → stand
    ('ult', P('ult', (0, 2, 3, 4, 5, 6, 7, 8, 8, 13, 13, 14, 16, 18, 20, 24, 28, 31, 33, 34, 35, 36, 37, 38, 40,
                      44, 48, 52, 55))),                                                         # 29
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


def body_only(frame: np.ndarray) -> np.ndarray:
    """key the painted white arcs / flashes, then keep the largest connected component (drops sparks, spray)"""
    f = frame.copy()
    rgb = f[..., :3].astype(np.int16)
    mx, mn = rgb.max(-1), rgb.min(-1)
    # white / cream / grey painted arcs + ground spray (Han's own palette is saturated orange-brown)
    f[..., 3][((mn > 185) & (mx - mn < 80)) | ((mn > 105) & (mx - mn < 48))] = 0
    # the soft halo of a keyed arc: translucent pixels away from the opaque body
    core = cv2.dilate((f[..., 3] > 200).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    f[..., 3][~core & (f[..., 3] < 230)] = 0
    m = (f[..., 3] > 20).astype(np.uint8)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 2:
        return f
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    f[..., 3][lab != keep] = 0
    return f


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
    sm = np.clip(cv2.resize(p, (n, n), interpolation=cv2.INTER_AREA), 0, 1)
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
    items = (('portrait.png', 'portraits/han.webp', 768), ('banner.png', 'banners/han.webp', 1600),
             ('icon_skill1.png', 'skills/han-s1.webp', 160), ('icon_skill2.png', 'skills/han-s2.webp', 160),
             ('icon_ultimate.png', 'skills/han-ult.webp', 160))
    for name, dest, limit in items:
        im = Image.open(src / name).convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        path = public / dest
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, 'WEBP', quality=94, method=6)
        out.append({dest: list(im.size)})
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = Path(args[0] if args else 'assets/heroes/Han')
    public = Path(args[1] if len(args) > 1 else 'public')
    hashes, sheets = {}, {}
    for name, (file, cell, scale) in SHEETS.items():
        path = src / file
        hashes[file] = hashlib.sha256(path.read_bytes()).hexdigest()
        fr = load(path, cell)
        sheets[name] = (fr, scale, feet(body_only(fr[0])))
    atlas = np.zeros((CELL_H * len(ROWS), CELL_W * COLS, 4), np.uint8)
    meta, ext = {}, {}
    for row, (anim, picks) in enumerate(ROWS):
        box = [0, 0, 0, 0]
        for i, (sh, idx) in enumerate(picks):
            fr, scale, anchor = sheets[sh]
            f = body_only(fr[idx])
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = to_cell(f, scale, anchor)
            e = extent(f, scale, anchor)
            if e:
                box = [min(box[0], e[0]), min(box[1], e[1]), max(box[2], e[2]), max(box[3], e[3])]
        meta[anim] = {'row': row, 'frames': len(picks), 'source': [f'{s}:{i}' for s, i in picks]}
        ext[anim] = [round(v) for v in box]
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-han.png', optimize=True)
    ui = ui_art(src, public)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ui': ui}, indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
