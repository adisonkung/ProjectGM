import { ComponentFixture, TestBed } from '@angular/core/testing';
import type { AdminPost } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';
import { AdminComponent } from './admin.component';
import { readSections, writeSections } from './admin-post.component';

describe('AdminPostComponent', () => {
  let f: ComponentFixture<AdminComponent>, el: HTMLElement, post: AdminPost, asked: { what: string; body: Record<string, unknown> | null }[];
  const fetch = async (path: string, init: RequestInit): Promise<Response> => {
    const body = init.body ? JSON.parse(init.body as string) : null;
    asked.push({ what: init.method + ' ' + path, body });
    if (path === 'admin/players') return new Response(JSON.stringify({ players: [{ id: 'p1', name: 'เมย์', codeEnd: 'x', google: false, disabled: false, createdAt: 1, seenAt: null, devices: 0, save: null }] }));
    if (init.method === 'DELETE') post = { letters: [], notices: [] };
    return new Response(JSON.stringify(post));
  };
  const settle = async (): Promise<void> => { f.detectChanges(); await new Promise(done => setTimeout(done, 20)); f.detectChanges(); };
  const tap = async (name: string): Promise<void> => { [...el.querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); };
  const field = (label: string) => [...el.querySelectorAll('label')].find(l => l.textContent!.trim().startsWith(label))!.querySelector<HTMLInputElement>('input, select, textarea')!;
  const fill = (label: string, value: string): void => { const i = field(label); i.value = value; i.dispatchEvent(new Event(i.tagName === 'SELECT' ? 'change' : 'input')); f.detectChanges(); };
  const writes = () => asked.filter(a => !a.what.startsWith('GET'));
  beforeEach(async () => {
    asked = []; post = { letters: [], notices: [] };
    TestBed.configureTestingModule({ providers: [{ provide: CLOUD_FETCH, useValue: fetch }] });
    f = TestBed.createComponent(AdminComponent); el = f.nativeElement; f.detectChanges();
    void f.componentInstance.open('รหัสของผู้ดูแล'); await settle();
  });

  it('sends a letter with gifts after a second tap, to everybody or to one', async () => {
    await tap('จดหมาย');
    await tap('ส่งจดหมาย');
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('หัวข้อ');
    fill('หัวข้อ', 'ของขวัญ'); fill('ข้อความ', 'สวัสดี\n\n รับของได้เลย ');
    await tap('เพิ่มของ'); await tap('เพิ่มของ');
    const counts = el.querySelectorAll<HTMLInputElement>('.gift input');
    counts[0].value = '150'; counts[0].dispatchEvent(new Event('input')); counts[1].value = '0'; counts[1].dispatchEvent(new Event('input')); f.detectChanges();
    await tap('ส่งจดหมาย');
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('จำนวน');
    counts[1].value = '5000'; counts[1].dispatchEvent(new Event('input')); f.detectChanges();
    await tap('ส่งจดหมาย');
    expect(writes()).toEqual([]);
    post = { notices: [], letters: [{ id: 'l', kind: 'event', from: 'x', title: 'ของขวัญ', body: ['a'], sentAt: '2027-01-02T00:00:00Z', rewards: [{ id: 'gems', count: 150 }], to: null, taken: 3 }] };
    await tap('กดยืนยัน ส่งถึง ทุกคน');
    expect(writes()).toEqual([{ what: 'POST admin/post', body: { kind: 'letter', player: null, days: 14, type: 'event', from: 'ทีมงาน Eldervane', title: 'ของขวัญ', body: ['สวัสดี', 'รับของได้เลย'], rewards: [{ id: 'gems', count: 150 }, { id: 'gold', count: 5000 }] } }]);
    expect(el.querySelector('.sent')!.textContent).toContain('รับแล้ว 3 คน');
    expect(field('หัวข้อ').value).toBe('');
    fill('ถึง', 'p1'); fill('หัวข้อ', 'ส่วนตัว'); fill('ข้อความ', 'x'); fill('หมดอายุ', '0');
    await tap('ส่งจดหมาย'); await tap('กดยืนยัน ส่งถึง เมย์');
    expect([writes().at(-1)!.body!['player'], writes().at(-1)!.body!['days']]).toEqual(['p1', null]);
    await tap('เรียกคืน'); await tap('กดยืนยัน');
    expect(writes().at(-1)!.what).toBe('DELETE admin/post/l');
  });

  it('writes a notice in sections, and takes it up again to change it', async () => {
    await tap('ประกาศ');
    fill('ชนิด', 'emergency'); fill('หัวข้อ', 'ปิดปรับปรุง'); fill('สรุป', 'สิบนาที'); fill('สถานะ', 'กำลังแก้'); fill('เนื้อหา', '# สาเหตุ\n- เครื่องร้อน\nพักก่อน');
    await tap('เผยแพร่ประกาศ');
    post = { letters: [], notices: [{ id: 'n', kind: 'emergency', title: 'ปิดปรับปรุง', date: '2027-01-02T00:00:00Z', summary: 'สิบนาที', facts: [{ label: 'สถานะ', value: 'กำลังแก้' }], sections: [{ heading: 'สาเหตุ', lines: ['เครื่องร้อน', 'พักก่อน'] }] }] };
    await tap('กดยืนยัน ให้ทุกคนเห็น');
    expect(writes().at(-1)).toEqual({ what: 'POST admin/post', body: { kind: 'notice', type: 'emergency', title: 'ปิดปรับปรุง', summary: 'สิบนาที', version: '', pinned: false, facts: [{ label: 'สถานะ', value: 'กำลังแก้' }], sections: [{ heading: 'สาเหตุ', lines: ['เครื่องร้อน', 'พักก่อน'] }] } });
    await tap('แก้ไข');
    expect([field('สถานะ').value, field('เนื้อหา').value]).toEqual(['กำลังแก้', '# สาเหตุ\nเครื่องร้อน\nพักก่อน']);
    fill('สถานะ', 'เปิดแล้ว');
    await tap('บันทึกการแก้ไข');
    expect(writes().at(-1)!.what).toBe('POST admin/post/n');
  });

  it('reads back what it wrote', () => {
    const s = [{ heading: 'ก', lines: ['1', '2'] }, { heading: 'ข', lines: [] }];
    expect(readSections(writeSections(s))).toEqual(s);
    expect(readSections('ไม่มีหัวข้อ')).toEqual([{ heading: 'รายละเอียด', lines: ['ไม่มีหัวข้อ'] }]);
  });
});
