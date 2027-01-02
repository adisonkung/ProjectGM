import { type Db, one } from './db.ts';
import { Fail } from './fail.ts';
import type { AdminChat, AdminLine, Chat, ChatCard, ChatFound, ChatLine, ChatMarks, ChatOrder, ChatPeople, ChatPerson, ChatRoom } from './wire.ts';
import { type Read, shape, text, whole } from '../../src/app/core/actions/action';
import { CHAT_MAX } from '../../src/app/core/data/chat';
import { chatText } from '../../src/app/core/rules/chat';

/**
 * What players say to each other. Pages ask for the lines after the last one they have: a few times a minute while the chat is open, and
 * with their usual look at `/api/me` otherwise. That runs anywhere. Should the chat ever need to be faster, only this way in and out changes.
 */
const SHOWN = 50, KEPT = 500, MINUTE = 60_000;
/** nobody says more than this, all rooms together */
const GAP = 1200, A_MINUTE = 15;

/** What a room is called in the table. `to` = the other one, when two talk alone */
interface Place { room: string; to: string | null }
const PRIVATE = /^@([0-9a-f-]{36})$/;
const pair = (a: string, b: string): string => 'p:' + [a, b].sort().join('|');
/** null = this player has no such room (no guild) */
async function placeOf(db: Db, player: string, room: ChatRoom): Promise<Place | null> {
  const to = PRIVATE.exec(room)?.[1];
  if (to) {
    if (to === player || !(await one(db, "SELECT 1 AS yes FROM players p JOIN standings t ON t.player_id = p.id WHERE p.id = ? AND t.name <> ''", to))) throw new Fail(404, 'gone');
    return { room: pair(player, to), to };
  }
  if (room !== 'guild') return { room, to: null };
  const g = await one<{ guild_id: string }>(db, 'SELECT guild_id FROM guild_members WHERE player_id = ?', player);
  return g && { room: 'g:' + g.guild_id, to: null };
}

/** nothing of somebody they do not want to hear. Needs the player as an argument */
const HEARD = 'NOT EXISTS (SELECT 1 FROM chat_blocks b WHERE b.player_id = ? AND b.other_id = c.player_id)';
const lastOf = (room: string): string => `COALESCE((SELECT id FROM chat WHERE room = ${room} AND gone = 0 ORDER BY id DESC LIMIT 1), 0)`;
const TALKS = 'FROM chat_talks t WHERE t.player_id = ? AND NOT EXISTS (SELECT 1 FROM chat_blocks b WHERE b.player_id = t.player_id AND b.other_id = t.other_id)';
/** `ChatMarks` as columns of a query, for the signs on every page: a few lookups, never a walk through the lines. Needs the player `MARKS_ASK` times */
export const MARKS_ASK = 3;
export const MARKS = `${lastOf("'world'")} AS world, ${lastOf("'recruit'")} AS recruit, ${lastOf("(SELECT 'g:' || guild_id FROM guild_members WHERE player_id = ?)")} AS guild,
  (SELECT COALESCE(MAX(t.heard_id), 0) ${TALKS}) AS people, (SELECT COUNT(*) ${TALKS} AND t.heard_id > t.seen_id) AS waiting`;
export const marksOf = ({ world, guild, recruit, people, waiting }: ChatMarks): ChatMarks => ({ world, guild, recruit, people, waiting });

const PERSON = "COALESCE(t.name, '') AS name, COALESCE(t.look, '') AS look, COALESCE(g.name, '') AS guild";
const whose = (id: string): string => `LEFT JOIN standings t ON t.player_id = ${id} LEFT JOIN guild_members m ON m.player_id = ${id} LEFT JOIN guilds g ON g.id = m.guild_id`;
interface Row extends Omit<ChatLine, 'me' | 'card'> { guild_id: string | null }

export async function chat(db: Db, player: string, room: ChatRoom, after: number, now: number): Promise<Chat> {
  const place = await placeOf(db, player, room);
  const [lines, gone, me] = await Promise.all([
    place ? db.all<Row>(`SELECT * FROM (SELECT c.id, c.player_id AS who, ${PERSON}, m.role, c.text, c.at, g.id AS guild_id FROM chat c ${whose('c.player_id')}
      WHERE c.room = ? AND c.id > ? AND c.gone = 0 AND ${HEARD} ORDER BY c.id DESC LIMIT ?) ORDER BY id`, place.room, after, player, SHOWN) : [],
    place && after ? db.all<{ id: number }>('SELECT id FROM chat WHERE room = ? AND gone = 1 AND id <= ? ORDER BY id DESC LIMIT 100', place.room, after) : [],
    one<ChatMarks & { muted_until: number | null }>(db, `SELECT (SELECT muted_until FROM players WHERE id = ?) AS muted_until, ${MARKS}`, player, ...Array<string>(MARKS_ASK).fill(player)),
  ]);
  const guilds = new Map<string, ChatCard>(), ids = room === 'recruit' ? [...new Set(lines.flatMap(l => l.guild_id ?? []))] : [];
  if (ids.length) for (const g of await db.all<ChatCard>(`SELECT g.id, g.name, g.crest, g.exp, g.rule, g.min_floor AS minFloor, (SELECT COUNT(*) FROM guild_members m WHERE m.guild_id = g.id) AS members FROM guilds g WHERE g.id IN (${ids.map(() => '?').join(', ')})`, ...ids)) guilds.set(g.id, g);
  const marks = marksOf(me!);
  // who has the room open has read it
  if (place?.to && lines.some(l => l.who !== player) && await db.run('UPDATE chat_talks SET seen_id = heard_id WHERE player_id = ? AND other_id = ? AND seen_id < heard_id', player, place.to)) marks.waiting--;
  return {
    lines: lines.map(({ guild_id, ...l }) => ({ ...l, me: l.who === player, ...(guild_id && guilds.has(guild_id) ? { card: guilds.get(guild_id)! } : {}) })),
    gone: gone.map(g => g.id), mutedUntil: me!.muted_until && me!.muted_until > now ? me!.muted_until : null, marks,
  };
}

// ---------------------------------------------------------------- two alone
export async function people(db: Db, player: string): Promise<ChatPeople> {
  const [rows, blocked] = await Promise.all([
    db.all<ChatPerson & { text: string; me: number; at: number; fresh: number }>(`SELECT k.other_id AS who, ${PERSON}, CASE WHEN c.gone = 0 THEN c.text ELSE '' END AS text, c.player_id = k.player_id AS me, c.at, k.heard_id > k.seen_id AS fresh
      FROM chat_talks k JOIN chat c ON c.id = k.last_id ${whose('k.other_id')}
      WHERE k.player_id = ? AND NOT EXISTS (SELECT 1 FROM chat_blocks b WHERE b.player_id = k.player_id AND b.other_id = k.other_id) ORDER BY k.last_id DESC LIMIT 40`, player),
    db.all<ChatPerson>(`SELECT b.other_id AS who, ${PERSON} FROM chat_blocks b ${whose('b.other_id')} WHERE b.player_id = ? ORDER BY t.name`, player),
  ]);
  return { people: rows.map(r => ({ ...r, me: !!r.me, fresh: !!r.fresh })), blocked };
}
/** whom they could write to: by a part of the name, or without one those of the guild and who spoke lately */
export async function find(db: Db, player: string, name: string): Promise<ChatFound> {
  const word = name.trim().slice(0, 40);
  const some = word ? 'instr(LOWER(t.name), LOWER(?)) > 0' : "(m.guild_id = (SELECT guild_id FROM guild_members WHERE player_id = ?) OR p.id IN (SELECT player_id FROM chat WHERE room IN ('world', 'recruit') AND gone = 0 ORDER BY id DESC LIMIT 100))";
  return { found: await db.all<ChatPerson>(`SELECT p.id AS who, ${PERSON} FROM players p ${whose('p.id')} WHERE p.disabled = 0 AND p.id <> ? AND t.name <> '' AND ${some}
    AND NOT EXISTS (SELECT 1 FROM chat_blocks b WHERE b.player_id = ? AND b.other_id = p.id) ORDER BY m.guild_id = (SELECT guild_id FROM guild_members WHERE player_id = ?) DESC, p.seen_at DESC LIMIT 24`, player, word || player, player, player) };
}

// ---------------------------------------------------------------- what players do
const room: Read<ChatRoom> = v => { if (v === 'world' || v === 'guild' || v === 'recruit' || (typeof v === 'string' && PRIVATE.test(v))) return v as ChatRoom; throw new Fail(400, 'bad-request'); };
const after = whole(0), who = shape({ who: text(40) }), READ: { [K in ChatOrder['do']]: Read<object> } = { say: shape({ room, text: text(CHAT_MAX * 4), after }), flag: shape({ room, id: whole(1), after }), block: who, unblock: who };
export const readRoom = (raw: string | null): ChatRoom => room(raw);
export const readAfter = (raw: string | null): number => (/^\d{1,15}$/.test(raw ?? '') ? +raw! : 0);

export async function speak(db: Db, player: string, raw: unknown, now: number): Promise<Chat | ChatPeople> {
  const name = (raw as { do?: unknown }).do;
  if (typeof name !== 'string' || !Object.hasOwn(READ, name)) throw new Fail(400, 'bad-request');
  let o: ChatOrder;
  try { o = { do: name, ...READ[name as ChatOrder['do']](raw) } as ChatOrder; } catch { throw new Fail(400, 'bad-request'); }
  if (o.do === 'block' || o.do === 'unblock') {
    if (o.do === 'unblock') await db.run('DELETE FROM chat_blocks WHERE player_id = ? AND other_id = ?', player, o.who);
    else if (o.who !== player) await db.run('INSERT INTO chat_blocks (player_id, other_id) SELECT ?, id FROM players WHERE id = ? ON CONFLICT (player_id, other_id) DO NOTHING', player, o.who);
    return people(db, player);
  }
  const place = await placeOf(db, player, o.room);
  if (!place) throw new Fail(409, 'not-allowed');
  if (o.do === 'flag') {
    if (!(await one(db, 'SELECT 1 AS yes FROM chat WHERE id = ? AND room = ? AND player_id <> ?', o.id, place.room, player))) throw new Fail(404, 'gone');
    await db.run('INSERT INTO chat_flags (line_id, player_id) VALUES (?, ?) ON CONFLICT (line_id, player_id) DO NOTHING', o.id, player);
  } else {
    const line = chatText(o.text);
    if (!line) throw new Fail(400, 'bad-request');
    const me = await one<{ muted_until: number | null; name: string; n: number; last: number; refused: number }>(db, `SELECT p.muted_until, COALESCE(t.name, '') AS name, (SELECT COUNT(*) FROM chat c WHERE c.player_id = p.id AND c.at > ?) AS n,
      (SELECT COALESCE(MAX(c.at), 0) FROM chat c WHERE c.player_id = p.id) AS last, EXISTS (SELECT 1 FROM chat_blocks b WHERE (b.player_id = ? AND b.other_id = p.id) OR (b.player_id = p.id AND b.other_id = ?)) OR EXISTS (SELECT 1 FROM players o WHERE o.id = ? AND o.disabled = 1) AS refused
      FROM players p LEFT JOIN standings t ON t.player_id = p.id WHERE p.id = ?`, now - MINUTE, place.to, place.to, place.to, player);
    if (me!.muted_until && me!.muted_until > now) throw new Fail(403, 'muted');
    if (!me!.name) throw new Fail(409, 'not-allowed');   // nobody speaks without the name of an island
    if (me!.refused) throw new Fail(403, 'refused');
    if (me!.n >= A_MINUTE || now - me!.last < GAP) throw new Fail(429, 'too-many');
    const last = '(SELECT MAX(id) FROM chat WHERE room = ?)';
    await db.batch([
      { sql: 'INSERT INTO chat (room, player_id, to_id, text, at) VALUES (?, ?, ?, ?, ?)', args: [place.room, player, place.to, line, now] },
      ...(place.to ? [
        { sql: `INSERT INTO chat_talks (player_id, other_id, last_id) VALUES (?, ?, ${last}) ON CONFLICT (player_id, other_id) DO UPDATE SET last_id = excluded.last_id`, args: [player, place.to, place.room] },
        { sql: `INSERT INTO chat_talks (player_id, other_id, last_id, heard_id) VALUES (?, ?, ${last}, ${last}) ON CONFLICT (player_id, other_id) DO UPDATE SET last_id = excluded.last_id, heard_id = excluded.heard_id`, args: [place.to, player, place.room, place.room] },
      ] : []),
    ]);
    if (now % 40 === 0) await db.batch([{ sql: 'DELETE FROM chat WHERE room = ? AND id <= (SELECT id FROM chat WHERE room = ? ORDER BY id DESC LIMIT 1 OFFSET ?)', args: [place.room, place.room, KEPT] }, { sql: 'DELETE FROM chat_flags WHERE line_id NOT IN (SELECT id FROM chat)' }]);
  }
  return chat(db, player, o.room, o.after, now);
}

// ---------------------------------------------------------------- the admin page
/** What two players say to each other alone is theirs: the admin reads only the lines one of them reported */
export async function chatted(db: Db, now: number): Promise<AdminChat> {
  const rows = await db.all<Omit<AdminLine, 'gone'> & { gone: number }>(`SELECT * FROM (SELECT c.id, c.player_id AS player, p.name, COALESCE(t.name, '') AS island,
      CASE WHEN c.to_id IS NOT NULL THEN 'ส่วนตัวถึง ' || COALESCE(o.name, '') WHEN c.room = 'world' THEN 'ห้องทุกคน' WHEN c.room = 'recruit' THEN 'ห้องหากิลด์' ELSE COALESCE('กิลด์ ' || g.name, 'กิลด์ที่ยุบแล้ว') END AS room, c.to_id, c.text, c.at, c.gone,
      (SELECT COUNT(*) FROM chat_flags f WHERE f.line_id = c.id) AS flags, CASE WHEN p.muted_until > ? THEN p.muted_until END AS mutedUntil
    FROM chat c JOIN players p ON p.id = c.player_id LEFT JOIN standings t ON t.player_id = c.player_id LEFT JOIN standings o ON o.player_id = c.to_id LEFT JOIN guilds g ON c.room = 'g:' || g.id)
    WHERE to_id IS NULL OR flags > 0 ORDER BY flags > 0 AND gone = 0 DESC, id DESC LIMIT 200`, now);
  return { lines: rows.map(({ to_id: _, ...r }: typeof rows[number] & { to_id?: string }) => ({ ...r, gone: !!r.gone })) };
}
export async function wipe(db: Db, id: number): Promise<void> { if (!(await db.run('UPDATE chat SET gone = 1 WHERE id = ?', id))) throw new Fail(404, 'not-found'); }
