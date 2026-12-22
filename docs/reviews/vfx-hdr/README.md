# The eleven new skill effects, redrawn with real light

User 2026-12-22, after seeing the effects in [vfx-ref-samples](../vfx-ref-samples/README.md) and [vfx-six-skills](../vfx-six-skills/README.md): "รูปแบบดีแล้ว แต่ vfx วาดไม่สวยไม่อลังการเหมือนงาน ref". The concept, timing, layers and FX keys of all eleven skills stay. Every frame is redrawn. [Captures from real fights](in-game.jpg). Pending visual review.

Each clip shows the version the user commented on at the left and the new drawing at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is drawn now |
| --- | --- | --- |
| [raven-s2.mp4](raven-s2.mp4) | Raven S2 | silk filaments of blood light in the ring, a white-hot cut, shaded ribbons, smoke |
| [raven-ult.mp4](raven-ult.mp4) | Raven Ultimate | an engraved metal axe with a burning edge, blood crystals out of the split floor, tumbling stones |
| [tangxun-s1.mp4](tangxun-s1.mp4) | Tang Xun S1 | a glass fang inside a drill of wind threads |
| [tangxun-s2.mp4](tangxun-s2.mp4) | Tang Xun S2 | lit chain links, a crescent cutter, links flying apart |
| [kael-s1.mp4](kael-s1.mp4) | Kael S1 | an embossed steel shield cut open with glowing torn lips |
| [kael-s2.mp4](kael-s2.mp4) | Kael S2 | hot cuts with flame on them, a cross that bursts |
| [yuezheng-s2.mp4](yuezheng-s2.mp4) | Yue Zheng S2 | a sculpted tiger head of living flame, stripes, fangs, burning mane |
| [sylas-ult.mp4](sylas-ult.mp4) | Sylas Ultimate | engraved rune rings with lightning between them, shattered by the lance |
| [linxue-s2.mp4](linxue-s2.mp4) | Lin Xue S2 | folded paper cranes on silk, a jade pillar of water light |
| [sylvara-s2.mp4](sylvara-s2.mp4) | Sylvara S2 | twisted vines with thorns and veined leaves, lit petals |
| [forge.mp4](forge.mp4) | Ancient Forge Guardian | a cracked lava core with molten seams, a fluid fire blast |

Damage, cooldowns, targets, cast times and the times of every hit are unchanged.

## How it is drawn

`tools/sprites/hd/` renders each frame in linear light with values far above white, then adds bloom and tone-maps it.

- `kit.py`: canvas with separate matter and light, 2D fluid smoke and fire, streak sparks, tumbling lit stones, stems, glass, metal, lightning, cracks.
- `rocks.npz`: stones modelled in Blender (`rocks.py`, needs `bpy`). `tiger.npz`: the tiger head sculpture (`tiger.py`).
- One module per hero with a `JOBS` table (strip name, frame times).
- Light carries its own alpha, so normal blending glows on every map. Faint haze is cut and all light ends before the frame does.

All art is our own. Nothing from the reference clip is used.

## Rebuild

```bash
pip install numpy scipy opencv-python-headless numba pillow
```

```bash
python tools/sprites/hd/bake.py public/sprites
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

`bake.py public/sprites kael` bakes only matching strips. `apply.py` writes the frame sizes, pivots and scales into `sprites.ts` and `daily-dungeon-presentation.ts`. `sheet.py <module> <strip> <out.png>` previews frames on two maps.

The optimizer stores these strips as WebP q84 with alpha 75. At q90 the dithered glows took three times the space with no visible gain. Total download of the eleven skills: 23.8 MB, before 11.7 MB.

Checks: `tools/dev/vfx-hd-clips.cjs` (`stills` for exact times, `clips` for these comparisons), `tools/dev/vfx-ref-battle.cjs` and `tools/dev/vfx-six-battle.cjs` (real fights).
