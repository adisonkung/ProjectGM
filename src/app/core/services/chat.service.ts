import { computed, effect, inject, Injectable, linkedSignal, signal, untracked } from '@angular/core';
import type { Chat, ChatFound, ChatLine, ChatMarks, ChatOrder, ChatPeople, ChatPerson, ChatRoom, ErrorCode } from '../../../../server/src/wire';
import { CHAT_LATER, CHAT_QUIET_AFTER, CHAT_SOON } from '../data/chat';
import { chatText } from '../rules/chat';
import { share } from '../rules/save';
import { CloudService } from './cloud.service';
import { SaveService } from './save.service';

/** rooms everybody knows by the same name, and the list of those this player talks to alone */
export type ChatTab = 'world' | 'guild' | 'recruit' | 'people';
type Open = Exclude<ChatTab, 'people'>;
const SEEN = 'eldervane-chat-seen', KEPT = 200;
const SAY: Partial<Record<ErrorCode, string>> = { 'too-many': 'พูดถี่ไป รอสักครู่แล้วส่งใหม่', 'not-allowed': 'ยังพูดในห้องนี้ไม่ได้', 'refused': 'ส่งถึงผู้เล่นคนนี้ไม่ได้' };
const load = (): Record<Open, number> => { const none = { world: 0, guild: 0, recruit: 0 }; try { return { ...none, ...JSON.parse(localStorage.getItem(SEEN) ?? '{}') as object }; } catch { return none; } };
const keep = (v: object): void => { try { localStorage.setItem(SEEN, JSON.stringify(v)); } catch { /* private window */ } };

/** What players say. An open chat asks for new lines every few seconds, a closed one only hears that there are some (`CloudService.chat`). */
@Injectable({ providedIn: 'root' })
export class ChatService {
  private readonly cloud = inject(CloudService);
  private readonly save = inject(SaveService);
  private readonly me = computed(() => this.cloud.player()?.id);

  readonly online = computed(() => !!this.cloud.player());
  /** 'people' = the list, `@<player>` = with one of them */
  readonly room = linkedSignal<string | undefined, ChatRoom | 'people'>({ source: this.me, computation: () => 'world' });
  readonly tab = computed<ChatTab>(() => { const r = this.room(); return r === 'world' || r === 'guild' || r === 'recruit' ? r : 'people'; });
  /** the other one, when two talk alone */
  readonly friend = linkedSignal<string | undefined, ChatPerson | null>({ source: this.me, computation: () => null });
  readonly people = linkedSignal<string | undefined, ChatPeople | null>({ source: this.me, computation: () => null });
  readonly guild = computed(() => this.save.state().guild ?? null);
  /** lines by room. Another player or another guild is another room */
  private readonly all = signal<Record<string, ChatLine[]>>({});
  private keyOf(room: ChatRoom | 'people'): string { return `${this.me()}/${room === 'guild' ? 'g' + this.guild()?.id : room}`; }
  private readonly key = computed(() => this.keyOf(this.room()));
  readonly lines = computed(() => this.all()[this.key()] ?? []);
  /** false until the room has answered once */
  readonly known = computed(() => this.key() in this.all());
  readonly mutedUntil = signal<number | null>(null);
  readonly failed = signal(false);
  readonly sending = signal(false);

  /** up to which line each room was read. With whom something is waiting the server knows */
  private readonly seen = signal(load());
  readonly unread = computed<Record<ChatTab, boolean>>(() => { const at = this.cloud.chat(), seen = this.seen(); return { world: at.world > seen.world, guild: !!this.guild() && at.guild > seen.guild, recruit: at.recruit > seen.recruit, people: at.waiting > 0 }; });
  readonly waiting = computed(() => this.cloud.chat().waiting);
  /** the sign on the button: not for the room where guilds look for players */
  readonly anyUnread = computed(() => this.unread().world || this.unread().guild || this.unread().people);

  /** the newest line of the two big rooms, for the strip on the home page */
  readonly latest = computed<{ room: 'world' | 'guild'; line: ChatLine } | null>(() => {
    const [world, guild] = (['world', 'guild'] as const).map(room => ({ room, line: this.all()[this.keyOf(room)]?.at(-1) }));
    const last = (guild.line?.id ?? 0) > (world.line?.id ?? 0) ? guild : world;
    return last.line ? { room: last.room, line: last.line } : null;
  });
  /** somebody shows `latest`: fetch the new lines of both rooms whenever there are some */
  readonly watched = signal(false);
  /** a page wants the chat to open (`talkTo`): whoever holds the window opens it */
  readonly wanted = signal(false);

  private timer: ReturnType<typeof setTimeout> | undefined;
  private readonly shown = signal(false);
  private busy: Promise<void> | null = null;
  constructor() {
    // while it is open: at once for another room, and again and again after that
    effect(() => { clearTimeout(this.timer); if (this.shown() && this.online()) { this.key(); untracked(() => void this.look()); } });
    effect(() => {
      if (!this.watched() || this.shown() || !this.online()) return;
      const at = this.cloud.chat(), guild = this.guild();
      untracked(() => { for (const room of ['world', 'guild'] as const) if ((room === 'world' || guild) && at[room] > this.after(this.keyOf(room))) void this.fetch(room); });
    });
  }
  open(): void { this.wanted.set(false); this.shown.set(true); }
  close(): void { this.shown.set(false); clearTimeout(this.timer); }
  /** alone with this player, from wherever their name stands */
  talkTo(p: ChatPerson): void { this.friend.set({ who: p.who, name: p.name, look: p.look, guild: p.guild }); this.room.set(`@${p.who}`); this.wanted.set(true); }

  private async look(): Promise<void> {
    clearTimeout(this.timer);
    if (!document.hidden && !(this.room() === 'guild' && !this.guild())) await (this.busy ??= this.ask().finally(() => (this.busy = null)));
    if (!this.shown()) return;
    const last = this.room() === 'people' ? 0 : this.lines().at(-1)?.at ?? 0;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => void this.look(), this.save.now() - last < CHAT_QUIET_AFTER ? CHAT_SOON : CHAT_LATER);
  }
  private after(key: string): number { return this.all()[key]?.at(-1)?.id ?? 0; }
  private async ask(): Promise<void> {
    const room = this.room();
    if (room !== 'people') return this.fetch(room);
    const r = await this.cloud.talk<ChatPeople>('GET', 'chat/people', undefined, true);
    this.failed.set(r.status !== 200);
    if (r.status === 200 && r.body) this.people.set(share(this.people(), r.body));
  }
  private async fetch(room: ChatRoom): Promise<void> {
    const key = this.keyOf(room), r = await this.cloud.talk<Chat>('GET', `chat?room=${room}&after=${this.after(key)}`, undefined, true);
    this.failed.set(r.status !== 200);
    if (r.status === 200 && r.body) this.take(room, key, r.body);
  }
  private take(room: ChatRoom, key: string, got: Chat): void {
    this.mutedUntil.set(got.mutedUntil);
    this.cloud.chat.update(c => share(c, got.marks));
    const old = this.all()[key], had = new Set(old?.map(l => l.id)), gone = new Set(got.gone), fresh = got.lines.filter(l => !had.has(l.id));
    if (!old || fresh.length || old.some(l => gone.has(l.id))) this.all.update(a => ({ ...a, [key]: [...(old ?? []), ...fresh].filter(l => !gone.has(l.id)).sort((a, b) => a.id - b.id).slice(-KEPT) }));
    if (!this.shown() || room !== this.room() || !(room === 'world' || room === 'guild' || room === 'recruit')) return;
    const last = Math.max(this.after(key), got.marks[room]);   // also past a line this player does not get to see
    if (last > this.seen()[room]) { this.seen.update(s => ({ ...s, [room]: last })); keep(this.seen()); }
  }

  /** null = said, else why not */
  async say(text: string): Promise<string | null> {
    const line = chatText(text), room = this.room();
    return line && room !== 'people' ? this.send(room, { do: 'say', room, text: line, after: this.after(this.key()) }) : null;
  }
  /** the admin gets to see this line */
  async flag(id: number): Promise<string | null> { const room = this.room(); return room === 'people' ? null : this.send(room, { do: 'flag', room, id, after: this.after(this.key()) }); }
  private async send(room: ChatRoom, order: ChatOrder): Promise<string | null> {
    if (this.sending()) return 'กำลังส่งข้อความก่อนหน้า';
    this.sending.set(true);
    const key = this.keyOf(room);
    try {
      const r = await this.cloud.talk<Chat>('POST', 'chat', order, true);
      if (r.status === 200 && r.body) { this.take(room, key, r.body); return null; }
      if (r.body?.error === 'muted') { void this.look(); return 'แอดมินพักการพูดของคุณไว้ชั่วคราว'; }
      if (r.body?.error === 'gone') return order.do === 'flag' ? 'ข้อความนี้ไม่อยู่แล้ว' : 'ไม่พบผู้เล่นคนนี้แล้ว';
      return SAY[r.body?.error ?? 'server'] ?? 'ส่งไม่ได้ ลองใหม่อีกครั้ง';
    } finally { this.sending.set(false); }
  }

  /** nothing of them any more, in no room, and they cannot write to this player. false = no answer */
  async block(who: string, on = true): Promise<boolean> {
    const r = await this.cloud.talk<ChatPeople>('POST', 'chat', { do: on ? 'block' : 'unblock', who } satisfies ChatOrder, true);
    if (r.status !== 200 || !r.body) return false;
    this.people.set(r.body);
    // what they said is fetched again once they are heard again
    this.all.update(a => (on ? Object.fromEntries(Object.entries(a).map(([k, l]) => [k, l.filter(x => x.who !== who)])) : {}));
    if (this.room() === `@${who}`) this.room.set('people');
    return true;
  }
  /** by a part of the name, or without one those who are around. null = no answer */
  async find(name: string): Promise<ChatPerson[] | null> {
    const r = await this.cloud.talk<ChatFound>('GET', 'chat/find?name=' + encodeURIComponent(name.trim().slice(0, 40)), undefined, true);
    return r.status === 200 && r.body ? r.body.found : null;
  }
}
