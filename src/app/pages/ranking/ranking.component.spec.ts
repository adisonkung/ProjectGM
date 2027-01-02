import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import type { Ranked, Ranking } from '../../../../server/src/wire';
import { CloudService } from '../../core/services/cloud.service';
import { RankingComponent } from './ranking.component';

const line = (place: number, name: string, more: Partial<Ranked> = {}): Ranked => ({ place, me: false, name, look: 'kael/dark', guild: '', cleared: 12 - place, nightmare: 0, power: 5000 - place, points: 1000 - place, ...more });

describe('RankingComponent', () => {
  let f: ComponentFixture<RankingComponent>, el: HTMLElement, answer: { status: number; body: Ranking | null }, player: ReturnType<typeof signal<{ id: string; name: string } | null>>;
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done)); f.detectChanges(); };
  const open = async (): Promise<void> => { f = TestBed.createComponent(RankingComponent); el = f.nativeElement; f.detectChanges(); await settle(); };
  const tab = async (n: number): Promise<void> => { el.querySelectorAll<HTMLButtonElement>('[role="tab"]')[n].click(); await settle(); };
  beforeEach(() => {
    localStorage.clear();
    player = signal<{ id: string; name: string } | null>({ id: 'me', name: 'x' });
    answer = { status: 200, body: {
      tower: [line(1, 'หนึ่ง', { nightmare: 2, guild: 'กิลด์เอ' }), line(2, 'สอง'), line(3, 'สาม'), line(4, 'สี่'), line(57, 'ฉัน', { me: true, cleared: 1 })],
      power: [line(1, 'แรงสุด'), line(2, 'ฉัน', { me: true })],
      arena: [line(1, 'นักดาบ', { points: 1320 }), line(2, 'ฉัน', { me: true, points: 1040 })],
      guilds: [{ place: 1, me: false, id: '12345', name: 'กิลด์เอ', crest: 2, exp: 2500, members: 4, power: 9, leader: 'หนึ่ง' }],
    } };
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const cloud = TestBed.inject(CloudService);
    Object.defineProperty(cloud, 'player', { value: player });
    spyOn(cloud, 'talk').and.callFake((() => Promise.resolve(answer)) as never);
  });
  afterEach(() => localStorage.clear());

  it('puts the first three on banners, the first in the middle, and everybody else on the list', async () => {
    await open();
    expect([...el.querySelectorAll('.podium li')].map(l => l.getAttribute('data-place'))).toEqual(['2', '1', '3']);
    expect(el.querySelector('[data-place="1"]')!.textContent).toMatch(/13 ชั้น.*ปกติ 11, ฝันร้าย 2/);
    expect(el.querySelector<HTMLImageElement>('[data-place="1"] img')!.src).toContain('portraits/kael.webp');
    expect([...el.querySelectorAll('.list .place')].map(p => p.textContent)).toEqual(['4', '57']);
    expect(el.querySelector('.mine')!.textContent).toContain('57');
  });

  it('has a board for the teams and one for the guilds, and shows the way onto them', async () => {
    await open();
    await tab(1);
    expect(el.querySelector('.podium .me')!.textContent).toContain('4,998');
    expect(el.querySelector('.list')!.textContent).toContain('อันดับ 3');
    await tab(3);
    expect(el.querySelector('.podium')!.textContent).toContain('เลเวล 2');
    expect(el.querySelector('.podium app-guild-shield')).not.toBeNull();
    expect(el.querySelector<HTMLAnchorElement>('.mine a')!.getAttribute('href')).toBe('/guild');
  });

  it('has a board for the arena, which its page can open directly', async () => {
    await open();
    await tab(2);
    expect(el.querySelector('[data-place="1"]')!.textContent).toMatch(/นักดาบ.*1,320 แต้ม.*แพลทินัม/); expect(el.querySelector('.mine')!.textContent).toContain('1,040 แต้ม');
    TestBed.inject(ActivatedRoute).snapshot = { queryParamMap: convertToParamMap({ board: 'arena' }) } as never;
    await open();
    expect(el.querySelector('#rk-arena')!.getAttribute('aria-selected')).toBe('true');
  });

  it('is empty at first, and says when the server does not answer or nobody is signed in', async () => {
    answer = { status: 200, body: { tower: [], power: [], arena: [], guilds: [] } };
    await open();
    expect(el.querySelector('.podium')!.textContent).toContain('ยังไม่มีใคร');
    expect(el.querySelector('.mine a')!.getAttribute('href')).toBe('/tower');
    answer = { status: 0, body: null };
    await open();
    expect(el.querySelector('.state')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    player.set(null);
    await open();
    expect(el.querySelector('.state')!.textContent).toContain('เข้าสู่ระบบ');
  });
});
