import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

/** Moving house: the file `wrangler d1 export` wrote becomes the database of server/src/node.ts. */
const [from, to] = process.argv.slice(2);
if (!from || !to) { console.error('node server/src/import.ts <export.sql> <new database file>'); process.exit(1); }
if (existsSync(to)) { console.error(`${to} is already there. Nothing was changed.`); process.exit(1); }
mkdirSync(dirname(to), { recursive: true });
const db = new DatabaseSync(to);
db.exec(`BEGIN; ${readFileSync(from, 'utf8')}; COMMIT`);
for (const t of ['players', 'saves', 'sessions']) console.log(t, (db.prepare(`SELECT COUNT(*) AS n FROM ${t}`).get() as { n: number }).n);
db.close();
