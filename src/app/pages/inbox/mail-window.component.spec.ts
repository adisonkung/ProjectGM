import { fakeAsync, TestBed, tick } from '@angular/core/testing';
import { SAMPLE_POST } from '../../../testing/sample-post';
import { allLetters } from '../../core/data/post';
import { InboxService } from '../../core/services/inbox.service';
import { SaveService } from '../../core/services/save.service';
import { MailWindowComponent, VANISH_MS } from './mail-window.component';

const NOW = Date.parse('2026-11-30T14:00:00+07:00');
/** some from the server, some that come with the game, as far as they are out on that day */
const MAILS = allLetters(SAMPLE_POST).filter(m => Date.parse(m.sentAt) <= NOW).sort((a, b) => Date.parse(b.sentAt) - Date.parse(a.sentAt));

describe('MailWindowComponent', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [MailWindowComponent] }).compileComponents();
    TestBed.inject(SaveService).clock = () => NOW;
    TestBed.inject(SaveService).post.set(SAMPLE_POST);
  });

  function make() {
    const f = TestBed.createComponent(MailWindowComponent);
    f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    const btn = (text: string) => [...el.querySelectorAll<HTMLButtonElement>('.win-foot button')].find(b => b.textContent!.includes(text))!;
    return { f, c: f.componentInstance, el, btn, save: TestBed.inject(SaveService), inbox: TestBed.inject(InboxService) };
  }

  it('lists all letters newest first and opens the newest (counts as read)', () => {
    const { el, inbox } = make();
    const rows = el.querySelectorAll('.row');
    expect(rows.length).toBe(MAILS.length);
    expect(rows[0].classList).toContain('on');
    expect(el.querySelector('.paper h3')!.textContent).toContain(MAILS[0].title);
    expect(inbox.unread()).toBe(MAILS.length - 1);
  });

  it('opening every letter clears the unread badge', () => {
    const { f, el, inbox } = make();
    el.querySelectorAll<HTMLButtonElement>('.row').forEach(r => { r.click(); f.detectChanges(); });
    expect(inbox.unread()).toBe(0);
    expect(el.querySelectorAll('.row.unread').length).toBe(0);
  });

  it('รับของ grants the attachment once, plays the burst and stamps the letter', () => {
    const { f, el, save } = make();
    const gems = save.state().gems;
    (el.querySelector('.claim') as HTMLButtonElement).click();
    f.detectChanges();
    expect(save.state().gems).toBe(gems + 150);
    expect(el.querySelector('.attach .burst')).not.toBeNull();
    expect(el.querySelector('.stamp.slam')).not.toBeNull();
    expect(el.querySelector('.claim')).toBeNull();
  });

  it('รับของทั้งหมด claims every letter and shows the summary popup', () => {
    const { f, el, btn, inbox, save } = make();
    const gems = save.state().gems;
    const total = MAILS.flatMap(m => m.rewards).filter(r => r.id === 'gems').reduce((a, r) => a + r.count, 0);
    btn('รับของทั้งหมด').click();
    f.detectChanges();
    expect(save.state().gems).toBe(gems + total);
    expect(inbox.claimable()).toBe(0);
    expect(el.querySelector('.gain h3')!.textContent).toContain('ได้รับของรางวัล');
    expect(btn('รับของทั้งหมด').disabled).toBeTrue();
  });

  it('ลบที่อ่านแล้ว removes only read letters with nothing left to claim', fakeAsync(() => {
    const { f, btn, inbox, c } = make();
    expect(btn('ลบที่อ่านแล้ว').disabled).toBeTrue(); // the open letter still holds rewards
    const plain = inbox.mails().find(m => !m.rewards.length)!;
    c.pick(plain);
    f.detectChanges();
    btn('ลบที่อ่านแล้ว').click();
    f.detectChanges();
    expect(c.vanishing()).toEqual([plain.id]);
    tick(VANISH_MS);
    f.detectChanges();
    expect(inbox.mails().some(m => m.id === plain.id)).toBeFalse();
    expect(inbox.mails().length).toBe(MAILS.length - 1);
    expect(c.message()).toContain('1 ฉบับ');
  }));

  it('ลบทั้งหมด asks first and keeps letters that still hold rewards', fakeAsync(() => {
    const { f, el, btn, inbox } = make();
    btn('ลบทั้งหมด').click();
    f.detectChanges();
    expect(el.querySelector('.confirm')!.textContent).toContain('จะถูกเก็บไว้');
    btn('ยืนยันลบ').click();
    tick(VANISH_MS);
    f.detectChanges();
    expect(inbox.mails().every(m => m.claimable)).toBeTrue();
    inbox.claimAll();
    f.detectChanges();
    btn('ลบทั้งหมด').click();
    f.detectChanges();
    btn('ยืนยันลบ').click();
    tick(VANISH_MS);
    f.detectChanges();
    expect(inbox.mails().length).toBe(0);
    expect(el.querySelector('.empty-box h3')!.textContent).toContain('ว่างเปล่า');
  }));

  it('Esc steps back: popup, then confirm, then the window', () => {
    const { f, c, btn } = make();
    let closed = 0;
    c.closed.subscribe(() => closed++);
    btn('รับของทั้งหมด').click();
    f.detectChanges();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    expect(c.gain()).toBeNull();
    expect(closed).toBe(0);
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    expect(closed).toBe(1);
  });
});
