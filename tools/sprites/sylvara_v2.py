"""Sylvara rework (user 2026-12-10, iloveimg-compressed_38.zip): painted character atlas.

python3 tools/sprites/sylvara_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/SylvaraV2 (user-supplied, never modified). The old pixel atlas (tools/sprites/sylvara.py)
is replaced; sylvara_s1/s2/ult.py still own the VFX strips, sylvara_v2_vfx.py draws the new S1 / S2 charge layers.
No portrait / banner / icons / cut-in in this set: the old ones stay.

Sources (palette PNG, 8 × 7 cells in reading order, every sheet faces right):
  idle.png          512 · front three-quarter stance, 56-frame loop
  run.png           512 · F0–F15 = one stride (F16 ≈ F0)
  hurt.png          512 · stand F0–F9 → a painted log F10–F13 (skipped) → recoil F14–F17 → bent → recover F36–F47
  death.png         512 · stand F0–F10 → kneel F11–F38 → collapse F39–F47 → lie
  basic_attack.png 1024 · nock + draw F0–F28 → release F29 (the painted flying arrow is dropped) → recoil → stance
  skill1.png       1024 · byte-identical to basic_attack.png: S1 is re-timed slower and gets its own VFX
  skill2.png       1024 · kneel F0–F14 → deep draw held F14–F36 → release F37 → recoil → rise F46–F55
  ultimate.png     1024 · aim up F0–F30 → release F31 (the painted arrow flying up F31–F36 is dropped) → lower
Scale into idle space (SIFT vs hurt F0, the side-view stand; hurt itself = standing height vs idle F0):
run 2.14 · hurt 2.25 · death 1.07 · basic 2.04 · S2 1.50 · Ult 1.80.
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
BODY = 78            # the old Sylvara idle body (crown → feet)
IDLE_BODY = 472      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 2.14), 'hurt': ('hurt.png', 512, 2.25),
    'death': ('death.png', 512, 1.07), 'atk': ('basic_attack.png', 1024, 2.04),
    's2': ('skill2.png', 1024, 1.50), 'ult': ('ultimate.png', 1024, 1.80),
}
SPECKS = {'atk': (29,), 'ult': (31, 32, 33, 34, 35, 36)}   # frames whose painted flying arrow is dropped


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
    """opaque body mask"""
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
    r = Row(); r.each('idle', range(0, 56, 2), 120); out['idle'] = (r, {})
    r = Row(); r.each('run', range(16), 45); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 14, 15, 16, 17, 18, 20, 22, 26, 30, 34, 38, 42, 46), 35); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 4, 8, 11, 13, 15, 17, 19, 21, 24, 28, 32, 36, 39, 41, 42, 43, 44, 45, 46, 48, 52,
                                55), 60); out['die'] = (r, {})
    # basic, old timeline in ms: arrow 340 · recovery 425 · end 595
    r = Row()
    r.run('atk', range(0, 29, 2), 340)
    r.run('atk', (29, 30, 31, 32, 33, 34, 36, 38, 40, 44, 48, 52, 55), 255)
    out['attack'] = (r, {'PROJECTILE_SPAWN': r.at(340), 'DAMAGE': r.at(340), 'RECOVERY_START': r.at(425)})
    # S1 Emerald Piercer, old timeline in ms: arrow 500 · recovery 667 · end 833. Same source as the basic attack, so the
    # draw is held longer while the emerald charge gathers at the arrowhead
    r = Row()
    r.run('atk', range(0, 21, 2), 230)
    r.run('atk', range(21, 29), 270)
    r.run('atk', (29, 30, 31, 32, 33, 34, 36, 38, 40, 44, 48, 52, 55), 333)
    out['skill'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(120), 'CHARGE_PEAK': r.at(430),
                        'PROJECTILE_SPAWN': r.at(500), 'DAMAGE': r.at(500), 'IMPACT': r.at(500),
                        'RECOVERY_START': r.at(667)})
    # S2 Verdant Snare, old timeline in ms: arrow 333 · recovery 583 · end 833 — kneel, deep draw, release F37
    r = Row()
    r.run('s2', (0, 3, 6, 9, 12, 14, 17, 20, 23, 26, 29, 32, 34, 36), 333)
    r.run('s2', (37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 50, 52, 54, 55), 500)
    out['skill2'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(60), 'PROJECTILE_SPAWN': r.at(333),
                         'DAMAGE': r.at(333), 'IMPACT': r.at(333), 'RECOVERY_START': r.at(583)})
    # Ult Emerald Skyfall, old timeline in ms: charge 80 · arrow up 700 · field 1200 · end 1400
    r = Row()
    r.run('ult', (0,), 80)
    r.run('ult', range(1, 31, 2), 620)
    r.run('ult', (31, 32, 33, 34, 35, 36), 100)
    r.run('ult', range(37, 45), 400)
    r.run('ult', (46, 48, 50, 52, 55), 200)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(80), 'PROJECTILE_SPAWN': r.at(700),
                      'SKILL_ACTIVATE': r.at(1200), 'DAMAGE': r.at(1200), 'RECOVERY_START': r.at(1200)})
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
    src = Path(args[0] if args else 'assets/heroes/SylvaraV2')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    off = ref['idle'][1] - head_x(S['idle'][0])
    ref['run'] = (SHEETS['run'][2], head_x(S['run'][0]) + off / SHEETS['run'][2], max(feet(f)[1] for f in S['run'][:16]))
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-sylvara.png', optimize=True)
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
