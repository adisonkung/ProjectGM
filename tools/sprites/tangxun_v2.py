"""Tang Xun rework (user 2026-12-09, iloveimg-compressed_33.zip + the two Ult v2 sheets): painted character atlas.

python3 -I tools/sprites/tangxun_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/TangXun (user-supplied, never modified). The old pixel atlas (tools/sprites/tangxun.py)
is replaced; the old VFX strips (tangxun_s1/s2/ult.py, fx-tangxun-*.png) are kept and re-timed in sprites.ts.

Sources (palette PNG, 512 cells, reading order, every sheet faces right, same camera):
  idle.png          8 × 4 · 32-frame breathing loop (F31 ≈ F0)
  run.png           8 × 4 · 31 frames, one full stride = F0–F15
  hurt.png          8 × 7 · hit F11 → bent back F16–F35 → straighten F36–F47
  death.png         8 × 7 · stagger → collapse F15 → kneel F17–F39 → fall F40–F46 → lie still
  basic_attack.png  8 × 7 · wind-up F8–F11 → throw, arm out F13 → held → arm down F40–F47
  skill1.png        8 × 4 · 27 frames: draw F10–F15 → arm forward, blade in hand F16–F26 (the sheet ends there)
  skill2.png        8 × 7 · 51 frames: three throws, arm out F11 / F24 / F34 → arm down F40–F50
  ult-v2/ult_cross.webp, ult-v2/ult_spread_press.webp (250 cells) · the approved v7 timeline
  (docs/timelines/tangxun/ult-v2-sync.md)

User 2026-12-09: basic attack, S1 and S2 fast; S1 holds its last frame a moment, then the knife leaves.
One scale per sheet: the standing F0 body → 78 px (the old Tang Xun idle body). Feet of F0 on the cell root.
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
BODY = 78


def cells(path: Path, cell: int) -> list:
    a = np.array(Image.open(path).convert('RGBA'))
    return [a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            for r in range(a.shape[0] // cell) for c in range(a.shape[1] // cell)]


def bbox(im):
    ys, xs = np.nonzero(im[:, :, 3] > 40)
    return xs.min(), ys.min(), xs.max(), ys.max()


def feet(im):
    a = im[:, :, 3] > 40
    y1 = np.nonzero(a.any(1))[0].max()
    xs = np.nonzero(a[y1 - 6:y1 + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2, y1


def head_x(im):
    a = im[:, :, 3] > 40
    ys, xs = np.nonzero(a)
    top = ys < ys.min() + 0.2 * (ys.max() - ys.min())
    return float(np.median(xs[top]))


SHEETS = {  # key → (file, cell)
    'idle': ('idle.png', 512), 'run': ('run.png', 512), 'hurt': ('hurt.png', 512), 'death': ('death.png', 512),
    'atk': ('basic_attack.png', 512), 's1': ('skill1.png', 512), 's2': ('skill2.png', 512),
    '13': ('ult-v2/ult_cross.webp', 250), '12': ('ult-v2/ult_spread_press.webp', 250),
}


class Row:
    """a clip built from timed picks: unique cells, seq, steps (ms, cumulative rounding) and event times"""

    def __init__(self):
        self.picks, self.dur = [], []

    def run(self, sheet, frames, total):
        for f in frames:
            self.picks.append((sheet, f))
            self.dur.append(total / len(frames))

    def each(self, sheet, frames, ms):
        self.run(sheet, frames, ms * len(frames))

    def build(self):
        uniq = list(dict.fromkeys(self.picks))
        idx = {u: n for n, u in enumerate(uniq)}
        c = [round(x) for x in itertools.accumulate(self.dur)]
        steps = [b - a for a, b in zip([0] + c[:-1], c)]
        return uniq, [idx[p] for p in self.picks], steps

    def at(self, t):
        acc = 0
        for i, s in enumerate(self.dur):
            if t < acc + s - 1e-6:
                return round(i + (t - acc) / s, 3)
            acc += s
        return float(len(self.dur))


def rows():
    out = {}
    r = Row(); r.each('idle', range(0, 32, 2), 130); out['idle'] = (r, {})
    r = Row(); r.each('run', range(16), 45); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 11, 12, 13, 14, 15, 18, 26, 34, 37, 39, 41, 43, 46), 35); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 6, 10, 12, 13, 14, 15, 16, 17, 19, 22, 28, 34, 38, 40, 41, 42, 43, 44, 45, 46, 47,
                                50, 55), 65); out['die'] = (r, {})
    # basic: quick wind-up → arm out F13 = the knife leaves (DAMAGE, 0.22 s) → held → arm down
    r = Row(); r.each('atk', (0, 5, 8, 10, 11, 12, 13, 14, 16, 20, 30, 38, 41, 43, 45, 48, 55), 37)
    out['attack'] = (r, {'DAMAGE': r.at(6 * 37), 'RECOVERY_START': r.at(10 * 37)})
    # S1 Piercing Fang: fast draw → arm forward → last frame F26 held 0.28 s → release (DAMAGE) → back to idle
    r = Row()
    r.each('s1', (0, 6, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 24), 32)
    hold = sum(r.dur)
    r.run('s1', (26,), 280)
    rel = sum(r.dur)
    r.run('s1', (26,), 60)
    r.each('s1', (22, 18, 14, 11, 6, 0), 35)
    out['skill'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(8 * 32), 'STRIKE_START': r.at(hold),
                        'DAMAGE': r.at(rel), 'RECOVERY_START': r.at(rel + 60)})
    # S2 Severing Chain: three fast throws, arm out F11 / F24 / F34 = the three DAMAGE events
    picks = (0, 4, 6, 7, 8, 9, 10, 11, 13, 16, 19, 21, 22, 23, 24, 26, 28, 29, 30, 31, 32, 33, 34, 36, 38, 40, 42,
             44, 46, 48, 50)
    r = Row(); r.each('s2', picks, 33)
    t = lambda f: picks.index(f) * 33  # noqa: E731
    out['skill2'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(t(8)), 'STRIKE_START': [r.at(t(f)) for f in (9, 22, 32)],
                         'DAMAGE': [r.at(t(f)) for f in (11, 24, 34)], 'RECOVERY_START': r.at(t(38))})
    # Ult Heaven-Snaring Blade Array — approved v7 (docs/timelines/tangxun/ult-v2-sync.md), times in ms
    r = Row()
    r.run('13', (0, 8, 14, 18, 20, 22), 200)                         # quick cross 0–200
    r.run('13', range(24, 56), 1227 - 200)                          # crossed hold → throw 1227
    r.run('13', (22, 19, 16), 90)                                   # open 1227–1317
    d = (2529 - 1317) / 18                                          # even flow; palms meet (F18) on hit 1
    r.run('12', range(0, 19), 19 * d)
    r.run('12', (19, 20, 21, 20, 19, 20, 21, 20), 3223 - 1317 - 19 * d)  # press held through the hits + finisher
    r.run('13', (23, 16, 0), 3335 - 3223)                           # release → idle, total 3335
    dmg = [r.at(x) for x in (2529, 2606, 2682, 2759, 2951)]
    out['ult'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(192), 'CHARGE_START': r.at(345),
                      'CHARGE_PEAK': r.at(1150), 'VFX_SPAWN': r.at(1227), 'FINAL_ANTICIPATION': r.at(2836),
                      'STRIKE_START': r.at(2913), 'DAMAGE': dmg, 'IMPACT': dmg, 'RECOVERY_START': r.at(3258)})
    return out


def to_cell(im, s, fx, fy):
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
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opt = {k: sys.argv[sys.argv.index(k) + 1] for k in ('--json', '--preview') if k in sys.argv}
    args = [a for a in args if a not in opt.values()]
    src = Path(args[0] if args else 'assets/heroes/TangXun')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        x0, y0, x1, y1 = bbox(S[k][0])
        ref[k] = (BODY / (y1 - y0 + 1), *feet(S[k][0]))
    # run: same camera as idle (its crouched F0 is shorter) → idle's scale, ground = the stride's lowest foot,
    # x = under the head with idle's head-over-feet offset
    si, fxi, _ = ref['idle']
    off = fxi - head_x(S['idle'][0])
    ref['run'] = (si, head_x(S['run'][0]) + off, max(feet(f)[1] for f in S['run'][:16]))
    R = rows()
    built = {a: (*r.build(), ev) for a, (r, ev) in R.items()}
    cols = max(len(u) for u, *_ in built.values())
    atlas = np.zeros((CH * len(built), CW * cols, 4), np.uint8)
    anims = {}
    for row, (anim, (uniq, seq, steps, ev)) in enumerate(built.items()):
        for n, (k, i) in enumerate(uniq):
            atlas[row * CH:(row + 1) * CH, n * CW:(n + 1) * CW] = to_cell(S[k][i], *ref[k])
        anims[anim] = {'row': row, 'frames': len(uniq), 'seq': seq, 'steps': steps, 'total': sum(steps),
                       'events': ev, 'source': [f'{k}:{i}' for k, i in uniq]}
    (public / 'sprites').mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-tangxun.png', optimize=True)
    for name, dest, limit in (('portrait.png', 'portraits/tangxun.webp', 768), ('banner.png', 'banners/tangxun.webp', 1600)):
        im = Image.open(src / name).convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        im.save(public / dest, 'WEBP', quality=94, method=6)
    report = {'cols': cols, 'cell': [CW, CH], 'root': list(ROOT), 'scales': {k: round(v[0], 5) for k, v in ref.items()},
              'anims': anims, 'sources': hashes}
    if '--json' in opt:
        Path(opt['--json']).write_text(json.dumps(report, indent=1))
    if '--preview' in opt:
        bg = Image.new('RGBA', (atlas.shape[1], atlas.shape[0]), (70, 74, 86, 255))
        bg.alpha_composite(Image.fromarray(atlas))
        d = ImageDraw.Draw(bg)
        for r in range(len(built)):
            d.line([(0, r * CH + ROOT[1]), (bg.width, r * CH + ROOT[1])], fill=(90, 200, 90, 255))
        bg.convert('RGB').resize((bg.width // 3, bg.height // 3)).save(opt['--preview'])
    print(json.dumps({'cols': cols, 'scales': report['scales'],
                      'rows': {a: [v['frames'], v['total']] for a, v in anims.items()}}))


if __name__ == '__main__':
    main()
