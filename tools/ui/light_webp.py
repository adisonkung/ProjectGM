#!/usr/bin/env python3
"""
Runtime WebP for large painted UI art: lossy colour (q90, more where grain needs it), nearly exact alpha (95). About a third of the lossless size
with no difference the eye finds; the immutable sources in assets/ stay the masters.

  python3 tools/ui/light_webp.py public/a.webp public/b.webp …   re-encode lossless files in place (lossy ones are left)
Used by export_locked_cutins.py and export_bailong_cutin.py.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import io
import math
import sys

import numpy as np
from PIL import Image

QUALITIES = (90, 94, 97)
MIN_PSNR = 33.0                                 # dB of what is seen (colour × alpha); fails the export below this


def psnr(a, b):
    """over the premultiplied colours: what the screen shows"""
    def seen(im):
        p = np.asarray(im.convert('RGBA'), np.float32)
        return p[..., :3] * (p[..., 3:] / 255)
    error = float(((seen(a) - seen(b)) ** 2).mean())
    return 99.0 if error == 0 else 10 * math.log10(255 ** 2 / error)


def verify(image, output):
    with Image.open(output) as made:
        assert made.size == image.size, output
        value = psnr(image, made)
    assert value >= MIN_PSNR, f'{output} {value:.1f} dB'
    return value


def encode(image):
    """the lightest quality that still looks the same: (bytes, dB), None when none does"""
    for quality in QUALITIES:
        out = io.BytesIO()
        image.save(out, 'WEBP', quality=quality, alpha_quality=95, method=6)
        value = psnr(image, Image.open(out))
        if value >= MIN_PSNR:
            return out.getvalue(), value
    return None


def save(image, output):
    data, value = encode(image)
    Path(output).write_bytes(data)
    return value


def lossless(path):
    data = Path(path).read_bytes()
    at = 12
    while at + 8 <= len(data):                  # RIFF chunks
        if data[at:at + 4] == b'VP8L':
            return True
        at += 8 + int.from_bytes(data[at + 4:at + 8], 'little') + (data[at + 4] & 1)
    return False


def convert(path):
    before = Path(path).stat().st_size
    if not lossless(path):
        return path, before, before, 0
    with Image.open(path) as im:
        image = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info else 'RGB')
    made = encode(image)
    if not made or len(made[0]) > before * .85:  # grain that costs as much either way
        return path, before, before, 0
    Path(path).write_bytes(made[0])
    return path, before, len(made[0]), made[1]


if __name__ == '__main__':
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(convert, sys.argv[1:]))
    for path, before, after, value in rows:
        print(f'{before // 1024:6d} → {after // 1024:5d} KB  {value:4.1f} dB  {path}')
    print(f'{sum(r[1] for r in rows) / 1e6:.1f} → {sum(r[2] for r in rows) / 1e6:.1f} MB')
