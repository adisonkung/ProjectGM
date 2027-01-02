import type { Order, Outcome } from '../../src/app/core/actions/perform';

/** What travels between the game and the backend: both sides import this file. */
export interface Player { id: string; name: string }
/** a save on the server without the save itself. `rev` grows by one with every change, `tag` names the sending that made it. */
export interface SaveHead { rev: number; tag: string; at: number; device: string; island: string; cleared: number; heroes: number; gems: number; bytes: number }

/** GET /api/me, POST /api/login. `online: false` = no database or no invite yet: the game plays from this device alone.
 *  `google` = the client ID for signing in with Google, missing where that is not set up */
export interface Me { online: boolean; player: Player | null; save: SaveHead | null; taken?: Taken; google?: string }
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

/** need-code = a Google account nobody has tied to a player yet, code-used = the code belongs to another Google account, bad-save = the save cannot be read */
export type ErrorCode = 'bad-request' | 'bad-code' | 'bad-google' | 'need-code' | 'code-used' | 'disabled' | 'bad-key' | 'no-key' | 'signed-out' | 'too-many' | 'too-big' | 'bad-save' | 'not-found' | 'no-database' | 'server';
export interface Failure { error: ErrorCode }

/** GET /api/admin/players */
export interface AdminPlayer { id: string; name: string; codeEnd: string; google: boolean; disabled: boolean; createdAt: number; seenAt: number | null; devices: number; save: SaveHead | null }
export interface AdminList { players: AdminPlayer[] }
/** the only moment a code can be read: the database keeps its fingerprint */
export interface AdminCode { id: string; code: string }
