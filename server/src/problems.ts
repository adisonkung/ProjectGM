import { fingerprint } from './codes.ts';
import { type Db, one } from './db.ts';
import { Fail } from './fail.ts';
import type { AdminFault, AdminProblems, AdminReport, Fault, Place, Report, Topic } from './wire.ts';
import { list, oneOf, type Read, shape, Unreadable } from '../../src/app/core/actions/action';

/** What went wrong in somebody's game: what they write about it, and the errors their page noticed by itself. Both end on the admin page. */
const HOUR = 3_600_000, DAY = 24 * HOUR;
/** what one player can send in an hour */
const PER_HOUR = 20;
/** reports that were looked after stay that long; errors nobody met for that long go too */
const KEPT = 60 * DAY;
/** different errors that are kept, the latest ones. A page that went mad cannot fill the database */
const FAULTS = 200;
const SHOWN = 200;

/** Words from a stranger. What is too long is cut, not refused: half an error is better than none */
const words = (most: number, least = 0): Read<string> => v => {
  const s = typeof v === 'string' ? v.normalize('NFC').replace(/[^\P{C}\n]/gu, ' ').trim().slice(0, most) : '';
  if (s.length < least) throw new Unreadable();
  return s;
};
const PLACE: Read<Place> = shape({ page: words(200), version: words(40), screen: words(60), device: words(300) });
const REPORT: Read<Report> = shape({ topic: oneOf('bug', 'stuck', 'look', 'idea'), text: words(1000, 3), place: PLACE, faults: list(words(300), 5) });
const FAULT: Read<Fault> = shape({ message: words(500, 1), stack: words(3000), place: PLACE });
function read<T>(r: Read<T>, raw: unknown): T { try { return r(raw); } catch { throw new Fail(400, 'bad-request'); } }

export async function takeReport(db: Db, player: string, raw: unknown, now: number): Promise<void> {
  const r = read(REPORT, raw);
  if ((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM reports WHERE player_id = ? AND at > ?', player, now - HOUR))!.n >= PER_HOUR) throw new Fail(429, 'too-many');
  await db.batch([
    { sql: 'INSERT INTO reports (player_id, at, topic, text, place) VALUES (?, ?, ?, ?, ?)', args: [player, now, r.topic, r.text, JSON.stringify({ ...r.place, faults: r.faults })] },
    { sql: 'DELETE FROM reports WHERE done = 1 AND at < ?', args: [now - KEPT] },
  ]);
}

/** the same error in the same version of the game is one row */
export async function noteFault(db: Db, player: string | null, raw: unknown, now: number): Promise<void> {
  const f = read(FAULT, raw), key = await fingerprint([f.place.version, f.message, f.stack.split('\n').find(l => /:\d+:\d+/.test(l)) ?? ''].join('|'));
  await db.batch([
    { sql: `INSERT INTO faults (key, message, stack, place, first_at, last_at) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (key) DO UPDATE SET times = times + 1, last_at = excluded.last_at, place = excluded.place, stack = excluded.stack`, args: [key, f.message, f.stack, JSON.stringify(f.place), now, now] },
    ...(player ? [{ sql: 'INSERT OR IGNORE INTO fault_players (fault_id, player_id) SELECT id, ? FROM faults WHERE key = ?', args: [player, key] }] : []),
    { sql: 'DELETE FROM faults WHERE last_at < ? OR id IN (SELECT id FROM faults ORDER BY last_at DESC LIMIT -1 OFFSET ?)', args: [now - KEPT, FAULTS] },
    { sql: 'DELETE FROM fault_players WHERE fault_id NOT IN (SELECT id FROM faults)' },
  ]);
}

// ---------------------------------------------------------------- the admin page
export const OPEN_PROBLEMS = '((SELECT COUNT(*) FROM reports WHERE done = 0) + (SELECT COUNT(*) FROM faults))';

/** what is open first, then the latest ones that are done */
export async function problems(db: Db): Promise<AdminProblems> {
  type ReportRow = { id: number; player_id: string; name: string; island: string | null; cleared: number | null; topic: Topic; text: string; at: number; place: string; done: number };
  type FaultRow = { id: number; message: string; stack: string; place: string; times: number; first_at: number; last_at: number };
  const [reports, faults, met] = await Promise.all([
    db.all<ReportRow>('SELECT r.id, r.player_id, p.name, s.island, s.cleared, r.topic, r.text, r.at, r.place, r.done FROM reports r JOIN players p ON p.id = r.player_id LEFT JOIN saves s ON s.player_id = r.player_id ORDER BY r.done, r.id DESC LIMIT ?', SHOWN),
    db.all<FaultRow>('SELECT id, message, stack, place, times, first_at, last_at FROM faults ORDER BY last_at DESC LIMIT ?', SHOWN),
    db.all<{ fault_id: number; name: string }>('SELECT f.fault_id, p.name FROM fault_players f JOIN players p ON p.id = f.player_id ORDER BY p.name'),
  ]);
  return {
    reports: reports.map((r): AdminReport => { const { faults, ...place } = JSON.parse(r.place) as Place & { faults: string[] }; return { id: r.id, player: r.player_id, name: r.name, island: r.island ?? '', cleared: r.cleared ?? 0, topic: r.topic, text: r.text, at: r.at, place, faults, done: !!r.done }; }),
    faults: faults.map((f): AdminFault => { const names = met.filter(m => m.fault_id === f.id).map(m => m.name); return { id: f.id, message: f.message, stack: f.stack, place: JSON.parse(f.place) as Place, times: f.times, players: names.length, names: names.slice(0, 5), firstAt: f.first_at, lastAt: f.last_at }; }),
  };
}

export async function closeReport(db: Db, id: number, raw: unknown): Promise<void> {
  const done = (raw as { done?: unknown }).done;
  if (typeof done !== 'boolean') throw new Fail(400, 'bad-request');
  if (!(await db.run('UPDATE reports SET done = ? WHERE id = ?', +done, id))) throw new Fail(404, 'not-found');
}

export async function dropFault(db: Db, id: number): Promise<void> {
  if (!(await db.run('DELETE FROM faults WHERE id = ?', id))) throw new Fail(404, 'not-found');
  await db.run('DELETE FROM fault_players WHERE fault_id = ?', id);
}
