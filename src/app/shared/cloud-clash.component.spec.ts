import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import type { SaveHead } from '../../../server/src/wire';
import { CloudService } from '../core/services/cloud.service';
import { SaveService } from '../core/services/save.service';
import { newGameState } from '../core/data/starter';
import { CloudClashComponent } from './cloud-clash.component';

describe('CloudClashComponent', () => {
  it('shows both saves, asks twice because the other one is gone, and leaves the page that was drawn for the other', async () => {
    const chosen: string[] = [], navigateByUrl = jasmine.createSpy('navigateByUrl');
    let works = false;
    const state = signal({ ...newGameState(), cleared: 7, gems: 4321 });
    TestBed.configureTestingModule({ providers: [
      { provide: CloudService, useValue: { choose: async (s: string) => { chosen.push(s); return works; } } },
      { provide: SaveService, useValue: { state } }, { provide: Router, useValue: { url: '/heroes', navigateByUrl } },
    ] });
    const f = TestBed.createComponent(CloudClashComponent), el = f.nativeElement as HTMLElement;
    f.componentRef.setInput('server', { rev: 3, tag: 't', at: Date.UTC(2027, 0, 2), device: 'iPhone', island: 'เกาะดารา', cleared: 9, heroes: 14, gems: 10, bytes: 1 } satisfies SaveHead);
    f.detectChanges();
    const [page, server] = [...el.querySelectorAll('section')], tap = async (s: Element) => { s.querySelector('button')!.click(); await f.whenStable(); f.detectChanges(); };
    expect(page.textContent).toContain('ชั้น 7');
    expect(page.textContent).toContain('4,321');
    expect(server.textContent).toContain('เกาะดารา');
    expect(server.textContent).toContain('iPhone');
    const esc = new Event('cancel', { cancelable: true });
    el.querySelector('dialog')!.dispatchEvent(esc);
    expect(esc.defaultPrevented).toBeTrue();
    await tap(page);
    await tap(server);
    expect(server.textContent).toContain('กดยืนยัน');
    expect(page.textContent).not.toContain('กดยืนยัน');
    expect(chosen).toEqual([]);
    await tap(server);
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    expect(navigateByUrl).not.toHaveBeenCalled();
    works = true;
    await tap(server);
    expect(navigateByUrl).toHaveBeenCalledOnceWith('/home');
    await tap(page); await tap(page);
    expect(chosen).toEqual(['server', 'server', 'page']);
    expect(navigateByUrl).toHaveBeenCalledTimes(1);
    f.destroy();
  });
});
