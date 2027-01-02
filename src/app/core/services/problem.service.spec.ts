import { Component, ErrorHandler, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { CLOUD_FETCH, CloudService } from './cloud.service';
import { GameAccessService } from './game-access.service';
import { GameErrorHandler, ProblemService, readError, STOPPED } from './problem.service';

@Component({ template: '' })
class Blank {}
const PAGE = 'eldervane-page';

describe('ProblemService', () => {
  let asked: { path: string; body: Record<string, unknown> }[], answer: () => Promise<Response>, status: ReturnType<typeof signal<string>>;
  const faults = () => asked.filter(a => a.path === 'fault').map(a => a.body);
  const wait = (ms = 480) => new Promise(done => setTimeout(done, ms));
  const start = (): ProblemService => {
    asked = []; answer = () => Promise.resolve(new Response('{}', { headers: { 'content-type': 'application/json' } })); status = signal('in');
    TestBed.configureTestingModule({ providers: [
      provideRouter([{ path: '**', component: Blank }]), { provide: ErrorHandler, useClass: GameErrorHandler },
      { provide: CLOUD_FETCH, useValue: (path: string, init: RequestInit) => { asked.push({ path, body: JSON.parse(String(init.body ?? '{}')) }); return answer(); } },
      { provide: CloudService, useValue: { status, player: signal({ id: 'a', name: 'เมย์' }), talk: async (_: string, path: string, body: object) => { asked.push({ path, body: body as Record<string, unknown> }); const r = await answer(); return { status: r.status, body: await r.json() }; } } },
    ] });
    return TestBed.inject(ProblemService);
  };
  beforeEach(() => sessionStorage.removeItem(PAGE));
  afterEach(() => sessionStorage.removeItem(PAGE));

  it('tells of each error once, with the page, the version and the device', async () => {
    const s = start(), e = new TypeError('x is not a function');
    await TestBed.inject(Router).navigateByUrl('/battle?floor=7');
    s.note(e); s.note(e); s.note(new Error('another'));
    expect(asked.length).toBe(0);   // never in the middle of it
    await wait();
    expect(faults().map(f => f['message'])).toEqual(['TypeError: x is not a function', 'Error: another']);
    expect(faults()[0]['place']).toEqual(jasmine.objectContaining({ page: '/battle?floor=7', version: 'dev', device: navigator.userAgent }));
    expect(String(faults()[0]['stack'])).toContain('problem.service.spec');
  });

  it('gets every error Angular meets, and a promise nobody looked after', async () => {
    const s = start();
    spyOn(console, 'error');
    TestBed.inject(ErrorHandler).handleError(new Error('inside'));
    s.note({ rejection: new Error('promised') });
    await wait();
    expect(faults().map(f => f['message'])).toEqual(['Error: inside', 'Error: promised']);
    expect(console.error).toHaveBeenCalled();
  });

  it('leaves out what is no fault of the game, and stops before it floods the server', async () => {
    const s = start();
    s.note('ResizeObserver loop completed with undelivered notifications.');
    s.note('Script error.');
    s.note(new DOMException('The play() request was interrupted', 'AbortError'));
    const foreign = new Error('not ours'); foreign.stack = 'Error: not ours\n at chrome-extension://abc/x.js:1:2'; s.note(foreign);
    s.note(undefined); s.note(null); s.note({});
    await wait();
    expect(faults()).toEqual([]);
    for (let i = 0; i < 40; i++) s.note('number ' + i);
    await wait();
    expect(faults().length).toBe(15);
  });

  it('keeps what it could not send until the server answers again, and never throws itself', async () => {
    const s = start();
    status.set('away'); s.note('while away');
    await wait();
    expect(faults()).toEqual([]);
    answer = () => Promise.reject(new TypeError('Failed to fetch'));
    status.set('in'); TestBed.flushEffects();
    await wait();
    expect(faults().length).toBe(1);
    answer = () => Promise.resolve(new Response('{}'));
    s.note('the next one');
    await wait();
    expect(faults().map(f => f['message'])).toEqual(['while away', 'while away', 'the next one']);
  });

  it('says nothing where there is no server', async () => {
    const s = start();
    status.set('off'); s.note('on this device only');
    await wait();
    expect(asked).toEqual([]);
  });

  it('notices at the next start that the browser ended the game by itself', async () => {
    sessionStorage.setItem(PAGE, '/battle?floor=12');
    const s = start();
    s.listen();
    await wait();
    expect(faults()).toEqual([jasmine.objectContaining({ message: STOPPED, place: jasmine.objectContaining({ page: '/battle?floor=12' }) })]);
    await TestBed.inject(Router).navigateByUrl('/home');
    expect(sessionStorage.getItem(PAGE)).toBe('/home');
    window.dispatchEvent(new Event('pagehide'));   // closed or loaded again by the player: nothing to tell
    expect(sessionStorage.getItem(PAGE)).toBeNull();
  });

  it('sends what the player wrote, with the errors before it, and keeps the words when that fails', async () => {
    const s = start();
    s.note('first'); s.note('second');
    s.draft.set({ topic: 'stuck', text: 'ค้างตอนกดอัลติ' });
    answer = () => Promise.resolve(new Response('{"error":"too-many"}', { status: 429 }));
    expect(await s.report()).toBe('too-many');
    expect(s.draft().text).toBe('ค้างตอนกดอัลติ');
    answer = () => Promise.resolve(new Response('{}'));
    expect(await s.report()).toBeNull();
    expect(asked.filter(a => a.path === 'report').at(-1)!.body).toEqual(jasmine.objectContaining({ topic: 'stuck', text: 'ค้างตอนกดอัลติ', faults: ['second', 'first'] }));
    expect(s.draft().text).toBe('');
  });

  it('reads whatever is thrown', () => {
    expect(readError('words')).toEqual({ message: 'words', stack: '' });
    expect(readError({ message: 'like an error' })?.message).toBe('like an error');
    expect(readError(new RangeError('deep'))?.message).toBe('RangeError: deep');
    expect(readError(42)).toBeNull();
  });
});

describe('GameAccessService', () => {
  it('lets a GM of the admin into the test rooms, and everybody where nobody can sign in', () => {
    const status = signal('in'), player = signal<{ id: string; name: string; gm?: true } | null>({ id: 'a', name: 'เมย์' });
    TestBed.configureTestingModule({ providers: [{ provide: CloudService, useValue: { status, player } }] });
    const access = TestBed.inject(GameAccessService);
    expect(access.isGm()).toBeFalse();
    player.set({ id: 'a', name: 'เมย์', gm: true });
    expect(access.isGm()).toBeTrue();
    player.set(null); status.set('out');
    expect(access.isGm()).toBeFalse();
    status.set('off');
    expect(access.isGm()).toBeTrue();
  });
});
