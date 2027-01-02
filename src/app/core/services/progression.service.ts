import { computed, inject, Injectable } from '@angular/core';
import type { ModeScore } from '../../battle/engine/stage/types';
import { beginFight, endFight, Spoils, sweep } from '../actions/fights';
import { FARM_BY_ID } from '../data/economy';
import { dailyBonusLeft, ensureDaily, isUnlocked, sweepableRuns, SweepRun } from '../rules/rewards';
import { modeCleared, TowerMode } from '../rules/tower-modes';
import { SaveService } from './save.service';

/** how a fight went, as the page saw it */
export interface FightEnd { win: boolean; deaths: number; time: number; mode?: ModeScore }
/** the loading screen of a fight says so when the server has not answered for this long */
const PATIENCE = 12_000;

/** What the tower and the dungeons hold for this player, and the fights there: how they begin and what they bring */
@Injectable({ providedIn: 'root' })
export class ProgressionService {
  private readonly save = inject(SaveService);

  /** the saved game (read-only snapshot for rules that need several fields) */
  readonly state = this.save.state.asReadonly();
  readonly cleared = computed(() => this.save.state().cleared);
  readonly nightmareCleared = computed(() => this.save.state().nightmareCleared ?? 0);
  clearedIn(mode: TowerMode): number { return modeCleared(this.save.state(), mode); }
  readonly inventory = computed(() => this.save.state().inventory);

  /** daily bonus clears left today (the day rolls over at midnight in Thailand) */
  bonusLeft(pool: string, now = new Date(this.save.now())): number {
    return dailyBonusLeft(ensureDaily(this.save.state().daily, now), pool);
  }

  unlocked(farmId: string): boolean {
    const d = FARM_BY_ID[farmId];
    return !!d && isUnlocked(d, this.save.state().cleared);
  }

  /** A fight begins (towerFight / farmFight / raidFight in core/actions/fights.ts). false = not open to this player, or no answer in time */
  async begin(id: string): Promise<boolean> { return await this.save.ask(beginFight, { id }, { quiet: true, patience: PATIENCE }) ?? false; }

  /** …and is over: what it brought. The game goes on meanwhile, and goes on asking without a line. null = not counted */
  end(id: string, run: FightEnd): Promise<Spoils | null> {
    const { kills, carriersKilled, strikes, maxStrikes } = run.mode ?? {} as Partial<ModeScore>;
    return this.save.ask(endFight, { id, win: run.win, deaths: run.deaths, time: run.time, mode: run.mode && { kills: kills!, carriersKilled: carriersKilled!, strikes: strikes!, maxStrikes: maxStrikes! } }, { quiet: true });
  }

  /** daily-bonus runs this tier can sweep right now (0 = locked, not 3★ yet, or today's runs used) */
  sweepable(farmId: string, now = new Date(this.save.now())): number {
    const def = FARM_BY_ID[farmId];
    return def ? sweepableRuns(this.save.state(), def, now) : 0;
  }

  /** sweep `count` of today's bonus runs — each one a full clear with its own rolls; returns the per-run results */
  async sweepFarm(farmId: string, count: number): Promise<SweepRun[]> { return await this.save.ask(sweep, { id: farmId, n: count }) ?? []; }
}
