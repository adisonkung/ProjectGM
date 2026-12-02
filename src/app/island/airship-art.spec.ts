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
    expect(AIRSHIP_PRESETS.length).toBe(19);
    expect(normalizeAirship(null)).toEqual(DEFAULT_AIRSHIP);
    expect(airshipLayers(DEFAULT_AIRSHIP).some(layer => layer.src.endsWith('/classic-hull.webp'))).toBeTrue();
    for (const { id, look } of AIRSHIP_PRESETS) {
      expect(normalizeAirship(JSON.parse(JSON.stringify(look)))).toEqual(look);
      const images = airshipLayers(look).filter(layer => !layer.src.startsWith('data:'));
      expect(images.some(layer => layer.src.endsWith(`/${id}-hull.webp`) || layer.src.endsWith(`/${id}.webp`))).toBeTrue();
    }
  });

  it('migrates the previous starter and discards old recolors without replacing an available preset', () => {
    const legacy = { envelope: 'cigar', hull: 'galleon', wings: 'bird', deco: 'bunting', main: 'fuchsia', mount: 'flush' };
    expect(normalizeAirship(legacy)).toEqual({ ...DEFAULT_AIRSHIP, mount: 'flush', gap: 'near' });
    const jade = AIRSHIP_PRESETS.find(preset => preset.id === 'jade-dragon')!.look;
    expect(normalizeAirship({ ...jade, main: 'mint', envelopeDetail: 'sky', hullColor: 'fuchsia' })).toEqual(jade);
    expect(normalizeAirship({ envelope: 'nope', hull: 'royal', insignia: 'unknown' })).toEqual({ ...DEFAULT_AIRSHIP, hull: 'royal' });
  });

  it('replaces Moon Court with the classic and keeps saved flags and suspension settings', () => {
    expect(AIRSHIP_PRESETS.some(preset => preset.id === 'moon-court')).toBeFalse();
    const retired = { envelope: 'moon-court', hull: 'moon-court', wings: 'moon-court', deco: 'moon-court' };
    expect(normalizeAirship({ ...retired, mount: 'flush', gap: 'far', insignia: 'both' }))
      .toEqual({ ...DEFAULT_AIRSHIP, mount: 'flush', gap: 'far', insignia: 'flag' });
    expect(normalizeAirship({ ...DEFAULT_AIRSHIP, insignia: 'crest' })).toEqual(DEFAULT_AIRSHIP);
  });

  it('varies suspension while leaving the flag fixed and painting ropes behind every other layer', () => {
    for (const { id, look } of AIRSHIP_PRESETS.filter(preset => airshipHasAdjustableMount(preset.look))) {
      const ornamentPositions = (mount: 'rigged' | 'flush') => airshipLayers({ ...look, insignia: 'flag', mount })
        .filter(layer => layer.placement);
      expect(ornamentPositions('flush')).toEqual(ornamentPositions('rigged'));
      expect(ornamentPositions('rigged').length).toBe(1);
      expect(ornamentPositions('rigged')[0].placement?.width).toBeGreaterThan(58);
      const shifts = AIRSHIP_GAPS.map(({ id: gap }) =>
        airshipLayers({ ...look, gap }).find(layer => layer.src.endsWith('-envelope.webp'))?.shiftY ?? 0);
      expect(shifts[0]).toBeGreaterThan(shifts[1]);
      expect(shifts[1]).toBeGreaterThan(shifts[2]);
      expect(decodeURIComponent(airshipLayers(look)[0].src)).withContext(id).toContain('stroke="#b9a184"');
      expect(airshipLayers({ ...look, mount: 'flush' }).some(({ src }) =>
        decodeURIComponent(src).includes('stroke="#b9a184"'))).withContext(id).toBeFalse();
    }
  });

  it('keeps the four integrated aircraft fixed, with a stern flag available for each', () => {
    const fixed = AIRSHIP_PRESETS.filter(preset => !airshipHasAdjustableMount(preset.look));
    expect(fixed.map(preset => preset.id)).toEqual(['aureate-wing', 'sapphire-regalia', 'crimson-drake', 'jade-orrery']);
    for (const { id, look } of fixed) {
      const base = [{ src: `island/airships/${id}.webp` }];
      expect(airshipLayers({ ...look, mount: 'flush', gap: 'far' })).toEqual(base);
      expect(airshipLayers(look)).toEqual(base);
      expect(airshipLayers({ ...look, insignia: 'flag' })[1].src).toBe('island/airships/island-stern-flag.webp');
    }
  });
});
