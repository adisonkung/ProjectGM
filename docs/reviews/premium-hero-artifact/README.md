# Premium hero detail and artifact reliquary — 2026-12-18

User request: make the hero detail screen and the artifact screen look more luxurious and premium.
Desktop only. Gilded Ember tokens only; no gameplay, data or save changes.

Each image shows the game before (left) and after (right) at 1440×900. Two extra captures show
1280×720. All are native Chromium screenshots of the dev build with a disposable save.

| View | File |
| --- | --- |
| Hero overview | `hero-overview.jpg`, `hero-overview-1280x720.jpg` |
| Hero skills | `hero-skills.jpg` |
| Hero star ascension | `hero-star.jpg` |
| Artifact vault (3★ selected) | `artifact-vault.jpg`, `artifact-vault-1280x720.jpg` |
| Artifact vault (5★ selected) | `artifact-5star.jpg` |
| Artifact fusion | `artifact-fusion.jpg` |

## Hero detail
- The right column is an engraved folio with a gold double edge and filigree corners
  (`g.filigree` + `g.engraved` in `shared/_gilded.scss`).
- The Latin name is centred above the gilded divider; a single foil sheen crosses it on load
  (off under reduced motion).
- Section titles end in a gold hairline. Stats use small gold roundels, Cinzel numerals and
  hairlines that fade at both ends. The ultimate skill card carries a burgundy ember.
- The tab list has a fading gold spine. Every roster face has a thin gold ring.
- Styles live in `pages/hero-detail/hero-detail-premium.scss`, the component's second style URL.

## Artifact reliquary
- Warm ink lacquer dialog with the same engraved edge and filigree corners.
- Header: gold ring medallion, foil title, currency plates with Cinzel numerals, round close button.
- Controls are gold glass capsules; the primary action is burgundy lacquer. The vault/fusion switch
  is one engraved track.
- The selected relic sits in an engraved gold ring; its name is foil and its grade uses the shared
  gilded star art. The passive is a plaque under the gilded divider. Pity uses gold progress bars.
- Bug fix: inventory cards overlapped because the grid's auto rows collapsed; `grid-auto-rows:
  max-content` keeps every card's stars and stat visible.
- Relic hues and the star-tier rims of the inventory cards are unchanged: they identify the item.

Validation: app and spec typechecks, 13 affected specs (armory, artifact panel, phase 4 pages,
hero collection) and the production build pass. Initial bundle unchanged at 984.49 kB;
`artifact-panel.scss` is 16.28 kB (warning only), the hero premium sheet is under the 8 kB warning.

## Follow-up: grouped artifact actions (2026-12-19)

User: the artifact buttons sat in two packed rows; separate them into clear categories.

- `artifact-actions.jpg` — previous round (left) and grouped actions (right), 1440×900.
- `artifact-action-states.jpg` — locked, equipped, new-value choice, 5th reroll with too little star dust, salvage confirmation and fusion.

The detail column now has one full-width primary button that names the hero
(สวมใส่ให้… / ถอดออกจาก…), then two labelled groups. **พัฒนา** holds เสริมพลัง
(+N → +N+1) and เปลี่ยนค่า (attempt n/5, picker on the 5th). **จัดการ** holds ล็อก and
ย่อย. Each card has a gold line icon, a verb, what it does, and a cost chip whose mark
matches the wallet (spark = ผงดารา, gem = แก่นวัตถุโบราณ). A short chip turns red and the
card says which material is missing. Disabled salvage says why (ถอดออกก่อน / ปลดล็อกก่อน).
A pending reroll shows two option cards (ใช้ค่าเดิม / รับค่าใหม่) with each value. The header
groups the wallet apart from the weekly-boss link, and the star filter is one segmented
track. Fusion uses the same section headings for the guarantee and materials.

Same actions, rules, costs and order of operations; only layout and labels changed.
App and spec typechecks, 11 armory/phase-4 specs and the production build pass
(`artifact-panel.scss` 19.67 kB, warning only; initial bundle unchanged).
