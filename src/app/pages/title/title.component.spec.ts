import { signal } from '@angular/core';
import { fakeAsync, flushMicrotasks, TestBed, tick } from '@angular/core/testing';
import { Router } from '@angular/router';
import { routes } from '../../app.routes';
import { GameViewport } from '../../core/game-viewport';
import { AccountService } from '../../core/services/account.service';
import { CloudService, CloudStatus } from '../../core/services/cloud.service';
import { GoogleService } from '../../core/services/google.service';
import { SoundService } from '../../core/services/sound.service';
import type { SaveHead, Taken } from '../../../../server/src/wire';
import { PageLoader } from '../../loading/page-loader.service';
import { TitleComponent } from './title.component';

describe('Aren title', () => {
  const status = signal<CloudStatus>('off'), clash = signal<SaveHead | null>(null), taken = signal<Taken | null>(null), thrown = signal<Taken | null>(null);
  const back = signal(false), note = signal<string | null>(null);
  beforeEach(() => { status.set('off'); clash.set(null); taken.set(null); thrown.set(null); back.set(false); note.set(null); });
  function setup(needsName: boolean) {
    const portrait = signal(false);
    const navigateByUrl = jasmine.createSpy('navigateByUrl').and.resolveTo(true);
    TestBed.configureTestingModule({ providers: [
      { provide: GameViewport, useValue: { portrait, fullscreenAvailable: false } },
      { provide: Router, useValue: { navigateByUrl } },
      { provide: CloudService, useValue: { status, clash, taken, thrown, google: () => '1-a.apps.googleusercontent.com', trouble: () => null, login: async () => 'need-code', mayPlay: () => status() === 'off' || status() === 'in', player: () => null, ready: () => Promise.resolve() } },
      { provide: GoogleService, useValue: { back, note, invite: '' } },
      { provide: AccountService, useValue: { needsName: () => needsName } },
      { provide: PageLoader, useValue: { hold: () => {}, opened: () => Promise.resolve() } },
      { provide: SoundService, useValue: { output: () => null } },
    ] });
    // Even a broken art layer must leave an operable start button.
    spyOn(HTMLImageElement.prototype, 'decode').and.rejectWith(new Error('offline'));
    const fixture = TestBed.createComponent(TitleComponent);
    fixture.detectChanges();
    flushMicrotasks();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.still')).toBeTruthy();
    return { fixture, portrait, navigateByUrl, title: fixture.componentInstance };
  }

  it('owns only the exact root, outside the island name guard', () => {
    const entry = routes.find(r => r.path === '' && r.pathMatch === 'full');
    expect(entry?.data?.['titleScreen']).toBeTrue();
    expect(entry?.loadComponent).toBeDefined();
  });

  for (const needsName of [true, false]) {
    it('fades before navigating once to ' + (needsName ? 'welcome' : 'home'), fakeAsync(() => {
      const { title, portrait, navigateByUrl } = setup(needsName);
      portrait.set(true);
      title.start();
      expect(title.leaving()).toBeFalse();
      portrait.set(false);
      title.start();
      title.start();
      tick(title.fadeMs - 1);
      expect(navigateByUrl).not.toHaveBeenCalled();
      tick(1);
      expect(navigateByUrl).toHaveBeenCalledOnceWith(needsName ? '/welcome' : '/home', { replaceUrl: true });
    }));
  }

  it('nobody signed in: the sign-in comes by itself, and only after it the words of the game', fakeAsync(() => {
    status.set('out');
    const { fixture, title, navigateByUrl } = setup(false), el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('app-login-panel')).withContext('without a tap').toBeTruthy();
    expect(title.words()).toBe('');
    // signed in, but two saves: the player chooses first
    clash.set({} as SaveHead); status.set('in'); fixture.detectChanges();
    expect(el.querySelector('app-login-panel')).toBeNull();
    title.start();
    expect([title.words(), title.leaving()]).toEqual(['', false]);
    clash.set(null); fixture.detectChanges();
    expect(el.querySelector('.start')!.getAttribute('aria-label')).toContain('แตะเพื่อเข้าสู่เกม');
    expect(title.leaving()).withContext('the game waits for the tap').toBeFalse();
    title.start(); tick(title.fadeMs);
    expect(navigateByUrl).toHaveBeenCalledOnceWith('/home', { replaceUrl: true });
  }));

  it('already signed in: no sign-in, one tap', fakeAsync(() => {
    status.set('in');
    const { fixture, title, navigateByUrl } = setup(false);
    expect(fixture.nativeElement.querySelector('app-login-panel')).toBeNull();
    expect(fixture.nativeElement.querySelector('.still').textContent).toBe('แตะเพื่อเข้าสู่เกม');
    title.start(); tick(title.fadeMs);
    expect(navigateByUrl).toHaveBeenCalledTimes(1);
  }));

  it('the sign-in was closed: the words lead back to it, and it does not come again by itself', fakeAsync(() => {
    status.set('away');
    const { fixture, title, navigateByUrl } = setup(false), panel = () => fixture.nativeElement.querySelector('app-login-panel');
    panel().querySelector('.close').click(); fixture.detectChanges();
    status.set('out'); fixture.detectChanges();
    expect(panel()).toBeNull();
    expect(title.words()).toBe('แตะเพื่อเข้าสู่ระบบ');
    title.start(); fixture.detectChanges();
    expect(panel()).toBeTruthy();
    expect(navigateByUrl).not.toHaveBeenCalled();
  }));

  it('sent back by another device: the sign-in opens as soon as the notice was read', fakeAsync(() => {
    status.set('out'); taken.set({ device: 'iPhone', at: 1 }); thrown.set({ device: 'iPhone', at: 1 });
    const { fixture, title } = setup(false), panel = () => fixture.nativeElement.querySelector('app-login-panel');
    expect(title.ready()).toBeTrue();
    expect(panel()).toBeNull();
    thrown.set(null); fixture.detectChanges();
    expect(panel().textContent).toContain('ย้ายไปเล่นที่เครื่องอื่นแล้ว');
    title.asking.set(false); fixture.detectChanges();
    expect(panel()).withContext('closing it is allowed').toBeNull();
  }));

  it('back from Google: no opening, the sign-in goes on by itself', fakeAsync(() => {
    back.set(true); note.set('x.y.z'); status.set('checking');
    const { fixture, title, navigateByUrl } = setup(false), panel = () => fixture.nativeElement.querySelector('app-login-panel');
    expect(title.ready()).toBeTrue();
    expect(panel()).withContext('the server has not answered yet').toBeNull();
    status.set('out'); fixture.detectChanges();
    expect(panel().textContent).toContain('กำลังเข้าด้วยบัญชี Google');
    status.set('in'); fixture.detectChanges();
    expect(panel()).toBeNull();
    expect(title.words()).toBe('แตะเพื่อเข้าสู่เกม');
    tick(title.fadeMs);
    expect(navigateByUrl).not.toHaveBeenCalled();
  }));

  it('waits for the first answer of the server instead of guessing', fakeAsync(() => {
    status.set('checking');
    const { fixture, title, navigateByUrl } = setup(false);
    expect([title.words(), fixture.nativeElement.querySelector('app-login-panel')]).toEqual(['', null]);
    title.start();
    expect(title.leaving()).toBeFalse();
    status.set('in');
    flushMicrotasks();
    tick(title.fadeMs);
    expect(navigateByUrl).toHaveBeenCalledTimes(1);
  }));

  it('cancels a pending departure if the user leaves first', fakeAsync(() => {
    const { fixture, title, navigateByUrl } = setup(false);
    title.start();
    fixture.destroy();
    tick(title.fadeMs);
    expect(navigateByUrl).not.toHaveBeenCalled();
  }));
});
