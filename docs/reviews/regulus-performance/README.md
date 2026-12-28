# The Regulus fight without the lag — Claude, 2026-12-28

Branch `fix/regulus-performance` from `origin/master` at `7971be3a`. User: "Optimize บอสเรกูลัส ที แลคมาก".

![Old and new, the same moments](same-picture.jpg)

Left: `master`. Right: this branch. Same clock, same attack.

## Why it lagged

1. Every fight draws on the graphics card, this one did not. Since the first version of the raid (15 December) the page forced the DOM renderer here (`renderer.set('dom')`). Every effect of the heroes was a page element with its whole strip decoded, and those strips have grown a lot since.
2. His own scene was painted on two 2D canvases, 500 to 600 drawing calls per frame in the second half. About 250 of them were curved shapes built anew every frame (sparks, embers, stars), eight more a fresh colour gradient over a gate.
3. A phone painted those two canvases at the full 1672 × 941, and the battle canvas of every fight with more pixels than the phone has (2776 × 1280 for a screen of 2532 × 1170).

The reviews of 27 December say this fight was also checked in Pixi. It was not: the page switched to DOM whatever the address asked for.

## What changed

- The raid uses the graphics card like every other fight, and his scene is painted on the same canvas: one canvas instead of three layers. Curves are small tinted stamps, the red gates are baked once, the red light over the hall is part of its background.
- The two stones stand among the heroes on that canvas, so whoever is in front covers them.
- A device without WebGL keeps the two canvases with the same, cheaper drawing. When the browser takes the graphics card away in the middle of a fight, that version takes over until the card is back.
- Every fight: never more pixels than the screen has, and when frames stay above 22 ms the picture gets fewer pixels step by step (not below the sharpness of the hero sheets). When that does not help it goes back to sharp.

Attacks, timings, damage and pictures are unchanged. Two visible differences: health bars now lie above his effects, as in every other fight, and his effects reach into the side margins on phones and wide screens.

## Numbers

844 × 390, 3× screen, processor slowed 4×, development build. Script time per frame, median in ms:

| | Before | After | Tower floor 10 |
| --- | --- | --- | --- |
| First half: lance / barrage | 110 / 115 | 34 / 37 | 34 – 39 |
| Second half: calm / lance / barrage | 102 / 116 / 127 | 20 / 34 / 37 | |
| of it, painting his scene (second half) | 77 – 97 | 2 – 3 | |
| Time between two frames, second half | 217 – 283 | 100 – 133 | 100 – 133 |

Pictures in memory: about 1,560 MB when everything is decoded → 890 MB.

This machine has no graphics card, WebGL is emulated on the processor. These numbers compare the versions, they are not the frame rate of a real device. Not tried on a real phone.

## Checks

- Both typechecks, 1,581 Karma tests (12 new), production build (936 kB initial).
- Fought to the end at 1440 × 860 and 844 × 390, every attack seen, no page errors; the production build at both sizes.
- An ultimate in this hall, a spent stone, his fall, playing again, a lost graphics card in the middle of the fight.
- The version without a graphics card against `master`: the same picture.

Measure again: `node tools/dev/battle-perf.cjs` (`QUERY='floor=10&mode=tower'` for another fight).
