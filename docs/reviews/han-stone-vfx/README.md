# Han — stone buff and spirit mountain

S2 Iron Body now has a visible ring of shaded rock fragments orbiting Han, slowly tumbling and bobbing with earth dust / amber motes. These are code-authored sprite frames sampled by the game clock. They follow Han and remain owned by the real `iron_body` status: duration refresh does not duplicate or restart the visual; expiry, cleanse or death removes it.

The Ultimate replaces line-art peaks with a painted, volumetric spirit mountain with gold-lit fissures. [ImageGen source](../../../assets/generated/han-stone/spirit-mountain.png). Code animates its ground-anchored rise, debris and shock rings. A softer breathing version remains while `unshakable_mountain` is active. The existing taunt pulse and actual-recipient taunt markers are preserved. There is no added damage, gameplay field, range change or retiming.

Rebuild: `python3 tools/sprites/han_stone_vfx.py`, then `npm run sprites:optimize`. Original Han art / character atlas remain unchanged. Runtime assets:

| Strip | Frame size | Frames | Timing | Anchor |
|---|---|---|---|---|
| `fx-han-s2-stone-orbit.png` | 220×240 | 32 | 50 ms / frame, status loop | 110,208 |
| `fx-han-ult-stone-rise.png` | 384×384 | 20 | 50 ms / frame, on SKILL_ACTIVATE | 192,300 |
| `fx-han-ult-stone-ward.png` | 384×384 | 12 | 90 ms / frame, 650 ms initial delay, status loop | 192,300 |

Asset-only animation previews: [S2 orbit](s2-orbit.webp), [Ultimate main](ult-main.webp), [ward](ult-ward.webp). These are not game screenshots.

Actual Desktop captures (1440×1000, DPR2): [before S2](before-s2.jpg), [before Ultimate](before-ult.jpg), [S2 rocks](s2-rocks.jpg), [S2 late](s2-late.jpg), [Ultimate main](ult-main.jpg), [ward](ult-guard.jpg), [late ward](ult-late.jpg). [Comparison](comparison.html) · [Browser report](browser-report.json).

The default lab now uses actual-engine self-buff playback and samples the entire status duration. It previously played fake damage on training targets for self buffs, and explicit combat review ended before six-second statuses expired. `tools/dev/han-stone-browser.cjs` verifies both six-second buffs, their expiry and cancellation using real status-owned playback.

Visual approval is pending user review.

Validation: both app/spec TypeScript checks pass, all **1,342 Karma tests pass** (repository CI configuration with isolated port 9879), and the actual-browser checks pass with no page errors. Browser assertions cover early/late S2, S2 expiry, Ultimate main/late ward, ward expiry and cancellation. Unit checks cover both six-second status durations, refresh preserving visual ownership, and no fake damage for these self buffs. The three transparent strips pass frame-dimension checks; the main rise finishes on a transparent frame. The original-reference captures were made with the original sprite definitions, which were restored byte-for-byte to the new implementation afterward.
