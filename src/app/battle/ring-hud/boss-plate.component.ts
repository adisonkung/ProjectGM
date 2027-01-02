import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { bossCast, CastView, percent } from '../cast-bar/cast-bar.component';

export interface RingBoss {
  name: string;
  hpPct: number;
  hp?: number;
  maxHp?: number;
  phase: string | null;
  final: boolean;
  sealed: boolean;
  broken: boolean;
  enraged: boolean;
  cast?: CastView;
  barrageLane?: number;
  /** the team of another player, not one foe */
  team?: boolean;
}

@Component({
  selector: 'app-boss-plate',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DecimalPipe],
  templateUrl: './boss-plate.component.html',
  styleUrl: './boss-plate.component.scss',
  host: {
    '[class.final]': 'boss().final',
    '[class.enraged]': 'boss().enraged',
  },
})
export class BossPlateComponent {
  readonly boss = input.required<RingBoss>();
  readonly hp = computed(() => percent(this.boss().hpPct));
  readonly hpLabel = computed(() => {
    const p = this.hp();
    return p > 0 && p < 1 ? '<1%' : Math.floor(p) + '%';
  });
  readonly currentHp = computed(() => Math.ceil(this.boss().hp ?? 0));
  readonly lanes = ['บน', 'กลาง', 'ล่าง'];
  readonly skill = computed(() => bossCast(this.boss().cast));
}
