import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { CloudService } from '../core/services/cloud.service';
import { CloudTakenComponent } from './cloud-taken.component';

describe('CloudTakenComponent', () => {
  for (const unsaved of [true, false]) {
    it('leaves the game at once and says why' + (unsaved ? ', and what is lost' : ''), async () => {
      const steps: string[] = [], thrown = signal<unknown>({ device: 'iPhone', at: new Date().setHours(14, 5, 0, 0), unsaved });
      TestBed.configureTestingModule({ providers: [
        { provide: CloudService, useValue: { thrown, leave: () => steps.push('leave') } },
        { provide: Router, useValue: { navigateByUrl: async (u: string) => { steps.push(u); return true; } } },
      ] });
      const f = TestBed.createComponent(CloudTakenComponent), el = f.nativeElement as HTMLElement;
      f.detectChanges();
      await f.whenStable();
      expect(steps).withContext('the state goes after the page that shows it').toEqual(['/', 'leave']);
      expect(el.querySelector('dialog')!.open).toBeTrue();
      expect(el.textContent).toContain('ล็อกอินซ้อน');
      expect(el.textContent).toContain('(iPhone) เมื่อ 14:05');
      expect(el.textContent!.includes('จะไม่ถูกเก็บ')).toBe(unsaved);
      el.querySelector('button')!.click();
      expect(thrown()).toBeNull();
      f.destroy();
    });
  }
});
