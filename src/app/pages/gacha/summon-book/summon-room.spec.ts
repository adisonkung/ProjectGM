import { Component } from '@angular/core';
import { fakeAsync, TestBed, tick } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { SummonRoom } from './summon-room';

@Component({ template: '' })
class PageComponent {}

describe('SummonRoom', () => {
  let room: SummonRoom;
  const scene = () => jasmine.createSpyObj('scene', ['dispose', 'park', 'settle', 'rest', 'present', 'skip']);
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideRouter([
      { path: 'heroes', component: PageComponent }, { path: 'battle', component: PageComponent, data: { ownLoader: true } },
    ])] });
    room = TestBed.inject(SummonRoom);
  });

  it('keeps the room of a page that was left for the next visit, once', () => {
    const s = scene();
    room.keep(s);
    expect(s.park).toHaveBeenCalledTimes(1);
    expect(room.take()).toBe(s);
    expect(room.take()).toBeNull();
    expect(s.dispose).not.toHaveBeenCalled();
  });

  it('builds one room for everybody who asks, and hands it out', async () => {
    const s = scene();
    const build = spyOn<any>(room, 'build').and.callFake(() => Promise.resolve().then(() => room.keep(s)));
    await Promise.all([room.prepare(), room.prepare()]);
    await room.prepare();
    expect(build).toHaveBeenCalledTimes(1);
    expect(room.take()).toBe(s);
  });

  it('tries again after a build that failed', async () => {
    const build = spyOn<any>(room, 'build').and.returnValue(Promise.reject(new Error('no WebGL')));
    await expectAsync(room.prepare()).toBeRejected();
    await expectAsync(room.prepare()).toBeRejected();
    expect(build).toHaveBeenCalledTimes(2);
  });

  it('gives the memory back after a while, and when the device wants it', fakeAsync(() => {
    const late = scene();
    room.keep(late);
    tick(SummonRoom.KEEP_MS - 1);
    expect(late.dispose).not.toHaveBeenCalled();
    tick(1);
    expect(late.dispose).toHaveBeenCalledTimes(1);
    const lost = scene();
    room.keep(lost);
    lost.park.calls.mostRecent().args[0]();
    expect(lost.dispose).toHaveBeenCalledTimes(1);
    expect(room.take()).toBeNull();
  }));

  it('stays through the menus and goes with a fight', async () => {
    const router = TestBed.inject(Router), s = scene();
    room.keep(s);
    await router.navigateByUrl('/heroes');
    expect(s.dispose).not.toHaveBeenCalled();
    await router.navigateByUrl('/battle');
    expect(s.dispose).toHaveBeenCalledTimes(1);
    const during = scene(); // finished building while the fight is on
    room.keep(during);
    expect(during.dispose).toHaveBeenCalledTimes(1);
    expect(room.take()).toBeNull();
  });
});
