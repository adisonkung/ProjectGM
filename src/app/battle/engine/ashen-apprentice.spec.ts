import { ENEMIES } from '../../core/data/enemies';
import { HERO_ART } from '../../core/data/hero-art';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { animEvents, animTiming, FX, fxFor, SHEETS } from '../../core/data/sprites';
import { ULTIMATE_CUTINS } from '../../core/data/ultimate-cutins';
import { StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { CompanionPlayback } from '../render/companion';
import { sheetFxNames } from '../render/battle-assets';
import { fxLength } from '../render/fx-clip';
import { BattleEngine, BattleEvent } from './battle-engine';

/**
 * Nyra — The Ashen Apprentice (user 2026-12-09): Arcane Bolt · Amethyst Rush (the crystal itself, one hit) · Amethyst
 * Eruption (2 × 2, one hit per enemy) · Arcane Catastrophe (giant crystal, 3 × 3, one impact hit). Values provisional.
 * The floating crystal is a generic companion (battle/render/companion.ts).
 */
describe('Nyra — Arcane Bolt · Amethyst Rush · Amethyst Eruption · Arcane Catastrophe', () => {
  const SPRITE = 'hero-nyra.png';
  const kit = () => kitOf('nyra', 'mage');
  const DT = 0.05;
  let uid = 0;
  const spec = (r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID['nyra'];
    return { name: t.name, cls: t.cls, heroId: 'nyra', heroUid: ++uid, sprite: t.sprite, pos: { r, c },
      stats: { ...heroStats(t, { uid, templateId: 'nyra', level: 1, potential: 'B' }), hp: 5000 } };
  };
  function battle(enemies: { enemy: string; r: number; c: number }[], seed = 7) {
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
    const e = new BattleEngine({ allies: [spec(1, 0)], stage, enemyTemplates: ENEMIES, seed });
    const log: (BattleEvent & { tt: number })[] = [];
    const step = () => {
      e.units.filter(u => u.side === 'enemy').forEach(u => { u.castLock = 1e9; u.atkCd = 1e9; });
      const n = e.units.find(u => u.heroId === 'nyra');
      if (n) { n.cd1 = n.cd2 = 1e9; n.atkCd = 1e9; }
      e.step(DT);
      log.push(...e.drainEvents().map(x => ({ ...x, tt: e.time })));
    };
    const run = (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); };
    step();
    const nyra = e.units.find(u => u.heroId === 'nyra')!;
    nyra.mana = 0;
    const foes = () => e.units.filter(u => u.side === 'enemy' && u.alive);
    foes().forEach(f => { f.hp = f.maxHp = 1e6; });
    const dmg = (id?: number) => log.filter(x => x.type === 'damage' && (id == null || x.dst === id)) as (Extract<BattleEvent, { type: 'damage' }> & { tt: number })[];
    const cast = (slot: 'skill' | 'skill2', target = foes()[0]) => { nyra.castLock = 0; e.skills.use(nyra, slot, kit()[slot], target); };
    return { e, log, run, step, nyra, foes, dmg, cast };
  }
  /** a block of `depths` × `lanes` enemies (+ an optional far one) */
  const block = (depths: number, lanes: number, far = false) => [
    ...Array.from({ length: depths * lanes }, (_, i) => ({ enemy: 'forest_slime', r: Math.floor(i / lanes), c: i % lanes })),
    ...(far ? [{ enemy: 'forest_slime', r: 5, c: 2 }] : []),
  ];

  it('is a 2★ mage (existing class ids) with sheet, art and cut-in', () => {
    expect(HERO_BY_ID['nyra']).toEqual(jasmine.objectContaining({ name: 'ไนรา', cls: 'mage', star: 2, sprite: SPRITE }));
    const cls = [CLASS_KITS.mage.skill.id, CLASS_KITS.mage.skill2.id, CLASS_KITS.mage.ult.id];
    expect([kit().skill.id, kit().skill2.id, kit().ult.id]).toEqual(cls);
    expect([kit().attack.label, kit().skill.label, kit().skill2.label, kit().ult.label])
      .toEqual(['Arcane Bolt', 'Amethyst Rush', 'Amethyst Eruption', 'Arcane Catastrophe']);
    expect(HERO_ART['nyra']).toEqual(jasmine.objectContaining({ portrait: 'portraits/nyra.webp', banner: 'banners/nyra.webp',
      s1: 'skills/nyra-s1.webp', s2: 'skills/nyra-s2.webp', ult: 'skills/nyra-ult.webp' }));
    expect(ULTIMATE_CUTINS['nyra'].file).toBe('ui/cutins/nyra-cutin.webp');
    // no new status anywhere in the kit (no burn / curse)
    expect([kit().skill, kit().skill2, kit().ult].every(s => s.effects.every(f => f.type === 'DAMAGE'))).toBeTrue();
  });

  it('Arcane Bolt: one projectile from the crystal (muzzle = crystal anchor), one DAMAGE frame', () => {
    expect(animTiming(SPRITE, 'attack').hits.length).toBe(1);
    expect(SHEETS[SPRITE].projectile?.attack).toBe('ny15-atk-splinter');
    const [cx, cy] = SHEETS[SPRITE].anchors!['crystal'];
    expect(FX['ny15-atk-splinter'].muzzle).toEqual([cx, cy + 8]);
    expect(FX['ny4-s1-comet'].muzzle).toEqual([cx, cy + 8]);
    expect(FX['ny-crystal'].dx).toBe(cx);
    expect(FX['ny-crystal'].dy).toBe(cy);
  });

  it('S1 Amethyst Rush: the crystal is the projectile — exactly one hit on the target, nobody else', () => {
    const s1 = kit().skill;
    expect(s1.delivery).toBe('PROJECTILE');
    expect(s1.repeat).toBeUndefined();
    expect(s1.effects).toEqual([jasmine.objectContaining({ type: 'DAMAGE', area: 'SINGLE', damageType: 'MAGIC' })]);
    expect(SHEETS[SPRITE].projectile?.skill).toBe('ny4-s1-comet');
    const b = battle(block(2, 2));
    const t = b.foes()[0];
    b.cast('skill');
    b.run(3);
    expect(b.dmg(t.id).length).toBe(1);
    expect(b.dmg().length).toBe(1);
  });

  it('S2 Amethyst Eruption: one hit per enemy in the 2 × 2, the far enemy untouched', () => {
    expect(kit().skill2.effects).toEqual([jasmine.objectContaining({ type: 'DAMAGE', area: 'SQUARE_2' })]);
    expect(animTiming(SPRITE, 'skill2').hits.length).toBe(1);
    const b = battle(block(2, 2, true));
    const far = b.foes().at(-1)!;
    b.cast('skill2');
    b.run(3);
    const hit = new Set(b.dmg().map(d => d.dst));
    expect(hit.size).toBeGreaterThanOrEqual(2);
    expect(b.dmg().length).toBe(hit.size);              // one hit per enemy
    expect(hit.has(far.id)).toBeFalse();
  });

  it('Ult: gauge consumed once, no damage during the descent, ONE impact hit per enemy in the 3 × 3', () => {
    const b = battle(block(3, 3, true));
    const far = b.foes().at(-1)!;
    expect(b.e.requestUlt(b.nyra.id)).toBeFalse();
    b.nyra.mana = b.nyra.maxMana;
    expect(b.e.requestUlt(b.nyra.id)).toBeTrue();
    let castAt = -1;
    for (let i = 0; i < 200 && castAt < 0; i++) {
      b.step();
      const c = b.log.find(x => x.type === 'cast' && x.src === b.nyra.id && x.kind === 'ult');
      if (c) castAt = c.tt;
    }
    expect(castAt).toBeGreaterThan(0);
    expect(b.nyra.mana).toBeLessThan(b.nyra.maxMana);
    b.run(4);
    const impact = animTiming(SPRITE, 'ult').hits[0];
    expect(b.dmg().length).toBeGreaterThanOrEqual(4);
    expect(b.dmg().every(d => d.tt - castAt >= impact - DT * 2)).toBeTrue();   // nothing while it falls
    expect(new Set(b.dmg().map(d => d.dst)).size).toBe(b.dmg().length);
    expect(b.dmg(far.id).length).toBe(0);
    expect(b.log.filter(x => x.type === 'cast' && x.kind === 'ult').length).toBe(1);
  });

  it('clip events: S1 charge → aim → launch · S2 vanish → formation → eruption → reappear · Ult charge → vanish → giant → impact → reappear', () => {
    const at = (k: 'skill' | 'skill2' | 'ult') => Object.fromEntries(animEvents(SPRITE, k).map(x => [x.event, x.t]));
    const s1 = at('skill');
    expect(s1['CHARGE_START']).toBeLessThan(s1['STRIKE_START']);
    expect(s1['STRIKE_START']).toBeLessThan(s1['DAMAGE']);
    const s2 = at('skill2');
    expect(s2['VANISH_START']).toBeLessThan(s2['CHARGE_START']);
    expect(s2['VFX_SPAWN']).toBeLessThan(s2['DAMAGE']);
    expect(s2['DAMAGE']).toBeLessThan(s2['REAPPEAR_START']);
    const u = at('ult');
    expect(u['CHARGE_START']).toBeLessThan(u['VANISH_START']);
    expect(u['VANISH_START']).toBeLessThan(u['STRIKE_START']);
    expect(u['DAMAGE']).toBeLessThan(u['REAPPEAR_START']);
    // the mountain leaves the seal in the sky and touches the ground exactly on the damage event; the ult charge lasts until it dissolves
    expect(Math.abs(fxLength(FX['ny6-ult-fall']) - (u['DAMAGE'] - u['STRIKE_START']))).toBeLessThan(0.01);
    expect(Math.abs(fxLength(FX['ny-ult-charge']) - (u['VANISH_START'] - u['CHARGE_START']))).toBeLessThan(0.03);
    // the S1 charge strip holds the crystal until it launches
    expect(fxLength(FX['ny-s1-charge'])).toBeGreaterThanOrEqual(s1['DAMAGE'] - s1['CHARGE_START']);
  });

  it('VFX: every bound FX exists and is preloaded; layers on their events', () => {
    const names = sheetFxNames(SHEETS[SPRITE]);
    for (const n of ['ny-crystal', 'ny-warp-out', 'ny-warp-in', 'ny15-atk-splinter', 'ny4-s1-comet', ...Object.values(SHEETS[SPRITE].fx!).flat()]) {
      expect(FX[n]).withContext(n).toBeDefined();
      expect(names).withContext(n).toContain(n);
    }
    expect(fxFor(SPRITE, 'skill', { on: 'event', event: 'CHARGE_START' })).toEqual(['ny4-s1-focus', 'ny-s1-charge']);
    expect(fxFor(SPRITE, 'skill', { on: 'impact' })).toEqual(['ny4-s1-geode']);
    expect(fxFor(SPRITE, 'skill2', { on: 'event', event: 'CHARGE_START' })).toEqual(['ny-s2-rune']);
    expect(fxFor(SPRITE, 'skill2', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['ny7-s2-crystals-back', 'ny7-s2-crystals-front']);
    expect(fxFor(SPRITE, 'ult', { on: 'event', event: 'CHARGE_PEAK' })).toEqual(['ny6-ult-gate']);
    expect(fxFor(SPRITE, 'ult', { on: 'event', event: 'STRIKE_START' })).toEqual(['ny6-ult-fall']);
    expect(fxFor(SPRITE, 'ult', { on: 'impact' })).toEqual(['ny6-ult-crash-back', 'ny6-ult-crash-front', 'ny-ult-hit']);
  });

  it('Ult body/feet charge loops through recovery and fades after the clip; the separate crystal keeps its own lifecycle', () => {
    const start = animEvents(SPRITE, 'ult').find(e => e.event === 'CHARGE_START')!.t;
    const end = animTiming(SPRITE, 'ult').total;
    const charge = fxFor(SPRITE, 'ult', { on: 'event', event: 'CHARGE_START' });
    for (const name of ['ny-ult-circle', 'ny-ult-aura-back', 'ny-ult-aura-front']) {
      expect(charge).toContain(name);
      const fx = FX[name];
      expect(fx.at).toBe('self');
      expect(fx.attach).toBeTrue();
      expect(fx.repeat).toBeGreaterThan(1);
      expect(start + fxLength(fx) - fx.fadeOutMs! / 1000).toBeCloseTo(end, 6);
      expect(start + fxLength(fx)).toBeGreaterThan(end);
    }
    expect(charge).toContain('ny-ult-charge');
    expect(FX['ny-ult-circle'].layer).toBe('under');
    expect(FX['ny-ult-aura-back'].layer).toBe('under');
    expect(FX['ny-ult-aura-front'].layer).toBeUndefined();
  });

  describe('crystal companion controller', () => {
    function rig() {
      const live = new Map<number, string>();
      let next = 0;
      const host = {
        spawn: (name: string) => { live.set(++next, name); return next; },
        remove: (ids: number[]) => ids.forEach(id => live.delete(id)),
      };
      const c = new CompanionPlayback(host);
      const names = () => [...live.values()].sort();
      return { c, live, names };
    }
    const me = (alive = true) => [{ id: 1, sprite: SPRITE, alive }];

    it('idle: one looping crystal on its owner; no companion for sheets without one', () => {
      const { c, names } = rig();
      c.sync([...me(), { id: 2, sprite: 'hero-raven.png', alive: true }], 0);
      c.sync(me(), 0.05);
      expect(names()).toEqual(['ny-crystal']);
      expect(c.state(1)).toBe('Idle');
      expect(c.state(2)).toBeUndefined();
    });

    it('S1: taken off at CHARGE_START (no vanish — the charge strip draws it), back after the impact with a reappear', () => {
      const { c, names } = rig();
      c.sync(me(), 0);
      c.handle(1, SPRITE, 'skill', 'CHARGE_START', 0.05);
      expect(names()).toEqual([]);
      expect(c.state(1)).toBe('Charging');
      c.handle(1, SPRITE, 'skill', 'DAMAGE', 0.6);
      expect(c.state(1)).toBe('Rushing');
      c.sync(me(), 0.7);
      expect(c.shown(1)).toBeFalse();
      c.handle(1, SPRITE, 'skill', 'impact', 0.8);
      c.sync(me(), 0.9);
      expect(c.shown(1)).toBeFalse();                    // delay 0.15
      c.sync(me(), 0.96);
      expect(c.state(1)).toBe('Manifesting');
      expect(names()).toEqual(['ny-warp-in']);
      c.sync(me(), 0.96 + fxLength(FX['ny-warp-in']) + 0.01);
      expect(names()).toEqual(['ny-crystal']);
      expect(c.state(1)).toBe('Idle');
    });

    it('S2: vanish FX on VANISH_START, back on REAPPEAR_START', () => {
      const { c, names } = rig();
      c.sync(me(), 0);
      c.handle(1, SPRITE, 'skill2', 'cast', 0);
      expect(c.shown(1)).toBeTrue();
      c.handle(1, SPRITE, 'skill2', 'VANISH_START', 0.2);
      expect(names()).toEqual(['ny-warp-out']);
      c.handle(1, SPRITE, 'skill2', 'REAPPEAR_START', 1.1);
      c.sync(me(), 1.1);
      expect(names()).toContain('ny-warp-in');
      expect(names()).not.toContain('ny-crystal');
    });

    it('interrupted clip: the safety time brings it back; cancel() brings it back at once', () => {
      const { c } = rig();
      c.sync(me(), 0);
      c.handle(1, SPRITE, 'skill2', 'VANISH_START', 0.2);
      c.sync(me(), 1.0);
      expect(c.shown(1)).toBeFalse();
      c.sync(me(), 0.2 + 2.0 + 0.01);
      expect(c.state(1)).toBe('Manifesting');
      const r = rig();
      r.c.sync(me(), 0);
      r.c.handle(1, SPRITE, 'ult', 'CHARGE_START', 0.35);
      r.c.cancel(1, 0.5);
      r.c.sync(me(), 0.5);
      expect(r.c.state(1)).toBe('Manifesting');
    });

    it('death disables (nothing drawn), revive restores; clear() drops windows and FX', () => {
      const { c, names } = rig();
      c.sync(me(), 0);
      c.handle(1, SPRITE, 'ult', 'CHARGE_START', 0.35);
      c.sync(me(false), 0.5);
      expect(c.state(1)).toBe('Disabled');
      expect(names()).toEqual([]);
      c.handle(1, SPRITE, 'ult', 'VANISH_START', 0.6);  // ignored while disabled
      c.sync(me(true), 1.0);
      expect(c.state(1)).toBe('Idle');
      expect(names()).toEqual(['ny-crystal']);
      c.clear();
      expect(names()).toEqual([]);
      c.sync(me(), 1.1);
      expect(names()).toEqual(['ny-crystal']);
    });
  });
});
