import { ChangeDetectionStrategy, Component, computed, inject, OnDestroy, output } from '@angular/core';
import { dotOn } from '../../core/settings';
import { ChatService } from '../../core/services/chat.service';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';

/** What was said last, on the home page: one look without opening the chat */
@Component({
  selector: 'app-chat-strip',
  imports: [HomeGlyphComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (chat.online()) {
      <button type="button" aria-haspopup="dialog" (click)="go()">
        <app-home-glyph name="chat" [size]="34" />
        @if (chat.latest(); as l) {
          @for (n of [l.line.id]; track n) { <span class="last"><small>{{ l.room === 'guild' ? 'กิลด์' : 'ทุกคน' }} <b>{{ l.line.me ? 'คุณ' : l.line.name || 'เกาะไม่มีชื่อ' }}</b></small><span class="text">{{ l.line.text }}</span></span> }
        } @else { <span class="last"><small><b>แชต</b></small><span class="text">ทักทายผู้เล่นคนอื่น</span></span> }
        @if (waiting(); as n) { <em [attr.aria-label]="n + ' คนส่งข้อความส่วนตัวมา'">{{ n }}</em> } @else if (fresh()) { <i aria-label="มีข้อความใหม่"></i> }
      </button>
    }
  `,
  styleUrl: './chat-strip.component.scss',
})
export class ChatStripComponent implements OnDestroy {
  readonly chat = inject(ChatService);
  readonly open = output<void>();
  readonly waiting = computed(() => (dotOn('chat') ? this.chat.waiting() : 0));
  readonly fresh = computed(() => dotOn('chat') && this.chat.anyUnread());
  constructor() { this.chat.watched.set(true); }
  ngOnDestroy(): void { this.chat.watched.set(false); }
  /** where the sign points to */
  go(): void { this.chat.room.set(this.waiting() ? 'people' : this.chat.latest()?.room ?? 'world'); this.open.emit(); }
}
