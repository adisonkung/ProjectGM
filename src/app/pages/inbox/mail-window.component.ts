import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, effect, HostListener, inject, OnDestroy, output, signal, untracked } from '@angular/core';
import { MailReward } from '../../core/models/mail';
import { MAIL_CAPACITY, MailView } from '../../core/rules/mail';
import { InboxService } from '../../core/services/inbox.service';
import { onTop } from '../../shared/on-top';
import { DungeonRewardIconComponent } from '../dungeons/dungeon-reward-icon.component';
import { MAIL_KIND, MOTES, rewardCount, rewardIcon, rewardName, SPARKS, thaiDate } from './inbox-meta';

/** ms the rows take to fade before a delete is committed (0 with reduced motion) */
export const VANISH_MS = 380;

/**
 * Mailbox window (user 2026-11-30): letters on the left, the open letter on the right. รับของ / รับของทั้งหมด /
 * ลบทั้งหมด / ลบเฉพาะที่อ่าน. Opening a letter marks it read; the header badge counts unread letters.
 */
@Component({
  selector: 'app-mail-window',
  imports: [HomeGlyphComponent, A11yModule, DungeonRewardIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './mail-window.component.html',
  styleUrls: ['./inbox-window.scss', './mail-window.component.scss', './mail-fx.scss'],
})
export class MailWindowComponent implements OnDestroy {
  readonly inbox = inject(InboxService);
  readonly closed = output<void>();

  readonly kind = MAIL_KIND;
  readonly motes = MOTES;
  readonly sparks = SPARKS;
  readonly capacity = MAIL_CAPACITY;
  readonly icon = rewardIcon;
  readonly rname = rewardName;
  readonly rcount = rewardCount;
  readonly date = thaiDate;

  readonly mails = this.inbox.mails;
  private readonly pickedId = signal<string | null>(null);
  /** the open letter: the picked one, else the newest */
  readonly selected = computed<MailView | null>(() => {
    const list = this.mails();
    return list.find(m => m.id === this.pickedId()) ?? list[0] ?? null;
  });

  /** letters that can go: nothing left to claim */
  readonly deletable = computed(() => this.mails().filter(m => !m.claimable));
  readonly readDeletable = computed(() => this.deletable().filter(m => m.read).length);
  readonly confirming = signal(false);
  /** ids fading out before the delete lands */
  readonly vanishing = signal<string[]>([]);
  /** the letter whose rewards were just claimed (burst + stamp) */
  readonly justClaimed = signal<{ id: string; key: number } | null>(null);
  /** claim-all result popup */
  readonly gain = signal<{ rewards: MailReward[]; count: number } | null>(null);
  readonly message = signal('');
  private timers: ReturnType<typeof setTimeout>[] = [];
  private burstKey = 0;

  constructor() {
    onTop();
    this.inbox.refresh();
    // whatever letter is on screen counts as read
    effect(() => {
      const m = this.selected();
      if (m && !m.read) untracked(() => this.inbox.read(m.id));
    });
  }

  pick(m: MailView): void {
    this.pickedId.set(m.id);
    this.message.set('');
  }

  /** arrow keys move through the list */
  listKey(event: KeyboardEvent): void {
    const d = event.key === 'ArrowDown' ? 1 : event.key === 'ArrowUp' ? -1 : 0;
    if (!d) return;
    event.preventDefault();
    const list = this.mails();
    const i = list.findIndex(m => m.id === this.selected()?.id);
    const n = Math.min(list.length - 1, Math.max(0, i + d));
    if (!list[n]) return;
    this.pick(list[n]);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('.row')[n]?.focus();
  }

  claim(m: MailView): void {
    if (!this.inbox.claim(m.id)) return;
    this.justClaimed.set({ id: m.id, key: ++this.burstKey });
    this.message.set('');
  }

  claimAll(): void {
    const r = this.inbox.claimAll();
    if (r) this.gain.set(r);
  }

  deleteRead(): void {
    const ids = this.deletable().filter(m => m.read).map(m => m.id);
    if (!ids.length) return;
    this.fadeThen(ids, () => {
      const n = this.inbox.deleteRead();
      this.message.set(`ลบจดหมายที่อ่านแล้ว ${n} ฉบับ`);
    });
  }

  askDeleteAll(): void { if (this.deletable().length) this.confirming.set(true); }

  deleteAll(): void {
    this.confirming.set(false);
    const ids = this.deletable().map(m => m.id);
    if (!ids.length) return;
    this.fadeThen(ids, () => {
      const r = this.inbox.deleteAll();
      this.message.set(r.kept ? `ลบจดหมาย ${r.count} ฉบับ · เก็บฉบับที่ยังไม่ได้รับของไว้ ${r.kept} ฉบับ` : `ลบจดหมาย ${r.count} ฉบับ`);
    });
  }

  private fadeThen(ids: string[], commit: () => void): void {
    this.message.set('');
    const reduce = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) { commit(); return; }
    this.vanishing.set(ids);
    this.timers.push(setTimeout(() => { commit(); this.vanishing.set([]); }, VANISH_MS));
  }

  /** Esc steps back: popup → confirm → window (hosts skip their own Esc while a window is open) */
  @HostListener('document:keydown.escape')
  close(): void {
    if (this.gain()) { this.gain.set(null); return; }
    if (this.confirming()) { this.confirming.set(false); return; }
    this.closed.emit();
  }

  ngOnDestroy(): void { this.timers.forEach(clearTimeout); }
}
