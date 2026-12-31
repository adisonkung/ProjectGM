import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { AppComponent, LOBBY_NAV, MAIN_NAV } from './app.component';
import { ISLAND_BUILDINGS } from './core/data/island-layout';
import { FARM_DUNGEONS } from './core/data/economy';
import { actionUnlockFloor } from './core/rules/island';
import { DUNGEON_TYPES } from './pages/dungeons/dungeons.component';

@Component({ template: '' })
class NavigationTestPage {}

describe('AppComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AppComponent],
      providers: [provideRouter([{ path: 'home', component: NavigationTestPage }, { path: 'island', component: NavigationTestPage }, { path: 'heroes', component: NavigationTestPage }, { path: 'heroes/:uid', component: NavigationTestPage }, { path: 'account', component: NavigationTestPage }, { path: 'settings', component: NavigationTestPage }, { path: 'gacha', component: NavigationTestPage }, { path: 'tower', component: NavigationTestPage }, { path: 'dungeons/:type', component: NavigationTestPage }, { path: 'missions', component: NavigationTestPage }])],
    }).compileComponents();
  });

  it('main menu = core loops only (island · heroes · team · summon); island-hub pages are reached from the island', () => {
    const links = MAIN_NAV.map(n => n.path);
    expect(links).toEqual(['/home', '/heroes', '/team', '/gacha']);
    for (const p of ['/tower', '/dungeons', '/forge', '/armory', '/lab']) expect(links).not.toContain(p);
  });

  it('draws no header before the first address is known: nothing is downloaded for a bar the page may not have', () => {
    const fixture = TestBed.createComponent(AppComponent);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('header.bar')).toBeNull();
    expect(fixture.nativeElement.querySelector('app-page-curtain').className).toContain('closed');
  });

  it('island-hub pages (tower, dungeons, forge, armory, battle) light up the island tab', () => {
    const island = MAIN_NAV.find(n => n.path === '/home')!;
    for (const p of ['/tower', '/dungeons', '/forge', '/armory', '/battle', '/lab']) expect(island.match).withContext(p).toContain(p);
  });

  it('keeps shared destinations on island while summon and the roster own their chrome', async () => {
    const fixture = TestBed.createComponent(AppComponent);
    const router = TestBed.inject(Router);
    fixture.detectChanges();
    await router.navigateByUrl('/home');
    fixture.detectChanges();
    const links = () => [...(fixture.nativeElement as HTMLElement).querySelectorAll('nav a')].map(a => a.getAttribute('href'));
    // K7 home (2026-11-19) draws its own top bar and menu: the app bar steps aside there
    expect(fixture.componentInstance.ownChrome()).toBeTrue();
    expect(links()).toEqual([]);
    // summon page (2026-11-22) has its own back / home / wallet bar like other gacha games
    await router.navigateByUrl('/gacha');
    fixture.detectChanges();
    expect(fixture.componentInstance.ownChrome()).toBeTrue();
    // the sky island (C4, 2026-11-30) draws its own header (back + home profile + wallet) too
    await router.navigateByUrl('/island');
    fixture.detectChanges();
    expect(fixture.componentInstance.immersive()).toBeTrue();
    expect(fixture.componentInstance.ownChrome()).toBeTrue();
    expect(links()).toEqual([]);
    const buildingActions = ISLAND_BUILDINGS.flatMap(b => b.actions.map(a => ({ route: a.route, floor: actionUnlockFloor(b, a) })));
    for (const n of LOBBY_NAV.filter(n => !MAIN_NAV.some(core => core.path === n.path))) {
      expect(buildingActions.some(a => a.route === n.path && a.floor === 0)).withContext(n.path).toBeTrue();
    }
    // the summon page draws its own back / home bar (2026-11-22): no lobby menu there
    await router.navigateByUrl('/gacha');
    fixture.detectChanges();
    expect(links()).toEqual([]);
    await router.navigateByUrl('/heroes');
    fixture.detectChanges();
    expect(links()).toEqual([]);
    expect(fixture.componentInstance.ownChrome()).toBeTrue();
    expect(fixture.componentInstance.rosterPage()).toBeTrue();
    expect(fixture.componentInstance.immersive()).toBeTrue();
    expect(fixture.componentInstance.collection()).toBeTrue();
  });

  it('uses the page header and document scrolling for tower and dungeons', async () => {
    const fixture = TestBed.createComponent(AppComponent); fixture.detectChanges();
    for (const route of ['/tower', '/dungeons/hunt']) {
      await TestBed.inject(Router).navigateByUrl(route); fixture.detectChanges();
      expect(fixture.componentInstance.fantasy()).toBeTrue();
      expect(fixture.componentInstance.ownChrome()).toBeTrue();
      expect(fixture.nativeElement.querySelector('header.bar')).toBeNull();
      expect(document.documentElement.classList).not.toContain('lock-screen');
    }
  });

  it('missions draw their own header at full size and keep page scrolling', async () => {
    const fixture = TestBed.createComponent(AppComponent); fixture.detectChanges();
    await TestBed.inject(Router).navigateByUrl('/missions'); fixture.detectChanges();
    expect(fixture.componentInstance.missionsPage()).toBeTrue();
    expect(fixture.componentInstance.ownChrome()).toBeTrue();
    expect(document.documentElement.classList).not.toContain('ui-zoom');
    expect(document.documentElement.classList).not.toContain('lock-screen');
  });

  it('settings and account are one screen with its own header at full size', async () => {
    const fixture = TestBed.createComponent(AppComponent); fixture.detectChanges();
    for (const url of ['/settings', '/account']) {
      await TestBed.inject(Router).navigateByUrl(url); fixture.detectChanges();
      expect(fixture.componentInstance.settingsPage()).toBeTrue();
      expect(fixture.nativeElement.querySelector('header.bar')).toBeNull();
      expect(document.documentElement.classList).not.toContain('ui-zoom');
      expect(document.documentElement.classList).toContain('lock-screen');
    }
  });

  it('one hero draws the shared top bar itself (user 2026-11-30), keeps the 75 % zoom and page scrolling', async () => {
    const fixture = TestBed.createComponent(AppComponent); fixture.detectChanges();
    await TestBed.inject(Router).navigateByUrl('/heroes/1'); fixture.detectChanges();
    const c = fixture.componentInstance;
    expect(c.heroDetailPage()).toBeTrue();
    expect(c.rosterPage()).toBeFalse();
    expect(c.ownChrome()).toBeTrue();
    expect(fixture.nativeElement.querySelector('header.bar')).toBeNull();
    expect(document.documentElement.classList).toContain('ui-zoom');
    expect(document.documentElement.classList).not.toContain('lock-screen');
  });

  it('every page removed from the menu is still reachable from an island building', () => {
    const routes = new Set(ISLAND_BUILDINGS.flatMap(b => b.actions.map(a => a.route.split('/').slice(0, 2).join('/'))));
    for (const p of ['/tower', '/dungeons', '/forge', '/armory', '/lab']) expect(routes).withContext(p).toContain(p);
  });

  it('a feature opens on the island on the same floor as the feature itself (ruins still work) — dungeon floors match FARM_DUNGEONS', () => {
    for (const b of ISLAND_BUILDINGS) {
      for (const a of b.actions) {
        const m = /^\/dungeons\/(\w+)/.exec(a.route);
        if (!m) continue;
        const pool = DUNGEON_TYPES.find(t => t.id === m[1])!.pool;
        const first = Math.min(...FARM_DUNGEONS.filter(d => d.dailyBonusPool === pool).map(d => d.unlockFloor));
        expect(actionUnlockFloor(b, a)).withContext(a.route).toBe(first);
      }
    }
  });
});
