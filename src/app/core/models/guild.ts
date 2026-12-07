/**
 * Guild (user 2026-12-03, design B "Guild Keep" on the claude.ai canvas). There is no game server yet, so the other
 * guilds, their members and their activity are sample data (core/data/guild.ts); only the player's own membership,
 * daily check-in and guild coins are saved. Rules: core/rules/guild.ts.
 */

/** how a guild takes new members */
export type GuildJoinRule = 'OPEN' | 'APPROVAL' | 'CLOSED';
export type GuildRole = 'LEADER' | 'OFFICER' | 'MEMBER';

/** the player's guild, kept in the save (`GameState.guild`) */
export interface PlayerGuild {
  /** sample guild id (core/data/guild.ts) or `own-<ms>` for a guild the player founded */
  id: string;
  name: string;
  /** crest colour index (GUILD_CRESTS) */
  crest: number;
  rule: GuildJoinRule;
  /** lowest tower floor cleared to join (0 = any) */
  minFloor: number;
  role: GuildRole;
  /** epoch ms */
  joinedAt: number;
  /** guild coins (spent in the guild shop — the shop is not built yet) */
  coins: number;
  /** last check-in day (`dayKey`) and consecutive days */
  checkIn?: { day: string; streak: number };
}

/** a guild in the (sample) directory */
export interface GuildListing {
  id: string;
  name: string;
  level: number;
  crest: number;
  rule: GuildJoinRule;
  minFloor: number;
  members: number;
  capacity: number;
  note: string;
}

export interface GuildMember { name: string; role: GuildRole; power: number; online: boolean; points: number }
export type GuildFeedKind = 'gift' | 'join' | 'up' | 'role' | 'shop' | 'found';
export interface GuildFeedItem { kind: GuildFeedKind; text: string; time: string }
