import { computed, inject, Injectable, signal } from '@angular/core';
import { MissionEvent, MissionPeriod, MissionReward } from '../models/mission';
import { claimAllMissions, claimChest, claimMission, missionBoard, MissionClaim, missionsReady, PERIODS, recordMission } from '../rules/missions';
import { SaveService } from './save.service';

/**
 * Daily / weekly / monthly missions on the saved game (rules: core/rules/missions.ts). Game services call `record`
 * after a real action (a win, a summon, an enhance …); the app records LOGIN once per day on start.
 */
@Injectable({ providedIn: 'root' })
export class MissionService {
  private readonly save = inject(SaveService);
  /** time source (specs pin it) */
  clock: () => number = () => Date.now();
  /** refreshed by the missions page every second (reset countdown, period roll) */
  readonly now = signal(this.clock());

  readonly boards = computed(() => {
    const s = this.save.state(), now = this.now();
    return Object.fromEntries(PERIODS.map(p => [p, missionBoard(s, p, now)])) as Record<MissionPeriod, ReturnType<typeof missionBoard>>;
  });
  /** badge: missions + chests ready to claim in every period */
  readonly ready = computed(() => missionsReady(this.save.state(), this.now()));

  refresh(): void { this.now.set(this.clock()); }

  record(event: MissionEvent, n = 1): void {
    const s = this.save.state();
    const next = recordMission(s, event, n, this.clock());
    if (next !== s) this.save.update(() => next);
  }

  /** LOGIN once per local day */
  login(): void { this.record('LOGIN'); }

  claim(id: string): MissionClaim | null { return this.apply(claimMission(this.save.state(), id, this.clock())); }
  claimAll(period: MissionPeriod): MissionClaim | null { return this.apply(claimAllMissions(this.save.state(), period, this.clock())); }
  openChest(period: MissionPeriod, at: number): MissionClaim | null { return this.apply(claimChest(this.save.state(), period, at, this.clock())); }

  private apply(r: MissionClaim | null): MissionClaim | null {
    if (r) this.save.update(() => r.state);
    this.refresh();
    return r;
  }
}

export type { MissionReward };
