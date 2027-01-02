import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, output, signal } from '@angular/core';
import { CloudService } from '../../core/services/cloud.service';

const LENGTH = 12;
const plain = (raw: string): string => raw.toUpperCase().replace(/[^0-9A-Z]/g, '').slice(0, LENGTH);
/** XXXX-XXXX-XXXX while it is being typed */
export const grouped = (raw: string): string => plain(raw).replace(/(.{4})(?=.)/g, '$1-');
/** an invite link carries its code behind the #, which never reaches a server log */
const invited = (): string => grouped(/[#&]invite=([\w-]{1,40})/.exec(location.hash)?.[1] ?? '');

const SAY: Record<string, string> = {
  'bad-code': 'รหัสไม่ถูกต้อง หรือถูกปิดใช้งานแล้ว',
  'too-many': 'ใส่ผิดหลายครั้งเกินไป รอ 15 นาทีแล้วลองใหม่',
};

/** On the title page, when the server wants to know who plays: one code, the same one on every device. */
@Component({
  selector: 'app-login-panel',
  imports: [A11yModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="shade" (click)="close.emit()" (keydown.escape)="close.emit()">
      <section role="dialog" aria-modal="true" aria-labelledby="login-title" cdkTrapFocus [cdkTrapFocusAutoCapture]="true" (click)="$event.stopPropagation()">
        <button type="button" class="close" aria-label="ปิดหน้าต่าง" (click)="close.emit()"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 5.5l13 13M18.5 5.5l-13 13" /></svg></button>
        @switch (cloud.status()) {
          @case ('stale') {
            <h1 id="login-title">มีเกมเวอร์ชันใหม่</h1>
            <p>เซฟของคุณเล่นกับเวอร์ชันใหม่แล้ว โหลดเกมใหม่ก่อนเล่นต่อ</p>
            <button type="button" class="go" (click)="reload()">โหลดเกมใหม่</button>
          }
          @case ('away') {
            <h1 id="login-title">ต่อเซิร์ฟเวอร์ไม่ได้</h1>
            <p>เช็กอินเทอร์เน็ต แล้วลองใหม่อีกครั้ง</p>
            <button type="button" class="go" [disabled]="busy()" (click)="retry()">{{ busy() ? 'กำลังลองใหม่…' : 'ลองใหม่' }}</button>
          }
          @default {
            <h1 id="login-title">เข้าสู่ระบบ</h1>
            <form (submit)="$event.preventDefault(); enter()">
              <label for="invite-code">รหัสเชิญ</label>
              <input id="invite-code" #box type="text" autocomplete="username" autocapitalize="characters" spellcheck="false" enterkeyhint="go" cdkFocusInitial placeholder="XXXX-XXXX-XXXX" aria-describedby="login-say"
                [attr.aria-invalid]="problem() ? 'true' : null" [value]="code()" (input)="type(box)" />
              <p id="login-say" [class.bad]="problem()" [attr.role]="problem() ? 'alert' : null">{{ problem() || (cloud.taken() ? 'บัญชีนี้ย้ายไปเล่นที่เครื่องอื่นแล้ว ใส่รหัสเพื่อย้ายกลับมา' : 'ใช้รหัสเดียวกันได้ทุกเครื่อง เล่นได้ทีละเครื่อง') }}</p>
              <button type="submit" class="go" [disabled]="!whole() || busy()">{{ busy() ? 'กำลังเข้า…' : 'เข้าเกม' }}</button>
            </form>
          }
        }
      </section>
    </div>
  `,
  styleUrl: './login-panel.component.scss',
})
export class LoginPanelComponent {
  readonly cloud = inject(CloudService);
  readonly close = output<void>();
  readonly code = signal(invited());
  readonly whole = computed(() => plain(this.code()).length === LENGTH);
  readonly busy = signal(false);
  readonly problem = signal('');

  type(box: HTMLInputElement): void {
    // the dashes come by themselves, as long as nobody corrects something in the middle
    if (box.selectionStart === box.value.length) box.value = grouped(box.value);
    this.code.set(box.value);
    this.problem.set('');
  }

  async enter(): Promise<void> {
    if (!this.whole() || this.busy()) return;
    this.busy.set(true);
    const error = await this.cloud.login(this.code());
    this.busy.set(false);
    if (error) this.problem.set(SAY[error] ?? 'ต่อเซิร์ฟเวอร์ไม่ได้ เช็กอินเทอร์เน็ตแล้วลองใหม่');
    else if (location.hash) history.replaceState(history.state, '', location.pathname + location.search);
  }

  async retry(): Promise<void> { this.busy.set(true); await this.cloud.check(); this.busy.set(false); }
  reload(): void { location.reload(); }
}
