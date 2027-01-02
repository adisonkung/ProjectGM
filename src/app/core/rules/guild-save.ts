import { GuildDay, PlayerGuild } from '../models/guild';

/** Save repair for the guild record — kept apart from core/rules/guild.ts so the initial bundle (SaveService) stays small. */
/** number of crest colours (GUILD_CRESTS in core/data/guild.ts) */
export const GUILD_CREST_COUNT = 5;
const count = (n: unknown): number => (Number.isFinite(n) ? Math.max(0, Math.floor(n as number)) : 0);

/** drop a broken guild record, clamp the rest */
export function normalizeGuild(raw: unknown): PlayerGuild | undefined {
  const g = raw as Partial<PlayerGuild> | undefined;
  if (!g || typeof g !== 'object' || typeof g.id !== 'string' || typeof g.name !== 'string' || !g.name) return undefined;
  const crest = count(g.crest);
  return { id: g.id, name: g.name, crest: crest < GUILD_CREST_COUNT ? crest : 0, role: g.role === 'LEADER' || g.role === 'OFFICER' ? g.role : 'MEMBER', joinedAt: count(g.joinedAt), coins: count(g.coins) };
}
export function normalizeGuildDay(raw: unknown): GuildDay | undefined {
  const d = raw as Partial<GuildDay> | undefined;
  return d && typeof d === 'object' && typeof d.day === 'string' ? { day: d.day, streak: count(d.streak) } : undefined;
}
