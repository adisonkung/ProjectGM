/**
 * Mail + announcements (user 2026-11-30). Some letters and notices come with the game (core/data/mail.ts,
 * core/data/announcements.ts), the others are written on the admin page and kept by the server (`PostBox`). The save keeps
 * only what the player did with them (read / claimed / deleted), by id.
 */
/** what the server holds for one player */
export interface PostBox { letters: readonly MailDef[]; notices: readonly Announcement[] }

/** `gems` / `gold` or an item id from ITEMS */
export interface MailReward { id: string; count: number }

export type MailKind = 'system' | 'event' | 'compensation' | 'letter';

export interface MailDef {
  id: string;
  kind: MailKind;
  from: string;
  title: string;
  /** paragraphs */
  body: string[];
  /** ISO time — hidden before it, sorted by it */
  sentAt: string;
  /** ISO time — gone after it (nothing = keeps) */
  expiresAt?: string;
  rewards: MailReward[];
}

export interface MailBoxState { read: string[]; claimed: string[]; deleted: string[] }

export type NewsKind = 'patch' | 'fix' | 'emergency';

export interface NewsSection { heading: string; lines: string[] }

export interface Announcement {
  id: string;
  kind: NewsKind;
  title: string;
  /** ISO time */
  date: string;
  /** pinned notices stay on top (emergencies) */
  pinned?: boolean;
  /** patch version tag shown on the banner */
  version?: string;
  summary: string;
  /** emergency facts: when / status / impact */
  facts?: { label: string; value: string }[];
  sections: NewsSection[];
  /** a compensation letter in the mailbox → "ไปที่จดหมาย" button */
  mailId?: string;
}

export interface NewsState { read: string[] }
