import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { CloudService, CloudStatus, CloudSync } from '../core/services/cloud.service';
import { SaveService } from '../core/services/save.service';
import { summon } from '../core/actions/summon';
import { CloudWaitComponent } from './cloud-wait.component';

describe('CloudWaitComponent', () => {
  it('lies over everything while the player waits, and offers a way out when it takes long', () => {
    const status = signal<CloudStatus>('in'), sync = signal<CloudSync>('saved');
    TestBed.configureTestingModule({ imports: [CloudWaitComponent], providers: [{ provide: CloudService, useValue: { status, sync } }] });
    const save = TestBed.inject(SaveService), f = TestBed.createComponent(CloudWaitComponent), el = f.nativeElement as HTMLElement;
    const box = el.querySelector('dialog')!, out = () => el.querySelector('button');
    save.online = true;
    jasmine.clock().install();
    try {
      f.detectChanges();
      expect(box.open).toBeFalse();
      void save.ask(summon, { n: 1 }, { quiet: true }); f.detectChanges();
      expect(box.open).withContext('a fight that is counted stops nobody').toBeFalse();
      void save.ask(summon, { n: 1 }); f.detectChanges();
      expect([box.matches(':modal'), out()]).toEqual([true, null]);
      const esc = new Event('cancel', { cancelable: true }); box.dispatchEvent(esc);
      expect(esc.defaultPrevented).toBeTrue();
      jasmine.clock().tick(6000); f.detectChanges();
      expect(box.textContent).toContain('ช้ากว่าปกติ');
      sync.set('waiting'); f.detectChanges();
      expect(box.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
      out()!.click(); f.detectChanges();
      expect([box.open, save.waiting()]).toEqual([false, false]);

      sync.set('saved');
      void save.ask(summon, { n: 1 }); f.detectChanges();
      expect([box.open, out()]).withContext('the next time it starts again').toEqual([true, null]);
      status.set('out'); f.detectChanges(); f.detectChanges();
      expect(box.open).withContext('a sign-in is needed first').toBeFalse();
    } finally { jasmine.clock().uninstall(); f.destroy(); }
  });
});
