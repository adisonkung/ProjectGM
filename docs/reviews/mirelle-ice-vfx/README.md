# Mirelle ice VFX

Requested: S2 ice erupting from the ground then bursting away; an Ultimate ice field with a held perimeter, animated ice dust and an expiry explosion. The visual reference is **Mordrienne's House of Ashes in this game**. This is a new ice treatment using her persistent-domain concept, not an exact copy of her castle.

- Source plates: [domain](../../../assets/generated/mirelle-ice/domain.png), [eruption](../../../assets/generated/mirelle-ice/eruption.png). Generated with transparent backgrounds; originals retained.
- [Authoring preview](sheet-preview.jpg) shows the new source strips, not a game screenshot.
- Actual game at Desktop 1440×1000, DPR 2, isolated lab save: [reference](reference-mordrienne.jpg), [S2 eruption](s2-erupt.jpg), [S2 shatter](s2-shatter.jpg), [Ultimate held](ult-held.jpg), [late loop](ult-late.jpg), [expiry](ult-collapse.jpg), [DOM](ult-dom.jpg).
- [Side-by-side reference / game comparison](comparison.html).
- [Browser report](browser-report.json). Run `node tools/dev/mirelle-ice-browser.cjs` with the development server at 4200 (or set `MIRELLE_TEST_URL`). Slow playback is used for capturing short visual phases.

Rebuild: `python3 tools/sprites/mirelle_ice_vfx.py` then `npm run sprites:optimize`. Each transparent PNG has 512×400 frames, pivot (256,288). S2 = 24×45 ms; rise = 16×50 ms; hold = 24×75 ms repeating; collapse = 20×40 ms; fade = 12×65 ms. Runtime WebP/grid packing comes from the existing optimizer.

The visual crown extends around the unchanged gameplay area. The combat field still lasts six seconds. The start uses 800 ms of that time; the held plate uses the remaining time. Runtime snow and mist emit continuously during the hold, freeze with the game clock and stop on expiry/cancellation. DOM displays the same baked strips without Pixi particles. S1, damage, statuses, logical areas and character animations were not changed. Aesthetic approval is pending user review.

Validation: both app/spec TypeScript checks passed. All **1,339 Karma tests passed** with the repository CI configuration, one build worker and isolated port 9877 (to avoid another browser reconnecting to the default port). Five strips pass dimension / alpha checks; eruption, collapse and residual finish on transparent frames. Runtime grid textures are at most 4096 pixels wide. The isolated browser checks pass with no page errors, including late continuous emission and immediate cleanup on cancellation.
