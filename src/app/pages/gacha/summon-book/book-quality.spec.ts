import type { FramePace } from '../../../shared/frame-pace';
import { BOOK_LEVELS, bookPace, bookScale, bookView, startLevel, stepBack } from './book-quality';

describe('summon book quality', () => {
  it('covers the screen with a 16:9 frame and draws only what the screen shows', () => {
    const phone = bookView(844, 390);
    expect(phone.fullW).toBe(844);
    expect(phone.fullH).toBeCloseTo(474.75, 2);
    expect(phone.x).toBe(0);
    expect(phone.y).toBeCloseTo(42.375, 2);
    const tablet = bookView(1024, 768);
    expect(tablet.fullH).toBeCloseTo(768, 6);
    expect(tablet.y).toBeCloseTo(0, 6);
    expect(tablet.x).toBeGreaterThan(100);
  });

  it('steps back in the close shot only when the frame loses its top and bottom', () => {
    expect(stepBack(bookView(1280, 720))).toBeCloseTo(1, 6);
    expect(stepBack(bookView(1024, 768))).toBeCloseTo(1, 6);
    expect(stepBack(bookView(844, 390))).toBeCloseTo(1.217, 3);
  });

  it('a phone draws about a million pixels, a computer keeps its full sharpness', () => {
    const px = (w: number, h: number, dpr: number, level: number) => w * h * bookScale(w, h, dpr, level) ** 2;
    expect(startLevel(844, 390, true)).toBe(2);
    expect(startLevel(1180, 820, true)).toBe(1);
    expect(startLevel(1440, 860, false)).toBe(0);
    expect(px(844, 390, 3, 2)).toBeCloseTo(BOOK_LEVELS[2].px, 0);
    expect(bookScale(1440, 860, 1, 0)).toBe(1);
    expect(bookScale(1440, 860, 2, 0)).toBe(2);
    expect(bookScale(700, 330, 1, 2)).toBe(1); // never sharper than the screen
  });

  const run = (pace: FramePace, frames: number, ms: (level: number) => number) => { for (let i = 0; i < frames; i++) pace.sample(ms(pace.level)); };

  it('keeps the level while frames are fast and ignores single slow frames', () => {
    const pace = bookPace(2);
    for (let i = 0; i < 400; i++) pace.sample(i % 9 ? 16.7 : 120);
    expect(pace.level).toBe(2);
  });

  it('draws less on a device that cannot keep up, and stops where it can', () => {
    const pace = bookPace(2);
    run(pace, 400, level => (level === 2 ? 34 : 17));
    expect(pace.level).toBe(3);
  });

  it('comes back to the first level when fewer pixels change nothing (30 Hz power saving)', () => {
    const pace = bookPace(2);
    run(pace, 400, () => 33.3);
    expect(pace.level).toBe(2);
    run(pace, 400, () => 33.3);
    expect(pace.level).toBe(2);
  });

  it('stays at the cheapest level when that helped', () => {
    const pace = bookPace(2);
    run(pace, 600, level => [0, 0, 90, 60, 40][level]);
    expect(pace.level).toBe(4);
  });
});
