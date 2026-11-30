import { AIRSHIP_COLORS, AIRSHIP_PARTS, AIRSHIP_SLOTS, airshipSvg, DEFAULT_AIRSHIP, normalizeAirship } from './airship-art';

describe('airship art', () => {
  const parse = (svg: string) => new DOMParser().parseFromString(svg, 'image/svg+xml');

  it('every part and colour draws a valid SVG', () => {
    for (const slot of AIRSHIP_SLOTS) {
      for (const p of AIRSHIP_PARTS[slot.id]) {
        const doc = parse(airshipSvg({ ...DEFAULT_AIRSHIP, [slot.id]: p.id }));
        expect(doc.querySelector('parsererror')).withContext(`${slot.id}/${p.id}`).toBeNull();
        expect(doc.documentElement.tagName).toBe('svg');
      }
    }
    for (const c of AIRSHIP_COLORS) {
      const doc = parse(airshipSvg({ ...DEFAULT_AIRSHIP, main: c.id, accent: c.id, hullColor: c.id }));
      expect(doc.querySelector('parsererror')).withContext(c.id).toBeNull();
    }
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
