import { recordMission } from '../../core/rules/missions';
import { fakeAsync, TestBed, tick } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { Component } from '@angular/core';
import { HomeComponent, HOME_NAV } from './home.component';
import { homeBanners, menuTiles } from './home-entries';
import { RAID_LIMIT } from '../../core/data/regulus';
import { SUMMON_SEALS } from '../../core/data/summon-seals';
import { weekKey } from '../../core/rules/clock';
import { routes } from '../../app.routes';
import { SaveService } from '../../core/services/save.service';
import { InboxService } from '../../core/services/inbox.service';
import { MissionService } from '../../core/services/mission.service';
import { SAMPLE_POST } from '../../../testing/sample-post';
import { allLetters } from '../../core/data/post';

/** the test roster is the legacy fixture → give the save three shipped heroes with banner art */
function ownShipped(): void {
  const save = TestBed.inject(SaveService);
  save.update(s => ({ ...s, heroes: [...s.heroes, ...['bailong', 'kael', 'moye'].map((templateId, k) => ({ ...s.heroes[0], uid: 9000 + k, templateId }))] }));
}

@Component({ template: '' })
class StubPage {}

describe('HomeComponent (K7)', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({
      imports: [HomeComponent],
      providers: [provideRouter([{ path: '**', component: StubPage }])],
    }).compileComponents();
  });

  it('bottom menu reaches heroes, team, gear, summon and the Sky Isle', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const hrefs = [...(f.nativeElement as HTMLElement).querySelectorAll('nav.main-nav a')].map(a => a.getAttribute('href'));
    expect(hrefs).toEqual(HOME_NAV.map(n => n.path));
    expect(hrefs).toContain('/island');
  });

  it('adventure card opens the tower and shows real tower progress', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const card = (f.nativeElement as HTMLElement).querySelector('a.adventure')!;
    expect(card.getAttribute('href')).toBe('/tower');
    expect(card.textContent).toContain(`${f.componentInstance.cleared()} / ${f.componentInstance.totalFloors}`);
  });

  it('menu button toggles the expanded menu; Escape closes it', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    expect(el.querySelector('#home-menu')).not.toBeNull();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); f.detectChanges();
    expect(el.querySelector('#home-menu')).toBeNull();
  });

  it('offers nothing that is not there: every banner, tile and the boss open a page of the game', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement, known = routes.at(-1)!.children!.map(r => '/' + r.path);
    const s = TestBed.inject(SaveService).state();
    for (const b of homeBanners(s, Date.now())) expect(known).withContext(b.title).toContain(b.route);
    for (const t of menuTiles(3, true)) expect(!!t.action || known.includes(t.route!)).withContext(t.th).toBeTrue();
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    expect(el.textContent).not.toContain('LIVE');
    expect(el.querySelector('.wallet button')).toBeNull();   // no + where there is nothing to buy
    const nav = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true);
    (el.querySelector('#home-menu .boss') as HTMLButtonElement).click(); f.detectChanges();
    expect(nav).toHaveBeenCalledWith('/regulus');
    expect(el.querySelector('#home-menu')).toBeNull();
  });

  it('the banners say how it stands: pages, wins left, the floor, and when the week ends', () => {
    const now = Date.parse('2027-01-02T20:00:00+07:00'), s = { ...TestBed.inject(SaveService).state(), cleared: 7, inventory: { [SUMMON_SEALS.standard.id]: 20 }, regulus: { week: weekKey(now), wins: 1 } };
    const say = (route: string, state = s): string => homeBanners(state, now).find(b => b.route === route)!.time;
    expect(say('/gacha')).toContain('20 แผ่น');
    expect(say('/regulus')).toBe(`เหลือ ${RAID_LIMIT - 1} ครั้ง · เริ่มใหม่ใน 1 วัน 4 ชม.`);   // Saturday evening
    expect(say('/regulus', { ...s, regulus: { week: weekKey(now), wins: RAID_LIMIT } })).toContain('ครบแล้ว');
    expect(say('/arena')).toBe('สรุปอันดับใน 1 วัน 4 ชม.');
    expect(say('/arena', { ...s, cleared: 0 })).toContain('เปิดที่หอคอยชั้น');
    expect(say('/tower')).toContain('พิชิตแล้ว 7 จาก 20');
  });

  it('carousel wraps both ways and shows one slide at a time', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const c = f.componentInstance;
    c.show(-1); expect(c.slide()).toBe(c.events().length - 1);
    c.show(c.events().length); expect(c.slide()).toBe(0);
    f.detectChanges();
    expect((f.nativeElement as HTMLElement).querySelectorAll('.slide.on').length).toBe(1);
  });

  it('board scales to the window within limits', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const k = f.componentInstance.scale();
    expect(k).toBeGreaterThanOrEqual(0.55);
    expect(k).toBeLessThanOrEqual(1.2);
  });

  it('plays both arena impacts on hover and removes the effects on exit', () => {
    const matchMedia = window.matchMedia.bind(window);
    spyOn(window, 'matchMedia').and.callFake(() => matchMedia('not all'));
    const f = TestBed.createComponent(HomeComponent);
    f.detectChanges();
    const card = (f.nativeElement as HTMLElement).querySelector('.arena')!;
    card.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }));
    f.detectChanges();
    expect(card.classList).toContain('art-active');
    expect(card.querySelectorAll('app-sheet-fx.clash').length).toBe(2);
    card.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' }));
    f.detectChanges();
    expect(card.classList).not.toContain('art-active');
    expect(card.querySelector('app-sheet-fx')).toBeNull();
  });

  it('starts the three touch intros 300 ms apart and plays a short icon press', fakeAsync(() => {
    const matchMedia = window.matchMedia.bind(window);
    spyOn(window, 'matchMedia').and.callFake(query => matchMedia(query.includes('pointer: coarse') ? 'all' : 'not all'));
    const f = TestBed.createComponent(HomeComponent);
    f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    const activeCards = () => Array.from(el.querySelectorAll('.card.art-active'));
    tick(240); f.detectChanges();
    expect(activeCards()).toEqual([el.querySelector('.adventure')!]);
    tick(300); f.detectChanges();
    expect(activeCards().length).toBe(2);
    tick(300); f.detectChanges();
    expect(activeCards().length).toBe(3);

    const icon = el.querySelector('.main-nav .mn')!;
    icon.dispatchEvent(new PointerEvent('pointerdown', { pointerType: 'touch' }));
    f.detectChanges();
    expect(icon.classList).toContain('art-short');
    expect(icon.classList).toContain('art-active');
    tick(460); f.detectChanges();
    expect(icon.classList).not.toContain('art-active');
    f.destroy();
  }));

  it('skips hover, touch and intro effects under reduced motion', fakeAsync(() => {
    const matchMedia = window.matchMedia.bind(window);
    spyOn(window, 'matchMedia').and.callFake(() => matchMedia('all'));
    const f = TestBed.createComponent(HomeComponent);
    f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    el.querySelector('.arena')!.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }));
    el.querySelector('.arena')!.dispatchEvent(new PointerEvent('pointerdown', { pointerType: 'touch' }));
    tick(1500); f.detectChanges();
    expect(el.querySelector('.art-active, app-sheet-fx')).toBeNull();
    f.destroy();
  }));
  it('banner picker: menu tile opens it, choice persists, cosmetics kept, Escape closes', () => {
    ownShipped();
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement, c = f.componentInstance;
    const acct = c.account;
    acct.setFrame('wuxia');
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    const tile = [...el.querySelectorAll('#home-menu .tile')].find(t => t.textContent!.includes('แบนเนอร์')) as HTMLButtonElement;
    tile.click(); f.detectChanges();
    expect(el.querySelector('#home-menu')).toBeNull();
    expect(el.querySelector('.banner-panel')).not.toBeNull();
    const owned = c.ownedBanners();
    expect(owned.length).toBeGreaterThan(1);
    const pick = owned.find(o => o.id !== c.bannerHero())!;
    const btn = [...el.querySelectorAll('.banner-panel .bn')].find(b => b.textContent!.includes(pick.name)) as HTMLButtonElement;
    btn.click(); f.detectChanges();
    expect(c.bannerHero()).toBe(pick.id);
    expect(c.background()).toBe(pick.banner);
    expect(acct.frame()).toBe('wuxia');
    expect(TestBed.inject(SaveService).state().profile?.banner).toBe(pick.id);
    c.pickBanner('auto'); f.detectChanges();
    expect(acct.bannerId()).toBe('auto');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); f.detectChanges();
    expect(el.querySelector('.banner-panel')).toBeNull();
  });

  it('Kael banner plays as a looping muted video; other heroes stay still images', () => {
    ownShipped();
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const c = f.componentInstance;
    c.pickBanner('kael'); f.detectChanges();
    const v = (f.nativeElement as HTMLElement).querySelector('.backdrop video') as HTMLVideoElement | null;
    if (c.reducedMotion) { expect(v).toBeNull(); return; }
    expect(v).not.toBeNull();
    expect(v!.getAttribute('src')).toBe('banners/kael.mp4');
    expect(v!.muted && v!.loop).toBeTrue();
    const other = c.ownedBanners().find(o => !o.video)!;
    c.pickBanner(other.id); f.detectChanges();
    expect((f.nativeElement as HTMLElement).querySelector('.backdrop video')).toBeNull();
  });

  it('top-right row has the bag but no banner / settings; both moved into the menu panel', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    const labels = [...el.querySelectorAll('.top-right .rb')].map(b => b.getAttribute('aria-label'));
    expect(labels).toContain('กระเป๋า');
    expect(labels).not.toContain('เปลี่ยนแบนเนอร์');
    expect(labels).not.toContain('ตั้งค่า');
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    const tiles = [...el.querySelectorAll('#home-menu .tile')].map(t => t.textContent!);
    expect(tiles.some(t => t.includes('แบนเนอร์'))).toBeTrue();
    expect(tiles.some(t => t.includes('ตั้งค่า'))).toBeTrue();
  });

  it('settings tile opens the settings page', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const nav = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true), el = f.nativeElement as HTMLElement;
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    [...el.querySelectorAll<HTMLButtonElement>('#home-menu .tile')].find(t => t.textContent!.includes('ตั้งค่า'))!.click();
    expect(nav).toHaveBeenCalledWith('/settings');
  });

  it('menu, summon and settings icons turn in place (spin class) instead of drifting', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    expect(el.querySelector('.menu-btn .icon.grid.spin')).not.toBeNull();
    expect(el.querySelector('.main-nav a[href="/gacha"] .icon.summon.spin')).not.toBeNull();
    expect(el.querySelector('.main-nav a[href="/heroes"] .icon.spin')).toBeNull();
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    expect(el.querySelector('#home-menu .icon.settings.spin')).not.toBeNull();
  });

  it('bag button opens the bag; Escape closes it', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    (el.querySelector('.top-right button[aria-label="กระเป๋า"]') as HTMLButtonElement).click(); f.detectChanges();
    expect(el.querySelector('app-home-bag dialog:modal')).not.toBeNull();
    expect(el.querySelectorAll('app-home-bag [role="tab"]').length).toBe(3);
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); f.detectChanges();
    expect(el.querySelector('app-home-bag')).toBeNull();
  });

  it('mail button shows the unread count, opens the mailbox, and the badge goes once everything is read', () => {
    TestBed.inject(SaveService).clock = () => Date.parse('2026-11-30T14:00:00+07:00');
    TestBed.inject(SaveService).post.set(SAMPLE_POST);
    TestBed.inject(InboxService).refresh();
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    const mailBtn = el.querySelector('button[aria-label="จดหมาย"]') as HTMLButtonElement;
    expect(mailBtn.querySelector('.dot')!.textContent!.trim()).toBe(String(allLetters(SAMPLE_POST).filter(m => Date.parse(m.sentAt) <= Date.parse('2026-11-30T14:00:00+07:00')).length));
    mailBtn.click(); f.detectChanges();
    expect(document.querySelector('app-mail-window [role="dialog"]')).not.toBeNull();
    document.querySelectorAll<HTMLButtonElement>('app-mail-window .row').forEach(r => { r.click(); f.detectChanges(); });
    expect(mailBtn.querySelector('.dot')).toBeNull();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); f.detectChanges();
    expect(document.querySelector('app-mail-window')).toBeNull();
  });

  it('news button opens the announcements; its compensation link switches to the mailbox', () => {
    TestBed.inject(SaveService).post.set(SAMPLE_POST);
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    const newsBtn = el.querySelector('button[aria-label="ประกาศ"]') as HTMLButtonElement;
    expect(newsBtn.querySelector('.dot.pip')).not.toBeNull();
    newsBtn.click(); f.detectChanges();
    expect(document.querySelector('app-news-window .banner')).not.toBeNull();
    (document.querySelector('app-news-window .to-mail') as HTMLButtonElement).click(); f.detectChanges();
    expect(document.querySelector('app-news-window')).toBeNull();
    expect(document.querySelector('app-mail-window')).not.toBeNull();
  });

  it('the ranking has its tile in the menu', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement, nav = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true);
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    [...el.querySelectorAll<HTMLButtonElement>('app-home-menu .tile')].find(t => t.textContent!.includes('อันดับ'))!.click();
    expect(nav).toHaveBeenCalledWith('/ranking');
  });

  it('the missions tile opens /missions and shows how many missions are ready', () => {
    const f = TestBed.createComponent(HomeComponent); f.detectChanges();
    const el = f.nativeElement as HTMLElement, missions = TestBed.inject(MissionService);
    (el.querySelector('.menu-btn') as HTMLButtonElement).click(); f.detectChanges();
    const tile = () => [...el.querySelectorAll<HTMLButtonElement>('#home-menu .tile')].find(t => t.textContent!.includes('ภารกิจ'))!;
    const badge = () => tile().querySelector('.pill')?.textContent;
    expect(badge()).toBe(missions.ready() ? String(missions.ready()) : undefined);
    TestBed.inject(SaveService).update(s => recordMission(s, 'SUMMON', 1, Date.now())); f.detectChanges();
    expect(badge()).toBe(String(missions.ready()));
    const nav = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true);
    tile().click();
    expect(nav).toHaveBeenCalledWith('/missions');
  });
});
