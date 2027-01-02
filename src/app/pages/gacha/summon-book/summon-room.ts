import { inject, Injectable } from '@angular/core';
import { ActivatedRouteSnapshot, NavigationEnd, Router } from '@angular/router';
import type { BookSceneHandle } from './book-scene';
import { bookArt } from './book-assets';
import { preloadBookImages } from './book-preload';

/**
 * The summon room is built once and outlives its page for a while: pull, look at the new hero, come back. Building takes shaders,
 * 25 pictures and its own reflections, seconds on a phone, and a page left meanwhile finds it done on the next visit. It holds
 * graphics memory, so it goes `KEEP_MS` after the page, when a fight or a lab opens, when the player turns to another app, and when
 * the device takes the memory back.
 */
@Injectable({ providedIn: 'root' })
export class SummonRoom {
  static readonly KEEP_MS = 120_000;
  private room: BookSceneHandle | null = null;
  private building: Promise<void> | null = null;
  private timer?: ReturnType<typeof setTimeout>;
  /** a fight is on: it needs the memory */
  private fight = false;

  constructor() {
    const router = inject(Router);
    router.events.subscribe(e => {
      if (!(e instanceof NavigationEnd)) return;
      let page: ActivatedRouteSnapshot = router.routerState.snapshot.root;
      while (page.firstChild) page = page.firstChild;
      this.fight = !!(page.data['ownLoader'] || page.data['lab'] || page.data['rare']);
      if (this.fight) this.drop();
    });
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.drop(); });
  }

  /** Resolves once a room is there to `take()`; rejects without WebGL. */
  prepare(): Promise<void> {
    if (this.room) return Promise.resolve();
    return (this.building ??= this.build().finally(() => (this.building = null)));
  }

  /** The page that shows the room owns it until it gives it back. */
  take(): BookSceneHandle | null {
    const room = this.room;
    clearTimeout(this.timer);
    this.room = null;
    return room;
  }

  /** A room at rest whose page is gone, or not there yet. */
  keep(room: BookSceneHandle): void {
    this.drop();
    if (this.fight) return room.dispose();
    this.room = room;
    room.park(() => this.drop());
    this.timer = setTimeout(() => this.drop(), SummonRoom.KEEP_MS);
  }

  private async build(): Promise<void> {
    const [{ mountBookScene }] = await Promise.all([import('./book-scene'), preloadBookImages()]);
    this.keep(await mountBookScene(bookArt));
  }

  private drop(): void { this.take()?.dispose(); }
}
