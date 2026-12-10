/** Approved Battle Start artwork, user 2026-11-25. */
export const BATTLE_ENTRY_ART = {
  aura: '/ui/battle-entry/pearl-collision.webp',
  // Loading runners (user 2026-12-10): Aren and Lysa silhouettes, tools/ui/export_loading_runners.py
  aren: '/ui/battle-entry/aren-run.webp',
  lysa: '/ui/battle-entry/lysa-run.webp',
} as const;

export interface BattleLoadToken { cancelled: boolean }
export type BattleEntryPhase = 'loading' | 'preparing' | 'intro' | 'error';
export interface BattleEntryState {
  id: number;
  phase: BattleEntryPhase;
  done: number;
  total: number;
}
