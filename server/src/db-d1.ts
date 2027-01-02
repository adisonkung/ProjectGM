import type { Db, Statement, Value } from './db.ts';

/** the part of Cloudflare's D1 the backend uses */
interface Prepared { bind(...args: Value[]): Prepared; all(): Promise<{ results: unknown[] }>; run(): Promise<{ meta: { changes?: number } }> }
export interface D1 { prepare(sql: string): Prepared; batch(list: Prepared[]): Promise<unknown> }

export class D1Db implements Db {
  private readonly d1: D1;
  constructor(d1: D1) { this.d1 = d1; }
  async all<T>(sql: string, ...args: Value[]): Promise<T[]> { return (await this.d1.prepare(sql).bind(...args).all()).results as T[]; }
  async run(sql: string, ...args: Value[]): Promise<number> { return (await this.d1.prepare(sql).bind(...args).run()).meta.changes ?? 0; }
  async batch(list: Statement[]): Promise<void> { await this.d1.batch(list.map(s => this.d1.prepare(s.sql).bind(...(s.args ?? [])))); }
}
