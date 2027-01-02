import assert from 'node:assert/strict';
import { before, describe, it } from 'node:test';
import { api } from '../src/api.ts';
import { newCode, readCode } from '../src/codes.ts';
import { migrate, one } from '../src/db.ts';
import { FileDb } from '../src/db-file.ts';
import type { AdminCode, AdminList, Me, Pushed, SaveBody } from '../src/wire.ts';

/**
 * `npm run server:test` runs the backend in this process with a database in memory. With API=http://127.0.0.1:8787 and
 * ADMIN_KEY set the same tests ask a running one: wrangler dev (Cloudflare's own runtime and D1) or server/src/node.ts.
 */
const LIVE = process.env['API'], KEY = process.env['ADMIN_KEY'] ?? 'รหัสผู้ดูแล-test-1234';
let db = new FileDb(':memory:'), clock = Date.UTC(2027, 0, 2, 12);
const MINUTE = 60_000, DAY = 86_400_000;

/** one browser: it keeps its cookie */
class Browser {
  cookie = '';
  private readonly more: Record<string, string>;
  constructor(more: Record<string, string> = {}) { this.more = more; }
  async ask<T>(method: string, path: string, body?: unknown, headers: Record<string, string> = {}): Promise<{ status: number; body: T; cookie: string | null }> {
    const init = { method, headers: { ...this.more, ...(this.cookie ? { cookie: this.cookie } : {}), ...(body === undefined ? {} : { 'content-type': 'application/json' }), ...headers }, ...(body === undefined ? {} : { body: typeof body === 'string' ? body : JSON.stringify(body) }) };
    const r = LIVE ? await fetch(LIVE + '/api/' + path, init) : await api(new Request('https://game.test/api/' + path, init), { db, adminKey: KEY, ip: this.more['x-test-ip'] ?? '1.1.1.1', now: () => clock });
    const cookie = r.headers.get('set-cookie');
    if (cookie) this.cookie = cookie.split(';')[0];
    return { status: r.status, body: await r.json() as T, cookie };
  }
}
const admin = { authorization: 'Bearer ' + encodeURIComponent(KEY) }, office = new Browser();
const invite = async (name: string): Promise<AdminCode> => (await office.ask<AdminCode>('POST', 'admin/players', { name }, admin)).body;
const envelope = (cleared = 3, name = 'เกาะทดสอบ') => ({ app: 'summon-tower', format: 1, exportedAt: '2027-01-02T12:00:00.000Z', islandName: name, state: { version: 6, gems: 1200, gold: 5, cleared, heroes: [{ uid: 1 }, { uid: 2 }], team: [], island: { name } } });
const tag = (n: number) => 'test-tag-' + n;
async function signIn(code: string, more?: Record<string, string>): Promise<Browser> {
  const b = new Browser(more);
  assert.equal((await b.ask('POST', 'login', { code })).status, 200);
  return b;
}

describe('codes', () => {
  it('reads what people type: small letters, spaces, O for 0, I and L for 1', () => {
    for (let i = 0; i < 200; i++) {
      const c = newCode();
      assert.match(c, /^[0-9A-HJKMNP-TV-Z]{4}(-[0-9A-HJKMNP-TV-Z]{4}){2}$/);
      assert.equal(readCode(' ' + c.toLowerCase().replaceAll('-', ' ').replaceAll('0', 'o').replaceAll('1', i % 2 ? 'l' : 'i')), c.replaceAll('-', ''));
    }
    for (const bad of ['', 'ABC', 'ABCD-EFGH-JKMU', 'ABCD-EFGH-JKMNP', 12, null, 'x'.repeat(500)]) assert.equal(readCode(bad), null);
  });
});

describe('backend', () => {
  before(async () => { if (LIVE) assert.equal((await office.ask('GET', 'me')).status, 200, 'no backend at ' + LIVE); });

  it('leaves the game alone until there is a database and a first invite', { skip: !!LIVE }, async () => {
    const r = await api(new Request('https://game.test/api/me'), { db: null, ip: '' });
    assert.deepEqual(await r.json(), { online: false, player: null, save: null });
    assert.equal((await api(new Request('https://game.test/api/save'), { db: null, ip: '' })).status, 503);
    assert.deepEqual((await new Browser().ask('GET', 'me')).body, { online: false, player: null, save: null });
    await invite('first');
    assert.deepEqual((await new Browser().ask('GET', 'me')).body, { online: true, player: null, save: null });
  });

  it('signs in with a code, on one device at a time, and out again', async () => {
    const { code, id } = await invite('เมย์'), b = new Browser();
    const r = await b.ask<Me>('POST', 'login', { code: code.toLowerCase() });
    assert.deepEqual(r.body, { online: true, player: { id, name: 'เมย์' }, save: null });
    assert.match(r.cookie!, /^eldervane_session=[\w-]{43}; Path=\/api; Max-Age=15552000; HttpOnly; SameSite=Lax/);
    if (!LIVE) assert.match(r.cookie!, /; Secure$/);
    assert.equal((await b.ask<Me>('GET', 'me')).body.player?.id, id);
    const stranger = await signIn((await invite('somebody else')).code);
    const phone = await signIn(code, { 'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)' });
    assert.notEqual(phone.cookie, b.cookie);
    for (let i = 0; i < 2; i++) {
      const told = (await b.ask<Me>('GET', 'me')).body;
      assert.deepEqual([told.online, told.player, told.save, told.taken!.device], [true, null, null, 'iPhone'], 'the first device hears who took its place');
      assert.ok(told.taken!.at > 0);
    }
    assert.equal((await b.ask('GET', 'save')).status, 401);
    assert.equal((await b.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope() })).status, 401, 'and can write nothing any more');
    assert.equal((await phone.ask<Me>('GET', 'me')).body.player?.id, id);
    assert.ok((await stranger.ask<Me>('GET', 'me')).body.player, 'other players notice nothing');
    await b.ask('POST', 'login', { code });
    assert.deepEqual([(await b.ask<Me>('GET', 'me')).body.player?.id, (await phone.ask<Me>('GET', 'me')).body.taken?.device], [id, ''], 'back again: now the phone is out');
    await b.ask('POST', 'login', { code });
    assert.equal((await b.ask<Me>('GET', 'me')).body.player?.id, id, 'signing in twice on one device takes nothing away');
    await b.ask('POST', 'logout', {});
    assert.deepEqual((await b.ask<Me>('GET', 'me')).body, { online: true, player: null, save: null });
  });

  it('keeps one save and hands back exactly what it was given', async () => {
    const b = await signIn((await invite('save')).code, { 'user-agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 8)' });
    assert.deepEqual((await b.ask('GET', 'save')).body, { save: null, envelope: null });
    const first = await b.ask<Pushed>('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope(3) });
    assert.equal(first.status, 200);
    assert.deepEqual({ ...first.body.save!, at: 0, bytes: 0 }, { rev: 1, tag: tag(1), at: 0, device: 'Android', island: 'เกาะทดสอบ', cleared: 3, heroes: 2, gems: 1200, bytes: 0 });
    assert.equal((await b.ask<Pushed>('PUT', 'save', { base: 1, tag: tag(2), envelope: envelope(4) })).body.save!.rev, 2);
    const back = (await b.ask<SaveBody>('GET', 'save')).body;
    assert.deepEqual(back.envelope, envelope(4));
    assert.equal(back.save!.tag, tag(2));
    assert.deepEqual((await b.ask<Me>('GET', 'me')).body.save, back.save);
  });

  it('never lets a window write over a save it has not seen', async () => {
    // two windows of one browser share their cookie, and so their place
    const { code } = await invite('two windows'), pc = await signIn(code), phone = new Browser();
    phone.cookie = pc.cookie;
    await phone.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope(1) });
    for (const base of [0, 5]) {
      const r = await pc.ask<Pushed>('PUT', 'save', { base, tag: tag(9), envelope: envelope(9) });
      assert.equal(r.status, 409);
      assert.equal(r.body.save!.tag, tag(1));
    }
    assert.equal((await pc.ask('PUT', 'save', { base: 1, tag: tag(3), envelope: envelope(9) })).status, 200);
    assert.equal((await phone.ask('PUT', 'save', { base: 1, tag: tag(4), envelope: envelope(2) })).status, 409);
    const both = await Promise.all([1, 2, 3, 4].map(n => (n % 2 ? phone : pc).ask('PUT', 'save', { base: 2, tag: tag(10 + n), envelope: envelope(n) })));
    assert.deepEqual(both.map(r => r.status).sort(), [200, 409, 409, 409], 'four at the same moment: one wins');
  });

  it('takes a large save and refuses what is not one', async () => {
    const b = await signIn((await invite('sizes')).code), big = envelope(8);
    Object.assign(big.state, { equipment: Array.from({ length: 1500 }, (_, id) => ({ id, defId: 'heavy_blade', rarity: 'EPIC', secondaries: [{ stat: 'CRIT', value: 3.2 }], note: 'ไทย' })) });
    assert.equal((await b.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: big })).status, 200);
    assert.deepEqual((await b.ask<SaveBody>('GET', 'save')).body.envelope, big);
    const no = async (status: number, body: unknown) => assert.equal((await b.ask('PUT', 'save', body)).status, status, String(body).slice(0, 60));
    await no(400, '{broken');
    await no(400, '[]');
    await no(400, { base: 1, tag: tag(2), envelope: { ...envelope(), app: 'other' } });
    await no(400, { base: 1, tag: tag(2), envelope: { app: 'summon-tower', format: 1, state: { version: 6 } } });
    await no(400, { base: 1, tag: '<script>', envelope: envelope() });
    await no(400, { base: -1, tag: tag(2), envelope: envelope() });
    await no(413, { base: 1, tag: tag(2), envelope: envelope(), fill: 'x'.repeat(1_000_001) });
    assert.equal((await b.ask('PUT', 'save', JSON.stringify({ base: 1, tag: tag(2), envelope: envelope() }), { 'content-type': 'text/plain' })).status, 400, 'a form of another site cannot write');
    assert.equal((await b.ask<Me>('GET', 'me')).body.save!.rev, 1);
  });

  it('shows nobody the save of somebody else', async () => {
    const a = await signIn((await invite('a')).code), b = await signIn((await invite('b')).code);
    await a.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope(7) });
    assert.equal((await b.ask<SaveBody>('GET', 'save')).body.save, null);
    for (const stranger of [new Browser(), new Browser({ cookie: 'eldervane_session=' + 'A'.repeat(43) })]) {
      assert.equal((await stranger.ask('GET', 'save')).status, 401);
      assert.equal((await stranger.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope() })).status, 401);
    }
  });

  it('gives the admin codes, shows who played, and takes access away', async () => {
    const { id, code } = await invite('  ต้น '), b = await signIn(code);
    await b.ask('PUT', 'save', { base: 0, tag: tag(1), envelope: envelope(6) });
    const row = async () => (await office.ask<AdminList>('GET', 'admin/players', undefined, admin)).body.players.find(p => p.id === id)!;
    assert.deepEqual({ name: (await row()).name, end: (await row()).codeEnd, devices: (await row()).devices, cleared: (await row()).save!.cleared }, { name: 'ต้น', end: code.slice(-4), devices: 1, cleared: 6 });
    assert.ok(!JSON.stringify(await row()).includes(code.slice(0, 9)), 'the list cannot show a code again');

    const again = (await office.ask<AdminCode>('POST', `admin/players/${id}/code`, {}, admin)).body.code;
    assert.equal((await new Browser().ask('POST', 'login', { code })).status, 401, 'the old code is dead');
    assert.equal((await b.ask('GET', 'save')).status, 401, 'and so are the devices that used it');
    assert.equal((await b.ask<Me>('GET', 'me')).body.taken, undefined, 'a new code is no second device');
    const c = await signIn(again);
    assert.equal((await row()).devices, 1);
    assert.equal((await c.ask<Me>('GET', 'me')).body.save!.cleared, 6, 'the save stayed');

    await office.ask('POST', `admin/players/${id}`, { disabled: true }, admin);
    assert.equal((await c.ask('GET', 'save')).status, 401);
    assert.equal((await new Browser().ask('POST', 'login', { code: again })).status, 401);
    await office.ask('POST', `admin/players/${id}`, { disabled: false, name: 'ต้นกล้า' }, admin);
    assert.equal((await (await signIn(again)).ask<Me>('GET', 'me')).body.player!.name, 'ต้นกล้า');
    assert.equal((await office.ask('POST', `admin/players/${crypto.randomUUID()}/code`, {}, admin)).status, 404);
    for (const name of ['', '   ', 'x'.repeat(41), 5]) assert.equal((await office.ask('POST', 'admin/players', { name }, admin)).status, 400);
  });

  it('opens the admin part to the key alone', async () => {
    const wrong = new Browser({ 'x-test-ip': '9.9.9.1' });
    for (const authorization of ['', 'Bearer nope', 'Bearer %', 'Bearer ']) assert.equal((await wrong.ask('GET', 'admin/players', undefined, { authorization })).status, 401);
    if (LIVE) return;
    for (const adminKey of [undefined, '', 'short']) {
      const r = await api(new Request('https://game.test/api/admin/players', { headers: { authorization: 'Bearer ' + (adminKey ?? '') } }), { db, adminKey, ip: '2' });
      assert.deepEqual([r.status, await r.json()], [503, { error: 'no-key' }], 'no key or a weak one: closed');
    }
  });

  it('knows no other address', async () => {
    const b = new Browser();
    for (const [m, p] of [['GET', 'x'], ['DELETE', 'save'], ['GET', 'login'], ['GET', 'admin/players/1'], ['GET', '']]) assert.equal((await b.ask(m, p)).status, 404, m + ' ' + p);
  });

  describe('over time', { skip: !!LIVE }, () => {
    it('stops guessing after a while, for that address alone', async () => {
      const { code } = await invite('guess'), thief = new Browser({ 'x-test-ip': '6.6.6.6' });
      for (let i = 0; i < 20; i++) assert.equal((await thief.ask('POST', 'login', { code: newCode() })).status, 401);
      assert.equal((await thief.ask('POST', 'login', { code })).status, 429);
      assert.equal((await new Browser().ask('POST', 'login', { code })).status, 200);
      clock += 16 * MINUTE;
      assert.equal((await thief.ask('POST', 'login', { code })).status, 200);

      const key = new Browser({ 'x-test-ip': '6.6.6.7' });
      for (let i = 0; i < 10; i++) await key.ask('GET', 'admin/players', undefined, { authorization: 'Bearer ' + i });
      assert.equal((await key.ask('GET', 'admin/players', undefined, admin)).status, 429);
    });

    it('keeps a player signed in who comes back, and forgets one who does not', async () => {
      const { code } = await invite('time'), b = await signIn(code), away = await signIn((await invite('away')).code);
      for (let i = 0; i < 4; i++) {
        clock += 100 * DAY;
        const r = await b.ask<Me>('GET', 'me');
        assert.ok(r.body.player, 'day ' + 100 * (i + 1));
        assert.ok(r.cookie, 'the cookie starts again');
      }
      assert.equal((await b.ask('GET', 'me')).cookie, null, 'and is not written at every look');
      assert.equal((await away.ask<Me>('GET', 'me')).body.player, null);
      await signIn(code);
      assert.equal((await db.all('SELECT 1 FROM sessions WHERE ends_at < ?', clock)).length, 0, 'old ones are cleared away');
      assert.ok((await b.ask<Me>('GET', 'me')).body.taken, 'the other device is told why');
      clock += 31 * DAY;
      assert.equal((await b.ask<Me>('GET', 'me')).body.taken, undefined, 'for a month');
    });
  });
});

describe('database', { skip: !!LIVE }, () => {
  it('holds no code and no session anybody could use', async () => {
    const { code } = await invite('secret'), b = await signIn(code), token = b.cookie.split('=')[1];
    const all = JSON.stringify([await db.all('SELECT * FROM players'), await db.all('SELECT * FROM sessions')]);
    for (const secret of [code, readCode(code)!, token]) assert.ok(!all.includes(secret));
  });

  it('builds itself once, also when many requests arrive first', async () => {
    db = new FileDb(':memory:');
    await Promise.all([1, 2, 3].map(() => new Browser().ask('GET', 'me')));
    await migrate(db);
    assert.equal((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM schema_step'))!.n, 2);
  });

  it('a database of the first version keeps its players, its saves and the last device of each', async () => {
    const old = new FileDb(':memory:');
    await migrate(old);
    for (const sql of ['ALTER TABLE sessions DROP COLUMN taken_by', 'ALTER TABLE sessions DROP COLUMN taken_at', 'DELETE FROM schema_step WHERE step = 2']) await old.run(sql);
    for (const p of ['a', 'b']) await old.run('INSERT INTO players (id, name, code_hash, code_end, created_at) VALUES (?, ?, ?, ?, 1)', p, p, p, p);
    for (const [hash, p] of [['a1', 'a'], ['b1', 'b'], ['a2', 'a']]) await old.run("INSERT INTO sessions (token_hash, player_id, device, seen_at, ends_at) VALUES (?, ?, '', 1, 9)", hash, p);
    const again = Object.assign(Object.create(FileDb.prototype) as FileDb, { sqlite: old.sqlite });
    await migrate(again);
    assert.deepEqual((await again.all<{ token_hash: string }>('SELECT token_hash FROM sessions WHERE taken_at IS NULL ORDER BY token_hash')).map(s => s.token_hash), ['a2', 'b1']);
    assert.equal((await again.all('SELECT 1 FROM players')).length, 2);
  });

  it('answers with an error and no details when the database fails', async () => {
    const broken = new FileDb(':memory:'), log = console.error;
    await migrate(broken);
    broken.sqlite.close();
    console.error = () => {};
    const r = await api(new Request('https://game.test/api/save', { headers: { cookie: 'eldervane_session=' + 'A'.repeat(43) } }), { db: broken, ip: '' });
    console.error = log;
    assert.deepEqual([r.status, await r.json()], [500, { error: 'server' }]);
  });
});
