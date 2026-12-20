import { ENEMIES } from '../../core/data/enemies';
import { kitOf } from '../../core/data/hero-skills';
import { newGameState } from '../../core/data/starter';
import { StarPath } from '../../core/models/constellation';
import { editConstellation } from '../../core/rules/constellation';
import { teamToUnits } from '../../core/rules/team';
import { BattleEngine } from './battle-engine';
import { breakPowerOf } from './skill-system';

describe('Constellation in combat', () => {
  function encounter(path?: StarPath) {
    const s = newGameState();
    if (path) s.heroes[0] = editConstellation(s.heroes[0], { path, rank: 6 });
    const e = new BattleEngine({
      allies: teamToUnits(s.team.slice(0, 1), s.heroes),
      stage: { floor: 1, mode: 'eliminate', timeLimit: 100, enemies: [{ enemy: 'forest_slime', r: 1, c: 1 }] },
      enemyTemplates: ENEMIES, seed: 7,
    });
    e.step(.05);
    const hero = e.units.find(u => u.heroUid === 1)!;
    const foe = e.units.find(u => u.side !== hero.side)!;
    return { e, hero, foe };
  }

  it('increases a basic hit without adding a hit or gauge, including with identical crit rolls', () => {
    const strike = (path?: StarPath) => {
      const { e, hero, foe } = encounter(path);
      foe.hp = foe.maxHp = 10000;
      hero.mana = 0;
      e.drainEvents();
      e.skills.applyEffects(hero, kitOf('bailong', 'fighter').attack, 'attack', foe, foe.pos);
      return { loss: foe.maxHp - foe.hp, mana: hero.mana, hits: e.drainEvents().filter(x => x.type === 'damage').length };
    };
    const before = strike(), focus = strike('orion');
    expect(before.loss).toBeGreaterThan(0);
    expect(focus.loss).toBeGreaterThan(before.loss);
    expect(focus.hits).toBe(before.hits);
    expect(focus.mana).toBe(before.mana);
    expect(strike('draco')).toEqual(before);
  });

  it('retains the BREAK ceiling and never grants BREAK to a skill without it', () => {
    const { hero } = encounter('draco');
    expect(breakPowerOf(0, hero, 'skill')).toBe(0);
    expect(breakPowerOf(50, hero, 'ult')).toBe(53);
    expect(breakPowerOf(94, hero, 'ult')).toBe(95);
  });

  it('mitigates incoming hits and boosts incoming healing on the holder', () => {
    const { e, hero, foe } = encounter('scutum');
    e['applyDamage'](hero, 120, false, false, foe);
    expect(hero.maxHp - hero.hp).toBe(Math.round(120 * .955));
    const hp = hero.hp;
    e['heal'](hero, 100, hero);
    expect(hero.hp - hp).toBe(106);
  });
});
