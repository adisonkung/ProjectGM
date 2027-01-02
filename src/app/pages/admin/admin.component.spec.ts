import { ComponentFixture, TestBed } from '@angular/core/testing';
import type { AdminPlayer } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';
import { AdminComponent } from './admin.component';

describe('AdminComponent', () => {
  let f: ComponentFixture<AdminComponent>, el: HTMLElement;
  let players: AdminPlayer[], asked: { what: string; key: string | null; body: unknown }[], refuse: string | null;
  const KEY = 'รหัสลับของผู้ดูแล';
  const fetch = async (path: string, init: RequestInit): Promise<Response> => {
    asked.push({ what: init.method + ' ' + path, key: new Headers(init.headers).get('authorization'), body: init.body ? JSON.parse(init.body as string) : null });
    const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
    if (refuse) return json({ error: refuse }, 401);
    if (init.method === 'GET') return json(path === 'admin/problems' ? { reports: [], faults: [] } : { players, problems: 3 });
    if (path === 'admin/players') { players.push({ id: 'n', name: 'เมย์', codeEnd: 'EF56', google: false, disabled: false, gm: false, createdAt: 1, seenAt: null, devices: 0, save: null, mutedUntil: null }); return json({ id: 'n', code: 'AB12-CD34-EF56' }); }
    return json(path.endsWith('/code') ? { id: 'n', code: 'ZZ12-CD34-EF99' } : {});
  };
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done, 25)); f.detectChanges(); };
  const submit = async (id: string, value: string): Promise<void> => { el.querySelector<HTMLInputElement>(id)!.value = value; el.querySelector('form')!.dispatchEvent(new Event('submit')); await settle(); };
  const tap = async (name: string): Promise<void> => { [...el.querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); };
  const writes = () => asked.filter(a => a.what.startsWith('POST')).map(a => a.what);
  beforeEach(() => {
    players = []; asked = []; refuse = null;
    TestBed.configureTestingModule({ providers: [{ provide: CLOUD_FETCH, useValue: fetch }] });
    f = TestBed.createComponent(AdminComponent); el = f.nativeElement; f.detectChanges();
  });

  it('shows nothing without the key, and says how to set one', async () => {
    refuse = 'bad-key'; await submit('#key', 'wrong');
    expect(el.querySelector('table')).toBeNull();
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('ไม่ถูกต้อง');
    refuse = 'no-key'; await submit('#key', KEY);
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('ADMIN_KEY');
    expect(asked.at(-1)!.key).toBe('Bearer ' + encodeURIComponent(KEY));
  });

  it('shows who is tied to a Google account, and warns that a new code unties it', async () => {
    players.push({ id: 'g', name: 'กูเกิล', codeEnd: 'GG11', google: true, disabled: false, gm: false, createdAt: 1, seenAt: 2, devices: 1, save: null, mutedUntil: null });
    await submit('#key', KEY);
    expect(el.querySelector('.end')!.textContent).toContain('ผูก Google แล้ว');
    await tap('ออกรหัสใหม่');
    expect(el.textContent).toContain('รหัสและ Google เดิมจะใช้ไม่ได้');
  });

  it('makes an invite, shows its code once, and asks twice before it takes access away', async () => {
    await submit('#key', KEY);
    await submit('#who', '  เมย์ ');
    expect(asked.find(a => a.what.startsWith('POST'))!.body).toEqual({ name: 'เมย์' });
    expect(el.querySelector('output')!.textContent).toBe('AB12-CD34-EF56');
    expect(el.querySelector('tbody')!.textContent).toContain('…EF56');
    const copied = spyOn(navigator.clipboard, 'writeText').and.resolveTo();
    await tap('คัดลอกลิงก์เชิญ');
    expect(copied).toHaveBeenCalledOnceWith(location.origin + '/?openExternalBrowser=1#invite=AB12-CD34-EF56');
    await tap('ออกรหัสใหม่');
    expect(writes()).toEqual(['POST admin/players']);
    await tap('รหัสเดิมจะใช้ไม่ได้');
    expect(writes().at(-1)).toBe('POST admin/players/n/code');
    expect(el.querySelector('output')!.textContent).toBe('ZZ12-CD34-EF99');
    await tap('ปิดใช้งาน'); await tap('กดยืนยัน');
    expect(asked.filter(a => a.what === 'POST admin/players/n').map(a => a.body)).toEqual([{ disabled: true }]);
  });
});
