import { TestBed } from '@angular/core/testing';
import type { AdminProblems } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';
import { AdminDesk } from './admin-desk';
import { AdminProblemsComponent, deviceName } from './admin-problems.component';

const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const place = { page: '/battle?floor=7', version: 'KCZXEBYZ', screen: '844×390 @3 จอสัมผัส', device: IPHONE };

describe('AdminProblemsComponent', () => {
  it('shows what players wrote and what their games noticed, and takes both off the list', async () => {
    const calls: string[] = [], told: number[] = [], asked: string[] = [];
    let all: AdminProblems = {
      reports: [{ id: 4, player: 'p1', name: 'เมย์', island: 'เกาะเมฆ', cleared: 6, topic: 'stuck', text: 'ค้างตอนกดอัลติ', at: 1, place, faults: ['TypeError: x'], done: false }],
      faults: [{ id: 9, message: 'TypeError: x', stack: 'at y (main-A.js:1:2)', place, times: 12, players: 7, names: ['เมย์', 'บี'], firstAt: 1, lastAt: 2 }],
    };
    TestBed.configureTestingModule({ imports: [AdminProblemsComponent], providers: [AdminDesk, { provide: CLOUD_FETCH, useValue: async (path: string, init: RequestInit) => {
      calls.push(`${init.method} ${path} ${init.body ?? ''}`.trim());
      if (init.method === 'POST') all = { ...all, reports: [{ ...all.reports[0], done: true }] };
      if (init.method === 'DELETE') all = { ...all, faults: [] };
      return new Response(JSON.stringify(all));
    } }] });
    const f = TestBed.createComponent(AdminProblemsComponent), el = f.nativeElement as HTMLElement;
    f.componentInstance.count.subscribe(n => told.push(n)); f.componentInstance.answer.subscribe(p => asked.push(p));
    const settle = async () => { f.detectChanges(); await new Promise(done => setTimeout(done, 20)); f.detectChanges(); };
    const press = async (say: string) => { [...el.querySelectorAll('button')].find(b => b.textContent!.includes(say))!.click(); await settle(); };
    await settle();
    expect(el.textContent).toContain('รอดู 1 เรื่อง');
    expect(el.textContent).toContain('ค้างตอนกดอัลติ');
    expect(el.textContent).toContain('iPhone 18.1, Safari 18');
    expect(el.textContent).toContain('เวอร์ชัน KCZXEBYZ');
    expect(el.textContent).toContain('12 ครั้ง');
    expect(el.textContent).toContain('เมย์, บี และอีก 5 คน');
    await press('ตอบทางจดหมาย');
    expect(asked).toEqual(['p1']);
    await press('ดูแล้ว');
    await press('แก้แล้ว ลบออก');
    expect(calls.some(c => c.startsWith('DELETE'))).toBeFalse();   // the first tap only asks
    await press('กดยืนยันลบ');
    expect(calls).toEqual(['GET admin/problems', 'POST admin/problems/4 {"done":true}', 'DELETE admin/problems/9']);
    expect(told).toEqual([2, 1, 0]);
    f.destroy();
  });

  it('reads the device out of the long name of a browser', () => {
    expect(deviceName('Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36')).toBe('Android 14; SM-S921B, Chrome 131');
    expect(deviceName('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0')).toBe('Windows NT 10.0, Edge 131');
    expect(deviceName('something else')).toBe('something else');
  });
});
