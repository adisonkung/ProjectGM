import { computed, inject, Injectable, NgZone, signal } from '@angular/core';
import { ActivatedRouteSnapshot, CanActivateChildFn, NavigationCancel, NavigationEnd, NavigationError, NavigationSkipped, Route, Router } from '@angular/router';
import { imageReady, pageImages } from './page-assets';

/** open = the page is free · closing / closed = covered (old page leaves, new one loads) · opening = the cover fades · failed = no page code */
export type CurtainPhase = 'open' | 'closing' | 'closed' | 'opening' | 'failed';

/** Pages that show their own loading screen (route data `ownLoader`): the curtain is only a dark cut to it. */
const ownLoader = (route: ActivatedRouteSnapshot): boolean =>
  !!route.data['ownLoader'] && route.queryParamMap.get('go') === '1';

const wait = (ms: number): Promise<void> => new Promise(done => setTimeout(done, ms));
/** The work, or the time is up. */
const within = (work: Promise<unknown>, ms: number): Promise<void> => new Promise(done => {
  const timer = setTimeout(done, ms), ended = (): void => { clearTimeout(timer); done(); };
  work.then(ended, ended);
});
const frame = (): Promise<void> => new Promise(done => {
  // a hidden tab gets no frames: loading goes on there
  const timer = setTimeout(done, 120);
  requestAnimationFrame(() => { clearTimeout(timer); done(); });
});

/**
 * Changing page (user 2026-12-24): cover the old page, load the code and every picture of the new one, then open it
 * finished. Works for any route: `pageCurtain` in app.routes.ts closes, the rendered page itself says what it needs
 * (page-assets.ts), and a page with work of its own adds it with `hold()`.
 */
@Injectable({ providedIn: 'root' })
export class PageLoader {
  static readonly CLOSE_MS = 170;
  static readonly OPEN_MS = 340;
  /** one file, and the page as a whole: a slow or missing picture never locks the game */
  static readonly FILE_MS = 12000;
  static readonly PAGE_MS = 25000;
  /** the first page has been open this long: fetch the code of the others */
  static readonly WARM_MS = 4000;

  readonly phase = signal<CurtainPhase>('open');
  readonly covered = computed(() => this.phase() !== 'open' && this.phase() !== 'opening');
  /** 0–1, never backwards */
  readonly progress = signal(0);
  readonly title = signal('');
  readonly quiet = signal(false);
  readonly enteringGame = signal(false);

  private readonly router = inject(Router);
  private readonly zone = inject(NgZone);
  private run = 0;
  private page: Route | null = null;
  private target = '';
  private holds: Promise<unknown>[] = [];
  private waiting: (() => void)[] = [];
  private warmed = false;

  constructor() {
    this.router.events.subscribe(e => {
      if (e instanceof NavigationEnd) {
        this.page = this.deepest(this.router.routerState.snapshot.root).routeConfig;
        if (this.covered()) void this.finish();
      } else if (e instanceof NavigationError) {
        if (this.covered()) { this.target = e.url; this.phase.set('failed'); }
      } else if ((e instanceof NavigationCancel || e instanceof NavigationSkipped) && this.covered() && this.page) {
        // a redirect starts its next navigation right away; anything else gives the old page back
        const run = this.run;
        setTimeout(() => { if (run === this.run && !this.router.getCurrentNavigation()) void this.finish(); });
      }
    });
  }

  /** The game starts covered: index.html already shows the same screen while the code arrives. */
  start(): void {
    if (!this.page) this.phase.set('closed');
  }

  /** Cover the page that is leaving. Resolves once nothing of the change can be seen. */
  async close(route: ActivatedRouteSnapshot, url: string): Promise<void> {
    if (route.routeConfig === this.page) return;   // same page, other hero / tab: it changes in place
    const covered = this.covered();
    this.run++;
    this.target = url;
    this.holds = [];
    this.title.set(String(route.routeConfig?.title ?? '').split(' · ')[0]);
    this.quiet.set(ownLoader(route));
    this.enteringGame.set(!!this.page?.data?.['titleScreen'] && !this.quiet());
    this.progress.set(0);
    if (covered) return;
    this.phase.set('closing');
    await wait(PageLoader.CLOSE_MS);
    if (this.phase() === 'closing') this.phase.set('closed');
  }

  /** A page adds work that is not a picture on it (the island's canvas art, the summon room). Ignored once open. */
  hold(work: Promise<unknown>): void {
    if (this.covered()) this.holds.push(work.catch(() => undefined));
  }

  /** Entrances driven by code start when the page can be seen. */
  opened(): Promise<void> {
    return this.covered() ? new Promise(done => this.waiting.push(done)) : Promise.resolve();
  }

  /** The page's code did not arrive (offline, or a newer version is online): load the address afresh. */
  retry(): void {
    location.assign(this.target || '/');
  }

  private deepest(route: ActivatedRouteSnapshot): ActivatedRouteSnapshot {
    while (route.firstChild) route = route.firstChild;
    return route;
  }

  private async finish(): Promise<void> {
    const run = ++this.run;
    const current = () => run === this.run;
    this.phase.set('closed');
    await this.zone.runOutsideAngular(() => within(this.settle(current), PageLoader.PAGE_MS));
    if (!current()) return;
    this.progress.set(1);
    // Only the title handoff has a runway. Keep the completed frame under cover
    // until the two runners reach the end, even for a fully cached destination.
    if (this.enteringGame()) {
      await wait(matchMedia('(prefers-reduced-motion: reduce)').matches ? 120 : 850);
      if (!current()) return;
    }
    this.zone.run(() => {
      this.phase.set('opening');
      for (const start of this.waiting.splice(0)) start();
    });
    await wait(PageLoader.OPEN_MS);
    if (current() && this.phase() === 'opening') {
      this.phase.set('open');
      // the pictures below the fold come now, not when the finger already pulls them into view
      document.querySelectorAll<HTMLImageElement>('img[loading=lazy]').forEach(img => (img.loading = 'eager'));
    }
    if (!this.warmed) {
      this.warmed = true;
      this.zone.runOutsideAngular(() => setTimeout(() => void this.warm(), PageLoader.WARM_MS));
    }
  }

  /**
   * The code of the other pages arrives while the first one is being looked at, so only art is left to load on a visit.
   * Not the router's preloading: that marks a route as loaded, and a change of page whose guards run at that moment
   * then opens an empty page. Here the browser only keeps the modules; the router asks for them itself.
   */
  private async warm(): Promise<void> {
    if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
    // the letters of the windows: a title drawn in another face first moves everything once it is here
    for (const face of ['Sans', 'Serif']) void document.fonts?.load(`600 16px 'Eldervane Summon ${face}'`, 'กA').catch(() => undefined);
    const pages = (routes: Route[]): Route[] => routes.flatMap(r => [...(r.loadComponent && !r.data?.['rare'] ? [r] : []), ...pages(r.children ?? [])]);
    for (const page of pages(this.router.config)) {
      try { await page.loadComponent!(); } catch { return; } // offline or a newer version: a visit will tell
    }
  }

  private async settle(current: () => boolean): Promise<void> {
    await frame();
    if (this.quiet()) { await frame(); return; }
    const seen = new Set<string>(), looked = new WeakSet<Element>();
    let total = 1, done = 1;   // the code is here
    const step = () => { done++; if (current()) this.progress.update(p => Math.max(p, done / (total + 1))); };
    const track = (work: Promise<unknown>) => {
      total++;
      return within(work, PageLoader.FILE_MS).then(step);
    };
    // rendering one part of a page can bring up the next (deferred blocks, data): look again until nothing new appears
    for (let quietLooks = 0; quietLooks < 2 && current();) {
      const work = [
        ...this.holds.splice(0).map(track),
        ...pageImages([document.body], looked).filter(i => !seen.has(i.url) && seen.add(i.url)).map(i => track(imageReady(i))),
      ];
      if (work.length) { quietLooks = 0; await Promise.all(work); } else quietLooks++;
      await frame();
    }
    if (current()) await within(this.fonts(), 3000);
  }

  /** index.html fetches the font list without holding up the first picture; text is only right once it is in. */
  private async fonts(): Promise<void> {
    const list = document.querySelector<HTMLLinkElement>('link#web-fonts');
    if (list && !list.sheet) await new Promise<void>(done => { list.addEventListener('load', () => done()); list.addEventListener('error', () => done()); });
    await document.fonts?.ready;
  }
}

/** Second child guard of the game routes: the next page's code and art load behind the curtain. */
export const pageCurtain: CanActivateChildFn = async (route, state) => {
  // guards run for every level of the route tree; only the page itself has a component
  if (route.routeConfig?.loadComponent || route.routeConfig?.component) await inject(PageLoader).close(route, state.url);
  return true;
};
