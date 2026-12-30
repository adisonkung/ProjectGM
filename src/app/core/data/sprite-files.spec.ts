import { TestBed } from '@angular/core/testing';
import { FxSpriteComponent } from '../../battle/fx-sprite/fx-sprite.component';
import { SPRITE_ATLAS } from './sprite-atlas';
import { gridCell, gridPosition, spriteUrl, stripGrid } from './sprite-files';
import { FX, SHEETS } from './sprites';
import { LEGACY_SHEETS } from '../../../testing/legacy-monsters';

/** optimised sprite files (tools/sprites/optimize.py → sprite-atlas.ts) */
describe('sprite files (optimised atlas)', () => {
  it('every sheet and FX file has an optimised entry (re-run `npm run sprites:optimize` after a bake)', () => {
    // legacy tower sheets exist only through the test fixture (not shipped, not optimised)
    const files = new Set([...Object.keys(SHEETS).filter(f => !LEGACY_SHEETS.has(f)), ...Object.values(FX).map(d => d.file)]);
    for (const f of files) expect(SPRITE_ATLAS[f]).withContext(f).toBeDefined();
    expect(spriteUrl('hero-kael.png')).toMatch(/^sprites\/opt\/hero-kael\.(webp|png)\?v=[0-9a-f]{8}$/);
    expect(spriteUrl('not-optimised.png')).toBe('sprites/not-optimised.png');
  });

  it('a phone gets the smaller copy of a strip, with frames of whole pixels in the same grid', async () => {
    expect(spriteUrl('hero-kael.png', true)).toBe(spriteUrl('hero-kael.png', false)); // a hero's own sheet shows every pixel
    const strips = Object.values(FX).filter(d => SPRITE_ATLAS[d.file]?.p);
    expect(strips.length).toBeGreaterThan(400);
    for (const d of strips.filter((_, i) => i % 60 === 0)) {
      const image = new Image(), grid = stripGrid(d.file, d.stripFrames ?? d.frames);
      image.src = '/' + spriteUrl(d.file, true);
      await image.decode();
      const w = image.naturalWidth / grid.cols, h = image.naturalHeight / grid.rows;
      expect([w, h]).withContext(d.file).toEqual([Math.round(w), Math.round(h)]);
      expect(w / d.w).withContext(d.file).toBeCloseTo(.625, 1);
      expect(h / d.h).withContext(d.file).toBeCloseTo(.625, 1);
    }
  });

  it('re-packed strips hold every frame; plain strips stay one row', () => {
    for (const d of Object.values(FX)) {
      const g = stripGrid(d.file, d.stripFrames ?? d.frames);
      expect(g.cols * g.rows).withContext(d.file).toBeGreaterThanOrEqual(d.stripFrames ?? d.frames);
      expect(g.cols * g.rows - (d.stripFrames ?? d.frames)).withContext(d.file).toBeLessThan(g.cols);
    }
    expect(stripGrid('fx-kael-ult-wave.png', 20)).toEqual({ cols: 9, rows: 3 });
    expect(stripGrid('fx-kael-s1-main.png', 10)).toEqual({ cols: 10, rows: 1 });
  });

  it('grid positions: column / row → background-position %', () => {
    const g = { cols: 9, rows: 3 };
    expect(gridCell(10, g)).toEqual([1, 1]);
    expect(gridPosition(10, g)).toBe('12.5% 50%');
    expect(gridPosition(0, { cols: 1, rows: 1 })).toBe('0% 0%');
    expect(gridPosition(4, { cols: 5, rows: 1 })).toBe('100% 0%');
  });

  it('the DOM FX plays a re-packed strip frame by frame through the grid', () => {
    const fixture = TestBed.createComponent(FxSpriteComponent);
    fixture.componentRef.setInput('name', 'kl-ult-wave');
    fixture.detectChanges();
    TestBed.flushEffects?.();
    fixture.detectChanges();
    const el = (fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.fx')!;
    expect(el.style.backgroundSize).toBe('900% 300%');
    expect(el.style.backgroundImage).toContain('sprites/opt/fx-kael-ult-wave');
  });
});
