import { ARENA_STAGE } from '../../core/data/arena';
import { HEROES } from '../../core/data/heroes';
import { POWER_PROFILES } from '../../core/data/progression';
import { UnitSpec } from '../../core/models/unit';
import { applyProfile } from '../../core/rules/progression';
import { autoPlace, teamToUnits } from '../../core/rules/team';
import { StageDef } from '../../core/models/stage';
import { createBattle, modeStatus } from '../battle-session';
import { BattleEngine } from './battle-engine';

const team = (ids: string[], profile = 'E'): UnitSpec[] => {
  const heroes = ids.map((templateId, i) => applyProfile({ uid: i + 1, templateId, level: 1, potential: 'B' as const }, POWER_PROFILES[profile], POWER_PROFILES[profile].level));
  return teamToUnits(autoPlace(heroes), heroes);
};
const A = ['yuezheng', 'bailong', 'moye', 'tangxun', 'linxue'], B = ['garrick', 'kael', 'raven', 'mirelle', 'lysa'];
const duel = ARENA_STAGE.special!.duel!;
const open = (a: UnitSpec[], b: UnitSpec[], o: { seed?: number; exclusive?: boolean; stage?: StageDef } = {}): BattleEngine =>
  createBattle({ allies: a, rivals: b, stage: o.stage ?? ARENA_STAGE, autoUlt: true, seed: o.seed ?? 1, exclusiveUltimates: o.exclusive });

describe('a hero team on the other side', () => {
  it('stands as in its own formation, mirrored, with everything its heroes have', () => {
    const e = open(team(A), team(A)), left = e.units.filter(u => u.side === 'ally'), right = e.units.filter(u => u.side === 'enemy');
    expect(right.length).toBe(5);
    for (const [i, u] of right.entries()) {
      expect(u.pos).toEqual({ r: left[i].pos.r, c: 15 - left[i].pos.c });
      expect([u.maxHp, u.atk, u.def, u.heroId, u.level, u.star]).toEqual([left[i].maxHp, left[i].atk, left[i].def, left[i].heroId, left[i].level, left[i].star]);
      expect(u.kit).toEqual(left[i].kit);
      expect(u.rival).toBeTrue();
      expect(u.heroUid).withContext('not one of the player').toBeUndefined();
    }
    const spec = team(A)[0];
    expect(left[0].maxHp).toBe(Math.round(spec.stats.hp * duel.hp));
    expect(left[0].mana).toBe((spec.mods?.startGauge ?? 0) + duel.gauge);
  });

  it('casts skills and ultimates of its own, and somebody wins', () => {
    const casts = { ally: new Set<string>(), enemy: new Set<string>() };
    for (let seed = 1; seed <= 4; seed++) {
      const e = open(team(A), team(B), { seed });
      while (!e.result && e.time < 200) { e.step(.05); for (const v of e.drainEvents()) if (v.type === 'cast') casts[e.units.find(u => u.id === v.src)!.side].add(v.kind); }
      expect(['win', 'lose']).toContain(e.result!);
      const fallen = e.units.filter(u => u.side === (e.result === 'win' ? 'enemy' : 'ally'));
      expect(fallen.some(u => u.alive)).toBeFalse();
    }
    for (const side of ['ally', 'enemy'] as const) for (const kind of ['skill', 'skill2', 'ult']) expect(casts[side].has(kind)).withContext(side + ' ' + kind).toBeTrue();
  });

  it('is no weaker and no stronger than the same team on the left', () => {
    let left = 0;
    for (let seed = 1; seed <= 24; seed++) if (open(team(A), team(A), { seed }).run(.05, 300) === 'win') left++;
    expect(left).toBeGreaterThan(4);
    expect(left).toBeLessThan(20);
  });

  it('keeps its shooters behind, on its own side of the field', () => {
    const e = open(team(A), team(B), { seed: 3 });
    for (let i = 0; i < 120 && !e.result; i++) e.step(.05);
    const melee = e.units.filter(u => u.rival && u.alive && u.range < 3), ranged = e.units.filter(u => u.rival && u.alive && u.range >= 3);
    expect(ranged.length).toBeGreaterThan(0);
    for (const u of ranged) expect(u.pos.c).toBeGreaterThanOrEqual(Math.min(...melee.map(m => m.pos.c)));
  });

  it('brings a fallen one back once, and not on the account of the player', () => {
    const e = open(team(A), team(['garrick', 'kael', 'raven', 'mirelle', 'linxue'])), rivals = e.units.filter(u => u.rival), dead = rivals[1];
    const kill = (u: typeof dead) => (e as unknown as { applyDamage(u: unknown, n: number, crit: boolean): void }).applyDamage(u, 1e6, false);
    e.step(.05); kill(dead); e.step(.05);
    expect(dead.life).toBe('DEAD_VISIBLE');
    expect(e.reviveHero({ unitId: dead.id, sourceId: 'test', countsTowardLimit: true }).ok).toBeTrue();
    expect(e.reviveHero({ unitId: rivals[0].id, sourceId: 'test', countsTowardLimit: true }).ok).toBeFalse();
    for (let i = 0; i < 20; i++) e.step(.05);
    expect(dead.alive).toBeTrue();
    const mine = e.units.find(u => u.side === 'ally')!;
    kill(mine); e.step(.05);
    expect(e.reviveHero({ unitId: mine.id, sourceId: 'test', countsTowardLimit: true }).ok).toBeTrue();
  });

  it('has the field to itself while one of its ultimates plays, as the player has', () => {
    const e = open(team(A), team(B), { exclusive: true });
    let rival = false;
    while (!e.result && e.time < 200 && !rival) { e.step(.05); const a = e.ultimateActor; if (a != null && e.units.find(u => u.id === a)!.rival) rival = true; }
    expect(rival).toBeTrue();
    const before = e.fightTime;
    e.step(.05);
    expect(e.fightTime).toBe(before);
  });

  it('gets hotter for both sides when it lasts', () => {
    const e = open(team(A), team(A), { stage: { ...ARENA_STAGE, special: { ...ARENA_STAGE.special!, duel: { ...duel, hp: 400 } } } });
    expect(modeStatus(e)!.line).toContain('45');
    while (e.fightTime < duel.fever.at + duel.fever.every + .1) e.step(.05);
    expect(e.flow.fever).toBe(2);
    for (const u of e.units.filter(u => u.alive)) expect(u.buffs.find(b => b.def.id === 'arena_fever')?.stacks).toBe(2);
    expect(modeStatus(e)!.line).toContain('×2');
  });
});
