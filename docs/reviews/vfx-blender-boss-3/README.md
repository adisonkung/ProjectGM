# The nine skills of the ascension guardians with Blender models — Claude, 2026-12-25

User, after the code drafts: "ทำ Blender ทั้ง 9". Branch `wip/claude-vfx-blender-boss-3`, on top of the unmerged `wip/claude-vfx-boss-drafts-3` (and with it `wip/claude-vfx-blender-boss-2`, `wip/claude-vfx-blender-boss` and `wip/claude-smooth-loading`). In the game. Pending visual review; not merged. [Captures from real fights](in-game.jpg).

Each clip shows the game before at the left and the new effect at the right, recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [aegis-guard.mp4](aegis-guard.mp4) | Aegis Sentinel, Guard | nine tower shields of blued steel in gold frames, a slit of ice light in each. They fall out of the light red-hot, one after another, and cool into a rampart round him with blue fire behind it. It stands exactly as long as the status and burns away in gold dust |
| [aegis-judgement.mp4](aegis-judgement.mp4) | Aegis Sentinel, Gate Judgement | the marked 3 × 2 cells are two doors with gothic tracery. They fly open over a lit shaft, a golden portal with a rose window rises between them, and they fall shut |
| [aegis-lance.mp4](aegis-lance.mp4) | Aegis Sentinel, Light Lance | a lance as long as a room, put together from three turned pieces, so the time left to break him can be read. Then the same dead straight beam as in the draft |
| [jade-stomp.mp4](jade-stomp.mp4) | Jadecrest Guardian, Stomp | his paw print, sunk into broken stone, and curved claws of polished jade with gold in their cracks that break out of its toes |
| [jade-pounce.mp4](jade-pounce.mp4) | Jadecrest Guardian, Pounce | bamboo shoots of jade round the landing, then a grove of jade bamboo with gold joints that shoots up round him and is mown down by his own wind |
| [jade-roar.mp4](jade-roar.mp4) | Jadecrest Guardian, Roar | a disc of jade as high as a house with rows of grain, nine gold studs that count the cast and a halo of gold drops, over karst peaks and a dark bamboo grove that bends away from the roar. Every hero then carries a ring of jade round the ankles |
| [solar-seals.mp4](solar-seals.mp4) | Solar Oculus, Seals | a sundial of gold, ivory and enamel that unfolds under every marked hero; its hours light up one by one until noon strikes |
| [solar-sweep.mp4](solar-sweep.mp4) | Solar Oculus, Sweep | hoops of thorned gold that run along the rod of sunlight and three of them as lenses before the eye; the struck lane is a furrow of molten stone |
| [solar-eclipse.mp4](solar-eclipse.mp4) | Solar Oculus, Eclipse | a real moon with craters and seas slides over the blazing sun; the crescent that is left is the time left to break |

The nine skills download 30.7 MB instead of 34.0 MB (the code drafts were 65 MB): Aegis 10.8 instead of 17.3, Jadecrest 12.6 instead of 9.4, Solar Oculus 7.3 as before. A fight loads only its own guardian.

## In the game

- New FX keys `ae12-*`, `jc12-*`, `so12-*`; the old ones stay defined but unbound. Cast times, areas, events and cooldowns are unchanged. The Roar is the buff and debuff skill it became on the [draft branch](../vfx-boss-drafts-3/README.md) (no damage, no stun).
- Generic additions: a lane sweep may name a `groundFx` that lies in the struck lane, and the sprite lab puts a cast mark with `groundFromBodyFront` on the cells the strike hits, as the battle page does.
- Fixed on the way, from the round before: the standing pictures of Moon Snare, Bark Guard and the wolves' mane were already visible while they were still growing. A status loop now waits for its opening (`delayMs`), and `guardian-motion.spec.ts` checks it for every boss drawn this way.

Both typechecks, 1,517 Karma tests and the production build (931 kB initial) pass. Every layer appeared in real fights of Ascension I against all three guardians, in Pixi and DOM, without page errors, and again in the fights with Sicklehorn (Pixi) and Elder Treant (DOM) whose timing was fixed.

## Rebuild

Scenes: `b_aegis` (shields, doors, portal, lance), `b_jade` (print, claws, chips, bamboo, peaks, disc, ankle ring), `b_sun` (sundial, hoops, furrow, moon) in `tools/sprites/hd/`; the light is in `aegis`, `jadecrest`, `solaroculus`. `blend.TONE` can grade the colours of a render when it is read. The renders are cached outside Git (about an hour on four cores; needs bpy and scikit-image).

```bash
python tools/sprites/hd/blend.py aegis-shield,aegis-foot,aegis-leaves,aegis-before,aegis-shaft,aegis-gate,aegis-lance,jade-print,jade-claws-far,jade-claws-near,jade-chips,jade-ring-far,jade-ring-near,jade-shoots-far,jade-shoots-near,jade-forest,jade-peaks,jade-disc,jade-yoke,solar-dial,solar-hoop,solar-cut,solar-moon,boss-rubble
```

```bash
python tools/sprites/hd/bake.py public/sprites aegis-,jade-,solar- && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

```bash
VFX_URL=http://127.0.0.1:4200 ONLY=aegis-pixi,jade-pixi,solar-pixi node tools/dev/vfx-boss-battle.cjs <out>
```

With these every boss skill of the tower, the dungeons and the ascension has been redrawn. The weekly Regulus fight has its own scene and was not touched.
