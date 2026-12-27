"""Writes frame sizes, pivots and scales from report.json into the FX registry (sprites.ts, daily-dungeon-presentation.ts)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
rep = json.load(open(f'{HERE}/report.json'))
num = lambda v: re.sub(r'\.?0+$', '', f'{v:.5f}') if '.' in f'{v:.5f}' else str(v)

f = f'{ROOT}/src/app/core/data/sprites.ts'
s = open(f).read()
done = set()
SCALE = {2: '1 / 3', 1.5: '4 / 9', 1.25: '8 / 15', 1: '2 / 3', .75: '8 / 9'}


def ms(v, frames):
    """exact: a whole-number length over the frames, else frames per second"""
    fps, total = round(1000 / v), round(v * frames)
    return f'1000 / {fps}' if abs(1000 / fps - v) < .002 else f'{total} / {frames}' if abs(total / frames - v) < .002 else num(v)


def entry(m):
    txt, name = m.group(0), m.group(2)
    if name not in rep:
        return txt
    r = rep[name]
    done.add(name)
    part = 'stripFrames:' in txt                    # plays only some frames of the strip
    txt = re.sub(r'frames: (\d+), w: \d+, h: \d+', lambda q: f"frames: {q.group(1) if part else r['frames']}, w: {r['w']}, h: {r['h']}", txt)
    if part:
        txt = re.sub(r'stripFrames: \d+', f"stripFrames: {r['frames']}", txt)
    old = float(eval(re.search(r'frameMs: ([^,]+),', txt).group(1).replace('Math.PI', '3.141592653589793')))
    if abs(old - r['frameMs']) > .05 or re.search(r'frameMs: \d+\.\d+,', txt):
        txt = re.sub(r'frameMs: [^,]+,', f"frameMs: {ms(r['frameMs'], r['frames'])},", txt)
    if 'span: true' not in txt:
        txt = re.sub(r'pivot: \[[^\]]*\]', f"pivot: [{num(r['pivot'][0])}, {num(r['pivot'][1])}]", txt)
    if 'overshoot' in txt or 'angle0' in txt:
        txt = re.sub(r'scale: [^,]+,', f"scale: {num(round(1 / (1.3 * r['px']), 4))},", txt)
    elif 'span: true' not in txt and 'scale:' in txt:                        # a strip sized in cells has none
        k = re.search(r'scale: ([^,]+),', txt).group(1)
        rel = {'tx3-s1-bite2': .81, 'tx3-s1-bite3': .72, 'mf4-s1-bloom': .8, 'ny4-s1-geode': .8}.get(m.group(1), 1)   # second and third body hit; an S1 stays below the Ultimate
        new = SCALE[r['px']] if rel == 1 else num(round(rel / (1.5 * r['px']), 4))
        txt = txt.replace(f'scale: {k},', f'scale: {new},', 1)
    return txt


s = re.sub(r"  '([\w-]+)': \{ file: 'fx-([\w-]+)\.png'.*?\},\n", entry, s, flags=re.S)
open(f, 'w').write(s)
f = f'{ROOT}/src/app/core/data/daily-dungeon-presentation.ts'
s = open(f).read()


def ref(m):
    r = rep.get(m.group(1))
    if not r:
        return m.group(0)
    done.add(m.group(1))
    assert r['px'] == 1.5
    extra = re.sub(r'frameMs: [^,}]+, ', '', m.group(2))
    if abs(r['frameMs'] - 1000 / 30) > .05:
        extra = f"frameMs: {ms(r['frameMs'], r['frames'])}, " + extra
    return f"reference('{m.group(1)}', {r['frames']}, {r['w']}, {r['h']}, [{num(r['pivot'][0])}, {num(r['pivot'][1])}], {{ {extra}}})"


s = re.sub(r"reference\('([\w-]+)', \d+, \d+, \d+, \[[^\]]*\], \{ (.*?)\}\)", ref, s)
open(f, 'w').write(s)
print('written', len(done), 'missing', sorted(set(rep) - done))
