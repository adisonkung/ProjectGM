import { ANNOUNCEMENTS } from '../data/announcements';
import { ITEMS } from '../data/economy';
import { MAILS } from '../data/mail';
import { newGameState } from '../data/starter';
import { SAMPLE_POST } from '../../../testing/sample-post';
import { Announcement, MailDef } from '../models/mail';
import {
  claimAllMail, claimMail, deleteAllMail, deleteReadMail, mailbox, newsList, readMail, readNews, sumRewards, unreadMail, unreadNews,
} from './mail';

const NOW = Date.parse('2026-11-30T14:00:00+07:00');
const DAY = 86_400_000;

const defs: MailDef[] = [
  { id: 'a', kind: 'event', from: 'x', title: 'A', body: [], sentAt: '2026-11-30T10:00:00+07:00', expiresAt: '2026-12-02T10:00:00+07:00', rewards: [{ id: 'gems', count: 100 }, { id: 'exp_potion_s', count: 3 }] },
  { id: 'b', kind: 'system', from: 'x', title: 'B', body: [], sentAt: '2026-11-29T10:00:00+07:00', rewards: [] },
  { id: 'c', kind: 'compensation', from: 'x', title: 'C', body: [], sentAt: '2026-11-28T10:00:00+07:00', rewards: [{ id: 'gold', count: 500 }, { id: 'gems', count: 50 }] },
  { id: 'old', kind: 'event', from: 'x', title: 'expired', body: [], sentAt: '2026-11-01T10:00:00+07:00', expiresAt: '2026-11-20T10:00:00+07:00', rewards: [{ id: 'gems', count: 999 }] },
  { id: 'future', kind: 'event', from: 'x', title: 'not yet', body: [], sentAt: '2026-12-25T10:00:00+07:00', rewards: [] },
];
const game = () => ({ ...newGameState(), gems: 0, gold: 0 });

describe('mail rules', () => {
  it('the letters of the game use real reward ids and unique ids, and never end: everybody starts some day', () => {
    for (const m of [...MAILS, ...SAMPLE_POST.letters]) for (const r of m.rewards) expect(r.id === 'gems' || r.id === 'gold' || !!ITEMS[r.id]).withContext(m.id + ' ' + r.id).toBeTrue();
    expect(new Set(MAILS.map(m => m.id)).size).toBe(MAILS.length);
    expect(MAILS.every(m => !m.expiresAt)).toBeTrue();
  });

  it('shows sent, unexpired letters newest first with days left', () => {
    const list = mailbox(game(), defs, NOW);
    expect(list.map(m => m.id)).toEqual(['a', 'b', 'c']);
    expect(list[0].daysLeft).toBe(2);
    expect(list[1].daysLeft).toBeNull();
    expect(list.map(m => m.claimable)).toEqual([true, false, true]);
  });

  it('the badge counts unread letters and is gone once everything is read', () => {
    let s = game();
    expect(unreadMail(s, defs, NOW)).toBe(3);
    s = readMail(s, 'a');
    s = readMail(s, 'a');
    expect(s.mail!.read).toEqual(['a']);
    expect(unreadMail(s, defs, NOW)).toBe(2);
    s = readMail(readMail(s, 'b'), 'c');
    expect(unreadMail(s, defs, NOW)).toBe(0);
  });

  it('claims one letter: wallet + items, marked read and claimed, never twice', () => {
    const r = claimMail(game(), 'a', defs, NOW)!;
    expect(r.state.gems).toBe(100);
    expect(r.state.inventory['exp_potion_s']).toBe((game().inventory['exp_potion_s'] ?? 0) + 3);
    expect(r.state.mail!.claimed).toEqual(['a']);
    expect(r.state.mail!.read).toEqual(['a']);
    expect(claimMail(r.state, 'a', defs, NOW)).toBeNull();
    expect(claimMail(game(), 'b', defs, NOW)).toBeNull();
    expect(claimMail(game(), 'old', defs, NOW)).toBeNull();
  });

  it('claim all adds every visible reward once and sums the summary', () => {
    const r = claimAllMail(game(), defs, NOW)!;
    expect(r.count).toBe(2);
    expect(r.state.gems).toBe(150);
    expect(r.state.gold).toBe(500);
    expect(r.rewards).toEqual(jasmine.arrayWithExactContents([{ id: 'gems', count: 150 }, { id: 'exp_potion_s', count: 3 }, { id: 'gold', count: 500 }]));
    expect(claimAllMail(r.state, defs, NOW)).toBeNull();
    expect(unreadMail(r.state, defs, NOW)).toBe(1);
  });

  it('delete read removes read letters with nothing left to claim', () => {
    let s = readMail(readMail(game(), 'a'), 'b');
    const r = deleteReadMail(s, defs, NOW);
    expect(r.count).toBe(1);
    expect(mailbox(r.state, defs, NOW).map(m => m.id)).toEqual(['a', 'c']);
    s = claimMail(r.state, 'a', defs, NOW)!.state;
    expect(deleteReadMail(s, defs, NOW).count).toBe(1);
  });

  it('delete all keeps letters that still hold rewards', () => {
    const r = deleteAllMail(game(), defs, NOW);
    expect(r.count).toBe(1);
    expect(r.kept).toBe(2);
    const claimed = claimAllMail(r.state, defs, NOW)!.state;
    const all = deleteAllMail(claimed, defs, NOW);
    expect(all.count).toBe(2);
    expect(mailbox(all.state, defs, NOW)).toEqual([]);
    expect(deleteAllMail(all.state, defs, NOW).count).toBe(0);
  });

  it('an expiring letter disappears after its time', () => {
    expect(mailbox(game(), defs, NOW + 3 * DAY).map(m => m.id)).toEqual(['b', 'c']);
  });

  it('sums rewards by id', () => {
    expect(sumRewards([{ id: 'gems', count: 1 }, { id: 'gold', count: 2 }, { id: 'gems', count: 3 }])).toEqual([{ id: 'gems', count: 4 }, { id: 'gold', count: 2 }]);
  });
});

describe('announcement rules', () => {
  const news: Announcement[] = [
    { id: 'p', kind: 'patch', title: 'patch', date: '2026-11-30T09:00:00+07:00', summary: '', sections: [] },
    { id: 'e', kind: 'emergency', title: 'emergency', date: '2026-11-29T09:00:00+07:00', pinned: true, summary: '', sections: [] },
    { id: 'f', kind: 'fix', title: 'fix', date: '2026-11-30T11:00:00+07:00', summary: '', sections: [] },
    { id: 'later', kind: 'patch', title: 'later', date: '2026-12-30T09:00:00+07:00', summary: '', sections: [] },
  ];

  it('pinned first, then newest; unpublished hidden', () => {
    expect(newsList({}, news, NOW).map(a => a.id)).toEqual(['e', 'f', 'p']);
  });

  it('unread count drops as notices are opened', () => {
    let s = {};
    expect(unreadNews(s, news, NOW)).toBe(3);
    s = readNews(readNews(s, 'e'), 'e');
    expect(unreadNews(s, news, NOW)).toBe(2);
  });

  it('the notices of the game have unique ids and something to read', () => {
    expect(new Set(ANNOUNCEMENTS.map(a => a.id)).size).toBe(ANNOUNCEMENTS.length);
    for (const a of ANNOUNCEMENTS) expect(a.sections.every(s => s.lines.length > 0) && !!a.summary && !a.mailId).withContext(a.id).toBeTrue();
  });
});
