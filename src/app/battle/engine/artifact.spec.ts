import { BattleEngine } from './battle-engine';
import { ENEMIES } from '../../core/data/enemies';
import { kitOf } from '../../core/data/hero-skills';
import { newGameState } from '../../core/data/starter';
import { teamToUnits } from '../../core/rules/team';
import { RelicKind } from '../../core/models/artifact';

describe('Equipped artifacts', () => {
  function encounter(kind: RelicKind) {
    const s = newGameState();
    s.heroes[0].artifact = { kind, id: 1, stars: 5, level: 0, stat: 'hp', rolls: 0, locked: false };
    const e = new BattleEngine({
      allies: teamToUnits(s.team.slice(0, 1), s.heroes),
      stage: {
        floor: 1,
        mode: 'eliminate',
        timeLimit: 100,
        enemies: [
          { enemy: 'forest_slime', r: 0, c: 1 },
          { enemy: 'forest_slime', r: 1, c: 1 },
        ],
      },
      enemyTemplates: ENEMIES,
      seed: 7,
    });
    e.step(0.05);
    const hero = e.units.find((u) => u.heroUid === 1)!;
    const foes = e.units.filter((u) => u.side !== hero.side);
    e.drainEvents();
    return { e, hero, foes };
  }
  it('adds a separate emergency shield once and expires just that layer', () => {
    const { e, hero, foes } = encounter('eternal_aegis');
    hero.hp = 20;
    e['applyDamage'](hero, 1, false, false, foes[0]);
    const shield = Math.round(hero.maxHp * 0.24);
    expect(hero.shield).toBe(shield);
    hero.shield += 20;
    hero.shieldTime = 8;
    e['applyDamage'](hero, 5, false, false, foes[0]);
    expect(hero.shield).toBe(shield + 15);
    e['tickTimers'](hero, 5.1, true, true);
    expect(hero.shield).toBe(20);
    expect(e.drainEvents().filter((x) => x.type === 'artifact').length).toBe(1);
  });
  it('never prevents lethal damage', () => {
    const { e, hero, foes } = encounter('eternal_aegis');
    e['applyDamage'](hero, hero.hp + 1, false, false, foes[0]);
    expect(hero.alive).toBeFalse();
    expect(hero.shield).toBe(0);
  });
  it('one chalice heal and gauge gain for simultaneous kills', () => {
    const { e, hero, foes } = encounter('moon_chalice');
    hero.hp = 20;
    hero.mana = 0;
    for (const f of foes) e['applyDamage'](f, f.hp + 1, false, false, hero);
    expect(hero.mana).toBe(10);
    expect(hero.hp).toBe(20 + Math.round(hero.maxHp * 0.12));
    expect(e.drainEvents().filter((x) => x.type === 'artifact').length).toBe(1);
  });
  it('excludes reflect kills and secondary relic damage', () => {
    const { e, hero, foes } = encounter('moon_chalice');
    hero.hp = 20;
    hero.mana = 0;
    e['applyDamage'](foes[0], 9999, false, false, hero, { kind: 'reflect' });
    e['applyDamage'](foes[1], 9999, false, false, hero, undefined, true);
    expect(hero.mana).toBe(0);
    expect(hero.hp).toBe(20);
  });
  it('emits a single meteor across repeated strikes and resolves delayed magic damage', () => {
    const { e, hero, foes } = encounter('dragon_pearl');
    const enemy = foes[0];
    enemy.hp = enemy.maxHp = 50000;
    const basic = kitOf('bailong', 'fighter').attack;
    const cast = {};
    const hit = () => e.skills.applyEffects(hero, basic, 'skill', enemy, enemy.pos, undefined, cast);
    e.skills.applyEffects(hero, basic, 'attack', enemy, enemy.pos);
    expect(hero.artifactCd).toBeUndefined();
    hit();
    expect(hero.artifactCd).toBe(7);
    hero.artifactCd = 0;
    hit();
    expect(e.drainEvents().filter((x) => x.type === 'artifact').length).toBe(1);
    const before = enemy.hp;
    for (let n = 0; n < 5; n++) e.step(0.05);
    expect(enemy.hp).toBeLessThan(before);
  });
});
