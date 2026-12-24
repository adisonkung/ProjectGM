# The boss skills that were left · code drafts — Claude, 2026-12-24

Branch `wip/claude-vfx-boss-drafts-2`, on top of the unmerged `wip/claude-vfx-blender-boss`. Drafts only: **the game itself is unchanged**, the user picks which of them get Blender models.

User, once more after the first eight were in the game: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนสกิล ฮีโร่ วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref", then "ต่อเลย". These are the eleven skills the first round did not reach. Clips are old | draft, recorded in the real sprite lab.

| Skill | Clip | Draft |
| --- | --- | --- |
| Alpha Wolf F3, Alpha Howl | [alpha-howl.mp4](alpha-howl.mp4) | The full moon climbs behind him while he howls. At the end a giant wolf of moonlight throws its head back and the sound goes out in rings. Every wolf he commands wears a mantle of moonlight for as long as the buff lasts |
| Alpha Wolf F3, Charge-Claw | [alpha-claw.mp4](alpha-claw.mp4) | A silver streak and three hooked cuts through the target |
| Elder Treant F10, Call of the Forest | [treant-call.mp4](treant-call.mp4) | Nine mossy standing stones rise round him and their signs light one after another, so the three seconds to interrupt can be read. Buds as tall as a man grow on the summoned cells and open around the beasts |
| Elder Treant F10, Bark Guard | [treant-guard.mp4](treant-guard.mp4) | A golden wreath of branches, plaited roots and a shield of heartwood that stand for exactly as long as the status |
| Sicklehorn F13, Moon Snare | [sicklehorn-snare.mp4](sicklehorn-snare.mp4) | A horned moon rises behind him over blue mushrooms. Horns of bone close over every rooted hero, bound with threads of light, and crumble when the root ends |
| Sicklehorn F13, Crescent Gore | [sicklehorn-gore.mp4](sicklehorn-gore.mp4) | A crescent of moonlight runs forward and antler tines break out of the ground in three lanes behind it |
| Forest Oblivion F20, Root Crush | [oblivion-crush.mp4](oblivion-crush.mp4) | The marked 2 × 3 cells turn out to be a mouth: the ground sinks, root fangs stand up all round it and bite shut |
| Forest Oblivion F20, Dark Mist Collapse | [oblivion-mist.mp4](oblivion-mist.mp4) | Night runs from his crown over the ground and becomes a black mere with drowned birches and corpse lights, as large as the zone and there as long as the zone |
| Grand Training Sentinel, Training Slam | [sentinel-slam.mp4](sentinel-slam.mp4) | The joints and signs of a buried drill floor light up on both sides. His fists fall and twelve carved slabs leap up, row after row |
| Grand Training Sentinel, Trial Pulse | [sentinel-pulse.mp4](sentinel-pulse.mp4) | Eight carved stones close round his heart like a gate. The stamp throws them apart and a breaker of turquoise light rolls down the lane both ways |
| Ancient Forge Guardian, Furnace Breath | [furnace-breath.mp4](furnace-breath.mp4) | The air runs into his throat until it is white; then a flood of fire three lanes wide with liquid iron in it, to the edge of the board. A pool of slag stays on one cell |

Effects follow the existing cast times, areas, statuses and events. No combat values change. Optimized, the eleven drafts weigh about 29 MB; the Blender versions will be packed as in the last round.

## Drawing

New modules in `tools/sprites/hd/`: `alphawolf`, `treantwild`, `sicklehorn`, `oblivion2`, `sentinel`, `furnace`, and `standin` (code stand-ins for bark, stone and thorns that Blender models replace later).

```bash
python tools/sprites/hd/bake.py public/sprites alpha-howl,alpha-mantle,alpha-claw,elder-treant-ring,elder-treant-bud,elder-treant-guard,sicklehorn-,oblivion-maw,oblivion-mere,sentinel-,furnace-draw,furnace-blast,furnace-slag
```

```bash
git apply docs/reviews/vfx-boss-drafts-2/wiring.patch && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The wiring patch binds the drafts under `aw11-*`, `et11-*`, `sh11-*`, `fo11-*`, `ts11-*`, `af11-*`. It also holds three small generic additions they need: an arrival effect may play on after the summoned units step out (`arrival.play`), a ground wave may have a paired depth layer, and the sprite lab puts a cast effect with a `groundArea` on its cells, as the battle page does. Clips: `SET=boss2 LABEL='ร่าง' node tools/dev/vfx-hd-clips.cjs clips <old url> <draft url> <dir>`.
