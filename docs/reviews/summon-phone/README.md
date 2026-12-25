# Summon opening on phones

![Before and after at 844 × 390](before-after.jpg)

Left: `master` at `d49fcc61`. Right: this branch. The pulls differ, so blue and gold light and the heroes differ too; the timeline, art and rates are the same.

| 844 × 390, 3× screen, CPU slowed 4× | Before | After |
| --- | --- | --- |
| Tap prompt, centre (the book is at 422, 194) | 258, 118 | 424, 194 |
| Drawing buffer | 2770 × 1558 | 1507 × 697 |
| Full-screen work per frame | 18.5 megapixels | 3.5 megapixels |
| Script per frame, waiting book / light trace / cards | 28 / 24 / 15 ms | 7 / 7 / 4 ms |
| Worst frame | 479 ms | 26 ms |
| Frames that compile shaders or upload pictures during the show | 17 | 0 |
| Draw calls, waiting book | 382 | 101 |
| Longest freeze while the room is prepared (software graphics) | 4.9 s | 1.2 s |
| Next pull ready after going back | 4.8 s | 0.3 s |

These are script times and amounts of work from an emulated phone. This machine has no graphics card, so the frame rate of a real phone was not measured.

## Causes

1. The prompt was placed with screen pixels inside a page that phones show at 61 %. It landed at 61 % of the right position.
2. The scene drew 2770 × 1558 pixels for a screen that shows 2532 × 1170, five times over, plus a depth of field pass. It also updated and measured about 700 objects of a 3D hall that is never visible.
3. Shaders, effect sheets and the ten card faces were made at the moment they first showed: at the burst, the flight and the landing.
4. The whole room was thrown away and built again after every pull.

## Checks

- `node tools/dev/summon-phone.cjs` against both builds: phone ×10 and ×1, computer 1440 × 860, tablet 1180 × 820. No page errors.
- In real time on software graphics: the scene steps down by itself from 1507 to 930 pixels wide, the second pull uses the same canvas, turning the screen while waiting resizes it, leaving the page removes it.
- Ten pulls in a row (blue, gold, blue that turns gold): textures and buffers stay at 71 and 164.
- A lost graphics context builds the waiting room again, and shows a running pull in the 2D scene.
- Both typechecks, 1,526 Karma tests, production build.
