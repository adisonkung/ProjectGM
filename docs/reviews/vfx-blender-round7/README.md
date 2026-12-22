# Eight more skill effects with Blender models, round 7

User 2026-12-22, after the code drafts: "ทำ Blender ทั้ง 8 สกิลเลย". Branch `wip/claude-vfx-blender-round7`, on top of the unmerged `wip/claude-vfx-drafts-round7`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [moye-s2.mp4](moye-s2.mp4) | Mo Ye S2 | swallowtails with black veins and wine-red glass between them, each with its own wing beat; the great pair of wings that opens behind her as she reappears, pleated along the veins |
| [vaelric-s2.mp4](vaelric-s2.mp4) | Vaelric S2 | the pane that the third cut breaks: 67 plates of real glass that reflect a red night, fly out on both sides of the hole and hang in its rim until it shuts |
| [draeven-s1.mp4](draeven-s1.mp4) | Draeven S1 | five spears of blood with wound edges that walk round him and drip; the ring of blood spikes that answers the fifth blow |
| [garrick-s1.mp4](garrick-s1.mp4) | Garrick S1 | lion shields of gold and blue enamel, the head and mane in full relief, a ring in its teeth. While he braces the same shield stands behind him as light |
| [garrick-ult.mp4](garrick-ult.mp4) | Garrick Ultimate | the city wall, block by block: gatehouse, slate roofs, lit windows, portcullis, lion banners that unroll, two knights on their hammers, the ghosts of the garrison on the walls. Gate Stance and Gate Ward stay |
| [yuezheng-ult.mp4](yuezheng-ult.mp4) | Yue Zheng Ultimate | the guardian general in red scale and gold with his tiger shield, cast anew for every height of the shield. No seal; the two orbiting armor layers stay |
| [lucien-s2.mp4](lucien-s2.mp4) | Lucien S2 | a hooded veil of red silk with gold embroidery that falls over the ally, a rosary of ruby and gold beads, a beating heart in a cage of thorns |
| [lucien-ult.mp4](lucien-ult.mp4) | Lucien Ultimate | six black wings, 228 feathers with fire in their edges, under a halo of iron thorns; at the release they turn white. White feathers ride the healing wave. The cross on his staff stays |

The eight skills now download 20.3 MB instead of 19.1 MB.

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound. One generic change outside the art: the battle page draws both depth layers of a retaliation burst (`FxDef.pair`), as it already did for status and field effects.

The dummies in the lab never hit back, so the burst of Draeven S1 is started by hand at 2.3 s in both halves of its clip. In the clips of the two guardian Ultimates the lab's ally stands one cell behind the hero, so that it does not cover the figure.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_guard.py` (Yue Zheng's general, the lion shields), `b_city.py` (the city wall), `b_swarm.py` (butterflies), `b_silk.py` (Lucien). `b_gore.py` and `b_glass.py` gained the blood spears and the broken pane.
- The general, the knights, the ghosts, the lion's mane and the heart are signed-distance sculptures (`colossus.py`, `tiger.py`) that `b_guard.cast()` turns into meshes, one material per part.
- The veil is one surface computed for every frame (`lucien2.drape`), so it can fall, sway and fold without a cloth simulation.
- `blend.shine()` lays a render that is only light, such as the shield outline.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py garrick-shields,garrick-outline,garrick-city,yuezheng-guard,draeven-lead,draeven-debt,draeven-spikes,moye-fly,moye-great,vaelric-panes,lucien-veil,lucien-heart,lucien-bead,lucien-six,lucien-quill
```

```bash
python tools/sprites/hd/bake.py public/sprites moye-s2,vaelric-s2-requiem,draeven-s1,garrick-s1,garrick-ult-gate,yuezheng-ult,lucien-s2,lucien-ult
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

Checks: `SET=round7 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round7 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
