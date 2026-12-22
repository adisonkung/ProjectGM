# VFX samples from the reference clip (preview only)

User 2026-12-22: "ลองทำหลายๆ สกิลให้ดูหน่อย", after sharing a reel of six effects. These are samples to pick from. Nothing is bound in `sprites.ts`, and the game is unchanged.

Each clip shows the shipped effect on the left and the sample on the right, using the real map, sprite sheets, clip timing and FxDef boxes. The stage is composed by a script, not recorded in the game.

| Clip | Skill | Idea taken from the reference | Our version |
| --- | --- | --- | --- |
| [raven.mp4](raven.mp4) | Raven S2 | spinning red crescent, then a burst | tilted crimson ring behind and in front of him, long cut, twisting silk ribbons |
| [sylvara.mp4](sylvara.mp4) | Sylvara S2 | thorn vine that flowers | a whip strikes, vines knot around the rooted target, blossoms open, petals scatter when the 2 s root ends |
| [guardian.mp4](guardian.mp4) | Ancient Forge Guardian, Forge Core Detonation | magma block that cools, then explodes | a basalt core over each target glows, cools, drops and detonates at the 1.0 s cast end |
| [linxue.mp4](linxue.mp4) | Lin Xue S2 | paper cranes on a ribbon, pillar | cranes circle the ally and spiral in, a jade pillar lands on the heal, three cranes fly off. The current Qi Guard dome stays |
| [sylas.mp4](sylas.mp4) | Sylas Ultimate | three rings in a line, beam | rune rings open along the shot during the 1.2 s hold, the bolt shatters them. The current aura, target lock and impact stay |

The sixth effect (a glowing manta ray) has no sample: no hero has a matching theme yet.

The shapes, palettes and code are our own. No art or code from the reference is used.

## Rebuild

```bash
npx tsc -p tsconfig.sim.json && node tools/dev/vfx-ref-data.cjs > /tmp/vfx.json
python3 tools/sprites/vfx_ref_samples.py /tmp/vfx.json docs/reviews/vfx-ref-samples
```

Drawing kit: `tools/sprites/vfx_kit.py`. Add a name (`raven`) to render one clip, and `--sheet t0 t1 count` for a still sheet.

## Before any of these ships

- Bake the chosen layers to strips, bind them in `sprites.ts`, run `npm run sprites:optimize`, then check Pixi and DOM.
- Layers behind and in front of a unit need separate strips. Sylvara's vines must follow the real root status, which can end early.
- The Guardian's core must be removed if the cast is interrupted.
