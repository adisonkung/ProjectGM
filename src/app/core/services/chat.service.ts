import { computed, effect, inject, Injectable, signal } from '@angular/core';
import type { Chat, ChatLine, ChatMarks, ChatOrder, ChatRoom, ErrorCode } from '../../../../server/src/wire';
import { CHAT_LATER, CHAT_QUIET_AFTER, CHAT_SOON } from '../data/chat';
import { chatText } from '../rules/chat';
import { CloudService } from './cloud.service';
import { SaveService } from './save.service';

const SEEN = 'eldervane-chat-seen', HIDDEN = 'eldervane-chat-hidden', KEPT = 200;
const SAY: Partial<Record<ErrorCode, string>> = { 'too-many': 'พูดถี่ไป รอสักครู่แล้วส่งใหม่', 'not-allowed': 'ยังพูดในห้องนี้ไม่ได้', 'gone': 'ข้อความนี้ไม่อยู่แล้ว' };
const read = <T extends object>(key: string, other: T): T => { try { const v = JSON.parse(localStorage.getItem(key) ?? 'null') as T | null; return v && typeof v === 'object' ? v : other; } catch { return other; } };
const write = (key: string, v: object): void => { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* private window */ } };

/** What players say. An open chat asks for new lines every few seconds, a closed one only hears that there are some (`CloudService.chat`). */
@Injectable({ providedIn: 'root' })
export class ChatService {
  private readonly cloud = inject(CloudService);
  private readonly save = inject(SaveService);

  readonly online = computed(() => !!this.cloud.player());
  readonly room = signal<ChatRoom>('world');
  readonly guild = computed(() => this.save.state().guild ?? null);
  /** lines by room. Another player or another guild is another room */
  private readonly all = signal<Record<string, ChatLine[]>>({});
  private readonly key = computed(() => `${this.cloud.player()?.id}/${this.room() === 'guild' ? this.guild()?.id : 'world'}`);
  /** those this player does not want to read, on this device: who → the name they had */
  readonly hidden = signal(read<Record<string, string>>(HIDDEN, {}));
  readonly lines = computed(() => { const h = this.hidden(); return (this.all()[this.key()] ?? []).filter(l => !h[l.who]); });
  /** false until the room has answered once */
  readonly known = computed(() => this.key() in this.all());
  readonly mutedUntil = signal<number | null>(null);
  readonly failed = signal(false);
  readonly sending = signal(false);

  /** up to which line each room was read */
  private readonly seen = signal(read<ChatMarks>(SEEN, { world: 0, guild: 0 }));
  readonly unread = computed<Record<ChatRoom, boolean>>(() => { const at = this.cloud.chat(), seen = this.seen(); return { world: at.world > seen.world, guild: !!this.guild() && at.guild > seen.guild }; });
  readonly anyUnread = computed(() => this.unread().world || this.unread().guild);

  private timer: ReturnType<typeof setTimeout> | undefined;
  private readonly shown = signal(false);
  private busy: Promise<void> | null = null;
  constructor() {
    // while it is open: at once for another room, and again and again after that
    effect(() => { clearTimeout(this.timer); if (this.shown() && this.online()) { this.key(); void this.look(); } });
  }
  open(): void { this.shown.set(true); }
  close(): void { this.shown.set(false); clearTimeout(this.timer); }

  private async look(): Promise<void> {
    clearTimeout(this.timer);
    if (!document.hidden && !(this.room() === 'guild' && !this.guild())) await (this.busy ??= this.fetch().finally(() => (this.busy = null)));
    if (!this.shown()) return;
    const last = this.lines().at(-1)?.at ?? 0;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => void this.look(), this.save.now() - last < CHAT_QUIET_AFTER ? CHAT_SOON : CHAT_LATER);
  }
  private after(key: string): number { return this.all()[key]?.at(-1)?.id ?? 0; }
  private async fetch(): Promise<void> {
    const room = this.room(), key = this.key();
    const r = await this.cloud.talk<Chat>('GET', `chat?room=${room}&after=${this.after(key)}`, undefined, true);
    this.failed.set(r.status !== 200);
    if (r.status === 200 && r.body) this.take(room, key, r.body);
  }
  private take(room: ChatRoom, key: string, got: Chat): void {
    this.mutedUntil.set(got.mutedUntil);
    const old = this.all()[key], had = new Set(old?.map(l => l.id)), gone = new Set(got.gone), fresh = got.lines.filter(l => !had.has(l.id));
    if (!old || fresh.length || old.some(l => gone.has(l.id))) this.all.update(a => ({ ...a, [key]: [...(old ?? []), ...fresh].filter(l => !gone.has(l.id)).sort((a, b) => a.id - b.id).slice(-KEPT) }));
    const last = this.after(key);
    if (this.shown() && room === this.room() && last > this.seen()[room]) { this.seen.update(s => ({ ...s, [room]: last })); write(SEEN, this.seen()); }
  }

  /** null = said, else why not */
  async say(text: string): Promise<string | null> {
    const line = chatText(text);
    return line ? this.send({ do: 'say', room: this.room(), text: line, after: this.after(this.key()) }) : null;
  }
  /** the admin gets to see this line */
  flag(id: number): Promise<string | null> { return this.send({ do: 'flag', room: this.room(), id, after: this.after(this.key()) }); }
  private async send(order: ChatOrder): Promise<string | null> {
    if (this.sending()) return 'กำลังส่งข้อความก่อนหน้า';
    this.sending.set(true);
    const room = this.room(), key = this.key();
    try {
      const r = await this.cloud.talk<Chat>('POST', 'chat', order, true);
      if (r.status === 200 && r.body) { this.take(room, key, r.body); return null; }
      if (r.body?.error === 'muted') { void this.look(); return 'แอดมินพักการพูดของคุณไว้ชั่วคราว'; }
      return SAY[r.body?.error ?? 'server'] ?? 'ส่งไม่ได้ ลองใหม่อีกครั้ง';
    } finally { this.sending.set(false); }
  }

  hide(who: string, name: string): void { this.hidden.update(h => ({ ...h, [who]: name })); write(HIDDEN, this.hidden()); }
  showAll(): void { this.hidden.set({}); write(HIDDEN, {}); }
}
