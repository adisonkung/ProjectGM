import { RAIDS, raidStage, REGULUS_SKILLS } from '../../core/data/regulus';
import { HERO_BY_ID } from '../../core/data/heroes';
import { heroStats } from '../../core/rules/stats';
import { createBattle } from '../battle-session';
import { BattleEvent } from './battle-engine';

describe('Regulus duel', () => {
  for (const tier of RAIDS) for (const first of [0, 1])
    it(tier.id + ' requires both ruby and both energy seals, starting with seal ' + first, () => {
      const hero = HERO_BY_ID['garrick'];
      const engine = createBattle({
        stage: raidStage(tier),
        allies: [
          {
            heroId: hero.id,
            name: hero.name,
            cls: hero.cls,
            heroUid: 1,
            stats: { ...heroStats(hero, { uid: 1, templateId: hero.id, level: 1, potential: 'B' }), hp: 99999 },
            pos: { r: 0, c: 1 },
          },
        ],
        seed: 7,
      });
      const log: BattleEvent[] = [];
      function run(n: number) {
        for (let i = 0; i < n * 20 && !engine.result; i++) {
          engine.step(0.05);
          log.push(...engine.drainEvents());
        }
      }
      run(2);
      const seals = engine.units.filter(u => u.boss);
      expect(seals.length).toBe(2);
      const [boss, other] = seals;
      expect(boss.maxHp + other.maxHp).toBe(tier.hp);
      expect(seals.map(s => s.pos)).toEqual([{ r: 1, c: 12 }, { r: 1, c: 14 }]);
      const pos = { ...boss.pos };
      run(17);
      expect(boss.pos).toEqual(pos);
      expect(log.some((e) => e.type === 'attack' && e.src === boss.id)).toBeTrue();
      expect(log.filter((e) => e.type === 'castStart' && e.src === boss.id).length).toBeGreaterThanOrEqual(2);
      for (const skill of ['royal_lance', 'treasury_rain']) {
        expect(log.some(e => e.type === 'skillActivated' && e.src === boss.id && e.skill === skill && e.targets.length === 1)).toBeTrue();
      }
      const strikes = log.filter(e => e.type === 'barrageImpact');
      expect(strikes.map(e => e.cell.c)).toEqual(Array.from({ length: 16 }, (_, i) => 15 - i));
      expect(strikes.flatMap(e => e.targets).length).toBeLessThanOrEqual(1);
      expect(log.some(e => (e.type === 'attack' || e.type === 'castStart') && e.src === other.id)).toBeFalse();
      const hit = (index: number) => engine['applyDamage'](seals[index], tier.hp, false);
      engine.setFocus(seals[first].id);
      hit(first);
      hit(first);
      expect(engine.focusTargetId).toBeNull();
      expect(engine.setFocus(seals[first].id)).toBeNull();
      expect(seals[first].hp).toBe(tier.hp / 4);
      expect(seals[first].targetable).toBeFalse();
      expect(seals[1 - first].targetable).toBeTrue();
      expect(engine.metrics.bossPhaseReached).toBe(0);
      const afterFirst = log.length;
      run(5);
      const action = (e: BattleEvent) => (e.type === 'attack' || e.type === 'castStart') && e.src === seals[1 - first].id;
      expect(log.slice(afterFirst).some(action)).toBeTrue();
      hit(1 - first);
      hit(first);
      hit(1 - first);
      expect(seals.every(s => s.targetable && s.hp === tier.hp / 4)).toBeTrue();
      log.push(...engine.drainEvents());
      const phaseStart = log.length;
      run(2.15);
      expect(log.slice(phaseStart).some(action)).toBeFalse();
      run(5);
      expect(log.slice(phaseStart).some(action)).toBeTrue();
      expect(log.filter(e => e.type === 'bossPhase').length).toBe(1);
      hit(1 - first);
      expect(engine.metrics.bossDiedAt).toBeNull();
      const beforeLast = log.length;
      run(6);
      expect(engine.result).toBeFalsy();
      expect(log.slice(beforeLast).some(e => (e.type === 'attack' || e.type === 'castStart') && e.src === seals[first].id)).toBeTrue();
      hit(first);
      run(3);
      expect(engine.result).toBe('win');
      engine.dispose();
    });
});

describe('Imperial barrage', () => {
  function encounter(lanes: number[], seed = 7) {
    const hero = HERO_BY_ID['garrick'];
    const e = createBattle({
      stage: raidStage(RAIDS[0]),
      allies: lanes.map((c, r) => ({
        heroId: hero.id, name: hero.name, cls: hero.cls, heroUid: r + 1, pos: { r, c },
        stats: { ...heroStats(hero, { uid: r + 1, templateId: hero.id, level: 1, potential: 'B' }), hp: 99999 },
      })),
      seed,
    });
    for (let i = 0; i < 50 && e.fightTime === 0; i++) e.step(.05);
    const seals = e.units.filter(u => u.boss);
    const heroes = e.units.filter(u => u.side === 'ally');
    for (const h of heroes) h.castLock = 30;
    const boss = seals[0];
    e.drainEvents();
    const skill = REGULUS_SKILLS['imperial_barrage'];
    boss.monster!.currentSkillId = skill.id;
    boss.monster!.state = 'CASTING';
    e['beginCast'](boss, skill);
    const cast = e.drainEvents().find(ev => ev.type === 'castStart')!;
    const run = (ticks: number) => {
      for (let i = 0; i < ticks; i++) e.step(.05);
      return e.drainEvents().filter(ev => ev.type === 'barrageImpact');
    };
    return { e, heroes, seals, pattern: cast.barrage!, run };
  }

  it('locks a crowded lane, warns first and hits only those present at each impact', () => {
    const { e, heroes, pattern, run } = encounter([0, 2, 2]);
    expect(pattern.lane).toBe(2);
    expect(pattern.weapons.length).toBe(16);
    expect(new Set(pattern.weapons).size).toBeGreaterThan(1);
    expect(run(44)).toEqual([]);
    // One hero leaves, another enters after the warning. The warning must not retarget.
    heroes[0].pos.r = 2;
    heroes[1].pos.r = 0;
    const events = run(55);
    expect(events.length).toBe(16);
    expect(events.every(ev => ev.cell.r === 2)).toBeTrue();
    expect(events.flatMap(ev => ev.targets)).toEqual([heroes[0].id, heroes[2].id]);
    e.dispose();
  });

  it('uses the battle seed to choose only among tied occupied lanes', () => {
    function roll(seed: number) {
      const { e, pattern } = encounter([0, 2], seed);
      e.dispose();
      return pattern;
    }
    expect(roll(7)).toEqual(roll(7));
    expect([...new Set(Array.from({ length: 12 }, (_, i) => roll(i + 1).lane))].sort()).toEqual([0, 2]);
  });

  it('continues when one seal falls but cancels remaining impacts on the phase change', () => {
    const { e, seals, run } = encounter([1]);
    expect(run(51).length).toBeGreaterThan(0);
    e['applyDamage'](seals[0], seals[0].maxHp, false);
    expect(run(9).every(ev => ev.src === seals[1].id)).toBeTrue();
    e['applyDamage'](seals[1], seals[1].maxHp, false);
    expect(run(45)).toEqual([]);
    e.dispose();
  });
});
