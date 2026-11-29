# Equipment Patch 1

Patch 1 opens T1–T5. Equipment Hunts unlock at start, F2, F4, F6 and F8. The first clear of each Hunt unlocks its matching Forge recipe, which consumes the corresponding fragments and gold. Crafting selects Tier, slot and set, then rolls rarity, main stat where applicable, and unique substats. The five ordinary slots are weapon, helmet, armor, necklace and ring. The artifact socket is reserved. The Forge and Celestial Seal armory show Tier, rarity, set and enhancement progress. [Desktop captures and design references](reviews/equipment-patch-one/index.html)

The corrected archive supplies the exact T1–T5 weapon artwork by filename. Runtime WebPs are in `public/ui/equipment/patch-one/`. The original T6 PNG is archived in `assets/ui/equipment/future/weapon-t6.png`, outside the shipped asset directory. Other ordinary slots reuse existing equipment art. Combat sprite and hero kit assets are outside this change.

Existing saves retain their gear, rolls, affixes, enhancement levels, upgrade caps and material balances. Legacy trinkets occupy the necklace position. A necklace swap returns the trinket intact to the bag. New ordinary gear caps at +10. Each enhancement applies all crossed milestones once and persists the result with its resource cost. Set counts use the highest applicable 2-, 3- or 5-piece bonus for each set. The existing combat caps still apply, including the +25 percentage-point equipment cap on Crit Damage, which limits the draft 5-piece Destruction bonus.

## Patch 1 on the Anvil forge

The follow-up integrates Patch 1 on top of master `7a9106c`. Desktop Forge keeps the Anvil layout, result grid and action effects. It now previews locked tiers, lets the player pick a set, and shows rarity odds independently of the selected tier. Both ×1 and ×10 use the same transaction, with full cost validation before any roll or save. The Armory uses the newly shipped T1–T5 helmet art in the live helmet slot. Hunt Codex shows the correct first-clear rarity, and sweep results display each gear item's Tier and approved art. A saved legacy accessory target is interpreted as Necklace.

Weapon cards use five dark Tier backgrounds and a muted aura behind the existing weapon art. Rarity remains the border color. The Forge page background and other item categories retain the current design. The Refined Iron Fragment uses the existing iron fragment illustration. [Current Desktop comparison and weapon previews](reviews/equipment-patch-one-anvil/index.html)

### Anvil integration verification

Production Chromium at 1440 × 900 verified the five weapon backgrounds and decoded weapon art, T5 ×1 crafting, T5 enhancement, mounting a weapon and helmet in the armory and Hunt V sweep rewards. At 1280 × 720 the craft button stays in the viewport, and T3 ×10 produced ten distinct items with the selected set and one full payment. App, spec and simulation typechecks passed. Chromium Karma passed 1,133 tests. The optimized build passed with external font inlining disabled. The F10 fixture below reproduced the same results on the integration.

## Original Patch 1 validation

- App, test and simulation TypeScript checks passed. Chromium Karma passed 1,119 tests.
- The optimized build passed with external font inlining disabled for the verification build. The package and stylesheet budget warnings remain visible.
- Production-browser QA exercised the five named weapon images, T5 crafting and resource deduction, five ordinary sockets, mixed active sets, enhancement and save reload. A build artifact search confirmed that the T6 source is absent from the shipped files.
- In a small F10 engine sample, one Lv9 starter team with T5 +10 equipment won 10/10 runs with Epic gear and 10/10 with Legendary gear in both AUTO and TACTICAL. Mean times were 74 s and 71 s for Epic and 71 s and 69 s for Legendary, respectively. This fixture highlights the need to tune the endgame AUTO target and expand the sample across different builds. The existing F7–F10 simulator ran as a smoke test using its legacy gear profiles.
- At the draft T5 craft rates, the expected totals for 25 Epic-or-better results and 25 Legendary results are about 56 and 250 crafts, respectively. This craft-only comparison uses rarity as the threshold and omits drops, stat quality, and enhancement. Full time-to-usable and time-to-optimal remain part of the combined economy pass.

Drop income, craft and enhancement costs, stat roll ranges, set strengths and economy timings are provisional. The production target for leveling time and the impact of the full progression loop remain unverified.
