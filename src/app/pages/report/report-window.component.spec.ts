import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import type { ErrorCode, Topic } from '../../../../server/src/wire';
import { ProblemService } from '../../core/services/problem.service';
import { ReportWindowComponent, TOPICS } from './report-window.component';

describe('ReportWindowComponent', () => {
  let f: ComponentFixture<ReportWindowComponent>, result: ErrorCode | null, sent: { topic: Topic; text: string }[];
  const problems = { open: signal(true), draft: signal<{ topic: Topic; text: string }>({ topic: 'bug', text: '' }), report: () => { sent.push(problems.draft()); if (!result) problems.draft.set({ topic: 'bug', text: '' }); return Promise.resolve(result); } };
  const el = () => document.querySelector<HTMLElement>('app-report-window, [id^="root"]')!, send = () => document.querySelector<HTMLButtonElement>('.win button[type=submit]')!;
  const write = (text: string): void => { const t = document.querySelector<HTMLTextAreaElement>('#report-text')!; t.value = text; t.dispatchEvent(new Event('input')); f.detectChanges(); };

  beforeEach(() => {
    result = null; sent = []; problems.open.set(true); problems.draft.set({ topic: 'bug', text: '' });
    TestBed.configureTestingModule({ imports: [ReportWindowComponent], providers: [{ provide: ProblemService, useValue: problems }] });
    f = TestBed.createComponent(ReportWindowComponent); f.detectChanges();
  });

  it('asks what fits the topic, sends it and thanks', async () => {
    expect(send().disabled).toBeTrue();
    const topics = [...document.querySelectorAll<HTMLButtonElement>('.topics button')];
    expect(topics.map(t => t.textContent)).toEqual(TOPICS.map(t => t.label));
    topics[1].click(); f.detectChanges();
    expect(topics[1].getAttribute('aria-checked')).toBe('true');
    expect(document.querySelector('.win label')!.textContent).toBe(TOPICS[1].ask);
    write('ค้างตอนเข้าเกาะ');
    send().click(); await f.whenStable(); f.detectChanges();
    expect(sent).toEqual([{ topic: 'stuck', text: 'ค้างตอนเข้าเกาะ' }]);
    expect(document.querySelector('.thanks')!.textContent).toContain('ส่งถึงทีมงานแล้ว');
  });

  it('says why it did not work and keeps the words, also when the window closes', async () => {
    result = 'server';
    write('ภาพหาย');
    send().click(); await f.whenStable(); f.detectChanges();
    expect(document.querySelector('.bad')!.textContent).toContain('ข้อความยังอยู่');
    expect(document.querySelector<HTMLTextAreaElement>('#report-text')!.value).toBe('ภาพหาย');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    expect(problems.open()).toBeFalse();
    expect(problems.draft().text).toBe('ภาพหาย');
    expect(el()).toBeTruthy();
  });
});
