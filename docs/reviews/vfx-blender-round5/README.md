# Eight more skill effects with Blender models, round 5

User 2026-12-22, after the code drafts: "ทำ Blender ทั้ง 8 สกิล". Branch `wip/claude-vfx-blender-round5`, on top of the unmerged `wip/claude-vfx-blender-round4`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [bailong-s2.mp4](bailong-s2.mp4) | Bai Long S2 | a crescent of moon rock with craters and dark plains, lit from its rim, that breaks up in rubble |
| [moye-s1.mp4](moye-s1.mp4) | Mo Ye S1 | a black orchid that opens toward us, petal by petal; the second cut halves the real flower and both halves burn away among falling petals |
| [vaelric-s1.mp4](vaelric-s1.mp4) | Vaelric S1 | a pane of black glass that remembers a red dusk behind the spires of his house, broken in forty shards that turn and glint. No raven, no paired side strokes |
| [lysa-s1.mp4](lysa-s1.mp4) | Lysa S1 | a laurel of beaten gold with berries and plaited wire that climbs round the ally and closes as a crown, and a small wreath on her staff |
| [mirelle-s2.mp4](mirelle-s2.mp4) | Mirelle S2 | hewn ribs of ice with thorns that shoot up, lock over the 2×2 and burst; a cuff of ice crystals on a rooted enemy |
| [aren-s1.mp4](aren-s1.mp4) | Aren S1 | a sun of wrought gold: sixteen flames, script round the rim, two rows of petals, amber stones |
| [nyra-ult.mp4](nyra-ult.mp4) | Nyra Ultimate | a mountain of amethyst that falls out of the seal in the sky, stands in a crown of crystals, cracks and goes to pieces. Her circle and aura of 2026-12-12 stay |
| [sylvara-ult.mp4](sylvara-ult.mp4) | Sylvara Ultimate | a crown of leaves, runners and wild roses in the air, a ring of vines and grass on the ground, emerald arrows with leaf vanes. Still one shower without a pause (user 2026-12-10). Crown and ring now open and close instead of appearing at once |

The eight skills now download 11.4 MB instead of 4.1 MB.

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_ice.py` (amethyst, ice), `b_flora.py` (orchid, laurel, everything of Sylvara), `b_glass.py` (moon, sun, black mirror).
- Crystals and glass are cut beforehand into the convex cells they later fly apart in, so cracks and shards are the same pieces.
- `blend.put()` lays one small render many times, turned and scaled (arrows, roses, loose leaves).
- One generic addition in the game: `FxDef.pair` also works for field effects (`field-fx.ts`), so the ring on the ground and the crown above it start and end together.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py nyra-,mirelle-c,moye-,lysa-laurel,lysa-staff,sylvara-,bailong-moon,vaelric-,aren-sun
```

```bash
python tools/sprites/hd/bake.py public/sprites bailong-s2,moye-s1,vaelric-s1,lysa-s1,mirelle-s2,aren-s1,nyra-ult,sylvara-ult
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The scenes of this round take about 45 minutes on four cores.

Checks: `SET=round5 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round5 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
