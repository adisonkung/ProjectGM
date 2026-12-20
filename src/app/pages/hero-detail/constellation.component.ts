import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { HERO_BY_ID } from '../../core/data/heroes';
import { heroArt } from '../../core/data/hero-art';
import type { StarBuild, StarPage, StarPath } from '../../core/models/constellation';
import type { OwnedHero } from '../../core/models/hero';
import { readConstellation, spent, STAR_PAGES, STAR_PATHS, STAR_POINTS, starBonuses } from '../../core/rules/constellation';
import { RosterService } from '../../core/services/roster.service';

const patterns: Record<StarPath, {
  name: string; glyph: string; nodes: [number, number][]; label: [number, number];
}> = {
  orion: {
    name: 'นายพราน', label: [155, 258],
    glyph: 'M8 9Q38 10 39 40L8 9ZM7 41 41 7M41 17V7H31M6 33l8 8',
    nodes: [[237,198],[178,214],[118,176],[163,147],[213,151],[244,91]],
  },
  draco: {
    name: 'มังกร', label: [445, 258],
    glyph: 'M14 42Q3 23 24 16L13 5 29 11 38 6 35 18 43 26 35 30 27 24Q14 26 18 36L32 33 22 42ZM29 17 32 19',
    nodes: [[363,198],[408,220],[470,191],[405,158],[375,106],[439,128]],
  },
  scutum: {
    name: 'โล่พิทักษ์', label: [155, 351],
    glyph: 'M24 4 41 11 39 28Q35 39 24 44Q13 39 9 28L7 11ZM24 11V36M14 19H34',
    nodes: [[223,393],[153,378],[102,411],[144,465],[206,499],[245,448]],
  },
  cygnus: {
    name: 'หงส์', label: [445, 351],
    glyph: 'M24 42 19 32Q6 27 4 9L20 21 24 5 28 21 44 9Q42 27 29 32ZM9 22 18 27M39 22 30 27',
    nodes: [[377,393],[342,466],[398,441],[458,384],[488,425],[430,483]],
  },
};

const pct = (n: number) => Math.round(n * 10000) / 100 + '%';

export function pathBonus(b: StarBuild, path: StarPath): string {
  const v = starBonuses(b);
  switch (path) {
    case 'orion': return 'พลังตีปกติ +' + pct(v.basic) + ' · โอกาสคริ +' + pct(v.crit);
    case 'draco': return 'สกิลและอัลติ +' + pct(v.skill) + (v.breakPower ? ' · BREAK +' + v.breakPower : ' · BREAK ที่ 2 แต้ม');
    case 'scutum': return 'ดาเมจที่รับ −' + pct(v.guard) + ' · รับฮีล +' + pct(v.received);
    case 'cygnus': return 'ฮีลและโล่ +' + pct(v.support) + ' · คูลดาวน์สกิล −' + pct(v.haste);
  }
}

export function starSummary(hero: OwnedHero): string[] {
  const data = readConstellation(hero.constellation);
  const b = data.pages[data.active];
  return STAR_PATHS.filter(k => b[k]).map(k => patterns[k].name + ' ' + b[k] + ' · ' + pathBonus(b, k));
}

@Component({
  selector: 'app-constellation',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './constellation.component.html',
  styleUrl: './constellation.component.scss',
})
export class ConstellationComponent {
  private readonly roster = inject(RosterService);
  readonly hero = input.required<OwnedHero>();
  readonly title = computed(() => HERO_BY_ID[this.hero().templateId].name);
  readonly portrait = computed(() => heroArt(this.hero().templateId)?.portrait);
  readonly data = computed(() => readConstellation(this.hero().constellation));
  readonly active = computed(() => this.data().active);
  readonly build = computed(() => this.data().pages[this.active()]);
  readonly budget = STAR_POINTS;
  readonly left = computed(() => this.budget - spent(this.build()));
  readonly pages = computed(() => this.data().pages.map((b, i) =>
    ({ label: STAR_PAGES[i], id: i as StarPage, points: spent(b) })));
  readonly paths = computed(() => STAR_PATHS.map(id => {
    const b = this.build(), rank = b[id];
    const chart = patterns[id];
    const next = { ...b, [id]: Math.min(rank + 1, this.budget) };
    return {
      ...chart, id, rank,
      effect: pathBonus(rank ? b : next, id),
      next: pathBonus(next, id),
      points: chart.nodes.join(' '),
      lit: chart.nodes.slice(0, rank).join(' '),
    };
  }));
  readonly marks = Array.from({ length: 12 }, (_, i) => i * 30);
  readonly preview = signal<StarPath | null>(null);
  readonly note = signal('');
  private readonly history = signal<{ uid: number; page: StarPage; build: StarBuild } | null>(null);
  readonly canUndo = computed(() => this.history()?.uid === this.hero().uid && this.history()?.page === this.active());

  switchPage(page: StarPage): void {
    if (this.roster.editStars(this.hero().uid, { page })) {
      this.history.set(null);
      this.note.set('ใช้ชุด ' + STAR_PAGES[page] + ' แล้ว');
    }
  }

  rank(path: StarPath, rank: number): void {
    this.change({ path, rank }, 'ปรับ' + patterns[path].name + ' เป็น ' + rank + ' แต้ม');
  }

  reset(): void {
    this.change({ reset: true }, 'คืนแต้มชุด ' + STAR_PAGES[this.active()] + ' แล้ว');
  }

  private change(edit: { path: StarPath; rank: number } | { reset: true }, message: string): void {
    const uid = this.hero().uid, page = this.active(), build = this.build();
    if (this.roster.editStars(uid, edit)) {
      this.history.set({ uid, page, build });
      this.note.set(message);
    }
  }

  undo(): void {
    const prev = this.history();
    if (!prev || !this.canUndo()) return;
    this.roster.editStars(prev.uid, { restore: prev.build });
    this.history.set(null);
    this.note.set('ย้อนการปรับครั้งล่าสุดแล้ว');
  }
}
