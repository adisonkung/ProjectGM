import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, effect, ElementRef, HostListener, inject, output, signal, untracked, viewChild } from '@angular/core';
import { inAppBrowser, inviteLink } from '../../core/rules/google';
import { CloudService } from '../../core/services/cloud.service';
import { GoogleService } from '../../core/services/google.service';

const LENGTH = 12;
const plain = (raw: string): string => raw.toUpperCase().replace(/[^0-9A-Z]/g, '').slice(0, LENGTH);
/** XXXX-XXXX-XXXX while it is being typed */
export const grouped = (raw: string): string => plain(raw).replace(/(.{4})(?=.)/g, '$1-');
/** an invite link carries its code behind the #, which never reaches a server log */
const invited = (): string => grouped(/[#&]invite=([\w-]{1,40})/.exec(location.hash)?.[1] ?? '');

const SAY: Record<string, string> = {
  'bad-code': 'รหัสไม่ถูกต้อง หรือถูกปิดใช้งานแล้ว',
  'code-used': 'รหัสนี้ผูกกับบัญชี Google อื่นแล้ว เลือกบัญชีที่เคยใช้ หรือขอรหัสใหม่จากผู้ดูแล',
  'bad-google': 'เข้าด้วย Google ไม่สำเร็จ หรือทิ้งไว้นานเกินไป กดปุ่ม Google อีกครั้ง',
  disabled: 'บัญชีนี้ถูกปิดใช้งาน ติดต่อผู้ดูแล',
  'too-many': 'ใส่ผิดหลายครั้งเกินไป รอ 15 นาทีแล้วลองใหม่',
};

/**
 * On the title page, when the server wants to know who plays. google = the button · app = the browser of a chat app, where Google
 * refuses · wait = back from Google, the server looks · first = a Google account it does not know: the invite code, once ·
 * code = the invite code alone
 */
type Step = 'google' | 'app' | 'wait' | 'first' | 'code';

@Component({
  selector: 'app-login-panel',
  imports: [A11yModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './login-panel.component.html',
  styleUrl: './login-panel.component.scss',
})
export class LoginPanelComponent {
  readonly cloud = inject(CloudService);
  private readonly way = inject(GoogleService);
  private readonly box = viewChild<ElementRef<HTMLInputElement>>('box');
  readonly close = output<void>();
  readonly code = signal(invited() || this.way.invite);
  readonly whole = computed(() => plain(this.code()).length === LENGTH);
  readonly busy = signal(false);
  readonly problem = signal(this.way.back() && !this.way.note() ? 'ยังไม่ได้เข้าด้วย Google กดปุ่มเพื่อลองอีกครั้ง' : '');
  /** the player wants the code alone */
  readonly alone = signal(false);
  private readonly unknown = signal(false);
  readonly app = inAppBrowser(navigator.userAgent);
  readonly copied = signal(false);
  /** What was just played is only in this page: it must not leave for Google (a new code from the admin in the middle of a game). */
  readonly staying = computed(() => !this.cloud.google() || this.cloud.trouble() === 'out');
  readonly step = computed<Step>(() => this.staying() || this.alone() ? 'code' : this.way.note() ? this.unknown() ? 'first' : 'wait' : this.app ? 'app' : 'google');
  /** there is a field to type in: on a phone the keyboard takes the lower half */
  readonly typing = computed(() => !['away', 'stale'].includes(this.cloud.status()) && ['first', 'code'].includes(this.step()));
  readonly link = computed(() => inviteLink(location.origin, this.whole() ? grouped(this.code()) : ''));

  constructor() {
    effect(() => { if (this.step() === 'wait' && this.cloud.status() === 'out') untracked(() => void this.enter()); });
    effect(() => this.box()?.nativeElement.focus());
  }

  type(box: HTMLInputElement): void {
    // the dashes come by themselves, as long as nobody corrects something in the middle
    if (box.selectionStart === box.value.length) box.value = grouped(box.value);
    this.code.set(box.value);
    this.problem.set('');
  }

  async google(): Promise<void> {
    if (this.busy()) return;
    this.busy.set(true); this.problem.set('');
    const error = await this.cloud.toGoogle(this.whole() ? this.code() : '');
    if (error) { this.busy.set(false); this.say(error); }
  }
  /** the browser kept this page and the player came back with its own button */
  @HostListener('window:pageshow', ['$event.persisted']) again(kept: boolean): void { if (kept) this.busy.set(false); }

  async enter(): Promise<void> {
    if (this.busy() || (this.step() !== 'wait' && !this.whole())) return;
    this.busy.set(true); this.problem.set('');
    const error = await this.cloud.login(this.whole() ? this.code() : undefined);
    this.busy.set(false);
    if (!error) { if (location.hash) history.replaceState(history.state, '', location.pathname + location.search); return; }
    if (['need-code', 'bad-code', 'code-used', 'too-many'].includes(error)) this.unknown.set(true);
    if (error !== 'need-code') this.say(error);
  }

  other(): void { this.way.drop(); this.unknown.set(false); this.alone.set(false); this.problem.set(''); }
  only(): void { this.alone.set(true); this.problem.set(''); }
  async copy(): Promise<void> { try { await navigator.clipboard.writeText(this.link()); this.copied.set(true); } catch { this.problem.set('คัดลอกไม่ได้ เปิดเมนูของแอปนี้ แล้วเลือกเปิดในเบราว์เซอร์'); } }
  async retry(): Promise<void> { this.busy.set(true); await this.cloud.check(); this.busy.set(false); }
  reload(): void { location.reload(); }

  private say(error: string): void { this.problem.set(SAY[error] ?? 'ต่อเซิร์ฟเวอร์ไม่ได้ เช็กอินเทอร์เน็ตแล้วลองใหม่'); }
}
