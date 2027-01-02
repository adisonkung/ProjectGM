import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { GUILD_CRESTS } from '../../core/data/guild';

/** the crest of a guild in lists and forms */
@Component({
  selector: 'app-guild-shield',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { style: 'display: block; flex: none; line-height: 0' },
  template: `<svg [attr.width]="size()" [attr.height]="size() * 1.1" viewBox="0 0 120 132" aria-hidden="true"><path d="M60 4 L112 22 V64 C112 98 88 118 60 128 C32 118 8 98 8 64 V22 Z" [attr.fill]="fill()" stroke="#f3d58e" stroke-width="6" /></svg>`,
})
export class GuildShieldComponent {
  readonly crest = input(0);
  readonly size = input(46);
  readonly fill = computed(() => (GUILD_CRESTS[this.crest()] ?? GUILD_CRESTS[0]).fill);
}
