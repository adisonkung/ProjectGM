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
    # Ultimate finisher: the Rising Slash picks again, in the golden form (row 5 stays the plain S1)
    ('omniFinal', P('s1', (0, 3, 5, 7, 9, 11, 13, 14, 15, 16, 18, 20, 22, 24, 26, 28, 30, 31, 32, 33, 34, 36, 40, 46, 52))),
]
# Golden Omnislash golden form (user 2026-12-05, "like the preview video" — tools/sprites/aren_ult_vfx_preview.py):
# the strike rows are baked gold by luminance, the painted white trails turn gold with bloom, and a flickering flame
# aura (tongues rising above the head) + rising gold sparks sit behind the body. Cell px = preview px / 1.6.
GOLDEN = {'omni1', 'omni2', 'omni3', 'omni4', 'omni5', 'omniFinal'}
STRIKE_MS = 30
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


GOLD = np.array([255, 200, 70], np.float32) / 255
GOLD_HI = np.array([255, 244, 196], np.float32) / 255
ORANGE = np.array([255, 140, 20], np.float32) / 255
DEEP = np.array([200, 85, 5], np.float32) / 255


def goldify(fr):
    """painted white trails → gold (bright + unsaturated pixels); returns the frame + the trail mask"""
    rgb, al = fr[..., :3], fr[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    white = np.clip((mn - 0.55) / 0.25, 0, 1) * np.clip(1 - (mx - mn) / 0.28, 0, 1)
    tint = np.array([255, 212, 80], np.float32) / 255
    out = fr.copy()
    out[..., :3] = rgb * (1 - white[..., None]) + (tint * (0.75 + 0.25 * rgb.mean(-1, keepdims=True))) * white[..., None]
    return out, white * al


def golden_body(fr):
    """the whole sprite recoloured gold by luminance (shading kept), a little of the original stays"""
    rgb = fr[..., :3]
    lum = (rgb * np.array([0.3, 0.55, 0.15], np.float32)).sum(-1, keepdims=True)
    lo, hi = np.array([120, 55, 5], np.float32) / 255, np.array([255, 225, 120], np.float32) / 255
    out = fr.copy()
    out[..., :3] = (lo + (hi - lo) * np.clip(lum * 1.4 + 0.12, 0, 1)) * 0.85 + rgb * 0.15
    return out


def flame_noise(h, w, seed):
    """tall-stretched noise (vertical tongues), tiled 2 × vertically so it can scroll up"""
    r = np.random.default_rng(seed)
    n = np.zeros((2 * h, w), np.float32)
    for cw, ch, amp in ((6, 25, 0.6), (3, 11, 0.4)):
        small = r.random((2 * h // ch + 2, w // cw + 2)).astype(np.float32)
        n += cv2.resize(small, (w + 2 * cw, 2 * h + 2 * ch), interpolation=cv2.INTER_CUBIC)[:2 * h, :w] * amp
    return n


def ssj_aura(mask, t, noise):
    h = mask.shape[0]
    soft = np.clip(cv2.GaussianBlur(cv2.dilate(mask, np.ones((5, 5), np.uint8)), (0, 0), 4) * 1.6, 0, 1)
    rise = np.zeros_like(soft)
    for k in range(1, 11):   # drag the silhouette upward (no wrap-around): flames lick above the head
        d = k * 4
        rise[:-d] = np.maximum(rise[:-d], soft[d:] * (1 - k / 12))
    body = np.clip(cv2.GaussianBlur(mask, (0, 0), 9) * 2.2, 0, 1)
    field = np.maximum(rise, body)
    off = int(t * 260) % h
    flame = np.clip((field * (0.5 + noise[off:off + h]) - 0.5) * 2.0, 0, 1)
    flicker = 0.85 + 0.15 * np.sin(t * 47) * np.sin(t * 23)
    return flame * (1 - cv2.dilate(mask, np.ones((3, 3), np.uint8)) * 0.92) * flicker


def glow(mask, sigma):
    return cv2.GaussianBlur(mask, (0, 0), sigma) if sigma > 0 else mask


def golden_row(cells: list, seed: int) -> list:
    """one strike row in the golden form: flame aura + spark streaks behind, gold sprite on top"""
    rng = np.random.default_rng(seed)
    noise = flame_noise(CELL_H, CELL_W, seed)
    sparks, out = [], []
    dt = STRIKE_MS / 1000
    for i, c in enumerate(cells):
        t = seed * 0.37 + i * dt
        fr = c.astype(np.float32) / 255
        fr, white = goldify(fr)
        fr = golden_body(fr)
        bm = fr[..., 3]
        body = np.clip(bm - white * 1.5, 0, 1)   # the trails glow, they do not burn
        aura = ssj_aura(body, t, noise)
        ys, xs = np.nonzero(body > 0.5)
        for _ in range(3 if len(ys) else 0):
            j = rng.integers(len(ys))
            sparks.append([float(xs[j]), float(ys[j]), rng.normal(0, 20), -rng.uniform(95, 200), rng.uniform(0.2, 0.45)])
        sl = np.zeros((CELL_H, CELL_W), np.float32)
        keep = []
        for sp in sparks:
            sp[0] += sp[2] * dt; sp[1] += sp[3] * dt; sp[4] -= dt
            if sp[4] > 0 and 0 <= sp[0] < CELL_W and 0 <= sp[1] < CELL_H:
                cv2.line(sl, (int(sp[0]), int(sp[1])), (int(sp[0] - sp[2] * 0.02), int(sp[1] - sp[3] * 0.02)),
                         min(1.0, sp[4] * 3), 1)
                keep.append(sp)
        sparks = keep
        # emission (additive light) behind the body
        e = (glow(aura, 1.25)[..., None] * ORANGE * 0.6 + glow(aura, 2)[..., None] * GOLD * 1.1
             + glow(aura, 1)[..., None] * GOLD_HI * 0.5 + glow(body, 6)[..., None] * GOLD * 0.5
             + glow(white, 3)[..., None] * GOLD * 1.4 + glow(white, 8)[..., None] * ORANGE * 0.7
             + glow(sl, 0.6)[..., None] * GOLD_HI * 1.4 + glow(sl, 2.5)[..., None] * GOLD * 1.0)
        ea = np.clip(e.max(-1), 0, 1)
        ec = np.where(ea[..., None] > 1e-3, np.clip(e / np.maximum(ea[..., None], 1e-3), 0, 1), 0)
        # dark-amber under-layer: the aura reads on bright grass too
        ua = np.clip(aura * 0.25 + glow(body, 5) * 0.15, 0, 1)
        prem = DEEP * ua[..., None]
        a = ua
        prem = ec * ea[..., None] + prem * (1 - ea[..., None]); a = ea + a * (1 - ea)
        sa = fr[..., 3:]
        prem = fr[..., :3] * sa + prem * (1 - sa); a = sa[..., 0] + a * (1 - sa[..., 0])
        rgb = np.where(a[..., None] > 1e-3, prem / np.maximum(a[..., None], 1e-3), 0)
        out.append((np.clip(np.dstack([rgb, a]), 0, 1) * 255).astype(np.uint8))
    return out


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
        cells = [to_cell(sheets[sh][0][idx], sheets[sh][1], sheets[sh][2]) for sh, idx in picks]
        if anim in GOLDEN:
            cells = golden_row(cells, 11 + row)
        for i, (sh, idx) in enumerate(picks):
            fr, scale, anchor = sheets[sh]
            atlas[row * CELL_H:(row + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = cells[i]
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
