import { signal } from '@angular/core';
import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';

import { provideRouter, Router } from '@angular/router';
import { SaveService } from '../../core/services/save.service';
import { WARP_MS, warpOrigin, warpPalette } from './tower-warp.component';
import { SoundService } from '../../core/services/sound.service';
import { TowerComponent } from './tower.component';
import { TowerLayout } from './tower-layout';
import { climbHeight, climbRail } from './tower-climb-art';
import { TOWER_REWARDS } from '../../core/data/economy';
import { NIGHTMARE_FLOORS } from '../../core/data/tower-nightmare';

describe('TowerComponent', () => {
  let component: TowerComponent;
  let fixture: ComponentFixture<TowerComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TowerComponent],
      providers: [provideRouter([]), { provide: TowerLayout, useValue: { desktop: signal(false) } }],
    })
    .compileComponents();

    fixture = TestBed.createComponent(TowerComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('previews locked floors without exposing an entry link or changing the save', () => {
    const save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, cleared: 0 })); fixture.detectChanges();
    const before = save.state();
    component.focusedFloor.set(10); fixture.detectChanges();
    const preview = (fixture.nativeElement as HTMLElement).querySelector('.floor-preview')!;
    expect(preview.querySelector('a')).toBeNull();
    expect(preview.textContent).toContain('พิชิตชั้น 9');
    expect(save.state()).toBe(before);
  });

  it('defaults to the next floor and retains replay entry for cleared floors', () => {
    TestBed.inject(SaveService).update(s => ({ ...s, cleared: 3 })); fixture.detectChanges();
    expect(component.selected().floor).toBe(4);
    let enter = (fixture.nativeElement as HTMLElement).querySelector('.floor-preview a')!;
    expect(enter.getAttribute('href')).toBe('/battle?floor=4&mode=tower&go=1');
    component.focusedFloor.set(1); fixture.detectChanges();
    enter = (fixture.nativeElement as HTMLElement).querySelector('.floor-preview a')!;
    expect(enter.getAttribute('href')).toBe('/battle?floor=1&mode=tower&go=1');
    expect(enter.textContent).toContain('สู้อีกครั้ง');
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});

describe('Tower desktop Milestone Climb', () => {
  let component: TowerComponent;
  let fixture: ComponentFixture<TowerComponent>;
  let el: HTMLElement;
  let save: SaveService;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TowerComponent],
      providers: [provideRouter([]), { provide: TowerLayout, useValue: { desktop: signal(true) } }],
    }).compileComponents();
    save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, cleared: 3 }));
    fixture = TestBed.createComponent(TowerComponent);
    component = fixture.componentInstance;
    el = fixture.nativeElement;
    fixture.detectChanges();
  });

  it('stacks the floors bottom to top on evenly spaced balconies', () => {
    for (let f = 2; f <= 20; f++) expect(climbRail(f)).toBeGreaterThan(climbRail(f - 1));
    for (let f = 4; f <= 20; f++) expect(Math.abs(climbRail(f) - climbRail(f - 1) - 398.5)).toBeLessThan(2);
    expect(climbHeight(20)).toBeGreaterThan(climbRail(20));
    const plates = [...el.querySelectorAll<HTMLElement>('.climb-floors li')];
    expect(plates.length).toBe(20);
    const bottom = (f: number) => parseFloat(el.querySelector<HTMLElement>(`[data-floor="${f}"]`)!.style.bottom);
    expect(bottom(1)).toBeLessThan(bottom(2));
    expect(bottom(10)).toBeGreaterThan(bottom(9));
    expect(el.querySelector('.plate.selected .plate-name b')!.textContent).toContain(component.floors()[3].name);
    expect(el.querySelector('.plate.next .here')).not.toBeNull();
  });

  it('continues F10 saves at F11 and shows the new bosses on F17 and F20', () => {
    save.update(s => ({ ...s, cleared: 10 }));
    fixture.detectChanges();
    expect(component.selected().floor).toBe(11);
    expect(el.querySelector('.climb-cta')!.getAttribute('href')).toBe('/battle?floor=11&mode=tower&go=1');
    expect(component.climbFloors().filter(f => f.boss).map(f => f.floor)).toEqual([7, 10, 17, 20]);
    expect(component.keyEnemy(13)).toBe('sicklehorn');
    expect(component.keyEnemy(17)).toBe('hollow_maw');
    expect(component.keyEnemy(20)).toBe('forest_oblivion');
    expect(component.milestones().map(m => m.floor)).toEqual([5, 10, 15, 20]);
  });

  it('shows first-clear rewards until the floor is cleared, then the repeat rewards', () => {
    // the rewards moved into the floor-detail panel (user 2026-11-30)
    expect(el.querySelector('.detail .ornate')!.textContent).toContain('รางวัลผ่านครั้งแรก');
    expect(el.querySelectorAll('.reward-tiles li').length).toBe(1 + (TOWER_REWARDS[4].firstClear.items?.length ?? 0));
    (el.querySelector('[data-floor="2"] .plate') as HTMLButtonElement).click(); fixture.detectChanges();
    expect(component.selected().floor).toBe(2);
    expect(el.querySelector('.detail .ornate')!.textContent).toContain('รางวัลลงซ้ำ');
    expect(el.querySelectorAll('.reward-tiles li').length).toBe(1);
    expect(el.querySelector('.reward-tiles b')!.textContent).toContain('+' + TOWER_REWARDS[2].clear.heroExp);
    expect(el.querySelector('.climb-cta')!.getAttribute('href')).toBe('/battle?floor=2&mode=tower&go=1');
  });

  it('no wave list (user 2026-11-30); a locked floor shows what to clear first', () => {
    component.focusedFloor.set(10); fixture.detectChanges();
    expect(el.querySelector('.wave')).toBeNull();
    expect(el.querySelectorAll('.facts > div').length).toBe(3);
    expect(el.querySelector('.climb-cta')).toBeNull();
    expect(el.querySelector('.locked-note')!.textContent).toContain('พิชิตชั้น 9');
  });

  it('shows the saved team on a read-only mini formation board, against the recommended band', () => {
    const team = save.state().team;
    const board = el.querySelector('app-formation-mini')!;
    expect(board.querySelectorAll('.unit').length).toBe(team.length);
    expect(board.querySelector('button, a, [tabindex]')).toBeNull();
    expect(getComputedStyle(board).pointerEvents).toBe('none');
    expect(el.querySelector('.prep-links a[href="/team"]')).not.toBeNull();
    expect(component.team().rows.every(r => r.portrait.startsWith('/portraits/'))).toBeTrue();
    expect(el.querySelector('.team-fit .fit')!.textContent!.trim().length).toBeGreaterThan(0);
  });

  it('replays the pick effects and warps out before opening the battle', fakeAsync(() => {
    const before = component.fxTick();
    (el.querySelector('[data-floor="2"] .plate') as HTMLButtonElement).click(); fixture.detectChanges();
    expect(component.fxTick()).toBe(before + 1);
    expect(el.querySelector('.plate.selected .plate-burst')).not.toBeNull();
    const nav = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    (el.querySelector('.climb-cta') as HTMLAnchorElement).click(); fixture.detectChanges();
    expect(component.warping()?.floor).toBe(2);
    expect(component.warping()?.palette).toBe('normal');
    expect(el.querySelector('img[src*="/ui/tower/portal"]')?.getAttribute('src')).toBe('/ui/tower/portal.webp');
    expect(el.querySelector('.warp-out')!.textContent).toContain('ชั้น 2');
    expect(nav).not.toHaveBeenCalled();
    tick(WARP_MS-1);
    expect(nav).not.toHaveBeenCalled();
    tick(1);
    expect(nav).toHaveBeenCalledWith(['/battle'], { queryParams: { floor: 2, mode: 'tower', go: 1 } });
    tick(3000);
  }));

  it('anchors a visible gate, or the selected balcony on high floors', () => {
    const panel = new DOMRect(0,100,443.5,700);
    expect(warpOrigin(new DOMRect(0,0,443.5,887), panel, undefined, 900)).toEqual({x:223,y:681.5});
    const plate = new DOMRect(20,320,403,60);
    expect(warpOrigin(new DOMRect(0,1500,443.5,887), panel, plate, 900)).toEqual({x:223,y:350});
    expect(warpPalette(true,false)).toBe('nightmare');
  });

  it('discards the old portal bitmap if the player changes floors during decoding', async () => {
    const image = el.querySelector<HTMLImageElement>('img[src*="/ui/tower/portal"]')!;
    const bitmap = jasmine.createSpyObj<ImageBitmap>('bitmap', ['close']);
    spyOn(window, 'createImageBitmap').and.resolveTo(bitmap);
    const pending = component.prepareVortex(image);
    component.focusedFloor.set(7);
    fixture.detectChanges();
    await pending;
    expect(bitmap.close).toHaveBeenCalledOnceWith();
    expect(image.getAttribute('src')).toBe('/ui/tower/portal-boss.webp');
  });

  it('uses the real boss wave, ignores repeated taps, and unlocks the page on cancelled navigation', fakeAsync(() => {
    save.update(s => ({ ...s, cleared: 7 }));
    component.focusedFloor.set(7);
    fixture.detectChanges();
    const nav = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(false);
    const play = spyOn(TestBed.inject(SoundService), 'play');
    const link = el.querySelector<HTMLAnchorElement>('.climb-cta')!;
    link.click();
    link.click();
    fixture.detectChanges();
    expect(component.warping()?.palette).toBe('boss');
    expect(el.querySelector('img[src*="/ui/tower/portal"]')?.getAttribute('src')).toBe('/ui/tower/portal-boss.webp');
    expect(getComputedStyle(el.querySelector('.warp-out canvas.boss')!).filter).toBe('none');
    expect(play).toHaveBeenCalledOnceWith('tower-warp');
    component.setMode('nightmare');
    tick(WARP_MS);
    expect(nav).toHaveBeenCalledOnceWith(['/battle'], {queryParams:{floor:7,mode:'tower',go:1}});
    expect(component.warping()).toBeNull();
    tick(3000);
  }));

  it('prioritizes Nightmare on a boss floor and keeps its direct load query', fakeAsync(() => {
    save.update(s => ({ ...s, cleared: 10, nightmareCleared: 9 }));
    component.towerMode.set('nightmare');
    fixture.detectChanges();
    const nav = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    el.querySelector<HTMLAnchorElement>('.climb-cta')!.click();
    fixture.detectChanges();
    expect(component.isBoss(10)).toBeTrue();
    expect(component.warping()?.palette).toBe('nightmare');
    expect(el.querySelector('img[src*="/ui/tower/portal"]')?.getAttribute('src')).toBe('/ui/tower/portal-nightmare.webp');
    expect(getComputedStyle(el.querySelector('.warp-out canvas.nightmare')!).filter).toBe('none');
    tick(WARP_MS);
    expect(nav).toHaveBeenCalledOnceWith(['/battle'], {queryParams:{floor:10,mode:'tower',difficulty:'nightmare',go:1}});
    tick(3000);
  }));

  it('cancels the pending transition if the tower is destroyed', fakeAsync(() => {
    const nav = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    el.querySelector<HTMLAnchorElement>('.climb-cta')!.click();
    fixture.detectChanges();
    fixture.destroy();
    tick(WARP_MS+100);
    expect(nav).not.toHaveBeenCalled();
  }));

  it('Nightmare is locked until Normal F10: the switch only explains how to open it', () => {
    const nm = el.querySelector('.climb .mode.nm') as HTMLButtonElement;
    expect(nm.getAttribute('aria-disabled')).toBe('true');
    nm.click(); fixture.detectChanges();
    expect(component.nightmare()).toBeFalse();
    expect(el.querySelector('.mode-hint')!.textContent).toContain('ผ่านชั้น 10');
    expect(el.querySelector('.climb.nightmare')).toBeNull();
  });

  it('switching to Nightmare shows its own progress, Lv 10, gold rewards, the enemy scale and a Nightmare battle link', () => {
    save.update(s => ({ ...s, cleared: 10, nightmareCleared: 2 })); fixture.detectChanges();
    const nav = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    (el.querySelector('.climb .mode.nm') as HTMLButtonElement).click(); fixture.detectChanges();
    expect(component.nightmare()).toBeTrue();
    expect(nav).toHaveBeenCalledWith([], { queryParams: { difficulty: 'nightmare' }, replaceUrl: true });
    expect(el.querySelector('.climb.nightmare')).not.toBeNull();
    expect(el.querySelector('.mode-wave.to-nm')).not.toBeNull();
    expect(component.cleared()).toBe(2);
    expect(component.selected().floor).toBe(3);
    expect(el.querySelector('.milestone-count')!.textContent).toContain('2 / 20');
    expect(el.querySelector('.facts dd')!.textContent).toContain('Lv 10');
    expect(el.querySelector('.banner-text small')!.textContent).toContain('NIGHTMARE');
    expect(el.querySelector('.nm-scale')!.textContent).toContain('HP ×' + NIGHTMARE_FLOORS[3].scale.hp);
    const tiles = component.rewards().tiles;
    expect(tiles).toEqual([{ icon: 'coin', label: 'ทอง', count: '+' + NIGHTMARE_FLOORS[3].firstGold }]);
    expect((el.querySelector('.climb-cta') as HTMLAnchorElement).getAttribute('href')).toBe('/battle?floor=3&mode=tower&difficulty=nightmare&go=1');
    expect(el.querySelector('[data-floor="4"] .plate')!.classList).toContain('locked');
    // and back
    (el.querySelector('.climb .mode.normal') as HTMLButtonElement).click(); fixture.detectChanges();
    expect(component.cleared()).toBe(10);
    expect(el.querySelector('.climb.nightmare')).toBeNull();
  });
});
