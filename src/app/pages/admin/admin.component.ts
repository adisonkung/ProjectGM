import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import type { AdminCode, AdminList, AdminPlayer } from '../../../../server/src/wire';
import { inviteLink } from '../../core/rules/google';
import { when } from '../../shared/when';
import { AdminChatComponent } from './admin-chat.component';
import { AdminDesk } from './admin-desk';
import { AdminPostComponent } from './admin-post.component';
import { AdminProblemsComponent } from './admin-problems.component';

/**
 * Who may play (one invite code per person), and what is written to the players. The page is open to everybody, what it shows is
 * not: every request carries the admin key, which is a secret of the server (AdminDesk).
 */
@Component({
  selector: 'app-admin',
  imports: [AdminChatComponent, AdminPostComponent, AdminProblemsComponent],
  providers: [AdminDesk],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './admin.component.html',
  styleUrls: ['./admin-page.scss', './admin.component.scss'],
})
export class AdminComponent {
  readonly desk = inject(AdminDesk);
  readonly when = when;
  readonly parts = [{ id: 'players', label: 'ผู้เล่น' }, { id: 'letter', label: 'จดหมาย' }, { id: 'notice', label: 'ประกาศ' }, { id: 'chat', label: 'แชต' }, { id: 'problems', label: 'ปัญหา' }] as const;
  readonly part = signal<(typeof this.parts)[number]['id']>('players');
  readonly players = signal<AdminPlayer[] | null>(null);
  /** reports nobody has looked after yet, and errors */
  readonly waiting = signal(0);
  readonly fresh = signal<{ name: string; code: string } | null>(null);
  readonly copied = signal<'code' | 'link' | null>(null);

  async open(key: string): Promise<void> { this.desk.key = key; await this.list(); }

  async invite(box: HTMLInputElement): Promise<void> {
    const name = box.value.trim(), r = name && await this.desk.ask<AdminCode>('POST', 'players', { name }, 'ชื่อต้องมี 1–40 ตัวอักษร');
    if (!r) return;
    box.value = '';
    this.show(name, r.code);
    await this.list();
  }

  async recode(p: AdminPlayer): Promise<void> {
    if (!this.desk.confirmed('code' + p.id)) return;
    const r = await this.desk.ask<AdminCode>('POST', `players/${p.id}/code`, {});
    if (r) { this.show(p.name, r.code); await this.list(); }
  }

  async toggle(p: AdminPlayer): Promise<void> {
    if (!p.disabled && !this.desk.confirmed('off' + p.id)) return;
    if (await this.desk.ask('POST', 'players/' + p.id, { disabled: !p.disabled })) await this.list();
  }

  /** who may open the test rooms */
  async gm(p: AdminPlayer): Promise<void> {
    if (!p.gm && !this.desk.confirmed('gm' + p.id)) return;
    if (await this.desk.ask('POST', 'players/' + p.id, { gm: !p.gm })) await this.list();
  }

  /** an answer to somebody who reported something */
  answer(player: string): void { this.desk.writeTo.set(player); this.part.set('letter'); }

  async copy(what: 'code' | 'link'): Promise<void> {
    const { code } = this.fresh()!;
    try { await navigator.clipboard.writeText(what === 'code' ? code : inviteLink(location.origin, code)); this.copied.set(what); }
    catch { this.desk.problem.set('คัดลอกอัตโนมัติไม่ได้ เลือกรหัสแล้วคัดลอกเอง'); }
  }

  private show(name: string, code: string): void { this.fresh.set({ name, code }); this.copied.set(null); }
  private async list(): Promise<void> { const r = await this.desk.ask<AdminList>('GET', 'players'); if (r) { this.players.set(r.players); this.waiting.set(r.problems); } else if (!this.desk.key) this.players.set(null); }
}
