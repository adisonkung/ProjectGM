import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { face, smallArt } from '../core/data/small-art';

/** Another player's portrait in lists. `look` is what the server tells of them: portrait and frame ("aren/wuxia"). */
@Component({
  selector: 'app-face',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[style.--face.px]': 'size()', '[attr.data-frame]': 'frame()' },
  template: '<img [src]="src()" alt="" decoding="async" />',
  styles: `
    :host { --rim: #e6c88a; flex: none; display: block; box-sizing: border-box; width: var(--face); height: var(--face); padding: 2px; border-radius: 50%; background: linear-gradient(135deg, #fff1cf, var(--rim) 45%, #7a5424 75%, var(--rim)); }
    :host([data-frame='wuxia']) { --rim: #58b894; } :host([data-frame='fantasy']) { --rim: #8fb8ff; } :host([data-frame='dark']) { --rim: #b04a5a; }
    img { display: block; width: 100%; height: 100%; border-radius: 50%; object-fit: cover; object-position: 50% 15%; background: #120d0a; }
  `,
})
export class FaceComponent {
  readonly look = input('');
  readonly size = input(48);
  readonly src = computed(() => face(this.look().split('/')[0]) ?? smallArt('ui/eldervane/citadel.webp'));
  readonly frame = computed(() => this.look().split('/')[1] ?? 'default');
}
