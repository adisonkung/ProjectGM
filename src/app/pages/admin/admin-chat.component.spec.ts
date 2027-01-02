import { ComponentFixture, TestBed } from '@angular/core/testing';
import type { AdminLine } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';
import { AdminChatComponent } from './admin-chat.component';
import { AdminDesk } from './admin-desk';

describe('AdminChatComponent', () => {
  let f: ComponentFixture<AdminChatComponent>, el: HTMLElement, lines: AdminLine[], asked: { what: string; body: unknown }[];
  const line = (id: number, more: Partial<AdminLine> = {}): AdminLine => ({ id, player: 'p' + id, name: 'คน ' + id, island: 'เกาะ ' + id, room: 'ห้องทุกคน', text: 'ข้อความ ' + id, at: 1, flags: 0, gone: false, mutedUntil: null, ...more });
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done, 5)); f.detectChanges(); };
  const tap = async (row: number, name: string): Promise<void> => { [...el.querySelectorAll('li')[row].querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); await settle(); };
  const writes = () => asked.filter(a => !a.what.startsWith('GET'));
  beforeEach(async () => {
    lines = [line(3, { flags: 2 }), line(2, { room: 'กิลด์ หมาป่า' }), line(1, { gone: true })]; asked = [];
    TestBed.configureTestingModule({ providers: [AdminDesk, { provide: CLOUD_FETCH, useValue: async (path: string, init: RequestInit) => { asked.push({ what: init.method + ' ' + path, body: init.body ? JSON.parse(init.body as string) : null }); return new Response(JSON.stringify(init.method === 'GET' ? { lines } : {})); } }] });
    f = TestBed.createComponent(AdminChatComponent); el = f.nativeElement; f.detectChanges(); await settle();
  });
  afterEach(() => f.destroy());

  it('shows first what players told the admin of', () => {
    expect(el.querySelector('.sum')!.textContent).toContain('มี 1 ข้อความ');
    expect(el.querySelectorAll('li.told').length).toBe(1); expect(el.querySelector('li.told')!.textContent).toContain('ถูกแจ้ง 2 คน');
    expect(el.querySelectorAll('li')[1].textContent).toContain('กิลด์ หมาป่า'); expect(el.querySelectorAll('li')[2].textContent).toContain('ลบแล้ว');
  });

  it('deletes a line only after a second tap', async () => {
    await tap(0, 'ลบข้อความ'); expect(writes()).toEqual([]);
    await tap(0, 'กดยืนยัน'); expect(writes()).toEqual([{ what: 'DELETE admin/chat/3', body: null }]);
  });

  it('keeps a player quiet for a while, and lets them speak again', async () => {
    await tap(0, 'พักการพูด'); lines = [line(3, { mutedUntil: Date.now() + 9e6 })]; await tap(0, '1 วัน');
    expect(writes()).toEqual([{ what: 'POST admin/players/p3', body: { mute: 24 } }]);
    expect(el.querySelector('li')!.textContent).toContain('พักการพูดถึง');
    await tap(0, 'ให้พูดได้'); expect(writes().at(-1)!.body).toEqual({ mute: 0 });
  });
});
