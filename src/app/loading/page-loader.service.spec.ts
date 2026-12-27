import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router, RouterOutlet, Routes } from '@angular/router';
import { routes } from '../app.routes';
import { PageCurtainComponent } from './page-curtain.component';
import { pageCurtain, PageLoader } from './page-loader.service';

@Component({ template: 'one' }) class OnePage {}
@Component({ template: '<img src="/small/portraits/kael.webp?spec">two' }) class TwoPage {}
@Component({ template: 'hero' }) class HeroPage {}
@Component({ template: 'fight' }) class FightPage {}
@Component({ imports: [RouterOutlet, PageCurtainComponent], template: '<router-outlet /><app-page-curtain />' }) class ShellComponent {}

describe('PageLoader', () => {
  let arrive: (page: typeof TwoPage) => void, refuse: (e: Error) => void;
  const app: Routes = [{ path: '', canActivateChild: [pageCurtain], children: [
    { path: 'title', component: OnePage, data: { titleScreen: true } },
    { path: 'one', component: OnePage, title: 'หนึ่ง · Eldervane' },
    { path: 'two', loadComponent: () => new Promise((ok, no) => { arrive = ok as typeof arrive; refuse = no; }), title: 'สอง · Eldervane' },
    { path: 'hero/:id', component: HeroPage },
    { path: 'fight', component: FightPage, data: { ownLoader: true } },
    { path: 'old', redirectTo: 'one' },
  ] }];
  const setup = async () => {
    TestBed.configureTestingModule({ imports: [ShellComponent], providers: [provideRouter(app)] });
    const fixture = TestBed.createComponent(ShellComponent), loader = TestBed.inject(PageLoader), router = TestBed.inject(Router);
    fixture.autoDetectChanges();
    loader.start();
    const text = () => (fixture.nativeElement as HTMLElement).textContent!;
    const until = async (ok: () => boolean, what: string) => {
      for (let i = 0; i < 300; i++) { if (ok()) return; await new Promise(r => setTimeout(r, 10)); }
      fail('waited for ' + what + ', phase ' + loader.phase());
    };
    return { fixture, loader, router, text, until };
  };

  it('covers the old page first, loads the next one behind the cover and opens it finished', async () => {
    const { loader, router, text, until } = await setup();
    expect(loader.covered()).toBeTrue();               // a new start is covered from the first frame
    await router.navigateByUrl('/one');
    await until(() => loader.phase() === 'open', 'the first page');
    const going = router.navigateByUrl('/two');
    await until(() => loader.phase() === 'closing', 'the cover');
    expect(text()).toContain('one');                   // the old page stays until nothing of it can be seen
    await until(() => loader.phase() === 'closed', 'a full cover');
    expect(loader.title()).toBe('สอง');
    let work!: () => void, seen = false;
    loader.hold(new Promise<void>(done => (work = done)));
    void loader.opened().then(() => (seen = true));
    await new Promise(r => setTimeout(r, 60));
    arrive(TwoPage);
    await going;
    await new Promise(r => setTimeout(r, 250));
    expect(text()).toContain('two');
    expect(loader.phase()).toBe('closed');             // its picture is there, the page's own work is not
    expect(seen).toBeFalse();
    work();
    await until(() => loader.phase() === 'open', 'the second page');
    expect(seen).toBeTrue();
    expect(loader.progress()).toBe(1);
  });

  it('reserves the runners and the completed frame for the title handoff', async () => {
    const { fixture, loader, router, until } = await setup();
    await router.navigateByUrl('/title');
    await until(() => loader.phase() === 'open', 'the title');
    const going = router.navigateByUrl('/two');
    await until(() => loader.phase() === 'closed', 'the runway');
    expect(loader.enteringGame()).toBeTrue();
    expect(loader.progress()).toBeLessThan(1);
    expect(fixture.nativeElement.querySelector('.pair .aren')).toBeTruthy();
    arrive(TwoPage);
    await going;
    await until(() => loader.progress() === 1, '100%');
    expect(loader.covered()).toBeTrue();
    await until(() => loader.phase() === 'open', 'the destination');
    await router.navigateByUrl('/one');
    expect(loader.enteringGame()).toBeFalse();
  });

  it('stays out of the way inside one page', async () => {
    const { loader, router, until } = await setup();
    await router.navigateByUrl('/hero/1');
    await until(() => loader.phase() === 'open', 'the hero');
    await router.navigateByUrl('/hero/2');
    await router.navigateByUrl('/hero/2?tab=star');
    expect(loader.phase()).toBe('open');
  });

  it('follows a redirect and leaves a fight to its own loading screen', async () => {
    const { loader, router, text, until } = await setup();
    await router.navigateByUrl('/old');
    await until(() => loader.phase() === 'open', 'the redirect');
    expect(text()).toContain('one');
    void router.navigateByUrl('/fight?go=1');
    await until(() => loader.quiet(), 'the dark cut');
    await until(() => loader.phase() === 'open', 'the fight');
    void router.navigateByUrl('/fight');
    expect(loader.phase()).toBe('open');
  });

  it('says so when the code of a page does not arrive', async () => {
    const { fixture, loader, router, until } = await setup();
    await router.navigateByUrl('/one');
    await until(() => loader.phase() === 'open', 'the first page');
    const going = router.navigateByUrl('/two').catch(() => false);
    await until(() => loader.phase() === 'closed', 'a full cover');
    await new Promise(r => setTimeout(r, 30));
    refuse(new Error('offline'));
    await going;
    await until(() => loader.phase() === 'failed', 'the message');
    const again = spyOn(loader, 'retry');
    fixture.detectChanges();
    (fixture.nativeElement as HTMLElement).querySelector<HTMLButtonElement>('app-page-curtain button')!.click();
    expect(again).toHaveBeenCalled();
  });

  it('every page of the game opens through it', () => {
    const pages = (list: Routes, guarded: boolean): string[] => list.flatMap(r => {
      const here = guarded || !!r.canActivate?.includes(pageCurtain);
      return [...(r.loadComponent && !here ? [r.path!] : []), ...pages(r.children ?? [], guarded || !!r.canActivateChild?.includes(pageCurtain))];
    });
    expect(pages(routes, false)).toEqual([]);
  });
});
