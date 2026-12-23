import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { animEvents, SHEETS, animTiming } from '../../core/data/sprites';
import { StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';

/**
 * Fei — The Wandering Bow (user 2026-12-07 spec §13): one-arrow basic · Swift Volley (3 random arrows) · Piercing Shot
 * (1 heavy arrow) · Fivefold Spirit Arrow (5 random spirit arrows). Values are provisional: these pin the behaviour.
 */
describe('Fei — Arrow Shot · Swift Volley · Piercing Shot · Fivefold Spirit Arrow', () => {
  const kit = () => kitOf('fei', 'archer');
  const DT = 0.05;
  let uid = 0;
  const spec = (id: string, r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID[id];
    return { name: t.name, cls: t.cls, heroId: id, heroUid: ++uid, sprite: t.sprite, pos: { r, c },
      stats: { ...heroStats(t, { uid, templateId: id, level: 1, potential: 'B' }), hp: 5000 } };
  };
  /** Fei alone vs `n` slimes (any lane), the slimes frozen so only Fei's shots matter */
  function battle(n = 3, seed = 7, basic = false) {
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999,
      enemies: Array.from({ length: n }, (_, i) => ({ enemy: 'forest_slime', r: i % 2, c: i % 3 })) };
    const e = new BattleEngine({ allies: [spec('fei', 4, 1)], stage, enemyTemplates: ENEMIES, seed });
    const log: BattleEvent[] = [];
    const shotTimes: number[] = [];
    const step = () => {
      e.units.filter(u => u.side === 'enemy').forEach(u => { u.castLock = 1e9; });
      // only the shot under test: no AI skills, and no basic arrows unless asked
      const f = e.units.find(u => u.heroId === 'fei');
      if (f) { f.cd1 = f.cd2 = 1e9; if (!basic) f.atkCd = 1e9; }
      e.step(DT);
      const events = e.drainEvents();
      log.push(...events);
      shotTimes.push(...events.filter(x => x.type === 'projectile' && x.kind === 'ult').map(() => e.time));
    };
    const run = (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); };
    step();
    const fei = e.units.find(u => u.heroId === 'fei')!;
    const foes = () => e.units.filter(u => u.side === 'enemy' && u.alive);
    foes().forEach(f => { f.hp = f.maxHp = 1e6; });
    const of = <T extends BattleEvent['type']>(type: T) => log.filter(x => x.type === type) as Extract<BattleEvent, { type: T }>[];
    const shots = (kind: string) => of('projectile').filter(p => p.src === fei.id && p.kind === kind);
    const cast = (slot: 'skill' | 'skill2' | 'ult', t: BattleUnit = foes()[0]) => {
      fei.castLock = 0;
      e.skills.use(fei, slot, kit()[slot], t);
    };
    return { e, log, shotTimes, run, step, fei, foes, of, shots, cast };
  }

  it('is a 1★ Archer (existing class, class ids) on the starter bench with a sheet', () => {
    expect(HERO_BY_ID['fei']).toEqual(jasmine.objectContaining({ cls: 'archer', star: 1, sprite: 'hero-fei.png' }));
    expect([kit().skill.id, kit().skill2.id, kit().ult.id]).toEqual([CLASS_KITS.archer.skill.id, CLASS_KITS.archer.skill2.id, CLASS_KITS.archer.ult.id]);
    expect(SHEETS['hero-fei.png'].projectile).toEqual({ attack: 'fe-arrow', skill: 'fe5-s1-swallow', skill2: 'fe4-s2-shot', ult: ['fe8-ult-arrow-a', 'fe8-ult-arrow-b', 'fe8-ult-arrow-c', 'fe8-ult-arrow-d', 'fe8-ult-arrow-e'] });
  });

  it('1. Arrow Shot: one arrow per attack, the clip shows one release', () => {
    expect(kit().attack.repeat).toBeUndefined();
    expect(animTiming('hero-fei.png', 'attack').hits.length).toBe(1);
    const b = battle(1, 7, true);
    b.run(3);
    const arrows = b.shots('attack');
    expect(arrows.length).toBeGreaterThan(0);
    // every arrow is its own projectile and lands once
    expect(b.of('damage').length).toBeLessThanOrEqual(arrows.length);
  });

  it('2–4. Swift Volley: three arrows, each at its own random living enemy, repeats allowed, every enemy eligible', () => {
    expect(animTiming('hero-fei.png', 'skill').hits.length).toBe(3);
    // projectile skills send no DAMAGE clip event: the flash at the bow hangs on the spawn, once per shot (user 2026-12-22)
    const at = (k: string) => animEvents('hero-fei.png', 'skill').filter(e => e.event === k).map(e => e.t);
    expect(at('PROJECTILE_SPAWN')).toEqual(at('DAMAGE'));
    const seen = new Set<number>();
    let repeated = false;
    for (let seed = 1; seed <= 12; seed++) {
      const b = battle(3, seed);
      b.cast('skill');
      b.run(1.5);
      const arrows = b.shots('skill');
      expect(arrows.length).toBe(3);
      arrows.forEach(a => seen.add(a.dst));
      if (new Set(arrows.map(a => a.dst)).size < 3) repeated = true;
      // the basic-attack target is not taken over by the random volley
    }
    expect(seen.size).toBe(3);
    expect(repeated).toBeTrue();
  });

  it('5. Swift Volley with one enemy left: all three arrows at it', () => {
    const b = battle(1);
    b.cast('skill');
    b.run(1.5);
    const arrows = b.shots('skill');
    expect(arrows.length).toBe(3);
    expect(new Set(arrows.map(a => a.dst)).size).toBe(1);
  });

  it('6–8. Piercing Shot: one heavy arrow, one damage, plain single target (no penetration / debuff / CC)', () => {
    const s = kit().skill2;
    expect(s.repeat).toBeUndefined();
    expect(s.effects).toEqual([{ type: 'DAMAGE', area: 'SINGLE', primary: jasmine.any(Number) as unknown as number }]);
    expect((s.effects[0] as { primary: number }).primary).toBeGreaterThan((kit().skill.effects[0] as { primary: number }).primary * 2);
    const b = battle(3);
    const t = b.foes()[1];
    b.cast('skill2', t);
    b.run(2);
    expect(b.shots('skill2').map(a => a.dst)).toEqual([t.id]);
    expect(b.of('damage').filter(d => d.dst === t.id).length).toBe(1);
  });

  it('9–13. Fivefold Spirit Arrow: kneel clip, five spirit arrows at random enemies, all five on a lone enemy', () => {
    expect(animTiming('hero-fei.png', 'ult').hits.length).toBe(1);
    expect(SHEETS['hero-fei.png'].anims['ult']?.events?.['CHARGE_START']).toBeDefined();
    const b = battle(3, 3);
    b.cast('ult');
    b.run(1.5);
    expect(b.shots('ult').length).toBe(0);
    b.run(1.5);
    expect(b.shots('ult').length).toBe(5);
    expect(new Set(b.shotTimes).size).toBe(1);
    const lone = battle(1);
    lone.cast('ult');
    lone.run(3);
    const arrows = lone.shots('ult');
    expect(arrows.length).toBe(5);
    expect(new Set(arrows.map(a => a.dst)).size).toBe(1);
  });

  it('the split release samples all distant lanes and still resolves all five arrows on a lone survivor', () => {
    const seen = new Set<number>();
    for (let seed = 1; seed <= 16; seed++) {
      const b = battle(3, seed);
      b.foes().forEach((f, i) => { f.pos = { r: i, c: 14 }; });
      b.cast('ult'); b.run(4);
      expect(b.shots('ult').length).toBe(5);
      expect(new Set(b.shotTimes).size).toBe(1);
      b.shots('ult').forEach(p => seen.add(b.e.units.find(f => f.id === p.dst)!.pos.r));
    }
    expect([...seen].sort()).toEqual([0, 1, 2]);
    const lone = battle(1); lone.cast('ult'); lone.run(3);
    expect(lone.of('damage').filter(d => d.dst === lone.foes()[0].id).length).toBe(5);
  });

  it('death during charge cancels the single release', () => {
    const b = battle(3); b.cast('ult'); b.run(.8);
    (b.e as any).applyDamage(b.fei, b.fei.hp + 1, false);
    b.run(3); expect(b.shots('ult').length).toBe(0);
  });

  it('14–16. a defeated enemy leaves the pool; with nobody left the remaining shots stop', () => {
    const b = battle(2);
    const [a, z] = b.foes();
    b.cast('ult', a);
    b.run(0.85); // still charging; a dead aimed target must leave the release pool
    expect(b.shots('ult').length).toBe(0);
    (b.e as any).applyDamage(a, a.hp + 1, false);
    b.run(3);
    const later = b.shots('ult').slice(1);
    expect(later.every(p => p.dst === z.id)).toBeTrue();

    const c = battle(1);
    const only = c.foes()[0];
    c.cast('skill', only);
    c.run(0.25); // shot 1 out
    (c.e as any).applyDamage(only, only.hp + 1, false);
    c.run(2);
    expect(c.shots('skill').length).toBe(1);
  });

  it('17, 21. the Ultimate costs one gauge; random volleys ignore the player focus and keep the basic target', () => {
    const b = battle(3, 5);
    const [x, y] = b.foes();
    b.fei.targetId = x.id;
    b.e.setFocus(y.id);
    expect(kit().ult.target).toBe('RANDOM_ENEMY');
    expect(kit().skill.target).toBe('RANDOM_ENEMY');
    b.cast('skill', x);
    b.run(1.5);
    expect(b.fei.targetId).toBe(x.id);
    b.fei.mana = 100;
    expect(b.e.requestUlt(b.fei.id)).toBeTrue();
    // (he walks into range first: a ready ultimate waits until he has settled)
    b.run(5);
    expect(b.shots('ult').length).toBe(5);
    expect(b.fei.mana).toBe(0);
  });

  it('22. skill arrows grant no Ultimate gauge (only basic hits do)', () => {
    const b = battle(3);
    b.fei.mana = 0;
    b.cast('skill');
    b.run(1.2);
    expect(b.fei.mana).toBe(0);
  });
});
