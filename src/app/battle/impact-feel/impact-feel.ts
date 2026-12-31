import { ImpactFeel } from '../../core/data/sprites';
import { buzz, settings } from '../../core/settings';

/** a blow that shakes the screen this much (px) is felt in the hand, too */
const HEAVY = 6;

/**
 * Contact feel of a landed skill (data: `AnimDef.impact`), shared by the battle page and the sprite lab:
 * hit-stop = every running animation under `root` (sprites, FX, unit tweens) pauses for `hitStopMs`, then a small
 * screen shake on `root`. Returns the hit-stop length (the battle page also holds the engine for it).
 * Purely visual — never touches combat state; no shake or zoom with reduced motion or when it is off on the settings page.
 * Full-screen white washes are disabled (user 2026-11-25), including legacy authored flashMs values.
 */
export function playImpactFeel(
  root: HTMLElement | null | undefined,
  feel: ImpactFeel | undefined,
  /** zoom centre in board cells (c = column, r = screen row incl. scenery) — default the board centre */
  focus?: { c: number; r: number },
): number {
  if (!root || !feel || typeof root.getAnimations !== 'function') return 0;
  const stop = Math.max(0, feel.hitStopMs ?? 0);
  if (stop > 0) {
    const running = root.getAnimations({ subtree: true }).filter(a => a.playState === 'running');
    running.forEach(a => a.pause());
    setTimeout(() => running.forEach(a => a.playState === 'paused' && a.play()), stop);
  }
  const px = feel.shakePx ?? 0;
  const reduced = !settings().shake || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
  if (px >= HEAVY) buzz(Math.min(45, px * 4));
  if (px > 0 && !reduced) {
    root.animate(
      [
        { translate: '0 0' },
        { translate: `${-px}px ${px * 0.5}px` },
        { translate: `${px}px ${-px * 0.5}px` },
        { translate: `${-px * 0.5}px 0` },
        { translate: '0 0' },
      ],
      { duration: feel.shakeMs ?? 140, delay: stop, easing: 'linear' },
    );
  }
  // camera punch-in: the board's camera layer (units, FX, Pixi canvas, background) scales up around the hit and eases back
  const zoom = feel.zoomPct ?? 0;
  const cam = root.querySelector<HTMLElement>('.board > .cam');
  if (zoom > 0 && cam && !reduced) {
    const origin = focus ? `calc(var(--cell) * ${focus.c + 0.5}) calc(var(--cell) * ${focus.r + 0.5})` : '50% 50%';
    cam.style.transformOrigin = origin;
    cam.animate(
      [
        { scale: '1', easing: 'cubic-bezier(0.2, 0.9, 0.3, 1)' },
        { scale: `${1 + zoom / 100}`, offset: 0.25, easing: 'ease-in-out' },
        { scale: '1' },
      ],
      { duration: stop + (feel.shakeMs ?? 140) * 2, easing: 'linear' },
    );
  }
  return stop;
}
