import { Announcement, MailDef, PostBox } from '../models/mail';
import { ANNOUNCEMENTS } from './announcements';
import { MAILS } from './mail';

/** everything there is to read: what comes with the game, and what the server holds for this player */
export const allLetters = (box?: PostBox): MailDef[] => [...MAILS, ...(box?.letters ?? [])];
export const allNotices = (box?: PostBox): Announcement[] => [...ANNOUNCEMENTS, ...(box?.notices ?? [])];
