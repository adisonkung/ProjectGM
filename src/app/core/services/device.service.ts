import { DOCUMENT } from '@angular/common';
import { DestroyRef, Injectable, effect, inject, signal } from '@angular/core';
import { settings } from '../settings';

/** What the browser lets the game do with the device itself, kept in step with the settings page: screen awake, whole screen. */
@Injectable({ providedIn: 'root' })
export class DeviceService {
  private readonly doc = inject(DOCUMENT);
  readonly canStayAwake = 'wakeLock' in navigator;
  readonly canFill = !!this.doc.fullscreenEnabled;
  readonly filled = signal(!!this.doc.fullscreenElement);
  private lock: WakeLockSentinel | null = null;

  constructor() {
    const doc = this.doc, seen = (): void => void this.hold(), changed = (): void => this.filled.set(!!doc.fullscreenElement);
    // the browser lets go of the screen whenever the page is hidden
    doc.addEventListener('visibilitychange', seen);
    doc.addEventListener('fullscreenchange', changed);
    effect(() => { settings(); void this.hold(); });
    effect(() => doc.documentElement.classList.toggle('no-embers', !settings().embers));
    inject(DestroyRef).onDestroy(() => {
      doc.removeEventListener('visibilitychange', seen);
      doc.removeEventListener('fullscreenchange', changed);
      doc.documentElement.classList.remove('no-embers');
      void this.lock?.release();
    });
  }

  private async hold(): Promise<void> {
    const want = settings().awake && this.canStayAwake && !this.doc.hidden;
    if (!want) {
      const lock = this.lock;
      this.lock = null;
      return void lock?.release().catch(() => undefined);
    }
    if (this.lock && !this.lock.released) return;
    try {
      const lock = await navigator.wakeLock.request('screen');
      if (!settings().awake || (this.lock && !this.lock.released)) return void lock.release();
      this.lock = lock;
    } catch { /* low battery: the browser says no, the next visit asks again */ }
  }

  /** needs a tap of the player */
  async fill(on: boolean): Promise<void> {
    try {
      if (on && !this.doc.fullscreenElement) await this.doc.documentElement.requestFullscreen({ navigationUI: 'hide' });
      else if (!on && this.doc.fullscreenElement) await this.doc.exitFullscreen();
    } catch { /* refused: the switch shows what is really so */ }
  }
}
