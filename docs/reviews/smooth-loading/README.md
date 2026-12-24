# Lighter game and a loading screen between pages — 2026-12-24

[Loading screen in the game, 1.8 MB/s line](loading.mp4) · [Still](loading.jpg) · [Real fights after the change](fights-after.jpg)

Measured on production builds at 1440 × 900 in headless Chromium without a graphics card: frame rates only compare the two builds, they are not device numbers.

## Fight, tower floor 10 (Bai Long, Yue Zheng, Mo Ye, Tang Xun, Lin Xue)

| | Before | After |
|---|---|---|
| Textures on the graphics card | 1,417 MB | 540 MB |
| Decoded copies kept beside them | about as much again | none |
| Frames per second, two runs | 48.4 / 49.1 | 55.2 / 54.8 |

## Pages, first visit with an empty cache

| Page | Download before → after (MB) | Picture memory before → after (MB) |
|---|---|---|
| Home | 7.0 → 4.0 | 65 → 43 |
| Sky island | 4.7 → 4.4 | 39 → 30 |
| Heroes | 7.5 → 5.3 | 54 → 50 |
| One hero | 6.1 → 2.6 | 37 → 18 |
| Armory | 7.4 → 3.1 | 75 → 29 |
| Forge | 6.1 → 3.3 | 51 → 33 |
| Team | 6.2 → 2.3 | 43 → 20 |
| Missions | 5.0 → 2.5 | 29 → 17 |
| Guild | 3.9 → 1.7 | 11 → 8 |
| Tower | 13.5 → 5.5 | 156 → 72 |
| Regulus | 6.2 → 3.2 | 34 → 23 |
| Daily dungeon | 6.3 → 3.8 | 43 → 34 |
| Summon | 18.5 → 13.6 | 36 → 32 |
| Account | 4.9 → 2.1 | 36 → 17 |

"After" includes 0.5 MB for the code of the other pages, which now loads quietly four seconds after the first page opens. The island drew 12 frames per second with the full tower ring, now 47: the ring's dashes redrew the whole island picture.

## Checked

- 15 page changes on a 30 Mbit/s line: no picture missing when a page opens, no page error. The summon page takes longest (its 3D room is prepared first), the others 0.3–2.6 s.
- 18 page changes timed around the background code loading: the new page is always there.
- Real fights with the round 7, 8 and 9 effect sets in Pixi and round 9 in DOM: every layer appears.
- `public/_headers` in a local Workers server.
