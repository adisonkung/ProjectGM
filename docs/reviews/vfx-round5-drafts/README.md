# Eight skill effects, round 5 · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round5`, on top of the unmerged `wip/claude-vfx-blender-round4`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

All 37 effects that had not been redrawn were played in the sprite lab; these eight looked weakest next to the redrawn ones. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Bai Long S2 | [bailong-s2.mp4](bailong-s2.mp4) | The spear drags the moon through the column: a crescent of cratered moon rock with the river in its wake |
| Mo Ye S1 | [moye-s1.mp4](moye-s1.mp4) | The first thrust opens a black orchid in the wound, the second cut takes it in two and the halves fall apart in petals |
| Vaelric S1 | [vaelric-s1.mp4](vaelric-s1.mp4) | A pane of black glass stands where each target is. He goes through it; it holds for a breath, then hangs in shards that show a red sky. No raven, no paired side strokes |
| Lysa S1 | [lysa-s1.mp4](lysa-s1.mp4) | A laurel of gold leaf winds up round the ally, closes over the head as a crown and lets its leaves go |
| Mirelle S2 | [mirelle-s2.mp4](mirelle-s2.mp4) | Frost draws a snow crystal under the enemies while she reads, then ribs of ice shoot up, lock like a cage and burst. A rooted enemy gets a cuff of ice |
| Aren S1 | [aren-s1.mp4](aren-s1.mp4) | The sun comes up with his blade: a disc of engraved gold rises behind the target and burns away |
| Nyra Ultimate | [nyra-ult.mp4](nyra-ult.mp4) | A seal opens in the sky, a mountain of amethyst comes through it, buries itself among smaller crystals and breaks. Her circle and aura of 2026-12-12 stay |
| Sylvara Ultimate | [sylvara-ult.mp4](sylvara-ult.mp4) | One arrow goes up and a crown of leaves opens over the enemies. Emerald arrows pour out of it without a pause (user 2026-12-10: one shower) and flower where they strike |

Effects follow the existing clip events. No combat values, areas or timings change.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites bailong-s2,moye-s1,vaelric-s1,lysa-s1,mirelle-s2,aren-s1,nyra-ult,sylvara-ult
```

```bash
git apply docs/reviews/vfx-round5-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=round5 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

`sketch.py` draws the stand-ins for solid things. The baked strips are not committed; optimized they weigh about 11 MB. Specs that name the old effects need the new names once a draft goes into the game.

Still rough: Sylvara's crown of leaves appears and leaves in one frame, because the shower is one loop.
