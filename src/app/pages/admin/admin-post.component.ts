import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import type { AdminLetter, AdminPlayer, AdminPost, NewLetter, NewNotice } from '../../../../server/src/wire';
import { ITEMS } from '../../core/data/economy';
import { Announcement, MailKind, MailReward, NewsKind } from '../../core/models/mail';
import { when } from '../../shared/when';
import { MAIL_KIND, NEWS_KIND, rewardCount, rewardName } from '../inbox/inbox-meta';
import { AdminDesk } from './admin-desk';

/** "# หัวข้อ" opens a section, every other line is a point of it */
export function readSections(text: string): NewNotice['sections'] {
  const out: NewNotice['sections'] = [];
  for (const line of text.split('\n').map(l => l.trim()).filter(Boolean)) {
    const head = /^#+\s*(.+)$/.exec(line)?.[1];
    if (head) out.push({ heading: head, lines: [] });
    else { if (!out.length) out.push({ heading: 'รายละเอียด', lines: [] }); out.at(-1)!.lines.push(line.replace(/^[-•]\s*/, '')); }
  }
  return out;
}
export const writeSections = (s: Announcement['sections']): string => s.map(x => ['# ' + x.heading, ...x.lines].join('\n')).join('\n\n');

const FACTS = ['ช่วงเวลา', 'สถานะ', 'ผลกระทบ'];
const NEW_LETTER = { player: '', days: 14, type: 'event' as MailKind, from: 'ทีมงาน Eldervane', title: '', body: '', rewards: [] as MailReward[] };
const NEW_NOTICE = { id: '', type: 'patch' as NewsKind, title: '', version: '', pinned: false, summary: '', text: '', facts: FACTS.map(() => '') };

/** Letters and notices: what is written here is in every game it is meant for within a quarter of a minute. */
@Component({
  selector: 'app-admin-post',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './admin-post.component.html',
  styleUrls: ['./admin-page.scss', './admin-post.component.scss'],
})
export class AdminPostComponent {
  readonly desk = inject(AdminDesk);
  readonly part = input.required<'letter' | 'notice'>();
  readonly players = input.required<AdminPlayer[]>();

  readonly when = (iso: string): string => when(Date.parse(iso));
  readonly mailKinds = (Object.keys(MAIL_KIND) as MailKind[]).map(id => ({ id, label: MAIL_KIND[id].label }));
  readonly newsKinds = (Object.keys(NEWS_KIND) as NewsKind[]).map(id => ({ id, label: NEWS_KIND[id].label }));
  readonly kindOf = (a: Announcement): string => NEWS_KIND[a.kind].label;
  readonly things = ['gems', 'gold', ...Object.keys(ITEMS)].map(id => ({ id, label: rewardName(id) }));
  readonly facts = FACTS;
  readonly gift = (l: AdminLetter): string => l.rewards.map(r => `${rewardName(r.id)} ${rewardCount(r.count)}`).join(', ') || 'ไม่มีของแนบ';

  readonly sent = signal<AdminPost | null>(null);
  readonly done = signal('');
  readonly letter = signal({ ...NEW_LETTER });
  readonly notice = signal({ ...NEW_NOTICE });
  readonly to = computed(() => this.players().find(p => p.id === this.letter().player)?.name ?? 'ทุกคน');

  constructor() {
    const to = this.desk.writeTo();
    if (to) { this.letter.set({ ...NEW_LETTER, player: to, type: 'letter', title: 'ตอบเรื่องที่แจ้งมา' }); this.desk.writeTo.set(''); }
    effect(() => { this.part(); untracked(() => { this.done.set(''); if (!this.sent()) void this.load(); }); });
  }
  private async load(): Promise<void> { this.took(await this.desk.ask<AdminPost>('GET', 'post'), ''); }
  private took(r: AdminPost | null, done: string): boolean { if (r) { this.sent.set(r); this.done.set(done); } return !!r; }

  write(part: Partial<typeof NEW_LETTER>): void { this.letter.update(l => ({ ...l, ...part })); }
  put(part: Partial<typeof NEW_NOTICE>): void { this.notice.update(n => ({ ...n, ...part })); }
  fact(i: number, text: string): void { this.put({ facts: this.notice().facts.map((f, k) => (k === i ? text : f)) }); }
  /** the first thing that is not in the letter yet */
  addGift(): void { const has = this.letter().rewards, next = this.things.find(t => !has.some(r => r.id === t.id)); if (next) this.write({ rewards: [...has, { id: next.id, count: 1 }] }); }
  changeGift(i: number, part: Partial<MailReward>): void { this.write({ rewards: this.letter().rewards.map((r, k) => (k === i ? { ...r, ...part } : r)) }); }
  dropGift(i: number): void { this.write({ rewards: this.letter().rewards.filter((_, k) => k !== i) }); }

  async send(): Promise<void> {
    const l = this.letter(), body = l.body.split('\n').map(p => p.trim()).filter(Boolean);
    if (!l.title.trim() || !l.from.trim() || !body.length) { this.desk.problem.set('ใส่ชื่อผู้ส่ง หัวข้อ และข้อความก่อน'); return; }
    if (new Set(l.rewards.map(r => r.id)).size < l.rewards.length || l.rewards.some(r => !(Number.isSafeInteger(r.count) && r.count > 0))) { this.desk.problem.set('ของแนบต้องไม่ซ้ำกัน และมีจำนวนตั้งแต่ 1'); return; }
    if (!this.desk.confirmed('send')) return;
    const to = this.to(), ok = this.took(await this.desk.ask<AdminPost>('POST', 'post', { kind: 'letter', player: l.player || null, days: l.days || null, type: l.type, from: l.from, title: l.title, body, rewards: l.rewards } satisfies NewLetter), `ส่งถึง ${to} แล้ว`);
    if (ok) this.letter.set({ ...NEW_LETTER, from: l.from });
  }

  async publish(): Promise<void> {
    const n = this.notice();
    if (!n.title.trim() || !n.summary.trim()) { this.desk.problem.set('ใส่หัวข้อและสรุปก่อน'); return; }
    if (!n.id && !this.desk.confirmed('send')) return;
    const facts = n.type === 'emergency' ? FACTS.map((label, i) => ({ label, value: n.facts[i].trim() })).filter(f => f.value) : [];
    const ok = this.took(await this.desk.ask<AdminPost>('POST', 'post' + (n.id ? '/' + n.id : ''), { kind: 'notice', type: n.type, title: n.title, summary: n.summary, version: n.type === 'patch' ? n.version : '', pinned: n.pinned, facts, sections: readSections(n.text) } satisfies NewNotice), n.id ? 'แก้ประกาศแล้ว' : 'เผยแพร่ประกาศแล้ว');
    if (ok) this.notice.set({ ...NEW_NOTICE });
  }
  edit(a: Announcement): void {
    this.done.set('');
    this.notice.set({ id: a.id, type: a.kind, title: a.title, version: a.version ?? '', pinned: !!a.pinned, summary: a.summary, text: writeSections(a.sections), facts: FACTS.map(l => a.facts?.find(f => f.label === l)?.value ?? '') });
  }
  fresh(): void { this.notice.set({ ...NEW_NOTICE }); }

  async takeBack(id: string): Promise<void> {
    if (!this.desk.confirmed(id)) return;
    if (this.took(await this.desk.ask<AdminPost>('DELETE', 'post/' + id), 'ลบแล้ว') && this.notice().id === id) this.fresh();
  }
}
