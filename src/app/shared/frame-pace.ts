import { frameLimit } from './frame-due';

/** How a scene notices that it draws more than the device can show. */

/** Frames slower than this (ms, median) make the scene draw less. */
export const SLOW_FRAME = 22;
/** … unless the player asked for fewer pictures */
const slow = (): number => Math.max(SLOW_FRAME, frameLimit() * 1.3);
const WINDOW = 20, SETTLE = 8;
/** Watches the frame times and answers with a cheaper level when the device cannot keep up. Every step is judged by the
 * frames right before and right after it, because a fight is not equally heavy all the time. When no step made anything faster
 * (a display that only refreshes 30 times a second, a busy processor) the first level comes back for good. */
export class FramePace {
  private readonly times: number[] = [];
  private settle = SETTLE;
  private readonly first: number;
  /** median before the latest step */
  private before = 0;
  private helped = false;
  private done = false;
  /** `last` = the cheapest level there is */
  constructor(public level: number, private readonly last: number) { this.first = level; }
  /** the new level when it changes, else null */
  sample(ms: number): number | null {
    if (this.done || (this.settle > 0 && this.settle--)) return null;
    this.times.push(ms);
    if (this.times.length < WINDOW) return null;
    const median = this.times.sort((a, b) => a - b)[WINDOW >> 1];
    this.times.length = 0;
    if (this.before) this.helped ||= median < this.before * .92;
    this.before = 0;
    if (median <= slow()) return null;
    if (this.level === this.last) {
      this.done = true;
      return this.helped || this.level === this.first ? null : (this.level = this.first);
    }
    this.before = median;
    this.settle = SETTLE;
    return ++this.level;
  }
}
