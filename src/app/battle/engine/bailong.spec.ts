import '../../../testing/legacy-roster';
import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, HERO_DEFINITIONS, kitOf } from '../../core/data/hero-skills';
import { animEvents, animTiming, clipClock, FX, fxNames, impactFeelOf, SHEETS } from '../../core/data/sprites';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { EnemyPlacement, StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent } from './battle-engine';
import { applyBuff } from './buffs';

/**
 * Bai Long (White Dragon Spear) — visual pipeline on the shared systems: SHEETS clip events → animEvents → engine
 * semantic events (presentation) · DAMAGE timing · contact feel · fighter baseline numbers.
 * v4 rework (user 2026-12-04): painted motion sheets · S1 dragon bolt + S2 Sweeping Moon VFX (user 2026-12-05).
 */

const SPRITE = 'hero-bailong.png';
const DT = 0.05;
type Ev = BattleEvent & { t: number };

const spec = (id: string, depth = 0, lane = 1): UnitSpec => {
  const t = HERO_BY_ID[id];
  return {
    name: t.name, cls: t.cls, heroId: id, heroUid: 900, sprite: t.sprite,
    stats: { ...heroStats(t, { uid: 0, templateId: id, level: 1, potential: 'B' }), hp: 99999 },
    pos: { r: depth, c: lane },
  };
};

/** Bai Long vs slimes in his lane (adjacent, one behind, … — `n` of them): a skill used by hand at t0 */
function thrust(seed = 7, slot: 'skill' | 'skill2' | 'ult' = 'skill', foeHp = 99999, n = 2) {
  const enemies: EnemyPlacement[] = Array.from({ length: n }, (_, i) => ({ enemy: 'forest_slime', r: i, c: 1 }));
  const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
  const e = new BattleEngine({ allies: [spec('bailong')], stage, enemyTemplates: ENEMIES, seed });
  const log: Ev[] = [];
  const step = () => {
    for (const u of e.units) if (u.alive && u.side === 'enemy') applyBuff(u, STATUS_EFFECTS['stun'], 0, { duration: 1 });
    e.step(DT);
    for (const ev of e.drainEvents()) log.push({ ...ev, t: e.time });
  };
  step();
  const hero = e.units.find(u => u.heroId === 'bailong')!;
  const foes = e.units.filter(u => u.side === 'enemy');
  for (const f of foes) f.hp = f.maxHp = foeHp;
  // line them up: hero c, target c+1, the one behind c+2 (same lane)
  (e as any).relocate(hero, { r: 1, c: 5 }, 'blink');
  foes.forEach((f, i) => (e as any).relocate(f, { r: 1, c: 6 + i }, 'blink'));
  hero.cd1 = hero.cd2 = 99;
  hero.atkCd = 99;
  const t0 = e.time;
  e.skills.use(hero, slot, kitOf('bailong', 'fighter')[slot], foes[0]);
  for (const ev of e.drainEvents()) log.push({ ...ev, t: e.time });
  for (let i = 0; i < 70; i++) step();
  return { e, log, hero, foes, t0 };
}

describe('Bai Long v4 — data (sheet / clip events, motions only)', () => {
  const sheet = SHEETS[SPRITE];

  it('painted atlas: 8 rows, bottom-anchored 240 × 230 cells, no pixelation; S1 river dragon, S2 moon and the baked ult VFX', () => {
    const a = sheet.anims;
    expect([a.idle!.frames, a.walk!.frames, a.hurt!.frames, a.attack!.frames, a.die!.frames]).toEqual([18, 16, 10, 14, 20]);
    expect(new Set(Object.values(a).map(x => x!.row)).size).toBe(8);
    expect([sheet.cols, sheet.rows, sheet.cellW, sheet.cellH]).toEqual([59, 8, 240, 230]);
    expect(sheet.pixelated).toBeFalsy();
    expect(fxNames(SPRITE, 'skill')).toEqual(['bl5-s1-dragon', 'bl5-s1-splash']);
    expect(fxNames(SPRITE, 'skill2')).toEqual(['bl6-s2-moon', 'bl6-s2-cut']);
    const ult = fxNames(SPRITE, 'ult');
    expect(ult).toEqual(['charge', 'breath', 'climb', 'slam'].flatMap(p => [`bl9-ult-${p}-back`, `bl9-ult-${p}-front`]));
    // every ult layer plays from the cast, in order, ending before the clip + its slam burst
    const end = animTiming(SPRITE, 'ult').total * 1000 + 600;
    for (const n of ult) expect((FX[n].delayMs ?? 0) + FX[n].frames * FX[n].frameMs).toBeLessThan(end);
    for (const k of ['skill', 'skill2', 'ult'] as const) {
      const c = sheet.anims[k]!;
      expect(c.seq!.length).toBe(c.frames);
      expect(c.steps!.length).toBe(c.frames);
      expect(c.frames).toBeLessThanOrEqual(sheet.cols);
    }
  });

  for (const k of ['skill', 'skill2'] as const) {
    it(`${k}: semantic events ordered inside the clip, DAMAGE drives animTiming().hit`, () => {
      const ev = animEvents(SPRITE, k);
      for (let i = 1; i < ev.length; i++) expect(ev[i].t).toBeGreaterThanOrEqual(ev[i - 1].t);
      const at = (n: string) => ev.find(x => x.event === n)!.t;
      expect(at('STRIKE_START')).toBeLessThan(at('DAMAGE'));
      expect(at('VFX_SPAWN')).toBeLessThanOrEqual(at('DAMAGE'));
      // S1 is a travelling bolt: its impacts come from the engine per cell, not from the clip
      if (k === 'skill2') expect(at('IMPACT')).toBe(at('DAMAGE'));
      else expect(ev.some(x => x.event === 'IMPACT')).toBeFalse();
      expect(at('RECOVERY_START')).toBeGreaterThan(at('DAMAGE'));
      const tm = animTiming(SPRITE, k);
      expect(tm.hit).toBeCloseTo(at('DAMAGE'), 6);
      expect(tm.total).toBeGreaterThanOrEqual(0.9);
      expect(tm.total).toBeLessThanOrEqual(1.4);
      expect(impactFeelOf(SPRITE, k)!.hitStopMs!).toBeLessThanOrEqual(60);
    });
  }

  it('basic thrust lands around 0.24 s (old clip ≈ 0.255 s)', () => {
    const tm = animTiming(SPRITE, 'attack');
    expect(tm.hit).toBeGreaterThan(0.2);
    expect(tm.hit).toBeLessThan(0.3);
    expect(tm.total).toBeLessThan(0.7);
  });
});

describe('Bai Long v4 — Ultimate combo (charge → twirl → thrust → leap slam)', () => {
  const ev = () => animEvents(SPRITE, 'ult');
  const at = (n: string, i = 0) => ev().find(x => x.event === n && x.index === i)!;

  it('one continuous clip 3.0–3.6 s with five hits: twirl ×2, fire breath ×2, slam', () => {
    const tm = animTiming(SPRITE, 'ult');
    expect(tm.total).toBeGreaterThanOrEqual(3.0);
    expect(tm.total).toBeLessThanOrEqual(3.6);
    expect(tm.hits.length).toBe(5);
    for (let i = 0; i < 5; i++) expect(at('STRIKE_START', i).t).toBeLessThan(at('DAMAGE', i).t);
    for (let i = 1; i < 5; i++) expect(at('DAMAGE', i - 1).t).toBeLessThan(at('DAMAGE', i).t);
    expect(at('DAMAGE', 3).t).toBeLessThan(at('FINAL_ANTICIPATION').t);
    expect(at('FINAL_ANTICIPATION').t).toBeLessThan(at('DAMAGE', 4).t);
    // hits land in their phases of the baked VFX: twirl 0.97–1.74 · breath 1.74–2.12 · slam 2.855
    const d = [0, 1, 2, 3, 4].map(i => at('DAMAGE', i).t);
    for (const i of [0, 1]) expect(d[i]).toBeGreaterThan(0.97), expect(d[i]).toBeLessThan(1.74);
    for (const i of [2, 3]) expect(d[i]).toBeGreaterThan(1.74), expect(d[i]).toBeLessThan(2.12);
    expect(d[4]).toBeCloseTo(2.855, 3);
  });

  it('a short charge stance opens the combo, before the twirl starts', () => {
    const start = at('CHARGE_START').t, peak = at('CHARGE_PEAK').t, twirl = at('STRIKE_START', 0).t;
    expect(start).toBeLessThan(peak);
    expect(twirl - start).toBeGreaterThan(0.5);
    expect(twirl - start).toBeLessThan(1.2);
    // the held charge pose is the longest beat of the whole clip
    const steps = SHEETS[SPRITE].anims.ult!.steps!;
    expect(Math.max(...steps)).toBe(steps[4]);
    expect(clipClock(SHEETS[SPRITE].anims.ult!).at(4)).toBeCloseTo(peak, 6);
  });

  it('hit-stop / shake escalate to the ground slam', () => {
    const f = [0, 1, 2, 3, 4].map(i => impactFeelOf(SPRITE, 'ult', i)!);
    for (let i = 1; i < 5; i++) expect(f[i].shakePx!).toBeGreaterThan(f[i - 1].shakePx!);
    expect(f[4].hitStopMs!).toBeGreaterThanOrEqual(80);
    expect(f[4].hitStopMs!).toBeLessThanOrEqual(130);
  });

  it('balance unchanged: ground cross 280 / 140 %, five weights sum to 1, the slam weighs most', () => {
    const k = HERO_DEFINITIONS['bailong'].kit.ult;
    expect(k.effects).toEqual([{ type: 'DAMAGE', area: 'FRONT_CROSS', primary: 2.8, secondary: 1.4 }]);
    expect([k.id, k.range]).toEqual([CLASS_KITS.fighter.ult.id, 1]);
    expect(k.repeat!.count).toBe(5);
    expect(k.repeat!.weights!.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 9);
    expect(Math.max(...k.repeat!.weights!)).toBe(k.repeat!.weights![4]);
  });

  it('engine: five hits on the five DAMAGE events, the slam hits hardest', () => {
    const b = thrust(3, 'ult');
    const hits = b.log.filter(x => x.type === 'animEvent' && x.src === b.hero.id && (x as any).event === 'DAMAGE') as any[];
    expect(hits.map(h => h.index)).toEqual([0, 1, 2, 3, 4]);
    const want = animTiming(SPRITE, 'ult').hits;
    hits.forEach((h, i) => expect(Math.abs(h.t - b.t0 - want[i])).toBeLessThan(0.11));
    const prim = b.foes[0].id;
    const amounts = [0, 1, 2, 3, 4].map(i => b.log.filter(x => x.type === 'damage' && (x as any).dst === prim && Math.abs(x.t - hits[i].t) < 0.06).reduce((a, d: any) => a + d.amount, 0));
    expect(amounts.every(a => a > 0)).toBeTrue();
    expect(amounts[4]).toBeGreaterThan(Math.max(...amounts.slice(0, 4)));
  });

  it('the logical position never follows the art (no root motion)', () => {
    const b = thrust(4, 'ult');
    expect(b.hero.pos).toEqual({ r: 1, c: 5 });
  });
});

describe('Bai Long — balance unchanged (fighter baseline)', () => {
  const kit = HERO_DEFINITIONS['bailong'].kit;
  const fighter = CLASS_KITS.fighter;

  it('3★ fighter; stats = fighter formula; range from data, not from the PNG', () => {
    expect(HERO_BY_ID['bailong']).toEqual(jasmine.objectContaining({ cls: 'fighter', star: 3, sprite: SPRITE }));
    const s = (id: string) => heroStats(HERO_BY_ID[id], { uid: 0, templateId: id, level: 1, potential: 'B' });
    expect(s('bailong')).toEqual(s('jin'));
  });

  it('Dragon Thrust: a bolt down the lane — the 3 cells ahead at 180 %, struck as it travels, cd 10, same rank table id', () => {
    expect(kit.skill.effects).toEqual([{ type: 'DAMAGE', area: 'FRONT_LINE_3', primary: 1.8, travel: 9 }]);
    expect(kit.skill.cooldown).toBe(fighter.skill2.cooldown);
    expect(kit.skill.id).toBe(fighter.skill2.id);
    expect(kit.skill.slot).toBe('skill');
    expect(kit.attack).toBe(fighter.attack);
  });
});

describe('Bai Long — engine (semantic events, damage timing)', () => {
  it('emits CAST_START → ANTICIPATION_PEAK → STRIKE_START → DAMAGE + VFX_SPAWN → RECOVERY_START → ANIMATION_END', () => {
    const b = thrust();
    const evs = b.log.filter(x => x.type === 'animEvent' && x.src === b.hero.id) as (Ev & { event: string; kind?: string })[];
    const names = evs.map(x => x.event);
    expect(names.slice(0, 3)).toEqual(['CAST_START', 'ANTICIPATION_PEAK', 'STRIKE_START']);
    expect(names.slice(3, 5).sort()).toEqual(['DAMAGE', 'VFX_SPAWN']);
    expect(names.slice(5)).toEqual(['RECOVERY_START', 'ANIMATION_END']);
    expect(evs.filter(x => x.event !== 'DAMAGE').every(x => x.kind === 'skill')).toBeTrue();
  });

  it('the bolt strikes the 3 cells ahead in order as it reaches them (9 cells / s after DAMAGE), never the 4th', () => {
    const b = thrust(7, 'skill', 99999, 4);
    const want = animEvents(SPRITE, 'skill').find(x => x.event === 'DAMAGE')!.t;
    const ids = b.foes.map(f => f.id);
    const dmg = b.log.filter(x => x.type === 'damage' && ids.includes((x as any).dst)) as (Ev & { dst: number; amount: number })[];
    expect(dmg.map(d => d.dst)).toEqual(ids.slice(0, 3));
    // the engine runs in 0.05 s steps: each hit lands on the first step at / after the bolt reaches its cell
    dmg.forEach((d, i) => {
      expect(d.t - b.t0).toBeGreaterThanOrEqual(want + (i + 0.5) / 9 - 1e-6);
      expect(d.t - b.t0).toBeLessThan(want + (i + 0.5) / 9 + 2 * DT + 1e-6);
    });
    for (let i = 1; i < dmg.length; i++) expect(dmg[i].t).toBeGreaterThanOrEqual(dmg[i - 1].t);
    const strike = b.log.find(x => x.type === 'animEvent' && (x as any).event === 'STRIKE_START')!;
    expect(strike.t).toBeLessThan(dmg[0].t);
    const impacts = b.log.filter(x => x.type === 'impact' && x.src === b.hero.id) as (Ev & { index: number; hits: number[] })[];
    expect(impacts.map(x => [x.index, x.hits])).toEqual([[0, [ids[0]]], [1, [ids[1]]], [2, [ids[2]]]]);
    impacts.forEach((x, i) => expect(x.t).toBe(dmg[i].t));
  });

  it('a dead caster drops the rest of the clip events', () => {
    const enemies: EnemyPlacement[] = [{ enemy: 'forest_slime', r: 0, c: 1 }];
    const e = new BattleEngine({ allies: [spec('bailong')], stage: { floor: 1, mode: 'eliminate', timeLimit: 999, enemies }, enemyTemplates: ENEMIES, seed: 3 });
    e.step(DT);
    e.drainEvents();
    const hero = e.units.find(u => u.heroId === 'bailong')!;
    const foe = e.units.find(u => u.side === 'enemy')!;
    e.skills.use(hero, 'skill', kitOf('bailong', 'fighter').skill, foe);
    e.step(0.1);
    (e as any).applyDamage(hero, hero.hp + hero.shield + 1, false);
    for (let i = 0; i < 30; i++) e.step(DT);
    const names = e.drainEvents().filter(x => x.type === 'animEvent' && x.src === hero.id).map(x => (x as any).event);
    expect(names).not.toContain('IMPACT');
    expect(names).not.toContain('DAMAGE');
  });
});

