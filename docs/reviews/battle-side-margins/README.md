# Wide effects on the outer columns

Tower floor 10 in Chromium, before on the left and after on the right. Elira and Lucien stand in column 1. The pairs are separate live fights, so poses and timing differ slightly.

![Pixi at 1440 × 860, 1920 × 1080 and 844 × 390](pixi.webp)

![DOM fallback at the same three sizes](dom.webp)

![Lucien's Ultimate at 1440 × 860 with the dimmed backdrop](ultimate.webp)

## Measured

| Window | Board (unchanged) | Canvas before | Canvas after |
| --- | --- | --- | --- |
| 1440 × 860 | 90.0 to 1350.0 | 90 to 1350 | -1 to 1441 |
| 1920 × 1080 | 150.3 to 1769.7 | 150 to 1769 | -1 to 1920 |
| 844 × 390 | 39.9 to 804.1 | 40 to 804 | -1 to 845 |

- Backdrop: outside the caster's own effect, every sampled background pixel matches one 65 % shade within 2.5 of 255, including the first and last pixel column and the old board edges.
- Tap areas: in one held frame, the element under every fifth pixel is the same with the old clipping switched back on (0 differences at all three sizes).
- Wave change: the Pixi body stays within 0.31 px of its DOM cell during the run, the same as before.
- Sprite lab: board, canvas and unit boxes are identical in both renderers.

## What to check in a fight

- Put a healer in the back column and cast a wide support skill. The effect should run on to the window edge.
- Let an enemy wave walk in. The bodies now cross the right margin instead of appearing at a vertical line. They can be tapped once they stand on the 16 columns.
- Ascension and Regulus on a phone or an ultrawide window: the arena picture still ends at the board. During the short camera punch-in it grows slightly over the blurred margin, and heroes in the outer column are no longer sliced.
