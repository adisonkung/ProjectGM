import { ANNOUNCEMENTS } from '../data/announcements';
import { MAILS } from '../data/mail';
import type { GameState } from '../models/game-state';
import { claimAllMail, claimMail, deleteAllMail, deleteReadMail, readMail, readNews } from '../rules/mail';
import { action, nothing, oneOf, shape } from './action';

const letter = oneOf(...MAILS.map(m => m.id)), notice = oneOf(...ANNOUNCEMENTS.map(a => a.id));
type Claim = ReturnType<typeof claimAllMail>;
const claimed = (s: GameState, r: Claim) => [r?.state ?? s, r && { rewards: r.rewards, count: r.count }] as const;
const removed = (r: ReturnType<typeof deleteAllMail<GameState>>) => [r.state, { count: r.count, kept: r.kept }] as const;

export const openLetter = action('mail.read', shape({ id: letter }), (s, a) => [readMail(s, a.id), null]);
/** null = nothing to take */
export const takeLetter = action('mail.claim', shape({ id: letter }), (s, a, at) => claimed(s, claimMail(s, a.id, MAILS, at.now)));
export const takeLetters = action('mail.claimAll', nothing, (s, _, at) => claimed(s, claimAllMail(s, MAILS, at.now)));
export const clearRead = action('mail.deleteRead', nothing, (s, _, at) => removed(deleteReadMail(s, MAILS, at.now)));
export const clearLetters = action('mail.deleteAll', nothing, (s, _, at) => removed(deleteAllMail(s, MAILS, at.now)));
export const openNotice = action('news.read', shape({ id: notice }), (s, a) => [readNews(s, a.id), null]);
