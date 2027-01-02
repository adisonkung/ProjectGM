import assert from 'node:assert/strict';
import { before, describe, it } from 'node:test';
import { api } from '../src/api.ts';
import { newCode, readCode } from '../src/codes.ts';
import { migrate, one } from '../src/db.ts';
import { FileDb } from '../src/db-file.ts';
import { type Acted, type AdminChat, type AdminCode, type AdminList, type AdminPost, type AdminProblems, type ArenaOrder, type Chat, type ChatFound, type ChatPeople, type GuildOrder, type GuildSeen, type Me, type Nonce, ORDERS, type Post, type Ranking, type SaveBody } from '../src/wire.ts';
import { ACTIONS } from '../../src/app/core/actions/all';
import type { Order } from '../../src/app/core/actions/perform';
import { newGameState } from '../../src/app/core/data/starter';
import type { GameState } from '../../src/app/core/models/game-state';
import type { ArenaBout, ArenaSpoils, ArenaView } from '../../src/app/core/models/arena';
import { ARENA_FOES, ARENA_GOLD, ARENA_START, ARENA_TICKETS } from '../../src/app/core/data/arena';
import { stakes } from '../../src/app/core/rules/arena';
import { GUILD_CHECKIN_COINS, GUILD_CHECKIN_EXP, GUILD_SEATS } from '../../src/app/core/data/guild';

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
/** the letter every new player finds, with the first pages to summon with, and more of them for the gems of the start */
const PAGES = order('mail.claim', { id: 'mail-2027-01-02-pages' }), MORE = order('summon.pages', { pages: 10 });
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
    const { post, asks, arena, chat, ...me } = r.body;
    assert.deepEqual([me, post! > 0, asks, arena, chat], [{ online: true, player: { id, name: 'เมย์' }, save: null }, true, 0, 0, { world: 0, guild: 0, recruit: 0, people: 0, waiting: 0 }]);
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
    await play(b, PAGES);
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
    await play(b, PAGES);
    const all = await Promise.all([1, 2, 3, 4].map(n => act(n % 2 ? b : other, [order('summon', { n: 1 })])));
    assert.deepEqual(all.map(r => r.status), [200, 200, 200, 200]);
    const s = await look(b);
    assert.deepEqual([s.missions!.daily!.counts.SUMMON, s.inventory['astral_summon_seal']], [4, 16]);
    assert.equal((await b.ask<Me>('GET', 'me')).body.save!.rev, 6);
  });

  it('summons for pages, and sells pages for gems, never more than the player has', async () => {
    const b = await signIn((await invite('summoner')).code), ten = order('summon', { n: 10 });
    const r = await play(b, ten, MORE, MORE, ten, PAGES, PAGES, ten, ten, ten);
    const done = r.out.map(o => (Array.isArray(o) ? o.length : o && typeof o === 'object' ? 'letter' : o));
    assert.deepEqual(done, [null, true, false, 10, 'letter', null, 10, 10, null], '1,500 gems are one pack of ten, a letter is opened once');
    assert.deepEqual([r.s.gems, r.s.inventory['astral_summon_seal']], [600, 0]);
  });

  it('reads nothing into an order it does not know, and goes on with the next', async () => {
    const b = await signIn((await invite('nonsense')).code), before = await look(b);
    const bad: [string, unknown?][] = [['constructor'], ['__proto__'], ['toString'], ['summon'], ['summon', { n: 2 }], ['summon', { n: '10' }], ['summon', { n: 10.5 }], ['summon.pages'], ['summon.pages', { pages: 2 }], ['summon.pages', { pages: -10 }], ['summon', []], ['summon', null],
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
    await play(b, order('mission.login'));
    assert.equal((await look(b)).missions!.daily!.key, '2028-05-10');
    clock += MINUTE;
    const next = (await play(b, order('mission.login'))).s.missions!;
    assert.deepEqual([next.daily!.key, next.daily!.counts.LOGIN, next.weekly!.counts.LOGIN], ['2028-05-11', 1, 2]);
    assert.equal((await play(b, order('mission.login'))).s.missions!.weekly!.counts.LOGIN, 2, 'once a day');
    const seen = new Set<string>();
    await play(b, PAGES, MORE);
    for (let i = 0; i < 3; i++) seen.add(JSON.stringify((await play(b, order('summon', { n: 10 }))).out));
    assert.equal(seen.size, 3);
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
    for (const [m, p] of [['GET', 'x'], ['DELETE', 'save'], ['GET', 'login'], ['GET', 'admin/players/1'], ['GET', 'admin'], ['DELETE', 'admin/players'], ['GET', '']]) assert.equal((await b.ask(m, p)).status, 404, m + ' ' + p);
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

describe('between players', () => {
  const at = (): string => 'x' + Math.random().toString(36).slice(2, 8);
  /** somebody with an island, and what the admin calls them */
  async function person(island: string, cleared = 0): Promise<{ b: Browser; id: string; code: string }> {
    const { id, code } = await invite('คนจริง ' + island), b = await signIn(code);
    await play(b, order('island.name', { name: island }));
    if (cleared && !LIVE) { await give(id, s => { s.cleared = cleared; }); await db.run('UPDATE saves SET cleared = ? WHERE player_id = ?', cleared, id); await play(b, order('mission.login')); }
    return { b, id, code };
  }
  const tell = (b: Browser, o: GuildOrder) => b.ask<GuildSeen & { error?: string }>('POST', 'guild', o);
  const see = async (b: Browser, find = ''): Promise<GuildSeen> => (await b.ask<GuildSeen>('GET', 'guild' + (find && '?q=' + encodeURIComponent(find)))).body;
  const found = async (b: Browser, name: string, more: object = {}): Promise<string> => { const r = await tell(b, { do: 'found', name, crest: 1, rule: 'OPEN', minFloor: 0, ...more }); assert.equal(r.status, 200, String(r.body.error)); return r.body.guild!.id; };
  const post = (method: string, path = '', body?: unknown) => office.ask<AdminPost & { error?: string }>(method, 'admin/post' + path, body, admin);
  const LETTER = { kind: 'letter', player: null, days: 7, type: 'event', from: 'ทีมงาน', title: 'ของขวัญ', body: ['สวัสดี', 'รับของได้เลย'], rewards: [{ id: 'gems', count: 150 }, { id: 'exp_potion_s', count: 3 }] };
  const NOTICE = { kind: 'notice', type: 'emergency', title: 'ปิดปรับปรุง', summary: 'สิบนาที', version: '', pinned: true, facts: [{ label: 'สถานะ', value: 'กำลังแก้' }], sections: [{ heading: 'สาเหตุ', lines: ['เครื่องร้อน'] }] };

  it('brings a letter of the admin to everybody, and pays what is in it once', async () => {
    const a = await person('เกาะเอ'), b = await person('เกาะบี'), rev = (await a.b.ask<Me>('GET', 'me')).body.post!;
    const sent = await post('POST', '', LETTER);
    assert.equal(sent.status, 200, String(sent.body.error));
    const id = sent.body.letters[0].id;
    assert.ok((await a.b.ask<Me>('GET', 'me')).body.post! > rev, 'open pages hear of it');
    const box = (await b.b.ask<Post>('GET', 'post')).body, mine = box.letters.find(l => l.id === id)!;
    assert.deepEqual([mine.title, mine.body.length, mine.rewards.length, mine.kind, !!mine.expiresAt], ['ของขวัญ', 2, 2, 'event', true]);
    const before = await look(a.b), got = await play(a.b, order('mail.claim', { id }), order('mail.claim', { id }), order('mail.claimAll'));
    assert.deepEqual([got.s.gems - before.gems >= 150, (got.out[0] as { count: number }).count, got.out[1]], [true, 1, null]);
    assert.equal((await play(a.b, order('mail.claim', { id }))).out[0], null, 'also not in another sending');
    assert.equal((await post('GET')).body.letters.find(l => l.id === id)!.taken, 1);
    assert.equal((await post('DELETE', '/' + id)).status, 200);
    assert.equal((await play(b.b, order('mail.claim', { id }))).out[0], null, 'taken back');
    assert.equal((await look(a.b)).gems, got.s.gems, 'what was taken stays');
    assert.equal((await post('DELETE', '/' + id)).status, 404);
  });

  it('keeps a letter to one player from the others, and ends it in time', async () => {
    const a = await person('เกาะซี'), b = await person('เกาะดี'), sent = (await post('POST', '', { ...LETTER, player: a.id, days: 1 })).body.letters[0];
    assert.equal(sent.to, 'คนจริง เกาะซี');
    assert.ok(!(await b.b.ask<Post>('GET', 'post')).body.letters.some(l => l.id === sent.id));
    assert.deepEqual((await play(b.b, order('mail.read', { id: sent.id }), order('mail.claim', { id: sent.id }))).s.mail, undefined, 'nobody takes what belongs to somebody else');
    if (LIVE) return;
    clock += 2 * DAY;
    assert.equal((await play(a.b, order('mail.claim', { id: sent.id }))).out[0], null, 'too late');
    assert.ok(!(await a.b.ask<Post>('GET', 'post')).body.letters.some(l => l.id === sent.id));
  });

  it('shows notices, lets the admin write them again, and takes no nonsense', async () => {
    const a = await person('เกาะอี'), { body } = await post('POST', '', NOTICE), id = body.notices[0].id;
    const read = async () => (await a.b.ask<Post>('GET', 'post')).body.notices.find(n => n.id === id);
    assert.deepEqual([(await read())!.pinned, (await read())!.facts!.length], [true, 1]);
    assert.deepEqual((await play(a.b, order('news.read', { id }), order('news.read', { id: 'nothing' }))).s.news, { read: [id] });
    await post('POST', '/' + id, { ...NOTICE, facts: [], pinned: false, title: 'เปิดแล้ว' });
    assert.deepEqual([(await read())!.title, (await read())!.pinned, (await read())!.facts], ['เปิดแล้ว', undefined, undefined]);
    for (const bad of [{}, { ...LETTER, title: '' }, { ...LETTER, body: [] }, { ...LETTER, rewards: [{ id: 'constructor', count: 1 }] }, { ...LETTER, rewards: [{ id: 'gems', count: -5 }] }, { ...LETTER, rewards: [{ id: 'gems', count: 1 }, { id: 'gems', count: 1 }] }, { ...LETTER, type: 'spam' }, { ...LETTER, days: 0 }, { ...NOTICE, type: 'x' }, { ...NOTICE, summary: 'x'.repeat(500) }])
      assert.equal((await post('POST', '', bad)).status, 400, JSON.stringify(bad).slice(0, 80));
    assert.equal((await post('POST', '', { ...LETTER, player: crypto.randomUUID() })).status, 404);
    const stranger = new Browser({ 'x-test-ip': '7.7.7.7' });
    for (const [m, p, x] of [['GET', ''], ['POST', '', LETTER], ['POST', '/' + id, NOTICE], ['DELETE', '/' + id]] as const) assert.equal((await stranger.ask(m, 'admin/post' + p, x)).status, 401, m);
    assert.equal((await stranger.ask('GET', 'post')).status, 401);
    await post('DELETE', '/' + id);
  });

  it('founds a guild: one name, one guild for a player, found by name and number', async () => {
    const a = await person('เกาะหนึ่ง'), b = await person('เกาะสอง'), name = 'Dawn ' + at(), id = await found(a.b, ' ' + name + ' ');
    assert.match(id, /^[1-9]\d{4}$/);
    const s = (await look(a.b)).guild!;
    assert.deepEqual([s.id, s.name, s.crest, s.role, s.coins], [id, name, 1, 'LEADER', 0]);
    assert.equal((await tell(a.b, { do: 'found', name: 'Another ' + at(), crest: 0, rule: 'OPEN', minFloor: 0 })).body.error, 'not-allowed');
    assert.equal((await tell(b.b, { do: 'found', name: name.toUpperCase(), crest: 0, rule: 'OPEN', minFloor: 0 })).body.error, 'name-taken');
    for (const bad of [{ name: 'x' }, { name: '<b>' + at() }, { name: 'y' + at(), crest: 9 }, { name: 'y' + at(), rule: 'ALL' }, { name: 'y' + at(), minFloor: 4 }]) assert.equal((await tell(b.b, { do: 'found', crest: 0, rule: 'OPEN', minFloor: 0, ...bad } as GuildOrder)).status, 400, JSON.stringify(bad));
    for (const find of [name.toLowerCase().slice(2), id, '#' + id.slice(0, 4)]) assert.ok((await see(b.b, find)).list.some(g => g.id === id && g.leader === 'เกาะหนึ่ง' && g.members === 1), find);
    assert.equal((await see(b.b, '%')).list.length, 0);
    const view = (await see(a.b)).guild!;
    assert.deepEqual([view.people.map(m => [m.name, m.role]), view.feed.map(f => f.kind), view.me === a.id], [[['เกาะหนึ่ง', 'LEADER']], ['found'], true]);
    assert.ok(!JSON.stringify([view, await see(b.b)]).includes('คนจริง'), 'what the admin calls a player is nobody\'s business');
  });

  it('lets players in by the rule of the guild', async () => {
    const a = await person('หัวหน้า'), b = await person('คนเดิน'), c = await person('คนเก่ง', 8), open = await found(a.b, 'Open ' + at(), { minFloor: LIVE ? 0 : 5 });
    if (!LIVE) assert.equal((await tell(b.b, { do: 'join', id: open })).body.error, 'not-allowed', 'below the floor');
    assert.equal((await tell(b.b, { do: 'join', id: '00000' })).body.error, 'gone');
    assert.equal((await tell(c.b, { do: 'join', id: open })).body.guild!.people.length, 2);
    const revA = (await a.b.ask<Me>('GET', 'me')).body;
    await tell(a.b, { do: 'edit', notice: '  ทุกคน\n\n\n\nมาเช็กอิน ', crest: 3, rule: 'APPROVAL', minFloor: 0 });
    const shown = (await see(c.b)).guild!;
    assert.deepEqual([shown.notice, shown.crest, shown.rule, shown.asks], ['ทุกคน\n\nมาเช็กอิน', 3, 'APPROVAL', []]);
    assert.equal((await look(c.b)).guild!.crest, 3);
    const asked = (await tell(b.b, { do: 'join', id: open })).body;
    assert.deepEqual([asked.guild, asked.asked, (await look(b.b)).guild], [null, [open], undefined]);
    assert.deepEqual([revA.asks, (await a.b.ask<Me>('GET', 'me')).body.asks, (await c.b.ask<Me>('GET', 'me')).body.asks], [0, 1, 0]);
    assert.equal((await tell(c.b, { do: 'accept', id: b.id })).status, 403, 'a member cannot');
    await tell(b.b, { do: 'unask', id: open });
    assert.equal((await tell(a.b, { do: 'accept', id: b.id })).body.error, 'gone');
    await tell(b.b, { do: 'join', id: open });
    await tell(a.b, { do: 'decline', id: b.id });
    assert.deepEqual((await see(b.b)).asked, []);
    await tell(b.b, { do: 'join', id: open });
    const rev = (await b.b.ask<Me>('GET', 'me')).body.save!.rev, view = (await tell(a.b, { do: 'accept', id: b.id })).body.guild!;
    assert.deepEqual([view.people.length, view.asks.length, view.feed[0].text], [3, 0, 'คนเดิน เข้าร่วมกิลด์']);
    assert.ok((await b.b.ask<Me>('GET', 'me')).body.save!.rev > rev, 'their open page fetches the save again');
    assert.equal((await look(b.b)).guild!.role, 'MEMBER');
    assert.ok((await b.b.ask<Post>('GET', 'post')).body.letters.some(l => l.title.includes('ยินดีต้อนรับ')));
    assert.ok(!(await post('GET')).body.letters.some(l => l.title.includes('ยินดีต้อนรับ')), 'the admin sees what the admin wrote');
    await tell(a.b, { do: 'edit', notice: '', crest: 0, rule: 'CLOSED', minFloor: 0 });
    assert.equal((await tell((await person('คนสาย')).b, { do: 'join', id: open })).body.error, 'not-allowed');
  });

  it('gives the last seat once, and waits on five doors at most', { skip: !!LIVE }, async () => {
    const a = await person('เจ้าบ้าน'), full = await found(a.b, 'Full ' + at());
    for (let i = 0; i < GUILD_SEATS.first - 2; i++) { const id = crypto.randomUUID(); await db.run("INSERT INTO players (id, name, code_hash, code_end, created_at) VALUES (?, '', ?, '', 1)", id, id); await db.run("INSERT INTO guild_members (player_id, guild_id, role, joined_at) VALUES (?, ?, 'MEMBER', 1)", id, full); }
    const two = [await person('มาก่อน'), await person('มาพร้อม')], r = await Promise.all(two.map(p => tell(p.b, { do: 'join', id: full })));
    assert.deepEqual(r.map(x => x.status).sort(), [200, 409]);
    assert.equal((await see(a.b)).guild!.people.length, GUILD_SEATS.first);
    const c = await person('ขยัน'), ids: string[] = [];
    for (let i = 0; i < 6; i++) ids.push(await found((await person('บ้าน' + i)).b, `Door${i} ${at()}`, { rule: 'APPROVAL' }));
    assert.deepEqual(await Promise.all(ids.slice(0, 5).map(async id => (await tell(c.b, { do: 'join', id })).status)), [200, 200, 200, 200, 200]);
    assert.equal((await tell(c.b, { do: 'join', id: ids[5] })).body.error, 'too-many');
    assert.equal((await tell(c.b, { do: 'join', id: ids[0] })).status, 200, 'one that was asked before');
    const open = await found((await person('เปิด')).b, 'Free ' + at());
    await tell(c.b, { do: 'join', id: open });
    assert.equal((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM guild_asks WHERE player_id = ?', c.id))!.n, 0, 'who has a guild asks nobody any more');
  });

  it('knows who may do what, and always has somebody who leads', async () => {
    const a = await person('ผู้นำ'), b = await person('รองหัว'), c = await person('ลูกบ้าน'), d = await person('คนนอก'), id = await found(a.b, 'Rank ' + at());
    for (const p of [b, c]) await tell(p.b, { do: 'join', id });
    const no = async (who: { b: Browser }, o: GuildOrder, status: number) => assert.equal((await tell(who.b, o)).status, status, JSON.stringify(o));
    await no(b, { do: 'role', id: c.id, role: 'OFFICER' }, 403);
    await no(b, { do: 'remove', id: a.id }, 403);
    await no(c, { do: 'edit', notice: 'ยึด', crest: 0, rule: 'OPEN', minFloor: 0 }, 403);
    await no(d, { do: 'remove', id: c.id }, 409);
    await no(a, { do: 'remove', id: d.id }, 404);
    await no(a, { do: 'remove', id: a.id }, 404);
    await no(a, { do: 'role', id: b.id, role: 'LEADER' } as unknown as GuildOrder, 400);
    await no(a, { do: 'constructor' } as unknown as GuildOrder, 400);
    await tell(a.b, { do: 'role', id: b.id, role: 'OFFICER' });
    assert.equal((await look(b.b)).guild!.role, 'OFFICER');
    await no(b, { do: 'remove', id: a.id }, 403);
    await tell(b.b, { do: 'remove', id: c.id });
    assert.equal((await look(c.b)).guild, undefined);
    assert.ok((await c.b.ask<Post>('GET', 'post')).body.letters.some(l => l.title.startsWith('ออกจากกิลด์')));
    await tell(c.b, { do: 'join', id });
    await tell(a.b, { do: 'leave' });
    const left = (await see(c.b)).guild!;
    assert.deepEqual(left.people.map(m => [m.name, m.role]), [['รองหัว', 'LEADER'], ['ลูกบ้าน', 'MEMBER']]);
    await tell(b.b, { do: 'lead', id: c.id });
    assert.deepEqual([(await look(c.b)).guild!.role, (await look(b.b)).guild!.role], ['LEADER', 'OFFICER']);
    await tell(c.b, { do: 'leave' });
    await tell(b.b, { do: 'leave' });
    assert.deepEqual((await see(d.b, id)).list, [], 'the last one closes the door');
  });

  it('grows with the check-ins of its members, one a day for each, whichever guild they are in', { skip: !!LIVE }, async () => {
    const a = await person('เช็กหนึ่ง'), b = await person('เช็กสอง'), id = await found(a.b, 'Grow ' + at());
    await tell(b.b, { do: 'join', id });
    const r = await play(a.b, order('guild.checkIn'), order('guild.checkIn'));
    assert.deepEqual([r.out, r.s.guild!.coins, r.s.guildDay!.streak], [[true, false], GUILD_CHECKIN_COINS, 1]);
    await play(b.b, order('guild.checkIn'));
    let g = (await see(a.b)).guild!;
    assert.deepEqual([g.exp, g.people.map(m => [m.today, m.points])], [2 * GUILD_CHECKIN_EXP, [[true, GUILD_CHECKIN_EXP], [true, GUILD_CHECKIN_EXP]]]);
    await tell(b.b, { do: 'leave' });
    clock += MINUTE;
    await tell(b.b, { do: 'join', id });
    const again = await play(b.b, order('guild.checkIn'));
    assert.deepEqual([again.out, again.s.guild!.coins], [[false], 0], 'in and out again brings no second one');
    assert.equal((await see(a.b)).guild!.exp, 2 * GUILD_CHECKIN_EXP);
    await db.run('UPDATE guilds SET exp = 1950 WHERE id = ?', id);
    clock += DAY;
    assert.equal((await play(a.b, order('guild.checkIn'))).s.guildDay!.streak, 2);
    g = (await see(a.b)).guild!;
    assert.deepEqual([g.exp, g.feed[0].kind, g.feed[0].text.includes('เลเวล 2')], [2050, 'up', true]);
    assert.deepEqual(g.people.map(m => m.today), [true, false]);
  });

  it('ranks the tower, the teams and the guilds, and hides what is not theirs to see', { skip: !!LIVE }, async () => {
    db = new FileDb(':memory:');
    const low = await person('ชั้นสาม', 3), first = await person('ถึงก่อน', 12);
    clock += MINUTE;
    const later = await person('ถึงทีหลัง', 12), fresh = await person('มือใหม่'), none = await signIn((await invite('ไม่มีชื่อ')).code);
    await give(low.id, s => { s.nightmareCleared = 1; s.cleared = 11; });
    clock += MINUTE;
    await play(low.b, order('profile', { portrait: 'aren', frame: 'wuxia', banner: undefined }));
    await play(none, order('mission.login'));
    const rank = async (b: Browser): Promise<Ranking> => (await b.ask<Ranking>('GET', 'ranking')).body, r = await rank(later.b);
    assert.deepEqual(r.tower.map(p => [p.place, p.name, p.cleared, p.nightmare, p.me]), [[1, 'ชั้นสาม', 11, 1, false], [2, 'ถึงก่อน', 12, 0, false], [3, 'ถึงทีหลัง', 12, 0, true]]);
    assert.equal(r.tower[0].look, 'aren/wuxia');
    assert.match(r.tower[1].look, /^bailong\/default$/, 'who chose no portrait is shown as the first of the team');
    assert.equal(r.power.length, 4, 'also the one who has not climbed, but not the one without a name');
    assert.ok(r.power.every((p, i) => p.power > 0 && (!i || p.power <= r.power[i - 1].power)));
    assert.ok(!JSON.stringify(r).includes('คนจริง'));
    const climbed = async () => (await one<{ at: number }>(db, 'SELECT climbed_at AS at FROM standings WHERE player_id = ?', first.id))!.at, was = await climbed();
    clock += DAY;
    await play(first.b, order('team.set', { team: [] }));
    assert.equal(await climbed(), was, 'another team is no other floor');
    assert.equal((await rank(first.b)).power.length, 3);
    const g1 = await found(low.b, 'Small ' + at()), g2 = await found(first.b, 'Large ' + at());
    await tell(later.b, { do: 'join', id: g2 });
    await play(later.b, order('guild.checkIn'));
    const g = (await rank(later.b)).guilds;
    assert.deepEqual(g.map(x => [x.place, x.id, x.members, x.leader, x.me]), [[1, g2, 2, 'ถึงก่อน', true], [2, g1, 1, 'ชั้นสาม', false]]);
    assert.equal((await rank(fresh.b)).tower[2].guild, g[0].name);
    await office.ask('POST', `admin/players/${low.id}`, { disabled: true }, admin);
    assert.equal((await rank(later.b)).tower[0].name, 'ถึงก่อน');
    assert.equal((await new Browser().ask('GET', 'ranking')).status, 401);
    for (let i = 0; i < 55; i++) { const id = crypto.randomUUID(); await db.run("INSERT INTO players (id, name, code_hash, code_end, created_at) VALUES (?, '', ?, '', 1)", id, id); await db.run("INSERT INTO standings (player_id, name, look, cleared, nightmare, power, climbed_at) VALUES (?, ?, '', 20, 9, 9, 1)", id, 'หุ่น' + i); }
    const far = (await rank(later.b)).tower;
    assert.deepEqual([far.length, far.at(-1)!.place, far.at(-1)!.me], [51, 57, true], 'the one who asks is told their place');
  });
});

describe('arena', { skip: !!LIVE }, () => {
  interface One { b: Browser; id: string }
  const SECOND = 1000;
  /** somebody with a name, a team and `floor` floors of the tower */
  async function comer(name: string, floor = 5): Promise<One> {
    const { id, code } = await invite(name), b = await signIn(code);
    await look(b);
    await give(id, s => { s.cleared = floor; });
    await play(b, order('island.name', { name }));
    return { b, id };
  }
  const view = async (o: One): Promise<ArenaView> => { const r = await o.b.ask<ArenaView>('GET', 'arena'); assert.equal(r.status, 200); return r.body; };
  const tell = <T>(o: One, body: ArenaOrder) => o.b.ask<T & { error?: string }>('POST', 'arena', body);
  /** the list shows this opponent and nobody else */
  const offer = (o: One, ...foes: One[]): Promise<number> => db.run('UPDATE arena SET foes = ? WHERE player_id = ?', JSON.stringify(foes.map(f => ({ id: f.id, beaten: false }))), o.id);
  const fresh = (): void => { db = new FileDb(':memory:'); clock = Date.UTC(2027, 0, 5, 5); };   // a Tuesday

  it('opens with the floor it asks for, and fills the list with keepers while there are few players', async () => {
    fresh();
    const low = await comer('เกาะเพิ่งเริ่ม', 2);
    assert.deepEqual((await low.b.ask('GET', 'arena')).body, { error: 'not-allowed' });
    const a = await comer('เกาะหนึ่ง'), b = await comer('เกาะสอง'), v = await view(a);
    assert.equal(v.points, ARENA_START); assert.equal(v.left, ARENA_TICKETS); assert.equal(v.place, 0);
    assert.equal(v.foes.length, ARENA_FOES);
    const real = v.foes.filter(f => !f.guard);
    assert.deepEqual(real.map(f => f.name), ['เกาะสอง'], 'nobody who is not in the arena yet, and not the player');
    assert.equal(real[0].team.length, 5); assert.ok(real[0].power > 0);
    assert.equal(new Set(v.foes.map(f => f.name)).size, ARENA_FOES);
    assert.deepEqual((await view(a)).foes, v.foes, 'the list stays until it is drawn again');
    assert.notDeepEqual((await tell<ArenaView>(a, { do: 'draw' })).body.foes.map(f => f.id), v.foes.map(f => f.id));
    assert.ok((await view(b)).foes.some(f => f.id === a.id));
  });

  it('lets a player in who climbed before there was an arena, as soon as they look', async () => {
    fresh();
    const old = await comer('เกาะเก่าแก่');
    await db.run('DELETE FROM arena'); await db.run('DELETE FROM standings');
    const v = await view(old);
    assert.equal(v.points, ARENA_START); assert.equal(v.foes.length, ARENA_FOES);
    assert.ok((await view(await comer('เกาะใหม่'))).foes.some(f => f.id === old.id), 'and others meet their team');
  });

  it('shows the other team first, and counts a fight as lost until it is won', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ');
    await offer(a, b);
    const seen = (await tell<ArenaBout>(a, { do: 'look', foe: b.id })).body;
    assert.equal(seen.rivals.length, 5); assert.ok(seen.rivals.every(u => u.stats.hp > 0 && !('heroUid' in u)));
    assert.equal((await view(a)).left, ARENA_TICKETS, 'a look costs nothing');
    const s = stakes(ARENA_START, ARENA_START), bout = (await tell<ArenaBout>(a, { do: 'begin', foe: b.id })).body;
    assert.ok(bout.id);
    let v = await view(a);
    assert.equal(v.left, ARENA_TICKETS - 1); assert.equal(v.points, ARENA_START - s.loss); assert.equal(v.log.length, 0);
    assert.equal((await tell(a, { do: 'end', fight: bout.id, win: true, time: 60 })).status, 409, 'nobody fights a minute in no time');
    clock += 30 * SECOND;
    assert.equal((await tell(a, { do: 'end', fight: bout.id, win: true, time: .5 })).status, 409, 'nor wins at once');
    const gold = (await look(a.b)).gold, won = (await tell<ArenaSpoils>(a, { do: 'end', fight: bout.id, win: true, time: 40 })).body;
    assert.deepEqual(won, { won: true, points: s.gain, after: ARENA_START + s.gain, gold: ARENA_GOLD.won });
    assert.deepEqual((await tell(a, { do: 'end', fight: bout.id, win: false, time: 1 })).body, won, 'the first word counts, however often it is asked');
    const state = await look(a.b);
    assert.equal(state.gold, gold + ARENA_GOLD.won);
    assert.equal(state.missions!.daily!.counts['BATTLE_WIN'], 1);
    v = await view(a);
    assert.equal(v.points, ARENA_START + s.gain); assert.equal(v.best, v.points); assert.equal(v.place, 1); assert.deepEqual([v.wins, v.losses], [1, 0]);
    assert.deepEqual([v.log[0].attacked, v.log[0].won, v.log[0].points, v.log[0].name, v.log[0].team.length], [true, true, s.gain, 'ผู้ตั้งรับ', 5]);
    assert.equal(v.foes.length, ARENA_FOES); assert.ok(v.foes.every(f => !f.beaten), 'all beaten: a new list');
  });

  it('tells the one who was attacked, and lets them answer once', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ'), s = stakes(ARENA_START, ARENA_START);
    await offer(a, b);
    const bout = (await tell<ArenaBout>(a, { do: 'begin', foe: b.id })).body;
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.arena, 0, 'not before it is over');
    clock += 60 * SECOND;
    await tell(a, { do: 'end', fight: bout.id, win: true, time: 50 });
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.arena, 1);
    let v = await view(b);
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.arena, 0);
    assert.equal(v.points, ARENA_START - s.foeLoss); assert.equal(v.left, ARENA_TICKETS);
    assert.deepEqual([v.log[0].attacked, v.log[0].won, v.log[0].name, v.log[0].points, v.log[0].revenge], [false, false, 'ผู้ท้าชิง', -s.foeLoss, true]);
    assert.equal((await tell(b, { do: 'begin', foe: 'revenge-' + bout.id })).status, 200);
    assert.deepEqual((await tell(b, { do: 'begin', foe: 'revenge-' + bout.id })).body, { error: 'gone' });
    v = await view(b);
    assert.equal(v.log.find(l => l.id === bout.id)!.revenge, false);
    assert.equal((await tell(a, { do: 'begin', foe: 'revenge-' + bout.id })).status, 404, 'the winner has nothing to answer');
  });

  it('gives points to a team that held, and leaves somebody who walks away with the loss', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ'), s = stakes(ARENA_START, ARENA_START);
    await offer(a, b);
    const bout = (await tell<ArenaBout>(a, { do: 'begin', foe: b.id })).body;
    clock += 60 * SECOND;
    assert.deepEqual((await tell(a, { do: 'end', fight: bout.id, win: false, time: 30 })).body, { won: false, points: -s.loss, after: ARENA_START - s.loss, gold: ARENA_GOLD.lost });
    assert.equal((await view(b)).points, ARENA_START + s.foeGain);
    assert.equal((await tell(b, { do: 'end', fight: bout.id, win: true, time: 30 })).status, 404, 'not the fight of this player');
    assert.equal((await tell<ArenaBout>(a, { do: 'begin', foe: b.id })).status, 200, 'who was not beaten may be tried again');
    clock += 10 * MINUTE;
    const v = await view(a);
    assert.equal(v.log[0].left, true); assert.ok(v.points < ARENA_START - s.loss);
    assert.equal((await view(b)).log.length, 1, 'nobody hears of a fight that was never ended');
  });

  it('has as many fights as the day, for whoever is on the list', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ');
    await offer(a, b);
    for (const foe of ['x', 'guard-1-900', a.id, 'revenge-x']) assert.equal((await tell(a, { do: 'begin', foe })).status, 404, foe);
    for (const body of [{ do: 'begin' }, { do: 'x' }, {}, { do: 'end', fight: 'x', win: 1, time: 3 }]) assert.equal((await a.b.ask('POST', 'arena', body)).status, 400, JSON.stringify(body));
    const all = await Promise.all(Array.from({ length: ARENA_TICKETS + 3 }, () => tell(a, { do: 'begin', foe: b.id })));
    assert.equal(all.filter(r => r.status === 200).length, ARENA_TICKETS);
    assert.deepEqual(all.find(r => r.status !== 200)!.body, { error: 'too-many' });
    assert.equal((await view(a)).left, 0);
    clock += DAY;
    assert.equal((await view(a)).left, ARENA_TICKETS);
    assert.equal((await tell(a, { do: 'begin', foe: b.id })).status, 200);
  });

  it('puts the team in the arena that was chosen for it, and follows what becomes of its heroes', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ'), s = await look(b.b);
    await offer(a, b);
    const who = async (): Promise<(string | undefined)[]> => (await tell<ArenaBout>(a, { do: 'look', foe: b.id })).body.rivals.map(u => u.heroId);
    assert.deepEqual(await who(), s.team.map(t => s.heroes.find(h => h.uid === t.uid)!.templateId));
    const last = s.heroes.at(-1)!;
    await play(b.b, order('team.arena', { team: [{ uid: last.uid, r: 1, c: 1 }, { uid: 9999, r: 0, c: 0 }] }));
    assert.deepEqual(await who(), [last.templateId]);
    await play(b.b, order('team.set', { team: [] }));
    assert.deepEqual(await who(), [last.templateId], 'the team of now does not matter any more');
    await play(b.b, order('team.arena', { team: [] }));
    assert.equal((await tell(a, { do: 'look', foe: b.id })).status, 404, 'who has no team at all is nobody to fight');
  });

  it('ends the week once: a letter for everybody who fought, and half of the way back', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ');
    await offer(a, b);
    await tell(a, { do: 'begin', foe: b.id });
    await db.run('UPDATE arena SET points = 1321 WHERE player_id = ?', a.id);
    clock += 7 * DAY;
    await Promise.all([a.b.ask('GET', 'me'), b.b.ask('GET', 'me'), a.b.ask('GET', 'arena')]);
    const post = async (o: One) => (await o.b.ask<Post>('GET', 'post')).body.letters.filter(l => l.title.includes('รางวัลประจำสัปดาห์'));
    const letters = await post(a);
    assert.equal(letters.length, 1);
    assert.match(letters[0].title, /แพลทินัม/); assert.match(letters[0].body[0], /1321 แต้ม อันดับ 1 /); assert.ok(letters[0].rewards.some(r => r.id === 'gems' && r.count > 0));
    assert.equal((await post(b)).length, 0, 'who did not fight gets nothing');
    const v = await view(a);
    assert.equal(v.points, 1160); assert.equal(v.place, 0); assert.deepEqual([v.wins, v.losses], [0, 0]);
    const gems = (await look(a.b)).gems;
    await play(a.b, order('mail.claim', { id: letters[0].id }), order('mail.claim', { id: letters[0].id }));
    assert.equal((await look(a.b)).gems, gems + letters[0].rewards.find(r => r.id === 'gems')!.count);
    clock += DAY;
    await a.b.ask('GET', 'me');
    assert.equal((await view(a)).points, 1160, 'once');
  });

  it('has a board of its own', async () => {
    fresh();
    const a = await comer('ผู้ท้าชิง'), b = await comer('ผู้ตั้งรับ');
    await offer(a, b);
    assert.deepEqual((await a.b.ask<Ranking>('GET', 'ranking')).body.arena, []);
    await tell(a, { do: 'begin', foe: b.id });
    const r = (await b.b.ask<Ranking>('GET', 'ranking')).body.arena;
    assert.deepEqual(r.map(x => [x.place, x.name, x.points]), [[1, 'ผู้ท้าชิง', ARENA_START - stakes(ARENA_START, ARENA_START).loss]]);
  });
});

describe('chat', { skip: !!LIVE }, () => {
  interface One { b: Browser; id: string }
  async function speaker(name: string): Promise<One> {
    const { id, code } = await invite('ชื่อในสมุดของ ' + name), b = await signIn(code);
    await play(b, order('island.name', { name }));
    return { b, id };
  }
  const say = (o: One, text: string, room = 'world', after = 0) => { clock += 5000; return o.b.ask<Chat & { error?: string }>('POST', 'chat', { do: 'say', room, text, after }); };
  const read = async (o: One, room = 'world', after = 0): Promise<Chat> => (await o.b.ask<Chat>('GET', `chat?room=${room}&after=${after}`)).body;
  const fresh = (): void => { db = new FileDb(':memory:'); clock = Date.UTC(2027, 0, 5, 5); };

  it('carries a line to everybody, under the name of the island', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง');
    assert.deepEqual((await a.b.ask<Me>('GET', 'me')).body.chat, { world: 0, guild: 0, recruit: 0, people: 0, waiting: 0 });
    const mine = (await say(a, '  สวัสดี\nทุกคน\u200b ')).body;
    assert.deepEqual(mine.lines.map(l => [l.text, l.me, l.name]), [['สวัสดี ทุกคน', true, 'เกาะหนึ่ง']]);
    const theirs = await read(b);
    assert.deepEqual(theirs.lines.map(l => [l.text, l.me, l.name, l.guild]), [['สวัสดี ทุกคน', false, 'เกาะหนึ่ง', '']]);
    assert.ok(!JSON.stringify(theirs).includes('ชื่อในสมุด'));
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.chat!.world, theirs.lines[0].id);
    assert.deepEqual((await read(b, 'world', theirs.lines[0].id)).lines, []);
    assert.deepEqual((await say(b, 'ดีจ้า', 'world', theirs.lines[0].id)).body.lines.map(l => l.text), ['ดีจ้า']);
  });

  it('keeps what a guild says inside the guild', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง'), c = await speaker('เกาะสาม');
    assert.equal((await say(a, 'มีใครไหม', 'guild')).status, 409);
    const g = (await a.b.ask<GuildSeen>('POST', 'guild', { do: 'found', name: 'กิลด์คุย', crest: 0, rule: 'OPEN', minFloor: 0 })).body.guild!;
    await b.b.ask('POST', 'guild', { do: 'join', id: g.id });
    await say(a, 'คืนนี้ตีบอสกัน', 'guild');
    const line = (await read(b, 'guild')).lines[0];
    assert.deepEqual([line.text, line.guild, line.role], ['คืนนี้ตีบอสกัน', 'กิลด์คุย', 'LEADER']);
    assert.deepEqual((await read(c, 'guild')).lines, []); assert.deepEqual((await read(c)).lines, []);
    assert.equal((await c.b.ask<Me>('GET', 'me')).body.chat!.guild, 0);
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.chat!.guild, line.id);
    assert.equal((await c.b.ask('POST', 'chat', { do: 'flag', room: 'guild', id: line.id, after: 0 })).status, 409);
  });

  it('shows the guild of whoever looks for players, with what one needs to join', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง');
    await a.b.ask('POST', 'guild', { do: 'found', name: 'กิลด์รับคน', crest: 2, rule: 'APPROVAL', minFloor: 3 });
    await say(a, 'รับคนเล่นทุกวัน', 'recruit'); await say(b, 'หากิลด์ครับ', 'recruit');
    const { lines, marks } = await read(b, 'recruit');
    assert.deepEqual({ ...lines[0].card, id: 0 }, { id: 0, name: 'กิลด์รับคน', crest: 2, exp: 0, members: 1, rule: 'APPROVAL', minFloor: 3 });
    assert.equal(lines[1].card, undefined); assert.equal(marks.recruit, lines[1].id); assert.equal(marks.world, 0);
    await say(a, 'สวัสดี'); assert.equal((await read(b)).lines[0].card, undefined, 'only there');
  });

  it('lets two talk alone: nobody else reads it, and it is unread until the room was opened', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง'), c = await speaker('เกาะสาม');
    const signs = async (o: One) => (await o.b.ask<Me>('GET', 'me')).body.chat!, known = async (o: One) => (await o.b.ask<ChatPeople>('GET', 'chat/people')).body;
    assert.equal((await say(a, 'ชวนมากิลด์', '@' + b.id)).status, 200);
    const last = (await say(a, 'ว่าไง', '@' + b.id)).body.lines.at(-1)!;
    assert.deepEqual([(await signs(b)).people, (await signs(b)).waiting, (await signs(a)).waiting, (await signs(c)).people], [last.id, 1, 0, 0]);
    assert.deepEqual((await known(b)).people.map(p => [p.who, p.name, p.text, p.me, p.fresh]), [[a.id, 'เกาะหนึ่ง', 'ว่าไง', false, true]]);
    assert.deepEqual((await known(a)).people.map(p => [p.who, p.me, p.fresh]), [[b.id, true, false]]);
    const seen = await read(b, '@' + a.id);
    assert.deepEqual([seen.lines.map(l => l.text), seen.marks.waiting], [['ชวนมากิลด์', 'ว่าไง'], 0]);
    assert.equal((await signs(b)).waiting, 0); assert.equal((await known(b)).people[0].fresh, false);
    assert.deepEqual((await read(c, '@' + a.id)).lines, []); assert.deepEqual((await read(c)).lines, []); assert.deepEqual((await known(c)).people, []);
    await say(c, 'อีกคน', '@' + b.id); await say(a, 'มาอีก', '@' + b.id);
    assert.equal((await signs(b)).waiting, 2); assert.deepEqual((await known(b)).people.map(p => p.name), ['เกาะหนึ่ง', 'เกาะสาม']);
    for (const room of ['@' + a.id, '@00000000-0000-0000-0000-000000000000']) assert.equal((await say(a, 'x', room)).status, 404, 'not with oneself, not with nobody');
  });

  it('whoever is not wanted is not heard, and cannot write to that player', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง'), c = await speaker('เกาะสาม');
    await say(a, 'รบกวน'); await say(c, 'ดี'); await say(a, 'รบกวนอีก', '@' + b.id);
    const left = (await b.b.ask<ChatPeople>('POST', 'chat', { do: 'block', who: a.id })).body;
    assert.deepEqual([left.people, left.blocked.map(p => p.name)], [[], ['เกาะหนึ่ง']]);
    assert.deepEqual((await read(b)).lines.map(l => l.text), ['ดี']); assert.deepEqual((await read(c)).lines.map(l => l.text), ['รบกวน', 'ดี']);
    assert.equal((await b.b.ask<Me>('GET', 'me')).body.chat!.waiting, 0);
    assert.deepEqual((await say(a, 'ยังได้ไหม', '@' + b.id)).body, { error: 'refused' }); assert.equal((await say(b, 'ไม่', '@' + a.id)).status, 403);
    assert.deepEqual((await b.b.ask<ChatFound>('GET', 'chat/find?name=' + encodeURIComponent('เกาะ'))).body.found.map(p => p.name), ['เกาะสาม']);
    assert.deepEqual((await b.b.ask<ChatPeople>('POST', 'chat', { do: 'unblock', who: a.id })).body.blocked, []);
    assert.equal((await read(b)).lines.length, 2); assert.equal((await say(a, 'กลับมาแล้ว', '@' + b.id)).status, 200);
    await office.ask('POST', 'admin/players/' + a.id, { disabled: true }, admin);
    assert.equal((await read(b, '@' + a.id)).lines.length, 2, 'what was said stays'); assert.deepEqual((await say(b, 'ไปไหน', '@' + a.id)).body, { error: 'refused' });
  });

  it('finds people by a part of their name, and without one those of the guild first', async () => {
    fresh();
    const a = await speaker('Dawn Isle'), b = await speaker('เกาะรุ่งอรุณ'), c = await speaker('อรุณเบิกฟ้า'); await speaker('เงียบเหงา');
    const found = async (o: One, name = '') => (await o.b.ask<ChatFound>('GET', 'chat/find?name=' + encodeURIComponent(name))).body.found.map(p => p.name).sort();
    assert.deepEqual(await found(a, 'อรุณ'), ['อรุณเบิกฟ้า', 'เกาะรุ่งอรุณ']); assert.deepEqual(await found(b, 'DAWN'), ['Dawn Isle']); assert.deepEqual(await found(a), []);
    const g = (await a.b.ask<GuildSeen>('POST', 'guild', { do: 'found', name: 'กิลด์อรุณ', crest: 0, rule: 'OPEN', minFloor: 0 })).body.guild!;
    await b.b.ask('POST', 'guild', { do: 'join', id: g.id }); await say(c, 'มีใครไหม');
    const r = (await a.b.ask<ChatFound>('GET', 'chat/find?name=')).body.found;
    assert.deepEqual(r.map(p => [p.name, p.guild]), [['เกาะรุ่งอรุณ', 'กิลด์อรุณ'], ['อรุณเบิกฟ้า', '']]); assert.ok(!JSON.stringify(r).includes('ชื่อในสมุด'));
  });

  it('what two say alone reaches the admin only when one of them reports it', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง');
    await say(a, 'ความลับ', '@' + b.id); await say(a, 'คำหยาบ', '@' + b.id);
    const desk = async () => (await office.ask<AdminChat>('GET', 'admin/chat', undefined, admin)).body.lines.map(l => [l.text, l.room]);
    assert.deepEqual(await desk(), []);
    const rude = (await read(b, '@' + a.id)).lines[1].id;
    assert.equal((await b.b.ask('POST', 'chat', { do: 'flag', room: '@' + a.id, id: rude, after: 0 })).status, 200);
    assert.deepEqual(await desk(), [['คำหยาบ', 'ส่วนตัวถึง เกาะสอง']]);
  });

  it('takes no nonsense and no flood', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), nobody = await signIn((await invite('ไม่มีชื่อเกาะ')).code);
    for (const body of [{ do: 'say', room: 'world', after: 0, text: ' \n ' }, { do: 'say', room: 'g:1', after: 0, text: 'x' }, { do: 'say', room: 'world', text: 'x'.repeat(5000), after: 0 }, { do: 'x' }, { do: 'block' }, { do: 'say', room: '@x', after: 0, text: 'x' }]) { clock += 5000; assert.equal((await a.b.ask('POST', 'chat', body)).status, 400, JSON.stringify(body).slice(0, 60)); }
    assert.equal((await nobody.ask('POST', 'chat', { do: 'say', room: 'world', text: 'hi', after: 0 })).status, 409);
    assert.equal([...(await say(a, 'ก'.repeat(400))).body.lines[0].text].length, 160);
    assert.equal((await a.b.ask('POST', 'chat', { do: 'say', room: 'world', text: 'ทันที', after: 0 })).status, 429);
    clock += MINUTE;
    let last = 200;
    for (let i = 0; i < 20; i++) { clock += 1500; last = (await a.b.ask('POST', 'chat', { do: 'say', room: 'world', text: 'บรรทัด ' + i, after: 0 })).status; }
    assert.equal(last, 429);
    assert.equal((await a.b.ask('GET', 'chat?room=x')).status, 400);
    assert.equal((await new Browser().ask('GET', 'chat?room=world')).status, 401);
  });

  it('lets the admin see what was told, take a line away and a voice for a while', async () => {
    fresh();
    const a = await speaker('เกาะหนึ่ง'), b = await speaker('เกาะสอง');
    await say(a, 'คำหยาบ'); await say(a, 'คำดี');
    const lines = (await read(b)).lines;
    assert.equal((await b.b.ask('POST', 'chat', { do: 'flag', room: 'world', id: lines[0].id, after: 0 })).status, 200);
    await b.b.ask('POST', 'chat', { do: 'flag', room: 'world', id: lines[0].id, after: 0 });
    assert.equal((await a.b.ask('POST', 'chat', { do: 'flag', room: 'world', id: lines[0].id, after: 0 })).status, 404, 'not one of their own');
    const desk = (await office.ask<AdminChat>('GET', 'admin/chat', undefined, admin)).body.lines;
    assert.deepEqual([desk[0].text, desk[0].flags, desk[0].name, desk[0].island], ['คำหยาบ', 1, 'ชื่อในสมุดของ เกาะหนึ่ง', 'เกาะหนึ่ง']);
    assert.equal((await office.ask<AdminChat>('DELETE', 'admin/chat/' + lines[0].id, undefined, admin)).body.lines.find(l => l.id === lines[0].id)!.gone, true);
    assert.equal((await b.b.ask('DELETE', 'admin/chat/' + lines[1].id)).status, 401);
    const after = await read(b, 'world', lines[1].id);
    assert.deepEqual(after.gone, [lines[0].id]);
    assert.deepEqual((await read(b)).lines.map(l => l.text), ['คำดี']);
    assert.equal((await office.ask('POST', 'admin/players/' + a.id, { mute: 24 }, admin)).status, 200);
    assert.deepEqual((await say(a, 'ยังพูดได้ไหม')).body, { error: 'muted' });
    assert.ok((await read(a)).mutedUntil! > clock);
    clock += 25 * 3_600_000;
    assert.equal((await say(a, 'กลับมาแล้ว')).status, 200);
  });
});

describe('the test rooms', () => {
  it('are open to whom the admin lets in, and to nobody else', async () => {
    const a = await invite('จีเอ็ม'), b = await signIn(a.code);
    assert.equal((await b.ask<Me>('GET', 'me')).body.player!.gm, undefined);
    assert.equal((await office.ask('POST', 'admin/players/' + a.id, { gm: true }, admin)).status, 200);
    assert.deepEqual((await b.ask<Me>('GET', 'me')).body.player, { id: a.id, name: 'จีเอ็ม', gm: true });
    assert.equal((await office.ask<AdminList>('GET', 'admin/players', undefined, admin)).body.players.find(p => p.id === a.id)!.gm, true);
    assert.equal((await office.ask('POST', 'admin/players/' + a.id, { gm: false }, admin)).status, 200);
    assert.equal((await b.ask<Me>('GET', 'me')).body.player!.gm, undefined);
    assert.equal((await b.ask('POST', 'admin/players/' + a.id, { gm: true })).status, 401);
  });
});

describe('what went wrong', () => {
  const place = { page: '/battle?floor=7', version: 'KCZXEBYZ', screen: '844×390 @3', device: 'iPhone' };
  const report = (b: Browser, more: object = {}) => b.ask('POST', 'report', { topic: 'stuck', text: 'ค้างตอนกดอัลติ', place, faults: ['TypeError: x'], ...more });
  const problems = async (): Promise<AdminProblems> => (await office.ask<AdminProblems>('GET', 'admin/problems', undefined, admin)).body;
  const open = async (): Promise<number> => (await office.ask<AdminList>('GET', 'admin/players', undefined, admin)).body.problems;

  it('brings what a player writes to the admin, until it was looked after', async () => {
    const a = await invite('ผู้แจ้ง'), b = await signIn(a.code), before = await open();
    await look(b);
    assert.equal((await report(b)).status, 200);
    assert.equal(await open(), before + 1);
    const r = (await problems()).reports.find(x => x.player === a.id)!;
    assert.deepEqual([r.name, r.topic, r.text, r.done, r.faults, r.place], ['ผู้แจ้ง', 'stuck', 'ค้างตอนกดอัลติ', false, ['TypeError: x'], place]);
    const after = (await office.ask<AdminProblems>('POST', 'admin/problems/' + r.id, { done: true }, admin)).body;
    assert.equal(after.reports.find(x => x.id === r.id)!.done, true);
    assert.equal(await open(), before);
    assert.equal((await office.ask('POST', 'admin/problems/999999', { done: true }, admin)).status, 404);
    assert.equal((await office.ask('POST', 'admin/problems/' + r.id, { done: 'ja' }, admin)).status, 400);
  });

  it('takes reports from players only, no nonsense, and not without end', async () => {
    const b = await signIn((await invite('ขยัน')).code);
    assert.equal((await report(new Browser())).status, 401);
    for (const bad of [{ topic: 'x' }, { text: ' ' }, { text: 5 }, { place: null }, { faults: 'no' }]) assert.equal((await report(b, bad)).status, 400, JSON.stringify(bad));
    assert.equal((await report(b, { text: 'ก'.repeat(5000) })).status, 200);   // cut, not refused
    let last = 0;
    for (let i = 0; i < 20; i++) last = (await report(b)).status;
    assert.equal(last, 429);
    assert.equal((await b.ask('GET', 'admin/problems')).status, 401);
  });

  it('counts an error that many games meet as one, also before anybody signed in', async () => {
    const message = 'TypeError: of test ' + tag(), stack = 'TypeError: of test\n    at y (https://game.test/chunk-A.js:1:22)', from = { 'x-test-ip': '7.7.7.7' };
    const a = await signIn((await invite('หนึ่ง')).code, from), b = await signIn((await invite('สอง')).code, from), nobody = new Browser(from);
    for (const who of [a, a, b, nobody]) assert.equal((await who.ask('POST', 'fault', { message, stack, place })).status, 200);
    assert.equal((await nobody.ask('POST', 'fault', { message, stack, place: { ...place, version: 'NEWER' } })).status, 200);
    const mine = (await problems()).faults.filter(f => f.message === message);
    assert.deepEqual(mine.map(f => [f.place.version, f.times, f.players, f.names]).sort(), [['KCZXEBYZ', 4, 2, ['สอง', 'หนึ่ง']], ['NEWER', 1, 0, []]]);
    const gone = mine.find(f => f.times === 4)!;
    assert.equal((await office.ask<AdminProblems>('DELETE', 'admin/problems/' + gone.id, undefined, admin)).body.faults.some(f => f.id === gone.id), false);
    await a.ask('POST', 'fault', { message, stack, place });
    assert.equal((await problems()).faults.find(f => f.message === message && f.place.version === 'KCZXEBYZ')!.times, 1);
  });

  it('is not flooded by a page that went mad', { skip: !!LIVE }, async () => {
    const mad = new Browser({ 'x-test-ip': '8.8.8.8' }), codes: number[] = [];
    for (let i = 0; i < 70; i++) codes.push((await mad.ask('POST', 'fault', { message: 'mad ' + i, stack: '', place })).status);
    assert.deepEqual([codes.filter(c => c === 200).length, codes.at(-1)], [60, 429]);
    assert.equal((await mad.ask('POST', 'fault', { message: '', stack: '', place })).status, 429);
    clock += 16 * MINUTE;
    assert.equal((await mad.ask('POST', 'fault', { message: '', stack: '', place })).status, 400);
    for (let k = 0; k < 4; k++) { const more = new Browser({ 'x-test-ip': '9.9.9.' + k }); for (let i = 0; i < 60; i++) await more.ask('POST', 'fault', { message: `mad ${k} ${i}`, stack: '', place }); }
    assert.equal((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM faults'))!.n, 200);
  });
});

describe('orders', () => {
  it('have one name each, and every one is known', () => {
    assert.ok(ACTIONS.size >= 45);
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
    assert.equal((await one<{ n: number }>(db, 'SELECT COUNT(*) AS n FROM schema_step'))!.n, 7);
  });

  it('a database of the first version keeps its players, its saves and the last device of each', async () => {
    const old = new FileDb(':memory:');
    await migrate(old);
    for (const sql of [...['fault_players', 'faults', 'reports'].map(t => 'DROP TABLE ' + t), 'ALTER TABLE players DROP COLUMN gm', 'DELETE FROM schema_step WHERE step = 7', ...['chat_talks', 'chat_blocks', 'chat_flags', 'chat', 'arena_fights', 'arena'].map(t => 'DROP TABLE ' + t), 'ALTER TABLE players DROP COLUMN muted_until', 'DELETE FROM schema_step WHERE step = 6', ...['post', 'guild_feed', 'guild_asks', 'guild_members', 'guilds', 'standings', 'marks'].map(t => 'DROP TABLE ' + t), 'DELETE FROM schema_step WHERE step = 5', 'ALTER TABLE saves DROP COLUMN answers', 'DELETE FROM schema_step WHERE step = 4', 'DROP INDEX players_google', 'ALTER TABLE players DROP COLUMN google_hash', 'DELETE FROM schema_step WHERE step = 3', 'ALTER TABLE sessions DROP COLUMN taken_by', 'ALTER TABLE sessions DROP COLUMN taken_at', 'DELETE FROM schema_step WHERE step = 2']) await old.run(sql);
    for (const p of ['a', 'b']) await old.run('INSERT INTO players (id, name, code_hash, code_end, created_at) VALUES (?, ?, ?, ?, 1)', p, p, p, p);
    for (const [hash, p] of [['a1', 'a'], ['b1', 'b'], ['a2', 'a']]) await old.run("INSERT INTO sessions (token_hash, player_id, device, seen_at, ends_at) VALUES (?, ?, '', 1, 9)", hash, p);
    await old.run(`INSERT INTO saves (player_id, rev, tag, envelope, bytes, island, cleared, heroes, gems, device, saved_at) VALUES ('a', 1, 't', '{"state":{"nightmareCleared":2}}', 1, 'เกาะเก่า', 12, 13, 5, '', 77)`);
    const again = Object.assign(Object.create(FileDb.prototype) as FileDb, { sqlite: old.sqlite });
    await migrate(again);
    assert.deepEqual((await again.all<{ token_hash: string }>('SELECT token_hash FROM sessions WHERE taken_at IS NULL ORDER BY token_hash')).map(s => s.token_hash), ['a2', 'b1']);
    assert.equal((await again.all('SELECT 1 FROM players')).length, 2);
    assert.deepEqual({ ...(await one(again, 'SELECT * FROM standings'))! }, { player_id: 'a', name: 'เกาะเก่า', look: '', cleared: 12, nightmare: 2, power: 0, climbed_at: 77 }, 'and everybody stands on the lists at once');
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
