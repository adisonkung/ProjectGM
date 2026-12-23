import { FX } from '../../core/data/sprites';
import { FieldLifecycleEvent } from '../engine/fields';
import { FieldFxPlayback } from './field-fx';

describe('generic field visual lifecycle', () => {
  const start: FieldLifecycleEvent = { type: 'FIELD_STARTED', fieldId: 1, src: 3, at: { r: 1, c: 9 }, area: 'ADJACENT_8', duration: 6 };
  function scene() {
    let next = 0;
    const shown = new Map<number, { name: string; loop: boolean }>();
    const spawned: string[] = [];
    const player = new FieldFxPlayback({
      spawn: (name, _at, loop) => { const id = ++next; shown.set(id, { name, loop }); spawned.push(name); return id; },
      remove: ids => ids.forEach(id => shown.delete(id)),
    });
    return { player, shown, spawned };
  }

  it('starts once, loops independently of caster animation, reprojects the fixed world cell and shatters once at natural expiry', () => {
    const s = scene();
    s.player.handle(start, 'hero-mirelle.png', 16, 2);
    s.player.handle(start, 'hero-mirelle.png', 16, 2);
    expect(s.spawned).toEqual(['mf8-ult-rise-front', 'mf8-ult-rise-back']);
    s.player.advance(5); // cast animation and formation have ended, but the field is still alive
    expect([...s.shown.values()]).toEqual([{ name: 'mf8-ult-hold-front', loop: true }, { name: 'mf8-ult-hold-back', loop: true }]);
    expect([...s.player.positions(20).values()]).toEqual([{ r: 1, c: 5 }, { r: 1, c: 5 }]);
    const end: FieldLifecycleEvent = { ...start, type: 'FIELD_ENDED', reason: 'EXPIRED' };
    s.player.handle(end, undefined, 999, 8); // uses the stored field, never a moving/dead target or new origin
    s.player.handle(end, undefined, 999, 8);
    expect([...s.shown.values()].map(f => f.name)).toEqual(['mf8-ult-shatter-front', 'mf8-ult-shatter-back']);
    expect(s.spawned.filter(n => n === 'mf8-ult-shatter-front').length).toBe(1);
    s.player.advance(10);
    expect(s.shown.size).toBe(0);
  });

  it('source death and stage clear cancel startup/loop immediately, with no expiry shatter or late visuals', () => {
    for (const reason of ['SOURCE_DIED', 'CLEARED'] as const) {
      const s = scene();
      s.player.handle(start, 'hero-mirelle.png', 0, 0);
      s.player.handle({ ...start, type: 'FIELD_ENDED', reason }, undefined, 0, 0.2);
      s.player.advance(10);
      expect(s.shown.size).toBe(0);
      expect(s.spawned).toEqual(['mf8-ult-rise-front', 'mf8-ult-rise-back']);
    }
    const s = scene();
    s.player.handle(start, 'hero-mirelle.png', 0, 0);
    s.player.clear();
    expect(s.shown.size).toBe(0);
    expect(s.player.positions(0).size).toBe(0);
  });

  it('hands the ice rise to one held domain and cancels it without an expiry explosion', () => {
    const s = scene();
    s.player.handle(start, 'hero-mirelle.png', 0, 0);
    s.player.advance(0.79);
    expect(s.spawned).toEqual(['mf8-ult-rise-front', 'mf8-ult-rise-back']);
    s.player.advance(0.8);
    expect([...s.shown.values()]).toEqual([{ name: 'mf8-ult-hold-front', loop: true }, { name: 'mf8-ult-hold-back', loop: true }]);
    s.player.advance(4.8);
    expect(s.spawned.filter(n => n === 'mf8-ult-hold-front').length).toBe(1);
    s.player.handle({ ...start, type: 'FIELD_ENDED', reason: 'SOURCE_DIED' }, undefined, 0, 4.8);
    s.player.advance(8);
    expect(s.shown.size).toBe(0);
    expect(s.spawned).not.toContain('mf8-ult-shatter-front');
  });

  it('does not expire old effects during an exclusive action', () => {
    const s = scene();
    s.player.handle({ ...start, area: 'RECT_3X2', duration: 3, interval: 0.25 }, 'hero-sylvara.png', 0, 0);
    const shown = [...s.shown.keys()];
    s.player.hold(3, 999);
    s.player.advance(3.1);
    for (const id of shown) expect(s.shown.has(id)).toBeTrue();
    expect(s.spawned.filter(n => n === 'sw6-ult-skyfall').length).toBe(1);
  });

  it('plays one looping rain shower for the whole field and rotates two impacts per authoritative pulse', () => {
    const s = scene();
    const field: FieldLifecycleEvent = { ...start, area: 'RECT_3X2', duration: 3, interval: 0.25 };
    s.player.handle(field, 'hero-sylvara.png', 16, 0);
    expect([...s.shown.values()].filter(f => f.name === 'sw6-ult-skyfall')).toEqual([{ name: 'sw6-ult-skyfall', loop: true }]);
    for (let index = 0; index < 12; index++) {
      s.player.advance(index * 0.25 + 0.2);
      const pulse: FieldLifecycleEvent = { ...field, type: 'FIELD_PULSED', index };
      s.player.handle(pulse, undefined, 999, (index + 1) * 0.25);
      s.player.handle(pulse, undefined, 999, (index + 1) * 0.25);
    }
    expect(s.spawned.filter(n => n === 'sw6-ult-skyfall').length).toBe(1);
    expect(s.spawned.filter(n => n === 'sw6-ult-strike').length).toBe(24);
    s.player.handle({ ...field, type: 'FIELD_ENDED', reason: 'EXPIRED' }, undefined, 999, 3);
    expect([...s.shown.values()].some(f => f.name === 'sw6-ult-skyfall')).toBeFalse();
    // the ring and the crown above it open and close together (`FxDef.pair`)
    for (const n of ['sw6-ult-meadow-in', 'sw6-ult-open', 'sw6-ult-meadow-out', 'sw6-ult-close']) expect(s.spawned.filter(x => x === n).length).withContext(n).toBe(1);
    const positions = [...s.player.positions(20).values()];
    expect(positions).toContain({ r: 1.5, c: 5 }); // residual on the field centre, fixed world cell
    s.player.advance(7);
    expect(s.shown.size).toBe(0);
  });

  it('cancels the falling shower on source death, stage clear or reset', () => {
    for (const reason of ['SOURCE_DIED', 'CLEARED'] as const) {
      const s = scene();
      const field: FieldLifecycleEvent = { ...start, area: 'RECT_3X2', duration: 3, interval: 0.25 };
      s.player.handle(field, 'hero-sylvara.png', 0, 0);
      s.player.advance(0.1);
      expect(s.spawned).toContain('sw6-ult-skyfall');
      s.player.handle({ ...field, type: 'FIELD_ENDED', reason }, undefined, 0, 0.2);
      s.player.advance(20);
      expect(s.shown.size).toBe(0);
      expect(s.spawned.filter(n => n === 'sw6-ult-skyfall').length).toBe(1);
      expect(s.spawned).not.toContain('sw6-ult-strike');
      expect(s.spawned).not.toContain('sw6-ult-close');
    }
  });

  it('missing field presentation does not manufacture assets or affect combat', () => {
    const s = scene();
    s.player.handle(start, 'hero-kael.png', 0, 0);
    expect(s.spawned).toEqual([]);
  });
});

/** both depth layers of one of her effects */
const both = (n: 'rise' | 'hold' | 'leave') => [`el9-ult-${n}-front`, `el9-ult-${n}-back`];

describe('Elira sequential dome field ownership', () => {
  it('plays two complete cycles after formation on the same ground through expiry, each with its far side', () => {
    for (const side of ['back', 'front']) {
      const [opening, loop, end] = ['rise', 'hold', 'leave'].map(n => FX[`el9-ult-${n}-${side}`]);
      expect(opening.frames * opening.frameMs + 2 * loop.frames * loop.frameMs).toBeCloseTo(6000, 6);
      for (const clip of [opening, loop, end]) {
        expect([clip.at, clip.dy, clip.attach]).toEqual(['target', 27.25, false]);
        expect(clip.pair).toBe(side === 'front' ? clip.file.replace(/^fx-elira(.*)-front\.png$/, 'el9$1-back') : undefined);
      }
    }
  });
  const start: FieldLifecycleEvent = { type: 'FIELD_STARTED', fieldId: 12, src: 1, at: { r: 1, c: 2 }, area: 'RECT_6X3', duration: 6, interval: 1 };
  function scene() {
    let id = 0;
    const live = new Map<number, string>(); const spawned: string[] = [];
    const player = new FieldFxPlayback({ spawn: (name) => { spawned.push(name); live.set(++id, name); return id; }, remove: ids => ids.forEach(n => live.delete(n)) });
    return { player, live, spawned };
  }
  it('centres the even-width footprint, forms once then starts one loop after formation and dissolves once at expiry', () => {
    const s = scene();s.player.handle(start, 'hero-elira.png', 16, .5);s.player.handle(start, 'hero-elira.png', 16, .5);
    expect(s.spawned).toEqual(both('rise'));
    expect([...s.player.positions(16).values()]).toEqual([{ r: 1, c: 2.5 }, { r: 1, c: 2.5 }]);
    s.player.advance(1.29 - .5);expect(s.spawned).toEqual(both('rise'));
    s.player.advance(1.3);s.player.advance(4);
    expect([...s.live.values()]).toEqual(both('hold'));expect(s.spawned).toEqual([...both('rise'), ...both('hold')]);
    const end: FieldLifecycleEvent = { ...start, type: 'FIELD_ENDED', reason: 'EXPIRED' };
    s.player.handle(end, undefined, 0, 6.5);s.player.handle(end, undefined, 0, 6.5);
    expect([...s.live.values()]).toEqual(both('leave'));
    expect([...s.player.positions(20).values()]).toEqual([{ r: 1, c: -1.5 }, { r: 1, c: -1.5 }]);
    s.player.advance(7.6);expect(s.live.size).toBe(0);
  });
  it('cancels a pending loop on early death/clear/reset with no delayed dome or natural-expiry dissolve', () => {
    for (const reason of ['SOURCE_DIED', 'CLEARED'] as const) {
      const s = scene();s.player.handle(start,'hero-elira.png',0,0);
      s.player.handle({...start,type:'FIELD_ENDED',reason},undefined,0,.2);s.player.advance(20);
      expect(s.live.size).toBe(0);expect(s.spawned).toEqual(both('rise'));
    }
    const s=scene();s.player.handle(start,'hero-elira.png',0,0);s.player.clear();s.player.advance(20);
    expect(s.live.size).toBe(0);expect(s.spawned).toEqual(both('rise'));
  });
  it('keeps the reflected right home zone at its true midpoint and clears an active loop', () => {
    const s=scene();s.player.handle({...start,at:{r:1,c:12}},'hero-elira.png',0,0);s.player.advance(2);
    expect([...s.player.positions(0).values()]).toEqual([{r:1,c:12.5},{r:1,c:12.5}]);
    s.player.handle({...start,type:'FIELD_ENDED',reason:'SOURCE_DIED'},undefined,99,2);
    expect(s.live.size).toBe(0);expect(s.spawned).not.toContain('el9-ult-leave-front');
  });
});


describe('target-centred sanctuary visuals', () => {
  it('keeps Formation, Loop and Dissolve at the exact target point, including corners and camera movement', () => {
    for (const at of [{ r: 1, c: 7 }, { r: 0, c: 0 }, { r: 2, c: 15 }]) {
      let next = 0; const live = new Map<number, string>();
      const p = new FieldFxPlayback({ spawn: name => { live.set(++next, name); return next; }, remove: ids => ids.forEach(id => live.delete(id)) });
      const start: FieldLifecycleEvent = { type: 'FIELD_STARTED', fieldId: 1, src: 1, at, area: 'RECT_6X3_CENTERED', duration: 6, interval: 1 };
      p.handle(start, 'hero-elira.png', 16, .5);
      expect([...p.positions(16).values()]).toEqual([at, at]);
      p.advance(1.3); expect([...live.values()]).toEqual(both('hold'));
      expect([...p.positions(18).values()]).toEqual([{ r: at.r, c: at.c - 2 }, { r: at.r, c: at.c - 2 }]);
      p.handle({ ...start, type: 'FIELD_ENDED', reason: 'EXPIRED' }, undefined, 0, 6.5);
      expect([...live.values()]).toEqual(both('leave'));
      expect([...p.positions(16).values()]).toEqual([at, at]);
      p.advance(7.6); expect(live.size).toBe(0);
    }
  });
});
