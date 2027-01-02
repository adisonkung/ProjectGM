import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router, provideRouter } from '@angular/router';
import { savedRenderer } from '../../battle/render/renderer-pref';
import { AccountService } from '../../core/services/account.service';
import { CloudService } from '../../core/services/cloud.service';
import { SoundService } from '../../core/services/sound.service';
import { DEFAULT_SETTINGS, resetSettings, settings } from '../../core/settings';
import { skyFx } from '../../island/sky-fx';
import { titleMusicOn } from '../title/title-music';
import { SettingsComponent } from './settings.component';

const KEYS = ['eldervane-settings', 'eldervane-sound', 'eldervane-title-music', 'projectgm-city-fx', 'projectgm-renderer-v2'];

describe('SettingsComponent', () => {
  let f: ComponentFixture<SettingsComponent>, el: HTMLElement;
  const clear = () => { resetSettings(); KEYS.forEach(k => localStorage.removeItem(k)); };
  const open = async (tab?: string) => {
    await TestBed.configureTestingModule({ imports: [SettingsComponent], providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { data: tab ? { tab } : {} } } }] }).compileComponents();
    f = TestBed.createComponent(SettingsComponent);
    f.detectChanges();
    el = f.nativeElement;
  };
  const go = (tab: string) => { el.querySelector<HTMLElement>('#set-tab-' + tab)!.click(); f.detectChanges(); };
  const row = (label: string) => el.querySelector<HTMLElement>(`.row[aria-label="${label}"]`)!;
  const button = (label: string, name: string) => [...row(label).querySelectorAll<HTMLElement>('button, a')].find(b => b.textContent!.trim() === name)!;
  const pick = (label: string, name: string) => { button(label, name).click(); f.detectChanges(); };
  const chosen = (label: string) => row(label).querySelector('[aria-pressed="true"]')!.textContent!.trim();
  beforeEach(clear);
  afterEach(clear);

  it('opens on sound, or on the account from the profile, and every category has rows', async () => {
    await open();
    expect(el.querySelector('[role="tab"][aria-selected="true"]')!.textContent).toContain('เสียง');
    const rows = ['sound', 'picture', 'device', 'fight', 'account', 'system'].map(t => { go(t); return el.querySelectorAll('.row').length; });
    expect(Math.min(...rows)).toBeGreaterThan(1);
    TestBed.resetTestingModule();
    await open('account');
    expect(row('ชื่อเกาะ')).not.toBeNull();
  });

  it('every row of buttons shows exactly one choice and changes it with one tap', async () => {
    await open();
    for (const t of ['sound', 'picture', 'device', 'fight', 'system']) {
      go(t);
      for (const label of [...el.querySelectorAll('.row:not(.off):has([aria-pressed])')].map(r => r.getAttribute('aria-label')!)) {
        if (label === 'เล่นเต็มจอ') continue; // the browser asks for a real tap
        const names = [...row(label).querySelectorAll('[aria-pressed]')].map(b => b.textContent!.trim()), was = chosen(label);
        expect(row(label).querySelectorAll('[aria-pressed="true"]').length).withContext(label).toBe(1);
        const next = names.find(n => n !== was)!;
        pick(label, next);
        expect(chosen(label)).withContext(label).toBe(next);
        pick(label, was);
        expect(chosen(label)).withContext(label).toBe(was);
      }
    }
    expect(settings()).toEqual(DEFAULT_SETTINGS);
  });

  it('sound: four levels under one switch', async () => {
    await open();
    const sliders = () => [...el.querySelectorAll<HTMLInputElement>('input[type="range"]')];
    expect(sliders().map(s => s.value)).toEqual(['70', '100', '100', '100']);
    const music = sliders()[1];
    music.value = '30';
    music.dispatchEvent(new Event('input'));
    f.detectChanges();
    expect(TestBed.inject(SoundService).levels().music).toBeCloseTo(0.3);
    expect(row('เพลงประกอบ').querySelector('output')!.textContent).toBe('30');
    pick('เสียงในเกม', 'ปิด');
    expect(sliders().every(s => s.disabled)).toBeTrue();
    expect(JSON.parse(localStorage.getItem('eldervane-sound')!).enabled).toBeFalse();
    pick('เสียงในเกม', 'เปิด');
    const play = spyOn(TestBed.inject(SoundService), 'play');
    row('ลองฟัง').querySelectorAll('button').forEach(b => b.click());
    expect(play.calls.allArgs().map(a => a[0])).toEqual(['tap', 'open', 'levelup', 'summon', 'victory']);
  });

  it('switching off all red dots leaves the single ones as they were', async () => {
    await open('device');
    pick('จดหมาย', 'ปิด');
    pick('ทั้งหมด', 'ปิด');
    expect(chosen('ประกาศ')).toBe('ปิด');
    expect((button('ประกาศ', 'เปิด') as HTMLButtonElement).disabled).toBeTrue();
    pick('ทั้งหมด', 'เปิด');
    expect([chosen('จดหมาย'), chosen('ประกาศ')]).toEqual(['ปิด', 'เปิด']);
  });

  it('puts everything back only at the second tap, and never touches the save', async () => {
    await open('picture');
    const name = TestBed.inject(AccountService).islandName();
    pick('คุณภาพภาพ', 'ประหยัด');
    pick('เมฆและแสงบนเกาะลอยฟ้า', 'เต็ม');
    expect(skyFx()).toBe('full');
    go('sound'); pick('เพลงหน้าเข้าเกม', 'ปิด');
    go('system'); pick('ตัววาดฉากต่อสู้', 'สำรอง');
    expect(savedRenderer()).toBe('dom');
    pick('คืนค่าเริ่มต้น', 'คืนค่าทั้งหมด');
    expect(settings().quality).toBe('low');
    pick('คืนค่าเริ่มต้น', 'กดอีกครั้งเพื่อยืนยัน');
    expect(settings()).toEqual(DEFAULT_SETTINGS);
    expect([skyFx(), titleMusicOn(), savedRenderer()]).toEqual([null, true, 'pixi']);
    expect(TestBed.inject(AccountService).islandName()).toBe(name);
  });

  it('renames the island in a window and refuses a name that is too short', async () => {
    await open('account');
    pick('ชื่อเกาะ', 'เปลี่ยนชื่อ');
    const box = () => el.querySelector<HTMLInputElement>('#rename-name')!, save = () => el.querySelector<HTMLButtonElement>('[type="submit"]')!;
    const write = (v: string) => { box().value = v; box().dispatchEvent(new Event('input')); f.detectChanges(); };
    write('ก');
    expect(save().disabled).toBeTrue();
    write('เกาะดารา');
    save().click(); f.detectChanges();
    expect(el.querySelector('[role="dialog"]')).toBeNull();
    expect(row('ชื่อเกาะ').textContent).toContain('เกาะดารา');
  });

  it('dresses the profile, and offers no save to take away or bring in', async () => {
    await open('account');
    expect([row('ส่งออกเซฟ'), row('นำเข้าเซฟ')]).toEqual([null!, null!]);
    pick('รูปและกรอบ', 'ตกแต่ง');
    el.querySelectorAll<HTMLElement>('.grid button')[1].click(); f.detectChanges();
    expect(TestBed.inject(AccountService).portraitId()).not.toBe('default');
  });

  it('online: who plays, when the save went up, and a way out that never loses anything', async () => {
    const player = signal<{ name: string } | null>(null), sync = signal('saved'), savedAt = signal<number | null>(new Date().setHours(9, 5, 0, 0)), logout = jasmine.createSpy('logout').and.returnValues(Promise.resolve(false), Promise.resolve(true));
    TestBed.overrideProvider(CloudService, { useValue: { player, sync, savedAt, logout, flush: async () => { sync.set('saved'); } } });
    await open('account');
    expect(row('เซฟบนเซิร์ฟเวอร์')).toBeNull();
    expect(el.querySelector('.out')).withContext('nobody signed in').toBeNull();
    player.set({ name: 'เมย์' }); f.detectChanges();
    expect(row('เข้าเล่นในชื่อ').textContent).toContain('เมย์');
    expect(row('เซฟบนเซิร์ฟเวอร์').textContent).toContain('ล่าสุด 09:05');
    sync.set('waiting'); f.detectChanges();
    expect(row('เซฟบนเซิร์ฟเวอร์').textContent).toContain('ยังไม่ได้บันทึก');
    const go = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true);
    const out = () => el.querySelector<HTMLElement>('.out')!, sure = (name: string) => { [...el.querySelectorAll<HTMLElement>('[role="dialog"] .do button')].find(b => b.textContent!.trim() === name)!.click(); f.detectChanges(); };
    f.componentInstance.tab.set('sound'); f.detectChanges();
    out().click(); f.detectChanges();   // in sight on every category, and a slip of the finger costs nothing
    sure('ยกเลิก');
    expect([logout.calls.count(), el.querySelector('[role="dialog"]')]).toEqual([0, null]);
    f.componentInstance.tab.set('account'); f.detectChanges();
    for (const left of [0, 1]) {
      if (left) { out().click(); f.detectChanges(); } else pick('เข้าเล่นในชื่อ', 'ออกจากระบบ');
      sure('ออกจากระบบ');
      await new Promise(done => setTimeout(done)); f.detectChanges();
      expect(go).toHaveBeenCalledTimes(left);
      if (!left) expect(el.querySelector('.notice')!.textContent).toContain('ยังออกไม่ได้');
    }
    expect(go).toHaveBeenCalledWith('/');
  });

  it('leads to the test rooms, and back to where the player came from', async () => {
    await open('system');
    expect([...el.querySelectorAll('.seg a')].slice(0, 2).map(a => a.getAttribute('href'))).toEqual(['/sprite-lab', '/lab']);
    const nav = spyOn(TestBed.inject(Router), 'navigateByUrl').and.resolveTo(true);
    el.querySelector<HTMLElement>('.back')!.click();
    expect(nav).toHaveBeenCalledWith('/home');
  });
});
