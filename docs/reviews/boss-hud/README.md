# Boss health and casting indicators

The reference is the previous desktop battle screen on `01239af1`. Both builds ran at 1600 × 900 in Chromium with the DOM renderer. The screenshots show separate live fights, so health, enemy positions and timing vary slightly.

![Original tower HUD above the new breakable, unstoppable and interruptible casts](comparison.webp)

| Encounter | Previous HUD | New HUD |
| --- | --- | --- |
| Floor 20 · คลื่นสูญสิ้น | [Original](tower-before.webp) | [Separate cast and BREAK meters](tower-after.webp) |
| Regulus · หอกสั่งตาย | [Original](raid-before.webp) | [Combined health and cast](raid-after.webp) |

See the [barrage warning at 1024 × 600](raid-lane.webp) and [phase two at 1600 × 900](raid-phase.webp).

## What to check in a fight

- Enter tower floor 20 and reach wave 3. The Thai cast name, color and remaining seconds should agree with the small marker above the boss. Cyan indicates an interruptible skill. Orange means the team needs to defend. A purple cast has a second gold meter for BREAK.
- Interrupt a cast. The countdown should disappear without moving the health bar. Other enemies casting at the same time should keep their warnings.
- Enter the Normal weekly fight. Both seals together start at 12,000 HP. The count and phase update independently of total health. During the barrage, check that the warning identifies the targeted lane.
- Changing battle speed or pausing should affect both indicators together. The gold damage trail is cosmetic. Reduced motion disables that trail and the entry animation.
