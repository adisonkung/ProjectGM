import { ENEMIES } from '../../core/data/enemies';
import { ULTIMATE_CUTINS } from '../../core/data/ultimate-cutins';
import { HERO_ART } from '../../core/data/hero-art';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { animEvents, animTiming, FX, fxFor, SHEETS } from '../../core/data/sprites';
import { StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent } from './battle-engine';

/**
 * Raven — The Forsaken Mercenary (user 2026-12-09 spec §13): Axe Strike · Crimson Double Cleave (exactly two hits) ·
 * Crimson Sweep (one swing) · Executioner's Descent (jump, one impact). Values provisional.
 */
describe('Raven — Axe Strike · Crimson Double Cleave · Crimson Sweep · Executioner\'s Descent', () => {
  const SPRITE = 'hero-raven.png';
  const kit = () => kitOf('raven', 'fighter');
  const DT = 0.05;
  let uid = 0;
  const spec = (r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID['raven'];
    return { name: t.name, cls: t.cls, heroId: 'raven', heroUid: ++uid, sprite: t.sprite, pos: { r, c },
      stats: { ...heroStats(t, { uid, templateId: 'raven', level: 1, potential: 'B' }), hp: 5000 } };
  };
  /** Raven alone vs frozen `enemies`; his basics / cooldown skills are held so only the action under test runs */
  function battle(enemies: { enemy: string; r: number; c: number }[], seed = 7) {
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
    const e = new BattleEngine({ allies: [spec(1, 0)], stage, enemyTemplates: ENEMIES, seed });
    const log: (BattleEvent & { tt: number })[] = [];
    const step = () => {
      e.units.filter(u => u.side === 'enemy').forEach(u => { u.castLock = 1e9; u.atkCd = 1e9; });
      const r = e.units.find(u => u.heroId === 'raven');
      if (r) { r.cd1 = r.cd2 = 1e9; r.atkCd = 1e9; }
      e.step(DT);
      log.push(...e.drainEvents().map(x => ({ ...x, tt: e.time })));
    };
    const run = (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); };
    step();
    const raven = e.units.find(u => u.heroId === 'raven')!;
    raven.mana = 0;
    const foes = () => e.units.filter(u => u.side === 'enemy' && u.alive);
    foes().forEach(f => { f.hp = f.maxHp = 1e6; });
    const dmg = (id?: number) => log.filter(x => x.type === 'damage' && (id == null || x.dst === id)) as (Extract<BattleEvent, { type: 'damage' }> & { tt: number })[];
    const cast = (slot: 'skill' | 'skill2') => { raven.castLock = 0; e.skills.use(raven, slot, kit()[slot], foes()[0]); };
    return { e, log, run, step, raven, foes, dmg, cast };
  }
  const front = (n: number) => Array.from({ length: n }, (_, i) => ({ enemy: 'forest_slime', r: i % 3, c: Math.floor(i / 3) }));

  it('is a 1★ fighter (existing class ids) with sheet and art', () => {
    expect(HERO_BY_ID['raven']).toEqual(jasmine.objectContaining({ name: 'เรเวน', cls: 'fighter', star: 1, sprite: SPRITE }));
    const cls = [CLASS_KITS.fighter.skill.id, CLASS_KITS.fighter.skill2.id, CLASS_KITS.fighter.ult.id];
    expect([kit().skill.id, kit().skill2.id, kit().ult.id].every(id => cls.includes(id))).toBeTrue();
    expect([kit().skill.label, kit().skill2.label, kit().ult.label]).toEqual(['Crimson Double Cleave', 'Crimson Sweep', "Executioner's Descent"]);
    expect(HERO_ART['raven']).toEqual(jasmine.objectContaining({ portrait: 'portraits/raven.webp', banner: 'banners/raven.webp',
      s1: 'skills/raven-s1.webp', s2: 'skills/raven-s2.webp', ult: 'skills/raven-ult.webp' }));
  });

  it('Axe Strike: one hit, one DAMAGE frame, slash + small impact, no status', () => {
    expect(kit().attack.repeat).toBeUndefined();
    expect(kit().attack.effects.every(f => f.type === 'DAMAGE')).toBeTrue();
    expect(animTiming(SPRITE, 'attack').hits.length).toBe(1);
    expect(SHEETS[SPRITE].attackFx).toEqual(['rv-atk-slash', 'rv-atk-hit']);
  });

  it('S1 Crimson Double Cleave: exactly two damage events on the same target, configurable weights, no third hit', () => {
    const s1 = kit().skill;
    expect(s1.repeat).toEqual(jasmine.objectContaining({ count: 2 }));
    expect(s1.repeat!.weights!.length).toBe(2);
    expect(s1.repeat!.keepAfterKill).toBeFalsy();
    expect(s1.effects).toEqual([jasmine.objectContaining({ type: 'DAMAGE', area: 'SINGLE' })]);
    expect(s1.effects.some(f => f.type === 'APPLY_STATUS' || f.type === 'KNOCKBACK')).toBeFalse();
    expect(animTiming(SPRITE, 'skill').hits.length).toBe(2);
    const b = battle(front(2));
    const t = b.foes()[0];
    b.cast('skill');
    b.run(2);
    expect(b.dmg(t.id).length).toBe(2);
    expect(b.dmg().length).toBe(2); // nobody else hit
  });

  it('S1 rolls each hit separately (independent crit) — the two damage events can differ in crit', () => {
    let mixed = false;
    for (let seed = 1; seed < 120 && !mixed; seed++) {
      const b = battle(front(1), seed);
      b.cast('skill');
      b.run(2);
      const crits = b.dmg().map(d => d.crit);
      expect(crits.length).toBe(2);
      mixed = crits[0] !== crits[1];
    }
    expect(mixed).toBeTrue();
  });

  it('S1: the target dies on hit 1 → hit 2 is cancelled (no retarget, no carry-over)', () => {
    const b = battle(front(2));
    const [t, other] = b.foes();
    t.hp = 1;
    b.cast('skill');
    b.run(2);
    expect(t.alive).toBeFalse();
    expect(b.dmg(t.id).length).toBe(1);
    expect(b.dmg(other.id).length).toBe(0);
  });

  it('S2 Crimson Sweep: one swing, one damage event per enemy in the area (default single target), no buff', () => {
    const s2 = kit().skill2;
    expect(s2.repeat).toBeUndefined();
    expect(s2.effects).toEqual([jasmine.objectContaining({ type: 'DAMAGE', area: 'SINGLE' })]);
    expect(animTiming(SPRITE, 'skill2').hits.length).toBe(1);
    const b = battle(front(3));
    const t = b.foes()[0];
    b.cast('skill2');
    b.run(2);
    expect(b.dmg(t.id).length).toBe(1);
    expect(b.dmg().length).toBe(1);
    expect(b.log.some(x => x.type === 'buff' && x.dst === b.raven.id)).toBeFalse();
  });

  it('Ult: needs a full gauge, consumes it once, one damage event per enemy at FINAL_IMPACT, none during the jump', () => {
    const b = battle(front(1));
    const t = b.foes()[0];
    expect(b.e.requestUlt(b.raven.id)).toBeFalse();
    b.raven.mana = b.raven.maxMana;
    expect(b.e.requestUlt(b.raven.id)).toBeTrue();
    let castAt = -1;
    for (let i = 0; i < 200 && castAt < 0; i++) {
      b.step();
      const c = b.log.find(x => x.type === 'cast' && x.src === b.raven.id && x.kind === 'ult');
      if (c) castAt = c.tt;
    }
    expect(castAt).toBeGreaterThan(0);
    expect(b.raven.mana).toBeLessThan(b.raven.maxMana);
    // the leap is visual root motion only: the unit's cell never moves until the action ends
    const cell = { ...b.raven.pos };
    const impactAt = castAt + animTiming(SPRITE, 'ult').hits[0];
    while (b.e.time < impactAt + 0.1) { b.step(); expect(b.raven.pos).toEqual(cell); }
    b.run(3);
    const hits = b.dmg(t.id);
    expect(hits.length).toBe(1);
    const impact = animTiming(SPRITE, 'ult').hits[0];
    expect(hits[0].tt - castAt).toBeGreaterThanOrEqual(impact - DT * 2);
    expect(b.log.filter(x => x.type === 'cast' && x.kind === 'ult').length).toBe(1);
  });

  it('Ult clip: JUMP_START → APEX → DESCENT → FINAL_IMPACT = DAMAGE_01 → LANDING_RECOVERY, root back on the ground at impact', () => {
    const ev = Object.fromEntries(animEvents(SPRITE, 'ult').map(x => [x.event, x.t]));
    expect(ev['ANTICIPATION_PEAK']).toBeLessThan(ev['FINAL_ANTICIPATION']);
    expect(ev['FINAL_ANTICIPATION']).toBeLessThan(ev['STRIKE_START']);
    expect(ev['STRIKE_START']).toBeLessThan(ev['DAMAGE']);
    expect(ev['IMPACT']).toBe(ev['DAMAGE']);
    expect(ev['RECOVERY_START']).toBeGreaterThan(ev['DAMAGE']);
    const root = SHEETS[SPRITE].anims.ult!.root!;
    const dmgStep = SHEETS[SPRITE].anims.ult!.events!.DAMAGE as number;
    expect(root.every(([, dx, dy]) => dx === 0 && dy <= 0 && dy > -120)).toBeTrue(); // stays inside the cell / board
    expect(root.find(([s]) => s === dmgStep)![2]).toBe(0);
    expect(kit().ult.movement).toBeUndefined();
    expect(kit().ult.effects.length).toBe(1);
  });

  it('VFX: every bound FX exists, one cut per S1 hit, ring + burst on S2, the shadow axe from the apex to the ult impact', () => {
    for (const name of [...SHEETS[SPRITE].attackFx!, ...Object.values(SHEETS[SPRITE].fx!).flat()]) expect(FX[name]).withContext(name).toBeDefined();
    expect([0, 1].map(hit => fxFor(SPRITE, 'skill', { on: 'impact', hit }))).toEqual([['rv4-s1-one'], ['rv4-s1-two']]);
    expect(fxFor(SPRITE, 'skill2', { on: 'event', event: 'CAST_START' })).toEqual(['rv-s2-gather-back', 'rv-s2-gather-front']);
    expect(fxFor(SPRITE, 'skill2', { on: 'event', event: 'ANTICIPATION_PEAK' })).toEqual(['rv-s2-ring-back', 'rv-s2-ring-front']);
    expect(fxFor(SPRITE, 'skill2', { on: 'impact' })).toEqual(['rv-s2-burst']);
    expect(fxFor(SPRITE, 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['rv-ult-charge']);
    expect(fxFor(SPRITE, 'ult', { on: 'event', event: 'FINAL_ANTICIPATION' })).toEqual(['rv3-ult-axe']);
    expect(fxFor(SPRITE, 'ult', { on: 'impact' })).toEqual(['rv3-ult-crater', 'rv3-ult-quake']);
  });

  it('Ult cut-in: the supplied art (title baked in) matches the kit name', () => {
    expect(ULTIMATE_CUTINS['raven']).toEqual(jasmine.objectContaining({ file: 'ui/cutins/raven-cutin.webp', bakedText: true }));
    expect(kit().ult.name).toBe('ขวานพิฆาตทมิฬ');
  });
});
