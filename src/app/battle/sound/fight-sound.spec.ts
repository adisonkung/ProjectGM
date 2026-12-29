import { TestBed } from '@angular/core/testing';
import { KINDS, relicFxName } from '../../core/data/artifacts';
import { RELIC_SOUNDS } from '../../core/data/fight-sounds.generated';
import { HERO_BY_ID } from '../../core/data/heroes';
import { RAIDS, raidStage } from '../../core/data/regulus';
import { FX } from '../../core/data/sprites';
import { heroStats } from '../../core/rules/stats';
import { createBattle } from '../battle-session';
import { BattleEvent } from '../engine/battle-engine';
import { fightSoundFiles, FightSound } from './fight-sound';

const TICK = 0.05;

/** what is heard of the events of a fight, with the second it begins; the clock of the speaker is the clock of the fight */
function listener() {
  const f = TestBed.inject(FightSound), heard: { file: string; at: number }[] = [];
  let clock = 0;
  spyOn(f, 'now').and.callFake(() => clock);
  spyOn(f, 'play').and.callFake(v => { heard.push({ file: v.file, at: clock + v.delay }); return null; });
  const step = (events: BattleEvent[], who: Parameters<FightSound['hear']>[1]) => {
    f.advance(TICK);
    clock += TICK;
    for (const e of events) f.hear(e, who, 1);
    f.flush(1, TICK);
  };
  return { f, heard, step, count: (file: string) => heard.filter(h => h.file === file).length };
}

describe('the sounds of a fight', () => {
  beforeEach(() => TestBed.configureTestingModule({ providers: [FightSound] }));

  function duel() {
    const hero = HERO_BY_ID['garrick'], ear = listener();
    const e = createBattle({
      stage: raidStage(RAIDS[0]), seed: 7,
      allies: [{ heroId: hero.id, name: hero.name, cls: hero.cls, heroUid: 1, pos: { r: 0, c: 1 },
        stats: { ...heroStats(hero, { uid: 1, templateId: hero.id, level: 1, potential: 'B' }), hp: 99999, atk: 0 } }],
    });
    const log: BattleEvent[] = [];
    const run = (seconds: number, until?: (all: BattleEvent[]) => boolean) => {
      for (let t = 0; t < seconds; t += TICK) {
        e.step(TICK);
        const events = e.drainEvents();
        log.push(...events);
        ear.step(events, id => e.units.find(u => u.id === id));
        if (until?.(log)) return;
      }
    };
    run(2);
    const stones = e.units.filter(u => u.boss);
    return { e, ear, log, run, stones, strike: (i: number) => e['applyDamage'](stones[i], stones[i].maxHp, false) };
  }
  const landed = (log: BattleEvent[]) => log.filter(e => e.type === 'barrageImpact').length;

  it('hears each weapon of the Imperial Barrage that lands, and none that never does', () => {
    const { e, ear, log, run, strike } = duel(), hits = () => ear.count('rg-stake') + ear.count('rg-axe');
    run(12, all => landed(all) === 5);
    expect(landed(log)).toBe(5);
    expect(hits()).toBe(5);
    // the first stone breaks: the throne goes on throwing
    strike(0);
    run(TICK * 6);
    expect(landed(log)).toBeGreaterThan(5);
    expect(hits()).toBe(landed(log));
    // the second one wakes him: what is still in the air is gone
    strike(1);
    run(TICK * 3);
    const then = hits();
    run(1.4);
    expect(hits()).toBe(then);
    expect(ear.count('rg-awake')).toBe(0);
    run(0.4);
    expect(ear.count('rg-awake')).toBe(1);
    e.dispose();
  });

  it('breaks a ruby, wakes him, breaks a core and is beaten only with the last one', () => {
    const { e, ear, run, strike } = duel();
    const after = (i: number) => { const n = ear.heard.length; strike(i); run(0.3); return ear.heard.slice(n).map(h => h.file); };
    expect(after(0)).toContain('rg-shatter');
    expect(after(1)).toContain('rg-shatter');
    run(3);
    expect(ear.count('rg-roar')).toBe(1);
    const core = after(0);
    expect(core).toContain('rg-core');
    run(2);
    expect(ear.count('boss-fall')).toBe(0);
    expect(after(1)).toContain('rg-core');
    run(2);
    expect(ear.count('boss-fall')).toBe(1);
    e.dispose();
  });

  it('gives every artifact a sound that is over with its picture', () => {
    for (const kind of KINDS) {
      const def = RELIC_SOUNDS[`${kind}-relic`], fx = FX[relicFxName(kind)];
      expect(def?.cues.length).withContext(kind).toBeGreaterThan(0);
      for (const c of def.cues) expect(c[1]).withContext(kind).toBeLessThan(fx.frames * fx.frameMs / 1000);
      expect(fightSoundFiles([kind]).length).withContext(kind).toBeGreaterThan(0);
    }
    expect(fightSoundFiles(['garrick'])).not.toContain('rl-bell');
  });

  it('thins the weapons of a barrage in a fight at x4, but never the last one', () => {
    const { f, heard } = listener();
    for (let n = 0; n < 16; n++) {
      f.hear({ type: 'barrageImpact', src: 1, skill: 'imperial_barrage', index: n, cell: { r: 1, c: 15 - n }, targets: [] }, () => undefined, 4);
      f.flush(4, 0.0375);
      f.advance(0.15);
      (f.now as jasmine.Spy).and.returnValue((n + 1) * 0.0375);
    }
    const down = heard.filter(h => h.file === 'rg-stake' || h.file === 'rg-axe').length;
    expect(down).toBeGreaterThanOrEqual(7);
    expect(down).toBeLessThanOrEqual(9);
    expect(heard.some(h => h.file === 'slam-2')).toBeTrue();
  });

  it('hears an artifact once however many it strikes, and with the ultimate of the one who wears it', () => {
    const { f, heard, step, count } = listener(), nobody = () => undefined;
    const thorn = (dst: number): BattleEvent => ({ type: 'artifact', src: 1, dst, kind: 'crimson_thorn' });
    step([thorn(11), thorn(12), thorn(13)], nobody);
    for (let i = 0; i < 10; i++) step([], nobody);
    expect(count('rl-thorn')).toBe(RELIC_SOUNDS['crimson_thorn-relic'].cues.length);
    // everyone else holds still while hero 1 has the field: his own artifact is heard, the one of hero 2 waits
    heard.length = 0;
    f.hear({ type: 'artifact', src: 1, dst: 1, kind: 'fate_hourglass' }, nobody, 1);
    f.hear({ type: 'artifact', src: 2, dst: 11, kind: 'night_fang' }, nobody, 1);
    for (let i = 0; i < 20; i++) { f.advance(TICK, 1); f.flush(1, TICK, 0, 1); }
    expect(count('rl-time')).toBe(1);
    expect(count('rl-fang')).toBe(0);
    for (let i = 0; i < 4; i++) step([], nobody);
    expect(count('rl-fang')).toBe(1);
  });
});
