import { ChangeDetectionStrategy, Component, computed, ElementRef, inject, input, output, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CLASS_NAME } from '../../core/data/classes';
import { HEROES } from '../../core/data/heroes';
import { heroArt } from '../../core/data/hero-art';
import { DUPLICATE_MEMORY, GACHA, GACHA_MAX_STAR, MAX_STAR, MAXED_DUPLICATE_TO_UNIVERSAL, STAR_UP_COST } from '../../core/data/stars';
import { SUMMON_SEALS, SUMMON_SEAL_COST } from '../../core/data/summon-seals';
import { universalMemoryOf } from '../../core/rules/stars';
import { SaveService } from '../../core/services/save.service';
import { CitadelIconComponent } from '../../shared/citadel-icon.component';
import { HeroStarsComponent } from '../../shared/hero-stars.component';
import { IconComponent } from '../../shared/icon.component';

const chapters = [
  { id: 'rates', name: 'อัตราอัญเชิญ' },
  { id: 'pool', name: 'รายชื่อฮีโร่' },
  { id: 'memory', name: 'ความทรงจำ' },
] as const;
export type GuideSection = typeof chapters[number]['id'];

// Use the same base rarity pools as pull(). Guarantees apply to draws, never to one specific hero.
const rates = Object.entries(GACHA.rates).map(([key, rate]) => {
  const star = Number(key);
  return { star, pct: Math.round(rate * 10000) / 100, count: HEROES.filter(h => h.star === star).length };
}).sort((a, b) => b.star - a.star);
const heroes = HEROES.map(h => ({
  ...h, portrait: heroArt(h.id)?.portrait, className: CLASS_NAME[h.cls],
  search: [h.name, h.id, CLASS_NAME[h.cls]].join(' ').toLowerCase(),
}));

@Component({
  selector: 'app-summon-guide',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CitadelIconComponent, HeroStarsComponent, IconComponent, RouterLink],
  templateUrl: './summon-guide.component.html',
  styleUrls: ['./summon-guide.component.scss', './summon-chapters.scss'],
})
export class SummonGuideComponent {
  readonly section = input.required<GuideSection>();
  readonly free = input.required<boolean>();
  readonly pity = input.required<number>();
  readonly navigate = output<GuideSection>();
  readonly dismiss = output<void>();
  private readonly save = inject(SaveService);
  private readonly gallery = viewChild<ElementRef<HTMLElement>>('gallery');
  private readonly navigation = viewChild.required<ElementRef<HTMLElement>>('navigation');
  readonly chapters = chapters;
  readonly rates = rates;
  readonly rules = GACHA;
  readonly highest = GACHA_MAX_STAR;
  readonly maxStar = MAX_STAR;
  readonly costs = SUMMON_SEAL_COST;
  readonly page = SUMMON_SEALS.standard;
  readonly total = heroes.length;
  readonly classes = Object.entries(CLASS_NAME);
  readonly query = signal('');
  readonly rarity = signal(0);
  readonly role = signal('');
  readonly selected = signal('');
  readonly visible = computed(() => {
    const q = this.query().trim().toLowerCase();
    return heroes.filter(h => (!this.rarity() || h.star === this.rarity()) &&
      (!this.role() || h.cls === this.role()) && h.search.includes(q));
  });
  readonly hero = computed(() => this.visible().find(h => h.id === this.selected()) ?? this.visible().at(0));
  readonly owned = computed(() => this.save.state().heroes.some(h => h.templateId === this.hero()?.id));
  readonly universal = computed(() => universalMemoryOf(this.save.state()));
  readonly duplicates = DUPLICATE_MEMORY;
  readonly base = signal(GACHA_MAX_STAR);
  readonly upgrades = computed(() => Object.entries(STAR_UP_COST)
    .filter(([from]) => +from >= this.base())
    .map(([from, cost]) => ({ to: +from + 1, cost })));
  readonly required = computed(() => this.upgrades().reduce((sum, step) => sum + step.cost, 0));
  readonly converted = computed(() => Math.floor(DUPLICATE_MEMORY[this.base()] * MAXED_DUPLICATE_TO_UNIVERSAL));

  filter(star: number, role = this.role(), query = this.query()): void {
    this.rarity.set(star);
    this.role.set(role);
    this.query.set(query);
    this.selected.set('');
    this.gallery()?.nativeElement.scrollTo(0, 0);
  }

  showTier(star: number): void {
    this.filter(star, '', '');
    this.navigate.emit('pool');
    this.navigation().nativeElement.querySelector<HTMLButtonElement>('[data-section="pool"]')?.focus();
  }
}
