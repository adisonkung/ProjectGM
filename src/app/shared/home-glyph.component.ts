import { ChangeDetectionStrategy, Component, computed, input, ViewEncapsulation } from '@angular/core';

export type HomeGlyph = 'gem' | 'report' | 'coin' | 'plus' | 'close' | 'bag' | 'grid'
  | 'arena' | 'daily' | 'banner' | 'isle' | 'spark' | 'chevron'
  | 'news-patch' | 'news-fix' | 'news-emergency' | 'gift' | 'chat';

@Component({
  selector: 'app-home-glyph',
  changeDetection: ChangeDetectionStrategy.OnPush,
  encapsulation: ViewEncapsulation.None,
  host: {
    'aria-hidden': 'true',
    '[attr.data-home-glyph]': 'name()',
    '[style.--glyph-size]': 'size() + "px"',
    '[style.--glyph-mask]': 'mask()',
    '[class.reveal]': 'reveal()',
  },
  template: '<img [src]="src()" alt="" />',
  styles: `
    app-home-glyph {
      position: relative; display: inline-grid; place-items: center; flex: none;
      width: var(--glyph-size); height: var(--glyph-size);
      vertical-align: middle; line-height: 0; pointer-events: none;
    }
    app-home-glyph img { display: block; width: 100%; height: 100%; object-fit: contain; }
    app-home-glyph[data-home-glyph="bag"] { filter: brightness(1.18); }
    app-home-glyph:is([data-home-glyph="gem"], [data-home-glyph="grid"], [data-home-glyph="arena"], [data-home-glyph="news-patch"]) { --glyph-glow: #71c0ff82; }
    app-home-glyph:is([data-home-glyph="daily"], [data-home-glyph="isle"]) { --glyph-glow: #93f2c27a; }
    app-home-glyph::after {
      content: ''; position: absolute; inset: 0; opacity: 0;
      mask: var(--glyph-mask) center / contain no-repeat;
      background: linear-gradient(112deg, transparent 37%, #fff3d8 50%, transparent 63%) 130% 0 / 245% 100% no-repeat;
    }
    app-home-glyph.reveal::after,
    :is(button, a):is(:hover, :focus-visible) app-home-glyph::after {
      animation: home-metal-glint 550ms ease-out both;
    }
    :is(button, a):is(:hover, :focus-visible) app-home-glyph img {
      filter: brightness(1.13) drop-shadow(0 0 4px var(--glyph-glow, #ffd89566));
    }
    :is(button, a):active app-home-glyph img { transform: scale(.91); }
    @keyframes home-metal-glint {
      0% { opacity: 0; background-position: 130% 0; }
      28%, 58% { opacity: .62; }
      100% { opacity: 0; background-position: -28% 0; }
    }
    @media (prefers-reduced-motion: reduce) {
      app-home-glyph::after { animation: none !important; }
      :is(button, a):active app-home-glyph img { transform: none; }
    }
  `,
})
export class HomeGlyphComponent {
  readonly name = input.required<HomeGlyph>();
  readonly size = input(20);
  readonly reveal = input(false);
  readonly src = computed(() => `ui/home-k7/glyphs/${this.name()}.webp`);
  readonly mask = computed(() => `url("${this.src()}")`);
}
