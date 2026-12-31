import type { GameSettings } from '../../../core/settings';
import { FramePace } from '../../../shared/frame-pace';

/** How much the summon book draws. Pure: the scene asks, the numbers are tested. */

/** The shots are composed for a 16:9 frame that covers the screen. Only the part the screen shows is drawn. */
export interface BookView { fullW: number; fullH: number; x: number; y: number; w: number; h: number }
export function bookView(w: number, h: number): BookView {
  const fullW = Math.max(w, h * 16 / 9), fullH = fullW * 9 / 16;
  return { fullW, fullH, x: (fullW - w) / 2, y: (fullH - h) / 2, w, h };
}
/** A screen wider than 16:9 cuts the top and bottom of the frame: the close shot steps back this much to keep the whole book. */
export const stepBack = (v: BookView): number => Math.min(1.35, v.fullH / v.h);

export interface BookLevel { /** most pixels in the drawing buffer */ px: number; /** the depth of field pass (else the paintings blur themselves) */ dof: boolean }
export const BOOK_LEVELS: readonly BookLevel[] = [
  { px: 8.3e6, dof: true },   // computers
  { px: 2.1e6, dof: true },   // tablets
  { px: 1.05e6, dof: false }, // phones
  { px: .62e6, dof: false },
  { px: .4e6, dof: false },
];
export function startLevel(w: number, h: number, touch: boolean): number { return !touch ? 0 : Math.min(w, h) < 500 ? 2 : 1; }
/** The level the player chose himself (settings page); auto = the one that suits the device, and the pace of the frames from there. */
export function chosenLevel(start: number, quality: GameSettings['quality']): number {
  return quality === 'high' ? Math.max(0, start - 1) : quality === 'mid' ? Math.max(1, start) : quality === 'low' ? 3 : start;
}

/** Drawing pixels per screen pixel at a level (never sharper than the screen, never more than two, 1920 px frames at most ×2). */
export function bookScale(w: number, h: number, dpr: number, level: number): number {
  const sharpest = Math.min(2, dpr || 1) * Math.min(1, 1920 / bookView(w, h).fullW);
  return Math.min(sharpest, Math.sqrt(BOOK_LEVELS[level].px / (w * h)));
}

/** Steps down through the levels while the device cannot keep up. */
export const bookPace = (level: number): FramePace => new FramePace(level, BOOK_LEVELS.length - 1);
