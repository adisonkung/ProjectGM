import { DatabaseSync } from 'node:sqlite';
import type { Db, Statement, Value } from './db.ts';

/** a SQLite file on a machine of our own (or ':memory:' in the tests) */
export class FileDb implements Db {
  readonly sqlite: DatabaseSync;
  constructor(file: string) {
    this.sqlite = new DatabaseSync(file);
    this.sqlite.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 5000');
  }
  async all<T>(sql: string, ...args: Value[]): Promise<T[]> { return this.sqlite.prepare(sql).all(...args) as T[]; }
  async run(sql: string, ...args: Value[]): Promise<number> { return Number(this.sqlite.prepare(sql).run(...args).changes); }
  async batch(list: Statement[]): Promise<void> {
    this.sqlite.exec('BEGIN IMMEDIATE');
    try {
      for (const s of list) this.sqlite.prepare(s.sql).run(...(s.args ?? []));
      this.sqlite.exec('COMMIT');
    } catch (e) { this.sqlite.exec('ROLLBACK'); throw e; }
  }
}
