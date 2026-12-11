"""Elira rework (user 2026-12-11, iloveimg-compressed-2.zip): painted character atlas + portrait / banner.

python3 tools/sprites/elira_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/EliraV2 (user-supplied, never modified). Replaces the old pixel atlas (tools/sprites/elira.py);
the el-* VFX strips stay. The cut-in (assets/ui/cutins/elira-cutin.png) goes through tools/ui/export_bailong_cutin.py.

Sources (palette PNG, 512 px cells in reading order, every sheet faces right, she carries a tall staff):
  idle.png          8 × 4 · 29-frame loop
  run.png           8 × 5 · F0–F7 = one stride (F8 ≈ F0)
  hurt.png          8 × 7 · guard pose F0–F17 → recoil F18–F38 → guard
  death.png         8 × 7 · stand → clutch F4–F12 → kneel F14–F38 → collapse F39–F47 → lie
  basic_attack.png  7 × 7 · raise the staff F0–F12 → point F13 → holds (played backwards to come down)
  skill1.png        8 × 7 · stand → staff drawn in, prayer F24 → holds
  skill2.png        8 × 7 · stand → hand forward F8–F15 → holds the staff
  ultimate.png      8 × 7 · stand → kneel F18–F23 → kneeling prayer holds
Scale into idle space (SIFT vs idle F0): run 1.9 · hurt 1.40 · death 1.074 · basic / S2 1.58 · S1 2.106 · Ult 2.085.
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
IDLE_BODY = 443      # idle F0 in a 512 cell (crown → feet)
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('idle.png', 512, 1.0), 'run': ('run.png', 512, 1.9), 'hurt': ('hurt.png', 512, 1.40),
    'death': ('death.png', 512, 1.074), 'atk': ('basic_attack.png', 512, 1.578), 's1': ('skill1.png', 512, 2.106),
    's2': ('skill2.png', 512, 1.58), 'ult': ('ultimate.png', 512, 2.085),
}
SPECKS = {}
# The painted sheets were coloured unevenly: attack / S1 / S2 read ~14 % brighter and more saturated than idle /
# run / hurt / death / Ult (user 2026-12-11). Every sheet is matched per channel (mean / std of its opaque F0 body,
# where all of them stand) to the average of the bright set, so every action has one tone.
TONE_REF = ('atk', 's1', 's2')


def tone_stats(f):
    rgb = f[..., :3][f[..., 3] > 200].astype(np.float32)
    return rgb.mean(0), rgb.std(0)


def tone_match(frames, src, dst):
    (mu, sd), (mt, st) = src, dst
    out = []
    for f in frames:
        g = f.copy()
        rgb = (g[..., :3].astype(np.float32) - mu) / np.maximum(sd, 1) * st + mt
        g[..., :3] = np.clip(rgb, 0, 255).round().astype(np.uint8)
        out.append(g)
    return out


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
    r = Row(); r.each('idle', range(0, 28, 2), 140); out['idle'] = (r, {})
    r = Row(); r.each('run', range(8), 75); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 42, 46, 52), 30); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 4, 8, 12, 13, 14, 15, 16, 18, 22, 28, 34, 38, 39, 40, 41, 42, 44, 47, 50, 55), 60)
    out['die'] = (r, {})
    # basic, old timeline in ms: light 340 · recovery 425 · end 595
    r = Row()
    r.run('atk', (0, 2, 4, 6, 8, 9, 10, 11, 12, 13), 340)
    r.run('atk', (14, 16, 13, 12, 10, 8, 6, 3, 0), 255)
    out['attack'] = (r, {'PROJECTILE_SPAWN': r.at(340), 'DAMAGE': r.at(340), 'RECOVERY_START': r.at(425)})
    # S1 Hearthlight Mend, old timeline in ms: vfx 167 · heal 500 · recovery 667 · end 833
    r = Row()
    r.run('s1', (0, 4, 8, 12), 167)
    r.run('s1', (16, 18, 19, 20, 21, 22, 23, 24), 333)
    r.run('s1', (28, 34), 167)
    r.run('s1', (22, 18, 12, 0), 166)
    out['skill'] = (r, {'CAST_START': 0, 'VFX_SPAWN': r.at(167), 'SKILL_ACTIVATE': r.at(500), 'DAMAGE': r.at(500),
                        'RECOVERY_START': r.at(667)})
    # S2 shield, old timeline in ms: shield 500 · recovery 667 · end 833
    r = Row()
    r.run('s2', (0, 2, 4, 6, 8, 10, 12, 14), 500)
    r.run('s2', (16, 20), 167)
    r.run('s2', (10, 6, 3, 0), 166)
    out['skill2'] = (r, {'CAST_START': 0, 'SKILL_ACTIVATE': r.at(500), 'DAMAGE': r.at(500), 'RECOVERY_START': r.at(667)})
    # Ult sanctuary, old timeline in ms: charge 83 · activate 500 · recovery 667 · end 833
    r = Row()
    r.run('ult', (0, 6), 83)
    r.run('ult', (12, 16, 18, 19, 20, 21, 22, 23), 417)
    r.run('ult', (26, 32), 167)
    r.run('ult', (21, 19, 16, 0), 166)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(83), 'SKILL_ACTIVATE': r.at(500), 'DAMAGE': r.at(500),
                      'RECOVERY_START': r.at(667)})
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
    src = Path(args[0] if args else 'assets/heroes/EliraV2')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
    stats = {k: tone_stats(S[k][0]) for k in S}
    target = tuple(np.mean([stats[k][j] for k in TONE_REF], 0) for j in (0, 1))
    for k in S:
        S[k] = tone_match(S[k], stats[k], target)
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-elira.png', optimize=True)
    for name, dest, limit in (('portrait.png', 'portraits/elira.webp', 768), ('banner.png', 'banners/elira.webp', 1600)):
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
