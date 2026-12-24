# Eight skills of the four tower bosses with Blender models — Claude, 2026-12-24

User, after the code drafts: "ทำ Blender ทั้ง 8". Branch `wip/claude-vfx-blender-boss`, on top of the unmerged `wip/claude-vfx-boss-drafts` (and with it `wip/claude-smooth-loading`). In the game. Pending visual review; not merged. [Captures from real tower fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [goblin-king-quake.mp4](goblin-king-quake.mp4) | Goblin King F7, Crown Quake | a crown of rock: chiselled spires round the 3 × 3 cells, tall behind and low in front, on broken plates of ground. Gold runs molten through their clefts, cools and goes out |
| [goblin-king-rally.mp4](goblin-king-rally.mp4) | Goblin King F7, Crimson Rally | a throne of twisted briars with gilded spear points, a ruby in a gold sun at its heart, and red standards that unroll from its arms and sway. Briar gates open where his guards step out. It all burns away |
| [elder-treant-slam.mp4](elder-treant-slam.mp4) | Elder Treant F10, Heavy Root Slam | gnarled roots as thick as trunks that swim through the three lanes in arches, sap glowing in their grooves, leaves breaking out along their backs, turf thrown aside |
| [elder-treant-roots.mp4](elder-treant-roots.mp4) | Elder Treant F10, Entangling Roots | a carpet of roots round his feet, and a wooden hand with claws of horn that shuts round every rooted hero. It breathes while the root lasts, then opens and falls to chips and leaves |
| [hollow-maw-bellow.mp4](hollow-maw-bellow.mp4) | Hollow Maw F17, Blight Bellow | a forest of toadstools: ragged hoods the colour of old blood that hang down in drops, glowing veins and sores that fill until they burst into torn pieces |
| [hollow-maw-rend.mp4](hollow-maw-rend.mp4) | Hollow Maw F17, Blood Rend | five talons of bone that go through the air; the torn edges of the five wounds with strings across them; clods along the furrows |
| [oblivion-pulse.mp4](oblivion-pulse.mp4) | Forest Oblivion F20, Oblivion Pulse | three rings of black stone with inlaid signs and thorns that lock shut round a black sun, one a second, so the four seconds to break it can be read. At the release their plates fly apart; the night rolls over all three lanes, splinters of the core in it |
| [oblivion-eruption.mp4](oblivion-eruption.mp4) | Forest Oblivion F20, Corrupted Root Eruption | tips that push up through the black mirror, and a lance of twisted dead roots, thorned, with crystals of the core in its coils and one at its point |

The eight skills download 19.4 MB instead of 2.7 MB (the code drafts were 42 MB); a fight loads only its own boss: Goblin King 4.3, Elder Treant 3.9, Hollow Maw 4.8, Forest Oblivion 6.4 MB.

## In the game

- New FX keys `gk10-*`, `et10-*`, `hm10-*`, `fo10-*`; the old ones stay defined but unbound. Cast times, areas, events, damage and cooldowns are unchanged.
- The `hitFx` of a monster skill may have a paired depth layer (battle page and lab), and the lab shows a status effect of the monster on its targets as the battle page does.
- `mockFx.flash: false`: a skill with a release effect of its own no longer flashes the placeholder rectangle over it (Heavy Root Slam, Entangling Roots, Oblivion Pulse). The rectangle that marks the area during the cast stays.
- `forest-arc.spec.ts` checks that every cast effect is as long as its cast, that the hand holds from the end of its grasp on, and that no placeholder is left.

Both typechecks, 1,514 Karma tests and the production build (930.6 kB initial) pass. Every layer appeared in real fights on floors 7, 10, 17 and 20, in Pixi and DOM, without page errors.

## Rebuild

Scenes: `b_crown` (rock, throne, standards, gates), `b_roots` (serpents, hand, splinters, veins, lance), `b_spore` (toadstools, talons, wounds), `b_void` (rings, plates, shards) in `tools/sprites/hd/`; the light is in `goblinking`, `eldertreant`, `hollowmaw`, `oblivion`. The renders are cached outside Git (about 50 minutes on four cores; needs bpy and scikit-image).

```bash
python tools/sprites/hd/blend.py king-crown-far,king-crown-near,king-throne,king-banners,king-gate-far,king-gate-near,treant-serpents-far,treant-serpents-near,treant-hand-far,treant-hand-near,treant-splinters,treant-veins,treant-sods,maw-toads,maw-shreds,maw-talon,maw-lips,maw-furrows,oblivion-lance-far,oblivion-lance-near,oblivion-tips,oblivion-lock,oblivion-fling,oblivion-shards
```

```bash
python tools/sprites/hd/bake.py public/sprites goblin-king-,elder-treant-,hollow-maw-,oblivion- && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

```bash
VFX_URL=http://127.0.0.1:4200 node tools/dev/vfx-boss-battle.cjs <out>
```

Not redrawn yet, in the order they need it: Elder Treant Call of the Forest and Bark Guard, Forest Oblivion Root Crush and Dark Mist, Sicklehorn and Alpha Wolf (both skills), Grand Training Sentinel, Furnace Breath.
