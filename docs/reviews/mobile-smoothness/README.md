# Smoother and faster on phones — Claude, 2026-12-30

User: "ฝากไล่ optimize เพิ่มหน่อย อันไหนปรับได้ฝากหน่อย ตอนนี mobile ยังมีกระตุกนิดๆ ภาพโหลดไม่ทันบ้าง".

Measured in Chromium set up like a phone (844 × 390, three pixels per point, touch, processor slowed 4×, a 12 Mbps line), old = `master` at `0efd5a3d`. There is no graphics card here, so frame rates of a real phone are not claimed. Not tried on a real phone.

## What was wrong

1. **The first fight ended with an error on a mobile line.** A team and its monsters are 60 to 68 MB. The loading screen gave up a file after fifteen seconds, also while the line was still busy with it, so [this](old-first-fight.webp) came instead of the fight.
2. **Pages were drawn anew every frame although nothing happened.** Glows, sheens and turning ornaments were animated through `filter`, `box-shadow`, `background-position`, `stroke-dashoffset` or a transform on an `<svg>`. The browser cannot leave those to the graphics card.
3. **Six-star rows and frosted glass.** Each star had a mask and a clip of its own: 128 drawing passes per frame on the heroes page, 164 on the team page.
4. **Pictures were asked for after the tap:** another hero in the strip, another dungeon, guardian or floor, 250 to 730 KB each, up to 0.6 s late.
5. **The tower page stood still for a second** while it unpacked the 3072 × 3072 portal.
6. **Garbage in fights:** the state of every unit was copied with `...` twenty times a second, which made most of the memory that had to be collected.

## What changed

| | old | new |
| --- | --- | --- |
| First fight, floor 10, straight from the tower page | error after about 70 s | fight after 24 s |
| First fight, floor 1, after 15 s on the tower page | not started after 200 s | fight after 14 s |
| The same (floor 10) on a 4 Mbps line | not measured | fight after 66 s |
| Download for that fight | 67.6 MB | 32.4 MB |
| Drawing passes per frame: heroes / team / hero detail / tower | 128 / 164 / 15 / 15 | 1 / 1 / 1 / 12 |
| Redraws per second while nothing happens: hero detail / missions / dungeons / account | 55 / 55 / 59 / 59 | 11 / 1 / 0 / 0 |
| Heroes page opens first time / again | 3.3 / 1.4 s | 1.2 / 0.6 s |
| Tower page opens first time / again | 2.8 / 2.0 s | 1.6 / 1.0 s |
| Team page opens first time / again | 2.1 / 1.6 s | 1.3 / 1.0 s |
| Summon page opens first time | 13.8 s | 5.5 s |
| Longest standstill on the tower page | 1,046 ms | 104 ms |
| Pictures of the heroes page | 2.7 MB | 0.26 MB |
| Memory a fight throws away (development build) | 8.3 MB/s | 6.5 MB/s |

The island and the title page draw themselves on canvases; what they gain cannot be judged without a graphics card.

- **Fights load less:** every effect strip in use has a phone copy at 62.5 % (`public/sprites/opt/phone`, 231 → 102 MB for all of them), the cut-ins of the Ultimates one too. [Old left, new right](fight-old-new.webp). Computers and tablets keep the big ones, hero and monster sheets are the same everywhere.
- **Fights load earlier:** while the tower, a dungeon or the Regulus lobby is open, the pictures of the chosen fight arrive in the background, team first (not with the data saver on). They stop when another page is opened.
- **A slow line is no error:** a file counts as lost only when nothing at all has arrived for fifteen seconds, and is then asked for again.
- **Same look:** [every page and window, old left, new right](pages-old-new.webp). On phones frosted glass is a plain dark pane, a six-star row shimmers as one row instead of star by star.

## Rebuild

- `npm run sprites:optimize` also writes the phone copies (`python3 tools/sprites/optimize.py dist/sprite-dump.json --phone-only` only those, 25 s).
- `python3 tools/ui/small_art.py` writes the phone copies of key art, cut-ins and portal.
- `python3 tools/ui/star_gleam.py` writes the light on a six-star row.

## Checks

- Every Ultimate of the starter team in a real fight on floor 10, old and new next to each other; Regulus with and without WebGL; floor 3 without WebGL; first fights at 12 and 4 Mbps; a summon of ten; the way through the tower portal.
- All menu pages and the mail, news, bag and menu windows at phone size and at 1440 × 860, old and new, no page errors and no missing files.
- 1,655 Karma tests, both typechecks, production build 940.3 kB initial.
