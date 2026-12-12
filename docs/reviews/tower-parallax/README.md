# Tower battle parallax

[Watch the camera sweep](motion.mp4) · [See the live wave transition](wave-2.jpg)

The left column shows the original game at `05fd4b1e`. The right column shows the same opening camera position in the updated game. Screenshots are from desktop Chromium at 1440 × 860 with Pixi and the simulation paused.

![Original and updated battle screens](comparison.jpg)

| Floors | Original battle | Four layers |
| --- | --- | --- |
| 1–3 · Daytime sakura | [Floor 1](1-before.jpg) | [Floor 1](1-after.jpg) |
| 4–7 · Moonlit grove | [Floor 4](4-before.jpg) | [Floor 4](4-after.jpg) |
| 8–10 · Fog and ruins | [Floor 8](8-before.jpg) | [Floor 8](8-after.jpg) |

The 60 fps clip isolates the rendered map and its styles, hides the HUD and units, and sweeps the camera smoothly through ten cells per theme. The live game uses the board's own interpolated camera. Starting floor 1 through the loading screen and letting combat reach wave 2 gave a camera displacement of 3.8872 cells at 75.88 px per cell. The measured offsets were 19.17 px for the sky, 67.84 px for the range, 159.28 px for the trees and 294.96 px for the ground.

Checked all three themes at 1440 × 860 with shifts of 0, 4, 9.5, 15 and 33.25 cells and at 1920 × 1080 after panning. The original paintings set the composition, tree silhouettes and battlefield height. ImageGen supplied distant scenery behind the tree line. The skyline, moon and castle can move independently of the near trees. The closest two layers wrap in the same direction to avoid reflected pairs of trunks and lanterns.

Rebuild the twelve lossless WebPs from the repository root with Node and ImageMagick installed.

```sh
node tools/backgrounds/tower-layers.mjs
```
