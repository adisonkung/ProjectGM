"""Tang Xun hand VFX (user 2026-12-09: S1 / S2 looked like the basic attack), drawn in code, jade palette.

tx-s1-charge   jade energy gathers in his hand through the S1 hold (motes spiral in, orb swells, then collapses into
               the release) · 15 × 30 ms
tx-release     release flash at the hand when a knife leaves: star burst + ring + flying sparks · 9 × 30 ms
               (S1 at full size, S2 smaller on each of its three throws)

Normal blending with a dark-jade rim so it reads on bright grass. Imports the Aren helpers (Canvas, star, disc).
usage: python3 -I tools/sprites/tangxun_hand_vfx.py [out_dir=public/sprites]  → then `npm run sprites:optimize`
"""
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aren_vfx import Canvas, disc, ease_out, star, strip  # noqa: E402

JADE = np.array([47, 191, 138], np.float32) / 255
JADE_HI = np.array([200, 255, 228], np.float32) / 255
DEEP = np.array([12, 96, 66], np.float32) / 255
WHITE = np.array([1, 1, 1], np.float32)


def charge(n=15, size=72):
    rnd = random.Random(7)
    motes = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(22, 34), rnd.uniform(0.0, 0.5)) for _ in range(14)]
    frames = []
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(size, size)
        x, y = cv.grid()
        grow = ease_out(min(1, t / 0.8))
        r = 3 + 7 * grow if t < 0.87 else 10 * (1 - (t - 0.87) / 0.13) + 2
        cv.add(cv.glow(disc(x, y, c, c, r * 1.6), 4), DEEP, 0.55)
        cv.add(cv.glow(disc(x, y, c, c, r), 2.5), JADE, 0.9)
        cv.add(cv.glow(disc(x, y, c, c, r * 0.45), 1.2), JADE_HI, 1.0)
        for a0, d0, s0 in motes:
            p = (t - s0) / (1 - s0)
            if p <= 0 or p >= 1:
                continue
            d = d0 * (1 - ease_out(p))
            a = a0 + 2.2 * p
            mx, my = c + d * math.cos(a), c + d * math.sin(a)
            cv.add(cv.glow(disc(x, y, mx, my, 1.4), 0.8), JADE_HI, 0.9 * math.sin(math.pi * p))
        star(cv, x, y, c, c, 6 + 10 * grow, 0.5 + 0.5 * grow, color=JADE_HI)
        frames.append(cv.image())
    return frames


def release(n=9, size=96):
    rnd = random.Random(11)
    sparks = [(rnd.uniform(-0.9, 0.9), rnd.uniform(26, 44)) for _ in range(10)]
    frames = []
    c = size / 2
    for i in range(n):
        t = i / (n - 1)
        cv = Canvas(size, size)
        x, y = cv.grid()
        fade = (1 - t) ** 0.55
        ring_r = 6 + 34 * ease_out(t)
        ring = np.clip(1 - np.abs(np.hypot(x - c, y - c) - ring_r) / (2.5 * fade + 0.8), 0, 1)
        cv.add(cv.glow(ring, 1.5), DEEP, 0.7 * fade)
        cv.add(ring, JADE, fade)
        cv.add(ring * (ring > 0.6), JADE_HI, 0.6 * fade)
        core = 10 * (1 - ease_out(t)) + 1
        cv.add(cv.glow(disc(x, y, c, c, core * 1.5), 3), JADE, fade)
        cv.add(cv.glow(disc(x, y, c, c, core * 0.6), 1.2), WHITE, fade)
        star(cv, x, y, c, c, 30 * (1 - 0.5 * t), fade, color=JADE_HI, stretch=0.6)
        for ang, dist in sparks:            # thrown forward (to the right), mirrored by the facing in game
            d = dist * ease_out(t)
            sx, sy = c + d * math.cos(ang), c + d * math.sin(ang)
            cv.add(cv.glow(disc(x, y, sx, sy, 2.2 * fade + 0.6), 0.8), JADE_HI, fade)
            cv.add(cv.glow(disc(x, y, sx, sy, 3.5 * fade + 0.6), 1.5), DEEP, 0.4 * fade)
        frames.append(cv.image())
    return frames


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'public/sprites')
    for name, frames in (('fx-tangxun-s1-charge.png', charge()), ('fx-tangxun-release.png', release())):
        s = strip(frames)
        s.save(out / name, optimize=True)
        print(name, len(frames), frames[0].size)


if __name__ == '__main__':
    main()
