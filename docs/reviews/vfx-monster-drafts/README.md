# The rage of two tower bosses and the skills of seven monsters · code drafts — Claude, 2026-12-27

Branch `wip/claude-vfx-monster-drafts` from `origin/master` at `9ee00f2b`. Drafts only: the game itself is unchanged. The user picks which of them get Blender models.

User: "pull code ให้ล่าสุดและลองดูที่ยังเหลือ บอสหรือฮีโร่ตัวไหนที่ยังไม่ได้ปรับ vfx ไหม", then "ร่างบอสกับมอนสเตอร์". Every boss *skill* outside the weekly Regulus fight has a new design, but the rage states of Goblin King and Hollow Maw and the skills of the ordinary monsters still had their old effects, or none at all. Clips are old | draft, recorded in the real sprite lab.

| Skill | Clip | Draft |
| --- | --- | --- |
| Goblin King, Thorn Fury (below half HP) | [king-fury.mp4](king-fury.mp4) | Briars burst out of the ground, whip together over him like a cage and lie down as a braided wreath of thorns. His crown burns for as long as the rage lasts |
| Hollow Maw, Scarlet Fever (below half HP) | [maw-fever.mp4](maw-fever.mp4) | Blood is drawn out of the air into the bear. Vessels glow in the floor under him and beat like a heart, red vapour climbs from the caps on his back |
| Briar Guard, Briar Stance | [briar-ward.mp4](briar-ward.mp4) | A ring of woven thorns closes round his shield with a star of eight leaves in it. It sparks when he is hit and flies apart when the stance ends |
| Spore Seer, Spore Burst | [seer-burst.mp4](seer-burst.mp4) | His lantern grows into a glowing mushroom cap that counts the cast. It opens over the hero like a lamp and sows a patch of small caps, which stays with the haze |
| Spore Seer, basic attack | [seer-shot.mp4](seer-shot.mp4) | A small cap with a tail of spores instead of the round pixel spore |
| Blister Beetle, Blister Bite | [beetle-bite.mp4](beetle-bite.mp4) | Venom runs from the blisters into the horn. Two jaws of chitin snap shut round the hero, blisters swell and pop, a puddle stays for as long as the blight |
| Mist Wraith, Mist Shift | [wraith-shift.mp4](wraith-shift.mp4) | He comes apart into veils of mist and soul flames, and gathers himself out of the same mist where he appears again |
| Mist Wraith, Spectral Slash | in the same clip | A long scythe of moonlight grows out of his sleeve during the cast. The cut stays open in the air |
| Dark Shaman, Weakening Hex | [shaman-hex.mp4](shaman-hex.mp4) | Three nails of bone hang over his staff, one for every third of the cast. They nail the hero's own shadow to the floor, and cords pull at him for as long as he is weak |
| Dark Shaman, Dark Chant | [shaman-chant.mp4](shaman-chant.mp4) | Five violet fires on little heaps of bones light up one after another and count the cast. They lean together into one flame; every monster that got the song wears a pair of burning horns |
| Mist Witch, Black Fog | [witch-fog.mp4](witch-fog.mp4) | She turns her lantern over and night runs out of it. A marsh lies on the 2 × 2 cells: rolls of black fog, reeds and four small lanterns |
| Mist Witch, Veil Curse | [witch-veil.mp4](witch-veil.mp4) | She spins a web in the air, ring by ring during the cast. It closes round the strongest hero and hangs there with dew on it; the threads snap at the end |
| Spirit Examiner, Training Chant | [examiner-chant.mp4](examiner-chant.mp4) | A scroll unrolls round him and writes itself while he sings, the seal of his rod grows over him. At the last letter the scroll flies out; every monster gets a strip of it round the waist |

Effects follow the existing cast times, areas, statuses and events; no combat values change. Optimized, the drafts weigh 18 MB together, at most 1.4 MB per effect with both depth layers.

## Drawing

New modules in `tools/sprites/hd/`: `kingfury`, `mawfever`, `briarguard`, `sporeseer`, `blisterbeetle`, `mistwraith`, `darkshaman`, `mistwitch`, `examiner`, and `vapor` (seamless flames and smoke). `standin` (thorns, bark, stone drawn by code) is back for the drafts.

```bash
python tools/sprites/hd/bake.py public/sprites goblin-king-fury,hollow-maw-fever,briar-ward,spore-seer,beetle-,wraith-,shaman-,witch-,examiner-
```

```bash
git apply docs/reviews/vfx-monster-drafts/wiring.patch && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

With the wiring applied both typechecks pass and 1,529 of 1,531 Karma tests; the two that fail (`battle-fullscreen.spec.ts`) list the old file names and are updated with the final version.

The wiring patch binds the drafts under `gk13-*`, `hm13-*`, `bg13-*`, `ss13-*`, `bb13-*`, `mw13-*`, `ds13-*`, `wt13-*`, `se13-*`. It also holds two generic additions: a cast effect started by the engine (`fx` event) draws its paired depth layer, and `SheetDef.blinkFx` plays where a unit appears again after a blink. Clips: `SET=mon LABEL='ร่าง' node tools/dev/vfx-hd-clips.cjs clips <old url> <draft url> <dir>`; the recorder now starts at `/welcome` because the root is the title screen, and holds a phase status that has no button in the lab.
