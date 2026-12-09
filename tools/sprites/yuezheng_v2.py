"""Yue Zheng rework (user 2026-12-09, iloveimg-compressed_34.zip): painted character atlas.

python3 -I tools/sprites/yuezheng_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/YueZheng (user-supplied, never modified). The old pixel atlas (tools/sprites/yuezheng.py)
is replaced; the old VFX strips (yuezheng_s1/s2/ult.py, fx-yuezheng-*.png) are kept and re-timed in sprites.ts.
No new portrait / banner / icons / cut-in in this set: the old ones stay.

Sources (palette PNG, cells in reading order, every sheet faces right):
  idle.png           512 · 8 × 7 · 55-frame loop (F54 ≈ F0)
  run.png            512 · 8 × 6 · 48 frames, one stride = F0–F16 (F17 ≈ F0) — drawn without sword and shield
  hurt.png           512 · 8 × 7 · flinch F4–F12 → settle
  death.png          512 · 8 × 7 · drawn ~2× larger, no weapons: stagger → fall F14–F15 → kneel → collapse F36–F40
  basic_attack.png  1024 · 8 × 7 · stance → wind-up F9–F14 → swing F15–F17 (painted arc) → thrust F18–F25 → swing
                     F26–F27 → stance
  skill1.png        1024 · 8 × 7 · brace F8–F13 → shield thrust F14–F16 → shield out, painted streak F17–F20 → held →
                     back to the upright stance F40–F55
  skill2.png        1024 · 8 × 7 · stance → wind-up F9–F11 → shield bash F12, painted burst F13–F19 → held → stance
  ultimate.png       512 · 8 × 7 · shield raised overhead F4–F13 → slam F14 → planted F15–F39 → rise F40–F47

The painted arcs / streak / burst sit on the blade and shield, so those frames are skipped (the old VFX draw the
flash): basic F15–F17 / F26–F27, S1 F16–F20, S2 F13–F19. Scale into idle space (SIFT vs idle F0, cross-checked sheet to sheet): run 0.67 · death 0.54 · basic 0.85 ·
s1 0.714 · s2 0.822 · hurt / ult 1.0. Feet of each sheet's first frame on the cell root; run: ground = the stride's
lowest foot, x = under the head with idle's head-over-feet offset.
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
BODY = 78            # the old Yue Zheng idle body (crown → feet)
IDLE_BODY = 223      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 0.67), 'hurt': ('hurt.png', 512, 1.0),
    'death': ('death.png', 512, 0.54), 'atk': ('basic_attack.png', 1024, 0.85), 's1': ('skill1.png', 1024, 0.714),
    's2': ('skill2.png', 1024, 0.822), 'ult': ('ultimate.png', 512, 1.0),
}
# the painted arcs / streak / burst overlap the blade and shield, so those frames are skipped (the old VFX draw the
# flash); frames with loose painted specks keep only their largest component
SPECKS = {'s2': set(range(18, 24)), 's1': {21, 22}}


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


def feet(im):
    a = im[:, :, 3] > 40
    y1 = np.nonzero(a.any(1))[0].max()
    xs = np.nonzero(a[y1 - 6:y1 + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2, y1


def head_x(im):
    ys, xs = np.nonzero(im[:, :, 3] > 40)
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
    r = Row(); r.each('idle', range(0, 54, 3), 120); out['idle'] = (r, {})
    r = Row(); r.each('run', range(17), 45); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 4, 5, 6, 7, 8, 9, 10, 12, 14, 18, 24, 32, 44), 35); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 2, 4, 6, 8, 10, 11, 12, 13, 14, 15, 16, 18, 22, 28, 34, 35, 36, 37, 38, 39, 40,
                                42, 44, 48, 55), 60); out['die'] = (r, {})
    # basic: wind-up → thrust F18 = damage (0.22 s) → pull back → stance
    r = Row(); r.each('atk', (0, 6, 10, 12, 13, 14, 18, 19, 20, 22, 24, 25, 28, 30, 33, 37, 42, 48, 55), 34)
    out['attack'] = (r, {'DAMAGE': r.at(r.t('atk', 18)), 'RECOVERY_START': r.at(r.t('atk', 24))})
    # S1 Iron Wall Taunt: brace → shield thrust (VFX F15) → shield out F21 = taunt → held → stance
    r = Row()
    r.each('s1', (0, 4, 8, 10, 12, 13, 14, 15), 34)
    r.each('s1', (21, 22, 24, 26, 28, 30, 32, 34, 36), 45)
    r.each('s1', (40, 42, 44, 46, 48, 52, 55), 34)
    out['skill'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(r.t('s1', 14)), 'SKILL_ACTIVATE': r.at(r.t('s1', 15)),
                        'VFX_SPAWN': r.at(r.t('s1', 15)), 'DAMAGE': r.at(r.t('s1', 21)), 'IMPACT': r.at(r.t('s1', 21)),
                        'RECOVERY_START': r.at(r.t('s1', 40))})
    # S2 Tiger Gate Ram: stance → wind-up → bash (VFX F11, shield out F20 = contact: damage + interrupt + knockback) → stance
    r = Row()
    r.each('s2', (0, 5, 9, 10), 40)
    r.each('s2', (11, 12), 60)
    r.each('s2', (20, 21, 22, 23, 24, 26, 28, 30, 31), 40)
    out['skill2'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(r.t('s2', 10)), 'STRIKE_START': r.at(r.t('s2', 11)),
                         'VFX_SPAWN': r.at(r.t('s2', 11)), 'DAMAGE': r.at(r.t('s2', 20)), 'IMPACT': r.at(r.t('s2', 20)),
                         'RECOVERY_START': r.at(r.t('s2', 24))})
    # Ult Mountain Seal Bastion: shield up (charge from 0.40 s) → overhead held → slam → contact F15 = master sync
    r = Row()
    r.run('ult', (0, 2, 3), 400)
    r.run('ult', range(4, 14), 1000)
    r.run('ult', (14,), 50)
    r.each('ult', (15, 16, 20, 24, 28, 32, 36, 39), 50)
    r.each('ult', (40, 42, 44, 46, 48, 55), 40)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(400), 'CHARGE_PEAK': r.at(800), 'STRIKE_START': r.at(1400),
                      'DAMAGE': r.at(r.t('ult', 15)), 'IMPACT': r.at(r.t('ult', 15)), 'RECOVERY_START': r.at(r.t('ult', 40))})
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
    src = Path(args[0] if args else 'assets/heroes/YueZheng')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    off = ref['idle'][1] - head_x(S['idle'][0])
    ref['run'] = (SHEETS['run'][2], head_x(S['run'][0]) + off / SHEETS['run'][2], max(feet(f)[1] for f in S['run'][:17]))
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-yuezheng.png', optimize=True)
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
