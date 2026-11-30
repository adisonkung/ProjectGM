/**
 * Tower difficulty modes (pure). Normal = STAGES + TOWER_REWARDS + `cleared`. Nightmare = the same floors scaled by
 * NIGHTMARE_FLOORS, gold-only rewards (temporary, see core/data/tower-nightmare.ts), its own progress
 * `nightmareCleared`. Nightmare floors unlock one by one like Normal.
 */
import { NIGHTMARE_FLOORS, NIGHTMARE_UNLOCK_FLOOR } from '../data/tower-nightmare';
import { STAGES } from '../data/stages';
import { RewardBreakdown } from '../models/economy';
import { GameState } from '../models/game-state';
import { StageDef } from '../models/stage';
import { HeroExpResult, RunOutcome } from './rewards';

export type TowerMode = 'normal' | 'nightmare';
export const TOWER_MODES: TowerMode[] = ['normal', 'nightmare'];
export const isTowerMode = (v: unknown): v is TowerMode => v === 'normal' || v === 'nightmare';

export const nightmareUnlocked = (s: Pick<GameState, 'cleared'>) => s.cleared >= NIGHTMARE_UNLOCK_FLOOR;
/** highest cleared floor of a mode */
export const modeCleared = (s: Pick<GameState, 'cleared' | 'nightmareCleared'>, mode: TowerMode) =>
  mode === 'nightmare' ? s.nightmareCleared ?? 0 : s.cleared;
/** highest floor the player may start in a mode (0 = mode locked) */
export function topFloor(s: Pick<GameState, 'cleared' | 'nightmareCleared'>, mode: TowerMode): number {
  if (mode === 'nightmare' && !nightmareUnlocked(s)) return 0;
  return Math.min(modeCleared(s, mode) + 1, STAGES.length);
}

/** a Nightmare floor: the Normal stage with the enemy scale and its own id */
export function nightmareStage(floor: number): StageDef {
  const base = STAGES[floor - 1];
  const n = NIGHTMARE_FLOORS[floor];
  return { ...base, id: `nightmare-${floor}`, difficultyScale: { ...n.scale } };
}
export const towerStage = (floor: number, mode: TowerMode): StageDef => (mode === 'nightmare' ? nightmareStage(floor) : STAGES[floor - 1]);

/** Nightmare reward: gold only (first clear or repeat) */
export function nightmareRewardBreakdown(floor: number, firstClear: boolean): RewardBreakdown {
  const n = NIGHTMARE_FLOORS[floor];
  const gold = firstClear ? n.firstGold : n.repeatGold;
  return {
    base: { gold: n.repeatGold },
    kind: firstClear ? 'NIGHTMARE_FIRST' : 'NIGHTMARE_REPEAT',
    multiplier: 1,
    ...(firstClear ? { firstClear: { gold: n.firstGold } } : {}),
    final: { heroExp: 0, gold, items: [] },
  };
}

/** finish a Nightmare run: gold, and the floor counts as cleared */
export function completeNightmareRun(state: GameState, floor: number, run: RunOutcome):
  { state: GameState; breakdown: RewardBreakdown | null; exp: HeroExpResult[] } {
  if (!run.win || !nightmareUnlocked(state)) return { state, breakdown: null, exp: [] };
  const first = floor > (state.nightmareCleared ?? 0);
  const breakdown = nightmareRewardBreakdown(floor, first);
  return {
    state: { ...state, gold: state.gold + breakdown.final.gold, nightmareCleared: Math.max(state.nightmareCleared ?? 0, floor) },
    breakdown, exp: [],
  };
}
