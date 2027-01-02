import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { CloudService } from '../core/services/cloud.service';
import { CloudNoticeComponent } from './cloud-notice.component';

describe('CloudNoticeComponent', () => {
  it('says what is wrong with the save and offers the one way on', async () => {
    const retry = jasmine.createSpy('retry').and.resolveTo(), navigateByUrl = jasmine.createSpy('navigateByUrl').and.resolveTo(true);
    TestBed.configureTestingModule({ providers: [{ provide: CloudService, useValue: { retry } }, { provide: Router, useValue: { navigateByUrl } }] });
    const f = TestBed.createComponent(CloudNoticeComponent), el = f.nativeElement as HTMLElement;
    const show = (kind: 'unsaved' | 'out' | 'stale') => { f.componentRef.setInput('kind', kind); f.detectChanges(); return el.textContent!; }, button = () => el.querySelector('button')!;
    expect(show('unsaved')).toContain('ยังไม่ถูกบันทึก');
    button().click(); f.detectChanges();
    expect(button().disabled).toBeTrue();
    await f.whenStable(); f.detectChanges();
    expect(button().disabled).toBeFalse();
    expect(retry).toHaveBeenCalledTimes(1);
    expect(show('out')).toContain('ใส่รหัส');
    button().click();
    expect(navigateByUrl).toHaveBeenCalledOnceWith('/');
    expect(show('stale')).toContain('เวอร์ชันใหม่');
  });
});
