import { Component, input } from '@angular/core';
import { AirshipLayer } from './airship-art';

@Component({
  selector: 'app-airship-preview',
  template: `
    @for (layer of layers(); track $index) {
      @if (layer.shiftY; as shiftY) {
        <svg viewBox="0 -30 480 370" aria-hidden="true">
          <image [attr.href]="layer.src" width="480" height="370" y="-30" [attr.transform]="'translate(0 ' + shiftY + ')'" [style.filter]="layer.filter" />
        </svg>
      } @else {
        <img [src]="layer.src" [style.filter]="layer.filter" alt="" draggable="false" [loading]="loading()" />
      }
    }
  `,
  styles: `
    :host { display: grid; pointer-events: none; }
    img, svg { grid-area: 1 / 1; width: 100%; height: 100%; min-width: 0; min-height: 0; object-fit: contain; }
  `,
  host: { '[attr.role]': 'label() ? "img" : null', '[attr.aria-label]': 'label()' },
})
export class AirshipPreviewComponent {
  readonly layers = input.required<readonly AirshipLayer[]>();
  readonly label = input<string>();
  readonly loading = input<'eager' | 'lazy'>('eager');
}
