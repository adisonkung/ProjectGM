# Tang Xun Ult v2: Timeline Sync (approved preview v7, 2026-12-09)

The user approved this sync from in-game previews (sprite lab, Pixi). It replaces only the body animation of **Heaven-Snaring Blade Array**. The VFX, damage and total length stay at the current in-game values (3.335 s). The only VFX change is a 200 ms delay on the storm.

- Sources (read-only): `assets/heroes/TangXun/ult-v2/`
  - `ult_cross.webp`: 8 × 7 cells of 250 px, side view. F0 stands, F8–F15 reaches, F16–F23 raises the hands, F24–F55 holds the crossed arms.
  - `ult_spread_press.webp`: 8 × 6 cells of 250 px, 47 frames, front view. F0–F13 arms spread, F14–F17 hands come in, F18–F23 palms pressed (closest F19–F21), F24–F27 hands part, F28–F46 spread again (not used).
- Bake: `python3 -I tools/sprites/tangxun_ult_v2_preview.py assets/heroes/TangXun/ult-v2 public/sprites/hero-tangxun.png <atlas out> <json out>`
  - Each sheet is scaled once so its F0 body is 78 px tall.
  - Feet are at root (130, 155).
  - Painted, not pixelated.
  - 88 unique frames in row 7.
- Runtime values: `ult-v2-sync.json` (`seq`, `steps` in ms, `events` as fractional step indices).
- Review clips: `docs/reviews/tangxun-ult-v2/` (×1, ×0.25, close-up ×0.25).

## Timeline (ms, in game)

| Time | VFX / gameplay (unchanged) | Body |
|---|---|---|
| 0–200 | CAST_START 0 · ANTICIPATION_PEAK 192 | cross the arms quickly (cross F0, 8, 14, 18, 20, 22) |
| 200–1227 | CHARGE_START 345 · charge loop `tx-ult-charge` · CHARGE_PEAK 1150 | crossed arms held, every frame cross F24–F55 once (32 × ≈32 ms) |
| 1227 | **VFX_SPAWN** (blades thrown, shake 3 px) | arms open: cross F22, 19, 16 (90 ms) |
| 1317–2529 | knives fly and encircle the target | spread F0 → F18 at one even rate (≈ 67 ms per frame, no holds) |
| 1427 | **storm `tx-ult-main` appears** (`delayMs: 200`, new) | still flowing |
| **2529** | **DAMAGE 1** | **palms meet** (spread F18) |
| 2606 / 2682 / 2759 | DAMAGE 2–4 | palms held (spread F19–F21, slight ping-pong) |
| 2951 | finisher DAMAGE 5 + explosion | palms held |
| 3223–3335 | RECOVERY_START 3258 | release to idle (cross F23, 16, 0) and end at 3335 |

## Changes from the earlier previews

- v2–v3 extended the charge by 0.38 s. The user removed that in v4.
- v6 placed the press on the finisher. v7 moved it to hit 1 and holds it until the end.
- The second spread was dropped.

## In game (rework, 2026-12-09)

The full rework (`tools/sprites/tangxun_v2.py`) bakes this timeline as ult row 7 of the new painted atlas.
- Only the cells the timeline uses are baked: 63 instead of 88. Spread F22–F46 are never shown.
- The atlas is 63 × 260 = 16,380 px wide, just inside the WebP limit, so no multi-row clip support was needed.
- The whole character is now painted, so the mixed-art-style gap is closed.

## Known gaps for the full rework (history)

- **Viewing angle:** the crossed-arms sheet is a side view and the spread/press sheet is a front view, so the body turns at the throw and at the release.
- **Mixed art style:** the rest of Tang Xun is still pixel art. The preview set `pixelated: false` for the whole sheet and returned to the pixel idle at the end.
- **Atlas too wide:** 88 columns × 260 px = 22,880 px, which exceeds the WebP maximum (16,383). The real implementation needs generic multi-row clip support or a separate sheet.
