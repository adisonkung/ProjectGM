# Regulus, the weekly boss — Claude, 2026-12-27

Branch `wip/claude-vfx-regulus-drafts`, on top of the unmerged `wip/claude-vfx-monster-drafts`. Drawn by code, no Blender. In the game on this branch, pending visual review; not merged.

User: "ต่อไป", after the monsters. Regulus was the last boss with old effects. The painted pictures of his hall, throne, gates, weapons and the great gate stay as they are. What was weak was everything that shines: every hit was a flat four-pointed star, the mark over a hero a small crown and a triangle of light, the condemned lane one red band with arrows. Clips are old | new, frame by frame on the real battle page.

| Attack | Clip | New |
| --- | --- | --- |
| Basic attack | [blade.mp4](blade.mp4) | The weapon breaks out of its gate in a ring of gold and trails fire. The marble splits where it lands |
| Royal Lance (หอกสั่งตาย) | [lance.mp4](lance.mp4) | A golden seal is burnt into the floor under the condemned: twelve swords that point at him and fill with molten metal one after the other, so the last one counts the last moment of the cast. The gate grows and burns. The lance is a third longer, stands in the floor for a moment and falls to gold dust |
| Treasury Rain (พิพากษาพันศาสตรา) | [rain.mp4](rain.mp4) | The same seal in ruby under every hero. The vault empties: one weapon for each hero at the moment of the hit, fifteen more into the floor round their feet. The ruby of the door breaks out of the ground in thorns |
| Imperial Barrage (ทัณฑ์ศาสตราถล่มหล้า) | [barrage.mp4](barrage.mp4) | His gates turn into comets that meet in the great gate, which opens with a blast and a mane of fire. The lane is a strip of runes with a sword inlaid in every cell; it goes dark behind the front of the weapons. Every weapon opens a jet of fire |
| Open Vault (second half) | [wake.mp4](wake.mp4) | The treasury bursts open behind him, gold coins fly. For the rest of the fight he wears a lion's mane of fire |
| The two stones | in the fights | A turning ring of runes under each, ruby and then gold. They break into cut gems |

Cast times, targets, areas and damage are unchanged, and so is the moment of every hit. The extra weapons of the rain land after the hit and hurt nobody.

One old mistake fixed on the way: the 76 embers round the throne all lay on one line and looked like a red ribbon across him.

## In real fights

Fought to the end in Pixi and DOM at 1440 × 860 and in Pixi at 844 × 390, every attack seen, no page errors (`tools/dev/vfx-regulus-battle.cjs`).

![Royal Lance, Treasury Rain, Imperial Barrage and the awakening in a real fight](fight.jpg)

## Weight

Both typechecks, 1,537 Karma tests and the production build pass. The fight downloads 9.0 MB more. Only the visible rectangle of every frame is kept, 113 MB in memory instead of about 200. On a computer without a graphics card the median frame time is the same as before (33 ms), the slowest twentieth goes from 67 to 83 ms. Not tried on a real phone.

Known limit, not new: his scene paints on canvases as wide as the board, so on phones and very wide screens the gates and the mane end at the edge of the board.

## Wiring

His scene does not use the effect layer of the board; it paints on two canvases of its own. The strips are registered as `rg14-*` in `sprites.ts` like all others, so the optimizer, the frame rectangles and the cache addresses work for them too.

- `pages/battle/regulus-strips.ts` opens the strips (loaded before the fight starts) and draws them: one frame, a clip, a clip that follows the cast gauge, a trail laid along a curved flight, the tile of the lane.
- `regulus-attacks.ts` seals, flights, impacts and the weapons that stay in the floor. Impacts live by themselves once a volley has hit, whatever he does next.
- `regulus-barrage.ts` the barrage. The flat bursts, cones and crowns in `regulus-fx.ts` are gone.
- `tools/dev/vfx-regulus.cjs` stops the fight and sets his clock by hand, to record one attack frame by frame.

New modules in `tools/sprites/hd/`: `regulus` (seals, lane, trails, mane) and `regulushit` (impacts, awakening, breaking stones). `bake.py` can bake a tile that repeats to the side (`tile`), `apply.py` knows strips drawn at .75.

```bash
python tools/sprites/hd/bake.py public/sprites regulus && python tools/sprites/hd/apply.py && npm run sprites:optimize
```
