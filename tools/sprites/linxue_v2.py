"""Lin Xue rework (user 2026-12-10, iloveimg-compressed_35.zip): painted character atlas + portrait / banner.

python3 -I tools/sprites/linxue_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/LinXue (user-supplied, never modified). The old pixel atlas (tools/sprites/linxue.py)
is replaced; the old VFX strips (linxue_s1/s2/ult.py, fx-linxue-*.png) are kept and the clips keep their old timeline
(event times in ms are the same as before), so the VFX stay in sync. Skill icons stay; the cut-in is exported by
tools/ui/export_bailong_cutin.py.

Sources (palette PNG, 512 px cells in reading order, every sheet faces right):
  idle.png          8 × 7 · 54-frame loop (F53 ≈ F0)
  run.png           8 × 6 · 45 frames, two strides = F0–F26 (F27 ≈ F0)
  hurt.png          8 × 7 · flinch F12–F30 → settle
  death.png         8 × 7 · drawn ~1.7× larger: stagger → fall F14–F15 → kneel → collapse F37–F42
  basic_attack.png  8 × 7 · raise F15–F21 → staff points forward F23 (release) → held (no return: played back)
  skill1.png        8 × 7 · lotus raised F16–F20 → held (no return: played back)
  skill2.png        8 × 7 · staff thrust forward F16–F20 → held → back to the stance F42–F53
  ultimate.png      8 × 7 · drawn ~1.5× larger: staff planted, arms spread F20–F24 → raised F28–F30 → held to F55

Ultimate (user): the old Ult lasts 2.40 s and this motion is shorter, so the staff-planted, arms-raised frame (F30) is
held still (no loop) until the recovery, which plays the raise back quickly.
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
BODY = 80            # the old Lin Xue idle body (crown → feet)
IDLE_BODY = 192      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 1.0), 'hurt': ('hurt.png', 512, 1.0),
    'death': ('death.png', 512, 0.598), 'atk': ('basic_attack.png', 512, 1.0), 's1': ('skill1.png', 512, 1.0),
    's2': ('skill2.png', 512, 1.0), 'ult': ('ultimate.png', 512, 0.646),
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
    r = Row(); r.each('run', range(27), 40); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 12, 13, 14, 15, 16, 18, 20, 22, 26, 30, 34, 38, 44), 35); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 2, 4, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 24, 28, 32, 36, 37, 38, 39, 40,
                                41, 42, 44, 48, 55), 60); out['die'] = (r, {})
    # basic: raise → staff points forward F23 = lotus released (0.25 s, as before) → held → played back to the stance
    r = Row()
    r.run('atk', (0, 6, 12, 15, 17, 19, 21, 22), 252)
    r.each('atk', (23, 24, 26), 40)
    r.each('atk', (21, 19, 17, 15, 12, 6, 0), 26)
    out['attack'] = (r, {'DAMAGE': r.at(r.t('atk', 23)), 'RECOVERY_START': r.at(r.t('atk', 26) + 40)})
    # S1 Lotus Prayer, old timeline in ms: peak 234 · release 301 · activate 367 · VFX 400 · heals 417 / 517 · recovery
    # 600 · end 750 — the lotus is up from F20 (400 ms), held, then the raise is played back
    r = Row()
    r.run('s1', (0, 4, 8, 12, 14, 15, 16, 17, 18, 19), 400)
    r.run('s1', (20, 22, 24), 200)
    r.run('s1', (19, 17, 15, 12, 6, 0), 150)
    out['skill'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(234), 'STRIKE_START': r.at(301),
                        'SKILL_ACTIVATE': r.at(367), 'VFX_SPAWN': r.at(400), 'DAMAGE': [r.at(417), r.at(517)],
                        'RECOVERY_START': r.at(600)})
    # S2 Spirit Mend, old timeline in ms: release 167 · peak 284 · activate / VFX 334 · cleanse 501 · heal 634 · guard
    # 801 · recovery 901 · end 1050 — staff forward from F20 (334 ms), held, back to the stance F42–F53
    r = Row()
    r.run('s2', (0, 4, 8, 12, 14, 15, 16, 17, 18, 19), 334)
    r.run('s2', range(20, 42, 2), 567)
    r.run('s2', (42, 44, 46, 48, 50, 53), 149)
    out['skill2'] = (r, {'CAST_START': 0, 'STRIKE_START': r.at(167), 'ANTICIPATION_PEAK': r.at(284),
                         'SKILL_ACTIVATE': r.at(334), 'VFX_SPAWN': r.at(334),
                         'DAMAGE': [r.at(501), r.at(634), r.at(801)], 'RECOVERY_START': r.at(901)})
    # Ult Returning Spring Rite, old timeline in ms: charge 299 · peak 866 · final anticipation 999 · release 1066 · main
    # VFX 1166 · heal 1533 · cleanse 1733 · revive 1900 · recovery 2233 · end 2400. Arms raised F30 at the release,
    # then that staff-planted frame is HELD (no loop) to the recovery, which plays the raise back
    r = Row()
    r.run('ult', range(0, 20, 2), 600)
    r.run('ult', range(20, 30), 466)
    r.run('ult', (30,), 1167)
    r.run('ult', (28, 25, 22, 20, 10, 0), 167)
    out['ult'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(133), 'CHARGE_START': r.at(299),
                      'CHARGE_PEAK': r.at(866), 'FINAL_ANTICIPATION': r.at(999), 'SKILL_ACTIVATE': r.at(1066),
                      'VFX_SPAWN': r.at(1166), 'DAMAGE': [r.at(1533), r.at(1733), r.at(1900)],
                      'RECOVERY_START': r.at(2233)})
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
    src = Path(args[0] if args else 'assets/heroes/LinXue')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    off = ref['idle'][1] - head_x(S['idle'][0])
    ref['run'] = (SHEETS['run'][2], head_x(S['run'][0]) + off / SHEETS['run'][2], max(feet(f)[1] for f in S['run'][:27]))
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-linxue.png', optimize=True)
    for name, dest, limit in (('portrait.png', 'portraits/linxue.webp', 768), ('banner.png', 'banners/linxue.webp', 1600)):
        im = Image.open(src / name).convert('RGB')
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        im.save(public / dest, 'WEBP', quality=94, method=6)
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
