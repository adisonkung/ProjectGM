"""Raven — The Forsaken Mercenary (user 2026-12-09, iloveimg-compressed_30.zip): character atlas, portrait, banner, icons.

python3 tools/sprites/raven.py [source dir] [public dir] [--report] [--preview out.png]
Default source: assets/heroes/Raven (user-supplied, never modified).

Sources (palette PNG, 8 × 7 grids in reading order, every sheet faces right):
  idle.png           512 · 56-frame breathing loop, axe held low
  run.png            512 · one stride every 16 frames (F16 ≈ F0)
  hurt.png           512 · hit F14 → doubled over → straighten F34–F40 (F11–F13 carry a painted black spike: skipped)
  death.png          512 · stagger → kneel F16–F38 → fall F40–F42 → lie still (axe dropped, drawn smaller)
  normal_attack.png  1024 · Axe Strike: raise overhead F0–F18 → chop (painted white arc F19–F23) → axe in the ground F21
  skill1.png         1024 · Crimson Double Cleave: raise F5–F17 → chop 1 (arc F18) contact F19 → quick re-raise F31 →
                            chop 2 (arc F32) contact F33 → recover
  skill2.png         1024 · Crimson Sweep: pull back F0–F11 → horizontal swing F12–F13 → axe fully out F14 → follow
                            through → swing back over the head F24–F32 → stance
  ultimate.png       1024 · Executioner's Descent: crouch F3–F8 → take off F9–F11 → apex hold F12–F21 → descent
                            F22–F24 (painted arc) → impact F25 → low landing F26–F48 → rise
  banner.png, portrait.png, icon_skill1/2.png, icon_ultimate.png
The painted white arcs / impact flashes / sparks are keyed out (bright, low saturation) and only the largest
connected component is kept. Every VFX is a separate asset (raven_vfx.py).

Jump (spec §6): the Ultimate frames are baked on ONE baseline (each airborne frame's lowest point on the ground)
and the measured source lift is written to `report.rows.ult.lift` — sprites.ts plays it back with the runtime
`AnimDef.root` dy, so the height is applied once, by the runtime, never twice.

Scale: each sheet mapped into idle space (SIFT on standing frames vs idle F0, rv_sift), the idle body is BODY_PX tall,
the feet of each sheet's first frame sit on the cell root.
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
BODY_PX = 80             # heavy axe fighter: Han / Garrick size
IDLE_BODY = 456          # idle F0, crown → feet in a 512 cell
K = BODY_PX / IDLE_BODY

# sheet → (file, cell, scale into idle space)
SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 1.753),
    'hurt': ('hurt.png', 512, 1.92),
    'death': ('death.png', 512, 1.415),
    'basic': ('normal_attack.png', 1024, 1.404),
    's1': ('skill1.png', 1024, 1.93),
    's2': ('skill2.png', 1024, 1.85),
    'ult': ('ultimate.png', 1024, 1.932),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

ROWS = [
    ('idle', P('idle', R(0, 56, 3))),                                                            # 19 · loop
    ('walk', P('run', R(0, 16))),                                                                # 16 · one stride
    ('hurt', P('hurt', (0, 14, 15, 16, 18, 22, 28, 33, 35, 37, 38, 40))),                        # 12
    # Axe Strike: raise → overhead → chop (F19 / F20 painted arc frames skipped) → axe bites the ground F21 (idx 9) →
    # hold → pull out → stance
    ('attack', P('basic', (0, 3, 6, 9, 12, 14, 16, 17, 18, 21, 22, 24, 28, 33, 37, 40, 44, 48))),           # 18
    ('die', P('death', (0, 3, 6, 9, 12, 13, 14, 15, 16, 18, 24, 32, 37, 38, 39, 40, 41, 42, 43, 44, 46, 48))),  # 22
    # Crimson Double Cleave: raise → overhead → chop 1 contact F19 (idx 9) → ground → quick re-raise →
    # chop 2 contact F33 (idx 17) → ground → recover
    ('skill', P('s1', (0, 5, 7, 9, 11, 13, 15, 16, 17, 19, 21, 23, 25, 27, 29, 30, 31, 33, 35, 37, 40, 44, 48,
                       51, 53, 55))),                                                            # 26
    # Crimson Sweep: pull back → horizontal swing → axe fully out F14 (idx 9) → follow-through → swing back → stance
    ('skill2', P('s2', (0, 2, 4, 6, 8, 9, 10, 11, 12, 14, 15, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 38, 44,
                        50))),                                                                   # 24
    # Executioner's Descent: crouch → take off → apex hold → descent → impact F25 (idx 19) → low landing → rise
    ('ult', P('ult', (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20, 21, 22, 23, 25, 26, 27, 28, 30,
                      32, 36, 40, 44, 48, 50, 52, 54, 55))),                                     # 33
]
COLS = max(len(r[1]) for r in ROWS)
AIRBORNE = ('ult', range(9, 25))     # source frames whose feet leave the ground


def load(path: Path, cell: int) -> list:
    im = Image.open(path).convert('RGBA')
    cols = im.width // cell
    out = []
    for i in range(cols * (im.height // cell)):
        r, c = divmod(i, cols)
        out.append(np.array(im.crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell))))
    return out


# source frames whose painted swing arc is grey rather than white: the arc's box (source px) is cleared
ARC_CLEAR = {
    ('basic', 21): (655, 0, 740, 858), ('basic', 22): (680, 0, 740, 850),
    ('ult', 25): (645, 0, 705, 818), ('ult', 26): (645, 0, 705, 818),
    ('ult', 27): (645, 0, 705, 818), ('ult', 28): (645, 0, 705, 818),
}


def body_only(frame: np.ndarray, arc=None) -> np.ndarray:
    """key the painted white arcs / flashes / sparks, then keep the largest connected component"""
    f = frame.copy()
    if arc:
        x0, y0, x1, y1 = arc
        f[y0:y1, x0:x1, 3] = 0
    rgb = f[..., :3].astype(np.int16)
    mx, mn = rgb.max(-1), rgb.min(-1)
    # painted arcs are near-white / cream; Raven's palette (rust leather, crimson axe, skin) is saturated
    f[..., 3][(mn > 170) & (mx - mn < 70)] = 0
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
    items = (('portrait.png', 'portraits/raven.webp', 768), ('banner.png', 'banners/raven.webp', 1600),
             ('icon_skill1.png', 'skills/raven-s1.webp', 160), ('icon_skill2.png', 'skills/raven-s2.webp', 160),
             ('icon_ultimate.png', 'skills/raven-ult.webp', 160))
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
    prev = None
    if '--preview' in sys.argv:
        prev = sys.argv[sys.argv.index('--preview') + 1]
        args = [a for a in args if a != prev]
    src = Path(args[0] if args else 'assets/heroes/Raven')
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
        lift = []
        for i, (sh, idx) in enumerate(picks):
            fr, scale, anchor = sheets[sh]
            f = body_only(fr[idx], ARC_CLEAR.get((sh, idx)))
            a = anchor
            if sh == AIRBORNE[0] and idx in AIRBORNE[1]:
                # one baseline: the frame's lowest point on the ground; the lift goes to the runtime root
                low = feet(f)[1]
                lift.append([i, round(-(anchor[1] - low) * scale * K, 1)])
                a = (anchor[0], low)
            elif sh == AIRBORNE[0]:
                lift.append([i, 0])
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = to_cell(f, scale, a)
            e = extent(f, scale, a)
            if e:
                box = [min(box[0], e[0]), min(box[1], e[1]), max(box[2], e[2]), max(box[3], e[3])]
        meta[anim] = {'row': row, 'frames': len(picks), 'source': [f'{s}:{i}' for s, i in picks]}
        if lift:
            meta[anim]['lift'] = lift
        ext[anim] = [round(v) for v in box]
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-raven.png', optimize=True)
    ui = ui_art(src, public)
    if prev:
        sh = Image.fromarray(atlas)
        bg = Image.new('RGBA', sh.size, (70, 74, 86, 255))
        bg.alpha_composite(sh)
        d = ImageDraw.Draw(bg)
        for r in range(len(ROWS)):
            d.line([(0, r * CELL_H + ROOT_Y), (bg.width, r * CELL_H + ROOT_Y)], fill=(90, 200, 90, 255))
        bg.convert('RGB').resize((bg.width // 2, bg.height // 2)).save(prev)
    report = {'cols': COLS, 'cell': [CELL_W, CELL_H], 'root': [ROOT_X, ROOT_Y], 'k': round(K, 5),
              'rows': meta, 'extent': ext, 'ui': ui, 'sources': hashes}
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ult_lift': meta['ult'].get('lift'), 'ui': ui},
                     indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
