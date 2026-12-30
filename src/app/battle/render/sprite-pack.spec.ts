import { FX, SHEETS } from '../../core/data/sprites';
import { SPRITE_ATLAS } from '../../core/data/sprite-atlas';
import { SPRITE_TRIM } from '../../core/data/sprite-trim';
import { decodeTrim, packFrames, packScale, scaleBox } from './sprite-pack';

describe('tight sprite frames', () => {
  it('reads two base-64 digits per number', () => {
    expect(decodeTrim('01020304' + '1000--__')).toEqual([{ x: 1, y: 2, w: 3, h: 4 }, { x: 64, y: 0, w: 62 * 64 + 62, h: 63 * 64 + 63 }]);
    expect(decodeTrim('')).toEqual([]);
  });

  it('places every visible frame once, apart from its neighbours and inside the pages', () => {
    const frames = Array.from({ length: 60 }, (_, i) => ({ w: 20 + (i * 37) % 180, h: 15 + (i * 53) % 140 }));
    frames[7] = { w: 0, h: 0 };
    const { pages, at } = packFrames(frames, 512);
    expect(at[7]).toBeNull();
    const boxes = at.flatMap((p, i) => (p ? [{ ...p, ...frames[i] }] : []));
    expect(boxes.length).toBe(59);
    for (const b of boxes) {
      expect(b.x + b.w).toBeLessThanOrEqual(pages[b.page].w);
      expect(b.y + b.h).toBeLessThanOrEqual(pages[b.page].h);
    }
    for (const p of pages) expect(Math.max(p.w, p.h)).toBeLessThanOrEqual(512);
    const apart = (a: typeof boxes[0], b: typeof boxes[0]) => a.page !== b.page || a.x + a.w < b.x || b.x + b.w < a.x || a.y + a.h < b.y || b.y + b.h < a.y;
    expect(boxes.every((a, i) => boxes.slice(i + 1).every(b => apart(a, b)))).toBeTrue();
  });

  it('a strip of clear frames needs no page', () => {
    expect(packFrames([{ w: 0, h: 0 }, { w: 0, h: 0 }], 4096)).toEqual({ pages: [], at: [null, null] });
  });

  it('shrinks only what is much sharper than the screen, never below half', () => {
    expect(packScale(100, 100)).toBe(1);
    expect(packScale(200, 100)).toBeCloseTo(.55, 5);
    expect(packScale(900, 100)).toBe(.5);
    expect(packScale(115, 100)).toBe(1);       // under 8 % to win
    expect(packScale(0, 100)).toBe(1);         // pixel art and character sheets
  });

  it('the generated table covers every frame of every optimised file', () => {
    for (const file of Object.keys(SPRITE_ATLAS)) {
      const sheet = SHEETS[file], fx = Object.values(FX).find(d => d.file === file);
      const count = sheet ? sheet.cols * sheet.rows : fx?.stripFrames ?? fx?.frames;
      expect(decodeTrim(SPRITE_TRIM[file] ?? '').length).withContext(file).toBe(count!);
    }
  });
});

describe('packFrames on whole blocks', () => {
  it('never puts two frames into one block of 4 × 4 pixels, and leaves a clear pixel after each', () => {
    const frames = [{ w: 13, h: 9 }, { w: 4, h: 4 }, { w: 0, h: 0 }, { w: 31, h: 17 }, { w: 7, h: 22 }];
    const { pages, at } = packFrames(frames, 64, 1, 4);
    const used = new Set<string>();
    frames.forEach((f, i) => {
      const p = at[i];
      if (!f.w) return expect(p).toBeNull();
      expect([p!.x % 4, p!.y % 4]).toEqual([0, 0]);
      expect(p!.x + f.w).toBeLessThan(pages[p!.page].w);
      expect(p!.y + f.h).toBeLessThan(pages[p!.page].h);
      for (let y = p!.y >> 2; y <= p!.y + f.h - 1 + 1 >> 2; y++) for (let x = p!.x >> 2; x <= p!.x + f.w >> 2; x++) {
        const key = `${p!.page}|${x}|${y}`;
        expect(used.has(key)).withContext(key).toBeFalse();
        used.add(key);
      }
    });
    for (const p of pages) expect([p.w % 4, p.h % 4]).toEqual([0, 0]);
  });
});

describe('scaleBox', () => {
  it('covers the shrunk rectangle and stays inside the smaller frame', () => {
    const box = { x: 10, y: 21, w: 33, h: 40 };
    expect(scaleBox(box, 1, 100, 80)).toBe(box);
    expect(scaleBox({ x: 5, y: 5, w: 0, h: 0 }, .625, 63, 50).w).toBe(0);
    const s = scaleBox(box, .625, 63, 50);
    expect(s.x).toBeLessThan(10 * .625);
    expect(s.y).toBeLessThan(21 * .625);
    expect(s.x + s.w).toBeGreaterThan(43 * .625);
    expect(s.y + s.h).toBeGreaterThan(61 * .625);
    const edge = scaleBox({ x: 0, y: 0, w: 100, h: 80 }, .625, 63, 50);
    expect(edge).toEqual({ x: 0, y: 0, w: 63, h: 50 });
  });
});
