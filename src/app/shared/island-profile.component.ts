import { ChangeDetectionStrategy, Component, inject, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AccountService } from '../core/services/account.service';

/**
 * The player's profile (portrait in the gold double frame with corner studs + "SKY ISLAND" + island name) →
 * /account. One component for the home page and the sky island, so a special frame shows the same on both.
 */
@Component({
  selector: 'app-island-profile',
  imports: [RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <a class="profile" routerLink="/account" aria-label="บัญชีและรูปโปรไฟล์" [style.--pf.px]="size()">
      <span class="frame">
        <i class="stud tl"></i><i class="stud tr"></i><i class="stud bl"></i><i class="stud br"></i>
        <span class="well"><img [src]="account.portrait()" alt="รูปโปรไฟล์" /></span>
      </span>
      <span class="who">
        <small><svg width="10" height="10" viewBox="0 0 24 24" aria-hidden="true"><path class="spark" d="M12 0c.6 6.2 5.8 11.4 12 12-6.2.6-11.4 5.8-12 12-.6-6.2-5.8-11.4-12-12C6.2 11.4 11.4 6.2 12 0z" /></svg>SKY ISLAND</small>
        <b>{{ account.islandName() }}</b>
        <i class="rule" aria-hidden="true"></i>
      </span>
    </a>`,
  styles: `
    :host { display: block; }
    .profile { display: flex; align-items: center; gap: calc(var(--pf) * .21); color: inherit; text-decoration: none; }
    .profile:focus-visible { outline: 2px solid #FFA830; outline-offset: 3px; }
    .frame { position: relative; flex: none; width: var(--pf); height: var(--pf); box-shadow: inset 0 0 0 1px rgba(230,200,138,.55); transition: box-shadow .2s; }
    .stud { position: absolute; width: 6px; height: 6px; background: #F3DCA4; box-shadow: 0 0 6px rgba(243,220,164,.8); }
    .tl { left: -3px; top: -3px; } .tr { right: -3px; top: -3px; } .bl { left: -3px; bottom: -3px; } .br { right: -3px; bottom: -3px; }
    .well { position: absolute; inset: calc(var(--pf) * .0625); padding: 2px; background: linear-gradient(135deg, #FFF1CF, #C99A52 45%, #7A5424 70%, #E9CC8C); }
    img { width: 100%; height: 100%; object-fit: cover; display: block; box-shadow: 0 0 0 1px #120D0A; }
    .profile:hover .frame { box-shadow: inset 0 0 0 1px #FFA830, 0 0 18px rgba(255,168,48,.35); }
    .who { display: flex; flex-direction: column; gap: 2px; min-width: 0; text-shadow: 0 1px 3px rgba(0,0,0,.9); }
    small { display: flex; align-items: center; gap: 8px; font: 700 11px 'Rajdhani', 'IBM Plex Sans Thai', sans-serif; letter-spacing: .34em; color: #C9AE7A; }
    .spark { fill: #F3DCA4; }
    b { font: 600 calc(var(--pf) * .25)/1.25 'IBM Plex Sans Thai', sans-serif; color: #F7F1E6; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rule { width: 150px; height: 1px; background: linear-gradient(90deg, #E6C88A, rgba(230,200,138,0)); }
  `,
})
export class IslandProfileComponent {
  readonly account = inject(AccountService);
  /** frame size in px (home 96) */
  readonly size = input(96);
}
