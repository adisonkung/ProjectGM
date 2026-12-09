"""Nyra — The Ashen Apprentice (user 2026-12-09, iloveimg-compressed_31.zip): character atlas, portrait, banner, icons.

python3 tools/sprites/nyra.py [source dir] [public dir] [--report] [--preview out.png]
Default source: assets/heroes/Nyra (user-supplied, never modified).

Sources (palette PNG, 512 px cells in reading order, every sheet faces right):
  idle.png          8 × 7 · 55-frame breathing loop (hands low, natural pose — the crystal is NOT in her hand)
  run.png           6 × 6 · 33 frames, one full stride every 17 frames (F17 ≈ F0)
  hurt.png          8 × 7 · profile stance F0–F13 → hit, doubled over F14–F36 → straighten F37–F48 → stance
                            (F11–F12 carry a stray painted streak: dropped by the largest-component pass)
  death.png         8 × 7 · drawn twice as large (standing F0 406 px vs idle 199 px → scale 0.49): stagger → kneel
                            F27–F46 → fall F47–F49 → lie still
  basic_attack.png  8 × 7 · palm up F0–F9 → arm sweeps forward F10–F13 (release) → held out → withdraw F46–F52
  skill1.png        identical bytes to basic_attack.png (S1 reuses the cast gesture; the crystal does the work)
  skill2.png        8 × 7 · palm up → hand to the chest F3–F14 → arm raised F15–F22 → held (no return: the clip plays
                            the raise backwards to come down)
  ultimate.png      8 × 7 · turn to profile, both hands gathered F8–F29 (charge) → palm thrust forward F33–F36 → held
  banner.png, portrait.png, icon_skill1/2.png, icon_ultimate.png
Nyra's weapon — the floating amethyst crystal — is not in any sheet: it is drawn in code (tools/sprites/nyra_vfx.py)
and played by the generic companion controller (src/app/battle/render/companion.ts).

Scale: the idle body (crown → feet, 199 px) is BODY_PX tall; every sheet except death matches idle F0 within 1 %
(standing-frame heights 197–203 px), death is 0.49. The feet of each sheet's first frame sit on the cell root (the run
uses the lowest foot of the whole stride, so the bounce stays above the ground).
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
BODY_PX = 78             # slim caster: Mordrienne / Lysa size
IDLE_BODY = 199          # idle F0, crown → feet in a 512 cell
K = BODY_PX / IDLE_BODY

# sheet → (file, cell, scale into idle space)
SHEETS = {
    'idle': ('idle.png', 512, 1.0),
    'run': ('run.png', 512, 1.0),
    'hurt': ('hurt.png', 512, 1.0),
    'death': ('death.png', 512, 0.49),
    'cast': ('basic_attack.png', 512, 1.0),
    's2': ('skill2.png', 512, 1.0),
    'ult': ('ultimate.png', 512, 1.0),
}

R = lambda a, b, s=1: list(range(a, b, s))  # noqa: E731
P = lambda sh, idx: [(sh, i) for i in idx]  # noqa: E731

ROWS = [
    ('idle', P('idle', R(0, 54, 3))),                                                            # 18 · loop
    ('walk', P('run', R(0, 17))),                                                                # 17 · one stride
    ('hurt', P('hurt', (0, 14, 15, 16, 17, 19, 22, 26, 30, 34, 37, 39, 41, 44, 48))),             # 15
    ('die', P('death', (0, 3, 6, 9, 12, 14, 16, 17, 18, 19, 22, 26, 30, 36, 42, 45, 46, 47, 48, 49, 50, 52, 55))),  # 23
    # Arcane Bolt: palm up → arm sweeps forward → release F13 (idx 8) → held → withdraw
    ('attack', P('cast', (0, 2, 4, 6, 8, 10, 11, 12, 13, 15, 18, 24, 30, 36, 42, 46, 48, 50, 52))),       # 19
    # Amethyst Rush: the same gesture, slower gather (the crystal charges) → release F13 (idx 13) → held → withdraw
    ('skill', P('cast', (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 20, 26, 32, 40, 46, 49, 52))),  # 23
    # Amethyst Eruption: palm up → hand to chest (crystal vanishes, idx 4) → raise F17–F22 (eruption at F21, idx 17)
    # → held → the raise played backwards → palm up
    ('skill2', P('s2', (0, 1, 2, 3, 4, 6, 8, 10, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 28, 34, 40,
                        21, 19, 17, 15, 12, 8, 4, 0))),                                          # 30
    # Arcane Catastrophe: turn → hands gather (charge F10–F26) → crystal vanishes F28 → giant crystal manifests F29 →
    # palm thrust F33–F36 (impact idx 20 = F34) → held → settle
    ('ult', P('ult', (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29, 30, 31, 32, 33, 34, 35, 36,
                      38, 40, 44, 48, 52, 55))),                                                 # 29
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
    """keep the largest connected component (drops painted streaks / specks)"""
    f = frame.copy()
    m = (f[..., 3] > 20).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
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


def head_x(frame: np.ndarray) -> float:
    """median x of the top 25 % of the body (the head)"""
    m = frame[..., 3] > 128
    ys, xs = np.nonzero(m)
    top = ys < ys.min() + 0.25 * (ys.max() - ys.min())
    return float(np.median(xs[top]))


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
    items = (('portrait.png', 'portraits/nyra.webp', 768), ('banner.png', 'banners/nyra.webp', 1600),
             ('icon_skill1.png', 'skills/nyra-s1.webp', 160), ('icon_skill2.png', 'skills/nyra-s2.webp', 160),
             ('icon_ultimate.png', 'skills/nyra-ult.webp', 160))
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
    src = Path(args[0] if args else 'assets/heroes/Nyra')
    public = Path(args[1] if len(args) > 1 else 'public')
    hashes, sheets = {}, {}
    for name, (file, cell, scale) in SHEETS.items():
        path = src / file
        hashes[file] = hashlib.sha256(path.read_bytes()).hexdigest()
        fr = load(path, cell)
        anchor = feet(body_only(fr[0]))
        if name == 'run':
            # the lowest foot of the stride = the ground line; x = under the head (the feet spread wide while running,
            # so the head keeps idle's head-over-feet offset instead)
            idle0 = body_only(sheets['idle'][0][0])
            anchor = (head_x(body_only(fr[0])) + feet(idle0)[0] - head_x(idle0),
                      max(feet(body_only(f))[1] for f in fr if f[..., 3].any()))
        sheets[name] = (fr, scale, anchor)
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-nyra.png', optimize=True)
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
    print(json.dumps(report if '--report' in sys.argv else {'cols': COLS, 'extent': ext, 'ui': ui},
                     indent=1 if '--report' in sys.argv else None))


if __name__ == '__main__':
    main()
