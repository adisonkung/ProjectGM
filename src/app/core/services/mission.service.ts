import { computed, inject, Injectable, signal } from '@angular/core';
import { Claimed, signedIn, takeChest, takeMission, takeMissions } from '../actions/missions';
import { MissionPeriod } from '../models/mission';
import { missionBoard, missionsReady, PERIODS } from '../rules/missions';
import { SaveService } from './save.service';

/**
 * Daily / weekly / monthly missions on the saved game (rules: core/rules/missions.ts). What counts for them counts inside the action
 * itself (a win, a summon, an enhance …, core/actions); the app sends LOGIN at every start.
 */
@Injectable({ providedIn: 'root' })
export class MissionService {
  private readonly save = inject(SaveService);
  /** refreshed by the missions page every second (reset countdown, period roll) */
  readonly now = signal(this.save.now());

  readonly boards = computed(() => {
    const s = this.save.state(), now = this.now();
    return Object.fromEntries(PERIODS.map(p => [p, missionBoard(s, p, now)])) as Record<MissionPeriod, ReturnType<typeof missionBoard>>;
  });
  /** badge: missions + chests ready to claim in every period */
  readonly ready = computed(() => missionsReady(this.save.state(), this.now()));

  refresh(): void { this.now.set(this.save.now()); }

  /** LOGIN, once per day of the game */
  login(): void { this.save.do(signedIn, {}); }

  /** null = nothing to take */
  claim(id: string): Claimed | null { return this.seen(this.save.do(takeMission, { id })); }
  claimAll(period: MissionPeriod): Claimed | null { return this.seen(this.save.do(takeMissions, { period })); }
  openChest(period: MissionPeriod, at: number): Claimed | null { return this.seen(this.save.do(takeChest, { period, at })); }
  private seen<T>(r: T): T { this.refresh(); return r; }
}
