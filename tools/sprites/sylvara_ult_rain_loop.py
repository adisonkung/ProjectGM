"""Re-bake Sylvara's Emerald Skyfall rain as one seamless, dense loop (user 2026-12-10).

python3 tools/sprites/sylvara_ult_rain_loop.py [--preview out.png]

The old strip (sylvara_ult.py, seed 1729) was one 0.8 s wave of 30 arrows, played once per
field pulse, so the rain arrived in separate sets. The original falling-arrow source is not in
the repo any more, so this script lifts the eight arrow stages back out of that strip (the same
seeded drop list tells where each arrow is) and re-renders a loop: every drop falls on a period
of 48 frames with its start time wrapped, so frame 47 flows into frame 0 with no gap or pop.
Size, pivot and frame count are unchanged (300 x 500, 48 frames, 60 FPS); the runtime repeats it
for the whole field. Running it again gives the same strip (the stages are cached next to the
strip on the first run).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path('public/sprites/fx-sylvara-ult-rain.png')
STAGES = Path('tools/sprites/sylvara_ult_rain_stages.png')
W, H, COUNT, FALL, DROP = 300, 500, 48, 18, 240


def old_drops():
    rng = np.random.default_rng(1729)
    return [(int(rng.integers(18, 283)), int(rng.integers(340, 461)), int(rng.integers(0, 30))) for _ in range(30)]


def stage_of(age):
    k = age / (FALL - 1)
    return min(7, int(k * 8)), round(DROP * (1 - k))


def lift_stages():
    """Cut each of the 8 arrow stages from an instance no other arrow overlaps."""
    strip = np.array(Image.open(OUT).convert('RGBA'))
    drops = old_drops()
    found = {}
    for i in range(COUNT):
        frame = strip[:, i * W:(i + 1) * W]
        live = [(x, g - lift, t) for x, g, s in drops if 0 <= i - s < FALL for t, lift in [stage_of(i - s)]]
        for x, bottom, t in live:
            if t in found:
                continue
            if any(abs(x - x2) < 34 and abs(bottom - b2) < 130 for x2, b2, _ in live if (x2, b2) != (x, bottom)):
                continue
            x0, y0 = x - 30, bottom - 120
            win = frame[max(0, y0):bottom + 2, max(0, x0):x + 31]
            if win[..., 3].max() == 0:
                continue
            found[t] = (win.copy(), (max(0, x0) - x, max(0, y0) - bottom))
    missing = [t for t in range(8) if t not in found]
    if missing:
        raise SystemExit(f'no isolated instance for stages {missing}')
    cw, ch = 61, 122
    sheet = Image.new('RGBA', (cw * 8, ch))
    for t in range(8):
        win, (dx, dy) = found[t]
        tile = Image.new('RGBA', (cw, ch))
        tile.alpha_composite(Image.fromarray(win), (dx + 30, dy + 120))
        sheet.alpha_composite(tile, (t * cw, 0))
    sheet.save(STAGES, optimize=True)


def main():
    if not STAGES.exists():
        lift_stages()
    sheet = Image.open(STAGES).convert('RGBA')
    tiles = [sheet.crop((t * 61, 0, (t + 1) * 61, 122)) for t in range(8)]
    # 44 drops spread evenly over the 48-frame period (wrapped), x/ground seeded: a steady shower.
    rng = np.random.default_rng(2026)
    n = 44
    starts = (np.arange(n) * COUNT / n + rng.uniform(0, COUNT / n, n)).astype(int) % COUNT
    drops = [(int(rng.integers(36, 265)), int(rng.integers(345, 455)), int(s)) for s in starts]
    strip = Image.new('RGBA', (W * COUNT, H))
    for i in range(COUNT):
        for x, ground, start in drops:
            age = (i - start) % COUNT
            if age >= FALL:
                continue
            t, lift = stage_of(age)
            strip.alpha_composite(tiles[t], (i * W + x - 30, ground - lift - 120))
    strip.save(OUT, optimize=True)
    print(OUT, strip.size, 'drops', n)
    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        bg = Image.new('RGBA', (W * 6, H), (60, 70, 50, 255))
        for j, i in enumerate([0, 8, 16, 24, 32, 47]):
            bg.alpha_composite(strip.crop((i * W, 0, (i + 1) * W, H)), (j * W, 0))
        bg.save(out)


if __name__ == '__main__':
    main()
