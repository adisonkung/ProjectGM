# Tower and daily dungeons lighter — Claude, 2026-12-28

Branch `fix/battle-performance`, on top of the unmerged `fix/regulus-performance`. User: "Optimize ด่านอื่นๆด้วยนะ ทั้งหอคอยและดันเจี้ยนรายวัน".

## What made the fights heavy

1. **Pictures in memory.** The effect strips of one fight were 750 to 1,240 MB of plain pixels on the graphics card, too much for a phone. The drawing itself was light, 10 to 20 calls per frame.
2. **The whole page checked on every frame.** Pixi keeps a clock of its own. It was started inside Angular's zone, so every beat of it made Angular check all templates once more.
3. **The whole battlefield restyled for every damage number that left.** One global rule for the page entrance (`router-outlet + *`) makes the browser restyle everything beside an element that goes. Five `:has()` rules on the app and the battle page were checked on every change below them.
4. A style was read in the middle of the frame whenever somebody fell, two full-window pictures were drawn under the map where nobody sees them, and the dungeon maps were drawn twice at full height.

## What changed

- `render/card-press.ts`: while a fight loads, the graphics card packs every smooth effect strip into its own format, BC7 on computers and ASTC on phones, a quarter of the memory. It presses and reads a small test picture first; a card that fails keeps plain pixels, and so does a computer without a graphics card (it would only unpack them again). Hero sheets and pixel art stay plain.
- Pixi runs outside Angular. The rules became plain classes. Fades of units are computed (`render/unit-fade.ts`, same curves as the CSS).
- Nothing is drawn under a map that fills the window, each half of a dungeon map only where it shows.
- An Echo's sheet is dyed and outlined once instead of by two filters per Echo and frame.

![Plain and packed at the same frame](packed-effects.jpg)

Plain on the left of each pair, packed on the right.

## A bug found on the way

![Skill Trial, before and after](echo-trial.jpg)

In the Skill Trial the five Echoes could be invisible, only their health bars showed. Since 24 December (`6ac1d176`, "lighter fights") their fade was read while the loading screen was still up and kept at zero when loading took longer than about a second. This is in `master`. Fixed here, with a spec.

## Numbers

844 × 390 on a 3× screen, starter team.

| Pictures on the card (MB) | Before | After |
| --- | --- | --- |
| Tower floor 3 / 10 | 863 / 1,041 | 235 / 286 |
| Tower floor 14 / 20 | 815 / 1,237 | 224 / 338 |
| Training V / Hunt V | 923 / 882 | 265 / 257 |
| Ascension III / Skill Trial IV | 1,129 / 747 | 316 / 203 |
| Regulus | 875 | 235 |

The "after" column is worked out from the plain sizes; the packed fights that were run match it.

Page work per frame (script, style, layout, paint; ms on this machine): tower floor 10 4.5 → 3.6, Hunt V 4.5 → 3.4, Training V 5.3 → 4.1. The Skill Trial cannot be compared, its Echoes were not drawn before.

This machine has no graphics card, so none of this is the frame rate of a real device. Not tried on a real phone.

## Checks

- Both typechecks, 1,591 Karma tests (10 new), production build (936 kB initial).
- Fought to the end with ASTC (844 × 390) and BC7 (1440 × 860): tower 14 and 20, Hunt V, Training V, Ascension III, Skill Trial IV, Regulus. No graphics errors. Played again, and with the graphics card taken away in the middle (back after 0.5 to 1.5 s).
- Without WebGL: tower 10 and Skill Trial IV.
- Tower maps identical to the pixel, dungeon maps to a fraction of a pixel. Account, hero, team, tower, island and welcome pages identical.
