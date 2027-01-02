import type { GameState } from '../models/game-state';
import { claimAllMail, claimMail, deleteAllMail, deleteReadMail, readMail, readNews } from '../rules/mail';
import { allLetters, allNotices } from '../data/post';
import { action, nothing, shape, text } from './action';

const one = shape({ id: text() });
type Claim = ReturnType<typeof claimAllMail>;
const claimed = (s: GameState, r: Claim) => [r?.state ?? s, r && { rewards: r.rewards, count: r.count }] as const;
const removed = (r: ReturnType<typeof deleteAllMail<GameState>>) => [r.state, { count: r.count, kept: r.kept }] as const;
const known = (list: readonly { id: string }[], id: string): boolean => list.some(x => x.id === id);

export const openLetter = action('mail.read', one, (s, a, at) => [known(allLetters(at.post), a.id) ? readMail(s, a.id) : s, null]);
/** null = nothing to take */
export const takeLetter = action('mail.claim', one, (s, a, at) => claimed(s, claimMail(s, a.id, allLetters(at.post), at.now)));
export const takeLetters = action('mail.claimAll', nothing, (s, _, at) => claimed(s, claimAllMail(s, allLetters(at.post), at.now)));
export const clearRead = action('mail.deleteRead', nothing, (s, _, at) => removed(deleteReadMail(s, allLetters(at.post), at.now)));
export const clearLetters = action('mail.deleteAll', nothing, (s, _, at) => removed(deleteAllMail(s, allLetters(at.post), at.now)));
export const openNotice = action('news.read', one, (s, a, at) => [known(allNotices(at.post), a.id) ? readNews(s, a.id) : s, null]);
