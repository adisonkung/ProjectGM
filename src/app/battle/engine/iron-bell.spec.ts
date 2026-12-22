import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_KITS, kitOf } from '../../core/data/hero-skills';
import { HERO_ART } from '../../core/data/hero-art';
import { animEvents, animTiming, FX, fxFor, SHEETS } from '../../core/data/sprites';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { OwnedHero } from '../../core/models/hero';
import { EnemyPlacement, StageDef } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { combatModifiers, skillRanksOf } from '../../core/rules/progression';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine, BattleEvent } from './battle-engine';
import { applyBuff, hasStatus } from './buffs';

/** Garrick Stoneward — The Iron Bell (remodel #6): counter stance · hammer slam · team damage interception */
describe('Garrick (3★ Tank, base sheet + kit)', () => {
  it('painted 35 × 8 atlas 260 × 170: idle 27 · walk 32 · hurt 15 · die 23 · forward swing 22 (damage 0.34 s) · on the starter bench', () => {
    const sh = SHEETS['hero-garrick.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH]).toEqual([35, 8, 260, 170]);
    const a = sh.anims;
    expect((['idle', 'walk', 'hurt', 'attack', 'die'] as const).map(k => [a[k]!.row, a[k]!.frames])).toEqual([[0, 27], [1, 32], [2, 15], [4, 22], [3, 23]]);
    expect(a.attack!.events!.DAMAGE).toBe(8);
    expect(Math.abs(animTiming('hero-garrick.png', 'attack').hit - 0.34)).toBeLessThan(0.01);
    expect(a.skill!.row).toBe(5);
    expect(HERO_BY_ID['garrick']).toEqual(jasmine.objectContaining({ name: 'การ์ริก', cls: 'tank', star: 3, sprite: 'hero-garrick.png' }));
    expect(HERO_ART['garrick']).toEqual(jasmine.objectContaining({
      portrait: 'portraits/garrick.webp', s1: 'skills/garrick-s1.webp', s2: 'skills/garrick-s2.webp', ult: 'skills/garrick-ult.webp',
      banner: 'banners/garrick.webp',
    }));
  });

  it('S1 Brace for Impact syncs its crest to the cast and its aura to Brace Counter', () => {
    const ev = animEvents('hero-garrick.png', 'skill');
    const at = (k: string) => ev.find(e => e.event === k)!.t;
    expect(SHEETS['hero-garrick.png'].anims.skill!.steps!.reduce((x, y) => x + y, 0)).toBe(1100);
    expect(Math.abs(at('STRIKE_START') - 18 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('DAMAGE') - 30 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('VFX_SPAWN') - 20 / 60)).toBeLessThan(0.01);
    // the lion shields fall behind him and hit the ground (0.167 s in) as the skill takes effect
    expect(fxFor('hero-garrick.png', 'skill', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['gr7-s1-wall-back', 'gr7-s1-wall-front']);
    expect(FX['gr7-s1-wall-back'].layer).toBe('under');
    expect(at('VFX_SPAWN') + 0.167).toBeCloseTo(at('DAMAGE'), 2);
    expect(fxFor('hero-garrick.png', 'skill', { on: 'impact', hit: 0 })).toEqual([]);
    expect(SHEETS['hero-garrick.png'].statusFx?.['brace_counter'].loop).toBe('gr7-s1-guard-front');
    expect(FX['gr7-s1-guard-front'].pair).toBe('gr7-s1-guard-back');
  });

  it('S2 Hammerfall sync sheet: 1.02 s painted clip, release F24, damage + break + knockback + impact F31, recovery F37', () => {
    const ev = animEvents('hero-garrick.png', 'skill2');
    const at = (k: string) => ev.find(e => e.event === k)!.t;
    const a = SHEETS['hero-garrick.png'].anims.skill2!;
    expect(a.row).toBe(6);
    expect(a.steps!.reduce((x, y) => x + y, 0)).toBe(1017);
    expect(Math.abs(at('ANTICIPATION_PEAK') - 10 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('STRIKE_START') - 24 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('DAMAGE') - 31 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('RECOVERY_START') - 37 / 60)).toBeLessThan(0.01);
    // the great hammer falls with his own and lands on the damage frame; one break covers the three lanes in front
    expect(fxFor('hero-garrick.png', 'skill2', { on: 'event', event: 'ANTICIPATION_PEAK' })).toEqual(['gr4-s2-hammer']);
    expect(at('ANTICIPATION_PEAK') + FX['gr4-s2-hammer'].frames * FX['gr4-s2-hammer'].frameMs / 1000).toBeCloseTo(at('DAMAGE'), 2);
    expect(fxFor('hero-garrick.png', 'skill2', { on: 'impact', hit: 0 })).toEqual(['gr4-s2-quake']);
    expect(FX['gr4-s2-quake']).toEqual(jasmine.objectContaining({ at: 'self', onLane: true }));
  });

  it('Ult Hold the Gate sync sheet: 1.60 s clip, cast start F18, activation F48, recovery F78 · aura covers the 6 s buff', () => {
    const ev = animEvents('hero-garrick.png', 'ult');
    const at = (k: string) => ev.find(e => e.event === k)!.t;
    const a = SHEETS['hero-garrick.png'].anims.ult!;
    expect([a.row, a.frames]).toEqual([7, 20]);
    expect(a.steps!.reduce((x, y) => x + y, 0)).toBe(1600);
    expect(Math.abs(at('VFX_SPAWN') - 18 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('CHARGE_PEAK') - 36 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('DAMAGE') - 48 / 60)).toBeLessThan(0.01);
    expect(Math.abs(at('RECOVERY_START') - 78 / 60)).toBeLessThan(0.01);
    // the city rises from the charge; its portcullis is down (0.50 s in) as the skill takes effect
    expect(fxFor('hero-garrick.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['gr7-ult-gate-back', 'gr7-ult-gate-front']);
    expect(at('CHARGE_START') + 0.5).toBeCloseTo(at('DAMAGE'), 2);
    const statusFx = SHEETS['hero-garrick.png'].statusFx!;
    expect(statusFx['gate_stance'].loop).toBe('gr-ult-aura');
    expect(statusFx['gate_ward'].loop).toBe('gr-ult-ward');
    expect(FX['gr-ult-aura'].fitCells).toBe(1.5);
    expect(FX['gr-ult-ward'].fitCells).toBe(1.1);
    expect(FX['gr-ult-aura'].layer).toBe('under');
    expect(FX['gr-ult-ward'].layer).toBe('over');
    for (const key of ['gr-ult-aura', 'gr-ult-ward']) {
      expect(FX[key].attach).toBeTrue();
      expect(FX[key].frames * FX[key].frameMs).toBe(1440);
    }
    expect(FX['gr7-ult-gate-back'].layer).toBe('under');
    for (const key of ['gr7-ult-gate-back', 'gr7-ult-gate-front']) expect(FX[key].attach).toBeFalse();
  });

  it('Brace for Impact / Hammerfall / Hold the Gate keep the Tank class ids + cooldowns', () => {
    const k = kitOf('garrick', 'tank');
    const c = CLASS_KITS.tank;
    expect([k.skill.label, k.skill2.label, k.ult.label]).toEqual(['Brace for Impact', 'Hammerfall', 'Hold the Gate']);
    expect([k.skill.id, k.skill2.id, k.ult.id]).toEqual([c.skill.id, c.skill2.id, c.ult.id]);
    expect([k.skill.cooldown, k.skill2.cooldown]).toEqual([c.skill.cooldown, c.skill2.cooldown]);
    expect(k.skill.effects.some(e => e.type === 'DAMAGE')).toBeFalse();
    expect(k.skill2.movement).toBeUndefined();
    expect(k.skill2.effects[0]).toEqual(jasmine.objectContaining({ type: 'DAMAGE', area: 'FRONT_T3', breakPower: 70 }));
    expect(k.ult.effects.some(e => e.type === 'SHIELD' || e.type === 'HEAL')).toBeFalse();
  });

  // ---------------------------------------------------------------- engine
  const owned = (templateId: string): OwnedHero => ({ uid: 1, templateId, level: 10, potential: 'B', breakthroughTier: 0 });
  const spec = (id: string, r: number, c: number): UnitSpec => {
    const t = HERO_BY_ID[id];
    const h = owned(id);
    return {
      name: t.name, cls: t.cls, heroId: id, heroUid: 1000 + r * 10 + c, sprite: t.sprite,
      stats: { ...heroStats(t, h), hp: 5000 }, mods: combatModifiers(h), skillRanks: skillRanksOf(h), pos: { r, c },
    };
  };
  function battle(enemies: EnemyPlacement[] = [{ enemy: 'forest_slime', r: 0, c: 1 }]) {
    const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
    const e = new BattleEngine({ allies: [spec('garrick', 0, 1), spec('linxue', 3, 1)], stage, enemyTemplates: ENEMIES, seed: 3 });
    const log: BattleEvent[] = [];
    e.step(0.05);
    log.push(...e.drainEvents());
    const hero = (id: string) => e.units.find(u => u.heroId === id)!;
    const foes = () => e.units.filter(u => u.side !== 'ally' && u.alive);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const dmg = (dst: unknown, n: number, src?: unknown) => (e as any).applyDamage(dst, n, false, false, src);
    return { e, log, hero, foes, dmg };
  }

  it('Brace for Impact: guard DR on himself, and the first foe that hits him is staggered — once per stance', () => {
    const b = battle();
    const g = b.hero('garrick');
    const [f] = b.foes();
    b.e.skills.applyEffects(g, kitOf('garrick', 'tank').skill, 'skill', f, f.pos);
    expect(hasStatus(g, 'taunt_guard')).toBeTrue();
    expect(hasStatus(g, 'brace_counter')).toBeTrue();
    b.dmg(g, 50, f);
    expect(hasStatus(f, 'stagger')).toBeTrue();
    expect(b.e.drainEvents().some(ev => ev.type === 'counter' && ev.dst === f.id)).toBeTrue();
    f.buffs = f.buffs.filter(x => x.def.id !== 'stagger');
    b.dmg(g, 50, f);
    expect(hasStatus(f, 'stagger')).toBeFalse();
    // a fresh cast re-arms the counter
    b.e.skills.applyEffects(g, kitOf('garrick', 'tank').skill, 'skill', f, f.pos);
    b.dmg(g, 50, f);
    expect(hasStatus(f, 'stagger')).toBeTrue();
  });

  it('Hammerfall: the cell in front takes the full hit, the lanes above / below a light splash; small knockback', () => {
    const b = battle([{ enemy: 'forest_slime', r: 0, c: 1 }, { enemy: 'forest_slime', r: 0, c: 0 }, { enemy: 'forest_slime', r: 0, c: 2 }]);
    const g = b.hero('garrick');
    const foes = b.foes();
    // stand them right in front of him: main on his lane, splash one lane up / down
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const grid = (b.e as any).grid;
    const front = { r: g.pos.r, c: g.pos.c + 1 };
    const place = (u: typeof g, cell: { r: number; c: number }) => { grid.move(u.id, u.pos, cell); u.pos = cell; };
    place(foes[0], front);
    place(foes[1], { r: front.r - 1 < 0 ? front.r + 2 : front.r - 1, c: front.c });
    place(foes[2], { r: front.r + 1 > 2 ? front.r - 2 : front.r + 1, c: front.c });
    const lanes = [front.r - 1, front.r + 1].filter(r => r >= 0 && r <= 2);
    const side = foes.slice(1).filter(u => lanes.includes(u.pos.r));
    const hp = foes.map(u => u.hp);
    b.e.skills.applyEffects(g, kitOf('garrick', 'tank').skill2, 'skill2', foes[0], foes[0].pos);
    const lost = foes.map((u, i) => hp[i] - u.hp);
    expect(lost[0]).toBeGreaterThan(0);
    for (const u of side) expect(hp[foes.indexOf(u)] - u.hp).toBeLessThan(lost[0]);
    for (const u of side) expect(hp[foes.indexOf(u)] - u.hp).toBeGreaterThan(0);
    expect(foes[0].pos.c).toBe(front.c + 1);
  });

  it('Hold the Gate: taunt + team damage cut; part of an ally\'s damage is taken by Garrick; he cannot be stunned', () => {
    const b = battle();
    const [g, lx] = ['garrick', 'linxue'].map(b.hero);
    const [f] = b.foes();
    b.e.skills.applyEffects(g, kitOf('garrick', 'tank').ult, 'ult', g, g.pos);
    expect(hasStatus(lx, 'gate_ward')).toBeTrue();
    expect(hasStatus(g, 'gate_stance')).toBeTrue();
    const [gh, lh] = [g.hp, lx.hp];
    b.dmg(lx, 100, f);
    expect(lh - lx.hp).toBe(75);
    expect(gh - g.hp).toBe(25);
    applyBuff(g, STATUS_EFFECTS['stun'], f.id, {});
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (b.e as any).applyStatus(g, 'stun', f);
    expect(g.buffs.filter(x => x.def.id === 'stun').length).toBeLessThanOrEqual(1);
    g.buffs = g.buffs.filter(x => x.def.id !== 'stun');
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (b.e as any).applyStatus(g, 'stun', f);
    expect(hasStatus(g, 'stun')).toBeFalse();
  });
});
