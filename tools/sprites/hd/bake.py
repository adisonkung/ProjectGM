"""Bakes the HDR skill effects (user 2026-12-22: "vfx วาดไม่สวยไม่อลังการเหมือนงาน ref") into the strips the game uses.

usage: python tools/sprites/hd/bake.py [out=public/sprites] [name filter] [--dry]   -> then `npm run sprites:optimize`
needs numpy, scipy, opencv, numba, pillow (rocks.py, which only builds rocks.npz, also needs bpy). report.json holds the frame size
and pivot of every strip; apply.py writes them into sprites.ts.
"""
import importlib
import json
import math
import os
import sys
import time
from multiprocessing import Pool

os.environ.setdefault('NUMBA_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cv2
import numpy as np
from PIL import Image

MODULES = ('raven', 'ravenult', 'kael', 'yuezheng', 'tangxun1', 'tangxun2', 'sylas', 'linxue', 'sylvara', 'forge',
           'sylas2', 'garrick2', 'mirelle1', 'nyra1', 'raven1', 'han1', 'fei2', 'lysa3',
           'fei1', 'sylvara1', 'sylas1', 'mordrienne1', 'lysa2', 'han2', 'aren2', 'bailong1',
           'bailong2', 'moye1', 'vaelric1', 'lysa1', 'mirelle2', 'aren1', 'nyrault', 'sylvarault',
           'elira1', 'elira2', 'lucien1', 'draeven2', 'draevenult', 'mordrienne2', 'nyra2', 'moyeult',
           'moye2', 'vaelric2', 'draeven1', 'garrick1', 'garrickult', 'yuezhengult', 'lucien2', 'lucienult',
           'arenult', 'yuezheng1', 'linxue1', 'mirelleult', 'hanult', 'feiult', 'kaelult', 'tangxunult',
           'elirault', 'mordult', 'vaelricult', 'linxueult', 'bailongult', 'basics',
           'goblinking', 'eldertreant', 'hollowmaw', 'oblivion',
           'alphawolf', 'treantwild', 'sicklehorn', 'oblivion2', 'sentinel', 'furnace', 'aegis', 'jadecrest', 'solaroculus',
           'kingfury', 'mawfever', 'briarguard', 'sporeseer', 'blisterbeetle', 'mistwraith', 'darkshaman', 'mistwitch', 'examiner', 'regulus', 'regulushit',
           'basicmelee', 'basicshot', 'relics')
SPAN = 320
# drawn px per atlas px: 2 where thin lines matter, less for wide glows, so the textures of a full team stay a sane size
PX = {**dict.fromkeys(('tangxun-s1-coil', 'tangxun-s1-blast', 'tangxun-s1-drill', 'tangxun-s2-nail', 'tangxun-s2-cutter', 'tangxun-s2-chain-a', 'tangxun-s2-chain-b',
                       'tangxun-s2-bind-a', 'tangxun-s2-bind-b', 'sylas-ult-lance',
                       'sylas-s1-mark-hd', 'mordrienne-s1-mark-hd', 'lysa-s2-halo', 'aren-s2-aura', 'fei-s2-draw', 'fei-s2-shot',
                       'alpha-claw', 'sicklehorn-snare-on', 'sicklehorn-snare', 'sicklehorn-snare-off'), 2),
      **dict.fromkeys(('raven-ult-axe', 'raven-ult-quake', 'kael-s2-cross', 'linxue-s2-heal', 'sylas-ult-break', 'sylvara-s2-whip',
                       'nyra-ult-crash', 'nyra-ult-fall', 'nyra-ult-gate', 'sylvara-ult-skyfall', 'sylvara-ult-open', 'sylvara-ult-close', 'sylvara-ult-loose', 'mirelle-s2-cage',
                       'draeven-s2-claw', 'draeven-ult-crown', 'nyra-s2-crystals', 'mordrienne-s2-gaze', 'moye-ult-lance', 'moye-ult-pierce',
                       'vaelric-s2-requiem', 'garrick-ult-gate', 'yuezheng-ult-gather', 'yuezheng-ult-bastion', 'lucien-ult-wings', 'lucien-ult-tide',
                       'aren-ult-judgement', 'yuezheng-s1-call', 'mirelle-ult-rise', 'mirelle-ult-hold', 'mirelle-ult-shatter', 'han-ult-peaks', 'fei-ult-phoenix',
                       'kael-ult-cross', 'tangxun-ult-tempest', 'tangxun-ult-snare',
                       'elira-ult-rise', 'elira-ult-hold', 'elira-ult-leave', 'mordrienne-ult-conjure', 'mordrienne-ult-rise', 'mordrienne-ult-hold', 'mordrienne-ult-fall',
                       'linxue-ult-spring', 'bailong-ult-charge9', 'bailong-ult-breath9', 'bailong-ult-climb9', 'bailong-ult-slam9',
                       'vaelric-ult-eclipse', 'vaelric-ult-burial',
                       'goblin-king-quake', 'goblin-king-throne', 'goblin-king-decree', 'elder-treant-slam', 'elder-treant-roots-call', 'hollow-maw-breath', 'hollow-maw-bellow',
                       'hollow-maw-rend', 'oblivion-pulse-gather', 'oblivion-pulse-tide', 'oblivion-pulse-burst',
                       'alpha-howl-gather', 'alpha-howl-call', 'elder-treant-ring', 'elder-treant-ring-open', 'elder-treant-guard-gather', 'elder-treant-guard-on',
                       'elder-treant-guard', 'elder-treant-guard-off', 'sicklehorn-gore', 'oblivion-maw-warn', 'oblivion-maw', 'oblivion-mere-pour', 'oblivion-mere-rise',
                       'oblivion-mere', 'oblivion-mere-sink', 'sentinel-slam-raise', 'sentinel-slam', 'furnace-blast',
                       'goblin-king-fury-on', 'goblin-king-fury', 'hollow-maw-fever-on', 'hollow-maw-fever', 'witch-fog-rise', 'witch-fog', 'witch-fog-sink',
                       # monsters stand in groups of three or four: no sharper than they are themselves
                       'briar-ward-on', 'briar-ward', 'briar-ward-off', 'briar-ward-hit', 'spore-seer-lantern', 'spore-seer-burst', 'spore-seer-haze',
                       'beetle-venom', 'beetle-bite', 'beetle-blight', 'wraith-fade', 'wraith-arrive', 'wraith-scythe', 'wraith-reap',
                       'shaman-nails', 'shaman-pin', 'shaman-pinned', 'shaman-free', 'shaman-chant', 'shaman-mantle-on', 'shaman-mantle', 'shaman-mantle-off',
                       'witch-pour', 'witch-spin', 'examiner-scroll'), 1.25),
      # the canvases of the weekly boss are 1672 px across sixteen cells
      **dict.fromkeys(('regulus-verdict', 'regulus-doom', 'regulus-base-ruby', 'regulus-base-gold', 'regulus-runway', 'regulus-cut', 'regulus-trail-gold', 'regulus-trail-ruby', 'regulus-doom-fall', 'regulus-stake'), 1.25),
      **dict.fromkeys(('regulus-corona', 'regulus-muzzle', 'regulus-lance-fall', 'regulus-break-ruby', 'regulus-break-gold'), 1), 'regulus-awaken': .75,
      # nearly all light
      **dict.fromkeys(('shaman-chorus', 'examiner-decree', 'goblin-king-fury-on', 'hollow-maw-fever-on'), 1),
      # the guardians are drawn half again as big as their own pixels; everything round them is as sharp as they are
      **dict.fromkeys(('aegis-wall-call', 'aegis-wall-on', 'aegis-wall-hold', 'aegis-wall-off', 'aegis-doors-seal', 'aegis-doors-open', 'aegis-lance-forge', 'aegis-lance-recoil',
                       'jade-paw-mark', 'jade-paw-slam', 'jade-pounce-trail', 'jade-fury-on', 'jade-fury', 'jade-fury-off', 'solar-gaze', 'solar-lens', 'solar-dial-noon',
                       'aegis-lance-river', 'jade-roar-gather', 'jade-roar-call', 'jade-pounce-crouch', 'jade-pounce-land', 'solar-rod', 'solar-furrow', 'solar-eclipse-rise', 'solar-eclipse-total'), 1)}
# drawn smaller than designed (user 2026-12-22: "ลดขนาด projectile ลงนิดนึง"): every shot, and the shape at the hand or bow it leaves from
SIZE = {**dict.fromkeys(('sylas-ult-lance', 'lysa-s1-staff', 'fei-ult-plume', 'mirelle-atk-shard', 'sylvara-atk-shaft',
                         'sylas-s2-muzzle3', 'fei-s1-loose', 'tangxun-s1-blast', 'nyra-s1-focus',
                         'sylas-atk-bolt', 'mordrienne-atk-ember', 'lucien-atk-bead', 'elira-atk-star', 'tangxun-atk-knife', 'linxue-atk-bud',
                         'lysa-atk-spark', 'fei-atk-arrow', 'nyra-atk-splinter'), .8),
        # the shots of every S1 and S2 a quarter smaller again (user 2026-12-24)
        **dict.fromkeys(('sylas-s1-moonbolt', 'sylas-s1-eclipse', 'sylas-s2-final3', 'mordrienne-s1-skull', 'mordrienne-s1-gather', 'sylvara-s1-thorn', 'sylvara-s1-nock',
                         'mirelle-s1-spear', 'mirelle-s1-gather', 'nyra-s1-comet', 'fei-s1-swallow',
                         'tangxun-s1-drill', 'tangxun-s1-coil', 'tangxun-s2-nail', 'tangxun-s2-cutter'), .6),
        'bailong-s1-dragon': .64, 'sylas-s2-bolt3': .68,
        # Fei's S2 was still far too big (user 2026-12-24): a bow half again as tall as he is in his own hands, and the rest to match
        'fei-s2-draw': .45, 'fei-s2-shot': .4, 'fei-s2-pierce': .65}
# slow ground light needs fewer frames: seconds per frame, over the same length
STEP = {'raven-ult-crater': 1 / 15, 'forge-core-call-ground': 1 / 15, 'forge-core-blast-ground': 1 / 15, 'forge-core-blast': 1 / 24, 'sylas-ult-rings': 1 / 24,
        'alpha-howl-gather': 1 / 15, 'alpha-howl-call': 1 / 20, 'sicklehorn-moonrise': 1 / 15,
        **dict.fromkeys(('goblin-king-fury', 'hollow-maw-fever', 'shaman-chant', 'spore-seer-lantern', 'spore-seer-burst', 'examiner-scroll'), 1 / 15),
        **dict.fromkeys(('goblin-king-fury-on', 'hollow-maw-fever-on', 'wraith-fade', 'wraith-arrive', 'beetle-bite'), 1 / 20),
        **dict.fromkeys(('witch-fog', 'shaman-pinned', 'shaman-mantle', 'spore-seer-haze', 'beetle-blight', 'examiner-band'), 1 / 12), 'shaman-nails': 1 / 16,
        # big solids that mostly stand still
        **dict.fromkeys(('han-ult-peaks', 'han-ult-gather', 'fei-ult-phoenix', 'yuezheng-s1-call', 'aren-ult-oath', 'aren-ult-judgement', 'tangxun-ult-snare',
                         'mirelle-ult-gather', 'mirelle-ult-rise', 'mirelle-ult-shatter',
                         'elira-ult-gather', 'elira-ult-rise', 'elira-ult-leave', 'mordrienne-ult-conjure', 'mordrienne-ult-rise', 'mordrienne-ult-fall',
                         'vaelric-ult-eclipse', 'linxue-ult-gather', 'linxue-ult-spring', 'linxue-ult-wake'), 1 / 24)}


def jobs():
    return {n: (m, j) for m in MODULES for n, j in importlib.import_module(m).JOBS.items()}


def pack(name, got, job, px):
    ims = np.stack([g[0] for g in got])
    ox, oy = got[0][1:]
    H, W = ims.shape[1:3]
    seen = ims[..., 3].max(0) > 9
    ys, xs = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
    x0, x1, y0, y1 = max(0, xs[0] - 2), min(W, xs[-1] + 3), max(0, ys[0] - 2), min(H, ys[-1] + 3)
    if job.get('span'):                            # exactly tip -> target, mirrored: a tether is drawn from the target back
        x0, x1 = int(ox), int(ox + SPAN * px)
    if job.get('tile'):                            # repeats to the side: exactly one period, from the origin on
        x0, x1 = int(round(ox)), int(round(ox + job['tile'] * px))
    if job.get('sym') or job.get('span'):          # origin in the exact middle of the frame
        r = int(math.ceil(max(oy - y0, y1 - oy)))
        y0, y1 = int(oy - r), int(oy + r)
        if job.get('sym'):
            r = int(math.ceil(max(ox - x0, x1 - ox)))
            x0, x1 = int(ox - r), int(ox + r)
        pad = max(0, -x0, -y0, x1 - W, y1 - H)
        ims = np.pad(ims, ((0, 0), (pad, pad), (pad, pad), (0, 0)))
        x0, x1, y0, y1, ox, oy = x0 + pad, x1 + pad, y0 + pad, y1 + pad, ox + pad, oy + pad
    ims = ims[:, y0:y1, x0:x1].copy()
    # the crop goes through faint light: feather it so no edge shows
    n, h, w = ims.shape[:3]
    f = max(3, int(4 * px))
    ex, ey = (np.clip(np.minimum(np.arange(s) + .5, np.arange(s)[::-1] + .5) / f, 0, 1) for s in (w, h))
    if job.get('span') or job.get('tile'):
        ex[:] = 1
    ims[..., 3] = (ims[..., 3] * (ex[None, :] * ey[:, None])[None]).astype(np.uint8)
    # two bits less colour halve the canonical PNGs, invisible under the dither
    ims[..., :3] = np.clip((ims[..., :3].astype(np.int16) + 2) // 4 * 4, 0, 255)
    ims[..., 3] = ims[..., 3] // 2 * 2
    ims[ims[..., 3] < 4] = 0
    pivot = [round((ox - x0) / (x1 - x0), 5), round((oy - y0) / (y1 - y0), 5)]
    if job.get('sym'):                             # half a pixel at most
        pivot = [.5, .5]
    if job.get('span'):
        ims, pivot = ims[:, :, ::-1], [0, 0.5]
    return ims.transpose(1, 0, 2, 3).reshape(h, n * w, 4), dict(frames=n, w=w, h=h, frameMs=round(job['ms'], 3), pivot=pivot, px=px)


def run(args):
    name, out = args
    cv2.setNumThreads(1)
    t0 = time.time()
    _, job = jobs()[name]
    px = PX.get(name, 1.5)
    k = px * SIZE.get(name, 1)                     # canvas px per designed px; the game still shows px per atlas px
    if name in STEP:
        ts, d = job['ts'], job['ts'][1] - job['ts'][0]
        t0_, n = ts[0] - d / 2, round(d * len(ts) / STEP[name])
        d = d * len(ts) / n
        job = dict(job, ts=[t0_ + (i + .5) * d for i in range(n)], ms=d * 1000)
    frames = []
    for L in job['fn'](list(job['ts']), px=k):
        L = L if isinstance(L, (list, tuple)) else (L,)
        for q in L:
            q.open_x = bool(job.get('span') or job.get('open') or job.get('tile'))
        frames.append([(q.image(), q.ox * k, q.oy * k) for q in L])
    res = {}
    names = [f'{name}-back', f'{name}-front'] if job.get('split') else [name]
    for i, n in enumerate(names):
        got = [f[i] for f in frames]
        if i == 0 and job.get('back'):
            got = got[:round(job['back'] * len(got) / len(jobs()[name][1]['ts']))]
        im, info = pack(n, got, job, px)
        if out:
            Image.fromarray(im).save(f'{out}/fx-{n}.png')
        res[n] = info
    return name, res, time.time() - t0


def main():
    a = [x for x in sys.argv[1:] if x != '--dry']
    out = a[0] if a else 'public/sprites'
    names = [n for n in jobs() if len(a) < 2 or any(k in n for k in a[1].split(','))]
    names.sort(key=lambda n: -len(jobs()[n][1]['ts']) * (3 if 'vine' in n or 'quake' in n or 'forge-core-blast' == n else 1))
    f = f'{HERE}/report.json'
    rep = json.load(open(f)) if os.path.exists(f) else {}
    with Pool(int(os.environ.get('HD_JOBS', '4'))) as pool:
        for name, res, s in pool.imap_unordered(run, [(n, None if '--dry' in sys.argv else out) for n in names]):
            rep.update(res)
            print(f'{name:28s} {s:6.1f} s ', ', '.join(f"{v['frames']} x {v['w']} x {v['h']} = {v['frames'] * v['w'] * v['h'] * 4 / 1e6:.0f} MB" for v in res.values()), flush=True)
    json.dump(dict(sorted(rep.items())), open(f, 'w'), indent=1)


if __name__ == '__main__':
    main()
