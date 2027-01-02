import type { Order, Outcome } from '../../src/app/core/actions/perform';
import type { GuildJoinRule, GuildListing, GuildView } from '../../src/app/core/models/guild';
import type { Announcement, MailDef, MailReward, NewsKind, PostBox } from '../../src/app/core/models/mail';

/** What travels between the game and the backend: both sides import this file. */
export interface Player { id: string; name: string }
/** a save on the server without the save itself. `rev` grows by one with every change, `tag` names the sending that made it. */
export interface SaveHead { rev: number; tag: string; at: number; device: string; island: string; cleared: number; heroes: number; gems: number; bytes: number }

/** GET /api/me, POST /api/login. `online: false` = no database or no invite yet: the game plays from this device alone.
 *  `google` = the client ID for signing in with Google, missing where that is not set up. Signed in: `post` changes with every letter and
 *  notice (GET /api/post), `asks` = how many wait for an answer of this player to join their guild */
export interface Me { online: boolean; player: Player | null; save: SaveHead | null; taken?: Taken; google?: string; post?: number; asks?: number }
/** why this device is not signed in any more: the same player signed in on another one */
export interface Taken { device: string; at: number }
/** POST /api/login: an invite code, or the note Google gave to this browser, or both: the first time the code ties the two together */
export interface SignIn { code?: string; google?: string }
/** POST /api/google: what Google has to write into its note, so that it only works in this browser */
export interface Nonce { nonce: string }
/** GET /api/save: the save as it stands, made by the server when there is none yet. `now` = its clock, which is the clock of the game */
export interface SaveBody { save: SaveHead; now: number; state: unknown }
/** POST /api/act: what the player did, in order. `tag` names the sending: the same one sent again is answered again, not done again */
export interface Acts { tag: string; list: Order[] }
/** what came of every order, and the save after them */
export interface Acted extends SaveBody { outcomes: Outcome[] }
/** most orders of one sending */
export const ORDERS = 200;

/** GET /api/post: what there is to read, `rev` as in `Me.post` */
export interface Post extends PostBox { rev: number }

/** GET /api/guild[?q=name or number]: the player's guild, or without one the guilds there are and those they asked */
export interface GuildSeen { guild: GuildView | null; list: GuildListing[]; asked: string[] }
/** POST /api/guild, answered with what is to be seen afterwards */
export type GuildOrder =
  | { do: 'found'; name: string; crest: number; rule: GuildJoinRule; minFloor: number }
  | { do: 'join' | 'unask'; id: string }                                   // a guild
  | { do: 'leave' }
  | { do: 'accept' | 'decline' | 'remove' | 'lead'; id: string }           // a player
  | { do: 'role'; id: string; role: 'OFFICER' | 'MEMBER' }
  | { do: 'edit'; notice: string; crest: number; rule: GuildJoinRule; minFloor: number };

/** GET /api/ranking: the best of everybody, and the place of the one who asks however far down it is. `look` = portrait and frame */
export interface Ranked { place: number; me: boolean; name: string; look: string; guild: string; cleared: number; nightmare: number; power: number }
export interface RankedGuild { place: number; me: boolean; id: string; name: string; crest: number; exp: number; members: number; power: number; leader: string }
export interface Ranking { tower: Ranked[]; power: Ranked[]; guilds: RankedGuild[] }

/** need-code = a Google account nobody has tied to a player yet, code-used = the code belongs to another Google account, bad-save = the save cannot be read,
 *  name-taken / full / not-allowed / gone = of a guild: another one has the name, no seat left, not for this player, not there any more */
export type ErrorCode = 'bad-request' | 'bad-code' | 'bad-google' | 'need-code' | 'code-used' | 'disabled' | 'bad-key' | 'no-key' | 'signed-out' | 'too-many' | 'too-big' | 'bad-save' | 'not-found' | 'no-database' | 'name-taken' | 'full' | 'not-allowed' | 'gone' | 'server';
export interface Failure { error: ErrorCode }

/** GET /api/admin/players */
export interface AdminPlayer { id: string; name: string; codeEnd: string; google: boolean; disabled: boolean; createdAt: number; seenAt: number | null; devices: number; save: SaveHead | null }
export interface AdminList { players: AdminPlayer[] }
/** the only moment a code can be read: the database keeps its fingerprint */
export interface AdminCode { id: string; code: string }
/** GET, POST /api/admin/post, POST /api/admin/post/<id> (a notice again, with other words), DELETE /api/admin/post/<id> */
export interface AdminPost { letters: AdminLetter[]; notices: Announcement[] }
/** `to` = the name of the one player it is for, null = everybody. `taken` = how many took what is in it */
export interface AdminLetter extends MailDef { to: string | null; taken: number }
/** `player` null = everybody, also who comes later. `days` null = it stays */
export interface NewLetter { kind: 'letter'; player: string | null; days: number | null; type: MailDef['kind']; from: string; title: string; body: string[]; rewards: MailReward[] }
export interface NewNotice { kind: 'notice'; type: NewsKind; title: string; summary: string; version: string; pinned: boolean; facts: { label: string; value: string }[]; sections: { heading: string; lines: string[] }[] }
