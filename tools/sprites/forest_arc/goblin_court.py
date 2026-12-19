"""Pack the Thorncrown cast. Run python3 tools/sprites/forest_arc/goblin_court.py.

Source poses face left. ImageGen grids contain idle, stride, attack and reaction
rows. PixelLab's five-frame strip starts at the raised hammer and ends on impact.
Frame numbers in the clip definitions below index those poses, starting at zero.
"""
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/monsters/goblin-court'
OUT = ROOT / 'public/sprites'
TS = ROOT / 'src/app/core/data/goblin-court-art.generated.ts'

# Foot centres in source space. In particular, the outstretched sword, staff and
# trailing cape should never pull the body back during the attack.
CENTRES = {
    'king': [164, 475, 791, 1105, 161, 484, 786, 1100, 168, 458, 796, 1114, 152, 463, 801, 1098],
    'guard': [169, 481, 791, 1107, 156, 476, 784, 1102, 163, 471, 803, 1133, 164, 466, 793, 1090],
    'seer': [171, 473, 777, 1082, 164, 474, 777, 1081, 160, 471, 795, 1116, 174, 464, 774, 1080],
}


def poses(name, scale):
    source = Image.open(SRC / (name + '.webp')).convert('RGBA')
    frames = []
    for i, anchor in enumerate(CENTRES[name]):
        row, col = divmod(i, 4)
        # Grid gutters vary where weapons extend into the preceding cell.
        xs = [0, 312, 615, 941 if name == 'king' else 916, source.width]
        ys = [0, 311, 618, 936, source.height]
        box = (xs[col], ys[row], xs[col + 1], ys[row + 1])
        frames.append((source.crop(box), anchor - box[0], scale))
    if name == 'king':
        smash = Image.open(SRC / 'smash.webp').convert('RGBA')
        for i in range(5):
            frames.append((smash.crop((240*i, 0, 240*(i+1), 240)), 120, scale / .6))
    return frames


def pack(name, monster, size, scale, actions):
    width, height = size
    poses_by_id = poses(name, scale)
    rows = {
        'idle': ([0, 1, 2, 3, 2, 1], 150, None),
        'move': ([4, 5, 6, 7], 105, None),
        'hurt': ([12, 12, 8, 0], 55, None),
        'death': ([12, 12, 14, 14, 15, 15, 15], 85, ('DEATH_COMPLETE', 7)),
        **actions,
    }
    cols = max(len(row[0]) for row in rows.values())
    sheet = Image.new('RGBA', (cols * width, len(rows) * height))
    clips = {}
    for row, (key, (ids, ms, mark)) in enumerate(rows.items()):
        clip = dict(row=row + 1, frames=len(ids), frameMs=ms, events=[])
        if mark:
            event, frame = mark
            if event == 'SKILL_ACTIVATE':
                clip['castDriven'] = True
                clip['events'].append(dict(frame=1, event='CAST_START', name='CAST_START'))
            clip['events'].append(dict(frame=frame, event=event, name=event))
        clips[key] = clip
        for col, idx in enumerate(ids):
            image, anchor, k = poses_by_id[idx]
            # Trim transparent haze before resampling. Keep the ground 14 px
            # above the bottom edge, the same as the other Forest Arc sheets.
            bounds = image.getchannel('A').point(lambda a: 255 if a >= 96 else 0).getbbox()
            sprite = image.crop(bounds)
            # Normalise head height on breathing poses, preserving cape motion.
            h = round(sprite.height * k)
            if idx < 4:
                h = {'king': 123, 'guard': 71, 'seer': 64}[name] + (0, 2, -2, 0)[idx]
            sprite = sprite.resize((round(sprite.width*k), h), Image.Resampling.LANCZOS)
            sprite.putalpha(sprite.getchannel('A').point(lambda a: 0 if a < 72 else min(255, 2*a)))
            x = round(width / 2 - (anchor - bounds[0])*k)
            y = height - 14 - h
            assert x >= 0 and y >= 0 and x + sprite.width <= width, (name, idx, x, y, sprite.size)
            sheet.alpha_composite(ImageOps.mirror(sprite), ((col+1)*width-x-sprite.width, row*height+y))
    file = 'enemy-fa-' + monster.replace('_', '-') + '.png'
    sheet.save(OUT / file, optimize=True)
    return dict(sheet=file, cellW=width, cellH=height, clips=clips)


def main():
    configs = {
        'goblin_king': pack('king', 'goblin_king', (194, 196), .49, {
            'attack': ([0, 8, 9, 9, 10, 11, 11, 8, 0], 90, ('DAMAGE', 6)),
            # Hold the wind-up, then accelerate into the PixelLab swing.
            'quake': ([0, 8, 8, 9, 16, 16, 16, 16, 16, 17, 18, 19, 20, 20, 8, 0], 78, ('SKILL_ACTIVATE', 11)),
            'rally': ([0, 8, 8, 1, 13, 13, 13, 13, 13, 13, 1, 0], 90, ('SKILL_ACTIVATE', 9)),
        }),
        'briar_guard': pack('guard', 'briar_guard', (132, 104), .29, {
            'attack': ([0, 8, 9, 9, 10, 11, 8, 0], 80, ('DAMAGE', 5)),
            'brace': ([0, 8, 13, 13, 13, 13, 13, 13, 8, 0], 85, ('SKILL_ACTIVATE', 6)),
        }),
        'spore_seer': pack('seer', 'spore_seer', (128, 100), .265, {
            'attack': ([0, 8, 9, 10, 11, 11, 8, 0], 100, ('PROJECTILE_SPAWN', 5)),
            'bloom': ([0, 8, 9, 13, 13, 9, 13, 13, 10, 11, 11, 8, 0], 85, ('SKILL_ACTIVATE', 10)),
        }),
    }
    with TS.open('w') as out:
        out.write("// GENERATED by tools/sprites/forest_arc/goblin_court.py\n")
        out.write("import type { AnimationConfig } from '../models/monster';\n\n")
        out.write("export const GOBLIN_COURT_ANIMATIONS: Record<string, AnimationConfig> = {\n")
        for key, config in configs.items():
            clips = config.pop('clips')
            out.write(f"  {key}: {{ sheet: '{config['sheet']}', cellW: {config['cellW']}, cellH: {config['cellH']}, clips: {{\n")
            for clip, spec in clips.items():
                out.write(f"    {clip}: {json.dumps(spec)},\n")
            out.write("  } },\n")
        out.write("};\n")


if __name__ == '__main__':
    main()
