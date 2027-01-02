import { TestBed } from '@angular/core/testing';
import { SAMPLE_POST } from '../../../testing/sample-post';
import { allNotices } from '../../core/data/post';
import { InboxService } from '../../core/services/inbox.service';
import { SaveService } from '../../core/services/save.service';
import { NewsWindowComponent } from './news-window.component';

const NOW = Date.parse('2027-01-03T14:00:00+07:00');
const ANNOUNCEMENTS = allNotices(SAMPLE_POST);

describe('NewsWindowComponent', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [NewsWindowComponent] }).compileComponents();
    TestBed.inject(SaveService).clock = () => NOW;
    TestBed.inject(SaveService).post.set(SAMPLE_POST);
  });

  function make() {
    const f = TestBed.createComponent(NewsWindowComponent);
    f.detectChanges();
    return { f, c: f.componentInstance, el: f.nativeElement as HTMLElement, inbox: TestBed.inject(InboxService) };
  }

  it('titles on the left, the pinned emergency open on the right', () => {
    const { el, inbox } = make();
    const items = el.querySelectorAll('.item');
    expect(items.length).toBe(ANNOUNCEMENTS.length);
    expect(items[0].getAttribute('data-kind')).toBe('emergency');
    expect(el.querySelector('.banner')!.getAttribute('data-kind')).toBe('emergency');
    expect(el.querySelectorAll('.banner-fx .tape').length).toBe(2);
    expect(el.querySelectorAll('.facts div').length).toBe(3);
    expect(inbox.unreadNews()).toBe(ANNOUNCEMENTS.length - 1);
  });

  it('each kind has its own banner effect', () => {
    const { f, el } = make();
    (el.querySelector('.item[data-kind="patch"]') as HTMLButtonElement).click();
    f.detectChanges();
    expect(el.querySelector('.banner-fx .ver')!.textContent).toContain('v1.');
    expect(el.querySelectorAll('.banner-fx .rise').length).toBeGreaterThan(0);
    (el.querySelector('.item[data-kind="fix"]') as HTMLButtonElement).click();
    f.detectChanges();
    expect(el.querySelector('.banner-fx .scan')).not.toBeNull();
  });

  it('filters by kind', () => {
    const { f, c, el } = make();
    c.setFilter('fix');
    f.detectChanges();
    const kinds = [...el.querySelectorAll('.item')].map(i => i.getAttribute('data-kind'));
    expect(kinds.length).toBe(ANNOUNCEMENTS.filter(a => a.kind === 'fix').length);
    expect(kinds.every(k => k === 'fix')).toBeTrue();
  });

  it('opening a notice clears its NEW mark; all opened → no badge', () => {
    const { f, el, inbox } = make();
    el.querySelectorAll<HTMLButtonElement>('.item').forEach(i => { i.click(); f.detectChanges(); });
    expect(inbox.unreadNews()).toBe(0);
    expect(el.querySelector('.item .new')).toBeNull();
  });

  it('a compensation notice links to the mailbox', () => {
    const { f, c, el } = make();
    let opened = 0;
    c.openMail.subscribe(() => opened++);
    (el.querySelector('.to-mail') as HTMLButtonElement).click();
    f.detectChanges();
    expect(opened).toBe(1);
  });
});
