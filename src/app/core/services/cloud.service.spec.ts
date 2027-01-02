import { TestBed } from '@angular/core/testing';
import type { SaveHead, Taken } from '../../../../server/src/wire';
import { newGameState } from '../data/starter';
import { CLOUD_FETCH, CloudService, LOOK, MOST, QUIET } from './cloud.service';
import { GO_TO, GoogleService } from './google.service';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

const SAVE = 'projectgm-save-v1';
const OURS = /^(projectgm-save|eldervane-cloud|eldervane-online)/;

/** the backend as the game sees it (server/src/api.ts), with a switch for the line */
class Server {
  line: 'up' | 'down' | 'html' | 'lost-answer' | 'no-downloads' = 'up';
  online = true;
  log: string[] = [];
  readonly codes: Record<string, { id: string; name: string }> = { AAAA: { id: 'a', name: 'เอ' }, BBBB: { id: 'b', name: 'บี' } };
  /** Google account -> code */
  readonly accounts: Record<string, string> = {};
  readonly saves: Record<string, { head: SaveHead; envelope: { state: { gems: number } } }> = {};
  /** the cookie of the device that is in use, and whether another one took its place */
  who: string | null = null;
  taken: Taken | null = null;
  /** somebody signed in: every other device of this player is out */
  signedIn = (_id: string): void => {};

  readonly fetch = async (path: string, init: RequestInit): Promise<Response> => {
    this.log.push(init.method + ' ' + path);
    if (this.line === 'down' || (this.line === 'no-downloads' && init.method + path === 'GETsave')) throw new TypeError('offline');
    if (this.line === 'html') return new Response('<!doctype html>', { headers: { 'content-type': 'text/html' } });
    const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8' } });
    const me = (): Response => { const p = Object.values(this.codes).find(c => c.id === this.who) ?? null; return json({ online: this.online, google: '1-a.apps.googleusercontent.com', player: p, save: (p && this.saves[p.id]?.head) ?? null, ...(!p && this.taken ? { taken: this.taken } : {}) }); };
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
    if (!this.who) return json({ error: 'signed-out' }, 401);
    const has = this.saves[this.who];
    if (init.method === 'GET') return json({ save: has?.head ?? null, envelope: has?.envelope ?? null });
    if (body.base !== (has?.head.rev ?? 0)) return json({ save: has?.head ?? null }, 409);
    const s = body.envelope.state;
    this.saves[this.who] = { envelope: body.envelope, head: { rev: body.base + 1, tag: body.tag, at: 1000 + body.base, device: 'Test', island: s.island.name, cleared: s.cleared, heroes: s.heroes.length, gems: s.gems, bytes: 1 } };
    if (this.line === 'lost-answer') throw new TypeError('the line broke after the write');
    return json({ save: this.saves[this.who].head });
  };
}

describe('CloudService', () => {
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
    TestBed.inject(MissionService).login();   // the app does this at every start: it is no reason to ask about two saves
    if (wait) await cloud.ready();
  }
  const play = (gems: number) => { save.update(s => ({ ...s, gems, island: { ...s.island!, name: 'เกาะ' } })); TestBed.flushEffects(); };
  const gems = () => save.state().gems;
  const up = (who = 'a') => server.saves[who]?.envelope.state.gems;
  /** a save, or a trace of one, on this device */
  const onDevice = () => { TestBed.flushEffects(); return mine().filter(k => k !== 'eldervane-online'); };

  let kept: [string, string][];
  beforeEach(() => { kept = mine().map(k => [k, localStorage.getItem(k)!]); mine().forEach(k => localStorage.removeItem(k)); Object.keys(drawers).forEach(k => delete drawers[k]); device = ''; server = new Server();
    server.signedIn = id => Object.entries(drawers).forEach(([name, d]) => { if (name !== device && d.who === id) { d.who = null; d.taken = { device: 'iPhone', at: 5 }; } }); });
  afterEach(() => { TestBed.resetTestingModule(); mine().forEach(k => localStorage.removeItem(k)); kept.forEach(([k, v]) => localStorage.setItem(k, v)); });

  it('where nobody can sign in the game keeps its save on the device, as it always did', async () => {
    for (const prepare of [() => server.line = 'html', () => { server.line = 'up'; server.online = false; }]) {
      prepare();
      await on('pc');
      expect(cloud.status()).toBe('off');
      expect(cloud.mayPlay()).toBeTrue();
      expect(cloud.player()).toBeNull();
      play(5);
      await cloud.flush();
      expect(new Set(server.log)).toEqual(new Set(['GET me']));
      expect(JSON.parse(localStorage.getItem(SAVE)!).gems).toBe(5);
      await on('pc');
      expect(gems()).toBe(5);
    }
  });

  it('a server with accounts clears what older versions left on the device, and nothing is written there again', async () => {
    drawers['pc'] = { store: { [SAVE]: JSON.stringify({ ...newGameState(), gems: 77 }), 'projectgm-save-backup': '{}', 'eldervane-cloud': '{}', 'eldervane-cloud-save-x': '{}' }, who: null };
    await on('pc');
    expect(cloud.status()).toBe('out');
    expect(cloud.mayPlay()).toBeFalse();
    expect(gems()).toBe(newGameState().gems);
    expect(onDevice()).toEqual([]);
    expect(await cloud.login('NOPE')).toBe('bad-code');
    expect(cloud.mayPlay()).toBeFalse();
    expect(await cloud.login('AAAA')).toBeNull();
    expect(cloud.mayPlay()).toBeTrue();
    expect(cloud.player()!.name).toBe('เอ');
    await cloud.flush();
    expect(server.log).withContext('a new island has no name yet').not.toContain('PUT save');
    play(78); await cloud.flush();
    expect([up(), cloud.sync()]).toEqual([78, 'saved']);
    expect(onDevice()).toEqual([]);

    await on('phone');
    expect(await cloud.login('AAAA')).toBeNull();
    expect(gems()).toBe(78);
    expect(save.state().island!.name).toBe('เกาะ');
    expect(cloud.clash()).toBeNull();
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
    expect([cloud.mayPlay(), gems()]).toEqual([true, 1]);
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
      expect([cloud.taken(), cloud.clash()]).withContext(name).toEqual([null, null]);
      expect(gems()).withContext(name).toBe(before!);
      play(n);
      await cloud.flush();
      expect(up()).toBe(n);
    }
  });

  it('a sign-in on another device ends this game at once, and writes nothing over the other one', async () => {
    for (const unsaved of [false, true]) {
      await twoDevices();
      if (unsaved) play(300);
      const saved = up();
      elsewhere();
      await (unsaved ? cloud.flush() : cloud.check());
      await cloud.check();
      expect(cloud.thrown()).toEqual({ device: 'iPhone', at: 5, unsaved });
      expect([cloud.mayPlay(), cloud.trouble()]).withContext('one notice, not two').toEqual([false, null]);
      expect(up()).toBe(saved);
      cloud.leave();
      expect([gems(), cloud.player()]).toEqual([newGameState().gems, null]);
      cloud.thrown.set(null);
      expect(cloud.taken()).withContext('the title page still knows why').not.toBeNull();
      await cloud.login('AAAA');
      expect([gems(), cloud.taken(), cloud.mayPlay()]).toEqual([1, null, true]);
      expect(cloud.clash()).toBeNull();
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
    await new Promise(done => setTimeout(done, 20));
    expect(cloud.thrown()?.device).toBe('iPhone');
  });

  it('a broken line in the middle of a game stops nobody and says that nothing is saved; a second window is compared afterwards', async () => {
    for (const side of ['server', 'page'] as const) {
      await twoDevices();
      const pc = { cloud, save };
      server.line = 'down';
      await pc.cloud.check();
      expect([pc.cloud.mayPlay(), pc.cloud.trouble()]).withContext('nothing is missing yet').toEqual([true, null]);
      play(200);
      expect(pc.cloud.trouble()).toBe('unsaved');
      const leave = new Event('beforeunload', { cancelable: true }), karma = window.onbeforeunload;
      window.onbeforeunload = null;                          // Karma takes this event for a reload
      window.dispatchEvent(leave);
      window.onbeforeunload = karma;
      expect(leave.defaultPrevented).withContext('the browser asks before the page closes').toBeTrue();
      server.saves['a'] = { envelope: { state: { ...newGameState(), gems: 100, island: { ...newGameState().island!, name: 'เกาะ' } } as never }, head: { ...server.saves['a'].head, rev: 9, tag: 'the other window', gems: 100 } };
      server.line = 'up';
      await pc.cloud.retry();
      expect(pc.cloud.clash()!.gems).toBe(100);
      expect(pc.cloud.trouble()).withContext('the window with both saves says it').toBeNull();
      await pc.cloud.flush();
      expect(up()).withContext('nothing is written before the answer').toBe(100);
      expect(await pc.cloud.choose(side)).toBeTrue();
      expect(pc.cloud.clash()).toBeNull();
      await pc.cloud.flush();
      expect(gems()).toBe(side === 'server' ? 100 : 200);
      expect(up()).toBe(gems());
      expect([pc.cloud.sync(), pc.cloud.trouble()]).toEqual(['saved', null]);
      Object.keys(server.saves).forEach(k => delete server.saves[k]);
      Object.keys(drawers).forEach(k => delete drawers[k]);
      device = '';
    }
  });

  it('a line that comes back sends up what was played meanwhile, without a question', async () => {
    await twoDevices();
    server.line = 'down';
    await cloud.check(); play(44); await cloud.flush();
    expect(cloud.trouble()).toBe('unsaved');
    server.line = 'up';
    await cloud.retry();
    expect([up(), cloud.trouble(), cloud.clash()]).toEqual([44, null, null]);
  });

  it('notices at the next write that another window went on, and a failed choice stays open', async () => {
    await twoDevices();
    const phone = { cloud, save };
    server.saves['a'].head = { ...server.saves['a'].head, rev: 9, tag: 'somebody-else' };
    play(300);
    await phone.cloud.flush();
    expect(phone.cloud.clash()!.rev).toBe(9);
    server.line = 'down';
    expect(await phone.cloud.choose('page')).toBeFalse();
    expect(await phone.cloud.choose('server')).toBeFalse();
    expect(phone.cloud.clash()).not.toBeNull();
    server.line = 'up';
    expect(await phone.cloud.choose('page')).toBeTrue();
    expect(up()).toBe(300);
  });

  it('recognises its own write when only the answer got lost', async () => {
    await twoDevices();
    play(60); server.line = 'lost-answer'; await cloud.flush();
    expect(cloud.sync()).toBe('waiting');
    server.line = 'up'; play(61); await cloud.flush();
    expect(cloud.clash()).toBeNull();
    expect(up()).toBe(61);
    play(62); server.line = 'lost-answer'; await cloud.flush();
    server.line = 'up'; await cloud.check();
    expect(cloud.clash()).toBeNull();
    await cloud.flush();
    expect(up()).toBe(62);
  });

  it('writes one after the other, also when several ask at once', async () => {
    await twoDevices();
    play(80);
    const before = server.log.length;
    await Promise.all([cloud.flush(), cloud.flush(true), cloud.flush()]);
    expect(server.log.slice(before)).toEqual(['PUT save']);
  });

  it('two windows of one browser share their place: the older one never writes over the newer one', async () => {
    await twoDevices();
    const old = { cloud, save };
    drawers['tab'] = { store: Object.fromEntries(mine().map(k => [k, localStorage.getItem(k)!])), who: 'a' };
    await on('tab'); play(70); await cloud.flush();
    old.save.update(s => ({ ...s, gems: 5 }));
    await old.cloud.flush();
    expect(old.cloud.clash()).not.toBeNull();
    expect(up()).toBe(70);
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
    expect(gems()).toBe(1);
  });

  it('refuses a save of a newer game instead of writing over it', async () => {
    await twoDevices();
    (server.saves['a'].envelope.state as unknown as { version: number }).version = 99;
    server.saves['a'].head = { ...server.saves['a'].head, rev: 50, tag: 'newer' };
    await on('phone');
    expect(cloud.status()).toBe('stale');
    expect(cloud.mayPlay()).toBeFalse();
    play(3);
    await cloud.flush();
    expect(server.saves['a'].head.rev).toBe(50);
  });

  it('fills a server that lost its saves, or was set back, from the game that is open', async () => {
    await twoDevices();
    play(500); await cloud.flush(); play(501); await cloud.flush();
    server.saves['a'] = { ...server.saves['a'], head: { ...server.saves['a'].head, rev: 1, tag: 'old' }, envelope: { state: { gems: 1 } } };
    await cloud.check(); await cloud.flush();
    expect(up()).toBe(501);
    delete server.saves['a'];
    await cloud.check(); await cloud.flush();
    expect(up()).toBe(501);
    delete server.saves['a'];
    play(502); await cloud.flush();
    expect(up()).withContext('also without asking first').toBe(502);
  });

  it('a session that ends in the middle of a game: the same player loses nothing, another one sees nothing of it', async () => {
    await on('shared'); await cloud.login('AAAA'); play(11); await cloud.flush();
    play(12); server.who = null;                             // a new code was made for A
    await cloud.flush();
    expect([cloud.status(), cloud.trouble(), cloud.mayPlay()]).toEqual(['out', 'out', false]);
    await cloud.login('AAAA'); await cloud.flush();
    expect([gems(), up('a'), cloud.trouble()]).toEqual([12, 12, null]);
    server.who = null; await cloud.check();
    await cloud.login('BBBB');
    expect(save.state().island!.name).toBeUndefined();
    expect(gems()).toBe(newGameState().gems);
    play(21); await cloud.flush();
    expect([up('a'), up('b')]).toEqual([12, 21]);
  });

  it('signs out only when everything is up, and leaves nothing behind', async () => {
    await twoDevices();
    play(90); server.line = 'down';
    expect(await cloud.logout()).toBeFalse();
    expect(gems()).toBe(90);
    server.line = 'up';
    expect(await cloud.logout()).toBeTrue();
    expect(up()).toBe(90);
    expect(cloud.mayPlay()).toBeFalse();
    expect(save.state().island!.name).toBeUndefined();
    expect(onDevice()).toEqual([]);
    await cloud.login('AAAA');
    expect(gems()).toBe(90);
  });

  it('writes once after a quiet moment, and now and then during a long one', async () => {
    await twoDevices();
    const writes = () => server.log.filter(l => l === 'PUT save').length, start = writes();
    jasmine.clock().install();
    try {
      jasmine.clock().mockDate(new Date(2027, 0, 2));
      for (let i = 1; i <= 5; i++) { play(1000 + i); jasmine.clock().tick(1000); }   // five seconds without a pause
      expect(writes()).toBe(start);
      jasmine.clock().tick(QUIET);
      await Promise.resolve(); await Promise.resolve(); await Promise.resolve();
      expect(writes()).toBe(start + 1);
    } finally { jasmine.clock().uninstall(); }
    expect(MOST).toBeGreaterThan(QUIET);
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
    expect(gems()).toBe(7);

    back('old'); await on('tablet');
    expect(await cloud.login()).toBe('bad-google');
    expect(kept()).withContext('a note that is no good is thrown away').toEqual([]);
    server.line = 'down';
    expect(await cloud.toGoogle('')).toBe('server');
    expect(gone.length).toBe(1);
  });
});
