# Regulus with Blender models — Claude, 2026-12-27

Branch `wip/claude-vfx-regulus-blender`, on top of the unmerged `wip/claude-vfx-regulus-drafts`. In the game on this branch, pending visual review; not merged.

User: "สร้าง Blender เฉพาะของ regulus". Everything solid in the code drafts is now a ray-traced model; fire, light, smoke and sparks are still drawn by code and burn between the models. The painted hall, throne, gates and weapons stay. Clips are code draft | Blender, frame by frame on the real battle page.

| Attack | Clip | Modelled |
| --- | --- | --- |
| Royal Lance (หอกสั่งตาย) | [lance.mp4](lance.mp4) | A seal of black marble in a gilded ring with rubies. Twelve swords lie in it, tarnished; one after the other wakes to polished gold, rises and points at the condemned. The lance breaks the floor into slabs of veined marble that stand on edge, and throws the twelve swords aside |
| Treasury Rain (พิพากษาพันศาสตรา) | [rain.mp4](rain.mp4) | The seal with eight blades of ruby under every hero. Crystals of ruby burst through the marble and burn away |
| Imperial Barrage (ทัณฑ์ศาสตราถล่มหล้า) | [barrage.mp4](barrage.mp4) | The lane: a framed plate of marble with a golden sword in every cell, molten ruby in the joints, a rope of gold along both edges. Slabs stand up where a weapon lands. A second mane of gold turns behind the great gate |
| Open Vault (second half) | [wake.mp4](wake.mp4) | Real coins with a sun on them, and cut rubies, emeralds, sapphires and amethysts |
| Basic attack | [blade.mp4](blade.mp4) | The marble splits into slabs |
| The throne | in every clip | A lion's mane of gilded locks with twelve rubies instead of the drawn ring, turning slowly for the whole fight |
| The two stones | in the fights | Two gilded rings that turn against each other; the stones break into facets of ruby and topaz |

Cast times, targets, areas, damage and the moment of every hit are unchanged.

## In real fights

Fought to the end in Pixi and DOM at 1440 × 860 and in Pixi at 844 × 390, every attack seen, no page errors (`tools/dev/vfx-regulus-battle.cjs`).

![Royal Lance, Treasury Rain, Imperial Barrage and the awakening in a real fight](fight.jpg)

## Weight

The strips of this fight weigh 8.8 MB, the code drafts weighed 9.0 MB; 119 MB of pictures in memory instead of 113 MB. Frame times on a computer without a graphics card: median 33 ms and slowest twentieth 67 ms (drafts 33 and 83 ms), at phone size 17 and 33 ms. Both typechecks, 1,537 Karma tests and the production build (936 kB initial, no file over 25 MB) pass. Not tried on a real phone.

Known limit, not new: his scene paints on canvases as wide as the board, so on phones and very wide screens the gates and the mane end at the edge of the board.

## Rebuild

New Blender scenes in `tools/sprites/hd/`: `b_regalia` (seals, rings, mane, lane, coins, jewels) and `b_vault` (breaking marble, thorns, rubble, the flung swords). `regulus.py` and `regulushit.py` hold the measures both sides share and lay the renders between the light; `night()` in `regulus.py` grades them for his dark hall. New strip `rg14-aureole` is a single picture, his scene turns it.

```bash
python tools/sprites/hd/blend.py regulus        # needs bpy, about 27 minutes on two cores
python tools/sprites/hd/bake.py public/sprites regulus && python tools/sprites/hd/apply.py && npm run sprites:optimize
```
