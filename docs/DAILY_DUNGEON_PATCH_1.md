# Daily dungeon monsters — Patch 1

User specification: [approved brief](specs/ELDERVANE_DAILY_DUNGEON_MONSTERS_PATCH_1.md). Scope: Training Grounds and Equipment Hunt. Base: origin/master `7a9106c` on `wip/codex-daily-dungeon-patch-1`.

## Audit and resulting encounters

| Dungeon | Previous active designs | Patch 1 |
| --- | --- | --- |
| Training | Straw Recruit, Crossbow Dummy (Triple Volley), Drill Sergeant (summon + Rally Whistle) | Wooden Disciple, Training Wisp (no skills); Spirit Examiner (Training Chant); Grand Training Sentinel (Training Slam, Trial Pulse) |
| Equipment | Gem Beetle (Crystal Shell), Mimic Chest (dormant / Devour), Coin Kobold (FLEE / Smoke Pouch) | Ore Beetle, Cave Gnawer, Relic Scavenger (normal, no skills); Ancient Forge Guardian (Furnace Breath, Forge Core Detonation) |

Neither Forged Husk nor Armor Mark was registered in the previous active Hunt roster. All five tiers now use exactly their four new designs. Existing opening/reinforcement counts, formation slots, horde intervals/caps, difficulty tuning, reward tables, daily pools, costs and clear records remain. Early Training tiers and Hunt IV/V lacked a boss/support slot: one existing late normal slot per missing design is reassigned, retaining the replaced source's HP/DEF/basic DPS. This is provisional composition, not an approved balance pass.

Hunt keeps its three loot-bearing slots and the existing `treasure` tag/score/drop handling. They are now `relic_scavenger@coin_kobold`, using the old carrier HP/DEF, normal ranged behavior and no active skills. The old FLEE, no-attack and Smoke Pouch behavior is not attached to the new roster; these monsters fight instead of escaping. Dungeon copy describes the new behavior. Kill-based rating/drop counts remain three; completion/reward formulas are unchanged. This behavioral change is required by the new normal-ranged roster and will affect difficulty despite keeping the reward model.

## IDs and compatibility

New identities: `wooden_disciple`, `training_wisp`, `spirit_examiner`, `grand_training_sentinel`, `ore_beetle`, `cave_gnawer`, `relic_scavenger`, `ancient_forge_guardian`. Role variants retain the existing `<design>@<legacy_source>` convention and existing `roleVariant` stat conversion. Old designs, old role variants and old skills remain registered for historical/external references; they are excluded from the two new active encounter rosters. Stage IDs `training_1..5` and `hunt_1..5` and saved clear/inventory/hero IDs do not change. No save migration is required. Tower, Ascension and Echo definitions are unchanged.

## Gameplay and timing

- Training Chant reuses `rally_haste` unchanged (6 seconds, attack speed ×1.3, refresh duration), plus the old Rally Whistle cooldown/cast values. It applies only to living allied monsters at activation and summons nothing. It lights the staff tip during the cast and gives living monster recipients a brief attached glow when their haste is applied.
- Training Slam borrows Sentinel Slam's 1.5× physical hit, 1.2s cast and 7s cooldown. It hits the 2×3 directly in front and the 2×3 directly behind the boss on the same tick. Two mirrored ground bursts play at release.
- Trial Pulse borrows Quake Stomp's 1.2× hit, 1s cast and 8s cooldown. A generic monster `PROJECTILE` effect releases two large piercing ground waves in opposite directions on SKILL_ACTIVATE. Each eligible hostile can take one hit across both waves. Moving out of the lane avoids the collision. Both visuals use the speed and lifetime of their corresponding projectile.
- Furnace Breath: 0.8s charge (8 frames ×100ms), then Main. SKILL_ACTIVATE/damage is Main F4 at 1.1s; F5 is the visual peak. The charge and the flame are anchored at the mouth. The flame artwork reaches the arena edge while the 2×3 damage footprint stays in front of the boss. The separate 6-frame residual loops for 1.8 s at the cell of one random living hero selected at activation. It is visual only. The combined character cast uses the approved vent-opening clip then roar clip.
- Forge Core Detonation: frozen target cells are warned for 0.8s (8 frames ×100ms). Main starts at 0.8s; SKILL_ACTIVATE/damage is Main F3 at 1s. All occupants of the warned cells are hit in the same engine tick. The body and the three back vents glow during the charge. The warning and enlarged explosion share cell selection and the full-canvas pivot. Targets who leave the cells avoid the explosion. This skill creates no traveling projectile.
- Staged main effects survive their damage event; interruptions/death still remove caster-owned visuals and prevent subsequent hit/residue callbacks. Main breath follows the caster, while ground warnings and explosions stay fixed.
- Ranged basics spawn one separate projectile through PROJECTILE_SPAWN. Wisp reuses the approved existing Rune Orb visual with the old dummy bolt speed/damage values. Relic uses the approved extracted 16×6 bolt; it is absent from the cleaned character frames.
- Most basics retain the old 255ms windup and 510ms total character duration. Relic's extracted bolt leaves on source F3, so its event is now 127.5ms (old dummy F4:255ms); the 510ms total clip and 2s basic cooldown are retained. This timing difference is balance-relevant, explicitly provisional for the later balance pass. Idle/move are visual cycles; death holds its approved final pose.

Combat continues to consume semantic events, not raw PNG frame conditions. Character source-frame labels live in clip data; the staged visual metadata positions Main before the activation event. No frame index check deals damage.

## Approved art and alpha

Source: `assets/monsters/daily-patch-1` (304 cleaned source frames including the archived Wooden run clip; source manifests/cleanup reports, separate Relic bolt, seven VFX sheets). No new PixelLab generation or API charges. Runtime bake: `python3 tools/sprites/daily_dungeon_patch.py`.

The runtime imports 296 distinct approved frames; Wooden Move uses Walk, and the extra Run stays archived. Guardian additionally assembles two cast rows from approved vent/roar frames. Source pixels remain 256×256, mirrored for canonical right facing. Transparent padding makes runtime cells 256×272; a single offset per monster puts the median idle ground line 14px above the cell bottom. No per-frame re-centering, resampling, color key, erosion or whiteness mask is used. An exact RGBA comparison verified all 296 source frames after packing and zero clipped alpha. This preserves cleaned edges, dark outlines, light armor and Wisp's intentional detached cyan flame hands.

VFX actual sources are 1774×887 (4×2; rounded cuts padded to 444×444) and residue 1536×1024 (3×2; 512×512). Their original dimensions and boxes are recorded in `import-report.json`. Warning and explosion are not independently cropped/re-centered. Directional strips face right in canonical storage and flip for enemies. Optimized assets/atlas are generated, never hand edited. All staged effects and projectiles are included in the pre-battle texture preload list.

Review background is blue-gray `#50647A`, not black. [Approved source contact](reviews/daily-dungeon-patch-1/approved-source.png). Actual optimized-game captures are in the same review directory.

## Provisional values / remaining balance review

`DAILY_PATCH_TBD` in `core/data/daily-dungeon-patch.ts` owns missing values: wave speed6/radius0.45/lifetime2.5, Breath cast1.1/CD13/multiplier1.2, Core cast1/CD16/multiplier2/three ground nodes, visual residue1.8s. New boss templates borrow old role stats; stage variants retain their legacy source HP/DEF/basic DPS. Other skill values are explicitly borrowed above. Frontal area, wave hit policy, composition, interruption choices, new skill values, Relic projectile timing and combat feel are not approved balance. No lingering lava hazard has been added.

## Validation

- App and spec TypeScript checks passed. Full Karma passed 1,141 tests. After the final presentation and Sprite Lab selector adjustments, both typechecks and the 51 focused dungeon and Sprite Lab tests passed.
- The optimized production build passed with external font inlining temporarily disabled after Google Fonts returned HTTP 403. The original Angular configuration was restored. Sprite optimization completed.
- Deterministic combat traces (seed 7, level 20) cleared Training I in 75.05s and Hunt V in 177.55s, including all four Hunt waves and all three treasure carriers. These are integration checks. The suite also covers completion, defeat and restart in all ten tiers.
- [Desktop review](reviews/daily-dungeon-patch-1/index.html) includes approved source art and captures of all eight monsters in the optimized Sprite Lab, with the traveling Trial Pulse, Furnace Breath and both phases of Forge Core Detonation. Sprite Lab uses the live combat engine to preview monster skills.
