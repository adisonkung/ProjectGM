import { Component, input } from '@angular/core';
import { AirshipLayer } from './airship-art';

@Component({
  selector: 'app-airship-preview',
  template: `
    @for (layer of layers(); track layerKey($index, layer)) {
      @if (layer.placement; as p) {
        <svg class="ship-layer" viewBox="0 -30 480 370" aria-hidden="true">
          <image [attr.href]="layer.src" [attr.x]="p.x" [attr.y]="p.y" [attr.width]="p.width" [attr.height]="p.height"
                 [attr.transform]="'rotate(' + p.angle + ' ' + (p.x + p.width / 2) + ' ' + (p.y + p.height / 2) + ')'" />
        </svg>
      } @else if (layer.shiftY) {
        <svg class="ship-layer" viewBox="0 -30 480 370" aria-hidden="true">
          <image [attr.href]="layer.src" width="480" height="370" y="-30"
                 [attr.transform]="'translate(0 ' + layer.shiftY + ')'" />
        </svg>
      } @else {
        <img class="ship-layer" [src]="layer.src" alt="" draggable="false" [loading]="loading()" />
      }
    }
  `,
  styles: `
    :host { display: grid; grid-template: minmax(0, 1fr) / minmax(0, 1fr); pointer-events: none; }
    .ship-layer { grid-area: 1 / 1; width: 100%; height: 100%; min-width: 0; min-height: 0; object-fit: contain; }
  `,
  host: { '[attr.role]': 'label() ? "img" : null', '[attr.aria-label]': 'label()' },
})
export class AirshipPreviewComponent {
  readonly layers = input.required<readonly AirshipLayer[]>();
  readonly label = input<string>();
  readonly loading = input<'eager' | 'lazy'>('eager');

  layerKey(index: number, layer: AirshipLayer): string {
    const p = layer.placement;
    return p ? `${layer.src}:${p.x}:${p.y}:${p.width}` : `${index}:${layer.src}`;
  }
}
