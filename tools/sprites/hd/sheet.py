"""Contact sheet of one job on two real battle backgrounds: python sheet.py <module> <job> <out.png> [frames=8] [unit sheet row col dx dy]"""
import importlib
import os
import sys
import time

import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(2)
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../public'))


def bg(name, w, h, zoom):
    im = np.array(Image.open(f'{ROOT}/backgrounds/{name}.webp').convert('RGB'))
    H, W = im.shape[:2]
    c = im[int(H * .62):int(H * .62) + int(h / zoom), int(W * .3):int(W * .3) + int(w / zoom)]
    return cv2.resize(c, (w, h), interpolation=cv2.INTER_CUBIC)


def hero(sheet, row, col, cw, ch, k):
    s = Image.open(f'{ROOT}/sprites/{sheet}').convert('RGBA').crop((col * cw, row * ch, (col + 1) * cw, (row + 1) * ch))
    return np.array(s.resize((int(cw * k), int(ch * k)), Image.LANCZOS))


def paste(b, im, x, y):
    x, y = int(x), int(y)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(b.shape[1], x + im.shape[1]), min(b.shape[0], y + im.shape[0])
    if x1 > x0 and y1 > y0:
        q = im[y0 - y:y1 - y, x0 - x:x1 - x]
        a = q[..., 3:].astype(np.float32) / 255
        b[y0:y1, x0:x1] = (b[y0:y1, x0:x1] * (1 - a) + q[..., :3] * a).astype(np.uint8)


def main():
    mod, name, out = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    unit = sys.argv[5:] if len(sys.argv) > 5 else None
    job = importlib.import_module(mod).JOBS[name]
    ts = np.asarray(job['ts'])
    pick = np.unique(np.linspace(0, len(ts) - 1, n).astype(int))
    t0 = time.time()
    frames = []
    for L in job['fn'](list(ts[pick])):
        Ls = L if isinstance(L, (list, tuple)) else (L,)
        frames.append(([q.image() for q in Ls], Ls[0]))
    rows = []
    cols = min(len(frames), 4)
    for b in ('forest-1', 'heart-1'):
        r = []
        for ims, L in frames:
            h, w = ims[0].shape[:2]
            base = bg(b, w, h, 1.1 * L.px)
            under = ims[:1] if len(ims) > 1 else []
            for im in under:
                paste(base, im, 0, 0)
            if unit:
                s, row, col, cw, ch, dx, dy = unit[0], *map(float, unit[1:7])
                f = len(unit) > 7
                sp = hero(s, int(row), int(col), int(cw), int(ch), L.px)
                sp = sp[:, ::-1] if f else sp
                paste(base, sp, (L.ox + dx - cw / 2) * L.px, (L.oy + dy - ch) * L.px)
            for im in ims[len(under):]:
                paste(base, im, 0, 0)
            r.append(base)
        while len(r) % cols:
            r.append(np.zeros_like(r[0]))
        rows += [np.hstack(r[i:i + cols]) for i in range(0, len(r), cols)]
    g = np.vstack(rows)
    k = min(1, 2300 / g.shape[1], 2300 / g.shape[0])
    Image.fromarray(g).resize((int(g.shape[1] * k), int(g.shape[0] * k)), Image.LANCZOS).save(out)
    print(name, len(frames), 'frames', round(time.time() - t0, 1), 's', g.shape)


if __name__ == '__main__':
    main()
