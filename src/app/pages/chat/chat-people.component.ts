import { ChangeDetectionStrategy, Component, computed, inject, OnDestroy, signal } from '@angular/core';
import type { ChatPerson } from '../../../../server/src/wire';
import { ChatService } from '../../core/services/chat.service';
import { SaveService } from '../../core/services/save.service';
import { FaceComponent } from '../../shared/face.component';
import { when } from '../../shared/when';

const PAUSE = 350;

/** With whom this player talks alone, whom they could write to, and whom they do not want to hear. */
@Component({
  selector: 'app-chat-people',
  imports: [FaceComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <input type="search" name="who" autocomplete="off" aria-label="ค้นหาผู้เล่นจากชื่อเกาะ" placeholder="ค้นหาผู้เล่นจากชื่อเกาะ" maxlength="40" [value]="word()" (input)="search($any($event.target).value)" />
    <div class="list">
      @if (!word().trim()) {
        @if (talks().length) {
          <ul aria-label="คุยล่าสุด">
            @for (p of talks(); track p.who) {
              <li><button type="button" class="one" [class.fresh]="p.fresh" (click)="open(p)"><app-face [look]="p.look" [size]="46" /><span class="who"><b>{{ p.name || 'เกาะไม่มีชื่อ' }}</b><small>{{ p.last }}</small></span><span class="when"><time>{{ p.time }}</time>@if (p.fresh) { <i aria-label="ยังไม่ได้อ่าน"></i> }</span></button></li>
            }
          </ul>
        } @else if (chat.people()) { <p class="none">ยังไม่เคยคุยกับใคร เลือกผู้เล่นด้านล่าง หรือแตะข้อความของใครก็ได้ในห้องแชต</p> }
        @else { <p class="none">{{ chat.failed() ? 'ต่อเซิร์ฟเวอร์ไม่ได้ กำลังลองใหม่' : 'กำลังเปิดรายชื่อ' }}</p> }
      }
      @if (others().length) {
        <h3>{{ word().trim() ? 'ผลการค้นหา' : 'ผู้เล่นคนอื่น' }}</h3>
        <ul>@for (p of others(); track p.who) { <li><button type="button" class="one" (click)="open(p)"><app-face [look]="p.look" [size]="46" /><span class="who"><b>{{ p.name }}</b><small>{{ p.guild ? 'กิลด์ ' + p.guild : 'ไม่มีกิลด์' }}</small></span></button></li> }</ul>
      } @else if (word().trim() && found()) { <p class="none">ไม่พบผู้เล่นชื่อนี้</p> }
      @if (!word().trim() && blocked().length) {
        <h3>บล็อกอยู่</h3>
        <ul>@for (p of blocked(); track p.who) { <li class="one"><app-face [look]="p.look" [size]="46" /><span class="who"><b>{{ p.name || 'เกาะไม่มีชื่อ' }}</b></span><button type="button" class="quiet" (click)="chat.block(p.who, false)">เลิกบล็อก</button></li> }</ul>
      }
    </div>
  `,
  styleUrl: './chat-people.component.scss',
})
export class ChatPeopleComponent implements OnDestroy {
  readonly chat = inject(ChatService);
  private readonly save = inject(SaveService);
  readonly word = signal('');
  readonly found = signal<ChatPerson[] | null>(null);
  readonly talks = computed(() => { const now = this.save.now(); return (this.chat.people()?.people ?? []).map(p => ({ ...p, time: when(p.at, now), last: p.text ? (p.me ? 'คุณ: ' : '') + p.text : 'ข้อความถูกลบแล้ว' })); });
  readonly blocked = computed(() => this.chat.people()?.blocked ?? []);
  /** without a word: those who are around and not in the list above */
  readonly others = computed(() => { const had = new Set([...(this.word().trim() ? [] : this.talks()), ...this.blocked()].map(p => p.who)); return (this.found() ?? []).filter(p => !had.has(p.who)); });

  private timer: ReturnType<typeof setTimeout> | undefined;
  constructor() { void this.look(''); }
  ngOnDestroy(): void { clearTimeout(this.timer); }
  search(word: string): void { this.word.set(word); this.found.set(null); clearTimeout(this.timer); this.timer = setTimeout(() => void this.look(word), PAUSE); }
  private async look(word: string): Promise<void> { const found = await this.chat.find(word); if (word === this.word()) this.found.set(found); }
  open(p: ChatPerson): void { this.chat.talkTo(p); this.chat.wanted.set(false); }
}
