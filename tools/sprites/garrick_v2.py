"""Garrick rework (user 2026-12-10, iloveimg-compressed_37.zip): painted character atlas.

python3 tools/sprites/garrick_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/GarrickV2 (user-supplied, never modified). The old pixel atlas (tools/sprites/garrick.py)
is replaced; garrick_s1/s2/ult.py still own the VFX strips. No portrait / banner / icons / cut-in in this set.

Sources (palette PNG, cells in reading order, every sheet faces right):
  idle.png          512 · 8 × 7 · 55-frame loop
  run.png           512 · 8 × 6 · 47 frames, two strides = F0–F31 (F32 ≈ F0)
  hurt.png          512 · 8 × 7 · stand F0–F11 → flinch F12 → bent F13–F39 → recover F40–F55
  death.png         512 · 8 × 7 · stand F0–F12 → stagger F13 → kneel F16–F41 → collapse F42–F47 → lie
  baic_attack.png   400 · 5 × 5 · 22 frames (hammer fixed earlier this session): raise F0–F7 → swing forward F8 (hit)
                     → held F9–F15 → back to the stance F16–F21
  skill1.png        512 · 8 × 7 · raise the hammer upright F0–F12 → held F12–F35 → lower F36–F55
  skill2.png       1024 · 8 × 7 · raise F0–F13 → slam F14–F15 (painted dust) → dust F16–F29 → rise F30–F39
  ultimate.png      512 · 8 × 7 · hammer across F0–F4 → raise F5–F9 → held overhead F10–F55
Scale into idle space (SIFT vs idle F0; death = standing height, the side view has no SIFT match):
run 1.136 · hurt 1.29 · death 1.6 · basic 3.12 · S1 0.926 · S2 1.24 · Ult 1.39.
"""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

CW, CH = 260, 170
ROOT = (130, 155)
BODY = 80            # the old Garrick idle body (crown → feet)
IDLE_BODY = 395      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 1.136), 'hurt': ('hurt.png', 512, 1.29),
    'death': ('death.png', 512, 1.6), 'atk': ('baic_attack.png', 400, 3.12), 's1': ('skill1.png', 512, 0.926),
    's2': ('skill2.png', 1024, 1.24), 'ult': ('ultimate.png', 512, 1.39),
}
SPECKS = {}


def cells(path: Path, cell: int) -> list:
    a = np.array(Image.open(path).convert('RGBA'))
    return [a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            for r in range(a.shape[0] // cell) for c in range(a.shape[1] // cell)]


def body_only(f: np.ndarray) -> np.ndarray:
    f = f.copy()
    m = cv2.dilate((f[..., 3] > 20).astype(np.uint8), np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 2:
        f[..., 3][lab != 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))] = 0
    return f


def solid(im):
    """opaque body mask (the hammer never sits below the boots in the reference frames)"""
    return im[:, :, 3] > 40


def feet(im):
    a = solid(im)
    y1 = np.nonzero(a.any(1))[0].max()
    xs = np.nonzero(a[y1 - 6:y1 + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2, y1


def head_x(im):
    ys, xs = np.nonzero(solid(im))
    top = ys < ys.min() + 0.2 * (ys.max() - ys.min())
    return float(np.median(xs[top]))


class Row:
    def __init__(self):
        self.picks, self.dur = [], []

    def run(self, sheet, frames, total):
        for f in frames:
            self.picks.append((sheet, f))
            self.dur.append(total / len(frames))

    def each(self, sheet, frames, ms):
        self.run(sheet, frames, ms * len(frames))

    def t(self, sheet, frame):
        """start time (ms) of the first pick of this frame"""
        return sum(self.dur[:self.picks.index((sheet, frame))])

    def build(self):
        uniq = list(dict.fromkeys(self.picks))
        idx = {u: n for n, u in enumerate(uniq)}
        c = [round(x) for x in itertools.accumulate(self.dur)]
        return uniq, [idx[p] for p in self.picks], [b - a for a, b in zip([0] + c[:-1], c)]

    def at(self, t):
        acc = 0
        for i, s in enumerate(self.dur):
            if t < acc + s - 1e-6:
                return round(i + (t - acc) / s, 3)
            acc += s
        return float(len(self.dur))


def rows():
    out = {}
    r = Row(); r.each('idle', range(0, 54, 2), 120); out['idle'] = (r, {})
    r = Row(); r.each('run', range(32), 30); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 12, 13, 14, 15, 17, 20, 24, 28, 32, 36, 40, 44, 48, 52), 30); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 4, 8, 11, 12, 13, 14, 15, 16, 18, 20, 24, 28, 32, 36, 40, 41, 42, 43, 44, 45, 46,
                                47), 45); out['die'] = (r, {})
    # basic: raise → swing forward = the hit at F8, 0.34 s (as before) → held → stance; 0.64 s
    r = Row()
    r.run('atk', range(8), 340)
    r.run('atk', (8, 9, 10, 11, 12, 13, 14, 15), 160)
    r.run('atk', range(16, 22), 140)
    out['attack'] = (r, {'DAMAGE': r.at(340), 'RECOVERY_START': r.at(500)})
    # S1 Brace for Impact, old timeline in ms: strike 300 · VFX 333 · activation 500 · recovery 833 · end 1100
    r = Row()
    r.run('s1', (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12), 500)
    r.run('s1', (14, 17, 20, 23, 26, 29, 32, 35), 333)
    r.run('s1', (37, 39, 41, 43, 45, 47, 49, 51, 53, 55), 267)
    out['skill'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(200), 'STRIKE_START': r.at(300),
                        'VFX_SPAWN': r.at(333), 'SKILL_ACTIVATE': r.at(500), 'DAMAGE': r.at(500),
                        'RECOVERY_START': r.at(833)})
    # S2 Hammerfall, old timeline in ms: anticipation 167 · strike / VFX 400 · contact 517 · recovery 617
    r = Row()
    r.run('s2', (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13), 400)
    r.run('s2', (14,), 117)
    r.run('s2', (15, 16, 17, 18, 19, 20, 22, 24, 26, 28), 300)
    r.run('s2', (30, 31, 32, 33, 34, 35, 36, 37, 38, 39), 200)
    out['skill2'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(167), 'STRIKE_START': r.at(400),
                         'VFX_SPAWN': r.at(400), 'DAMAGE': r.at(517), 'IMPACT': r.at(517),
                         'RECOVERY_START': r.at(617)})
    # Ult Hold the Gate, old timeline in ms: charge / VFX 300 · peak 600 · activation 800 · recovery 1200 · end 1600;
    # the raise is played backwards to come down to the stance
    r = Row()
    r.run('ult', (0,), 100)
    r.run('ult', (1, 2, 3, 4, 5, 6, 7, 8, 9), 500)
    r.run('ult', (10, 14, 18, 22, 26, 30, 34, 38, 42, 46), 600)
    r.run('ult', (9, 8, 7, 6, 5, 4, 3, 2, 1, 0), 400)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(300), 'VFX_SPAWN': r.at(300), 'CHARGE_PEAK': r.at(600),
                      'SKILL_ACTIVATE': r.at(800), 'DAMAGE': r.at(800), 'RECOVERY_START': r.at(1200)})
    return out


def to_cell(im, s, fx, fy):
    s *= K
    f = im.astype(np.float32) / 255
    f[:, :, :3] *= f[:, :, 3:4]
    n = int(round(im.shape[0] * s))
    r = cv2.resize(f, (n, n), interpolation=cv2.INTER_AREA)
    out = np.zeros((CH, CW, 4), np.float32)
    ox, oy = int(round(ROOT[0] - fx * s)), int(round(ROOT[1] - fy * s))
    xa, ya, xb, yb = max(0, ox), max(0, oy), min(CW, ox + n), min(CH, oy + n)
    out[ya:yb, xa:xb] = r[ya - oy:yb - oy, xa - ox:xb - ox]
    a = out[:, :, 3:4]
    out[:, :, :3] = np.where(a > 1e-4, out[:, :, :3] / np.maximum(a, 1e-4), 0)
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)


def main():
    opt = {k: sys.argv[sys.argv.index(k) + 1] for k in ('--json', '--preview') if k in sys.argv}
    args = [a for a in sys.argv[1:] if not a.startswith('--') and a not in opt.values()]
    src = Path(args[0] if args else 'assets/heroes/GarrickV2')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    off = ref['idle'][1] - head_x(S['idle'][0])
    ref['run'] = (SHEETS['run'][2], head_x(S['run'][0]) + off / SHEETS['run'][2], max(feet(f)[1] for f in S['run'][:32]))
    built = {a: (*r.build(), ev) for a, (r, ev) in rows().items()}
    cols = max(len(u) for u, *_ in built.values())
    atlas = np.zeros((CH * len(built), CW * cols, 4), np.uint8)
    anims = {}
    for row, (anim, (uniq, seq, steps, ev)) in enumerate(built.items()):
        for n, (k, i) in enumerate(uniq):
            fr = body_only(S[k][i]) if i in SPECKS.get(k, ()) else S[k][i]
            atlas[row * CH:(row + 1) * CH, n * CW:(n + 1) * CW] = to_cell(fr, *ref[k])
        anims[anim] = {'row': row, 'frames': len(uniq), 'seq': seq, 'steps': steps, 'total': sum(steps),
                       'events': ev, 'source': [f'{k}:{i}' for k, i in uniq]}
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-garrick.png', optimize=True)
    report = {'cols': cols, 'cell': [CW, CH], 'root': list(ROOT), 'k': round(K, 5), 'anims': anims, 'sources': hashes}
    if '--json' in opt:
        Path(opt['--json']).write_text(json.dumps(report, indent=1))
    if '--preview' in opt:
        bg = Image.new('RGBA', (atlas.shape[1], atlas.shape[0]), (70, 74, 86, 255))
        bg.alpha_composite(Image.fromarray(atlas))
        d = ImageDraw.Draw(bg)
        for r in range(len(built)):
            d.line([(0, r * CH + ROOT[1]), (bg.width, r * CH + ROOT[1])], fill=(90, 200, 90, 255))
        bg.convert('RGB').save(opt['--preview'])
    print(json.dumps({'cols': cols, 'rows': {a: [v['frames'], v['total']] for a, v in anims.items()}}))


if __name__ == '__main__':
    main()
