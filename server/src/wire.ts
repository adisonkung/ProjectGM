import type { Order, Outcome } from '../../src/app/core/actions/perform';
import type { GuildJoinRule, GuildListing, GuildRole, GuildView } from '../../src/app/core/models/guild';
import type { Announcement, MailDef, MailReward, NewsKind, PostBox } from '../../src/app/core/models/mail';

/** What travels between the game and the backend: both sides import this file. */
export interface Player { id: string; name: string; /** the admin lets them into the test rooms */ gm?: true }
/** a save on the server without the save itself. `rev` grows by one with every change, `tag` names the sending that made it. */
export interface SaveHead { rev: number; tag: string; at: number; device: string; island: string; cleared: number; heroes: number; gems: number; bytes: number }

/** GET /api/me, POST /api/login. `online: false` = no database or no invite yet: the game plays from this device alone.
 *  `google` = the client ID for signing in with Google, missing where that is not set up. Signed in: `post` changes with every letter and
 *  notice (GET /api/post), `asks` = how many wait for an answer of this player to join their guild,
 *  `arena` = attacks on their team they have not looked at, `chat` = where the chat stands */
export interface Me { online: boolean; player: Player | null; save: SaveHead | null; taken?: Taken; google?: string; post?: number; asks?: number; arena?: number; chat?: ChatMarks }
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

/** GET /api/arena and { do: 'draw' } (five others): `ArenaView`. look, begin: `ArenaBout`. end: `ArenaSpoils`. `foe` = an ID of the list, or `revenge-<fight>` */
export type ArenaOrder = { do: 'draw' } | { do: 'look' | 'begin'; foe: string } | { do: 'end'; fight: string; win: boolean; /** seconds on the clock of the fight */ time: number };

/** GET /api/chat?room=…&after=…: the lines after that one, the last ones for 0. `gone` = lines of the last hundred that were taken away since.
 *  POST says something, or tells the admin of a line. Answered with what is new */
/** `recruit` = players look for guilds and guilds for players. `@<player>` = the two of them alone */
export type ChatRoom = 'world' | 'guild' | 'recruit' | `@${string}`;
/** `card` = the guild of the speaker, in the room where guilds look for players */
export interface ChatLine { id: number; who: string; me: boolean; name: string; look: string; guild: string; role: GuildRole | null; text: string; at: number; card?: ChatCard }
export type ChatCard = Pick<GuildListing, 'id' | 'name' | 'crest' | 'exp' | 'members' | 'rule' | 'minFloor'>;
export interface Chat { lines: ChatLine[]; gone: number[]; /** nothing can be said until then */ mutedUntil: number | null; marks: ChatMarks }
/** `block` = nothing of them any more, in no room, and they cannot write to this player. Answered with ChatPeople */
export type ChatOrder = { do: 'say'; room: ChatRoom; text: string; after: number } | { do: 'flag'; room: ChatRoom; id: number; after: number } | { do: 'block'; who: string } | { do: 'unblock'; who: string };
/** the last line of each room, in `Me`. 0 = nobody has said anything, or there is no such room for this player.
 *  `people` = the last line written to this player alone, `waiting` = how many people wrote something they have not read */
export interface ChatMarks { world: number; guild: number; recruit: number; people: number; waiting: number }
export interface ChatPerson { who: string; name: string; look: string; guild: string }
/** GET /api/chat/people: with whom this player talks alone, the latest first, and whom they do not want to hear. GET /api/chat/find?name=…: whom they could write to */
export interface ChatPeople { people: (ChatPerson & { text: string; me: boolean; at: number; fresh: boolean })[]; blocked: ChatPerson[] }
export interface ChatFound { found: ChatPerson[] }

/** where something went wrong: the page, the version of the game and what it runs on */
export interface Place { page: string; version: string; screen: string; device: string }
export type Topic = 'bug' | 'stuck' | 'look' | 'idea';
/** POST /api/report: what a player writes. `faults` = errors their page noticed before, newest first */
export interface Report { topic: Topic; text: string; place: Place; faults: string[] }
/** POST /api/fault, also from somebody who is not signed in: an error the page noticed by itself */
export interface Fault { message: string; stack: string; place: Place }

/** GET /api/ranking: the best of everybody, and the place of the one who asks however far down it is. `look` = portrait and frame */
export interface Ranked { place: number; me: boolean; name: string; look: string; guild: string; cleared: number; nightmare: number; power: number; /** of the arena */ points: number }
export interface RankedGuild { place: number; me: boolean; id: string; name: string; crest: number; exp: number; members: number; power: number; leader: string }
export interface Ranking { tower: Ranked[]; arena: Ranked[]; power: Ranked[]; guilds: RankedGuild[] }

/** need-code = a Google account nobody has tied to a player yet, code-used = the code belongs to another Google account, bad-save = the save cannot be read,
 *  name-taken / full / not-allowed / gone = of a guild: another one has the name, no seat left, not for this player, not there any more. muted = the admin took the word away for a while */
export type ErrorCode = 'bad-request' | 'bad-code' | 'bad-google' | 'need-code' | 'code-used' | 'disabled' | 'bad-key' | 'no-key' | 'signed-out' | 'too-many' | 'too-big' | 'bad-save' | 'not-found' | 'no-database' | 'name-taken' | 'full' | 'not-allowed' | 'gone' | 'muted' | 'refused' | 'server';
export interface Failure { error: ErrorCode }

/** GET /api/admin/players */
export interface AdminPlayer { id: string; name: string; codeEnd: string; google: boolean; disabled: boolean; gm: boolean; mutedUntil: number | null; createdAt: number; seenAt: number | null; devices: number; save: SaveHead | null }
/** `problems` = reports nobody has looked after yet, and errors */
export interface AdminList { players: AdminPlayer[]; problems: number }
/** the only moment a code can be read: the database keeps its fingerprint */
export interface AdminCode { id: string; code: string }
/** GET, POST /api/admin/post, POST /api/admin/post/<id> (a notice again, with other words), DELETE /api/admin/post/<id> */
export interface AdminPost { letters: AdminLetter[]; notices: Announcement[] }
/** `to` = the name of the one player it is for, null = everybody. `taken` = how many took what is in it */
export interface AdminLetter extends MailDef { to: string | null; taken: number }
/** `player` null = everybody, also who comes later. `days` null = it stays */
export interface NewLetter { kind: 'letter'; player: string | null; days: number | null; type: MailDef['kind']; from: string; title: string; body: string[]; rewards: MailReward[] }
export interface NewNotice { kind: 'notice'; type: NewsKind; title: string; summary: string; version: string; pinned: boolean; facts: { label: string; value: string }[]; sections: { heading: string; lines: string[] }[] }
/** GET /api/admin/chat: what was said lately, first what players told the admin of. DELETE /api/admin/chat/<id>. POST /api/admin/players/<id> { mute: hours, 0 = may speak again } */
export interface AdminLine { id: number; player: string; /** the name in the list of the admin, and the one everybody sees */ name: string; island: string; /** in words. What two players say to each other is only here when one of them reported it */ room: string; text: string; at: number; flags: number; gone: boolean; mutedUntil: number | null }
export interface AdminChat { lines: AdminLine[] }
/** GET /api/admin/problems. POST /api/admin/problems/<id> { done } for a report, DELETE /api/admin/problems/<id> for an error: it comes back when it happens again */
export interface AdminReport { id: number; player: string; /** the name in the list of the admin, and the one everybody sees */ name: string; island: string; cleared: number; topic: Topic; text: string; at: number; place: Place; faults: string[]; done: boolean }
export interface AdminFault { id: number; message: string; stack: string; place: Place; times: number; /** how many players met it, as far as they were signed in */ players: number; names: string[]; firstAt: number; lastAt: number }
export interface AdminProblems { reports: AdminReport[]; faults: AdminFault[] }
