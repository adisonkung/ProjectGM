import { computed, DestroyRef, effect, inject, Injectable, InjectionToken, NgZone, signal, untracked } from '@angular/core';
import { type Acted, type Acts, type ChatMarks, type ErrorCode, type Me, type Nonce, ORDERS, type Player, type Post, type SaveBody, type SaveHead, type SignIn, type Taken } from '../../../../server/src/wire';
import { share } from '../rules/save';
import { GoogleService } from './google.service';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

/** checking = no answer yet · off = this server has no accounts: the game plays from the device alone · out = a sign-in is needed · in = signed in ·
 *  away = the server does not answer · stale = the save comes from a newer version of the game than this page */
export type CloudStatus = 'checking' | 'off' | 'out' | 'in' | 'away' | 'stale';
export type CloudSync = 'saved' | 'saving' | 'waiting';

/** who plays here, and which state of their save this page has. 0 = none yet */
interface Link { player: Player; rev: number }
/** status 0 = nobody answered, `body` null = not our backend */
export interface Answer<T> { status: number; body: T | null }

/** this browser has met a server with accounts: from then on a wrong answer is a fault, never a reason to play without one */
const MET = 'eldervane-online';
/** what the player did goes up when nothing happened for QUIET, and at the latest after MOST. What they wait for goes at once */
export const QUIET = 1500, MOST = 6000;
const RETRY = [2000, 5000, 10_000, 20_000, 40_000], PATIENCE = 6000;
const SILENT: ChatMarks = { world: 0, guild: 0, recruit: 0, people: 0, waiting: 0 };
/** how often an open page asks whether it still has its place */
export const LOOK = 15_000;

export const CLOUD_FETCH = new InjectionToken<(path: string, init: RequestInit) => Promise<Response>>('cloud fetch', { providedIn: 'root', factory: () => (path, init) => fetch('/api/' + path, init) });

/**
 * Who plays, and the way to the server (backend: server/), which keeps the save and decides what happens to it. This service fetches
 * the save before the first page opens, carries up what the player does (SaveService.queue) and puts the answers in place.
 * One device at a time: whoever signs in plays, the other device is sent to the title page (`thrown`). Two windows of one browser
 * go together: the server does what both send, one after the other.
 */
@Injectable({ providedIn: 'root' })
export class CloudService {
  private readonly save = inject(SaveService);
  private readonly missions = inject(MissionService);
  private readonly fetch = inject(CLOUD_FETCH);
  private readonly way = inject(GoogleService);
  private readonly zone = inject(NgZone);

  readonly status = signal<CloudStatus>('checking');
  private readonly link = signal<Link | null>(null);
  readonly player = computed(() => this.status() === 'off' ? null : this.link()?.player ?? null);
  readonly sync = signal<CloudSync>('saved');
  readonly savedAt = signal<number | null>(null);
  /** An outage in the middle of a game stops nobody, a start needs the server: the save is there. */
  readonly mayPlay = computed(() => this.status() === 'off' || this.status() === 'in' || (this.status() === 'away' && !!this.link()));
  /** the client ID for signing in with Google. null = this server only knows invite codes */
  readonly google = signal<string | null>(null);
  /** the same player signed in on another device, so this one has to sign in again */
  readonly taken = signal<Taken | null>(null);
  /** how many wait for an answer of this player to join their guild */
  readonly asks = signal(0);
  /** attacks on their arena team this player has not looked at */
  readonly attacks = signal(0);
  /** the last line of each chat room */
  readonly chat = signal<ChatMarks>(SILENT);
  /** that happened in the middle of a game */
  readonly thrown = signal<(Taken & { unsaved: boolean }) | null>(null);
  /** what the player has to know while a page is open: the last changes are not up, a new code is needed, or the page is too old */
  readonly trouble = computed<'unsaved' | 'out' | 'stale' | null>(() => {
    if (!this.link() || this.taken()) return null;
    const s = this.status();
    return s === 'out' || s === 'stale' ? s : this.sync() === 'waiting' ? 'unsaved' : null;
  });

  private first: Promise<void> | null = null;
  private checking: Promise<void> | null = null;
  private since = 0;
  private timer = 0;
  private again = 0;
  private tries = 0;
  /** the state of the letters this page has */
  private posted = 0;
  private writing: Promise<void> | null = null;
  /** the sending that has no answer yet: the first `n` of the queue. It is repeated under the same name until there is one, so it counts once */
  private sending: { tag: string; n: number } | null = null;

  constructor() {
    effect(() => { this.save.queue(); untracked(() => this.changed()); });
    const seen = (): void => {
      if (document.hidden) void this.flush(true);
      else void this.retry();
    }, online = (): void => void this.check();
    // the browser asks "leave this page?" when the last changes would be lost with it
    const leave = (e: Event): void => { if (this.dirty() && this.sync() === 'waiting') e.preventDefault(); };
    const look = this.zone.runOutsideAngular(() => setInterval(() => { if (this.status() === 'in' && !document.hidden) void this.check(); }, LOOK));
    document.addEventListener('visibilitychange', seen);
    window.addEventListener('online', online);
    window.addEventListener('beforeunload', leave);
    inject(DestroyRef).onDestroy(() => {
      document.removeEventListener('visibilitychange', seen);
      window.removeEventListener('online', online);
      window.removeEventListener('beforeunload', leave);
      clearInterval(look); clearTimeout(this.timer); clearTimeout(this.again);
    });
  }

  /** the first answer of the server, with its save in place */
  ready(): Promise<void> { return this.first ??= this.check(); }

  /** ask again who is signed in and where the save stands */
  check(): Promise<void> {
    return this.checking ??= (this.writing ?? Promise.resolve()).then(() => this.ask<Me>('GET', 'me')).then(async r => {
      const accounts = !!r.body?.online;
      if (r.status === 0 || r.status >= 500 || r.status === 429 || (!accounts && met())) { this.away(); return; }
      if (!accounts) { this.save.here.set(true); this.status.set('off'); return; }
      this.google.set(r.body!.google ?? null);
      if (!this.link()) this.empty();
      this.tries = 0;
      if (r.body!.player) { await this.meet(r.body!.player, r.body!.save); this.news(r.body!); }
      else this.out(r.body!.taken ?? null);
    }).finally(() => { this.checking = null; });
  }

  /** With the note of Google when this browser has one. null = signed in, 'need-code' = a new Google account: once more with the invite code */
  async login(code?: string): Promise<ErrorCode | null> {
    const google = this.way.note() ?? undefined, r = await this.ask<Me & { error?: ErrorCode }>('POST', 'login', { code, google } satisfies SignIn);
    if (r.status !== 200 || !r.body?.player) { if (r.body?.error === 'bad-google') this.way.drop(); return r.body?.error ?? 'server'; }
    await this.meet(r.body.player, r.body.save);
    this.news(r.body);
    return null;
  }

  /** off to Google: this page closes. An answer means that it did not */
  async toGoogle(invite: string): Promise<ErrorCode | null> {
    const r = await this.ask<Nonce & { error?: ErrorCode }>('POST', 'google', {}), client = this.google();
    if (r.status !== 200 || !r.body?.nonce || !client) return r.body?.error ?? 'server';
    this.way.go(client, r.body.nonce, invite);
    return null;
  }

  /** false = the server did not take the last changes, so nothing was done */
  async logout(): Promise<boolean> {
    await this.flush();
    if (this.dirty()) return false;
    const gone = (await this.ask('POST', 'logout', {})).status === 200;
    await this.checking;   // an answer from before must not sign this page in again
    if (!gone) return false;
    this.link.set(null);
    this.empty();
    this.status.set('out');
    return true;
  }

  private out(taken: Taken | null): void {
    this.taken.set(taken);
    this.status.set('out');
    if (!taken || !this.link() || this.thrown()) return;
    this.thrown.set({ ...taken, unsaved: this.dirty() });
  }

  /** the place is gone, and so is everything of the player in this page */
  leave(): void {
    if (this.status() !== 'out') return;
    this.link.set(null);
    this.sync.set('saved');
    this.empty();
  }

  /** nobody has signed in on this page: a new game, and nothing on the device */
  private empty(): void {
    try { localStorage.setItem(MET, '1'); } catch { /* private window */ }
    this.sending = null;
    this.posted = 0;
    this.asks.set(0);
    this.attacks.set(0);
    this.chat.set(SILENT);
    this.save.online = false;
    this.save.forget();
    this.save.reset();
  }

  /** what others did: somebody asks to join, a letter came. It is fetched on the side, nobody waits for it */
  private news(me: Me): void {
    if (this.status() !== 'in') return;
    this.asks.set(me.asks ?? 0);
    this.attacks.set(me.arena ?? 0);
    this.chat.update(c => share(c, me.chat ?? SILENT));
    if (me.post && me.post !== this.posted) void this.fetchPost();
  }
  private async fetchPost(): Promise<void> {
    const r = await this.ask<Post>('GET', 'post');
    if (r.status !== 200 || !r.body || this.status() !== 'in') return;
    this.posted = r.body.rev;
    this.save.post.set(share(this.save.post(), { letters: r.body.letters, notices: r.body.notices }));
  }

  /** For what lives between players (guilds, the ranking) and the page that shows it. What was done before goes up first, and what it changed in the save is fetched.
   *  `apart` = it has nothing to do with the save (the chat): neither of both */
  async talk<T>(method: 'GET' | 'POST', path: string, body?: unknown, apart = false): Promise<Answer<T & { error?: ErrorCode }>> {
    if (!apart) await this.flush();
    const r = await this.ask<T & { error?: ErrorCode }>(method, path, body);
    if (r.status === 401 || (body && r.status === 200 && !apart)) await this.check();
    return r;
  }

  // ---------------------------------------------------------------- the save
  private async meet(player: Player, server: SaveHead | null): Promise<void> {
    const old = this.link(), going = old?.player.id === player.id;
    if (old && !going) this.empty();
    this.way.done();
    this.taken.set(null); this.thrown.set(null);
    // what is still on its way brings the save along with its answer. An answer that got lost must not be counted twice
    if (!going || (!this.dirty() && server?.rev !== old!.rev)) { if (!(await this.take(player))) return; }
    else if (player.name !== old!.player.name) this.link.set({ ...old!, player });
    this.save.online = true;
    this.status.set('in');
    this.missions.login();
    if (!this.dirty()) this.sync.set('saved');
    this.changed();
  }

  /** the save of the server as it is now */
  private async take(player: Player): Promise<boolean> {
    const r = await this.ask<SaveBody & { error?: ErrorCode }>('GET', 'save');
    if (r.status === 200 && r.body) return this.put(player, r.body);
    if (r.status === 401) this.out(null); else if (r.body?.error === 'bad-save') this.status.set('stale'); else this.away();
    return false;
  }

  private put(player: Player, got: SaveBody | Acted): boolean {
    if (!this.save.adopt(got.state, got.now, 'outcomes' in got ? got.outcomes : [])) { this.status.set('stale'); return false; }
    this.link.set({ player, rev: got.save.rev });
    this.savedAt.set(got.save.at);
    return true;
  }

  // ---------------------------------------------------------------- sending up what the player does
  private changed(): void {
    if (!this.dirty()) return;
    const urgent = this.save.queue().some(w => w.answer);
    if (this.status() === 'away') { this.sync.set('waiting'); if (urgent) void this.retry(); return; }
    if (this.status() !== 'in') return;
    if (urgent) { void this.flush(); return; }
    const now = Date.now();
    this.since ||= now;
    clearTimeout(this.timer);
    this.zone.runOutsideAngular(() => this.timer = window.setTimeout(() => void this.flush(), Math.max(0, Math.min(QUIET, this.since + MOST - now))));
  }

  /** the button of the notice: ask now instead of waiting for the next try */
  async retry(): Promise<void> { await this.check(); await this.flush(); }

  /** send what is not up there yet */
  async flush(closing = false): Promise<void> {
    await this.checking;
    while (this.writing) await this.writing;
    // everything that is waiting now, which may be more than one sending
    for (let left = this.save.queue().length; left > 0 && this.status() === 'in' && this.dirty();) {
      let sent = 0;
      await (this.writing = this.send(closing).then(n => { sent = n; }).finally(() => { this.writing = null; }));
      if (!sent) return;
      left -= sent;
    }
  }

  /** how many of the waiting actions have their answer now. 0 = none came */
  private async send(closing: boolean): Promise<number> {
    clearTimeout(this.timer); clearTimeout(this.again);
    this.since = 0;
    if (this.sync() !== 'waiting') this.sync.set('saving');
    const { tag, n } = this.sending ??= { tag: newTag(), n: Math.min(this.save.queue().length, ORDERS) }, player = this.link()!.player;
    const r = await this.ask<Acted & { error?: ErrorCode }>('POST', 'act', { tag, list: this.save.queue().slice(0, n).map(w => w.order) } satisfies Acts, closing);
    if (r.status === 200 && r.body) {
      this.sending = null;
      if (!this.put(player, r.body)) return 0;
      this.tries = 0;
      this.sync.set(this.dirty() ? 'saving' : 'saved');
      this.changed();   // what happened meanwhile
      return n;
    }
    if (r.status === 401) { this.sync.set('waiting'); this.out(null); void this.check(); return 0; }   // the next answer says why
    if (r.body?.error === 'bad-save') { this.status.set('stale'); return 0; }
    // it will never be taken: the save as the server has it is what counts
    if (r.status >= 400 && r.status < 500 && r.status !== 429 && r.body) { this.sending = null; this.save.drop(n); if (await this.take(player)) this.sync.set(this.dirty() ? 'saving' : 'saved'); return n; }
    this.sync.set('waiting');
    this.later(() => void this.flush());
    return 0;
  }

  private dirty(): boolean { return !!this.link() && this.save.queue().length > 0; }

  private away(): void {
    if (this.status() === 'off') return;
    this.status.set('away');
    if (this.dirty()) this.sync.set('waiting');
    this.later(() => void this.check());
  }
  private later(run: () => void): void {
    clearTimeout(this.again);
    this.zone.runOutsideAngular(() => this.again = window.setTimeout(run, RETRY[Math.min(this.tries++, RETRY.length - 1)]));
  }

  private async ask<T>(method: string, path: string, body?: unknown, closing = false): Promise<Answer<T>> {
    const text = body === undefined ? undefined : JSON.stringify(body), stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), path === 'me' ? PATIENCE : PATIENCE * 3);
    try {
      const r = await this.fetch(path, { method, credentials: 'same-origin', cache: 'no-store', signal: stop.signal, ...(text === undefined ? {} : { body: text, headers: { 'content-type': 'application/json' } }), ...(closing ? { keepalive: true } : {}) });
      // a host without a backend answers with the game itself
      const json = /^application\/json\b/.test(r.headers.get('content-type') ?? '');
      return { status: r.status, body: json ? await r.json() as T : null };
    } catch { return { status: 0, body: null }; }
    finally { clearTimeout(timer); }
  }
}

const newTag = (): string => [...crypto.getRandomValues(new Uint8Array(12))].map(b => b.toString(16).padStart(2, '0')).join('');
const met = (): boolean => { try { return !!localStorage.getItem(MET); } catch { return false; } };
