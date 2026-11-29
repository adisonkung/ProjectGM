# ELDERVANE TOWER — Daily Dungeon Monster Specification

**Scope:** Patch 1 — Training Grounds and Equipment Hunt only  
**Purpose:** Implementation/update brief for AI/Codex.  
**Status:** Latest discussed monster designs; numerical balance and unconfirmed implementation details remain open.

## 1. Implementation instructions

Audit the existing repository, monster definitions, dungeon encounters, combat logic, animation manifests, and VFX assets before making changes. Reuse existing systems and approved assets wherever possible. Do not create duplicate monsters if equivalent definitions already exist. Preserve stable IDs and saved-data compatibility where feasible; explicitly document any required migration. Update obsolete encounter references and remove obsolete skills from active encounters, without deleting unrelated assets or historical data indiscriminately.

Do not redesign Tower, Ascension, Echo Trial, hero progression, equipment crafting, rewards, or economy as part of this task. Preserve existing numerical balance values where applicable until the separate balance/economy pass. For newly required values without an existing equivalent, report the gap and use clearly marked configurable provisional values only if needed for testing. Do not present them as approved values.

## 2. Training Grounds (EXP Dungeon)

### Roster

| Monster | Rank | Combat role | Active skills |
|---|---|---|---|
| Training Wisp | Normal | Ranged | None |
| Wooden Disciple | Normal | Melee | None |
| Spirit Examiner | Elite | Support | Training Chant |
| Grand Training Sentinel | Boss | Melee / AoE | Training Slam; Trial Pulse |

### Training Wisp
- Floating training spirit; normal ranged enemy.
- Basic attack: recoil or move slightly backward, then thrust forward in place. Keep the projectile a separate runtime/VFX asset; spawn it at the appropriate attack frame. Do not bake the projectile into the character animation.
- Target an opposing hero using the existing ranged targeting rules. No active skills.

### Wooden Disciple
- Wooden training opponent; normal melee enemy.
- Approach and attack using the existing melee targeting and movement rules. No active skills.
- Reuse approved appearance and basic animation assets; do not invent a new weapon or redesign without approval.

### Spirit Examiner
- Elite support enemy.
- **Training Chant:** casts a group buff on eligible living allied monsters (not heroes). Synchronize buff application with the cast activation frame. Preserve the existing buff parameters if already defined; buff stats, duration, radius, cooldown and stacking behavior otherwise remain TBD.
- Retain normal attack behavior from existing approved data/assets. Exactly one active skill.

### Grand Training Sentinel
- Boss; wooden/stone training guardian construct.
- **Training Slam:** raise arm(s), anticipate, and strike the ground in front. Apply immediate frontal physical AoE damage at the impact frame. Ground impact is local, not a traveling shockwave. Recover after the strike.
- **Trial Pulse:** charge energy downward, then stomp to release a traveling ground wave toward the hero side (right to left in standard battle orientation). Spawn the wave at the release frame; damage must follow its actual travel/hit detection rather than triggering simultaneously across the entire path. Do not represent the main effect as a stationary rock mound or stationary explosion. Use existing collision and per-target hit rules; exact hit policy remains subject to balance review.
- Exactly two active skills. Preserve existing basic attack and approved boss appearance.

## 3. Equipment Hunt (Equipment Dungeon)

### Roster

| Monster | Rank | Combat role | Active skills |
|---|---|---|---|
| Ore Beetle | Normal | Durable melee / tank | None |
| Cave Gnawer | Normal | Fast melee | None |
| Relic Scavenger | Normal | Ranged | None |
| Ancient Forge Guardian | Boss | Heavy melee / AoE | Furnace Breath; Forge Core Detonation |

**No elite monster in this dungeon.** Cave Gnawer replaces Forged Husk in the active roster. Relic Scavenger is a normal enemy, not an elite; Armor Mark is removed from its active skill set.

### Ore Beetle
- Natural mineral-armored insect, durable melee role.
- Use existing melee approach and basic attack behavior. No active skills.
- Preserve approved insect/mineral art direction, not a humanoid construct.

### Cave Gnawer
- Fast, low-bodied quadrupedal cave beast with a powerful gnawing jaw.
- Basic melee bite/gnaw attack; no active skills.
- Replaces Forged Husk. Do not retain Forged Husk as an extra encounter monster unless it is explicitly used elsewhere outside this scope.

### Relic Scavenger
- Normal ranged scavenger with a compact improvised scrap bolt launcher.
- Basic ranged attack with a separately spawned projectile synchronized to the attack frame.
- No active skills; remove Armor Mark and elite-only behavior from this monster in Equipment Hunt.

### Ancient Forge Guardian
- Organic, heavy quadrupedal beast, armadillo/rhino-inspired; low broad body, approximately 4–6 natural back plates and 3–5 biological furnace vents.
- Not a mechanical construct, humanoid golem, or weapon-wielding boss. Preserve approved assets.
- Exactly two active skills.

#### Skill 1 — Furnace Breath
- Frontal fire/lava AoE. Ignite biological furnace vents, gather heat toward the mouth, and release a forward cone of fire/lava toward the heroes (right to left).
- Apply damage at the defined main breath hit frame, not during the charge. Preserve existing hit count and targeting behavior if defined; otherwise mark as TBD.
- Ground residual loop represents lingering heat visually. Do not add damage-over-time or a persistent gameplay hazard unless explicitly configured in approved combat data.

| VFX | Frames | Timing / behavior |
|---|---:|---|
| Furnace Breath — Charge | 8 | Vent ignition, heat convergence toward mouth; no breath damage; F8 handoff |
| Furnace Breath — Main | 8 | Forward cone, right-to-left; F4 damage, F5 visual peak |
| Furnace Breath — Ground Residual Loop | 6 | Ground heat residue, fixed footprint, seamless loop |

#### Skill 2 — Forge Core Detonation
- Charge furnace core; fixed warning zones/cracks appear on the targeted ground area.
- After the warning, multiple ground eruption points detonate nearly simultaneously in the warned area.
- Apply damage at the explosion hit frame; the warning phase must not damage heroes.
- This is a simultaneous ground AoE, **not a traveling ground wave**. Keep warning and explosion footprints spatially aligned.

| VFX | Frames | Timing / behavior |
|---|---:|---|
| Forge Core Detonation — Charge / Ground Warning | 8 | Fixed pressure nodes; cracks stabilize from F4; F8 warning peak; no damage |
| Forge Core Detonation — Ground Explosion | 8 | Same nodes/anchor; F3 damage, F4 visual peak; F8 residual fade |

## 4. Shared animation and VFX integration

- Standard character animation baseline: Idle, Move, Hurt, Normal Attack, Death; active skill animations only for monsters with active skills.
- Use existing approved sprite sheets and animation manifests, with enemy-facing-left orientation in standard battles. Mirror only when the existing runtime requires it.
- Anticipation precedes the gameplay damage/projectile spawn/skill activation frame; recovery follows. Death ends at the approved final death frame.
- Character animations and standalone VFX remain separate assets. Avoid drawing projectiles or external AoE effects into character sheets when runtime VFX already handles them.
- Existing 8-frame VFX convention: 2048 × 1024, 4 × 2, 512 × 512 cells; order left to right, top then bottom. Existing 6-frame loop convention: 1536 × 1024, 3 × 2, 512 × 512 cells; seamless loop. Use actual existing asset metadata if different rather than silently resizing or replacing approved images.
- The frame notes above describe approved VFX timing, not absolute combat durations. Map them to runtime animation events and verify synchronization with actual playback speed.
- Respect existing faction, alive/dead, range, interruption, cooldown, and wave-transition rules. No friendly fire unless an existing approved mechanic explicitly specifies it.

## 5. Numerical balance — intentionally not locked

The following are outside this design lock: HP, ATK, DEF, attack speed/interval, movement speed, skill multipliers, damage variance overrides, cooldown, cast duration, AoE footprint, projectile/wave speed, buff magnitude/duration, precise targeting priorities, encounter composition per wave, dungeon difficulty scaling, rewards and resource costs. Keep existing approved values where available and report conflicts or missing fields for a separate balance pass. Do not infer enemy count or spawn frequency from the roster table.

## 6. Acceptance tests

1. Training Grounds uses exactly the four intended monster types; normal enemies have no active skills, Spirit Examiner has one, and Grand Training Sentinel has two.
2. Equipment Hunt uses exactly the four intended monster types; no elite; no active Armor Mark or obsolete Forged Husk references in its encounters.
3. Normal ranged attacks spawn projectiles at the correct animation event; no duplicate damage or projectile effects.
4. Training Chant buffs eligible allied monsters only and does not affect heroes.
5. Training Slam produces immediate local frontal AoE; Trial Pulse travels right-to-left and applies damage through its travel/hit logic.
6. Furnace Breath charges then hits the frontal area; visual residue does not create an unintended damage hazard.
7. Forge Core Detonation warning applies no damage; explosion matches the warned area and erupts nearly simultaneously rather than traveling.
8. Sprite/VFX direction, frame order, baseline, death behavior, and attack/skill event timing are correct; no duplicate damage events.
9. Verify both dungeons across existing difficulty levels, normal completion, defeat, restart, and wave transitions; regression-test unrelated combat systems.
10. Build/lint/test using repository conventions and report actual results, failures, remaining TBDs, and all changed files. Do not claim tests passed if not executed.

## 7. Deliverable from implementation AI

Provide a concise summary of existing implementation versus this specification, changes made, data/asset IDs reused or migrated, test results, and unresolved balance or missing asset issues. Keep the scope limited to the two dungeons. This specification does not assert that the source repository has already been inspected or modified.
