/**
 * Mailbox + announcements rules (pure, time injected). User 2026-11-30: claim one / claim all / delete all /
 * delete read only; the badge counts unread letters and disappears once everything is read.
 *
 * "Delete all" never throws away rewards: letters with something still to claim stay. "Delete read" removes read
 * letters that have nothing left to claim.
 */
import { Announcement, MailBoxState, MailDef, MailReward, NewsState } from '../models/mail';
import { GameState } from '../models/game-state';
import { grantItems } from './rewards';

export const MAIL_CAPACITY = 100;
const DAY = 86_400_000;

type MailGame = Pick<GameState, 'mail'>;
const box = (s: MailGame): MailBoxState => s.mail ?? { read: [], claimed: [], deleted: [] };

export interface MailView extends MailDef {
  read: boolean;
  claimed: boolean;
  /** has rewards that were not claimed yet */
  claimable: boolean;
  sent: number;
  /** whole days until it expires (rounded up), null = never */
  daysLeft: number | null;
}

/** visible letters, newest first: sent, not expired, not deleted */
export function mailbox(s: MailGame, defs: MailDef[], now: number): MailView[] {
  const b = box(s);
  return defs
    .map(d => {
      const sent = Date.parse(d.sentAt);
      const exp = d.expiresAt ? Date.parse(d.expiresAt) : null;
      const claimed = b.claimed.includes(d.id);
      return { ...d, sent, exp, read: b.read.includes(d.id), claimed, claimable: d.rewards.length > 0 && !claimed };
    })
    .filter(m => m.sent <= now && (m.exp === null || m.exp > now) && !b.deleted.includes(m.id))
    .sort((a, b2) => b2.sent - a.sent)
    .map(({ exp, ...m }) => ({ ...m, daysLeft: exp === null ? null : Math.max(1, Math.ceil((exp - now) / DAY)) }));
}

export const unreadMail = (s: MailGame, defs: MailDef[], now: number) => mailbox(s, defs, now).filter(m => !m.read).length;

const withBox = <S extends MailGame>(s: S, b: MailBoxState): S => ({ ...s, mail: b });
const add = (list: string[], ids: string[]) => [...list, ...ids.filter(id => !list.includes(id))];

export function readMail<S extends MailGame>(s: S, id: string): S {
  const b = box(s);
  return b.read.includes(id) ? s : withBox(s, { ...b, read: [...b.read, id] });
}

/** add up rewards with the same id (claim-all summary) */
export function sumRewards(list: MailReward[]): MailReward[] {
  const out = new Map<string, number>();
  for (const r of list) out.set(r.id, (out.get(r.id) ?? 0) + r.count);
  return [...out].map(([id, count]) => ({ id, count }));
}

/** gems / gold go to the wallet, everything else to the inventory */
export function grantMailRewards(s: GameState, rewards: MailReward[]): GameState {
  let gems = s.gems;
  let gold = s.gold;
  const items = [];
  for (const r of rewards) {
    if (r.id === 'gems') gems += r.count;
    else if (r.id === 'gold') gold += r.count;
    else items.push({ itemId: r.id, count: r.count });
  }
  const g = items.length ? grantItems(s.inventory, s.rewardCarry, items) : { inventory: s.inventory, carry: s.rewardCarry };
  return { ...s, gems, gold, inventory: g.inventory, rewardCarry: g.carry };
}

export interface ClaimResult { state: GameState; rewards: MailReward[]; count: number }

/** claim the given visible letters (those that still have rewards); claimed letters count as read */
function claim(s: GameState, ids: string[], defs: MailDef[], now: number): ClaimResult | null {
  const ready = mailbox(s, defs, now).filter(m => m.claimable && ids.includes(m.id));
  if (!ready.length) return null;
  const rewards = sumRewards(ready.flatMap(m => m.rewards));
  const b = box(s);
  const done = ready.map(m => m.id);
  const state = withBox(grantMailRewards(s, rewards), { ...b, read: add(b.read, done), claimed: add(b.claimed, done) });
  return { state, rewards, count: ready.length };
}

export const claimMail = (s: GameState, id: string, defs: MailDef[], now: number) => claim(s, [id], defs, now);
export const claimAllMail = (s: GameState, defs: MailDef[], now: number) => claim(s, defs.map(d => d.id), defs, now);

export interface DeleteResult<S> { state: S; count: number; kept: number }

function remove<S extends MailGame>(s: S, defs: MailDef[], now: number, pick: (m: MailView) => boolean): DeleteResult<S> {
  const list = mailbox(s, defs, now);
  const gone = list.filter(m => !m.claimable && pick(m)).map(m => m.id);
  const kept = list.length - gone.length;
  if (!gone.length) return { state: s, count: 0, kept };
  const b = box(s);
  return { state: withBox(s, { ...b, deleted: add(b.deleted, gone) }), count: gone.length, kept };
}

/** read letters with nothing left to claim */
export const deleteReadMail = <S extends MailGame>(s: S, defs: MailDef[], now: number) => remove(s, defs, now, m => m.read);
/** every letter except those still holding rewards */
export const deleteAllMail = <S extends MailGame>(s: S, defs: MailDef[], now: number) => remove(s, defs, now, () => true);

// ---------------------------------------------------------------- announcements
type NewsGame = Pick<GameState, 'news'>;
const newsBox = (s: NewsGame): NewsState => s.news ?? { read: [] };

export interface NewsView extends Announcement { time: number; read: boolean }

/** published notices: pinned first, then newest first */
export function newsList(s: NewsGame, defs: Announcement[], now: number): NewsView[] {
  const read = newsBox(s).read;
  return defs
    .map(a => ({ ...a, time: Date.parse(a.date), read: read.includes(a.id) }))
    .filter(a => a.time <= now)
    .sort((a, b) => Number(!!b.pinned) - Number(!!a.pinned) || b.time - a.time);
}

export const unreadNews = (s: NewsGame, defs: Announcement[], now: number) => newsList(s, defs, now).filter(a => !a.read).length;

export function readNews<S extends NewsGame>(s: S, id: string): S {
  const n = newsBox(s);
  return n.read.includes(id) ? s : { ...s, news: { read: [...n.read, id] } };
}
