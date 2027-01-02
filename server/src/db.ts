/**
 * The only way the backend talks to its database: plain SQLite statements. Cloudflare D1 is SQLite, a file on a VPS is
 * SQLite, so the same statements and the same exported data work on both (db-d1.ts, db-file.ts).
 */
export type Value = string | number | null;
export interface Statement { sql: string; args?: Value[] }
export interface Db {
  all<T>(sql: string, ...args: Value[]): Promise<T[]>;
  /** rows that changed */
  run(sql: string, ...args: Value[]): Promise<number>;
  /** all or nothing */
  batch(list: Statement[]): Promise<void>;
}
export const one = async <T>(db: Db, sql: string, ...args: Value[]): Promise<T | null> => (await db.all<T>(sql, ...args))[0] ?? null;

/**
 * The shape of the database, step by step. A step that went out is never edited: a change is a new step at the end.
 * The backend brings its database up to date by itself, there is nothing to run by hand after a deployment.
 */
const STEPS: string[][] = [
  [
    `CREATE TABLE players (id TEXT PRIMARY KEY, name TEXT NOT NULL, code_hash TEXT NOT NULL UNIQUE, code_end TEXT NOT NULL,
      disabled INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL, seen_at INTEGER)`,
    `CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, player_id TEXT NOT NULL REFERENCES players(id), device TEXT NOT NULL,
      seen_at INTEGER NOT NULL, ends_at INTEGER NOT NULL)`,
    `CREATE INDEX sessions_player ON sessions(player_id)`,
    `CREATE TABLE saves (player_id TEXT PRIMARY KEY REFERENCES players(id), rev INTEGER NOT NULL, tag TEXT NOT NULL, envelope TEXT NOT NULL,
      bytes INTEGER NOT NULL, island TEXT NOT NULL, cleared INTEGER NOT NULL, heroes INTEGER NOT NULL, gems INTEGER NOT NULL,
      device TEXT NOT NULL, saved_at INTEGER NOT NULL)`,
    `CREATE TABLE guard (key TEXT PRIMARY KEY, fails INTEGER NOT NULL, until INTEGER NOT NULL)`,
  ],
  // one device at a time: a session that lost its place remembers to whom and when
  [
    `ALTER TABLE sessions ADD COLUMN taken_by TEXT`,
    `ALTER TABLE sessions ADD COLUMN taken_at INTEGER`,
    `DELETE FROM sessions WHERE rowid NOT IN (SELECT MAX(rowid) FROM sessions GROUP BY player_id)`,
  ],
  // the Google account of a player, as a fingerprint: it opens their game without the code
  [
    `ALTER TABLE players ADD COLUMN google_hash TEXT`,
    `CREATE UNIQUE INDEX players_google ON players(google_hash)`,
  ],
  // what the last sendings of a page were answered, for one that asks again because the answer got lost
  [`ALTER TABLE saves ADD COLUMN answers TEXT NOT NULL DEFAULT '[]'`],
  // what players see of each other: letters and notices, guilds, and the few things of a save that stand in lists
  [
    `CREATE TABLE marks (key TEXT PRIMARY KEY, n INTEGER NOT NULL)`,
    `INSERT INTO marks (key, n) VALUES ('post', 1)`,
    `CREATE TABLE post (id TEXT PRIMARY KEY, kind TEXT NOT NULL, player_id TEXT REFERENCES players(id), sent_at INTEGER NOT NULL, ends_at INTEGER, body TEXT NOT NULL)`,
    `CREATE INDEX post_player ON post(player_id)`,
    `CREATE TABLE guilds (id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE, crest INTEGER NOT NULL, rule TEXT NOT NULL,
      min_floor INTEGER NOT NULL, notice TEXT NOT NULL, exp INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)`,
    `CREATE TABLE guild_members (player_id TEXT PRIMARY KEY REFERENCES players(id), guild_id TEXT NOT NULL REFERENCES guilds(id), role TEXT NOT NULL,
      joined_at INTEGER NOT NULL, points INTEGER NOT NULL DEFAULT 0, day TEXT NOT NULL DEFAULT '')`,
    `CREATE INDEX guild_members_guild ON guild_members(guild_id)`,
    `CREATE TABLE guild_asks (player_id TEXT NOT NULL REFERENCES players(id), guild_id TEXT NOT NULL REFERENCES guilds(id), asked_at INTEGER NOT NULL, PRIMARY KEY (player_id, guild_id))`,
    `CREATE INDEX guild_asks_guild ON guild_asks(guild_id)`,
    `CREATE TABLE guild_feed (id INTEGER PRIMARY KEY, guild_id TEXT NOT NULL REFERENCES guilds(id), kind TEXT NOT NULL, text TEXT NOT NULL, at INTEGER NOT NULL)`,
    `CREATE INDEX guild_feed_guild ON guild_feed(guild_id, id)`,
    `CREATE TABLE standings (player_id TEXT PRIMARY KEY REFERENCES players(id), name TEXT NOT NULL, look TEXT NOT NULL, cleared INTEGER NOT NULL,
      nightmare INTEGER NOT NULL, power INTEGER NOT NULL, climbed_at INTEGER NOT NULL)`,
    // the power of a team comes with the next thing its player does
    `INSERT INTO standings (player_id, name, look, cleared, nightmare, power, climbed_at)
      SELECT player_id, island, '', cleared, COALESCE(json_extract(envelope, '$.state.nightmareCleared'), 0), 0, saved_at FROM saves`,
  ],
  // the arena (the team of a player comes with the next thing they do) and the chat
  [
    `INSERT INTO marks (key, n) VALUES ('arena', 0)`,
    `CREATE TABLE arena (player_id TEXT PRIMARY KEY REFERENCES players(id), points INTEGER NOT NULL, best INTEGER NOT NULL, fought INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0, losses INTEGER NOT NULL DEFAULT 0,
      day TEXT NOT NULL DEFAULT '', used INTEGER NOT NULL DEFAULT 0, foes TEXT NOT NULL DEFAULT '[]', team TEXT NOT NULL, power INTEGER NOT NULL, seen_at INTEGER NOT NULL DEFAULT 0)`,
    `CREATE TABLE arena_fights (id TEXT PRIMARY KEY, attacker TEXT NOT NULL REFERENCES players(id), defender TEXT REFERENCES players(id), guard TEXT NOT NULL, at INTEGER NOT NULL, ended_at INTEGER,
      least REAL NOT NULL, state TEXT NOT NULL, gain INTEGER NOT NULL, loss INTEGER NOT NULL, foe_gain INTEGER NOT NULL, foe_loss INTEGER NOT NULL,
      mine TEXT NOT NULL, mine_power INTEGER NOT NULL, theirs TEXT NOT NULL, theirs_power INTEGER NOT NULL, revenged INTEGER NOT NULL DEFAULT 0)`,
    `CREATE INDEX arena_fights_attacker ON arena_fights(attacker, at)`,
    `CREATE INDEX arena_fights_defender ON arena_fights(defender, at)`,
    `ALTER TABLE players ADD COLUMN muted_until INTEGER`,
    `CREATE TABLE chat (id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL, player_id TEXT NOT NULL REFERENCES players(id), to_id TEXT REFERENCES players(id), text TEXT NOT NULL, at INTEGER NOT NULL, gone INTEGER NOT NULL DEFAULT 0)`,
    `CREATE INDEX chat_room ON chat(room, id)`,
    `CREATE INDEX chat_player ON chat(player_id, at)`,
    // two who talk alone, once for each of them: the last line, the last one of the other, and up to where it was read
    `CREATE TABLE chat_talks (player_id TEXT NOT NULL REFERENCES players(id), other_id TEXT NOT NULL REFERENCES players(id), last_id INTEGER NOT NULL, heard_id INTEGER NOT NULL DEFAULT 0, seen_id INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (player_id, other_id))`,
    `CREATE TABLE chat_blocks (player_id TEXT NOT NULL, other_id TEXT NOT NULL, PRIMARY KEY (player_id, other_id))`,
    `CREATE TABLE chat_flags (line_id INTEGER NOT NULL, player_id TEXT NOT NULL, PRIMARY KEY (line_id, player_id))`,
  ],
  // who may open the test rooms, and what went wrong: what players write themselves, and the errors their pages notice (one row for each, however often)
  [
    `ALTER TABLE players ADD COLUMN gm INTEGER NOT NULL DEFAULT 0`,
    `CREATE TABLE reports (id INTEGER PRIMARY KEY AUTOINCREMENT, player_id TEXT NOT NULL REFERENCES players(id), at INTEGER NOT NULL, topic TEXT NOT NULL, text TEXT NOT NULL, place TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)`,
    `CREATE INDEX reports_open ON reports(done, id)`,
    `CREATE INDEX reports_player ON reports(player_id, at)`,
    `CREATE TABLE faults (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL UNIQUE, message TEXT NOT NULL, stack TEXT NOT NULL, place TEXT NOT NULL, times INTEGER NOT NULL DEFAULT 1, first_at INTEGER NOT NULL, last_at INTEGER NOT NULL)`,
    `CREATE INDEX faults_last ON faults(last_at)`,
    `CREATE TABLE fault_players (fault_id INTEGER NOT NULL, player_id TEXT NOT NULL, PRIMARY KEY (fault_id, player_id))`,
  ],
];

const ready = new WeakMap<Db, Promise<void>>();
/** once per database and start */
export function migrate(db: Db): Promise<void> {
  let run = ready.get(db);
  if (!run) ready.set(db, run = upgrade(db).catch(e => { ready.delete(db); throw e; }));
  return run;
}
async function upgrade(db: Db): Promise<void> {
  await db.run('CREATE TABLE IF NOT EXISTS schema_step (step INTEGER PRIMARY KEY)');
  const done = (await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM schema_step'))!.n;
  for (let i = done; i < STEPS.length; i++) {
    // the step number goes in with its tables: two starts at the same moment cannot both do it
    try { await db.batch([{ sql: 'INSERT INTO schema_step (step) VALUES (?)', args: [i + 1] }, ...STEPS[i].map(sql => ({ sql }))]); }
    catch (e) { if (!(await one(db, 'SELECT step FROM schema_step WHERE step = ?', i + 1))) throw e; }
  }
}
