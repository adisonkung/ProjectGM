import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, HostListener, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { IslandProfileComponent } from '../../shared/island-profile.component';
import { HomeBagComponent } from '../home/home-bag.component';
import { LineIconComponent } from '../home/line-icon.component';
import { MissionService } from '../../core/services/mission.service';
import { MailWindowComponent } from '../inbox/mail-window.component';
import { NewsWindowComponent } from '../inbox/news-window.component';
import { CollectionIconComponent } from './collection-icon.component';
import { HomeToolbarComponent } from '../home/home-toolbar.component';

/** optional page-specific currency shown before gems (e.g. summon seals on /gacha) */
export interface HeaderResource { icon: string; label: string; value: string | number; }

@Component({
  selector: 'app-collection-header',
  imports: [A11yModule, RouterLink, IslandProfileComponent, HomeBagComponent, HomeToolbarComponent, LineIconComponent, CollectionIconComponent, MailWindowComponent, NewsWindowComponent],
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
  /** show the player's profile (same as the home page) instead of the page title — the sky island */
  readonly profile = input(false);
  readonly profileSize = input(70);
  /** where the back arrow goes (hero detail → the roster) */
  readonly backLink = input('/home');
  readonly backLabel = input('กลับหน้าหลัก');

  readonly menuOpen = signal(false);
  readonly bagOpen = signal(false);
  readonly notice = signal('');
  /** mailbox / announcements window (user 2026-11-30) */
  readonly panel = signal<'mail' | 'news' | null>(null);
  private readonly missions = inject(MissionService);
  readonly missionsReady = this.missions.ready;
  readonly destinations = [
    { path: '/home', name: 'หน้าหลัก', icon: 'isle' },
    { path: '/team', name: 'จัดทัพ', icon: 'squad' },
    { path: '/gacha', name: 'อัญเชิญ', icon: 'summon' },
    { path: '/armory', name: 'อุปกรณ์', icon: 'gear' },
    { path: '/tower', name: 'ผจญภัย', icon: 'daily' },
    { path: '/missions', name: 'ภารกิจ', icon: 'mission' },
    { path: '/guild', name: 'กิลด์', icon: 'guild' },
    { path: '/account', name: 'ตั้งค่าและบัญชี', icon: 'settings' },
  ];
  soon(): void { this.notice.set('ฟังก์ชันนี้จะเปิดให้ใช้งานเร็ว ๆ นี้'); }
  @HostListener('document:keydown.escape')
  closePanels(): void {
    if (this.panel()) return; // the mail / news window handles its own Esc
    this.menuOpen.set(false); this.bagOpen.set(false); this.notice.set('');
  }
}
