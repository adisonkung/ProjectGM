import { RouterLink } from '@angular/router';
import { HeroStarsComponent } from '../../shared/hero-stars.component';
import { combatModifiers } from '../../core/rules/progression';
import { heroStats } from '../../core/rules/stats';
import { STAT_CAPS } from '../../core/data/equipment';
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
import { relic, relicLuck, RelicStep } from '../../core/actions/relics';
import { emptyVault, fusionTier } from '../../core/rules/artifacts';
@Component({
  selector: 'app-artifact-panel',
  imports: [RouterLink, HeroStarsComponent],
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
  readonly tiers = [4, 5] as const;
  readonly vault = computed(() => this.save.state().artifacts ?? emptyVault());
  readonly hero = computed(() => this.save.state().heroes.find((h) => h.uid === this.uid())!);
  readonly wearer = computed(() => HERO_BY_ID[this.hero().templateId].name);
  readonly worn = computed(() => this.hero().artifact);
  readonly stars = signal(0);
  readonly statFilter = signal('');
  readonly caps = STAT_CAPS;
  readonly visible = computed(() =>
    this.list().filter(
      (a) => (!this.stars() || a.stars === this.stars()) && (!this.statFilter() || a.stat === this.statFilter()),
    ),
  );
  filter(stars = 0, stat = '') {
    this.stars.set(stars);
    this.statFilter.set(stat);
    this.confirm.set(null);
    this.msg.set('');
    this.choice.set(undefined);
  }
  readonly comparison = computed(() => {
    const a = this.selected();
    const worn = this.worn();
    if (!a) return [];
    const current = a.id === worn?.id;
    const next = a.pending ? { ...a, stat: a.pending } : current ? this.upgrade(a) : a;
    const previous = a.pending ? a : worn;
    const totals = (artifact?: Relic) => {
      const h = { ...this.hero(), artifact };
      const { hp, atk, def } = heroStats(HERO_BY_ID[h.templateId], h);
      const { critChance, critMultiplier: critDamage } = combatModifiers(h);
      return { hp, atk, def, critChance, critDamage };
    };
    const before = totals(previous),
      after = totals(next);
    return STATS.filter((k) => k === previous?.stat || k === next.stat).map((k) => ({
      label: RELIC_STATS[k].label,
      from: this.format(k, before[k]),
      to: this.format(k, after[k]),
      delta: after[k] - before[k],
    }));
  });
  upgrade(a: Relic) {
    return { ...a, level: Math.min(this.max, a.level + 1) };
  }
  private format(k: RelicStat, value: number) {
    return k.startsWith('crit') ? +(value * 100).toFixed(2) + '%' : String(value);
  }
  readonly conflict = computed(() => {
    const s = this.save.state(),
      a = this.selected();
    if (!a || !s.team.some((t) => t.uid === this.uid())) return '';
    const other = s.heroes.find(
      (h) => h.uid !== this.uid() && h.artifact?.kind === a.kind && s.team.some((t) => t.uid === h.uid),
    );
    return other ? HERO_BY_ID[other.templateId].name : '';
  });
  readonly list = computed(() => {
    const a = this.worn();
    return a ? [a, ...this.vault().bag] : this.vault().bag;
  });
  readonly chosen = signal<number | undefined>(undefined);
  readonly selected = computed(() => this.visible().find((a) => a.id === this.chosen()) ?? this.visible()[0]);
  readonly fusion = signal(false);
  readonly ids = signal<number[]>([]);
  readonly materials = computed(() =>
    this.ids()
      .map((id) => this.vault().bag.find((a) => a.id === id)!)
      .filter(Boolean),
  );
  readonly sockets = computed(() => (this.materials()[0]?.stars === 5 ? [0, 1] : [0, 1, 2]));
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
    return RELIC_STATS[stat].label + ' +' + this.format(stat, v);
  }
  toggle(value: boolean) {
    this.fusion.set(value);
    this.ids.set([]);
    this.msg.set('');
    this.confirm.set(null);
    this.choice.set(undefined);
  }
  blocked(a: Relic) {
    if (!this.fusion() || this.ids().includes(a.id)) return '';
    if (a.id === this.worn()?.id) return 'สวมอยู่';
    if (a.locked) return 'ล็อก';
    if (a.pending) return 'รอเลือกค่า';
    if (a.stars < 5 && a.level !== this.max) return 'ต้อง +' + this.max;
    if (this.materials().some((x) => x.stars !== a.stars)) return 'ต่างระดับ';
    if (this.tier()) return 'ครบแล้ว';
    return '';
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
    if (this.blocked(a)) return;
    this.ids.update((ids) => [...ids, a.id]);
  }
  async run(act: RelicStep): Promise<void> {
    if ((act.op === 'salvage' || act.op === 'fuse') && this.confirm() !== act.op) {
      this.msg.set('');
      this.confirm.set(act.op);
      return;
    }
    const priorEssence = this.vault().essence;
    const order = { uid: this.uid(), act };
    this.confirm.set(null);
    const result = relicLuck(act) ? await this.save.ask(relic, order) : this.save.do(relic, order);
    if (!result || result.error) {
      this.msg.set(result?.error ?? 'เซิร์ฟเวอร์ยังไม่ตอบ ลองใหม่อีกครั้ง');
      return;
    }
    if (act.op === 'wish') {
      this.msg.set('');
      return;
    }
    if (act.op === 'seed' || act.op === 'fuse' || act.op === 'accept') this.filter();
    this.toggle(false);
    this.chosen.set(result.selected);
    if (act.op === 'fuse') this.msg.set('ผสมสำเร็จ · ' + RELICS[this.selected().kind].name);
    if (act.op === 'salvage') this.msg.set('ย่อยสำเร็จ · แก่นวัตถุโบราณ +' + (this.vault().essence - priorEssence));
    if (act.op === 'enhance') this.msg.set('เสริมพลังสำเร็จ +' + this.selected().level);
    if (act.op === 'equip') this.msg.set('สวมใส่ให้' + this.wearer() + 'แล้ว');
  }
}
