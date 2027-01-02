/**
 * Guild (user 2026-12-03, design B "Guild Keep" on the claude.ai canvas; real since 2 January 2027). Guilds, members and requests are
 * tables of the server (server/src/guild.ts). The save keeps what belongs to one player: where they are, and their coins.
 * Rules both sides use: core/rules/guild.ts.
 */

/** how a guild takes new members */
export type GuildJoinRule = 'OPEN' | 'APPROVAL' | 'CLOSED';
export type GuildRole = 'LEADER' | 'OFFICER' | 'MEMBER';

/** The player's guild in their save (`GameState.guild`): all but the coins is put there by the server, from its tables */
export interface PlayerGuild {
  /** five digits, also the public code: #48213 */
  id: string;
  name: string;
  /** crest colour index (GUILD_CRESTS) */
  crest: number;
  role: GuildRole;
  /** epoch ms */
  joinedAt: number;
  /** guild coins (spent in the guild shop — the shop is not built yet), gone when the player leaves */
  coins: number;
}

/** the last check-in (`dayKey`) and how many days in a row. Kept outside the guild: one check-in a day, whichever guild */
export interface GuildDay { day: string; streak: number }

export interface GuildRules { crest: number; rule: GuildJoinRule; /** lowest tower floor cleared to join (0 = any) */ minFloor: number }
/** a guild in the list of guilds */
export interface GuildListing extends GuildRules { id: string; name: string; exp: number; members: number; leader: string }

/** `seen` = the last sign of them. `look` = portrait and frame ("aren/wuxia") */
export interface GuildMember { id: string; name: string; look: string; role: GuildRole; power: number; cleared: number; points: number; today: boolean; seen: number }
export interface GuildAsk { id: string; name: string; look: string; power: number; cleared: number; at: number }
export type GuildFeedKind = 'found' | 'join' | 'leave' | 'role' | 'up';
export interface GuildFeedItem { kind: GuildFeedKind; text: string; at: number }
/** the guild of the player, as its members see it. `asks` is empty for those who may not answer them */
export interface GuildView extends GuildListing { notice: string; me: string; people: GuildMember[]; asks: GuildAsk[]; feed: GuildFeedItem[] }
