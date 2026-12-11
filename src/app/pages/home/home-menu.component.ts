import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, ElementRef, inject, input, OnDestroy, OnInit, output } from '@angular/core';
import { Router } from '@angular/router';
import { MissionService } from '../../core/services/mission.service';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { HomeIconComponent } from './home-icon.component';
import { MENU_TILES, MenuTile, WORLD_BOSS, withMissionBadge } from './home-mock';
import { HomeMotionDirective } from './home-motion.directive';

/**
 * The quick menu panel (world boss + 8 tiles) — one component for Home and every page header (user 2026-12-11:
 * the other pages showed a plain list, and on some it sat behind the page so it could not be used or closed).
 * `detached` (default) moves the host to <body>: a fixed layer above every page stacking context, at real size
 * (undoes html.ui-zoom). Home keeps it on its scaled board (`detached` false).
 */
@Component({
  selector: 'app-home-menu',
  imports: [A11yModule, HomeGlyphComponent, HomeIconComponent, HomeMotionDirective],
  templateUrl: './home-menu.component.html',
  styleUrl: './home-menu.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.detached]': 'detached()' },
})
export class HomeMenuComponent implements OnInit, OnDestroy {
  readonly menuId = input('quick-menu');
  readonly detached = input(true);
  readonly closed = output<void>();
  /** the banner tile — Home opens its picker, other pages go to Home */
  readonly banners = output<void>();
  /** a tile with no page yet */
  readonly soon = output<void>();

  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly router = inject(Router);
  private readonly missions = inject(MissionService);
  readonly tiles = computed<MenuTile[]>(() => withMissionBadge(MENU_TILES, this.missions.ready()));
  readonly boss = WORLD_BOSS;

  ngOnInit(): void {
    if (this.detached() && typeof document !== 'undefined') document.body.appendChild(this.host.nativeElement);
  }
  ngOnDestroy(): void {
    if (this.detached()) this.host.nativeElement.remove();
  }

  tile(t: MenuTile): void {
    if (t.action === 'banners') { this.banners.emit(); return; }
    if (t.route) { this.closed.emit(); void this.router.navigateByUrl(t.route); return; }
    this.soon.emit();
  }
}
