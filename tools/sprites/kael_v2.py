"""Kael rework (user 2026-12-10, iloveimg-compressed_36.zip): painted character atlas.

python3 tools/sprites/kael_v2.py [source dir] [public dir] [--json out.json] [--preview out.png]
Default source: assets/heroes/KaelV2 (user-supplied, never modified; assets/heroes/Kael keeps the old pixel sources).
The old pixel atlas (tools/sprites/kael.py) is replaced. No portrait / banner / icons / cut-in in this set.

Sources (palette PNG, cells in reading order, every sheet faces right):
  Kael-idle.png      512 · 8 × 6 · 46-frame loop
  Kael-run.png       512 · 8 × 7 · 56 frames, two strides = F0–F31 (F32 ≈ F0)
  Kael-hurt.png      512 · 8 × 7 · flinch F15 → bent F16–F39 → upright F40–F47
  Kael-death.png     512 · 8 × 7 · stagger → kneel F22–F41 → collapse F42–F44
  basic_attack.png   400 · 5 × 5 · 22 frames: raise F0–F5 → cut F6–F7 (painted arc) → thrust held F8–F17 → stance
  Kael-skill1.png   1024 · 8 × 4 · 26 frames: raise F0–F7 → back F8–F13 → cut F14–F16 (painted arc) → stance
  kael_skill2_hd.png 1024 · 8 × 7 · cut 1 F14–F19 (painted arc) → rise F24–F31 → cut 2 F30–F39 (painted arc) → stance
  Kael-ultimate.png 1024 · 8 × 7 · ready → raise F10–F15 (charge, held) → slash 1 F16–F21 (painted arc) → back F22–F33
                     → slash 2, a full circle F34–F41 (the X wave leaves at F38) → stance F42–F55
The painted arcs stay (they are the slash trails). Scale into idle space (SIFT vs idle F0, cross-checked by the body
height and sheet to sheet): hurt 0.86 · death 0.87 · run 1.84 · basic 3.97 · S1 1.70 · S2 6.7 · Ult 1.69.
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
BODY = 78            # the old Kael idle body (crown → feet)
IDLE_BODY = 407      # idle F0 in a 512 cell
K = BODY / IDLE_BODY

SHEETS = {  # key → (file, cell, scale into idle space)
    'idle': ('Kael-idle.png', 512, 1.0), 'run': ('Kael-run.png', 512, 1.84), 'hurt': ('Kael-hurt.png', 512, 0.86),
    'death': ('Kael-death.png', 512, 0.87), 'atk': ('basic_attack.png', 400, 3.75), 's1': ('Kael-skill1.png', 1024, 1.70),
    's2': ('kael_skill2_hd.png', 1024, 1.6357), 'ult': ('Kael-ultimate.png', 1024, 1.69),
}
SPECKS = {}
# feet x measured on the old 250 px copy of the S2 sheet (124.5 × 1024/250): feet()'s 6 px toe band only catches
# one toe on the 1024 px sheet and would shift the whole row 21 px forward
FEET_X = {'s2': 509.95}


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
    """alpha mask without the silver blade (low saturation, bright): the sword tip can sit below the boots"""
    f = im.astype(np.float32) / 255
    mx, mn = f[..., :3].max(-1), f[..., :3].min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    return (im[:, :, 3] > 40) & ((sat > 0.25) | (mx < 0.35))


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
    r = Row(); r.each('idle', range(0, 46, 2), 120); out['idle'] = (r, {})
    r = Row(); r.each('run', range(32), 30); out['walk'] = (r, {})
    r = Row(); r.each('hurt', (0, 15, 16, 17, 19, 22, 26, 30, 34, 38, 40, 42, 44, 46), 32); out['hurt'] = (r, {})
    r = Row(); r.each('death', (0, 4, 8, 12, 16, 19, 20, 21, 22, 23, 24, 26, 30, 34, 38, 40, 41, 42, 43, 44, 46, 50,
                                55), 45); out['die'] = (r, {})
    # basic: raise → cut (painted arc) → the blade forward F8 = the hit at 0.24 s (as before) → held → stance; 0.56 s
    r = Row()
    r.run('atk', range(8), 240)
    r.run('atk', (8, 10, 12, 14, 16), 160)
    r.run('atk', (18, 19, 20, 21), 160)
    out['attack'] = (r, {'DAMAGE': r.at(240), 'RECOVERY_START': r.at(400)})
    # S1 Sundering Edge, old timeline in ms: strike / VFX 415 · hit 498 · recovery 664 · end 830 — the painted arc F15
    r = Row()
    r.run('s1', (0, 2, 4, 6, 7, 8, 9, 10, 11, 12, 13), 380)
    r.run('s1', (14,), 35)
    r.run('s1', (15, 16), 83)
    r.run('s1', (17,), 102)
    r.run('s1', range(18, 26), 230)
    out['skill'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(300), 'STRIKE_START': r.at(415),
                        'VFX_SPAWN': r.at(415), 'DAMAGE': r.at(498), 'IMPACT': r.at(498), 'RECOVERY_START': r.at(664)})
    # S2 Relentless Cross, old timeline in ms: hits 332 / 747 · recovery 996 · end 1170 — two painted cuts
    r = Row()
    r.run('s2', (0, 2, 4, 6, 8, 10, 12, 13, 14), 315)
    r.run('s2', (15, 16, 17, 18, 19), 155)
    r.run('s2', (20, 22, 24, 26, 28, 29, 30, 31), 260)
    r.run('s2', (32, 33, 34, 36, 38, 40, 42, 44, 46), 240)
    r.run('s2', (48, 50, 52, 54, 55), 200)
    out['skill2'] = (r, {'CAST_START': 0, 'ANTICIPATION_PEAK': r.at(250), 'STRIKE_START': [r.at(290), r.at(700)],
                         'DAMAGE': [r.at(332), r.at(747)], 'IMPACT': [r.at(332), r.at(747)],
                         'RECOVERY_START': r.at(996)})
    # Ult Ashen Rupture (user 2026-12-10): charge (sword raised F15, held) → slash 1 (painted arc) → slash 2, a full
    # circle: the blade passes the front at F38 = the X wave leaves (VFX_SPAWN) and the travelling damage starts
    r = Row()
    r.run('ult', (0,), 80)
    r.run('ult', (2, 4, 6, 8, 10, 11, 12, 13, 14), 270)
    r.run('ult', (15,), 450)
    r.run('ult', (16, 17), 70)
    r.run('ult', (18, 19, 20, 21), 160)
    r.run('ult', (22, 24, 26, 28, 30, 32, 33), 210)
    r.run('ult', (34, 35, 36, 37), 160)
    r.run('ult', (38, 39, 40, 41), 160)
    r.run('ult', (42, 43, 44, 45, 46, 47, 48, 50, 52, 55), 300)
    out['ult'] = (r, {'CAST_START': 0, 'CHARGE_START': r.at(r.t('ult', 12)), 'CHARGE_PEAK': r.at(r.t('ult', 15) + 300),
                      'STRIKE_START': [r.at(r.t('ult', 16)), r.at(r.t('ult', 34))],
                      'FINAL_ANTICIPATION': r.at(r.t('ult', 34)),
                      'VFX_SPAWN': r.at(r.t('ult', 38)), 'DAMAGE': r.at(r.t('ult', 38)),
                      'RECOVERY_START': r.at(r.t('ult', 42))})
    return out


def to_cell(im, s, fx, fy):
    s *= K
    f = im.astype(np.float32) / 255
    f[:, :, :3] *= f[:, :, 3:4]
    n = int(round(im.shape[0] * s))
    if s <= 1:
        r = cv2.resize(f, (n, n), interpolation=cv2.INTER_AREA)
    else:  # a sheet drawn smaller than idle space has to be enlarged: Lanczos + a light unsharp mask
        r = np.clip(cv2.resize(f, (n, n), interpolation=cv2.INTER_LANCZOS4), 0, 1)
        r = np.clip(r + 0.6 * (r - cv2.GaussianBlur(r, (0, 0), 0.8)), 0, 1)
        r[:, :, :3] = np.minimum(r[:, :, :3], r[:, :, 3:4])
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
    src = Path(args[0] if args else 'assets/heroes/KaelV2')
    public = Path(args[1] if len(args) > 1 else 'public')
    S, ref, hashes = {}, {}, {}
    for k, (file, cell, scale) in SHEETS.items():
        hashes[file] = hashlib.sha256((src / file).read_bytes()).hexdigest()
        S[k] = cells(src / file, cell)
        ref[k] = (scale, *feet(S[k][0]))
        if k in FEET_X:
            ref[k] = (scale, FEET_X[k], ref[k][2])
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
    Image.fromarray(atlas).save(public / 'sprites' / 'hero-kael.png', optimize=True)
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
