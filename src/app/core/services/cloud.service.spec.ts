import { TestBed } from '@angular/core/testing';
import type { SaveHead } from '../../../../server/src/wire';
import { newGameState } from '../data/starter';
import { checksum } from '../rules/account';
import { CLOUD_FETCH, CloudService, MOST, QUIET } from './cloud.service';
import { MissionService } from './mission.service';
import { SaveService } from './save.service';

const SAVE = 'projectgm-save-v1', BACKUP = 'projectgm-save-backup';
const OURS = /^(projectgm-save|eldervane-cloud)/;

/** the backend as the game sees it (server/src/api.ts), with a switch for the line */
class Server {
  line: 'up' | 'down' | 'html' | 'lost-answer' | 'no-downloads' = 'up';
  online = true;
  log: string[] = [];
  readonly codes: Record<string, { id: string; name: string }> = { AAAA: { id: 'a', name: 'เอ' }, BBBB: { id: 'b', name: 'บี' } };
  readonly saves: Record<string, { head: SaveHead; envelope: { state: { gems: number } } }> = {};
  /** the cookie of the device that is in use */
  who: string | null = null;

  readonly fetch = async (path: string, init: RequestInit): Promise<Response> => {
    this.log.push(init.method + ' ' + path);
    if (this.line === 'down' || (this.line === 'no-downloads' && init.method + path === 'GETsave')) throw new TypeError('offline');
    if (this.line === 'html') return new Response('<!doctype html>', { headers: { 'content-type': 'text/html' } });
    const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8' } });
    const me = (): Response => { const p = Object.values(this.codes).find(c => c.id === this.who) ?? null; return json({ online: this.online, player: p, save: (p && this.saves[p.id]?.head) ?? null }); };
    const body = init.body ? JSON.parse(init.body as string) : null;
    switch (init.method + ' ' + path) {
      case 'GET me': return me();
      case 'POST login': if (!this.codes[body.code]) return json({ error: 'bad-code' }, 401); this.who = this.codes[body.code].id; return me();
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
  const drawers: Record<string, { store: Record<string, string>; who: string | null }> = {};
  let device = '';
  const mine = () => Object.keys(localStorage).filter(k => OURS.test(k));

  /** Put this device away and take another one (or the same again: a new start of the game). */
  async function on(name: string, wait = true): Promise<void> {
    if (device) { TestBed.flushEffects(); drawers[device] = { store: Object.fromEntries(mine().map(k => [k, localStorage.getItem(k)!])), who: server.who }; }
    TestBed.resetTestingModule();
    mine().forEach(k => localStorage.removeItem(k));
    Object.entries(drawers[name]?.store ?? {}).forEach(([k, v]) => localStorage.setItem(k, v));
    server.who = drawers[name]?.who ?? null;
    device = name;
    TestBed.configureTestingModule({ providers: [{ provide: CLOUD_FETCH, useValue: server.fetch }] });
    cloud = TestBed.inject(CloudService);
    save = TestBed.inject(SaveService);
    TestBed.inject(MissionService).login();   // the app does this at every start: it is no reason to ask about two saves
    if (wait) await cloud.ready();
  }
  const play = (gems: number) => { save.update(s => ({ ...s, gems, island: { ...s.island!, name: 'เกาะ' } })); TestBed.flushEffects(); };
  const gems = () => save.state().gems;
  const up = (who = 'a') => server.saves[who]?.envelope.state.gems;
  const backup = () => JSON.parse(localStorage.getItem(BACKUP)!).gems;

  let kept: [string, string][];
  beforeEach(() => { kept = mine().map(k => [k, localStorage.getItem(k)!]); mine().forEach(k => localStorage.removeItem(k)); Object.keys(drawers).forEach(k => delete drawers[k]); device = ''; server = new Server(); });
  afterEach(() => { TestBed.resetTestingModule(); mine().forEach(k => localStorage.removeItem(k)); kept.forEach(([k, v]) => localStorage.setItem(k, v)); });

  it('without a backend, a database or an invite the game plays from the device, as it always did', async () => {
    for (const prepare of [() => server.line = 'html', () => { server.line = 'up'; server.online = false; }]) {
      prepare();
      await on('pc');
      expect(cloud.status()).toBe('off');
      expect(cloud.mayPlay()).toBeTrue();
      expect(cloud.player()).toBeNull();
      play(5);
      await cloud.flush();
      expect(new Set(server.log)).toEqual(new Set(['GET me']));
    }
  });

  it('asks for a code, sends the save of this device up, and brings it to the next one', async () => {
    await on('pc');
    play(77);
    expect(cloud.status()).toBe('out');
    expect(cloud.mayPlay()).toBeFalse();
    expect(await cloud.login('NOPE')).toBe('bad-code');
    expect(cloud.mayPlay()).toBeFalse();
    expect(await cloud.login('AAAA')).toBeNull();
    expect(cloud.mayPlay()).toBeTrue();
    expect(cloud.player()!.name).toBe('เอ');
    await cloud.flush();
    expect(up()).toBe(77);
    expect(cloud.sync()).toBe('saved');

    await on('phone');
    expect(await cloud.login('AAAA')).toBeNull();
    expect(gems()).toBe(77);
    expect(save.state().island!.name).toBe('เกาะ');
    expect(JSON.parse(localStorage.getItem(SAVE)!).gems).withContext('on the disk at once').toBe(77);
    expect(cloud.clash()).toBeNull();
  });

  it('a new player without a save gets an island of their own before anything goes up', async () => {
    await on('pc');
    await cloud.login('BBBB');
    await cloud.flush();
    expect(server.log).not.toContain('PUT save');
    play(9);
    await cloud.flush();
    expect(up('b')).toBe(9);
  });

  async function twoDevices(): Promise<void> {
    await on('pc'); play(1); await cloud.login('AAAA'); await cloud.flush();
    await on('phone'); await cloud.login('AAAA'); await cloud.flush();
  }

  it('going from device to device never asks anything', async () => {
    await twoDevices();
    for (const [name, n] of [['pc', 10], ['phone', 20], ['pc', 30], ['pc', 40], ['phone', 50]] as const) {
      const before = up();
      await on(name);
      expect(cloud.clash()).withContext(name).toBeNull();
      expect(gems()).withContext(name).toBe(before!);
      play(n);
      await cloud.flush();
      expect(up()).toBe(n);
    }
  });

  it('asks when both went on, and keeps the save that was not chosen', async () => {
    for (const side of ['server', 'device'] as const) {
      await twoDevices();
      play(100); await cloud.flush();                        // the phone goes on
      await on('pc', false); server.line = 'down'; await cloud.ready();
      expect(cloud.mayPlay()).withContext('no line, but known here').toBeTrue();
      play(200);                                             // and so does the computer, without a line
      server.line = 'up';
      await cloud.check();
      expect(cloud.clash()!.gems).toBe(100);
      await cloud.flush();
      expect(up()).withContext('nothing is written before the answer').toBe(100);
      expect(await cloud.choose(side)).toBeTrue();
      expect(cloud.clash()).toBeNull();
      await cloud.flush();
      expect(gems()).toBe(side === 'server' ? 100 : 200);
      expect(up()).toBe(gems());
      expect(backup()).toBe(side === 'server' ? 200 : 100);
      Object.keys(server.saves).forEach(k => delete server.saves[k]);
      Object.keys(drawers).forEach(k => delete drawers[k]);
      device = '';
      mine().forEach(k => localStorage.removeItem(k));
    }
  });

  it('notices at the next write that another device went on, and a failed choice stays open', async () => {
    await twoDevices();
    const phone = { cloud, save };
    server.saves['a'].head = { ...server.saves['a'].head, rev: 9, tag: 'somebody-else' };
    play(300);
    await phone.cloud.flush();
    expect(phone.cloud.clash()!.rev).toBe(9);
    server.line = 'down';
    expect(await phone.cloud.choose('device')).toBeFalse();
    expect(await phone.cloud.choose('server')).toBeFalse();
    expect(phone.cloud.clash()).not.toBeNull();
    server.line = 'up';
    expect(await phone.cloud.choose('device')).toBeTrue();
    expect(up()).toBe(300);
  });

  it('recognises its own write when only the answer got lost, in the same start and in the next one', async () => {
    await twoDevices();
    play(60); server.line = 'lost-answer'; await cloud.flush();
    expect(cloud.sync()).toBe('waiting');
    server.line = 'up'; play(61); await cloud.flush();
    expect(cloud.clash()).toBeNull();
    expect(up()).toBe(61);
    play(62); server.line = 'lost-answer'; await cloud.flush();
    play(63); server.line = 'up';
    await on('phone');
    expect(cloud.clash()).toBeNull();
    await cloud.flush();
    expect(up()).toBe(63);
  });

  it('two tabs of one browser are two devices: the older one never writes over the newer one', async () => {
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
    await on('pc');
    expect(cloud.status()).toBe('stale');
    expect(cloud.mayPlay()).toBeFalse();
    play(3);
    await cloud.flush();
    expect(server.saves['a'].head.rev).toBe(50);
  });

  it('fills a server that lost its saves, or was set back', async () => {
    await twoDevices();
    play(500); await cloud.flush(); play(501); await cloud.flush();
    server.saves['a'] = { ...server.saves['a'], head: { ...server.saves['a'].head, rev: 1, tag: 'old' }, envelope: { state: { gems: 1 } } };
    await on('phone'); await cloud.flush();
    expect(up()).toBe(501);
    delete server.saves['a'];
    await on('phone'); await cloud.flush();
    expect(up()).toBe(501);
    delete server.saves['a'];
    play(502); await cloud.flush();
    expect(up()).withContext('also in the middle of a game').toBe(502);
  });

  it('keeps the saves of two people on one device apart', async () => {
    await on('shared'); play(11); await cloud.login('AAAA'); await cloud.flush();
    play(12); server.who = null;                             // the session of A ends before the last change is up
    await cloud.flush();
    expect(cloud.status()).toBe('out');
    await cloud.login('BBBB');
    expect(save.state().island!.name).toBeUndefined();
    expect(gems()).toBe(newGameState().gems);
    play(21); await cloud.flush();
    expect([up('a'), up('b')]).toEqual([11, 21]);
    server.who = null;
    await cloud.login('AAAA'); await cloud.flush();
    expect(gems()).toBe(12);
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
    expect(localStorage.getItem('eldervane-cloud')).toBeNull();
    await cloud.login('AAAA');
    expect(gems()).toBe(90);
  });

  it('writes once after a quiet moment, and now and then during a long one', async () => {
    await twoDevices();
    const writes = () => server.log.filter(l => l === 'PUT save').length, start = writes();
    jasmine.clock().install();
    try {
      jasmine.clock().mockDate(new Date(2027, 0, 2));
      for (let i = 1; i <= 5; i++) { play(1000 + i); jasmine.clock().tick(1000); }
      expect(writes()).toBe(start);
      jasmine.clock().tick(QUIET);
      await Promise.resolve(); await Promise.resolve(); await Promise.resolve();
      expect(writes()).toBe(start + 1);
    } finally { jasmine.clock().uninstall(); }
    expect(MOST).toBeGreaterThan(QUIET);
  });

  it('remembers the save by its fingerprint', async () => {
    await twoDevices();
    TestBed.flushEffects();
    expect(JSON.parse(localStorage.getItem('eldervane-cloud')!).mark).toBe(checksum(localStorage.getItem(SAVE)!));
  });
});
