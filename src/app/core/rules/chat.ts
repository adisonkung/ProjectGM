import { CHAT_MAX } from '../data/chat';

/** a line as it is kept: one line of plain text, no invisible characters, no more marks on one letter than a language needs. '' = nothing to say */
export function chatText(raw: string): string {
  const t = raw.normalize('NFC').replace(/[\n\r\t]+/g, ' ').replace(/[\p{Cc}\p{Cf}]/gu, '').replace(/(\p{M}{3})\p{M}+/gu, '$1').replace(/ {2,}/g, ' ').trim();
  return [...t].slice(0, CHAT_MAX).join('').trim();
}
