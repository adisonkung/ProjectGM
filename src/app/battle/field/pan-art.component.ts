import { Component, computed, input } from '@angular/core';
import type { ParallaxPlane } from '../../core/data/backgrounds';

/**
 * Cropped tower layers share one cover scale and bottom anchor. A single painting
 * still uses two full-height copies and a feathered ground mask.
 * Reads `--shift` (camera, world cells) and `--pan-cell` / `--cell` (px per cell) from its ancestors.
 */
@Component({
  selector: 'app-pan-art',
  template: `
    @for (layer of layers(); track layer.name) {
      <div class="strip" [class]="layer.name" [style.--k]="layer.k"
           [style.--top]="layer.top / h()" [style.--fraction]="layer.height / h()">
        @for (t of tiles(); track $index) { <i [style.background-image]="'url(' + layer.src + ')'"></i> }
      </div>
    }
  `,
  styles: `
    :host { position: absolute; inset: 0; overflow: hidden; pointer-events: none; container-type: size;
      --T: max(100cqh, calc(100cqw * var(--ar-h) / var(--ar-w)));
      --W: calc(var(--T) * var(--ar-w) / var(--ar-h)); }
    .strip { position: absolute; left: calc((100cqw - var(--W)) / 2 - var(--W));
      top: calc((100cqh - var(--T)) * var(--ay) + var(--T) * var(--top));
      height: calc(var(--T) * var(--fraction)); display: flex; will-change: transform;
      transform: translateX(calc(var(--shift, 0) * var(--pan-cell, var(--cell, 40px)) * var(--k) * -1)); }
    .strip i { flex: none; width: var(--W); height: 100%; background: center / 100% 100% no-repeat; }
    .strip i:nth-child(odd) { transform: scaleX(-1); }
    /* A pair of mirror tiles repeats exactly. Keep a third tile for the viewport. */
    :host(.layered) .strip {
      --tile: round(up, var(--W), 2px);
      left: calc((100cqw - var(--tile)) / 2);
      transform: translate3d(calc(-1 * mod(var(--shift, 0) * var(--pan-cell, var(--cell, 40px)) * var(--k), 2 * var(--tile))), 0, 0);
    }
    :host(.layered) .strip i { width: var(--tile); transform: none; }
    :host(.layered) .sky i:nth-child(even), :host(.layered) .range i:nth-child(even) { transform: scaleX(-1); }
    :host(:not(.layered)) .ground { -webkit-mask-image: linear-gradient(180deg, transparent calc(var(--cut) * 100% - 2.5%), #000 calc(var(--cut) * 100% + 1.5%));
      mask-image: linear-gradient(180deg, transparent calc(var(--cut) * 100% - 2.5%), #000 calc(var(--cut) * 100% + 1.5%)); }
  `,
  host: { '[class.layered]': '!!planes()', '[style.--ar-w]': 'w()', '[style.--ar-h]': 'h()', '[style.--cut]': 'cut()', '[style.--ay]': 'anchorY()' },
})
export class PanArtComponent {
  readonly src = input.required<string>();
  readonly w = input.required<number>();
  readonly h = input.required<number>();
  /** horizon (0–1 of the picture height): above = slow layer, below = ground layer */
  readonly cut = input(0.5);
  /** vertical anchor of the covering picture (1 = bottom-aligned, 0.6 ≈ `center 60%`) */
  readonly anchorY = input(1);
  readonly planes = input<readonly ParallaxPlane[]>();
  readonly layers = computed(() => this.planes()?.map(p => ({ ...p, src: '/' + p.file })) ?? [
    { name: 'sky', k: .45, src: this.src(), top: 0, height: this.h() },
    { name: 'ground', k: 1, src: this.src(), top: 0, height: this.h() },
  ]);
  readonly tiles = computed(() => this.planes() ? [0, 1, 2] : [0, 1, 2, 3, 4]);
}
