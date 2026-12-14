import { HERO_BY_ID } from '../../core/data/heroes';
import {
  Component,
  isDevMode,
  computed,
  inject,
  input,
  output,
  signal,
  afterNextRender,
  viewChild,
  ElementRef,
} from '@angular/core';
import { SaveService } from '../../core/services/save.service';
import { DEV_FLAGS } from '../../core/data/dev-flags';
import { Relic, RelicStat } from '../../core/models/artifact';
import {
  RELICS,
  RELIC_CAP,
  KINDS,
  STATS,
  RELIC_STATS,
  relicArt,
  relicValue,
  dustCost,
  essenceCost,
  yieldEssence,
  WISH_CHANCE,
  PITY_LIMIT,
} from '../../core/data/artifacts';
import { changeRelic, emptyVault, fusionTier } from '../../core/rules/artifacts';
@Component({
  selector: 'app-artifact-panel',
  templateUrl: './artifact-panel.html',
  styleUrl: './artifact-panel.scss',
})
export class ArtifactPanel {
  readonly uid = input.required<number>();
  readonly closed = output<void>();
  private save = inject(SaveService);
  private dialog = viewChild.required<ElementRef<HTMLDialogElement>>('panel');
  constructor() {
    afterNextRender(() => this.dialog().nativeElement.showModal());
  }
  readonly defs = RELICS;
  readonly kinds = KINDS;
  readonly stats = STATS;
  readonly labels = RELIC_STATS;
  readonly art = relicArt;
  readonly dust = dustCost;
  readonly cost = essenceCost;
  readonly yield = yieldEssence;
  readonly test = isDevMode() && DEV_FLAGS.bagTestSeed;
  readonly max = RELIC_CAP;
  readonly limit = PITY_LIMIT;
  readonly vault = computed(() => this.save.state().artifacts ?? emptyVault());
  readonly wearer = computed(
    () => HERO_BY_ID[this.save.state().heroes.find((h) => h.uid === this.uid())!.templateId].name,
  );
  readonly worn = computed(() => this.save.state().heroes.find((h) => h.uid === this.uid())?.artifact);
  readonly list = computed(() => {
    const a = this.worn();
    return a ? [a, ...this.vault().bag] : this.vault().bag;
  });
  readonly chosen = signal<number | undefined>(undefined);
  readonly selected = computed(() => this.list().find((a) => a.id === this.chosen()) ?? this.list()[0]);
  readonly fusion = signal(false);
  readonly ids = signal<number[]>([]);
  readonly materials = computed(() => this.vault().bag.filter((a) => this.ids().includes(a.id)));
  readonly tier = computed(() => fusionTier(this.materials()));
  readonly msg = signal('');
  readonly choice = signal<RelicStat | undefined>(undefined);
  readonly confirm = signal<'salvage' | 'fuse' | null>(null);
  readonly chance = computed(() => {
    const v = this.vault(),
      t = this.tier();
    if (!t) return 0;
    const excluded = this.materials()
      .filter((a) => a.stars === 5)
      .map((a) => a.kind);
    if (excluded.includes(v.wish)) return 0;
    return v.pity[t] + 1 >= this.limit[t] || KINDS.every((k) => k === v.wish || excluded.includes(k))
      ? 100
      : WISH_CHANCE[t] * 100;
  });
  chooseStat(event: Event) {
    this.choice.set((event.target as HTMLSelectElement).value as RelicStat);
  }
  line(a: Relic, stat = a.stat) {
    const v = relicValue({ ...a, stat }, stat);
    return RELIC_STATS[stat].label + ' +' + (stat.startsWith('crit') ? +(v * 100).toFixed(1) + '%' : v);
  }
  toggle(value: boolean) {
    this.fusion.set(value);
    this.ids.set([]);
    this.msg.set('');
    this.confirm.set(null);
    this.choice.set(undefined);
  }
  select(a: Relic) {
    this.msg.set('');
    this.confirm.set(null);
    this.choice.set(undefined);
    if (!this.fusion()) {
      this.chosen.set(a.id);
      return;
    }
    if (this.ids().includes(a.id)) {
      this.ids.update((ids) => ids.filter((i) => i !== a.id));
      return;
    }
    if (a.locked || a.pending || a.id === this.worn()?.id || (a.stars < 5 && a.level !== this.max)) {
      this.msg.set('ต้องถอด ปลดล็อก และเสริมพลังให้เต็มก่อน ยกเว้น 5★ ใช้ได้ทุกระดับ');
      return;
    }
    if (this.materials().some((x) => x.stars !== a.stars) || this.tier()) {
      this.msg.set('เลือกวัตถุดิบระดับดาวเดียวกันตามจำนวนที่กำหนด');
      return;
    }
    this.ids.update((ids) => [...ids, a.id]);
  }
  run(act: Parameters<typeof changeRelic>[2]) {
    if ((act.op === 'salvage' || act.op === 'fuse') && this.confirm() !== act.op) {
      this.confirm.set(act.op);
      return;
    }
    const result = changeRelic(this.save.state(), this.uid(), act);
    this.confirm.set(null);
    if (result.error) {
      this.msg.set(result.error);
      return;
    }
    this.save.update(() => result.state);
    if (act.op === 'wish') {
      this.msg.set('');
      return;
    }
    this.toggle(false);
    this.chosen.set(result.selected);
    if (act.op === 'fuse') this.msg.set('ผสมสำเร็จ · ' + RELICS[this.selected().kind].name);
    if (act.op === 'salvage') this.msg.set('ย่อยสำเร็จ');
  }
}
