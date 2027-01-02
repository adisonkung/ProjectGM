import { computed, DestroyRef, effect, inject, Injectable, InjectionToken, NgZone, signal, untracked } from '@angular/core';
import type { ErrorCode, Me, Nonce, Player, Pushed, SaveBody, SaveHead, SignIn, Taken } from '../../../../server/src/wire';
import { checksum } from '../rules/account';
import { GoogleService } from './google.service';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

/** checking = no answer yet · off = this server has no accounts: the game plays from the device alone · out = a sign-in is needed · in = signed in ·
 *  away = the server does not answer · stale = the save comes from a newer version of the game than this page */
export type CloudStatus = 'checking' | 'off' | 'out' | 'in' | 'away' | 'stale';
export type CloudSync = 'saved' | 'saving' | 'waiting';

/** What this page knows about the save on the server. `mark` = fingerprint of the save both sides had last, `tag` = the name of its next write. */
interface Link { player: Player; rev: number; mark: string; tag: string }
/** status 0 = nobody answered, `body` null = not our backend */
interface Answer<T> { status: number; body: T | null }

/** this browser has met a server with accounts: from then on a wrong answer is a fault, never a reason to play without one */
const MET = 'eldervane-online';
/** a save goes up when nothing changed for QUIET, and at the latest after MOST */
export const QUIET = 1500, MOST = 6000;
const RETRY = [2000, 5000, 10_000, 20_000, 40_000], PATIENCE = 6000;
/** how often an open page asks whether it still has its place */
export const LOOK = 15_000;
/** the browser refuses a larger request from a page that is closing */
const LAST_WORD = 60_000;

export const CLOUD_FETCH = new InjectionToken<(path: string, init: RequestInit) => Promise<Response>>('cloud fetch', { providedIn: 'root', factory: () => (path, init) => fetch('/api/' + path, init) });

/**
 * Who plays, and their save on the server (backend: server/), the only place it is kept. The game reads and writes SaveService in
 * memory; this service fetches the save before the first page opens and sends it up a moment after every change.
 * One device at a time: whoever signs in plays, the other device is sent to the title page (`thrown`).
 * A save is only ever replaced by one that grew from it. Two windows of one browser can still collide: `clash` asks which save stays.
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
  /** the save of the server, when this page holds another one and both went on */
  readonly clash = signal<SaveHead | null>(null);
  readonly sync = signal<CloudSync>('saved');
  readonly savedAt = signal<number | null>(null);
  /** An outage in the middle of a game stops nobody, a start needs the server: the save is there. */
  readonly mayPlay = computed(() => this.status() === 'off' || this.status() === 'in' || (this.status() === 'away' && !!this.link()));
  /** the client ID for signing in with Google. null = this server only knows invite codes */
  readonly google = signal<string | null>(null);
  /** the same player signed in on another device, so this one has to sign in again */
  readonly taken = signal<Taken | null>(null);
  /** that happened in the middle of a game */
  readonly thrown = signal<(Taken & { unsaved: boolean }) | null>(null);
  /** what the player has to know while a page is open: the last changes are not up, a new code is needed, or the page is too old */
  readonly trouble = computed<'unsaved' | 'out' | 'stale' | null>(() => {
    if (!this.link() || this.clash() || this.taken()) return null;
    const s = this.status();
    return s === 'out' || s === 'stale' ? s : this.sync() === 'waiting' ? 'unsaved' : null;
  });

  private first: Promise<void> | null = null;
  private checking: Promise<void> | null = null;
  private since = 0;
  private timer = 0;
  private again = 0;
  private tries = 0;
  private writing: Promise<void> | null = null;

  constructor() {
    effect(() => { this.save.state(); untracked(() => this.changed()); });
    const seen = (): void => {
      if (document.hidden) void this.flush(true);
      else void this.retry();
    }, online = (): void => void this.check();
    // the browser asks "leave this page?" when the last changes would be lost with it
    const leave = (e: Event): void => { if (this.dirty() && (this.sync() === 'waiting' || JSON.stringify(this.save.state()).length > LAST_WORD)) e.preventDefault(); };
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
      if (r.body!.player) await this.meet(r.body!.player, r.body!.save);
      else this.out(r.body!.taken ?? null);
    }).finally(() => { this.checking = null; });
  }

  /** With the note of Google when this browser has one. null = signed in, 'need-code' = a new Google account: once more with the invite code */
  async login(code?: string): Promise<ErrorCode | null> {
    const google = this.way.note() ?? undefined, r = await this.ask<Me & { error?: ErrorCode }>('POST', 'login', { code, google } satisfies SignIn);
    if (r.status !== 200 || !r.body?.player) { if (r.body?.error === 'bad-google') this.way.drop(); return r.body?.error ?? 'server'; }
    await this.meet(r.body.player, r.body.save);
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
    this.clash.set(null);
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
    this.save.forget();
    this.save.reset();
  }

  // ---------------------------------------------------------------- the save of the server and the one of this page
  private async meet(player: Player, server: SaveHead | null): Promise<void> {
    const old = this.link(), going = old?.player.id === player.id, link: Link = going ? { ...old!, player } : { player, rev: 0, mark: '', tag: newTag() };
    if (old && !going) this.empty();
    this.way.done();
    this.taken.set(null); this.thrown.set(null);
    this.savedAt.set(server?.at ?? null);
    let clash: SaveHead | null = null;
    if (!server) this.base(link, 0);                                                            // the first save of this player, or an emptied server
    else if (link.rev > server.rev || server.tag === link.tag) this.base(link, server.rev);     // the server was set back, or only the answer to our last write got lost
    else if (link.rev === server.rev) { if (link.player.name !== old!.player.name) this.link.set(link); }
    else if (!this.differs(link)) { if (!(await this.take(link, !going))) return; }
    else { this.link.set(link); clash = server; }
    this.clash.set(clash);
    this.status.set('in');
    this.missions.login();
    if (!this.dirty()) this.sync.set('saved');
    this.changed();
  }

  private base(link: Link, rev: number): void { this.link.set({ ...link, rev, mark: '', tag: newTag() }); }

  /** The save of the server becomes the one of this page. `sure` = also when this one changed while the other was on its way. */
  private async take(link: Link, sure: boolean): Promise<boolean> {
    const before = this.save.state(), r = await this.ask<SaveBody>('GET', 'save'), head = r.body?.save;
    if (r.status !== 200 || !head) { if (r.status === 401) this.out(null); else this.away(); return false; }
    if (!sure && this.save.state() !== before) { this.link.set(link); this.clash.set(head); this.status.set('in'); return false; }
    if (!this.save.adopt((r.body!.envelope as { state?: unknown }).state)) { this.status.set('stale'); return false; }
    this.link.set({ ...link, rev: head.rev, mark: this.mark(), tag: newTag() });
    this.savedAt.set(head.at);
    this.sync.set('saved');
    return true;
  }

  /** the answer to `clash`. The save that is not chosen is gone. */
  async choose(side: 'page' | 'server'): Promise<boolean> {
    const link = this.link()!;
    if (side === 'server') { if (!(await this.take(link, true))) return false; }
    else {
      const r = await this.ask<SaveBody>('GET', 'save');
      if (r.status !== 200 || !r.body?.save) return false;
      this.base(link, r.body.save.rev);
    }
    this.clash.set(null);
    this.status.set('in');
    this.missions.login();
    if (side === 'page') await this.flush();
    return true;
  }

  // ---------------------------------------------------------------- sending the save up
  private changed(): void {
    if (this.status() === 'away' && this.dirty()) this.sync.set('waiting');
    if (this.status() !== 'in' || this.clash() || (!this.since && !this.dirty())) return;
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
    if (this.status() !== 'in' || this.clash() || !this.dirty()) return;
    await (this.writing = this.push(closing).finally(() => { this.writing = null; }));
  }

  private async push(closing: boolean): Promise<void> {
    clearTimeout(this.timer); clearTimeout(this.again);
    this.since = 0;
    if (this.sync() !== 'waiting') this.sync.set('saving');
    const link = this.link()!, envelope = this.save.exportEnvelope(), mark = checksum(JSON.stringify(envelope.state));
    const r = await this.ask<Pushed>('PUT', 'save', { base: link.rev, tag: link.tag, envelope }, closing), head = r.body?.save;
    if (r.status === 200 && head) {
      this.link.set({ ...link, rev: head.rev, mark, tag: newTag() });
      this.savedAt.set(head.at);
      this.sync.set('saved');
      this.tries = 0;
      this.changed();   // what happened meanwhile
      return;
    }
    this.sync.set('waiting');
    if (r.status === 409) {
      if (!head) this.base(link, 0);
      else if (head.tag === link.tag) this.base(link, head.rev);
      else { this.clash.set(head); return; }
      return this.push(closing);
    }
    if (r.status === 401) { this.out(null); void this.check(); return; }   // the next answer says why
    this.later(() => void this.flush());
  }

  /** something was played here that the other side does not have */
  private differs(l: Link): boolean { const s = this.save.state(); return (!!s.island?.name || !!s.cleared) && this.mark() !== l.mark; }
  private dirty(): boolean { const l = this.link(); return !!l && this.differs(l); }
  private mark(): string { return checksum(JSON.stringify(this.save.state())); }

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
      const r = await this.fetch(path, { method, credentials: 'same-origin', cache: 'no-store', signal: stop.signal, ...(text === undefined ? {} : { body: text, headers: { 'content-type': 'application/json' } }), ...(closing && text!.length < LAST_WORD ? { keepalive: true } : {}) });
      // a host without a backend answers with the game itself
      const json = /^application\/json\b/.test(r.headers.get('content-type') ?? '');
      return { status: r.status, body: json ? await r.json() as T : null };
    } catch { return { status: 0, body: null }; }
    finally { clearTimeout(timer); }
  }
}

const newTag = (): string => [...crypto.getRandomValues(new Uint8Array(12))].map(b => b.toString(16).padStart(2, '0')).join('');
const met = (): boolean => { try { return !!localStorage.getItem(MET); } catch { return false; } };
