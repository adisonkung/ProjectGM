import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';

/** Screen pixels are used by pointer events. Game pixels are used for CSS and the battle grid. */
export function gameViewport(width: number, height: number) {
  const w = Math.max(1, width), h = Math.max(1, height);
  const portrait = h > w;
  // Keep the web workbenches wide enough for their side panels. Let tall pages scroll.
  const scale = Math.min(1, w / 1100, h / 640);
  return { portrait, scale, width: w / scale, height: h / scale };
}

export function currentViewport() {
  if (typeof document === 'undefined') return gameViewport(1280, 720);
  // Mobile browsers can inflate innerWidth to fit an overflowing child during rotation.
  const root = document.documentElement;
  return gameViewport(root.clientWidth || window.innerWidth, root.clientHeight || window.innerHeight);
}

@Injectable({ providedIn: 'root' })
export class GameViewport {
  private readonly dimensions = signal(currentViewport());
  readonly size = this.dimensions.asReadonly();
  readonly portrait = computed(() => this.size().portrait);
  readonly fullscreenAvailable = typeof document !== 'undefined' && document.fullscreenEnabled;

  constructor() {
    if (typeof window === 'undefined') return;
    const update = () => this.dimensions.set(currentViewport());
    window.addEventListener('resize', update);
    inject(DestroyRef).onDestroy(() => window.removeEventListener('resize', update));
  }

  /** Requires a user gesture in Chrome. Safari can always use the manual rotation prompt. */
  async landscape(fullscreen = false): Promise<void> {
    try {
      if (fullscreen && !document.fullscreenElement && this.fullscreenAvailable) {
        await document.documentElement.requestFullscreen({ navigationUI: 'hide' });
      }
      const orientation = screen.orientation as ScreenOrientation & { lock?: (mode: 'landscape') => Promise<void> };
      await orientation?.lock?.('landscape');
    } catch {
      // A denied lock leaves the rotation guard in place until the viewport actually turns.
    }
  }
}
