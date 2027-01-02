import { computed, DestroyRef, effect, inject, Injectable, InjectionToken, NgZone, signal, untracked } from '@angular/core';
import type { ErrorCode, Me, Player, Pushed, SaveBody, SaveHead } from '../../../../server/src/wire';
import { newGameState } from '../data/starter';
import type { GameState } from '../models/game-state';
import { checksum } from '../rules/account';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

/** checking = no answer yet · off = this server has no accounts: the game plays from the device alone · out = a code is needed · in = signed in ·
 *  away = the server does not answer · stale = the save comes from a newer version of the game than this page */
export type CloudStatus = 'checking' | 'off' | 'out' | 'in' | 'away' | 'stale';
export type CloudSync = 'saved' | 'saving' | 'waiting';

/** What this device knows about the save on the server. `mark` = fingerprint of the save both sides had last, `tag` = the name of its next write. */
interface Link { player: Player; rev: number; mark: string; tag: string }
/** status 0 = nobody answered, `body` null = not our backend */
interface Answer<T> { status: number; body: T | null }

const LINK = 'eldervane-cloud', SHELF = 'eldervane-cloud-save-';
/** a save goes up when nothing changed for QUIET, and at the latest after MOST */
export const QUIET = 4000, MOST = 20000;
const RETRY = [10_000, 20_000, 40_000, 90_000], PATIENCE = 6000, AWAY = 60_000;
/** the browser refuses a larger request from a page that is closing */
const LAST_WORD = 60_000;

export const CLOUD_FETCH = new InjectionToken<(path: string, init: RequestInit) => Promise<Response>>('cloud fetch', { providedIn: 'root', factory: () => (path, init) => fetch('/api/' + path, init) });

/**
 * Who plays, and their save on the server (backend: server/). The game keeps reading and writing the save of this device; this
 * service sends it up a few seconds after a change, and takes the one of the server when another device has played on.
 * A save is only ever replaced by one that grew from it. When both sides changed, `clash` asks the player which one goes on.
 */
@Injectable({ providedIn: 'root' })
export class CloudService {
  private readonly save = inject(SaveService);
  private readonly missions = inject(MissionService);
  private readonly fetch = inject(CLOUD_FETCH);
  private readonly zone = inject(NgZone);

  readonly status = signal<CloudStatus>('checking');
  /** the name of the last write before this start: when the server has it, only its answer got lost */
  private readonly lost = read<Link>(LINK)?.tag;
  /** every tab names its own writes */
  private readonly link = signal<Link | null>(renamed(read<Link>(LINK)));
  readonly player = computed(() => this.status() === 'off' ? null : this.link()?.player ?? null);
  /** the save of the server, when this device holds another one and both went on */
  readonly clash = signal<SaveHead | null>(null);
  readonly sync = signal<CloudSync>('saved');
  readonly savedAt = signal<number | null>(null);
  /** An outage never locks a player out who signed in here before. */
  readonly mayPlay = computed(() => this.status() === 'off' || this.status() === 'in' || (this.status() === 'away' && !!this.link()));

  private first: Promise<void> | null = null;
  private checking: Promise<void> | null = null;
  /** the save when the server first did not answer, null = the first question is still open, 'met' = both saves were compared */
  private start: GameState | 'met' | null = null;
  private since = 0;
  private timer = 0;
  private again = 0;
  private tries = 0;
  private hiddenAt = 0;
  private writing: Promise<void> | null = null;

  constructor() {
    effect(() => { this.save.state(); untracked(() => this.changed()); });
    const seen = (): void => {
      if (document.hidden) { this.hiddenAt = Date.now(); void this.flush(true); }
      else if (this.status() === 'away' || Date.now() - this.hiddenAt > AWAY) void this.check();
      else if (this.sync() === 'waiting') void this.flush();
    }, online = (): void => void this.check();
    document.addEventListener('visibilitychange', seen);
    window.addEventListener('online', online);
    inject(DestroyRef).onDestroy(() => {
      document.removeEventListener('visibilitychange', seen);
      window.removeEventListener('online', online);
      clearTimeout(this.timer); clearTimeout(this.again);
    });
  }

  /** the first answer of the server, with its save already taken over when that one is newer */
  ready(): Promise<void> { return this.first ??= this.check(); }

  /** ask again who is signed in and where the save stands */
  check(): Promise<void> {
    return this.checking ??= (this.writing ?? Promise.resolve()).then(() => this.ask<Me>('GET', 'me')).then(async r => {
      if (r.status === 0 || r.status >= 500 || r.status === 429) { this.away(); return; }
      if (!r.body?.online) { this.status.set('off'); return; }
      this.tries = 0;
      if (r.body.player) await this.meet(r.body.player, r.body.save);
      else this.status.set('out');
    }).finally(() => { this.checking = null; });
  }

  /** null = signed in */
  async login(code: string): Promise<ErrorCode | null> {
    const r = await this.ask<Me & { error?: ErrorCode }>('POST', 'login', { code });
    if (r.status !== 200 || !r.body?.player) return r.body?.error ?? 'server';
    await this.meet(r.body.player, r.body.save);
    return null;
  }

  /** false = the server did not take the last changes, so nothing was done: signing out empties this device */
  async logout(): Promise<boolean> {
    await this.flush();
    if (this.dirty() || (await this.ask('POST', 'logout', {})).status !== 200) return false;
    this.remember(null);
    this.save.adopt(newGameState());
    this.status.set('out');
    return true;
  }

  // ---------------------------------------------------------------- two saves meet
  private async meet(player: Player, server: SaveHead | null): Promise<void> {
    const before = this.link(), first = this.untouched();
    if (before && before.player.id !== player.id) this.swap(before, player);
    const old = this.link(), mine = this.device(old), link: Link = old ? { ...old, player } : { player, rev: 0, mark: '', tag: newTag() };
    const ours = !!old && !!server && (server.tag === old.tag || (first && server.tag === this.lost));
    this.start = 'met';
    this.savedAt.set(server?.at ?? null);

    if (!server) this.base(link, 0);                                      // the first save of this player, or an emptied server
    else if (mine === 'none') { if (!(await this.take(link, true))) return; }
    else if (old && old.rev === server.rev) this.remember(link);
    else if (old && (old.rev > server.rev || ours)) this.base(link, server.rev);   // the server was set back, or only the answer to our last write got lost
    else if (mine === 'same') { if (!(await this.take(link, first))) return; }
    else { this.remember(link); this.clash.set(server); }
    this.status.set('in');
    this.changed();
  }

  /** Nobody has played yet: the save the device started with counts, not what the start of the day added to it. */
  private untouched(): boolean { return this.start === null || this.start === this.save.state(); }

  /** what this device holds: nothing worth asking about, the save both sides had last, or a save that went on */
  private device(link: Link | null): 'none' | 'same' | 'more' {
    const s = this.save.state();
    if (this.untouched() && !this.save.loadedMark) return 'none';
    if (!link) return !s.island?.name && !s.cleared ? 'none' : 'more';
    return (this.untouched() ? this.save.loadedMark : this.mark()) === link.mark ? 'same' : 'more';
  }

  /** somebody else signs in on this device: their save waits here until they come back */
  private swap(old: Link, next: Player): void {
    write(SHELF + old.player.id, { link: old, state: this.save.state() });
    const own = read<{ link: Link; state: unknown }>(SHELF + next.id);
    if (own && this.save.adopt(own.state)) { this.remember(own.link); localStorage.removeItem(SHELF + next.id); }
    else { this.save.adopt(newGameState()); this.remember(null); }
    this.start = 'met';
  }

  private base(link: Link, rev: number): void { this.remember({ ...link, rev, mark: '', tag: newTag() }); }

  /** The save of the server becomes the one of this device. `sure` = also when this one changed while the other was on its way. */
  private async take(link: Link, sure: boolean): Promise<boolean> {
    const before = this.save.state(), r = await this.ask<SaveBody>('GET', 'save'), head = r.body?.save;
    if (r.status !== 200 || !head) { if (r.status === 401) this.status.set('out'); else this.away(); return false; }
    if (!sure && this.save.state() !== before) { this.clash.set(head); return true; }
    if (!this.save.adopt((r.body!.envelope as { state?: unknown }).state)) { this.status.set('stale'); return false; }
    this.remember({ ...link, rev: head.rev, mark: this.mark(), tag: newTag() });
    this.savedAt.set(head.at);
    this.missions.login();
    return true;
  }

  /** the answer to `clash`. The save that is not chosen stays as the undo of the settings page. */
  async choose(side: 'device' | 'server'): Promise<boolean> {
    const link = this.link()!, mine = this.save.state();
    if (side === 'server') {
      if (!(await this.take(link, true))) return false;
      this.save.keep(mine);
    } else {
      const r = await this.ask<SaveBody>('GET', 'save');
      if (r.status !== 200 || !r.body?.save) return false;
      this.save.keep((r.body.envelope as { state?: unknown }).state);
      this.base(link, r.body.save.rev);
    }
    this.clash.set(null);
    this.status.set('in');
    if (side === 'device') await this.flush();
    return true;
  }

  // ---------------------------------------------------------------- sending the save up
  private changed(): void {
    if (this.status() !== 'in' || this.clash() || (!this.since && !this.dirty())) return;
    const now = Date.now();
    this.since ||= now;
    clearTimeout(this.timer);
    this.zone.runOutsideAngular(() => this.timer = window.setTimeout(() => void this.flush(), Math.max(0, Math.min(QUIET, this.since + MOST - now))));
  }

  /** send what is not up there yet */
  async flush(closing = false): Promise<void> {
    await this.checking;
    if (this.writing) { await this.writing; if (closing) return; }
    if (this.status() !== 'in' || this.clash() || !this.dirty()) return;
    await (this.writing = this.push(closing).finally(() => { this.writing = null; }));
  }

  private async push(closing: boolean): Promise<void> {
    clearTimeout(this.timer); clearTimeout(this.again);
    this.since = 0;
    this.sync.set('saving');
    const link = this.link()!, envelope = this.save.exportEnvelope(), mark = checksum(JSON.stringify(envelope.state));
    const r = await this.ask<Pushed>('PUT', 'save', { base: link.rev, tag: link.tag, envelope }, closing), head = r.body?.save;
    if (r.status === 200 && head) {
      this.remember({ ...link, rev: head.rev, mark, tag: newTag() });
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
    if (r.status === 401) { this.status.set('out'); return; }
    this.later(() => void this.flush());
  }

  private dirty(): boolean { const l = this.link(); return !!l && !!this.save.state().island?.name && this.mark() !== l.mark; }
  private mark(): string { return checksum(JSON.stringify(this.save.state())); }

  private away(): void {
    this.start ??= this.save.state();
    this.status.set('away');
    if (this.link()) this.sync.set('waiting');
    this.later(() => void this.check());
  }
  private later(run: () => void): void {
    clearTimeout(this.again);
    this.zone.runOutsideAngular(() => this.again = window.setTimeout(run, RETRY[Math.min(this.tries++, RETRY.length - 1)]));
  }

  private remember(link: Link | null): void { this.link.set(link); if (link) write(LINK, link); else localStorage.removeItem(LINK); }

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
const renamed = (l: Link | null): Link | null => l && { ...l, tag: newTag() };
function read<T>(key: string): T | null { try { return JSON.parse(localStorage.getItem(key) ?? 'null') as T | null; } catch { return null; } }
function write(key: string, value: unknown): void { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* private window: the next start asks the server */ } }
