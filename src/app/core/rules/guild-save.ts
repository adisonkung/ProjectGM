import { GuildJoinRule, PlayerGuild } from '../models/guild';

/** Save repair for the guild record — kept apart from core/rules/guild.ts so the initial bundle (SaveService) stays small. */
const RULES: readonly GuildJoinRule[] = ['OPEN', 'APPROVAL', 'CLOSED'];
/** number of crest colours (GUILD_CRESTS in core/data/guild.ts) */
export const GUILD_CREST_COUNT = 5;

/** drop a broken guild record, clamp the rest */
export function normalizeGuild(raw: unknown): PlayerGuild | undefined {
  const g = raw as Partial<PlayerGuild> | undefined;
  if (!g || typeof g !== 'object' || typeof g.id !== 'string' || typeof g.name !== 'string' || !g.name) return undefined;
  const crest = Math.floor(Number(g.crest));
  return {
    id: g.id, name: g.name, crest: crest >= 0 && crest < GUILD_CREST_COUNT ? crest : 0, rule: RULES.includes(g.rule as GuildJoinRule) ? g.rule! : 'OPEN',
    minFloor: Number.isFinite(g.minFloor) ? Math.max(0, g.minFloor!) : 0,
    role: g.role === 'LEADER' || g.role === 'OFFICER' ? g.role : 'MEMBER',
    joinedAt: Number.isFinite(g.joinedAt) ? g.joinedAt! : 0, coins: Number.isFinite(g.coins) ? Math.max(0, Math.floor(g.coins!)) : 0,
    ...(g.checkIn && typeof g.checkIn.day === 'string' ? { checkIn: { day: g.checkIn.day, streak: Math.max(0, Math.floor(g.checkIn.streak) || 0) } } : {}),
  };
}
