import { computed, inject, Injectable, signal } from '@angular/core';
import { clearLetters, clearRead, openLetter, openNotice, takeLetter, takeLetters } from '../actions/daily';
import { ANNOUNCEMENTS } from '../data/announcements';
import { MAILS } from '../data/mail';
import { MailReward } from '../models/mail';
import { mailbox, newsList } from '../rules/mail';
import { SaveService } from './save.service';

/** Mailbox + announcements on the saved game (rules: core/rules/mail.ts). */
@Injectable({ providedIn: 'root' })
export class InboxService {
  private readonly save = inject(SaveService);
  /** refreshed whenever a window opens — expiry and publish times are checked against it */
  readonly now = signal(this.save.now());

  readonly mails = computed(() => mailbox(this.save.state(), MAILS, this.now()));
  readonly unread = computed(() => this.mails().filter(m => !m.read).length);
  readonly claimable = computed(() => this.mails().filter(m => m.claimable).length);
  readonly news = computed(() => newsList(this.save.state(), ANNOUNCEMENTS, this.now()));
  readonly unreadNews = computed(() => this.news().filter(a => !a.read).length);

  refresh(): void { this.now.set(this.save.now()); }

  read(id: string): void { this.save.do(openLetter, { id }); }
  /** returns what was granted (null = nothing to claim) */
  claim(id: string): MailReward[] | null { return this.save.do(takeLetter, { id })?.rewards ?? null; }
  claimAll(): { rewards: MailReward[]; count: number } | null { return this.save.do(takeLetters, {}); }
  deleteRead(): number { return this.save.do(clearRead, {}).count; }
  deleteAll(): { count: number; kept: number } { return this.save.do(clearLetters, {}); }
  readNews(id: string): void { this.save.do(openNotice, { id }); }
}
