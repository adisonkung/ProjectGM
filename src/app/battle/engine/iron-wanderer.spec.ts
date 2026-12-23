import { ENEMIES } from '../../core/data/enemies';
import { HERO_ART } from '../../core/data/hero-art';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { animEvents, animTiming, appliedStatusFx, FX, fxFor, SHEETS } from '../../core/data/sprites';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { ULTIMATE_CUTINS } from '../../core/data/ultimate-cutins';
import { StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';
import { hasStatus, modifier, tauntSource } from './buffs';
import { SkillHost, SkillSystem } from './skill-system';

/**
 * Han — The Iron Wanderer (user 2026-12-07 spec): Staff Strike · Mountain Breaker (heavy hit + eligible-cast interrupt)
 * · Iron Body (self DEF) · Unshakable Mountain (taunt every eligible enemy + self damage reduction). Values provisional.
 */
describe('Han — Staff Strike · Mountain Breaker · Iron Body · Unshakable Mountain', () => {
  const kit = () => kitOf('han', 'tank');
  const DT = 0.05;
  let uid = 0;
  const spec = (id: string, r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID[id];
    return { name: t.name, cls: t.cls, heroId: id, heroUid: ++uid, sprite: t.sprite, pos: { r, c },
      stats: { ...heroStats(t, { uid, templateId: id, level: 1, potential: 'B' }), hp: 5000 } };
  };
  /** Han alone vs `enemies`; Han's AI is held (no basics / skills / ult) so only the action under test runs */
  function battle(enemies: { enemy: string; r: number; c: number }[], seed = 7, freezeFoes = true) {
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
    const e = new BattleEngine({ allies: [spec('han', 1, 0)], stage, enemyTemplates: ENEMIES, seed });
    const log: BattleEvent[] = [];
    const step = () => {
      if (freezeFoes) e.units.filter(u => u.side === 'enemy').forEach(u => { u.castLock = 1e9; });
      const h = e.units.find(u => u.heroId === 'han');
      if (h) { h.cd1 = h.cd2 = 1e9; h.atkCd = 1e9; h.mana = 0; }
      e.step(DT);
      log.push(...e.drainEvents());
    };
    const run = (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); };
    step();
    const han = e.units.find(u => u.heroId === 'han')!;
    const foes = () => e.units.filter(u => u.side === 'enemy' && u.alive);
    foes().forEach(f => { f.hp = f.maxHp = 1e6; });
    const of = <T extends BattleEvent['type']>(type: T) => log.filter(x => x.type === type) as Extract<BattleEvent, { type: T }>[];
    const cast = (slot: 'skill' | 'skill2' | 'ult', t: BattleUnit = foes()[0] ?? han) => {
      han.castLock = 0;
      e.skills.use(han, slot, kit()[slot], t);
    };
    return { e, log, run, step, han, foes, of, cast };
  }
  const slimes = (n: number) => Array.from({ length: n }, (_, i) => ({ enemy: 'forest_slime', r: i % 3, c: 1 + Math.floor(i / 3) }));

  it('is a 2★ Tank (existing class, tank class ids) with sheet, art and cut-in', () => {
    expect(HERO_BY_ID['han']).toEqual(jasmine.objectContaining({ name: 'ฮั่น', cls: 'tank', star: 2, sprite: 'hero-han.png' }));
    const ids = [kit().skill.id, kit().skill2.id, kit().ult.id];
    const cls = [CLASS_KITS.tank.skill.id, CLASS_KITS.tank.skill2.id, CLASS_KITS.tank.ult.id];
    expect(ids.every(id => cls.includes(id))).toBeTrue();
    expect(SHEETS['hero-han.png'].anims.ult!.row).toBe(7);
    expect(HERO_ART['han']).toEqual(jasmine.objectContaining({ portrait: 'portraits/han.webp', banner: 'banners/han.webp',
      s1: 'skills/han-s1.webp', s2: 'skills/han-s2.webp', ult: 'skills/han-ult.webp' }));
    expect(ULTIMATE_CUTINS['han']).toBeDefined();
  });

  it('Staff Strike: one melee hit, one damage frame, no extra effects', () => {
    expect(kit().attack.repeat).toBeUndefined();
    expect(animTiming('hero-han.png', 'attack').hits.length).toBe(1);
    expect(SHEETS['hero-han.png'].attackFx).toEqual(['hn9-atk-sweep-back', 'hn9-atk-sweep-front']);
  });

  it('Mountain Breaker: one heavy single-target hit + an interrupt attempt; no AoE / knockback / stun / DEF cut', () => {
    const s1 = kit().skill;
    expect(s1.effects.length).toBe(1);
    const dmg = s1.effects[0];
    expect(dmg).toEqual(jasmine.objectContaining({ type: 'DAMAGE', area: 'SINGLE', interrupt: true }));
    expect((dmg as { primary: number }).primary).toBeGreaterThan(1);
    expect(s1.movement).toBeUndefined();
    expect(s1.repeat).toBeUndefined();
    expect(animTiming('hero-han.png', 'skill').hits.length).toBe(1);
    // applied through the generic effect pipeline: one hit, one interrupt call (the host decides eligibility)
    const unit = (id: number, side: 'ally' | 'enemy', c: number, casting = false) =>
      ({ id, side, alive: true, pos: { r: 1, c }, hp: 100, maxHp: 100, casting: casting ? { def: {} } : undefined }) as unknown as BattleUnit;
    const caster = unit(0, 'ally', 2), foe = unit(1, 'enemy', 3, true), other = unit(2, 'enemy', 3, true);
    const log: string[] = [];
    const host = {
      time: 0, rng: () => 0.99, emit: () => undefined, foes: () => [foe, other], allies: () => [caster], later: () => undefined,
      hit: (_u: BattleUnit, f: BattleUnit, mul: number) => (log.push(`hit ${f.id} ${mul.toFixed(2)}`), true),
      interrupt: (_u: BattleUnit, f: BattleUnit) => log.push(`interrupt ${f.id}`),
      applyStatus: (_f: BattleUnit, id: string) => log.push(`status ${id}`),
      knockback: () => log.push('knockback'),
    } as unknown as SkillHost;
    new SkillSystem(host).applyEffects(caster, s1, 'skill', foe, foe.pos);
    expect(log.sort()).toEqual(['hit 1 2.20', 'interrupt 1']);
  });

  it('Mountain Breaker interrupts an enemy that is casting an interruptible skill at the impact moment', () => {
    const b = battle([{ enemy: 'mage', r: 1, c: 0 }], 3, false);
    for (let i = 0; i < 600 && !b.foes()[0].casting; i++) b.step();
    const mage = b.foes()[0];
    expect(mage.casting).toBeTruthy();
    b.cast('skill', mage);
    b.run(1.2);
    expect(b.of('interrupt').some(x => x.dst === mage.id)).toBeTrue();
    expect(mage.casting).toBeFalsy();
  });

  it('Mountain Breaker on a target that is not casting: plain skill damage, no interrupt', () => {
    const b = battle(slimes(1));
    const slime = b.foes()[0];
    b.cast('skill', slime);
    b.run(1.2);
    expect(b.of('damage').filter(d => d.dst === slime.id).length).toBe(1);
    expect(b.of('interrupt').length).toBe(0);
  });

  it('Iron Body: DEF ×1.4 on Han only, 6 s, re-cast refreshes (never stacks), no shield / heal / taunt', () => {
    const st = STATUS_EFFECTS['iron_body'];
    expect([st.duration, st.stackPolicy, st.buff, st.modifiers.defenseMultiplier]).toEqual([6, 'REFRESH_DURATION', true, 1.4]);
    expect(kit().skill2.effects).toEqual([{ type: 'APPLY_STATUS', status: 'iron_body', to: 'SELF' }]);
    const b = battle(slimes(2));
    const hp = b.han.hp;
    b.cast('skill2');
    b.run(1);
    expect(hasStatus(b.han, 'iron_body')).toBeTrue();
    expect(modifier(b.han, 'defenseMultiplier')).toBeCloseTo(1.4);
    expect(b.han.shield ?? 0).toBe(0);
    expect(b.han.hp).toBe(hp);
    expect(b.foes().some(f => hasStatus(f, 'taunted'))).toBeFalse();
    b.run(3);
    b.cast('skill2');
    b.run(1);
    expect(b.han.buffs.filter(x => x.def.id === 'iron_body').length).toBe(1);
    expect(b.han.buffs.find(x => x.def.id === 'iron_body')!.remaining).toBeGreaterThan(5);
    expect(modifier(b.han, 'defenseMultiplier')).toBeCloseTo(1.4);
    b.run(6.5);
    expect(hasStatus(b.han, 'iron_body')).toBeFalse();
  });

  it('Unshakable Mountain: taunts every living enemy (forced onto Han), DR on Han, no damage', () => {
    const b = battle(slimes(4));
    b.cast('ult');
    b.run(1.2);
    expect(b.foes().every(f => tauntSource(f) === b.han.id)).toBeTrue();
    expect(modifier(b.han, 'damageTakenMultiplier')).toBeCloseTo(0.7);
    expect(b.of('damage').filter(d => d.dst !== b.han.id).length).toBe(0);
    expect(b.of('interrupt').length).toBe(0);
    expect(b.foes().some(f => hasStatus(f, 'stun'))).toBeFalse();
  });

  it('Unshakable Mountain respects taunt immunity (no taunt, no taunt pulse on an immune boss)', () => {
    const b = battle([{ enemy: 'forest_slime', r: 0, c: 1 }, { enemy: 'forest_oblivion', r: 1, c: 3 }]);
    const [slime, boss] = [b.foes().find(f => f.monster?.definitionId === 'forest_slime')!, b.foes().find(f => f.monster?.definitionId === 'forest_oblivion')!];
    b.cast('ult');
    b.run(1.2);
    expect(hasStatus(slime, 'taunted')).toBeTrue();
    expect(hasStatus(boss, 'taunted')).toBeFalse();
    // the taunt pulse is bound to the successful buff event only
    expect(b.of('buff').some(x => x.dst === boss.id && x.buff === 'taunted')).toBeFalse();
    expect(appliedStatusFx('hero-han.png', 'taunted')).toBe('hn-ult-taunt');
  });

  it('the taunt expires after its duration and normal targeting returns', () => {
    const b = battle(slimes(2));
    b.cast('ult');
    b.run(1.2);
    expect(b.foes().every(f => hasStatus(f, 'taunted'))).toBeTrue();
    b.run(4.5);
    expect(b.foes().some(f => hasStatus(f, 'taunted'))).toBeFalse();
  });

  it('Han dying releases the foes he taunted at once', () => {
    const b = battle(slimes(3));
    b.cast('ult');
    b.run(1.2);
    expect(b.foes().every(f => hasStatus(f, 'taunted'))).toBeTrue();
    b.han.hp = 1;
    (b.e as unknown as { applyDamage(u: BattleUnit, n: number): void }).applyDamage(b.han, 100);
    expect(b.han.alive).toBeFalse();
    expect(b.foes().some(f => hasStatus(f, 'taunted'))).toBeFalse();
  });

  it('Iron Body and Unshakable Mountain coexist (DEF × DR, neither overwrites or refreshes the other)', () => {
    const b = battle(slimes(2));
    b.cast('skill2');
    b.run(1.2);
    const left = b.han.buffs.find(x => x.def.id === 'iron_body')!.remaining;
    b.cast('ult');
    b.run(1.2);
    expect(modifier(b.han, 'defenseMultiplier')).toBeCloseTo(1.4);
    expect(modifier(b.han, 'damageTakenMultiplier')).toBeCloseTo(0.7);
    expect(b.han.buffs.find(x => x.def.id === 'iron_body')!.remaining).toBeLessThan(left);
  });

  it('VFX: S1 staff from ANTICIPATION_PEAK to the hit + mountain on impact · S2 bell round him (back / front) + aura loop · Ult charge / mountain / pulse + aura loop', () => {
    expect(fxFor('hero-han.png', 'skill', { on: 'event', event: 'ANTICIPATION_PEAK' })).toEqual(['hn4-s1-staff']);
    expect(fxFor('hero-han.png', 'skill', { on: 'impact', hit: 0 })).toEqual(['hn4-s1-mountain']);
    const s1 = animEvents('hero-han.png', 'skill'), when = (k: string) => s1.find(e => e.event === k)!.t;
    expect(when('ANTICIPATION_PEAK') + FX['hn4-s1-staff'].frames * FX['hn4-s1-staff'].frameMs / 1000).toBeCloseTo(when('DAMAGE'), 2);
    expect(fxFor('hero-han.png', 'skill2', { on: 'event', event: 'CHARGE_START' })).toEqual(['hn5-s2-bell-back', 'hn5-s2-bell-front']);
    expect(fxFor('hero-han.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['hn8-ult-gather']);
    expect(fxFor('hero-han.png', 'ult', { on: 'event', event: 'SKILL_ACTIVATE' })).toEqual(['hn8-ult-peaks-back', 'hn8-ult-peaks-front']);
    // the bell lands with the buff (user 2026-12-22)
    expect(FX['hn5-s2-bell-back'].layer).toBe('under');
    const s2 = animEvents('hero-han.png', 'skill2'), t2 = (k: string) => s2.find(e => e.event === k)!.t;
    expect(t2('CHARGE_START') + 0.165).toBeCloseTo(t2('SKILL_ACTIVATE'), 1);
    const sfx = SHEETS['hero-han.png'].statusFx!;
    expect(sfx['iron_body'].loop).toBe('hn-s2-aura');
    expect(sfx['unshakable_mountain'].loop).toBe('hn8-ult-ward-front');
    expect(sfx['iron_body'].loop).not.toBe(sfx['unshakable_mountain'].loop);
    for (const name of ['hn9-atk-sweep-back', 'hn9-atk-sweep-front', 'hn4-s1-staff', 'hn4-s1-mountain', 'hn5-s2-bell-back', 'hn5-s2-bell-front', 'hn-s2-aura', 'hn8-ult-gather', 'hn8-ult-peaks-back',
      'hn8-ult-peaks-front', 'hn-ult-taunt', 'hn8-ult-ward-back', 'hn8-ult-ward-front']) expect(FX[name]).withContext(name).toBeDefined();
    // the plant (activation) comes after the charge and before recovery; the buffs outlast the clip
    const ev = animEvents('hero-han.png', 'ult');
    const at = (k: string) => ev.find(e => e.event === k)!.t;
    expect(at('CHARGE_START')).toBeLessThan(at('SKILL_ACTIVATE'));
    expect(at('SKILL_ACTIVATE')).toBeLessThan(at('RECOVERY_START'));
    expect(animTiming('hero-han.png', 'ult').total).toBeLessThan(STATUS_EFFECTS['unshakable_mountain'].duration);
  });
});
