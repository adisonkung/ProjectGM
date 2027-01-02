import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { CloudService, CloudStatus } from '../../core/services/cloud.service';
import { GO_TO, GoogleService } from '../../core/services/google.service';
import { grouped, LoginPanelComponent } from './login-panel.component';

describe('LoginPanelComponent', () => {
  let f: ComponentFixture<LoginPanelComponent>, el: HTMLElement, answer: string | null;
  const status = signal<CloudStatus>('out'), codes: string[] = [];
  const google = signal<string | null>(null), trouble = signal<'out' | null>(null), toGoogle = jasmine.createSpy('toGoogle');
  const cloud = { status, google, trouble, toGoogle, taken: () => null, login: async (c?: string) => { codes.push(c ?? '-'); return answer; }, check: jasmine.createSpy('check').and.resolveTo() };
  const draw = (): void => { TestBed.resetTestingModule(); TestBed.configureTestingModule({ providers: [{ provide: CloudService, useValue: cloud }, { provide: GO_TO, useValue: () => {} }] }); f = TestBed.createComponent(LoginPanelComponent); el = f.nativeElement; f.detectChanges(); };
  const input = () => el.querySelector<HTMLInputElement>('#invite-code')!, go = () => el.querySelector<HTMLButtonElement>('.go')!;
  const type = (text: string): void => { input().value = text; input().setSelectionRange(text.length, text.length); input().dispatchEvent(new Event('input')); f.detectChanges(); };
  const send = async (): Promise<void> => { el.querySelector('form')!.dispatchEvent(new Event('submit')); await f.whenStable(); f.detectChanges(); };
  const button = (name: string) => [...el.querySelectorAll('button')].find(b => b.textContent!.includes(name))!, settle = async (): Promise<void> => { await f.whenStable(); f.detectChanges(); };
  const clean = (): void => { history.replaceState(null, '', location.pathname + location.search); ['eldervane-google', 'eldervane-invite'].forEach(k => sessionStorage.removeItem(k)); };
  beforeEach(() => { clean(); status.set('out'); google.set(null); trouble.set(null); toGoogle.calls.reset(); toGoogle.and.resolveTo(null); answer = null; codes.length = 0; });
  afterEach(clean);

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

  describe('with Google', () => {
    beforeEach(() => google.set('1-a.apps.googleusercontent.com'));

    it('shows the one button, and takes the code of an invite link along', async () => {
      history.replaceState(null, '', '#invite=ab12-cd34-ef56');
      draw();
      expect(input()).toBeNull();
      expect(el.textContent).toContain('รหัสเชิญของคุณพร้อมแล้ว');
      button('Google').click(); await settle();
      expect(toGoogle).toHaveBeenCalledOnceWith('AB12-CD34-EF56');
      expect(el.querySelector<HTMLButtonElement>('.google')!.disabled).withContext('the page is closing').toBeTrue();
      window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })); f.detectChanges();
      expect(el.querySelector<HTMLButtonElement>('.google')!.disabled).withContext('came back with the button of the browser').toBeFalse();
    });

    it('says so when the way to Google does not open', async () => {
      toGoogle.and.resolveTo('server');
      draw();
      button('Google').click(); await settle();
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    });

    it('back with a known account: straight in, no code, nothing to tap', async () => {
      history.replaceState(null, '', '#state=eldervane&id_token=x.y.z');
      draw();
      expect(location.hash).withContext('the note is not left in the address').toBe('');
      expect(el.textContent).toContain('กำลังเข้าด้วยบัญชี Google');
      await settle();
      expect(codes).toEqual(['-']);
    });

    it('back with a new account: the code, once', async () => {
      history.replaceState(null, '', '#state=eldervane&id_token=x.y.z');
      answer = 'need-code';
      draw(); await settle();
      expect(el.textContent).toContain('ครั้งเดียว');
      expect(el.querySelector('[role="alert"]')).toBeNull();
      answer = 'code-used'; type('AB12CD34EF56'); await send();
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('ผูกกับบัญชี Google อื่น');
      answer = null; type('AB12CD34EF57'); await send();
      expect(codes).toEqual(['-', 'AB12-CD34-EF56', 'AB12-CD34-EF57']);
      button('บัญชี Google อื่น').click(); f.detectChanges();
      expect(el.querySelector('.google')).toBeTruthy();
      expect(sessionStorage.getItem('eldervane-google')).toBeNull();
    });

    it('a code that waited meanwhile goes along, and is shown when it was wrong', async () => {
      sessionStorage.setItem('eldervane-invite', 'AB12-CD34-EF56'); sessionStorage.setItem('eldervane-google', 'x.y.z');
      answer = 'bad-code';
      draw(); await settle();
      expect(codes).toEqual(['AB12-CD34-EF56']);
      expect(input().value).toBe('AB12-CD34-EF56');
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('รหัสไม่ถูกต้อง');
    });

    it('a note that is too old, no line, a closed account, or a changed mind', async () => {
      sessionStorage.setItem('eldervane-google', 'x.y.z'); answer = 'server';
      draw(); await settle();
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
      answer = 'disabled'; button('ลองใหม่').click(); await settle();
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('ถูกปิดใช้งาน');
      TestBed.inject(GoogleService).drop(); await settle();   // the cloud service does this on 'bad-google'
      expect(el.querySelector('.google')).toBeTruthy();
      history.replaceState(null, '', '#error=access_denied&state=eldervane');
      draw();
      expect(el.querySelector('[role="alert"]')!.textContent).toContain('ยังไม่ได้เข้าด้วย Google');
    });

    it('the code alone is still there, and the only way in the middle of a game', () => {
      draw();
      const typing = () => el.querySelector('.shade')!.classList.contains('typing');
      expect(typing()).toBeFalse();
      button('รหัสเชิญอย่างเดียว').click(); f.detectChanges();
      expect(input()).toBeTruthy();
      expect(typing()).withContext('up, out of the way of the keyboard of a phone').toBeTrue();
      button('Google').click(); f.detectChanges();
      expect(input()).toBeNull();
      trouble.set('out'); f.detectChanges();
      expect(input()).toBeTruthy();
      expect(el.textContent).not.toContain('Google');
    });

    it('in the browser of a chat app: out of it first', () => {
      const agent = spyOnProperty(navigator, 'userAgent').and.returnValue('Mozilla/5.0 (iPhone) Safari Line/15.1.0');
      history.replaceState(null, '', '#invite=ab12-cd34-ef56');
      draw();
      expect(el.querySelector('a.go')!.getAttribute('href')).toBe(location.origin + '/?openExternalBrowser=1#invite=AB12-CD34-EF56');
      expect(el.querySelector('.google')).toBeNull();
      agent.and.returnValue('Mozilla/5.0 (iPhone) [FBAN/FBIOS;FBAV/490]');
      draw();
      expect(button('คัดลอกลิงก์เกม')).toBeTruthy();
      button('รหัสเชิญอย่างเดียว').click(); f.detectChanges();
      expect(input()).toBeTruthy();
    });
  });
});
