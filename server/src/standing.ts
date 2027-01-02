import type { Db } from './db.ts';
import type { Ranked, RankedGuild, Ranking } from './wire.ts';
import { HERO_ART } from '../../src/app/core/data/hero-art';
import { HERO_BY_ID } from '../../src/app/core/data/heroes';
import type { GameState } from '../../src/app/core/models/game-state';
import { heroStats, power } from '../../src/app/core/rules/stats';

/** What others may see of a player: the name of the island, never the one the admin wrote down. Kept beside the save, because a save is large and a list needs many. */
export interface Standing { name: string; look: string; cleared: number; nightmare: number; power: number }

export function standingOf(s: GameState): Standing {
  const team = s.team.map(t => s.heroes.find(h => h.uid === t.uid)).filter(h => !!h && !!HERO_BY_ID[h.templateId]), chosen = s.profile?.portrait;
  const portrait = chosen && HERO_ART[chosen] ? chosen : team[0]?.templateId ?? s.heroes[0]?.templateId ?? '';
  return { name: s.island?.name ?? '', look: portrait + '/' + (s.profile?.frame ?? 'default'), cleared: s.cleared, nightmare: s.nightmareCleared ?? 0, power: team.reduce((sum, h) => sum + power(heroStats(HERO_BY_ID[h!.templateId], h!)), 0) };
}

/** `climbed_at` stays as long as the tower does: of two on the same floor the first one stands higher */
export async function stand(db: Db, player: string, s: Standing, was: Standing | null, now: number): Promise<void> {
  if (was && JSON.stringify(was) === JSON.stringify(s)) return;
  await db.run(`INSERT INTO standings (player_id, name, look, cleared, nightmare, power, climbed_at) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (player_id) DO UPDATE SET
    climbed_at = CASE WHEN cleared = excluded.cleared AND nightmare = excluded.nightmare THEN climbed_at ELSE excluded.climbed_at END,
    name = excluded.name, look = excluded.look, cleared = excluded.cleared, nightmare = excluded.nightmare, power = excluded.power`,
  player, s.name, s.look, s.cleared, s.nightmare, s.power, now);
}

const TOP = 50;
/** who stands before whom in the arena, also for the place its own page names */
export const ARENA_ORDER = 'a.points DESC, a.wins DESC, t.climbed_at';
type Row = Omit<Ranked, 'me'> & { id: string };
type GuildRow = Omit<RankedGuild, 'me'>;

/** the best of each list, and the one who asks wherever they stand */
export async function ranking(db: Db, player: string): Promise<Ranking> {
  const people = (order: string, who: string) => db.all<Row>(`SELECT * FROM (SELECT t.player_id AS id, t.name, t.look, t.cleared, t.nightmare, t.power, COALESCE(a.points, 0) AS points, COALESCE(g.name, '') AS guild, ROW_NUMBER() OVER (ORDER BY ${order}, t.player_id) AS place
    FROM standings t JOIN players p ON p.id = t.player_id LEFT JOIN guild_members m ON m.player_id = t.player_id LEFT JOIN guilds g ON g.id = m.guild_id LEFT JOIN arena a ON a.player_id = t.player_id
    WHERE p.disabled = 0 AND t.name <> '' AND ${who}) WHERE place <= ${TOP} OR id = ? ORDER BY place`, player);
  const mine = (r: Row): Ranked => ({ place: r.place, me: r.id === player, name: r.name, look: r.look, guild: r.guild, cleared: r.cleared, nightmare: r.nightmare, power: r.power, points: r.points });
  const [tower, arena, strong, guilds] = await Promise.all([
    people('t.cleared + t.nightmare DESC, t.nightmare DESC, t.climbed_at', 't.cleared > 0'),
    people(ARENA_ORDER, 'a.fought > 0'),
    people('t.power DESC, t.climbed_at', 't.power > 0'),
    db.all<GuildRow & { mine: number }>(`SELECT * FROM (SELECT g.id, g.name, g.crest, g.exp, COUNT(*) AS members, COALESCE(SUM(t.power), 0) AS power,
      COALESCE(MAX(CASE WHEN m.role = 'LEADER' THEN t.name END), '') AS leader, MAX(m.player_id = ?) AS mine, ROW_NUMBER() OVER (ORDER BY g.exp DESC, COALESCE(SUM(t.power), 0) DESC, g.created_at, g.id) AS place
      FROM guilds g JOIN guild_members m ON m.guild_id = g.id LEFT JOIN standings t ON t.player_id = m.player_id GROUP BY g.id) WHERE place <= ${TOP} OR mine ORDER BY place`, player),
  ]);
  return { tower: tower.map(mine), arena: arena.map(mine), power: strong.map(mine), guilds: guilds.map(({ mine: m, ...g }) => ({ ...g, me: !!m })) };
}
