# The last eleven boss skills with Blender models — Claude, 2026-12-25

User, after the code drafts: "จ่าฝูงหมาป่า ไม่ต้องมีหมาป่าตรงพระจันทร์ / ทำ Blender ทั้ง 11 สกิล". Branch `wip/claude-vfx-blender-boss-2`, on top of the unmerged `wip/claude-vfx-boss-drafts-2` (and with it `wip/claude-vfx-blender-boss` and `wip/claude-smooth-loading`). In the game. Pending visual review; not merged. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [alpha-howl.mp4](alpha-howl.mp4) | Alpha Wolf F3, Alpha Howl | no wolf at the moon any more: a full moon with craters and seas rises behind a row of black firs in mist. At the howl the moon flares and the firs bow away from the sound. A mane of moonlight stays on every wolf for as long as the buff |
| [alpha-claw.mp4](alpha-claw.mp4) | Alpha Wolf F3, Charge-Claw | three hooks of ice-blue horn that tear upwards through the target, splinters behind them |
| [treant-call.mp4](treant-call.mp4) | Elder Treant F10, Call of the Forest | nine standing stones with lichen, moss and carved signs. The light runs from stone to stone and shows how much of the cast is left. Two buds of thick veined leaves open where his beasts step out |
| [treant-guard.mp4](treant-guard.mp4) | Elder Treant F10, Bark Guard | a wreath of golden oak that bows together over him, a plaited hedge of roots before his feet and a shield split from the heart of an old tree, amber in its clefts. When the ward ends the shield breaks and the wreath burns away |
| [sicklehorn-snare.mp4](sicklehorn-snare.mp4) | Sicklehorn F13, Moon Snare | a sickle of moonstone behind his antlers; round every bound hero six horns close like a cage, with glowing mushrooms at their feet, for as long as the root lasts |
| [sicklehorn-gore.mp4](sicklehorn-gore.mp4) | Sicklehorn F13, Crescent Gore | twelve antler tines that burst out of the ground through three lanes, one row after the other, behind a crescent of light |
| [oblivion-crush.mp4](oblivion-crush.mp4) | Forest Oblivion F20, Root Crush | the marked ground is a mouth: its rim of stone breaks up during the cast, teeth of root and bone push out, and it bites shut |
| [oblivion-mist.mp4](oblivion-mist.mp4) | Forest Oblivion F20, Dark Mist Collapse | a black mere with drowned birches and their reflections, will-o'-the-wisps and low mist, for as long as the field lasts |
| [sentinel-slam.mp4](sentinel-slam.mp4) | Grand Training Sentinel, Training Slam | twelve carved flagstones with bronze frames that leap out of the ground on both sides of him and fall back |
| [sentinel-pulse.mp4](sentinel-pulse.mp4) | Grand Training Sentinel, Trial Pulse | eight stones of a gate lock one after the other round his heart, are flung apart, and a breaker of turquoise glass runs down the lane both ways |
| [furnace-breath.mp4](furnace-breath.mp4) | Ancient Forge Guardian, Furnace Breath | lumps of glowing slag that tumble in the fire, and a pool of slag whose crust closes as it cools |

The eleven skills download 21.1 MB instead of 5.7 MB (the code drafts were 29 MB); a fight loads only its own boss. The new skills add for Alpha Wolf 3.7, Elder Treant 4.1, Sicklehorn 3.3, Forest Oblivion 4.7, Grand Training Sentinel 3.6, Ancient Forge Guardian 1.7 MB.

## In the game

- New FX keys `aw11-*`, `et11-*`, `sh11-*`, `fo11-*`, `ts11-*`, `af11-*`; the old ones stay defined but unbound. Cast times, areas, events, damage and cooldowns are unchanged.
- Generic additions: the arrival effect of a summoned monster may play on after it has stepped out (`arrival.play`; the time until it appears is still `delay`), a ground wave may have a paired depth layer, and the sprite lab places a cast effect with a `groundArea` where the battle page does.

Both typechecks, 1,515 Karma tests and the production build (930.6 kB initial) pass. Every layer appeared in real fights on floors 3, 10, 13 and 20, in Training V and in Hunt V, in Pixi and DOM, without page errors (`tools/dev/vfx-boss-battle.cjs` now takes dungeons too).

## Rebuild

Scenes: `b_moon` (moon, firs, hooks, mane), `b_grove` (stones, buds, wreath, hedge, shield), `b_sickle` (sickle, snare, tines), `b_maw` (mouth, birches), `b_drill` (flagstones, gate, breaker), `b_slag` (pool, and the flying rubble of all of them) in `tools/sprites/hd/`; the light is in `alphawolf`, `treantwild`, `sicklehorn`, `oblivion2`, `sentinel`, `furnace`. The renders are cached outside Git (about an hour on four cores; needs bpy and scikit-image).

```bash
python tools/sprites/hd/blend.py alpha-moon,alpha-firs,alpha-splinters,alpha-hooks,alpha-mane,treant-stones,treant-bud-far,treant-bud-near,treant-wreath,treant-hedge,treant-chips,sickle-moon,sickle-snare-far,sickle-snare-near,sickle-tines-far,sickle-tines-near,sickle-shrooms,oblivion-mouth-far,oblivion-mouth-near,oblivion-birches,sentinel-floor,sentinel-lock,sentinel-fling,sentinel-surf,furnace-pool,boss-rubble
```

```bash
python tools/sprites/hd/bake.py public/sprites alpha-howl,alpha-mantle,alpha-claw,elder-treant-ring,elder-treant-bud,elder-treant-guard,sicklehorn-,oblivion-maw,oblivion-mere,sentinel-,furnace-draw,furnace-blast,furnace-slag && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

```bash
VFX_URL=http://127.0.0.1:4200 node tools/dev/vfx-boss-battle.cjs <out>
```

With these every skill of the tower and dungeon bosses except the three ascension guardians has been redrawn.
