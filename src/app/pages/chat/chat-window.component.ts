import { A11yModule } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, computed, effect, ElementRef, HostListener, inject, Injector, OnDestroy, output, signal, untracked, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import type { ChatLine, ChatRoom } from '../../../../server/src/wire';
import { CHAT_MAX } from '../../core/data/chat';
import { GUILD_ROLES } from '../../core/data/guild';
import { ChatService } from '../../core/services/chat.service';
import { SaveService } from '../../core/services/save.service';
import { FaceComponent } from '../../shared/face.component';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { when } from '../../shared/when';

/** lines of one player that follow each other are one turn */
interface Turn { id: number; who: string; me: boolean; name: string; look: string; under: string; at: string; lines: ChatLine[] }
const PAUSE = 5 * 60_000, LOW = 48;

/** The chat (2 January 2027): a drawer over whatever page is open, with a room for everybody and one for the guild. */
@Component({
  selector: 'app-chat-window',
  imports: [A11yModule, FaceComponent, HomeGlyphComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './chat-window.component.html',
  styleUrl: './chat-window.component.scss',
})
export class ChatWindowComponent implements OnDestroy {
  readonly chat = inject(ChatService);
  private readonly save = inject(SaveService);
  private readonly injector = inject(Injector);
  readonly closed = output<void>();
  readonly max = CHAT_MAX;
  readonly rooms: { id: ChatRoom; label: string }[] = [{ id: 'world', label: 'ทุกคน' }, { id: 'guild', label: 'กิลด์' }];

  readonly text = signal('');
  readonly said = signal('');
  /** the line with its two buttons open */
  readonly picked = signal<number | null>(null);
  readonly left = computed(() => CHAT_MAX - [...this.text().trim()].length);
  readonly muted = computed(() => { const t = this.chat.mutedUntil(); return t && when(t, this.save.now()); });
  readonly noGuild = computed(() => this.chat.room() === 'guild' && !this.chat.guild());
  readonly hiddenCount = computed(() => Object.keys(this.chat.hidden()).length);
  readonly turns = computed<Turn[]>(() => {
    const out: Turn[] = [], now = this.save.now(), guildRoom = this.chat.room() === 'guild';
    for (const l of this.chat.lines()) {
      const last = out.at(-1);
      if (last && last.who === l.who && l.at - last.lines.at(-1)!.at < PAUSE) { last.lines.push(l); continue; }
      out.push({ id: l.id, who: l.who, me: l.me, name: l.name || 'เกาะไม่มีชื่อ', look: l.look, under: guildRoom ? GUILD_ROLES[l.role ?? 'MEMBER'] : l.guild, at: when(l.at, now), lines: [l] });
    }
    return out;
  });

  // ---------------------------------------------------------------- the newest line stays in sight unless the player reads further up
  private readonly scroll = viewChild<ElementRef<HTMLElement>>('scroll');
  readonly below = signal(false);
  private low = true;
  private last = 0;
  constructor() {
    this.chat.open();
    effect(() => {
      const line = this.chat.lines().at(-1), id = line?.id ?? 0;
      untracked(() => {
        if (this.low || line?.me) afterNextRender(() => this.down(), { injector: this.injector }); else if (id > this.last) this.below.set(true);
        this.last = id;
      });
    });
  }
  ngOnDestroy(): void { this.chat.close(); }
  moved(): void { const e = this.scroll()!.nativeElement; this.low = e.scrollHeight - e.scrollTop - e.clientHeight < LOW; if (this.low) this.below.set(false); }
  down(): void { const e = this.scroll()?.nativeElement; if (e) e.scrollTop = e.scrollHeight; this.low = true; this.below.set(false); }

  enter(room: ChatRoom): void { this.low = true; this.last = 0; this.below.set(false); this.picked.set(null); this.said.set(''); this.chat.room.set(room); }
  key(event: KeyboardEvent): void {
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
    event.preventDefault();
    this.enter(this.chat.room() === 'world' ? 'guild' : 'world');
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[this.chat.room() === 'world' ? 0 : 1]?.focus();
  }
  async send(event: Event): Promise<void> {
    event.preventDefault();
    const text = this.text();
    if (!text.trim() || this.left() < 0) return;
    const why = await this.chat.say(text);
    this.said.set(why ?? '');
    if (!why && this.text() === text) this.text.set('');
  }
  async flag(l: ChatLine): Promise<void> { this.picked.set(null); this.said.set(await this.chat.flag(l.id) ?? 'แจ้งแอดมินแล้ว ขอบคุณที่ช่วยดูแล'); }
  hide(l: ChatLine): void { this.picked.set(null); this.chat.hide(l.who, l.name); this.said.set(`ซ่อนข้อความของ ${l.name} แล้ว เฉพาะเครื่องนี้`); }

  @HostListener('document:keydown.escape')
  close(): void { this.closed.emit(); }
}
