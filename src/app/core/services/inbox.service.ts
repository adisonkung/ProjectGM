import { computed, inject, Injectable, signal } from '@angular/core';
import { clearLetters, clearRead, openLetter, openNotice, takeLetter, takeLetters } from '../actions/daily';
import { allLetters, allNotices } from '../data/post';
import { MailReward } from '../models/mail';
import { mailbox, newsList } from '../rules/mail';
import { SaveService } from './save.service';

/** Mailbox + announcements on the saved game (rules: core/rules/mail.ts). */
@Injectable({ providedIn: 'root' })
export class InboxService {
  private readonly save = inject(SaveService);
  private readonly looked = signal(0);
  /** taken whenever a window opens or a letter comes — expiry and publish times are checked against it */
  readonly now = computed(() => { this.looked(); this.save.post(); return this.save.now(); });

  readonly mails = computed(() => mailbox(this.save.state(), allLetters(this.save.post()), this.now()));
  readonly unread = computed(() => this.mails().filter(m => !m.read).length);
  readonly claimable = computed(() => this.mails().filter(m => m.claimable).length);
  readonly news = computed(() => newsList(this.save.state(), allNotices(this.save.post()), this.now()));
  readonly unreadNews = computed(() => this.news().filter(a => !a.read).length);

  refresh(): void { this.looked.update(n => n + 1); }

  read(id: string): void { this.save.do(openLetter, { id }); }
  /** returns what was granted (null = nothing to claim) */
  claim(id: string): MailReward[] | null { return this.save.do(takeLetter, { id })?.rewards ?? null; }
  claimAll(): { rewards: MailReward[]; count: number } | null { return this.save.do(takeLetters, {}); }
  deleteRead(): number { return this.save.do(clearRead, {}).count; }
  deleteAll(): { count: number; kept: number } { return this.save.do(clearLetters, {}); }
  readNews(id: string): void { this.save.do(openNotice, { id }); }
}
