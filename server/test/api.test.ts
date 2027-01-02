import assert from 'node:assert/strict';
import { before, describe, it } from 'node:test';
import { api } from '../src/api.ts';
import { newCode, readCode } from '../src/codes.ts';
import { migrate, one } from '../src/db.ts';
import { FileDb } from '../src/db-file.ts';
import { type Acted, type AdminCode, type AdminList, type Me, type Nonce, ORDERS, type SaveBody } from '../src/wire.ts';
import { ACTIONS } from '../../src/app/core/actions/all';
import type { Order } from '../../src/app/core/actions/perform';
import { newGameState } from '../../src/app/core/data/starter';
import type { GameState } from '../../src/app/core/models/game-state';

/**
 * `npm run server:test` runs the backend in this process with a database in memory. With API=http://127.0.0.1:8787 and
 * ADMIN_KEY set the same tests ask a running one: wrangler dev (Cloudflare's own runtime and D1) or server/src/node.ts.
 */
const LIVE = process.env['API'], KEY = process.env['ADMIN_KEY'] ?? 'รหัสผู้ดูแล-test-1234';
let db = new FileDb(':memory:'), clock = Date.UTC(2027, 0, 2, 12);
const MINUTE = 60_000, DAY = 86_400_000;

// ---------------------------------------------------------------- a Google of our own: it signs like the real one, with a key of its own
const CLIENT = '12345-test.apps.googleusercontent.com', RSA = { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]) };
const pair = await crypto.subtle.generateKey(RSA, true, ['sign', 'verify']), forger = await crypto.subtle.generateKey(RSA, true, ['sign', 'verify']);
let list = { keys: [{ ...(await crypto.subtle.exportKey('jwk', pair.publicKey)), kid: 'one' }] }, lists = 0, down = false;
const get = async (url: string): Promise<Response> => { assert.equal(url, 'https://www.googleapis.com/oauth2/v3/certs'); lists++; return down ? new Response('', { status: 503 }) : new Response(JSON.stringify(list), { headers: { 'cache-control': 'public, max-age=20000' } }); };
const part = (x: unknown): string => Buffer.from(typeof x === 'string' ? x : JSON.stringify(x)).toString('base64url');
/** what Google gives to the account `sub` */
async function note(sub: string, nonce: string, claims: Record<string, unknown> = {}, head: Record<string, unknown> = {}, key = pair.privateKey): Promise<string> {
  const text = part({ alg: 'RS256', kid: 'one', typ: 'JWT', ...head }) + '.' + part({ iss: 'https://accounts.google.com', aud: CLIENT, sub, nonce, email: 'mai@example.com', iat: clock / 1000, exp: clock / 1000 + 3600, ...claims });
  return text + '.' + Buffer.from(await crypto.subtle.sign(RSA.name, key, new TextEncoder().encode(text))).toString('base64url');
}

/** one browser: it keeps its cookie */
class Browser {
  cookie = '';
  private readonly jar = new Map<string, string>();
  private readonly more: Record<string, string>;
  constructor(more: Record<string, string> = {}) { this.more = more; }
  async ask<T>(method: string, path: string, body?: unknown, headers: Record<string, string> = {}): Promise<{ status: number; body: T; cookie: string | null }> {
    const init = { method, headers: { ...this.more, ...(this.cookie ? { cookie: this.cookie } : {}), ...(body === undefined ? {} : { 'content-type': 'application/json' }), ...headers }, ...(body === undefined ? {} : { body: typeof body === 'string' ? body : JSON.stringify(body) }) };
    const r = LIVE ? await fetch(LIVE + '/api/' + path, init) : await api(new Request('https://game.test/api/' + path, init), { db, adminKey: KEY, google: CLIENT, get, ip: this.more['x-test-ip'] ?? '1.1.1.1', now: () => clock });
    const cookie = r.headers.get('set-cookie');
    if (cookie) { const [name, value] = cookie.split(';')[0].split('='); this.jar.set(name, value); this.cookie = [...this.jar].map(c => c.join('=')).join('; '); }
    return { status: r.status, body: await r.json() as T, cookie };
  }
}
const admin = { authorization: 'Bearer ' + encodeURIComponent(KEY) }, office = new Browser();
const invite = async (name: string): Promise<AdminCode> => (await office.ask<AdminCode>('POST', 'admin/players', { name }, admin)).body;
let tags = 0;
const tag = () => 'test-tag-' + ++tags;
const order = (name: string, args?: unknown): Order => ({ do: name, args });
const act = (b: Browser, list: unknown[], t = tag()) => b.ask<Acted>('POST', 'act', { tag: t, list });
/** the orders, their results, and the save after them */
async function play(b: Browser, ...list: Order[]): Promise<{ s: GameState; out: unknown[]; body: Acted }> {
  const r = await act(b, list);
  assert.equal(r.status, 200);
  return { s: r.body.state as GameState, out: r.body.outcomes.map(o => (o.done ? o.out : 'refused')), body: r.body };
}
const look = async (b: Browser): Promise<GameState> => (await b.ask<SaveBody>('GET', 'save')).body.state as GameState;
/** put a save straight into the database, as if it had been played */
async function give(id: string, change: (s: GameState) => void): Promise<void> {
  const r = (await one<{ envelope: string }>(db, 'SELECT envelope FROM saves WHERE player_id = ?', id))!, e = JSON.parse(r.envelope) as { state: GameState };
  change(e.state);
  await db.run('UPDATE saves SET envelope = ? WHERE player_id = ?', JSON.stringify(e), id);
}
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
    assert.deepEqual((await new Browser().ask('GET', 'me')).body, { online: false, google: CLIENT, player: null, save: null });
    await invite('first');
    assert.deepEqual((await new Browser().ask('GET', 'me')).body, { online: true, google: CLIENT, player: null, save: null });
  });

  it('signs in with a code, on one device at a time, and out again', async () => {
    const { code, id } = await invite('เมย์'), b = new Browser();
    const r = await b.ask<Me>('POST', 'login', { code: code.toLowerCase() });
    delete r.body.google;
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
    assert.equal((await act(b, [order('mission.login')])).status, 401, 'and can do nothing any more');
    assert.equal((await phone.ask<Me>('GET', 'me')).body.player?.id, id);
    assert.ok((await stranger.ask<Me>('GET', 'me')).body.player, 'other players notice nothing');
    await b.ask('POST', 'login', { code });
    assert.deepEqual([(await b.ask<Me>('GET', 'me')).body.player?.id, (await phone.ask<Me>('GET', 'me')).body.taken?.device], [id, ''], 'back again: now the phone is out');
    await b.ask('POST', 'login', { code });
    assert.equal((await b.ask<Me>('GET', 'me')).body.player?.id, id, 'signing in twice on one device takes nothing away');
    await b.ask('POST', 'logout', {});
    const { google: _, ...left } = (await b.ask<Me>('GET', 'me')).body;
    assert.deepEqual(left, { online: true, player: null, save: null });
  });

  it('makes the save of a new player, and is the only one who writes it', async () => {
    const b = await signIn((await invite('save')).code, { 'user-agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 8)' });
    assert.equal((await b.ask<Me>('GET', 'me')).body.save, null);
    const first = (await b.ask<SaveBody>('GET', 'save')).body;
    assert.deepEqual(first.state, JSON.parse(JSON.stringify(newGameState())));
    assert.deepEqual([first.save.rev, first.save.device, first.save.heroes, first.save.cleared], [1, 'Android', 13, 0]);
    if (!LIVE) assert.equal(first.now, clock);
    const r = await play(b, order('island.name', { name: '  เกาะ เมย์ ' }), order('mission.login'));
    assert.deepEqual([r.out, r.s.island!.name, r.s.missions!.daily!.counts.LOGIN, r.body.save.rev, r.body.save.island], [[true, null], 'เกาะ เมย์', 1, 2, 'เกาะ เมย์']);
    const back = (await b.ask<SaveBody>('GET', 'save')).body;
    assert.deepEqual([back.state, back.save], [r.s, r.body.save]);
    assert.deepEqual((await b.ask<Me>('GET', 'me')).body.save, back.save);
    for (const [m, body] of [['PUT', { base: 2, tag: tag(), envelope: { app: 'summon-tower', format: 1, state: { ...back.state as object, gems: 999_999 } } }], ['POST', { state: {} }]] as const) assert.equal((await b.ask(m, 'save', body)).status, 404, 'nobody can hand in a save');
  });

  it('does every sending once, also when its answer got lost', async () => {
    const b = await signIn((await invite('once')).code), t = tag(), list = [order('summon', { n: 10 })];
    const first = (await act(b, list, t)).body, again = (await act(b, list, t)).body;
    assert.deepEqual([again.outcomes, again.state, again.save], [first.outcomes, first.state, first.save]);
    assert.equal((first.outcomes[0].out as unknown[]).length, 10);
    await play(b, order('mission.login'));
    assert.deepEqual((await act(b, [], t)).body.outcomes, first.outcomes, 'also after another one, whatever it holds now');
    const same = tag(), many = await Promise.all([1, 2, 3].map(() => act(b, list, same)));
    assert.deepEqual(many.map(r => r.status), [200, 200, 200]);
    assert.deepEqual([many[1].body.outcomes, many[2].body.outcomes], [many[0].body.outcomes, many[0].body.outcomes]);
    assert.equal((await look(b)).missions!.daily!.counts.SUMMON, 20);
    assert.deepEqual((await play(b, null, order('mission.login'))).out, ['refused', null], 'an order that was taken back is skipped');
  });

  it('puts two windows of one browser one after the other, nothing gets lost', async () => {
    const b = await signIn((await invite('two windows')).code), other = new Browser();
    other.cookie = b.cookie;
    await look(b);
    const all = await Promise.all([1, 2, 3, 4].map(n => act(n % 2 ? b : other, [order('summon', { n: 1 })])));
    assert.deepEqual(all.map(r => r.status), [200, 200, 200, 200]);
    assert.equal((await look(b)).missions!.daily!.counts.SUMMON, 4);
    assert.equal((await b.ask<Me>('GET', 'me')).body.save!.rev, 5);
  });

  it('reads nothing into an order it does not know, and goes on with the next', async () => {
    const b = await signIn((await invite('nonsense')).code), before = await look(b);
    const bad: [string, unknown?][] = [['constructor'], ['__proto__'], ['toString'], ['summon'], ['summon', { n: 2 }], ['summon', { n: '10' }], ['summon', { n: 10.5 }], ['summon', []], ['summon', null],
      ['hero.potion', { uid: 1, item: 'constructor', count: 1 }], ['hero.potion', { uid: 1, item: 'exp_s', count: -5 }], ['hero.potion', { uid: 1e99, item: 'exp_s', count: 1 }], ['alchemy', { recipe: 'x', times: -1 }],
      ['gear.craft', { tier: 1, slot: 'WEAPON', set: '__proto__', n: 1 }], ['gear.craft', { tier: 99, slot: 'WEAPON', set: 'assault', n: 1 }], ['gear.dismantle', { ids: [-1] }], ['mail.claim', { id: 'valueOf' }], ['merchant.buy', { slot: -1 }],
      ['team.set', { team: [{ uid: 1, r: -1, c: 0 }] }], ['team.set', { team: Array(6).fill({ uid: 1, r: 0, c: 0 }) }], ['fight.begin', { id: 7 }], ['fight.end', { id: 'normal:1', win: true, deaths: 0, time: NaN }], ['relic', { uid: 1, act: { op: 'give' } }], ['island.name', { name: 'x'.repeat(300) }]];
    const r = await play(b, ...bad.map(([n, a]) => order(n, a)), order('mission.login'));
    assert.deepEqual(r.out, [...bad.map(() => 'refused'), null]);
    assert.deepEqual({ ...r.s, missions: undefined }, { ...before, missions: undefined });
    const no = async (status: number, body: unknown, more = {}) => assert.equal((await b.ask('POST', 'act', body, more)).status, status, String(body).slice(0, 60));
    await no(400, '{broken');
    await no(400, '[]');
    await no(400, { tag: tag() });
    await no(400, { tag: '<script>', list: [] });
    await no(400, { tag: tag(), list: ['summon'] });
    await no(400, { tag: tag(), list: [{}] });
    await no(400, { tag: tag(), list: Array(ORDERS + 1).fill(null) });
    await no(413, { tag: tag(), list: [], fill: 'x'.repeat(100_001) });
    await no(400, JSON.stringify({ tag: tag(), list: [order('summon', { n: 10 })] }), { 'content-type': 'text/plain' });
    assert.equal((await b.ask<Me>('GET', 'me')).body.save!.rev, 2, 'a form of another site cannot act either');
  });

  it('gives nothing for nothing: a page that lies gets what the rules give', async () => {
    const b = await signIn((await invite('liar')).code), before = (await play(b, order('station.collect', { ids: ['workshop'] }))).s, gun = before.heroes[0].uid;
    const lies: [string, unknown?][] = [
      ['fight.end', { id: 'normal:1', win: true, deaths: 0, time: 30 }],                          // a fight that never began
      ['fight.begin', { id: 'normal:5' }], ['fight.begin', { id: 'nightmare:1' }], ['fight.begin', { id: 'farm:hunt_5' }], ['fight.begin', { id: 'raid:easy' }], ['fight.begin', { id: 'normal:99' }], ['fight.begin', { id: 'normal:1.5' }],
      ['fight.sweep', { id: 'training_1', n: 3 }],                                                 // never won, and not with three stars
      ['mission.claim', { id: 'd_summon' }], ['mission.claimAll', { period: 'daily' }], ['mission.chest', { period: 'daily', at: 100 }],
      ['hero.potion', { uid: gun, item: 'exp_potion_l', count: 999 }], ['hero.breakthrough', { uid: gun }], ['hero.star', { uid: gun }], ['hero.skill', { uid: gun, slot: 'ult' }], ['tomes.convert', { from: 'skill_tome_1' }],
      ['gear.craft', { tier: 5, slot: 'WEAPON', set: 'assault', n: 10 }], ['gear.equip', { uid: gun, id: 1 }], ['gear.sell', { id: 1 }], ['alchemy', { recipe: 'exp_s_m', times: 50 }],
      ['station.assign', { id: 'tavern', uid: gun }], ['station.collect', { ids: ['training_ground', 'workshop'] }], ['guild.checkIn'], ['hero.training', { uid: 9999 }], ['island.hero', { uid: 9999 }],
      ['profile', { portrait: 'nobody', frame: 'default' }],
    ];
    const r = await play(b, ...lies.map(([n, a]) => order(n, a)));
    for (const [i, [n, a]] of lies.entries()) assert.ok([null, false, 0, 'refused'].includes(r.out[i] as null) || (typeof r.out[i] !== 'object') || ['fight.sweep', 'gear.craft', 'station.collect'].includes(n), `${n} ${JSON.stringify(a)}: ${JSON.stringify(r.out[i])}`);
    assert.deepEqual(r.s, before, 'nothing came of any of them');
  });

  it('pays a fight once, to those who were sent, and not to somebody who was faster than any team', { skip: !!LIVE }, async () => {
    const { code, id } = await invite('fighter'), b = await signIn(code), before = await look(b);
    const end = (time: number, more = {}) => order('fight.end', { id: 'normal:1', win: true, deaths: 0, time, ...more }), begin = order('fight.begin', { id: 'normal:1' });
    assert.deepEqual((await play(b, begin, end(0))).out, [true, null], 'won before it began');
    assert.deepEqual((await play(b, end(30))).out, [null], 'and that beginning is used up');
    await play(b, begin);
    assert.deepEqual((await play(b, end(300))).out, [null], 'five minutes of fighting in no time');
    await play(b, begin);
    clock += 20_000;
    assert.deepEqual((await play(b, order('fight.end', { id: 'normal:2', win: true, deaths: 0, time: 30 }))).out, [null], 'another fight than the one that began');
    await play(b, order('team.set', { team: [] }));
    const won = await play(b, end(30)), spoils = won.out[0] as { exp: { uid: number }[] };
    assert.deepEqual([won.s.cleared, won.s.run, won.s.missions!.daily!.counts['TOWER_WIN']], [1, undefined, 1]);
    assert.deepEqual(spoils.exp.map(e => e.uid).sort(), before.team.map(t => t.uid).sort(), 'the team that began, not the one of now');
    assert.ok((won.s.heroes[0].exp ?? 0) + won.s.heroes[0].level > 1);
    assert.deepEqual((await play(b, end(30))).out, [null], 'paid once');
    assert.deepEqual((await play(b, begin)).out, [false], 'nobody in the team, no fight');
    await give(id, s => { s.team = before.team; s.cleared = 8; });
    await play(b, order('fight.begin', { id: 'farm:training_1' }));
    clock += 60_000;
    assert.deepEqual((await play(b, order('fight.end', { id: 'farm:training_1', win: true, deaths: 0, time: 20, mode: { kills: 999, carriersKilled: 3, strikes: 0, maxStrikes: 0 } }))).out, [null], 'who holds out holds out to the end');
    await play(b, order('fight.begin', { id: 'farm:hunt_1' }));
    clock += 60_000;
    const hunt = await play(b, order('fight.end', { id: 'farm:hunt_1', win: true, deaths: 0, time: 60, mode: { kills: 9, carriersKilled: 50, strikes: 0, maxStrikes: 0 } }));
    assert.deepEqual(hunt.out, ['refused'], 'more chests than there are');
    const lost = await play(b, order('fight.end', { id: 'farm:hunt_1', win: false, deaths: 5, time: 60 }));
    assert.equal((lost.out[0] as { breakdown: unknown }).breakdown, null, 'a defeat is an honest end');
  });

  it('goes by its own clock and its own dice', { skip: !!LIVE }, async () => {
    const { code, id } = await invite('clock'), b = await signIn(code);
    await look(b);
    await give(id, s => { s.cleared = 10; s.inventory = { exp_potion_s: 1 }; });
    const uid = 1, yard = { id: 'training_ground', uid };
    assert.deepEqual((await play(b, order('station.assign', yard), order('island.sync'), order('station.assign', yard))).out.map(x => x && true), [false, true, true], 'the tower opens the buildings when the player comes home');
    clock += 60_000;
    assert.equal((await play(b, order('station.collect', { ids: ['training_ground'], now: clock + 9 * DAY }))).s.inventory['exp_potion_s'], 1, 'a minute of work');
    clock += DAY / 2;
    const day = await play(b, order('station.collect', { ids: ['training_ground'] }));
    assert.ok((day.out[0] as { exp: number }).exp > 0);
    // midnight in Thailand is 17:00 in London
    clock = Date.UTC(2028, 4, 10, 16, 59);
    await b.ask('POST', 'login', { code });
    await play(b, order('guild.join', { id: 'x' }), order('mission.login'));
    assert.equal((await look(b)).missions!.daily!.key, '2028-05-10');
    clock += MINUTE;
    const next = (await play(b, order('mission.login'))).s.missions!;
    assert.deepEqual([next.daily!.key, next.daily!.counts.LOGIN, next.weekly!.counts.LOGIN], ['2028-05-11', 1, 2]);
    assert.equal((await play(b, order('mission.login'))).s.missions!.weekly!.counts.LOGIN, 2, 'once a day');
    const seen = new Set<string>();
    for (let i = 0; i < 6; i++) seen.add(JSON.stringify((await play(b, order('summon', { n: 10 }))).out));
    assert.equal(seen.size, 6);
  });

  it('goes on with a save from before, and says so when one cannot be read', { skip: !!LIVE }, async () => {
    const { code, id } = await invite('old'), b = await signIn(code);
    await look(b);
    await give(id, s => { s.cleared = 4; (s as { version: number }).version = 5; delete (s as Partial<GameState>).equipment; s.heroes = [{ ...s.heroes[0], uid: 99, templateId: 'aurel' }]; s.team = [{ uid: 99, r: 0, c: 0 }]; });
    const s = await look(b);
    assert.deepEqual([s.version, s.cleared, s.equipment, s.heroes.length, s.team.length], [6, 4, [], 13, 5]);
    assert.equal((await play(b, order('mission.login'))).s.cleared, 4);
    await give(id, x => { x.equipment = Array.from({ length: 6000 }, (_, i) => ({ id: i + 1, defId: 'heavy_blade', rarity: 'EPIC', slot: 'WEAPON', note: 'ไทย' })) as unknown as GameState['equipment']; });
    assert.equal((await play(b, order('mission.login'))).s.equipment.length, 6000, 'a large one');
    await give(id, x => { x.equipment = Array(3).fill({ note: 'x'.repeat(600_000) }) as unknown as GameState['equipment']; });
    assert.equal((await act(b, [order('mission.login')])).status, 413);
    await give(id, x => { (x as { version: number }).version = 99; });
    for (const r of [await b.ask('GET', 'save'), await act(b, [order('mission.login')])]) assert.deepEqual([r.status, r.body], [409, { error: 'bad-save' }]);
  });

  it('shows nobody the save of somebody else', async () => {
    const a = await signIn((await invite('a')).code), b = await signIn((await invite('b')).code);
    await play(a, order('island.name', { name: 'เกาะของเอ' }));
    assert.equal((await look(b)).island!.name, undefined);
    for (const stranger of [new Browser(), new Browser({ cookie: 'eldervane_session=' + 'A'.repeat(43) })]) {
      assert.equal((await stranger.ask('GET', 'save')).status, 401);
      assert.equal((await act(stranger, [order('summon', { n: 1 })])).status, 401);
    }
  });

  it('gives the admin codes, shows who played, and takes access away', async () => {
    const { id, code } = await invite('  ต้น '), b = await signIn(code);
    await play(b, order('island.name', { name: 'เกาะหก' }));
    const row = async () => (await office.ask<AdminList>('GET', 'admin/players', undefined, admin)).body.players.find(p => p.id === id)!;
    assert.deepEqual({ name: (await row()).name, end: (await row()).codeEnd, devices: (await row()).devices, island: (await row()).save!.island }, { name: 'ต้น', end: code.slice(-4), devices: 1, island: 'เกาะหก' });
    assert.ok(!JSON.stringify(await row()).includes(code.slice(0, 9)), 'the list cannot show a code again');

    const again = (await office.ask<AdminCode>('POST', `admin/players/${id}/code`, {}, admin)).body.code;
    assert.equal((await new Browser().ask('POST', 'login', { code })).status, 401, 'the old code is dead');
    assert.equal((await b.ask('GET', 'save')).status, 401, 'and so are the devices that used it');
    assert.equal((await b.ask<Me>('GET', 'me')).body.taken, undefined, 'a new code is no second device');
    const c = await signIn(again);
    assert.equal((await row()).devices, 1);
    assert.equal((await c.ask<Me>('GET', 'me')).body.save!.island, 'เกาะหก', 'the save stayed');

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

  describe('Google', { skip: !!LIVE }, () => {
    /** from the button to the note: this browser asked, Google answered */
    async function been(sub: string, b = new Browser()): Promise<{ b: Browser; google: string }> {
      const r = await b.ask<Nonce>('POST', 'google', {});
      assert.match(r.cookie!, /^eldervane_google=[\w-]{43}; Path=\/api; Max-Age=3600; HttpOnly; SameSite=Lax; Secure$/);
      return { b, google: await note(sub, r.body.nonce) };
    }
    const error = async (b: Browser, body: unknown) => { const r = await b.ask<{ error: string }>('POST', 'login', body); return [r.status, r.body.error]; };

    it('asks for the invite code once, and never again on any device', async () => {
      const { code, id } = await invite('ใหม่'), { b, google } = await been('1001');
      assert.deepEqual(await error(b, { google }), [403, 'need-code']);
      assert.deepEqual(await error(b, { google, code: newCode() }), [401, 'bad-code']);
      assert.equal((await b.ask<Me>('POST', 'login', { google, code })).body.player?.id, id);
      await play(b, order('island.name', { name: 'เกาะห้า' }));

      const phone = await been('1001', new Browser({ 'user-agent': 'iPhone' })), r = await phone.b.ask<Me>('POST', 'login', { google: phone.google });
      assert.deepEqual([r.body.player?.id, r.body.save?.island], [id, 'เกาะห้า'], 'the same save, without the code');
      assert.equal((await b.ask<Me>('GET', 'me')).body.taken?.device, 'iPhone', 'and still one device at a time');
      assert.equal((await b.ask<Me>('POST', 'login', { code })).body.player?.id, id, 'the code alone goes on working');
    });

    it('ties one code to one account', async () => {
      const first = await invite('a'), second = await invite('b'), may = await been('2001'), other = await been('2002');
      await may.b.ask('POST', 'login', { google: may.google, code: first.code });
      assert.deepEqual(await error(other.b, { google: other.google, code: first.code }), [409, 'code-used']);
      assert.equal((await may.b.ask<Me>('POST', 'login', { google: may.google, code: second.code })).body.player?.id, first.id, 'a known account plays its own save, whatever the link said');
      assert.equal((await other.b.ask<Me>('POST', 'login', { google: other.google, code: second.code })).body.player?.id, second.id, 'so the second code is still free');
    });

    it('a new code from the admin frees the player from a lost account, and a closed player stays out', async () => {
      const { id, code } = await invite('lost'), old = await been('3001');
      await old.b.ask('POST', 'login', { google: old.google, code });
      const row = async () => (await office.ask<AdminList>('GET', 'admin/players', undefined, admin)).body.players.find(p => p.id === id)!;
      assert.equal((await row()).google, true);
      const again = (await office.ask<AdminCode>('POST', `admin/players/${id}/code`, {}, admin)).body.code;
      assert.equal((await row()).google, false);
      assert.deepEqual(await error(old.b, { google: old.google }), [403, 'need-code']);
      const now = await been('3002');
      assert.equal((await now.b.ask<Me>('POST', 'login', { google: now.google, code: again })).body.player?.id, id);
      await office.ask('POST', `admin/players/${id}`, { disabled: true }, admin);
      assert.deepEqual(await error(now.b, { google: now.google }), [403, 'disabled']);
    });

    it('believes nobody but Google, and only what it wrote for this browser, this game and this hour', async () => {
      const { code } = await invite('careful'), { b } = await been('4001', new Browser({ 'x-test-ip': '4.4.4.1' })), nonce = (await b.ask<Nonce>('POST', 'google', {})).body.nonce;
      const good = await note('4001', nonce);
      const bad: [string, unknown][] = [
        ['signed by somebody else', await note('4001', nonce, {}, {}, forger.privateKey)],
        ['signed with an unknown key', await note('4001', nonce, {}, { kid: 'two' })],
        ['not signed', part({ alg: 'none', kid: 'one' }) + '.' + good.split('.')[1] + '.'],
        ['another account put in', [good.split('.')[0], part({ ...JSON.parse(Buffer.from(good.split('.')[1], 'base64url').toString()), sub: '1001' }), good.split('.')[2]].join('.')],
        ['made for another game', await note('4001', nonce, { aud: 'other.apps.googleusercontent.com' })],
        ['from another house', await note('4001', nonce, { iss: 'https://accounts.example.com' })],
        ['too old', await note('4001', nonce, { iat: clock / 1000 - 7200, exp: clock / 1000 - 3600 })],
        ['from tomorrow', await note('4001', nonce, { iat: clock / 1000 + 86400, exp: clock / 1000 + 90000 })],
        ['without an account', await note('', nonce)],
        ['stolen from another browser', await note('4001', (await new Browser().ask<Nonce>('POST', 'google', {})).body.nonce)],
        ['no note at all', 'x.y.z'], ['a number', 7], ['nothing', null], ['far too long', 'x'.repeat(9000)],
      ];
      for (const [why, google] of bad) assert.deepEqual(await error(b, { google, code }), [401, 'bad-google'], why);
      assert.deepEqual(await error(new Browser({ 'x-test-ip': '4.4.4.2' }), { google: good, code }), [401, 'bad-google'], 'a browser that never asked');
      assert.equal((await b.ask('POST', 'login', { google: good, code })).status, 200);
    });

    it('asks for the keys once, again when Google changed them, and says so when it cannot', async () => {
      const { code } = await invite('keys'), { b, google } = await been('5001'), before = lists;
      await b.ask('POST', 'login', { google, code });
      await b.ask('POST', 'login', { google });
      assert.equal(lists, before, 'the list of before is still good');
      list = { keys: [{ ...list.keys[0], kid: 'next' }] };
      const r = await been('5001'), nonce = (await r.b.ask<Nonce>('POST', 'google', {})).body.nonce, fresh = await note('5001', nonce, {}, { kid: 'next' }), log = console.error;
      down = true; console.error = () => {};
      assert.deepEqual(await error(r.b, { google: fresh }), [500, 'server']);
      down = false; console.error = log;
      assert.equal((await r.b.ask('POST', 'login', { google: fresh })).status, 200);
      assert.equal(lists, before + 2);
    });

    it('is not there where it is not set up', async () => {
      for (const google of [undefined, '', 'nonsense']) {
        const ask = async (method: string, path: string) => (await api(new Request('https://game.test/api/' + path, { method, ...(method === 'POST' ? { body: '{}', headers: { 'content-type': 'application/json' } } : {}) }), { db, google, ip: '5' }));
        assert.ok(!('google' in (await (await ask('GET', 'me')).json() as Me)));
        assert.equal((await ask('POST', 'google')).status, 404);
      }
    });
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

describe('orders', () => {
  it('have one name each, and every one is known', () => {
    assert.ok(ACTIONS.size >= 50);
    for (const [name, a] of ACTIONS) assert.equal(a.name, name);
  });
});

describe('database', { skip: !!LIVE }, () => {
  it('holds no code and no session anybody could use', async () => {
    const { code } = await invite('secret'), b = await signIn(code), token = b.cookie.split('=')[1];
    const all = JSON.stringify([await db.all('SELECT * FROM players'), await db.all('SELECT * FROM sessions')]);
    for (const secret of [code, readCode(code)!, token, '"1001"', 'example.com']) assert.ok(!all.includes(secret));
  });

  it('builds itself once, also when many requests arrive first', async () => {
    db = new FileDb(':memory:');
    await Promise.all([1, 2, 3].map(() => new Browser().ask('GET', 'me')));
    await migrate(db);
    assert.equal((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM schema_step'))!.n, 4);
  });

  it('a database of the first version keeps its players, its saves and the last device of each', async () => {
    const old = new FileDb(':memory:');
    await migrate(old);
    for (const sql of ['ALTER TABLE saves DROP COLUMN answers', 'DELETE FROM schema_step WHERE step = 4', 'DROP INDEX players_google', 'ALTER TABLE players DROP COLUMN google_hash', 'DELETE FROM schema_step WHERE step = 3', 'ALTER TABLE sessions DROP COLUMN taken_by', 'ALTER TABLE sessions DROP COLUMN taken_at', 'DELETE FROM schema_step WHERE step = 2']) await old.run(sql);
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
