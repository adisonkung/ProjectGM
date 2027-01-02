import { withSwitches } from '../../../testing/switches';
import { TestBed } from '@angular/core/testing';
import { ORDERS, type SaveHead, type Taken } from '../../../../server/src/wire';
import { nameIsland } from '../actions/account';
import { ACTIONS } from '../actions/all';
import { takeLetter } from '../actions/daily';
import { enhanceGear } from '../actions/gear';
import { type Outcome, perform } from '../actions/perform';
import { summon } from '../actions/summon';
import { fieldTeam } from '../actions/team';
import { newGameState } from '../data/starter';
import type { GameState } from '../models/game-state';
import type { MailDef } from '../models/mail';
import { prepare } from '../rules/save';
import { CLOUD_FETCH, CloudService, LOOK, MOST, QUIET } from './cloud.service';
import { GO_TO, GoogleService } from './google.service';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

const SAVE = 'projectgm-save-v1';
const OURS = /^(projectgm-save|eldervane-cloud|eldervane-online)/;

/** the backend as the game sees it (server/src/api.ts), with a switch for the line */
class Server {
  line: 'up' | 'down' | 'html' | 'lost-answer' | 'no-downloads' | 'refuses' = 'up';
  online = true;
  log: string[] = [];
  /** how far its clock is ahead of the one of this device */
  ahead = 0;
  readonly codes: Record<string, { id: string; name: string }> = { AAAA: { id: 'a', name: 'เอ' }, BBBB: { id: 'b', name: 'บี' } };
  /** Google account -> code */
  readonly accounts: Record<string, string> = {};
  readonly saves: Record<string, { rev: number; state: GameState; answers: Record<string, Outcome[]> }> = {};
  /** the cookie of the device that is in use, and whether another one took its place */
  who: string | null = null;
  taken: Taken | null = null;
  /** somebody signed in: every other device of this player is out */
  signedIn = (_id: string): void => {};
  /** letters, and who waits at the door of the guild */
  post = { rev: 1, letters: [] as MailDef[], notices: [] };
  asks = 0;
  /** holds an answer back until it is called */
  hold: Promise<void> | null = null;

  head(id: string): SaveHead | null {
    const s = this.saves[id];
    return s ? { rev: s.rev, tag: 't', at: 1000 + s.rev, device: 'Test', island: s.state.island?.name ?? '', cleared: s.state.cleared, heroes: s.state.heroes.length, gems: s.state.gems, bytes: 1 } : null;
  }

  readonly fetch = async (path: string, init: RequestInit): Promise<Response> => {
    this.log.push(init.method + ' ' + path);
    if (this.line === 'down' || (this.line === 'no-downloads' && init.method + path === 'GETsave')) throw new TypeError('offline');
    if (this.line === 'html') return new Response('<!doctype html>', { headers: { 'content-type': 'text/html' } });
    const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8' } });
    const me = (): Response => { const p = Object.values(this.codes).find(c => c.id === this.who) ?? null; return json({ online: this.online, google: '1-a.apps.googleusercontent.com', player: p, save: p && this.head(p.id), ...(p ? { post: this.post.rev, asks: this.asks } : {}), ...(!p && this.taken ? { taken: this.taken } : {}) }); };
    const body = init.body ? JSON.parse(init.body as string) : null;
    switch (init.method + ' ' + path) {
      case 'GET me': return me();
      case 'POST google': return json({ nonce: 'abc' });
      case 'POST login':
        if (body.google === 'old') return json({ error: 'bad-google' }, 401);
        if (body.google && !this.accounts[body.google] && !body.code) return json({ error: 'need-code' }, 403);
        if (body.google) this.accounts[body.google] ??= body.code;
        body.code = this.accounts[body.google] ?? body.code;
        if (!this.codes[body.code]) return json({ error: 'bad-code' }, 401); this.who = this.codes[body.code].id; this.taken = null; this.signedIn(this.who); return me();
      case 'POST logout': this.who = null; return json({});
    }
    const id = this.who, now = Date.now() + this.ahead;
    if (!id) return json({ error: 'signed-out' }, 401);
    if (path === 'post') return json(this.post);
    if (path === 'guild') return this.line === 'refuses' ? json({ error: 'full' }, 409) : json({ guild: null, list: [], asked: body ? [body.id] : [] });
    const has = this.saves[id] ??= { rev: 1, state: newGameState(), answers: {} }, was = prepare(JSON.parse(JSON.stringify(has.state)), now);
    if (!was) return json({ error: 'bad-save' }, 409);
    if (init.method === 'GET') return json({ save: this.head(id), now, state: was });
    if (this.line === 'refuses') return json({ error: 'bad-request' }, 400);
    expect(body.list.length).toBeLessThanOrEqual(ORDERS);
    if (!has.answers[body.tag]) {
      const r = perform(was, body.list, name => ACTIONS.get(name), { now, luck: Math.random, post: this.post });
      has.state = r.state; has.rev++; has.answers[body.tag] = r.outcomes;
    }
    const answer = json({ save: this.head(id), now, outcomes: has.answers[body.tag], state: has.state });
    await this.hold;
    if (this.line === 'lost-answer') throw new TypeError('the line broke after the write');
    return answer;
  };
}

describe('CloudService', () => {
  withSwitches('freeSummons');
  let server: Server, cloud: CloudService, save: SaveService;
  const drawers: Record<string, { store: Record<string, string>; who: string | null; taken?: Taken | null }> = {};
  let device = '';
  const gone: string[] = [];
  const mine = () => Object.keys(localStorage).filter(k => OURS.test(k));

  /** Put this device away and take another one (or the same again: a new start of the game). */
  async function on(name: string, wait = true): Promise<void> {
    if (device) { TestBed.flushEffects(); drawers[device] = { store: Object.fromEntries(mine().map(k => [k, localStorage.getItem(k)!])), who: server.who, taken: server.taken }; }
    TestBed.resetTestingModule();
    mine().forEach(k => localStorage.removeItem(k));
    Object.entries(drawers[name]?.store ?? {}).forEach(([k, v]) => localStorage.setItem(k, v));
    server.who = drawers[name]?.who ?? null;
    server.taken = drawers[name]?.taken ?? null;
    device = name;
    TestBed.configureTestingModule({ providers: [{ provide: CLOUD_FETCH, useValue: server.fetch }, { provide: GO_TO, useValue: (url: string) => gone.push(url) }] });
    cloud = TestBed.inject(CloudService);
    save = TestBed.inject(SaveService);
    TestBed.inject(MissionService).login();   // the app does this at every start
    if (wait) await cloud.ready();
  }
  /** a player who does something: the island gets another name */
  const play = (n: number) => { save.do(nameIsland, { name: 'เกาะ ' + n }); TestBed.flushEffects(); };
  const named = () => save.state().island!.name;
  const up = (who = 'a') => server.saves[who]?.state.island?.name;
  const summons = (who = 'a') => server.saves[who]?.state.missions?.daily?.counts.SUMMON ?? 0;
  const ask = () => { const r = save.ask(summon, { n: 1 }); TestBed.flushEffects(); return r; };
  const acts = () => server.log.filter(l => l === 'POST act').length;
  /** a save, or a trace of one, on this device */
  const onDevice = () => { TestBed.flushEffects(); return mine().filter(k => k !== 'eldervane-online'); };
  const settle = () => new Promise(done => setTimeout(done, 20));

  let kept: [string, string][];
  beforeEach(() => { kept = mine().map(k => [k, localStorage.getItem(k)!]); mine().forEach(k => localStorage.removeItem(k)); Object.keys(drawers).forEach(k => delete drawers[k]); device = ''; server = new Server();
    server.signedIn = id => Object.entries(drawers).forEach(([name, d]) => { if (name !== device && d.who === id) { d.who = null; d.taken = { device: 'iPhone', at: 5 }; } }); });
  afterEach(() => { TestBed.resetTestingModule(); mine().forEach(k => localStorage.removeItem(k)); kept.forEach(([k, v]) => localStorage.setItem(k, v)); });

  it('where nobody can sign in the page does everything itself and the device keeps the save', async () => {
    for (const before of [() => server.line = 'html', () => { server.line = 'up'; server.online = false; }]) {
      before();
      await on('pc');
      expect(cloud.status()).toBe('off');
      expect(cloud.mayPlay()).toBeTrue();
      expect(cloud.player()).toBeNull();
      play(5);
      expect((await ask())!.length).toBe(1);
      await cloud.flush();
      expect(new Set(server.log)).toEqual(new Set(['GET me']));
      expect(JSON.parse(localStorage.getItem(SAVE)!).island.name).toBe('เกาะ 5');
      await on('pc');
      expect(named()).toBe('เกาะ 5');
    }
  });

  it('a server with accounts clears what older versions left on the device, and nothing is written there again', async () => {
    drawers['pc'] = { store: { [SAVE]: JSON.stringify({ ...newGameState(), gems: 77 }), 'projectgm-save-backup': '{}', 'eldervane-cloud': '{}', 'eldervane-cloud-save-x': '{}' }, who: null };
    await on('pc');
    expect(cloud.status()).toBe('out');
    expect(cloud.mayPlay()).toBeFalse();
    expect(save.state().gems).toBe(newGameState().gems);
    expect(onDevice()).toEqual([]);
    expect(await cloud.login('NOPE')).toBe('bad-code');
    expect(cloud.mayPlay()).toBeFalse();
    expect(await cloud.login('AAAA')).toBeNull();
    expect(cloud.mayPlay()).toBeTrue();
    expect(cloud.player()!.name).toBe('เอ');
    play(78); await cloud.flush();
    expect([up(), cloud.sync()]).toEqual(['เกาะ 78', 'saved']);
    expect(server.saves['a'].state.missions!.daily!.counts.LOGIN).toBe(1);
    expect(onDevice()).toEqual([]);

    await on('phone');
    expect(await cloud.login('AAAA')).toBeNull();
    expect(named()).toBe('เกาะ 78');
    expect(onDevice()).toEqual([]);
  });

  it('a start needs the server: without it nobody plays, and nobody gets an empty game', async () => {
    await twoDevices();
    for (const line of ['down', 'html'] as const) {
      server.line = line;
      await on('phone');
      expect([cloud.status(), cloud.mayPlay()]).withContext(line).toEqual(['away', false]);
    }
    server.line = 'up'; server.online = false;                // an empty database by mistake
    await on('phone');
    expect([cloud.status(), cloud.mayPlay()]).toEqual(['away', false]);
    server.online = true;
    await cloud.check();
    expect([cloud.mayPlay(), named()]).toEqual([true, 'เกาะ 1']);
  });

  /** the computer, then the phone, which now has the place */
  async function twoDevices(): Promise<void> {
    await on('pc'); await cloud.login('AAAA'); play(1); await cloud.flush();
    await on('phone'); await cloud.login('AAAA'); await cloud.flush();
  }
  /** what the server does when the same player signs in somewhere else */
  const elsewhere = () => { server.who = null; server.taken = { device: 'iPhone', at: 5 }; };

  it('going from device to device asks for the code and for nothing else', async () => {
    await twoDevices();
    for (const [name, n] of [['pc', 10], ['phone', 20], ['pc', 30], ['phone', 50]] as const) {
      const before = up();
      await on(name);
      expect([cloud.status(), cloud.taken()?.device, cloud.thrown()]).withContext(name + ' starts and was not in a game').toEqual(['out', 'iPhone', null]);
      await cloud.login('AAAA');
      expect(cloud.taken()).withContext(name).toBeNull();
      expect(named()).withContext(name).toBe(before);
      play(n);
      await cloud.flush();
      expect(up()).toBe('เกาะ ' + n);
    }
  });

  it('a sign-in on another device ends this game at once, and nothing of it goes up any more', async () => {
    for (const unsaved of [false, true]) {
      await twoDevices();
      const before = up();
      let late: unknown = 'open';
      elsewhere();
      if (unsaved) { play(300); void ask().then(r => late = r); }
      await (unsaved ? cloud.flush() : cloud.check());
      await cloud.check();
      expect(cloud.thrown()).toEqual({ device: 'iPhone', at: 5, unsaved });
      expect([cloud.mayPlay(), cloud.trouble()]).withContext('one notice, not two').toEqual([false, null]);
      cloud.leave();
      await settle();
      expect([named(), cloud.player(), save.queue().length]).toEqual([undefined, null, 0]);
      if (unsaved) expect(late).withContext('nobody goes on waiting').toBeNull();
      cloud.thrown.set(null);
      expect(cloud.taken()).withContext('the title page still knows why').not.toBeNull();
      await cloud.login('AAAA'); await cloud.flush();
      expect([named(), up(), summons(), cloud.taken(), cloud.mayPlay()]).toEqual([before, before, 0, null, true]);
      Object.keys(server.saves).forEach(k => delete server.saves[k]);
      Object.keys(drawers).forEach(k => delete drawers[k]);
      device = '';
    }
  });

  it('an open page notices it by itself, also when nobody touches the game', async () => {
    await on('pc'); await cloud.login('AAAA'); play(1); await cloud.flush();
    const looks = () => server.log.filter(l => l === 'GET me').length;
    jasmine.clock().install();
    try {
      await on('pc');
      elsewhere();
      const before = looks();
      jasmine.clock().tick(LOOK - 1); await Promise.resolve();
      expect(looks()).toBe(before);
      jasmine.clock().tick(1); await Promise.resolve();
      expect(looks()).toBe(before + 1);
    } finally { jasmine.clock().uninstall(); }
    await settle();
    expect(cloud.thrown()?.device).toBe('iPhone');
  });

  it('a broken line in the middle of a game stops nobody, says that nothing is saved, and sends it up afterwards', async () => {
    await twoDevices();
    server.line = 'down';
    await cloud.check();
    expect([cloud.mayPlay(), cloud.trouble()]).withContext('nothing is missing yet').toEqual([true, null]);
    play(200);
    expect(cloud.trouble()).toBe('unsaved');
    const leave = new Event('beforeunload', { cancelable: true }), karma = window.onbeforeunload;
    window.onbeforeunload = null;                          // Karma takes this event for a reload
    window.dispatchEvent(leave);
    window.onbeforeunload = karma;
    expect(leave.defaultPrevented).withContext('the browser asks before the page closes').toBeTrue();
    play(201);
    server.line = 'up';
    await cloud.retry();
    expect([up(), named(), cloud.trouble(), cloud.sync()]).toEqual(['เกาะ 201', 'เกาะ 201', null, 'saved']);
  });

  it('what the player waits for goes up at once, after everything they did before, and the page shows what came of it', async () => {
    await twoDevices();
    let go!: () => void;
    server.hold = new Promise(done => go = done);
    play(3);
    const r = ask();
    expect(save.waiting()).toBeTrue();
    await settle();
    play(4);                                               // goes on top of an answer that does not know it yet
    go();
    expect((await r)!.length).toBe(1);
    expect([summons(), up(), named(), save.waiting()]).toEqual([1, 'เกาะ 3', 'เกาะ 4', false]);
    expect(save.state().missions!.daily!.counts.SUMMON).toBe(1);
    await cloud.flush();
    expect([up(), named()]).toEqual(['เกาะ 4', 'เกาะ 4']);
    expect(await save.ask(enhanceGear, { id: 999, level: 0 })).withContext('a no of the rules is an answer').toBe('NOT_FOUND');
  });

  it('does everything once when only the answer got lost', async () => {
    await twoDevices();
    server.line = 'lost-answer';
    const r = ask();
    await settle();
    expect([summons(), cloud.sync(), save.waiting()]).toEqual([1, 'waiting', true]);
    server.line = 'up'; play(61);
    await cloud.retry();
    expect([(await r)!.length, summons(), named()]).toEqual([1, 1, 'เกาะ 61']);
    await cloud.flush();
    expect([summons(), up()]).toEqual([1, 'เกาะ 61']);
  });

  it('lets the player stop waiting: what was not done is not done later, what was done shows up', async () => {
    await twoDevices();
    server.line = 'down';
    const never = ask();
    await settle();
    save.giveUp();
    expect([await never, save.waiting()]).toEqual([null, false]);
    play(5);
    server.line = 'up';
    await cloud.retry();
    expect([summons(), up()]).toEqual([0, 'เกาะ 5']);

    server.line = 'lost-answer';
    const lost = ask();
    await settle();
    save.giveUp();
    expect(await lost).toBeNull();
    server.line = 'up';
    await cloud.retry();
    expect([summons(), save.state().missions!.daily!.counts.SUMMON]).toEqual([1, 1]);

    server.hold = new Promise(() => {});
    expect(await save.ask(summon, { n: 1 }, { quiet: true, patience: 30 })).withContext('a fight does not wait for ever').toBeNull();
  });

  it('two windows of one browser go together: nothing of either is lost, and a quiet one hears of the other', async () => {
    await twoDevices();
    const one = { cloud, save };
    drawers['tab'] = { store: Object.fromEntries(mine().map(k => [k, localStorage.getItem(k)!])), who: 'a' };
    await on('tab');
    await ask();
    play(70); await cloud.flush();
    one.save.do(fieldTeam, { team: [{ uid: 3, r: 1, c: 1 }] });
    await one.cloud.flush();
    expect([up(), summons(), server.saves['a'].state.team]).toEqual(['เกาะ 70', 1, [{ uid: 3, r: 1, c: 1 }]]);
    expect(one.save.state().island!.name).toBe('เกาะ 70');
    await cloud.check();
    expect(save.state().team).toEqual([{ uid: 3, r: 1, c: 1 }]);
  });

  it('the server has the last word, also about what the page showed already', async () => {
    await twoDevices();
    play(9); await cloud.flush();
    server.line = 'refuses'; play(10);
    const r = ask();
    expect(await r).toBeNull();
    await settle();
    expect([named(), cloud.sync(), cloud.trouble(), save.queue().length]).toEqual(['เกาะ 9', 'saved', null, 0]);
    server.line = 'up'; play(11); await cloud.flush();
    expect(up()).toBe('เกาะ 11');
  });

  it('goes by the clock of the server', async () => {
    server.ahead = 3 * 86_400_000;
    await on('pc'); await cloud.login('AAAA');
    expect(Math.abs(save.now() - Date.now() - server.ahead)).toBeLessThan(2000);
    await cloud.flush();
    expect(save.state().missions!.daily!.key).toBe(server.saves['a'].state.missions!.daily!.key);
  });

  it('sends one after the other, also when several ask at once, and a long list in parts', async () => {
    await twoDevices();
    play(80);
    const before = server.log.length;
    await Promise.all([cloud.flush(), cloud.flush(true), cloud.flush()]);
    expect(server.log.slice(before)).toEqual(['POST act']);
    for (let i = 0; i < ORDERS + 20; i++) save.do(nameIsland, { name: 'เกาะ ' + (1000 + i) });
    await cloud.flush();
    expect([up(), server.log.length]).toEqual(['เกาะ ' + (1000 + ORDERS + 19), before + 3]);
  });

  it('lets nobody in with an empty game while their save cannot be fetched', async () => {
    await twoDevices();
    await on('tablet');
    server.line = 'no-downloads';
    await cloud.login('AAAA');
    expect(cloud.mayPlay()).toBeFalse();
    expect(cloud.status()).toBe('away');
    server.line = 'up';
    await cloud.check();
    expect(cloud.mayPlay()).toBeTrue();
    expect(named()).toBe('เกาะ 1');
  });

  it('says so when the save cannot be read', async () => {
    await twoDevices();
    (server.saves['a'].state as { version: number }).version = 99;
    play(3);
    await cloud.flush();
    expect([cloud.status(), cloud.trouble()]).toEqual(['stale', 'stale']);
    await on('phone');
    expect([cloud.status(), cloud.mayPlay()]).toEqual(['stale', false]);
  });

  it('a session that ends in the middle of a game: the same player loses nothing, another one sees nothing of it', async () => {
    await on('shared'); await cloud.login('AAAA'); play(11); await cloud.flush();
    play(12); server.who = null;                             // a new code was made for A
    await cloud.flush();
    expect([cloud.status(), cloud.trouble(), cloud.mayPlay()]).toEqual(['out', 'out', false]);
    await cloud.login('AAAA'); await cloud.flush();
    expect([named(), up('a'), cloud.trouble()]).toEqual(['เกาะ 12', 'เกาะ 12', null]);
    play(13);
    server.who = null; await cloud.check();
    await cloud.login('BBBB');
    expect(named()).toBeUndefined();
    play(21); await cloud.flush();
    expect([up('a'), up('b')]).toEqual(['เกาะ 12', 'เกาะ 21']);
  });

  it('signs out only when everything is up, and leaves nothing behind', async () => {
    await twoDevices();
    play(90); server.line = 'down';
    expect(await cloud.logout()).toBeFalse();
    expect(named()).toBe('เกาะ 90');
    server.line = 'up';
    await cloud.check();
    expect(await cloud.logout()).toBeTrue();
    expect(up()).toBe('เกาะ 90');
    expect(cloud.mayPlay()).toBeFalse();
    expect(named()).toBeUndefined();
    expect(onDevice()).toEqual([]);
    await cloud.login('AAAA');
    expect(named()).toBe('เกาะ 90');
  });

  it('sends after a quiet moment, and now and then during a long one', async () => {
    await twoDevices();
    const start = acts();
    jasmine.clock().install();
    try {
      jasmine.clock().mockDate(new Date());
      for (let i = 1; i <= 5; i++) { play(1000 + i); jasmine.clock().tick(1000); }   // five seconds without a pause
      expect(acts()).toBe(start);
      jasmine.clock().tick(QUIET);
      await Promise.resolve(); await Promise.resolve(); await Promise.resolve();
      expect(acts()).toBe(start + 1);
    } finally { jasmine.clock().uninstall(); }
    expect(MOST).toBeGreaterThan(QUIET);
  });

  it('a letter that comes in the middle of a game is there at the next look, and is asked for once', async () => {
    await on('pc'); await cloud.login('AAAA'); await settle();
    const posts = () => server.log.filter(l => l === 'GET post').length;
    expect([posts(), save.post().letters.length, cloud.asks()]).toEqual([1, 0, 0]);
    server.post = { rev: 2, notices: [], letters: [{ id: 'l1', kind: 'event', from: 'x', title: 'y', body: ['z'], sentAt: new Date(0).toISOString(), rewards: [{ id: 'gems', count: 7 }] }] };
    server.asks = 2;
    await cloud.check(); await settle();
    await cloud.check(); await settle();
    expect([posts(), save.post().letters.length, cloud.asks()]).toEqual([2, 1, 2]);
    const gems = save.state().gems;
    expect(save.do(takeLetter, { id: 'l1' })!.count).toBe(1);
    await cloud.flush();
    expect([save.state().gems, server.saves['a'].state.gems]).toEqual([gems + 7, gems + 7]);
    await cloud.logout();
    expect([save.post().letters.length, cloud.asks()]).withContext('nothing of this player stays on the page').toEqual([0, 0]);
  });

  it('talks to the others only when what was done before is up, and looks at the save afterwards', async () => {
    await on('pc'); await cloud.login('AAAA'); await settle();
    play(3);
    server.log = [];
    const r = await cloud.talk<{ asked: string[] }>('POST', 'guild', { do: 'join', id: '12345' });
    expect([r.status, r.body!.asked]).toEqual([200, ['12345']]);
    expect(server.log.slice(0, 3)).toEqual(['POST act', 'POST guild', 'GET me']);
    server.log = []; server.line = 'refuses';
    expect((await cloud.talk('POST', 'guild', { do: 'join', id: '12345' })).body).toEqual({ error: 'full' } as never);
    expect(server.log).toEqual(['POST guild']);
  });

  it('Google: there and back, the code once, and nothing of it left behind', async () => {
    const kept = () => ['eldervane-google', 'eldervane-invite'].filter(k => sessionStorage.getItem(k)), back = (note: string) => history.replaceState(null, '', '#state=eldervane&id_token=' + note);
    await on('pc');
    expect(cloud.google()).toBe('1-a.apps.googleusercontent.com');
    expect(await cloud.toGoogle('AAAA')).toBeNull();
    expect(new URL(gone.at(-1)!).searchParams.get('nonce')).toBe('abc');
    expect(kept()).toEqual(['eldervane-invite']);

    back('may'); await on('pc');
    expect(TestBed.inject(GoogleService).invite).toBe('AAAA');
    expect(await cloud.login()).toBe('need-code');
    expect(kept().length).withContext('the player may look for the code meanwhile').toBe(2);
    expect(await cloud.login('AAAA')).toBeNull();
    expect(cloud.player()!.id).toBe('a');
    expect(kept()).toEqual([]);
    expect(TestBed.inject(GoogleService).back()).toBeFalse();
    play(7); await cloud.flush();

    back('may'); await on('phone');
    expect(await cloud.login()).withContext('no code any more').toBeNull();
    expect(named()).toBe('เกาะ 7');

    back('old'); await on('tablet');
    expect(await cloud.login()).toBe('bad-google');
    expect(kept()).withContext('a note that is no good is thrown away').toEqual([]);
    server.line = 'down';
    expect(await cloud.toGoogle('')).toBe('server');
    expect(gone.length).toBe(1);
  });
});
