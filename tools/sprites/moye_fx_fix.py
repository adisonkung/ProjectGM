"""Clean the old Mo Ye VFX strips (fx-moye-*.png) in place.

The original sources (art/incoming/moye) are gone, so the strips are repaired directly:
- Straight cuts: some frames were split from a neighbouring frame along a straight line, so the art ends in a hard
  vertical/horizontal edge ("chopped" look in game). Any side of a frame's content box whose edge line holds many
  opaque pixels is faded out over FEATHER px.
- Checkerboard fades: fade-in/out frames were drawn as a 1-px dither, which reads as broken pixels in game. Such a
  frame is replaced by the nearest solid frame at reduced opacity.

Re-running is a no-op (no hard edges or dither frames are left). Run `npm run sprites:optimize` afterwards.
usage: python3 -I tools/sprites/moye_fx_fix.py [--check]
"""
import sys
import numpy as np
from PIL import Image

STRIPS = [('s1-main', 13, 67), ('s1-impact1', 4, 36), ('s1-impact2', 7, 51), ('s2-main', 13, 168),
          ('s2-reappear', 3, 72), ('s2-impact', 8, 91), ('ult-trail', 6, 132), ('ult-arc1', 5, 115),
          ('ult-arc2', 4, 116), ('ult-arc3', 5, 124), ('ult-aura', 10, 124), ('ult-descent', 6, 88),
          ('ult-impact', 7, 151), ('ult-residual', 15, 120),
          ('ult-impact-h', 7, 152)]
FEATHER = 10        # px faded in from a straight cut
EDGE_MIN = 8        # opaque px on the content-box edge line that count as a cut
DITHER = 0.9        # share of isolated opaque pixels that marks a checkerboard frame
FADE = [0.5, 0.25, 0.12]
KEEP = {('ult-impact', 'B')}   # the impact burst stands on the ground line on purpose


def isolated(alpha):
    m = alpha > 0
    if m.sum() < 20:
        return 0.0
    p = np.pad(m, 1)
    nb = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    return float(((nb == 0) & m).sum() / m.sum())


def feather(fr, keep=()):
    a = fr[..., 3].astype(float)
    m = a > 128
    if m.sum() < 30:
        return fr, []
    ys, xs = np.nonzero(a > 0)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    h, w = a.shape
    ramp = np.ones_like(a)
    cuts = []
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    if 'L' not in keep and m[:, x0].sum() >= EDGE_MIN: ramp *= np.clip((xx - x0 + 1) / FEATHER, 0, 1); cuts.append('L')
    if 'R' not in keep and m[:, x1].sum() >= EDGE_MIN: ramp *= np.clip((x1 - xx + 1) / FEATHER, 0, 1); cuts.append('R')
    if 'T' not in keep and m[y0, :].sum() >= EDGE_MIN: ramp *= np.clip((yy - y0 + 1) / FEATHER, 0, 1); cuts.append('T')
    if 'B' not in keep and m[y1, :].sum() >= EDGE_MIN: ramp *= np.clip((y1 - yy + 1) / FEATHER, 0, 1); cuts.append('B')
    if not cuts:
        return fr, []
    out = fr.copy()
    out[..., 3] = np.round(a * ramp).astype(np.uint8)
    return out, cuts


def fix(name, frames, w, write):
    path = f'public/sprites/fx-moye-{name}.png'
    img = np.array(Image.open(path).convert('RGBA'))
    fr = [img[:, i * w:(i + 1) * w].copy() for i in range(frames)]
    dith = [isolated(f[..., 3]) >= DITHER for f in fr]
    log = []
    solid = [i for i in range(frames) if not dith[i] and (fr[i][..., 3] > 0).sum() >= 20]
    for i in range(frames):
        if dith[i]:
            continue
        fr[i], cuts = feather(fr[i], {s for n, s in KEEP if n == name})
        if cuts:
            log.append(f'f{i} cut{"".join(cuts)}')
    out = list(fr)
    for i in range(frames):
        if not dith[i] or not solid:
            continue
        src = min(solid, key=lambda j: (abs(j - i), -j))
        k = min(abs(src - i), len(FADE)) - 1
        f = fr[src].copy()
        f[..., 3] = np.round(f[..., 3] * FADE[k]).astype(np.uint8)
        out[i] = f
        log.append(f'f{i} dither->f{src}x{FADE[k]}')
    if write and log:
        Image.fromarray(np.concatenate(out, axis=1)).save(path)
    return log


if __name__ == '__main__':
    write = '--check' not in sys.argv
    for n, f, w in STRIPS:
        print(n, fix(n, f, w, write))
