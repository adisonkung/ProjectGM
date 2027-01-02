/**
 * Team against team, both on AUTO: how long it takes, how often nobody wins, and whether the left side has an edge.
 * npm run arena-sim -- [pairs=60] [--time=120] [--profiles=A,C,E,G]
 */
import { BattleEngine } from '../../src/app/battle/engine/battle-engine';
import { HERO_BY_ID, HEROES } from '../../src/app/core/data/heroes';
import { POWER_PROFILES } from '../../src/app/core/data/progression';
import { newGameState } from '../../src/app/core/data/starter';
import { ARENA_STAGE } from '../../src/app/core/data/arena';
import { UnitSpec } from '../../src/app/core/models/unit';
import { applyProfile } from '../../src/app/core/rules/progression';
import { autoPlace, teamToUnits } from '../../src/app/core/rules/team';

declare const process: { argv: string[] };
const args = process.argv.slice(2), opt = (k: string) => args.find(a => a.startsWith(`--${k}=`))?.slice(k.length + 3);
const pairs = Number(args.find(a => !a.startsWith('--')) ?? 60), limit = Number(opt('time') ?? ARENA_STAGE.timeLimit);
let s = 7;
const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
const base = newGameState().heroes[0];
const isHealer = (id: string) => HERO_BY_ID[id].cls === 'healer', isTank = (id: string) => HERO_BY_ID[id].cls === 'tank';
function ids(): string[] {
  const pick = (from: string[], n: number) => { const pool = [...from], out: string[] = []; while (out.length < n && pool.length) out.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]); return out; };
  const all = HEROES.map(h => h.id), t = pick(all.filter(isTank), 1), h = pick(all.filter(isHealer), 1);
  return [...t, ...pick(all.filter(x => !isTank(x) && !isHealer(x)), 3), ...h];
}
const team = (list: string[], profile: string): UnitSpec[] => {
  const p = POWER_PROFILES[profile as keyof typeof POWER_PROFILES], heroes = list.map((templateId, i) => applyProfile({ ...base, uid: i + 1, templateId }, p, p.level));
  return teamToUnits(autoPlace(heroes), heroes);
};
const hp = Number(opt('hp') ?? 1), gauge = Number(opt('gauge') ?? 0);
const tough = (l: UnitSpec[]): UnitSpec[] => l.map(u => ({ ...u, stats: { ...u.stats, hp: Math.round(u.stats.hp * hp) } }));
let ults = 0, fights = 0;
const fight = (a0: UnitSpec[], b0: UnitSpec[], seed: number) => {
  const a = tough(a0), b = tough(b0);
  const e = new BattleEngine({ allies: a, rivals: b, stage: { ...ARENA_STAGE, timeLimit: limit }, enemyTemplates: {}, autoUlt: true, seed });
  for (const u of e.units) u.mana = Math.min(u.maxMana, u.mana + gauge);
  e.run(.05, 400);
  fights++;  for (const v of e.drainEvents()) if (v.type === 'cast' && v.kind === 'ult') ults++;
  return { r: e.result ?? 'timeout', t: e.fightTime, left: e.units.filter(u => u.side === 'ally' && u.alive).length, right: e.units.filter(u => u.side === 'enemy' && u.alive).length };
};
for (const profile of (opt('profiles') ?? 'A,C,E,G').split(',')) {
  const same = [0, 0, 0], swap = { both: 0, left: 0, right: 0, open: 0 }, times: number[] = [];
  for (let i = 0; i < pairs; i++) {
    const A = team(ids(), profile), B = team(ids(), profile);
    const m = fight(A, A, i + 1); same[m.r === 'win' ? 0 : m.r === 'lose' ? 1 : 2]++; times.push(m.t);
    const x = fight(A, B, i + 1), y = fight(B, A, i + 1); times.push(x.t, y.t);
    if (x.r === 'timeout' || y.r === 'timeout') swap.open++;
    else if ((x.r === 'win') !== (y.r === 'win')) swap.both++;     // the same team wins from either side
    else if (x.r === 'win') swap.left++; else swap.right++;
  }
  times.sort((a, b) => a - b);
  const q = (f: number) => times[Math.floor(f * (times.length - 1))].toFixed(0);
  console.log(`${profile}: mirror left ${same[0]} right ${same[1]} nobody ${same[2]} | swapped sides: same team wins ${swap.both}, always left ${swap.left}, always right ${swap.right}, nobody ${swap.open} | seconds 10% ${q(.1)} half ${q(.5)} 90% ${q(.9)} most ${q(1)} | ultimates a fight ${(ults / fights).toFixed(1)}`);
  ults = fights = 0;
}
