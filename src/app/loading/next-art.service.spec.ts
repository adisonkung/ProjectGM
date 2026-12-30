import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NextArt } from './next-art.service';
import { PageLoader } from './page-loader.service';

describe('NextArt: pictures of the next step', () => {
  const covered = signal(false);
  let made: HTMLImageElement[];
  let next: NextArt;

  beforeEach(() => {
    covered.set(false);
    made = [];
    const Real = window.Image;
    spyOn(window, 'Image').and.callFake(function () {
      const image = new Real();
      Object.defineProperty(image, 'src', { set: v => image.setAttribute('data-asked', v), get: () => image.getAttribute('data-asked') });
      made.push(image);
      return image;
    } as never);
    TestBed.configureTestingModule({ providers: [{ provide: PageLoader, useValue: { covered, opened: () => Promise.resolve() } }] });
    next = TestBed.inject(NextArt);
  });
  const asked = () => made.map(i => i.src);

  it('fetches two at a time, in order, each picture once', async () => {
    next.soon(['/a.webp', '/b.webp', undefined, '/a.webp', '/c.webp']);
    await Promise.resolve();
    expect(asked()).toEqual(['/a.webp', '/b.webp']);
    made[0].onload!(new Event('load'));
    expect(asked()).toEqual(['/a.webp', '/b.webp', '/c.webp']);
    next.soon(['/a.webp', '/d.webp']);
    await Promise.resolve();
    made[1].onerror!('gone');
    expect(asked().at(-1)).toBe('/d.webp');
  });

  it('stops for a page that is being opened', async () => {
    next.soon(['/a.webp', '/b.webp', '/c.webp']);
    await Promise.resolve();
    covered.set(true);
    TestBed.flushEffects();
    made[0].onload!(new Event('load'));
    expect(asked()).toEqual(['/a.webp', '/b.webp']);
  });

  it('never holds a tap longer than asked for', async () => {
    const start = performance.now();
    spyOn(HTMLImageElement.prototype, 'decode').and.returnValue(new Promise(() => undefined));
    await next.ready('/slow.webp', 40);
    expect(performance.now() - start).toBeLessThan(400);
    await next.ready(undefined);
  });
});
