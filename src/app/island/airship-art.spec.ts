import { AIRSHIP_GAPS, AIRSHIP_PARTS, AIRSHIP_PRESETS, AIRSHIP_SLOTS, airshipHasAdjustableMount, airshipLayers, airshipSvg, DEFAULT_AIRSHIP, normalizeAirship } from './airship-art';

describe('airship art', () => {
  it('renders valid vector layers for older ship parts', () => {
    const base = { ...DEFAULT_AIRSHIP, envelope: 'cigar', hull: 'galleon' };
    for (const { id } of AIRSHIP_SLOTS) {
      for (const part of AIRSHIP_PARTS[id]) {
        const layers = airshipLayers({ ...base, [id]: part.id });
        for (const { src } of layers.filter(layer => layer.src.startsWith('data:'))) {
          const doc = new DOMParser().parseFromString(decodeURIComponent(src.slice(src.indexOf(',') + 1)), 'image/svg+xml');
          expect(doc.querySelector('parsererror')).withContext(`${id}/${part.id}`).toBeNull();
        }
      }
    }
    expect(airshipSvg({ ...base, mount: 'flush' })).toMatch(/transform="translate\(0 \d+\)"/);
  });

  it('restores every preset and uses the new classic on new saves', () => {
    expect(AIRSHIP_PRESETS.length).toBe(17);
    expect(normalizeAirship(null)).toEqual(DEFAULT_AIRSHIP);
    expect(airshipLayers(DEFAULT_AIRSHIP).some(layer => layer.src.endsWith('/classic-hull.webp'))).toBeTrue();
    for (const { id, look } of AIRSHIP_PRESETS) {
      expect(normalizeAirship(JSON.parse(JSON.stringify(look)))).toEqual(look);
      const images = airshipLayers(look).filter(layer => !layer.src.startsWith('data:'));
      expect(images.some(layer => layer.src.endsWith(`/${id}-hull.webp`) || layer.src.endsWith(`/${id}.webp`))).toBeTrue();
    }
  });

  it('migrates the previous starter and discards old recolors without replacing a saved fleet preset', () => {
    const legacy = { envelope: 'cigar', hull: 'galleon', wings: 'bird', deco: 'bunting', main: 'fuchsia', mount: 'flush' };
    expect(normalizeAirship(legacy)).toEqual({ ...DEFAULT_AIRSHIP, mount: 'flush', gap: 'near' });
    const moon = AIRSHIP_PRESETS.find(preset => preset.id === 'moon-court')!.look;
    expect(normalizeAirship({ ...moon, main: 'mint', envelopeDetail: 'sky', hullColor: 'fuchsia' })).toEqual(moon);
    expect(normalizeAirship({ envelope: 'nope', hull: 'royal', insignia: 'unknown' })).toEqual({ ...DEFAULT_AIRSHIP, hull: 'royal' });
  });

  it('varies suspension on layered boats without moving their hull insignia', () => {
    for (const { look } of AIRSHIP_PRESETS.filter(preset => airshipHasAdjustableMount(preset.look))) {
      const ornamentPositions = (mount: 'rigged' | 'flush') => airshipLayers({ ...look, insignia: 'both', mount })
        .filter(layer => layer.placement);
      expect(ornamentPositions('flush')).toEqual(ornamentPositions('rigged'));
      expect(ornamentPositions('rigged').length).toBe(2);
      const shifts = AIRSHIP_GAPS.map(({ id: gap }) =>
        airshipLayers({ ...look, gap }).find(layer => layer.src.endsWith('-envelope.webp'))?.shiftY ?? 0);
      expect(shifts[0]).toBeGreaterThan(shifts[1]);
      expect(shifts[1]).toBeGreaterThan(shifts[2]);
      const painted = airshipLayers(look);
      const rope = painted.findIndex(layer => layer.src.startsWith('data:'));
      const hull = painted.findIndex(layer => layer.src.endsWith('-hull.webp'));
      expect(rope).toBeGreaterThanOrEqual(0);
      expect(rope).toBeLessThan(hull);
    }
  });

  it('mounts the one-piece aircraft with fixed art for either previous saved setting', () => {
    const aircraft = AIRSHIP_PRESETS.find(preset => preset.id === 'aureate-wing')!.look;
    expect(airshipHasAdjustableMount(aircraft)).toBeFalse();
    expect(airshipLayers({ ...aircraft, mount: 'flush', gap: 'far' })).toEqual(airshipLayers(aircraft));
    expect(airshipLayers(aircraft)).toEqual([{ src: 'island/airships/aureate-wing.webp' }]);
  });
});
