import { signal } from '@angular/core';
import { fakeAsync, flushMicrotasks, TestBed, tick } from '@angular/core/testing';
import { Router } from '@angular/router';
import { routes } from '../../app.routes';
import { GameViewport } from '../../core/game-viewport';
import { AccountService } from '../../core/services/account.service';
import { SoundService } from '../../core/services/sound.service';
import { PageLoader } from '../../loading/page-loader.service';
import { TitleComponent } from './title.component';

describe('Aren title', () => {
  function setup(needsName: boolean) {
    const portrait = signal(false);
    const navigateByUrl = jasmine.createSpy('navigateByUrl').and.resolveTo(true);
    TestBed.configureTestingModule({ providers: [
      { provide: GameViewport, useValue: { portrait, fullscreenAvailable: false } },
      { provide: Router, useValue: { navigateByUrl } },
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

  it('cancels a pending departure if the user leaves first', fakeAsync(() => {
    const { fixture, title, navigateByUrl } = setup(false);
    title.start();
    fixture.destroy();
    tick(title.fadeMs);
    expect(navigateByUrl).not.toHaveBeenCalled();
  }));
});
