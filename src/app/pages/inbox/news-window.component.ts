import { A11yModule } from '@angular/cdk/a11y';
import { HomeGlyph, HomeGlyphComponent } from '../../shared/home-glyph.component';
import { ChangeDetectionStrategy, Component, computed, effect, HostListener, inject, output, signal, untracked } from '@angular/core';
import { NewsKind } from '../../core/models/mail';
import { NewsView } from '../../core/rules/mail';
import { InboxService } from '../../core/services/inbox.service';
import { onTop } from '../../shared/on-top';
import { MOTES, NEWS_KIND, thaiDate } from './inbox-meta';

export type NewsFilter = 'all' | NewsKind;

/**
 * Announcements window (user 2026-11-30): titles on the left, the notice on the right. Patch notes, bug fixes and
 * emergencies (pinned on top). A notice with a compensation letter links straight to the mailbox.
 */
@Component({
  selector: 'app-news-window',
  imports: [A11yModule, HomeGlyphComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './news-window.component.html',
  styleUrls: ['./inbox-window.scss', './news-window.component.scss', './news-fx.scss'],
})
export class NewsWindowComponent {
  readonly inbox = inject(InboxService);
  readonly closed = output<void>();
  /** "ไปที่จดหมาย" on a notice with a compensation letter */
  readonly openMail = output<void>();

  readonly kinds = NEWS_KIND;
  readonly newsGlyph: Record<NewsKind, HomeGlyph> = { patch: 'news-patch', fix: 'news-fix', emergency: 'news-emergency' };
  readonly motes = MOTES.slice(0, 12);
  readonly date = thaiDate;
  readonly hazard = Array.from({ length: 6 }, (_, i) => i);
  readonly filters: { id: NewsFilter; label: string }[] = [
    { id: 'all', label: 'ทั้งหมด' }, { id: 'patch', label: 'แพตช์' }, { id: 'fix', label: 'แก้บั๊ก' }, { id: 'emergency', label: 'ฉุกเฉิน' },
  ];

  readonly filter = signal<NewsFilter>('all');
  readonly list = computed(() => {
    const f = this.filter();
    return this.inbox.news().filter(a => f === 'all' || a.kind === f);
  });
  readonly counts = computed(() => {
    const all = this.inbox.news();
    const c = { all: { n: all.length, unread: 0 }, patch: { n: 0, unread: 0 }, fix: { n: 0, unread: 0 }, emergency: { n: 0, unread: 0 } };
    for (const a of all) {
      c[a.kind].n++;
      if (!a.read) { c[a.kind].unread++; c.all.unread++; }
    }
    return c;
  });
  private readonly pickedId = signal<string | null>(null);
  readonly selected = computed<NewsView | null>(() => {
    const list = this.list();
    return list.find(a => a.id === this.pickedId()) ?? list[0] ?? null;
  });

  constructor() {
    onTop();
    this.inbox.refresh();
    effect(() => {
      const a = this.selected();
      if (a && !a.read) untracked(() => this.inbox.readNews(a.id));
    });
  }

  @HostListener('document:keydown.escape')
  close(): void { this.closed.emit(); }

  pick(a: NewsView): void { this.pickedId.set(a.id); }
  setFilter(f: NewsFilter): void { this.filter.set(f); this.pickedId.set(null); }

  filterKey(event: KeyboardEvent): void {
    const i = this.filters.findIndex(f => f.id === this.filter());
    const d = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!d) return;
    event.preventDefault();
    const n = (i + d + this.filters.length) % this.filters.length;
    this.setFilter(this.filters[n].id);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[n]?.focus();
  }

  listKey(event: KeyboardEvent): void {
    const d = event.key === 'ArrowDown' ? 1 : event.key === 'ArrowUp' ? -1 : 0;
    if (!d) return;
    event.preventDefault();
    const list = this.list();
    const n = Math.min(list.length - 1, Math.max(0, list.findIndex(a => a.id === this.selected()?.id) + d));
    if (!list[n]) return;
    this.pick(list[n]);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('.item')[n]?.focus();
  }
}
