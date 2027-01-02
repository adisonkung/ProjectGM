import { inject, Injectable, signal } from '@angular/core';
import type { ErrorCode } from '../../../../server/src/wire';
import { CLOUD_FETCH } from '../../core/services/cloud.service';

const SAY: Partial<Record<ErrorCode, string>> = {
  'bad-key': 'รหัสผู้ดูแลไม่ถูกต้อง',
  'too-many': 'ใส่ผิดหลายครั้งเกินไป รอ 15 นาทีแล้วลองใหม่',
  'no-key': 'เซิร์ฟเวอร์ยังไม่มีรหัสผู้ดูแล หรือรหัสสั้นกว่า 12 ตัว ไปที่ Cloudflare > Workers & Pages > eldervane > Settings > Runtime variables and secrets (ไม่ใช่ช่องของ Build) เพิ่ม Secret ชื่อ ADMIN_KEY กด Deploy แล้วลองใหม่',
  'no-database': 'เซิร์ฟเวอร์ยังไม่ได้ต่อดาต้าเบส',
  'not-found': 'ไม่พบแล้ว อาจถูกลบไปก่อนหน้านี้',
};

/** What the parts of the admin page share: the key, which stays in this tab only until it is closed, and one line for what went wrong. */
@Injectable()
export class AdminDesk {
  private readonly fetch = inject(CLOUD_FETCH);
  key = '';
  readonly busy = signal(false);
  readonly problem = signal('');
  /** the first tap on a button that takes something away, or reaches everybody, only asks */
  readonly sure = signal('');
  /** the player the next letter is for, when another part asked for it */
  readonly writeTo = signal('');

  confirmed(what: string): boolean {
    if (this.sure() === what) { this.sure.set(''); return true; }
    this.sure.set(what);
    setTimeout(() => this.sure() === what && this.sure.set(''), 4000);
    return false;
  }

  /** null = it did not work, and the page says why. `unfit` = what to say when the server finds the form wrong */
  async ask<T>(method: string, path: string, body?: unknown, unfit = 'กรอกไม่ครบหรือยาวเกินไป'): Promise<T | null> {
    this.busy.set(true);
    this.problem.set('');
    try {
      const r = await this.fetch('admin/' + path, { method, cache: 'no-store', headers: { authorization: 'Bearer ' + encodeURIComponent(this.key), ...(body ? { 'content-type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
      const answer = await r.json() as T & { error?: ErrorCode };
      if (r.ok) return answer;
      if (answer.error === 'bad-key') this.key = '';
      this.problem.set(answer.error === 'bad-request' ? unfit : SAY[answer.error ?? 'server'] ?? 'เซิร์ฟเวอร์ตอบผิดพลาด ลองใหม่อีกครั้ง');
    } catch { this.problem.set('ต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง'); }
    finally { this.busy.set(false); }
    return null;
  }
}
