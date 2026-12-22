# Eight skill effects with Blender models

User 2026-12-22, after the code drafts: "ทำ Blender ทั้ง 8 สกิล และ เรเวน s1 ไม่ต้องมีปีกอีกาดำ". Branch `wip/claude-vfx-blender-round3`, on top of the unmerged `wip/claude-vfx-six-skills`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [sylas-s2.mp4](sylas-s2.mp4) | Sylas S2 | blued steel bolts with light in their grooves. Bolts 1 and 2 stay stuck in the target, bolt 3 sets both off |
| [garrick-s2.mp4](garrick-s2.mp4) | Garrick S2 | an iron and gold war hammer the size of a gate, and floor slabs that heave up in the three lanes |
| [mirelle-s1.mp4](mirelle-s1.mp4) | Mirelle S1 | a snow crystal, an ice spear, a three-whorled ice flower that shatters |
| [nyra-s1.mp4](nyra-s1.mp4) | Nyra S1 | an amethyst comet and a geode that goes off |
| [raven-s1.mp4](raven-s1.mp4) | Raven S1 | two crossing cuts, a four-armed star of blood crystal that breaks. No raven wings and no feathers |
| [han-s1.mp4](han-s1.mp4) | Han S1 | a lacquer and gold pillar staff, a crag with gold light in its cracks |
| [fei-s2.mp4](fei-s2.mp4) | Fei S2 | a jade and gold recurve bow, a fletched arrow, golden leaves |
| [lysa-ult.mp4](lysa-ult.mp4) | Lysa Ultimate | wings of 57 layered feathers a side, each with its own shaft and barbs |

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound. The replaced strips were 1.0 MB, the new ones are 15.5 MB.

## How it is made

Solids and light are separate, so both can be reworked alone.

- `tools/sprites/hd/blend.py` renders the solids with Cycles, one linear premultiplied picture per effect frame, into `$HD_CACHE` (default `<tmp>/eldervane-hd`, about 45 MB, not in Git).
- `studio.py` holds the materials (cut crystal, worn steel, cracked stone), models and reflection rooms. The scenes are `b_gems.py`, `b_ground.py`, `b_arms.py` and `b_wings.py`.
- The hero modules (`sylas2.py`, `garrick2.py`, ...) draw smoke, sparks, cuts, rings and flares around them. `blend.lay()` puts a render between those layers, so highlights bloom like the rest.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow
```

```bash
python tools/sprites/hd/blend.py
```

```bash
python tools/sprites/hd/bake.py public/sprites sylas-s2,garrick-s2,mirelle-s1,nyra-s1,raven-s1,han-s1,fei-s2,lysa-ult
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The Blender step takes about 25 minutes on four cores. `blend.py nyra --quick` renders six small frames of the matching scenes, and `HD_QUICK=1` makes the modules use them.

Checks: `SET=round3 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
