import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, input, output } from '@angular/core';
import { heroArt, HeroArt } from '../../core/data/hero-art';
import { UnitView } from '../board/board.component';
import { UnitSpriteComponent } from '../unit-sprite/unit-sprite.component';
import { BossPlateComponent, RingBoss } from './boss-plate.component';
import { smallArt } from '../../core/data/small-art';

export type { RingBoss } from './boss-plate.component';
export type SkillMode = 'skill' | 'skill2' | 'ult';

/**
 * Battle HUD, design "C · Cinematic Ring" (user 2026-11-30, desktop tower / dungeon fights):
 * top centre = floor plate · wave track · wave + time, then the boss / goal plate; pause top-right;
 * bottom centre = round hero portraits (ULT gauge ring, skills on both sides, name ribbon, HP),
 * the Blade Trace special to the right of the heroes; AUTO + speed bottom-right.
 * Right-click (or Shift-click) a skill / the portrait cycles that slot's AI mode (AUTO → เก็บไว้ → กดเอง).
 */
@Component({
  selector: 'app-ring-hud',
  imports: [UnitSpriteComponent, DecimalPipe, BossPlateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './ring-hud.component.html',
  styleUrl: './ring-hud.component.scss',
  host: { '[class.nightmare]': 'nightmare()' },
})
export class RingHudComponent {
  readonly small = smallArt;
  readonly units = input<UnitView[]>([]);
  /** "FLOOR 7" / "NIGHTMARE · FLOOR 3" / "DUNGEON" */
  readonly floorTag = input('');
  readonly stageName = input('');
  readonly survive = input(false);
  /** 0-based */
  readonly wave = input(0);
  readonly totalWaves = input(1);
  readonly timeLeft = input(0);
  readonly timeLimit = input(1);
  readonly boss = input<RingBoss | null>(null);
  readonly goal = input<{ goal: string; line: string } | null>(null);
  readonly enemiesLeft = input(0);
  readonly autoUlt = input(true);
  readonly speed = input(1);
  readonly specialName = input('');
  readonly specialDescription = input('');
  readonly specialCharge = input(0);
  readonly specialReady = input(false);
  /** team against team (arena): no waves, and no Blade Trace */
  readonly duel = input(false);
  readonly actionsLocked = input(false);
  /** an enemy is casting something a ready interrupter can cut */
  readonly alert = input(false);
  readonly running = input(true);
  readonly nightmare = input(false);

  readonly ult = output<number>();
  readonly skill = output<{ id: number; slot: 'skill' | 'skill2' }>();
  readonly modeChange = output<{ id: number; slot: SkillMode }>();
  readonly auto = output<void>();
  readonly speedCycle = output<void>();
  readonly menu = output<void>();
  readonly special = output<void>();

  readonly clock = computed(() => {
    const s = Math.max(0, Math.ceil(this.timeLeft()));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  });
  /** marker position on the wave track (0–100) */
  readonly trackPct = computed(() => {
    if (this.survive() || this.duel()) return Math.min(100, Math.max(0, (1 - this.timeLeft() / Math.max(1, this.timeLimit())) * 100));
    const n = this.totalWaves();
    return n > 1 ? (Math.min(this.wave(), n - 1) / (n - 1)) * 100 : 100;
  });
  /** studs for the waves between the first and the last */
  readonly midStuds = computed(() => {
    const n = this.totalWaves();
    return Array.from({ length: Math.max(0, n - 2) }, (_, k) => ({ i: k + 1, left: ((k + 1) / (n - 1)) * 100 }));
  });
  readonly lowTime = computed(() => this.timeLeft() <= 10);

  artOf(heroId?: string): HeroArt | undefined { return heroArt(heroId); }
  skillImg(art: HeroArt | undefined, k: string): string | undefined { return k === 's1' ? art?.s1 : art?.s2; }
  ready(u: UnitView): boolean { return u.alive && u.manaPct >= 100; }
  modeOf(u: UnitView, slot: SkillMode): string { return u.modes?.[slot] ?? 'AUTO'; }
  modeTag(m: string): string { return m === 'RESERVE' ? 'R' : m === 'MANUAL' ? 'M' : m === 'CONDITIONAL' ? 'C' : ''; }
  modeName(m: string): string { return m === 'RESERVE' ? 'เก็บไว้' : m === 'MANUAL' ? 'กดเอง' : m === 'CONDITIONAL' ? 'ตามเงื่อนไข' : 'AUTO'; }
  secs(cd: number): string { return cd < 1 ? cd.toFixed(1) : String(Math.ceil(cd)); }
  /** whole percents: every new value paints the button again */
  sweep(cd: number, max: number): number { return max > 0 ? Math.round(Math.min(100, Math.max(0, (cd / max) * 100))) : 0; }

  /** Shift-click / right-click = cycle the AI mode instead of using it */
  tapSkill(e: MouseEvent, u: UnitView, slot: 'skill' | 'skill2'): void {
    if (e.shiftKey) { this.modeChange.emit({ id: u.id, slot }); return; }
    this.skill.emit({ id: u.id, slot });
  }
  tapUlt(e: MouseEvent, u: UnitView): void {
    if (e.shiftKey) { this.modeChange.emit({ id: u.id, slot: 'ult' }); return; }
    if (this.ready(u) && !this.actionsLocked()) this.ult.emit(u.id);
  }
  cycleMode(e: Event, u: UnitView, slot: SkillMode): void {
    e.preventDefault();
    this.modeChange.emit({ id: u.id, slot });
  }
}
