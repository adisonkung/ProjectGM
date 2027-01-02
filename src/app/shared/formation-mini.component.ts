import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { HERO_BY_ID } from '../core/data/heroes';
import { heroArt } from '../core/data/hero-art';
import type { UnitSpec } from '../core/models/unit';
import { LANES, SIDE_DEPTH } from '../core/rules/team';
import { SaveService } from '../core/services/save.service';
import { HERO_CLASS_COLORS } from '../pages/heroes/collection-class-colors';
import { smallArt } from '../core/data/small-art';

const ZONES = ['แนวหลัง', 'แนวกลาง', 'แนวหน้า'];

/**
 * The saved formation as a small read-only board (user 2026-11-30, tower "เตรียมออกรบ"): same 3 lanes × 6 depth grid
 * and zone split as the /team archive (back → front, left → right), hero portraits in their cells. Nothing here can
 * be pressed or dragged — the page puts a "จัดทีม" link next to it.
 * With `team` it shows somebody else's line-up, with `mirror` the front stands on the left, as on the other side of a field.
 */
@Component({
  selector: 'app-formation-mini',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="mini" role="img" [attr.aria-label]="summary()">
      <div class="zones" aria-hidden="true">@for (z of zones(); track z; let i = $index) { <span [attr.data-zone]="mirror() ? 2 - i : i">{{ z }}</span> }</div>
      <div class="grid" aria-hidden="true">
        @for (cell of cells(); track $index) {
          <span class="cell" [attr.data-zone]="cell.zone" [class.filled]="!!cell.hero">
            @if (cell.hero; as h) {
              <span class="unit" [style.--cls]="h.color" [title]="h.name + ' · Lv ' + h.level">
                <img [src]="h.portrait" alt="" draggable="false" loading="lazy" />
                <b>{{ h.level }}</b>
              </span>
            }
          </span>
        }
      </div>
    </div>`,
  styles: `
    :host { display: block; pointer-events: none; user-select: none; }
    .mini { display: flex; flex-direction: column; gap: 6px; }
    [data-zone='0'] { --lane: #8ac8bf; } [data-zone='1'] { --lane: #e8c784; } [data-zone='2'] { --lane: #e2a091; }
    .zones { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;
      span { padding-bottom: 3px; text-align: center; font: 600 11px 'Noto Serif Thai', serif; color: #f6ead6;
        border-bottom: 1.5px solid transparent; border-image: linear-gradient(90deg, transparent, var(--lane) 15% 85%, transparent) 1; } }
    .grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 4px; padding: 6px; border-radius: 12px;
      background: radial-gradient(ellipse at 50% 60%, rgba(255, 196, 120, .12), transparent 70%), rgba(10, 8, 6, .45);
      box-shadow: inset 0 0 0 1px rgba(240, 200, 142, .3); transform: perspective(620px) rotateX(10deg); transform-origin: 50% 100%; }
    .cell { position: relative; aspect-ratio: 1; border-radius: 6px;
      background: linear-gradient(150deg, color-mix(in srgb, var(--lane) 18%, rgba(40, 32, 24, .8)), rgba(18, 14, 10, .75));
      box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--lane) 45%, transparent);
      &:nth-child(6n + 3), &:nth-child(6n + 5) { margin-left: 3px; } }
    .unit { position: absolute; inset: 2px; border-radius: 50%; overflow: hidden; box-shadow: 0 0 0 1.5px var(--cls), 0 0 8px color-mix(in srgb, var(--cls) 60%, transparent);
      img { width: 100%; height: 100%; object-fit: cover; object-position: 50% 16%; display: block; }
      b { position: absolute; right: 0; bottom: 0; min-width: 14px; padding: 0 2px; border-radius: 6px; font: 600 9px/12px Kanit, sans-serif; text-align: center;
        color: #2a1d0c; background: #ffe7b0; } }
  `,
})
export class FormationMiniComponent {
  private readonly save = inject(SaveService);
  readonly team = input<readonly UnitSpec[] | null>(null);
  readonly mirror = input(false);
  readonly zones = computed(() => (this.mirror() ? [...ZONES].reverse() : ZONES));
  /** same cell order as the /team archive: lane by lane, back (left) → front (right) */
  readonly cells = computed(() => {
    const team = this.team(), s = this.save.state();
    const at = new Map(team ? team.map(u => [`${u.pos.r},${u.pos.c}`, { id: u.heroId ?? '', level: u.level ?? 1 }]) : s.team.flatMap(t => {
      const own = s.heroes.find(h => h.uid === t.uid);
      return own ? [[`${t.r},${t.c}`, { id: own.templateId, level: own.level }]] as [string, { id: string; level: number }][] : [];
    }));
    return Array.from({ length: LANES * SIDE_DEPTH }, (_, index) => {
      const lane = Math.floor(index / SIDE_DEPTH), shown = index % SIDE_DEPTH, column = this.mirror() ? SIDE_DEPTH - 1 - shown : shown;
      const owned = at.get(`${SIDE_DEPTH - 1 - column},${lane}`);
      const tpl = owned && HERO_BY_ID[owned.id];
      return {
        zone: Math.floor(column / (SIDE_DEPTH / ZONES.length)),
        hero: owned && tpl ? {
          name: tpl.name, level: owned.level, color: HERO_CLASS_COLORS[tpl.cls],
          portrait: smallArt('/' + (heroArt(tpl.id)?.portrait ?? 'portraits/' + tpl.id + '.webp')),
        } : null,
      };
    });
  });
  readonly summary = computed(() => {
    const placed = this.cells().map((c, i) => c.hero ? `${c.hero.name} ${ZONES[c.zone]} แถว ${Math.floor(i / SIDE_DEPTH) + 1}` : '').filter(Boolean);
    return placed.length ? 'ตำแหน่งทีม: ' + placed.join(', ') : 'ยังไม่ได้จัดทีม';
  });
}
