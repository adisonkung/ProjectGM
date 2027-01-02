/** What travels between the game and the backend. Types only: both sides import this file. */
export interface Player { id: string; name: string }
/** a save on the server without the save itself. `rev` grows by one with every save, `tag` names the write that made it. */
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
/** GET /api/save */
export interface SaveBody { save: SaveHead | null; envelope: unknown }
/** PUT /api/save: `base` = the revision this save grew from, 0 = none */
export interface Push { base: number; tag: string; envelope: unknown }
/** 200 = written, 409 = the server holds a save this one did not grow from */
export interface Pushed { save: SaveHead | null }

/** need-code = a Google account nobody has tied to a player yet, code-used = the code belongs to another Google account */
export type ErrorCode = 'bad-request' | 'bad-code' | 'bad-google' | 'need-code' | 'code-used' | 'disabled' | 'bad-key' | 'no-key' | 'signed-out' | 'too-many' | 'too-big' | 'not-found' | 'no-database' | 'server';
export interface Failure { error: ErrorCode }

/** GET /api/admin/players */
export interface AdminPlayer { id: string; name: string; codeEnd: string; google: boolean; disabled: boolean; createdAt: number; seenAt: number | null; devices: number; save: SaveHead | null }
export interface AdminList { players: AdminPlayer[] }
/** the only moment a code can be read: the database keeps its fingerprint */
export interface AdminCode { id: string; code: string }
