"""Mo Ye rework (user 2026-12-09, iloveimg-compressed_32.zip): character atlas from the painted motion set.

python3 tools/sprites/moye_v2.py [source dir] [public dir] [--report] [--preview out.png]
Default source: assets/heroes/MoYe (user-supplied, never modified). The old pixel atlas (tools/sprites/moye.py) is
replaced; the old VFX strips (moye_s1/s2/ult.py, fx-moye-*.png) are kept and re-timed to these motions in sprites.ts.

Sources (palette PNG, cells in reading order, every sheet faces right):
  idle.png           768 · 8 × 7 · 56-frame breathing loop, both blades low
  run.png            512 · 6 × 6 · 34 frames, one stride every 17 frames
  hurt.png           512 · 8 × 7 · hit F8 → leaning back with blades out F9–F39 → straighten F40–F55
  death.png          512 · 8 × 7 · stagger → kneel F24–F49 → fall F50–F53 → lie still
  normal_attack.png 1024 · 8 × 7 · overhead swing F9–F15 (painted arc) → crouch → second swing F39–F47 → ready
  skill1.png         512 · 8 × 7 · thrust F5–F13 (crescent F8) → retract → second thrust F30–F37 → retract
  skill2.png        1024 · 8 × 7 · crouch, blades raised F9–F12 → low lunge F13 held to F41 → retract F42–F44
  ultimate.png      1024 · 8 × 7 · spinning slashes F6–F45 (painted crescents) → thrust F46–F49 (star flash) → ready

The painted white / blue arcs, flashes and stars are keyed out of hurt / death / S1 / S2 (bright, low saturation or blue,
only where the area is thick), then the largest component is kept. The basic attack and the ult keep them (user
2026-12-09: keying removed the blades there).

Scale into idle space (SIFT vs idle F0, checked side by side): run 1.37 · hurt 2.65 · death 2.6 · skill1 2.67 ·
attack 1.80 · skill2 2.0 · ult 1.88. The feet of each sheet's first frame sit on the cell root.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

CELL_W, CELL_H = 260, 200
ROOT_X, ROOT_Y = 130, CELL_H - 15
BODY_PX = 76             # the old Mo Ye idle body was 74 px (crown → feet)
IDLE_BODY = 631          # idle F0, crown → feet in a 768 cell
K = BODY_PX / IDLE_BODY

SHEETS = {  # name → (file, cell, scale into idle space)
    'idle': ('idle.png', 768, 1.0),
    'run': ('run.png', 512, 1.37),
    'hurt': ('hurt.png', 512, 2.65),
    'death': ('death.png', 512, 2.6),
    'atk': ('normal_attack.png', 1024, 1.80),
    's1': ('skill1.png', 512, 2.67),
    's2': ('skill2.png', 1024, 2.0),
    'ult': ('ultimate.png', 1024, 1.88),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

ROWS = [
    ('idle', P('idle', R(0, 54, 3))),                                                              # 18 · loop
    ('walk', P('run', R(0, 17))),                                                                  # 17 · one stride
    ('hurt', P('hurt', (0, 8, 9, 11, 14, 18, 24, 32, 38, 42, 47, 55))),                            # 12
    ('die', P('death', (0, 4, 8, 12, 16, 20, 22, 23, 24, 26, 30, 36, 42, 47, 49, 50, 51, 52, 53, 55))),  # 20
    # basic: ready → overhead swing → cut F14 (idx 6 = DAMAGE) → crouch → rise (the second swing is skipped)
    ('attack', P('atk', (0, 6, 9, 11, 12, 13, 14, 15, 16, 19, 23, 28, 33, 36, 48, 52, 55))),         # 17
    # S1 Orchid Sever: thrust 1 F7 (idx 4) → retract → thrust 2 F33 (idx 11) → retract
    ('skill', P('s1', (0, 3, 5, 6, 7, 10, 14, 20, 26, 30, 32, 33, 36, 40, 46, 55))),               # 16
    # S2 Phantom Step: crouch, blades up (vanish) → [blink] → crouch again (reappear) → lunge F13 (damage) → held →
    # retract → ready
    ('skill2', P('s2', (0, 4, 8, 9, 10, 11, 12, 11, 12, 13, 16, 26, 40, 42, 43, 44, 48, 55))),      # 18
    # Ult Thousand Petal Execution: ready → vanish → [blink] → spinning slashes (hits F9 / F19 / F31) → wind back F42–F45
    # → thrust F46–F48 (final hit) → held → ready
    ('ult', P('ult', (0, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 36, 39, 42, 44,
                      45, 46, 47, 48, 49, 51, 53, 55))),                                             # 33
]
COLS = max(len(r[1]) for r in ROWS)
KEEP_PAINTED = {'atk', 'ult'}


def load(path: Path, cell: int) -> list:
    im = Image.open(path).convert('RGBA')
    cols = im.width // cell
    out = []
    for i in range(cols * (im.height // cell)):
        r, c = divmod(i, cols)
        out.append(np.array(im.crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell))))
    return out


def body_only(frame: np.ndarray) -> np.ndarray:
    """key the painted arcs / flashes (thick bright low-saturation or blue areas), keep the largest component"""
    f = frame.copy()
    rgb = f[..., :3].astype(np.int16)
    mx, mn = rgb.max(-1), rgb.min(-1)
    r, b = rgb[..., 0], rgb[..., 2]
    cand = (((mn > 120) & (mx - mn < 80)) | ((b > r + 15) & (b > 110))) & (f[..., 3] > 10)
    thick = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    thick = cv2.dilate(thick, np.ones((7, 7), np.uint8)) > 0
    f[..., 3][thick & cand] = 0
    f[..., 3][cand & (f[..., 3] < 200)] = 0          # the arcs' faint haze
    m = cv2.dilate((f[..., 3] > 20).astype(np.uint8), np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 2:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        f[..., 3][lab != keep] = 0
    return f


def feet(frame: np.ndarray):
    m = frame[..., 3] > 128
    ys, xs = np.nonzero(m)
    g = ys.max()
    low = ys > g - 0.04 * (g - ys.min())
    return float(np.median(xs[low])), float(g)


def head_x(frame: np.ndarray) -> float:
    m = frame[..., 3] > 128
    ys, xs = np.nonzero(m)
    top = ys < ys.min() + 0.25 * (ys.max() - ys.min())
    return float(np.median(xs[top]))


def to_cell(frame: np.ndarray, scale: float, anchor) -> np.ndarray:
    sc = K * scale
    fx, gy = anchor
    p = frame.astype(np.float32) / 255
    p = np.dstack([p[..., :3] * p[..., 3:], p[..., 3:]])
    n = round(frame.shape[0] * sc)
    sm = np.clip(cv2.resize(p, (n, n), interpolation=cv2.INTER_AREA), 0, 1)
    x0, y0 = round(ROOT_X - fx * sc), round(ROOT_Y - gy * sc)
    cell = np.zeros((CELL_H, CELL_W, 4), np.float32)
    sx0, sy0, dx0, dy0 = max(0, -x0), max(0, -y0), max(0, x0), max(0, y0)
    w, h = min(n - sx0, CELL_W - dx0), min(n - sy0, CELL_H - dy0)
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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    prev = None
    if '--preview' in sys.argv:
        prev = sys.argv[sys.argv.index('--preview') + 1]
        args = [a for a in args if a != prev]
    src = Path(args[0] if args else 'assets/heroes/MoYe')
    public = Path(args[1] if len(args) > 1 else 'public')
    hashes, sheets = {}, {}
    for name, (file, cell, scale) in SHEETS.items():
        path = src / file
        hashes[file] = hashlib.sha256(path.read_bytes()).hexdigest()
        fr = load(path, cell)
        anchor = feet(body_only(fr[0]))
        if name == 'run':
            # ground = the lowest foot of the stride; x = under the head with idle's head-over-feet offset
            idle0 = body_only(sheets['idle'][0][0])
            off = (feet(idle0)[0] - head_x(idle0)) / 1.37
            anchor = (head_x(body_only(fr[0])) + off, max(feet(body_only(f))[1] for f in fr[:17] if f[..., 3].any()))
        sheets[name] = (fr, scale, anchor)
    atlas = np.zeros((CELL_H * len(ROWS), CELL_W * COLS, 4), np.uint8)
    meta, ext = {}, {}
    for row, (anim, picks) in enumerate(ROWS):
        box = [0, 0, 0, 0]
        for i, (sh, idx) in enumerate(picks):
            fr, scale, anchor = sheets[sh]
            # user 2026-12-09: the painted arcs / stars of the basic attack and the ult stay (keying them removed the blades)
            f = fr[idx] if sh in KEEP_PAINTED else body_only(fr[idx])
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = to_cell(f, scale, anchor)
            e = extent(f, scale, anchor)
            if e:
                box = [min(box[0], e[0]), min(box[1], e[1]), max(box[2], e[2]), max(box[3], e[3])]
        meta[anim] = {'row': row, 'frames': len(picks), 'source': [f'{s}:{i}' for s, i in picks]}
        ext[anim] = [round(v) for v in box]
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-moye.png', optimize=True)
    if prev:
        bg = Image.new('RGBA', (atlas.shape[1], atlas.shape[0]), (70, 74, 86, 255))
        bg.alpha_composite(Image.fromarray(atlas))
        d = ImageDraw.Draw(bg)
        for r in range(len(ROWS)):
            d.line([(0, r * CELL_H + ROOT_Y), (bg.width, r * CELL_H + ROOT_Y)], fill=(90, 200, 90, 255))
        bg.convert('RGB').resize((bg.width // 2, bg.height // 2)).save(prev)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext},
                     indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
