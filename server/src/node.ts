import { createServer, type IncomingMessage } from 'node:http';
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { api } from './api.ts';
import { FileDb } from './db-file.ts';

/**
 * The same backend on a machine of our own (Node 22.18 or newer, no packages): `npm run server`, or the one file `npm run server:build` makes.
 * DB_FILE, PORT, HOST, ADMIN_KEY, GOOGLE_CLIENT_ID. TRUST_PROXY=1 when it stands behind a web server that sets x-real-ip.
 */
const { DB_FILE = 'dist/server/eldervane.db', PORT = '8787', HOST = '127.0.0.1', ADMIN_KEY, GOOGLE_CLIENT_ID, TRUST_PROXY } = process.env;
mkdirSync(dirname(DB_FILE), { recursive: true });
const db = new FileDb(DB_FILE);

/** a little more than the api itself reads: a larger body is cut off before it fills the memory */
const MOST = 5_000_000;
async function read(req: IncomingMessage): Promise<Buffer | null> {
  const parts: Buffer[] = [];
  let size = 0;
  for await (const part of req) { if ((size += part.length) > MOST) return null; parts.push(part); }
  return Buffer.concat(parts);
}

createServer((req, res) => {
  void (async () => {
    const body = await read(req);
    if (!body) { res.writeHead(413, { connection: 'close' }).end(); return; }
    const headers = new Headers();
    for (const [k, v] of Object.entries(req.headers)) if (v !== undefined) headers.set(k, Array.isArray(v) ? v.join(', ') : v);
    const ip = (TRUST_PROXY && headers.get('x-real-ip')) || req.socket.remoteAddress || '';
    const r = await api(new Request(new URL(req.url ?? '/', `http://${req.headers.host ?? 'localhost'}`), { method: req.method, headers, ...(body.length ? { body: new Uint8Array(body) } : {}) }), { db, adminKey: ADMIN_KEY, google: GOOGLE_CLIENT_ID, ip });
    res.writeHead(r.status, Object.fromEntries(r.headers)).end(Buffer.from(await r.arrayBuffer()));
  })().catch(e => { console.error(e); if (!res.headersSent) res.writeHead(500); res.end(); });
}).listen(+PORT, HOST, () => console.log(`Eldervane backend on http://${HOST}:${PORT}, database ${DB_FILE}`));
