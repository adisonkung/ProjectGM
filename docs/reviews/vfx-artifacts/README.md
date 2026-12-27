# The twelve artifact effects — Claude, 2026-12-27

Branch `wip/claude-vfx-artifacts`, on top of the unmerged `wip/claude-vfx-basic-attacks`. In the game on this branch, pending visual review; not merged.

User: "ต่อเลย", after the basic attacks. These are the effects that play when a worn artifact sets off its passive. They were the last ones of the game with the older drawings.

Fire, light, smoke, water and lightning are drawn by code. The things themselves (eye, shield, bell, lantern, hourglass, chalice, rose, pearl, fang) are nine small Blender models; a few solids (jade peaks, lotus, star, crescent) are renders of earlier rounds in new colours.

Clips: before | after, once at normal speed and once at half speed, recorded in the real sprite lab: [artifacts-1.mp4](artifacts-1.mp4) (the first six), [artifacts-2.mp4](artifacts-2.mp4) (the other six).

![Before and after](overview.jpg)

| Artifact | New effect |
| --- | --- |
| Dragon Pearl | A pearl of molten gold falls with a mane of fire and two gold whiskers; where it lands the fire coils on the ground |
| Thunder Eye | A blue eye set in gold opens over the enemy; lightning strikes, then twice more, thinner |
| Night Fang | One great amethyst fang sweeps down in an arc and comes apart into shadow |
| Crimson Thorn | Briars draw tight round the enemy, thorns burst out, a dark rose opens and loses its petals |
| Eternal Aegis | A winged shield of silver, gold and blue glass comes down in front of him; light runs over it |
| Jade Heart | Jade peaks stand up out of the mist behind him, and a heart of jade beats twice |
| Jade Lotus | A lotus opens round the feet, dew rises, gathers over the head and falls back |
| Dawn Bell | A winged gold bell rings twice; the rings of sound come down over the one it protects |
| Soul Lantern | Dark smoke is drawn out of him into a lantern; the flame turns clear blue and washes over him |
| Fate Hourglass | An hourglass in a clock face whose hands run backwards |
| Star Core | Splinters of sapphire wind together into a star; its light runs down into him |
| Moon Chalice | Threads of blood wind up into a chalice under a red crescent; it runs over as red light |

Which artifact does what, how often, and the moment of every hit, heal and shield are unchanged. The names of the artifacts, their icons and the armory are unchanged.

Seven of them now have a part behind the body and a part in front of it (Pearl, Eye, Thorn, Aegis, Jade Heart, Lotus, Bell), so the hero stands inside the effect. Before, everything was drawn over him.

## In real fights

Three teams wear the artifacts on tower floors 14 and 15, and the engine's own rules set them off: in Pixi and in DOM at 1440 × 860, and two of the teams at 844 × 390. Every effect appears in both parts, no page errors, no failed requests (`tools/dev/vfx-relics-battle.cjs`). The hourglass also shows while the ultimate that sets it off holds the rest of the field.

![Four real fights](in-battle.jpg)

## Weight

The twelve weigh 6.2 MB together (the old ones 3.6 MB), 0.2 to 0.9 MB each. A fight loads only the ones that are worn: at most five, so at most 2 MB more than before.

Not tried on a real phone.

## Rebuild

New modules in `tools/sprites/hd/`: `relics` (one function per artifact) and the Blender scenes `b_charms` (`charm-*`; needs bpy, results go to the cache of `blend.py`).

```bash
python tools/sprites/hd/blend.py charm
python tools/sprites/hd/bake.py public/sprites artifact- && python tools/sprites/hd/apply.py && npm run sprites:optimize
SET=relic node tools/dev/vfx-hd-clips.cjs clips <url> <url> <out dir>      # old and new are both in the game: the same url twice
```
