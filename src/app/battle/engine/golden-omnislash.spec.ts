import '../../../testing/legacy-roster';
import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { kitOf } from '../../core/data/hero-skills';
import { animTiming, castClipTiming, FX, fxAttached, fxFor, SHEETS } from '../../core/data/sprites';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { EnemyPlacement, StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent } from './battle-engine';
import { applyBuff } from './buffs';
import { createBattle } from '../battle-session';
import { ascensionDuel } from '../../core/data/economy';

/**
 * Aren (user 2026-12-05) — Golden Omnislash: generic teleport strike chain (SkillDefinition.teleportStrikes).
 * Random target + random side per strike, a random strike clip, damage on that clip's DAMAGE, reselect a lost target,
 * stop early with no enemies, blink home, one gauge use, AI held for the chain, nothing carried into the next wave.
 */

const DT = 0.05;
type Ev = BattleEvent & { t: number };

const spec = (id: string, r = 1, c = 1): UnitSpec => {
  const t = HERO_BY_ID[id];
  return {
    name: t.name, cls: t.cls, heroId: id, heroUid: 900, sprite: t.sprite,
    stats: { ...heroStats(t, { uid: 0, templateId: id, level: 1, potential: 'B' }), hp: 99999 },
    pos: { r, c },
  };
};

interface Opts { seed?: number; foes?: number; foeHp?: number; enemy?: string; cells?: { r: number; c: number }[]; exclusive?: boolean }

/** Aren at (lane 1, col 3) vs stunned foes at `cells`; the ult used by hand at t0 */
function omnislash(o: Opts = {}) {
  const n = o.cells?.length ?? o.foes ?? 3;
  const enemies: EnemyPlacement[] = Array.from({ length: n }, (_, i) => ({ enemy: o.enemy ?? 'forest_slime', r: i % 3, c: Math.floor(i / 3) }));
  const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
  const e = new BattleEngine({ allies: [spec('aren')], stage, enemyTemplates: ENEMIES, seed: o.seed ?? 7, exclusiveUltimates: o.exclusive });
  const log: Ev[] = [];
  const step = () => {
    for (const u of e.units) if (u.alive && u.side === 'enemy') applyBuff(u, STATUS_EFFECTS['stun'], 0, { duration: 1 });
    e.step(DT);
    for (const ev of e.drainEvents()) log.push({ ...ev, t: e.time });
  };
  step();
  const hero = e.units.find(u => u.heroId === 'aren')!;
  const foes = e.units.filter(u => u.side === 'enemy');
  for (const f of foes) f.hp = f.maxHp = o.foeHp ?? 99999;
  (e as any).relocate(hero, { r: 1, c: 3 }, 'blink');
  const cells = o.cells ?? foes.map((_, i) => ({ r: i % 3, c: 8 + Math.floor(i / 3) * 2 }));
  foes.forEach((f, i) => (e as any).relocate(f, cells[i], 'blink'));
  hero.cd1 = hero.cd2 = 99;
  hero.atkCd = 99;
  hero.mana = hero.maxMana;
  const home = { ...hero.pos };
  log.length = 0;
  const t0 = e.time;
  e.requestUlt(hero.id);
  const run = (seconds: number) => { for (let i = 0; i < seconds / DT; i++) step(); };
  return { e, log, hero, foes, home, t0, run, step };
}

const hits = (log: Ev[]) => log.filter(x => x.type === 'impact' && x.kind === 'ult') as (Ev & { type: 'impact' })[];
const clips = (log: Ev[]) => log.filter(x => x.type === 'clip') as (Ev & { type: 'clip' })[];

describe('Aren — data', () => {
  it('registered as a 1★ Fighter with a 14-row sheet, the strike casts and the UI art', () => {
    expect(HERO_BY_ID['aren']).toEqual(jasmine.objectContaining({ cls: 'fighter', star: 1, sprite: 'hero-aren.png' }));
    const sheet = SHEETS['hero-aren.png'];
    expect([sheet.cols, sheet.rows]).toEqual([25, 14]);
    expect(Object.keys(sheet.casts!)).toEqual(['omni1', 'omni2', 'omni3', 'omni4', 'omni5', 'omniFinal']);
    // the finisher has its own golden copy of the Rising Slash row (same frames, not row 5)
    expect(sheet.casts!['omniFinal']!.row).toBe(13);
    expect(sheet.casts!['omniFinal']!.frames).toBe(sheet.anims.skill!.frames);
    const rows = [...Object.values(sheet.anims), ...Object.values(sheet.casts!)].map(a => a!.row);
    expect(new Set(rows).size).toBe(14);
    for (const c of Object.keys(sheet.casts!)) {
      const t = castClipTiming('hero-aren.png', c);
      expect(t.hit).toBeGreaterThan(0.1);
      expect(t.hit).toBeLessThan(t.total);
    }
  });

  it('kit: S1 single physical slash · S2 self ATK buff that refreshes (no stacking) · Ult 5 even strikes', () => {
    const k = kitOf('aren', 'fighter');
    expect(k.skill.effects).toEqual([{ type: 'DAMAGE', area: 'SINGLE', primary: 2.0 }]);
    expect(k.skill2.effects).toEqual([{ type: 'APPLY_STATUS', status: 'battle_spirit', to: 'SELF' }]);
    expect(STATUS_EFFECTS['battle_spirit'].stackPolicy).toBe('REFRESH_DURATION');
    expect(STATUS_EFFECTS['battle_spirit'].modifiers?.attackMultiplier).toBeGreaterThan(1);
    expect(k.ult.repeat!.count).toBe(5);
    expect(k.ult.repeat!.weights!.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 6);
    expect(k.ult.teleportStrikes!.clips).toEqual(['omni1', 'omni2', 'omni3', 'omni5']);
    expect(k.ult.teleportStrikes!.finisher).toBe('omniFinal');
  });
});

describe('Aren — Battle Spirit', () => {
  it('re-casting refreshes the one buff instead of stacking it', () => {
    const { e, hero, run } = omnislash({ foes: 1 });
    run(5);
    const k = kitOf('aren', 'fighter');
    e.skills.use(hero, 'skill2', k.skill2, hero);
    run(2);
    e.skills.use(hero, 'skill2', k.skill2, hero);
    run(2);
    expect(hero.buffs.filter(b => b.def.id === 'battle_spirit').length).toBe(1);
  });
});

describe('Aren — Golden Omnislash (teleport strike chain)', () => {
  it('one enemy: 5 strikes on it, damage once per strike, the gauge spent once, back home at the end', () => {
    const s = omnislash({ foes: 1 });
    s.step();
    expect(s.hero.mana).toBe(0);
    const home = { ...s.hero.pos };   // where the cast began (the queued ult fires on this step)
    const back = () => s.log.some(x => x.type === 'animEvent' && x.name.endsWith('_RETURN'));
    for (let i = 0; i < 200 && !back(); i++) s.step();
    expect(s.hero.pos).toEqual(home);
    const h = hits(s.log);
    expect(h.length).toBe(5);
    expect(h.map(x => x.index)).toEqual([0, 1, 2, 3, 4]);
    expect(h.every(x => x.dst === s.foes[0].id)).toBeTrue();
    const dmg = s.log.filter(x => x.type === 'damage' && x.dst === s.foes[0].id);
    expect(dmg.length).toBe(5);
    expect(s.hero.skillAction).toBeUndefined();
    // no gauge loop: a skill / ult gives no gauge — only taking hits (stunned foes: none) or basic attacks
    expect(s.hero.mana).toBeLessThan(s.hero.maxMana);
  });

  it('each strike blinks beside its target, faces it and plays a random clip, the last one the rising-slash finisher', () => {
    const s = omnislash({ foes: 3 });
    const sides: number[] = [];
    let n = 0;
    for (let i = 0; i < 120 && n < 5; i++) {
      s.step();
      const c = clips(s.log);
      if (c.length > n) {
        const f = s.foes.find(x => x.id === c[n].dst)!;
        expect(Math.abs(f.pos.c - s.hero.pos.c) + Math.abs(f.pos.r - s.hero.pos.r)).toBeGreaterThan(0);
        expect(s.hero.actionFacing!.left).toBe(f.pos.c < s.hero.pos.c);
        sides.push(Math.sign(s.hero.pos.c - f.pos.c));
        n = c.length;
      }
    }
    expect(n).toBe(5);
    const all = clips(s.log);
    for (const c of all.slice(0, 4)) expect(['omni1', 'omni2', 'omni3', 'omni5']).toContain(c.clip);
    expect(all[4].clip).toBe('omniFinal');
  });

  it('every blink emits VANISH_START at the spot left and REAPPEAR_START at the landing spot', () => {
    const s = omnislash({ foes: 3 });
    const home = { x: s.hero.x, y: s.hero.y };
    s.run(8);
    const ev = s.log.filter(x => x.type === 'animEvent' && x.kind === 'ult' && (x.event === 'VANISH_START' || x.event === 'REAPPEAR_START')) as
      (Ev & { type: 'animEvent' })[];
    const vanish = ev.filter(x => x.event === 'VANISH_START');
    // 5 strikes (some may land without moving) + the way home
    expect(vanish.length).toBeGreaterThanOrEqual(2);
    expect(vanish[0].at).toEqual(home);
    for (const v of vanish) expect(v.at).toBeDefined();
    const back = ev.filter(x => x.event === 'REAPPEAR_START').length;
    expect(back === vanish.length || back === vanish.length - 1).toBeTrue();
    const fx = FX['ar8-ult-vanish'];
    expect(fx.event).toBe('VANISH_START');
    expect(fxAttached('ar8-ult-vanish')).toBeFalse();
    expect(fxFor('hero-aren.png', 'ult', { on: 'event', event: 'VANISH_START' })).toEqual(['ar8-ult-vanish']);
    expect(fxFor('hero-aren.png', 'ult', { on: 'event', event: 'REAPPEAR_START' })).toEqual(['ar8-ult-arrive']);
  });

  it('random over seeds: repeated hits on the same enemy, both sides and every pool clip appear', () => {
    const seenSide = new Set<number>();
    const seenClip = new Set<string>();
    let repeated = false;
    for (let seed = 1; seed <= 30; seed++) {
      const s = omnislash({ seed, foes: 3 });
      let n = 0;
      for (let i = 0; i < 120 && n < 5; i++) {
        s.step();
        const c = clips(s.log);
        if (c.length > n) {
          const f = s.foes.find(x => x.id === c[n].dst)!;
          seenSide.add(Math.sign(s.hero.pos.c - f.pos.c));
          n = c.length;
        }
      }
      const targets = hits(s.log).map(x => x.dst);
      if (new Set(targets).size < targets.length) repeated = true;
      for (const c of clips(s.log)) seenClip.add(c.clip);
    }
    expect(repeated).toBeTrue();
    expect(seenSide.has(1)).toBeTrue();
    expect(seenSide.has(-1)).toBeTrue();
    expect([...seenClip].sort()).toEqual(['omni1', 'omni2', 'omni3', 'omni5', 'omniFinal']);
  });

  it('a single boss (multi-cell body): 5 strikes, never landing inside its footprint', () => {
    const e = createBattle({ allies: [spec('aren')], seed: 17, stage: ascensionDuel(1, 'jadecrest_guardian') });
    const log: Ev[] = [];
    const step = () => { e.step(DT); for (const ev of e.drainEvents()) log.push({ ...ev, t: e.time }); };
    for (let i = 0; i < 60 && !e.units.some(u => u.side === 'enemy' && u.alive); i++) step();
    const hero = e.units.find(u => u.heroId === 'aren')!;
    const boss = e.units.find(u => u.side === 'enemy')!;
    for (let i = 0; i < 400 && !(hero.alive && (e as any).flow.phase === 'COMBAT'); i++) step();
    hero.hp = hero.maxHp = 9e9;
    hero.mana = hero.maxMana;
    log.length = 0;
    expect(e.requestUlt(hero.id)).toBeTrue();
    for (let i = 0; i < 160; i++) {
      step();
      expect(hero.pos.c >= 0 && hero.pos.c < 16).toBeTrue();
    }
    const h = hits(log);
    expect(h.length).toBe(5);
    expect(h.every(x => x.dst === boss.id)).toBeTrue();
  });

  it('a target that dies before the blade lands is replaced by another enemy (no hit on the dead)', () => {
    const s = omnislash({ foes: 3 });
    let killed = false;
    for (let i = 0; i < 140; i++) {
      s.step();
      const c = clips(s.log);
      if (!killed && c.length === 2) {
        const f = s.foes.find(x => x.id === c[1].dst)!;
        (s.e as any).applyDamage(f, 9999999, false);
        expect(f.alive).toBeFalse();
        killed = true;
        const dead = f.id;
        s.run(0.6);
        const h = hits(s.log);
        expect(h[1].dst).not.toBe(dead);
        break;
      }
    }
    expect(killed).toBeTrue();
  });

  it('every enemy dead before the fifth strike: the chain stops early and Aren returns home', () => {
    const s = omnislash({ foes: 2, foeHp: 1 });
    s.run(6);
    expect(hits(s.log).length).toBeLessThan(5);
    expect(s.foes.every(f => !f.alive)).toBeTrue();
    expect(s.hero.skillAction).toBeUndefined();
  });

  it('occupied / off-board cells: never lands on another unit or outside the board', () => {
    // foe on the right edge with a second foe in front of it → the only free cell is around them
    const s = omnislash({ cells: [{ r: 1, c: 15 }, { r: 1, c: 14 }, { r: 0, c: 15 }] });
    for (let i = 0; i < 140; i++) {
      s.step();
      const p = s.hero.pos;
      expect(p.c).toBeGreaterThanOrEqual(0);
      expect(p.c).toBeLessThan(16);
      expect(s.foes.some(f => f.alive && f.pos.c === p.c && f.pos.r === p.r)).toBeFalse();
    }
    expect(hits(s.log).length).toBe(5);
  });

  it('AI is held for the chain (no basic attacks / skills), then resumes', () => {
    const s = omnislash({ foes: 2 });
    s.hero.atkCd = 0;
    s.hero.cd1 = s.hero.cd2 = 0;
    const total = animTiming('hero-aren.png', 'ult').total;
    s.run(total + 1.5);
    const during = s.log.filter(x => (x.type === 'attack' || (x.type === 'cast' && x.kind !== 'ult')) && x.src === s.hero.id);
    expect(during.length).toBe(0);
    s.run(6);
    expect(s.log.some(x => (x.type === 'attack' || x.type === 'cast') && x.src === s.hero.id && x.t > s.t0 + 4)).toBeTrue();
  });

  it('exclusive Ultimate hold: one chain, released after the return', () => {
    const s = omnislash({ foes: 1, exclusive: true });
    s.step();
    expect(s.e.ultimateActor).toBe(s.hero.id);
    s.run(8);
    expect(hits(s.log).length).toBe(5);
    expect(s.e.ultimateActor).toBeNull();
  });

  it('nothing carries into the next wave: pending strikes are dropped on quiesce', () => {
    const s = omnislash({ foes: 2 });
    s.run(1.5);
    (s.e as any).quiesce('advance');
    const before = hits(s.log).length;
    s.run(4);
    expect(hits(s.log).length).toBe(before);
    expect(s.hero.skillAction).toBeUndefined();
  });

  it('no duplicate damage: exactly one damage event per strike', () => {
    for (const seed of [3, 11, 19]) {
      const s = omnislash({ seed, foes: 3 });
      s.run(7);
      const ids = new Set(s.foes.map(f => f.id));
      const dmg = s.log.filter(x => x.type === 'damage' && ids.has(x.dst));
      expect(dmg.length).toBe(5);
    }
  });
});

