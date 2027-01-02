import { api } from './api.ts';
import { type D1, D1Db } from './db-d1.ts';

/** Cloudflare: the game files are served without this script, it only sees /api (wrangler.jsonc, run_worker_first). */
interface Bindings {
  ASSETS: { fetch(req: Request): Promise<Response> };
  DB?: D1;
  ADMIN_KEY?: string;
  GOOGLE_CLIENT_ID?: string;
  /** set after a move to a VPS: the game stays here, /api goes there, and nothing changes for the players */
  BACKEND_URL?: string;
}
let db: D1Db | null = null;

export default {
  async fetch(req: Request, env: Bindings): Promise<Response> {
    const url = new URL(req.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(req);
    const ip = req.headers.get('cf-connecting-ip') ?? '';
    if (env.BACKEND_URL) {
      const on = new Request(new URL(url.pathname + url.search, env.BACKEND_URL), req);
      on.headers.set('x-real-ip', ip);
      return fetch(on);
    }
    if (env.DB) db ??= new D1Db(env.DB);
    return api(req, { db, adminKey: env.ADMIN_KEY, google: env.GOOGLE_CLIENT_ID, ip });
  },
};
