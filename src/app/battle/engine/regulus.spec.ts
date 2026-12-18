import { RAIDS, raidStage } from '../../core/data/regulus';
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
      expect(other.pos.c).toBeGreaterThan(boss.pos.c);
      const pos = { ...boss.pos };
      run(17);
      expect(boss.pos).toEqual(pos);
      expect(log.some((e) => e.type === 'attack' && e.src === boss.id)).toBeTrue();
      expect(log.filter((e) => e.type === 'castStart' && e.src === boss.id).length).toBeGreaterThanOrEqual(2);
      for (const skill of ['royal_lance', 'treasury_rain']) {
        expect(log.some(e => e.type === 'skillActivated' && e.src === boss.id && e.skill === skill && e.targets.length === 1)).toBeTrue();
      }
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
