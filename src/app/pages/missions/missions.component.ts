import { ChangeDetectionStrategy, Component, computed, DestroyRef, inject, signal } from '@angular/core';
import { A11yModule } from '@angular/cdk/a11y';
import { RouterLink } from '@angular/router';
import { MISSION_PERIODS } from '../../core/data/missions';
import { MissionPeriod, MissionReward } from '../../core/models/mission';
import { ChestView, MissionView, msToReset } from '../../core/rules/missions';
import { MissionService } from '../../core/services/mission.service';
import { IconComponent } from '../../shared/icon.component';
import { DungeonRewardIconComponent } from '../dungeons/dungeon-reward-icon.component';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { rewardCount, rewardIcon, rewardName } from '../inbox/inbox-meta';

/** sparks of a burst (angle deg, distance px) */
const SPARKS = Array.from({ length: 12 }, (_, i) => ({ a: i * 30 + (i % 2) * 8, d: 46 + (i % 3) * 14 }));

/**
 * Missions (user 2026-11-30): daily / weekly / monthly boards modelled on Seven Knights Re:BIRTH (activity gauge,
 * chests at 20–100, any five missions fill it, "ไป" shortcuts) and Epic Seven (log in on several days).
 */
@Component({
  selector: 'app-missions',
  imports: [A11yModule, RouterLink, IconComponent, DungeonRewardIconComponent, CollectionHeaderComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './missions.component.html',
  styleUrls: ['./missions.component.scss', './missions-fx.scss'],
})
export class MissionsComponent {
  readonly ms = inject(MissionService);
  readonly periods = MISSION_PERIODS;
  readonly icon = rewardIcon;
  readonly rname = rewardName;
  readonly rcount = rewardCount;
  readonly sparks = SPARKS;
  readonly motes = Array.from({ length: 16 }, (_, i) => ({ x: (i * 41 + 7) % 100, delay: -((i * 7) % 11), dur: 9 + (i % 5) }));

  readonly period = signal<MissionPeriod>('daily');
  readonly board = computed(() => this.ms.boards()[this.period()]);
  readonly meta = computed(() => this.periods.find(p => p.id === this.period())!);

  /** "hh:mm:ss" / "N วัน hh ชม." until the period resets */
  readonly resetIn = (p: MissionPeriod) => {
    const ms = msToReset(p, this.ms.now());
    const s = Math.max(0, Math.floor(ms / 1000));
    const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    const pad = (n: number) => String(n).padStart(2, '0');
    return d ? `${d} วัน ${pad(h)} ชม.` : `${pad(h)}:${pad(m)}:${pad(sec)}`;
  };

  /** the mission whose claim just played (float + flash) */
  readonly justClaimed = signal<{ id: string; key: number } | null>(null);
  /** the chest that just opened (burst) */
  readonly justOpened = signal<{ at: number; key: number } | null>(null);
  /** reward popup after a chest or "รับทั้งหมด" */
  readonly gain = signal<{ title: string; rewards: MissionReward[] } | null>(null);
  private key = 0;

  constructor() {
    this.ms.login();
    this.ms.refresh();
    const timer = setInterval(() => {
      const before = this.ms.now();
      this.ms.refresh();
      // a new local day: count today's login on this open page too
      if (new Date(before).getDate() !== new Date(this.ms.now()).getDate()) this.ms.login();
    }, 1000);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }

  setPeriod(p: MissionPeriod): void { this.period.set(p); }

  tabKey(event: KeyboardEvent): void {
    const d = event.key === 'ArrowDown' || event.key === 'ArrowRight' ? 1 : event.key === 'ArrowUp' || event.key === 'ArrowLeft' ? -1 : 0;
    if (!d) return;
    event.preventDefault();
    const i = this.periods.findIndex(p => p.id === this.period());
    const n = (i + d + this.periods.length) % this.periods.length;
    this.setPeriod(this.periods[n].id);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[n]?.focus();
  }

  claim(m: MissionView): void {
    if (this.ms.claim(m.id)) this.justClaimed.set({ id: m.id, key: ++this.key });
  }

  openChest(c: ChestView): void {
    if (!c.claimable) return;
    const r = this.ms.openChest(this.period(), c.at);
    if (!r) return;
    this.justOpened.set({ at: c.at, key: ++this.key });
    this.gain.set({ title: `กล่องรางวัล ${c.at} แต้ม`, rewards: r.rewards });
  }

  claimAll(): void {
    const r = this.ms.claimAll(this.period());
    if (!r) return;
    if (r.chests.length) this.justOpened.set({ at: r.chests.at(-1)!, key: ++this.key });
    this.gain.set({ title: `ภารกิจ${this.meta().label}`, rewards: r.rewards });
  }

  closeGain(): void { this.gain.set(null); }
}
