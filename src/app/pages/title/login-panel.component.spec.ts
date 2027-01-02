import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { CloudService, CloudStatus } from '../../core/services/cloud.service';
import { grouped, LoginPanelComponent } from './login-panel.component';

describe('LoginPanelComponent', () => {
  let f: ComponentFixture<LoginPanelComponent>, el: HTMLElement, answer: string | null;
  const status = signal<CloudStatus>('out'), codes: string[] = [];
  const cloud = { status, taken: () => null, login: async (c: string) => { codes.push(c); return answer; }, check: jasmine.createSpy('check').and.resolveTo() };
  const draw = (): void => { TestBed.configureTestingModule({ providers: [{ provide: CloudService, useValue: cloud }] }); f = TestBed.createComponent(LoginPanelComponent); el = f.nativeElement; f.detectChanges(); };
  const input = () => el.querySelector<HTMLInputElement>('#invite-code')!, go = () => el.querySelector<HTMLButtonElement>('.go')!;
  const type = (text: string): void => { input().value = text; input().setSelectionRange(text.length, text.length); input().dispatchEvent(new Event('input')); f.detectChanges(); };
  const send = async (): Promise<void> => { el.querySelector('form')!.dispatchEvent(new Event('submit')); await f.whenStable(); f.detectChanges(); };
  beforeEach(() => { status.set('out'); answer = null; codes.length = 0; });
  afterEach(() => history.replaceState(null, '', location.pathname + location.search));

  it('puts the dashes into a code by itself and waits for all of it', () => {
    draw();
    type('ab12cd34ef');
    expect(input().value).toBe('AB12-CD34-EF');
    expect(go().disabled).toBeTrue();
    type('ab12 cd34 ef56 and more');
    expect(input().value).toBe('AB12-CD34-EF56');
    expect(go().disabled).toBeFalse();
    expect(grouped('')).toBe('');
  });

  it('says what was wrong, and takes it back when the code changes', async () => {
    draw();
    type('AB12CD34EF56'); answer = 'bad-code'; await send();
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('รหัสไม่ถูกต้อง');
    type('AB12CD34EF57');
    expect(el.querySelector('[role="alert"]')).toBeNull();
    answer = 'server'; await send();
    expect(el.querySelector('[role="alert"]')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    expect(codes).toEqual(['AB12-CD34-EF56', 'AB12-CD34-EF57']);
  });

  it('an invite link fills the code in, and it leaves the address once it was used', async () => {
    history.replaceState(null, '', '#invite=ab12-cd34-ef56');
    draw();
    expect(input().value).toBe('AB12-CD34-EF56');
    await send();
    expect(codes).toEqual(['AB12-CD34-EF56']);
    expect(location.hash).toBe('');
  });

  it('offers another try without a line, and a reload for an old page', async () => {
    status.set('away');
    draw();
    expect(input()).toBeNull();
    go().click();
    expect(cloud.check).toHaveBeenCalled();
    status.set('stale'); await f.whenStable(); f.detectChanges();
    expect(el.textContent).toContain('เวอร์ชันใหม่');
  });
});
