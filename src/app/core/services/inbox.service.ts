import { computed, inject, Injectable, signal } from '@angular/core';
import { ANNOUNCEMENTS } from '../data/announcements';
import { MAILS } from '../data/mail';
import { MailReward } from '../models/mail';
import {
  claimAllMail, claimMail, deleteAllMail, deleteReadMail, mailbox, newsList, readMail, readNews,
} from '../rules/mail';
import { SaveService } from './save.service';

/** Mailbox + announcements on the saved game (rules: core/rules/mail.ts). */
@Injectable({ providedIn: 'root' })
export class InboxService {
  private readonly save = inject(SaveService);
  /** time source (specs pin it) */
  clock: () => number = () => Date.now();
  /** refreshed whenever a window opens — expiry and publish times are checked against it */
  readonly now = signal(this.clock());

  readonly mails = computed(() => mailbox(this.save.state(), MAILS, this.now()));
  readonly unread = computed(() => this.mails().filter(m => !m.read).length);
  readonly claimable = computed(() => this.mails().filter(m => m.claimable).length);
  readonly news = computed(() => newsList(this.save.state(), ANNOUNCEMENTS, this.now()));
  readonly unreadNews = computed(() => this.news().filter(a => !a.read).length);

  refresh(): void { this.now.set(this.clock()); }

  read(id: string): void {
    const s = this.save.state();
    const next = readMail(s, id);
    if (next !== s) this.save.update(() => next);
  }

  /** returns what was granted (null = nothing to claim) */
  claim(id: string): MailReward[] | null {
    const r = claimMail(this.save.state(), id, MAILS, this.now());
    if (r) this.save.update(() => r.state);
    return r?.rewards ?? null;
  }

  claimAll(): { rewards: MailReward[]; count: number } | null {
    const r = claimAllMail(this.save.state(), MAILS, this.now());
    if (r) this.save.update(() => r.state);
    return r ? { rewards: r.rewards, count: r.count } : null;
  }

  deleteRead(): number {
    const r = deleteReadMail(this.save.state(), MAILS, this.now());
    if (r.count) this.save.update(() => r.state);
    return r.count;
  }

  deleteAll(): { count: number; kept: number } {
    const r = deleteAllMail(this.save.state(), MAILS, this.now());
    if (r.count) this.save.update(() => r.state);
    return { count: r.count, kept: r.kept };
  }

  readNews(id: string): void {
    const s = this.save.state();
    const next = readNews(s, id);
    if (next !== s) this.save.update(() => next);
  }
}
