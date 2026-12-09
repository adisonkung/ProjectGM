"""Tang Xun Ult v2 (painted, user-approved preview v7, 2026-12-09): bakes the new ult row into a COPY of the atlas.
Sheets: assets/heroes/TangXun/ult-v2/ult_cross.webp ("13", 8 x 7 of 250: stand, reach, crossed arms) and
ult_spread_press.webp ("12", 8 x 6 of 250, 47 frames: arms spread F0-13, palms pressed F18-23, spread again F28-46).
Timeline: docs/timelines/tangxun/ult-v2-sync.md. Also needs tx-ult-main delayMs 200 in sprites.ts.
usage: python3 -I tools/sprites/tangxun_ult_v2_preview.py assets/heroes/TangXun/ult-v2 public/sprites/hero-tangxun.png <atlas out> <json out>"""
import sys, json
import numpy as np, cv2
from PIL import Image

src, atlas_in, atlas_out, json_out = sys.argv[1:5]
CELL = 250; CW, CH = 260, 170; ROOT = (130, 155); BODY = 78

def cells(path):
    a = np.array(Image.open(path).convert('RGBA'))
    out = []
    for r in range(a.shape[0] // CELL):
        for c in range(8):
            out.append(a[r*CELL:(r+1)*CELL, c*CELL:(c+1)*CELL])
    return out

S = {'12': cells(f'{src}/ult_spread_press.webp'), '13': cells(f'{src}/ult_cross.webp')}

def bbox(im):
    ys, xs = np.nonzero(im[:, :, 3] > 40)
    return xs.min(), ys.min(), xs.max(), ys.max()

def feet(im):
    a = im[:, :, 3] > 40
    ys = np.nonzero(a.any(1))[0]; y1 = ys.max()
    xs = np.nonzero(a[y1-6:y1+1].any(0))[0]
    return (xs.min() + xs.max()) / 2, y1

# one scale + anchor per sheet (frame 0 = standing): body height → BODY px
REF = {}
for k in S:
    x0, y0, x1, y1 = bbox(S[k][0])
    fx, fy = feet(S[k][0])
    REF[k] = (BODY / (y1 - y0 + 1), fx, fy)
    print(k, 'body', y1 - y0 + 1, 'scale', round(REF[k][0], 4))

def to_cell(im, k):
    s, fx, fy = REF[k]
    f = im.astype(np.float32) / 255
    f[:, :, :3] *= f[:, :, 3:4]
    w = int(round(CELL * s)); h = int(round(CELL * s))
    r = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    out = np.zeros((CH, CW, 4), np.float32)
    ox = int(round(ROOT[0] - fx * s)); oy = int(round(ROOT[1] - fy * s))
    xa, ya = max(0, ox), max(0, oy); xb, yb = min(CW, ox + w), min(CH, oy + h)
    out[ya:yb, xa:xb] = r[ya-oy:yb-oy, xa-ox:xb-ox]
    a = out[:, :, 3:4]
    out[:, :, :3] = np.where(a > 1e-4, out[:, :, :3] / np.maximum(a, 1e-4), 0)
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)

# unique frames (sheet, index) — v2: full sheet 12 + all crossed-hold frames of 13
U = [('13', i) for i in [0, 8, 14, 18, 20, 22, 19, 16, 23]] + [('13', i) for i in range(24, 56)] + [('12', i) for i in range(47)]
idx = {u: n for n, u in enumerate(U)}
def F(k, *ii): return [idx[(k, i)] for i in ii]
X = 0                                                                             # original charge length (user: no longer charge)
seq, steps = [], []
def run(frames, total):
    d = total / len(frames)
    for f in frames: seq.append(f); steps.append(d)
run(F('13', 0, 8, 14, 18, 20, 22), 200)                                           # quick cross        0–200
run(F('13', *range(24, 56)), 1227 - 200)                                          # crossed hold       200–1227 (throw)
run(F('13', 22, 19, 16), 90)                                                      # open               1227–1317
D = (2529 - 1317) / 18                                                            # even flow; palms meet (frame 18) ON hit 1
run(F('12', *range(0, 19)), 19 * D)                                               # storm → flows straight into the press (1317–2596)
run(F('12', 19, 20, 21, 20, 19, 20, 21, 20), 3223 - 1317 - 19 * D)                # palms held through all hits + finisher
run(F('13', 23, 16, 0), 3335 - 3223)                                              # release → idle at the very end
import itertools
_c = [round(c) for c in itertools.accumulate(steps)]
steps = [b - a for a, b in zip([0] + _c[:-1], _c)]

def at(t):
    acc = 0
    for i, s in enumerate(steps):
        if t < acc + s: return round(i + (t - acc) / s, 3)
        acc += s
    return float(len(steps))
ev = {'CAST_START': 0, 'ANTICIPATION_PEAK': at(192), 'CHARGE_START': at(345), 'CHARGE_PEAK': at(1150 + X),
      'VFX_SPAWN': at(1227 + X), 'FINAL_ANTICIPATION': at(2836 + X), 'STRIKE_START': at(2913 + X),
      'DAMAGE': [at(t + X) for t in (2529, 2606, 2682, 2759, 2951)], 'RECOVERY_START': at(3258 + X)}
ev['IMPACT'] = ev['DAMAGE']

atlas = np.array(Image.open(atlas_in).convert('RGBA'))
cols = max(atlas.shape[1] // CW, len(U))
out = np.zeros((atlas.shape[0], cols * CW, 4), np.uint8)
out[:, :atlas.shape[1]] = atlas
out[7*CH:8*CH] = 0
for n, (k, i) in enumerate(U):
    out[7*CH:8*CH, n*CW:(n+1)*CW] = to_cell(S[k][i], k)
Image.fromarray(out).save(atlas_out)
json.dump({'cols': cols, 'frames': len(U), 'seq': seq, 'steps': steps, 'total': sum(steps), 'events': ev}, open(json_out, 'w'))
print(json.dumps({'cols': cols, 'total': sum(steps), 'events': ev}))
