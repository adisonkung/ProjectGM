import { FX, SHEETS } from '../../core/data/sprites';
import { fxPoseAt } from './fx-clip';
import { StatusFxInstance, StatusFxPlayback } from './status-fx';

describe('generic status-owned visual lifecycle', () => {
  const root: StatusFxInstance = { source: 1, target: 2, status: 'root', sprite: 'hero-sylvara.png', at: { r: 1, c: 9 } };
  function scene() {
    let next = 0;
    const shown = new Map<number, { name: string; target: number; loop: boolean }>();
    const spawns: string[] = [];
    const playback = new StatusFxPlayback({
      spawn: (name, target, _at, loop) => { shown.set(++next, { name, target, loop }); spawns.push(name); return next; },
      remove: ids => ids.forEach(id => shown.delete(id)),
    });
    return { playback, shown, spawns };
  }

  it('grows once, loops the held strip across refreshes and plays the ending once when the root is over', () => {
    const s = scene();
    const names = () => [...s.shown.values()].map(f => f.name);
    s.playback.sync([root], 1);
    expect(names()).toEqual(['sy3-s2-vine-in-back', 'sy3-s2-vine-in', 'sy3-s2-vine-loop-back', 'sy3-s2-vine-loop']);
    expect([...s.shown.values()].filter(f => f.loop).map(f => f.name)).toEqual(['sy3-s2-vine-loop-back', 'sy3-s2-vine-loop']);
    s.playback.sync([root], 2.3);
    expect(names()).toEqual(['sy3-s2-vine-loop-back', 'sy3-s2-vine-loop']);
    s.playback.sync([root], 3.5); // refreshed status remains present; do not restart growth
    expect(s.spawns.length).toBe(4);
    s.playback.sync([], 4);
    expect(names()).toEqual(['sy3-s2-vine-out-back', 'sy3-s2-vine-out']);
    s.playback.sync([], 4.8);
    expect(names().length).toBe(2);
    s.playback.sync([], 4.9);
    expect(s.shown.size).toBe(0);
  });

  it('an early cleanse or death replaces growth/loop with the ending; a reset clears everything at once', () => {
    const s = scene();
    s.playback.sync([root, { ...root, target: 3 }], 0);
    expect(s.shown.size).toBe(8);
    s.playback.sync([{ ...root, target: 3 }], 0.1);
    expect([...s.shown.values()].filter(f => f.target === 2).map(f => f.name)).toEqual(['sy3-s2-vine-out-back', 'sy3-s2-vine-out']);
    s.playback.hold(1, 1000);      // an exclusive Ultimate holds the board: the ending waits too
    s.playback.sync([{ ...root, target: 3 }], 1.5);
    expect([...s.shown.values()].filter(f => f.target === 2).length).toBe(2);
    s.playback.clear(); s.playback.clear();
    expect(s.shown.size).toBe(0);
    const spawned = s.spawns.length;
    s.playback.sync([], 5);
    expect(s.spawns.length).toBe(spawned);
  });

  it('draws both layers of Bark Guard: the wreath behind the treant, the shield before him', () => {
    const guard: StatusFxInstance = { source: 1, target: 1, status: 'bark_guard', sprite: 'enemy-fa-elder-treant.png', at: { r: 1, c: 8 } };
    const s = scene();
    const names = () => [...s.shown.values()].map(f => f.name);
    s.playback.sync([guard], 0);
    expect(names()).toEqual(['et11-guard-on-back', 'et11-guard-on-front', 'et11-guard-back', 'et11-guard-front']);
    s.playback.sync([guard], .9);
    expect(names()).toEqual(['et11-guard-back', 'et11-guard-front']);
    s.playback.sync([], 1);
    expect(names()).toEqual(['et11-guard-off-back', 'et11-guard-off-front']);
  });

  it('holds a single frame and only flashes its accent while the status is present', () => {
    const sheet = 'enemy-fa-elder-treant.png', bound = SHEETS[sheet].statusFx!['bark_guard'];
    SHEETS[sheet].statusFx!['bark_guard'] = { start: 'fa-bark-guard-start', loop: 'fa-bark-guard-hold', accent: { fx: 'fa-bark-guard-glint', interval: 1.05 } };
    const guard: StatusFxInstance = { source: 1, target: 1, status: 'bark_guard',
      sprite: 'enemy-fa-elder-treant.png', at: { r: 1, c: 8 } };
    const s = scene();
    const hold = FX['fa-bark-guard-hold'];
    expect(fxPoseAt(hold, .27, true).visible).toBeFalse();
    for (const elapsed of [.28, .8, 4.95]) {
      expect(fxPoseAt(hold, elapsed, true)).toEqual({ frame: 4, alpha: .82, visible: true, done: false });
    }
    const names = () => [...s.shown.values()].map(f => f.name);
    s.playback.sync([guard], 0);
    expect(names()).toEqual(['fa-bark-guard-start', 'fa-bark-guard-hold']);
    s.playback.sync([guard], .9);
    expect(names()).toEqual(['fa-bark-guard-hold']);
    s.playback.sync([guard], 1.05);
    expect(names()).toEqual(['fa-bark-guard-hold', 'fa-bark-guard-glint']);
    s.playback.sync([guard], 1.3);
    expect(names()).toEqual(['fa-bark-guard-hold']);
    s.playback.sync([guard], 2.1);
    expect(names()).toEqual(['fa-bark-guard-hold', 'fa-bark-guard-glint']);
    s.playback.sync([], 2.2);
    expect(names()).toEqual([]);
    SHEETS[sheet].statusFx!['bark_guard'] = bound;
  });

  it('keeps Elder Treant’s aura after the phase-entry burst and removes it with the unit', () => {
    const enrage: StatusFxInstance = { ...root, target: 1, status: 'enraged_forest', sprite: 'enemy-fa-elder-treant.png' };
    const s = scene();
    s.playback.sync([enrage], 0);
    expect([...s.shown.values()].map(f => f.name)).toEqual(['fa-enraged', 'fa-enraged-aura']);
    s.playback.sync([enrage], 8);
    expect([...s.shown.values()]).toEqual([{ name: 'fa-enraged-aura', target: 1, loop: true }]);
    s.playback.sync([], 9);
    expect(s.shown.size).toBe(0);
  });

  it('keeps Han’s stone cues across refresh and removes both when their actual statuses disappear', () => {
    const iron: StatusFxInstance = { source: 1, target: 1, status: 'iron_body', sprite: 'hero-han.png', at: { r: 1, c: 5 } };
    const mountain = { ...iron, status: 'unshakable_mountain' };
    const s = scene();
    s.playback.sync([iron, mountain], 0);
    const ids = [...s.shown.keys()];
    expect([...s.shown.values()].map(f => f.name)).toEqual(['hn-s2-aura', 'hn8-ult-ward-back', 'hn8-ult-ward-front']);
    s.playback.sync([iron, mountain], 5.9);
    s.playback.sync([iron, mountain], 10);
    expect([...s.shown.keys()]).toEqual(ids); // refresh never duplicates or restarts the orbit
    for (const name of ['hn-s2-aura', 'hn8-ult-ward-front']) expect(fxPoseAt(FX[name], 100, true).visible).toBeTrue();
    s.playback.sync([mountain], 11);
    expect([...s.shown.values()].map(f => f.name)).toEqual(['hn8-ult-ward-back', 'hn8-ult-ward-front']);
    s.playback.sync([], 12);
    expect(s.shown.size).toBe(0);
  });

  it('uses the actual caster metadata; rejected/missing statuses and other casters never show Sylvara roots', () => {
    const s = scene();
    s.playback.sync([{ ...root, sprite: 'hero-mirelle.png' }, { ...root, status: 'chill' }], 0);
    expect(s.shown.size).toBe(0);
    s.playback.sync([root], 1);
    s.playback.sync([{ ...root, source: 8, sprite: 'hero-kael.png' }], 1.1);
    // only the ending of Sylvara's own root; Kael's root shows nothing
    expect([...s.shown.values()].map(f => f.name)).toEqual(['sy3-s2-vine-out-back', 'sy3-s2-vine-out']);
    s.playback.sync([{ ...root, source: 8, sprite: 'hero-kael.png' }], 2.1);
    expect(s.shown.size).toBe(0);
  });
});
