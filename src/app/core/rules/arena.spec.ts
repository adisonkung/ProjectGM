import { ARENA_GUARD_NAMES, ARENA_TIERS } from '../data/arena';
import { HERO_BY_ID } from '../data/heroes';
import { arenaTeam } from '../actions/team';
import type { GameState } from '../models/game-state';
import { newGameState } from '../data/starter';
import { defenceOf, guardId, guardOf, nextTier, readGuard, signed, stakes, teamPower, tierOf } from './arena';
import { teamToUnits } from './team';

const at = { now: 1_000_000, luck: () => .5 };
const withHeroes = (): GameState => { const s = newGameState(); return { ...s, team: s.heroes.slice(0, 5).map((h, i) => ({ uid: h.uid, r: i % 2 ? 3 : 0, c: i % 3 })).filter((t, i, all) => all.findIndex(o => o.r === t.r && o.c === t.c) === i) }; };

describe('arena rules', () => {
  it('a tier begins at its points, and the next one is named until the last', () => {
    for (const [i, t] of ARENA_TIERS.entries()) {
      expect(tierOf(t.from)).toBe(t);
      if (i) expect(tierOf(t.from - 1)).toBe(ARENA_TIERS[i - 1]);
      expect(nextTier(t.from)).toBe(ARENA_TIERS[i + 1] ?? null);
    }
    expect(ARENA_TIERS.every((t, i) => !i || t.reward.every((r, k) => r.count > ARENA_TIERS[i - 1].reward[k].count))).withContext('every tier pays more than the one below').toBeTrue();
  });

  it('a stronger opponent is worth more and costs less, and who was attacked moves half as far', () => {
    const even = stakes(1000, 1000), up = stakes(1000, 1300), down = stakes(1300, 1000);
    expect(even).toEqual({ gain: 18, loss: 12, foeGain: 6, foeLoss: 9 });
    expect(up.gain).toBeGreaterThan(even.gain); expect(up.loss).toBeLessThan(even.loss);
    expect(down.gain).toBeLessThan(even.gain); expect(down.loss).toBeGreaterThan(even.loss);
    expect(stakes(3000, 0).gain).withContext('never nothing').toBeGreaterThan(0);
    expect([signed(18), signed(-9), signed(0)]).toEqual(['+18', '−9', '0']);
  });

  it('the team of now defends, unless another one was chosen; who is gone is left out', () => {
    const s = withHeroes(), plain = (g: GameState) => defenceOf(g).map(u => u.heroId);
    expect(defenceOf(s).every(u => u.heroUid === undefined)).withContext('no number of the save goes to others').toBeTrue();
    expect(plain(s)).toEqual(teamToUnits(s.team, s.heroes).map(u => u.heroId));
    const other = [{ uid: s.heroes[1].uid, r: 2, c: 1 }], chosen = arenaTeam.run(s, { team: other }, at)[0];
    expect(defenceOf(chosen).map(u => [u.heroId, u.pos.r, u.pos.c])).toEqual([[s.heroes[1].templateId, 2, 1]]);
    expect(plain({ ...chosen, heroes: chosen.heroes.filter(h => h.uid !== other[0].uid), team: s.team.filter(t => t.uid !== other[0].uid) }).length).withContext('chosen team gone: the one of now again').toBe(s.team.length - 1);
    expect(arenaTeam.run(chosen, { team: [] }, at)[0].arenaTeam?.length ?? 0).toBe(0);
  });

  it('a keeper of the arena is always the same one, and stronger with more points', () => {
    const a = guardOf(42, 1000), b = readGuard(guardId(42, 1000))!;
    expect(b).toEqual(a);
    expect(ARENA_GUARD_NAMES).toContain(a.name);
    expect(a.team.length).toBe(5);
    expect(new Set(a.team.map(u => u.heroId)).size).toBe(5);
    expect(a.team.map(u => u.cls)).toContain('tank'); expect(a.team.map(u => u.cls)).toContain('healer');
    expect(a.team.every(u => !!HERO_BY_ID[u.heroId!])).toBeTrue();
    const powers = [800, 1000, 1200, 1400, 1700].map(p => teamPower(guardOf(42, p).team));
    expect([...powers].sort((x, y) => x - y)).toEqual(powers);
    expect(readGuard('guard-1-2-3')).toBeNull(); expect(readGuard('somebody')).toBeNull();
  });
});
