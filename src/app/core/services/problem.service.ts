import { computed, effect, ErrorHandler, inject, Injectable, Injector, NgZone, signal, untracked } from '@angular/core';
import { NavigationEnd, Router } from '@angular/router';
import type { ErrorCode, Fault, Place, Report, Topic } from '../../../../server/src/wire';
import { touchDevice } from '../../shared/touch-device';
import { CLOUD_FETCH, CloudService } from './cloud.service';

/** a page tells of so many different errors, then it has said enough */
const MOST = 15;
/** no fault of the game: an extension of the browser, a picture of another site, a play() the browser stopped, a request that was called off */
const NOISE = /ResizeObserver loop|^Script error\.?$|^(Error: )?(AbortError|NotAllowedError)|(chrome|moz|safari(-web)?)-extension:/;
/** the page that is open and looked at. It is still there at the next start when the browser closed the game by itself */
const OPEN = 'eldervane-page';
export const STOPPED = 'หน้าเกมหยุดกลางทาง เบราว์เซอร์ปิดหรือโหลดใหม่เอง';

/** the name of the main file tells which version of the game this is */
export const gameVersion = (doc: Document = document): string => /main-([A-Z0-9]+)\.js/.exec(doc.querySelector<HTMLScriptElement>('script[src*="main-"]')?.src ?? '')?.[1] ?? 'dev';

/** what an error says, however it was thrown. null = nothing to go by */
export function readError(e: unknown): { message: string; stack: string } | null {
  const inner = e && typeof e === 'object' ? (e as { rejection?: unknown }).rejection ?? e : e;
  if (inner instanceof Error) return { message: `${inner.name}: ${inner.message}`, stack: inner.stack ?? '' };
  const words = typeof inner === 'string' ? inner : inner && typeof inner === 'object' && 'message' in inner ? String(inner.message) : '';
  return words ? { message: words, stack: '' } : null;
}

/**
 * What goes wrong on the device of a player. Errors go up by themselves, each one once per start, and the player can write what they
 * saw (ReportWindowComponent). The admin page shows both. Nothing of this may ever disturb the game: it is silent when it fails.
 */
@Injectable({ providedIn: 'root' })
export class ProblemService {
  private readonly fetch = inject(CLOUD_FETCH);
  private readonly cloud = inject(CloudService);
  private readonly router = inject(Router);
  private readonly zone = inject(NgZone);

  /** the window to write in */
  readonly open = signal(false);
  /** what is written there stays until it is sent */
  readonly draft = signal<{ topic: Topic; text: string }>({ topic: 'bug', text: '' });
  /** only somebody who is signed in can be answered */
  readonly able = computed(() => !!this.cloud.player());

  private readonly told = new Set<string>();
  private readonly latest: string[] = [];
  private waiting: Fault[] = [];
  private timer = 0;
  private listening = false;
  private readonly met = effect(() => { if (this.reachable()) untracked(() => this.soon()); });

  /** there is a server, and it answers */
  private reachable(): boolean { return ['in', 'out', 'stale'].includes(this.cloud.status()); }

  /** once, with the game */
  listen(): void {
    if (this.listening) return;
    this.listening = true;
    this.lastTime();
    this.router.events.subscribe(e => { if (e instanceof NavigationEnd) mark(e.urlAfterRedirects); });
    this.zone.runOutsideAngular(() => {
      // what happens inside Angular comes through GameErrorHandler
      window.addEventListener('error', e => this.note(e.error ?? e.message));
      window.addEventListener('unhandledrejection', e => this.note(e.reason));
      onZoneRejection(e => this.note(e));
      window.addEventListener('pagehide', () => mark(null));
      document.addEventListener('visibilitychange', () => mark(document.hidden ? null : this.router.url));
    });
  }

  /** an error, or words for something that is none but must not happen either. `page` = where, if not here */
  note(e: unknown, page?: string): void {
    const r = readError(e);
    if (!r || NOISE.test(r.message) || NOISE.test(r.stack)) return;
    const key = r.message + '|' + (r.stack.split('\n').find(l => /:\d+:\d+/.test(l)) ?? '');
    if (this.told.has(key) || this.told.size >= MOST) return;
    this.told.add(key);
    this.latest.unshift(r.message.slice(0, 300));
    this.waiting.push({ message: r.message.slice(0, 500), stack: r.stack.slice(0, 3000), place: { ...this.place(), ...(page ? { page } : {}) } });
    this.soon();
  }

  /** null = it has arrived */
  async report(): Promise<ErrorCode | null> {
    const r = await this.cloud.talk<object>('POST', 'report', { ...this.draft(), place: this.place(), faults: this.latest.slice(0, 5) } satisfies Report, true);
    if (r.status !== 200) return r.body?.error ?? 'server';
    this.draft.set({ topic: 'bug', text: '' });
    return null;
  }

  place(): Place {
    return { page: this.router.url || location.pathname, version: gameVersion(), screen: `${innerWidth}×${innerHeight} @${devicePixelRatio}${touchDevice() ? ' จอสัมผัส' : ''}`, device: navigator.userAgent.slice(0, 300) };
  }

  /** never at the moment of the error itself: that may be in the middle of drawing the page */
  private soon(): void {
    if (this.timer || !this.waiting.length) return;
    this.zone.runOutsideAngular(() => this.timer = window.setTimeout(() => { this.timer = 0; void this.send(); }, 400));
  }
  private async send(): Promise<void> {
    while (this.waiting.length && this.reachable()) {
      const f = this.waiting[0];
      try { await this.fetch('fault', { method: 'POST', credentials: 'same-origin', keepalive: true, headers: { 'content-type': 'application/json' }, body: JSON.stringify(f) }); }
      catch { return; }   // no line: with the next error, or when the server answers again
      this.waiting = this.waiting.filter(w => w !== f);
    }
  }

  /** A phone that runs out of memory ends the page without a word. The sign of the open page is then still there. */
  private lastTime(): void {
    let page: string | null = null;
    try { page = sessionStorage.getItem(OPEN); } catch { /* private window */ }
    if (page) this.note(STOPPED, page);
  }
}

/** A promise that fails outside Angular is only written to the console by zone.js: its own 'unhandledrejection' never leaves when the error comes unwrapped */
function onZoneRejection(run: (e: unknown) => void): void {
  const zone = (globalThis as { Zone?: { __symbol__(name: string): string } & Record<string, unknown> }).Zone, key = zone?.__symbol__('unhandledPromiseRejectionHandler');
  if (!zone || !key) return;
  const before = zone[key];
  zone[key] = (e: unknown) => { try { if (typeof before === 'function') before(e); } catch { /* see above */ } run(e); };
}

function mark(page: string | null): void {
  try { if (page) sessionStorage.setItem(OPEN, page); else sessionStorage.removeItem(OPEN); } catch { /* private window */ }
}

/** Angular's own, which writes to the console, and then the way up. Asked for late: an error can come before the services stand. */
@Injectable()
export class GameErrorHandler extends ErrorHandler {
  private readonly injector = inject(Injector);
  override handleError(e: unknown): void {
    super.handleError(e);
    try { this.injector.get(ProblemService).note(e); } catch { /* the game is not up yet */ }
  }
}
