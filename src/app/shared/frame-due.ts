import { settings } from '../core/settings';

let seen = NaN, shown = -Infinity, due = true;

/**
 * The player's limit of pictures per second. Every loop asks with the time its animation frame got: all loops of one frame get
 * the same answer, so what belongs together (a fight and its board) is always drawn in the same frame.
 */
export function frameDue(now: number): boolean {
  const { fps } = settings();
  if (!fps) return true;
  if (now === seen) return due;
  seen = now;
  const gap = 1000 / fps, late = now - shown;
  due = late >= gap - 2;
  // right on time (or after a pause): count from here; a screen whose rate does not divide evenly keeps the average
  if (due) shown = Math.abs(late - gap) < 3 || late > gap * 2 ? now : shown + gap;
  return due;
}

/** the time between two pictures the player asked for (ms), 0 = no limit */
export const frameLimit = (): number => (settings().fps ? 1000 / settings().fps : 0);
