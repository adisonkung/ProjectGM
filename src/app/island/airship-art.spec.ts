import { AIRSHIP_COLORS, AIRSHIP_PARTS, AIRSHIP_PRESETS, AIRSHIP_SLOTS, airshipLayers, airshipSvg, DEFAULT_AIRSHIP, normalizeAirship } from './airship-art';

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
      const art = airshipLayers(look).filter(layer => !layer.src.startsWith('data:'));
      expect(art.map(layer => layer.src)).toEqual(['wings', 'envelope', 'hull', 'deco'].map(slot => `island/airships/${id}-${slot}.webp`));
      expect(art.every(layer => !layer.filter)).toBeTrue();
    }
    const mix = { ...DEFAULT_AIRSHIP, envelope: 'moon-court', wings: 'jade-dragon' };
    const mixedArt = airshipLayers(mix);
    expect(mixedArt.some(layer => layer.src.endsWith('moon-court-envelope.webp') && layer.filter)).toBeTrue();
    expect(mixedArt.some(layer => layer.src.endsWith('jade-dragon-wings.webp'))).toBeTrue();
    expect(mixedArt.some(layer => layer.src.startsWith('data:'))).toBeTrue();
  });

  it('3–4 slots with plenty of choice, unknown ids fall back to the default', () => {
    expect(AIRSHIP_SLOTS.length).toBe(4);
    for (const slot of AIRSHIP_SLOTS) expect(AIRSHIP_PARTS[slot.id].length).toBeGreaterThanOrEqual(8);
    expect(normalizeAirship({ envelope: 'nope', main: 'x', hull: 'royal' })).toEqual({ ...DEFAULT_AIRSHIP, hull: 'royal' });
    expect(normalizeAirship(null)).toEqual(DEFAULT_AIRSHIP);
    // a saved look is tiny
    expect(JSON.stringify(DEFAULT_AIRSHIP).length).toBeLessThan(160);
  });
});
