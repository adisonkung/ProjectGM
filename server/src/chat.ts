import { type Db, one } from './db.ts';
import { Fail } from './fail.ts';
import type { AdminChat, AdminLine, Chat, ChatLine, ChatOrder, ChatRoom } from './wire.ts';
import { oneOf, type Read, shape, text, whole } from '../../src/app/core/actions/action';
import { CHAT_MAX } from '../../src/app/core/data/chat';
import { chatText } from '../../src/app/core/rules/chat';

/**
 * What players say to each other. Pages ask for the lines after the last one they have: a few times a minute while the chat is open, and
 * with their usual look at `/api/me` otherwise. That runs anywhere. Should the chat ever need to be faster, only this way in and out changes.
 */
const SHOWN = 50, KEPT = 500, MINUTE = 60_000;
/** nobody says more than this */
const GAP = 1200, A_MINUTE = 15;

/** the name of a room in the table. null = this player has none (no guild) */
async function roomOf(db: Db, player: string, room: ChatRoom): Promise<string | null> {
  if (room === 'world') return 'world';
  const g = await one<{ guild_id: string }>(db, 'SELECT guild_id FROM guild_members WHERE player_id = ?', player);
  return g && 'g:' + g.guild_id;
}
/** the last line of both rooms, for the sign on every page */
export const WORLD_LAST = "(SELECT COALESCE(MAX(id), 0) FROM chat WHERE room = 'world' AND gone = 0)";
export const GUILD_LAST = "(SELECT COALESCE(MAX(c.id), 0) FROM chat c JOIN guild_members m ON c.room = 'g:' || m.guild_id WHERE m.player_id = ? AND c.gone = 0)";

export async function chat(db: Db, player: string, room: ChatRoom, after: number, now: number): Promise<Chat> {
  const name = await roomOf(db, player, room);
  if (!name) return { lines: [], gone: [], mutedUntil: null };
  const [lines, gone, me] = await Promise.all([
    db.all<Omit<ChatLine, 'me'>>(`SELECT * FROM (SELECT c.id, c.player_id AS who, COALESCE(t.name, '') AS name, COALESCE(t.look, '') AS look, COALESCE(g.name, '') AS guild, m.role, c.text, c.at
      FROM chat c LEFT JOIN standings t ON t.player_id = c.player_id LEFT JOIN guild_members m ON m.player_id = c.player_id LEFT JOIN guilds g ON g.id = m.guild_id
      WHERE c.room = ? AND c.id > ? AND c.gone = 0 ORDER BY c.id DESC LIMIT ?) ORDER BY id`, name, after, SHOWN),
    after ? db.all<{ id: number }>('SELECT id FROM chat WHERE room = ? AND gone = 1 AND id <= ? ORDER BY id DESC LIMIT 100', name, after) : [],
    one<{ muted_until: number | null }>(db, 'SELECT muted_until FROM players WHERE id = ?', player),
  ]);
  return { lines: lines.map(l => ({ ...l, me: l.who === player })), gone: gone.map(g => g.id), mutedUntil: me?.muted_until && me.muted_until > now ? me.muted_until : null };
}

const room = oneOf('world', 'guild'), after = whole(0), READ: { [K in ChatOrder['do']]: Read<object> } = { say: shape({ room, text: text(CHAT_MAX * 4), after }), flag: shape({ room, id: whole(1), after }) };
export function readRoom(raw: string | null): ChatRoom { try { return room(raw); } catch { throw new Fail(400, 'bad-request'); } }
export const readAfter = (raw: string | null): number => (/^\d{1,15}$/.test(raw ?? '') ? +raw! : 0);

export async function speak(db: Db, player: string, raw: unknown, now: number): Promise<Chat> {
  const name = (raw as { do?: unknown }).do;
  if (typeof name !== 'string' || !Object.hasOwn(READ, name)) throw new Fail(400, 'bad-request');
  let o: ChatOrder;
  try { o = { do: name, ...READ[name as ChatOrder['do']](raw) } as ChatOrder; } catch { throw new Fail(400, 'bad-request'); }
  const where = await roomOf(db, player, o.room);
  if (!where) throw new Fail(409, 'not-allowed');
  if (o.do === 'flag') {
    if (!(await one(db, 'SELECT 1 AS yes FROM chat WHERE id = ? AND room = ? AND player_id <> ?', o.id, where, player))) throw new Fail(404, 'gone');
    await db.run('INSERT INTO chat_flags (line_id, player_id) VALUES (?, ?) ON CONFLICT (line_id, player_id) DO NOTHING', o.id, player);
  } else {
    const line = chatText(o.text);
    if (!line) throw new Fail(400, 'bad-request');
    const me = await one<{ muted_until: number | null; name: string; n: number; last: number }>(db, `SELECT p.muted_until, COALESCE(t.name, '') AS name, (SELECT COUNT(*) FROM chat c WHERE c.player_id = p.id AND c.at > ?) AS n,
      (SELECT COALESCE(MAX(c.at), 0) FROM chat c WHERE c.player_id = p.id) AS last FROM players p LEFT JOIN standings t ON t.player_id = p.id WHERE p.id = ?`, now - MINUTE, player);
    if (me!.muted_until && me!.muted_until > now) throw new Fail(403, 'muted');
    if (!me!.name) throw new Fail(409, 'not-allowed');   // nobody speaks without the name of an island
    if (me!.n >= A_MINUTE || now - me!.last < GAP) throw new Fail(429, 'too-many');
    await db.run('INSERT INTO chat (room, player_id, text, at) VALUES (?, ?, ?, ?)', where, player, line, now);
    if (now % 40 === 0) await db.batch([{ sql: 'DELETE FROM chat WHERE room = ? AND id <= (SELECT id FROM chat WHERE room = ? ORDER BY id DESC LIMIT 1 OFFSET ?)', args: [where, where, KEPT] }, { sql: 'DELETE FROM chat_flags WHERE line_id NOT IN (SELECT id FROM chat)' }]);
  }
  return chat(db, player, o.room, o.after, now);
}

// ---------------------------------------------------------------- the admin page
export async function chatted(db: Db, now: number): Promise<AdminChat> {
  const rows = await db.all<Omit<AdminLine, 'gone'> & { gone: number }>(`SELECT * FROM (SELECT c.id, c.player_id AS player, p.name, COALESCE(t.name, '') AS island, CASE WHEN c.room = 'world' THEN '' ELSE COALESCE(g.name, 'กิลด์ที่ยุบแล้ว') END AS room, c.text, c.at, c.gone,
      (SELECT COUNT(*) FROM chat_flags f WHERE f.line_id = c.id) AS flags, CASE WHEN p.muted_until > ? THEN p.muted_until END AS mutedUntil
    FROM chat c JOIN players p ON p.id = c.player_id LEFT JOIN standings t ON t.player_id = c.player_id LEFT JOIN guilds g ON c.room = 'g:' || g.id) ORDER BY flags > 0 AND gone = 0 DESC, id DESC LIMIT 200`, now);
  return { lines: rows.map(r => ({ ...r, gone: !!r.gone })) };
}
export async function wipe(db: Db, id: number): Promise<void> { if (!(await db.run('UPDATE chat SET gone = 1 WHERE id = ?', id))) throw new Fail(404, 'not-found'); }
