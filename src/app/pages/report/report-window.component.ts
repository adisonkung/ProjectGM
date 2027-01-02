import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, HostListener, inject, signal } from '@angular/core';
import type { ErrorCode, Topic } from '../../../../server/src/wire';
import { ProblemService } from '../../core/services/problem.service';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { onTop } from '../../shared/on-top';

export const TOPICS: { id: Topic; label: string; ask: string }[] = [
  { id: 'bug', label: 'เกมทำงานผิด', ask: 'เกิดอะไรขึ้น และกดอะไรก่อนหน้านั้น' },
  { id: 'stuck', label: 'ค้าง เด้ง หรือช้า', ask: 'ค้างตรงไหน เป็นทุกครั้งไหม' },
  { id: 'look', label: 'ภาพหรือเสียง', ask: 'ภาพหรือเสียงไหนที่ผิด และควรเป็นอย่างไร' },
  { id: 'idea', label: 'ข้อเสนอแนะ', ask: 'อยากให้เกมเป็นอย่างไร' },
];
const SAY: Partial<Record<ErrorCode, string>> = { 'too-many': 'ส่งมาหลายเรื่องแล้ว รอสักครู่แล้วส่งใหม่', 'signed-out': 'ต้องเข้าสู่ระบบก่อนจึงจะส่งได้' };
export const REPORT_MAX = 1000;

/** A player writes what went wrong. Where they are, the version of the game and their device go along, so nobody has to ask for it. */
@Component({
  selector: 'app-report-window',
  imports: [A11yModule, HomeGlyphComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrls: ['../inbox/inbox-window.scss', './report-window.component.scss'],
  template: `
    <div class="layer">
      <div class="veil" (click)="close()" aria-hidden="true"></div>
      <section class="win" role="dialog" aria-modal="true" aria-labelledby="report-title" cdkTrapFocus [cdkTrapFocusAutoCapture]="true">
        <i class="corner tl" aria-hidden="true"></i><i class="corner tr" aria-hidden="true"></i><i class="corner bl" aria-hidden="true"></i><i class="corner br" aria-hidden="true"></i>
        <header class="win-head">
          <div class="title"><h2 id="report-title">แจ้งปัญหา</h2></div>
          <i class="rule" aria-hidden="true"></i>
          <button type="button" class="x" aria-label="ปิด" (click)="close()"><app-home-glyph name="close" [size]="20" /></button>
        </header>
        @if (sent()) {
          <div class="thanks" role="status">
            <b>ส่งถึงทีมงานแล้ว ขอบคุณ</b>
            <p>ถ้าต้องถามเพิ่ม จะตอบกลับมาทางจดหมายในเกม</p>
            <div class="do"><button type="button" class="btn ghost" (click)="sent.set(false)">แจ้งอีกเรื่อง</button><button type="button" class="btn gold" cdkFocusInitial (click)="close()"><span>ปิด</span></button></div>
          </div>
        } @else {
          <form (submit)="$event.preventDefault(); send()">
            <div class="topics" role="radiogroup" aria-label="เรื่องที่แจ้ง">
              @for (t of topics; track t.id) { <button type="button" role="radio" [attr.aria-checked]="draft().topic === t.id" (click)="write({ topic: t.id })">{{ t.label }}</button> }
            </div>
            <label for="report-text">{{ ask() }}</label>
            <textarea id="report-text" #box rows="5" [attr.maxlength]="max" cdkFocusInitial [value]="draft().text" (input)="write({ text: box.value })"></textarea>
            <p class="along">ส่งหน้าที่เปิดอยู่ รุ่นเครื่อง และเวอร์ชันเกมไปด้วย</p>
            <div class="do"><p class="bad" role="alert">{{ problem() }}</p><button type="submit" class="btn gold" [disabled]="busy() || draft().text.trim().length < 3"><span>{{ busy() ? 'กำลังส่ง…' : 'ส่ง' }}</span></button></div>
          </form>
        }
      </section>
    </div>`,
})
export class ReportWindowComponent {
  private readonly problems = inject(ProblemService);
  readonly topics = TOPICS;
  readonly max = REPORT_MAX;
  readonly draft = this.problems.draft;
  readonly ask = computed(() => TOPICS.find(t => t.id === this.draft().topic)!.ask);
  readonly busy = signal(false);
  readonly sent = signal(false);
  readonly problem = signal('');

  constructor() { onTop(); }
  write(part: Partial<{ topic: Topic; text: string }>): void { this.problem.set(''); this.draft.update(d => ({ ...d, ...part })); }
  /** what was written stays for the next time */
  @HostListener('document:keydown.escape')
  close(): void { this.problems.open.set(false); }

  async send(): Promise<void> {
    if (this.busy() || this.draft().text.trim().length < 3) return;
    this.busy.set(true);
    const e = await this.problems.report();
    this.busy.set(false);
    if (e) this.problem.set(SAY[e] ?? 'ส่งไม่ได้ ต่อเซิร์ฟเวอร์ไม่ติด ข้อความยังอยู่ ลองส่งใหม่');
    else this.sent.set(true);
  }
}
