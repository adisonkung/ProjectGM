import { fingerprint, newCode, newToken, readCode, sameSecret } from './codes.ts';
import { type Db, migrate, one } from './db.ts';
import { Fail } from './fail.ts';
import { type Get, GOOGLE_CLIENT, readGoogle } from './google.ts';
import { arena, ATTACKS, begin, end, present, readOrder, redraw, scout, settle, weekOf } from './arena.ts';
import { chat, chatted, find, MARKS, MARKS_ASK, marksOf, people, readAfter, readRoom, speak, wipe } from './chat.ts';
import { ASKS, checkedIn, obey, seen } from './guild.ts';
import { posted, postFor, rewrite, send, takeBack } from './post.ts';
import { closeReport, dropFault, noteFault, OPEN_PROBLEMS, problems, takeReport } from './problems.ts';
import { ranking, stand, type Standing, standingOf } from './standing.ts';
import { type Acted, type Acts, type AdminCode, type AdminList, type AdminPlayer, type ChatMarks, type Me, type Nonce, ORDERS, type Player, type SaveBody, type SaveHead, type SignIn } from './wire.ts';
import { count } from '../../src/app/core/actions/action';
import { ACTIONS } from '../../src/app/core/actions/all';
import { type Order, type Outcome, perform } from '../../src/app/core/actions/perform';
import { newGameState } from '../../src/app/core/data/starter';
import type { GameState } from '../../src/app/core/models/game-state';
import type { GuildRole } from '../../src/app/core/models/guild';
import { makeEnvelope } from '../../src/app/core/rules/account';
import { ARENA_FLOOR } from '../../src/app/core/data/arena';
import { defenceOf, teamPower } from '../../src/app/core/rules/arena';
import { prepare } from '../../src/app/core/rules/save';
import { teamToUnits } from '../../src/app/core/rules/team';

/**
 * The backend of Eldervane: who is playing, and their save. A page never sends a save, it sends what the player did; the rules of
 * the game (src/app/core/actions) are applied here, with the clock and the luck of this side. Nothing here knows where it runs:
 * a Request comes in, a Response goes out (worker.ts for Cloudflare, node.ts for a machine of our own).
 */
export interface Env {
  /** null = no database connected yet: the game goes on without accounts */
  db: Db | null;
  /** the password of the admin page, a secret of the place it runs on */
  adminKey?: string;
  /** the client ID of "Sign in with Google", no secret. Without one only invite codes open the game */
  google?: string;
  /** who asks, for the limit on wrong codes */
  ip: string;
  now?: () => number;
  get?: Get;
  luck?: () => number;
}

const MINUTE = 60_000, DAY = 86_400_000;
const SESSION = 180 * DAY;
/** how long a device that lost its place is told why */
const TOLD = 30 * DAY;
/** how often "last seen" is written at most */
const SEEN_EVERY = 10 * MINUTE;
const WRONG_CODES = 20, WRONG_KEYS = 10, WRONG_FOR = 15 * MINUTE;
/** errors one place may tell of in that time: a page tells of each one once, so this is a page that went mad, or somebody who plays with the address */
const FAULTS = 60;
export const ADMIN_KEY_MIN = 12;
/** characters of one request: names and numbers, never a save */
const MAX_BODY = 100_000;
/** characters of one save: the largest real ones are about 150 thousand, a row of the database holds two million bytes */
const MAX_SAVE = 1_500_000;
/** sendings that can be answered again. A page waits for one before it sends the next, so every open window needs one */
const ANSWERS = 6;
/** two windows of one browser at the same moment: the second starts again on the save of the first */
const AGAIN = 8;
const NAME_MAX = 40;
const COOKIE = 'eldervane_session', ASKED = 'eldervane_google';
/** as long as a note of Google is good for: time enough to look for the invite code */
const ASKED_FOR = 60 * MINUTE;
/** the order matters: an Android phone also says Linux */
const DEVICES = [['iPhone', 'iPhone'], ['iPad', 'iPad'], ['Android', 'Android'], ['Windows', 'Windows'], ['CrOS', 'Chromebook'], ['Macintosh', 'Mac'], ['Linux', 'Linux']];

const answer = (body: unknown, status = 200, cookie?: string): Response => new Response(JSON.stringify(body), { status, headers: {
  'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...(cookie ? { 'set-cookie': cookie } : {}),
} });

export async function api(req: Request, env: Env): Promise<Response> {
  const path = new URL(req.url).pathname.replace(/^\/api\/?/, '').replace(/\/$/, ''), now = (env.now ?? Date.now)();
  try {
    if (!env.db) return path === 'me' ? answer({ online: false, player: null, save: null } satisfies Me) : answer({ error: 'no-database' }, 503);
    await migrate(env.db);
    return await new Api(req, env, env.db, now).route(path);
  } catch (e) {
    if (e instanceof Fail) return answer({ error: e.code }, e.status);
    console.error(e);
    return answer({ error: 'server' }, 500);
  }
}

interface SessionRow { token_hash: string; player_id: string; name: string; gm: number; seen_at: number; taken_by: string | null; taken_at: number | null }
interface SaveRow { rev: number; tag: string; saved_at: number; device: string; island: string; cleared: number; heroes: number; gems: number; bytes: number }
interface Answered { tag: string; outcomes: Outcome[] }
/** the guild a player is in, and what the lists say of them */
interface PlaceRow { guild_id: string | null; guild_name: string; crest: number; role: GuildRole; joined_at: number; st_name: string | null; st_look: string; st_cleared: number; st_nightmare: number; st_power: number; in_arena: number | null }
const HEAD = 'rev, tag, saved_at, device, island, cleared, heroes, gems, bytes';
const HEAD_OF_SAVE = HEAD.split(', ').map(c => 's.' + c).join(', ');
/** The tables say who is in which guild, the save follows. Coins stay behind when a player leaves. */
function follow({ guild: was, ...s }: GameState, r: PlaceRow): GameState {
  return r.guild_id ? { ...s, guild: { id: r.guild_id, name: r.guild_name, crest: r.crest, role: r.role, joinedAt: r.joined_at, coins: was?.id === r.guild_id && was.joinedAt === r.joined_at ? was.coins : 0 } } : s;
}
const playerOf = (id: string, r: { name: string; gm: number }): Player => ({ id, name: r.name, ...(r.gm ? { gm: true as const } : {}) });
const head = (r: SaveRow | null): SaveHead | null => r && { rev: r.rev, tag: r.tag, at: r.saved_at, device: r.device, island: r.island, cleared: r.cleared, heroes: r.heroes, gems: r.gems, bytes: r.bytes };

class Api {
  private readonly req: Request;
  private readonly env: Env;
  private readonly db: Db;
  private readonly now: number;
  private readonly google: string | undefined;
  constructor(req: Request, env: Env, db: Db, now: number) {
    this.req = req; this.env = env; this.db = db; this.now = now;
    this.google = GOOGLE_CLIENT.test(env.google ?? '') ? env.google : undefined;
  }

  route(path: string): Promise<Response> {
    const [, what, id, code] = /^admin\/(players|post|chat|problems)(?:\/([0-9a-f-]{36}|\d{1,15})(\/code)?)?$/.exec(path) ?? [];
    switch (this.req.method + ' ' + (what ? `admin ${what}${id ? ' one' : ''}${code ? ' code' : ''}` : path)) {
      case 'GET me': return this.me();
      case 'POST google': return this.ask();
      case 'POST login': return this.login();
      case 'POST logout': return this.logout();
      case 'GET save': return this.load();
      case 'POST act': return this.act();
      case 'GET post': return this.signedIn().then(async s => answer(await postFor(this.db, s.player_id, this.now)));
      case 'GET ranking': return this.signedIn().then(async s => answer(await ranking(this.db, s.player_id)));
      case 'GET guild': return this.signedIn().then(async s => answer(await seen(this.db, s.player_id, this.now, this.query('q') ?? '')));
      case 'POST guild': return this.guild();
      case 'GET arena': return this.ground();
      case 'POST arena': return this.arena();
      case 'GET chat': return this.signedIn().then(async s => answer(await chat(this.db, s.player_id, readRoom(this.query('room')), readAfter(this.query('after')), this.now)));
      case 'GET chat/people': return this.signedIn().then(async s => answer(await people(this.db, s.player_id)));
      case 'GET chat/find': return this.signedIn().then(async s => answer(await find(this.db, s.player_id, this.query('name') ?? '')));
      case 'POST chat': return this.signedIn().then(async s => answer(await speak(this.db, s.player_id, await this.body(), this.now)));
      case 'POST report': return this.signedIn().then(async s => { await takeReport(this.db, s.player_id, await this.body(), this.now); return answer({}); });
      case 'POST fault': return this.fault();
      case 'GET admin problems': return this.admin().then(async () => answer(await problems(this.db)));
      case 'POST admin problems one': return this.admin().then(async () => { await closeReport(this.db, +id, await this.body()); return answer(await problems(this.db)); });
      case 'DELETE admin problems one': return this.admin().then(async () => { await dropFault(this.db, +id); return answer(await problems(this.db)); });
      case 'GET admin chat': return this.admin().then(async () => answer(await chatted(this.db, this.now)));
      case 'DELETE admin chat one': return this.admin().then(async () => { await wipe(this.db, +id); return answer(await chatted(this.db, this.now)); });
      case 'GET admin players': return this.players();
      case 'POST admin players': return this.invite();
      case 'POST admin players one': return this.change(id);
      case 'POST admin players one code': return this.recode(id);
      case 'GET admin post': return this.admin().then(async () => answer(await posted(this.db)));
      case 'POST admin post': return this.admin().then(async () => { await send(this.db, await this.body(), this.now); return answer(await posted(this.db)); });
      case 'POST admin post one': return this.admin().then(async () => { await rewrite(this.db, id, await this.body()); return answer(await posted(this.db)); });
      case 'DELETE admin post one': return this.admin().then(async () => { await takeBack(this.db, id); return answer(await posted(this.db)); });
    }
    throw new Fail(404, 'not-found');
  }

  // ---------------------------------------------------------------- who is playing
  private async me(): Promise<Response> {
    const s = await this.session();
    if (s?.taken_at) return answer({ online: true, google: this.google, player: null, save: null, taken: { device: s.taken_by ?? '', at: s.taken_at } } satisfies Me);
    if (!s) return answer({ online: !!(await one(this.db, 'SELECT 1 AS yes FROM players LIMIT 1')), google: this.google, player: null, save: null } satisfies Me);
    let cookie: string | undefined;
    if (this.now - s.seen_at > SEEN_EVERY) {
      await this.db.batch([
        { sql: 'UPDATE sessions SET seen_at = ?, ends_at = ? WHERE token_hash = ?', args: [this.now, this.now + SESSION, s.token_hash] },
        { sql: 'UPDATE players SET seen_at = ? WHERE id = ?', args: [this.now, s.player_id] },
      ]);
      cookie = this.cookie(COOKIE, this.token()!, SESSION);
    }
    return answer(await this.meOf(playerOf(s.player_id, s)), 200, cookie);
  }

  /** The way to Google starts here. What it must write into its note comes from a cookie no page can read, so a note from elsewhere opens nothing. */
  private async ask(): Promise<Response> {
    await this.body();
    if (!this.google) throw new Fail(404, 'not-found');
    const secret = newToken();
    return answer({ nonce: await fingerprint(secret) } satisfies Nonce, 200, this.cookie(ASKED, secret, ASKED_FOR));
  }

  /** A Google account that is known goes straight in. A new one needs the invite code, once. The code alone works as well. */
  private async login(): Promise<Response> {
    const b = await this.body<{ [K in keyof SignIn]: unknown }>(), key = 'login:' + this.env.ip;
    await this.limit(key, WRONG_CODES);
    const find = (by: 'code_hash' | 'google_hash', hash: string) => one<{ id: string; name: string; gm: number; disabled: number }>(this.db, `SELECT id, name, gm, disabled FROM players WHERE ${by} = ?`, hash);
    const account = b.google === undefined ? null : await this.account(b.google, key);
    let p = account ? await find('google_hash', account) : null;
    if (p?.disabled) throw new Fail(403, 'disabled');
    if (!p) {
      if (account && b.code === undefined) throw new Fail(403, 'need-code');
      const code = readCode(b.code);
      p = code ? await find('code_hash', await fingerprint(code)) : null;
      if (!p || p.disabled) { await this.wrong(key); throw new Fail(401, 'bad-code'); }
      if (account && !(await this.db.run('UPDATE players SET google_hash = ? WHERE id = ? AND google_hash IS NULL', account, p.id))) throw new Fail(409, 'code-used');
    }
    const token = newToken(), before = this.token();
    await this.db.batch([
      // one device at a time: the one that signs in plays, the others hear about it at their next request
      { sql: 'DELETE FROM sessions WHERE token_hash = ?', args: [before && await fingerprint(before)] },
      { sql: 'UPDATE sessions SET taken_by = ?, taken_at = ?, ends_at = ? WHERE player_id = ? AND taken_at IS NULL', args: [this.device(), this.now, this.now + TOLD, p.id] },
      { sql: 'INSERT INTO sessions (token_hash, player_id, device, seen_at, ends_at) VALUES (?, ?, ?, ?, ?)', args: [await fingerprint(token), p.id, this.device(), this.now, this.now + SESSION] },
      { sql: 'UPDATE players SET seen_at = ? WHERE id = ?', args: [this.now, p.id] },
      // what nobody needs any more goes when somebody signs in
      { sql: 'DELETE FROM sessions WHERE ends_at < ?', args: [this.now] },
      { sql: 'DELETE FROM guard WHERE until < ?', args: [this.now] },
    ]);
    return answer(await this.meOf(playerOf(p.id, p)), 200, this.cookie(COOKIE, token, SESSION));
  }

  /** the fingerprint of the Google account behind a note */
  private async account(note: unknown, key: string): Promise<string> {
    const secret = this.token(ASKED);
    const sub = this.google && secret && await readGoogle(note, this.google, await fingerprint(secret), this.now, this.env.get ?? (url => fetch(url)));
    if (sub) return fingerprint('google:' + sub);
    await this.wrong(key);
    throw new Fail(401, 'bad-google');
  }

  private async logout(): Promise<Response> {
    await this.body();
    const token = this.token();
    if (token) await this.db.run('DELETE FROM sessions WHERE token_hash = ?', await fingerprint(token));
    return answer({}, 200, this.cookie(COOKIE, '', 0));
  }

  private async meOf(player: Player): Promise<Me> {
    await this.week();
    const signs = `SELECT (SELECT n FROM marks WHERE key = 'post') AS post, ${ASKS} AS asks, ${ATTACKS} AS arena, ${MARKS}`;
    const [save, s] = await Promise.all([this.head(player.id), one<ChatMarks & { post: number; asks: number; arena: number }>(this.db, signs, ...Array<string>(2 + MARKS_ASK).fill(player.id))]);
    return { online: true, google: this.google, player, save, post: s!.post, asks: s!.asks, arena: s!.arena, chat: marksOf(s!) };
  }
  /** the first one who asks in a new week ends the old one for everybody */
  private async week(): Promise<void> {
    if (((await one<{ n: number }>(this.db, "SELECT n FROM marks WHERE key = 'arena'"))?.n ?? 0) < weekOf(this.now)) await settle(this.db, this.now);
  }

  // ---------------------------------------------------------------- the save
  private async load(): Promise<Response> {
    const r = await this.held((await this.signedIn()).player_id);
    return answer({ save: head(r)!, now: this.now, state: r.state } satisfies SaveBody);
  }

  /** What the player did, applied to the save that is kept here. Every sending counts once, however often it arrives. */
  private async act(): Promise<Response> {
    const s = await this.signedIn(), { tag, list } = await this.body<Partial<Acts>>();
    if (typeof tag !== 'string' || !/^[\w-]{8,64}$/.test(tag) || !Array.isArray(list) || list.length > ORDERS || !list.every(isOrder)) throw new Fail(400, 'bad-request');
    const post = list.some(o => o && /^(mail|news)\./.test(o.do)) ? await postFor(this.db, s.player_id, this.now) : undefined;
    for (let i = 0; i < AGAIN; i++) {
      const was = await this.held(s.player_id), known = was.answers.find(a => a.tag === tag);
      if (known) return answer({ save: head(was)!, now: this.now, outcomes: known.outcomes, state: was.state } satisfies Acted);
      const { state, outcomes } = perform(was.state, list, name => ACTIONS.get(name), { now: this.now, luck: this.env.luck ?? luck, post });
      const answers = [{ tag, outcomes }, ...was.answers].slice(0, ANSWERS), save = await this.keep(s.player_id, was.rev, tag, state, answers);
      if (!save) continue;
      await stand(this.db, s.player_id, standingOf(state), was.standing, this.now);
      await this.defend(s.player_id, was, state);
      if (state.guild && state.guildDay?.day !== was.state.guildDay?.day) await checkedIn(this.db, s.player_id, state.guild.id, this.now);
      return answer({ save, now: this.now, outcomes, state } satisfies Acted);
    }
    throw new Fail(503, 'server');
  }

  /** the save of a player, ready to play. Whoever has none gets a new one */
  private async held(player: string): Promise<SaveRow & { state: GameState; answers: Answered[]; standing: Standing | null; arena: number | null }> {
    for (let i = 0; i < 2; i++) {
      const r = await one<SaveRow & PlaceRow & { envelope: string; answers: string }>(this.db, `SELECT ${HEAD_OF_SAVE}, s.envelope, s.answers, g.id AS guild_id, g.name AS guild_name, g.crest, m.role, m.joined_at,
        t.name AS st_name, t.look AS st_look, t.cleared AS st_cleared, t.nightmare AS st_nightmare, t.power AS st_power, (SELECT a.power FROM arena a WHERE a.player_id = s.player_id) AS in_arena
        FROM saves s LEFT JOIN guild_members m ON m.player_id = s.player_id LEFT JOIN guilds g ON g.id = m.guild_id LEFT JOIN standings t ON t.player_id = s.player_id WHERE s.player_id = ?`, player);
      if (r) {
        const state = prepare((JSON.parse(r.envelope) as { state?: unknown }).state, this.now);
        if (!state) throw new Fail(409, 'bad-save');
        const standing = r.st_name === null ? null : { name: r.st_name, look: r.st_look, cleared: r.st_cleared, nightmare: r.st_nightmare, power: r.st_power };
        return { ...r, state: follow(state, r), answers: JSON.parse(r.answers) as Answered[], standing, arena: r.in_arena };
      }
      await this.keep(player, 0, 'new', newGameState(), []);
    }
    throw new Fail(500, 'server');
  }

  /** null = somebody else was faster: the save that was read is not the one that is there any more */
  private async keep(player: string, rev: number, tag: string, state: GameState, answers: Answered[]): Promise<SaveHead | null> {
    const text = JSON.stringify(makeEnvelope(state, new Date(this.now)));
    if (text.length > MAX_SAVE) throw new Fail(413, 'too-big');
    const r: SaveHead = { rev: rev + 1, tag, at: this.now, device: this.device(), island: state.island?.name ?? '', cleared: state.cleared, heroes: state.heroes.length, gems: state.gems, bytes: text.length };
    const values = [r.rev, r.tag, text, r.bytes, r.island, r.cleared, r.heroes, r.gems, r.device, r.at, JSON.stringify(answers), player];
    const written = rev
      ? await this.db.run('UPDATE saves SET rev = ?, tag = ?, envelope = ?, bytes = ?, island = ?, cleared = ?, heroes = ?, gems = ?, device = ?, saved_at = ?, answers = ? WHERE player_id = ? AND rev = ?', ...values, rev)
      : await this.db.run('INSERT INTO saves (rev, tag, envelope, bytes, island, cleared, heroes, gems, device, saved_at, answers, player_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (player_id) DO NOTHING', ...values);
    return written ? r : null;
  }

  private async head(player: string): Promise<SaveHead | null> { return head(await one<SaveRow>(this.db, `SELECT ${HEAD} FROM saves WHERE player_id = ?`, player)); }

  // ---------------------------------------------------------------- guilds (guild.ts)
  private async guild(): Promise<Response> {
    const s = await this.signedIn(), o = await this.body();
    await this.held(s.player_id);   // who has no save yet gets one: a guild asks for the floor of the tower
    await obey(this.db, s.player_id, o, this.now);
    return answer(await seen(this.db, s.player_id, this.now));
  }

  // ---------------------------------------------------------------- the arena (arena.ts)
  /** the team that stands in the arena follows the save */
  private async defend(player: string, was: { state: GameState; arena: number | null }, now: GameState): Promise<void> {
    const team = defenceOf(now);
    if (was.arena !== teamPower(team) || JSON.stringify(team) !== JSON.stringify(defenceOf(was.state))) await present(this.db, player, team);
  }

  private async ground(): Promise<Response> {
    const { player_id } = await this.signedIn();
    await this.week();
    try { return answer(await arena(this.db, player_id, this.now)); } catch (e) { if (!(e instanceof Fail) || e.code !== 'not-allowed') throw e; }
    // whoever has done nothing since the arena was built has no team there yet
    const { state, standing } = await this.held(player_id);
    if (state.cleared < ARENA_FLOOR) throw new Fail(403, 'not-allowed');
    await stand(this.db, player_id, standingOf(state), standing, this.now);
    await present(this.db, player_id, defenceOf(state));
    return answer(await arena(this.db, player_id, this.now));
  }

  private async arena(): Promise<Response> {
    const s = await this.signedIn(), o = readOrder(await this.body()), me = s.player_id;
    switch (o.do) {
      case 'draw': return answer(await redraw(this.db, me, this.now));
      case 'look': return answer(await scout(this.db, me, o.foe, this.now));
      case 'begin': { const { team, heroes } = (await this.held(me)).state; return answer(await begin(this.db, me, o.foe, teamToUnits(team, heroes), this.now)); }
      case 'end': return answer(await end(this.db, me, o, this.now, (gold, won) => this.give(me, state => { const paid = { ...state, gold: state.gold + gold }; return won ? count(paid, 'BATTLE_WIN', { now: this.now, luck }) : paid; })));
    }
  }

  /** something the server itself changes in a save. The open page of the player fetches it at its next look */
  private async give(player: string, change: (s: GameState) => GameState): Promise<void> {
    for (let i = 0; i < AGAIN; i++) { const was = await this.held(player); if (await this.keep(player, was.rev, 'server', change(was.state), was.answers)) return; }
    throw new Fail(503, 'server');
  }

  // ---------------------------------------------------------------- what went wrong (problems.ts)
  private async fault(): Promise<Response> {
    const key = 'fault:' + this.env.ip, b = await this.body();
    await this.limit(key, FAULTS);
    await this.wrong(key);
    await noteFault(this.db, (await this.session())?.player_id ?? null, b, this.now);
    return answer({});
  }

  // ---------------------------------------------------------------- invites (admin page)
  private async players(): Promise<Response> {
    await this.admin();
    type Row = { id: string; name: string; code_end: string; google: number; disabled: number; gm: number; muted_until: number | null; created_at: number; seen_at: number | null; devices: number } & { [K in keyof SaveRow]: SaveRow[K] | null };
    const rows = await this.db.all<Row>(`SELECT p.id, p.name, p.code_end, p.google_hash IS NOT NULL AS google, p.disabled, p.gm, p.muted_until, p.created_at, p.seen_at,
      (SELECT COUNT(*) FROM sessions x WHERE x.player_id = p.id AND x.ends_at > ? AND x.taken_at IS NULL) AS devices, ${HEAD_OF_SAVE}
      FROM players p LEFT JOIN saves s ON s.player_id = p.id ORDER BY p.created_at, p.id`, this.now);
    return answer({ players: rows.map((r): AdminPlayer => ({ id: r.id, name: r.name, codeEnd: r.code_end, google: !!r.google, disabled: !!r.disabled, gm: !!r.gm, mutedUntil: r.muted_until && r.muted_until > this.now ? r.muted_until : null, createdAt: r.created_at, seenAt: r.seen_at, devices: r.devices, save: r.rev ? head(r as SaveRow) : null })),
      problems: (await one<{ n: number }>(this.db, `SELECT ${OPEN_PROBLEMS} AS n`))!.n } satisfies AdminList);
  }

  private async invite(): Promise<Response> {
    await this.admin();
    const name = this.name((await this.body<{ name?: unknown }>()).name), id = crypto.randomUUID(), code = newCode();
    await this.db.run('INSERT INTO players (id, name, code_hash, code_end, created_at) VALUES (?, ?, ?, ?, ?)', id, name, await fingerprint(readCode(code)!), code.slice(-4), this.now);
    return answer({ id, code } satisfies AdminCode);
  }

  /** a new code: the old one, the Google account tied to it and every signed-in device stop working, the save stays */
  private async recode(id: string): Promise<Response> {
    await this.admin();
    await this.body();
    const code = newCode();
    if (!(await this.db.run('UPDATE players SET code_hash = ?, code_end = ?, google_hash = NULL WHERE id = ?', await fingerprint(readCode(code)!), code.slice(-4), id))) throw new Fail(404, 'not-found');
    await this.db.run('DELETE FROM sessions WHERE player_id = ?', id);
    return answer({ id, code } satisfies AdminCode);
  }

  private async change(id: string): Promise<Response> {
    await this.admin();
    const b = await this.body<{ name?: unknown; disabled?: unknown; gm?: unknown; mute?: unknown }>(), mute = typeof b.mute === 'number' && b.mute >= 0 && b.mute <= 24 * 365 ? this.now + b.mute * 3_600_000 : null;
    const n = await this.db.run('UPDATE players SET name = COALESCE(?, name), disabled = COALESCE(?, disabled), gm = COALESCE(?, gm), muted_until = COALESCE(?, muted_until) WHERE id = ?',
      b.name === undefined ? null : this.name(b.name), typeof b.disabled === 'boolean' ? +b.disabled : null, typeof b.gm === 'boolean' ? +b.gm : null, mute, id);
    if (!n) throw new Fail(404, 'not-found');
    if (b.disabled === true) await this.db.run('DELETE FROM sessions WHERE player_id = ?', id);
    return answer({});
  }

  private name(raw: unknown): string {
    const name = typeof raw === 'string' ? raw.normalize('NFC').replace(/[\p{Cc}\p{Cf}]/gu, '').trim() : '';
    if (!name || name.length > NAME_MAX) throw new Fail(400, 'bad-request');
    return name;
  }

  private async admin(): Promise<void> {
    const want = this.env.adminKey ?? '', key = 'admin:' + this.env.ip;
    if (want.length < ADMIN_KEY_MIN) throw new Fail(503, 'no-key');
    await this.limit(key, WRONG_KEYS);
    let got = '';
    try { got = decodeURIComponent(/^Bearer (.+)$/.exec(this.req.headers.get('authorization') ?? '')?.[1] ?? ''); } catch { /* not a key */ }
    if (await sameSecret(got, want)) return;
    await this.wrong(key);
    throw new Fail(401, 'bad-key');
  }

  // ---------------------------------------------------------------- small parts
  private query(name: string): string | null { return new URL(this.req.url).searchParams.get(name); }
  /** Only JSON is read. A form on another site cannot send that, so nobody else's page can act for a player. */
  private async body<T>(): Promise<T> {
    if (!/^application\/json\b/.test(this.req.headers.get('content-type') ?? '')) throw new Fail(400, 'bad-request');
    if (+(this.req.headers.get('content-length') ?? 0) > MAX_BODY * 4) throw new Fail(413, 'too-big');
    const text = await this.req.text();
    if (text.length > MAX_BODY) throw new Fail(413, 'too-big');
    let value: unknown;
    try { value = JSON.parse(text); } catch { /* refused below */ }
    if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new Fail(400, 'bad-request');
    return value as T;
  }

  private token(name = COOKIE): string | null { return new RegExp(`(?:^|;\\s*)${name}=([\\w-]{43})(?:;|$)`).exec(this.req.headers.get('cookie') ?? '')?.[1] ?? null; }
  private cookie(name: string, token: string, ms: number): string {
    const local = /^(localhost|127\.0\.0\.1)$/.test(new URL(this.req.url).hostname);
    return `${name}=${token}; Path=/api; Max-Age=${Math.floor(ms / 1000)}; HttpOnly; SameSite=Lax${local ? '' : '; Secure'}`;
  }
  private async session(): Promise<SessionRow | null> {
    const token = this.token();
    return token ? one<SessionRow>(this.db, `SELECT s.token_hash, s.player_id, s.seen_at, s.taken_by, s.taken_at, p.name, p.gm FROM sessions s JOIN players p ON p.id = s.player_id
      WHERE s.token_hash = ? AND s.ends_at > ? AND p.disabled = 0`, await fingerprint(token), this.now) : null;
  }
  private async signedIn(): Promise<SessionRow> {
    const s = await this.session();
    if (!s || s.taken_at) throw new Fail(401, 'signed-out');
    return s;
  }

  private async limit(key: string, most: number): Promise<void> {
    const g = await one<{ fails: number }>(this.db, 'SELECT fails FROM guard WHERE key = ? AND until > ?', key, this.now);
    if (g && g.fails >= most) throw new Fail(429, 'too-many');
  }
  private async wrong(key: string): Promise<void> {
    await this.db.run(`INSERT INTO guard (key, fails, until) VALUES (?, 1, ?) ON CONFLICT (key) DO UPDATE SET
      fails = CASE WHEN until > ? THEN fails + 1 ELSE 1 END, until = excluded.until`, key, this.now + WRONG_FOR, this.now);
  }

  /** "iPhone", "Android" …: enough to tell two devices of one person apart */
  private device(): string {
    const ua = this.req.headers.get('user-agent') ?? '';
    return DEVICES.find(([sign]) => ua.includes(sign))?.[1] ?? '';
  }
}

const isOrder = (o: unknown): o is Order => o === null || (typeof o === 'object' && typeof (o as { do?: unknown }).do === 'string');

/** Dice nobody can foresee: with Math.random the next results can be worked out from enough earlier ones. */
const pool = new Uint32Array(256);
let left = 0;
function luck(): number {
  if (left < 2) { crypto.getRandomValues(pool); left = pool.length; }
  return ((pool[--left] >>> 5) * 2 ** 26 + (pool[--left] >>> 6)) / 2 ** 53;
}
