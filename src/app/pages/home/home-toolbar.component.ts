import { ChangeDetectionStrategy, Component, computed, inject, input, output } from '@angular/core';
import { ChatService } from '../../core/services/chat.service';
import { InboxService } from '../../core/services/inbox.service';
import { MissionService } from '../../core/services/mission.service';
import { SaveService } from '../../core/services/save.service';
import { dotOn } from '../../core/settings';
import { formatCurrency } from '../../shared/format-currency';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { HomeIconComponent } from './home-icon.component';
import { menuTiles } from './home-mock';
import { HomeMotionDirective } from './home-motion.directive';

@Component({
  selector: 'app-home-toolbar',
  imports: [HomeGlyphComponent, HomeIconComponent, HomeMotionDirective],
  templateUrl: './home-toolbar.component.html',
  styleUrl: './home-toolbar.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { role: 'group', 'aria-label': 'ทรัพยากรและเมนู' },
})
export class HomeToolbarComponent {
  readonly menuOpen = input(false);
  readonly menuId = input.required<string>();
  readonly menuLabel = input('เปิดเมนู');
  readonly toggleMenu = output<void>();
  readonly openBag = output<void>();
  readonly openPanel = output<'mail' | 'news' | 'chat'>();
  readonly addCurrency = output<void>();

  private readonly save = inject(SaveService);
  readonly chat = inject(ChatService);
  readonly spoken = computed(() => dotOn('chat') && this.chat.anyUnread());
  private readonly missions = inject(MissionService);
  private readonly inbox = inject(InboxService);
  readonly unread = computed(() => (dotOn('mail') ? this.inbox.unread() : 0));
  readonly news = computed(() => dotOn('news') && this.inbox.unreadNews());
  readonly menuBadge = computed(() => menuTiles(this.missions.ready()).filter(tile => tile.badge || tile.dot).length);
  readonly gems = computed(() => formatCurrency(this.save.state().gems));
  readonly gold = computed(() => formatCurrency(this.save.state().gold));
  readonly gemsFull = computed(() => this.save.state().gems.toLocaleString('en-US'));
  readonly goldFull = computed(() => this.save.state().gold.toLocaleString('en-US'));
}
