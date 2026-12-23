# Five Ultimates and three basic attacks, round 9 · code drafts — Claude, 2026-12-23

Branch `wip/claude-vfx-drafts-round9`, on top of the unmerged `wip/claude-vfx-blender-round8`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

These are the last five skills that had not been redrawn, all Ultimates. After them every S1, S2 and Ultimate of the roster is in the new style. The 21 basic attacks still have almost no effect (Han's arc even sits above his head, because its scale is 2/3 where 4/9 is right), so three of them are here as a sample. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Attack | Clip | Draft |
| --- | --- | --- |
| Lin Xue Ultimate | [linxue-ult.mp4](linxue-ult.mp4) | Water climbs round her and lifts a bud; she sends it into the ground and a pond as wide as the team opens, with curling waves along its edge. A pink lotus as high as a house rises out of it and opens in three rings: the outer petals with the heal, the second ring with the cleanse, the heart with the revival, when a pillar of dawn goes up and two paper cranes fly off. The fallen stands up in a small lotus of their own |
| Mordrienne Ultimate | [mordrienne-ult.mp4](mordrienne-ult.mp4) | She builds a tiny house of ash over her wand and throws it down. A black manor rises behind the target, burning green, a serpent's eye in its rose window, a scaled serpent winding through its towers. When the six seconds are over it falls to ash |
| Bai Long Ultimate | [bailong-ult.mp4](bailong-ult.mp4) | The same white dragon on the same way, now with pearl scales, antlers, mane, claws and a plume. It comes out of a whirl of water, winds round him, breathes, climbs and goes into the ground with the spear; there eight dragons of water stand up round the place, which makes nine |
| Vaelric Ultimate | [vaelric-ult.mp4](vaelric-ult.mp4) | Six black mirrors with his red shadow in them close round him and break. A glass coffin with candles stands round the target; each phantom's cut stays in it as a crack, and with the one hit all of it goes to pieces |
| Elira Ultimate | [elira-ult.mp4](elira-ult.mp4) | A chapel of light as large as the protected ground: ten ribs of gold grow out of the grass and close, a star takes fire where they meet and its light runs down through stained glass, blue at the top and clear where people stand. Two ribbons, gold and blue, walk round it for the six seconds; then the star lifts off and the gold goes up after it as sparks |
| Han basic attack | [basic-han.mp4](basic-han.mp4) | The sweep of the staff goes round him at the height of his hands, with dust off the ground and chips of stone where it lands |
| Mirelle basic attack | [basic-mirelle.mp4](basic-mirelle.mp4) | A snowflake at her fingertip, a splinter of ice with frozen breath behind it, a small flower of frost where it breaks |
| Sylvara basic attack | [basic-sylvara.mp4](basic-sylvara.mp4) | A ring of wind at the bow, an arrow with a head of green glass that takes leaves along, a burst of leaves where it goes in |

Kept as the user asked before: Bai Long's white dragon, its path and the five hit times; Vaelric's retreat, six phantom poses and the single hit at 3.93 s, no raven, no paired side strokes; shots at 80 % size.

The snake and dragon heads are sculptures (signed distance functions, `busts.py`), ray-marched once into a cache outside Git and lit per frame. The basic attacks are over in half a second on purpose, because they repeat all the time.

Effects follow the existing clip events. No combat values, areas or timings change. `wiring.patch` also lets the sprite lab show the `hitFx` of a projectile, as the battle page does.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites elira-ult-,mordrienne-ult-,vaelric-ult-,linxue-ult-,bailong-ult-,-atk-
```

```bash
git apply docs/reviews/vfx-round9-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=round9 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

The baked strips are not committed; optimized the five Ultimates weigh about 33 MB, which the final version has to bring down (round 8 went from 33 to 24.6 MB for eight skills). The three basic attacks weigh 0.6 MB together. Specs that name the old effects need the new names once a draft goes into the game.
