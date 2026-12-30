import { Component, computed, input } from '@angular/core';
import { MAX_STAR } from '../core/data/stars';
import { HERO_STAR_EMPTY, HERO_STAR_LIT } from './hero-star-art';
import { touchDevice } from './touch-device';

@Component({
  selector: 'app-awakened-star',
  standalone: true,
  host: {
    'aria-hidden': 'true',
    '[style.--accent-delay]': "index() * 320 + 'ms'",
  },
  template: `
    <span class="aura"></span>
    <img [src]="art" alt="" />
    <span class="sheen"></span>
    <span class="glint"></span>
  `,
  styleUrl: './awakened-star.component.scss',
})
export class AwakenedStarComponent {
  readonly index = input.required<number>();
  readonly art = HERO_STAR_LIT;
}

/**
 * A row of hero stars. Six stars shimmer: one light runs along the row, on four layers for all six. `rich` gives every star its
 * own aura, sheen and glint instead (five layers and two masks per star): only for one big row, and never on a phone, whose
 * graphics chip changes its drawing target for every mask of every frame.
 */
@Component({
  selector: 'app-hero-stars',
  standalone: true,
  imports: [AwakenedStarComponent],
  host: { role: 'img', '[attr.aria-label]': "count() + ' ดาว'" },
  template: `
    @for (index of slots(); track index) {
      <span class="star-slot" [class.awake]="shimmer()" aria-hidden="true">
        @if (full()) {
          <app-awakened-star [index]="index" />
        } @else {
          <img [src]="index < count() ? litArt : emptyArt" alt="" />
        }
      </span>
    }
    @if (shimmer()) {
      <i class="breath" aria-hidden="true"></i>
      @for (first of runners; track first) { <i class="gleam" [style.--first]="first" aria-hidden="true"></i> }
    }
  `,
  styleUrl: './hero-stars.component.scss',
})
export class HeroStarsComponent {
  readonly count = input.required<number>();
  readonly total = input(0);
  readonly rich = input(false);
  readonly litArt = HERO_STAR_LIT;
  readonly emptyArt = HERO_STAR_EMPTY;
  /** each one lights its star and then the one three places on, so the light runs from star to star */
  readonly runners = [0, 1, 2];
  readonly awakened = computed(() => this.count() >= MAX_STAR);
  readonly full = computed(() => this.awakened() && this.rich() && !touchDevice());
  readonly shimmer = computed(() => this.awakened() && !this.full());
  readonly slots = computed(() => Array.from({ length: Math.max(this.count(), this.total()) }, (_, index) => index));
}
