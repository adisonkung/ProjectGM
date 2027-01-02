import { A11yModule } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, computed, effect, ElementRef, HostListener, inject, Injector, OnDestroy, output, signal, untracked, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import type { ChatCard, ChatLine, ChatPerson } from '../../../../server/src/wire';
import { CHAT_MAX } from '../../core/data/chat';
import { GUILD_ROLES } from '../../core/data/guild';
import { ChatService, type ChatTab } from '../../core/services/chat.service';
import { SaveService } from '../../core/services/save.service';
import { FaceComponent } from '../../shared/face.component';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { onTop } from '../../shared/on-top';
import { when } from '../../shared/when';
import { ChatGuildComponent } from './chat-guild.component';
import { ChatPeopleComponent } from './chat-people.component';

/** lines of one player that follow each other are one turn */
interface Turn { id: number; who: string; me: boolean; name: string; look: string; guild: string; under: string; at: string; card: ChatCard | null; lines: ChatLine[] }
const PAUSE = 5 * 60_000, LOW = 48;
const ROOMS: Record<ChatTab, { title: string; about: string; say: string; empty: string }> = {
  world: { title: 'ทุกคน', about: 'คุยกับผู้เล่นทุกคนในเกม', say: 'พูดกับทุกคน', empty: 'ยังไม่มีใครพูดในห้องนี้ เริ่มทักทายได้เลย' },
  guild: { title: 'กิลด์', about: 'เห็นเฉพาะสมาชิกกิลด์', say: 'พูดกับกิลด์', empty: 'ยังไม่มีใครพูดในกิลด์ ทักสมาชิกคนอื่นได้เลย' },
  recruit: { title: 'หากิลด์', about: 'ประกาศหากิลด์ หรือชวนคนเข้ากิลด์ของคุณ', say: 'บอกว่ากำลังหากิลด์แบบไหน', empty: 'ยังไม่มีประกาศ เป็นคนแรกได้เลย' },
  people: { title: 'ส่วนตัว', about: 'คุยกันสองคน', say: 'พิมพ์ข้อความ', empty: 'ยังไม่เคยคุยกัน ทักไปได้เลย' },
};

/** The chat (2 January 2027): a small window at the lower left, the page stays in sight beside it. Rooms for everybody, for the guild, for finding one, and two alone. */
@Component({
  selector: 'app-chat-window',
  imports: [A11yModule, ChatGuildComponent, ChatPeopleComponent, FaceComponent, HomeGlyphComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './chat-window.component.html',
  styleUrl: './chat-window.component.scss',
})
export class ChatWindowComponent implements OnDestroy {
  readonly chat = inject(ChatService);
  private readonly save = inject(SaveService);
  private readonly injector = inject(Injector);
  readonly closed = output<void>();
  readonly tabs = (Object.keys(ROOMS) as ChatTab[]).map(id => ({ id, label: ROOMS[id].title }));
  readonly info = computed(() => ROOMS[this.chat.tab()]);

  readonly text = signal('');
  readonly said = signal('');
  /** the line with its buttons open */
  readonly picked = signal<number | null>(null);
  readonly left = computed(() => CHAT_MAX - [...this.text().trim()].length);
  readonly muted = computed(() => { const t = this.chat.mutedUntil(); return t && when(t, this.save.now()); });
  readonly noGuild = computed(() => this.chat.room() === 'guild' && !this.chat.guild());
  /** the other one, while the two talk */
  readonly friend = computed(() => (this.chat.room().startsWith('@') ? this.chat.friend() : null));
  readonly say = computed(() => (this.chat.room() === 'recruit' && this.chat.guild() ? 'ชวนคนเข้ากิลด์ ป้ายกิลด์จะขึ้นให้เอง' : this.info().say));
  readonly turns = computed<Turn[]>(() => {
    const out: Turn[] = [], now = this.save.now(), room = this.chat.room();
    for (const l of this.chat.lines()) {
      const last = out.at(-1);
      if (last && last.who === l.who && l.at - last.lines.at(-1)!.at < PAUSE) { last.lines.push(l); continue; }
      out.push({ id: l.id, who: l.who, me: l.me, name: l.name || 'เกาะไม่มีชื่อ', look: l.look, guild: l.guild, under: room === 'guild' ? GUILD_ROLES[l.role ?? 'MEMBER'] : room === 'world' ? l.guild : '', at: when(l.at, now), card: l.card ?? null, lines: [l] });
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
    onTop();
    effect(() => { this.chat.room(); untracked(() => { this.low = true; this.last = 0; this.below.set(false); this.picked.set(null); }); });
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

  enter(tab: ChatTab): void { this.said.set(''); this.chat.room.set(tab); }
  key(event: KeyboardEvent): void {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const at = (this.tabs.findIndex(t => t.id === this.chat.tab()) + step + this.tabs.length) % this.tabs.length;
    this.enter(this.tabs[at].id);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[at]?.focus();
  }
  async send(event: Event): Promise<void> {
    event.preventDefault();
    const text = this.text();
    if (!text.trim() || this.left() < 0) return;
    const why = await this.chat.say(text);
    this.said.set(why ?? '');
    if (!why && this.text() === text) this.text.set('');
  }
  pick(id: number): void { this.picked.set(this.picked() === id ? null : id); }
  talk(t: Turn): void { this.said.set(''); this.chat.talkTo(t); this.chat.wanted.set(false); }
  async flag(l: ChatLine): Promise<void> { this.picked.set(null); this.said.set(await this.chat.flag(l.id) ?? 'แจ้งแอดมินแล้ว ขอบคุณที่ช่วยดูแล'); }
  async block(p: Pick<ChatPerson, 'who' | 'name'>): Promise<void> { this.picked.set(null); this.said.set(await this.chat.block(p.who) ? `บล็อก ${p.name} แล้ว เลิกบล็อกได้ที่แท็บส่วนตัว` : 'ต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง'); }

  @HostListener('document:keydown.escape')
  close(): void { this.closed.emit(); }
}
