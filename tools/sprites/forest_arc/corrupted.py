"""Pack the infected forest's three ImageGen pose grids. See grid_sheet.py for the clip clock."""
from pathlib import Path

from PIL import Image

from grid_sheet import pack_grid, write_configs

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/monsters/corrupted'


def poses(name, scale, anchors):
    source = Image.open(SRC / (name + '.webp')).convert('RGBA')
    frames = []
    # Irregular gutters keep the stag's antlers and outstretched paws intact.
    for i, anchor in enumerate(anchors):
        r, c = divmod(i, 4)
        xs = [0, 313, 618 if r >= 2 else 630, 913 if name == 'stag' and r >= 2 else 940, source.width]
        ys = [0, 305, 604, 925, source.height]
        image = source.crop((xs[c], ys[r], xs[c+1], ys[r+1]))
        frames.append((image, anchor-xs[c], scale))
    return frames


def main():
    mite = poses('mite', .29, [163,477,791,1102, 165,475,794,1106, 168,489,801,1112, 167,477,780,1100])
    stag = poses('stag', .375, [171,484,796,1112, 160,471,773,1096, 165,488,791,1101, 161,456,770,1084])
    bear = poses('maw', .545, [175,488,805,1115, 163,486,794,1098, 173,487,817,1117, 170,480,800,1103])
    configs = {
        'blister_beetle': pack_grid('blister_beetle', (132, 100), mite, 55, {
            'attack': ([0,8,9,10,11,8,0], 95, ('DAMAGE', 4)),
            'venom': ([0,8,9,13,13,10,11,8,0], 80, ('SKILL_ACTIVATE', 6)),
        }),
        'sicklehorn': pack_grid('sicklehorn', (158, 138), stag, 106, {
            'attack': ([0,8,9,10,11,8,0], 88, ('DAMAGE', 5)),
            'snare': ([0,8,9,13,13,13,13,9,10,11,8,0], 85, ('SKILL_ACTIVATE', 9)),
            'gore': ([0,8,9,9,9,10,11,11,8,0], 84, ('SKILL_ACTIVATE', 7)),
        }),
        'hollow_maw': pack_grid('hollow_maw', (232, 178), bear, 131, {
            'attack': ([0,8,9,9,10,11,8,0], 100, ('DAMAGE', 5)),
            'rend': ([0,8,8,9,9,9,9,10,11,11,8,0], 83, ('SKILL_ACTIVATE', 8)),
            'bellow': ([0,8,1,2,13,13,13,13,13,13,2,1,0], 91, ('SKILL_ACTIVATE', 9)),
        }),
    }
    write_configs(ROOT / 'src/app/core/data/corrupted-art.generated.ts', __file__, 'CORRUPTED_ANIMATIONS', configs)


if __name__ == '__main__':
    main()
