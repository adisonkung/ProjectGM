import { StageDef } from '../models/stage';

/**
 * Tower Stages 1–10 — Forest Arc (claude/eldervane-monster-spec-s1-10.md §3, 2026-11-05).
 * The second half of the forest roster is reserved for the next ten floors. Floor level / time limit / `monsterTuning` /
 * background kept from the previous tower so progression and rewards are unchanged — difficulty is PROVISIONAL
 * until a balance pass (`npm run balance`). The previous floors are in legacy-tower-stages.ts (test fixture only).
 *
 * Enemy positions are enemy-side coordinates: r = depth 0 (front, next to the middle zone) … 5 (back), c = lane 0–2.
 * Melee at depth 0–1, archers / casters at depth 3, wraiths at depth 2, bosses at depth 1 centre lane.
 * Enemy waves: `enemies` = wave 1, `rounds` = waves 2–3. Time limits count combat only.
 */
type Spawn = { enemy: string; r: number; c: number };
const at = (enemy: string, r: number, ...lanes: number[]): Spawn[] => lanes.map(c => ({ enemy, r, c }));

export const STAGES: StageDef[] = [
  // S1 Forest Entrance — basic combat, formation, targeting (Forest Slime = existing art, smaller)
  { floor: 1, recommendedLevel: 1, name: 'Forest Entrance', background: 'forest-1', mode: 'eliminate', timeLimit: 90,
    enemies: at('forest_slime', 0, 0, 2),
    rounds: [
      [...at('forest_goblin', 0, 0, 2), ...at('forest_slime', 1, 1)],
      [...at('forest_goblin', 0, 0, 2), ...at('forest_slime', 1, 0, 2)],
    ] },
  // S2 Goblin Trail — ranged threat and Focus Target
  { floor: 2, recommendedLevel: 1, name: 'Goblin Trail', background: 'forest-1', mode: 'eliminate', timeLimit: 100,
    enemies: at('forest_goblin', 0, 0, 2),
    rounds: [
      [...at('forest_goblin', 0, 0, 2), ...at('goblin_archer', 3, 1)],
      [...at('forest_wolf', 0, 1), ...at('forest_goblin', 0, 0), ...at('goblin_archer', 3, 0, 2)],
    ] },
  // S3 Alpha Territory — first Interrupt lesson (Alpha Wolf first appears here: spec LOCKED)
  { floor: 3, recommendedLevel: 2, name: 'Alpha Territory', background: 'forest-1', mode: 'eliminate', timeLimit: 110,
    enemies: at('forest_wolf', 0, 0, 2),
    rounds: [
      [...at('forest_wolf', 0, 0, 2), ...at('goblin_archer', 3, 1)],
      // Alpha centred just behind its pack — the Howl (2 s, interruptible) is the lesson
      [...at('forest_wolf', 0, 0, 2), ...at('alpha_wolf', 1, 1)],
    ] },
  // S4 Fungal Grove — slower, sturdier enemies
  { floor: 4, recommendedLevel: 3, name: 'Fungal Grove', background: 'twilight-1', mode: 'eliminate', timeLimit: 110,
    enemies: [...at('mushroom_creature', 0, 0, 2), ...at('forest_slime', 1, 1)],
    rounds: [
      at('mushroom_creature', 0, 0, 1, 2),
      [...at('mushroom_creature', 0, 0, 2), ...at('goblin_archer', 3, 0, 2)],
    ] },
  // S5 Thornwood — defensive silhouettes
  { floor: 5, recommendedLevel: 5, monsterTuning: { hp: 1.2, atk: 1.1, def: 1.1 }, name: 'Thornwood', background: 'twilight-1', mode: 'eliminate', timeLimit: 110,
    enemies: at('thorn_slime', 0, 0, 2),
    rounds: [
      [...at('thorn_slime', 0, 0, 2), ...at('forest_wolf', 1, 0, 2)],
      [...at('thorn_slime', 0, 0, 2), ...at('mushroom_creature', 1, 0, 2)],
    ] },
  // S6 Mist Border — flying harassment; Young Treant introduces the family before the Elder Treant
  { floor: 6, recommendedLevel: 6, monsterTuning: { hp: 1.12, atk: 1.05, def: 1.05 }, name: 'Mist Border', background: 'twilight-1', mode: 'eliminate', timeLimit: 120,
    enemies: [...at('mist_bat', 0, 0, 2), ...at('forest_wolf', 1, 0, 2)],
    rounds: [
      [...at('mist_bat', 0, 0, 1, 2), ...at('goblin_archer', 3, 1)],
      [...at('young_treant', 0, 1), ...at('mist_bat', 1, 0, 2), ...at('goblin_archer', 3, 1)],
    ] },
  // S7 Teach the guard stance, then interrupt the king before he calls reinforcements.
  { floor: 7, recommendedLevel: 8, monsterTuning: { hp: 1.3, atk: 1.12, def: 1.12 }, name: 'Thorncrown Camp', background: 'twilight-1', mode: 'eliminate', timeLimit: 150,
    enemies: [...at('briar_guard', 0, 1), ...at('forest_goblin', 0, 0, 2), ...at('goblin_archer', 3, 1)],
    rounds: [
      [...at('briar_guard', 0, 0, 2), ...at('mist_bat', 1, 1), ...at('goblin_archer', 3, 0, 2)],
      at('goblin_king', 1, 1),
    ] },
  // S8 One interruptible spore caster, then a protected pair.
  { floor: 8, recommendedLevel: 8, monsterTuning: { hp: 1.25, atk: 1.15, def: 1.1 }, name: 'Lantern Fen', background: 'misty-1', mode: 'eliminate', timeLimit: 120,
    enemies: [...at('mushroom_creature', 0, 0, 2), ...at('thorn_slime', 0, 1), ...at('spore_seer', 3, 1)],
    rounds: [
      [...at('briar_guard', 0, 1), ...at('thorn_slime', 0, 0, 2), ...at('mist_bat', 1, 0, 2)],
      [...at('briar_guard', 0, 1), ...at('mushroom_creature', 0, 0, 2), ...at('spore_seer', 3, 0, 2)],
    ] },
  // S9 Mix fast flankers with protected ranged threats.
  { floor: 9, recommendedLevel: 10, monsterTuning: { hp: 1.3, atk: 1.18, def: 1.18 }, name: 'Briar Watch', background: 'misty-1', mode: 'eliminate', timeLimit: 140,
    enemies: [...at('briar_guard', 0, 0, 2), ...at('mist_bat', 1, 0, 2), ...at('spore_seer', 3, 1)],
    rounds: [
      [...at('young_treant', 0, 1), ...at('thorn_slime', 0, 0, 2), ...at('spore_seer', 3, 0, 2), ...at('goblin_archer', 3, 1)],
      [...at('briar_guard', 0, 0, 2), ...at('young_treant', 0, 1), ...at('mist_bat', 1, 1), ...at('spore_seer', 3, 0, 2)],
    ] },
  // S10 Save interrupts for the Elder Treant's roots and Call of the Forest.
  { floor: 10, recommendedLevel: 10, monsterTuning: { hp: 1.4, atk: 1.22, def: 1.25 }, name: 'Ancient Grove', background: 'misty-1', mode: 'eliminate', timeLimit: 210,
    enemies: [...at('young_treant', 0, 0, 2), ...at('thorn_slime', 0, 1), ...at('mist_bat', 1, 0, 2), ...at('spore_seer', 3, 1)],
    rounds: [
      [...at('briar_guard', 0, 1), ...at('young_treant', 0, 0, 2), ...at('spore_seer', 3, 0, 2)],
      at('elder_treant', 1, 1),
    ] },
];
