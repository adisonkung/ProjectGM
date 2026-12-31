import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NavigationEnd, Router } from '@angular/router';
import { Subject } from 'rxjs';
import { PageLoader } from '../../loading/page-loader.service';
import { SONGS, SONG_ROLL, Song } from '../data/music.generated';
import { GameViewport } from '../game-viewport';
import { MusicService } from './music.service';
import { SoundService } from './sound.service';

describe('MusicService', () => {
  let ctx: AudioContext, made: { src: AudioBufferSourceNode; song: Song }[], decode: jasmine.Spy, open: (() => void)[], music: MusicService, events: Subject<unknown>;
  const enabled = signal(true), portrait = signal(false), level = signal(1);
  const settle = async () => { TestBed.flushEffects(); for (let i = 0; i < 6; i++) await Promise.resolve(); };
  const go = async (url: string) => { events.next(new NavigationEnd(1, url, url)); for (const f of open.splice(0)) f(); await settle(); };
  const names = () => made.map(m => m.song);
  const stopped = (n: number) => (made[n].src.stop as jasmine.Spy).calls.any();

  beforeEach(() => {
    ctx = new AudioContext();
    made = []; open = [];
    events = new Subject();
    enabled.set(true); portrait.set(false); level.set(1);
    const files = new Map<AudioBuffer, Song>(), create = ctx.createBufferSource.bind(ctx);
    decode = jasmine.createSpy('decode').and.callFake(async (path: string) => {
      const b = ctx.createBuffer(1, 110 * 8000, 8000);
      files.set(b, path.replace('music/', '') as Song);
      return b;
    });
    spyOn(ctx, 'createBufferSource').and.callFake(() => {
      const src = create(), start = src.start.bind(src);
      spyOn(src, 'start').and.callFake((...a: number[]) => { made.push({ src, song: files.get(src.buffer!)! }); start(...a); });
      spyOn(src, 'stop').and.callThrough();
      return src;
    });
    TestBed.configureTestingModule({ providers: [
      { provide: SoundService, useValue: { enabled, volume: () => 0.7, levels: () => ({ music: level() }), decode, output: () => (enabled() ? { ctx, master: ctx.destination } : null) } },
      { provide: Router, useValue: { events } },
      { provide: PageLoader, useValue: { opened: () => new Promise<void>(done => open.push(done)) } },
      { provide: GameViewport, useValue: { portrait } },
    ] });
    music = TestBed.inject(MusicService);
    music.start();
  });
  afterEach(() => ctx.close());

  it('plays the lobby on every page once it is open, and goes on without a break from page to page', async () => {
    events.next(new NavigationEnd(1, '/home', '/home'));
    await settle();
    expect(names()).toEqual([]); // still behind the loading screen
    open.splice(0).forEach(f => f());
    await settle();
    for (const page of ['/heroes', '/heroes/12?tab=skills', '/gacha', '/tower?floor=3', '/dungeons/hunt', '/account']) await go(page);
    expect(names()).toEqual(['lobby']);
    expect(stopped(0)).toBeFalse();
    expect(made[0].src.loop).toBeTrue();
    expect(made[0].src.loopStart).toBe(SONG_ROLL);
    expect(made[0].src.loopEnd - made[0].src.loopStart).toBeCloseTo(SONGS.lobby.length, 3);
  });

  it('leaves the title page and the test rooms alone', async () => {
    for (const page of ['/', '/?a=1', '/lab?floor=2', '/sprite-lab', '/echo-lab']) await go(page);
    expect(names()).toEqual([]);
    await go('/home');
    await go('/sprite-lab?hero=kael');
    expect(stopped(0)).toBeTrue();
  });

  it('keeps the old song until the next one is there, and a fight says itself what it wants', async () => {
    await go('/tower');
    let ready!: (b: AudioBuffer | null) => void;
    decode.and.returnValue(new Promise(done => (ready = done)));
    await go('/battle?floor=7&mode=tower&go=1');
    music.play('tower', { next: 'boss' });
    await settle();
    expect(stopped(0)).toBeFalse();
    ready(ctx.createBuffer(1, 110 * 8000, 8000));
    await settle();
    expect(made.length).toBe(2);
    expect(stopped(0)).toBeTrue();
    expect(decode).toHaveBeenCalledWith('music/boss', jasmine.any(String), jasmine.any(Number));
  });

  it('starts the boss with his opening each time', async () => {
    music.play('boss');
    await settle();
    (music as unknown as { playing: { since: number } }).playing.since -= 40; // 40 s later
    portrait.set(true);
    await settle();
    portrait.set(false);
    await settle();
    expect((made[1].src.start as jasmine.Spy).calls.mostRecent().args[1]).toBeCloseTo(SONG_ROLL + 40, 0); // only rested
    music.play('lobby');
    await settle();
    music.play('boss');
    await settle();
    expect(names()).toEqual(['boss', 'boss', 'lobby', 'boss']);
    expect((made[3].src.start as jasmine.Spy).calls.mostRecent().args[1]).toBe(SONG_ROLL);
  });

  it('rests while the music itself is turned down to nothing', async () => {
    await go('/home');
    level.set(0);
    await settle();
    expect(stopped(0)).toBeTrue();
    level.set(0.4);
    await settle();
    expect(names()).toEqual(['lobby', 'lobby']);
  });

  it('rests while sound is off and comes back with it', async () => {
    enabled.set(false);
    await go('/home');
    expect(names()).toEqual([]);
    enabled.set(true);
    await settle();
    expect(names()).toEqual(['lobby']);
    enabled.set(false);
    await settle();
    expect(stopped(0)).toBeTrue();
  });

  it('asks again on the next page when a song did not arrive', async () => {
    const real = decode.and.callFake(async () => null);
    await go('/home');
    expect(names()).toEqual([]);
    real.and.callFake(async () => ctx.createBuffer(1, 110 * 8000, 8000));
    await go('/heroes');
    expect(made.length).toBe(1);
  });
});
