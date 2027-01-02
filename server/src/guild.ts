import { type Db, one, type Statement } from './db.ts';
import { Fail } from './fail.ts';
import { TOLD, write } from './post.ts';
import type { GuildOrder, GuildSeen } from './wire.ts';
import { nothing, oneOf, type Read, shape, text, whole } from '../../src/app/core/actions/action';
import { GUILD_ASKS_MAX, GUILD_CHECKIN_EXP, GUILD_CRESTS, GUILD_FIRST_NOTICE, GUILD_MIN_FLOORS, GUILD_NOTICE_MAX } from '../../src/app/core/data/guild';
import type { GuildAsk, GuildFeedItem, GuildFeedKind, GuildListing, GuildMember, GuildRole } from '../../src/app/core/models/guild';
import { dayKey } from '../../src/app/core/rules/clock';
import { guildLevel, guildNameError, guildNameKey, guildSeats, joinBlocker, mayRemove, normalizeGuildName } from '../../src/app/core/rules/guild';

/**
 * Guilds: who belongs to which one stands in tables here, and the save of a player follows them whenever it is read (api.ts, `held`).
 * Whoever is changed by somebody else gets a new number on their save, so their open page fetches it again at its next look.
 */
const LISTED = 60, FEED = 20, FEED_KEPT = 50;

interface Mine { guild_id: string; role: GuildRole; name: string }
const mine = (db: Db, player: string): Promise<Mine | null> =>
  one<Mine>(db, "SELECT m.guild_id, m.role, COALESCE(t.name, '') AS name FROM guild_members m LEFT JOIN standings t ON t.player_id = m.player_id WHERE m.player_id = ?", player);
const nameOf = async (db: Db, player: string): Promise<string> => (await one<{ name: string }>(db, 'SELECT name FROM standings WHERE player_id = ?', player))?.name || 'ผู้เล่นใหม่';

const listing = (more = ''): string => `SELECT g.id, g.name, g.crest, g.rule, g.min_floor AS minFloor, g.exp, ${more}(SELECT COUNT(*) FROM guild_members m WHERE m.guild_id = g.id) AS members,
  COALESCE((SELECT t.name FROM guild_members m JOIN standings t ON t.player_id = m.player_id WHERE m.guild_id = g.id AND m.role = 'LEADER'), '') AS leader FROM guilds g`;
const listed = (db: Db, id: string): Promise<GuildListing | null> => one<GuildListing>(db, listing() + ' WHERE g.id = ?', id);

/** what the guild page shows to this player. `find` = a part of a name, or a number with or without # */
export async function seen(db: Db, player: string, now: number, find = ''): Promise<GuildSeen> {
  const me = await mine(db, player);
  if (!me) {
    const word = guildNameKey(find).replace(/^#/, '').slice(0, 40);   // no LIKE: Cloudflare ends its pattern after 50 bytes, that is 16 Thai letters
    const [list, asked] = await Promise.all([
      db.all<GuildListing>(`${listing()} WHERE ? = '' OR instr(g.name_key, ?) > 0 OR instr(g.id, ?) = 1 ORDER BY g.rule = 'CLOSED', g.rule = 'APPROVAL', g.exp DESC, g.created_at LIMIT ${LISTED}`, word, word, word),
      db.all<{ guild_id: string }>('SELECT guild_id FROM guild_asks WHERE player_id = ?', player),
    ]);
    return { guild: null, list, asked: asked.map(a => a.guild_id) };
  }
  const [g, people, asks, feed] = await Promise.all([
    one<GuildListing & { notice: string }>(db, listing('g.notice, ') + ' WHERE g.id = ?', me.guild_id),
    db.all<Omit<GuildMember, 'today'> & { day: string }>(`SELECT m.player_id AS id, COALESCE(t.name, '') AS name, COALESCE(t.look, '') AS look, m.role, COALESCE(t.power, 0) AS power, COALESCE(t.cleared, 0) AS cleared, m.points, m.day, COALESCE(p.seen_at, m.joined_at) AS seen
      FROM guild_members m JOIN players p ON p.id = m.player_id LEFT JOIN standings t ON t.player_id = m.player_id WHERE m.guild_id = ? ORDER BY m.role = 'LEADER' DESC, m.role = 'OFFICER' DESC, m.points DESC, m.joined_at`, me.guild_id),
    me.role === 'MEMBER' ? [] : db.all<GuildAsk>(`SELECT a.player_id AS id, COALESCE(t.name, '') AS name, COALESCE(t.look, '') AS look, COALESCE(t.power, 0) AS power, COALESCE(t.cleared, 0) AS cleared, a.asked_at AS at
      FROM guild_asks a LEFT JOIN standings t ON t.player_id = a.player_id WHERE a.guild_id = ? ORDER BY a.asked_at LIMIT 50`, me.guild_id),
    db.all<GuildFeedItem>('SELECT kind, text, at FROM guild_feed WHERE guild_id = ? ORDER BY id DESC LIMIT ?', me.guild_id, FEED),
  ]);
  const today = dayKey(now);
  return { guild: { ...g!, me: player, people: people.map(({ day, ...m }) => ({ ...m, today: day === today })), asks, feed }, list: [], asked: [] };
}

/** how many wait for an answer of this player */
export const asksFor = async (db: Db, player: string): Promise<number> =>
  (await one<{ n: number }>(db, "SELECT COUNT(*) AS n FROM guild_asks a JOIN guild_members m ON m.guild_id = a.guild_id WHERE m.player_id = ? AND m.role <> 'MEMBER'", player))!.n;

// ---------------------------------------------------------------- what players do
const who = shape({ id: text() }), rules = { crest: whole(0, GUILD_CRESTS.length - 1), rule: oneOf('OPEN', 'APPROVAL', 'CLOSED'), minFloor: oneOf(...GUILD_MIN_FLOORS) };
const notice: Read<string> = v => text(GUILD_NOTICE_MAX)(typeof v === 'string' ? v.normalize('NFC').replace(/[^\P{C}\n]/gu, '').replace(/\n{3,}/g, '\n\n').trim() : v);
const READ: { [K in GuildOrder['do']]: Read<object> } = {
  found: shape({ name: text(), ...rules }), join: who, unask: who, leave: nothing, accept: who, decline: who, remove: who, lead: who,
  role: shape({ id: text(), role: oneOf('OFFICER', 'MEMBER') }), edit: shape({ notice, ...rules }),
};

const say = (guild: string, kind: GuildFeedKind, line: string, now: number): Statement => ({ sql: 'INSERT INTO guild_feed (guild_id, kind, text, at) VALUES (?, ?, ?, ?)', args: [guild, kind, line, now] });
/** the save of somebody reads different from now on */
const fetchAgain = (player: string): Statement => ({ sql: 'UPDATE saves SET rev = rev + 1 WHERE player_id = ?', args: [player] });
const forgetAsks = (player: string): Statement => ({ sql: 'DELETE FROM guild_asks WHERE player_id = ?', args: [player] });
const POST_OFFICE = 'สภาเกาะลอยฟ้า';

export async function obey(db: Db, player: string, raw: unknown, now: number): Promise<void> {
  const name = (raw as { do?: unknown }).do;
  if (typeof name !== 'string' || !Object.hasOwn(READ, name)) throw new Fail(400, 'bad-request');
  let o: GuildOrder;
  try { o = { do: name, ...READ[name as GuildOrder['do']](raw) } as GuildOrder; } catch { throw new Fail(400, 'bad-request'); }
  const me = await mine(db, player);
  if (o.do === 'found' || o.do === 'join' || o.do === 'unask') {
    if (o.do === 'unask') { await db.run('DELETE FROM guild_asks WHERE player_id = ? AND guild_id = ?', player, o.id); return; }
    if (me) throw new Fail(409, 'not-allowed');
    return o.do === 'found' ? found(db, player, o, now) : join(db, player, o.id, now);
  }
  if (!me) throw new Fail(409, 'not-allowed');
  if (o.do === 'leave') return leave(db, player, me, now);
  if (o.do === 'accept' || o.do === 'decline') {
    if (me.role === 'MEMBER') throw new Fail(403, 'not-allowed');
    return answer(db, me, o.id, o.do === 'accept', now);
  }
  if (o.do === 'edit') {
    if (me.role !== 'LEADER') throw new Fail(403, 'not-allowed');
    await db.batch([
      { sql: 'UPDATE guilds SET notice = ?, crest = ?, rule = ?, min_floor = ? WHERE id = ?', args: [o.notice, o.crest, o.rule, o.minFloor, me.guild_id] },
      { sql: 'UPDATE saves SET rev = rev + 1 WHERE player_id IN (SELECT player_id FROM guild_members WHERE guild_id = ?)', args: [me.guild_id] },
    ]);
    return;
  }
  const them = o.id === player ? null : await mine(db, o.id);
  if (!them || them.guild_id !== me.guild_id) throw new Fail(404, 'gone');
  if (o.do === 'remove') {
    if (!mayRemove(me.role, them.role)) throw new Fail(403, 'not-allowed');
    const g = (await listed(db, me.guild_id))!;
    await db.batch([{ sql: 'DELETE FROM guild_members WHERE player_id = ? AND guild_id = ?', args: [o.id, me.guild_id] }, say(me.guild_id, 'leave', `${them.name} ออกจากกิลด์`, now), fetchAgain(o.id),
      write(o.id, now, 30, { kind: 'system', from: POST_OFFICE, title: `ออกจากกิลด์ ${g.name} แล้ว`, body: [`หัวหน้าของกิลด์ ${g.name} นำเกาะของท่านออกจากกิลด์ เลือกกิลด์ใหม่หรือก่อตั้งเองได้ทุกเมื่อ`] }), TOLD]);
    return;
  }
  if (me.role !== 'LEADER') throw new Fail(403, 'not-allowed');
  const set = (id: string, role: GuildRole): Statement => ({ sql: 'UPDATE guild_members SET role = ? WHERE player_id = ? AND guild_id = ?', args: [role, id, me.guild_id] });
  if (o.do === 'lead') await db.batch([set(player, 'OFFICER'), set(o.id, 'LEADER'), say(me.guild_id, 'role', `${them.name} ได้เป็นหัวกิลด์`, now), fetchAgain(player), fetchAgain(o.id)]);
  else if (o.do === 'role' && o.role !== them.role) await db.batch([set(o.id, o.role), say(me.guild_id, 'role', o.role === 'OFFICER' ? `${them.name} ได้เป็นรองหัวกิลด์` : `${them.name} กลับมาเป็นสมาชิก`, now), fetchAgain(o.id)]);
}

async function found(db: Db, player: string, o: GuildOrder & { do: 'found' }, now: number): Promise<void> {
  if (guildNameError(o.name)) throw new Fail(400, 'bad-request');
  const name = normalizeGuildName(o.name), key = guildNameKey(name), by = await nameOf(db, player);
  for (let i = 0; i < 6; i++) {
    if (await one(db, 'SELECT 1 AS yes FROM guilds WHERE name_key = ?', key)) throw new Fail(409, 'name-taken');
    const id = String(10000 + crypto.getRandomValues(new Uint32Array(1))[0] % 90000);
    if (await one(db, 'SELECT 1 AS yes FROM guilds WHERE id = ?', id)) continue;
    await db.batch([
      { sql: 'INSERT INTO guilds (id, name, name_key, crest, rule, min_floor, notice, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', args: [id, name, key, o.crest, o.rule, o.minFloor, GUILD_FIRST_NOTICE, now] },
      { sql: "INSERT INTO guild_members (player_id, guild_id, role, joined_at) VALUES (?, ?, 'LEADER', ?)", args: [player, id, now] },
      forgetAsks(player), say(id, 'found', `${by} ก่อตั้งกิลด์ ${name}`, now), fetchAgain(player),
    ]);
    return;
  }
  throw new Fail(503, 'server');
}

/** one statement, so the last seat is given once */
const enter = async (db: Db, player: string, g: GuildListing, now: number): Promise<void> => {
  if (!(await db.run(`INSERT INTO guild_members (player_id, guild_id, role, joined_at) SELECT ?, id, 'MEMBER', ? FROM guilds WHERE id = ? AND (SELECT COUNT(*) FROM guild_members WHERE guild_id = ?) < ? ON CONFLICT (player_id) DO NOTHING`, player, now, g.id, g.id, guildSeats(g.exp)))) throw new Fail(409, 'full');
};

async function join(db: Db, player: string, id: string, now: number): Promise<void> {
  const g = await listed(db, id);
  if (!g) throw new Fail(404, 'gone');
  const cleared = (await one<{ cleared: number }>(db, 'SELECT cleared FROM saves WHERE player_id = ?', player))?.cleared ?? 0;
  if (g.members >= guildSeats(g.exp)) throw new Fail(409, 'full');
  if (joinBlocker(g, cleared)) throw new Fail(403, 'not-allowed');
  if (g.rule === 'APPROVAL') {
    if (!(await db.run('INSERT INTO guild_asks (player_id, guild_id, asked_at) SELECT ?, ?, ? WHERE (SELECT COUNT(*) FROM guild_asks WHERE player_id = ? AND guild_id <> ?) < ? ON CONFLICT (player_id, guild_id) DO UPDATE SET asked_at = asked_at', player, id, now, player, id, GUILD_ASKS_MAX))) throw new Fail(409, 'too-many');
    return;
  }
  await enter(db, player, g, now);
  await db.batch([forgetAsks(player), say(id, 'join', `${await nameOf(db, player)} เข้าร่วมกิลด์`, now), fetchAgain(player)]);
}

async function answer(db: Db, me: Mine, asker: string, yes: boolean, now: number): Promise<void> {
  if (!(await one(db, 'SELECT 1 AS yes FROM guild_asks WHERE player_id = ? AND guild_id = ?', asker, me.guild_id))) throw new Fail(404, 'gone');
  if (!yes) { await db.run('DELETE FROM guild_asks WHERE player_id = ? AND guild_id = ?', asker, me.guild_id); return; }
  const g = (await listed(db, me.guild_id))!;
  await enter(db, asker, g, now);
  await db.batch([forgetAsks(asker), say(g.id, 'join', `${await nameOf(db, asker)} เข้าร่วมกิลด์`, now), fetchAgain(asker),
    write(asker, now, 30, { kind: 'system', from: g.name, title: `ยินดีต้อนรับสู่กิลด์ ${g.name}`, body: [`${me.name} อนุมัติคำขอเข้ากิลด์แล้ว เปิดหน้ากิลด์เพื่อเช็กอินรับเหรียญของวันนี้ได้เลย`] }), TOLD]);
}

/** When the leader goes, the officer who is there longest leads, or else the member. The last one closes the door. */
async function leave(db: Db, player: string, me: Mine, now: number): Promise<void> {
  const next = await one<{ player_id: string; role: GuildRole; name: string }>(db, `SELECT m.player_id, m.role, COALESCE(t.name, '') AS name FROM guild_members m LEFT JOIN standings t ON t.player_id = m.player_id
    WHERE m.guild_id = ? AND m.player_id <> ? ORDER BY m.role = 'LEADER' DESC, m.role = 'OFFICER' DESC, m.joined_at, m.player_id LIMIT 1`, me.guild_id, player);
  const go: Statement[] = [{ sql: 'DELETE FROM guild_members WHERE player_id = ?', args: [player] }, fetchAgain(player)];
  if (!next) await db.batch([...go, ...['guild_asks', 'guild_feed'].map(t => ({ sql: `DELETE FROM ${t} WHERE guild_id = ?`, args: [me.guild_id] })), { sql: 'DELETE FROM guilds WHERE id = ?', args: [me.guild_id] }]);
  else await db.batch([...go, say(me.guild_id, 'leave', `${me.name} ออกจากกิลด์`, now),
    ...(next.role === 'LEADER' ? [] : [{ sql: "UPDATE guild_members SET role = 'LEADER' WHERE player_id = ?", args: [next.player_id] }, say(me.guild_id, 'role', `${next.name} ได้เป็นหัวกิลด์`, now), fetchAgain(next.player_id)])]);
}

/** a member checked in: the guild grows with it. Once a day for each, whatever a save says */
export async function checkedIn(db: Db, player: string, guild: string, now: number): Promise<void> {
  const day = dayKey(now);
  if (!(await db.run('UPDATE guild_members SET points = points + ?, day = ? WHERE player_id = ? AND guild_id = ? AND day <> ?', GUILD_CHECKIN_EXP, day, player, guild, day))) return;
  await db.run('UPDATE guilds SET exp = exp + ? WHERE id = ?', GUILD_CHECKIN_EXP, guild);
  const exp = (await one<{ exp: number }>(db, 'SELECT exp FROM guilds WHERE id = ?', guild))?.exp ?? 0, { level } = guildLevel(exp);
  await db.batch([...(level > guildLevel(exp - GUILD_CHECKIN_EXP).level ? [say(guild, 'up', `กิลด์ขึ้นเป็นเลเวล ${level} รับสมาชิกได้ ${guildSeats(exp)} คน`, now)] : []),
    { sql: 'DELETE FROM guild_feed WHERE guild_id = ? AND id <= (SELECT id FROM guild_feed WHERE guild_id = ? ORDER BY id DESC LIMIT 1 OFFSET ?)', args: [guild, guild, FEED_KEPT] }]);
}
