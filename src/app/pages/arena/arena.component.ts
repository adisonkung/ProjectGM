import { A11yModule } from '@angular/cdk/a11y';
import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, HostListener, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { fightAhead } from '../../battle/render/battle-assets';
import { ARENA_FLOOR, ARENA_STAGE, ARENA_TICKETS } from '../../core/data/arena';
import { HERO_BY_ID } from '../../core/data/heroes';
import { face } from '../../core/data/small-art';
import type { ArenaHero } from '../../core/models/arena';
import { nextTier, lineUp, signed, teamPower, tierOf } from '../../core/rules/arena';
import { nextWeek } from '../../core/rules/clock';
import { ArenaService } from '../../core/services/arena.service';
import { SaveService } from '../../core/services/save.service';
import { TeamService } from '../../core/services/team.service';
import { NextArt } from '../../loading/next-art.service';
import { PageLoader } from '../../loading/page-loader.service';
import { FaceComponent } from '../../shared/face.component';
import { FormationMiniComponent } from '../../shared/formation-mini.component';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { ago } from '../../shared/when';
import { HERO_CLASS_COLORS } from '../heroes/collection-class-colors';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { ArenaCrestComponent } from './arena-crest.component';

const num = (n: number): string => n.toLocaleString('en-US');
const same = (a: readonly { uid: number; r: number; c: number }[], b: typeof a): boolean => { const key = (t: typeof a) => t.map(x => `${x.uid}@${x.r},${x.c}`).sort().join(); return key(a) === key(b); };

/** The arena (2 January 2027): teams of other players, defended by themselves. The fight itself is the battle page (`/battle?arena=1`). */
@Component({
  selector: 'app-arena',
  imports: [A11yModule, NgTemplateOutlet, ArenaCrestComponent, CollectionHeaderComponent, FaceComponent, FormationMiniComponent, HomeGlyphComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './arena.component.html',
  styleUrl: './arena.component.scss',
})
export class ArenaComponent {
  readonly arena = inject(ArenaService);
  private readonly save = inject(SaveService);
  private readonly team = inject(TeamService);
  private readonly router = inject(Router);
  readonly floor = ARENA_FLOOR;
  readonly duel = ARENA_STAGE.special!.duel!;
  readonly num = num;
  readonly signed = signed;
  readonly tab = signal<'foes' | 'log'>('foes');
  readonly failed = signal(false);
  readonly said = signal('');

  readonly view = this.arena.view;
  readonly tier = computed(() => tierOf(this.view()?.points ?? 0));
  readonly next = computed(() => {
    const points = this.view()?.points ?? 0, next = nextTier(points);
    return next && { name: next.name, more: next.from - points, pct: 100 * (points - this.tier().from) / (next.from - this.tier().from) };
  });
  readonly prize = computed(() => this.tier().reward.map(r => ({ ...r, glyph: r.id === 'gems' ? 'gem' as const : 'coin' as const })));
  /** "2 วัน 4 ชั่วโมง" until the letters go out */
  readonly weekLeft = computed(() => { const now = this.save.now(), h = Math.max(1, Math.ceil((nextWeek(now) - now) / 3_600_000)), d = Math.floor(h / 24); return d ? `${d} วัน${h % 24 ? ` ${h % 24} ชั่วโมง` : ''}` : `${h} ชั่วโมง`; });
  readonly pips = computed(() => Array.from({ length: ARENA_TICKETS }, (_, i) => i < (this.view()?.left ?? 0)));
  readonly foes = computed(() => (this.view()?.foes ?? []).map(f => ({ ...f, tier: tierOf(f.points) })));
  readonly log = computed(() => { const now = this.save.now(); return (this.view()?.log ?? []).map(f => ({ ...f, when: ago(f.at, now) })); });
  /** lost against somebody while away */
  readonly unanswered = computed(() => this.log().filter(f => f.revenge).length);

  // ---------------------------------------------------------------- who defends
  readonly mine = this.team.units;
  readonly myPower = computed(() => teamPower(this.mine()));
  readonly guard = computed(() => ({ team: lineUp(this.arena.defence()), power: teamPower(this.arena.defence()) }));
  readonly stands = computed(() => {
    const chosen = this.arena.chosen(), sets = this.team.presets().map((p, i) => ({ name: p.name || `ชุดที่ ${i + 1}`, team: p.team, on: !!chosen && same(chosen, p.team) })).filter(p => p.team.length);
    const first = sets.findIndex(p => p.on);
    return [{ name: 'ทีมที่จัดอยู่', team: [], on: !chosen }, ...sets.map((p, i) => ({ ...p, on: i === first })), ...(chosen && first < 0 ? [{ name: 'ทีมที่เลือกไว้เดิม', team: chosen, on: true }] : [])];
  });

  // ---------------------------------------------------------------- before the fight
  readonly bout = computed(() => { const b = this.arena.bout()?.bout; return b && { ...b, power: teamPower(b.rivals), tier: tierOf(b.foe.points) }; });
  /** share of the power that is the player's */
  readonly share = computed(() => { const b = this.bout(), mine = this.myPower(); return b ? Math.round(100 * mine / Math.max(1, mine + b.power)) : 50; });

  constructor() {
    this.arena.bout.set(null);
    inject(PageLoader).hold(this.load());
    const ahead = inject(NextArt);
    effect(() => ahead.soon(fightAhead([...this.mine(), ...(this.arena.bout()?.bout.rivals ?? [])], ARENA_STAGE)));
  }

  async load(): Promise<void> {
    if (!this.arena.online() || !this.arena.unlocked()) return;
    this.failed.set(false);
    if (!(await this.arena.load())) this.failed.set(true);
  }
  async draw(): Promise<void> { this.said.set(await this.arena.draw() ?? ''); }
  async look(foe: string): Promise<void> {
    const why = await this.arena.look(foe);
    this.said.set(why ?? '');
    if (why) void this.load();
  }
  fight(): void { if (this.mine().length && this.view()?.left) void this.router.navigate(['/battle'], { queryParams: { arena: 1, go: 1 } }); }
  @HostListener('document:keydown.escape')
  close(): void { if (this.router.url.startsWith('/arena')) this.arena.bout.set(null); }

  hero(h: ArenaHero): { name: string; face: string | undefined; color: string } { const t = HERO_BY_ID[h.id]; return { name: `${t?.name ?? ''} ${h.star} ดาว เลเวล ${h.level}`, face: face(h.id), color: t ? HERO_CLASS_COLORS[t.cls] : '#9a8e7c' }; }
  key(event: KeyboardEvent): void {
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
    event.preventDefault();
    this.tab.update(t => (t === 'foes' ? 'log' : 'foes'));
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[this.tab() === 'foes' ? 0 : 1]?.focus();
  }
}
