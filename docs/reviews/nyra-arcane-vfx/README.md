# Nyra arcane VFX review

User request: preserve the working S2 circle, replace its emerging stones; add a rotating purple Ultimate charge circle and rising purple-black aura; make the sky stone larger and higher.

## Result and source

ImageGen supplied two transparent plates in `assets/generated/nyra-arcane/`. Three source stone silhouettes are arranged at different heights into seven S2 pillars. The Ultimate uses a crowned monolith, now 2.8125 cells high (previously 1), with its tip hovering 2.34375 cells above ground (previously 2). The impact breaks the same textured stone into fragments.

The new purple feet circle and depth-separated smoke/motes are generated in code. They orbit/rise from feet to head, loop three times over CHARGE_START .35 s → animation end 2.595 s and fade for 350 ms. Original crystal charge, disappearance and companion reappearance remain intact. Gameplay and damage timing unchanged.

## Desktop evidence

Open `index.html` for source plates, actual game captures, matched before/after pairs and animated raw-sheet samples. Captured on `/sprite-lab?hero=nyra&render=pixi&combat=1&formation=square&distance=3`, 1440 × 1000 DPR2, using the actual engine/Pixi renderer and an isolated save. Screenshots are unretouched full-stage captures.

- S2 at 1.04 s: new group of stones after VFX_SPAWN; original floor rune preserved.
- Ultimate at 1.05 s: circle + both aura depth layers visible.
- Ultimate at 1.67 s: enlarged hovering monolith, fully within the captured stage.
- Ultimate at 1.98 s: matching impact/shatter.
- At 3.08 s: all Ultimate layers removed, companion restored.

`browser-report.json` records semantic events, visible layers and zero browser exceptions. Reproduce with `node tools/dev/nyra-arcane-browser.cjs` against an already-running local dev server. Before images were captured from the base before implementation. Visual styling is ready for the user's review; no claim of matching an external reference image is made.

## Validation

- App and spec TypeScript checks passed.
- Full Karma suite: **1,339 / 1,339 passed** (including new charge lifetime/layering coverage).
- Sprite optimizer completed; atlas packing generated, unrelated retained `fx-fo-p2-loop` preserved.
- Approved S2 rune source PNG SHA-256 unchanged: `588d3aa2a36c71fba5ae2258fd02efaab886dc7e8448b68d2743fefcc1fe4c2f`. Binding unchanged too.
- No kit, balance, animation timeline, original hero art or engine changes.

Branch: `wip/codex-nyra-arcane-vfx`; fetched base `origin/master` `05fd4b1e`.
