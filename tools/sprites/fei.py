"""Fei — The Wandering Bow (user 2026-12-07, iloveimg-compressed_27.zip): character atlas, portrait, banner.

python3 tools/sprites/fei.py [source dir] [public dir] [--report]
Default source: assets/heroes/Fei (user-supplied, never modified).

Sources (palette PNG, reading order, every sheet faces right):
  idle.png          8 × 7 of 512 · 53-frame breathing loop (3/4 view)
  run.png           8 × 7 of 512 · 56 frames, one stride = F0–F15
  hurt.png          8 × 7 of 512 · hit F10–F11 → doubled over → straighten F33–F40
  death.png         8 × 7 of 512 · stagger F6–F15 → kneel F16–F38 → fall F39–F47 → lie still
  basic_attack.png  8 × 7 of 1024 · the sheet shoots more than once: draw F0–F13 → release F14 → re-draw …
                    (user 2026-12-07: cut to ONE shot for the basic, the same draw/release reused fast ×3 for S1)
  skill2.png        8 × 7 of 1024 · Piercing Shot: deep draw F8–F19 → release F21 → recoil → lowered bow
  ultimate.png      8 × 7 of 1024 · stand → kneel F11–F15 → drawn hold F16–F40 → release F43 → recoil → rise F50–F55
  banner.png, portrait.png (เฟยในป่าไผ่ยามแสงทอง)
  icon_skill1.png, icon_skill2.png, icon_ultimate.png (user 2026-12-07, iloveimg-compressed_28.zip; icon_ulti.png renamed)
Flying arrows and the S2 glow / release flash painted into the sheets are removed (only the body component that
touches the feet is kept, plus the S2 bright-flash key): projectiles and VFX are separate assets (fei_vfx.py).

Scale: each sheet mapped into idle space (crown → feet of a standing frame), the idle body is BODY_PX tall, the
feet of each sheet's first frame sit on the cell root.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CELL_W, CELL_H = 220, 190
ROOT_X, ROOT_Y = 110, CELL_H - 15
BODY_PX = 78
IDLE_BODY = 433          # idle F0, crown → feet in a 512 cell
K = BODY_PX / IDLE_BODY

SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 1.86),
    'hurt': ('hurt.png', 512, 1.95),
    'death': ('death.png', 512, 1.92),
    'basic': ('basic_attack.png', 1024, 1.88),
    's2': ('skill2.png', 1024, 1.77),
    'ult': ('ultimate.png', 1024, 1.80),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

# one shot of the basic sheet: draw (F3 nock … F13 full draw) → release F14 → follow-through
SHOT = (3, 6, 9, 11, 12, 13, 14, 15, 16)
ROWS = [
    ('idle', P('idle', R(0, 53, 3))),                                                            # 18 · loop
    ('walk', P('run', R(0, 16))),                                                                # 16
    ('hurt', P('hurt', (0, 10, 11, 12, 13, 15, 18, 22, 27, 31, 34, 36, 38, 41))),                # 14
    # ONE shot (user 2026-12-07): ready → draw → release F14 (idx 7, arrow) → settle back on the ready pose
    ('attack', P('basic', (0, 2) + SHOT + (18, 21, 0))),                                         # 14
    ('die', P('death', (0, 6, 8, 10, 12, 14, 15, 16, 18, 22, 30, 38, 39, 40, 41, 43, 45, 47, 50))),  # 19
    # Swift Volley: the same draw/release, three times, fast (releases at idx 5 / 11 / 17)
    ('skill', P('basic', (0, 6, 11, 12, 13, 14, 15, 9, 11, 12, 13, 14, 15, 9, 11, 12, 13, 14, 15, 16, 18, 21, 0))),  # 23
    # Piercing Shot: deep draw → hold (the painted glow frames F13–F23 are skipped) → release (F24, idx 9) → recoil
    # → lowered bow → back up
    ('skill2', P('s2', (0, 3, 6, 8, 10, 11, 12, 12, 12, 24, 25, 26, 28, 31, 33, 36, 38, 42, 0))),  # 19
    # Storage row retains the historical release poses; sprites.ts now selects a long kneeling hold and ONE release → rise.
    ('ult', P('ult', (0, 4, 8, 10, 11, 12, 13, 14, 15, 18, 22, 26, 30, 34, 38, 40,
                      43, 44, 38, 40, 43, 44, 38, 40, 43, 44, 38, 40, 43, 44, 38, 40, 43, 44, 45, 46, 47, 48, 49,
                      50, 51, 53, 55))),                                                         # 43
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


def body_only(frame: np.ndarray, key_flash: bool = False) -> np.ndarray:
    """keep the largest connected component (drops flying arrows, sparks, detached glow)"""
    f = frame.copy()
    if key_flash:
        # the painted S2 glow / release flash: near-white, low-saturation light right of the bow hand
        rgb = f[..., :3].astype(np.int16)
        mx, mn = rgb.max(-1), rgb.min(-1)
        bright = (mn > 200) | ((mx > 235) & (mx - mn < 90) & (rgb[..., 2] > 150))
        ys, xs = np.nonzero(f[..., 3] > 128)
        if len(xs):
            gx = np.median(xs[ys > ys.max() - 0.04 * (ys.max() - ys.min())])
            cut = int(gx + 0.08 * f.shape[1])
            bright[:, :cut] = False
            f[..., 3][bright] = 0
    m = (f[..., 3] > 20).astype(np.uint8)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 2:
        return f
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))   # the body (arrows / sparks are tiny)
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
    items = (('portrait.png', 'portraits/fei.webp', 768), ('banner.png', 'banners/fei.webp', 1600),
             ('icon_skill1.png', 'skills/fei-s1.webp', 160), ('icon_skill2.png', 'skills/fei-s2.webp', 160),
             ('icon_ultimate.png', 'skills/fei-ult.webp', 160))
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
    src = Path(args[0] if args else 'assets/heroes/Fei')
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
            f = body_only(fr[idx], key_flash=sh == 's2')
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = to_cell(f, scale, anchor)
            e = extent(f, scale, anchor)
            if e:
                box = [min(box[0], e[0]), min(box[1], e[1]), max(box[2], e[2]), max(box[3], e[3])]
        meta[anim] = {'row': row, 'frames': len(picks), 'source': [f'{s}:{i}' for s, i in picks]}
        ext[anim] = [round(v) for v in box]
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-fei.png', optimize=True)
    ui = ui_art(src, public)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ui': ui}, indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
