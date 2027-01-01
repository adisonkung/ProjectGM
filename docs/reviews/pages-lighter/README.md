# Pages and windows lighter — Claude, 2027-01-01

User: "ฝาก Optimize ทั้งเกมทีพวกหน้าต่างๆ เมนูต่างๆ ให้ลื่นๆ สมูทๆ ไม่หนักเกินไปอันไหนลดได้ฝากลดที".

Measured in Chromium set up like a phone (844 × 390, three pixels per point, touch, processor slowed 4×; first visits on a 12 Mbps line), old = `master` at `38d2bb26`. There is no graphics card here, so frame rates of a real phone are not claimed. One run per version: differences below about a tenth are noise. Not tried on a real phone.

## What was wrong

1. **The summon page was built anew on every visit.** Its 3D room took 5 to 8 seconds each time, also right after a summon.
2. **Every page change and every window restyled the whole document.** Angular takes the style sheets of a page out when it closes and puts them in again when it opens, and the browser then works out the style of everything on the screen.
3. **The same two Noto fonts were declared under seven names, inside the styles of pages and windows.** When such a window opened, its `@font-face` arrived with it and the whole page was laid out again (news on the home page: half a second).
4. **Heroes on the island were drawn from their battle sheets**, every pose at four times the size, 29 to 104 MB unpacked for each figure of twenty pixels. With twelve of them stationed the island nearly stood still.
5. **The island told the whole page sixty times a second where its heroes are**, and painted its sky at up to double density on computers, also behind the loading screen.
6. **Phones loaded the paintings and films made for computers.**

## What changed

| | old | new |
| --- | --- | --- |
| Summon page: first visit | 5.4 s, 8.8 MB | 2.9 s, 4.5 MB |
| Summon page: again | 8.6 / 6.9 s | 0.76 / 0.48 s |
| Island: first visit | 3.9 s, 2.5 MB | 2.8 s, 1.5 MB |
| Island: again | 1.45 s | 1.1 s |
| Island with twelve stationed heroes: pictures drawn in 14 s (drawn by the processor) | 21 | 821 |
| Dungeon page: first visit | 1.9 s, 2.4 MB | 1.1 s, 1.7 MB |
| Forge: first visit | 1.4 s, 1.3 MB | 1.1 s, 0.7 MB |
| Regulus lobby: first visit | 1.1 s, 1.7 MB | 0.8 s, 1.3 MB |
| Armory: first visit | 1.4 s, 1.0 MB | 1.2 s, 0.8 MB |
| News on the home page, press to picture: first / later | 519 / about 170 ms | 304 / about 95 ms |
| Mail on the home page: first / later | 218 / about 130 ms | 196 / about 95 ms |
| Bag on the heroes page: later | about 77 ms | about 67 ms |
| Title page | 5.5 MB | 5.1 MB |

Heroes, hero detail, team, tower, missions, guild, settings and account were light already: they open in 0.3 to 0.8 s again and stayed there, give or take the noise. At rest no page but the island has anything to do, in both versions.

- **Same look:** [pages on a phone, old left, new right](phone-old-new.webp). On a computer all 18 pages and 7 windows are the same pixel for pixel, except where something moves (sky of the island, entrance of the tower). [Heroes on the island](island-heroes-old-new.webp), old above, new below, caught at different steps of their walk.
- **Fights are untouched:** floor 3 after a walk through every page runs as before (1.8 ms script and 2.0 ms style per picture, old 1.7 and 2.1).

## How it works

- `REMOVE_STYLES_ON_COMPONENT_DESTROY: false` (`app.config.ts`): a style sheet stays once it was needed.
- `@font-face` only in `shared/_adventure-fonts.scss`. `PageLoader.warm()` loads both Noto faces before a window asks for them.
- `SummonRoom` (`pages/gacha/summon-book/summon-room.ts`) builds the room off the page, lends it to the summon page and keeps it for two minutes after leaving. It lets go of it for a fight or a lab, when the tab is hidden and when the graphics context is lost.
- `small-art.ts`: `sceneArt()` (touch devices) and `filmArt()` (phones) name the lighter copy of a painting or of moving key art; in a style sheet `@media (pointer: coarse)` does the same. `bookArt()` does it for the summon room. The cover of the book keeps its original, because the light follows its gold lines pixel by pixel.
- `public/small/isle`: a film per hero, one row standing and one walking, 0.3 MB unpacked instead of 51 on average. `island-hero.component.ts` plays it with a moving strip, which the graphics card does alone. Walking is one CSS transition per stroll; the page hears only of a start, an end, a turn and a speech bubble.
- The sky of the island is painted at most 38 times a second and at 1.5 pixels per point, only once while the loading screen covers it.

## Rebuild

- `python3 tools/ui/small_art.py` after a painting, a page picture of the summon room or a film changed (`… small_art.py kael.mp4` makes the copy of a changed film again; needs ffmpeg).
- `npm run sprites:isle` after a hero's sheet or his idle / walk row changed; `npm run sprites:optimize` does it too.

## Checks

- All pages and windows at 844 × 390 and 1440 × 860, old and new, no page errors and no missing files. The computed styles of every page are the same on a fresh start and after a walk through the whole game.
- Summons for real: first, after leaving and coming back, and once more. A fight to the end on floor 3. The title page. The forge with an item on the altar.
- Twelve stationed heroes for 20 s: every stroll at an even pace, the largest step between two pictures 2.3 world pixels.
- 1,682 Karma tests, both typechecks, production build 943.06 kB initial.
- `home-bag.component.spec.ts` measured the window together with the scroll bar of the test page and failed when an earlier spec had left one; it now measures the visible area.
