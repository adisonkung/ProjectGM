import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, effect, HostListener, inject, input, output, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { ChatService } from '../../core/services/chat.service';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { IslandProfileComponent } from '../../shared/island-profile.component';
import { HomeBagComponent } from '../home/home-bag.component';
import { HomeMenuComponent } from '../home/home-menu.component';
import { ChatWindowComponent } from '../chat/chat-window.component';
import { MailWindowComponent } from '../inbox/mail-window.component';
import { NewsWindowComponent } from '../inbox/news-window.component';
import { CollectionIconComponent } from './collection-icon.component';
import { HomeToolbarComponent } from '../home/home-toolbar.component';

/** optional page-specific currency shown before gems (e.g. summon seals on /gacha) */
export interface HeaderResource { icon: string; label: string; value: string | number; /** what its + button does (addExtra); without it there is none */ add?: string }

@Component({
  selector: 'app-collection-header',
  imports: [A11yModule, HomeGlyphComponent, RouterLink, IslandProfileComponent, HomeBagComponent, HomeToolbarComponent, HomeMenuComponent, CollectionIconComponent, ChatWindowComponent, MailWindowComponent, NewsWindowComponent],
  templateUrl: './collection-header.component.html',
  styleUrl: './collection-header.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CollectionHeaderComponent {
  readonly toolbarOnly = input(false);
  readonly heading = input('');
  readonly subtitle = input('');
  readonly headingId = input('');
  readonly extra = input<HeaderResource | null>(null);
  readonly addExtra = output<void>();
  /** show the player's profile (same as the home page) instead of the page title — the sky island */
  readonly profile = input(false);
  readonly profileSize = input(70);
  /** where the back arrow goes (hero detail → the roster) */
  readonly backLink = input('/home');
  readonly backLabel = input('กลับหน้าหลัก');

  readonly menuOpen = signal(false);
  readonly bagOpen = signal(false);
  /** mailbox / announcements window (user 2026-11-30) */
  readonly panel = signal<'mail' | 'news' | 'chat' | null>(null);
  private readonly chat = inject(ChatService);
  /** somebody on the page wants to talk to a player */
  private readonly called = effect(() => { if (this.chat.wanted()) this.panel.set('chat'); });
  private readonly router = inject(Router);
  /** the banner tile: the picker lives on Home */
  goBanners(): void { this.menuOpen.set(false); void this.router.navigateByUrl('/home?banners=1'); }
  @HostListener('document:keydown.escape')
  closePanels(): void {
    if (this.panel()) return; // the mail / news window handles its own Esc
    this.menuOpen.set(false); this.bagOpen.set(false);
  }
}
