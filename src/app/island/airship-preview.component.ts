import { Component, computed, input } from '@angular/core';
import { AirshipLayer } from './airship-art';

let nextPreviewId = 0;

function toneRamp(channel: number): string {
  const middle = channel / 255;
  return [middle * 0.28, middle, middle + (1 - middle) * 0.72].join(' ');
}

@Component({
  selector: 'app-airship-preview',
  template: `
    @if (palettes().length) {
      <svg class="paint-defs" width="0" height="0" aria-hidden="true">
        <defs>
          @for (palette of palettes(); track palette.id) {
            <filter [attr.id]="palette.id" x="0%" y="0%" width="100%" height="100%" color-interpolation-filters="sRGB">
              <feColorMatrix type="saturate" values="0" />
              <feComponentTransfer>
                <feFuncR type="table" [attr.tableValues]="palette.red" />
                <feFuncG type="table" [attr.tableValues]="palette.green" />
                <feFuncB type="table" [attr.tableValues]="palette.blue" />
              </feComponentTransfer>
            </filter>
          }
        </defs>
      </svg>
    }
    @for (layer of layers(); track $index) {
      @if (layer.detail; as detail) {
        <svg class="ship-layer" viewBox="0 -30 480 370" aria-hidden="true">
          <defs>
            <mask [attr.id]="detailMaskId($index)" maskUnits="userSpaceOnUse" x="0" y="-30" width="480" height="370" style="mask-type:luminance">
              <image [attr.href]="detail.mask" width="480" height="370" y="-30" />
            </mask>
          </defs>
          <g [attr.transform]="'translate(0 ' + (layer.shiftY ?? 0) + ')'">
            <image [attr.href]="layer.src" width="480" height="370" y="-30" [style.filter]="paintFilter(layer.tint)" />
            <g [attr.mask]="'url(#' + detailMaskId($index) + ')'">
              <image [attr.href]="layer.src" width="480" height="370" y="-30" [style.filter]="paintFilter(detail.tint)" />
            </g>
          </g>
        </svg>
      } @else if (layer.shiftY) {
        <svg class="ship-layer" viewBox="0 -30 480 370" aria-hidden="true">
          <image [attr.href]="layer.src" width="480" height="370" y="-30" [attr.transform]="'translate(0 ' + layer.shiftY + ')'" [style.filter]="paintFilter(layer.tint)" />
        </svg>
      } @else {
        <img class="ship-layer" [src]="layer.src" [style.filter]="paintFilter(layer.tint)" alt="" draggable="false" [loading]="loading()" />
      }
    }
  `,
  styles: `
    :host { display: grid; grid-template: minmax(0, 1fr) / minmax(0, 1fr); pointer-events: none; }
    .ship-layer { grid-area: 1 / 1; width: 100%; height: 100%; min-width: 0; min-height: 0; object-fit: contain; }
    .paint-defs { position: absolute; width: 0; height: 0; }
  `,
  host: { '[attr.role]': 'label() ? "img" : null', '[attr.aria-label]': 'label()' },
})
export class AirshipPreviewComponent {
  readonly layers = input.required<readonly AirshipLayer[]>();
  readonly label = input<string>();
  readonly loading = input<'eager' | 'lazy'>('eager');
  private readonly prefix = 'airship-shade-' + nextPreviewId++;
  readonly palettes = computed(() => {
    const colors = new Set(this.layers().flatMap(layer => [layer.tint, layer.detail?.tint]).filter(color => color !== undefined));
    return [...colors].map(color => {
      const [red, green, blue] = [1, 3, 5].map(index => toneRamp(parseInt(color.slice(index, index + 2), 16)));
      return { id: this.filterId(color), red, green, blue };
    });
  });

  paintFilter(color?: string): string | null {
    return color ? `url(#${this.filterId(color)})` : null;
  }

  detailMaskId(index: number): string { return this.prefix + '-detail-' + index; }

  private filterId(color: string): string { return this.prefix + '-' + color.slice(1); }
}
