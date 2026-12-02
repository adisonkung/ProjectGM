import { AIRSHIP_COLORS, AIRSHIP_GAPS, AIRSHIP_PARTS, AIRSHIP_PRESETS, AIRSHIP_SLOTS, airshipLayers, airshipSvg, DEFAULT_AIRSHIP, normalizeAirship } from './airship-art';

describe('airship art', () => {
  const parse = (svg: string) => new DOMParser().parseFromString(svg, 'image/svg+xml');

  it('every part and colour renders valid vector layers', () => {
    for (const slot of AIRSHIP_SLOTS) {
      for (const p of AIRSHIP_PARTS[slot.id]) {
        const layers = airshipLayers({ ...DEFAULT_AIRSHIP, [slot.id]: p.id });
        for (const { src } of layers.filter(layer => layer.src.startsWith('data:'))) {
          const doc = parse(decodeURIComponent(src.slice(src.indexOf(',') + 1)));
          expect(doc.querySelector('parsererror')).withContext(`${slot.id}/${p.id}`).toBeNull();
          expect(doc.documentElement.tagName).toBe('svg');
        }
      }
    }
    for (const c of AIRSHIP_COLORS) {
      const doc = parse(airshipSvg({ ...DEFAULT_AIRSHIP, main: c.id, accent: c.id, hullColor: c.id }));
      expect(doc.querySelector('parsererror')).withContext(c.id).toBeNull();
    }
  });

  it('restores painted presets and allows mixing them with original parts', () => {
    for (const { id, look } of AIRSHIP_PRESETS) {
      expect(normalizeAirship(JSON.parse(JSON.stringify(look)))).toEqual(look);
      if (id === 'classic') continue;
      const art = airshipLayers(look).filter(layer => !layer.src.startsWith('data:'));
      expect(art.map(layer => layer.src)).toEqual(['wings', 'envelope', 'hull', 'deco'].map(slot => `island/airships/${id}-${slot}.webp`));
      expect(art.every(layer => !layer.tint)).toBeTrue();
    }
    const mix = { ...DEFAULT_AIRSHIP, envelope: 'moon-court', wings: 'jade-dragon' };
    const mixedArt = airshipLayers(mix);
    expect(mixedArt.some(layer => layer.src.endsWith('moon-court-envelope.webp') && layer.tint)).toBeTrue();
    expect(mixedArt.some(layer => layer.src.endsWith('jade-dragon-wings.webp'))).toBeTrue();
    expect(mixedArt.some(layer => layer.src.startsWith('data:'))).toBeTrue();
  });

  it('uses the exact selected palette for painted layers without moving them', () => {
    const look = AIRSHIP_PRESETS[0].look;
    const paintedLayers = (main: string) => airshipLayers({ ...look, mount: 'flush', gap: 'far', main });
    const original = paintedLayers('original');
    const cyan = paintedLayers('cyan');
    expect(cyan.map(({ src, shiftY }) => ({ src, shiftY }))).toEqual(original.map(({ src, shiftY }) => ({ src, shiftY })));
    const [lift] = cyan.filter(layer => layer.tint);
    expect(lift.tint).toBe('#24cce4');
    expect(lift.detail?.mask).toBe(`island/airships/${look.envelope}-envelope-detail.webp`);
    expect(lift.detail?.tint).toBeUndefined();
    const { directColors: _directColors, ...legacy } = look;
    expect(normalizeAirship({ ...legacy, main: 'sky' }).main).toBe('original');
    expect(normalizeAirship({ ...look, main: 'sky' }).main).toBe('sky');
  });

  it('applies detail paint independently and preserves pre-split saves', () => {
    const look = AIRSHIP_PRESETS[0].look;
    const detailOnly = airshipLayers({ ...look, envelopeDetail: 'fuchsia' }).find(layer => !!layer.detail);
    expect(detailOnly?.tint).toBeUndefined();
    expect(detailOnly?.detail?.tint).toBe('#d53693');
    expect(airshipLayers({ ...look, main: 'cyan', envelopeDetail: 'cyan' }).every(layer => !layer.detail)).toBeTrue();
    const { envelopeDetail: _detail, ...legacy } = look;
    expect(normalizeAirship({ ...legacy, main: 'mint' }).envelopeDetail).toBe('mint');
    expect(normalizeAirship({ ...legacy, main: 'mint', envelopeDetail: 'original' }).envelopeDetail).toBe('original');
    const vector = parse(airshipSvg({ ...DEFAULT_AIRSHIP, envelopeDetail: 'fuchsia' }));
    expect(vector.querySelector('#envelope-detail stop[offset=".55"]')?.getAttribute('stop-color')).toBe('#d53693');
    expect(vector.querySelector('#a stop[offset=".55"]')?.getAttribute('stop-color')).toBe('#f4f1ea');
  });

  it('restores both mounting styles and defaults older looks to rigging', () => {
    const { mount: _mount, gap: _gap, directColors: _directColors, ...legacy } = DEFAULT_AIRSHIP;
    expect(normalizeAirship(legacy)).toEqual(DEFAULT_AIRSHIP);
    expect(normalizeAirship({ ...legacy, mount: 'unknown' })).toEqual(DEFAULT_AIRSHIP);
    expect(normalizeAirship({ ...legacy, mount: 'flush' }).mount).toBe('flush');
    expect(normalizeAirship({ ...legacy, mount: 'flush' }).gap).toBe('near');
    expect(normalizeAirship({ ...legacy, gap: 'far' }).gap).toBe('far');
  });

  it('raises the lift across the three gaps and keeps suspension behind the painted hull', () => {
    const look = AIRSHIP_PRESETS[0].look;
    for (const mount of ['rigged', 'flush'] as const) {
      const shifts = AIRSHIP_GAPS.map(({ id: gap }) => {
        const layers = airshipLayers({ ...look, gap, mount });
        return layers.find(layer => layer.src.endsWith('-envelope.webp'))?.shiftY ?? 0;
      });
      expect(shifts[0]).toBeGreaterThan(shifts[1]);
      expect(shifts[1]).toBeGreaterThan(shifts[2]);
    }
    const layers = airshipLayers(look);
    const rigIndex = layers.findIndex(layer => layer.src.startsWith('data:'));
    const hullIndex = layers.findIndex(layer => layer.src.endsWith('-hull.webp'));
    expect(rigIndex).toBeGreaterThanOrEqual(0);
    expect(rigIndex).toBeLessThan(hullIndex);
  });

  it('moves the lift module to the deck and removes the suspension ropes', () => {
    const painted = AIRSHIP_PRESETS[0].look;
    const suspended = airshipLayers(painted);
    const flush = airshipLayers({ ...painted, mount: 'flush' });
    expect(suspended.some(layer => layer.src.startsWith('data:'))).toBeTrue();
    expect(flush.some(layer => layer.src.startsWith('data:'))).toBeFalse();
    expect(flush.find(layer => layer.src.endsWith('-envelope.webp'))?.shiftY).toBeGreaterThan(0);
    expect(flush.find(layer => layer.src.endsWith('-hull.webp'))?.shiftY).toBeUndefined();
    expect(airshipSvg({ ...DEFAULT_AIRSHIP, mount: 'flush' })).toMatch(/transform="translate\(0 \d+\)"/);
  });

  it('3–4 slots with plenty of choice, unknown ids fall back to the default', () => {
    expect(AIRSHIP_SLOTS.length).toBe(4);
    for (const slot of AIRSHIP_SLOTS) expect(AIRSHIP_PARTS[slot.id].length).toBeGreaterThanOrEqual(8);
    expect(normalizeAirship({ envelope: 'nope', main: 'x', hull: 'royal' })).toEqual({ ...DEFAULT_AIRSHIP, hull: 'royal' });
    expect(normalizeAirship(null)).toEqual(DEFAULT_AIRSHIP);
    // a saved look is tiny
    expect(JSON.stringify(DEFAULT_AIRSHIP).length).toBeLessThan(200);
  });
});
