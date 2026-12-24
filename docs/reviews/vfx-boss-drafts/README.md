# Skills of the four tower bosses · code drafts — Claude, 2026-12-24

Branch `wip/claude-vfx-boss-drafts`, on top of the unmerged `wip/claude-smooth-loading`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next, like the hero skills.

User: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนสกิล ฮีโร่ วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref".

Every boss and elite skill was played in the sprite lab first. The tower bosses were clearly the weakest: small strips from November and flat line drawings, next to hero skills that have been redrawn since. The three ascension guardians and Forge Core Detonation hold up. Two skills of each tower boss are drafted here. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Goblin King F7, Crown Quake | [goblin-king-quake.mp4](goblin-king-quake.mp4) | Embers run out of the ground into the lifted hammer. Where it lands the earth puts on a crown: a ring of rock spires round the 3 × 3 cells, molten gold in their clefts, a pillar of fire in the middle |
| Goblin King F7, Crimson Rally | [goblin-king-rally.mp4](goblin-king-rally.mp4) | A throne of braided thorns with gilded points grows out of the ground behind him, red standards hang from it, a ruby takes fire at its head. At his shout briars shoot up on the cells of his guards and fold open like a gate |
| Elder Treant F10, Heavy Root Slam | [elder-treant-slam.mp4](elder-treant-slam.mp4) | Roots as thick as trunks swim through the three lanes like serpents, in one arch after another, with turf thrown aside and leaves breaking out of their backs |
| Elder Treant F10, Entangling Roots | [elder-treant-roots.mp4](elder-treant-roots.mp4) | He drives his hands into the ground, and a wooden hand with claws comes up round every hero he chose. It holds for exactly as long as the root status, then lets go and falls to leaves |
| Hollow Maw F17, Blight Bellow | [hollow-maw-bellow.mp4](hollow-maw-bellow.mp4) | He breathes spores in. Where the roar goes a forest of blood-red toadstools shoots up, swells and bursts; smaller ones come up round every hero it infects |
| Hollow Maw F17, Blood Rend | [hollow-maw-rend.mp4](hollow-maw-rend.mp4) | Five claws come down with the paw. The air stays torn in five long wounds that bleed, the ground in furrows |
| Forest Oblivion F20, Oblivion Pulse | [oblivion-pulse.mp4](oblivion-pulse.mp4) | The light of the wood runs into his core until it is a black sun. Three rings of cyan close round it one after another, so the four seconds to break it can be read; then the night rolls over all three lanes to the edge of the board |
| Forest Oblivion F20, Corrupted Root Eruption | [oblivion-eruption.mp4](oblivion-eruption.mp4) | The marked ground turns into a black mirror, a ring inside it closes as time runs out, and a lance of twisted roots with crystals of the core drives up through it |

Effects follow the existing cast times, areas and events. No combat values change. `wiring.patch` contains three small generic parts: the `hitFx` of a monster skill may have a paired depth layer (battle page and lab), and the lab shows a status effect of the monster on its targets as the battle page does.

New modules in `tools/sprites/hd/`: `goblinking`, `eldertreant`, `hollowmaw`, `oblivion`, and `titan` (rock spires, bark, braided roots, thorns, cloth, toadstools, turf, dust).

Not drafted yet, in the order they need it: Elder Treant Call of the Forest and Bark Guard, Forest Oblivion Root Crush and Dark Mist, Sicklehorn and Alpha Wolf (both skills), Grand Training Sentinel, Furnace Breath. Regulus has his own scene and was not judged here.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites goblin-king-,elder-treant-,hollow-maw-,oblivion-
```

```bash
git apply docs/reviews/vfx-boss-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=boss node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

The baked strips are not committed. Optimized, the eight drafts weigh about 42 MB instead of 2.7 MB; the final version has to come down to less than half of that, because a boss fight loads them together with the team. Specs that name the old effects need the new names once a draft goes into the game.
