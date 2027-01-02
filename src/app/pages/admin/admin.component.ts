import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import type { AdminCode, AdminList, AdminPlayer, ErrorCode } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';
import { inviteLink } from '../../core/rules/google';
import { when } from '../../shared/when';

const SAY: Partial<Record<ErrorCode, string>> = {
  'bad-key': 'รหัสผู้ดูแลไม่ถูกต้อง',
  'too-many': 'ใส่ผิดหลายครั้งเกินไป รอ 15 นาทีแล้วลองใหม่',
  'no-key': 'เซิร์ฟเวอร์ยังไม่มีรหัสผู้ดูแล หรือรหัสสั้นกว่า 12 ตัว ไปที่ Cloudflare > Workers & Pages > eldervane > Settings > Runtime variables and secrets (ไม่ใช่ช่องของ Build) เพิ่ม Secret ชื่อ ADMIN_KEY กด Deploy แล้วลองใหม่',
  'no-database': 'เซิร์ฟเวอร์ยังไม่ได้ต่อดาต้าเบส',
  'bad-request': 'ชื่อต้องมี 1–40 ตัวอักษร',
};

/**
 * Who may play: one invite code per person. The page is open to everybody, what it shows is not: every request carries the admin
 * key, which is a secret of the server and stays in this tab only until it is closed.
 */
@Component({
  selector: 'app-admin',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './admin.component.html',
  styleUrl: './admin.component.scss',
})
export class AdminComponent {
  private readonly fetch = inject(CLOUD_FETCH);
  private key = '';
  readonly when = when;
  readonly players = signal<AdminPlayer[] | null>(null);
  readonly fresh = signal<{ name: string; code: string } | null>(null);
  readonly busy = signal(false);
  readonly problem = signal('');
  readonly copied = signal<'code' | 'link' | null>(null);
  /** the first tap on a button that takes something away only asks */
  readonly sure = signal('');

  async open(key: string): Promise<void> { this.key = key; await this.list(); }

  async invite(box: HTMLInputElement): Promise<void> {
    const name = box.value.trim(), r = name && await this.ask<AdminCode>('POST', '', { name });
    if (!r) return;
    box.value = '';
    this.show(name, r.code);
    await this.list();
  }

  async recode(p: AdminPlayer): Promise<void> {
    if (!this.confirmed('code' + p.id)) return;
    const r = await this.ask<AdminCode>('POST', `/${p.id}/code`, {});
    if (r) { this.show(p.name, r.code); await this.list(); }
  }

  async toggle(p: AdminPlayer): Promise<void> {
    if (!p.disabled && !this.confirmed('off' + p.id)) return;
    if (await this.ask('POST', '/' + p.id, { disabled: !p.disabled })) await this.list();
  }

  async copy(what: 'code' | 'link'): Promise<void> {
    const { code } = this.fresh()!;
    try { await navigator.clipboard.writeText(what === 'code' ? code : inviteLink(location.origin, code)); this.copied.set(what); }
    catch { this.problem.set('คัดลอกอัตโนมัติไม่ได้ เลือกรหัสแล้วคัดลอกเอง'); }
  }

  private show(name: string, code: string): void { this.fresh.set({ name, code }); this.copied.set(null); }
  private confirmed(what: string): boolean {
    if (this.sure() === what) { this.sure.set(''); return true; }
    this.sure.set(what);
    setTimeout(() => this.sure() === what && this.sure.set(''), 4000);
    return false;
  }
  private async list(): Promise<void> { const r = await this.ask<AdminList>('GET', ''); if (r) this.players.set(r.players); }

  private async ask<T>(method: string, path: string, body?: unknown): Promise<T | null> {
    this.busy.set(true);
    this.problem.set('');
    try {
      const r = await this.fetch('admin/players' + path, { method, cache: 'no-store', headers: { authorization: 'Bearer ' + encodeURIComponent(this.key), ...(body ? { 'content-type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
      const answer = await r.json() as T & { error?: ErrorCode };
      if (r.ok) return answer;
      this.problem.set(SAY[answer.error ?? 'server'] ?? 'เซิร์ฟเวอร์ตอบผิดพลาด ลองใหม่อีกครั้ง');
      if (answer.error === 'bad-key') this.players.set(null);
    } catch { this.problem.set('ต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง'); }
    finally { this.busy.set(false); }
    return null;
  }
}
