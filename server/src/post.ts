import { type Db, one, type Statement } from './db.ts';
import { Fail } from './fail.ts';
import type { AdminLetter, AdminPost, NewLetter, NewNotice, Post } from './wire.ts';
import { flag, list, maybe, oneOf, type Read, shape, text, Unreadable, whole } from '../../src/app/core/actions/action';
import { ITEMS } from '../../src/app/core/data/economy';
import type { Announcement, MailDef } from '../../src/app/core/models/mail';

/** Letters and notices: one table, read by every page that is told that something changed (`Me.post`). What a player did with them stands in their save. */
const DAY = 86_400_000;
/** as many as a mailbox shows */
const LETTERS = 100, NOTICES = 50;
/** a letter that ended is kept for a while, so the admin can look it up */
const KEPT = 60 * DAY;

/** letter, notice: written by the admin. note: a letter the game itself wrote */
interface Row { id: string; kind: 'letter' | 'note' | 'notice'; sent_at: number; ends_at: number | null; body: string }
const iso = (at: number): string => new Date(at).toISOString();
const letter = (r: Row): MailDef => ({ ...(JSON.parse(r.body) as Omit<MailDef, 'id' | 'sentAt'>), id: r.id, sentAt: iso(r.sent_at), ...(r.ends_at ? { expiresAt: iso(r.ends_at) } : {}) });
const notice = (r: Row): Announcement => ({ ...(JSON.parse(r.body) as Omit<Announcement, 'id' | 'date'>), id: r.id, date: iso(r.sent_at) });
/** every open page looks again */
export const TOLD: Statement = { sql: "UPDATE marks SET n = n + 1 WHERE key = 'post'" };
export const postRev = async (db: Db): Promise<number> => (await one<{ n: number }>(db, "SELECT n FROM marks WHERE key = 'post'"))!.n;

export async function postFor(db: Db, player: string, now: number): Promise<Post> {
  const rev = await postRev(db), get = (notices: number, most: number) => db.all<Row>("SELECT id, kind, sent_at, ends_at, body FROM post WHERE (kind = 'notice') = ? AND (player_id IS NULL OR player_id = ?) AND (ends_at IS NULL OR ends_at > ?) ORDER BY sent_at DESC, id LIMIT ?", notices, player, now, most);
  const [letters, notices] = await Promise.all([get(0, LETTERS), get(1, NOTICES)]);
  return { rev, letters: letters.map(letter), notices: notices.map(notice) };
}

/** a letter of the game itself to one player */
export const write = (player: string, now: number, days: number, l: Omit<MailDef, 'id' | 'sentAt' | 'rewards'>): Statement =>
  ({ sql: "INSERT INTO post (id, kind, player_id, sent_at, ends_at, body) VALUES (?, 'note', ?, ?, ?, ?)", args: [crypto.randomUUID(), player, now, now + days * DAY, JSON.stringify({ ...l, rewards: [] })] });

// ---------------------------------------------------------------- the admin page
const words = (most: number, least = 1): Read<string> => v => {
  const s = typeof v === 'string' ? v.normalize('NFC').replace(/[\p{Cc}\p{Cf}]/gu, ' ').trim() : '';
  if (s.length < least || s.length > most) throw new Unreadable();
  return s;
};
const thing: Read<string> = v => { const id = text()(v); if (id !== 'gems' && id !== 'gold' && !ITEMS[id]) throw new Unreadable(); return id; };
const LETTER: Read<NewLetter> = shape({ kind: oneOf('letter'), player: v => maybe(text())(v) ?? null, days: v => maybe(whole(1, 365))(v) ?? null, type: oneOf('system', 'event', 'compensation', 'letter'),
  from: words(40), title: words(80), body: list(words(1000), 30), rewards: list(shape({ id: thing, count: whole(1, 10_000_000) }), 8) });
const NOTICE: Read<NewNotice> = shape({ kind: oneOf('notice'), type: oneOf('patch', 'fix', 'emergency'), title: words(100), summary: words(400), version: words(12, 0), pinned: flag,
  facts: list(shape({ label: words(30), value: words(120) }), 6), sections: list(shape({ heading: words(80), lines: list(words(400), 30) }), 12) });
function read<T>(r: Read<T>, raw: unknown): T { try { return r(raw); } catch { throw new Fail(400, 'bad-request'); } }
const noticeBody = (n: NewNotice): string => JSON.stringify({ kind: n.type, title: n.title, summary: n.summary, sections: n.sections, pinned: n.pinned || undefined, version: n.version || undefined, facts: n.facts.length ? n.facts : undefined } satisfies Omit<Announcement, 'id' | 'date'>);

export async function send(db: Db, raw: unknown, now: number): Promise<void> {
  const id = crypto.randomUUID(), put = (kind: string, player: string | null, ends: number | null, body: string) => db.batch([
    { sql: 'INSERT INTO post (id, kind, player_id, sent_at, ends_at, body) VALUES (?, ?, ?, ?, ?, ?)', args: [id, kind, player, now, ends, body] },
    { sql: 'DELETE FROM post WHERE ends_at < ?', args: [now - KEPT] }, TOLD,
  ]);
  if ((raw as { kind?: unknown }).kind === 'notice') return put('notice', null, null, noticeBody(read(NOTICE, raw)));
  const l = read(LETTER, raw);
  if (!l.body.length || new Set(l.rewards.map(r => r.id)).size < l.rewards.length) throw new Fail(400, 'bad-request');
  if (l.player && !(await one(db, 'SELECT 1 AS yes FROM players WHERE id = ?', l.player))) throw new Fail(404, 'not-found');
  await put('letter', l.player, l.days && now + l.days * DAY, JSON.stringify({ kind: l.type, from: l.from, title: l.title, body: l.body, rewards: l.rewards } satisfies Omit<MailDef, 'id' | 'sentAt'>));
}

/** A notice can be written again: it keeps its date, and who has read it is not told once more. A letter that is out stays as it is. */
export async function rewrite(db: Db, id: string, raw: unknown): Promise<void> {
  if (!(await db.run("UPDATE post SET body = ? WHERE id = ? AND kind = 'notice'", noticeBody(read(NOTICE, raw)), id))) throw new Fail(404, 'not-found');
  await db.batch([TOLD]);
}

/** gone from every mailbox. What was taken out of it stays taken */
export async function takeBack(db: Db, id: string): Promise<void> {
  if (!(await db.run('DELETE FROM post WHERE id = ?', id))) throw new Fail(404, 'not-found');
  await db.batch([TOLD]);
}

export async function posted(db: Db): Promise<AdminPost> {
  const rows = await db.all<Row & { to_name: string | null }>('SELECT o.id, o.kind, o.sent_at, o.ends_at, o.body, p.name AS to_name FROM post o LEFT JOIN players p ON p.id = o.player_id WHERE o.kind <> \'note\' ORDER BY o.sent_at DESC, o.id LIMIT 200');
  const taken = new Map((await db.all<{ id: string; n: number }>("SELECT c.value AS id, COUNT(*) AS n FROM saves s, json_each(s.envelope, '$.state.mail.claimed') c GROUP BY c.value")).map(r => [r.id, r.n]));
  return { letters: rows.filter(r => r.kind === 'letter').map((r): AdminLetter => ({ ...letter(r), to: r.to_name, taken: taken.get(r.id) ?? 0 })), notices: rows.filter(r => r.kind === 'notice').map(notice) };
}
