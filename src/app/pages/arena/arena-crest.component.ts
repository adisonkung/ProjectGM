import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { ARENA_TIERS } from '../../core/data/arena';
import type { ArenaTier } from '../../core/models/arena';

let made = 0;
/** The shield of a tier: its metal, two swords, and one stud for every tier reached. */
@Component({
  selector: 'app-arena-crest',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true', '[style.--crest.px]': 'size()', '[style.--metal]': 'tier().color' },
  template: `
    <svg viewBox="0 0 120 132">
      <defs>
        <linearGradient [attr.id]="id + 'm'" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" /><stop offset=".3" stop-color="var(--metal)" /><stop offset=".62" stop-color="var(--dark)" /><stop offset=".82" stop-color="var(--metal)" /><stop offset="1" stop-color="var(--dark)" /></linearGradient>
        <radialGradient [attr.id]="id + 'e'" cx=".5" cy=".36" r=".7"><stop offset="0" stop-color="var(--heart)" /><stop offset="1" stop-color="#120c09" /></radialGradient>
      </defs>
      <path d="M60 3 74 12 113 15 C112 62 104 98 60 129 16 98 8 62 7 15L46 12Z" [attr.fill]="'url(#' + id + 'm)'" />
      <path d="M60 14 71 21 103 24 C102 62 94 92 60 117 26 92 18 62 17 24L49 21Z" [attr.fill]="'url(#' + id + 'e)'" stroke="#0f0b09" stroke-width="1.5" />
      @for (x of studs(); track $index) { <path [attr.transform]="'translate(' + x.x + ' ' + x.y + ')'" d="M0-6 1.6-1.6 6 0 1.6 1.6 0 6-1.6 1.6-6 0-1.6-1.6Z" fill="#fff8e6" stroke="var(--dark)" stroke-width=".6" /> }
    </svg>
    <img src="ui/home-k7/glyphs/arena.webp" alt="" />`,
  styles: `
    :host { --dark: color-mix(in srgb, var(--metal) 32%, #120c09); --heart: color-mix(in srgb, var(--metal) 46%, #1e140e); position: relative; flex: none; display: block; width: var(--crest); aspect-ratio: 120 / 132; }
    svg { display: block; width: 100%; height: 100%; }
    img { position: absolute; left: 22%; top: 20%; width: 56%; filter: drop-shadow(0 2px 3px rgba(0, 0, 0, .6)); }
  `,
})
export class ArenaCrestComponent {
  readonly tier = input.required<ArenaTier>();
  readonly size = input(64);
  readonly id = `crest${++made}`;
  readonly studs = computed(() => {
    const n = ARENA_TIERS.findIndex(t => t.id === this.tier().id) + 1;
    return Array.from({ length: n }, (_, i) => { const k = i - (n - 1) / 2; return { x: 60 + k * 11.5, y: 101 - k * k * 2.2 }; });
  });
}
