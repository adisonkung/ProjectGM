import { Component, input } from '@angular/core';

/**
 * One painted battle map that pans with the camera (user 2026-12-06: the scene scrolls along while the party advances
 * between waves). The picture covers its box like `background-size: cover`; to the sides it repeats as mirrored copies
 * (normal / flipped / normal …) so it never shows a seam. Two layers: everything above the horizon (`cut`, sky / trees)
 * moves 0.45 × the camera, the ground below it 1 × (feathered at the horizon) — a light parallax.
 * Reads `--shift` (camera, world cells) and `--pan-cell` / `--cell` (px per cell) from its ancestors.
 */
@Component({
  selector: 'app-pan-art',
  template: `
    @for (layer of layers; track layer.name) {
      <div class="strip" [class]="layer.name" [style.--k]="layer.k">
        @for (t of tiles; track $index) { <i [style.background-image]="'url(' + src() + ')'"></i> }
      </div>
    }
  `,
  styles: `
    :host { position: absolute; inset: 0; overflow: hidden; pointer-events: none; container-type: size;
      --T: max(100cqh, calc(100cqw * var(--ar-h) / var(--ar-w)));
      --W: calc(var(--T) * var(--ar-w) / var(--ar-h)); }
    .strip { position: absolute; left: calc((100cqw - var(--W)) / 2 - var(--W)); top: calc((100cqh - var(--T)) * var(--ay));
      height: var(--T); display: flex; will-change: transform;
      transform: translateX(calc(var(--shift, 0) * var(--pan-cell, var(--cell, 40px)) * var(--k) * -1)); }
    .strip i { flex: none; width: var(--W); height: 100%; background: center / 100% 100% no-repeat; }
    .strip i:nth-child(odd) { transform: scaleX(-1); }
    .ground { -webkit-mask-image: linear-gradient(180deg, transparent calc(var(--cut) * 100% - 2.5%), #000 calc(var(--cut) * 100% + 1.5%));
      mask-image: linear-gradient(180deg, transparent calc(var(--cut) * 100% - 2.5%), #000 calc(var(--cut) * 100% + 1.5%)); }
  `,
  host: { '[style.--ar-w]': 'w()', '[style.--ar-h]': 'h()', '[style.--cut]': 'cut()', '[style.--ay]': 'anchorY()' },
})
export class PanArtComponent {
  readonly src = input.required<string>();
  readonly w = input.required<number>();
  readonly h = input.required<number>();
  /** horizon (0–1 of the picture height): above = slow layer, below = ground layer */
  readonly cut = input(0.5);
  /** vertical anchor of the covering picture (1 = bottom-aligned, 0.6 ≈ `center 60%`) */
  readonly anchorY = input(1);
  readonly layers = [{ name: 'sky', k: 0.45 }, { name: 'ground', k: 1 }];
  /** mirrored copies: one to the left of the centred picture, three to the right (≥ 3 screens of camera travel) */
  readonly tiles = [0, 1, 2, 3, 4];
}
