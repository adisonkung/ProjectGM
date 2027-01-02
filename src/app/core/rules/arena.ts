import { ARENA_GUARD_NAMES, ARENA_GUARDS, ARENA_TIERS } from '../data/arena';
import { HEROES } from '../data/heroes';
import { POWER_PROFILES } from '../data/progression';
import type { ArenaHero, ArenaTier } from '../models/arena';
import type { GameState } from '../models/game-state';
import type { UnitSpec } from '../models/unit';
import { applyProfile } from './progression';
import { power } from './stats';
import { autoPlace, presetToTeam, teamToUnits } from './team';

/** The rules of the arena for both sides: the server counts by them, the page shows what a fight is worth. */

export const tierOf = (points: number): ArenaTier => [...ARENA_TIERS].reverse().find(t => points >= t.from)!;
export const nextTier = (points: number): ArenaTier | null => ARENA_TIERS.find(t => t.from > points) ?? null;

/**
 * What a fight is worth to both. Beating a stronger one brings more, losing to them costs less, and the week lifts everybody a little:
 * who attacks wins more than they lose. The one who was attacked did not play, so for them it moves half as far.
 */
export function stakes(mine: number, theirs: number): { gain: number; loss: number; foeGain: number; foeLoss: number } {
  const hope = 1 / (1 + 10 ** ((theirs - mine) / 400));
  const gain = Math.max(6, Math.round(36 * (1 - hope))), loss = Math.max(4, Math.round(24 * hope));
  return { gain, loss, foeGain: Math.round(loss / 2), foeLoss: Math.round(gain / 2) };
}

/** "+12", "−9" */
export const signed = (points: number): string => (points > 0 ? '+' : points < 0 ? '−' : '') + Math.abs(points);

/** who stands in the arena while the player is away: the line-up chosen for it, or else the team of now */
export function defenceOf(s: Pick<GameState, 'heroes' | 'team' | 'arenaTeam'>): UnitSpec[] {
  const chosen = s.arenaTeam?.length ? presetToTeam({ name: '', team: s.arenaTeam }, s.heroes) : [];
  const relics = new Set<string>();
  return teamToUnits(chosen.length ? chosen : s.team, s.heroes).map(({ heroUid: _, ...u }) => {
    // one artifact of a kind in a team, as in every other line-up
    const kind = u.mods?.artifact?.kind;
    if (!kind || !relics.has(kind)) { if (kind) relics.add(kind); return u; }
    const { artifact: __, ...mods } = u.mods!;
    return { ...u, mods: mods as UnitSpec['mods'] };
  });
}
export const teamPower = (team: readonly UnitSpec[]): number => team.reduce((sum, u) => sum + power(u.stats), 0);
/** the front first, as they stand */
export const lineUp = (team: readonly UnitSpec[]): ArenaHero[] => [...team].sort((a, b) => a.pos.r - b.pos.r || a.pos.c - b.pos.c).map(u => ({ id: u.heroId ?? '', star: u.star ?? 1, level: u.level ?? 1 }));

/** Keepers of the arena fill the list while there are few players. The same seed is always the same keeper with the same team. */
export interface Guard { name: string; look: string; points: number; team: UnitSpec[] }
export function guardOf(seed: number, points: number): Guard {
  let s = (seed * 48271 + 11) % 2147483647 || 1;
  const next = (n: number): number => (s = (s * 16807) % 2147483647) % n;
  const pick = (from: string[], n: number): string[] => { const pool = [...from], out: string[] = []; while (out.length < n && pool.length) out.push(pool.splice(next(pool.length), 1)[0]); return out; };
  const of = (...cls: string[]): string[] => HEROES.filter(h => cls.includes(h.cls)).map(h => h.id);
  const ids = [...pick(of('tank'), 1), ...pick(of('fighter', 'assassin'), 2), ...pick(of('archer', 'mage'), 1), ...pick(of('healer'), 1)];
  const g = [...ARENA_GUARDS].reverse().find(x => points >= x.from)!, profile = POWER_PROFILES[g.profile];
  const heroes = ids.map((templateId, i) => applyProfile({ uid: i + 1, templateId, level: 1, potential: 'B' }, profile, g.level));
  return { name: ARENA_GUARD_NAMES[seed % ARENA_GUARD_NAMES.length], look: ids[1 + next(2)] + '/dark', points, team: defenceOf({ heroes, team: autoPlace(heroes) }) };
}
/** the ID of a keeper says everything about them */
export const guardId = (seed: number, points: number): string => `guard-${seed}-${points}`;
export function readGuard(id: string): Guard | null {
  const m = /^guard-(\d{1,6})-(\d{1,5})$/.exec(id);
  return m && guardOf(+m[1], +m[2]);
}
