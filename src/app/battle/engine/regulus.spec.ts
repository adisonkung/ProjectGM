import { RAIDS, raidStage } from '../../core/data/regulus';
import { HERO_BY_ID } from '../../core/data/heroes';
import { heroStats } from '../../core/rules/stats';
import { createBattle } from '../battle-session';
import { BattleEvent } from './battle-engine';

describe('Regulus duel', () => {
  for (const tier of RAIDS)
    it(tier.id + ' holds position, casts, opens the vault once and can die', () => {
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
      const boss = engine.units.find((u) => u.boss)!;
      const pos = { ...boss.pos };
      run(17);
      expect(boss.pos).toEqual(pos);
      expect(log.some((e) => e.type === 'attack' && e.src === boss.id)).toBeTrue();
      expect(log.filter((e) => e.type === 'castStart' && e.src === boss.id).length).toBeGreaterThanOrEqual(2);
      for (const skill of ['royal_lance', 'treasury_rain']) {
        expect(log.some(e => e.type === 'skillActivated' && e.src === boss.id && e.skill === skill && e.targets.length === 1)).toBeTrue();
      }
      boss.hp = boss.maxHp * 0.45;
      for (let i = 0; i < 100 && !log.some(e => e.type === 'bossPhase'); i++) run(.05);
      const phaseStart = log.length;
      run(2.15);
      const action = (e: BattleEvent) => (e.type === 'attack' || e.type === 'castStart') && e.src === boss.id;
      expect(log.slice(phaseStart).some(action)).toBeFalse();
      run(5);
      expect(log.slice(phaseStart).some(action)).toBeTrue();
      expect(log.filter((e) => e.type === 'bossPhase').length).toBe(1);
      boss.hp = 1;
      run(15);
      expect(engine.result).toBe('win');
      engine.dispose();
    });
});
