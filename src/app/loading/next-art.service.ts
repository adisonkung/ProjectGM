import { effect, inject, Injectable } from '@angular/core';
import { PageLoader } from './page-loader.service';

/** pictures fetched at the same time: enough to use the line, few enough to leave the page its frames */
const TOGETHER = 2;

/**
 * Pictures the player probably looks at next: the other heroes of a strip, the other tabs of a page. They arrive while the page
 * is being looked at, after its own pictures, and stop as soon as another page is being opened (that one gets the whole line).
 */
@Injectable({ providedIn: 'root' })
export class NextArt {
  private readonly loader = inject(PageLoader);
  private readonly asked = new Set<string>();
  private queue: string[] = [];
  private busy = 0;

  constructor() {
    effect(() => { if (this.loader.covered()) this.drop(); });
  }

  /** Fetch these soon, in this order; what was still waiting from before is no longer wanted. */
  soon(urls: Iterable<string | undefined | null>): void {
    if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
    this.drop();
    this.queue = [...new Set(urls)].filter((u): u is string => !!u && !this.asked.has(u));
    void this.loader.opened().then(() => this.next());
  }

  /** The picture is here and unpacked, so showing it does not stall. Gives up after `ms`: a slow line must not hold a tap. */
  ready(url: string | undefined, ms = 1200): Promise<void> {
    if (!url) return Promise.resolve();
    const image = new Image();
    image.src = url;
    return Promise.race([image.decode().catch(() => undefined), new Promise<void>(done => setTimeout(done, ms))]);
  }

  private drop(): void { this.queue = []; }

  private next(): void {
    while (this.busy < TOGETHER && this.queue.length && !this.loader.covered()) {
      const url = this.queue.shift()!, image = new Image();
      this.asked.add(url);
      this.busy++;
      image.fetchPriority = 'low';
      image.onload = image.onerror = () => { this.busy--; this.next(); };
      image.src = url;
    }
  }
}
