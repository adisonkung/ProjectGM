import { BattleEngine } from './battle-engine';
import { ENEMIES } from '../../core/data/enemies';
import { kitOf } from '../../core/data/hero-skills';
import { newGameState } from '../../core/data/starter';
import { teamToUnits } from '../../core/rules/team';
import { RelicKind } from '../../core/models/artifact';

describe('Equipped artifacts', () => {
  function encounter(kind: RelicKind, teamSize = 1) {
    const s = newGameState();
    s.heroes[0].artifact = { kind, id: 1, stars: 5, level: 0, stat: 'hp', rolls: 0, locked: false };
    const e = new BattleEngine({
      allies: teamToUnits(s.team.slice(0, teamSize), s.heroes),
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
  it('counts a multi-target basic once, then rolls a single thunder target and respects cooldown', () => {
    const { e, hero, foes } = encounter('thunder_eye');
    for (const foe of foes) foe.hp = foe.maxHp = 50000;
    const basic = kitOf('bailong', 'fighter').attack;
    const hit = (cast: object) => e.skills.applyEffects(hero, basic, 'attack', foes[0], foes[0].pos, undefined, cast);
    const cast = {};
    hit(cast);
    hit(cast);
    expect(hero.relicHits).toBe(1);
    for (let n = 0; n < 9; n++) hit({});
    expect(hero.artifactCd).toBe(5);
    expect(e.drainEvents().filter((x) => x.type === 'artifact').length).toBe(1);
    expect(hero.relicHits).toBe(0);
  });
  it('only follows up against surviving targets below 30 percent', () => {
    const { e, hero, foes } = encounter('night_fang');
    const foe = foes[0];
    foe.hp = foe.maxHp = 5000;
    e['hit'](hero, foe, 0.1, { sourceId: 'basic' });
    expect(hero.artifactCd).toBeUndefined();
    foe.hp = 1200;
    e['hit'](hero, foe, 0.1, { sourceId: 'basic' });
    expect(hero.artifactCd).toBe(6);
    expect(e.drainEvents().filter((x) => x.type === 'damage').length).toBe(3);
  });
  it('reduces incoming damage after six direct hits for four seconds', () => {
    const { e, hero, foes } = encounter('jade_heart');
    hero.hp = hero.maxHp = 1000;
    e['applyDamage'](hero, 1, false, true, foes[0]);
    for (let i = 0; i < 6; i++) e['applyDamage'](hero, 1, false, false, foes[0]);
    expect(hero.artifactCd).toBe(12);
    e['applyDamage'](hero, 100, false, false, foes[0]);
    expect(hero.hp).toBe(917);
    e['tickTimers'](hero, 4.1, true, true);
    expect(hero.jadeGuard).toBeUndefined();
  });
  it('retaliates once on hit four, ignoring reflected and secondary damage', () => {
    const { e, hero, foes } = encounter('crimson_thorn');
    e['applyDamage'](hero, 1, false, false, foes[0], { kind: 'reflect' });
    e['applyDamage'](hero, 1, false, false, foes[0], undefined, true);
    for (let i = 0; i < 3; i++) e['applyDamage'](hero, 1, false, false, foes[0]);
    expect(hero.artifactCd).toBeUndefined();
    e['applyDamage'](hero, 1, false, false, foes[0]);
    expect(hero.artifactCd).toBe(8);
    expect(foes.every((f) => f.hp < f.maxHp)).toBeTrue();
  });
  it('heals the lowest percentage ally once, preserving cooldown at full health', () => {
    const { e, hero } = encounter('jade_lotus', 2);
    const friend = e.alive(hero.side).find((x) => x !== hero)!;
    e['relicOnCast'](hero, 'skill');
    expect(hero.artifactCd).toBeUndefined();
    friend.hp = 1;
    e['relicOnCast'](hero, 'skill2');
    e['relicOnCast'](hero, 'skill');
    expect(friend.hp).toBe(1 + Math.round(friend.maxHp * 0.08));
    expect(hero.artifactCd).toBe(8);
  });
  it('keeps the bell shield separate from normal shields and never targets self', () => {
    const { e, hero } = encounter('dawn_bell', 2);
    const friend = e.alive(hero.side).find((x) => x !== hero)!;
    friend.shield = 20;
    friend.shieldTime = 2;
    e['relicOnCast'](hero, 'skill');
    expect(hero.shield).toBe(0);
    e['tickTimers'](friend, 2.1, true, true);
    expect(friend.shield).toBe(Math.round(friend.maxHp * 0.16));
    e['tickTimers'](friend, 3, true, true);
    expect(friend.shield).toBe(0);
  });
  it('cleanses hostile statuses and waits 20 seconds', () => {
    const { e, hero, foes } = encounter('soul_lantern');
    e['applyStatus'](hero, 'poison', foes[0]);
    expect(hero.buffs.some((b) => b.def.id === 'poison')).toBeFalse();
    expect(hero.artifactCd).toBe(20);
    e['applyStatus'](hero, 'poison', foes[0]);
    expect(hero.buffs.some((b) => b.def.id === 'poison')).toBeTrue();
  });
  it('cuts only the longer cooldown by up to three seconds on ultimate', () => {
    const { e, hero } = encounter('fate_hourglass');
    hero.cd1 = 9;
    hero.cd2 = 20;
    e['relicOnCast'](hero, 'ult');
    expect([hero.cd1, hero.cd2, hero.artifactCd]).toEqual([9, 17, 25]);
  });
  it('caps the extra gauge at 95 without lowering a ready ultimate', () => {
    const { e, hero } = encounter('star_core');
    hero.mana = 99;
    e['relicOnCast'](hero, 'skill');
    expect(hero.mana).toBe(99);
    hero.mana = 93;
    e['relicOnCast'](hero, 'skill2');
    expect(hero.mana).toBe(95);
    expect(hero.artifactCd).toBe(20);
  });
});
