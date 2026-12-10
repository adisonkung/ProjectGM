"""Mirelle rework (user 2026-12-10, iloveimg-compressed_39.zip): painted character atlas.

python3 tools/sprites/mirelle_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/MirelleV2 (user-supplied, never modified). The old pixel atlas (tools/sprites/mirelle.py)
is replaced; mirelle_s1/s2/ult.py and mirelle_vfx.py still own the VFX strips. No portrait / banner / icons in this set.

Sources (palette PNG, 8 × 5 or 8 × 7 cells in reading order, every sheet faces right, she carries a grimoire):
  idle.png          512 · 33-frame loop
  run.png           512 · F0–F7 = one stride (F8 ≈ F0)
  hurt.png          512 · stand → recoil F14–F33 → stand
  death.png         512 · stand → fall F14–F15 → kneel → collapse F44–F47 → lie
  basic_attack.png  512 · open the book F0–F13 → point F19 → holds the point (played backwards to come down)
  skill1.png        512 · raise the hand F10–F22 → throw forward F26 → back to stance F52
  skill2.png        512 · book thrust forward F28 → hand raised F40 → holds (played backwards to come down)
  ultimate.png     1024 · the book floats up with the raised hand, at the top F40 → holds (played backwards)
Scale into idle space (SIFT vs idle F0): run 0.95 · hurt 0.542 · death 0.47 · basic / S1 / S2 1.0 · Ult 0.75.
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
BODY = 78            # idle body (crown → feet)
IDLE_BODY = 200      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 0.95), 'hurt': ('hurt.png', 512, 0.542),
    'death': ('death.png', 512, 0.47), 'atk': ('basic_attack.png', 512, 1.0), 's1': ('skill1.png', 512, 1.0),
    's2': ('skill2.png', 512, 1.0), 'ult': ('ultimate.png', 1024, 0.75),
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
    r = Row(); r.each('idle', range(0, 32, 2), 140); out['idle'] = (r, {})
    r = Row(); r.each('run', range(8), 75); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 38, 44), 30); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 4, 8, 12, 13, 14, 15, 16, 18, 22, 28, 34, 40, 42, 43, 44, 45, 46, 47, 50, 55), 60)
    out['die'] = (r, {})
    # basic, old timeline in ms: crystal 340 · recovery 425 · end 595
    r = Row()
    r.run('atk', (0, 2, 4, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18), 340)
    r.run('atk', (19, 20, 18, 16, 14, 12, 8, 4, 0), 255)
    out['attack'] = (r, {'PROJECTILE_SPAWN': r.at(340), 'DAMAGE': r.at(340), 'RECOVERY_START': r.at(425)})
    # S1 Frost Needle, old timeline in ms: needle 500 · recovery 665 · end 900
    r = Row()
    r.run('s1', (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 23, 24, 25), 500)
    r.run('s1', (26, 27, 28, 30, 32, 34, 36, 40, 44, 48, 52), 400)
    out['skill'] = (r, {'CAST_START': 0, 'PROJECTILE_SPAWN': r.at(500), 'DAMAGE': r.at(500), 'IMPACT': r.at(500),
                        'RECOVERY_START': r.at(665)})
    # S2 Glassbind, old timeline in ms: activate 1000 · recovery 1360 · end 1800
    r = Row()
    r.run('s2', (0, 3, 6, 9, 12, 15, 18, 20, 22), 520)
    r.run('s2', (23, 24, 25, 26, 27, 28), 230)
    r.run('s2', (30, 32, 34, 36, 38), 250)
    r.run('s2', (40, 43, 46, 49, 52, 55), 360)
    r.run('s2', (50, 44, 38, 34, 30, 27, 24, 20, 12, 0), 440)
    out['skill2'] = (r, {'CAST_START': 0, 'SKILL_ACTIVATE': r.at(1000), 'VFX_SPAWN': r.at(1000), 'DAMAGE': r.at(1000),
                         'IMPACT': r.at(1000), 'RECOVERY_START': r.at(1360)})
    # Ult Winterglass Field, old timeline in ms: charge 160 · activate 1200 · recovery 1490 · end 1800
    r = Row()
    r.run('ult', (0, 2, 4), 160)
    r.run('ult', range(6, 40, 2), 1040)
    r.run('ult', (40, 43, 46, 49, 52, 55), 290)
    r.run('ult', (44, 36, 28, 20, 12, 6, 0), 310)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(160), 'SKILL_ACTIVATE': r.at(1200),
                      'VFX_SPAWN': r.at(1200), 'DAMAGE': r.at(1200), 'RECOVERY_START': r.at(1490)})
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
    src = Path(args[0] if args else 'assets/heroes/MirelleV2')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    off = ref['idle'][1] - head_x(S['idle'][0])
    ref['run'] = (SHEETS['run'][2], head_x(S['run'][0]) + off / SHEETS['run'][2], max(feet(f)[1] for f in S['run'][:8]))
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-mirelle.png', optimize=True)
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
