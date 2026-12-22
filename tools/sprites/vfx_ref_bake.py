"""Bakes the code-drawn skill effects into game strips: the five reference-inspired ones (vfx_ref_samples.py, user
2026-12-22) and the six that followed (vfx_six.py, user 2026-12-22).

Every strip is cropped to its drawn area at 1.5 px per atlas px (FxDef scale 4 / 9), 30 fps unless noted. The report holds the
frame size and pivot (the effect's origin inside the frame) that sprites.ts uses.
usage: python3 tools/sprites/vfx_ref_bake.py [out=public/sprites] [name filter]  -> then `npm run sprites:optimize`
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image

import vfx_ref_samples as V
import vfx_six as X
from vfx_kit import S, Layer

HERE = os.path.dirname(os.path.abspath(__file__))
F = 1 / 30
SPAN = 4 * V.CELL                                  # the wake is authored for a four-cell shot and stretched to the real one


def whip(t):
    """only the lash of the first beat (the knot is owned by the root status)"""
    full, knot = V.sylvara_vines(t, True, 99, True), V.sylvara_vines(t, True, 99, False)
    changed = np.abs(full.c - knot.c).max(-1) + np.abs(full.a - knot.a) > 0.004
    full.c[~changed] = 0
    full.a[~changed] = 0
    return full


def bolt(i, n=9):
    """origin = the bolt's head; frames 0..n-2 cover the flight (the tail grows behind it), the last one is the arrival"""
    L = Layer(150, 44, 118, 22)
    if i == n - 1:
        L.ramp(L.blob(0, 0, 24, 18, 1.8) * 1.2, [(0, V.D_TEAL), (0.5, V.D_CYAN), (0.9, V.WHITE)], 0.9, 0.6)
        return L
    tail = 26 + 84 * i / (n - 2)
    k = np.linspace(0, 1, 50)
    p = np.stack([-tail * (1 - k) + 6, np.zeros(50)], 1)
    w = 15 * np.clip(k * 1.05, 0.03, 1) ** 0.9 * np.clip((1 - k) * 12, 0, 1) ** 0.7
    L.over(L.blur(L.ribbon(p, w * 1.7), 2.6), V.D_TEAL, 0.9)
    for f, c, a in ((1.25, V.D_INK, 0.85), (0.98, V.D_TEAL, 1), (0.62, V.D_CYAN, 1), (0.32, V.WHITE, 1)):
        L.over(L.ribbon(p, w * f), c, a)
    for s in (-1, 1):
        q = np.stack([p[:, 0] * 0.92 - 3, s * (5 + 4 * (1 - k)) * np.clip((1 - k) * 5, 0, 1)], 1)
        ww = 4.5 * np.sin(math.pi * k) ** 1.5
        L.over(L.ribbon(q, ww), V.D_INK, 0.85)
        L.over(L.ribbon(q, ww * 0.45), V.D_CYAN)
    return L


def seconds(fn, t0, t1, step=F, **kw):
    n = round((t1 - t0) / step)
    return dict(fn=fn, ts=[t0 + (i + 0.5) * step for i in range(n)], ms=step * 1000, **kw)


T0 = V.V_LOOP
STEP = T0 / 25
JOBS = {
    'raven-s2-gather-back': seconds(lambda t: V.raven_ring(t, False), 0.08, 0.40),
    'raven-s2-gather-front': seconds(lambda t: V.raven_ring(t, True), 0.08, 0.40),
    'raven-s2-ring-back': seconds(lambda t: V.raven_ring(t, False), 0.40, 1.10),
    'raven-s2-ring-front': seconds(lambda t: V.raven_ring(t, True), 0.40, 1.10),
    'raven-s2-burst': seconds(V.raven_burst, V.R_HIT, V.R_HIT + 0.8),
    'sylvara-s2-whip': seconds(whip, 0, 0.48),
    'sylvara-s2-vine-in-back': seconds(lambda t: V.sylvara_vines(t, False, 99, False), 0, T0, STEP),
    'sylvara-s2-vine-in-front': seconds(lambda t: V.sylvara_vines(t, True, 99, False), 0, T0, STEP),
    'sylvara-s2-vine-back': seconds(lambda t: V.sylvara_vines(t, False, 99, False), T0, 2 * T0, STEP),
    'sylvara-s2-vine-front': seconds(lambda t: V.sylvara_vines(t, True, 99, False), T0, 2 * T0, STEP),
    'sylvara-s2-vine-out-back': seconds(lambda t: V.sylvara_vines(t, False, 2 * T0, False), 2 * T0, 2 * T0 + 0.55),
    'sylvara-s2-vine-out-front': seconds(lambda t: V.sylvara_vines(t, True, 2 * T0, False), 2 * T0, 2 * T0 + 0.85),
    'forge-core-call': seconds(V.guardian_core, 0, 0.8),
    'forge-core-call-ground': seconds(V.guardian_ground, 0, 0.8, sym=True),
    'forge-core-blast': seconds(V.guardian_core, 0.8, 2.1),
    'forge-core-blast-ground': seconds(V.guardian_ground, 0.8, 2.1, sym=True),
    'linxue-s2-cranes-back': seconds(lambda t: V.linxue_cranes(t, False), V.C_IN, V.C_HEAL),
    'linxue-s2-cranes-front': seconds(lambda t: V.linxue_cranes(t, True), V.C_IN, V.C_HEAL),
    'linxue-s2-heal-back': seconds(lambda t: V.linxue_cranes(t, False), V.C_HEAL, V.C_HEAL + 0.75),
    'linxue-s2-heal-front': seconds(lambda t: V.linxue_cranes(t, True), V.C_HEAL, V.C_HEAL + 1.05),
    'sylas-ult-rings-back': seconds(lambda t: V.sylas_rings(t, False), 0.56, V.Y_FIRE),
    'sylas-ult-rings-front': seconds(lambda t: V.sylas_rings(t, True), 0.56, V.Y_FIRE),
    'sylas-ult-break-back': seconds(lambda t: V.sylas_rings(t, False), V.Y_FIRE, V.Y_FIRE + 0.64),
    'sylas-ult-break-front': seconds(lambda t: V.sylas_rings(t, True), V.Y_FIRE, V.Y_FIRE + 0.64),
    'sylas-ult-lance': dict(fn=bolt, ts=list(range(9)), ms=50, sym=True),
    'sylas-ult-wake': seconds(lambda t: V.sylas_lance(t, SPAN, 0.19), V.Y_FIRE + 0.19, V.Y_FIRE + 0.60, span=True),
    'tangxun-s1-coil': seconds(X.tx_coil, 0, 13 * F),
    'tangxun-s1-blast': seconds(X.tx_release, 0, 0.4),
    'tangxun-s1-drill': dict(fn=X.tx_fang, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s1-wake': seconds(X.tx_wake, 0, 0.5, span=True),
    'tangxun-s1-bite': seconds(X.tx_bite, 0, 0.6),
    'tangxun-s2-nail': dict(fn=X.tx_blade, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s2-cutter': dict(fn=X.tx_cutter, ts=list(range(9)), ms=50, sym=True),
    'tangxun-s2-chain-a': seconds(lambda t: X.tx_chain(t, -10), 0, 15 * F, span=True),
    'tangxun-s2-chain-b': seconds(lambda t: X.tx_chain(t, 9), 0, 8 * F, span=True),
    'tangxun-s2-snap-a': seconds(lambda t: X.tx_chain(t, -10, True), 0, 0.5, span=True),
    'tangxun-s2-snap-b': seconds(lambda t: X.tx_chain(t, 9, True), 0, 0.5, span=True),
    **{f'tangxun-s2-bind-{n}-{side}': seconds(lambda t, r=r, f=side == 'front': X.tx_bind(t, r, f), 0, k * F)
       for r, (n, k) in enumerate((('a', 15), ('b', 8))) for side in ('back', 'front')},
    'tangxun-s2-sever': seconds(X.tx_sever, 0, 0.75),
    'raven-ult-axe': seconds(X.raven_axe, 0, X.X_HIT, X.X_HIT / 14),
    'raven-ult-crater': seconds(X.raven_crater, 0, 1.4),
    'raven-ult-quake': seconds(X.raven_quake, 0, 0.8),
    'yuezheng-s2-tiger': seconds(X.yz_tiger, 0, 0.46, F / 1.5),
    'yuezheng-s2-burst': seconds(X.yz_burst, 0, 0.73),
    'kael-s1-sunder': seconds(X.kael_sunder, 0, 0.8),
    'kael-s2-cut': seconds(X.kael_cut, 0, 13 * F),
    'kael-s2-cross': seconds(X.kael_cross, 0, 0.8),
}


def frame(name, i):
    cv2.setNumThreads(1)
    L = JOBS[name]['fn'](JOBS[name]['ts'][i])
    return L.image(), L.ox * S, L.oy * S


def pack(name, got):
    job = JOBS[name]
    ims = np.stack([g[0] for g in got])
    ox, oy = got[0][1:]
    H, W = ims.shape[1:3]
    seen = ims[..., 3].max(0) > 2
    ys, xs = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
    x0, x1, y0, y1 = max(0, xs[0] - 1), min(W, xs[-1] + 2), max(0, ys[0] - 1), min(H, ys[-1] + 2)
    if job.get('span'):                            # exactly tip -> target, mirrored: a tether is drawn from the target back
        x0, x1 = int(ox), int(ox + SPAN * S)
    if job.get('sym') or job.get('span'):          # origin in the exact middle of the frame
        r = int(math.ceil(max(oy - y0, y1 - oy)))
        y0, y1 = int(oy - r), int(oy + r)
        if job.get('sym'):
            r = int(math.ceil(max(ox - x0, x1 - ox)))
            x0, x1 = int(ox - r), int(ox + r)
        pad = max(0, -x0, -y0, x1 - W, y1 - H)
        ims = np.pad(ims, ((0, 0), (pad, pad), (pad, pad), (0, 0)))
        x0, x1, y0, y1, ox, oy = x0 + pad, x1 + pad, y0 + pad, y1 + pad, ox + pad, oy + pad
    ims = ims[:, y0:y1, x0:x1]
    pivot = [round((ox - x0) / (x1 - x0), 5), round((oy - y0) / (y1 - y0), 5)]
    if job.get('span'):
        ims, pivot = ims[:, :, ::-1], [0, 0.5]
    n, h, w = ims.shape[:3]
    return ims.transpose(1, 0, 2, 3).reshape(h, n * w, 4), dict(frames=n, w=w, h=h, frameMs=round(job['ms'], 3), pivot=pivot)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'public/sprites'
    names = [n for n in JOBS if len(sys.argv) < 3 or sys.argv[2] in n]
    rep_file = f'{HERE}/vfx_ref_report.json'
    rep = json.load(open(rep_file)) if os.path.exists(rep_file) else {}
    todo = [(n, i) for n in names for i in range(len(JOBS[n]['ts']))]
    with Pool(4) as pool:
        got = pool.starmap(frame, todo, chunksize=3)
    for n in names:
        im, info = pack(n, [g for (m, _), g in zip(todo, got) if m == n])
        Image.fromarray(im).save(f'{out}/fx-{n}.png')
        rep[n] = info
        print(n, info)
    json.dump({n: rep[n] for n in JOBS if n in rep}, open(rep_file, 'w'), indent=1)


if __name__ == '__main__':
    main()
