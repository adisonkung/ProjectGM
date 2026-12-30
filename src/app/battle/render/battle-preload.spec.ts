import { fakeAsync, flushMicrotasks, tick } from '@angular/core/testing';
import { preloadBattle, PreloadResult } from './battle-preload';

describe('strict battle asset readiness', () => {
  let decode: (url: string) => Promise<boolean>;
  beforeEach(() => {
    decode = () => Promise.resolve(true);
    spyOn(window, 'Image').and.callFake(function () {
      const image = { src: '', decoding: '', decode: () => decode(image.src).then(ok => ok ? undefined : Promise.reject(new Error('missing'))) };
      return image as unknown as HTMLImageElement;
    });
  });
  it('sends sprite sheets to the graphics card and decodes only the plain pictures', async () => {
    const sent: string[] = [];
    const card = (url: string) => { sent.push(url); return Promise.resolve(url !== '/lost'); };
    const result = await preloadBattle({ sprites: ['/sheet', '/lost'], images: ['/banner'], card: () => Promise.resolve(card) });
    expect(sent).toEqual(['/sheet', '/lost', '/lost']); // asked for once more before it counts as lost
    expect(window.Image).toHaveBeenCalledTimes(1);
    expect(result).toEqual({ loaded: 2, total: 3, failed: ['/lost'], pixiAvailable: true });
  });
  it('without WebGL the same sheets are decoded for the DOM renderer', async () => {
    const result = await preloadBattle({ sprites: ['/sheet'], images: ['/banner'], card: () => Promise.resolve(null) });
    expect(window.Image).toHaveBeenCalledTimes(2);
    expect(result).toEqual({ loaded: 2, total: 2, failed: [], pixiAvailable: false });
  });
  it('deduplicates files and never reports failed images as complete', async () => {
    decode = url => Promise.resolve(url !== '/missing');
    const progress: number[] = [];
    const result = await preloadBattle({ sprites: ['/ok', '/ok'], images: ['/ok', '/missing'], onProgress: n => progress.push(n) });
    expect(result.loaded).toBe(1); expect(result.total).toBe(2); expect(result.failed).toEqual(['/missing']);
    expect(Math.max(...progress)).toBe(1); expect(window.Image).toHaveBeenCalledTimes(3);
  });
  it('keeps a timed-out required file incomplete rather than unlocking combat', fakeAsync(() => {
    decode = () => new Promise(() => {});
    let result: PreloadResult | undefined;
    void preloadBattle({ sprites: [], images: ['/slow'], timeoutMs: 10 }).then(r => result = r);
    flushMicrotasks(); tick(11); flushMicrotasks();
    expect(result?.loaded).toBe(0); expect(result?.failed).toEqual(['/slow']);
  }));
  it('waits for a slow file as long as others still arrive', fakeAsync(() => {
    const done: Record<string, () => void> = {};
    decode = url => new Promise(resolve => done[url] = () => resolve(true));
    let result: PreloadResult | undefined;
    void preloadBattle({ sprites: [], images: ['/big', '/a', '/b'], timeoutMs: 100 }).then(r => result = r);
    flushMicrotasks();
    tick(90); done['/a'](); flushMicrotasks();
    tick(90); done['/b'](); flushMicrotasks();
    tick(90); expect(result).toBeUndefined();
    done['/big'](); flushMicrotasks();
    expect(result).toEqual({ loaded: 3, total: 3, failed: [], pixiAvailable: false });
  }));
  it('asks again for what was missed while the line still brings something', async () => {
    let tries = 0;
    decode = url => Promise.resolve(url !== '/shaky' || ++tries > 1);
    const result = await preloadBattle({ sprites: [], images: ['/ok', '/shaky'] });
    expect(result).toEqual({ loaded: 2, total: 2, failed: [], pixiAvailable: false });
  });
  it('suppresses progress from a cancelled in-flight request', async () => {
    const complete: ((ok: boolean) => void)[] = [];
    decode = () => new Promise(resolve => complete.push(resolve));
    const token = { cancelled: false }, progress = jasmine.createSpy('progress');
    const pending = preloadBattle({ sprites: [], images: ['/pending', '/next'], token, onProgress: progress });
    token.cancelled = true; complete.forEach(resolve => resolve(true));
    await pending;
    expect(progress).toHaveBeenCalledTimes(1);
  });
});
