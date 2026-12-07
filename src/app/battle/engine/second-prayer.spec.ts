import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { SHEETS } from '../../core/data/sprites';
import { StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';
import { hasStatus, modifier } from './buffs';

/**
 * Lysa (user 2026-12-06, "ELDERVANE TOWER — HERO SPECIFICATION # LYSA" §15): Mend · Guard Blessing · Second Prayer ·
 * Emergency Self-Revival. Values are provisional; these tests pin the behaviour, not the numbers.
 */
describe('Lysa — Mend · Guard Blessing · Second Prayer · Emergency Self-Revival', () => {
  const kit = () => kitOf('lysa', 'healer');
  const DT = 0.05;
  let uid = 0;
  const spec = (id: string, r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID[id];
    return { name: t.name, cls: t.cls, heroId: id, heroUid: ++uid, sprite: t.sprite, pos: { r, c },
      stats: { ...heroStats(t, { uid, templateId: id, level: 1, potential: 'B' }), hp: 5000 } };
  };
  /** Lysa + a Tank (Yue Zheng) + a Healer (Lin Xue) + two DPS (Kael, Mo Ye); `waves` slime waves */
  function battle(waves = 1, team = ['lysa', 'yuezheng', 'linxue', 'kael', 'moye']) {
    const slime = () => [{ enemy: 'forest_slime', r: 0, c: 1 }];
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies: slime(), rounds: Array.from({ length: waves - 1 }, slime) };
    const e = new BattleEngine({ allies: team.map((id, i) => spec(id, 3 + (i % 3 === 0 ? 0 : 1), i % 3)), stage, enemyTemplates: ENEMIES, seed: 7 });
    const log: BattleEvent[] = [];
    let frozen = true;
    const step = () => {
      if (frozen) e.units.filter(u => u.side === 'ally' && u.alive).forEach(u => { u.castLock = 1e9; u.cd1 = u.cd2 = 1e9; });
      e.step(DT);
      log.push(...e.drainEvents());
    };
    const run = (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); };
    step();
    const hero = (id: string) => e.units.find(u => u.heroId === id)!;
    const lysa = hero('lysa');
    const kill = (u: BattleUnit) => (e as any).applyDamage(u, u.hp + u.shield + 1, false);
    const foe = () => e.units.find(u => u.side === 'enemy' && u.alive)!;
    const clearWave = () => e.units.filter(u => u.side === 'enemy' && u.alive && u.wave === e.waveIndex).forEach(kill);
    const ult = () => e.skills.applyEffects(lysa, kit().ult, 'ult', lysa, lysa.pos);
    const of = <T extends BattleEvent['type']>(type: T) => log.filter(x => x.type === type) as Extract<BattleEvent, { type: T }>[];
    return { e, log, run, step, hero, lysa, kill, foe, clearWave, ult, of, unfreeze: () => (frozen = false) };
  }

  it('is a 2★ Healer (existing class) with its own Magic Bolt — no Heal Bolt — on the starter bench, with a sheet', () => {
    expect(HERO_BY_ID['lysa']).toEqual(jasmine.objectContaining({ cls: 'healer', star: 2, sprite: 'hero-lysa.png' }));
    expect(kit().healBolt).toBeUndefined();
    expect(kit().attack.delivery).toBe('PROJECTILE');
    expect(kit().attack.effects).toEqual([jasmine.objectContaining({ type: 'DAMAGE', area: 'SINGLE', damageType: 'MAGIC' })]);
    expect([kit().skill.id, kit().skill2.id, kit().ult.id]).toEqual([CLASS_KITS.healer.skill.id, CLASS_KITS.healer.skill2.id, CLASS_KITS.healer.ult.id]);
    expect(SHEETS['hero-lysa.png'].selfReviveFx).toContain('ly-revive-cover');
  });

  // ------------------------------------------------------------------ S1 Mend

  it('1–3. Mend: lowest HP % ally (self included), one immediate heal, never a fallen ally, no HoT / shield / cleanse', () => {
    const b = battle();
    const [ly, yz, kl] = [b.lysa, b.hero('yuezheng'), b.hero('kael')];
    yz.hp = yz.maxHp * 0.6; kl.hp = kl.maxHp * 0.5;
    expect(b.e.skills.pickTarget(ly, kit().skill, null)).toBe(kl);
    ly.hp = ly.maxHp * 0.3;
    expect(b.e.skills.pickTarget(ly, kit().skill, null)).toBe(ly);
    b.kill(ly.hp > 0 ? b.hero('moye') : ly);
    ly.hp = ly.maxHp;
    expect(b.e.skills.pickTarget(ly, kit().skill, null)).toBe(kl);
    b.kill(kl);
    expect(b.e.skills.pickTarget(ly, kit().skill, null)).toBe(yz);
    const before = yz.hp;
    b.e.skills.applyEffects(ly, kit().skill, 'skill', yz, yz.pos);
    expect(yz.hp).toBeGreaterThan(before);
    expect(yz.buffs.length).toBe(0);
    expect(yz.shield).toBe(0);
    expect(kit().skill.effects.map(x => x.type)).toEqual(['HEAL']);
  });

  it('Mend is not cast by the AI while every living ally is at full HP', () => {
    const b = battle();
    b.lysa.cd1 = b.lysa.cd2 = 0;
    for (const u of b.e.units.filter(x => x.side === 'ally')) u.hp = u.maxHp;
    expect(b.e.skills.chooseSkill(b.lysa, b.foe())?.slot).not.toBe('skill');
    b.hero('kael').hp = b.hero('kael').maxHp * 0.5;
    expect(b.e.skills.chooseSkill(b.lysa, b.foe())?.slot).toBe('skill');
  });

  // ------------------------------------------------------------------ S2 Guard Blessing

  it('4–6. Guard Blessing: a Tank first (lowest HP % Tank), else the lowest HP % ally; DEF up; recast refreshes only', () => {
    const b = battle();
    const [ly, yz, kl] = [b.lysa, b.hero('yuezheng'), b.hero('kael')];
    kl.hp = kl.maxHp * 0.2;
    expect(b.e.skills.pickTarget(ly, kit().skill2, null)).toBe(yz);
    b.kill(yz);
    expect(b.e.skills.pickTarget(ly, kit().skill2, null)).toBe(kl);
    const before = kl.hp;
    b.e.skills.applyEffects(ly, kit().skill2, 'skill2', kl, kl.pos);
    expect(hasStatus(kl, 'guard_blessing')).toBeTrue();
    expect(modifier(kl, 'defenseMultiplier')).toBeGreaterThan(1);
    expect(kl.hp).toBe(before);
    b.run(2);
    b.e.skills.applyEffects(ly, kit().skill2, 'skill2', kl, kl.pos);
    const g = kl.buffs.filter(x => x.def.id === 'guard_blessing');
    expect(g.length).toBe(1);
    expect(g[0].remaining).toBeCloseTo(g[0].def.duration, 5);
    expect(modifier(kl, 'defenseMultiplier')).toBeCloseTo(g[0].def.modifiers.defenseMultiplier!, 5);
  });

  // ------------------------------------------------------------------ Ult Second Prayer

  it('7. revives exactly one fallen ally at 35 % — Tank → Healer → DPS, ties to the earliest defeated', () => {
    const b = battle();
    const [yz, lx, kl, my] = ['yuezheng', 'linxue', 'kael', 'moye'].map(b.hero);
    b.kill(my); b.kill(kl); b.kill(lx);
    expect(b.e.skills.revivable(b.lysa, { classes: ['tank', 'healer'] })[0]).toBe(lx);
    b.kill(yz);
    b.ult(); b.run(2);
    expect(yz.life === 'ALIVE' || yz.life === 'REVIVING').toBeTrue();
    expect(b.of('revive').find(x => x.dst === yz.id)!.amount).toBe(Math.round(yz.maxHp * 0.35));
    expect([lx, kl, my].every(u => !u.alive && u.life !== 'REVIVING')).toBeTrue();
    expect(b.of('HERO_REVIVE_STARTED').length).toBe(1);
  });

  it('7b. with only DPS down, ties go to the one defeated earliest', () => {
    const b = battle();
    const [kl, my] = ['kael', 'moye'].map(b.hero);
    b.kill(my); b.kill(kl);
    expect(b.e.skills.revivable(b.lysa, { classes: ['tank', 'healer'] })).toEqual([my, kl]);
  });

  it('8. never cast (AUTO or manual) while nobody is down — the full gauge is kept', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana;
    expect(b.e.skills.chooseUltimate(b.lysa, b.foe(), false)).toBeNull();
    expect(b.e.skills.chooseUltimate(b.lysa, b.foe(), true)).toBeNull();
    b.kill(b.hero('kael'));
    expect(b.e.skills.chooseUltimate(b.lysa, b.foe(), false)).toBe(b.lysa);
  });

  it('the revived ally keeps its own gauge and cooldowns (no refill / reset)', () => {
    const b = battle();
    const kl = b.hero('kael');
    b.kill(kl);
    kl.mana = 30;
    b.ult(); b.run(2);
    expect(kl.alive).toBeTrue();
    expect(kl.mana).toBe(30);
  });

  // ------------------------------------------------------------------ Emergency Self-Revival

  it('9–10. lethal damage with a full gauge brings her back at 35 % and spends the whole gauge; gauge 99 does not', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana - 1;
    b.kill(b.lysa);
    expect(b.lysa.alive).toBeFalse();

    const c = battle();
    c.lysa.mana = c.lysa.maxMana;
    c.kill(c.lysa);
    c.step();
    expect(c.lysa.alive).toBeTrue();
    expect(c.lysa.hp).toBe(Math.round(c.lysa.maxHp * 0.35));
    expect(c.lysa.mana).toBe(0);
    expect(c.of('death').some(x => x.dst === c.lysa.id)).toBeFalse();
    expect(c.of('revive').filter(x => x.dst === c.lysa.id).length).toBe(1);
  });

  it('11. once per battle: the second lethal hit with a full gauge is a normal death', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    b.run(1.2);
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    expect(b.lysa.alive).toBeFalse();
    expect(b.of('revive').filter(x => x.dst === b.lysa.id).length).toBe(1);
  });

  it('12. the allowance persists across waves (used in wave 1 → gone in wave 2)', () => {
    const b = battle(3);
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    b.clearWave();
    b.run(12);
    expect(b.e.waveIndex).toBe(1);
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    expect(b.lysa.alive).toBeFalse();
  });

  it('13–14. after a self-revival she recharges and can revive an ally; an ally revive does not spend the allowance', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    const kl = b.hero('kael');
    b.kill(kl);
    b.lysa.mana = b.lysa.maxMana;
    expect(b.e.skills.chooseUltimate(b.lysa, b.foe(), false)).toBe(b.lysa);
    b.ult(); b.run(2);
    expect(kl.alive).toBeTrue();

    const c = battle();
    const my = c.hero('moye');
    c.kill(my); c.ult(); c.run(2);
    expect(my.alive).toBeTrue();
    c.lysa.mana = c.lysa.maxMana;
    c.kill(c.lysa);
    expect(c.lysa.alive).toBeTrue();
  });

  it('15. visibility, targeting and AI come back after the recovery', () => {
    const b = battle();
    b.unfreeze();
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    expect(b.lysa.visible).toBeTrue();
    expect(b.lysa.castLock).toBeGreaterThan(0);
    b.run(1.2);
    expect(b.lysa.alive && b.lysa.visible && b.lysa.targetable).toBeTrue();
    expect(hasStatus(b.lysa, 'untargetable')).toBeFalse();
    expect(b.lysa.castLock).toBeLessThanOrEqual(0.5);
  });

  it('16. works as the last survivor: defeat is never declared first', () => {
    const b = battle();
    for (const id of ['yuezheng', 'linxue', 'kael', 'moye']) b.kill(b.hero(id));
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    b.run(0.5);
    expect(b.e.result).toBeNull();
    expect(b.lysa.alive).toBeTrue();
  });

  it('17. resets for a new battle instance', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    const c = battle();
    c.lysa.mana = c.lysa.maxMana;
    c.kill(c.lysa);
    expect(c.lysa.alive).toBeTrue();
  });

  it('18. no duplicate events: one revive, no death / HERO_DIED, no stage revive events', () => {
    const b = battle();
    b.lysa.mana = b.lysa.maxMana;
    b.kill(b.lysa);
    b.run(1.5);
    expect(b.of('revive').length).toBe(1);
    expect(b.of('death').length).toBe(0);
    expect(b.of('HERO_DIED').length).toBe(0);
    expect(b.of('HERO_REVIVE_STARTED').length).toBe(0);
  });

  it('19. the mechanic is generic: a hero without HeroKit.emergencyRevive dies at full gauge', () => {
    const b = battle();
    const kl = b.hero('kael');
    kl.mana = kl.maxMana;
    b.kill(kl);
    expect(kl.alive).toBeFalse();
  });
});
